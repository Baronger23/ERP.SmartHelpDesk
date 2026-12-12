"""Role, module and assigned-work regressions on the existing synthetic site."""
import uuid
import frappe

from smart_helpdesk import workspace_api, workspaces, tech_api, security
from smart_helpdesk.api import execute
from smart_helpdesk.schema import ROLES

MODULES = {
    "AIS Service Manager": set("M%02d" % n for n in range(1, 11)),
    "AIS Dispatcher": {"M01", "M02", "M03", "M04", "M05", "M06", "M08", "M09"},
    "AIS Warehouse Keeper": {"M05", "M06"}, "AIS Purchasing": {"M06"},
    "AIS Billing Accountant": {"M07", "M08"}, "AIS Knowledge Reviewer": {"M09"},
    "AIS Field Technician": set(), "AIS Customer Portal": set(), "System Manager": {"M10"},
}


def run():
    if frappe.local.site != "shd-test.full-dev.localhost":
        raise RuntimeError("Use the existing synthetic full-demo site without recreating it")
    previous = frappe.session.user
    checks = {}
    transient = []

    def denied(fn):
        try:
            fn()
        except frappe.PermissionError:
            frappe.clear_messages()
            return True
        return False

    def actor(label, roles):
        frappe.set_user("Administrator")
        name = "policy-" + label + "-" + uuid.uuid4().hex[:10] + "@example.invalid"
        frappe.get_doc({"doctype":"User", "email":name, "first_name":"Policy "+label,
            "send_welcome_email":0, "roles":[{"role":role} for role in roles]}).insert(ignore_permissions=True)
        transient.append(name)
        return name

    try:
        frappe.set_user("Administrator")
        actors = [u for u in frappe.get_all("User", filters={"enabled":1}, pluck="name")
                  if set(frappe.get_roles(u)).intersection(ROLES)] + ["Guest"]
        for user in actors:
            frappe.set_user(user)
            roles = set(frappe.get_roles())
            expected = set().union(*(MODULES.get(role,set()) for role in roles))
            actual = {m["id"] for m in workspace_api.modules()}
            checks[user+"-modules"] = actual == expected
            for module_id, _, _, doctype, _, _ in workspace_api.MODULES:
                if module_id not in expected:
                    checks[user+"-deny-"+module_id] = denied(lambda:workspace_api.records(doctype))
            if not expected:
                checks[user+"-ops-bootstrap-denied"] = denied(workspace_api.bootstrap)

        technician = "demo.tech@example.invalid"
        frappe.set_user(technician)
        checks["tech-area-only"] = workspaces.access()=={"customer":False,"tech":True,"ops":False}
        mine = frappe.get_list("SHD Work Order", fields=["name"], limit_page_length=0)
        checks["assigned-work-exists"] = bool(mine)
        for row in mine:
            detail = tech_api.work_detail(row.name)
            checks["detail-"+row.name] = detail["order"]["technician"]==technician and all(
                not ({"unit_cost","cost_rate","valuation_rate","rate"} & set(r)) for r in detail["reservations"]+detail["uses"])
        for doctype in ["User","File","Sales Invoice","SHD Estimate","SHD Access Grant","Stock Entry"]:
            checks["tech-source-denied-"+doctype] = denied(lambda:tech_api.source(doctype,"unavailable"))

        frappe.set_user("Administrator")
        company = frappe.db.get_value("SHD Work Order",mine[0].name,"company")
        other = next(row for row in frappe.get_all("SHD Work Order",filters={"company":company},
            fields=["name","technician"]) if row.technician!=technician)
        equipment = frappe.get_all("SHD Equipment",filters={"company":company},pluck="name")
        frappe.set_user(technician)
        visible = set(frappe.get_list("SHD Equipment",pluck="name",limit_page_length=0))
        for name in set(equipment)-visible:
            checks["unassigned-equipment-"+name] = denied(lambda:tech_api.source("SHD Equipment",name))
        checks["other-work-detail-denied"] = denied(lambda:tech_api.work_detail(other.name))

        system = actor("system",["System Manager"])
        frappe.set_user(system)
        checks["system-role-modules"] = {m["id"] for m in workspace_api.modules()}=={"M10"}
        checks["system-role-users"] = isinstance(workspace_api.users()["items"],list)
        checks["system-no-business-grant"] = denied(lambda:frappe.get_list("SHD Work Order",fields=["name"],limit_page_length=1))
        mixed = actor("mixed",["AIS Field Technician","AIS Warehouse Keeper"])
        frappe.set_user(mixed)
        checks["mixed-modules-union"] = {m["id"] for m in workspace_api.modules()}=={"M05","M06"}
        checks["mixed-has-tech-and-ops"] = workspaces.access()["tech"] and workspaces.access()["ops"]

        transitioning = actor("transition",["AIS Warehouse Keeper", "Stock User", "Purchase User"])
        frappe.set_user("Administrator")
        try:
            execute("set_workspace_roles", {"user":transitioning,"roles":["AIS Field Technician"]},
                    "policy-transition-deny-"+uuid.uuid4().hex)
            checks["role-transition-conflict-blocked"] = False
        except frappe.ValidationError:
            frappe.clear_messages()
            checks["role-transition-conflict-blocked"] = True
        checks["blocked-transition-unchanged"] = "AIS Warehouse Keeper" in frappe.get_roles(transitioning)
        payload = {"user":transitioning,"roles":["AIS Field Technician"],"remove_conflicting_native_roles":True}
        key = "policy-transition-"+uuid.uuid4().hex
        changed = execute("set_workspace_roles",payload,key)
        checks["role-transition-revokes-incompatible-native"] = set(changed["removed_native_roles"])=={"Stock User","Purchase User"}
        checks["role-transition-no-native-elevation"] = not set(frappe.get_roles(transitioning)) & {"Stock User","Purchase User","Accounts User"}
        checks["role-transition-tech-only"] = workspaces.access(transitioning)=={"customer":False,"tech":True,"ops":False}
        checks["role-transition-replay"] = execute("set_workspace_roles",payload,key)==changed

        reviewer = actor("tech-reviewer",["AIS Field Technician","AIS Knowledge Reviewer"])
        frappe.set_user("Administrator")
        execute("register",{"record_type":"SHD Access Grant","values":{"company":company,"user":reviewer,
            "resource_type":"All","actions":"read,operate"}},"policy-grant-"+uuid.uuid4().hex)
        visit=frappe.db.get_value("SHD Visit",{"work_order":mine[0].name},"name")
        frappe.set_user(reviewer)
        if visit:
            payloads={"finish_visit":{"visit":visit,"outcome":"Denied QA","evidence":{"note":"QA"},"occurred_at":"2026-12-12 00:00:00"},
                      "log_time":{"visit":visit,"hours":1,"billable_hours":0,"work_kind":"Labor"}}
            for command,payload in payloads.items():
                checks["mixed-other-actor-denied-"+command]=denied(lambda:execute(command,payload,"policy-denial-"+uuid.uuid4().hex))
        checks["mixed-other-restore-denied"] = denied(lambda:execute("restore",{"work_order_id":mine[0].name,
            "criteria":"Denied QA","measurements":{"test":1},"occurred_at":"2026-12-12 00:00:00"},"policy-denial-"+uuid.uuid4().hex))
        frappe.set_user("Administrator")
        hold = frappe.db.get_value("SHD Reservation", {"company":company}, ["name","work_order"], as_dict=True)
        if hold:
            other_visit = frappe.db.get_value("SHD Visit", {"work_order":hold.work_order}, "name")
            if other_visit:
                frappe.set_user(reviewer)
                checks["mixed-other-consume-denied"] = denied(lambda:execute("consume",{"reservation":hold.name,
                    "visit":other_visit,"quantity":1},"policy-denial-"+uuid.uuid4().hex))
        frappe.set_user("Administrator")
        linked = frappe.db.sql("""SELECT s.pm_occurrence FROM `tabSHD Work Source` s
            JOIN `tabSHD Work Order` w ON w.source=s.name AND w.package_key='PM_MAIN'
            WHERE w.company=%s AND s.pm_occurrence IS NOT NULL LIMIT 1""", company)
        period = linked[0][0] if linked else None
        if period:
            # Transaction-only fixture state: exercise assignment before checklist
            # validation; the outer finally rolls back this and all test writes.
            frappe.db.set_value("SHD PM Occurrence",period,"status","Scheduled")
            frappe.set_user(reviewer)
            checks["mixed-other-pm-denied"] = denied(lambda:execute("complete_pm",{"occurrence":period,
                "observations":[],"findings":[],"occurred_at":"2026-12-12 00:00:00"},"policy-denial-"+uuid.uuid4().hex))
        disabled = actor("disabled",["AIS Dispatcher"])
        frappe.db.set_value("User",disabled,"enabled",0)
        frappe.set_user(disabled)
        checks["disabled-no-area"] = not any(workspaces.access().values())
        checks["disabled-no-ops-api"] = denied(workspace_api.bootstrap)
        report = {"count":len(checks),"success":all(checks.values()),"checks":checks,
                  "failures":[name for name,ok in checks.items() if not ok]}
        return report
    finally:
        frappe.db.rollback()
        for name in transient:
            frappe.clear_cache(user=name)
        frappe.set_user(previous)
