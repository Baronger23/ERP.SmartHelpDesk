"""Pinned baseline capabilities. A prompt never expands this manifest."""
import json
from pathlib import Path

REGISTRY = json.loads((Path(__file__).parent / "agent_contracts/tool_registry.json").read_text())
TOOLS = {item["name"]: item for item in REGISTRY["tools"] if item["baseline_enabled"]}
LIMITS = REGISTRY["limits"]
INTENTS = {
    "US-41": ("Phân loại yêu cầu", {"AIS Dispatcher"}),
    "US-42": ("Tra SOP và lịch sử máy", {"AIS Field Technician"}),
    "US-43": ("Đề nghị nhân sự và lịch", {"AIS Dispatcher"}),
    "US-44": ("Kiểm tra và chuẩn bị vật tư", {"AIS Field Technician", "AIS Warehouse Keeper"}),
    "US-45": ("Kiểm tra thiếu hụt và đề nghị mua", {"AIS Purchasing"}),
    "US-46": ("Theo dõi bất thường PM", {"AIS Dispatcher"}),
    "US-47": ("Giải thích hợp đồng và khoản phí", {"AIS Billing Accountant"}),
    "US-48": ("Phân tích rủi ro vận hành", {"AIS Billing Accountant"}),
}
TERMINAL = {"COMPLETED", "PARTIAL", "BLOCKED", "FAILED", "CANCELLED"}
PROPOSAL_INTENTS = {"US-41", "US-43", "US-44", "US-45", "US-46"}


def intents_for(roles):
    if "AIS Service Manager" in roles:
        return set(INTENTS)
    return {key for key, (_, allowed) in INTENTS.items() if allowed.intersection(roles)}


def staff_intents_for(user, roles):
    return set() if user in {"Administrator", "Guest"} else intents_for(roles)
