"""P4 evidence on existing visible Edge using the task-scoped MCP transport."""
import hashlib
import json
import re
import subprocess
from pathlib import Path
from portal_browser_tools import PortalBrowser, ROOT, RUNTIME


def fixtures():
    result = subprocess.run(["wsl", "-d", "Ubuntu", "-u", "root", "--", "cat",
                             RUNTIME + "/operator/p4-fixtures.json"], capture_output=True, check=True)
    value = json.loads(result.stdout)
    if value.get("owner") != "P4-operations-technician":
        raise RuntimeError("P4 ownership required")
    return value


class WorkspaceBrowser(PortalBrowser):
    def __init__(self, run):
        fresh = not (ROOT / "docs/evidence/runs" / run).exists()
        super().__init__(run)
        self.actor = "P4"
        if fresh:
            path = self.root / "result.json"
            report = json.loads(path.read_text(encoding="utf8"))
            report["task_ids"] = ["P4-Operations", "P4-Technician", "P4-UAT"]
            report["commands"][0]["command"] = "WorkspaceBrowser real native MCP actions"
            report["limitations"] = ["Owned local synthetic P4 sites; browser evidence is separate from native concurrency and ledger checks."]
            path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf8")

    def source_manifest(self, label):
        from workspace_manifest import manifest
        manifest(self.root, label)

    def capture(self, page, step, explanation, expected, **kwargs):
        if kwargs.pop("settle", True):
            self.json(page, """async()=>{for(let i=0;i<60;i++){
                if(![...document.querySelectorAll('[role=status]')].some(x=>x.textContent.includes('Đang tải dữ liệu'))){
                    await new Promise(r=>setTimeout(r,100));
                    if(![...document.querySelectorAll('[role=status]')].some(x=>x.textContent.includes('Đang tải dữ liệu')))return true;
                }
                await new Promise(r=>setTimeout(r,100));
            }return false}""")
        snapshot = self.snapshot(page)
        if re.search(r'textbox "(?:Mật khẩu|Password)"[^\n]*value=".+?"', snapshot, re.I):
            raise RuntimeError("Do not capture secrets")
        result = super().capture(page, step, explanation, expected, **kwargs)
        path = self.root / "steps.json"
        steps = json.loads(path.read_text(encoding="utf8"))
        steps[-1]["case_id"] = "P4"
        path.write_text(json.dumps(steps, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
        return result

    def login(self, page, tenant, persona, portal=False):
        account = tenant["accounts"][persona]
        self.actor = persona + " / " + tenant["key"]
        self.wait(page, "Đăng nhập")
        self.fill(page, 'textbox "Email"', account["email"])
        self.fill(page, 'textbox "Mật khẩu"', account["password"])
        self.click(page, 'button "Đăng nhập"')
        return self.wait(page, "Xin chào" if portal else "Đăng xuất")

    def label(self, key):
        meta = json.loads((ROOT / "packages/shd-contracts/src/legacy-ui.json").read_text(encoding="utf8"))
        labels = json.loads((ROOT / "packages/erp-workspace/src/labels.json").read_text(encoding="utf8"))
        return labels.get(key) or meta["fieldLabels"].get(key) or meta["statusLabels"].get(key) or meta["labels"].get(key) or key

    def field(self, page, key, value, title=None):
        """Fill an observed control; native selects take their displayed option label."""
        title = title or self.label(key)
        snapshot = self.snapshot(page)
        match = re.search(r'uid=([^ ]+) (textbox|combobox|spinbutton|DateTime|Date) "'+re.escape(title)+r'"[^\n]*', snapshot)
        if not match:
            raise RuntimeError("Observed form field missing: "+title)
        if match.group(2) == "combobox" and 'haspopup="menu"' in match.group(0):
            # Inspect native options: workspace labels may extend legacy copy.
            options = self.json(page, "()=>[...document.querySelectorAll('select')].find(x=>x.getAttribute('aria-label')==="+json.dumps(title)+")?.options?Array.from([...document.querySelectorAll('select')].find(x=>x.getAttribute('aria-label')==="+json.dumps(title)+").options,o=>({value:o.value,label:o.label})):[]")
            value = next((o["label"] for o in options if o["value"] == str(value)), str(value))
        return self.call("fill_form", pageId=page, elements=[{"uid": match.group(1), "value": str(value)}])

    def confirm(self, page, step, purpose, expected, document_ids=None):
        """Capture filled input, then explicit confirmation, then actual outcome."""
        self.capture(page, step+"-filled", purpose, expected, document_ids=document_ids)
        self.click(page, 'button "Kiểm tra thao tác"')
        self.click(page, 'checkbox "Tôi xác nhận đúng hồ sơ và nội dung trên."')
        self.capture(page, step+"-confirm", "Xác nhận đúng hồ sơ và nội dung trước khi ghi. "+purpose,
                     ["checked", "Xác nhận ghi nhận"], document_ids=document_ids)
        self.click(page, 'button "Xác nhận ghi nhận"')
        return self.settle_command(page)

    def settle_command(self, page):
        """Observe actual DOM outcome, without fetching or manufacturing business state."""
        value = self.json(page, """async()=>{
            for(let i=0;i<100;i++){
                const dialog=document.querySelector('dialog[open]');
                const alerts=[...document.querySelectorAll('[role=alert]')].map(x=>x.textContent);
                const loading=[...document.querySelectorAll('[role=status]')].some(x=>x.textContent.includes('Đang tải dữ liệu'));
                if(alerts.length)return {ok:false,alerts};
                if(!dialog&&!loading&&document.querySelector('main h1'))return {ok:true,url:location.href,title:document.querySelector('main h1').textContent};
                await new Promise(r=>setTimeout(r,100));
            }
            return {ok:false,dialog:Boolean(document.querySelector('dialog[open]'))};
        }""")
        if not value.get("ok"):
            raise RuntimeError("COMMAND_UI_OUTCOME:"+json.dumps(value, ensure_ascii=False))
        return value
