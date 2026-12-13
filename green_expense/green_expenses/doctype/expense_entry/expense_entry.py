# Copyright (c) 2026, Green Digitize and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, get_first_day, get_last_day, getdate, now_datetime, nowdate

from green_expense.green_expenses.doctype.expense_settings.expense_settings import get_settings


class ExpenseEntry(Document):
	# ------------------------------------------------------------------ validate
	def validate(self):
		self.remove_empty_rows()
		self.set_defaults()
		self.validate_vendor()
		self.validate_paid_from()
		self.validate_items()
		self.validate_taxes()
		self.calculate_totals()
		self.set_expense_heads()
		self.warn_duplicate_bill()
		self.validate_payment_reference()
		self.set_approval_status()
		self.check_monthly_budget()

	def before_submit(self):
		self.check_approval_before_submit()
		self.check_attachment()

	def remove_empty_rows(self):
		"""Drop blank lines (no head and no amount), like the empty first row of a new form."""
		items = [d for d in self.get("items") or [] if d.expense_head or flt(d.amount)]
		taxes = [d for d in self.get("taxes") or [] if d.account_head or flt(d.rate) or flt(d.tax_amount)]
		for table, rows in (("items", items), ("taxes", taxes)):
			if len(rows) != len(self.get(table) or []):
				self.set(table, rows)
				for i, d in enumerate(rows, 1):
					d.idx = i

	def set_defaults(self):
		if not self.added_by:
			self.added_by = frappe.session.user
		if not self.currency:
			self.currency = frappe.get_cached_value("Company", self.company, "default_currency")
		if not self.cost_center:
			self.cost_center = frappe.get_cached_value("Company", self.company, "cost_center")
		if self.bill_no:
			self.bill_no = self.bill_no.strip()
		self.paid_from_type = frappe.get_cached_value("Account", self.paid_from, "account_type") if self.paid_from else None

	def validate_vendor(self):
		if not self.vendor:
			frappe.throw(_("Vendor is mandatory. Use 'Miscellaneous' if there is no specific vendor."))
		if frappe.db.get_value("Expense Vendor", self.vendor, "disabled"):
			frappe.throw(_("Vendor {0} is disabled").format(frappe.bold(self.vendor)))

	def validate_paid_from(self):
		acc = frappe.db.get_value(
			"Account",
			self.paid_from,
			["company", "account_type", "is_group", "disabled", "account_currency"],
			as_dict=True,
		)
		if not acc:
			frappe.throw(_("Paid From account {0} does not exist").format(self.paid_from))
		if acc.company != self.company:
			frappe.throw(_("Paid From account {0} does not belong to company {1}").format(self.paid_from, self.company))
		if acc.is_group:
			frappe.throw(_("Paid From account {0} is a Group account").format(self.paid_from))
		if acc.disabled:
			frappe.throw(_("Paid From account {0} is disabled").format(self.paid_from))
		if acc.account_type not in ("Cash", "Bank"):
			frappe.throw(_("Paid From must be a Cash or Bank account"))
		if acc.account_currency and acc.account_currency != self.currency:
			frappe.throw(
				_("Paid From account currency {0} must be the company currency {1}").format(
					acc.account_currency, self.currency
				)
			)

	def validate_items(self):
		if not self.get("items"):
			frappe.throw(_("Please add at least one expense line"))

		for row in self.items:
			if not row.expense_head:
				frappe.throw(_("Row #{0}: Expense Head (Account Head) is mandatory").format(row.idx))

			head = frappe.db.get_value(
				"Expense Head", row.expense_head, ["company", "account", "disabled"], as_dict=True
			)
			if not head:
				frappe.throw(_("Row #{0}: Expense Head {1} not found").format(row.idx, row.expense_head))
			if head.company != self.company:
				frappe.throw(
					_("Row #{0}: Expense Head {1} belongs to another company").format(row.idx, row.expense_head)
				)
			if head.disabled:
				frappe.throw(_("Row #{0}: Expense Head {1} is disabled").format(row.idx, row.expense_head))
			if not head.account:
				frappe.throw(
					_("Row #{0}: Expense Head {1} has no ledger account. Open the head and save it once.").format(
						row.idx, row.expense_head
					)
				)

			row.expense_account = head.account
			acc = frappe.db.get_value("Account", head.account, ["root_type", "is_group", "disabled"], as_dict=True)
			if not acc or acc.root_type != "Expense" or acc.is_group or acc.disabled:
				frappe.throw(
					_("Row #{0}: Account {1} of Expense Head {2} must be an active Expense ledger").format(
						row.idx, head.account, row.expense_head
					)
				)

			if flt(row.amount) <= 0:
				frappe.throw(_("Row #{0}: Amount must be greater than zero").format(row.idx))

			if not row.cost_center:
				row.cost_center = self.cost_center

	def validate_taxes(self):
		for tax in self.get("taxes") or []:
			if not tax.account_head:
				frappe.throw(_("Taxes Row #{0}: Tax Account is mandatory").format(tax.idx))
			acc = frappe.db.get_value("Account", tax.account_head, ["company", "is_group"], as_dict=True)
			if not acc or acc.company != self.company:
				frappe.throw(
					_("Taxes Row #{0}: Account {1} does not belong to company {2}").format(
						tax.idx, tax.account_head, self.company
					)
				)
			if acc.is_group:
				frappe.throw(_("Taxes Row #{0}: Account {1} is a Group account").format(tax.idx, tax.account_head))
			if tax.charge_type not in ("On Net Total", "Actual"):
				tax.charge_type = "On Net Total"
			if tax.add_deduct_tax not in ("Add", "Deduct"):
				tax.add_deduct_tax = "Add"
			if not tax.description:
				tax.description = tax.account_head
			if not tax.cost_center:
				tax.cost_center = self.cost_center

	# ------------------------------------------------------------------ calculation
	def calculate_totals(self):
		precision = self.precision("grand_total") or 2
		total = flt(sum(flt(d.amount) for d in self.items), precision)

		# Inclusive: only percentage taxes that are "Add" are inside the entered amounts
		inclusive_rate = 0.0
		if cint(self.tax_inclusive):
			inclusive_rate = sum(
				flt(t.rate)
				for t in self.get("taxes") or []
				if t.charge_type == "On Net Total" and t.add_deduct_tax == "Add"
			)

		net_total = flt(total / (1 + inclusive_rate / 100.0), precision) if inclusive_rate else total

		# distribute net total on rows (last row takes the rounding difference)
		running = 0.0
		for i, row in enumerate(self.items):
			if i == len(self.items) - 1:
				row.net_amount = flt(net_total - running, precision)
			else:
				row.net_amount = flt(flt(row.amount) * net_total / total, precision) if total else 0
				running += row.net_amount

		added = deducted = 0.0
		inclusive_rows = []
		for tax in self.get("taxes") or []:
			if tax.charge_type == "On Net Total":
				tax.tax_amount = flt(net_total * flt(tax.rate) / 100.0, precision)
				if cint(self.tax_inclusive) and tax.add_deduct_tax == "Add":
					inclusive_rows.append(tax)
			else:
				tax.tax_amount = flt(tax.tax_amount, precision)

			if tax.add_deduct_tax == "Deduct":
				deducted += flt(tax.tax_amount)
			else:
				added += flt(tax.tax_amount)

		# inclusive: net + inclusive taxes must equal the entered total exactly
		if inclusive_rows:
			diff = flt(total - net_total - sum(flt(t.tax_amount) for t in inclusive_rows), precision)
			if diff:
				inclusive_rows[-1].tax_amount = flt(inclusive_rows[-1].tax_amount + diff, precision)
				added = flt(added + diff, precision)

		self.total = total
		self.net_total = net_total
		self.total_taxes_added = flt(added, precision)
		self.total_taxes_deducted = flt(deducted, precision)
		self.grand_total = flt(net_total + added - deducted, precision)

		if self.grand_total <= 0:
			frappe.throw(_("Grand Total must be greater than zero"))

	def set_expense_heads(self):
		heads = []
		for row in self.items:
			if row.expense_head and row.expense_head not in heads:
				heads.append(row.expense_head)
		self.expense_heads = ", ".join(heads)

	def warn_duplicate_bill(self):
		if not self.bill_no:
			return
		dup = frappe.db.get_value(
			"Expense Entry",
			{
				"vendor": self.vendor,
				"bill_no": self.bill_no,
				"docstatus": ["<", 2],
				"name": ["!=", self.name or ""],
			},
			"name",
		)
		if dup:
			frappe.msgprint(
				_("Bill No {0} of vendor {1} is already used in {2}").format(
					frappe.bold(self.bill_no), frappe.bold(self.vendor), frappe.get_desk_link("Expense Entry", dup)
				),
				title=_("Possible Duplicate"),
				indicator="orange",
			)

	# ------------------------------------------------------------------ bank reference
	def validate_payment_reference(self):
		if self.paid_from_type == "Bank":
			if not self.reference_no or not self.reference_date:
				frappe.throw(_("Cheque / Reference No and Date are mandatory when paying from a Bank account"))
			self.reference_no = self.reference_no.strip()
		else:
			self.reference_no = None
			self.reference_date = None

	# ------------------------------------------------------------------ approval
	def approval_required(self):
		s = get_settings()
		return bool(cint(s.enable_approval) and flt(self.grand_total) > flt(s.approval_limit))

	def set_approval_status(self):
		if not self.approval_required():
			self.approval_status = "Not Required"
			return
		if self.approval_status == "Approved" and flt(self.approved_amount) == flt(self.grand_total):
			return  # approved and amount not changed
		# new, edited after approval, or re-saved after rejection: back to the approver
		if self.approval_status == "Approved":
			frappe.msgprint(
				_("Amount changed after approval, so the entry needs approval again."),
				indicator="orange",
				alert=True,
			)
		self.approval_status = "Pending Approval"
		self.approved_by = None
		self.approved_on = None
		self.approved_amount = 0

	def check_approval_before_submit(self):
		if not self.approval_required():
			return
		if self.approval_status == "Approved" and flt(self.approved_amount) == flt(self.grand_total):
			return
		if is_approver():
			self.approval_status = "Approved"
			self.approved_by = frappe.session.user
			self.approved_on = now_datetime()
			self.approved_amount = self.grand_total
			return
		s = get_settings()
		frappe.throw(
			_("Grand Total {0} is above the approval limit {1}. Only a user with role {2} can approve it.").format(
				frappe.bold(self.get_formatted("grand_total")),
				frappe.bold(frappe.format_value(s.approval_limit, {"fieldtype": "Currency", "options": self.currency})),
				frappe.bold(s.approver_role),
			),
			title=_("Approval Required"),
		)

	# ------------------------------------------------------------------ attachment
	def check_attachment(self):
		s = get_settings()
		if not cint(s.require_attachment):
			return
		if flt(s.attachment_min_amount) and flt(self.grand_total) <= flt(s.attachment_min_amount):
			return
		has_file = self.bill_attachment or frappe.db.exists(
			"File", {"attached_to_doctype": self.doctype, "attached_to_name": self.name}
		)
		if not has_file:
			frappe.throw(
				_("Please attach the Bill / Receipt photo before submitting."),
				title=_("Bill Photo Required"),
			)

	# ------------------------------------------------------------------ monthly budget
	def check_monthly_budget(self):
		s = get_settings()
		if not cint(s.enable_budget_check):
			return

		per_head = {}
		for row in self.items:
			per_head[row.expense_head] = per_head.get(row.expense_head, 0) + flt(row.net_amount)

		month_start = get_first_day(self.posting_date)
		month_end = get_last_day(self.posting_date)
		stop = s.budget_action == "Stop" and getattr(self, "_action", None) == "submit"

		for head, amount in per_head.items():
			budget = flt(frappe.db.get_value("Expense Head", head, "monthly_budget"))
			if not budget:
				continue
			spent = get_head_spent(head, month_start, month_end, exclude=self.name)
			if spent + amount <= budget:
				continue
			msg = _(
				"Monthly budget of {0} is {1}. Already spent this month: {2}. With this entry: {3} (over by {4})."
			).format(
				frappe.bold(head),
				fmt(budget, self.currency),
				fmt(spent, self.currency),
				fmt(spent + amount, self.currency),
				frappe.bold(fmt(spent + amount - budget, self.currency)),
			)
			if stop:
				frappe.throw(msg, title=_("Budget Exceeded"))
			frappe.msgprint(msg, title=_("Budget Exceeded"), indicator="orange")

	# ------------------------------------------------------------------ submit / cancel
	def on_update(self):
		notify_change(self)

	def on_submit(self):
		self.make_journal_entry()
		notify_change(self)

	def on_trash(self):
		notify_change(self)

	def on_cancel(self):
		notify_change(self)
		if self.journal_entry:
			je = frappe.get_doc("Journal Entry", self.journal_entry)
			if je.docstatus == 1:
				je.flags.ignore_permissions = True
				je.cancel()

	def make_journal_entry(self):
		account_type = frappe.get_cached_value("Account", self.paid_from, "account_type")
		remark = _("Expense Entry {0} | Vendor: {1}").format(self.name, self.vendor)
		if self.bill_no:
			remark += _(" | Bill No: {0}").format(self.bill_no)
		if self.remarks:
			remark += f" | {self.remarks}"

		je = frappe.new_doc("Journal Entry")
		je.voucher_type = "Bank Entry" if account_type == "Bank" else "Cash Entry"
		je.company = self.company
		je.posting_date = self.posting_date
		je.cheque_no = (self.reference_no or self.bill_no or self.name)[:140]
		je.cheque_date = self.reference_date or self.bill_date or self.posting_date
		je.user_remark = remark
		je.title = f"{self.vendor} - {self.name}"[:140]

		# debit expense ledgers (grouped by account / cost center / project)
		grouped = {}
		for row in self.items:
			key = (row.expense_account, row.cost_center or self.cost_center, row.project or "")
			grouped.setdefault(key, 0.0)
			grouped[key] += flt(row.net_amount)

		for (account, cost_center, project), amount in grouped.items():
			if not amount:
				continue
			je.append(
				"accounts",
				{
					"account": account,
					"debit_in_account_currency": flt(amount, self.precision("grand_total")),
					"cost_center": cost_center,
					"project": project or None,
					"user_remark": remark,
				},
			)

		# taxes: Add = debit (input tax / expense), Deduct = credit (withholding payable)
		for tax in self.get("taxes") or []:
			if not flt(tax.tax_amount):
				continue
			row = {
				"account": tax.account_head,
				"cost_center": tax.cost_center or self.cost_center,
				"user_remark": tax.description or remark,
			}
			if tax.add_deduct_tax == "Deduct":
				row["credit_in_account_currency"] = flt(tax.tax_amount)
			else:
				row["debit_in_account_currency"] = flt(tax.tax_amount)
			je.append("accounts", row)

		# credit cash / bank
		je.append(
			"accounts",
			{
				"account": self.paid_from,
				"credit_in_account_currency": flt(self.grand_total),
				"cost_center": self.cost_center,
				"user_remark": remark,
			},
		)

		je.flags.ignore_permissions = True
		je.insert()
		je.submit()

		self.db_set("journal_entry", je.name)


