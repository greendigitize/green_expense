// Green Expense: keep the "Green Expenses" workspace (chart, number cards, shortcut counts) live.
// When an Expense Entry is saved / submitted / cancelled / deleted (here or by another user),
// the cached workspace page is dropped and redrawn the next time it is on screen.
(function () {
	const WORKSPACE = "Green Expenses";
	let dirty = false;
	let bound = false;

	function on_workspace() {
		const route = (frappe.get_route && frappe.get_route()) || [];
		if (!route.length || route[0] !== "Workspaces") return false;
		const last = String(route[route.length - 1] || "");
		return last === WORKSPACE || last.toLowerCase() === "green-expenses";
	}

	function redraw() {
		const ws = frappe.workspace;
		if (!ws) return;
		dirty = false;
		try {
			if (ws.pages) delete ws.pages[WORKSPACE];
			// v16 skips show() when the same page is already drawn
			if ("_page" in ws) ws._page = null;
			ws.show();
		} catch (e) {
			console.warn("Green Expense: workspace refresh failed", e);
		}
	}

	function mark_changed() {
		dirty = true;
		if (on_workspace()) setTimeout(redraw, 300);
	}

	function bind() {
		if (bound || !window.frappe || !frappe.router || !frappe.realtime) return false;
		bound = true;

		frappe.realtime.on("green_expense_changed", mark_changed);

		frappe.router.on("change", () => {
			if (dirty && on_workspace()) setTimeout(redraw, 300);
		});

		frappe.ui.form.on("Expense Entry", {
			after_save: mark_changed,
			after_cancel: mark_changed,
			after_delete: mark_changed,
		});
		return true;
	}

	if (!bind()) {
		const timer = setInterval(() => bind() && clearInterval(timer), 500);
	}
})();
