// Copyright (c) 2026, Green Digitize and contributors
// For license information, please see license.txt

frappe.query_reports["Expense Register"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
			reqd: 1,
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.add_months(frappe.datetime.get_today(), -1),
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
		},
		{
			fieldname: "vendor",
			label: __("Vendor"),
			fieldtype: "Link",
			options: "Expense Vendor",
		},
		{
			fieldname: "expense_head",
			label: __("Expense Head"),
			fieldtype: "Link",
			options: "Expense Head",
			get_query: () => ({
				filters: { company: frappe.query_report.get_filter_value("company") },
			}),
		},
		{
			fieldname: "bill_no",
			label: __("Bill No"),
			fieldtype: "Data",
		},
		{
			fieldname: "paid_from",
			label: __("Paid From"),
			fieldtype: "Link",
			options: "Account",
			get_query: () => ({
				filters: {
					company: frappe.query_report.get_filter_value("company"),
					account_type: ["in", ["Cash", "Bank"]],
					is_group: 0,
				},
			}),
		},
		{
			fieldname: "added_by",
			label: __("Added By"),
			fieldtype: "Link",
			options: "User",
		},
		{
			fieldname: "cost_center",
			label: __("Cost Center"),
			fieldtype: "Link",
			options: "Cost Center",
			get_query: () => ({
				filters: { company: frappe.query_report.get_filter_value("company") },
			}),
		},
		{
			fieldname: "include_draft",
			label: __("Include Draft"),
			fieldtype: "Check",
			default: 0,
		},
	],
};