# ---------------------------------------------------------------------- helpers
def notify_change(doc):
	"""Tell every open desk that expense figures changed (workspace redraws itself)."""
	try:
		frappe.publish_realtime("green_expense_changed", {"name": doc.name}, after_commit=True)
	except Exception:
		pass


def fmt(value, currency):
	return frappe.format_value(value, {"fieldtype": "Currency", "options": currency}, currency=currency)


def is_approver(user=None):
	role = get_settings().approver_role or "Accounts Manager"
	return role in frappe.get_roles(user or frappe.session.user)


def get_head_spent(head, from_date, to_date, exclude=None):
	return flt(
		frappe.db.sql(
			"""
			select sum(eei.net_amount)
			from `tabExpense Entry Item` eei
			inner join `tabExpense Entry` ee on ee.name = eei.parent and eei.parenttype = 'Expense Entry'
			where eei.expense_head = %(head)s and ee.docstatus = 1
				and ee.posting_date between %(from_date)s and %(to_date)s
				and ee.name != %(exclude)s
			""",
			{"head": head, "from_date": from_date, "to_date": to_date, "exclude": exclude or ""},
		)[0][0]
	)


@frappe.whitelist()
def set_approval(name, action, remarks=None):
	"""Approve or Reject a draft Expense Entry (approver role only)."""
	if action not in ("Approve", "Reject"):
		frappe.throw(_("Invalid action"))
	if not is_approver():
		frappe.throw(_("Only role {0} can approve or reject expenses").format(get_settings().approver_role), frappe.PermissionError)

	doc = frappe.get_doc("Expense Entry", name)
	if doc.docstatus != 0:
		frappe.throw(_("Only draft entries can be approved or rejected"))
	if action == "Reject" and not (remarks or "").strip():
		frappe.throw(_("Please give a reason for rejection"))

	if action == "Approve":
		values = {
			"approval_status": "Approved",
			"approved_by": frappe.session.user,
			"approved_on": now_datetime(),
			"approved_amount": doc.grand_total,
			"approval_remarks": remarks or "",
		}
	else:
		values = {
			"approval_status": "Rejected",
			"approved_by": None,
			"approved_on": None,
			"approved_amount": 0,
			"approval_remarks": remarks,
		}
	doc.db_set(values, notify=True)
	doc.add_comment(
		"Info" if action == "Approve" else "Comment",
		_("{0} by {1}{2}").format(
			_("Approved") if action == "Approve" else _("Rejected"),
			frappe.utils.get_fullname(),
			f": {remarks}" if remarks else "",
		),
	)
	notify_owner(doc, action, remarks)
	return values["approval_status"]


