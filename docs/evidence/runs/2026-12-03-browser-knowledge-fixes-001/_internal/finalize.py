import json, shutil, html
from pathlib import Path
from datetime import datetime, timezone

stage = Path(__file__).resolve().parent
repo = Path('D:/PROJECT/ERP.SmartHelpDesk')
run = repo / 'docs/evidence/runs/2026-12-03-browser-knowledge-fixes-001'
raw = json.loads((stage/'browser/steps.json').read_text(encoding='utf-8'))
(run/'screenshots').mkdir(exist_ok=True)
steps = []
ids = ['2cn8mdnim9','2co1t6v5rr','2cospcpkus','2co3vmtjjs','2cnbrn56r9',
       '2cnbrn56r9,2cov47dp8u','b92925ba35,lak9mo5h2b','2cpsi06no0']
for s in raw:
    shutil.copy2(stage/'browser'/s['screenshot'], run/'screenshots'/s['screenshot'])
    s.update(case_id='C-BR-006' if s['step']<=8 or s['step']>=16 else 'C-BR-005',
             step_id=f"K{s['step']:02}", action=s['id'],
             document_ids=ids[s['step']-1].split(',') if s['step']<=8 else ['ll6jg3ot85'] if s['step']>=21 else [],
             screenshot='screenshots/'+s['screenshot'])
    steps.append(s)
(run/'steps.json').write_text(json.dumps(steps,ensure_ascii=False,indent=2),encoding='utf-8')
e=html.escape
sections=''.join(f"<article><h2>{s['step']:02}. {e(s['purpose'])}</h2><p><b>Vai trò:</b> {e(s['actor'])}</p><p><b>Bước thực hiện:</b> {e(s['action'])}; mở/đọc/bộ lọc, không gửi lệnh nghiệp vụ.</p><p><b>Mong đợi:</b> {e(s['expected'])}</p><p><b>Thực tế — {s['status']}:</b> {e(s['actual'])}</p><p><code>{e(s['url'])}</code></p><img loading='lazy' src='{s['screenshot']}' alt='Ảnh thực tế bước {s['step']}'></article>" for s in steps)
(run/'screens.html').write_text("<!doctype html><html lang='vi'><meta charset='utf-8'><title>Sửa C-BR-006 và C-BR-005</title><style>body{font:17px/1.6 system-ui;max-width:1500px;margin:auto;padding:24px;background:#f5f7fa;color:#182536}article{background:white;padding:24px;margin:28px 0;border-radius:12px}img{width:100%;border:1px solid #ddd}code{overflow-wrap:anywhere}h2{font-size:21px}</style><h1>Kiểm lại C-BR-006 → C-BR-005 — 03/12/2026</h1><p>Nghiệp vụ: kỹ thuật viên chỉ sử dụng SOP Published còn hiệu lực trong phạm vi được giao. Quản lý/reviewer được xem lịch sử để thẩm định và truy vết, vẫn phải có quyền đối với khách hàng/site và WO nguồn. Catalog phải mở đúng màn tra cứu để lọc model và kiểm phiên bản, người duyệt, nguồn.</p><p>22 bước kiểm chỉ đọc trên Chrome thật, dùng fixture có sẵn. Không submit/publish/revoke, không tạo giao dịch. Bước đăng nhập lược ảnh nhập bí mật; các ảnh nghiệp vụ sau đăng nhập giữ vai trò. Không kiểm mạng chập chờn. Không suy PASS toàn bộ MC15–MC18; Word chưa ghép.</p>"+sections+"</html>",encoding='utf-8')
native=json.loads((run/'native-after.json').read_text(encoding='utf-8'))
fixture=json.loads((run/'fixture-after.json').read_text(encoding='utf-8'))
checks=json.loads((run/'native-publication-check.json').read_text(encoding='utf-8'))
assert native['business_unchanged'] and native['business_counts_unchanged'] and fixture['business_unchanged']
assert checks['overall_status']=='PASS' and len(checks['checks'])==18
results=[
 {'test_id':'C-BR-006','status':'PASS','expected':'Consumer current Published only; history requires role and scope; file follows source access.', 'actual':'Browser steps1–8,16–22; native18/18; unit8/8.', 'artifacts':['steps.json','native-publication-check.json','unit-publication.txt']},
 {'test_id':'C-BR-005','status':'PASS','expected':'Sidebar and Desk search open real catalog; model/query filters work.', 'actual':'Browser steps9–15: canonical route, ACC-R1 single SOP, empty query result then restoration.', 'artifacts':['steps.json','screens.html']},
 {'test_id':'PRESERVE-COMPLETED-CASES','status':'PASS','expected':'No business transactions or grant changes.', 'actual':'Business SHA/counts and Knowledge/role/grant/file fingerprint unchanged; MC06 good4/rejected-net0/allocated5/short0.', 'artifacts':['native-before.json','native-after.json','fixture-before.json','fixture-after.json']}
]
result={'run_id':run.name,'started_at':json.loads((run/'native-before.json').read_text())['observed_at'],
 'finished_at':datetime.now(timezone.utc).isoformat(),'task_ids':['C06','C05','C-BR-006','C-BR-005','T38'],
 'overall_status':'PASS','layer':['offline','native','browser'],'code_ref':native['code_ref'],
 'environment':{'type':'synthetic local test','site':'shd-test.final.localhost','url':'http://shd-test.final.localhost:8000','browser':'Chrome extension browser 3','frappe':'16.33.1','erpnext':'16.34.2'},
 'commands':[{'command':'python -m unittest smart_helpdesk.tests.knowledge_publication -v','exit_code':0,'log':'unit-publication.txt'},
 {'command':'native_check.py (READ ONLY transaction)','exit_code':0,'log':'native-publication-check.json'},
 {'command':'read_completed_procurement.py --compare native-before.json','exit_code':0,'log':'native-after.json'},
 {'command':'preflight.py --compare fixture-before.json','exit_code':0,'log':'fixture-after.json'},
 {'command':'reload_catalog.py (targeted Page/Workspace/Workspace Sidebar metadata only)','exit_code':0,'log':'metadata-update.json'}],
 'results':results,'steps':'steps.json','screens':'screens.html','screenshots':len(steps),
 'rerun_of':'2026-12-03-browser-mc15-mc18-quick-001',
 'limitations':['PASS applies only to these two fixes and preservation checks; not full MC15–MC18 or all T38 personas/lineage.',
 'MC18 revoke-after-read and wrong-model lesson fixtures remain missing; export and restricted-company/warehouse coverage remains incomplete.',
 'R04/M19 unstable network excluded by user. No Word regeneration, commit, push or site reset.',
 'Only Page/Workspace/Workspace Sidebar metadata updated for catalog navigation; no transaction, role/grant or finished-case changes.']}
