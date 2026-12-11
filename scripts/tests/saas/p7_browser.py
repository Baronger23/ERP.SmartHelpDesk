"""P7 actual Edge/MCP driver; evidence outside Git, credentials private."""
import json
import re
import subprocess
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts/tests/saas'))
from workspace_browser import WorkspaceBrowser
from platform_browser import BrowserEvidence
from portal_browser_tools import PortalBrowser

RUNTIME='/home/viettrung1404/.local/share/shd-platform/dec09a'


def private_state():
    result=subprocess.run(['wsl','-d','Ubuntu','-u','root','--','cat',RUNTIME+'/operator/p7-fixtures.json'],capture_output=True,check=True)
    value=json.loads(result.stdout)
    if value.get('owner')!='P7-experimental-evaluation':raise RuntimeError('P7 ownership required')
    return value


class Browser(WorkspaceBrowser):
    def __init__(self,run):
        raw=ROOT.parent/'ERP.SmartHelpDesk-artifacts/p7'/run
        BrowserEvidence.__init__(self,Path.home()/'.codex/tmp/shd-p7-mcp/bridge.json',raw,RUNTIME)
        self.actor='P7';self.state=private_state()
        self.tenants={t['key']:t for t in self.state['tenants']}
        if not (self.root/'result.json').exists():
            (self.root/'screenshots').mkdir(exist_ok=True);(self.root/'snapshots').mkdir(exist_ok=True)
            (self.root/'result.json').write_text(json.dumps({'run_id':run,'task_ids':['P7-browser'],'layer':'existing-edge/real-MCP','environment':{'runtime':RUNTIME,'page_id':1,'background':True},'code_ref':{'branch':'saas','dirty':True,'artifact':'source-manifest-start.json'},'commands':[{'command':'P7 native chrome-devtools MCP actions','exit_code':0}],'results':[],'limitations':['No human preference or actual-model quality claim.']},indent=2)+'\n')
            self.source_manifest('start')

    def call(self,tool,**arguments):
        text=BrowserEvidence.call(self,tool,**arguments)
        return re.sub(r'([?&](?:key|token|sid)=)[^&\s"\\]+',r'\1[REDACTED]',text,flags=re.I)

    def capture(self,page,step,explanation,expected,**kwargs):
        self.call('select_page',pageId=page,bringToFront=False)
        self.json(page,"""async()=>{for(let i=0;i<60;i++){if(![...document.querySelectorAll('[role=status]')].some(x=>x.textContent.includes('Đang tải dữ liệu'))){await new Promise(r=>setTimeout(r,100));return true}await new Promise(r=>setTimeout(r,100))}return false}""")
        snap=self.snapshot(page)
        if re.search(r'textbox "(?:Mật khẩu|Password|New Password|Confirm Password)"[^\n]*value=".+?"',snap,re.I) or 'db_password' in snap or 'Traceback (most recent call last)' in snap:
            raise RuntimeError('Sensitive content: capture withheld')
        result=PortalBrowser.capture(self,page,step,explanation,expected,**kwargs)
        path=self.root/'steps.json';steps=json.loads(path.read_text(encoding='utf8'));steps[-1]['case_id']='P7';path.write_text(json.dumps(steps,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        return result

    def login(self,page,tenant,persona,portal=False):
        self.actor=persona+' / '+tenant['key'];account=tenant['accounts'][persona]
        snapshot=self.snapshot(page)
        email=re.search(r'uid=([^ ]+) textbox "Email"',snapshot).group(1)
        password=re.search(r'uid=([^ ]+) textbox "Mật khẩu"',snapshot).group(1)
        self.call('fill_form',pageId=page,elements=[{'uid':email,'value':account['email']},{'uid':password,'value':account['password']}])
        self.click(page,'button "Đăng nhập"')
        return self.wait(page,'Xin chào' if portal else 'Đăng xuất')

    def finish(self):
        self.source_manifest('end')
        before=json.loads((self.root/'source-manifest-start.json').read_text());after=json.loads((self.root/'source-manifest-end.json').read_text())
        check={'source_equal':before['source_sha256']==after['source_sha256'],'bundles_equal':before['bundle_sha256']==after['bundle_sha256']}
        (self.root/'fingerprint-check.json').write_text(json.dumps(check,indent=2)+'\n')
        return check

    def console_login(self,page,admin=False):
        self.navigate(page,'https://platform.p2-dec09a.localhost:8444/console/')
        if 'button "Đăng xuất"' in self.snapshot(page):
            self.click(page,'button "Đăng xuất"')
        self.wait(page,'Đăng nhập')
        if admin:
            result=subprocess.run(['wsl','-d','Ubuntu','-u','root','--','cat',RUNTIME+'/operator/demo-credentials.json'],capture_output=True,check=True)
            secret=json.loads(result.stdout);email,password=secret['admin'],secret['password']
        else:email,password=self.state['applicant']['email'],self.state['applicant']['password']
        self.fill(page,'textbox "Email"',email)
        self.fill(page,'textbox "Mật khẩu"',password)
        self.click(page,'button "Đăng nhập"')
        self.actor='Platform Admin' if admin else 'P7 Applicant'
        return self.wait(page,'Quản lý doanh nghiệp' if admin else 'Doanh nghiệp của tôi')


if __name__=='__main__':
    b=Browser('browser-preflight-001')
    b.capture(1,'01-sign-in','Khách hàng vào đúng tenant P7 Alpha; kiểm tra form đăng nhập thật trước nhập secret.',['Chào mừng trở lại','Email','Mật khẩu'])
    print('Captured actual background P7 login form.')
