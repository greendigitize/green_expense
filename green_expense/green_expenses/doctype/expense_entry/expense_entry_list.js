// Copyright (c) 2026, Green Digitize and contributors
// For license information, please see license.txt

frappe.listview_settings["Expense Entry"] = {
	add_fields: ["approval_status", "grand_total", "currency", "docstatus"],
	get_indicator(doc) {
		if (doc.docstatus === 0) {
			if (doc.approval_status === "Pending Approval") {
				return [__("Pending Approval"), "orange", "approval_status,=,Pending Approval"];
			}
			if (doc.approval_status === "Approved") {
				return [__("Approved"), "green", "approval_status,=,Approved"];
			}
			if (doc.approval_status === "Rejected") {
				return [__("Rejected"), "red", "approval_status,=,Rejected"];
			}
			return [__("Draft"), "red", "docstatus,=,0"];
		}
		if (doc.docstatus === 1) return [__("Submitted"), "blue", "docstatus,=,1"];
		if (doc.docstatus === 2) return [__("Cancelled"), "red", "docstatus,=,2"];
	},
};
