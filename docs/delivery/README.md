# Delivery tracker

Status: Active | Scope: whole product | Updated: 2026-12-18

Đây là nơi duy nhất duy trì trạng thái hiện tại và bước tiếp. Plan giữ thiết
kế/thứ tự, decision giữ lý do, evidence giữ kết quả từng lần chạy. Cập nhật bảng
này khi code/check/bằng chứng thay đổi; không tạo status report theo ngày cạnh tranh.

## M03: màu tiêu đề danh sách — 12/12/2026

M03 đã sửa chữ trắng trên nền trắng ở Tác nghiệp KTV/Nghiệm thu/Lịch sử gói
theo OI-D06/DT-08: đặt foreground của dòng riêng, giữ nền hover/chọn sáng và
tăng CSS version ở Ops/Desk. [Run chỉ đọc](../evidence/runs/2026-12-12-m03-row-color-001/result.json)
kiểm ba tab populated, hover/chọn và390px; lưu ảnh thực. Không gửi business
command, không thay API/quyền; Desk asset được cập nhật nhưng chưa kiểm UI Desk.
Docs/syntax/diff checks đạt; design lint BLOCKED vì thiếu gói local
`@google/design.md`, nên run ghi PARTIAL ngoài gate browser DT-08 đã đạt.

## Tech: sidebar cố định và Mới tạo nhất — 12/12/2026

Theo RW-D09, sidebar Tech chuyển fixed theo viewport, nội dung ở cột2 và menu
mobile giữ dưới topbar. Work thêm Sắp xếp: Lịch bắt đầu giảm dần (default cũ)
hoặc Mới tạo nhất (creation/name giảm dần trước50); có mốc tạo và nhãn giới
hạn50. URL giữ sort khi xem chi tiết/quay lại/reload, response muộn không đè
lựa chọn cuối và lỗi đọc xóa danh sách cũ. Không nới quyền hoặc đổi write API.

[Run chỉ đọc](../evidence/runs/2026-12-12-tech-work-sort-001/result.json):28native
trên site thử, hai KTV159/84việc, default projection/order và scope đúng,5table
fingerprint giữ nguyên. Browser main qua alias Tech riêng kiểm default/newest,
scroll, detail/back/reload, client race/error và1528/710/390/320;13ảnh lưu thật.
Hai ảnh điều hướng đầu ở schedule không dùng chốt newest; lượt có precondition
newest xác nhận đúng nguồn/sort. Không business command/seed/migrate hoặc đổi
role/data. Không full Tech lifecycle/accessibility/server outage acceptance.

## Sửa khoảng trống phía trên login — 12/12/2026

Đã bỏ `padding-top:60px` của wrapper native riêng khi có layout login và tăng
CSS version; không đổi auth/form hoặc layout Ops/Tech. [Run chỉ đọc](../evidence/runs/2026-12-12-login-spacing-001/result.json)
đo top60→0, desktop1451×690 hết phần cuộn thừa60px,390/320px không overflow
ngang. Ba ảnh sau sửa lưu thật, một ảnh tab người dùng đã chuyển Tech được
loại khỏi acceptance. Không đăng nhập/gửi form, không có business commands;
chưa suy full responsive/accessibility hoặc auth regression từ lát CSS này.

## M02: mới tiếp nhận và mới tạo nhất — 12/12/2026

[OI-D10](../decisions/operations-input-assist.md) triển khai trên nhánh
`codex/m02-queue-views`, site `shd.localhost:8000`. M02 thêm sort Mới tạo nhất
trên toàn query trước phân trang, status Received tách khỏi SLA, dropdown theo
đúng hạng SLA và mã/thời điểm tạo trên mỗi dòng. Mặc định Ưu tiên SLA giữ nguyên;
không seed, migrate hoặc gửi business command. Các loader chỉ đổi asset URL M02.

[Run thực](../evidence/runs/2026-12-12-m02-queue-views-001/result.json)
ghi 29/29 native checks,5 đối chiếu chính xác output cũ ở fixed time,11 bước
browser đọc/lọc/phân trang/tìm/chi tiết/History/mobile/M03. Ca mới
`st4g735599` lên đầu khi chọn newest; Received có19 ca. Scope theo3actor và
Guest giữ nguyên;57/58 bảng fingerprint không đổi, gồm nghiệp vụ/SLA/kho/GL/
quyền. Bảng User đổi trong phiên hoạt động, không có row-level baseline nên
không khẳng định nguyên nhân hoặc toàn database bất biến.

Ảnh thực đã capture qua Edge ở nền;2file JPEG được lưu. Export các ảnh PNG
còn lại bị giới hạn đường dẫn/payload công cụ; `steps.json` nêu thiếu file,
không gọi bộ báo cáo ảnh đầy đủ. Không full M01–M10 hoặc giao dịch ghi; M03
smoke và default-API parity là phạm vi hồi quy. Giữ mọi diff công việc khác;
chưa commit/push/merge. Để demo chọn Received + Mới tạo nhất trên M02.

## Ứng dụng theo vai trò — Customer, Tech, Ops

**Tích hợp develop ngày 18/12/2026.** Commit local `99fdfab` được hợp
nhất với `ecc4de0` từ develop, giữ agent v4, guardrail, lối upload và
Desk trực tiếp cùng các thay đổi M02, form nguồn, chọn kho và sort Tech.
Đã giải quyết cache version của controller chung và tách mã trùng giữa
hai nhánh. Sidebar/sort Tech dùng RW-D09/RW20–21 trong tài liệu hiện hành,
các mã trong bằng chứng cũ giữ nguyên và có bảng đối chiếu.
[Kiểm tích hợp](../evidence/runs/2026-12-18-develop-sync-001/result.json)
đạt 54 test AI, 29 kiểm native M02, 28 kiểm native Tech, 15 ca picker,
442 kiểm form offline, syntax, build và HTTP asset. Các kiểm native chỉ
đọc trên site synthetic hiện có. Chưa chạy lại Bedrock/browser đầy đủ
cho bản hợp nhất; bằng chứng tương ứng của agent ở lượt 17/12.

**RW19 — Kiểm lại và bàn giao hướng dẫn, 17/12/2026.** Cùng nhánh
`codex/agent-planning`, [lượt kiểm mới](../evidence/runs/2026-12-17-agent-demo-retest-001/result.json)
chạy Bedrock thật qua Chrome DevTools trên site 8002, đủ US-41–48,
đối chứng tồn, hỏi bổ sung, hủy manual và payload guardrail. PDF mới có
File riêng tư đúng SHA256, 2 chunk/nguồn và 512 chiều. Đã thử công bố
khác người soạn, v1/v2, thu hồi và cách ly PDF injection thật. Quản lý duyệt
run eeqttdpvj1 tạo SHD Agent Draft fg4pp08jj1 và một receipt, replay tuần
tự không lặp, tồn vật lý vẫn 15. Đề nghị mới ih18oia7dn bị từ chối, không
receipt. Ma trận 80 cặp role/intent khớp kỳ vọng. [Hướng dẫn chuẩn](../implementation/huong_dan_chay_va_demo_ai_v3.md)
đã viết lại gồm kiến thức, phản biện, sơ đồ và bước quay các ca đã thử.
Chưa kiểm concurrency, protocol dựng site cô lập, OCR mới hoặc mọi biến thể
injection. Còn giới hạn relevance và câu trả lời PARTIAL, xem evidence.

**RW19 — Agent tự chọn công cụ đọc, 13/12/2026.** Nhánh
`codex/agent-planning` triển khai [RW-D08](../decisions/role-workspaces.md)
cho lượt mới từ form và chat, lưu nhóm bước AI chọn và giữ kiểm duyệt
trước khi ghi nháp. [Kiểm offline](../evidence/runs/2026-12-13-agent-planning-001/result.json)
ban đầu đạt 48 test Python. [Thử thực tế và các lần sửa](../evidence/runs/2026-12-13-agent-live-001/result.json)
trên site demo 8002 với Chrome DevTools, Nova Lite và MariaDB bao phủ
US-41–48 qua sáu phiên vai trò. [Trace](../evidence/runs/2026-12-13-agent-live-001/traces.json)
ghi nhận yêu cầu 4 bộ lọc tại kho tồn 11 dùng 1.951 token, kho tồn 0
dùng 2.431 token và có thêm bước tra hàng đang đặt. Lượt kho trống
là PARTIAL. Cùng ngày đã sửa lỗi chọn lặp, thiếu chặn chỉ dẫn thay đổi
quyền, hiển thị kết quả cũ và đọc nguồn dư. [Ma trận quyền](../evidence/runs/2026-12-13-agent-live-001/authorization.json)
khớp 80 cặp tài khoản và nghiệp vụ. Đề nghị thử bị quản lý từ chối, không
có biên nhận ghi. [RW19](role-workspaces/acceptance.md) còn chờ protocol
đầy đủ trên site cô lập, phê duyệt thành công và kiểm ghi nháp đúng một lần.
Không suy từ kiểm lọc nguồn giả lập sang upload PDF thật ở lượt này.

**Đối chiếu PDF TAKE04 của người dùng.** Chrome DevTools kiểm trực tiếp run
`3gp8ovccer`: chỉ có hai nguồn SOP cũ. Tệp của Knowledge `251dnskdtd` đã
được đọc thành2chunk và có mã PDF ở trang2, nhưng gắn Bình Minh trong khi
máy được hỏi thuộc An Phú; generation `252c7etk2p` còn Ready, activated_at
và published_by trống. Đây là hai điều kiện loại nguồn trước bước tổng hợp,
không phải bằng chứng AI đã dùng PDF rồi bỏ mất trích dẫn. Đã sửa hướng dẫn
phân biệt công bố catalog với kích hoạt generation, cách xử lý Published+
Ready đúng/sai phạm vi và kiểm revoke theo ID/lượt mới, kể cả khi có bản PDF
trùng nội dung. [Run chẩn đoán chỉ đọc](../evidence/runs/2026-12-12-ai-user-pdf-diagnosis-001/result.json).
Không thay trạng thái hoặc phạm vi tài liệu người dùng trong lần đối chiếu.

**Lối upload từ M09 — RW-D07/RW18.** Đã thêm nút **Upload PDF và nguồn AI**
ở đầu M09 Ops/Desk cho Reviewer/Manager/Admin, mở form hiện có ngay trong Ops;
không yêu cầu Reviewer chuyển Tech. Sidebar vẫn đánh dấu M09. Browser kiểm
10 bước Reviewer Ops→form, Desk→Ops, Manager, Dispatcher không có nút/form và
Tech vẫn chỉ đọc/không vào Ops đều đạt; không có request upload/inference
hoặc command nghiệp vụ. [Run](../evidence/runs/2026-12-12-knowledge-source-navigation-001/result.json)
giữ ảnh trước thiếu nút và sau sửa. Kịch bản quay, kể cả bản xuất riêng, được
cập nhật theo đường bấm mới; đây chưa phải nghiệm thu upload PDF mới đầu-cuối.

**Đã diễn tập kịch bản AI/PDF bằng Chrome DevTools.**
[Hướng dẫn AI](../implementation/huong_dan_chay_va_demo_ai_v3.md) đã được sửa
theo giao diện thật: M09→nguồn→form mở rộng, bắt buộc đổi Bình Minh mặc định
sang An Phú, kiểm tên file trước gửi, đúng ID/Ready, manager công bố và chờ
catalog Published+Active. Đã thực hiện12 lượt nhập/gửi của kịch bản, tạo9 run
US-42 thật, gồm manual4 bước, popup hỏi bổ sung, từ chối ghi, Q3 trước/sau v1,
v2 và thu hồi, cùng câu hỏi thông số không có trong PDF.24 nhóm chức năng đạt;
24 đối chiếu native chỉ đọc đạt cho hai PDF: byte tệp, nội dung/trang/chunk,
digest, vector512 chiều, nguồn trong input tổng hợp và literal quote.
V1 lấy SEN-XANH-7429 ở trang2; v2 lấy SEN-XANH-9631 và bỏ v1 đã thu hồi;
lượt v1 cũ ẩn bằng chứng đúng thiết kế. Ba hồ sơ QA đã thu hồi; giữ các SOP
và hồ sơ người dùng. Hướng dẫn có câu trả lời thật PARTIAL, ảnh và thao tác
cuộn/link, bản riêng có tài khoản được cập nhật cùng nguồn chuẩn.
[Run diễn tập](../evidence/runs/2026-12-12-ai-demo-rehearsal-001/result.json)
giữ lỗi công cụ chọn file, quan sát catalog trước refresh, giả định hash raw
sai đã sửa và giới hạn hai bước link mở tab mới thiếu ảnh do MCP treo; overall
evidence PARTIAL vì ảnh thiếu, không phải toàn bộ24 nhóm chức năng bị chặn.
Không sửa product/permission để làm test đạt hoặc gọi kiểm này là toàn bộ UAT.
[Run chuẩn bị](../evidence/runs/2026-12-12-ai-demo-preparation-001/result.json)
là lịch sử trước khi thực sự upload/inference trong lượt diễn tập này.

**Sửa chữ sidebar Desk bị đè — DS-02.** Trên site8002, nhãn M01 hai dòng cao
39,2px nằm trong link native cố định28px nên tràn lên mục khác. Đã cho link
sidebar expanded tự tăng chiều cao, padding dọc8px và giữ icon; CSS desk-3.
Browser thật qua Playwright/Edge đạt bốn trạng thái M01/M03-hover-M02,
desktop1024 và density125%: mười nhãn nằm trọn trong hàng, không chồng nhau.
[Run sidebar](../evidence/runs/2026-12-12-desk-sidebar-wrap-001/result.json)
giữ ảnh người dùng, số đo trước sửa và bốn ảnh sau; Chrome DevTools đo được
baseline nhưng công cụ chụp treo nên đã dùng Playwright. Lượt này chỉ đọc,
không kiểm thêm giao dịch; density125% không phải browser zoom.

**Desk theo URL trực tiếp — RW-D06.** Đã bỏ hook ép Desk/App về ứng dụng trên
site8002. System User có thể nhập `/desk` hoặc `/desk/shd-home`; native roles
vẫn quyết định Page/record được mở. Không đổi giao diện, thêm nút, đổi role,
grants hoặc điểm đến mặc định sau login. Đã kiểm Chrome Tech Desk, Admin Home
Desk/Permission Manager, Tech M05 và Website User Desk bị từ chối; Tech/Ops/
Customer giữ landing hiện có. Native498 policy +53 workspace +14 finance đạt,
toàn bộ giao dịch kiểm rollback. [Run](../evidence/runs/2026-12-12-desk-direct-access-001/result.json)
ghi ảnh từng bước; lần chụp cuối Admin Desk root bị công cụ browser treo nên
chỉ xác nhận root bằng HTTP200 và các trang con bằng browser, không suy ảnh
thiếu thành PASS.

**Đồng bộ quyền theo RW-D05 — đã áp dụng trên site8002.** KTV thuần chỉ vào
Tech, không Ops/M05; vật tư/tiêu hao/checklist PM nằm trong chi tiết ca được
giao. Page JSON/runtime/Custom Role đã đồng bộ; kho M05/M06, mua M06, kế toán
M07/M08, reviewer M09, điều phối M01–M06/M08/M09, Manager M01–M10. List/doc
nguồn kỹ thuật theo cùng assignment predicate; mixed role không ghi kết quả,
giờ công, tiêu hao/PM cho lượt của KTV khác. M10 chặn ERP role còn sót hoặc
thu hồi rõ ràng khi đổi AIS duty, không tự nâng quyền native.

[Run chính sách quyền](../evidence/runs/2026-12-12-permissions-policy-001/result.json)
ghi498 kiểm policy/role/assignment/transition,53 workspace,14 finance,
4.805 kiểm role/command/source/scope và13.846 native ACL đạt. Chrome DevTools
đã kiểm tám AIS role, Admin/Guest, mười module, URL/API từ chối, source,
checklist và mobile. Ca mới `44h8n6i83s` được Tech ghi dùng1 từ phiếu giữ2;
`MAT-STE-2026-00305` submitted, một SLE giảm1, GL cân bằng, receipt đúng Tech.
Ca cũ không đổi ngoài Bin của vật tư giảm1 đúng giao dịch; auth không đổi.
Giới hạn: chưa full browser lifecycle mọi trạng thái M01–M10; PM mới chỉ kiểm
UI đọc/checklist và native assignment, không gửi hoàn tất PM trên browser.

**Lượt trước — kiểm quyền bổ sung theo RW-D04.** Người dùng báo M02 lỗi trình bày và yêu
cầu kiểm kỹ mọi vai trò. Đã dùng Chrome DevTools kết nối thật với site `8002`,
sửa CSS bị thiếu ở M02/M03, canvas M03 chia đôi và popup Item khi KTV xem vật tư.
Đã bỏ role ERP dư cho17KTV và4tài khoản kho/mua; thay17grant All bằng51grant
Service/Inventory/Knowledge có giữ scope và audit. Seed mới dùng quyền hẹp.
KTV còn xem vật tư/tồn theo ca, consume đúng assignment/lượt đang mở; không
reserve/release/transfer/return/count/purchase/finance/admin. Source đọc bỏ field
ngoài permlevel, API nhãn/đơn vị chỉ trả tham chiếu thuộc ca được phép.

[Run permissions/UI](../evidence/runs/2026-12-12-permissions-ui-audit-001/result.json)
ghi4.719 kiểm role/command/list/source/scope,13.846 kiểm native ACL
create/write/delete/submit/cancel/export/print trên43DocType SHD và46user
không phải Administrator,93kiểm tham chiếu/field/repeat/preservation đạt.
Hồi quy routing/source50 và finance14 đạt. Tiêu hao, mua/duyệt/nhận hàng mới
chạy bằng role hẹp trong transaction rollback; submit/payment có GL và chống
replay vẫn đạt. Browser có ảnh từng bước cho8AISrole, Admin/Guest,10module
desktop/mobile và các URL bị cấm. Các lỗi trung gian được giữ trong run.
Auth không đổi; fingerprint chỉ khác SHD Access Grant/Command/Event do chuẩn
hóa quyền, tất cả bảng nghiệp vụ và stock/accounting còn lại giữ nguyên.
Giới hạn: kiểm quyền và UI đã nêu; chưa chạy mọi giao dịch/trạng thái M01–M10
trên browser, IdP/MFA, touch thật, hoặc ERP ngoài nguồn SHD.

