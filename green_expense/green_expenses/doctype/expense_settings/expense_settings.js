// Copyright (c) 2026, Green Digitize and contributors
// For license information, please see license.txt

frappe.ui.form.on("Expense Settings", {
	refresh(frm) {
		frm.set_intro(
			__("These options apply to every Expense Entry. Only System Manager / Accounts Manager can change them."),
			"blue"
		);
	},
});
