// Copyright (c) 2026, Green Digitize and contributors
// For license information, please see license.txt

frappe.query_reports["Expense Summary"] = {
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
			default: frappe.datetime.year_start(),
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
		},
		{
			fieldname: "group_by",
			label: __("Group By"),
			fieldtype: "Select",
			options: ["Expense Head", "Vendor", "Account", "Paid From", "Added By", "Cost Center", "Month"],
			default: "Expense Head",
			reqd: 1,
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
			fieldname: "added_by",
			label: __("Added By"),
			fieldtype: "Link",
			options: "User",
		},
		{
			fieldname: "include_draft",
			label: __("Include Draft"),
			fieldtype: "Check",
			default: 0,
		},
	],
};