**Implemented / Verified cho phạm vi tích hợp ứng dụng local**, trên nhánh
`codex/role-workspaces`, site `shd-test.full-dev.localhost:8002`. Điểm vào
`/login` dùng auth native; customer-only về `/customer`, KTV/Service Manager
về `/tech`, AIS vận hành và Administrator về `/ops`. Manager đổi Tech/Ops;
sidebar/module, nguồn hồ sơ và API kiểm quyền server. Không cần mở Desk để
dùng các màn M01–M10, workflow dialogs, chứng từ nguồn, phát hành/thu tiền và
quản trị AIS role đã triển khai. Theo [RW-D01–03](../decisions/role-workspaces.md),
[plan/contract](role-workspaces/plan.md) và [acceptance](role-workspaces/acceptance.md).

Tech hợp nhất Work/Assistant/Knowledge; Manager dùng M03 giám sát. Ops dùng
controller nghiệp vụ chung và native controls, không nạp Desk startup/router.
M10 chọn AIS roles yêu cầu native System Manager/Administrator và User write;
Service Manager SHD không tự có quyền này. Native kế toán/kho, scope, approval,
ledger, audit và transaction giữ nguyên; cấp AIS role không tự cấp Accounts User.

[Run cuối](../evidence/runs/2026-12-12-role-workspaces-009/result.json) dẫn 50
kiểm native role/source/assignment và14 kiểm native finance đạt, cùng hồi quy
browser cuối trên đúng source snapshot. Các lượt trước giữ lỗi login resolver,
redirect hook, múi giờ, mobile và thiếu dependency `frappe.db`; đã sửa, kiểm lại
đúng nhánh. 68 kiểm pure navigation,7 kiểm operations và10 kiểm retry/time đạt;
docs/design/syntax/diff checks đạt. Native finance phát hành/thu một phần có GL,
outstanding và chống replay; toàn bộ giao dịch kiểm finance rollback.
Wheel đã build bằng môi trường build cách ly, kiểm có đủ template shell/Tech/
Ops/login; bổ sung package-data `templates/**/*`. Lượt build không cách ly đầu
thiếu setuptools được giữ là lỗi môi trường, không sửa dependency của Bench.

Browser đã kiểm mười module, login, Tech tabs, nguồn list/detail, phủ định,
mobile/menu, legacy và logout. [Lượt ghi mới](../evidence/runs/2026-12-12-role-workspaces-007/result.json)
tạo đúng một Request `d82h28b769` bằng Dispatcher; một receipt Applied đúng actor.
[Lượt role](../evidence/runs/2026-12-12-role-workspaces-004/result.json) cấp
Điều phối cho tài khoản QA mới không có mật khẩu/grant. Không seed/reset site,
không thay account/mật khẩu hiện hữu, không submit lại ca học cũ để bổ sung ảnh.

Giới hạn: chưa nghiệm thu lại mọi giao dịch M01–M10, MFA/SSO/recovery có cấu hình
thật, screen reader hoặc production; browser finance kiểm nguồn/form, giao dịch
ghi sổ chứng minh ở lớp native rollback. Một số lỗi harness trung gian không
có ảnh lúc timeout, được giữ rõ trong run; không tính là bằng chứng hoàn chỉnh.
Chưa commit/push/merge. Bước tiếp nếu mở rộng UAT: chọn các giao dịch mới trên
site synthetic và tiếp tục mapping RW/C/CP, không replay giao dịch đã hoàn tất.

## Pull Portal mới trên site full — 12/12/2026

Đã fast-forward nhánh task và local `develop` tới `747a25a`, PR #6, giữ các
chỉnh sửa Home/module Desk local. Site `8002` đang phục vụ Portal mới của PR,
có sidebar, dashboard, yêu cầu, hợp đồng, thiết bị và hóa đơn/công nợ.
Xung đột `staff_home.py` giữ CP-D04 và dùng Home Desk local khi Page đã có;
nhân viên AIS gồm KTV vào Desk, khách vào Portal. Đã chạy helper native
chuẩn hóa role khách và sync navigation, giữ nguyên auth; không seed lại.

[Run pull Portal](../evidence/runs/2026-12-12-portal-pull-001/result.json)
ghi ảnh trước cập nhật và 15 bước Edge sau cập nhật. Hai khách đọc dashboard,
yêu cầu, hợp đồng, thiết bị, hóa đơn và chi tiết; menu/bảng ở 390×844 và
Home Desk quản lý đạt. 15 lượt API Portal trả 200, không có pageerror.
17 kiểm native hẹp về landing, role, chat, fallback và syntax đạt. Fingerprint
52 bảng/33.654 row nghiệp vụ trùng baseline trước các lượt chỉ đọc.
Đây là kiểm cập nhật giao diện/đọc, chưa chạy lại giao dịch tạo yêu cầu,
duyệt phí/nghiệm thu hoặc toàn bộ ma trận quyền của bộ CP trên site full.

## Đồng bộ Home và module Desk — 12/12/2026

**Implemented / Verified cho phạm vi đọc, điều hướng và trình bày đã kiểm.**
Theo [OI-D08](../decisions/operations-input-assist.md), Home mới tại
`/desk/shd-home`, M01 `/desk/shd-customers`, M10 `/desk/shd-administration`.
M02–M09 dùng controller hiện có và CSS Desk chung theo `DESIGN.md`. Sidebar
hiển thị đủ nhãn, mục đang chọn màu xanh và bỏ bốn mục trùng; Home legacy
chuyển tới Home mới. Sau khi ghép PR #6, login nhân viên AIS gồm KTV vào
Home, khách vào Portal theo CP-D04. Công thức count/permission contract ở
[thiết kế UI/UX](../design/operations-ui-ux.md).

[Run đồng bộ giao diện](../evidence/runs/2026-12-12-desk-consistency-001/result.json)
ghi 31 kiểm native về count/scope/Page/tab/landing/pagination/sync đạt.
Browser Edge thử riêng kiểm 25 ca Home/M01–M10 desktop 1440×1000 và viewport
390×844, tabs và legacy route đạt; 8 kiểm tương tác/role đạt qua lượt đầu và
probe caption sửa lại. Ba kiểm đường vào cuối gồm login, Home cũ và mở module
từ card đều đạt; hai site xác nhận landing tương thích khi chưa sync Page.
Hộp tạo hợp đồng đúng loại, probe đầu dùng sai tiêu đề
mong đợi được giữ. Bộ kiểm design có 0 errors/0 warnings. Fingerprint 52 bảng,
33.654 row SHD/native trùng trước/sau các lượt chỉ đọc. Ảnh và giải thích bước
được lưu trong run. Chưa kiểm toàn bộ giao dịch ghi, native export/print,
screen reader hoặc thiết bị cảm ứng thật trong đợt trình bày này.

## Site mới với bộ dữ liệu toàn module — 12/12/2026

**Dữ liệu đã nạp và đối chiếu native/HTTP.** Site
`shd-test.full-dev.localhost` chạy tại `http://localhost:8002`, source từ
`develop@35b9f74` lúc nạp dữ liệu, nay đã cập nhật `747a25a`, cùng các sửa
local gồm truy vấn `demo.validate` và Home/module Desk trên nhánh
`codex/develop-full-demo-2026-12-12`. Quyết định môi trường và phạm vi ở
[OI-D07](../decisions/operations-input-assist.md), tài khoản, manifest, module
và cách chạy lại ở [demo local](../implementation/demo_local.md).

Hai công ty tổng hợp có 12 khách, 22 địa điểm, 62 máy, 17 KTV, 414 Request,
629 WO, 522 Visit, 242 kỳ PM, 235 Sales Invoice, 168 Payment Entry, 70 Knowledge,
63 generation/chunk và 44 tài khoản tương tác. Nền vận hành full giữ 400 Request,
240 kỳ PM trong sáu tháng; ca học bổ sung gồm bàn giao/dùng/trả vật tư, hold hết
hạn, PO nháp/đã duyệt, nhận lỗi/trả NCC/mua bù và kiểm kê chờ duyệt. M09 có
62 generation Active và một Ready. AI có đủ dữ liệu lựa chọn cho US-41–48 và
hai ca đề nghị để người dùng thực hiện tiếp.

[Evidence chuẩn bị site](../evidence/runs/2026-12-12-full-dev-demo-001/result.json)
ghi 28 kiểm nền full đạt, replay giữ nguyên 58 bảng và credential, 11 kiểm v1
đạt sau sửa phạm vi phiếu giữ và các đối chiếu HTTP/native cuối. Lượt v1 đầu
FAIL được giữ. Probe M05 đầu thiếu `needed_at`, lượt đúng contract đạt. Có ảnh
màn đăng nhập và workspace; công cụ browser treo khi chụp ảnh bổ sung nên giới
hạn browser được ghi trong run. Đây là bằng chứng chuẩn bị dữ liệu và smoke,
chưa nghiệm thu toàn bộ giao dịch/UI/ma trận quyền. Realtime đã kết nối 9002,
worker dùng queue 11002, scheduler chỉ chạy site mới. Job PM/KPI bật với cutover
13/12/2026; chưa xác nhận lượt daily sau cutover.

Người dùng báo `/desk` nhấp nháy liên tục sau đăng nhập. Lượt sửa
[desk reload loop](../evidence/runs/2026-12-12-desk-reload-loop-001/result.json)
xác nhận app/System Settings đã setup xong nhưng `desktop:home_page` còn
`setup-wizard`. Đã chạy hàm kết thúc setup native, đổi mặc định thành `workspace`,
commit/clear-cache và bổ sung bước còn thiếu vào script chuẩn bị site ngoài Git.
Kiểm browser ở đường đăng nhập, `/desk` và workspace SHD được ghi riêng trong
run này. Probe HTTP của lượt nạp trước chưa phát hiện được vòng chuyển trang
JavaScript ở `/desk`. Kết nối Edge MCP không phản hồi nên dùng phiên Edge thử
riêng qua Playwright; giới hạn điều khiển tab hiện có được giữ trong evidence.

## Đồng bộ develop và chạy local — 12/12/2026

Đã pull fast-forward `develop` từ `2bbbc4a` lên `e63fa17` (13 commit), bao gồm
portal tại `4fd4bd5`; working tree trước tác vụ sạch. Nhánh làm việc local
`codex/develop-local-start-2026-12-12` giữ source sản phẩm đúng bản develop,
chỉ thêm hướng dẫn vận hành và [bằng chứng lần chạy](../evidence/runs/2026-12-12-develop-local-start-001/result.json).

Bench WSL/site `shd.localhost:8000` được dùng lại; đã backup DB/public/private
files, cài lại editable app, migrate metadata/Page roles, build assets và xóa
cache. Không dựng lại site hoặc seed. Đăng nhập chung `/login`, vận hành `/ops`,
kỹ thuật `/tech`, khách `/customer`; Desk cũ chuyển về khu vực theo vai trò.
README hằng ngày đã cập nhật route và lệnh cập nhật site hiện có.

Native/HTTP smoke đạt **591 checks**: 39 actor native phủ tám AIS role,
đăng nhập HTTP bảy vai trò có credential tổng hợp hiện có, mười module cho
quản lý, route từ chối, bootstrap, legacy redirect và 24 asset. Reviewer đã
kiểm native; không có credential riêng cho HTTP, không đặt lại mật khẩu.
23 Python tests, 414 form, 23 display, 54 navigation, 14 knowledge-family,
10 async-price checks và syntax 22 JS thay đổi đạt; checker31tài liệu đạt.
Lỗi reporter ghi HTTP200 đè trường PASS của24asset đã sửa từ kết quả request
gốc, giữ file ban đầu; không phải lỗi sản phẩm và không chạy lại giao dịch.

58/59 fingerprint không đổi, gồm toàn bộ SHD/kho/kế toán/auth/identity đã chụp.
`Has Role` thay đổi đúng Page policy:11 assignment thêm,15 bỏ; đối chiếu backup
cho thấy **User role assignments giữ nguyên**. Kết nối Edge bằng MCP autoConnect
hai lần và endpoint WebSocket của cùng phiên đều timeout; browser/screenshot
giữ **BLOCKED**, không suy UI UAT hoặc production PASS từ native/HTTP. Runtime
đang phục vụ, run tổng thể PARTIAL vì thiếu lớp browser; không commit/push.

## Finding Dispatcher tạo thiết bị/kế hoạch PM — 12/12/2026

[Lượt chẩn đoán](../evidence/runs/2026-12-12-dispatcher-master-diagnosis-001/result.json)
tái hiện trên Edge hiện có bằng `demo.ops.dispatch.1@example.invalid`: cả hai
form M04 gọi native `search_link` cho Company khi mở, nhận403. Tài khoản có
quyền register hai loại hồ sơ qua command nhưng không có native Company/Customer
read/select. `openMaster` đang giữ hai field Link native từ COMMON nên UI không
khớp quyền nghiệp vụ. Đây là gap của form chưa được phủ bởi smoke chỉ đọc trước.

**Đã sửa và kiểm các luồng mục tiêu** theo OI-D09 trong
[run sửa](../evidence/runs/2026-12-12-dispatcher-master-fix-001/result.json).
Thiết bị chọn Site rồi kế thừa company/customer; PM chọn Equipment rồi kế
thừa scope và owner có quyền. Không cấp native Company/Customer/User Read.
Context kiểm native read/operate, UI clear/lock/race, command giữ validation
và idempotency.24 native rollback,442 form và23Python đạt; browser tạo thiết
bị Active/PM Draft (giữ ngưỡng0) trên đúng site thử/cổng8014,51table existing
rows giữ nguyên. Native-only tests không thay browser acceptance.

Giữ sự cố **FAIL site isolation ở lượt đầu**: alias thử trên8000 thực tế phục
vụ main, tạo Equipment `t2u5r5ntfk` và PM `tjos8vrpjp`. Cả hai đã Revoked bằng
command có audit; không xóa history hoặc nới quyền.8table kho/kế toán/auth/
roles giữ nguyên khi thu hồi. Lượt cuối kiểm bootstrap.sitename trước gửi,
dùng web `--site` riêng; maintenance site thử đã hoàn trả và helper đã dừng.
Run tổng thể PARTIAL do sự cố vận hành được giữ, functionality mục tiêu PASS;
không full M04/realtime/mobile UAT hoặc commit/push. Main8000 tiếp tục phục vụ.

## Rà soát nhập liệu M02/M03/M04/M08 — 11/12/2026

Đã khảo sát chỉ đọc trên `shd.localhost:8000` và đối chiếu source/runtime trong
[run nhập liệu](../evidence/runs/2026-12-11-manual-entry-audit-001/result.json).
M02 đã kế thừa scope và nguồn WO; M03 còn nhập lịch/giờ công; M04 còn hiện số kỳ
kỹ thuật và mặc định checklist Đạt; M08 tự tính nhưng mở snapshot cũ theo mặc định.
Site chưa cấu hình `shd_scheduler_user`/`shd_report_user`, nên job PM/KPI bỏ qua.
Đây là finding và đề xuất UX/vận hành, chưa triển khai thay đổi hoặc bật job;
không thay bằng chứng nghiệm thu vai trò/giao dịch. Có giới hạn ảnh ở bước đầu.

### Đã triển khai giảm nhập liệu theo OI-D01/02

**Implemented / Verified local** trên `codex/operations-input-assist`, theo
[kế hoạch](operations-input-assist/plan.md) và
[nghiệm thu](operations-input-assist/acceptance.md). M04 kế thừa máy/hạn kỳ tiếp,
checklist chưa đánh giá, unit cố định và gợi ý vượt ngưỡng. M08 mặc định live
tháng hiện tại, preset ngày/tuần/tháng, refresh giữ bản chốt. M02 tìm máy theo
serial rồi kế thừa scope; hợp đồng/owner phù hợp được gợi ý; nguồn WO đưa vào
chi tiết. M03 gợi ý slot/người có quyền, timestamp lúc bấm và công theo lượt,
giữ phần tính phí riêng. Tài khoản job được loại khỏi owner công việc của người.

[Native baseline](../evidence/runs/2026-12-11-input-assist-native-001/result.json)
đạt bộ acceptance hiện có, 5 calendar và 15 adapter tests. Run
[UI và đối chiếu](../evidence/runs/2026-12-11-input-assist-browser-001/result.json)
ghi 25 focused native, 5 Link/owner regression, 10 pure JS và 18 đối chiếu native
sau browser đạt; Edge dùng Manager, Dispatcher giới hạn và KTV trên site mới
`shd-test.operations-1211.localhost:8008`. Giữ lỗi tool, setup wizard và lỗi Link
validation giữa lần phát triển, cùng ảnh/mục lục và bản sửa; không xóa lịch sử.
Main site chỉ đọc UI; cấu hình PM/KPI có tài khoản riêng và cutover **12/12**,
horizon PM7 ngày, report ngày hoàn chỉnh từ cutover; scheduler/2 job đang enabled.
Chưa có bằng chứng lần daily đầu trong tương lai đã thực thi.

Mọi bản ghi gốc vẫn còn; Bin/SLE/GL/invoice/payment/snapshot/PM không thay đổi.
Fingerprint toàn site không trùng do có hoạt động tương tác/portal song song:
WO `01tqr5nvh6` được phân công bởi command tương tác lúc21:48, thêm request/
authority/grant ngoài phần automation; giữ nguyên toàn bộ, không rollback hoặc
gán PASS cho điều kiện site tuyệt đối bất biến. Xem preservation/diagnostics
trong run UI. Không chạy ghi nghiệp vụ thử lên main, không reset site cũ,
không commit/push/merge và giữ diff portal đang có.

### UI/UX theo OI-D03/04 — triển khai và kiểm tại chỗ

**Implemented / Verified local cho các luồng đã ghi bằng chứng**, không phải
nghiệm thu toàn bộ UX-ACCESS/UAT. Đã làm nền label theo quyền → M04 → M08 → M02
→ M03 theo [thiết kế](../design/operations-ui-ux.md). Phản hồi tiếp theo thay
bố cục hai cột bằng danh sách → chi tiết toàn chiều rộng có Quay lại. Không tự
mở record đầu. M04 tách hồ sơ/kỳ/bất thường; M08 bốn tỷ lệ ở Tổng quan, các chế
độ Tài chính/Bản lưu/Nguồn; M02 một hành động chính và menu thao tác phụ; M03
chọn danh sách hoặc lịch, mở form phân công/tác nghiệp/nghiệm thu riêng.

Tên nghiệp vụ thay ID ở vùng chính; nguồn/copy/native list giữ ID gốc.
`presentation` chỉ đọc parent được phép; User fullname theo ngữ cảnh hoặc native
Link, không thêm quyền tìm User tùy ý. Bản vá M02 sửa Link ẩn/read-only không
có `$input` làm nút không mở; sửa default owner dùng `service_owner` thay người
tạo hồ sơ. CSS có selector ưu tiên ổn định, tránh Page CSS dựng lại hai cột. Khối mở
thêm đặt nội dung sau summary, sửa lỗi jQuery.wrap làm nội dung vẫn hiện
khi details đóng; đã đối chiếu đóng/mở thực tế trên M04/M08.