(run/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
(run/'case-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
(run/'bugs.json').write_text(json.dumps([{'id':x,'status':'FIXED_VERIFIED_LOCAL','evidence':'result.json','historical_failure':'../2026-12-03-browser-mc15-mc18-quick-001/bugs.json'} for x in ('C-BR-006','C-BR-005')],indent=2),encoding='utf-8')
(run/'metadata-update.json').write_text(json.dumps({'old_route':'shd-knowledge','catalog_route':'shd-knowledge-catalog','changes':['New standard Page with same four roles','Old Page title Legacy knowledge page; native DocType list/forms retained','Smart Helpdesk workspace shortcut and sidebar Page item retargeted, layout retained'],'business_writes':False,'roles_grants_changed':False,'whole_site_migrate':False},indent=2),encoding='utf-8')
(run/'_internal').mkdir(exist_ok=True)
for name in ('native_check.py','reload_catalog.py','finalize.py'):
 shutil.copy2(stage/name,run/'_internal'/name)

additions={
'docs/decisions/c01-c06.md': '''
## C-D19 — Publication guard native và route Catalog riêng

**Status:** Selected | **Ngày:** 03/12/2026 | **Scope:** C06/C05, T38.
**Authority:** người dùng yêu cầu sửa C-BR-006 trước C-BR-005 và tự kiểm browser
chỉ đọc, giữ ca cũ, không giao dịch mới hoặc fault mạng. Bổ sung C-D11, không
thay workflow publish/revoke hay chữ ký API.

**Vấn đề:** API catalog đã lọc đúng nhưng native form/list đọc được Draft/Revoked.
Page shd-knowledge trùng slug DocType SHD Knowledge nên thanh bên/search vào List.
**Chọn:** guard read tại security.permits và query_conditions: người dùng thường
chỉ đọc Published với effective_from <= now < effective_until. Thiếu/sai ngày
fail closed. Dùng now_datetime của site thay SQL NOW để nhất quán timezone.
Reviewer/Service Manager xem lịch sử nhưng vẫn phải qua grant/scope và WO nguồn;
Administrator giữ semantics hệ thống hiện có. File riêng tư kế thừa read guard.
Không thay operate/action write của workflow hoặc cấp thêm role/grant.

Catalog dùng Page shd-knowledge-catalog cùng bốn role của Page cũ. Đổi title Page
cũ thành Legacy knowledge page để search không chọn nhầm; giữ native List/Form.
sync_delivery_shortcuts chuyển đúng Page shortcut và Workspace Sidebar Smart
Helpdesk, giữ label/layout/các mục khác. Site hiện hành chỉ reload hai Page và
sync hai metadata điều hướng, không migrate/reset hoặc sửa giao dịch.

**Không chọn:** chỉ giấu UI (URL native vẫn lộ); mở rộng quyền history cho mọi
Stock User (sai nghiệp vụ); sửa Frappe router hoặc xóa native list (ảnh hưởng lõi).
**Đánh đổi:** URL catalog mới cần cập nhật shortcut; native URL cũ vẫn được bảo vệ.
**Kiểm:** unit8/8, native18/18, browser22 bước gồm chặn Draft/Revoked/future/expired,
Published đúng scope, file403, list lọc; quản lý đọc lịch sử; sidebar/search,
model/query. Xem run 2026-12-03-browser-knowledge-fixes-001. Hash/counts nghiệp vụ
và corpus/grants/file không đổi. Không kết luận full MC15–MC18/T38 Done.
**Revisit:** thay role xuất bản, định nghĩa hiệu lực hoặc route Desk ở Frappe mới.
''',
'docs/delivery/README.md': '''
## Sửa C-BR-006 và C-BR-005 — 03/12/2026

**Hiện trạng mới nhất:** hai bug FIXED / VERIFIED LOCAL, theo C-D19.
[Run kiểm lại](../evidence/runs/2026-12-03-browser-knowledge-fixes-001/result.json)
có unit8/8, native18/18 và22 bước browser với
[ảnh và giải thích nghiệp vụ](../evidence/runs/2026-12-03-browser-knowledge-fixes-001/screens.html).
Giữ nguyên run quick FAIL phía trên làm lịch sử.

C-BR-006: native list/form và file nguồn dùng publication guard; KTV chỉ đọc
Published còn hạn đúng scope, Draft/Revoked/future/expired bị chặn. Quản lý vẫn
xem lịch sử, native kiểm cả reviewer sai site bị chặn. C-BR-005: sidebar và Desk
search mở shd-knowledge-catalog; lọc model ACC-R1, tìm rỗng và phục hồi đạt.

Ca học/MC06/các bộ procurement và corpus/role/grant/file có SHA/counts trùng trước
sau; không tạo giao dịch. Chỉ đổi metadata Page/Workspace/Sidebar cho điều hướng.
MC15–MC18 vẫn chưa full PASS: export/company/kho độc lập, mobile ghi, cache sau
đổi quyền, revoke-after-read/WO-source và wrong-model lesson còn thiếu fixture/
bằng chứng; guest/customer và lineage nhiều phiên bản chưa đủ. C-BR-002/003 còn
mở. Không chạy mạng chập chờn; không commit/push/reset; Word chưa ghép.
''',
'docs/delivery/c01-c06/plan.md': '''
## 12. Guard đọc tri thức và điều hướng — C-D19

C06/C05 dùng publication guard chung cho native list/form/file, thống nhất cửa
sổ hiệu lực [from, until) với catalog. Quyền history chỉ Reviewer/Service Manager
và vẫn kiểm scope/WO nguồn; không thay command operate/publish/revoke. Catalog
dùng route shd-knowledge-catalog; triển khai trên site hiện có bằng reload riêng
hai Page và sync shortcut/sidebar Smart Helpdesk, không whole-site migrate.
Đối chiếu read-only snapshot bảo vệ ca đã xong. Trạng thái kiểm thực ở tracker;
không suy phần MC15–MC18 còn thiếu đã hoàn tất từ việc sửa hai bug này.
''',
'docs/delivery/c01-c06/acceptance.md': '''
### Kiểm lại T38 theo C-D19 — 03/12/2026

C-BR-006/C-BR-005 đã FIXED/VERIFIED LOCAL trong
[run mới](../../evidence/runs/2026-12-03-browser-knowledge-fixes-001/result.json):
8 unit,18 native,22 bước browser/ảnh. KTV native Draft/Revoked/future/expired deny,
current Published allow, list chỉ2 tài liệu A và file hết hạn403; B deny.
Quản lý đọc Draft/Revoked/future/expired và nguồn R03 lịch sử; native reviewer sai
site vẫn deny. Sidebar/search Catalog và model/query/rỗng/phục hồi PASS.
Đây là nhánh T38 đã kiểm, không thay run FAIL lịch sử hoặc chốt full T38/MC17:
guest/customer, multi-version lineage và các nhánh MC18 thu hồi quyền sau đọc
còn thiếu. Snapshot/counts nghiệp vụ và corpus/grants/file không đổi.
''',
'docs/delivery/c01-c06/muse.md': '''
## Kiểm lại C-BR-006 và C-BR-005 — 03/12/2026

Codex sửa theo C-D19 và trực tiếp kiểm22 bước browser chỉ đọc; hai bug
FIXED/VERIFIED LOCAL. Xem [kết quả](../../evidence/runs/2026-12-03-browser-knowledge-fixes-001/result.json)
và [ảnh/giải thích từng bước](../../evidence/runs/2026-12-03-browser-knowledge-fixes-001/screens.html).
Catalog mới `/desk/shd-knowledge-catalog`; `/desk/shd-knowledge` là native list,
không dùng làm đường vào Catalog. Bảng lịch sử bên trên giữ route cũ theo run.
Tài liệu Muse mang nhãn published_a/future_a có thể đã hết hạn; luôn đọc thời gian
live, không sửa lại ngày trên ca cũ. KTV không được đọc file của source hết hạn,
không còn dùng expected A-read cũ của M16 nếu source đã expired.
Không giao Muse mới trong lượt này. MC15–MC18 chưa full PASS, thiếu fixture/bằng
chứng như tracker; không revoke grant/publish/replay ca R03 hoặc MC06 đã xong.
Giữ R04/M19 ngoài phạm vi, không giao dịch mới để chụp ảnh bổ sung.
''',
'docs/implementation/contract_tich_hop_nhom_3_nguoi.md': '''
### C06/C05 publication và route Catalog — C-D19, 03/12/2026

Read Knowledge native list/form/private-file áp cùng điều kiện Published và
effective_from <= site now < effective_until như catalog hiện hành. Thiếu ngày
không cấp read. AIS Knowledge Reviewer/AIS Service Manager giữ history read
theo grant/scope và quyền WO nguồn, Administrator giữ semantics hệ thống. Không
thay operate của command, payload/contract_version hay grant người dùng.
Page catalog mới `shd-knowledge-catalog`, cùng role Page cũ; native DocType URL
`shd-knowledge` vẫn dùng list/form được guard. Targeted reload hai Page và sync
Smart Helpdesk Workspace shortcut/Workspace Sidebar item, không migrate site.
T38 nhánh hai bug đã có unit/native/browser evidence ở tracker; không suy toàn
bộ MC17/MC18, export hoặc persona Guest/customer đã nghiệm thu.
'''
}
for rel,addition in additions.items():
 target=stage/rel
 text=target.read_text(encoding='utf-8')
 if rel.endswith('/muse.md'):
  begin=text.index('**Task đang giao theo yêu cầu mới nhất của người dùng:**')
  end=text.index('**Phạm vi mới nhất02/12:**',begin)
  text=text[:begin]+'''**Task hiện hành:** Codex đã sửa và kiểm C-BR-006 → C-BR-005 chỉ đọc.
Đọc mục [kiểm lại hai bug](#kiểm-lại-c-br-006-và-c-br-005--03122026) cuối file
trước các bảng lịch sử. Không giao Muse mới hoặc chạy lại MC06 đã hoàn tất.

'''+text[end:]
 target.write_text(text.rstrip()+'\n'+addition,encoding='utf-8')
print(json.dumps({'screenshots':len(steps),'fixes':'2 PASS','business_unchanged':True,'documentation_files':len(additions)}))
