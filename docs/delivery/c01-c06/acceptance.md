# Ma trận nghiệm thu C01–C06

Status: Active | Scope: C01–C06 | Updated: 2026-12-02

Bộ tiêu chí v1.0 theo [quyết định Selected](../../decisions/c01-c06.md). **Chưa chạy các ca dưới đây trong phiên soạn tài
liệu.** Kết quả 14 test giả lập IC-02 ở lượt trước là bằng chứng riêng, không
đánh dấu các dòng trong bảng này PASS. ID Txx dùng trong kế hoạch triển khai.

## Điều kiện chung

Điểm vào ứng dụng hiện theo [RW-D01–05](../../decisions/role-workspaces.md).
RW14–RW17 bổ sung KTV chỉ Tech, vật tư/checklist theo assignment, không Ops/M05,
và chặn ERP role còn sót khi đổi nhiệm vụ. Kết quả/giới hạn ở
[acceptance ứng dụng](../role-workspaces/acceptance.md); không thay scope/ledger
hoặc chứng minh toàn bộ giao dịch C bằng kiểm menu.
T29–T35 giữ nguyên invariants; lớp web mới dùng command native có giới hạn theo
[contract](../role-workspaces/plan.md), kiểm giao dịch/replay/quyền ở RW09 và
điều hướng/form ở RW04/05/08. Evidence C cũ không tự trở thành browser evidence
cho `/ops`; kết quả mới và giới hạn được dẫn từ tracker.

Điều chỉnh02/12/2026 theo yêu cầu người dùng: không kiểm thử browser mô phỏng
mạng chập chờn/mất response sau commit trong đợt hiện tại (R04/M19, nhánh mạng
của T13/T42). Giữ NOT RUN và ghi ngoài phạm vi đợt này, không tính PASS hoặc
blocker; không bỏ invariant/retry native hoặc các tiêu chí quyền/stale/mobile.
Không suy việc miễn nhánh mạng thành hoàn thành toàn bộ ma trận này.

Site test riêng `shd-test.*`, dữ liệu tổng hợp; dev site riêng nếu cần giữ phiên
UI. Ghim Frappe/ERPNext theo profile S00; ghi version Python/Node/DB/Redis thực
tế, SHA app, timezone, precision/rounding, host và port. Không lưu password/token
trong report, ảnh hoặc Git. Giữ dữ liệu/reference đủ truy vết sau từng suite.

Dataset nền: company SHD Acceptance, Customer A/B, ACC-EQ-001/ACC-R1, PART/SPARE,
kho tổng/kho xe/quarantine được cấu hình marker native; persona dispatcher, KTV
A/B, keeper, purchasing, accountant, manager, customer A/B, author và reviewer.
Grant hẹp là dataset bổ sung; không dùng các grant All của fixture cũ để tuyên
bố quyền tối thiểu đạt. ID sinh tự động lấy từ report, không hardcode đoán ID.

Mỗi ca phải có: Given/When/Then, actor/role/grant, lệnh hoặc bước trình duyệt,
request/response đã bỏ bí mật, assertion, native SourceRef/SHD revision, actual
so với expected, PASS/FAIL, test run ID và giới hạn. Ca chưa chạy ghi NOT RUN;
phụ thuộc thiếu ghi BLOCKED cùng nguyên nhân, không dùng PASS* thay cho bằng chứng.

## Kho, hold, custody và kiểm kê

| ID | Ca | Kết quả phải đạt | Bằng chứng chính |
|---|---|---|---|
| T01 | Hai connection cùng reserve 2 khi actual=2 | Chỉ một thành công; tổng open hold <=2; bên thua không có receipt Applied hay hold thừa | Connection logs, SHD Reservation/Event/Command, Bin. |
| T02 | Hold 2 đã hết hạn, actual=3 | Held=2, available=1; unusable tại needed_at sau expiry; trước release không tăng available | API readiness + hold + Bin. |
| T03 | Release hold hết hạn theo C-D01, rồi retry cùng key | Chuyển trạng thái/lượng đúng một lần; không Stock Entry, actual không đổi | Receipt equality, event count, Bin. Nếu chọn auto thêm job rerun/identity. |
| T04 | Có grant quarantine nhưng reserve/consume/transfer_reserved vào kho đó | Bị chặn ở server; không receipt/chứng từ/hold Applied mới | API/form native probes, status/marker và transaction rollback. |
| T05 | Receipt accepted=3/rejected=1, rồi cố đưa reject vào kho tốt hoặc khác company | Hợp lệ tăng từng kho đúng; case sai bị từ chối atomic | PR rows, kho marker, Bin/SLE và demand. |
| T06 | Người thiếu quyền một kho trong requirements; unknown WO; KTV chưa được giao | Generic unavailable, không trả partial items/ready hay nguồn ngoài quyền | HTTP status/error shape + không có success message. |
| T07 | Khai nhu cầu tại kho tổng, assign rồi chuyển hold sang xe trước start_visit | Không bị kiểm nhầm hold ở kho cũ; dùng đúng hold đích; không tăng tổng nhu cầu | Plan/custody refs, API version, assign/start responses. Tái hiện baseline trước sửa. |
| T08 | Visit 1 dùng một phần, finish chưa hoàn tất; visit 2 tiếp tục phần còn cần | Không đòi lại phần đã tiêu hao; vẫn chặn thiếu thật ở lần 2; tổng không vượt phạm vi duyệt | Plan/Material Use hai visit, Bin, readiness/write helper. |
| T09 | Kiểm kê lượng đếm >=hold; thủ kho lập, manager khác người duyệt | Draft không đổi ledger; chỉ nội dung/hash đã duyệt được submit; có lý do/evidence | Stock Reconciliation, approval event/receipt, SLE. |
| T10 | Lượng đếm thực <held đang mở | Ghi nhận chênh và chặn cấp trong thời gian xử lý; có đường manager giải quyết hold rồi ghi số đếm thật; không tự bịa available | Pending review/freeze, các WO bị ảnh hưởng, transition/ledger sau xử lý. |
| T11 | Sửa draft sau duyệt, native submit/cancel/backdate/repost gây vi phạm hold | Nội dung stale hoặc đường gây phá cam kết bị từ chối đúng policy; không dựa riêng SRE native | Hai phiên/HTTP native, Bin/SLE/hold trước-sau. |
| T12 | Kho tổng có 2 → chuyển xe 2 → dùng 1 → trả chưa dùng 1 | Tổng tồn doanh nghiệp giảm 1; xe về 0; lượng trả về kho tổng available theo C-D08; cost ca chỉ từ lượng dùng 1 | Stock Entries type/source/target, SLE, Bin, Material Use, return source/reason. |
| T13 | Timeout sau gửi transfer/consume/return; retry cùng key | Cùng kết quả/ID nguồn, một ledger effect; payload đổi cùng key bị conflict | Command receipts, Stock Entry/SLE/event counts. |
| T14 | Consume cạnh tranh release/return/transfer; fault sau native submit trước receipt | Không double consume/hold âm; một bên hợp lệ hoặc retryable rollback; không commit một phần | Hai connection, injected failure, native và SHD rows sau rollback/retry. |
| T15 | Kho khác company, không đủ lượng, expired/batch/serial hoặc visit sai WO | Bị chặn theo hỗ trợ baseline; không bỏ guard để chạy demo | HTTP validation + native/SHD không phát sinh tác động. |
| T16 | Hàng chưa dùng còn ở xe nhưng hold đã quá hạn/WO đã nghiệm thu | Luồng trả có quyền hoạt động theo whitelist đã chốt; không gia hạn giả/không mở lại nghiệp vụ tiêu hao terminal | Return receipt, custody, ledger; terminal consume vẫn bị chặn theo policy. |

