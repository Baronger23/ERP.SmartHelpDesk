"""P3 real Edge/MCP evidence adapter; reuses P2's argument-redacting transport."""
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from platform_browser import BrowserEvidence

ROOT=Path(__file__).resolve().parents[3]
PRIVATE=Path.home()/".codex/tmp/shd-p3"
BRIDGE=Path.home()/".codex/tmp/shd-p2-mcp/bridge.json"
RUNTIME="/home/viettrung1404/.local/share/shd-platform/dec09a"

def fixture(refresh=False):
    # Capture privately; never echo passwords, cookies or raw native logs.
    PRIVATE.mkdir(exist_ok=True)
    target=PRIVATE/"fixtures-private.json"
    if refresh or not target.exists():
        result=subprocess.run(["wsl","-d","Ubuntu","-u","root","--","cat",RUNTIME+"/operator/p3-fixtures.json"],capture_output=True,check=True)
        target.write_bytes(result.stdout)
    return json.loads(target.read_text(encoding="utf-8"))

class PortalBrowser(BrowserEvidence):
    def __init__(self,run):
        super().__init__(BRIDGE,ROOT/"docs/evidence/runs"/run,RUNTIME)
        self.actor="P3 customer"
        if not (self.root/"result.json").exists():
            (self.root/"screenshots").mkdir(exist_ok=True);(self.root/"snapshots").mkdir(exist_ok=True)
            report={"run_id":run,"started_at":datetime.now(timezone.utc).isoformat(),"task_ids":["P3-T1","P3-T2","P3-T3","P3-T4"],"code_ref":{"sha":"ba8bc7c","branch":"saas","dirty":True,"artifact":"source-manifest-start.json"},"layer":"browser","environment":{"browser":"Existing visible Microsoft Edge via task-scoped chrome-devtools MCP copy","runtime":RUNTIME},"commands":[{"command":"PortalBrowser native MCP actions, no API/DOM mocks","exit_code":0}],"results":[],"limitations":["Synthetic owned P3 sites; UI evidence does not replace native DB/concurrency tests"]}
            (self.root/"result.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            self.source_manifest("start")
    def source_manifest(self,label):
        names=subprocess.check_output(['git','-c','safe.directory='+str(ROOT),'-c','core.safecrlf=false','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
        prefixes=('apps/smart_helpdesk/','apps/shd_platform/','frontends/','packages/','infra/provisioning-executor/','scripts/tests/saas/')
        source={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in sorted(set(names)) if name and (name.startswith(prefixes) or name in {'package.json','package-lock.json','infra/deploy/platform_local.py'}) and (ROOT/name).is_file()}
        bundle={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['apps/smart_helpdesk/smart_helpdesk/public/portal','apps/shd_platform/shd_platform/public/console'] for p in (ROOT/folder).rglob('*') if p.is_file()}
        (self.root/('source-manifest-'+label+'.json')).write_text(json.dumps({'source_sha256':source,'bundle_sha256':bundle,'at':datetime.now(timezone.utc).isoformat()},indent=2)+'\n',encoding='utf8')
    def capture(self,page,step,explanation,expected,absent=None,checks=None,document_ids=None):
        # Respect the user's background-browser preference. Capture problems
        # must be diagnosed without foregrounding their Edge window.
        self.call("select_page",pageId=page,bringToFront=False)
        snapshot=self.call("take_snapshot",pageId=page)
        text=self.root/"snapshots"/(step+".txt");png=self.root/"screenshots"/(step+".png")
        if text.exists() or png.exists():raise RuntimeError("Preserve historical steps; new ID/run required")
        if re.search(r'textbox "Mật khẩu"[^\n]*value=".+?"',snapshot):raise RuntimeError("Do not capture filled secret fields")
        text.write_text(snapshot,encoding="utf-8")
        temporary=Path(tempfile.gettempdir())/(self.root.name+"-"+step+".png")
        self.call("take_screenshot",pageId=page,filePath=str(temporary),fullPage=True)
        shutil.copyfile(temporary,png)
        checks=checks or {};absent=absent or [];passed=all(x in snapshot for x in expected) and all(x not in snapshot for x in absent) and all(checks.values())
        at=datetime.now(timezone.utc).isoformat();report=json.loads((self.root/"result.json").read_text(encoding="utf-8"))
        row={"test_id":step,"status":"PASS" if passed else "FAIL","expected":expected,"actual":{"snapshot":text.relative_to(self.root).as_posix(),"screenshot":png.relative_to(self.root).as_posix(),"checks":checks},"explanation":explanation,"document_ids":document_ids or []}
        report["results"].append(row);report["finished_at"]=at;report["overall_status"]="PASS" if all(r["status"]=="PASS" for r in report["results"]) else "FAIL";report["commands"][0]["exit_code"]=int(report["overall_status"]!="PASS")
        (self.root/"result.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        steps_path=self.root/"steps.json";steps=json.loads(steps_path.read_text(encoding="utf-8")) if steps_path.exists() else []
        steps.append({"case_id":"P3","step_id":step,"at":at,"actor":self.actor,"screen":re.search(r'url="([^"]+)"',snapshot).group(1) if 'url="' in snapshot else str(page),"purpose":explanation,"action":"Real MCP interaction and capture","expected":expected,"actual":row["actual"],"status":row["status"],"document_ids":document_ids or [],"screenshot":png.relative_to(self.root).as_posix()})
        steps_path.write_text(json.dumps(steps,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(step,row["status"],flush=True);return snapshot
    def snapshot(self,page):return self.call("take_snapshot",pageId=page)
    def uid(self,page,pattern):
        snapshot=self.snapshot(page);match=re.search(r'uid=([^ ]+) '+pattern,snapshot)
        if not match:raise RuntimeError("Element unavailable: "+pattern)
        return match.group(1)
    def click(self,page,pattern):return self.call("click",pageId=page,uid=self.uid(page,pattern))
    def fill(self,page,pattern,value):return self.call("fill_form",pageId=page,elements=[{"uid":self.uid(page,pattern),"value":str(value)}])
    def wait(self,page,text):return self.call("wait_for",pageId=page,text=[text],visible=True,timeout=30000)
    def navigate(self,page,url):return self.call("navigate_page",pageId=page,type="url",url=url)
    def evaluate(self,page,function):return self.call("evaluate_script",pageId=page,function=function,waitForStableDom=False)
    def json(self,page,function):
        result=self.evaluate(page,function);match=re.search(r'```json\s*([\s\S]*?)\s*```',result)
        if not match:raise RuntimeError('Expected JSON observation')
        return json.loads(match.group(1))
    def open_command(self,page,label):
        self.click(page,'button "Chức năng"');self.click(page,'link "Thao tác nghiệp vụ"')
        self.fill(page,'combobox expandable',label);self.click(page,'button "Tiếp tục"')
    def native_fill(self,page,values):
        snapshot=self.snapshot(page);last=None;controls={}
        for line in snapshot.splitlines():
            control=re.search(r'uid=([^ ]+) (?:textbox|combobox|spinbutton|checkbox)',line)
            if control:last=control.group(1)
            for name in values:
                if re.search(r'uid=[^ ]+ "'+re.escape(name)+r'"$',line) and last:controls[name]=last
        missing=set(values)-set(controls)
        if missing:raise RuntimeError('Native fields not found: '+','.join(sorted(missing)))
        for name,value in values.items():
            if name.endswith('_at'):
                # Frappe's datetime focus handler can restore the previous value
                # after Puppeteer's initial selection. Clear with real keys first.
                self.call('click',pageId=page,uid=controls[name]);self.call('press_key',pageId=page,key='Control+A');self.call('press_key',pageId=page,key='Backspace')
            self.call('fill_form',pageId=page,elements=[{'uid':controls[name],'value':str(value)}])
        self.call('press_key',pageId=page,key='Tab')
    def state(self,page):
        for _ in range(20):
            result=self.evaluate(page,'()=>{const r=frappe.get_route(),d=locals[r[1]]?.[r[2]];return d?{doctype:d.doctype,name:d.name,status:d.status,incident:d.incident,estimate:d.estimate,required_for_restoration:d.required_for_restoration}:null}')
            match=re.search(r'```json\s*([\s\S]*?)\s*```',result)
            if not match:raise RuntimeError('Expected native state JSON')
            value=json.loads(match.group(1))
            if value:return value
            time.sleep(.15)
        raise RuntimeError('Native form document not loaded')
    def login(self,page,tenant,persona):
        account=tenant["accounts"][persona];self.actor=persona+" / "+tenant["key"]
        self.fill(page,'textbox "Email"',account["email"]);self.fill(page,'textbox "Mật khẩu"',account["password"]);self.click(page,'button "Đăng nhập"')
        # Secret entry intentionally has no screenshot. Capture only after login.
        return self.wait(page,"Xin chào" if persona!="staff" else "")
