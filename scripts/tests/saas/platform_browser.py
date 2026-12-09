"""Capture real chrome-devtools MCP acceptance, with secrets excluded from evidence.

The bridge is a local stdio transport to chrome-devtools-mcp, connected to the
existing visible Edge. It is a test tool, never a product endpoint or auth proxy.
"""
import json
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
import requests


class BrowserEvidence:
    def __init__(self, state, evidence, runtime):
        self.endpoint = "http://127.0.0.1:" + str(json.loads(Path(state).read_text())["port"])
        self.root, self.runtime = Path(evidence), Path(runtime)
        self.root.mkdir(parents=True, exist_ok=True)
        self.http = requests.Session(); self.http.trust_env = False
        self.log = self.root / "tool-events.jsonl"

    def call(self, tool, **arguments):
        response = self.http.post(self.endpoint, json={"tool": tool, "arguments": arguments}, timeout=85).json()
        result = response.get("result", {})
        with self.log.open("a", encoding="utf-8") as stream:
            # Record source IDs and tool names, never password input, cookies or
            # full network requests. Page snapshots are captured separately.
            stream.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "tool": tool,
                "page_id": arguments.get("pageId"), "source_uid": arguments.get("uid"),
                "rpc_id": response.get("id"), "error": bool(response.get("error") or result.get("isError"))}) + "\n")
        if response.get("error") or result.get("isError"):
            raise RuntimeError("MCP_TOOL_FAILED:" + tool)
        return "\n".join(item["text"] for item in result.get("content", []) if item.get("type") == "text")

    def capture(self, page, step, explanation, expected, absent=None, checks=None):
        path = self.root / (step + ".txt")
        if path.exists(): raise RuntimeError("Preserve completed browser steps; use a new step ID")
        snapshot = self.call("take_snapshot", pageId=page)
        path.write_text(snapshot, encoding="utf-8")
        temporary = Path(tempfile.gettempdir()) / ("shd-" + self.root.name + "-" + step + ".png")
        self.call("take_screenshot", pageId=page, filePath=str(temporary))
        shutil.copyfile(temporary, self.root / (step + ".png"))
        absent = absent or []
        checks = checks or {}
        passed = all(text in snapshot for text in expected) and all(text not in snapshot for text in absent) and all(checks.values())
        result_path = self.root / "result.json"
        if result_path.exists(): report = json.loads(result_path.read_text(encoding="utf-8"))
        else:
            report = {"run_id": self.root.name, "task_ids": ["P2"], "layer": "visible-edge/chrome-devtools-mcp",
                "environment": {"runtime": str(self.runtime), "browser": "Existing Microsoft Edge, task targets scoped"},
                "commands": [{"command": "BrowserEvidence via chrome-devtools MCP", "exit_code": 0}],
                "results": [], "limitations": ["Each row proves the captured UI step; overall P2 gates are maintained in the acceptance matrix."]}
        report["results"].append({"test_id": step, "status": "PASS" if passed else "FAIL", "explanation": explanation,
            "expected": expected, "absent": absent, "checks": checks,
            "actual": {"snapshot": path.name, "screenshot": step + ".png", "page_id": page}})
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        report["overall_status"] = "PASS" if all(x["status"] == "PASS" for x in report["results"]) else "FAIL"
        report["commands"][0]["exit_code"] = int(report["overall_status"] == "FAIL")
        result_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return snapshot

    def fill_login(self, page, email_uid, password_uid, submit_uid, persona):
        credentials = json.loads((self.runtime / "operator/demo-credentials.json").read_text(encoding="utf-8"))
        self.call("fill_form", pageId=page, elements=[{"uid": email_uid, "value": credentials[persona]},
            {"uid": password_uid, "value": credentials["password"]}])
        # No snapshot/screenshot while an input contains the credential.
        self.call("click", pageId=page, uid=submit_uid)
        return self.call("wait_for", pageId=page, text=["Quản lý doanh nghiệp" if persona == "admin" else "Doanh nghiệp của tôi"], visible=True, timeout=30000)