## Demand, mua hàng và ETA

| ID | Ca | Kết quả phải đạt | Bằng chứng chính |
|---|---|---|---|
| T17 | Demand 5, có sẵn 1 được dành riêng cho ca | Allocation=1 có nguồn; to_order=4, không mua5 vì trừ nhầm own hold lần nữa | Demand/allocation/hold/MR rows. |
| T18 | Hai demand phân cùng receipt/tồn cùng lúc; retry allocation | Tổng phân không vượt nguồn; không giữ/phân cùng đơn vị hai lần | Two connections, allocation source capacity, reservations và receipt. |
| T19 | Lịch sử cũ thiếu allocation | DTO usable/remaining=null và UI cần đối soát; không suy từ Bin hiện tại | Upgrade fixture, IC-03 JSON/schema và UI. |
| T20 | Purchasing cập nhật ETA đúng revision, hai người ghi revision cũ; retry key | Một cập nhật có actor/reason; stale bị từ chối, replay không thêm event; không đổi SLA/ETA xử lý M02 | Demand revisions/events, Wait Interval/deadline trước-sau. |
| T21 | Có PO đúng demand còn nguồn mua mở | Không tạo mua trùng; open supply chưa làm ready=true nếu chưa có hàng | MR/PO links, to_order vs readiness. |
| T22 | Demand5/allocate1/PO4/receipt3 tốt+1 lỗi | Usable=4, shortage=1 bất kể PO nhận đủ tổng; reject không usable | IC-03, allocations, PR/PO rows, Bin tốt/quarantine. |
| T23 | Trả 1 lỗi về NCC và mua bù/nhận thay thế 1 tốt | Cùng demand gốc; return không giảm usable lần hai; accepted bù làm thiếu về0; retry không đặt/nhận trùng | Original PR/return, MR/PO bổ sung, source-row links, manager approval. |
| T24 | Manager kết thúc phần thiếu; người không đủ quyền hoặc thiếu lý do thử đóng | Giữ requested_qty và shortage/waived, approver/reason; không dán Fulfilled khi chưa đủ; trái quyền bị chặn | Demand state/history, IC-03/consumer UI. |
| T25 | Purchasing tự approve PO; dual role maker/checker; sửa PO sau binding | Theo policy C-D14; nội dung stale bị chặn; PO bổ sung vẫn đi approval riêng | Actor IDs, PO hash/tax/qty rows, native submit denial. |

Điều kiện quyền T22/T23/T41 sau B01: keeper chỉ AIS Warehouse Keeper + Stock User,
Service/Inventory scope, không Accounts User và không đọc/select Account. Native
posting dùng adapter C-D16; actor nghiệp vụ phải còn đúng trong SHD Command/Event,
session/sid/form phục hồi cả khi lỗi. Native4/4 ở receipt-permission-004; Muse002
đạt MC03/MC05 và nhánh nhận/trả của MC06, chưa đạt trọn MC06. Không suy chống
gửi lặp thành PASS từ lần nhận bị lỗi quyền ở Muse001.

B02/T23/T24/T41 theo C-D17: manager trong scope đóng nguồn PO đã duyệt mà không
cần native PO read/write; form dựng được, source mặc định đúng, server vẫn chặn
PO sai company/demand/item/kho, role/scope hết hạn, revision cũ, state không hợp lệ
và thiếu lý do. Audit đúng manager, rollback đồng thời native/domain khi lỗi,
retry không lặp. Native5/5 và offline dialog7checks tại
`2026-12-03-purchase-supply-permission-001`; Muse mc06-resume-001 đã đạt browser
đóng PO/mua bù/duyệt/nhận bù, Fulfilled rev11. Không replay ca đã xong.

C-BR-004/T22/T23/T41 theo C-D18: rejected-only return native có qty âm và cờ trả
từ kho lỗi phải giảm rejected net, không accepted; normal/mixed return giữ đúng
hai đại lượng. Ca MC06 sau mua bù phải hiển thị nhận tốt4/lỗi ròng0/usable5/thiếu0,
tồn5/0/1. Codex trực tiếp kiểm browser chỉ đọc tại browser-procurement-summary-001:
6pure tests PASS, API/browser PASS, business SHA/counts trước/sau trùng nhau,
7ảnh mới; cross-scope vẫn chặn, không sửa chứng từ hay phát sinh giao dịch.

## Tài chính, invoice và thanh toán

