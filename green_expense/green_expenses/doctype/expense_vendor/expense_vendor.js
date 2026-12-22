// Copyright (c) 2026, Green Digitize and contributors
// For license information, please see license.txt

frappe.ui.form.on("Expense Vendor", {
	refresh(frm) {
		if (!frm.is_new()) {
			frm.add_custom_button(__("Expense Entries"), () => {
				frappe.set_route("List", "Expense Entry", { vendor: frm.doc.name });
			}, __("View"));
			frm.add_custom_button(__("Expense Register"), () => {
				frappe.set_route("query-report", "Expense Register", { vendor: frm.doc.name });
			}, __("View"));
			frm.add_custom_button(__("Add Expense"), () => {
				frappe.new_doc("Expense Entry", { vendor: frm.doc.name });
			});
		}
	},
});
