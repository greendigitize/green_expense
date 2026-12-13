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
app_include_js = ["/assets/green_expense/js/green_expense_live.js"]

# ------------------------------------------------------------------
# Install / migrate
# ------------------------------------------------------------------
after_install = "green_expense.install.after_install"
after_migrate = "green_expense.install.after_migrate"
before_uninstall = "green_expense.install.before_uninstall"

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