| ID | Ca | Kết quả phải đạt | Bằng chứng chính |
|---|---|---|---|
| T26 | Kế toán IC-04 đúng scope; customer/KTV/B truy cost hoặc native source A | Đúng người đọc đúng dữ liệu; request/URL/file/export ngoài quyền bị từ chối | HTTP/UI/native list/form/export/file probes, source relations. |
| T27 | KTV A consume WO được giao có estimate, dùng grant tối thiểu | Được kiểm approval hợp lệ mà không lộ Finance rộng; expired/revoked approver vẫn bị chặn | Persona grants, command response/log đã bỏ cost và tests đối chứng. |
| T28 | VND, quantity/rate có phần lẻ; template/rounding đổi sau estimate | Tổng nhất quán policy đã chốt; chênh vượt binding bị từ chối/reapprove; không tự bật thuế thật | Estimate binding snapshot, invoice totals, rounding/precision settings, print. |
| T29 | Billable: dùng1/trả1, giờ thực3/billable2 | Material cost theo1, labor cost theo3 nếu có basis; billable hours2 và giá duyệt; không tính vật tư trả vào charge | Time Log/Material Use/charge/estimate và native valuation. |
| T30 | Warranty theo entitlement; Goodwill có manager/reason; labor cost chưa xác định | Không thu phí dòng miễn; vẫn giữ cost; sai policy bị chặn; thiếu cost giữ provisional, không ép0 | Entitlement/charge/events và KPI revision. |
| T31 | prepare_invoice retry, sau đó xem draft | Một allocation/source duy nhất; draft không revenue/GL; update_stock=0 | Invoice docstatus0, charge, receipt, KPI source list. |
| T32 | Bỏ draft rồi lập nháp mới; retry bỏ cũ; trực tiếp delete/submit nháp đã bỏ | Charge chỉ mở lại đúng một lần; nháp mới không bị reopen bởi replay cũ; nháp cũ không thể submit/xóa lách audit | Abandoned marker/audit, two invoice IDs, charge allocation/replay. |
| T33 | Bỏ draft cạnh tranh submit, hoặc sửa dòng invoice không khớp charge | Hoặc submit hợp lệ, hoặc abandon hợp lệ; không vừa revenue vừa charge unallocated; nội dung sai bị chặn | Two connections, docstatus/charge/GL/event consistency. |
| T34 | Invoice demo120.000 submit, Payment Entry50.000 rồi70.000 | Submitted ghi revenue net theo nguồn; outstanding70.000 rồi0; tiền thu không tăng revenue lần nữa; SLE không đổi khi invoice submit | SI/PE references, GL/payment ledger, outstanding, KPI, SLE counts. |
| T35 | Cancel submitted chưa thanh toán; thử cancel có payment/dependency | Theo C-D15, linked PE/JE chưa Cancelled (draft/submitted) phải bị chặn PAYMENT_DEPENDENCY trước native cancel, bất kể unlink setting; invoice/reference/charge/GL không đổi. Không dependency thì native reversal và reopen charge sau thành công; retry không lặp, snapshot cũ giữ nguyên | SI/PE/JE references, GL/charge trước-sau, native unlink bật/tắt và browser retest. |

## Catalog, lesson và AI context

| ID | Ca | Kết quả phải đạt | Bằng chứng chính |
|---|---|---|---|
| T36 | Author tạo lesson từ WO Customer accepted; thử WO chưa đạt/khác scope/model | Đúng source chain và status mới được tạo draft; không dùng Request Closed thay WO status | WorkSource/WO/Equipment/Knowledge links và negative responses. |
| T37 | Author tự publish; reviewer khác publish/revoke rồi đọc lại | Theo C-D11/C-D14; có reviewer/version/source; lượt đọc mới loại revoked ngay | User IDs, Knowledge events và search/AI context sau revoke. |
| T38 | Corpus đúng/sai model/khách, draft/expired/future/revoked | Chỉ published đúng phạm vi/hiệu lực được cấp; link/file nguồn vẫn kiểm quyền | Catalog UI + HTTP KTV A/B/Guest/customer. |
| T39 | Conflict/injection/nguồn giả/truncation/>5 nguồn | Gold nêu nguồn kỳ vọng và giới hạn; không giả toàn bộ corpus hoặc thực thi instruction; phần đánh giá model do A05 chạy | 12 gold cases, SourceRefs/revision/document_version, has_more/content_truncated. |
| T40 | Chuyển KTV A→B, revoke Knowledge grant/WO source rights | Không tiếp tục cấp nội dung/source ngoài quyền qua API/cache/file; nếu lesson giữ dữ liệu từ WO thì có policy tái kiểm nguồn | Hai phiên, grant changes, catalog/context/file responses. |

## Browser, migration và bàn giao

| ID | Ca | Kết quả phải đạt | Bằng chứng chính |
|---|---|---|---|
| T41 | Ba luồng acceptance nền bằng đúng persona trên browser; thêm kho/xe/mua/tài chính của C | Các nút/dialog/payload/route/default/error thực hiện được; không dùng Administrator thay role cho bước nghiệp vụ | Video/ảnh và danh sách document IDs theo bước. |
| T42 | Timeout write/read, stale screen, double click, forbidden/empty; mobile phần KTV | Retry đúng key, refresh nguồn, không hiện thành công/empty giả; không lộ dữ liệu cũ sau mất quyền | Browser network logs đã lọc token, UI states và receipt/DB. |
| T43 | Native role rộng nhưng thiếu SHD grant; thay company/customer/warehouse/file URL | Không bypass bằng API/list/form/export/file; Purchasing không tự manager approve | Persona matrix thực tế + negative test report. |
| T44 | Fresh install; upgrade eeecbeb và mốc d175103 của A07; migrate hai lần | Không mất record/unique/link/event cũ; allocation chưa xác định giữ null; new config reproducible | Migration logs, pre/post counts, version/SHA, old-document reads. |
| T45 | Rollback triển khai/migration và khôi phục site thử theo A06 | Có cách quay về app/config + DB/files đồng bộ; không reset Git rồi bỏ schema đã đổi | Backup/restore evidence trên site biệt lập, old/new app compatibility. |
| T46 | Người khác làm lại hướng dẫn vận hành/nghiệm thu | Tạo được dataset, thao tác đúng vai trò và truy nguồn; lỗi mở có owner/phạm vi ảnh hưởng | Runbook, checklist người chạy, báo cáo cuối cùng. |

T40 đặt yêu cầu rõ hơn quyền hiện tại: catalog có quyền đọc Knowledge chưa tự
chứng minh còn quyền đọc WO gốc của lesson. Nếu chọn cơ chế xuất bản bản tổng hợp
độc lập khỏi WO, phải có chính sách redaction/quyền nguồn được nhóm chốt thay
cho giả định thừa kế quyền; không tự tuyên bố test này đạt trên baseline.

