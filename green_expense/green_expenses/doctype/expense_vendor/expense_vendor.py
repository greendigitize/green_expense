# Copyright (c) 2026, Green Digitize and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class ExpenseVendor(Document):
	def validate(self):
		self.vendor_name = (self.vendor_name or "").strip()
		if not self.vendor_name:
			frappe.throw(_("Vendor Name is mandatory"))
