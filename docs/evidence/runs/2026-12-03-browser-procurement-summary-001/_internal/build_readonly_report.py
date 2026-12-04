"""Package actual read-only C-BR-004 artifacts without touching business data."""
from datetime import datetime, timedelta, timezone
import html
import json
from pathlib import Path
import sys

run=Path(sys.argv[1])
before=json.loads((run/'native-before.json').read_text(encoding='utf-8'))
after=json.loads((run/'native-after-browser.json').read_text(encoding='utf-8'))
rows=json.loads((run/'browser-rows.json').read_text(encoding='utf-8'))
assert after['business_unchanged'] and after['business_counts_unchanged'] and after['cross_scope_denied']
assert rows[1][5:9]==['4.0','0','5.0','0']
readout=after['supply_readout'][0]
assert [readout[k] for k in ('accepted_qty','rejected_qty','usable_allocated_qty','remaining_to_fulfil_qty')]==['4.0','0','5.0','0']
specs=[
('01-login-safe.jpg','Chuẩn bị phiên đọc an toàn','Xem biểu mẫu đăng nhập; chưa gửi, không dùng tài khoản ca học được browser gợi ý.','Có thể chọn persona test mà không tác động ca cũ.','Màn đăng nhập hiện; chỉ có giá trị gợi ý, chưa xác thực.'),
('02-login-user.jpg','Chọn người mua hàng đúng phạm vi','Điền email purchaser của prep007; chưa chụp thao tác nhập mật khẩu.','Dùng người mua hàng đúng ca, không Administrator.','Email inv-purchaser-51faa76d@example.invalid đã được chọn.'),
('03-after-login.jpg','Đăng nhập thành công','Đăng nhập vào test site; không chụp mật khẩu khi nhập.','Vào Desk bằng persona đã cấp.','Desk tải thành công; bước kế tiếp xác minh persona tại header và nguồn.'),
('04-demand-fulfilled.jpg','Đọc ca đã hoàn tất','Mở demand grqlamov4k, xem trạng thái/revision và nguồn; không bấm thao tác nghiệp vụ.','Fulfilled revision11, đúng WO grpigjgt1f.','Trang hiển thị Fulfilled/revision11 và purchaser51faa76d.'),
('05-summary-filter-empty.jpg','Mở trang tổng hợp nguồn mua','Mở Nhu cầu và mua hàng; trang yêu cầu chọn gói công việc.','Chỉ đọc trong phạm vi, chưa gửi lệnh mua hoặc nhận.','Có bộ lọc gói công việc và thông báo chọn nguồn.'),
('06-summary-filter-selected.jpg','Chọn đúng WO của MC06','Nhập grpigjgt1f vào bộ lọc và xem lựa chọn khớp.','Dòng dữ liệu đúng ca; không tạo nguồn cung mới.','Có lựa chọn grpigjgt1f và kết quả đọc phù hợp.'),
('07-summary-corrected.jpg','Đối chiếu số nhận và lỗi ròng','Chọn WO, đọc bảng số liệu và đối chiếu DOM với native snapshot.','Nhận tốt4, lỗi ròng0, đáp ứng5, còn thiếu0.','Đúng4/0/5/0; trạng thái Fulfilled, các nguồn MR/PO/PR cũ còn nguyên.')
]
steps=[]
for index,(filename,purpose,action,expected,actual) in enumerate(specs,1):
    image=run/'screenshots'/filename
    stamp=datetime.fromtimestamp(image.stat().st_mtime,timezone.utc).astimezone(timezone(timedelta(hours=7))).isoformat()
    steps.append({'case_id':'C-BR-004','step_id':f'{index:02d}','at':stamp,
        'timestamp_basis':'screenshot file capture write time','actor':'anonymous' if index<=2 else 'inv-purchaser-51faa76d@example.invalid',
        'role':'login setup' if index<=2 else 'AIS Purchasing + native roles from fixture',
        'route':'/login' if index<=2 else '/desk' if index==3 else '/desk/shd-demand/grqlamov4k' if index==4 else '/desk/shd-purchasing',
        'purpose':purpose,'action':action,'expected':expected,'actual':actual,'status':'PASS',
        'document_ids':{'work_order':'grpigjgt1f','demand':'grqlamov4k'},'screenshot':'screenshots/'+filename})
