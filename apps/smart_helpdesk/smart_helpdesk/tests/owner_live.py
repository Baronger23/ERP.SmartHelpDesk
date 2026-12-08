"""Optional real-model smoke. Explicitly invoked outside deterministic CI."""
import json
import os
from pathlib import Path

import frappe

from smart_helpdesk.assistant import ask
from smart_helpdesk.tests.acceptance import TECH


def run():
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("Dedicated test site required")
    frappe.set_user(TECH)
    result = ask("ACC-EQ-001", "SOP và lịch sử ca trước ghi nhận gì về rung? Nêu phần cần xác minh thêm.")
    frappe.db.commit()
    report = {"scope": "real_bedrock_converse_us42", "model": frappe.conf.get("shd_ai_model") or os.environ.get("BEDROCK_MODEL_ID"),
        "status": result["status"], "error_code": result["error_code"], "run_id": result["run_id"],
        "claims": len(result["answer"]["claims"]), "token_count": result["token_count"],
        "duration_ms": result["duration_ms"], "success": result["status"] in ("Completed", "Partial")}
    output = Path(frappe.get_app_path("smart_helpdesk", "..", "..", "..", "output"))
    output.mkdir(exist_ok=True)
    (output / "owner-live-validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    return report