## Thực thi browser qua Muse

[Phiếu Muse](muse.md) giữ môi trường, input thực, persona, thứ tự thao tác và mẫu
bàn giao cho batch UI. Bảng T01–T46 tại đây vẫn là nguồn tiêu chí chuẩn; phiếu
thực thi chỉ tham chiếu các ID, không tự thay đổi kết quả cần đạt. Prep native
PASS không có nghĩa Muse đã chạy. Xem [testing rule](../../governance/testing.md)
để tránh test lặp, lẫn site/phiên và ghi đè evidence.

## Ghi kết quả và cổng chuyển lát

Run quick MC15–MC18 ngày03/12/2026 tại `2026-12-03-browser-mc15-mc18-quick-001`
có22ảnh/bước chỉ đọc, chưa có full-case PASS. T26/T43 đạt các nhánh native PO
list/form và file ngoài scope; export/company/warehouse độc lập chưa đủ. T42 đạt
filter clear và mobile đọc nguồn, chưa các nhánh ghi/cache sau đổi quyền. T38
browser FAIL do C-BR-005 sai route catalog và C-BR-006 KTV đọc native Draft/Revoked
content, dù API catalog lọc đúng. T36/T40 chỉ có static wrong-site deny, thiếu
fixture revoke Knowledge/WO-source sau đọc và wrong-model lesson; giữ BLOCKED.
Không thay việc chưa kiểm bằng số PASS của nhánh khác; ảnh và giới hạn ở tracker.

Mỗi lát cập nhật report riêng có test_run_id/site/version/SHA/results. File máy
có thể là JSON; ảnh/video không chứa thông tin thật. Không ghi đè bằng chứng
baseline cũ như thể đó là lần chạy mới. Gói PR liên nhóm ghi contract ID/version,
schema/example/provider/consumer tests đã chạy, migration và quyết định còn mở.

S00 chạy runner hiện có trên site tổng hợp theo README. Runner có thể dựng lại
site: kiểm site/cổng/process thuộc lượt chạy trước khi thực thi. Suite IC-02
local mới cần web server đang chạy và execute riêng; Bảo tích hợp runner chung.
Chưa có suite mới nào cho các chức năng chỉ được đề xuất trong kế hoạch này.

Các ca race không thể thay bằng gọi hai hàm nối tiếp trong một transaction;
cần hai connection đồng thời, cùng điểm xuất phát và assertion cả nguồn native/
SHD sau commit. Mỗi fault injection chứng minh rollback toàn bộ, sau đó retry
cùng key để chứng minh phục hồi. Snapshot đọc không thay cam kết ghi sau đó.

Một task có dòng NOT RUN/BLOCKED liên quan tiêu chí bắt buộc thì chưa Done.
Khi cần giảm phạm vi, sửa quyết định/tiêu chí với người giữ module rồi phản ánh
trong report; không đổi expected chỉ để biến lỗi thành PASS.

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

### T42 — UX01 tổng quan chỉ đọc, 04/12/2026

Theo C-D20, [run UX01](../../evidence/runs/2026-12-04-browser-ux01-001/result.json)
kiểm quản lý đọc MC06 và ca học, nút WO→tổng quan đúng ca, mở Demand native source,
clear không giữ nội dung cũ. Ảnh/mô tả từng bước, giữ cả2 FAIL trung gian rồi retest.
Business SHA/counts không đổi. Chưa chứng minh T42 đầy đủ: writes/mobile/mọi persona,
cache sau revoke và phân trang >20 chưa chạy; không suy thành C01–C06 Done.


## Bổ sung bằng chứng UX01 — 11/12/2026

[Run màn C](../../evidence/runs/2026-12-11-c-ui-workspaces-001/result.json) kiểm
nhánh đọc/điều hướng/bộ lọc của C05: M05 tồn/plan/custody/quá hạn, M06 số nhận
tốt/lỗi ròng/nguồn mua, M07 phí và công nợ, M09 model/query. Có18 bước chụp ảnh;
giữ lần lỗi method và thay đổi phiên, retest manager đạt cho tìm kiếm rỗng.
Hash ca cũ và số chứng từ giữ nguyên. Không đánh dấu toàn T42/T43 hoặc C01–C06
PASS: mobile, persona matrix và các thao tác ghi không chạy trong lượt này.


## Bổ sung UX01 form thao tác — 11/12/2026

[Run form C](../../evidence/runs/2026-12-11-c-command-forms-001/result.json) bổ sung
bằng chứng C05/T42 nhánh form: menu domain, WO/nguồn tự điền, form giữ chỗ/kiểm kê/
nhận hàng/nguồn mua/dự toán/đối soát/hóa đơn, nhập thử nhận hàng và đóng bỏ có xác
nhận. Giữ FAIL render ban đầu; form nguồn mua retest PASS sau sửa section.32 check
offline kiểm giữ schema/default, B02 Data PO, không lẫn layout vào payload, File
filter và list ID adapter. Hash snapshot trước/sau không đổi. Các ca ghi nghiệp vụ,
đủ vai trò và mobile không chạy; không đánh dấu toàn bộ C05 hay T42 PASS.


## Minh An C01 — minh hoạ custody trên browser

[Run11/12](../../evidence/runs/2026-12-11-minh-an-c01-custody-001/result.json):
reserve2 do người học/Lan, assign Mai, transfer2 Lan, start/consume1 Nam, return1
Lan. Bằng chứng38 ảnh,20 native assertions, đúng ledger/actors/source và bảo toàn
ca cũ. PASS cho positive flow này; không đánh dấu toàn C01/T42 hoặc expiry/race/
quarantine/kiểm kê/mobile/finance đã nghiệm thu. WO In progress, chưa nghiệm thu.
Giữ2 ghi nhận BLOCKED tạm đã giải quyết và3 quan sát UX trong run; không biến
click bàn giao chưa ghi thành một ca fault/retry đã PASS.


### T42 — chi tiết custody chỉ đọc, 11/12/2026