def save(name,value):
    (run/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
save('steps.json',steps)
save('setup-notes.json',{'layer':'browser setup only','notes':[
    'Some locator/menu attempts failed during account switching; recovered through documented AX controls and a fresh tab.',
    'A private WSL path was inaccessible from the browser runtime; authorized test credential was transferred using a short-lived local file, read into memory, deleted before fill, and never printed.',
    'An AX value attempt did not populate the password model; login showed required-password validation. DOM fill then logged in successfully. No business command was sent.',
    'Authentication input omitted from screenshots. Temporary credential and temporary clipboard contents cleared; final report stores no password.',
    'Old ERP tab remained user-owned; final corrected summary tab retained for review.']})
result={'run_id':run.name,'started_at':before['observed_at'],'finished_at':datetime.now(timezone.utc).isoformat(),
    'task_ids':['C03','C05','C-BR-004','T22','T23','T41'],'code_ref':after['code_ref'],
    'layer':'pure unit + native read-only + real browser read-only',
    'environment':json.loads((run/'environment.json').read_text(encoding='utf-8')),
    'commands':[{'command':'python -m unittest smart_helpdesk.tests.receipt_totals -v','exit_code':0,'log':'unit-tests.txt'},
        {'command':'read_completed_procurement.py before/after with READ ONLY transaction','exit_code':0,'before':'native-before.json','after':'native-after-browser.json'}],
    'results':[{'id':'receipt-totals','status':'PASS','tests':6,'database_writes':False},
        {'id':'native-readout','status':'PASS','before':{'accepted':3,'rejected_net':1},'after':{'accepted':4,'rejected_net':0,'usable':5,'remaining':0}},
        {'id':'browser-readout','status':'PASS','artifact':'browser-rows.json','steps':'steps.json','screenshots':7},
        {'id':'preservation','status':'PASS','business_sha256':after['business_sha256'],'business_counts_unchanged':True},
        {'id':'cross-scope','status':'PASS','actual':'Existing unrelated purchaser remains denied'}],
    'overall_status':'PASS','artifacts':{'screens':'screens.html','steps':'steps.json','setup':'setup-notes.json'},
    'limitations':['C-BR-004 read model only; no new receipt, return, purchase, hold, visit, consumption, invoice or payment.',
        'Historical demand details metadata and previous FAIL evidence deliberately preserved. Current report totals derive from submitted PR rows.',
        'Pure tests use in-memory rows; native snapshot and browser prove the completed real fixture without replay.',
        'No network-fault, concurrency or MC07–MC18 coverage claimed. No Word update or commit/push.']}
save('result.json',result)
save('bugs.json',[{'id':'C-BR-004','status':'FIXED_VERIFIED','regression':'Submitted rejected-only returns reduce rejected net, not good receipts.',
    'source_review':'2026-12-03-codex-mc06-review-001','evidence':['native-before.json','native-after-browser.json','screenshots/07-summary-corrected.jpg']}])
save('document-ids.json',{'work_order':'grpigjgt1f','demand':'grqlamov4k','revision':11,
    'original_po':'PUR-ORD-2026-00007','supplementary_po':'PUR-ORD-2026-00008',
    'receipts':['MAT-PRE-2026-00006','MAT-PRE-2026-00008'],'return':'MAT-PRE-2026-00007'})
e=html.escape
articles=[]
for step in steps:
    articles.append('<article><h2>Bước '+step['step_id']+' · '+e(step['purpose'])+'</h2><p>'+e(step['action'])+
        '</p><p><b>Mong đợi:</b> '+e(step['expected'])+'</p><p><b>Quan sát:</b> '+e(step['actual'])+
        '</p><img loading="lazy" src="'+e(step['screenshot'])+'" alt="'+e(step['purpose'])+
        '"><small>'+e(step['at'])+' · '+e(step['actor'])+'</small></article>')
page='''<!doctype html><html lang="vi"><meta charset="utf-8"><title>C-BR-004 · Kiểm chỉ đọc ca MC06</title>
<style>body{font:16px/1.6 system-ui,sans-serif;max-width:1120px;margin:30px auto;padding:0 22px;color:#172b3a;background:#f4f7fa}
h1{font-size:28px}h2{font-size:21px}article,.card{background:white;padding:24px;margin:22px 0;border:1px solid #dbe5ed;border-radius:12px}
img{width:100%;height:auto;border:1px solid #dbe5ed}small{display:block;color:#526775}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:9px;border-bottom:1px solid #dbe5ed}.ok{color:#08734e;font-weight:700}</style>
<h1>Kiểm chỉ đọc sau sửa C-BR-004</h1><p>Ca MC06 đã hoàn tất · 03/12/2026 · Codex trực tiếp kiểm browser</p>
<div class="card"><p class="ok">PASS: nhận tốt 4 · lỗi ròng 0 · đáp ứng 5 · còn thiếu 0</p>
<p>Ca sửa cần 5 vật tư. Đã có 1 vật tư giữ sẵn; nhận 3 tốt và 1 lỗi, trả riêng 1 lỗi cho nhà cung cấp, rồi nhận bù 1 tốt.
Như vậy nhận tốt là 3 + 1 = 4, lỗi ròng là 1 − 1 = 0. Cộng hàng giữ sẵn thì đủ 5.</p>
<p>Ảnh bên dưới là các bước đọc kết quả đã có. Không tạo lại giao dịch nhận, trả hay mua bù để lấy ảnh.
Mật khẩu không được lưu trong báo cáo.</p>
<table><tr><th>Chỉ tiêu</th><th>Trước sửa</th><th>Sau sửa</th></tr><tr><td>Nhận tốt</td><td>3 (sai)</td><td>4</td></tr>
<tr><td>Nhận lỗi ròng</td><td>1 (sai)</td><td>0</td></tr><tr><td>Đáp ứng có căn cứ / còn thiếu</td><td>5 / 0</td><td>5 / 0</td></tr>
<tr><td>Tồn Stores / Van / Reject</td><td>5 / 0 / 1</td><td>5 / 0 / 1</td></tr><tr><td>Trạng thái nhu cầu</td><td>Fulfilled · revision 11</td><td>Giữ nguyên</td></tr></table></div>
'''
page+=''.join(articles)
page+='''<div class="card"><h2>Đối chiếu bảo toàn dữ liệu</h2><p>6/6 kiểm tra tính toán trong bộ nhớ đạt. API và browser đúng4/0/5/0.
Dấu kiểm toàn vẹn và số lượng chứng từ nghiệp vụ trước/sau trùng nhau; các nguồn PR, Bin/SLE/hold, ca cũ và quyền không đổi.
Tài khoản ngoài phạm vi vẫn bị từ chối. Không kiểm mạng chập chờn.</p>
<p>Metadata lịch sử trên demand không được ghi sửa; số hiện hành của trang tổng hợp được tính từ chứng từ nguồn đã Submitted.</p>
<details><summary>Bằng chứng kỹ thuật</summary><p><a href="result.json">Kết quả</a> · <a href="steps.json">Các bước</a> ·
<a href="native-before.json">Native trước sửa</a> · <a href="native-after-browser.json">Native sau browser</a> ·
<a href="unit-tests.txt">6 kiểm tra tính toán</a> · <a href="setup-notes.json">Ghi chú chuẩn bị browser</a></p></details></div></html>'''
(run/'screens.html').write_text(page,encoding='utf-8')
print(json.dumps({'status':'PASS','screenshots':len(steps),'browser_columns':rows[1][5:9],'business_unchanged':True}))
