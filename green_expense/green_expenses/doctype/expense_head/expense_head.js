// Copyright (c) 2026, Green Digitize and contributors
// For license information, please see license.txt

frappe.ui.form.on("Expense Head", {
	setup(frm) {
		frm.set_query("parent_account", () => ({
			filters: { company: frm.doc.company, root_type: "Expense", is_group: 1 },
		}));
		frm.set_query("account", () => ({
			filters: { company: frm.doc.company, root_type: "Expense", is_group: 0, disabled: 0 },
		}));
	},

	onload(frm) {
		if (frm.is_new() && !frm.doc.company) {
			frm.set_value("company", frappe.defaults.get_user_default("Company"));
		}
	},

	refresh(frm) {
		if (!frm.is_new() && frm.doc.monthly_budget) {
			frappe.call({
				method: "green_expense.green_expenses.doctype.expense_entry.expense_entry.get_head_budget_status",
				args: { head: frm.doc.name },
				callback(r) {
					const d = r.message || {};
					if (!d.budget) return;
					const fmt = (v) => format_currency(v, frappe.defaults.get_default("currency"));
					frm.dashboard.add_indicator(__("Spent this month: {0}", [fmt(d.spent)]), "blue");
					frm.dashboard.add_indicator(
						__("Balance: {0}", [fmt(d.balance)]),
						d.balance >= 0 ? "green" : "red"
					);
				},
			});
		}
		if (!frm.is_new()) {
			frm.add_custom_button(__("Expense Entries"), () => {
				frappe.set_route("List", "Expense Entry", {
					expense_heads: ["like", `%${frm.doc.name}%`],
				});
			}, __("View"));
			frm.add_custom_button(__("Expense Register"), () => {
				frappe.set_route("query-report", "Expense Register", {
					company: frm.doc.company,
					expense_head: frm.doc.name,
				});
			}, __("View"));
			if (frm.doc.account) {
				frm.add_custom_button(__("General Ledger"), () => {
					frappe.set_route("query-report", "General Ledger", {
						company: frm.doc.company,
						account: [frm.doc.account],
						from_date: frappe.datetime.add_months(frappe.datetime.get_today(), -12),
						to_date: frappe.datetime.get_today(),
					});
				}, __("View"));
			}
		}
	},

	company(frm) {
		frm.set_value("parent_account", "");
		frm.set_value("account", "");
	},
});
