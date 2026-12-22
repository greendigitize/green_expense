# Copyright (c) 2026, Green Digitize and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class ExpenseSettings(Document):
	def validate(self):
		if self.enable_approval:
			if flt(self.approval_limit) < 0:
				frappe.throw(_("Approval Limit cannot be negative"))
			if not self.approver_role:
				self.approver_role = "Accounts Manager"
		if flt(self.attachment_min_amount) < 0:
			frappe.throw(_("Amount cannot be negative"))


def get_settings():
	"""Cached Expense Settings, safe before the single record exists."""
	try:
		return frappe.get_cached_doc("Expense Settings")
	except Exception:
		return frappe._dict(
			require_attachment=0, attachment_min_amount=0, enable_approval=0, approval_limit=5000,
			approver_role="Accounts Manager", enable_budget_check=1, budget_action="Warn",
		)
