// Copyright (c) 2026, Green Digitize and contributors
// For license information, please see license.txt

frappe.ui.form.on("Expense Entry", {
	setup(frm) {
		frm.set_query("paid_from", () => ({
			filters: {
				company: frm.doc.company,
				account_type: ["in", ["Cash", "Bank"]],
				is_group: 0,
				disabled: 0,
			},
		}));
		frm.set_query("cost_center", () => ({
			filters: { company: frm.doc.company, is_group: 0 },
		}));
		frm.set_query("vendor", () => ({ filters: { disabled: 0 } }));
		frm.set_query("taxes_and_charges", () => ({
			filters: { company: frm.doc.company, disabled: 0 },
		}));
		frm.set_query("expense_head", "items", () => ({
			filters: { company: frm.doc.company, disabled: 0 },
		}));
		frm.set_query("cost_center", "items", () => ({
			filters: { company: frm.doc.company, is_group: 0 },
		}));
		frm.set_query("project", "items", () => ({
			filters: { company: frm.doc.company },
		}));
		frm.set_query("account_head", "taxes", () => ({
			filters: { company: frm.doc.company, is_group: 0, disabled: 0 },
		}));
		frm.set_query("cost_center", "taxes", () => ({
			filters: { company: frm.doc.company, is_group: 0 },
		}));
	},

	onload(frm) {
		if (frm.is_new()) {
			if (!frm.doc.company) {
				frm.set_value("company", frappe.defaults.get_user_default("Company"));
			} else {
				green_expense.set_company_defaults(frm);
			}
			if (!frm.doc.added_by) frm.set_value("added_by", frappe.session.user);
		}
	},

	refresh(frm) {
		green_expense.setup_approval(frm);
		if (frm.doc.docstatus === 1 && frm.doc.journal_entry) {
			frm.add_custom_button(__("Journal Entry"), () => {
				frappe.set_route("Form", "Journal Entry", frm.doc.journal_entry);
			}, __("View"));
			frm.add_custom_button(__("Accounting Ledger"), () => {
				frappe.route_options = {
					voucher_no: frm.doc.journal_entry,
					from_date: frm.doc.posting_date,
					to_date: frm.doc.posting_date,
					company: frm.doc.company,
					group_by: "Group by Voucher (Consolidated)",
				};
				frappe.set_route("query-report", "General Ledger");
			}, __("View"));
		}
		if (!frm.is_new()) {
			frm.add_custom_button(__("Vendor Expenses"), () => {
				frappe.set_route("query-report", "Expense Register", {
					company: frm.doc.company,
					vendor: frm.doc.vendor,
				});
			}, __("View"));
		}
	},

	paid_from(frm) {
		if (!frm.doc.paid_from) return;
		frappe.db.get_value("Account", frm.doc.paid_from, "account_type").then((r) => {
			frm.set_value("paid_from_type", (r.message || {}).account_type || "");
			if ((r.message || {}).account_type === "Bank" && !frm.doc.reference_date) {
				frm.set_value("reference_date", frm.doc.posting_date);
			}
		});
	},

	company(frm) {
		green_expense.set_company_defaults(frm, true);
		frm.set_value("taxes_and_charges", "");
	},

	taxes_and_charges(frm) {
		if (!frm.doc.taxes_and_charges) return;
		frappe.call({
			method: "green_expense.green_expenses.doctype.expense_entry.expense_entry.get_taxes_from_template",
			args: { template: frm.doc.taxes_and_charges, company: frm.doc.company },
			callback(r) {
				frm.clear_table("taxes");
				(r.message || []).forEach((t) => frm.add_child("taxes", t));
				green_expense.calculate(frm);
			},
		});
	},

	tax_inclusive(frm) {
		green_expense.calculate(frm);
	},

	items_remove(frm) {
		green_expense.calculate(frm);
	},

	taxes_remove(frm) {
		green_expense.calculate(frm);
	},
});