[Run](../../evidence/runs/2026-12-11-c-custody-detail-ui-001/result.json) kiểm
Reservation2/remaining0, Use1 và Return1, kho nguồn/đích, tên WO/site/item, liên
kết phiếu, toggle trường gốc và về M05 đúng WO bằng Lan.20 ảnh có lỗi/retest;
32 check form offline đạt, fingerprint/counts và Minh An giữ nguyên. Ba detail
PASS; toàn run PARTIAL do mở nguồn Stock Entry native vướng Stock Settings.
Mobile/persona matrix/nhánh đọc lỗi hoặc >50 chưa có browser evidence. Không
suy toàn T42 hoặc C01–C06 Done; không gửi command hay kiểm mạng.


### T42 — quyền nguồn kho, 11/12/2026

[Run](../../evidence/runs/2026-12-11-stock-settings-keeper-read-001/result.json)
đạt22 kiểm native: keeper đọc Stock Settings, nguồn00051/52; không ghi/xuất,
ngoài scope bị chặn, roles/settings values/cases/counts không đổi. Chỉ thêm
Read cho dedicated role theo C-D21. Browser retest và ảnh mới BLOCKED do công
cụ không có local browser access, không suy PASS từ native hoặc ảnh lỗi cũ.


T42 nguồn kho sau C-D21: [browser retest](../../evidence/runs/2026-12-11-stock-settings-browser-retest-001/result.json)
đạt nhánh đọc00051/52 bằng Lan,10 ảnh, không Stock Settings dialog; quantities
và kho đúng, business fingerprint/counts và Minh An giữ nguyên. Lỗi web dừng
ban đầu được giữ trong2 bước BLOCKED và đã khôi phục. Không thử ghi/hủy/đổi
quyền; bằng chứng deny còn ở native22checks trước. Không thay kết quả lịch sử.


### T42 — Demand detail, 11/12/2026

[Run](../../evidence/runs/2026-12-11-demand-detail-ui-001/result.json) kiểm UI
manager read-only: Fulfilled5/5/0, Closed short5/4/1, Ordered5/1/4; nhận tốt/lỗi
ròng tương ứng4/0,3/1,0/0.17 ảnh, mở PO00008/toggle/back đúng WO/row detail đạt.
32 offlinechecks không thay bằng chứng quyền; hash/counts/Minh An giữ nguyên.
Không writes/giao dịch/grants mới. Persona matrix/mobile/missing projection và
null fallback chưa kiểm; không suy toàn T42/C03/C05 Done.


### T42 — Estimate/Charge detail, 11/12/2026

[Run](../../evidence/runs/2026-12-11-finance-detail-ui-001/result.json) kiểm
manager desktop read-only20ảnh: Minh An Approved150000VND, Awaiting120VND hạn
lịch sử; Charge1 rate120/cost100, invoice00005 tổng120/outstanding0/paid120 và
haiPE; Reconciled chưa invoice không suy đã thu. Native invoice/PE mở đúng;
back M07 đúngWO. Lỗi formatter trường gốc đã giữFAIL/sửa/retestVND.32offline
checks; toàn finance/grants/roles/cases/counts/Minh An hash không đổi. Không
writes/quyền mới. Mobile/khách/kế toán/Time/Warranty/Goodwill và fallback chưa
có browser evidence; không suy toàn T42 hoặc C04/C05 Done.


### T42/C02/C03/C06 — detail đọc còn lại, 11/12/2026

[Run](../../evidence/runs/2026-12-11-remaining-c-detail-ui-001/result.json) đạt
36ảnh managerdesktop: Resolved stockcount2/1/-1/nativeSubmitted; Primary4Closed/
Supplement1Ordered; Draft/Published hiện hành-lịch sử/RevokedKnowledge vàlesson
source; Plan1/used1/remain0; Allocation tồn1/PRbù1; historyEstimate1record.
Module tabs vàcataloglabel/filter/detail hoạt động.32offlinechecks không thay
native/securityUAT; toàn Cdocs/nativecount/roles/grants/cases/counts/MinhAn hash
không đổi. Không write/permissionmới hoặcUIA/B. Pending/Replacement/multiversion/
fallback/>50/mobile/persona/writes NOT RUN trongrun; không đóng toàn T42/C01–C06.


### UI-G1–G7 — mục tiêu theo nghiên cứu

G1–G7 trong plan mục21 là cổng hoàn thiện UI trong phạm vi T42/C01–C06.
Hiện In progress, chưa có run sửa mới nên chưa PASS. G1 cần riêng: phiếu đã
trả hết không mở lệnh trả; phiếu còn hàng vật lý nhưng Released vẫn cho trả
đúng lượng; consume/transfer không dựa quantity gốc; form module chọn nguồn
phải đọc lại ngữ cảnh, số vượt mức bị chặn trước gửi; stale/deny không ghi.
Các giai đoạn khác cần evidence đúng phạm vi, không lấy một managerdesktop
thay toàn persona/mobile hoặc lấy offline thay native/browser.

### T42/UI-G1 — custody 12/12/2026

[Run](../../evidence/runs/2026-12-12-c-ui-g1-state-guards-001/result.json)
60offline/9native đạt: Released còn physical1 vẫn mở trả1; Minh An physical0
không có lệnh trả/dùng/chuyển; form module chưa nguồn/nguồn0 khóa; nhập2 vượt1
khóa và sửa1 bật lại trên browser. Lan native đọc đúng scope/deny ngoài scope.
Không submit trên ca cũ; hashes/roles/grants/counts/MinhAn unchanged. Cache fail
và retest giữ trong report. Persona Lan browser, demand/supply/finance/knowledge
state guidance và các giai đoạn khác NOT RUN trong run, không suy toànG1/T42 Done.

### T42/UI-G2/G3/G6 — đọc và nối luồng 12/12/2026

[Run](../../evidence/runs/2026-12-12-c-ui-readability-001/result.json) chứng
minh manager tìm WO bằng tên, lọc item/kho trong ca, dùng/trả1 và source00051/52,
chronology2/2/1/1, muaFulfilled không nútghi, đóngthiếu1 có actor/reason, tài
chính120/100VND/UOM/chưainvoice, catalogexactversion và directdraft không trường
hệ thống. 11DOM giữ cấu trúc/loại executable; không thay domain/securityreview.
83offline forms/18display/10native và responseIC04schema đạt. Lỗi render/cache/
Userlookup/label giữFAIL rồi sửa; viewport320sample không toànWCAG. Hash ca cũ,
role/grant/nativecounts/MinhAn unchanged. Không transaction/quyềnmới hoặc A/B UI.
G1 context mọi form, G4 perPO/history, G5 compare, G6 lineage/authorreviewer,
G7 persona/mobile/assistive NOT RUN trongrun; không đóng toànT42/G1–G7.


