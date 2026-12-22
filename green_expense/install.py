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
	create_footer_block()
	sync_expense_heads()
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


def sync_expense_heads():
	"""List every Indirect Expenses ledger of every company as an Expense Head."""
	try:
		from green_expense.green_expenses.doctype.expense_head.expense_head import sync_all_companies

		sync_all_companies()
	except Exception:
		frappe.log_error(title="Green Expense: sync expense heads")


FOOTER_BLOCK = "Green Expense Footer"
FOOTER_HTML = """<div class="gd-foot">
	<div class="gd-line"></div>
	<div class="gd-row">
		<span>Contact: <a href="mailto:greendigitize@gmail.com">greendigitize@gmail.com</a> by <b>HAFIZ SAQIB</b></span>
		<span class="gd-made">Made with 💝 from Pakistan</span>
	</div>
</div>
"""
FOOTER_CSS = """.gd-foot { margin-top: 16px; padding: 10px 0 2px; font-family: inherit; }
.gd-line { height: 1px; margin-bottom: 10px; background: linear-gradient(90deg, rgba(201,162,39,0), rgba(201,162,39,.85), rgba(201,162,39,0)); }
.gd-row { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px; margin-top: 7px; font-size: 11px; color: #15803d; letter-spacing: .2px; }
.gd-row a { color: #15803d; font-weight: 600; text-decoration: none; }
.gd-row a:hover { text-decoration: underline; }
.gd-made { font-weight: 600; }
"""


def create_footer_block():
	"""Contact line at the bottom of the Expenses workspace (the Arabic marquee lives on the Home page)."""
	try:
		if frappe.db.exists("Custom HTML Block", FOOTER_BLOCK):
			doc = frappe.get_doc("Custom HTML Block", FOOTER_BLOCK)
		else:
			doc = frappe.new_doc("Custom HTML Block")
			doc.name = FOOTER_BLOCK
		doc.html = FOOTER_HTML
		doc.style = FOOTER_CSS
		doc.script = ""
		doc.private = 0
		doc.flags.ignore_permissions = True
		if doc.is_new():
			doc.insert(set_name=FOOTER_BLOCK)
		else:
			doc.save()
	except Exception:
		frappe.log_error(title="Green Expense: footer block")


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
	frappe.delete_doc("Custom HTML Block", FOOTER_BLOCK, ignore_missing=True, force=True)
	frappe.clear_cache()
