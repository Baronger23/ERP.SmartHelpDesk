import frappe

from smart_helpdesk.schema import ROLES, field


def sync_customer_portal_role():
    """Keep existing portal roles web-only, including roles auto-created by DocType sync.

    Native Role.save re-evaluates user types. Staff retain Desk through their
    other Desk roles; no native document or accounting permission is granted.
    """
    if not frappe.db.exists("Role", "AIS Customer Portal"):
        return False
    role = frappe.get_doc("Role", "AIS Customer Portal")
    if not role.desk_access:
        return False
    role.desk_access = 0
    role.save(ignore_permissions=True)
    return True


def sync():
    """Additive, repeatable migration; never imports demo data or broadens native roles.

    Since the bench-standard refactor, the 28 SHD DocTypes are defined as
    standard DocType JSON in smart_helpdesk/doctype/ (generated from
    schema.py by gen_doctypes.py) and are synced by Frappe itself on
    install/migrate. This hook only keeps what DocType JSON cannot express:
    roles, composite unique constraints, the XOR check constraint, the
    reservation balance index, Custom Fields on native DocTypes and the
    workspace bootstrap.
    """
    frappe.flags.shd_install = True
    try:
        for role in ROLES:
            if not frappe.db.exists("Role", role):
                frappe.get_doc({"doctype": "Role", "role_name": role,
                                "desk_access": int(role != "AIS Customer Portal")}).insert(ignore_permissions=True)
        sync_customer_portal_role()
        if not frappe.db.exists("Module Def", "Smart Helpdesk"):
            frappe.get_doc({"doctype": "Module Def", "module_name": "Smart Helpdesk", "app_name": "smart_helpdesk"}).insert(ignore_permissions=True)
        for name, fields in [
            ("SHD Work Order", ["source", "package_key", "generation_version"]),
            ("SHD PM Occurrence", ["plan", "plan_version", "equipment", "period_key"]),
            ("SHD Compatibility", ["company", "customer", "site", "model", "item"]),
            ("SHD Demand", ["work_order", "item", "warehouse"]),
            ("SHD Agent Step", ["run", "step_id"]),
            ("SHD Agent Checkpoint", ["run", "state_version"]),
            ("SHD Knowledge Generation", ["knowledge", "source_hash", "embedding_model"]),
        ]:
            frappe.db.add_unique(name, fields)
        old_indexes = frappe.db.sql("SHOW INDEX FROM `tabSHD Compatibility` WHERE Key_name='unique_company_model_item'")
        if old_indexes:
            frappe.db.sql_ddl("ALTER TABLE `tabSHD Compatibility` DROP INDEX `unique_company_model_item`")
        frappe.db.add_index("SHD Reservation", ["item", "warehouse", "status"], "shd_reservation_balance")
        constraint = frappe.db.sql("""SELECT CONSTRAINT_NAME FROM information_schema.TABLE_CONSTRAINTS
            WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='tabSHD Work Source' AND CONSTRAINT_NAME='shd_source_xor'""")
        if not constraint:
            frappe.db.sql_ddl("""ALTER TABLE `tabSHD Work Source` ADD CONSTRAINT shd_source_xor CHECK (
                (origin_kind='INCIDENT' AND incident IS NOT NULL AND incident<>'' AND COALESCE(request,'')='' AND COALESCE(pm_occurrence,'')='') OR
                (origin_kind='SERVICE_REQUEST' AND request IS NOT NULL AND request<>'' AND COALESCE(incident,'')='' AND COALESCE(pm_occurrence,'')='') OR
                (origin_kind='PM_OCCURRENCE' AND pm_occurrence IS NOT NULL AND pm_occurrence<>'' AND COALESCE(incident,'')='' AND COALESCE(request,'')=''))""")
        from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
        create_custom_fields({
            "Stock Entry": [dict(field("custom_shd_work_order", "Link", "SHD Work Order"), read_only=1),
                            dict(field("custom_shd_reason", "Small Text"), read_only=1),
                            dict(field("custom_shd_reservation", "Link", "SHD Reservation"), read_only=1)],
            "Material Request": [dict(field("custom_shd_demand", "Link", "SHD Demand"), read_only=1)],
            "Purchase Order": [dict(field("custom_shd_demand", "Link", "SHD Demand"), read_only=1)],
            "Purchase Receipt": [dict(field("custom_shd_demand", "Link", "SHD Demand"), read_only=1)],
            "Stock Reconciliation": [dict(field("custom_shd_work_order", "Link", "SHD Work Order"), read_only=1)],
            "Sales Invoice": [dict(field("custom_shd_work_order", "Link", "SHD Work Order"), read_only=1),
                              dict(field("custom_shd_abandoned", "Check"), read_only=1),
                              dict(field("custom_shd_abandon_reason", "Small Text"), read_only=1),
                              dict(field("custom_shd_invoice_binding"), read_only=1)],
            "Notification Log": [
                {**field("custom_shd_dedup_key", "Data"), "length": 140, "read_only": 1, "hidden": 1},
                {**field("custom_shd_alert_meta", "Code", "JSON"), "read_only": 1, "hidden": 1},
            ],
        })
        frappe.db.add_unique("Notification Log", ["custom_shd_dedup_key"], "shd_notification_dedup_unique")
        # A keeper prepares a scoped draft; native Stock Manager submit authority
        # remains separate and the review hook enforces the exact approval.
        from frappe.permissions import add_permission
        if not frappe.db.exists("Custom DocPerm", {"parent": "Stock Reconciliation", "role": "AIS Warehouse Keeper", "permlevel": 0}):
            name = add_permission("Stock Reconciliation", "AIS Warehouse Keeper")
            permission = frappe.get_doc("Custom DocPerm", name)
            permission.update({"read": 1, "write": 1, "create": 1, "submit": 0, "cancel": 0, "delete": 0})
            permission.save(ignore_permissions=True)
        sync_keeper_stock_settings_read()
        # Client Scripts are no longer created here: the SHD DocTypes are now
        # standard (non-custom) DocTypes, so the doctype_js / doctype_list_js
        # hooks in hooks.py load public/js/operations.js directly. (The old
        # programmatic Client Scripts existed only because Frappe skips
        # doctype_js hooks for custom DocTypes.) Verified on the WSL bench
        # install; see the migration plan in docs/.
        sync_workspace()
        frappe.clear_cache()
    finally:
        frappe.flags.shd_install = False