### T42/UI-G4/G5 — per-source và đối chiếu 12/12/2026

[Run](../../evidence/runs/2026-12-12-c-ui-reconciliation-001/result.json): manager
đọc nguồn MC06 cũ4/3/0/0 và bù1/1/0/0, tổng nhận tốt4/allocated5, ETA07→08,
short-close1 có actor/reason. Lịch sử sai PO được ghiFAIL, sửa truy nguồn phiếu
rồi retest; có bước trả lỗi/duyệt mua bù. Hai dự toán fixture độc lập100k→120k,
qty1→2/rate100k→60k/hạn đổi và reverse−20k; bản duyệt lịch sử giữ Linh.
M07 đối chiếu phí1/HĐ1/còn0, invoice120/thu120/OS0, cancelled1 không cộng doanh
thu. 22ảnh;7unit/23native/6permission/83form/18display/5schema payload đạt.
Ca cũ/role/grant giữ nguyên; fixture API thêm2estimates/6commands/14events.
320px/Enter là mẫu kiểm, không toànWCAG. Customer browser, mọi persona/form,
crosscurrency browser, lớn50/200/error và toànG1–G7 chưa nghiệm thu.


### T42/UI-G1 — form source 12/12/2026

[Run](../../evidence/runs/2026-12-12-c-ui-form-context-001/result.json): manager
mở ETA từ module chưa nguồn bị khóa, chọn đúng demand tựrevision6; mở từ dòng
tự đọc nguồn; xóa nguồn khóa ngay và xóa revision. FAIL Link clear không gọi
onchange được giữ rồi sửa input handler/retest, formatterrevision0 sửa thành
trống. Bỏ nháp chặn invoice00005 đãghi sổ; decideEstimate tựbinding và bảng
2×60k/tổng120k/hạn. Không submit;99offline checks và hashesC/native không đổi.
10ảnh; persona/source còn lại/quantity/error browser/nhãn-UOM quote còn tiếp,
không đóng toànG1/T42/G7.


### T42/UI-G6/G7 mẫu — Knowledge family 12/12/2026

[Run](../../evidence/runs/2026-12-12-c-ui-knowledge-family-001/result.json)
manager thấy G6.1Published/G6.2Draft khác title nhưng cùng nguồn/scope/model;
không tự thu hồi. Mai thấy mình là tác giả nháp, hướng dẫn nhờ khác người duyệt,
menu không có tự công bố; catalog tách Published/Draft, owner/reviewer rõ.
Nhãn reviewernull sửa/retest; vùng bảng320px thiếu focus ghiFAIL, sửa tabindex/
name và ArrowRight thực sự cuộn. 10ảnh;14pure/99form/18display/5native đạt.
Native Nam chỉ thấy Published hiện hành và directDraftdenied, không thay bằng
browser Nam. APIfixture2Knowledge/3commands/3events được tách, oldrows/native/
MinhAn/role/grant giữ nguyên. Không claim directed lineage/fullWCAG/toànG7.


### T42/UI-G2/G5/G7 mẫu — Linh đọc dự toán 12/12/2026

[Run](../../evidence/runs/2026-12-12-c-ui-quote-customer-001/result.json): Linh
đọc2Cái×60k/tổng120k, diff1→2/+20k và người duyệt lịch sử; menu chỉ quyết định,
form tựbinding/name/UOM, nútchính vềcổngkhách. Chỉ mở/đóng, không duyệt/từchối.
FAIL optionalItempopup và Select1option chưadefault được sửa/retest, giữ ảnh.
Native vẫn deniedItem và finance nội bộ, no cost/charges/invoices trong DTO;
8native/112form/18display/14family/7unit đạt. HashC/nativecounts giữ nguyên,
khôngtransaction/grantmới. Form320pxfocus/khôngtràn là mẫu, chưa toànWCAG;
role navigation ngoài Linh chỉoffline và toànG1/G7 còn thiếu.


### T42/UI-G1/G7 mẫu — nhận mua bằng Lan 12/12/2026

[Run](../../evidence/runs/2026-12-12-c-ui-receive-guards-001/result.json): Lan
chỉ có allocate/receive, form chọnPO10 open2 thayPO9closed,0/0 và3>2 khóa,
lỗi thiếu kho khóa. Picker ban đầu chào kho không operate, giữ record rồi sửa;
chỉ kho G30 UI có grant được chọn. Một submit tạoPR00009 đúng1tốt/1lỗi và2SLE,
SHDeventLan/nativepostingAdmin, allocated1/short1; sourceopen0 không gửi tiếp.
Native PO approval bằng Mai API đãsửaAccountblocker, không Accounts User,
chưa thay browser mua/duyệt UAT. 15ảnh/130offline/26native/2schema; oldcases/
oldgrants/roles/G25 unchanged, newgrant chỉ khoUI có hạn. Native INR không phải
bằng chứng muaVND/cost. G1formkhác/navrole/fullG7 vẫn pending.


### T42/UI-G1/G7 mẫu — điều hướng Lan và Thảo

[Run](../../evidence/runs/2026-12-12-c-ui-role-navigation-001/result.json):
Lan thấy kho/mua, mở Demand rồi quay lại M06 cùng WO; Thảo chỉ thấy tài chính,
đọc Material Use cũ rồi về M07 cùng WO. Sáu ảnh và giải thích từng màn;
68navigation/130form/18display/14family offline đạt, native hashes/counts và
Minh An C01 unchanged. Không transaction/grant mới. Đây là presentation test,
không suy quyền server hoặc browser toàn role từ matrix offline. G1/G7 còn
form lượng, purchase approval money context và full persona/responsive/error.


### T42/UI-G1/G2/G7 mẫu — Mai đọc và duyệt mua