frappe.ui.form.on("Expense Entry Item", {
	amount(frm) {
		green_expense.calculate(frm);
	},
	expense_head(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (!row.expense_head) {
			frappe.model.set_value(cdt, cdn, "expense_account", "");
			return;
		}
		frappe.db
			.get_value("Expense Head", row.expense_head, ["expense_head_name", "account"])
			.then((r) => {
				const d = r.message || {};
				frappe.model.set_value(cdt, cdn, "expense_account", d.account || "");
				if (!row.description && d.expense_head_name) {
					frappe.model.set_value(cdt, cdn, "description", d.expense_head_name);
				}
			});
		green_expense.show_budget(frm, row.expense_head);
	},
});

frappe.ui.form.on("Expense Entry Tax", {
	charge_type(frm) {
		green_expense.calculate(frm);
	},
	rate(frm) {
		green_expense.calculate(frm);
	},
	tax_amount(frm) {
		green_expense.calculate(frm);
	},
	add_deduct_tax(frm) {
		green_expense.calculate(frm);
	},
	account_head(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (row.account_head && !row.description) {
			frappe.model.set_value(cdt, cdn, "description", row.account_head);
		}
	},
});

frappe.provide("green_expense");

green_expense.setup_approval = function (frm) {
	if (frm.is_new()) return;
	frappe.call({
		method: "green_expense.green_expenses.doctype.expense_entry.expense_entry.get_ui_settings",
		callback(r) {
			const s = r.message || {};
			const fmt = (v) => format_currency(v, frm.doc.currency);

			if (frm.doc.docstatus === 0) {
				if (frm.doc.approval_status === "Pending Approval") {
					frm.set_intro(
						__("Grand Total is above {0}. Waiting for approval by {1}.", [
							fmt(s.approval_limit),
							s.approver_role,
						]),
						"orange"
					);
				} else if (frm.doc.approval_status === "Approved") {
					frm.set_intro(__("Approved by {0}. You can Submit now.", [frm.doc.approved_by]), "green");
				} else if (frm.doc.approval_status === "Rejected") {
					frm.set_intro(
						__("Rejected: {0}. Edit and Save to send again for approval.", [
							frm.doc.approval_remarks || "",
						]),
						"red"
					);
				}

				if (s.require_attachment && !frm.doc.bill_attachment &&
					(!s.attachment_min_amount || flt(frm.doc.grand_total) > s.attachment_min_amount)) {
					frm.dashboard.set_headline_alert(
						__("Bill / Receipt photo is required before Submit."),
						"yellow"
					);
				}

				if (s.is_approver && ["Pending Approval", "Rejected"].includes(frm.doc.approval_status)) {
					frm.add_custom_button(__("Approve"), () => green_expense.set_approval(frm, "Approve"), __("Approval"));
				}
				if (s.is_approver && ["Pending Approval", "Approved"].includes(frm.doc.approval_status)) {
					frm.add_custom_button(__("Reject"), () => green_expense.set_approval(frm, "Reject"), __("Approval"));
				}
			}
		},
	});
};

green_expense.set_approval = function (frm, action) {
	const go = (remarks) =>
		frappe.call({
			method: "green_expense.green_expenses.doctype.expense_entry.expense_entry.set_approval",
			args: { name: frm.doc.name, action, remarks },
			freeze: true,
			callback() {
				frappe.show_alert({
					message: action === "Approve" ? __("Approved") : __("Rejected"),
					indicator: action === "Approve" ? "green" : "red",
				});
				frm.reload_doc();
			},
		});
	if (frm.is_dirty()) {
		frappe.msgprint(__("Please save the entry first."));
		return;
	}
	frappe.prompt(
		{
			fieldname: "remarks",
			fieldtype: "Small Text",
			label: action === "Approve" ? __("Remarks (optional)") : __("Reason for rejection"),
			reqd: action === "Reject" ? 1 : 0,
		},
		(v) => go(v.remarks),
		action === "Approve" ? __("Approve Expense") : __("Reject Expense"),
		action === "Approve" ? __("Approve") : __("Reject")
	);
};

