# Copyright (c) 2026, Green Digitize and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class ExpenseHead(Document):
	def autoname(self):
		abbr = frappe.get_cached_value("Company", self.company, "abbr")
		self.name = f"{self.expense_head_name.strip()} - {abbr}" if abbr else self.expense_head_name.strip()

	def validate(self):
		self.expense_head_name = (self.expense_head_name or "").strip()
		if not self.expense_head_name:
			frappe.throw(_("Expense Head Name is mandatory"))

		if flt(self.monthly_budget) < 0:
			frappe.throw(_("Monthly Budget cannot be negative"))

		if self.parent_account:
			validate_parent_account(self.parent_account, self.company)

		if self.account:
			validate_expense_account(self.account, self.company)
		else:
			self.account = get_or_create_account(
				self.expense_head_name, self.company, self.parent_account, self.account_number
			)

		# one ledger = one Expense Head (no double heads for the same account)
		other = frappe.db.get_value(
			"Expense Head", {"account": self.account, "name": ["!=", self.name or ""]}, "name"
		)
		if other:
			frappe.throw(
				_("Account {0} is already used by Expense Head {1}").format(
					frappe.bold(self.account), frappe.get_desk_link("Expense Head", other)
				),
				title=_("Already Exists"),
			)

	def on_trash(self):
		if frappe.db.exists("Expense Entry Item", {"expense_head": self.name}):
			frappe.throw(
				_("Expense Head {0} is used in Expense Entries. Disable it instead of deleting.").format(
					frappe.bold(self.name)
				)
			)


def validate_parent_account(account, company):
	acc = frappe.db.get_value(
		"Account", account, ["company", "root_type", "is_group"], as_dict=True
	)
	if not acc:
		frappe.throw(_("Parent Account {0} does not exist").format(account))
	if acc.company != company:
		frappe.throw(_("Parent Account {0} does not belong to company {1}").format(account, company))
	if acc.root_type != "Expense":
		frappe.throw(_("Parent Account {0} must be an Expense group account").format(account))
	if not acc.is_group:
		frappe.throw(_("Parent Account {0} must be a Group account").format(account))


def validate_expense_account(account, company):
	acc = frappe.db.get_value(
		"Account", account, ["company", "root_type", "is_group", "disabled"], as_dict=True
	)
	if not acc:
		frappe.throw(_("Account {0} does not exist").format(account))
	if acc.company != company:
		frappe.throw(_("Account {0} does not belong to company {1}").format(account, company))
	if acc.root_type != "Expense":
		frappe.throw(
			_("Account {0} is not an Expense account. Expense Head must post to an Expense account.").format(
				frappe.bold(account)
			)
		)
	if acc.is_group:
		frappe.throw(_("Account {0} is a Group account. Please select a ledger account.").format(account))
	if acc.disabled:
		frappe.throw(_("Account {0} is disabled").format(account))


def get_default_parent_account(company):
	"""Indirect Expenses group if present, otherwise the first Expense group below the root."""
	parent = frappe.db.get_value(
		"Account",
		{"company": company, "root_type": "Expense", "is_group": 1, "account_name": "Indirect Expenses"},
		"name",
	)
	if parent:
		return parent

	groups = frappe.get_all(
		"Account",
		filters={"company": company, "root_type": "Expense", "is_group": 1},
		fields=["name", "parent_account"],
		order_by="lft asc",
	)
	for g in groups:
		if g.parent_account:
			return g.name
	if groups:
		return groups[0].name

	frappe.throw(_("No Expense group account found in Chart of Accounts of {0}").format(company))


def get_or_create_account(head_name, company, parent_account=None, account_number=None):
	"""Find the ledger with this name under the company, else create it in the Chart of Accounts."""
	abbr = frappe.get_cached_value("Company", company, "abbr")

	existing = frappe.db.get_value(
		"Account",
		{"company": company, "account_name": head_name, "is_group": 0, "root_type": "Expense"},
		"name",
	)
	if existing:
		return existing

	clash = frappe.db.get_value(
		"Account", {"company": company, "account_name": head_name}, ["name", "root_type"], as_dict=True
	)
	if clash:
		frappe.throw(
			_(
				"An account named {0} already exists in {1} but it is not an Expense ledger. "
				"Please use another Expense Head name or select the account manually."
			).format(frappe.bold(clash.name), clash.root_type)
		)

	parent_account = parent_account or get_default_parent_account(company)

	frappe.flags.green_expense_creating_account = True
	acc = frappe.new_doc("Account")
	acc.account_name = head_name
	acc.company = company
	acc.parent_account = parent_account
	acc.is_group = 0
	acc.root_type = "Expense"
	acc.report_type = "Profit and Loss"
	acc.account_type = "Expense Account"
	acc.account_currency = frappe.get_cached_value("Company", company, "default_currency")
	if account_number:
		acc.account_number = account_number
	acc.flags.ignore_permissions = True
	try:
		acc.insert()
	finally:
		frappe.flags.green_expense_creating_account = False

	frappe.msgprint(
		_("Account {0} created in Chart of Accounts under {1}").format(
			frappe.bold(acc.name), frappe.bold(parent_account)
		),
		alert=True,
		indicator="green",
	)
	return acc.name


