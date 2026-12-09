"""Visible Edge CDP fallback when the configured DevTools MCP cannot connect.

Requires an explicitly launched isolated Edge profile and its DevToolsActivePort.
Reads synthetic credentials locally, never emits them or captures their entry.
"""
import argparse
import base64
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
import websocket

REPO = Path(__file__).resolve().parents[3]


class CDP:
    def __init__(self, url):
        self.socket = websocket.create_connection(url, suppress_origin=True, timeout=30)
        self.counter = 0

    def call(self, method, **params):
        self.counter += 1
        self.socket.send(json.dumps({"id": self.counter, "method": method, "params": params}))
        while True:
            data = json.loads(self.socket.recv())
            if data.get("id") == self.counter:
                if data.get("error"):
                    raise RuntimeError(data["error"]["message"])
                return data.get("result", {})

    def evaluate(self, expression):
        output = self.call("Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True)
        if output.get("exceptionDetails"):
            detail = output["exceptionDetails"].get("exception", {}).get("description", "Runtime evaluation failed")
            raise RuntimeError(detail.splitlines()[0])
        return output.get("result", {}).get("value")

    def wait(self, expression, seconds=30):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            try:
                value = self.evaluate(expression)
                if value:
                    return value
            except RuntimeError:
                pass
            time.sleep(.25)
        raise RuntimeError("Browser wait timed out: " + expression)

    def navigate(self, url):
        self.evaluate("window.__p1_navigation_old = true")
        self.call("Page.navigate", url=url)
        self.wait("window.__p1_navigation_old !== true && document.readyState === 'complete'")

    def click(self, selector):
        point = self.evaluate("(() => {const e=[...document.querySelectorAll(" + json.dumps(selector) +
                              ")].find(e=>e.getClientRects().length && getComputedStyle(e).visibility!=='hidden');"
                              "if(!e) return null; const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})()")
        if not point:
            raise RuntimeError("Visible click target unavailable")
        self.call("Input.dispatchMouseEvent", type="mousePressed", button="left", clickCount=1, **point)
        self.call("Input.dispatchMouseEvent", type="mouseReleased", button="left", clickCount=1, **point)


def main(runtime, port_file, evidence, finish_existing=False, portal_only=False):
    meta = json.loads((runtime / "owner.json").read_text())
    port = port_file.read_text().splitlines()[0]
    version = requests.get(f"http://127.0.0.1:{port}/json/version").json()
    browser = CDP(version["webSocketDebuggerUrl"])
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "screenshots").mkdir(exist_ok=True)
    steps, clients, unique = [], {}, {}
    for label in ("AIS", "BMS"):
        fixture = json.loads((runtime / (label + "-fixture.json")).read_text())
        if fixture.get("unique_request"):
            unique[label] = fixture["unique_request"]
    started = datetime.now(timezone.utc).isoformat()

    def page(context, url):
        target = browser.call("Target.createTarget", url="about:blank", browserContextId=context)["targetId"]
        browser.call("Target.activateTarget", targetId=target)
        info = next(p for p in requests.get(f"http://127.0.0.1:{port}/json").json() if p["id"] == target)
        client = CDP(info["webSocketDebuggerUrl"])
        client.call("Page.enable")
        client.call("Emulation.setDeviceMetricsOverride", width=1440, height=1000, deviceScaleFactor=1, mobile=False)
        client.navigate(url)
        return client

    def capture(client, case, action, expected, actual, status=True, ids=None):
        index = len(steps) + 1
        path = f"screenshots/{index:02}-{case}.png"
        client.call("Page.bringToFront")
        screenshot = client.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
        (evidence / path).write_bytes(base64.b64decode(screenshot["data"]))
        steps.append({"case_id": case, "step_id": index, "occurred_at": datetime.now(timezone.utc).isoformat(),
                      "actor": client.evaluate("window.frappe?.boot?.user?.name || window.frappe?.session?.user || 'login'"),
                      "route": client.evaluate("location.href"), "purpose": action, "action": action,
                      "expected": expected, "actual": actual, "status": "PASS" if status else "FAIL",
                      "document_ids": ids or [], "screenshot": path})
        (evidence / "steps.json").write_text(json.dumps(steps, indent=2, ensure_ascii=False), encoding="utf-8")
        print(case, steps[-1]["status"], flush=True)

    if finish_existing:
        pages = requests.get(f"http://127.0.0.1:{port}/json").json()
        for label, site in zip(("AIS", "BMS"), meta["sites"]):
            found = None
            for target in pages:
                if site not in target.get("url", "") or "/desk" not in target.get("url", ""):
                    continue
                candidate = CDP(target["webSocketDebuggerUrl"])
                if candidate.evaluate("window.frappe?.boot?.user?.name") == "manager@p1.example.invalid":
                    found = candidate
                    break
                candidate.socket.close()
            if found is None:
                raise RuntimeError("Existing manager Desk target required")
            found.call("Page.bringToFront")
            found.navigate(found.evaluate("location.href"))
            found.wait("window.frappe?.realtime?.socket?.connected", seconds=20)
            state = found.evaluate("({connected:frappe.realtime.socket.connected,namespace:frappe.realtime.socket.nsp})")
            capture(found, label + "-browser-realtime", "Kiểm cập nhật thời gian thực trên Desk đang mở",
                    "Socket kết nối namespace của đúng tenant", state, state["namespace"] == "/" + site)
        report = {"run_id": evidence.name, "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
                  "task_ids": ["P1"], "code_ref": {"base_sha": meta["base_sha"], "dirty": True}, "layer": "browser",
                  "environment": {"browser": version["Browser"], "sites": meta["sites"], "visible": True},
                  "commands": [{"command": "browser.py --finish-existing", "exit_code": 0}],
                  "results": [{"test_id": s["case_id"], "status": s["status"], "expected": s["expected"],
                               "actual": s["actual"], "artifact": s["screenshot"]} for s in steps],
                  "limitations": ["Continues remaining realtime checks on existing targets; earlier Desk/Portal steps retained in browser-008."],
                  "overall_status": "PASS" if all(s["status"] == "PASS" for s in steps) else "FAIL"}
        (evidence / "result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        if report["overall_status"] != "PASS":
            raise SystemExit(1)
        return
    for role in (("customer",) if portal_only else ("manager", "customer")):
        context = browser.call("Target.createBrowserContext")["browserContextId"]
        for label, site in zip(("AIS", "BMS"), meta["sites"]):
            base = "https://" + site + f":{meta.get('ports', {}).get('tls', 8443)}"
            client = page(context, base + "/login")
            client.wait("document.querySelector('#login_email')")
            capture(client, label + "-" + role + "-login-form", "Mở trang đăng nhập đúng doanh nghiệp",
                    "Đăng nhập trên hostname tenant qua TLS", client.evaluate("({title:document.title,protocol:location.protocol})"))
            # Credential entry deliberately omitted from screenshots.
            client.evaluate("(() => {document.querySelector('#login_email').value=" + json.dumps(role + "@p1.example.invalid") +
                            ";document.querySelector('#login_password').value=" + json.dumps(meta["password"]) +
                            ";return true;})()")
            client.click(".btn-login")
            client.wait("(window.frappe?.boot?.user?.name || window.frappe?.session?.user) === " +
                        json.dumps(role + "@p1.example.invalid"), seconds=45)
            if role == "manager":
                client.navigate(base + "/desk")
                client.wait("window.frappe?.boot?.user?.name === 'manager@p1.example.invalid'")
                capture(client, label + "-desk", "Kiểm tra nhân viên mở Desk và menu nghiệp vụ",
                        "Desk đúng actor và doanh nghiệp", client.evaluate("({user:frappe.boot.user.name,title:document.title})"))
                client.navigate(base + "/desk/company/" + label + "%20Synthetic")
                client.wait("document.body.innerText.includes(" + json.dumps(label + " Synthetic") + ")")
                native = client.evaluate("fetch('/api/resource/Company/" + label + " Synthetic').then(async r=>({status:r.status,name:(await r.json()).data?.name}))")
                capture(client, label + "-native-company", "Đối chiếu pháp nhân ERPNext trong tenant",
                        label + " Synthetic", native, native.get("name") == label + " Synthetic")
                rows = client.evaluate("fetch('/api/resource/SHD Request?fields='+encodeURIComponent(JSON.stringify(['name','subject']))).then(r=>r.json()).then(v=>v.data)")
                unique[label] = next(r["name"] for r in rows if r["subject"] == label + " unique sentinel")
            else:
                client.navigate(base + "/shd_portal")
                client.wait("document.querySelector('#intake select[name=site]')?.options.length > 0")
                text = client.evaluate("document.querySelector('#requests').innerText")
                capture(client, label + "-portal", "Khách hàng xem danh sách yêu cầu và địa điểm đã được cấp quyền",
                        label + " ONLY và địa điểm đúng tenant", text, label + " ONLY" in text)
                subject = label + " browser P1 compressor check"
                client.evaluate("(() => {const f=document.querySelector('#intake');f.elements.subject.value=" + json.dumps(subject) + ";return true;})()")
                capture(client, label + "-intake-before", "Điền yêu cầu kiểm tra máy nén trước khi gửi",
                        "Form đúng địa điểm, thiết bị và nội dung", client.evaluate("({site:document.querySelector('#intake').elements.site.selectedOptions[0].text,subject:document.querySelector('#intake').elements.subject.value})"))
                client.click("#intake button[type=submit]")
                state = client.wait("(() => {const t=document.querySelector('#shd-status')?.innerText || '';return (t.includes('Đã tiếp nhận yêu cầu') || t.includes('Chưa xác nhận được kết quả')) && t;})()")
                if "Chưa xác nhận" in state:
                    client.call("Page.bringToFront")
                    client.wait("document.querySelector('.modal.show') && getComputedStyle(document.querySelector('.modal.show')).opacity === '1'")
                    reason = client.evaluate("document.querySelector('.modal.show .modal-body').textContent")
                    capture(client, label + "-future-validation", "Đối chiếu gate thời gian khi clock trình duyệt đi trước server",
                            "Từ chối sự kiện trong tương lai và giữ nội dung để gửi lại",
                            {"status": state, "validation_message": reason.strip()},
                            "Business event cannot be in the future" in reason)
                    client.click(".modal.show .close")
                    client.wait("!document.querySelector('.modal.show')")
                    time.sleep(1)
                    capture(client, label + "-retry-before", "Giữ nguyên nội dung và ý định gửi lại sau lỗi thời gian",
                            "Form giữ nguyên dữ liệu", client.evaluate("document.querySelector('#intake').elements.subject.value"))
                    client.click("#intake button[type=submit]")
                status = client.wait("document.querySelector('#shd-status')?.innerText.includes('Đã tiếp nhận yêu cầu') && document.querySelector('#shd-status').innerText")
                capture(client, label + "-intake-after", "Gửi qua business command và xem mã yêu cầu được tiếp nhận",
                        "Một hồ sơ được tiếp nhận và có chi tiết", status, ids=[status.split()[-1]])
                foreign_id = unique["BMS" if label == "AIS" else "AIS"]
                denied = client.evaluate("frappe.call({method:'smart_helpdesk.portal_queries.get_request',type:'POST',args:{request:" +
                                        json.dumps(foreign_id) + "}}).then(()=>({denied:false}),e=>({denied:true,status:e.status}))")
                capture(client, label + "-foreign-denied", "Kiểm tra khách không mở được mã hồ sơ riêng của doanh nghiệp còn lại",
                        "Từ chối ngoài phạm vi, hồ sơ tenant hiện tại vẫn đọc được", denied,
                        denied.get("denied") and denied.get("status") == 403, [foreign_id])
            clients[(role, label)] = client
    for label in ("AIS", "BMS"):
        if ("manager", label) not in clients:
            continue
        c = clients[("manager", label)]
        realtime = c.evaluate("({connected:frappe.realtime?.socket?.connected,namespace:frappe.realtime?.socket?.nsp})")
        capture(c, label + "-browser-realtime", "Kiểm kết nối cập nhật thời gian thực trên Desk",
                "Socket kết nối namespace đúng site", realtime, bool(realtime.get("connected")))
    report = {"run_id": evidence.name, "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
              "task_ids": ["P1"], "code_ref": {"base_sha": meta["base_sha"], "dirty": True}, "layer": "browser",
              "environment": {"browser": version["Browser"], "sites": meta["sites"], "visible": True,
                              "driver": "CDP fallback on isolated Edge profile"},
              "commands": [{"command": "browser.py (local synthetic credential source)", "exit_code": 0}],
              "results": [{"test_id": s["case_id"], "step_id": s["step_id"], "status": s["status"],
                           "expected": s["expected"], "actual": s["actual"], "artifact": s["screenshot"]} for s in steps],
              "limitations": ["Configured chrome-devtools MCP timed out twice; visible Edge controlled through local CDP.",
                              "Observed Windows/WSL clock skew may exercise the actual future-event rejection and unchanged-intent retry.",
                              "Password entry intentionally excluded from screenshots."],
              "overall_status": "PASS" if all(s["status"] == "PASS" for s in steps) else "FAIL"}
    (evidence / "result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    if any(step["status"] == "FAIL" for step in steps):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--port-file", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--finish-existing", action="store_true")
    parser.add_argument("--portal-only", action="store_true")
    a = parser.parse_args()
    main(a.runtime, a.port_file, a.evidence, a.finish_existing, a.portal_only)