def _sync_module_links(label, previous_target, page):
    if not frappe.db.exists("Page", page):
        return
    # Frappe stores sidebar links separately from workspace shortcuts.
    for doctype, parenttype, parentfield, kind in (
        ("Workspace Shortcut", "Workspace", "shortcuts", "type"),
        ("Workspace Sidebar Item", "Workspace Sidebar", "items", "link_type"),
    ):
        link = frappe.db.get_value(doctype, {
            "parenttype": parenttype, "parent": "Smart Helpdesk", "parentfield": parentfield,
            "label": label, kind: "DocType", "link_to": previous_target,
        })
        if link:
            frappe.db.set_value(doctype, link, {kind: "Page", "link_to": page})


def sync_module_navigation():
    _sync_module_links("M01 · Khách hàng & hợp đồng", "SHD Agreement", "shd-customers")
    _sync_module_links("M02 · Tiếp nhận & SLA", "SHD Request", "shd-intake")
    _sync_module_links("M03 · Điều phối & tác nghiệp", "SHD Work Order", "shd-dispatch")
    _sync_module_links("M04 · Thiết bị & bảo trì", "SHD PM Occurrence", "shd-maintenance")
    _sync_module_links("M08 · Báo cáo & KPI", "SHD KPI Snapshot", "shd-kpi")
    _sync_module_links("M05 · Kho & vật tư", "SHD Reservation", "shd-materials")
    _sync_module_links("M06 · Mua hàng", "SHD Demand", "shd-purchasing")
    _sync_module_links("M07 · Chi phí & hóa đơn", "SHD Charge", "shd-finance")
    _sync_module_links("M09 · Tri thức kỹ thuật", "SHD Knowledge", "shd-knowledge-catalog")
    _sync_module_links("M10 · Quản trị & kiểm soát", "SHD Access Grant", "shd-administration")
    sync_desk_sidebar()


