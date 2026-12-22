import frappe

app_name = "green_expense"
app_title = "Green Expense"
app_publisher = "Green Digitize"
app_description = "Simple, native-style Expense management for ERPNext v15 / v16"
app_email = "greendigitize@gmail.com"
app_license = "mit"
app_icon = "green-expense"
app_color = "#2E9E5B"

required_apps = ["erpnext"]

# ------------------------------------------------------------------
# Icon sprite (symbol id: icon-green-expense)
# v15 prefixes "/assets/" itself, v16 expects the full asset path.
# ------------------------------------------------------------------
try:
	_frappe_major = int(str(frappe.__version__).split(".")[0])
except Exception:
	_frappe_major = 15

if _frappe_major >= 16:
	app_include_icons = ["/assets/green_expense/icons/green_expense_icons.svg"]
else:
	app_include_icons = ["green_expense/icons/green_expense_icons.svg"]

# Keeps the Green Expenses workspace (chart / cards / counts) live after changes
app_include_js = [
	"/assets/green_expense/js/green_expense_live.js",
	"/assets/green_expense/js/green_home.js?v=20261214",
]
# Arabic marquee on the Home page (shared with the other Green Digitize apps, only one plays)
app_include_css = ["/assets/green_expense/css/green_home.css?v=20261214"]

# ------------------------------------------------------------------
# Install / migrate
# ------------------------------------------------------------------
after_install = "green_expense.install.after_install"
after_migrate = "green_expense.install.after_migrate"
before_uninstall = "green_expense.install.before_uninstall"

# ------------------------------------------------------------------
# Chart of Accounts <-> Expense Head sync
# ------------------------------------------------------------------
doc_events = {
	"Account": {
		"after_insert": "green_expense.green_expenses.doctype.expense_head.expense_head.on_account_change",
		"on_update": "green_expense.green_expenses.doctype.expense_head.expense_head.on_account_change",
		"on_trash": "green_expense.green_expenses.doctype.expense_head.expense_head.on_account_trash",
	},
	# a new company gets its Chart of Accounts in Company.on_update: list its heads right after
	"Company": {
		"on_update": "green_expense.green_expenses.doctype.expense_head.expense_head.on_company_update",
	},
}

# ------------------------------------------------------------------
# Global search
# ------------------------------------------------------------------
global_search_doctypes = {
	"Default": [
		{"doctype": "Expense Entry", "index": 30},
		{"doctype": "Expense Vendor", "index": 31},
		{"doctype": "Expense Head", "index": 32},
	]
}