def notify_owner(doc, action, remarks):
	user = doc.added_by or doc.owner
	if not user or user == frappe.session.user:
		return
	try:
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"for_user": user,
				"type": "Alert",
				"document_type": doc.doctype,
				"document_name": doc.name,
				"subject": _("Expense {0} {1} by {2}").format(
					doc.name, _("approved") if action == "Approve" else _("rejected"), frappe.utils.get_fullname()
				)
				+ (f": {remarks}" if remarks else ""),
			}
		).insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(title="Green Expense: approval notification")


@frappe.whitelist()
def get_head_budget_status(head, posting_date=None):
	"""Budget / spent this month for one Expense Head (used on the form)."""
	budget = flt(frappe.db.get_value("Expense Head", head, "monthly_budget"))
	if not budget:
		return {}
	d = getdate(posting_date or nowdate())
	spent = get_head_spent(head, get_first_day(d), get_last_day(d))
	return {"budget": budget, "spent": spent, "balance": budget - spent}


@frappe.whitelist()
def get_ui_settings():
	s = get_settings()
	return {
		"require_attachment": cint(s.require_attachment),
		"attachment_min_amount": flt(s.attachment_min_amount),
		"enable_approval": cint(s.enable_approval),
		"approval_limit": flt(s.approval_limit),
		"approver_role": s.approver_role,
		"is_approver": is_approver(),
	}


