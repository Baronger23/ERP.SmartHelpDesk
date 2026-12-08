from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import json,html,sys

run=Path(sys.argv[1])
def load(name):return json.loads((run/name).read_text(encoding='utf-8-sig'))
def save(name,data):(run/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
steps=load('steps.json');before=load('native-before.json');after=load('native-final.json');fixtures=load('fixture-final.json')
assert after['business_unchanged'] and after['business_counts_unchanged'] and fixtures['business_unchanged']
assert before['code_ref']['app_source_sha256']==after['code_ref']['app_source_sha256']
assert all((run/s['screenshot']).is_file() for s in steps)
cases=[
 {'case_id':'MC15','status':'BLOCKED','coverage_state':'PARTIAL','passed':['PO in scope readable','Native list limited to PO00007/00008','Other-site PO00005 denied by controller','Out-of-scope synthetic private file403'],
  'not_run':['Native export server guard: no export action/persona with native export permission','Independent warehouse-bound and other-company fixtures'],
  'explanation':'Chỉ các nhánh đã chạy đạt; chưa chốt toàn MC15.'},
 {'case_id':'MC16','status':'BLOCKED','coverage_state':'PARTIAL','passed':['Valid filter loads data','Invalid link selection clears prior result','Read-only knowledge view at390x844 after closing sidebar; viewport reset'],
  'not_run':['New write double click and stale write revision require separate intent/fixture','Active technician visit/consume mobile flow','After-permission-change cache/session race','Permitted-empty catalog UI blocked by C-BR-005'],
  'explanation':'Không dùng màn đọc mobile để suy các thao tác ghi/màn KTV khác đạt; C-BR-002/003 giữ nguyên.'},
 {'case_id':'MC17','status':'FAIL','coverage_state':'FAIL','passed':['Reviewer can read revoked lesson history/version/source','Technician reads current Published sourceA','Customer B source denied to techA','Native catalog API techA returns2cnbrn56r9, techB2cpsi06no0 only'],
  'failed':['C-BR-005 catalog route opens native list, not delivery catalog','C-BR-006 native list/form exposes Draft and Revoked content to technician'],
  'not_run':['Full browser catalog model/status/effectivity filtering blocked by C-BR-005','Multi-version publication lineage and guest/customer UI branches not covered'],
  'explanation':'API catalog đúng không thay browser PASS; chưa sửa lỗi trong lượt test.'},
 {'case_id':'MC18','status':'BLOCKED','coverage_state':'PARTIAL','passed':['Static other-site lesson ll6jg3ot85 read denied'],
  'not_run':['Read then revoke Knowledge grant with dedicated user/grant','Knowledge grant retained but source WO rights revoked after read','Independent wrong-model lesson write fixture'],
  'explanation':'Không thu hồi grant hay sửa lesson/WO cũ; R03 publication revoke chỉ tham chiếu lịch sử.'}
]
bugs=[
 {'id':'C-BR-005','severity':'medium','status':'OPEN','title':'Catalog tri thức routes to native SHD Knowledge list',
  'expected':'Delivery catalog with Model/query/status/effective filters','actual':'Both /desk/shd-knowledge and Desk search Open Catalog tri thức render page-List/SHD Knowledge/List',
  'repro':['Login acc.manager or KTV fixture','Open Catalog tri thức or search it in Desk','Observe native list instead of delivery catalog'],
  'evidence':['screenshots/09-catalog-route-collision.jpg','screenshots/11-tech-a-unfiltered-native-list.jpg'],
  'cause_assessment':'Route collision is suspected from identical Page/DocType slug; observed routing failure is confirmed. No code changed.'},
 {'id':'C-BR-006','severity':'high','status':'OPEN','title':'Technician can read Draft and Revoked Knowledge through native form',
  'expected':'Only Published effective sources granted to technician; reviewer history remains privileged',
  'actual':'muse-tech-a opens Draft2cn8mdnim9 and Revoked2co1t6v5rr; Content and Source Reference visible. Native catalog API correctly excludes them.',
  'repro':['Login muse-tech-a-0efc9a4d@example.invalid','Open /desk/shd-knowledge/2cn8mdnim9 or /2co1t6v5rr','Scroll to Content and Source Reference'],
  'evidence':['screenshots/21-draft-content-visible.jpg','screenshots/22-revoked-content-visible.jpg','draft-dom.txt','revoked-dom.txt','fixture-final.json'],
  'scope':'Publication boundary within allowed customer/site; not a demonstrated cross-customer leak. Wrong customer remained denied.',
  'recommendation':'Fix native list/form/publication access as well as navigation; routing alone does not protect a known native URL.'}
]
save('case-results.json',cases);save('bugs.json',bugs)
save('coverage.json',{'cases':cases,'excluded':['R04/M19 network-fault/lost response','All new business writes','Scope A/B implementation or AI model assessment']})
save('document-ids.json',{'po_in_scope':['PUR-ORD-2026-00007','PUR-ORD-2026-00008'],'po_out_of_scope':'PUR-ORD-2026-00005',
 'approved_source':'2cnbrn56r9','other_customer_source':'2cpsi06no0','draft_source':'2cn8mdnim9','revoked_source':'2co1t6v5rr','revoked_lesson_history':'ll6jg3ot85',
 'private_file':'/private/files/muse-private-0efc9a4dd0d851.txt'})
result={'run_id':run.name,'started_at':before['observed_at'],'finished_at':datetime.now(timezone.utc).isoformat(),
 'task_ids':['C05','C06','MC15','MC16','MC17','MC18'],'overall_status':'PARTIAL',
 'code_ref':after['code_ref'],'layer':'real Chrome browser read-only + native read-only',
 'environment':{'site':'shd-test.final.localhost:8000','browser':'Chrome extension browserId3','timezone':'Asia/Ho_Chi_Minh','mobile_viewport':'390x844 temporary, reset'},
 'results':cases,'summary':{'whole_cases':{'PASS':0,'FAIL':1,'BLOCKED':3},'screenshots':len(steps),'step_records':len(steps),'step_history_counts':dict(Counter(s['status'] for s in steps)),'new_bugs':2},
 'commands':[{'command':'read_completed_procurement.py before/final, READ ONLY','exit_code':0,'artifacts':['native-before.json','native-final.json']},
 {'command':'preflight.py before/final, READ ONLY','exit_code':0,'artifacts':['fixture-before.json','fixture-final.json']}],
 'preservation':{'business_unchanged':True,'counts_unchanged':True,'knowledge_grants_roles_files_unchanged':True,'app_code_unchanged':True},
 'artifacts':{'steps':'steps.json','screens':'screens.html','bugs':'bugs.json'},
 'limitations':['Per-case BLOCKED means remaining matrix untested; passed subchecks are preserved, not full PASS.',
 'Intermediate blocked steps08/15 resolved into route FAIL09 / readable mobile16-17; repeated FAIL photos are not separate bugs.',
 'Missing fixtures were not created. No transaction, grant revocation, code repair, commit/push/reset, network fault or Word update.']}
save('result.json',result)
save('handoff.json',{'overall_status':'PARTIAL','priority':['C-BR-006 high native publication access','C-BR-005 catalog routing','Dedicated MC18 grant/source fixtures and remaining export/stale/mobile-write branches'],
 'no_changes':'Only read existing test data; evidence/tracker updates. No code or role/grant/business changes.'})
e=html.escape
parts=['''<!doctype html><html lang="vi"><meta charset="utf-8"><title>Kiểm nhanh MC15–MC18</title>
<style>body{font:16px/1.6 system-ui,sans-serif;max-width:1120px;margin:28px auto;padding:0 20px;background:#f4f7fa;color:#172b3a}article,section{background:white;border:1px solid #dae3eb;border-radius:10px;padding:22px;margin:20px 0}img{max-width:100%;height:auto;border:1px solid #dae3eb}table{width:100%;border-collapse:collapse}td,th{padding:10px;text-align:left;border-bottom:1px solid #dae3eb}.bad{color:#b42318}.ok{color:#08734e}h1{font-size:28px}h2{font-size:21px}small{color:#567}</style>
<h1>Kiểm nhanh MC15–MC18 · 03/12/2026</h1><p>Codex trực tiếp kiểm browser, chỉ đọc dữ liệu tổng hợp đã có.</p>
<section><h2>Kết quả: chưa đủ để chốt PASS toàn bộ</h2><table><tr><th>Luồng</th><th>Đã xác nhận</th><th>Giới hạn</th></tr>
<tr><td>MC15</td><td>PO đúng scope, native list, chặn PO/file ngoài scope</td><td>Chưa kiểm server export, kho/company độc lập</td></tr>
<tr><td>MC16</td><td>Đổi filter bỏ dữ liệu cũ; mobile đọc tri thức</td><td>Chưa stale/double-click write, mobile visit/consume, đổi quyền sau đọc</td></tr>
<tr><td class="bad">MC17 FAIL</td><td>Reviewer đọc lịch sử, scope khách vẫn chặn; API lọc đúng</td><td>Catalog vào nhầm native list; KTV đọc được Draft/Revoked</td></tr>
<tr><td>MC18</td><td>Chặn lesson ngoài site</td><td>Thiếu fixture riêng thu hồi grant/WO sau một lần đã đọc</td></tr></table>
<p>Không tạo/chỉnh giao dịch, không thay quyền, không chạy lại ca đã hoàn tất. Không test mạng chập chờn.</p></section>
<section><h2 class="bad">Hai lỗi mới, chưa sửa</h2><p><b>C-BR-006 · ưu tiên cao:</b> KTV vẫn thấy Content của bản Draft và Revoked qua form native. Sửa đường vào catalog thôi chưa đủ chặn URL đã biết.</p>
<p><b>C-BR-005:</b> mục Catalog tri thức và tìm kiếm Desk đưa tới danh sách SHD Knowledge, thiếu bộ lọc catalog riêng.</p>
<p>Draft là bản chưa được duyệt. Revoked là bản đã thu hồi. Người dùng tri thức không nên nhận các nội dung này; reviewer có quyền giữ lịch sử là trường hợp khác.</p></section>''']
for s in steps:
 parts.append('<article><h2>'+e(s['step_id'])+' · '+e(s['case_id'])+' · '+e(s['purpose'])+'</h2><p>'+e(s['action'])+'</p><p><b>Mong đợi:</b> '+e(s['expected'])+'</p><p><b>Quan sát:</b> '+e(s['actual'])+'</p><p><b>Trạng thái bước:</b> '+e(s['status'])+'</p><img loading="lazy" src="'+e(s['screenshot'])+'" alt="'+e(s['purpose'])+'"><small>'+e(s['at'])+' · '+e(s['actor'])+'</small></article>')
parts.append('''<section><h2>Giữ nguyên dữ liệu và phạm vi</h2><p>Business SHA/counts và fingerprint corpus/grants/roles/files đều trùng trước/sau. Code ứng dụng giữ nguyên. Viewport đã trả về mặc định; secret tạm đã xóa.</p>
<p>Số FAIL trong bước gồm các ảnh xác minh cùng lỗi, không phải từng lỗi mới. Không dùng native API PASS thay browser PASS. Các bước login bí mật không được chụp; locator/logout hồi phục bằng AX, không tạo business write.</p>
<p><a href="result.json">Kết quả máy</a> · <a href="case-results.json">Giới hạn từng MC</a> · <a href="bugs.json">Hai bug</a> · <a href="fixture-final.json">Fixture và native API</a> · <a href="native-final.json">Dữ liệu ca cũ sau kiểm</a></p></section></html>''')
(run/'screens.html').write_text(''.join(parts),encoding='utf-8')
print(json.dumps({'overall_status':'PARTIAL','screenshots':len(steps),'new_bugs':2,'full_case_PASS':0,'business_unchanged':True}))
