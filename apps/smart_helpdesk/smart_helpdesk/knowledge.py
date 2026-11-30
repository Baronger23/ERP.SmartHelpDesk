"""Lessons keep the source work order's scope and live read authorization."""
import frappe

from smart_helpdesk.core import read, same_scope


def validate_lesson(values):
    name = values.get("lesson_work_order")
    if not name:
        return
    wo = read("SHD Work Order", name)
    same_scope(wo, values)
    if wo.status != "Customer accepted":
        frappe.throw("Create a lesson only after customer acceptance of its work order")
    source = read("SHD Work Source", wo.source)
    if source.incident:
        origin = read("SHD Incident", source.incident)
    elif source.request:
        origin = read("SHD Request", source.request)
    else:
        origin = read("SHD PM Occurrence", source.pm_occurrence)
    if not origin.equipment:
        frappe.throw("Lesson source must identify equipment")
    equipment = read("SHD Equipment", origin.equipment)
    if equipment.model != values.get("model"):
        frappe.throw("Lesson model differs from its source equipment")
