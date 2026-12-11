"""One material plan, independent of custody location and number of visits."""
from decimal import Decimal

import frappe
from frappe.utils import get_datetime

from smart_helpdesk.core import change, create, data, digest, scope

OPEN = ("Held", "Partially consumed")


def plan_key(wo, item, warehouse):
    return digest({"work_order": wo.name, "item": item, "warehouse": warehouse})


def declare_plan(wo, entries):
    if data(wo.material_requirements) != entries and frappe.db.get_value(
        "SHD Reservation", {"work_order": wo.name}, for_update=True,
    ):
        frappe.throw("MATERIAL_PLAN_CUSTODY: Vật tư của gói đã có lịch sử giữ kho, cấp kho hoặc sử dụng. Muốn đổi kế hoạch, cần điều chỉnh phạm vi công việc có phê duyệt.")
    active = set()
    for row in entries:
        key = plan_key(wo, row["item"], row["warehouse"])
        active.add(key)
        existing = frappe.db.get_value("SHD Material Plan Line", {"source_key": key})
        if existing:
            doc = frappe.get_doc("SHD Material Plan Line", existing, for_update=True)
            if Decimal(str(doc.planned_qty)) != Decimal(row["quantity"]) or doc.status != "Active":
                change(doc, "MaterialPlanRevised", {"planned_qty": row["quantity"], "status": "Active"})
        else:
            create("SHD Material Plan Line", {**scope(wo), "work_order": wo.name,
                "item": row["item"], "warehouse": row["warehouse"], "planned_qty": row["quantity"],
                "source_key": key}, "Active")
    for row in frappe.get_all("SHD Material Plan Line", filters={"work_order": wo.name, "status": "Active"},
                              fields=["name", "source_key"]):
        if row.source_key not in active:
            change(frappe.get_doc("SHD Material Plan Line", row.name), "MaterialPlanSuperseded", {"status": "Superseded"})


def find_plan(wo, item, warehouse):
    name = frappe.db.get_value("SHD Material Plan Line", {"source_key": plan_key(wo, item, warehouse), "status": "Active"})
    if name:
        return name
    rows = frappe.get_all("SHD Material Plan Line", filters={"work_order": wo.name, "item": item, "status": "Active"},
                          fields=["name"], limit_page_length=2)
    return rows[0].name if len(rows) == 1 else None


def state(wo, needed_at, *, lock=False):
    """v2 readiness. Legacy rows resolve custody through their source chain."""
    from smart_helpdesk.inventory import bin_balance
    lines = frappe.get_all("SHD Material Plan Line", filters={"work_order": wo.name, "status": "Active"}, fields=["*"])
    if lock:
        lines = frappe.db.sql("SELECT * FROM `tabSHD Material Plan Line` WHERE work_order=%s AND status='Active' ORDER BY name FOR UPDATE",
                              wo.name, as_dict=True)
    if not lines:
        lines = [frappe._dict(name=None, item=r["item"], warehouse=r["warehouse"], planned_qty=r["quantity"])
                 for r in data(wo.material_requirements) or []]
    holds = frappe.get_all("SHD Reservation", filters={"work_order": wo.name}, fields=["*"])
    if lock:
        pairs = {(r.item, r.warehouse) for r in lines} | {(r.item, r.warehouse) for r in holds}
        for item, warehouse in sorted(pairs):
            bin_balance(item, warehouse, wo.company)
        holds = frappe.db.sql("SELECT * FROM `tabSHD Reservation` WHERE work_order=%s ORDER BY name FOR UPDATE",
                              wo.name, as_dict=True)
    by_name = {r.name: r for r in holds}

    def belongs(hold, line):
        if hold.get("plan_line"):
            return hold.plan_line == line.name
        visited = set()
        root = hold
        while root.name not in visited:
            visited.add(root.name)
            parent = root.get("source_reservation") or (data(root.get("details")) or {}).get("source_reservation")
            if not parent:
                return root.item == line.item and root.warehouse == line.warehouse
            root = by_name.get(parent)
            if not root:
                return False
        return False

    uses = frappe.get_all("SHD Material Use", filters={"work_order": wo.name}, fields=["reservation", "quantity"])
    if lock:
        uses = frappe.db.sql("SELECT reservation,quantity FROM `tabSHD Material Use` WHERE work_order=%s ORDER BY name FOR UPDATE",
                             wo.name, as_dict=True)
    output = []
    for line in lines:
        related = [h for h in holds if belongs(h, line)]
        ids = {h.name for h in related}
        used = sum((Decimal(str(u.quantity)) for u in uses if u.reservation in ids), Decimal(0))
        planned = Decimal(str(line.planned_qty))
        remaining = max(Decimal(0), planned - used)
        if wo.status in ("Technically complete", "Customer accepted", "Closed", "Cancelled"):
            remaining = Decimal(0)
        usable = Decimal(0)
        for hold in related:
            wh = frappe.get_doc("Warehouse", hold.warehouse)
            from smart_helpdesk.stock_review import is_frozen
            if hold.status in OPEN and get_datetime(hold.expires_at) > get_datetime(needed_at) and not (
                wh.disabled or wh.is_group or wh.get("is_rejected_warehouse") or wh.company != wo.company
                or is_frozen(hold.item, hold.warehouse)
            ):
                usable += Decimal(str(hold.remaining_qty))
        output.append({"line": line, "holds": related, "planned_qty": planned, "consumed_qty": used,
                       "remaining_required_qty": remaining, "usable_reserved_qty": usable,
                       "shortage_qty": max(Decimal(0), remaining - usable)})
    return output