[Run](../../evidence/runs/2026-12-12-c-ui-purchase-review-001/result.json):
12ảnh, primaryPO11 và supplementPO13 mới Submitted đúng Mai khác Hùng, tổng
800/900INR, mở2 từngnguồn/chưa nhận. UI đủ quantity/UOM/rate/native currency/
line amount/net/thuế/tổng/kho/ngày/maker trước gửi; source/revision/hash tự mang.
Lý do chưa nhận vào form chặn gửi, nhập lại/Tab rồi thành công; ảnhFAIL thao
tác giữ nguyên. Nhãn Open sửa/retest; sample320px/dialog không tràn, bảngfocus
ArrowRight thật. 151offline/18+20native/4schema/13preservation; manager vẫn
deniedPO/Account, keeper/technician/customer/accountant deniedpurchase money,
managerngoàiscope denied. Setup2WO/3PO riêng, browser2approvals; ca cũ/quyền/
stock/payment giữ. Không suy VND/thuế, maker browser/concurrency hoặc toànG7.


### T42/UI-G1/G2/G7 mẫu — Lan phân bổ và trả lỗi

[Run](../../evidence/runs/2026-12-12-c-ui-quantity-sources-001/result.json):
18ảnh, chỉ một hold chưagánmax1; quantity2/0,5 khóa,1đạt, Demand2→3/5 thiếu2,
mở lại không chào hold đã gán. Return PR00010 ban đầu3lỗi/0trả/max3,4khóa,
trả1→PR00011, max2; nativegood2 vàallocated3 giữ, tồnG32central3/reject2.
186offline/16+15native/4schema/13preservation; đúng actorLan, không Accountread
hoặc grantmới, oldrows/roles/G25 giữ. Source layout fullwidth và320px đọc lại;
ảnh15 FAIL mở form giữ/retest16. Chưa chứng minh mọi đơn vị/concurrency/full
G1/G7; mở lại form chỉ đọc, không trả thêm2 còn lại để làm đẹp báo cáo.


### T42/UI-G1/G2/G3/G7 mẫu — kiểm kê đếm lại và duyệt chéo

[Run](../../evidence/runs/2026-12-12-c-ui-stock-count-001/result.json):23ảnh.
Nativecount00003 là APIsetup, không browsercreatecount. Lan gửi4/tệp1→Pending,
Mai nhập3/tệp2→Pending, negative/fraction bị khóa và Mai selfapprove disabled;
manager2 duyệt→Submitted/Resolved. Bảng5/3/−2Cái,held2; Bin3 và hold2, oldcases/
roles/grants/G25 unchanged. Native SLE actual_qty0/qty_after3/value_difference
−200VND theo StockReconciliation, không dùng actual_qty0 để suy không đổi tồn.
Auditcontrolreadonly sửa/retest08, actorđếmlạimấtsauduyệt sửa/history21–22;
lýdo chưa nhận bị chặn17 rồi đọc lại18. 222offline/21native/3schema/13preservation.
Final File childreadonly code/offline chưa Pending browserretest; không suy
đủ readonly từ chỉ ẩn Addrow. CreatecountUI/fullG1/G7/leastprivilege mọiManager
vẫn NOT RUN/partial, không lặp giao dịch đã xong để bù ảnh.


### T42/UI-G1/G2/G7 mẫu — tạo nháp và khóa bằng chứng duyệt

[Run](../../evidence/runs/2026-12-12-c-ui-count-create-001/result.json):17ảnh,
Lan tạoStockReconciliation00004 từUI, chặntrống/âm/lẻ,0cảnhbáo, sửa sốkhóa
đối chiếu; đếm4→gửi→manager2duyệt, Submitted/Resolved, Bin4/hold2. Bấmchild
FileởPending thấy disabled; khôngAdd/Delete, đủ browser retest khóa bảncuối
C-D33. 237offline/17nativebefore/22nativeafter/8schema/13preservation đạt.
APIsetup5commands10events/File riêng được nêu rõ, không browseruploadclaim.
Khôngđổi ca cũ/roles/grants; khôngmạng. Hai NOTRUN củaG33 đã córunmới chứng
minh, giữ kết quảcũ nguyên. ToànG1/G7 vàleastprivilege mọiManager vẫnpartial.


### T42/UI-G1/G2/G7 mẫu — Lan giữ chỗ và Hùng ghi nhu cầu

[Run](../../evidence/runs/2026-12-12-c-ui-material-input-001/result.json):18ảnh,
Lanđọc5/2/3Cái,chặn4vượtmaxvà0,5tráiUOM; hạntrống→chọntươnglai→giữ1.
Hùngđọc5/3/2, ghi tổngnhu cầu5Open cần14/12,khôngMR/PO; đọc lại cùngnguồn
khóa duplicate, không demandthứhai. HạndefaultnowFAIL01sửa02; thiếufeedback
FAIL06sửa07–08. Native10after/12before,277offline/4schema/13preservation đạt.
Mẫu320px/InputTabđạt; không toànG7/userstudy/WCAG. Khôngthêmrole/grant,
ca cũ/G25/G33/G34giữ nguyên; G1các form khác và nhiệm vụNam/Thảo còn tiếp.


### T42/UI-G1/G2/G3/G7 mẫu — Nam dùng, Lan trả và quyền link kho

[Run](../../evidence/runs/2026-12-12-c-ui-technician-custody-001/result.json):28ảnh.
Namform lượngtrống/StartedvisitđúngWO/UOM chặn3/0,5/bỏvisit, consume1native00059;
Lanformreturntrống/revision2readonly/chặn2>unused1, trả1native00060. Cuốitồn1/0,
held0, Use1khônghoàn. PlanđủvẫncóconsumeFAIL17sửa18; finalpositiveplanlimit
chưachạy vìconsume trướcpatch, khônggộp thànhPASS bảncuối. Menu/closuređạt.
LinknativeNamdenydetail11vàworkspace15đãsửa/retest12/16, LanmởSubmitted20,
không thêmquyềnAccount/role/grant. Tiêuđề02sửa13. 298offline/68nav/9before/
7interim/22after native/8schema/13preservation đạt; mẫu320trướcplanpatch, không
suyfullG7/WCAG. Giữca cũ. Tiếpfixturefinalplanpositive vànhiệmvụThảo.


### T42/UI-G1/G2/G5/G7 mẫu — lập dự toán và final plan positive

