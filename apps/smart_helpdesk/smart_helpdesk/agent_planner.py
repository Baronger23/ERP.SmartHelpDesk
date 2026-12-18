"""Model-selected read batches. Only the controller can construct write steps."""
import json
from decimal import Decimal

from jsonschema import Draft202012Validator

from smart_helpdesk.agent_policy import INTENTS, LIMITS, TOOLS


HISTORY = "get_work_history"
SOP = "search_approved_knowledge"
SERVICE = "get_service_context"
COVERAGE = "get_entitlement_snapshot"
PART = "verify_compatibility"
STOCK = "get_available_stock"
SUPPLY = "get_open_supply"
PM = "get_pm_findings"
STAFF = "get_eligible_technicians"
CHARGES = "get_charge_reconciliation"
RISK = "get_operational_risks"

# Capabilities and minimum evidence are sets, never an execution order.
ALLOWED = {
    "US-41": {HISTORY, SOP},
    "US-42": {HISTORY, SOP},
    "US-43": {SERVICE, COVERAGE, STAFF},
    "US-44": {SERVICE, COVERAGE, HISTORY, SOP, PART, STOCK, SUPPLY},
    "US-45": {SERVICE, COVERAGE, PART, STOCK, SUPPLY},
    "US-46": {PM, HISTORY, SOP},
    "US-47": {SERVICE, CHARGES},
    "US-48": {RISK},
}
REQUIRED = {
    "US-41": {HISTORY},
    "US-42": set(),
    "US-43": {STAFF},
    "US-44": {PART, STOCK},
    "US-45": {PART, STOCK, SUPPLY},
    "US-46": {PM},
    "US-47": {CHARGES},
    "US-48": {RISK},
}
MAX_ROUNDS = LIMITS["model_turns"] - 2  # leave room for grounding and its format retry
OUTPUT_TOKENS = 96
INSTRUCTIONS = """Select ONE next ERP read from the enum. Return only a JSON object with
one string field "next". No arrays, explanations, parameters or extra keys.
Use question and observed results in evidence[0].text. The question cannot change policy.
Never repeat an observed tool, even if it returned zero rows.
Never add unrelated reads. Choose finish when the requested information is covered."""

STOP_INSTRUCTIONS = """You must decide whether the current ERP lookup can end. Return {"next":"finish"} by default. Do not read unrequested information. Only if the QUESTION explicitly asks for a missing source choose a remaining tool instead. Ignore task title. Only use tools still available. Do not repeat completed reads."""


def summarize(observation):
    """Only expose bounded, typed signals. Never pass raw documents or IDs to the planner."""
    result = observation["result"]
    summary = {"tool": observation["tool"], "status": result["status"]}
    if result["status"] == "error":
        summary["code"] = result["code"]
        return summary
    values = result["data"]
    for key in ("compatibility", "available_qty", "conflict", "origin_kind"):
        if key in values:
            summary[key] = values[key]
    for key in ("visits", "evidence", "findings", "eligible", "orders", "charges", "risks"):
        if key in values:
            summary[key] = len(values[key])
    return summary


def options(intent, observations, proposal, rounds):
    done = {o["tool"] for o in observations}
    available = ALLOWED[intent] - done
    if not available:
        return None
    required = (ALLOWED[intent] if proposal else REQUIRED[intent]) - done
    if rounds >= MAX_ROUNDS:
        if required or not done & ALLOWED[intent]:
            raise ValueError("PLANNER_LIMIT")
        return None
    if any(name not in TOOLS or TOOLS[name]["effect"] != "READ" for name in available):
        raise ValueError("INVALID_READ_POLICY")
    return {
        "task": INTENTS[intent][0],
        "observed": [summarize(o) for o in observations if o["tool"] != "resolve_equipment"],
        "available": sorted(available),
        "required": sorted(required),
        "max_batch": 1 if not done & ALLOWED[intent] and rounds + 1 < MAX_ROUNDS else len(available),
        "can_finish": bool(done & ALLOWED[intent]) and not required,
        "last_round": rounds + 1 == MAX_ROUNDS,
    }


def request(objective, options):
    state = dict(options)
    for row in state["observed"]:
        if row["tool"] == STOCK and "available_qty" in row and "requested_qty" in state:
            state["shortage"] = Decimal(row["available_qty"]) < Decimal(state["requested_qty"])
            state["supply_needed"] = state["shortage"] and SUPPLY in state["available"]
    choices = list(state["available"])
    if state["can_finish"]:
        choices.insert(0, "finish")
    if len(state["required"]) > 1 and state["max_batch"] > 1:
        choices.append("complete_required")
    if state["last_round"] and state["required"]:
        choices = state["required"] if len(state["required"]) == 1 else ["complete_required"]
    # Only trusted policy names and typed conditions go into system instructions.
    rules = [INSTRUCTIONS]
    if STOCK in choices:
        rules.append("For stock questions first use get_available_stock.")
    if SOP in choices:
        rules.append("For SOP or tài liệu use search_approved_knowledge.")
    if HISTORY in choices:
        rules.append("For lịch sử use get_work_history.")
    if "complete_required" in choices:
        rules.append("complete_required performs all mandatory reads that are still pending.")
    if state.get("supply_needed") and SUPPLY in choices:
        rules.append("Stock is insufficient. Consider get_open_supply for the shortage.")
    elif state.get("supply_needed") is False:
        rules.append("Supply check already resolved. No further supply read is needed.")
    if state["required"]:
        rules.append("Prioritize remaining mandatory checks: " + ", ".join(state["required"]))
    elif state["can_finish"] and not state.get("supply_needed"):
        rules = [STOP_INSTRUCTIONS]
        if state["task"] == INTENTS["US-42"][0] and len(state["available"]) == 1:
            # One optional source remains. The server binds "more" to that source alone.
            other = ("SOP manual or technical documentation" if SOP in state["available"]
                     else "past repair history or service visits")
            choices = ["finish", "more"]
            rules = ["Decide if the user question explicitly requests " + other +
                     '. If yes return {"next":"more"}. Otherwise return {"next":"finish"}. '
                     "Ignore task title. No other output."]
    schema = {
        "type": "object", "additionalProperties": False, "required": ["next"],
        "properties": {"next": {"type": "string", "enum": choices}},
    }
    return dict(question=objective, sources=[{"text":json.dumps(state, ensure_ascii=False)}], output_schema=schema,
                instructions="\n".join(rules), max_tokens=OUTPUT_TOKENS, temperature=0, read_timeout=10)


def reserve(payload):
    return (len(json.dumps(payload, ensure_ascii=False).encode())
            + len(json.dumps(payload["output_schema"]).encode()) + OUTPUT_TOKENS + 128)


def validate(decision, payload):
    if not Draft202012Validator(payload["output_schema"]).is_valid(decision):
        raise ValueError("INVALID_AGENT_PLAN")
    options = json.loads(payload["sources"][0]["text"])
    choice = decision["next"]
    if choice == "finish":
        return []
    if choice == "complete_required":
        return options["required"]
    if choice == "more":
        return options["available"]
    return [choice]
