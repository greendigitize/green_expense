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

	// Show the module as plain "Expenses" in the desk (sidebar, dock, titles),
	// like the native ERPNext modules. Internally it stays "Green Expenses" so it
	// never clashes with HRMS (which owns a module called "Expenses" on v16).
	const SHOWN = "Expenses";
	let relabel_timer = null;

	function relabel() {
		relabel_timer = null;
		const root = document.body;
		if (!root) return;
		const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
			acceptNode(node) {
				if (!node.nodeValue || node.nodeValue.trim() !== WORKSPACE) return NodeFilter.FILTER_REJECT;
				const el = node.parentElement;
				if (!el || el.closest("input, textarea, [contenteditable='true'], .ql-editor, pre, code")) {
					return NodeFilter.FILTER_REJECT;
				}
				return NodeFilter.FILTER_ACCEPT;
			},
		});
		const nodes = [];
		while (walker.nextNode()) nodes.push(walker.currentNode);
		nodes.forEach((node) => (node.nodeValue = node.nodeValue.replace(WORKSPACE, SHOWN)));
		if (document.title && document.title.indexOf(WORKSPACE) === 0) {
			document.title = document.title.replace(WORKSPACE, SHOWN);
		}
	}

	function schedule_relabel() {
		if (!relabel_timer) relabel_timer = setTimeout(relabel, 60);
	}

	function watch_labels() {
		if (!document.body) return setTimeout(watch_labels, 200);
		new MutationObserver(schedule_relabel).observe(document.body, {
			childList: true,
			subtree: true,
			characterData: true,
		});
		schedule_relabel();
	}
	watch_labels();

	if (!bind()) {
		const timer = setInterval(() => bind() && clearInterval(timer), 500);
	}
})();