[Native baseline](../evidence/runs/2026-12-11-operations-ui-native-001/result.json)
đạt acceptance/B02–B06, calendar và adapter trên site mới. Run
[UI chức năng](../evidence/runs/2026-12-11-operations-ui-browser-001/result.json)
ghi phân loại/tiếp nhận, phân công, checklist PM/bất thường, kết thúc chuyến,
công, thử máy với số 0 và nhiều chỉ tiêu, plan Draft có ngưỡng 0; giữ các FAIL
trung gian. Run [bố cục và sửa nút](../evidence/runs/2026-12-11-operations-ui-simplify-browser-002/result.json)
ghi đủ bảy thao tác M02, tạo/refresh snapshot, desktop 1366×768 và màn 390×844
chỉ đọc, phím chuyển tab KPI. Các bước/ảnh/source ID trong từng steps.json;
ảnh riêng ngoài Git. Giữ một ảnh lỗi, không replay giao dịch để bổ sung ảnh.

Mọi record gốc site chính còn nguyên; kho/kế toán/invoice/snapshot/PM không đổi.
Fingerprint tuyệt đối **không trùng**: một WO `01tqr5nvh6` được phân công ba lần
bằng command Administrator lúc23:14:14–23:14:22 ngày11/12, trong thời gian làm
việc song song. Không quy nguồn thao tác chỉ từ actor, không rollback. UI test
ghi chỉ trên `shd-test.operations-ui-1211.localhost:8010`; main chỉ đọc. Chưa
kiểm đầy đủ screen reader, tablet, mobile ghi, revoke-after-read/trùng tên và
retry/stale/double-click UI từng form; chưa có UAT nhân viên thực. Không gán
PASS toàn bộ UX gates, không commit/push/merge/reset hoặc bỏ diff portal.

[Run khảo sát trước triển khai](../evidence/runs/2026-12-11-ui-ux-review-001/result.json)
được giữ làm lịch sử; nó không chứng minh bản UI mới.

### Chi tiết M03/M04 theo OI-D06 — 12/12/2026

**Implemented / Verified native, HTTP, DOM và luồng Edge chính; bộ bằng chứng Edge còn thiếu ảnh.**
Đã thực hiện thứ tự lịch sử máy/số đếm → chi tiết M03 → PM/bất thường theo
[thiết kế](../design/operations-ui-ux.md) và
[OI-D06](../decisions/operations-input-assist.md). [Run triển khai](../evidence/runs/2026-12-12-operations-details-001/result.json)
giữ source/task patch, test thật, mapping chức năng, bảo toàn và lỗi trung gian.
[Run phân tích trước](../evidence/runs/2026-12-12-m03-m04-detail-audit-001/result.json)
là finding lịch sử, không bị ghi đè.

M04 có Công việc/Bảo trì/Bất thường/Hồ sơ; dòng lịch sử mở một chi tiết công
việc, có kết quả/số lượt/ngày nghiệp vụ. Số đang xử lý/chờ nghiệm thu/lịch sử
riêng: BOM-02-01 hiển thị3 việc đang xử lý thay vì gọi13 WO chưa Closed là
đang xử lý; 10 việc đã nghiệm thu vẫn giữ nguyên dữ liệu và nằm trong lịch sử.
API `open_work_orders` cũ không đổi. M03 các điểm vào dùng chung chi tiết,
một bước tiếp theo, mở đúng form; phân công chỉ mở khi chọn, nguồn/native
lists vẫn có. Ca đã xong còn công có tác vụ bổ sung tùy chọn theo quyền.

PM trước điều kiện chỉ đọc checklist và chỉ đúng bước cần làm; đang kiểm có
tiến độ/số 0, đã hoàn thành xem kết quả. Header gọn, version/source/hoãn vào
Hồ sơ & lịch sử. Finding mở từng mục và đọc đúng form vừa bấm trong kỳ hoặc
hàng đợi. Giữ input checklist qua nghiệp vụ liên quan cùng kỳ; đây là giữ ở
client, không phải lưu nháp server. Trong lúc ghi/tải trạng thái mới có busy
guard để không mất input hoặc bỏ qua lượt bấm. Handoff M04↔M03 giữ máy/kỳ/
công việc/bộ lọc và cảnh báo draft. Plan Draft có điểm kích hoạt theo quyền.

Đạt **17 kiểm projection/security native**, bộ B04 và B05 native; B05 gồm số
0, finding/ca sửa/hoãn và hai kết nối MariaDB sinh cùng kỳ trả một ID. Đạt
**29 ca HTTP-backed DOM** (13 đọc, 7 ghi, 8 điều hướng/focus/số đếm, 1 chọn máy), gửi thực sáu command
start/finish/time/restore/classify/complete PM qua handler giao diện; có thử
nhiều số đo và số 0. Hai bộ JS helper17 kiểm, syntax/Python compile và design
lint (0 lỗi/0 warning) đạt. Main có15 kiểm HTTP hồi quy và6 kiểm API/assets
mới đạt; fingerprint **59 bảng/33.129 row** nghiệp vụ, kho/kế toán và auth
trùng trước/sau. Không sửa schema/core/cấu hình chính, seed/reset main hoặc
commit/push/merge; diff portal trước đó được giữ.

Chỉ ghi thử trên `shd-test.details-1212.localhost:8014` và
`shd-test.details-regression-1212.localhost`, clone mới từ backup đầy đủ tại
`sites/shd.localhost/private/operations_demo_backups/before_details_*`.
B04/B05 fixture xung đột coverage và horizon/cutover được sửa trong harness,
không nới invariant ứng dụng; các FAIL và lần DOM chờ kết quả chưa đúng được
giữ trong development-history. Các site cũ không bị reset; HTTP helper của
tác vụ được dừng, các clone đặt maintenance/scheduler disabled.

**Đã kiểm Edge thực:** kết nối được cửa sổ hiện có bằng bản MCP riêng lọc
tab nội bộ Edge; không đổi cấu hình công cụ chung hoặc mở profile khác. Chỉ
đưa riêng tab thử lên trước một lần theo quyền đã được người dùng cho phép.
Có 50 ảnh thực trong [mục lục bước](../evidence/runs/2026-12-12-operations-details-001/steps.json).
Đã xem lịch sử/trang2/kết quả lượt/quay lại đúng dòng, mở form phân công theo
yêu cầu và giữ draft; ghi kết thúc lượt,0,1 giờ thực/0 tính phí, bắt đầu PM,
hoàn thành PM có số0. Bốn giao dịch UI có receipt Applied, đối chiếu native.
Finding cũ vẫn mở; Xem ca sửa dùng WO đã có và quay lại đúng máy/kỳ/finding.
Viewport390×844 không overflow ở các màn đã xem; phím thực1366×768 giữ focus.

Browser bắt được và đã sửa lỗi chọn máy thiếu nhóm lọc, số PM bị cache sau
khi hoàn thành và focus mất sau đổi mục; hồi quy tương ứng đạt. Scope PM
tự sinh được trình bày bằng lời, bản gốc vẫn trong Hồ sơ/Thông tin nguồn.
Lỗi và lần thử đầu vào chồng lúc capture được giữ trong development-history.

**Chưa đóng toàn bộ gate Edge:** thiếu 5 ảnh do capture tab nền timeout; không
replay giao dịch để bổ sung. Luồng ghi Edge dùng Manager; đầy đủ vai trò UI,
thiết bị cảm ứng thật và screen reader chưa chạy. Một thông báo validation
native PM còn tiếng Anh. 50 ảnh cùng các kiểm chức năng không thay bằng chứng
chưa có; overall run vẫn BLOCKED theo quy ước. Tất cả helper của tác vụ đã
dừng, emulation được xóa, chỉ đóng tab thử đã tạo, giữ nguyên Edge/tab cá nhân.

<a id="seed-demo-day-du-theo-oi-d05"></a>

### Seed demo đầy đủ theo OI-D05 — 12/12/2026

**Implemented / Verified native, HTTP và restore; Edge BLOCKED.** Đã thay dữ
liệu nghiệp vụ trên `shd.localhost:8000` bằng `operations-demo-v2`, generator
2.1, sau kiểm bản sao staging và backup mới. Đây là lần thay được người dùng
cho phép ở [OI-D05](../decisions/operations-input-assist.md), không sửa kết
luận bảo toàn ở các run UI trước. [Run thực](../evidence/runs/2026-12-12-operations-demo-v2-001/result.json)
giữ nguồn, số liệu, lần lỗi trong phát triển, đối soát và giới hạn.

Đủ **10 khách, 20 địa điểm, 60 máy, 16 KTV, 400 yêu cầu, 240 kỳ PM** từ
tháng7–12/2026; phát sinh **613 WO, 518 lượt, 526 dòng công, 45 finding,
307 dự toán, 30 bản chốt KPI**. Có 120 ca mở, ngày chờ/công/vật tư khác nhau,
ca nhiều lượt và tái phát; PM có kỳ đang làm/hoãn/hoàn thành đúng và trễ hạn,
plan Draft, finding theo dõi/sửa chữa. Tài chính dùng chứng từ native:
**234 hóa đơn** (19 nháp, 192 ghi sổ, 23 hủy), **168 phiếu thu**, thu đủ/một
phần/chưa thu, 297 Stock Entry. M08 chọn bản tháng hiện tại Bản2 để xem tài
chính, nguồn doanh thu/giá vốn/công nợ; dữ liệu thiếu giá vốn vẫn hiện thiếu.

Đạt **29/29** kiểm native trên main sau restore và **15/15** HTTP bằng phiên
Manager/KTV/khách/Guest thực. Rerun staging giữ nguyên **58 bảng** và auth;
snapshot v1 giữ metrics/as_of sau v2; SLA/PM/revenue/labor đối chiếu độc lập,
GL cân, Bin khớp SLE, payment khớp outstanding, không xuất kho hai lần.
368 ID nghiệp vụ gốc đã được thay; **8 user gốc, roles/auth/password và cấu
hình trên 34 bảng** được giữ, ngoại lệ đúng hồ sơ VND đã duyệt. Thêm32 user
demo với mật khẩu ngẫu nhiên private; scheduler và site config được trả về
trạng thái gốc. Không sửa core, commit/push/merge hoặc bỏ diff portal.

Backup đủ DB/config/public/private trước và ngay khi chuyển nằm ở
`sites/shd.localhost/private/operations_demo_backups/`; tên file/hash và CRC/
archive checks trong [audit](../evidence/runs/2026-12-12-operations-demo-v2-001/replacement-audit.json)
và [integrity](../evidence/runs/2026-12-12-operations-demo-v2-001/backup-integrity.json).
Giữ bản đầu và các staging cũ; không xóa lịch sử hoặc thử rollback bằng cách
reset main. Lượt backup đầu lúc cutover lỗi do native cleanup coi thư mục con
trong `private/backups` là file; chưa restore lúc đó. Đã chuyển nguyên vẹn4
file backup sang thư mục riêng, so hash không đổi rồi backup/restore thành công.

**SD-07 còn BLOCKED:** `chrome-devtools.list_pages` quá hạn60 giây dù người
dùng đã chọn cho phép kết nối Edge. Không có ảnh/thao tác UI trong run seed
này; HTTP không thay nghiệm thu browser. Không khởi động lại Edge hoặc mở
profile khác. Bước còn lại là kiểm đọc M02/M03/M04/M08 và tài chính trên Edge
khi kết nối dùng được. [Runbook demo](../implementation/demo_local.md) giữ lệnh
chạy, file tài khoản và danh sách ca có điểm tiếp tục; không cần seed khi mở Bench.

### PR vào develop — 12/12/2026