green_expense.show_budget = function (frm, head) {
	if (!head) return;
	frappe.call({
		method: "green_expense.green_expenses.doctype.expense_entry.expense_entry.get_head_budget_status",
		args: { head, posting_date: frm.doc.posting_date },
		callback(r) {
			const d = r.message || {};
			if (!d.budget) return;
			const fmt = (v) => format_currency(v, frm.doc.currency);
			frappe.show_alert(
				{
					message: __("{0}: budget {1}, spent this month {2}, balance {3}", [
						head,
						fmt(d.budget),
						fmt(d.spent),
						fmt(d.balance),
					]),
					indicator: d.balance > 0 ? "blue" : "red",
				},
				7
			);
		},
	});
};

green_expense.set_company_defaults = function (frm, overwrite) {
	if (!frm.doc.company) return;
	frappe.call({
		method: "green_expense.green_expenses.doctype.expense_entry.expense_entry.get_company_defaults",
		args: { company: frm.doc.company },
		callback(r) {
			const d = r.message || {};
			if (d.default_cash_account && (overwrite || !frm.doc.paid_from)) {
				frm.set_value("paid_from", d.default_cash_account);
			}
			if (d.cost_center && (overwrite || !frm.doc.cost_center)) {
				frm.set_value("cost_center", d.cost_center);
			}
			if (d.default_currency) frm.set_value("currency", d.default_currency);
		},
	});
};

// Mirror of the server calculation (server recalculates on save)
green_expense.calculate = function (frm) {
	const prec = precision("grand_total") || 2;
	const round = (v) => flt(v, prec);
	const items = frm.doc.items || [];
	const taxes = frm.doc.taxes || [];

	const total = round(items.reduce((s, d) => s + flt(d.amount), 0));

	let inclusive_rate = 0;
	if (cint(frm.doc.tax_inclusive)) {
		taxes.forEach((t) => {
			if (t.charge_type === "On Net Total" && t.add_deduct_tax !== "Deduct") {
				inclusive_rate += flt(t.rate);
			}
		});
	}
	const net_total = inclusive_rate ? round(total / (1 + inclusive_rate / 100)) : total;

	let running = 0;
	items.forEach((row, i) => {
		if (i === items.length - 1) {
			row.net_amount = round(net_total - running);
		} else {
			row.net_amount = total ? round((flt(row.amount) * net_total) / total) : 0;
			running += row.net_amount;
		}
	});

	let added = 0,
		deducted = 0;
	const inclusive_rows = [];
	taxes.forEach((t) => {
		if (t.charge_type === "On Net Total") {
			t.tax_amount = round((net_total * flt(t.rate)) / 100);
			if (cint(frm.doc.tax_inclusive) && t.add_deduct_tax !== "Deduct") inclusive_rows.push(t);
		} else {
			t.tax_amount = round(t.tax_amount);
		}
		if (t.add_deduct_tax === "Deduct") deducted += flt(t.tax_amount);
		else added += flt(t.tax_amount);
	});

	if (inclusive_rows.length) {
		const inc_sum = inclusive_rows.reduce((s, t) => s + flt(t.tax_amount), 0);
		const diff = round(total - net_total - inc_sum);
		if (diff) {
			const last = inclusive_rows[inclusive_rows.length - 1];
			last.tax_amount = round(last.tax_amount + diff);
			added = round(added + diff);
		}
	}

	frm.doc.total = total;
	frm.doc.net_total = net_total;
	frm.doc.total_taxes_added = round(added);
	frm.doc.total_taxes_deducted = round(deducted);
	frm.doc.grand_total = round(net_total + added - deducted);

	frm.refresh_field("items");
	frm.refresh_field("taxes");
	["total", "net_total", "total_taxes_added", "total_taxes_deducted", "grand_total"].forEach((f) =>
		frm.refresh_field(f)
	);
};
