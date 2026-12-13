import frappe
from frappe import _

DEFAULT_VENDOR = "Miscellaneous"


def after_install():
	setup()


def after_migrate():
	setup()


def setup():
	create_default_vendor()
	create_default_settings()
	fix_desktop_icon()
	frappe.clear_cache()


def create_default_vendor():
	"""Every expense needs a vendor, so a ready 'Miscellaneous' vendor is always there."""
	if frappe.db.exists("Expense Vendor", DEFAULT_VENDOR):
		return
	try:
		doc = frappe.new_doc("Expense Vendor")
		doc.vendor_name = DEFAULT_VENDOR
		doc.vendor_category = "General"
		doc.notes = _("Default vendor for small / walk-in expenses.")
		doc.flags.ignore_permissions = True
		doc.insert()
	except Exception:
		frappe.log_error(title="Green Expense: default vendor")


def create_default_settings():
	"""First install only: save Expense Settings with safe defaults (photo optional, approval off)."""
	if frappe.db.get_singles_dict("Expense Settings"):
		return
	try:
		doc = frappe.get_single("Expense Settings")
		doc.require_attachment = 0
		doc.attachment_min_amount = 0
		doc.enable_approval = 0
		doc.approval_limit = 5000
		doc.approver_role = "Accounts Manager"
		doc.enable_budget_check = 1
		doc.budget_action = "Warn"
		doc.flags.ignore_permissions = True
		doc.save()
	except Exception:
		frappe.log_error(title="Green Expense: default settings")


def fix_desktop_icon():
	"""v16 only: make sure the Green Expenses desktop tile uses our own icon files."""
	try:
		if not frappe.db.table_exists("Desktop Icon"):
			return
		for name in frappe.get_all("Desktop Icon", filters={"label": "Green Expenses", "icon_type": "Link"}, pluck="name"):
			values = frappe.db.get_value("Desktop Icon", name, ["app", "icon"], as_dict=True)
			if values and (values.app != "green_expense" or values.icon != "green-expense"):
				frappe.db.set_value(
					"Desktop Icon", name, {"app": "green_expense", "icon": "green-expense"}, update_modified=False
				)
		try:
			frappe.cache.delete_key("desktop_icons")
		except Exception:
			pass
	except Exception:
		frappe.log_error(title="Green Expense: desktop icon")


def before_uninstall():
	# Journal Entries created by this app stay in the books (native ERPNext data).
	frappe.clear_cache()