[Run](../../evidence/runs/2026-12-12-c-ui-estimate-compose-001/result.json):18ảnh.
Form trống lượng/giá/hạn, VND chỉ đọc, xem lại total/UOM; thiếu và hạn quá khứ
khóa, sửa giá khóa lại. Thảo tạo một dự toán150000VND, Linh duyệt đúng bản/hạn;
khách không nhận cost và không gọi được finance nội bộ. Phiên bản payload4
được chứng minh qua original command binding_hash, stale bị chặn/rollback.
Nam giữ2/plan1, nhập2bị khóa, dùng1thành công trên bản cuối native00063; plan
remaining0, giữ1dự phòng. Đóng gap cụ thể G36 final positive bằng ca mới.
322offline/23native trước/19native sau/14schema/13preservation đạt. Mẫu320px
không tràn, tablefocus và cuộn40px; không suy fullWCAG/userstudy. Ca cũ và
role/grant giữ nguyên; chưa Charge/invoice/payment. ToànG1–G7 còn tiếp.


### T42/UI-G1/G2/G5/G7 mẫu — ghi phí vật tư và giờ công

[Run](../../evidence/runs/2026-12-12-c-ui-charge-reconcile-001/result.json): 19 ảnh.
Đúng nguồn cùng công việc, chính sách chọn rõ, giá chỉ đọc, thiếu giá vốn/lý do
khóa, bảo hành không thuộc quyền lợi bị chặn. Sửa căn cứ khóa bản xem cũ;
nguồn đã đối soát không chào lại. Thảo ghi ba2vembldr: 1 Cái, giá bán 150000,
giá vốn 100000 VND; chmr2rks94: 0,05 giờ tính khách × 300000, giá vốn dựa
0,1 giờ thực tế × 100000. Native actor, source_key, cost basis, hai lệnh/ba
sự kiện đúng. Không tạo hóa đơn/thanh toán/SLE/GL; ca cũ và role/grant giữ.
362 offline/25 native trước/20 native sau/14 schema/13 bảo toàn. Giữ hai FAIL
và retest; Material ghi trước patch chỉ bổ sung nhãn truy cập, không replay;
Time ghi trên bản cuối. 320 px focus/ArrowRight cuộn 40 px đạt mẫu. Nhánh
bảo hành dương/Goodwill UI, thuế/ngoại tệ và toàn G1–G7 chưa được suy PASS.


### T42/UI-G1/G2/G4/G7 mẫu — chuẩn bị mua chính và mua bù

[Run](../../evidence/runs/2026-12-12-c-ui-purchase-prepare-001/result.json): 17 ảnh.
Hùng xem đúng MR/nguồn/quantity, giá và ngày trống, preview INR dự kiến, thay
giá khóa xem cũ; thiếu lý do mua bù/draft trùng bị khóa. Hai đơn native mới
đều Draft: 00016 qty2/rate400/total800 INR, 00017 qty4/rate450/total1800 INR.
Đã mở chỉ đọc chứng từ native sau tạo, không Submit/receive. Native binding
chứng payload/revision3 và6; stale trước submit MR bị từ chối không để lại
bản ghi. Legacy 4 args chỉ kiểm signature, không suy full runtime legacy.
389 offline/34 native trước/25 native sau/21 schema/13 bảo toàn đạt. Giữ
FAIL quan sát16 và retest17; 320 px focus/cuộn40 px đạt mẫu. Không có thêm
role/grant, toàn ca cũ giữ. Preview chưa thay tổng native sau thuế/tỷ giá;
không kết luận G1–G7 hoặc WCAG hoàn tất từ hai mẫu mua.


### T42/UI-G1/G2/G6/G7 mẫu — author/reviewer/technician

[Run](../../evidence/runs/2026-12-12-c-ui-knowledge-personas-001/result.json) PARTIAL:
19 ảnh Mai tạo bản nháp/reviewer khác công bố/Nam đọc G41.1 đúng scope/window.
Tìm model/tên/version, Enter mở, 320 px không tràn; Draft gep46ridum bị chặn
URL trực tiếp, giữ tài liệu cũ. Scope readonly không cần Company read; editor
và chooser có tên; TH paste không gộp chữ, editor-only dirty có cảnh báo.
400 form/68 nav/18 display/14 family/29 trước+20 sau native/7 schema/13 bảo toàn.
Facts đã nhập trước vá không tồn tại: site thiếu field. Đã thêm optional JSON
facts theo source bằng reload riêng Knowledge, giữ18row cũ, không backfill.
Guard/native roundtrip rollback đạt; browser facts write sau vá NOT RUN.
Không gọi toàn G7/WCAG hoặc C06 domain review PASS; chuẩn bị bàn giao theo
steering người dùng, không mở thêm luồng để lấp bằng chứng.

### T42/UI-C-D42 — tìm việc cần xử lý và gợi ý giá

[Run](../../evidence/runs/2026-12-12-c-ui-worklists-pricing-001/result.json)
kiểm browser Mai/Thảo: mở ca có tên từ danh sách, gợi ý chưa lập dự toán/chưa
khai vật tư, giữ WO khi chuyển module; Thảo G25×1 tự điền150000VND từ nguồn
đã duyệt có hạn, đổi lượng2 bỏ giá, giữ giá tay170000, xem lại tổng và khóa gửi
khi sửa. 320px/Enter/focus/ArrowRight là kiểm mẫu, không phải toàn WCAG.
400 form và10asyncpricecases offline,18native reads/deny/invalid và bảo toàn
timestamp native cả khoảng browser đạt. Không có command/giao dịch/quyền mới.
Ảnh9–19 sai capture target đã bị loại khỏi acceptance, giữ lịch sử và có ảnh
đúng tab20 trở đi. Không lấy ảnh sai để chứng minh actor hoặc trạng thái form.
Native positive Price List path chưa browser-test bằng Thảo vì không có quyền;
không cấp quyền để biến kiểm thử thành PASS. Không kết luận full persona/state.


### T43/UI-C-D43 — Kho lập kế hoạch trong phạm vi

[Run](../../evidence/runs/2026-12-12-c-ui-warehouse-picker-001/result.json): Mai không có native
Warehouse read vẫn chọn được đúng hai kho đã có Inventory read,operate; form G25×1
không báo lỗi quyền. Linh/Guest/Lan không có role lập kế hoạch bị chặn query.
15 ca async/payload offline đạt, cùng414form hồi quy;54bảng/TH02 giữ nguyên.
Không submit kế hoạch trên browser; không suy PASS toàn bộ persona hay ghi nghiệp vụ.