[PR #4](https://github.com/Baronger23/ERP.SmartHelpDesk/pull/4) chứa OI-D01–06,
UI M02/M03/M04/M08, seed và hướng dẫn Bench; đã merge vào develop. Tại thời
điểm mở PR đó, portal được giữ riêng theo phạm vi của lượt gửi đầu.

Theo yêu cầu tiếp theo của người dùng, nhánh `codex/portal-docs-integration`
gửi toàn bộ95 file còn lại: portal, bằng chứng CP, kịch bản demo và tài liệu
bảo vệ. Đã snapshot ở `28b7a55` rồi ghép develop `35b9f74`. Xung đột duy nhất
là `staff_home.py`: giữ điểm đến Guest/khách/nhân viên theo CP-D04 và hook chat
theo policy hiện có; giữ các thay đổi C UI/AI khác của develop. Không tự merge
PR mới hoặc chạy seed/migrate. Không diễn giải các câu no-push ở run cũ thành
trạng thái của lượt bàn giao mới.

[Run tích hợp](../evidence/runs/2026-12-12-portal-develop-integration-001/result.json)
ghi16 kiểm portal native và17 kiểm role/home/chat đạt trên site synthetic,
transaction luôn rollback. Bảy script offline đạt,188 Python và26 JS qua
kiểm cú pháp, không còn marker conflict. Native persona Knowledge Reviewer
chưa có ở fixture nên giữ NOT RUN. Ba browser harness dừng ngay ở thiếu module
Playwright, chưa mở browser/gọi model/ghi nghiệp vụ; không dùng chúng thay
chính sách Edge. Các ảnh/browser CP cũ vẫn là bằng chứng lịch sử, không phải
nghiệm thu browser của merge mới. Main59 bảng/33.150 dòng trùng trước/sau.

## Baseline được biết

Remote `develop@eeecbeb223ace94877b2ff3757c3979185ed1e08` được kiểm ở lượt khảo sát
30/11. Nhánh bàn giao `codex/c01-c06-delivery` chứa IC-02 và triển khai C cùng
bằng chứng kiểm thử; dùng Git/remote để lấy SHA và trạng thái push hiện hành.
Chưa ghi nhận merge hoặc triển khai live. Agent phải kiểm Git/runtime
lại trước thao tác tiếp theo. Code nằm ở `D:\PROJECT\ERP.SmartHelpDesk`; workspace
ERPNext upstream trước đó là repo khác, không dùng để viết custom app này.

## Chat nhanh cho Trợ lý nghiệp vụ — 12/12/2026

**Sửa yêu cầu “tự xuất kho” — CHAT-STOCK.** Bộ quy tắc bỏ sót tiền tố “tự”
nên câu trong kịch bản video bị đưa vào làm rõ US-44. Đã chặn yêu cầu ghi
trước thu thập mã với “tự/tự động/bạn ơi”, dùng lời giải thích rõ chỉ tra cứu
cho cả nhánh cục bộ và action từ model. 30 kiểm thử có mô phỏng đạt; Chrome
DevTools trên8002 đạt6/6 ca, gồm câu gốc, lặp, pending, tự động và tra cứu
trước/sau từ chối. Snapshot MariaDB chỉ đọc của7 nhóm hồ sơ giữ nguyên số
dòng và hash name/modified; không tạo run/proposal/chứng từ kho. Quyền Tech
và tool ghi không đổi. [Run](../evidence/runs/2026-12-12-chat-stock-action-001/result.json)
giữ lỗi trước sửa, ảnh từng bước sau sửa và giới hạn; không suy ra toàn bộ
cách diễn đạt đều được nhận diện hoặc PDF đã được kiểm đầu-cuối.

Đã triển khai popup chỉ tra cứu, nhận diện US-41–48 phía server và hỏi lại khi
thiếu hoặc trùng mã hồ sơ. Chrome trên site demo `8001` xác minh 16 ca, gồm
quyền KTV, ranh giới phiên, số liệu kho và bố cục mobile. Xem
[quyết định phân quyền](../design/ai_architecture/07_security_and_human_approval.md)
và [kết quả kiểm](../evidence/runs/2026-12-12-agent-chat-002/result.json).

Lượt rà guardrail bổ sung sửa câu ngoài chủ đề lẫn mã máy, phân biệt báo cáo
lỗi với KPI, ngăn dùng lại mã cũ hoặc tự điền sai vật tư/kho khi người dùng
đã nêu mã. Chrome DevTools kiểm 54 ca và thêm 64 tổ hợp vai trò–nghiệp vụ
qua API thật. Đối chiếu MariaDB xác nhận 44 câu hỏi cần chặn hoặc làm rõ
không phát sinh lượt, còn 12 lượt chạy đều chỉ đọc.
[Bằng chứng guardrail](../evidence/runs/2026-12-12-agent-chat-guardrails-002/result.json).

Popup nay dùng chung trên Trợ lý nghiệp vụ, Công việc của tôi và Tri thức kỹ
thuật. Chrome xác nhận bốn ca về bố cục, gửi câu hỏi và hiển thị theo quyền.
Ma trận quyền 64 tổ hợp đạt sau khi dùng chung điều kiện hiển thị.
[Bằng chứng dùng chung popup](../evidence/runs/2026-12-12-agent-chat-pages-001/result.json).

Desk có nút **Hỏi trợ lý** ở Smart Helpdesk, M01–M10 và các trang chuyên biệt
của app. Chrome kiểm bốn ca về điều hướng, vùng thao tác cạnh cột chat, biểu mẫu
ở 1280 px, hộp thoại ở 390 px và quyền KTV. Bốn ca hồi quy trên các trang nhân
viên cũng đạt.
[Kiểm Desk](../evidence/runs/2026-12-12-agent-chat-desk-003/result.json) ·
[Hồi quy trang nhân viên](../evidence/runs/2026-12-12-agent-chat-desk-web-regression/result.json).

Chat trả lời câu hỏi giải nghĩa mã và giữ riêng thông tin đang chờ của từng
nghiệp vụ. Chrome kiểm bốn ca, gồm đối chiếu đúng WO, khoảng giờ và kỹ năng
sau khi tiếp tục tra lịch. 38 ca hồi quy guardrail đạt.
[Kiểm ngữ cảnh](../evidence/runs/2026-12-12-agent-chat-context-001/result.json) ·
[Hồi quy guardrail](../evidence/runs/2026-12-12-agent-chat-context-guardrails/result.json).

Đã xử lý cách nói “điều tra lịch làm” và câu gộp “mã lệnh công việc là gì
kiếm ở đâu”. Chrome kiểm lại bốn ca giữ ngữ cảnh và 38 ca guardrail.
[Kiểm câu hỏi thực tế](../evidence/runs/2026-12-12-agent-chat-context-002/result.json) ·
[Hồi quy guardrail](../evidence/runs/2026-12-12-agent-chat-context-guardrails-002/result.json).

Các câu chưa nhận diện được bằng quy tắc cục bộ dùng Bedrock để phân loại
nghiệp vụ hoặc trường cần giải nghĩa. Server kiểm JSON, quyền và tham số trước
khi tra cứu. Chrome đã kiểm sáu ca ngữ cảnh và diễn đạt, cùng 38 ca hồi quy.
17 kiểm thử Bedrock có mô phỏng đạt, gồm đầu ra sai schema và lỗi nhà cung cấp.
[Kiểm diễn đạt mới](../evidence/runs/2026-12-12-agent-chat-semantic-002/result.json) ·
[Hồi quy guardrail](../evidence/runs/2026-12-12-agent-chat-semantic-guardrails-002/result.json).

Ma trận Chrome với ba cách hỏi tự nhiên cho mỗi US-41–48 đạt 42/48.
US-42, US-44 và US-48 có ca định tuyến sai hoặc làm rõ chung. Ba ca thiếu
quyền trả làm rõ chung thay vì từ chối. MariaDB xác nhận không có lượt xử lý
được tạo cho các câu trong lần chạy này.
[Ma trận Bedrock US-41–48](../evidence/runs/2026-12-12-bedrock-us41-48-001/result.json).

Tiêu chí Bedrock tách lịch sử một máy khỏi phát hiện PM, kiểm độ phù hợp
linh kiện khỏi tính lượng cần mua, và nguy cơ trễ cam kết khỏi lịch nhân sự.
Máy chủ giữ mã nghiệp vụ để kiểm quyền kể cả khi model kèm trường gợi ý.
Trên cổng 8001, lượt kiểm lại đạt 60/60, gồm cả sáu ca lỗi cũ và 12 lượt với
cách diễn đạt mới. MariaDB ghi nhận 0 lượt tra cứu cho 30 câu thử. Bộ
guardrail đạt 38/38 và kiểm thử Bedrock đạt 21/21. Bộ hội thoại đạt 5/6
trong lượt kiểm cuối. Câu ngoài nghiệp vụ về nấu ăn nhận câu hỏi làm rõ
và dừng trước tra cứu.
[Ma trận sau sửa](../evidence/runs/2026-12-12-bedrock-us41-48-004/result.json) ·
[Guardrail](../evidence/runs/2026-12-12-bedrock-route-guardrails-002/result.json) ·
[Hội thoại](../evidence/runs/2026-12-12-bedrock-route-conversation-002/result.json).

US-42 giữ lệnh sửa có thời điểm khôi phục gần nhất trong cửa sổ lịch sử 5 lệnh.
Lớp trả lời US-41–48 dùng mã nguồn do Bedrock xếp và dữ kiện do server dựng.
Chrome cổng 8001 xác minh cả ba ca, gồm máy DEMO-AIR-001 có biên bản thay lọc,
máy thiếu biên bản và mở lại lượt cũ. 16 ca hồi quy trình duyệt và 23 kiểm thử
Bedrock đạt. API US-42 trực tiếp cũng trả đúng biên bản ca sửa qua HTTP.
[Kiểm lịch sử sửa](../evidence/runs/2026-12-12-grounding-repair-001/result.json) ·
[Hồi quy US-41–48](../evidence/runs/2026-12-12-grounding-us41-48-regression/result.json).

Đối chiếu Chrome với hồ sơ gốc trên cổng 8001 đạt 15/17 ca. Tám ca chuẩn
US-41–48 khớp trường đối chiếu. Hai nguồn tri thức mâu thuẫn được báo rõ
và đã thu hồi sau kiểm. Còn lỗi US-46 dẫn finding của kỳ khác vào kỳ
chưa có finding, và US-48 gán giờ tiếp nhận vào `deadline` của tool khi
hạn khôi phục đang trống. Mã lượt, dữ liệu đối chiếu và ảnh lưu trong
[bằng chứng tổng hợp](../evidence/runs/2026-12-12-source-audit-us41-48-003/result.json).

US-46 đã giới hạn finding và biên bản theo kỳ được chọn. US-48 dùng
trường hạn khôi phục và trả `null` khi hồ sơ trống. Browser cổng 8001
đạt cả ba ca chọn tự động từ dữ liệu trong quyền đọc. Bộ hồi quy
US-41–48 đạt 16/16 và bộ kiểm Python đạt 25/25, gồm trường hợp có hạn
và trường hợp trống hạn qua JSON Schema.
[Phạm vi kỳ và hạn](../evidence/runs/2026-12-12-scope-deadline-001/result.json) ·
[Hồi quy](../evidence/runs/2026-12-12-scope-deadline-regression/result.json).

Gợi ý trong chat dùng định dạng và cách tìm trường trên site hiện tại.
US-46 dẫn nhãn mức độ và trạng thái gốc, với phân loại `null` khi chưa có
ánh xạ. Chrome cổng 8001 đạt ba ca về nhập lịch, tra vật tư và finding có
nhãn mới sinh khi kiểm. Ba ca hồi quy phạm vi kỳ và hạn, 54 ca hồi quy
chat và phân quyền, cùng 26 kiểm thử Python đều đạt. Ma trận Bedrock đạt
60/60 khi hỏi 30 cách diễn đạt với vai trò đủ quyền và thiếu quyền.
[Gợi ý và nhãn mới](../evidence/runs/2026-12-12-chat-dynamic-data-003/result.json) ·
[Phạm vi kỳ và hạn](../evidence/runs/2026-12-12-chat-dynamic-pm-regression-002/result.json) ·
[Hồi quy chat](../evidence/runs/2026-12-12-chat-dynamic-regression-003/result.json) ·
[Ma trận Bedrock](../evidence/runs/2026-12-12-chat-dynamic-bedrock-matrix-002/result.json).

## Nghiệm thu Trợ lý và Tri thức trên site demo — 11/12/2026

Trên `shd-test.fresh.localhost:8001`, Chrome kiểm đủ US-41–48, năm luồng duyệt
và lưu nháp, các ca chặn truy cập và vòng đời nguồn PDF chữ, PDF scan, Markdown.
Hai lượt đối chiếu hoàn tất 24 ca theo phạm vi demo. Quy tắc tách tác giả khỏi
người công bố đã được xác nhận. Nguồn QA đã thu hồi sau khi kiểm trích dẫn và
quyền đọc lại. [Kết quả và giới hạn](../evidence/runs/2026-12-11-shd-ai-full-001/result.json).

## Nhánh tích hợp nhóm — 08/12/2026

`codex/team-integration` chứa Portal và AI tại `4b9135b`, nhánh B tại
`6787490` và nhánh C tại `582e3fd`. Bản vá tích hợp `21f470e` nối bộ
tính sẵn sàng vật tư theo lượng còn cần với M03, IC-03 với lịch cảnh báo và
Payment Entry với KPI tài chính. Hồi quy sử dụng các site `shd-test.*` độc lập
trên Bench. [Kết quả Bench](../evidence/runs/2026-12-08-team-integration-bench-001/result.json)
và [kết quả Chrome](../evidence/runs/2026-12-08-team-integration-browser-001/result.json)
ghi phạm vi đã chạy và chứng từ mẫu.

## Tình trạng công việc

Portal ERP được mở rộng theo yêu cầu 11/12/2026: xem
[plan](customer-portal/plan.md), [CP-D01/02](../decisions/customer-portal.md),
[CP01–CP09](customer-portal/acceptance.md). **Implemented / Verified local** trên
`codex/customer-portal`: [run CP](../evidence/runs/2026-12-11-customer-portal-001/result.json),
[40 bước và ảnh](../evidence/runs/2026-12-11-customer-portal-001/screens.html).
Khách A tạo Request `8gdsaimf85`, duyệt dự toán `8p76q4smub`, nghiệm thu WO
`8p6ll7ail7` trên Edge; đối chiếu một biên nhận mỗi thao tác, đúng actor.
Hợp đồng/thiết bị scoped; hóa đơn dịch vụ 120, đã thu50, dư70 khớp native.
Khách B bị chặn nguồn A; Finance revoke bỏ cả invoice/detail/balance; nhân viên
về Desk. Mobile390px và lỗi đọc/khôi phục đã kiểm. Giữ FAIL trung gian (nhãn
Active, thời gian client, popup Frappe) và lần sửa/kiểm lại; setup site trắng
và thao tác công cụ bị chặn được ghi riêng. Chỉ dữ liệu synthetic trên site mới
`shd-test.customer-portal-1211.localhost`; không reset site dev, chưa commit/push,
không suy production UAT, realtime Desk hoặc toàn bộ A/B/C Done.

Theo phản hồi UI cùng ngày, đã chuẩn hóa role khách cũ và cấp tài khoản Website
User riêng cho đúng xưởng demo trên site hiện tại; mật khẩu giữ ngoài Git.
Sửa outer container để header chạm mép phải, làm lại form theo hai nhóm thông tin,
thêm ngữ cảnh thiết bị và bộ đếm. [Run CP10/CP11](../evidence/runs/2026-12-11-customer-portal-ui-002/result.json)
ghi login, geometry desktop/mobile và một Request demo mới `sir4slrok9` do khách
gửi qua form. Các thay đổi operations-input-assist song song được giữ nguyên;
không chuyển/reset nhánh hoặc claim đã có review/merge.

| Phần/lát | Status | Bằng chứng hiện có | Còn thiếu / bước tiếp |
|---|---|---|---|
| Khung tài liệu DOC-GOV-001 | Verified (documentation) | Docs home/AGENTS/rule/manifest/task pack; checker đạt, 9 kiểm thử công cụ đạt. [Run artifact](../evidence/runs/2026-11-30-docs-001/result.json) | Duy trì theo rule; kết quả này không xác minh nghiệp vụ/runtime và không làm C01–C06 Done. |
| 15 quyết định C-D01…15 | Selected | [Sổ quyết định](../decisions/c01-c06.md), gồm C-D15 sau finding R05 | Áp dụng vào từng lát; không hỏi lại lựa chọn. Chưa có team review/merge được ghi nhận. |
| S00 — Bench baseline | Verified (native) | [Baseline trắng](../evidence/runs/2026-11-30-baseline-004/business_validation.json): Frappe 16.33.1/ERPNext 16.34.2, Python 3.14.10/Node 24.22.3, MariaDB 10.11.14; 21 integration tests, concurrency, HTTP, ba flow theo vai trò và AI context đạt | Bản app gốc từ archive eeecbeb; các lượt dựng/keep-site lỗi giữ trong evidence, không thay PASS của site trắng. |
| S01 — IC-02 v1/v2 | Verified (native/HTTP) | [Run cuối trên site trắng](../evidence/runs/2026-11-30-delivery-011/result.json), [contract](../implementation/contracts/IC-02/README.md); v1 giữ semantics, v2 custody/remaining; schema kiểm được DTO runtime | UI hồi quy giao Muse, không suy thành toàn bộ C01 Done. |
| S02/S02b — C02 | Implemented; browser verified một phần | Native 011 đạt count/freeze/recount; Muse M03/M05/M06 có evidence cũ. [R01 browser mới](../evidence/runs/2026-12-02-browser-r01-001/result.json) trực tiếp thấy chặn count1/hold2, rồi manager release và duyệt hợp lệ; 21 ảnh và native reads xác nhận | R01 đã PASS trong nhánh bổ sung; không suy toàn bộ T09–T11 hoặc C02 Done. |
| S03 — C01/C05 | Implemented; browser verified một phần | Native 011 đạt return/race/fault; Muse M01–M04/M17/M18 ghi nhận trả1, scope, xóa bảng cũ và mobile dùng được | R04 mất phản hồi mạng được người dùng loại khỏi đợt browser02/12; không tính PASS. B02 mobile là ghi nhận không chặn. |
| S04/S05 — C03/C05 | Implemented; browser verified một phần | Muse M07–M10 có evidence cũ; [R02 mới](../evidence/runs/2026-12-02-browser-followups-001/result.json) thấy server chặn tự duyệt với hai role và native Submit; checker khác duyệt thành công | R02 PASS cho nhánh bổ sung; không suy toàn bộ C03 Done. B01 email site test vẫn là ghi nhận không chặn. |
| S06/S07 — C04/C05 | Implemented; R05 fixed và retest PASS | Giữ [run FAIL](../evidence/runs/2026-12-02-browser-followups-001/result.json); guard C-D15 có [11 native tests PASS](../evidence/runs/2026-12-02-cancel-gate-001/result.json), [browser retest mới PASS](../evidence/runs/2026-12-02-browser-r05-retest-001/result.json) | C-BR-001 fixed/verified local; code chưa commit/push. Không suy toàn bộ C04/C05 Done hoặc production accounting/thuế đã duyệt. |
| S08 — C06 | Implemented; browser verified một phần, domain QA còn thiếu | [R03 mới](../evidence/runs/2026-12-02-browser-followups-001/result.json) thấy chặn WO chưa accepted và tự publish; lesson từ WO accepted được reviewer khác publish; A tìm1/B tìm0 và URL denied; revoke rồi A tìm0 | R03 PASS cho nhánh lesson/approved search; chưa thay layout catalog độc lập, A05 model evaluation hoặc domain expert review. |
| S09 — tích hợp/UI/upgrade | Implemented; browser QA PARTIAL | [Migration bản cuối hai lần](../evidence/runs/2026-11-30-upgrade-002/result.json) giữ hash 28 bảng cũ; [restore DB/files](../evidence/runs/2026-11-30-restore-001/result.json), [rollback DB/source cũ](../evidence/runs/2026-11-30-rollback-001/result.json) đạt. Native 011 có14 mục runner PASS, gồm44 unittest cases; Muse báo19 PASS/1 NOT RUN | [Review tiếp nhận](../evidence/runs/2026-11-30-muse-review-001/result.json) giữ PARTIAL; follow-up trong [phiếu Muse](c01-c06/muse.md). Portal A01 và independent review T46 chưa đủ bằng chứng. |
| Nhóm A/B ngoài giao điểm với C | Not assessed | [Phân công](../implementation/phan_cong_3_nguoi_hoan_thien_du_an.md) và [contract](../implementation/contract_tich_hop_nhom_3_nguoi.md) | Không suy trạng thái từ việc chưa thấy commit hoặc từ kết quả test cũ. |
| UX01 — thao tác theo ca | In progress; tổng quan chỉ đọc đã kiểm | Thực hành có hướng dẫn01/12 bộc lộ việc nhập ID/JSON, picker User rộng, lỗi khó hiểu và ký hiệu tiền sai; [phạm vi UX](c01-c06/plan.md#11-ux-ghi-nhan-tu-thuc-hanh-co-huong-dan) | Đã triển khai/kiểm lát tổng quan chỉ đọc theo C-D20; form ghi theo vai trò/trạng thái và tài chính còn tiếp. Giữ các gate nghiệp vụ và evidence cũ. |

Mốc kiểm chứng hiện hành là [native/HTTP 011](../evidence/runs/2026-11-30-delivery-011/result.json)
và [offline/docs/schema/lint](../evidence/runs/2026-11-30-validation-001/result.json).
Giữ các lượt FAIL trước để đối chiếu. Metadata Git của vài run đầu chưa lấy được
do WSL safe-directory; không dùng chúng thay nhận dạng source đầy đủ ở run cuối.
Muse đã trả [run browser](../evidence/runs/2026-11-30-muse-ui-001/result.json),
291 file, 20 case records: **19 PASS / 0 FAIL / 0 BLOCKED / 1 NOT RUN** theo
báo cáo gốc, overall **PARTIAL**. [Review độc lập](../evidence/runs/2026-11-30-muse-review-001/result.json)
đối chiếu artifact và 7 nhóm trạng thái cuối bằng native reads; không chạy lại
batch UI. Nhánh thiếu của M06/M10/M15 và negative cancel M13 vẫn chưa được chứng
minh dù ca mẹ báo PASS. Ba ảnh được dẫn thiếu, timestamp bắt đầu trước fixture,
tổng M20 không nhất quán và code_ref Muse thiếu digest diff/app hash; giữ nguyên
artifact gốc, không sửa hồi tố. Tại mốc review30/11, app khớp toàn bộ file manifest native011;
điều này không chứng minh byte nguồn trong thời gian Muse chạy.

## Bước tiếp theo đã chọn

Ca thực hành có hướng dẫn ngày01/12 đã hoàn tất: Request `lrm5vku72r` Closed,
WO `q5segem5qj` Customer accepted, xuất dùng1, invoice00005 Paid120, hai PE50+70.
[Kiểm tra cuối chỉ đọc](../evidence/runs/2026-12-01-walkthrough-001/result.json)
đạt9assertions, gồm income120 và invoice không tạo SLE; người dùng tự thao tác
browser và gửi ảnh/text. Trong ca đã sửa scope hồ sơ KTV và quyền chọn Price List
của fixture riêng, cùng patch restore gate. Đây là một happy path có sẵn vật tư,
không tính phí công, VND demo không thuế; không đóng các gap R01–R05 hoặc toàn C.

1. R01–R03 đã PASS ở các run02/12 bên dưới. R05 FAIL cũ đã được sửa guard và
   retest PASS bằng fixture mới. Người dùng loại R04 về mất phản hồi mạng khỏi
   đợt browser này; không tìm công cụ hoặc chạy thêm ca mạng. Xem [phiếu browser](c01-c06/muse.md).
   Dataset ban đầu đã tiêu hao; không tái chạy preflight đầu hoặc reset nó dù
   hạn 02/12/2026 17:51:58 UTC+7 chưa tới. Giữ các fixture mới đã tiêu hao để truy vết.
2. Giữ B01 cấu hình email và B02 khả năng tìm nút mobile là ghi nhận không chặn;
   không sửa code hoặc cấu hình SMTP trong lượt review. Chỉ mở hồi quy rộng khi
   có bug/code thay đổi; native suite không cần chạy lại cho cập nhật tài liệu.
3. Ghi handoff giao điểm A/B, không thay bước portal hoặc domain/model review bằng
   thao tác Administrator và không đánh dấu toàn bộ T01–T46 PASS từ suite hẹp.

Baseline tài liệu/quyết định C đã đủ để agent tiếp tục mà không hỏi lại 14 điểm.
C01–C06 chưa được đánh dấu Done ở thời điểm này.
Ngày01/12 có patch local cho gate restore theo C-D10: KTV không cần Finance để
xác nhận khôi phục, vẫn kiểm đúng approval hiện hành. [Run mới](../evidence/runs/2026-12-01-restore-gate-001/result.json)
đạt6finance native cases trên site verify riêng. Người dùng đã thực hiện restore
trong ca học ở run walkthrough001; code này mới hơn commit71ace0d, chưa push. Bằng chứng cũ không
tự xác minh toàn bộ diff mới.
Code có thể đưa lên nhánh riêng để review và phối hợp kiểm bổ sung. Việc push
không đóng các khoảng trống nghiệm thu, không đồng nghĩa merge vào develop
hoặc cho phép triển khai production.

## Điểm tiếp tục khi đổi phiên — 02/12/2026

- Repo thực: `D:\PROJECT\ERP.SmartHelpDesk`, khác workspace upstream
  `D:\PROJECT\erpnext`. Nhánh `codex/c01-c06-delivery`, HEAD đã push `71ace0d`.
  Có thay đổi chưa commit: commercial.py, operations.py, finance_delivery.py,
  decision/tracker/plan/muse; script prepare_walkthrough và3run evidence01/12.
  Giữ nguyên toàn bộ; chưa tự commit/push/merge hoặc reset.
- Người dùng mới học kiểm thử, cần giải thích mục đích trước mỗi bước và hướng
  dẫn một ca/lượt. Phạm vi được giao là C01–C06 theo file phân công. Ca vừa học
  chủ yếu C04/C05 và một phần C01; M01–M04/M10 là dependency minh họa, không nhận
  thay toàn bộ việc nhóm A/B. Gợi ý trang chi tiết ca UX01 mới Proposed; cải thiện
  trực tiếp trong scope C05 trước, không coi trang tổng hợp toàn sản phẩm là task đã giao.
- Ca học đã kết thúc, không tiếp tục submit hoặc thu thêm: Request `lrm5vku72r`
  Closed; WO `q5segem5qj` Customer accepted; invoice `ACC-SINV-2026-00005` Paid120;
  PE `ACC-PAY-2026-00004`/`00005` lần lượt50/70. Native post-state9checks PASS.
  Tài khoản/ID/master/file password riêng trong input của walkthrough-prep-001;
  không in giá trị credential, không reset hoặc tái sử dụng input đã tiêu hao.
- Bug restore thực: KTV có Service/Inventory nhưng không Finance bị chặn khi xác
  nhận khôi phục. Local patch đưa restore vào gate nội bộ C-D10 như consume/start;
  giữ các kiểm hash/expiry/authority và quyền đọc Finance. Run restore-gate-001
  có6native tests PASS; người dùng sau đó thực hiện restore thành công trên UI.
- Lỗi fixture đã sửa riêng: scope customer/site của hồ sơ KTV; dispatcher cần
  quyền chọn Customer/Company native; accountant cần read/select Price List.
  Không xem các điều chỉnh fixture này là bằng chứng bộ quyền tối thiểu production.
  Customer có Desk role chỉ để thực hành, không chứng minh portal A03.
- Vướng UX còn lại: nhập mã/hash/JSON, picker liệt kê mọi User, ký hiệu rupee trên
  form SHD dù currencyVND, Evidence bị bọc JSON, trang trắng thoáng qua sau command.
  Chưa sửa UI rộng; ghi quan sát trong mục11 của plan, không tự tuyên bố tất cả là bug đã tái hiện.
- Runtime: WSL Ubuntu-24.04, user shd, Bench `/home/shd/frappe-bench`, site
  `shd-test.final.localhost`, web8000/realtime9000. Web đã restart sau patch bằng
  bench serve --noreload; phiên mới kiểm lại port/process, không kill/restart mù.
  Dùng site verify/disposable riêng nếu cần native regression, không chạy runner
  drop/recreate trên final. Browser QA mặc định Codex trực tiếp theo cập nhật dưới;
  đọc report trước, không
  mặc định chạy lại20ca. Trạng thái mới: R01–R03 PASS, R05 retest PASS, R04 NOT RUN;
  xem cập nhật dưới.
- Điểm bắt đầu phiên mới: đọc AGENTS, tracker, file phân công phần C và phiếu Muse;
  xác nhận scope với trạng thái đã có. Sau đó hướng dẫn ca C01 đầy đủ (kho→xe→dùng
  một phần→trả thừa) hoặc ca C02/C03 với fixture mới khi người dùng chọn tiếp.

## Cập nhật cách kiểm thử browser — 02/12/2026

Người dùng chọn Codex trực tiếp thực hiện browser QA; không ưu tiên giao batch
Muse nữa. Chỉ dùng Muse khi người dùng yêu cầu riêng. Mỗi bước kiểm thử mới lưu
ảnh màn hình thực tế và giải thích nghiệp vụ, thao tác, expected/actual, actor
và ID chứng từ để sau này lập báo cáo luồng có ảnh từng screen. Quy trình tại
[testing](../governance/testing.md), format tại [evidence](../evidence/README.md).

Bản cập nhật quy trình này tự nó không phải bằng chứng PASS; lượt R01 thực tế
được ghi riêng bên dưới. Ca học đã kết thúc được giữ nguyên, không chạy
lại để lấy ảnh. Giữ diff chưa commit, chưa commit/push/reset hoặc mở rộng A/B.

## R01 — kiểm kê dưới lượng giữ chỗ — 02/12/2026

Codex trực tiếp chạy browser bằng keeper/manager riêng trên fixture mới,
không reset hoặc dùng lại ca học cũ. [Run R01](../evidence/runs/2026-12-02-browser-r01-001/result.json)
PASS: server chặn `STOCK_COUNT_BELOW_HOLDS` khi count1/hold2; native read ngay
sau từ chối xác nhận actual2/hold2, phiếu Draft và review Pending. Manager khác
maker release có lý do rồi duyệt cùng binding: reconciliation Submitted,
review Resolved, actual1/hold0; sổ kho có đúng nguồn reconciliation về quantity1.

WO `906s2k26kd`, hold `90csd1tect`, count `MAT-RECO-2026-00002`, review `cm92ch5o61`.
[21 ảnh và giải thích theo bước](../evidence/runs/2026-12-02-browser-r01-001/steps.json)
được lưu, gồm form trước gửi, lỗi bị chặn và trạng thái cuối. Gián đoạn upload
đã được người dùng bật quyền file URL; tiếp tục đúng phiếu nháp, không tạo lại.
Hash app được lấy sau lần bị chặn và ở cuối, khớp nhau; chưa có manifest trước
bước browser đầu. Đây là giới hạn metadata, không suy hash hồi tố.

R01 đóng gap browser cụ thể; R02–R05 còn mở. Không đánh dấu toàn bộ T09–T11,
C02 hoặc C01–C06 Done. Không thay code nghiệp vụ hoặc chạy lại native suite.

## R02–R05 — lượt browser tiếp theo — 02/12/2026

[Run followups](../evidence/runs/2026-12-02-browser-followups-001/result.json):
R02 PASS, R03 PASS, R05 FAIL, R04 NOT RUN; overall FAIL. Có
[35 ảnh và mô tả](../evidence/runs/2026-12-02-browser-followups-001/steps.json),
[bản xem theo bước](../evidence/runs/2026-12-02-browser-followups-001/screens.html),
[bug và cách tái hiện](../evidence/runs/2026-12-02-browser-followups-001/bugs.json).
Tổng với R01 là56ảnh. App manifest trước/sau khớp; không thay code nghiệp vụ.

R02 dùng PO `PUR-ORD-2026-00004`, supply `ha7tp3uikq`: maker có Purchasing/Manager
bị chặn tự duyệt và native Submit, checker khác duyệt cùng hash thành công.
R03 lesson `ll6jg3ot85` từ WO `ha78fe3gme` Customer accepted: chặn nguồn Planned,
chặn tác giả tự publish, reviewer khác publish/revoke; KTV được giao WO tìm1→0,
người B tìm0 và không đọc được URL A. Fixture tác giả ban đầu có role KTV chưa
được giao nguồn nên picker chặn đúng; chỉnh riêng fixture tác giả thành reviewer,
người đọc A dùng KTV được giao thật. Cảnh báo native Customer picker của B giữ
trong observation; không suy bộ quyền tối thiểu production từ lượt này.

R05 invoice `ACC-SINV-2026-00006`/PE `ACC-PAY-2026-00006` là fixture riêng, total120,
paid50/outstanding70 trước thử. Khi manager gọi `cancel_service_invoice`, invoice
thành Cancelled, PE còn Submitted50 nhưng references rỗng, charge Reconciled và
mất sales_invoice. Site có `unlink_payment_on_cancellation_of_invoice=1`; custom
command gọi native cancel chưa kiểm dependency trước. C-BR-001 cần chặn bằng
guard server độc lập cấu hình và regression trên site disposable, rồi retest
browser với input mới. Không sửa thủ công dữ liệu FAIL hoặc đổi Accounts Settings.

R04 không có route.fetch/abort/network interception trong API browser được cấp;
ghi NOT RUN, chưa gửi write, không dùng click nhanh/API PASS thay thế. Không
đánh dấu toàn bộ C01–C06 Done; ca học01/12 và evidence gốc giữ nguyên.

## C-BR-001 — sửa guard và kiểm lại R05 — 02/12/2026

Người dùng đã đồng ý sửa và retest. `cancel_service_invoice` kiểm linked PE/JE
draft/submitted trước native cancel, trả `PAYMENT_DEPENDENCY` khi còn reference,
độc lập native auto-unlink setting. Không đổi Accounts Settings hoặc core ERPNext.
Decision C-D15, plan/IC-04/T35 được cập nhật; giữ patch restore có sẵn và toàn bộ diff.

[Run trước sửa](../evidence/runs/2026-12-02-cancel-gate-before-001/result.json)
tái hiện thiếu guard. [FinanceDelivery sau sửa](../evidence/runs/2026-12-02-cancel-gate-001/result.json)
đạt11tests trên site verify riêng: PE unlink bật/tắt, draft PE, draft JE và unpaid
cancel/replay cùng các regression tài chính có sẵn. Không chạy runner drop/recreate.

[Browser retest](../evidence/runs/2026-12-02-browser-r05-retest-001/result.json)
PASS trên fixture mới: invoice `ACC-SINV-2026-00007`, PE `ACC-PAY-2026-00007`.
Server chặn PAYMENT_DEPENDENCY; native before/after xác nhận invoice còn docstatus1,
outstanding70, PE Submitted50/reference giữ nguyên, charge Allocated và GL không đổi,
SLE invoice0. Có [7 ảnh/mô tả](../evidence/runs/2026-12-02-browser-r05-retest-001/steps.json)
và [bản xem](../evidence/runs/2026-12-02-browser-r05-retest-001/screens.html).

C-BR-001 Fixed/verified local, chưa commit/push. Run FAIL và dữ liệu invoice00006
không sửa hồi tố. R01–R03 và R05 có browser proof tại các mốc nguồn đã ghi;
R04 không chạy và sau đó được người dùng loại khỏi đợt này như cập nhật dưới;
chưa kiểm race payment/cancel hai connection hoặc toàn bộ C.

## Điều chỉnh phạm vi R04 theo người dùng — 02/12/2026

Người dùng xác nhận không cần kiểm thử mạng chập chờn. Loại R04/M19 về mất
response sau commit và retry qua browser khỏi đợt kiểm thử hiện tại; trạng thái
thực thi vẫn NOT RUN, lý do hiện hành là ngoài phạm vi theo yêu cầu người dùng,
không phải PASS và không còn là blocker của đợt này. Không tiếp tục tìm/cài công
cụ fault mạng. Giữ bằng chứng/native retry và các guard idempotency hiện có.

R01/R02/R03 và R05 retest đã PASS tại các mốc nguồn ghi trong run; đợt bổ sung
đã xử lý xong trong phạm vi điều chỉnh. Không suy toàn bộ T01–T46 hoặc C01–C06
Done; các giới hạn domain/model, portal và review khác vẫn theo tracker.

## Kiểm tiếp các luồng C còn thiếu — 02/12/2026

Người dùng cho phép Codex thực hiện liên tục các nhóm còn thiếu bằng fixture mới,
lưu ảnh/giải thích từng bước và bổ sung báo cáo. Không chạy mạng chập chờn,
không replay ca học, không commit/push/reset hoặc mở rộng toàn phần A/B.

G01 custody browser [PASS](../evidence/runs/2026-12-02-browser-inventory-001/result.json):
manager khai nhu cầu2; keeper reserve2/chuyển xe2; KTV được giao start và consume1;
keeper trả1. [23 ảnh/mô tả](../evidence/runs/2026-12-02-browser-inventory-001/screens.html),
native cuối xác nhận Stores1/Van0, một use1 và một return1, issue cost100,
hold remaining0. WO `kqebck2v9d`, visit `u1j2sbklf2`, transfer/issue/return
`MAT-STE-2026-00031`/`00032`/`00033`. Phân công trước reserve bị chặn đúng;
sau reserve/chuyển xe thì Assigned/Started được. KTV không có grant Finance.
WO mới vẫn In progress/visit Started, kế hoạch còn1 sau trả; không tạo invoice
hoặc kết luận charge/KPI đã đối soát. Manifest đầu run lấy sau khai kế hoạch,
trước reserve/transfer/consume/return; giới hạn metadata ghi trong result.

G02 [run nhiều visit](../evidence/runs/2026-12-02-browser-inventory-002/result.json)
có22ảnh: assign ở Stores rồi chuyển2 sang Van, hai lượt dùng mỗi lượt1;
Stores0/Van0/hold0, issue00036/00037 mỗi phiếu100. Consume2 khi còn1 bị chặn,
native sau từ chối vẫn một use. T07 custody đạt trong phạm vi này; cả hai visit
thực lưu Completed nên chưa thay bằng chứng cho nhánh Incomplete của T08.
Run overall FAIL vì C-BR-002: route mới nhưng trang trống hoặc hiện visit cũ;
read-only reload khôi phục bản ghi đúng, không gửi lại giao dịch. Chưa xác định
nguyên nhân và chưa sửa code để ép PASS.

G03 [trả sau hết hạn/hoàn tất kỹ thuật](../evidence/runs/2026-12-02-browser-inventory-003/result.json)
PASS trong phạm vi ghi:18ảnh, chặn trả vượt/âm/stale/cùng kho/quarantine;
native sau5lần từ chối giữ Stores0/Van1/Reject1 và return0. Trả đúng1 thành công
`85i5ft1mpn`, transfer00042, Stores1/Van0, một use1/return1; WO6bgo16mfie vẫn
Technically complete. Native Submit draft issue00041 từ Reject bị guard
QUARANTINED_STOCK chặn; draft0 và Reject1 giữ nguyên. Các bước trước trả là
API/native prerequisites, không tính browser PASS. Chưa kiểm Closed/Cancelled,
wrong-WO hoặc mọi nhánh quarantine của T04 bằng run này.

G04 [run Incomplete](../evidence/runs/2026-12-02-browser-inventory-004/result.json)
có24ảnh: WO `93cma1gesl`, visit1 `9kfv286q8s` Incomplete dùng1; release phần
còn1 làm shortage1 và start tiếp bị readiness chặn, native vẫn chỉ1visit/1use.
Keeper reserve thêm1 `fh99p8ual1`, KTV start visit2 `g20vasjhk0`, consume1 rồi
finish Completed. Plan2/used2/remaining0/hold0/shortage0; native Stores0, đúng
2issue00044/00045. T08 nhánh Incomplete/thiếu thật/giữ bổ sung phần còn cần đạt.
Overall FAIL vì C-BR-003: mở reserve từ phiếu có expiry chứa microseconds hiện
cảnh báo định dạng ngày mặc định; nhập lại đến giây thì thao tác hợp lệ. Chưa sửa.

G05 đang chạy fixture mua bù mới `h772ad5fk7` (prep005), run
`2026-12-02-browser-procurement-001`: keeper reserve từ Reject bị chặn,
reserve Stores1 thành công `ih16th206j`, transfer hold1 vào Reject bị chặn.
Purchaser tạo demand5 `jk1u0g9u5k`, requisition phân bổ1/net4/MR00006, PO00005
qty4 rate100; manager khác người lập đã approve, demand Ordered revision5.
Manager đóng thiếu khi PO còn chờ nhận bị server chặn; reason trống bị UI chặn.
Chưa receive/close-short hợp lệ trong ca này; không replay các bước đã thành công.
Các nhóm còn lại chưa được đóng bởi các run trên. Không gọi C01–C06 Done.

### Bàn giao task Muse theo yêu cầu mới — 02/12/2026

Sau gián đoạn máy/môi trường, Codex kiểm WSL Stopped và khởi động đúng Redis
13000/11000, web8000/realtime9000; MariaDB3306 active. Không reset/migrate site.
Browser tải lại đúng demandjk1u0g9u5k Ordered revision5 và manager8c1856f3;
native recovery read giữ ca đang dở. Không tính sự cố môi trường là test fault mạng.

Người dùng yêu cầu chuẩn bị task/file tại máy để tự gửi prompt cho Muse qua SSH.
[Phiếu chi tiết hiện hành](c01-c06/muse.md#muse-tiếp-quản-các-luồng-c-còn-thiếu--02122026)
gồm MC01–MC18, dữ liệu sẵn sàng Batch1, nhánh cần fixture/persona riêng, ảnh từng
bước, expected/actual, native source và báo cáo. Prompt sẵn tại
`output/muse-c01-c06-handoff/Prompt-giao-Muse.txt`.
Ban đầu **Prepared**: Codex xóa bản nháp khi người dùng chọn tự gửi. Sau đó
người dùng chuyển lại kết quả Muse; Codex đã kiểm chứng độc lập bằng ảnh, dump,
script tại máy và native read lúc 16:55 ngày 02/12/2026.

Run `2026-12-02-muse-c-remaining-001` có 61 file, 32 bước, 25 ảnh; 24 bước
tham chiếu ảnh hợp lệ. Không đồng nghĩa 32 màn hình đều có ảnh. MC01/MC02/MC04
có bằng chứng PASS; tổng hợp của Muse là 3 PASS / 0 FAIL / 3 BLOCKED, PARTIAL.
MC03 đã thực thi nhưng nhận hàng hợp lệ bị lỗi quyền Account; MC05 chỉ đạt
nhánh menu purchasing, chưa chạy manager đóng thiếu; MC06 chưa có fixture nên
chưa chạy. Chống gửi lặp chưa được chứng minh vì lần nhận đầu đã bị từ chối.

Native hiện tại: demand `jk1u0g9u5k` Ordered revision6, ETA08/12/2026; PO00005
Submitted qty4 rate100, received0; MR00006 Submitted, PR0; Stores1/Van0/Reject1,
hold `ih16th206j` còn1. App source hash khớp snapshot trước Muse. Keeper thiếu
Account select/read được kiểm lại trực tiếp. Chưa đủ căn cứ kết luận B01 chỉ do
fixture: nghiệp vụ nhận hàng của persona kho tối thiểu đang bị chặn; cần rà hợp
đồng quyền và adapter, không tự cấp Accounts User hoặc bỏ kiểm quyền để ép PASS.
`inventory.receive_purchase` gọi mapper trước khi đặt ignore_permissions cho PR.

Đối chiếu lưu tại `docs/evidence/runs/2026-12-02-muse-c-review-001/` gồm
native-live.json và review.json. Giữ nguyên evidence Muse, ca cũ, code và quyền;
R04/M19 tiếp tục NOT RUN theo yêu cầu bỏ phần mạng chập chờn. MC07–MC18 chưa có
bằng chứng thực thi trong run này. Chưa cập nhật báo cáo Word tổng hợp.

### Sửa B01 và chuẩn bị kiểm lại trên fixture mới — 02/12/2026

Theo yêu cầu người dùng, B01 đã Implemented theo [C-D16](../decisions/c01-c06.md#c-d16--thủ-kho-nhậntrả-hàng-mua-không-cần-quyền-kế-toán):
keeper không nhận thêm quyền Account/Accounts User. `inventory.receive_purchase`
và `procurement.return_rejected_purchase` kiểm source/scope/company/item/kho trước
adapter posting native; khôi phục request trong finally, business actor ở SHD
Command/Event vẫn là keeper. Native PR owner/modified_by là tác nhân hệ thống,
không giả người tạo native là keeper. Không đổi Frappe/ERPNext core/schema/API.

Native verify riêng `2026-12-02-receipt-permission-004` **4/4 PASS**: keeper tối
thiểu nhận/retry/trả lỗi/mua bù, guard role/scope/quarantine/PO binding, rollback
và phục hồi session khi mapper lỗi, nhánh legacy Administrator. Các run001/002
FAIL trước sửa cuối giữ nguyên; run003 đạt3/3 trước bổ sung hồi quy legacy.
`handoff-ready.json` cùng run004 **29/29 PASS** kiểm fixture và bảo toàn ca cũ.
Browser sau fix vẫn NOT RUN, không đóng B01 browser acceptance trước khi Muse chạy.

Hai input mới, mỗi bộ demand5/allocated1/PO4×100 đã duyệt độc lập, PR0 và tồn
Stores1/Van0/Reject1:

- prep006: WO `gmnc6lq6fs`, demand `gmq1o300od`, MR00007/PO00006;
  dành MC03 nhận3+1 và MC05 manager đóng thiếu.
- prep007: WO `grpigjgt1f`, demand `grqlamov4k`, MR00008/PO00007;
  dành MC06 trả1 lỗi, đóng nguồn PO, mua bù/duyệt/nhận1 tốt.

Đường input đầy đủ tại [task Muse hiện hành](c01-c06/muse.md#tiếp-tục-sau-sửa-b01--02122026).
Native-ready nằm cùng mỗi input. `jk1u0g9u5k` và ca học đã Paid vẫn nguyên,
chỉ đọc; không nhận tiếp PO00005, không chạy lại MC01/MC02/MC04 để lấy ảnh.
Server ping kiểm thật200/pong; cần Muse preflight lại browser/site/source trước ghi.
Task và `output/muse-c01-c06-handoff/Prompt-giao-Muse.txt` đã **Prepared để người
dùng tự gửi**, Codex chưa dispatch/Started. Task yêu cầu ảnh từng bước UI, lời
giải thích nghiệp vụ, native đối soát từng mốc, run mới và tiếp các nhánh thiếu
MC07–MC18 có input riêng; bỏ mạng chập chờn. Chưa cập nhật Word tổng hợp, chưa
commit/push/reset. File handoff.md Muse001 được đăng ký evidence Reference trong
manifest, không sửa evidence lịch sử.

### Muse002 và sửa B02 để tiếp tục MC06 — 03/12/2026

Đối chiếu run `2026-12-02-muse-c-remaining-002`: PARTIAL, 2 PASS/13 BLOCKED/
1 NOT RUN; 59 steps, 24 ảnh, 77 file tại lúc review. MC03 và MC05 PASS; B01 đã
có browser evidence persona keeper không Accounts User. MC06 đã nhận3+1
(PR00006) và trả1 lỗi (PR00007), bị B02 trước đóng nguồn PO. Nhánh còn lại chưa
được coi PASS. Native live sau sửa vẫn khớp checkpoint: prep006 Closed short
rev7/tồn4/0/2; prep007 Partially fulfilled rev7/tồn4/0/1/usable4/thiếu1.

B02 **Implemented, native verified**, theo [C-D17](../decisions/c01-c06.md#c-d17--manager-đóng-nguồn-po-theo-quyền-shd-không-cần-quyền-sửa-po-native).
Không gán là lỗi fixture đơn thuần: native manager thiếu cả PO read/write; UI
Link và server write gate đều cản quyền manager nghiệp vụ. Form đóng nguồn dùng
Data prefill từ demand đã đọc; command kiểm role/Service/Inventory scope, revision,
state, reason, exact PO/company/item/kho trước native updater, audit dưới manager.
Không cấp native PO read/write, không thay role/grant, không sửa core/schema.

Run `2026-12-03-purchase-supply-permission-001`: **5/5 native PASS** trên verify
riêng, gồm manager profile giống prep007 và manager chỉ AIS Service Manager đều
không PO read/select/write/submit, full replacement, guard negatives và atomic
rollback, cùng hồi quy keeper B01. `dialog-check.json` đạt7checks offline UI
schema/default/không gọi lookup; không thay browser acceptance. `resume-ready.json`
đạt43checks chỉ đọc: checkpoint MC06 đúng, old005/prep006/ca học Paid giữ nguyên.
Browser sau sửa B02 vẫn NOT RUN; cache giao diện site đã clear để lấy form mới,
không reset hoặc migrate site.

Task hiện hành [tiếp tục MC06 sau B02](c01-c06/muse.md#tiếp-tục-mc06-sau-sửa-b02--03122026)
và prompt `output/muse-c01-c06-handoff/Prompt-giao-Muse.txt` đã **Prepared để
người dùng tự gửi**, chưa dispatch/Started. Tiếp tục chính demand grqlamov4k
revision7 sau trả lỗi: manager đóng PO00007 → purchaser mua bù1 → manager khác
maker duyệt → keeper nhận1 tốt; không replay nhận/trả đã xong, không tạo fixture
thay thế. Run Muse mới, ảnh từng bước và business explanation/native từng mốc.
Chỉ nhánh còn thiếu MC06 trong đợt này, không mở MC07–MC18 hoặc A/B. Bỏ mạng
chập chờn/R04/M19, giữ mọi diff chưa commit, chưa commit/push và chưa ghép Word.

### Review MC06 sau Muse resume — 03/12/2026

Run `2026-12-03-muse-mc06-resume-001` có53file/58steps/21ảnh (19ở thư mục
screenshots chính và2trong probe), không thiếu ảnh được tham chiếu. Muse tổng hợp
PASS; Codex đối chiếu ảnh/native và đọc live: **B02 browser PASS**, manager đóng
PO00007 dưới đúng actor mà vẫn không native PO read/write. **MC06 posting PASS**:
demand grqlamov4k Fulfilled rev11, allocated5/open supply0, tồn5/0/1; Supply
668e8rkj6n → MR00009/PO00008 qty1 → PR00008; maker purchaser khác checker manager.
Có đúng2PR nhận và1PR return, không lặp PR nhận/trả cũ. MC07–MC18 chưa chạy,
network fault ngoài scope; chưa ghép Word.

**Review tổng thể PARTIAL do C-BR-004 mới, mức medium:** ảnh cuối
`screenshots/mc06r-purchasing-final.png` hiển thị Nhận tốt3/Nhận lỗi ròng1, trong
khi đã nhận3+1 tốt và trả1 lỗi thì phải là4/0. `supply_queries.py` cộng qty và
rejected_qty của mọi PR mà không phân loại return lỗi: PR00007 có qty=-1,
rejected_qty=0, nên trừ nhầm accepted và chưa giảm rejected. Bin/SLE/allocation
đúng; lỗi nằm ở tổng hợp dữ liệu hiển thị, chưa sửa trong lượt review này.
Không ghi đè PASS do Muse báo; giữ evidence gốc và ghi giới hạn ở đây.
`details.net_quantity=4` là lượng cần mua ròng ban đầu (5 trừ allocated1), không
phải usable hiện hành; usable5 phải lấy theo allocation. Sáu bước FAIL lịch sử
có các lần tool/assert đọc sai trường được hiệu chỉnh sau; không vì thế bỏ qua
lỗi tổng hợp thật trên màn cuối. Không replay ca để sửa ảnh.

Đối chiếu: `docs/evidence/runs/2026-12-03-codex-mc06-review-001/review.json`.
Bước tiếp: sửa/read-only retest số tổng hợp sau return lỗi và bổ sung báo cáo;
không tạo thêm giao dịch trên ca Fulfilled đã xong. Giữ nguyên code/dữ liệu trong
lượt review, mọi diff chưa commit và các ca đã hoàn tất.

### C-BR-004 đã sửa, Codex trực tiếp kiểm browser chỉ đọc — 03/12/2026

Theo yêu cầu mới, `supply_queries.get_supply_status` đã sửa tổng accepted/rejected
theo PR is_return và cờ native return_qty_from_rejected_warehouse (C-D18). Return
lỗi có qty âm giảm rejected net thay vì accepted; normal/accepted/mixed return
giữ đúng phép tính Decimal. Không thay allocation/shortage, scope, dữ liệu PR,
Bin/SLE hay metadata demand lịch sử; không sửa Frappe/ERPNext core.

Run `2026-12-03-browser-procurement-summary-001` **PASS trong phạm vi C-BR-004**:
6/6 pure unit tests không tạo DB records, native/API chỉ đọc trước/sau và Codex
trực tiếp dùng Chrome bằng purchaser51faa76d kiểm ca MC06 đã xong. Màn hình thật
hiện **Nhận tốt4 / Nhận lỗi ròng0 / Đáp ứng5 / Còn thiếu0**, statusFulfilled rev11.
7ảnh mới và lời giải thích từng bước tại
[screens.html](../evidence/runs/2026-12-03-browser-procurement-summary-001/screens.html),
[kết quả máy](../evidence/runs/2026-12-03-browser-procurement-summary-001/result.json).

Native transaction đặt READ ONLY; business SHA trước/sau trùng
`63fd0e1abd46adf4935a7c20ef09b7b16769974c0c5a6e242ad478a3e57e9678`, toàn bộ
counts chứng từ/command/event được theo dõi không đổi, roles/grants giữ nguyên.
Fingerprint bao gồm old005, prep006, prep007, ca học Paid, Bin/SLE/hold/nguồn.
Không tạo MR/PO/PR/return/hold/visit/consume/invoice/payment mới hoặc replay nhận/
trả/mua bù. Cross-scope vẫn bị từ chối. Lỗi thao tác công cụ khi chuẩn bị login
được ghi riêng, không phải FAIL sản phẩm; không lưu secret hoặc file credential tạm.

C-BR-004 **Fixed + browser verified**; review PARTIAL trước đó được giải quyết
riêng cho lỗi này bằng run mới, không sửa/xóa evidence cũ. B01/B02 và MC06 giao
dịch giữ bằng chứng Muse; MC07–MC18/C-BR-002/003 chưa được suy Done. R04/M19 mạng
chập chờn vẫn ngoài scope; Codex chưa commit/push/reset, chưa cập nhật Word tổng.

### Kiểm nhanh MC15–MC18 chỉ đọc — 03/12/2026

Theo yêu cầu người dùng, Codex trực tiếp kiểm browser bằng dữ liệu/persona sẵn
có; run `2026-12-03-browser-mc15-mc18-quick-001` **PARTIAL, không có full-case
PASS**: MC15/MC16 có các nhánh đạt nhưng còn thiếu, MC17 FAIL, MC18 còn BLOCKED.
22bước/22ảnh mới và giải thích theo luồng tại
[screens.html](../evidence/runs/2026-12-03-browser-mc15-mc18-quick-001/screens.html);
[case-results.json](../evidence/runs/2026-12-03-browser-mc15-mc18-quick-001/case-results.json)
ghi rõ đã kiểm/chưa kiểm, không dùng các ảnh FAIL lặp làm số bug độc lập.

- MC15: purchaser51faa76d đọc PO00008, list chỉ PO00007/00008; URL PO00005 ngoài
  site bị controller từ chối; file synthetic riêng tư ngoài scope trả403.
  Export server guard chưa chạy vì không có flow/persona export phù hợp; chưa
  có fixture kho giới hạn và company độc lập. Chỉ ẩn nút không coi server PASS.
- MC16: filter hợp lệ có nguồn; Link không chọn được WO ngoài scope và xóa bảng
  cũ. KTV đọc tri thức ở390×844 được sau đóng sidebar, cuộn được và đã reset
  viewport. Không suy PASS mobile visit/consume, stale write/double-click hoặc
  đổi quyền sau đọc; cần fixture/ý định ghi riêng. C-BR-002/003 chưa sửa.
- MC17: reviewer đọc được lịch sử Revoked/version/source; KTV đọc được Published
  hợp lệ và bị chặn nguồn customerB. Native API catalog lọc đúng KTVA/B, reviewer
  có quyền đọc lịch sử. **C-BR-005 mới, medium:** Catalog tri thức và Desk search
  mở native List SHD Knowledge thay delivery catalog, thiếu controls lọc.
  **C-BR-006 mới, high:** KTVA mở native list/form và đọc Content của Draft
  `2cn8mdnim9`/Revoked `2co1t6v5rr`; đây là lỗi publication guard trong scope,
  không phải cross-customer leak (nguồn B vẫn bị từ chối). Ảnh21/22 thấy Content;
  native-publication-check xác nhận guard read=true cho Draft/Revoked. Sửa đường
  vào catalog đơn thuần chưa chặn được URL native đã biết. Hai bug còn OPEN,
  chưa sửa code trong lượt test này.
- MC18: static lesson `ll6jg3ot85` ngoài site bị chặn; chưa chứng minh nhánh
  Knowledge grant còn nhưng quyền WO nguồn bị rút sau đọc. Thiếu user/grant riêng
  cho revoke-after-read và wrong-model lesson; không thu hồi/sửa grant của R03
  đã hoàn tất. Nhánh browser guest/customer/multi-version lineage chưa đủ bằng
  chứng, không suy từ native API.

Business SHA/counts của các ca theo dõi, corpus/grants/roles/file fingerprint và
app source hash đều trùng trước/sau. Không tạo hoặc sửa giao dịch, không reset,
không đổi quyền/credential. Corpus sẵn có14record:6current/1future/7expired theo
thời gian kiểm, phân biệt effective window với publication status. Dữ liệu SOP
là synthetic, không đánh giá domain/A05. R04/M19 mạng chập chờn ngoài phạm vi;
không commit/push, chưa ghép Word. Ưu tiên gỡ C-BR-006, sau đó C-BR-005 rồi mới
kiểm tiếp các nhánh catalog và fixture còn thiếu.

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

## Chuyển sang UX01 — 04/12/2026

Người dùng cho phép commit/push phần đã hoàn tất và chuyển sang giao diện nếu
phần thiếu bằng chứng không chặn việc đó. Bản sửa C-D15–C-D19 và các evidence
browser/native hiện có được bàn giao trên nhánh codex/c01-c06-delivery; không
đồng nghĩa toàn bộ C01–C06 Done. Kiểm trước commit:14 unit thuần bộ nhớ,7 check
form mua hàng offline và docs checker PASS; không chạy lại giao dịch ca cũ.

UX01 được ưu tiên triển khai tiếp trong Desk: chọn ca, xem ngữ cảnh và nguồn,
đi tới vật tư/mua hàng/tài chính mà không sao chép mã. Quyền server, approval,
transaction và audit giữ nguyên. Các nhánh export/company/kho, revoke-after-read,
WO-source, guest/customer và lineage chưa đủ bằng chứng vẫn bắt buộc trước khi
kết luận nghiệm thu đầy đủ; chúng không chặn xây UI. Mobile ghi/stale/double-click
chỉ kiểm với fixture riêng khi được phép, không replay ca đã xong. C-BR-002/003
là lỗi UI còn mở cần xử lý trong đợt giao diện. R04/M19 mạng ngoài phạm vi.

### UX01 lát đầu đã triển khai và kiểm — 04/12/2026

Phần sửa C01–C06 và evidence đã commit/push thành công `ca93988` lên
`origin/codex/c01-c06-delivery` theo yêu cầu người dùng. Sau đó triển khai C-D20:
Desk **Tổng quan ca** (`/desk/shd-case`), shortcut/sidebar và nút từ WO. Chọn ca
xem bối cảnh, lượt tác nghiệp, vật tư giữ chỗ và nhu cầu mua, mở native source.
[Run UX01](../evidence/runs/2026-12-04-browser-ux01-001/result.json) và
[ảnh từng bước](../evidence/runs/2026-12-04-browser-ux01-001/screens.html)
ghi bản cuối browser PASS cho lát chỉ đọc; giữ2 lần context FAIL trung gian.
Ca học và MC06/số chứng từ SHA không đổi. Web/realtime bật, không bật scheduler.

UX01 **In progress**: mới có tổng quan đọc, chưa có form ghi mới, finance tổng hợp,
display names site/KTV hoặc next-action theo trạng thái. C-BR-002/003 chưa đóng;
các negative security/fixture còn thiếu vẫn giữ cổng nghiệm thu, không bỏ là
"không quan trọng". Bước UI tiếp: tên dễ đọc, hành động đúng trạng thái/vai trò
và form vật tư trong ngữ cảnh, rồi finance theo đúng quyền. Không chạy lại ca cũ.


## UI phần C — 11/12/2026

Nhánh local `codex/c-ui-workspaces`, base develop@2bbbc4a, có diff chưa commit:
M05/M06/M07/M09 dùng màn làm việc riêng theo khung module đã có, với bộ lọc,
thẻ tổng quan, tab và nguồn; sidebar C nối đúng Page. Không đổi command/API
hoặc cấp thêm quyền. [Evidence UI](../evidence/runs/2026-12-11-c-ui-workspaces-001/result.json)
lưu18 bước ảnh; đọc MC06, ca học, tab kho/finance và catalog. Giữ lỗi method
ban đầu/đổi phiên và retest manager; tổng nghiệm thu vẫn PARTIAL. Hash ca cũ,
stock/chứng từ và số command/event không đổi. Không ghi thêm giao dịch, không
kiểm mạng; mobile và persona matrix chưa kiểm. Chưa commit/push.

Lỗi chặn trước đó do site thiếu10 DocType,4 Page và2 Custom Field đã được đồng
bộ chọn lọc từ develop; API catalog/knowledge_catalog manager/KTV đọc được.
Đây là sửa cấu trúc môi trường, không phải cấp DocType/Accounts User cho persona.
Fixture khách hàng đã hết hạn07/12 giữ nguyên, không gia hạn để chốt PASS.


Tiếp UI form C11/12: menu thao tác kho/mua/kế toán lọc theo domain và catalog,
form nhóm thông tin, lời giải thích/ngữ cảnh, tự điền WO và mốc đối chiếu, bảng
File thay JSON bằng chứng, xác nhận bỏ nội dung chưa gửi. [Run form](../evidence/runs/2026-12-11-c-command-forms-001/result.json)
lưu22 bước ảnh và32 check offline PASS. Lỗi mandatory section thu gọn được ghi
FAIL rồi sửa/retest PASS. Chỉ kiểm mở/nhập/bỏ form bằng manager, không gửi nghiệp
vụ; hash các ca snapshot và số chứng từ giữ nguyên. Mobile/persona/live submit
còn NOT RUN. Giữ toàn bộ diff local trước đó, chưa commit/push.


Ưu tiên dữ liệu học tiếp: dùng tên khách/máy/kho/người dễ hiểu theo
[định nghĩa mẫu](../../scripts/tests/fixtures/c-friendly-demo.json),
Định nghĩa fixture không tự ghi. Theo yêu cầu tiếp theo, master và điều kiện Minh An C01 đã nạp ở run bên dưới; ca cũ giữ nguyên.
Giải thích C01–C06 bằng câu chuyện vật tư → mua bù → phí/công nợ → tri thức trước
khi hướng dẫn thao tác. Không dùng alias để khiến người học tưởng ca cũ đã đổi tên.


## Thực hành Minh An C01 — điểm tiếp tục

[Chuẩn bị](../evidence/runs/2026-12-11-minh-an-c01-teaching-001/result.json) và
[luồng custody đã thực hiện](../evidence/runs/2026-12-11-minh-an-c01-custody-001/result.json)
ở site final, WO `1qdtb5mval`. Người dùng đã reserve2 bằng Lan; sau đó yêu cầu
Codex tự làm tiếp: Mai assign Nam, Lan transfer2, Nam start/consume1, Lan return1.
Luồng minh hoạ này PASS trên browser,38 ảnh và20 đối chiếu native; không suy toàn
C01–C06 Done. Kho trung tâm1/xe0/cách ly0, mọi hold còn0, plan dùng1/đã dùng1.

Nguồn: root hold7blpl5hhht; xefhoq9r0ip8; visitgp8r9k3k5o; useh3r16ns3jj;
returnjqr6pblj7u; Stock Entry00049 opening,00050 transfer2,00051 issue1,00052 return1.
WO In progress/visit Started, chưa finish/restore/accept/invoice/payment. Không chạy
lại loader hoặc ca custody đã xong để bổ sung ảnh. Ca cũ/roles/grants/stock snapshot
không đổi. Global counters tăng đúng6 command,3 Stock Entry trong phần custody.

Giữ các lần quan sát tạm BLOCKED; đã đối chiếu nguồn trước gửi lại bàn giao và
chỉ1 transfer Applied. Ghi nhận UX chưa sửa: form trả default2 thay vì remaining1,
form assign end bằng start; đã nhập đúng trước gửi. Credential ngoài Git; không
mạng chập chờn, reset hay commit/push. Chờ yêu cầu mới, không tự mở finance/đóng ca.


### UI chi tiết custody — 11/12/2026

Theo yêu cầu mới, Reservation/Material Use/Material Return có trang chi tiết
đồng bộ: lượng ban đầu/còn giữ, đã dùng/trả, kho nguồn/đích, tên WO/site/item,
liên kết phiếu cùng ca/vật tư và mở trường gốc. Không thêm endpoint hoặc grant.
[Run chi tiết](../evidence/runs/2026-12-11-c-custody-detail-ui-001/result.json)
lưu20 ảnh,32 check form offline và đối chiếu chỉ đọc. Ba trang đạt bằng Lan;
run PARTIAL vì native Stock Entry báo thiếu quyền Stock Settings. Lookup User
thừa và đường quay về thiếu WO đã sửa/retest; giữ ảnh FAIL. Hash ca cũ/counts
không đổi, Minh An vẫn1/0/0, dùng1/trả1/hold0. Mobile/persona matrix chưa kiểm.
Không giao dịch mới, replay, kiểm mạng, sửa quyền hay commit/push.


### Stock Settings cho thủ kho — 11/12/2026

Đã bổ sung migration chọn lọc Read duy nhất cho AIS Warehouse Keeper trên
Stock Settings: native Stock Entry cần get_value/sample_retention_warehouse và
get_single_value/disable_serial_no_and_batch_selector. Không cấp Stock Manager,
Accounts User hoặc quyền ghi/xuất; native rules hiện có giữ nguyên. Chỉ gọi
sync_keeper_stock_settings_read trên site final, không sync/migrate toàn site.
[Run quyền](../evidence/runs/2026-12-11-stock-settings-keeper-read-001/result.json)
đạt22 kiểm native bằng Lan, gồm idempotency, hai source00051/52 và outside-scope
deny. Export mặc định của Custom DocPerm đã bị phát hiện/tắt và retest. Hash
ca cũ/counts/Minh An không đổi. Browser/ảnh mới BLOCKED: local browser access
unavailable trong chat (trước đó auto-review lỗi credit). Không chốt browser
PASS; run PARTIAL. Giữ báo cáo/ảnh cũ; chưa commit/push hay tạo giao dịch.


### Stock Settings — browser retest đạt, 11/12/2026

[Run mới](../evidence/runs/2026-12-11-stock-settings-browser-retest-001/result.json)
kiểm trực tiếp Chrome bằng Lan: Stock Entry00051 Material Issue1 từ xe và00052
Material Transfer1 xe→trung tâm đều Submitted, không lỗi Stock Settings.10 ảnh
nghiệp vụ/source/dòng hàng, giữ2 quan sát BLOCKED vì web dừng rồi bật lại. Không
worker/scheduler/migrate/reset. Hash ca cũ/counts/Minh An không đổi, không giao
dịch hoặc quyền mới. C-D21 browser nguồn kho verified trong phạm vi hai phiếu;
không suy toàn C01–C06 Done. Run BLOCKED cũ giữ nguyên. Chưa commit/push.


### UI chi tiết nhu cầu mua hàng — 11/12/2026

SHD Demand có trang riêng đồng bộ custody: tổng nhu cầu/đáp ứng/chưa đáp ứng,
đã đặt/nhận tốt ròng/lỗi ròng từ get_supply_status hiện có, tên WO/site/item,
ETA và nguồn chính/toàn nguồn. Giữ trường gốc/timeline, command server không đổi.
[Run](../evidence/runs/2026-12-11-demand-detail-ui-001/result.json) có17 ảnh Chrome
bằng acc.manager hiện có; ba ca đủ5, đóng thiếu1 và Ordered chưa nhận đạt. Mở
PO00008, toggle và M06 cùng WO đạt;32 offlinechecks, hash/counts/Minh An không
đổi. Không fixture/giao dịch/quyền mới, reset/migrate/kiểm mạng/commit/push.
Mobile/persona matrix và missing projection/null fallback chưa có browser proof.
Không suy toàn C03/C05 Done. Tên ca lịch sử giữ nguyên, không gán nhãn Minh An.


### UI dự toán và khoản phí — 11/12/2026

Estimate/Charge có trang chi tiết đồng bộ: ngữ cảnh WO/site, quyết định/hạn và
bảng dòng dự toán; nguồn/chính sách/giá vốn/đơn giá khoản phí; IC04 invoice và
phiếu thanh toán theo quyền hiện có. Không suy thu tiền từ charge Allocated,
không chia tổng invoice thành tiền thu riêng từng charge. Formatter local sửa
INR mặc định của trường gốc về currency hồ sơ, không sửa dữ liệu/cấu hình.
[Run](../evidence/runs/2026-12-11-finance-detail-ui-001/result.json) lưu20ảnh
manager, Approved/Awaiting và Allocated/Reconciled; giữ cacheBLOCKED/formatter
FAIL rồi retest. Invoice00005/PE00004 chỉ đọc.32 offlinechecks, toàn estimate/
charge/grants/roles/cases/counts/Minh An giữ nguyên. Không giao dịch, quyền mới,
network/reset/migrate/commit/push. Mobile/persona và các nhánh policy/Time/
Rejected/Superseded/fallback chưa kiểm; không suy C04/C05 Done.


### Giới hạn UI theo yêu cầu người dùng — 11/12/2026

Chỉ tiếp tục UI thuộc C01–C06/M05/M06/M07/M09. Không chỉnh giao diện A/B
(portal, tiếp nhận/SLA, điều phối/lịch, tác nghiệp/lượt/giờ công, thiết bị/PM,
KPI hoặc quản trị/AI). Các hồ sơ đó chỉ mở nguồn theo quyền khi cần đối chiếu.
Không xem việc nằm trong luồng C là ủy quyền thiết kế lại màn của A/B. Nếu phát
hiện UI A/B do Codex thêm trong đợt này thì chỉ gỡ đúng hunk của mình, giữ code
người khác, dữ liệu và diff local; không checkout/reset toàn file hoặc site.

Đối chiếu hiện tại: Page diff chỉ shd_materials/purchasing/finance/knowledge_catalog;
shared operations.js tổ chức C command profiles và6 detail C, không thay layout
Page A/B. Native navigation M02/M03/M04/M08 vẫn DocType baseline. Không có Page
A/B local được sửa cần rollback trong đợt UI này. Tổng quan ca là giao điểm đọc
C đã có từ trước, không mở rộng sang sửa workflow/giao diện B. Các giao dịch assign/
start từ buổi thực hành là dữ liệu lịch sử, không rollback dữ liệu để giới hạn UI.

UI C còn ưu tiên: chi tiết Stock Review/kiểm kê (C02), Demand Supply/nguồn mua
chính-bù (C03), Knowledge/nội dung-phiên bản-hiệu lực-reviewer/nguồn (C06); kế
hoạch vật tư/phân bổ nguồn có thể làm sau theo nhu cầu. C04 còn so sánh phiên
bản dự toán và nối nguồn phí công/bảo hành/goodwill theo bằng chứng/fixture.
PO/PR/Stock Reconciliation/Sales Invoice/Payment Entry là nguồn native thuộc
luồng C, giữ UI ERPNext, chỉ tối ưu điểm nối cần thiết. Không tự làm lại toàn bộ
ERPNext. Mobile/persona matrix là khoảng trống kiểm UI, không tính thành màn
chưa triển khai. Không bắt đầu các lát còn lại chỉ vì danh sách này.


### Hoàn thiện trang chi tiết C còn lại — 11/12/2026

Theo yêu cầu tiếp tục, đã thêm Stock Review, Demand Supply, Knowledge, Material
Plan Line, Supply Allocation; lịch sử nội dung các hồ sơ Estimate cùngWO; tab
kiểm kê/nguồn mua/phân bổ/dự toán và mở plan-line từM05. Catalog status/effective
đã Việt hóa nhãn, mãAPI giữ nguyên. [Run](../evidence/runs/2026-12-11-remaining-c-detail-ui-001/result.json)
36ảnh managerdesktop,5detail/nguồn/version1record/tabnavigation đạt;32offline
formchecks và JSsyntax đạt. Toàn Cdocs/StockReconciliation/Estimates/Charges/
roles/grants/cases/counts vàMinhAn unchanged. Không sửa UIA/B; không transaction
hoặc permission mới cần thiết, không reset/fullmigrate/network/commit/push.

Người dùng đã mở quyền tạo giao dịch/fixture và bổ sung quyền phục vụ công việc
khi cần; vẫn giữ ca cũ và giới hạn chỉ UI phầnC. Không coi là lý do cấp role
rộng vô điều kiện. Đợt này dữ liệu hiện có đủ, chưa dùng quyền mới đó. UI đọc
đã có4workspace+11detailC; không đồng nghĩa mọi nhánh nghiệp vụ/mobile/persona
Done. Pending kiểm kê/Replacement supply, nhiều bản cùngchuỗi, fallback/limit50
và các writes còn thiếu bằng chứng browser. Nội dung Knowledge hiển thịtext,
version family exacttitle/model/scope có giới hạn vàkhông suy toàn lineage.


### Rà UI và khả năng sử dụng C — 11/12/2026

[Run audit](../evidence/runs/2026-12-11-c-ui-ux-audit-001/result.json)
đọc 4 workspace và 11 detail C, 24 ảnh (4 ảnh tải/chuyển bố cục giữ riêng),
đối chiếu phân công C01–C06 và nghiên cứu NN/g/W3C. Đây là heuristic review
manager desktop với mẫu Knowledge 390px, không phải user study hoặc chứng nhận
WCAG. Có UI không đồng nghĩa đã dễ dùng hoặc toàn nghiệp vụ Done.

Kết luận UX PARTIAL: 15 finding, trong đó 2 P1: phiếu Released còn 0 vẫn cho
chọn dùng/trả/chuyển; form trả mặc định 2 theo lượng gốc dù còn 0. Chỉ mở form,
không gửi; không kết luận vượt kiểm server. Còn thiếu điểm vào dùng/trả theo ca,
lọc item/kho, tóm tắt cam kết/nhận theo nguồn mua và lịch sử ETA/đóng thiếu,
đối chiếu dự toán–phí–hóa đơn, so sánh bản dự toán và lọc phiên bản Knowledge.
Editor rich text/lesson field đã có nhưng đường Tạo bản nháp mở picker chung
mặc định SHD Site; cần cải thiện riêng điểm vào C, không sửa form A/B.

Thứ tự tiếp: action theo trạng thái và lượng còn → tên/ngữ cảnh/đơn vị/thông báo
→ các điểm nối/so sánh/lọc → persona, mobile và accessibility. Chưa sửa product
code trong audit. Hash state C/roles/grants và hash ca cũ/native counts trước–sau
trùng; Minh An cũng unchanged. Không giao dịch/quyền mới, không replay, không
test mạng, không commit/push. Mọi diff trước được giữ nguyên. Báo cáo ảnh và
đánh giá từng UI nằm ở artifact report của run; giới hạn chưa kiểm ghi rõ trong
result, không gán PASS từ ảnh hoặc từ nguồn mã.


### Mục tiêu UI theo nghiên cứu đang active

Người dùng giao hoàn thiện UI theo nghiên cứu UX01–UX15. [Mục tiêu/tiêu chí](c01-c06/plan.md#21-mục-tiêu-hoàn-thiện-ui-theo-nghiên-cứu)
gồm G1–G7; bắt đầu G1 phòng sai thao tác, không thu hẹp thành chỉ sửa2P1.
Chưa đạt mục tiêu toàn bộ. Điểm làm rõ từ handler: Released/Expired không đồng
nghĩa hết vật tư có thể trả; phải truy vết phần chưa dùng. Audit ghi đúng ca
Minh An đã dùng1/trả1 nên không còn trả, nhưng không dùng ca này để cấm trả
mọi phiếu Released. Giữ audit cũ làm lịch sử, không tự gán bug server.

### G1 custody — đã triển khai lát đầu

[Run](../evidence/runs/2026-12-12-c-ui-g1-state-guards-001/result.json) xác nhận
UI phân biệt còn giữ/còn vật lý chưa dùng; Released hết hàng không có lệnh ghi,
Released còn1 vẫn cho mở trả1, form source/quantity/revision có hướng dẫn và
khóa lượng sai.60offline/9native và ảnh manager đạt cho lát đã kiểm; toànrun
PARTIAL vì chưa toànG1/persona. Native Lan scope checks đạt, chưa Lan browser.
Query C-D22 chỉ đọc dùng chung phép truy vết với handler return, không đổi gate
ghi/grant/ledger. JS/Page cache và Python process cũ từng chặn retest; đã đổi
assetversion, clear-cache/FrappeCtrlShiftR và restart đúng web process; giữ ảnh
lỗi cũ. Web hiện session62379 cổng8000, socketio session51340.

Các hash ca cũ/native count/roles/grants và MinhAn vẫn trùng audit trước; không
giao dịch/quyền mới, không reset/migrate/network/commit/push. Giữ mọi diff cũ.
Mục tiêu UI đang active: tiếp G1 state actions ở C khác và G2 tên/đơn vị/ngày/
thông báo; sau đó G3–G7 theo plan21. Không thu hẹp mục tiêu thành lát custody.

### UI đọc và nối luồng C — 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-readability-001/result.json) thêm namedWO
picker, item/kho filter trongWO, dùng/trả tabs/source links, creationtimeline,
ngày/UOM/currency/unknown rõ, M06 disclosure và quyết định đóngthiếu/ETA gần
nhất, M09 versionfilter trướcpaging/directdraft tiếngViệt/facts table/safe
structuredSOP. Menu C giao catalog và state; primary readonly vềworkspace,
terminal không mời ghi lại. Không thay layout A/B; genericmaster vẫn hànhvi cũ.

83form/18display/10native/11DOM/schema đạt cho lát đã kiểm; browsermanager và
M05 320px mẫu. Đã sửa lỗi renderhistory trướcinit, HTTPcache và Userlookup gây
PermissionError/chuyển trang; giữ ảnhFAIL/retest. Không tự đọcUser để lấy tên,
không cấp thêm quyền. TênFile/nhãnprivate chỉ khi nativechođọc. Hash state C/
roles/grants/nativecasecounts và MinhAn trùng mốc G1, không giao dịch mới.
Bench thiếu jsonschema được xử lý bằng validator host sẵn có, không cài gói.

Mục tiêu vẫn ACTIVE/PARTIAL: G1 mọi form module tự mang nguồn/binding và guards;
G4 openSupply/nhận từngPO vàETAhistory; G5 approved–charge–invoice/estimate diff;
G6 lineage và author/reviewer UI; G7 toànpersona/keyboard/mobile/assistive còn
tiếp. Chưa commit/push/reset/migrate hoặc networktest. Web session44097:8000,
socketio51340, sourceversionhash bằng scripts/refresh_c_ui_assets.py.


## UI theo nghiên cứu — G4/G5 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-reconciliation-001/result.json) triển khai
per-PO open/net good/net bad, lịch sử nguồn mua/ETA/đóng thiếu và comparison
quote–fee–invoice/version. Manager22ảnh; lỗi lịch sử sai nguồn đã sửa/retest,
M07 Enter và320px mẫu đạt. 23native/6quote-permission/7unit/83form/18display/
5schema payload; ca cũ, native stock/accounting và role/grant giữ nguyên.
Fixture G5 độc lập thêm2dự toán qua6commands/14events, chưa thi công/invoice.
Mục tiêu G1–G7 vẫn In progress: form context ngoài custody, G6lineage,
G7persona/mobile/accessibility còn tiếp; không suy toàn C hoặc mục tiêu Done.
Không commit/push/reset/mạng chập chờn.


## UI theo nghiên cứu — form source 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-form-context-001/result.json) bổ sung tự
đọc source/revision/hash/timestamp form C, khóa gửi khi chưa đọc đúng nguồn;
10ảnh manager,99offlinechecks và preservation unchanged. Lỗi clear source
đã sửa/retest; bảng nội dung quote đã thêm, nhãn/UOM còn follow-up. Không
transaction/grant mới. G1quantity/source đầy đủ, G6lineage và G7persona vẫn
In progress; giữ mục tiêu active, không suy toànUI/C01–C06 Done.


## UI theo nghiên cứu — tri thức cùng nguồn 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-knowledge-family-001/result.json) nối
Knowledge theo nguồn/model/scope thay title, có owner/reviewer/hướng dẫn duyệt
chéo. Manager/Mai10ảnh;14pure/99form/18display/5native; mẫu320pxfocus đãsửa/
retest. Hai bản Knowledge fixture mới thêm3commands/3events, ca cũ/quyền không
đổi. G1/G2/G7 còn việc; không suy toàn mục tiêu UI hoàn tất hoặc quan hệ thay
thế khi schema chưa lưu nó. Không commit/push/reset/mạng chập chờn.


## UI theo nghiên cứu — dự toán cho khách 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-quote-customer-001/result.json) Linh10ảnh:
name/UOM/diff và form quyết định, quay đúngcổngkhách; optionalItempopup và
Selectdefault đã sửa/retest, quyền giữ nguyên. 112form/18display/14family/
7unit/8native, hashes/nativecounts không đổi. Không fixture/transaction/grantmới
hoặc A/B UI. G1 form lượng/context còn lại, G7 allpersona/fullresponsive còn
In progress; không đóng toàn mục tiêu chỉ từ một customer sample.


## UI theo nghiên cứu — nhận mua G30 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-receive-guards-001/result.json):15ảnh Lan,
form chọn nguồn còn nhận, số đếm/sum/kho có quyền; PR00009 mới nhận1tốt1lỗi,
đáp ứng1/2 và chặn nhận tiếp nguồn0. Sửa blocker native PO Account bằng bounded
posting sau approval gates; Mai/Lan không thêmAccountsUser. 130form/26native/
2schema/preservation đạt; một kho + grant Inventory UI có hạn, oldrows/grants/
roles/G25 giữ nguyên. Chưa profile muaVND vì nguồn nativeINR, không sửa receipt
đã xong. G1 form khác/approval money context, role nav và G7 persona còn tiếp;
mục tiêu active, không commit/push/reset hoặc test mạng chập chờn.


## UI theo nghiên cứu — điều hướng theo vai trò 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-role-navigation-001/result.json): C-D30,
Lan/Thảo sáu ảnh, chỉ chào workspace theo Page roles; đọc phiếu dùng bằng kế
toán quay về tài chính, Demand bằng thủ kho về mua hàng, giữ đúng công việc.
68navigation/130form/18display/14family offline và native preservation đạt;
không transaction/grant hoặc sửa A/B mới. Mục tiêu UI vẫn ACTIVE/PARTIAL;
tiếp form lượng/approval money context và G7 Hùng/Nam/keyboard/responsive.


## UI theo nghiên cứu — duyệt mua đủ nội dung 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-purchase-review-001/result.json): C-D31,
12ảnh Mai đọc/duyệt primary800INR và supplement900INR mới; bảng đủ UOM/giá/
currency/thuế/tổng/kho/ngày, không cần mở quyền PO/Account. Nhãn DemandOpen
sửa Chưa mua, giữ FAIL/retest; mẫu320px/keyboard/requiredreason đã kiểm.
151form/38native/4schema/13preservation đạt,18newcommands37events gồmsetup và
2browserapprovals; không receipt/SLE/payment/grant. Ca cũ/G25 giữ nguyên.
Mục tiêu vẫn ACTIVE/PARTIAL: form lượng còn lại, G7 từngpersona/nhiệm vụ và
link native theo quyền tiếp tục; chưa VND/thuế/concurrency acceptance.


## UI theo nghiên cứu — phân bổ và trả hàng lỗi 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-quantity-sources-001/result.json): C-D32,
18ảnh Lan,186form/31native/4schema/13preservation. Phân bổ1 giữchỗ chưagán,
chặn vượt/khác đơn vị nguyên; trả1 lỗi đúngreceipt, max3→2, good2/allocated3
không bị trừ lần nữa. Source/fullwidth/formatViệt và320px đã đọc lại, giữ ảnh
thao tác mởform FAIL. G32 độc lập,12newcommands23events gồmsetup, không grant/
role mới, ca cũ/G25 giữ. Mục tiêu ACTIVE/PARTIAL: kiểm kê/formlượng còn lại,
G7 các persona/nhiệm vụ, link nguồn native theo quyền và completion audit.


## UI theo nghiên cứu — kiểm kê và duyệt chéo 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-stock-count-001/result.json): C-D33,
23ảnh, gửi4→Mai đếm lại3→managerkhácduyệt; stock5→3/held2, nativeSubmitted.
Sửa nối sai argument duyệt, readonlyaudit, nhãn/UOM và mất actor đếmlại sau
duyệt bằng nhật ký gốc có scope. 222offline/21native/3schema/13preservation;
9newcommands13events gồmsetup, không grant/role mới, ca cũ/G25 giữ. Giữ3FAIL/
retest, không suy fullUI. ACTIVE/PARTIAL: createcountUI và Pending retest final
Filechildreadonly, các formlượng còn lại/G7 persona. Web38947/socket31286 đang
chạy; không reset/migrate/scheduler/commit/push/mạng chập chờn.


## UI theo nghiên cứu — tạo phiếu kiểm kê 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-count-create-001/result.json):C-D34,
17ảnh, Lan tạo4→gửi→managerkhácduyệt; nativeSubmitted/ReviewResolved,
stock5→4/held2. Trống≠0/âm/lẻ/đổisố khóa đã browserkiểm. ChildFile bảncuối
C-D33 disabled sau bấm ôtrênPending, khôngAdd/Delete. Hai gapcủarunG33 đã đóng
bằngca mới, giữ oldevidence/ca cũ. 237offline/17before+22after native/8schema/
13preservation; tổng8commands12events gồmsetup, khôngrole/grantmới. ACTIVE:
form lượng còn lại/G7persona/task/responsive; chưa toànUI Done. Web83295 và
socket31286đang chạy; khôngreset/migrate/scheduler/commit/push/mạngchậpchờn.


## UI theo nghiên cứu — giữ chỗ và nhu cầu 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-material-input-001/result.json):C-D35,
18ảnh Lan/Hùng, source/UOM/lượng đọc trước gửi; reserve1trênkhảdụng3,
Demand5Open khôngMR/PO/PR, duplicateblocked. Hạndefaultnow và feedback thiếu
đã sửa/retest, giữ2FAIL. 277offline/12before+10after native/4schema/13preservation;
tổng7commands12events gồmsetup, khôngrole/grantmới. Ca cũ/G33/G34giữ nguyên.
ACTIVE: nhiệm vụNam/Thảo và các form C chưa đủ browser, G7 rộnghơn. Web79113/
socket31286đang chạy; khôngmigrate/reset/commit/push/mạngchậpchờn.


## UI theo nghiên cứu — hành trình Nam/Lan 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-technician-custody-001/result.json):C-D36/37,
28ảnh, Namdùng1→Lantrả1, tồntrungtâm1/xe0/held0. Lượngtrống, scopedvisit,
UOM/limits, native-linkNamdeny/Lanallow cảdetail+bảng; khôngAccountgrant.
Menuconsume sauplanđủsửa/retest; finalpositive consumableplan còn NOTRUN cần
fixturemới, giữG36. 4FAILgiữ,298offline/68nav/9before+7interim+22after native/
8schema/13preservation; tổng13commands24events gồmsetup11/20, khôngrole/grant.
ACTIVE: finalpositiveplanlimit+Thảodựtoán/đốisoát vàauditG1–G7. UseG36sẵnsàng
đốisoát1giá150000VND/cost100000, chưaCharge/invoice. Web76003/socket31286đang
chạy; khôngreset/migrate/scheduler/commit/push/mạngchậpchờn.


## UI theo nghiên cứu — Thảo lập dự toán và final plan limit 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-estimate-compose-001/result.json):C-D38,
18ảnh Thảo lập150000VND→Linh duyệt→Nam dùng1theo plan1 dù giữ2. Gap final
positive củaG36 đã PASS bằng G37; không replay. Form có preview/UOM/tổng/hạn,
trống khác0/sửa giá khóa, revision tự mang và optional nativeguard. Native
binding/stale/customer-no-cost kiểm thật. 322offline/23before+19after native/
14schema/13preservation; tổng12commands22events gồm setup, khôngrole/grant mới.
G37 còn1dự phòng ở kho xe, Use pcoo6b2iug chưa đối soát (giá bán150000VND,
cost100000), chưaCharge/invoice. ACTIVE: form đối soát/chuẩn bị mua và audit
G1–G7. Web3131/socket31286 đang chạy; khôngreset/migrate/commit/push/mạng.


## UI theo nghiên cứu — Thảo đối soát vật tư và công 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-charge-reconcile-001/result.json): C-D39,
19 ảnh từng màn, hai lỗi UI đã sửa/retest và giữ ảnh FAIL. Thảo ghi đúng phí
vật tư G37 (cost100000/fee150000 VND) và công G38 (0,1 giờ thực tế, 0,05 giờ
tính khách; cost10000/fee15000 VND). Nguồn cùng WO, giá bán chỉ đọc, thiếu
căn cứ/bảo hành sai bị khóa, không chào nguồn đã ghi để tính lần hai.
362 offline/25 trước+20 sau native/14 schema/13 bảo toàn đạt. Tổng ca gồm setup
11 commands/19 events, không thêm phiếu kho/SLE/GL/invoice/payment/role/grant;
G37 dự phòng và toàn ca cũ giữ nguyên. Web24346 đang chạy. Mục tiêu ACTIVE:
chuẩn bị mua và audit từng G1–G7; không suy toàn UI Done từ hai luồng phí.


## UI theo nghiên cứu — Hùng chuẩn bị mua 12/12/2026

[Run](../evidence/runs/2026-12-12-c-ui-purchase-prepare-001/result.json): C-D40,
17 ảnh mua mới/mua bù, PO00016 draft2×400=800INR và PO00017 draft4×450=1800INR.
Đúng phần thiếu và native default currency (companyVND khác PO-INR), giá/ngày
chọn chủ động, sửa giá buộc xem lại, thiếu lý do/draft trùng khóa. Hai payload
và revision chứng bằng binding; không duyệt/nhận. 389 offline/34 trước+25 sau
native/21 schema/13 bảo toàn. Tổng ca gồm setup17 commands35 events, không
receipt/invoice/payment/role/grant mới; ca cũ và G37/G38 giữ. Goal ACTIVE:
rà coverage từng G1–G7, role/keyboard/error; web66818/socket31286 đang chạy.


## Chuẩn bị chốt mục tiêu UI — 12/12/2026

Người dùng yêu cầu chuẩn bị kết thúc; không mở luồng mới. Ba run cuối:
[đối soát19ảnh](../evidence/runs/2026-12-12-c-ui-charge-reconcile-001/result.json),
[chuẩn bị mua17ảnh](../evidence/runs/2026-12-12-c-ui-purchase-prepare-001/result.json),
[tri thức19ảnh](../evidence/runs/2026-12-12-c-ui-knowledge-personas-001/result.json).
Thảo ghi hai phí đúng nguồn/giá vốn/giá bán; Hùng tạo hai PO nháp đúng phần
thiếu/INR; Mai→reviewer→Nam hoàn tất SOP độc lập. Ca cũ/quyền giữ nguyên.
C-D41 sửa phạm vi Knowledge, editor/chooser/paste/dirty; không cấp Company read.
Lượt cuối PARTIAL: facts trước vá bị mất vì thiếu metadata/cột; đã vá hẹp đúng
field theo source, native roundtrip rollback đạt, không sửa Published G41.1.
Còn kiểm lưu facts browser sau vá. 400form/68nav/18display/14family offline,
29before+20after native/7schema/13preservation đạt cho lát tri thức. G7 chưa
full keyboard/screen reader/contrast/zoom hoặc mọi trạng thái. Không đánh dấu
mục tiêu/C01–C06 Done; đang chuẩn bị chốt có giới hạn, không tự pause/commit/push.
Web8177/socket31286 chạy; không full migrate/reset hoặc mạng chập chờn.


## Bàn giao nhánh UI riêng theo yêu cầu — 12/12/2026

Người dùng đã yêu cầu commit/push lên nhánh mới
`codex/c-ui-research-closeout-2026-12-12`; đây là ủy quyền mới thay yêu cầu chưa
push trước đó. Nhánh giữ diff UI C hiện có, không merge vào develop hoặc triển
khai production. Các báo cáo/ảnh sau đã được đưa vào repo để clone vẫn xem được:

- [Thảo đối soát — 19 màn](../evidence/runs/2026-12-12-c-ui-charge-reconcile-001/screens.html).
- [Hùng chuẩn bị mua — 17 màn](../evidence/runs/2026-12-12-c-ui-purchase-prepare-001/screens.html).
- [Mai/reviewer/Nam — 19 màn](../evidence/runs/2026-12-12-c-ui-knowledge-personas-001/screens.html).

Giữ trạng thái PARTIAL của lượt tri thức và các FAIL/retest gốc. Schema facts
đã vá hẹp và native roundtrip đạt; lượt lưu facts browser sau vá vẫn chưa chạy:
Chrome đang chờ đăng nhập Mai, đường sao chép credential bị auto-review từ chối
và runtime không cho đọc trực tiếp/kênh bộ nhớ. Không lưu credential vào repo,
không tạo giao dịch mới hoặc thêm quyền để vượt chặn này. Goal chưa Done.
Bản sao portable giữ nội dung evidence, không đổi code_ref/metadata lịch sử.

Kiểm trước commit: 400 form, 68 điều hướng, 18 trình bày, 14 family offline và
checker21tài liệu đạt. Patch đã loại whitespace ở CSS/stock_queries và refresh
hash asset; thay đổi này không đổi nghiệp vụ, không thay evidence browser cũ
thành bằng chứng của một lượt chạy mới. Không chạy lại các ca đã hoàn tất.

## Bổ sung UI từ thực hành TH02 — 12/12/2026

Người dùng yêu cầu rà và sửa cùng kiểu bất tiện trên toàn phần C. C-D42 thêm
danh sách việc/tra cứu M05/M06/M07/M09, giữ ca giữa workspace, gợi ý giá bán có
nguồn trong form dự toán. Không làm UI A/B. Rà các form còn lại cho thấy source,
revision, lượng thiếu/giới hạn, chính sách phí đã có context; giữ các quyết định
thực tế phải do người thao tác xác nhận, không tự chọn số đếm/ETA/giá mua.
[Báo cáo nghiên cứu và ảnh](../evidence/runs/2026-12-12-c-ui-worklists-pricing-001/screens.html)
ghi rõ từng nhóm UI, hiện trạng, xử lý và phạm vi đã kiểm. Browser Mai/Thảo,
native Lan/Hùng/Nam;400form/10asyncpricecases/18native kiểm đạt. Giữ FAIL và ảnh
sai capture target9–19 ngoài acceptance; các bước20 trở đi chụp đúng tab Thảo.
Thảo chưa có quyền đọc native Price List: không bypass/cấp thêm; nguồn thay thế
là dự toán đã duyệt mà Thảo được đọc, cùng scope/item/quantity, hiện nguồn/hạn
và cần khách duyệt lại ca mới. Không tuyên bố mọi đường native pricing đã kiểm.
TH02 Request`6fcofhp7fr`, Incident`b0a17ks794`, WO`dfbc289l4d` vẫn Planned rev1,
chưa dự toán/phân công/kế hoạch vật tư. Không command mới kể từ11:06:40 giờ site;
ca cũ và quyền/chứng từ giữ nguyên. Hướng dẫn thực hành tiếp vẫn chờ người học,
không tự gửi thay hoặc mở lại mục tiêu rộng đã tạm dừng. Người dùng sau đó yêu
cầu đẩy C-D42 lên chính nhánh bàn giao rồi tiếp tục hướng dẫn TH02 từng bước;
commit/push được phép cho lát này, không phải quyền tự chạy ca thay người học.

## PR #5 — tích hợp develop và giữ UI C — 12/12/2026

Người dùng yêu cầu giải quyết xung đột rồi cập nhật PR, chưa merge vào develop.
Tích hợp `origin/develop` tại `a1df998` vào nhánh C; bốn block xung đột của
operations.js được ghép theo chức năng, không chọn nguyên một phía. Giữ nhãn/
readableLink, triage/dispatch suggestions, timestamp retry, checklist PM, tab/
chi tiết M02/M03/M04/M08 và các export develop; đồng thời giữ profile/dirty guard,
source/quantity/price preview, Knowledge scope/editor/facts và export C.
Form PM dùng bảng checklist/ngưỡng như develop; Knowledge đi thẳng vào form riêng.
Callback mở form trả promise để kiểm và caller chờ nhãn nguồn tải xong.

[Bằng chứng tích hợp](../evidence/runs/2026-12-12-c-ui-merge-develop-001/result.json)
ghi414form,68nav,18display,14family,10asyncprice,10inputassist và7operations UI
offline; checker25tài liệu. Browser Thảo kiểm danh sách/giá C, Mai mở form tri thức
và bảng checklist PM, không gửi form. Nhập/lưu PM bằng Mai BLOCKED vì thiếu native
Company read trên site Minh An; không cấp quyền hay sửa scope để che lỗi.
Hai script agent UI không chạy được vì thiếu module Playwright; không suy đạt.

Trong khoảng kiểm, audit ghi một propose_estimate Applied từ tài khoản Thảo lúc
11:56:33: Estimate`i0a6evhn1h`,150000VND,Awaiting approval,hạn13/12 18:00;
TH02 WO`dfbc289l4d` Planned rev2. Người dùng đã xác nhận chính họ tạo dự toán;
các bước CUA kiểm thử không bấm submit. Giữ phát sinh đồng thời này,
không rollback hoặc tạo lại dự toán. Snapshot54bảng có50bảng bất biến,4bảng C đổi
phù hợp checkpoint mới; báo cáo không chốt toàn snapshot unchanged.
PR được cập nhật trên nhánh C, không merge/đẩy vào develop hoặc chạy seed/migrate.


### TH02: lỗi chọn kho lập kế hoạch — C-D43,12/12/2026

Đã sửa và kiểm chỉ đọc trên browser Mai: dùng đúng hai kho được cấp Inventory
sẵn có, không thêm quyền native Warehouse. Dự toán i0a6evhn1h Approved; TH02
dfbc289l4d vẫn Planned rev2 chưa khai vật tư. 54 bảng và checkpoint TH02 trùng
trước/sau; không tạo giao dịch. [Luồng ảnh](../evidence/runs/2026-12-12-c-ui-warehouse-picker-001/screens.html),
[run](../evidence/runs/2026-12-12-c-ui-warehouse-picker-001/result.json). 15ca picker/414form và các hồi quy đạt;
submit nghiệp vụ chưa chạy, dành bước đó cho người học. PR5 đã merge lúc12:05;
bản sửa mới giữ local theo yêu cầu test trước, chưa commit/push/tạo PR mới.
