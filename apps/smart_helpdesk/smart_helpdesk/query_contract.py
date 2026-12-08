"""Shared read contract representations."""
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from frappe.utils import get_datetime, get_system_timezone


def timestamp(value):
    if not value:
        return None
    parsed = get_datetime(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo(get_system_timezone()))
    return parsed.isoformat()


def source(doc):
    return {"doctype": doc.doctype, "name": doc.name,
            "revision": doc.get("revision"), "modified": timestamp(doc.get("modified"))}


def envelope(data, page=None):
    result = {"contract_version": "1.0", "observed_at": datetime.now(UTC).isoformat(),
              "timezone": get_system_timezone(), "data": data}
    if page is not None:
        result["page"] = page
    return result
