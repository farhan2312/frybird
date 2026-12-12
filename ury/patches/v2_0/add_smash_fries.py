import frappe

CODE = "SIDE-SMASH"


def execute():
	# Smash Fries, AED 25, listed right after Cheese Fries, with the same spice add-ons as the other fries.
	from ury.setup.frybird_store import BRANCH, IMG, MENU_ITEMS, OLD_BRANCH, PLATFORMS, addons_for
	from ury.setup.aggregators import setup_delivery_platforms

	branch = next((b for b in (BRANCH, OLD_BRANCH) if frappe.db.exists("URY Restaurant", {"branch": b})), None)
	if not branch:
		return
	menu = frappe.get_doc("URY Menu", frappe.db.get_value("URY Restaurant", {"branch": branch}, "active_menu"))
	_, name, course, group, price, desc, img = next(i for i in MENU_ITEMS if i[0] == CODE)

	if not frappe.db.exists("Item", CODE):
		frappe.get_doc({"doctype": "Item", "item_code": CODE, "item_name": name, "item_group": group, "description": desc or name,
						"is_stock_item": 0, "is_sales_item": 1, "stock_uom": "Nos", "image": f"{IMG}{img}.jpg"}).insert(ignore_permissions=True)

	item = frappe.get_doc("Item", CODE)
	have = {a.item for a in item.custom_pos_add_on_items}
	missing = [c for c in addons_for(CODE) if c not in have and frappe.db.exists("Item", c)]
	if missing:
		for c in missing:
			item.append("custom_pos_add_on_items", {"item": c})
		item.save(ignore_permissions=True)

	rows = list(menu.items)
	if any(r.item == CODE for r in rows):
		return
	anchor = next((i for i, r in enumerate(rows) if r.item == "SIDE-CHEESE"), None)
	if anchor is None:
		anchor = max((i for i, r in enumerate(rows) if r.course == course), default=len(rows) - 1)
	rows.insert(anchor + 1, frappe._dict(item=CODE, item_name=name, rate=price, course=course))
	menu.set("items", [])
	for r in rows:
		menu.append("items", {"item": r.item, "item_name": r.item_name, "rate": r.rate, "course": r.course,
							  "special_dish": r.get("special_dish") or 0, "disabled": r.get("disabled") or 0})
	menu.save(ignore_permissions=True)  # also rebuilds the menu's selling price list
	setup_delivery_platforms(branch, platforms=[(n, markup) for n, markup, _ in PLATFORMS])