def sync_desk_sidebar():
    if not frappe.db.exists("Page", "shd-home") or not frappe.db.exists("Workspace Sidebar", "Smart Helpdesk"):
        return
    sidebar = frappe.get_doc("Workspace Sidebar", "Smart Helpdesk")
    legacy = {
        ("Vật tư & giữ chỗ", "shd-materials"),
        ("Nhu cầu & mua hàng", "shd-purchasing"),
        ("Đối soát & công nợ", "shd-finance"),
        ("Catalog tri thức", "shd-knowledge-catalog"),
    }
    changed = False
    for row in list(sidebar.items):
        if (row.label, row.link_to) in legacy and row.link_type == "Page":
            sidebar.remove(row)
            changed = True
        elif row.label in ("Home", "Trang chủ") and row.link_to in ("Smart Helpdesk", "shd-home"):
            if (row.label, row.link_type, row.link_to) != ("Trang chủ", "Page", "shd-home"):
                row.update({"label": "Trang chủ", "link_type": "Page", "link_to": "shd-home"})
                changed = True
    if changed:
        sidebar.save(ignore_permissions=True)


def sync_application_page_roles():
    """Standard Page JSON is the maintained module policy for install and upgrade."""
    import json
    from pathlib import Path
    changed = []
    importing = frappe.flags.in_import
    frappe.flags.in_import = True
    try:
        for path in sorted((Path(__file__).parent / "smart_helpdesk" / "page").glob("*/*.json")):
            spec = json.loads(path.read_text())
            if spec.get("doctype") != "Page" or spec.get("module") != "Smart Helpdesk" or not frappe.db.exists("Page", spec["name"]):
                continue
            desired = [row["role"] for row in spec.get("roles", [])]
            if not desired:
                frappe.throw("Application Page must declare explicit roles")
            page = frappe.get_doc("Page", spec["name"])
            if [row.role for row in page.roles] != desired:
                page.set("roles", [{"role": role} for role in desired])
                # This pre-existing standard alias shares a slug with SHD
                # Knowledge. Its route is unchanged; import-equivalent role
                # synchronization must not revalidate that legacy collision.
                if page.name == "shd-knowledge":
                    page.flags.ignore_validate = True
                page.save(ignore_permissions=True)
                changed.append(page.name)
            for name in frappe.get_all("Custom Role", filters={"page": spec["name"]}, pluck="name"):
                custom = frappe.get_doc("Custom Role", name)
                if any(row.role not in desired for row in custom.roles):
                    custom.set("roles", [row for row in custom.roles if row.role in desired])
                    custom.save(ignore_permissions=True)
                    changed.append("Custom Role:" + name)
        return changed
    finally:
        frappe.flags.in_import = importing


def sync_workspace():
    import json
    sync_application_page_roles()
    shortcuts = [
        ("M01 · Khách hàng & hợp đồng", "SHD Agreement"), ("M02 · Tiếp nhận & SLA", "SHD Request"),
        ("M03 · Điều phối & tác nghiệp", "SHD Work Order"), ("M04 · Thiết bị & bảo trì", "SHD PM Occurrence"),
        ("M05 · Kho & vật tư", "SHD Reservation"), ("M06 · Mua hàng", "SHD Demand"),
        ("M07 · Chi phí & hóa đơn", "SHD Charge"), ("M08 · Báo cáo & KPI", "SHD KPI Snapshot"),
        ("M09 · Tri thức kỹ thuật", "SHD Knowledge"), ("M10 · Quản trị & kiểm soát", "SHD Access Grant"),
    ]
    if frappe.db.exists("Workspace", "Smart Helpdesk"):
        sync_delivery_shortcuts()
        sync_module_navigation()
        return  # Preserve user layout customizations on upgrades.
    content = [{"id": "shd-header", "type": "header", "data": {"text": "Smart Helpdesk · Vận hành dịch vụ", "col": 12}}]
    content += [{"id": "shd-" + str(index), "type": "shortcut", "data": {"shortcut_name": label, "col": 4}}
                for index, (label, _) in enumerate(shortcuts)]
    frappe.get_doc({"doctype": "Workspace", "label": "Smart Helpdesk", "title": "Smart Helpdesk",
        "module": "Smart Helpdesk", "public": 1, "icon": "support", "type": "Workspace",
        "content": json.dumps(content, ensure_ascii=False),
        "shortcuts": [{"label": label, "type": "DocType", "link_to": target, "color": "Blue"} for label, target in shortcuts],
        "roles": [{"role": role} for role in ROLES if role != "AIS Customer Portal"]}).insert(ignore_permissions=True)
    sync_delivery_shortcuts()
    sync_module_navigation()


