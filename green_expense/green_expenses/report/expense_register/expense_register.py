# Copyright (c) 2026, Green Digitize and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{"label": _("Date"), "fieldname": "posting_date", "fieldtype": "Date", "width": 100},
		{"label": _("Expense Entry"), "fieldname": "name", "fieldtype": "Link", "options": "Expense Entry", "width": 150},
		{"label": _("Vendor"), "fieldname": "vendor", "fieldtype": "Link", "options": "Expense Vendor", "width": 160},
		{"label": _("Bill No"), "fieldname": "bill_no", "fieldtype": "Data", "width": 110},
		{"label": _("Bill Date"), "fieldname": "bill_date", "fieldtype": "Date", "width": 95},
		{"label": _("Expense Head"), "fieldname": "expense_head", "fieldtype": "Link", "options": "Expense Head", "width": 170},
		{"label": _("Account"), "fieldname": "expense_account", "fieldtype": "Link", "options": "Account", "width": 180},
		{"label": _("Description"), "fieldname": "description", "fieldtype": "Data", "width": 180},
		{"label": _("Net Amount"), "fieldname": "net_amount", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Tax"), "fieldname": "tax", "fieldtype": "Currency", "options": "currency", "width": 100},
		{"label": _("Total"), "fieldname": "line_total", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Paid From"), "fieldname": "paid_from", "fieldtype": "Link", "options": "Account", "width": 150},
		{"label": _("Cost Center"), "fieldname": "cost_center", "fieldtype": "Link", "options": "Cost Center", "width": 130},
		{"label": _("Added By"), "fieldname": "added_by", "fieldtype": "Link", "options": "User", "width": 150},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 80},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]


def get_conditions(filters):
	conditions = ["ee.docstatus < 2" if filters.get("include_draft") else "ee.docstatus = 1"]
	values = {}
	mapping = {
		"company": "ee.company = %(company)s",
		"from_date": "ee.posting_date >= %(from_date)s",
		"to_date": "ee.posting_date <= %(to_date)s",
		"vendor": "ee.vendor = %(vendor)s",
		"expense_head": "eei.expense_head = %(expense_head)s",
		"paid_from": "ee.paid_from = %(paid_from)s",
		"added_by": "ee.added_by = %(added_by)s",
		"cost_center": "eei.cost_center = %(cost_center)s",
	}
	for key, cond in mapping.items():
		if filters.get(key):
			conditions.append(cond)
			values[key] = filters.get(key)
	if filters.get("bill_no"):
		conditions.append("ee.bill_no like %(bill_no)s")
		values["bill_no"] = f"%{filters.get('bill_no').strip()}%"
	return " and ".join(conditions), values


def get_data(filters):
	conditions, values = get_conditions(filters)
	rows = frappe.db.sql(
		f"""
		select
			ee.name, ee.posting_date, ee.vendor, ee.bill_no, ee.bill_date, ee.paid_from,
			ee.added_by, ee.currency, ee.docstatus, ee.net_total, ee.total_taxes_added,
			ee.total_taxes_deducted,
			eei.expense_head, eei.expense_account, eei.description, eei.net_amount,
			eei.cost_center
		from `tabExpense Entry` ee
		inner join `tabExpense Entry Item` eei on eei.parent = ee.name and eei.parenttype = 'Expense Entry'
		where {conditions}
		order by ee.posting_date desc, ee.name desc, eei.idx asc
		""",
		values,
		as_dict=True,
	)

	for r in rows:
		tax_total = flt(r.total_taxes_added) - flt(r.total_taxes_deducted)
		share = flt(r.net_amount) / flt(r.net_total) if flt(r.net_total) else 0
		r.tax = flt(tax_total * share, 2)
		r.line_total = flt(r.net_amount) + r.tax
		r.status = _("Submitted") if r.docstatus == 1 else _("Draft")
	return rows