# ---------------------------------------------------------------------------
# Chart of Accounts  ->  Expense Head  (automatic, both directions)
#
# Every ledger under "Indirect Expenses" is listed as an Expense Head, so users
# pick existing accounts instead of creating doubles. A new ledger added in the
# Chart of Accounts appears here at once; a new Expense Head creates its ledger.
# ---------------------------------------------------------------------------
def _indirect_group(company):
	return frappe.db.get_value(
		"Account",
		{"company": company, "root_type": "Expense", "is_group": 1, "account_name": "Indirect Expenses"},
		["name", "lft", "rgt"],
		as_dict=True,
	)


def _system_accounts(company):
	"""Ledgers ERPNext uses by itself; not useful as an expense head."""
	fields = ["round_off_account", "exchange_gain_loss_account", "disposal_account", "depreciation_expense_account"]
	meta = frappe.get_meta("Company")
	fields = [f for f in fields if meta.has_field(f)]
	values = frappe.db.get_value("Company", company, fields, as_dict=True) or {}
	return {v for v in values.values() if v}


SKIP_TYPES = ("Round Off", "Depreciation", "Accumulated Depreciation")


def _is_head_account(acc, group=None, system=None):
	if not acc or acc.is_group or acc.root_type != "Expense" or acc.disabled:
		return False
	if acc.account_type in SKIP_TYPES:
		return False
	group = group if group is not None else _indirect_group(acc.company)
	if not group or not (group.lft < acc.lft < group.rgt):
		return False
	system = system if system is not None else _system_accounts(acc.company)
	return acc.name not in system


def _head_name(account_name, company):
	abbr = frappe.get_cached_value("Company", company, "abbr")
	return f"{account_name} - {abbr}" if abbr else account_name


def _make_head(acc):
	if frappe.db.exists("Expense Head", {"account": acc.name}):
		return None
	name = _head_name(acc.account_name, acc.company)
	if frappe.db.exists("Expense Head", name):
		return None
	head = frappe.new_doc("Expense Head")
	head.expense_head_name = acc.account_name
	head.company = acc.company
	head.account = acc.name
	head.parent_account = acc.parent_account
	head.flags.ignore_permissions = True
	head.flags.from_coa_sync = True
	head.insert()
	return head.name


def sync_heads_for_company(company):
	"""Create an Expense Head for every Indirect Expenses ledger that has none."""
	group = _indirect_group(company)
	if not group:
		return 0
	system = _system_accounts(company)
	accounts = frappe.get_all(
		"Account",
		filters={"company": company, "is_group": 0, "root_type": "Expense", "lft": [">", group.lft], "rgt": ["<", group.rgt]},
		fields=["name", "account_name", "company", "is_group", "root_type", "disabled", "account_type", "lft", "rgt", "parent_account"],
		order_by="lft asc",
	)
	made = 0
	for acc in accounts:
		if _is_head_account(acc, group, system):
			try:
				if _make_head(acc):
					made += 1
			except Exception:
				frappe.log_error(title=f"Green Expense: head for {acc.name}")
	return made


def sync_all_companies():
	for company in frappe.get_all("Company", pluck="name"):
		sync_heads_for_company(company)


def _account_row(name):
	return frappe.db.get_value(
		"Account",
		name,
		["name", "account_name", "company", "is_group", "root_type", "disabled", "account_type", "lft", "rgt", "parent_account"],
		as_dict=True,
	)


def on_account_change(doc, method=None):
	"""Account doc_event (after_insert / on_update): keep Expense Heads in step with the COA."""
	if frappe.flags.green_expense_creating_account or frappe.flags.in_install == "erpnext":
		return
	try:
		head = frappe.db.get_value("Expense Head", {"account": doc.name}, ["name", "disabled"], as_dict=True)
		if head:
			# follow the ledger's enabled / disabled state
			if bool(head.disabled) != bool(doc.disabled):
				frappe.db.set_value("Expense Head", head.name, "disabled", 1 if doc.disabled else 0)
			return
		acc = _account_row(doc.name)  # fresh lft / rgt after the tree update
		if _is_head_account(acc):
			_make_head(acc)
	except Exception:
		frappe.log_error(title=f"Green Expense: sync account {doc.name}")


def on_account_trash(doc, method=None):
	"""Account deleted in the COA: remove its unused Expense Head so the delete is not blocked."""
	for name in frappe.get_all("Expense Head", filters={"account": doc.name}, pluck="name"):
		if frappe.db.exists("Expense Entry Item", {"expense_head": name}):
			continue  # used head: ERPNext's own link check will explain why the account cannot go
		frappe.delete_doc("Expense Head", name, ignore_permissions=True, force=True)


def on_company_update(doc, method=None):
	try:
		sync_heads_for_company(doc.name)
	except Exception:
		frappe.log_error(title=f"Green Expense: sync heads for {doc.name}")
