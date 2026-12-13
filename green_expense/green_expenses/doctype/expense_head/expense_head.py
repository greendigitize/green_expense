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
	acc.insert()

	frappe.msgprint(
		_("Account {0} created in Chart of Accounts under {1}").format(
			frappe.bold(acc.name), frappe.bold(parent_account)
		),
		alert=True,
		indicator="green",
	)
	return acc.name
