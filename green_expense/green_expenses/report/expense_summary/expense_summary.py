# Copyright (c) 2026, Green Digitize and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt, getdate

from green_expense.green_expenses.report.expense_register.expense_register import get_data as get_register_data

GROUP_FIELDS = {
	"Expense Head": ("expense_head", "Link", "Expense Head"),
	"Vendor": ("vendor", "Link", "Expense Vendor"),
	"Account": ("expense_account", "Link", "Account"),
	"Paid From": ("paid_from", "Link", "Account"),
	"Added By": ("added_by", "Link", "User"),
	"Cost Center": ("cost_center", "Link", "Cost Center"),
	"Month": ("month", "Data", None),
}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	group_by = filters.get("group_by") or "Expense Head"
	fieldname, fieldtype, options = GROUP_FIELDS.get(group_by, GROUP_FIELDS["Expense Head"])

	rows = get_register_data(filters)
	summary = {}
	for r in rows:
		key = getdate(r.posting_date).strftime("%Y-%m") if fieldname == "month" else (r.get(fieldname) or _("Not Set"))
		s = summary.setdefault(
			key, frappe._dict(group=key, entries=set(), net_amount=0.0, tax=0.0, total=0.0, currency=r.currency)
		)
		s.entries.add(r.name)
		s.net_amount += flt(r.net_amount)
		s.tax += flt(r.tax)
		s.total += flt(r.line_total)

	data = []
	for s in summary.values():
		s.entries = len(s.entries)
		data.append(s)
	data.sort(key=lambda d: d.group if fieldname == "month" else -d.total)

	columns = [
		{"label": _(group_by), "fieldname": "group", "fieldtype": fieldtype, "options": options, "width": 220},
		{"label": _("Entries"), "fieldname": "entries", "fieldtype": "Int", "width": 90},
		{"label": _("Net Amount"), "fieldname": "net_amount", "fieldtype": "Currency", "options": "currency", "width": 140},
		{"label": _("Tax"), "fieldname": "tax", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Total"), "fieldname": "total", "fieldtype": "Currency", "options": "currency", "width": 140},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]

	chart = None
	if data:
		top = data if fieldname == "month" else data[:12]
		chart = {
			"data": {
				"labels": [str(d.group) for d in top],
				"datasets": [{"name": _("Total"), "values": [flt(d.total, 2) for d in top]}],
			},
			"type": "line" if fieldname == "month" else "bar",
			"colors": ["#2E9E5B"],
			"fieldtype": "Currency",
		}

	return columns, data, None, chart