# ---------------------------------------------------------------------- whitelisted helpers
@frappe.whitelist()
def get_taxes_from_template(template, company=None):
	"""Rows of a native Purchase Taxes and Charges Template (works for any country)."""
	if not template:
		return []
	doc = frappe.get_doc("Purchase Taxes and Charges Template", template)
	doc.check_permission("read")
	if company and doc.company != company:
		frappe.throw(_("Template {0} belongs to another company").format(template))

	rows, skipped = [], []
	for t in doc.taxes:
		if t.charge_type not in ("On Net Total", "Actual"):
			skipped.append(t.idx)
			continue
		rows.append(
			{
				"charge_type": t.charge_type,
				"account_head": t.account_head,
				"description": t.description,
				"rate": flt(t.rate),
				"tax_amount": flt(t.tax_amount) if t.charge_type == "Actual" else 0,
				"add_deduct_tax": t.get("add_deduct_tax") or "Add",
				"cost_center": t.cost_center,
			}
		)
	if skipped:
		frappe.msgprint(
			_("Template rows {0} use a charge type that is not supported here and were skipped.").format(
				", ".join(str(i) for i in skipped)
			),
			indicator="orange",
		)
	return rows


@frappe.whitelist()
def get_company_defaults(company):
	if not company:
		return {}
	return frappe.get_cached_value(
		"Company", company, ["default_cash_account", "cost_center", "default_currency"], as_dict=True
	)