def sync_delivery_shortcuts():
    import json
    workspace = frappe.get_doc("Workspace", "Smart Helpdesk")
    content = json.loads(workspace.content or "[]")
    changed = False
    # Avoid the native SHD Knowledge list route while preserving workspace layout.
    for row in workspace.shortcuts:
        if row.type == "Page" and row.link_to == "shd-knowledge":
            row.link_to = "shd-knowledge-catalog"
            changed = True
    existing = {row.link_to for row in workspace.shortcuts if row.type == "Page"}
    for label, route in (("Vật tư & giữ chỗ", "shd-materials"), ("Nhu cầu & mua hàng", "shd-purchasing"),
                         ("Đối soát & công nợ", "shd-finance"), ("Catalog tri thức", "shd-knowledge-catalog"),
                         ("Tổng quan ca", "shd-case")):
        if route in existing:
            continue
        workspace.append("shortcuts", {"label": label, "type": "Page", "link_to": route, "color": "Blue"})
        content.append({"id": route, "type": "shortcut", "data": {"shortcut_name": label, "col": 3}})
        changed = True
    if changed:
        workspace.content = json.dumps(content, ensure_ascii=False)
        workspace.save(ignore_permissions=True)
    # Frappe 16 stores the Desk navigation separately from workspace shortcuts.
    if frappe.db.exists("Workspace Sidebar", "Smart Helpdesk"):
        sidebar = frappe.get_doc("Workspace Sidebar", "Smart Helpdesk")
        sidebar_changed = False
        if not any(row.link_type == "Page" and row.link_to == "shd-case" for row in sidebar.items):
            sidebar.append("items", {"type": "Link", "label": "Tổng quan ca", "link_type": "Page", "link_to": "shd-case"})
            sidebar_changed = True
        for row in sidebar.items:
            if row.link_type == "Page" and row.link_to == "shd-knowledge":
                row.link_to = "shd-knowledge-catalog"
                sidebar_changed = True
        if sidebar_changed:
            sidebar.save(ignore_permissions=True)


def sync_keeper_stock_settings_read():
    """Let keepers read native stock form settings without administering them.

    ERPNext Stock Entry setup calls client.get_value/get_single_value, both of
    which require Read (Select alone does not work). Custom DocPerm preserves
    existing native rules; no Stock User/Manager or accounting role is granted.
    Only this dedicated role gets one additive level-0, non-owner Read rule.
    """
    from frappe.permissions import add_permission

    filters = {"parent": "Stock Settings", "role": "AIS Warehouse Keeper",
               "permlevel": 0, "if_owner": 0}
    name = frappe.db.get_value("Custom DocPerm", filters, "name")
    if not name:
        name = add_permission("Stock Settings", "AIS Warehouse Keeper", ptype="read")
    permission = frappe.get_doc("Custom DocPerm", name)
    # Custom DocPerm defaults may enable Export even for a Single. Keep the
    # dedicated keeper rule strictly Read-only, including on repeat migration.
    wanted = {right: 0 for right in ("select", "write", "create", "delete",
              "submit", "cancel", "amend", "report", "export", "import",
              "share", "print", "email", "mask")}
    wanted["read"] = 1
    if any(int(permission.get(right) or 0) != value for right, value in wanted.items()):
        permission.update(wanted)
        permission.save(ignore_permissions=True)
    return name
