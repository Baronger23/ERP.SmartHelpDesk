# Ma trận nghiệm thu C01–C06

Status: Active | Scope: C01–C06 | Updated: 2026-12-02

Bộ tiêu chí v1.0 theo [quyết định Selected](../../decisions/c01-c06.md). **Chưa chạy các ca dưới đây trong phiên soạn tài
liệu.** Kết quả 14 test giả lập IC-02 ở lượt trước là bằng chứng riêng, không
đánh dấu các dòng trong bảng này PASS. ID Txx dùng trong kế hoạch triển khai.

## Điều kiện chung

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

| T16a | Ops khai báo kế hoạch khi đã có hold, so với gói mới chưa có hold | Ca bị chặn hiện rõ lịch sử vật tư; gói mới vẫn lưu kế hoạch | Browser, dòng kế hoạch và trạng thái hold. |
| T16b | Chủ tenant đóng ca đã nghiệm thu có một hold ở kho cấp và hàng thừa ở kho tác nghiệp | Chặn và không đổi trạng thái trước phiếu trả. Sau phiếu trả, đóng ca và nhả hold kho cấp trong cùng giao dịch. Chỉ phiếu trả thay đổi tồn | Browser Ops, Desk, reservation, Bin và Stock Entry. |
| T16c | Hàng còn trên xe nhưng phiếu giữ đã Released | Ops vẫn cho kho trả vật tư có truy vết; lệnh đóng vẫn kiểm tồn custody thực | Browser theo vai trò kho, phiếu trả và chứng từ native. |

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

### T42 — Kiểm lại C-BR-002 và C-BR-003, 09/12/2026

[Run develop UI](../../evidence/runs/2026-12-09-develop-ui-001/result.json) lưu
hai lượt KTV trong cùng phiên Desk. Lượt đầu Incomplete, lượt hai Started;
route/form có đúng ID mới sau start và hai lần consume. Hai use trỏ đúng hai
visit, mỗi use một đơn vị. C-BR-002 đạt trong ca kiểm lại này, nguyên nhân của
lỗi lịch sử chưa xác định.

C-BR-003 tái hiện trước sửa, sau C-D21 mở reserve từ expiry có microsecond chỉ
có một dialog. Giữ ngày mặc định khi gửi tạo reservation Held một đơn vị;
native reads xác nhận expiry nguồn giữ phần lẻ và expiry mới đến giây.
Giữ ảnh FAIL trước sửa cùng kết quả PASS sau sửa. Phạm vi này bổ sung T42.
