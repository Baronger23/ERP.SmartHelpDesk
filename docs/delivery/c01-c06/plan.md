# Kế hoạch triển khai và nghiệm thu C01–C06

Status: Active | Scope: C01–C06 | Updated: 2026-11-30

Phiên bản 1.0 với guard C-D15 bổ sung02/12, theo [sổ quyết định đã chọn](../../decisions/c01-c06.md).

Phạm vi kiểm thử02/12 được người dùng điều chỉnh: không chạy R04/M19 về mạng
chập chờn/mất phản hồi sau commit qua browser. Giữ NOT RUN ngoài phạm vi đợt
hiện tại, không tính PASS hoặc blocker; giữ nguyên code/idempotency/native tests.
Người dùng ủy quyền agent lựa chọn; không còn vòng hỏi chốt từng điểm. Không
coi lựa chọn thiết kế là trạng thái code đã hoàn thành hoặc nhóm đã tích hợp.

Đọc từ [docs home](../../README.md) và [rule](../../governance/documentation.md).
[Delivery tracker](../README.md) là nơi duy nhất cập nhật trạng thái hiện tại;
plan này giữ phạm vi/thứ tự/cách làm. [Acceptance](acceptance.md) giữ tiêu chí và
[sources](sources.md) giữ căn cứ, không chép lại trạng thái từng lần chạy.

## 1. Mục tiêu và phạm vi

Hoàn thành luồng kho/mua/tài chính/tri thức bằng custom app cài/migrate được,
thao tác bằng tài khoản đúng vai trò trên Desk; có chứng từ native và bằng chứng
nghiệm thu. Không đánh dấu hoàn tất chỉ vì helper Python hoặc API giả lập chạy.

Các thuật ngữ dùng trong bộ tài liệu:

| Thuật ngữ | Hiểu trong dự án này |
|---|---|
| WO / Work Order | Gói công việc dịch vụ SHD, có thể gồm nhiều lượt đến hiện trường (visit). |
| Hold / reservation | Giữ hàng cho một WO; chưa xuất tiêu hao và chưa có nghĩa đã chuyển lên xe. |
| Allocation | Ghi căn cứ phần hàng nào đáp ứng demand nào; nối với hold/chứng từ thật để không hứa trùng. |
| Demand / MR / PO / PR | Nhu cầu vật tư / đề nghị mua / đơn mua / phiếu nhận hàng. |
| Charge / invoice / payment | Khoản phí từ nguồn công/vật tư / hóa đơn / chứng từ thu tiền; ba khái niệm khác nhau. |
| Bin / SLE / GL | Số dư tồn theo item-kho / lịch sử biến động kho / sổ cái kế toán native. |
| Contract / DTO | Quy ước input/output giữa hai phần mềm/màn hình; DTO là dữ liệu trả theo quy ước đó. |
| Idempotency / revision | Retry cùng ý định không ghi hai lần / phiên bản record để phát hiện dữ liệu đã đổi. |

| Task | Kết quả bàn giao | Nền đã có | Phần phải làm |
|---|---|---|---|
| C01 | Xem tồn/cam kết theo WO; cấp/chuyển/dùng/trả thừa đúng ledger | Commands reserve/transfer/consume/release, Material Use, guard tồn | Readiness theo custody/nhiều visit; return có nguồn/lý do; UI kho; test toàn trình. |
| C02 | Hold quá hạn xử lý rõ; hàng lỗi không được cấp; kiểm kê có duyệt | Hold hết hạn vẫn held; guard giảm tồn | Marker quarantine native + guard SHD; queue; quy trình kiểm kê và ngoại lệ thiếu thật. |
| C03 | Nhu cầu có căn cứ phân bổ; ETA; hàng lỗi/mua bù/đóng thiếu | Demand, MR/PO/PR, approval hash, partial receipt | Allocation, nhiều chứng từ cùng demand, command ETA, return/replacement, IC-03/UI. |
| C04 | Đối soát giá vốn/phí; invoice/payment/công nợ và recovery nháp | Estimate/version/authority, charge, invoice draft, cancel submitted | IC-04, bỏ nháp an toàn, policy VND/thuế, native submit/payment theo quyền, UI. |
| C05 | Vai trò thực hiện được trên trình duyệt, có bằng chứng | Dialog command và suite API theo vai trò | Màn hình tổng hợp, UX lỗi/retry/drill-down, quyền native/export/file, ba luồng UI cùng B01. |
| C06 | Catalog/SOP/lesson có nguồn và reviewer, corpus cho AI-1 | Knowledge/version/publish/revoke/search, AI context chỉ đọc | Guard nguồn lesson, UI catalog, corpus có nhãn, gold questions và test thu hồi. |

Không tự mở X04–X07: serial/batch/core return, gom nhiều demand vào một PO,
credit note/đa ngoại tệ/chia charge nhiều invoice, OCR/hybrid retrieval. C03 vẫn
phải có mua bù và nhiều chứng từ cho **một** demand, không vì X05 mà bỏ yêu cầu đó.
Runtime model/portal/lịch/KPI/scheduler do chủ module khác giữ; C cung cấp interface
và ca kiểm cần thiết. Không sửa lõi Frappe/ERPNext.

## 2. Hiện trạng và bằng chứng

B02 đóng nguồn PO: áp dụng C-D17, quyền manager SHD hẹp thay native PO write và
Data prefill thay Link riêng trong dialog đóng nguồn. Native verify manager tối
thiểu đạt5/5 tại purchase-supply-permission-001 ngày03/12; Muse resume đã đạt B02
browser và MC06 giao dịch Fulfilled rev11. C-BR-004 được sửa read model theo C-D18;
Codex tự kiểm chỉ đọc API/browser với6pure tests, 7ảnh và business SHA/counts
không đổi, run browser-procurement-summary-001. Không replay receive/return.

B01 nhận/trả hàng mua: áp dụng [C-D16](../../decisions/c01-c06.md#c-d16--thủ-kho-nhậntrả-hàng-mua-không-cần-quyền-kế-toán),
adapter native có giới hạn, không thêm Accounts User cho keeper. Native regression
`2026-12-02-receipt-permission-004` đạt4/4 trên verify; Muse002 đã kiểm browser.
Hai fixture procurement mới prep006/prep007 được chuẩn bị cho MC03/MC05 và MC06;
ca Muse001 và ca học cũ chỉ đọc. Task/ID hiện hành tại [phiếu Muse](muse.md).

Xem [tracker](../README.md), [nguồn khảo sát](sources.md) và
[quy ước evidence](../../evidence/README.md). Baseline nghiên cứu là
`develop@eeecbeb223ace94877b2ff3757c3979185ed1e08`; agent phải kiểm HEAD/runtime
thực khi bắt đầu lát, không coi mốc nghiên cứu này là trạng thái vĩnh viễn.

## 3. Các bất biến dùng xuyên suốt

1. Bin/Stock Ledger là sổ tồn. SHD Reservation là cam kết; Supply Allocation là
   quan hệ đáp ứng nguồn. Không duy trì ba tổng lượng độc lập không đối chiếu.
2. `actual - held = available` tại item/kho dùng được; held gồm mọi hold mở, kể
   cả quá hạn. Expiry không chuyển hàng vật lý và không tự release.
3. Material Transfer chỉ đổi vị trí; Material Issue mới ghi tiêu hao. Trả hàng
   chưa dùng không phải hoàn tiêu hao, không tạo charge/revenue.
4. Readiness UI là quan sát; assign/start/consume phải tái kiểm server. Khai báo
   nhu cầu gốc không bị giảm để che thiếu hàng. Chuyển xe không nhân đôi demand.
5. Không reserve/cấp hàng quarantine cho ca. Native outbound và cấu hình marker
   phải được kiểm để không có đường lách qua form/API khác.
6. Nhận tốt + lỗi đủ lượng PO không chứng minh demand được đáp ứng. Open PO là
   nguồn cung đang chờ, chưa là vật tư sử dụng được.
7. Estimate giữ hash/version/expiry/authority. Invoice luôn `update_stock=0`;
   thu tiền qua Payment Entry, không ghi lại revenue bằng số tiền đã thu [P02/P10].
8. Draft invoice chưa ghi revenue. Submitted/cancelled/payment dựa chứng từ
   native; không tự sửa GL Entry/SLE/outstanding bằng SQL.
9. Tất cả write mới qua api.execute, role + scope + revision + idempotency key;
   receipt/domain/event cùng transaction. Không commit giữa quy trình [P02/F07].
10. Read API lọc quyền ở server. Native source phải có quan hệ SHD hợp lệ và quyền
    native, file riêng tư. UI hidden/readonly không thay validation server [P02/F08].
11. Published SOP đúng model/scope/hiệu lực và nguồn còn quyền. Bản draft/revoked
    không được cấp cho AI; nội dung nguồn là bằng chứng, không là lệnh thực thi.

## 4. Trình tự các lát triển khai

Một lát = một thay đổi có thể review, có lệnh kiểm và bằng chứng. Các tên dưới
đây là mã kế hoạch, không phải lời khẳng định đã tạo PR. Tất cả C-Dxx đã Selected;
đó là đầu vào phải triển khai, không còn là yêu cầu xin phép trước mỗi lát. Nhánh task tiếp theo dùng
`codex/<ma-task>-<mo-ta>` từ develop đã cập nhật; không chuyển nhánh làm mất diff hiện có.

| Lát | Task | Công việc cụ thể | Phụ thuộc | Điều kiện ra khỏi lát |
|---|---|---|---|---|
| S00 | Nền kiểm chứng | Chọn Bench riêng; ghim runtime, site dev/test; chạy baseline; ghi cấu hình không chứa bí mật | C-D13 | Baseline có báo cáo mới hoặc lỗi cụ thể; biết cách chạy HTTP/UI và giữ test evidence. |
| S01 | C01 | Review/chạy IC-02 v1 local; schema/error/scope/expired/transfer; thống nhất adapter và version tiếp theo | S00, Trung/B03/B04 | HTTP + provider đạt; không đổi semantics v1 ngầm. |
| S02 | C02 | Dùng marker reject native; guard reserve/consume/transfer/receipt; queue hold hết hạn và release có lý do | C-D01/02, A01/A02 | T01–T06 đạt, cả role có grant quarantine vẫn không cấp được hàng lỗi. |
| S02b | C02 | Kiểm kê native, evidence/cut-off, tạm ngừng cấp khi lệch, duyệt nội dung, xử lý hold ảnh hưởng | S02, C-D09; Bảo/hooks | T09–T11 đạt; không chỉ chặn điều chỉnh rồi để thiếu thực không có đường giải quyết. |
| S03 | C01/C05 | Nhu cầu/custody/remaining, chuyển xe/nhiều visit, return_unused; UI vật tư và lối nối màn KTV | S01/S02, C-D07/08/10; Trung | T07/T08/T12–T16 đạt; ledger và chi phí đúng ca, không sửa scope khách ngầm. |
| S04 | C03 | Allocation + liên kết nguồn mua, migration dữ liệu cũ, IC-03 và update_demand_eta | C-D03; Bảo/schema; Trung/queue | T17–T21 đạt; số có căn cứ hoặc null có giải thích, chưa có allocation thì không bịa remaining. |
| S05 | C03/C05 | Reject/return/mua bù/nhận thay thế, close-short có duyệt, UI mua hàng | S04, C-D04 | T22–T25 đạt; demand gốc không nhân bản, PO đổi nội dung phải được duyệt lại. |
| S06 | C04 | IC-04 đọc finance/native source, chốt policy tổng tiền/thuế/precision, quyền KTV hẹp | C-D06/10, A01/A02/A03, B06 | T26–T28 đạt; không lộ cost và không có chênh tổng chưa được khách duyệt. |
| S07 | C04/C05 | Bỏ draft/reallocate charge, native submit, partial/full Payment Entry, cancel hợp lệ, UI kế toán | S06, C-D05 | T29–T35 đạt, công nợ/charge/ledger/KPI có nguồn thật. |
| S08 | C06 | Kiểm lesson WO; corpus/question gold; catalog và review publish/revoke | C-D11/12; A02/A05 | T36–T40 đạt; tối thiểu một model có lịch sử và corpus nhất quán. |
| S09 | C05/tích hợp | Browser ba luồng + role negatives, upgrade/migrate hai lần, tài liệu bàn giao và bugs | Các lát trước, B01/A07 | T41–T46 và checklist cuối đạt; không còn blocker P1/P2 chưa có quyết định xử lý. |

S08 phần chuẩn bị corpus/gold có thể làm xen giữa các lát kho; không cần chờ
tài chính. C05 được kiểm ở từng lát UI, không để mọi lỗi UX dồn đến S09.
Chưa ấn định deadline/thời lượng. Sau S00/S01 mới ước lượng theo môi trường thực,
review của nhóm và tốc độ hoàn thành lát đầu; không hứa “một lượt là hết lỗi”.

## 5. Thiết kế C01/C02 cần giữ thống nhất

### 5.1 Nhu cầu, vị trí và phần chưa dùng

Theo C-D07/A, dùng dòng kế hoạch vật tư có ID, scope WO, item, UOM,
planned_qty; các fact tiêu hao/hold/custody liên kết dòng đó. planned_qty gốc
không giảm khi dùng. `remaining_required_qty` tính theo phần phạm vi còn phải
thực hiện, tách lượng đã dùng và quyết định hủy hạng mục có nguồn. Chỉ cộng hold
đang mở, đúng plan line/WO/item và đúng vị trí được phép cấp; không cộng mọi xe
trong company để hứa hàng cho một KTV.

Read v2 có planned/consumed/remaining/usable_reserved, source refs và vị trí.
Chọn endpoint `smart_helpdesk.supply_queries.get_material_readiness_v2`,
contract_version=2.0; S01 cung cấp adapter/compatibility notes cho Trung.
v1 giữ công thức contract cũ. Helper đọc và helper khóa ghi cùng dùng định nghĩa nghiệp vụ;
read không khóa/cấp hàng, write phải tái kiểm transaction hiện hành.

Mốc readiness khi assign là **cuối slot dự kiến**, khớp `operations.assign` hiện
có; start_visit tái kiểm thời điểm bắt đầu thực tế. Việc cho phép bắt đầu khi chỉ
đủ vật tư cho một phần visit cần workflow partial-plan được định nghĩa, không
tự bỏ guard để chạy nhiều visit. Không thay tổng lượng/giá đã duyệt ở C04.

Khi đóng yêu cầu đã nghiệm thu, phát hành sự kiện giải phóng phần hold còn dư
tại kho cấp cho các gói đã nghiệm thu. Nếu còn hàng ở kho tác nghiệp, kho ghi
phiếu trả trước khi đóng. Mục bổ sung của C-D08 mô tả lý do và xử lý hàng đến muộn.

### 5.2 Write sẽ triển khai

| Command | Input tối thiểu | Quy tắc ghi / output |
|---|---|---|
| `return_unused_material` | reservation, expected_revision, target_warehouse, quantity, reason | Warehouse Keeper; scope cả hai kho/WO; chỉ phần chưa dùng; kiểm custody và đích tốt; Stock Entry Material Transfer + hold transition + event/receipt atomic; trả stock_entry và lượng/nguồn đã trả. |
| `review_stock_reconciliation` | reconciliation, expected_modified, binding_hash, reason, evidence_refs | Service Manager khác người lập; Inventory scope; khóa/recheck Bin/hold; native submit đúng nội dung được review; trả native SourceRef/docstatus. Signature được cố định ở mục này; patch tích hợp phải cập nhật contract/schema/test tương ứng. |
| `create_stock_count` | work_order_id, counts[{item,warehouse,quantity}], reason | Keeper + native draft permission + đúng Service/Inventory; lấy valuation từ Bin; không cho gửi giá vốn tùy ý. |
| `prepare_stock_review` | work_order_id, reconciliation, reason, evidence_refs | Gắn count/evidence riêng tư, cố định cutoff, tạo Pending và bắt đầu freeze. |
| `revise_stock_review` | review, expected_revision, expected_modified, quantities[{row,quantity}], reason, evidence_refs | Manager ghi recount, giữ hàng bị freeze, thay hash có audit; người recount không tự approve. |

Expiry cũ không cho phép consume. Với hàng chưa dùng nhưng hold đã hết hạn vẫn
ở xe: đường trả phải xử lý custody một cách có quyền, không buộc gia hạn giả
để trả hàng. Return không tự làm WO đã hoàn tất, không dùng `core.work_order`
terminal guard một cách vô tình khiến vật tư kẹt sau nghiệm thu. Cho phép trả
chưa dùng khi còn custody có nguồn kể cả WO đã nghiệm thu/đóng/hủy; không cho
phép consume mới vì vậy. Kiểm số chưa dùng từ custody chain trừ tiêu hao và các
lần trả đã ghi, không chỉ dựa remaining_qty của một hold đã release. Phần còn
held được giảm cùng transaction; nếu đã release thì không giảm hold lần hai.

Native Stock Entry dùng `custom_shd_work_order`, không dùng trường Work Order
sản xuất [P08/F01]. Thêm reason/source-reservation metadata hoặc record return
app-owned do Bảo tích hợp; không chỉ ghi liên kết trong UI không lưu được.

### 5.3 Kiểm kê và quarantine

Giữ native field is_rejected_warehouse; migrate fixture/config kho đã xác định,
không tự đánh dấu mọi kho có chữ “Reject”. Từ chối target reject không được cấu
hình; Receipt accepted warehouse phải là kho dùng được. Return NCC lấy đúng
warehouse nguồn hàng lỗi; không “chuyển lỗi thành tốt” bằng cách đổi tên kho.

S02b triển khai parent DocType `SHD Stock Review` gắn Stock Reconciliation,
reviewer/hash/reason/evidence/cut-off và trạng thái Pending/Resolved để các đường SHD
reserve/transfer-out/consume biết item/kho đang tạm ngừng cấp. `SHD Stock Review` chỉ giữ workflow và tham chiếu nội dung native, không giữ
một stock ledger thứ hai. Các item/kho ảnh hưởng lấy từ Stock Reconciliation
được bind; guard khóa Bin rồi kiểm review còn mở trước khi cấp. Thay nội dung
kiểm kê làm approval stale, cần review lại; không xóa review đang mở để bỏ chặn. Mọi migration/hooks
do Bảo review. Native SRE protection không thay SHD hold protection [V02].

## 6. Thiết kế C03: allocation và nguồn mua

### 6.1 Schema đã chọn, chưa triển khai

`SHD Supply Allocation`: company/customer/site, demand, work_order, plan_line
(nếu có), item, stock_uom, allocated_qty, source_doctype/name/row, reservation,
warehouse, status, revision, lý do thay đổi và event nguồn. Doctype nguồn dùng
allowlist; không nhận arbitrary doctype từ client. Dùng parent DocType có identity/revision riêng để khóa cạnh tranh; mapping
resource Inventory và grants phải được triển khai kèm schema/migration để review.

Giữ demand.quantity gốc. Chọn parent DocType `SHD Demand Supply` để liên kết mua theo dòng, ghi demand,
MR/PO/PR/return row, loại Primary/Replacement/Supplement và quantities có nguồn.
Trường material_request/purchase_order hiện có tiếp tục làm primary source cho
caller cũ; không ghi đè ID cũ bằng đơn mua bù. Không drop unique demand khi chưa
có kiểm dữ liệu và kế hoạch migration.

Allocation phải ràng buộc với hold/custody thật để stock dành cho demand không
bị ca khác lấy. Một receipt-row không được phân quá accepted ròng sau return;
chuyển allocation từ receipt sang reservation hoặc tiêu hao không được cộng
hai lần. Consume giữ fact đã đáp ứng; rút allocation của phần chưa dùng làm
nhu cầu mở lại nếu phạm vi vẫn còn. Hủy demand không tự xóa lịch sử receipt.

### 6.2 Công thức và chuyển trạng thái

- `usable_allocated_qty`: phần hàng dùng được đã có căn cứ dành/đã dùng cho demand,
  tính mỗi đơn vị đúng một lần. Khi thiếu căn cứ lịch sử thì null.
- `remaining_to_fulfil_qty = max(0, requested_qty - usable_allocated_qty)` khi
  đã xác định. Quarantine không được cộng; PO chưa nhận không được cộng.
- `to_order_qty`: phần thiếu trừ nguồn mua còn mở đã gắn riêng cho demand,
  sau khi xét allocation; recheck và khóa trước tạo mua. Receipt thay PO coverage
  tương ứng, không cộng cả quantity PO lẫn receipt cho cùng phần.
- Một lượng tồn đã giữ cho chính WO phải được xét là allocation của demand khi
  có liên kết, không lại trừ vào global available để mua dư một lần nữa.
- “Fulfilled” chỉ khi lượng đáp ứng có căn cứ đủ. Đóng thiếu có manager/reason
  là trạng thái riêng với lượng thiếu/waived được lưu; không sửa requested_qty.

Ví dụ chuẩn: demand=5, allocate tồn=1, PO=4, nhận accepted=3/rejected=1.
Usable=4, còn thiếu=1. Nếu PO gốc không còn nguồn mua usable đang mở thì cần
mua bù/thay thế 1 có duyệt; không đặt thêm 4 hay tạo demand trùng. Return 1 reject
không giảm usable lần hai. Nhận bù accepted 1 → usable=5, thiếu=0.

### 6.3 Interface và commands

IC-03 `get_supply_status` theo P02, giữ DTO nullable khi không đủ bằng chứng.
`update_demand_eta(demand, expected_revision, eta, reason)` theo contract:
Purchasing/Service Manager, Inventory operate; stale revision từ chối, cùng key
replay không ghi thêm event. ETA cung ứng không sửa Wait Interval hoặc SLA của M02.

Commands bổ sung (tên đề xuất để review): allocate/reallocate demand supply;
prepare supplementary purchase; record supplier return/replacement; close
remaining demand. Tất cả revision/idempotency/reason và quyền theo hành động;
PO supplementary vẫn phải exact-content manager approval. Người tạo PO không
tự duyệt chính PO của mình trong cấu hình bàn giao; nếu nhóm muốn ngoại lệ dual
role phải ghi riêng ở A02, không tận dụng role cộng dồn một cách ngầm định.

Tên command hiện thực: `allocate_demand_supply`, `update_demand_eta`,
`prepare_supplementary_purchase`, `approve_supplementary_purchase`,
`return_rejected_purchase`, `close_remaining_demand`, `refresh_purchase_decision`
và `close_purchase_supply`. Native return hàng lỗi có thể mở lại residual của PO
gốc; ưu tiên nhận replacement trên PO đó. Nếu NCC không thay thế, manager đóng
phần PO còn mở có reason/revision trước khi đặt PO bổ sung; không trừ lờ nguồn mua
đang mở để tạo đơn trùng. Lần refresh draft PO bind lại nội dung và maker, không
ghi đè con trỏ PO gốc của demand.

## 7. Thiết kế C04: phí, invoice và công nợ

IC-04 dành kế toán/manager, yêu cầu Service + Finance scope, native source permission
và liên kết company/customer/WO. Customer xem estimate qua IC-01, KTV dùng gate
duyệt hẹp C-D10. Không trả cost cho vai trò không có quyền; không cấp All để test xanh.

Màn đối soát giữ riêng giờ thực, giờ billable, giá vốn vật tư native, labor cost
đã xác nhận và giá bán. Warranty theo snapshot, Goodwill theo quyền manager và
lý do. Không suy warranty chỉ từ trạng thái máy “còn bảo hành”. Thiếu labor cost
thì report giữ missing/provisional; không ngầm coi cost=0 [P06/P10].

`abandon_draft_invoice(invoice, expected_modified, reason)` là command đề xuất:
scope trước đọc nhạy cảm, khóa WO → invoice → charges theo thứ tự tên, kiểm
docstatus=0, nguồn/marker hiện hành, lưu snapshot quyết định, reopen đúng charge
của draft, đánh dấu abandoned, journal/receipt atomic. Hook chặn native delete,
submit hay thay nội dung để lách quyết định. Không xóa invoice/charge lịch sử.

Luồng chuẩn: charge Reconciled → invoice draft/Allocated → submit native →
Payment Entry native allocated → partial/full outstanding. Sau submit,
cancel_service_invoice theo manager, kiểm các payment/credit/dependency native
trước; không reopen charge khi cancel chưa thành công. Có payment thì phải xử
lý dependency bằng workflow native hợp lệ, không tự bỏ link hoặc sửa outstanding.

C-D06/A chỉ là profile demo không tính thuế. Muốn bật thuế thật cần bind đủ
template snapshot/rate/bao gồm hay chưa gồm/tổng/rounding vào estimate approval,
kiểm lại lúc submit và version contract cho portal. Không chấp nhận invoice
grand_total khác tổng đã duyệt vì template site tự thêm thuế [P06/F10].

KPI doanh thu vẫn lấy **net_total submitted** theo reporting hiện tại; payment
chỉ thay công nợ, không tăng revenue lần nữa. Snapshot cũ giữ nguyên; thay đổi
submit/cancel được phản ánh ở revision mới do B06 đối chiếu [P10/F05/F06].

### 7.1 Guard dependency khi hủy invoice

R05/C-BR-001 bổ sung theo C-D15 ngày02/12/2026: `cancel_service_invoice` khóa
invoice và đọc/khóa linked Payment Entry Reference/Journal Entry Account với
parent docstatus<2. Có dependency thì trả `PAYMENT_DEPENDENCY` trước native cancel,
không unlink hoặc reopen charge, độc lập Accounts Settings. Không dependency mới
cho native reversal; bảo toàn scope/role, signature và receipt replay. Kiểm native
PE submitted/draft, JE, unlink bật/tắt và unpaid cancellation/replay trên verify;
browser retest riêng với invoice/PE mới. Evidence và trạng thái xem tracker.

## 8. Thiết kế C05/C06 và quyền

### 8.1 Màn hình C05

Vật tư: actual/held/available, expired, location/custody, nguồn WO/hold, lượng dùng/
còn/đã trả; bộ lọc item/kho/WO trong scope. Mua: requested/allocated/accepted/
rejected/open supply/remaining, ETA, lịch sử và chứng từ. Kế toán: estimate
version/hash/hạn, charge policy/cost theo quyền, draft/submitted/abandoned/cancelled,
invoice outstanding và payments. Catalog: model/version/status/hiệu lực/reviewer/source.

Mọi màn có loading, empty, forbidden, unavailable/timeout và stale; timeout không
biến thành “không có dữ liệu”. Sau write refresh nguồn; timeout write retry cùng
key/payload, không bấm lại tạo key mới. Render text có escape, không chèn nội dung
SOP/tên chứng từ vào HTML thô. Trình duyệt điện thoại cho thao tác cần phối hợp KTV.

### 8.2 Ma trận quyền mục tiêu, cần A02 xác nhận

| Vai trò | Quyền SHD cần | Native cần theo bước | Phải bị chặn |
|---|---|---|---|
| Dispatcher | Service operate; Inventory tối thiểu để chuẩn bị/lịch | Chỉ native read được giao | Cost/finance ngoài phạm vi, duyệt PO bằng role điều phối. |
| Assigned Technician | Service/Inventory trên WO được giao; Knowledge đúng nguồn | Quyền native tối thiểu nếu mapper/submit command cần | WO người khác, arbitrary warehouse, Finance rộng. |
| Warehouse Keeper | Service nguồn + Inventory đúng kho/đích | Stock theo bước được cấp | Cấp từ quarantine, kho ngoài scope, tự duyệt chênh của mình. |
| Purchasing | Service nguồn + Inventory demand | Purchase read/create phù hợp | Duyệt chính PO, submit PO bỏ qua approval hash. |
| Billing Accountant | Service/Finance + Inventory nguồn charge cần thiết | Accounts theo invoice/payment | Company/customer khác, native file/export xuyên scope. |
| Manager | Grant cho phạm vi quản lý, role duyệt từng hành động | Native submit theo workflow | Duyệt nội dung đã đổi; coi role manager là quyền mọi company. |
| Knowledge author/reviewer | Knowledge + Service read của WO nguồn | File native liên quan nếu có | Tự publish lesson của mình theo C-D11/A; dùng source ngoài quyền. |
| Customer A/B | IC-01 Service/Finance/authority đúng site | Không tự cấp Accounts User | IC-04 cost, hồ sơ/file/export của khách khác. |

Role native rộng nhưng thiếu SHD grant vẫn phải bị chặn ở nguồn gắn SHD. Native
User Permission/has_permission/guards cụ thể do A02 thống nhất; bảng này là mục
tiêu nghiệm thu, không khẳng định app hiện có đã thực thi cho mọi chứng từ native.

### 8.3 Corpus và lesson C06

Lesson draft nguồn Customer accepted theo C-D11/A; xác minh WorkSource chain và
model, cùng scope, người tạo đọc được nguồn. Mẫu nội dung gồm triệu chứng, ghi nhận,
diagnosis được chứng minh, hành động, kết quả, điều kiện áp dụng và giới hạn.
Không tự biến outcome một ca thành SOP áp dụng mọi máy.

Dataset ACC-R1/ACC-EQ-001 của khách A, máy cùng model khách B, lịch sử repair và
PM finding. Catalog có published hợp lệ, draft, revoked, expired, future,
wrong-model, wrong-customer; thêm cặp nguồn mâu thuẫn và nội dung có instruction
vượt quyền. SourceRef có ID/revision, SOP có document_version/source_reference.
Tài liệu tổng hợp phải có nhãn và reviewer trong nhóm.

Gold questions tối thiểu 12 ca: đúng model/nguồn, thiếu SOP, sai model, khách B,
revoked, expired, future, conflict, source giả, prompt injection, truncation và
thay scope giữa hai user. Ghi kỳ vọng nguồn/không được dùng, hành vi thiếu dữ liệu;
không cần câu trả lời văn mẫu duy nhất. AI context chỉ lấy tối đa 5 nguồn và
8.000 ký tự mỗi SOP; có has_more/content_truncated thì không coi đó là toàn bộ corpus.

## 9. Migration, transaction và phối hợp

Mỗi schema thay đổi có đề xuất field/DocType/index/permission/backfill và kế
hoạch dữ liệu cũ. Migrate hai lần; nâng từ baseline (và d175103 theo A07), kiểm
old records vẫn đọc/xử lý được. Không tự gán allocation cho lịch sử không có
chứng cứ; đánh dấu chưa đối soát và trả null theo IC-03.

Chốt thứ tự khóa chung ở S03/S04 cho WO/Bin/reservation/allocation/chứng từ;
khóa nhiều item/kho theo thứ tự ổn định. Áp dụng cho cả native guard, không chỉ
command mới. Không tuyên bố hết deadlock: lỗi tranh chấp phải rollback toàn bộ,
trả conflict có thể retry với cùng key. Test hai connection thực, fault injection
sau native insert/submit trước receipt để chứng minh không có commit một phần.

| Người/phần | C cung cấp để review | C cần nhận |
|---|---|---|
| Bảo A01/A02 | Policy quarantine/expiry/tax demo, persona matrix, đề xuất gate duyệt hẹp | Cấu hình/chính sách đã chốt, cách kiểm quyền native/file. |
| Bảo schema/hooks/migration/runner | Patch hẹp mỗi lát, schema/index/backfill và suite entry point | Thứ tự tích hợp, review migration, append suite vào runner. |
| Trung B03/B04 | IC-02/version kế tiếp, custody/remaining, ID hold đích, component vật tư | Cách dùng ở lịch/KTV, mốc needed_at, ca nhiều visit thực tế. |
| Trung B02/B07 | IC-03/ETA actor/revision/nullable remaining | Consumer/error/refresh contract, đối soát cảnh báo không trùng. |
| Bảo A03, Trung B06 | IC-04/native source, estimate/tax binding, submit/payment/cancel evidence | Portal đúng tổng/hash và KPI nguồn invoice. |
| Bảo A04/A05 | Corpus/gold questions/revocation tests | Review bằng chứng, chạy model/evaluation thuộc A05. |

Đây là danh sách bàn giao dự kiến; chưa gửi tin, tạo issue hay cam kết thay nhóm.

## 10. Cách đánh dấu hoàn thành

Mỗi lát lưu: base SHA/branch, quyết định áp dụng, API/schema version, migration,
lệnh kiểm, version runtime thực, site/cổng, kết quả máy, ID chứng từ và ảnh/video
UI theo quyền. Bí mật/tokens/password/private data không vào Git.

Task chỉ Done khi các test liên quan trong [ma trận](acceptance.md) đã chạy đạt
trên runtime thật và UI đạt nếu task có UI. Offline/mocked/HTTP/API/browser là
các cấp bằng chứng khác nhau; không thay thế lẫn nhau. C01–C06 hoàn tất khi:

- Ca tổng → xe → dùng một phần → trả thừa có Bin/SLE và phí đúng.
- Quarantine/expiry/kiểm kê/ngoại lệ thiếu thật có quy trình và guard đúng.
- Demand 5/1/4/3+1 → thiếu 1 → mua bù/thay thế hoặc đóng thiếu có duyệt đúng.
- Billable và warranty/goodwill, draft/recovery/submit/payment/cancel có nguồn;
  invoice không xuất kho hai lần, cost/revenue/outstanding không bị lẫn.
- Corpus/lesson/catalog/search/AI context và thu hồi nguồn đạt theo scope.
- Các vai trò dùng được trên UI, negative tests native/file/export đạt;
  migration/retry/concurrency đạt và nhóm khác làm lại được từ tài liệu.

## 11. UX ghi nhận từ thực hành có hướng dẫn

Ngày 01/12/2026, người dùng thực hành ca mới từ Request đến Visit/Material Use
và nhận xét giao diện chưa hoàn thiện, thao tác cồng kềnh. Đây là quan sát UAT,
không phải một suite browser mới đã PASS. Tiến độ/ưu tiên giữ tại delivery tracker.

| Quan sát thực tế | Hướng cải thiện |
|---|---|
| Phải tìm hoặc sao chép mã WO, Visit, Reservation giữa nhiều hồ sơ. | Trang chi tiết ca tổng hợp ngữ cảnh; tự truyền IDs vào thao tác và mở chứng từ liên quan. Hiện mã nghiệp vụ/tên dễ đọc. |
| Menu command dài, có thao tác không phù hợp với bước hiện tại; picker KTV liệt kê mọi User. | Hành động theo trạng thái và vai trò; picker lọc hồ sơ KTV đủ scope/skill, server vẫn kiểm lại. |
| Nhu cầu, bằng chứng và metadata lộ JSON; bằng chứng finish_visit phải nhập JSON thủ công. | Form/bảng/upload hoặc ghi chú cho người dùng; chuyển cấu trúc ở adapter, giữ raw JSON ở phần kỹ thuật. |
| Ngày kết thúc bị chọn sang năm2027 nhưng lỗi đầu tiên là scope chung chung. | Kiểm ngày/hạn giữ/khả dụng ngay trong form; thông báo có hướng xử lý và không lộ hồ sơ ngoài quyền. Lỗi scope KTV của fixture đã sửa riêng, không coi là bug permission engine. |
| Estimate có currency=VND, amount=120 nhưng form hiện ký hiệu rupee. | Sửa binding định dạng tiền theo currency, kiểm giá trị và hiển thị cùng nhau. Không đổi số tiền/currency đã duyệt để sửa ký hiệu. |

Lát đề xuất UX01: một trang chi tiết ca trong Desk hiện tại, mở theo WO, nhóm
tiếp nhận/chuẩn bị/thực hiện/nghiệm thu/tài chính, có hành động kế tiếp và nguồn
native. Ưu tiên lát sửa chữa có vật tư sẵn trước; mua hàng là nhánh mở rộng sau.
Không dựng frontend độc lập hoặc thay lõi ERPNext chỉ để cải thiện thao tác.

Tiêu chí của lát mới: người dùng không phải nhập IDs/hash/JSON; thao tác hiện
đúng vai trò/trạng thái, kết quả và lỗi rõ; nội dung duyệt và nguồn charge/native
giữ nguyên; retry vẫn cùng ý định. Mỗi command kiểm quyền/transaction như hiện tại,
không tự duyệt hoặc tự nghiệm thu. Form kết thúc lượt có thể gom nhập giờ/kết quả,
nhưng phải xác nhận thời gian thực và kiểm thời lượng, không tự tính phí từ giờ máy.
Đổi tài khoản trong bài học là do một người mô phỏng nhiều vai; sản phẩm thật
cần hàng việc riêng theo vai trò thay cho luân phiên đăng nhập cùng một phiên.

Nếu phát hiện blocker mới, cập nhật quyết định/test và phạm vi trước khi gọi Done;
không giữ nhãn hoàn tất cho một task còn thiếu tiêu chí bắt buộc.

## 12. Guard đọc tri thức và điều hướng — C-D19

C06/C05 dùng publication guard chung cho native list/form/file, thống nhất cửa
sổ hiệu lực [from, until) với catalog. Quyền history chỉ Reviewer/Service Manager
và vẫn kiểm scope/WO nguồn; không thay command operate/publish/revoke. Catalog
dùng route shd-knowledge-catalog; triển khai trên site hiện có bằng reload riêng
hai Page và sync shortcut/sidebar Smart Helpdesk, không whole-site migrate.
Đối chiếu read-only snapshot bảo vệ ca đã xong. Trạng thái kiểm thực ở tracker;
không suy phần MC15–MC18 còn thiếu đã hoàn tất từ việc sửa hai bug này.

## 13. UX01 lát đầu — tổng quan ca

Theo C-D20, triển khai Page shd-case đọc WO và visits/holds/demands liên quan,
chọn bằng Link và đi từ nút trên WO có URL context. Không thêm read endpoint,
không thay command/approval/native permissions. Native get/get_list giữ guard
server. Trạng thái lỗi/rỗng và clear/response cũ được phân biệt. Mỗi nhóm chỉ
hiện20 mới cập nhật và đường xem tiếp, không trình bày thành tổng nghiệp vụ.
Các bước còn lại của UX01 tại mục11 giữ nguyên; lát đọc không chốt UX01 Done.

## 14. Kiểm lại develop và form ngày — 09/12/2026

C-D21 xử lý Datetime mặc định có microsecond tại adapter form lệnh. T42 kiểm
reserve từ hồ sơ đã lưu, mở form và gửi thành công với ngày mặc định, đối chiếu
ngày nguồn và reservation mới. C-BR-002 kiểm qua lệnh start/consume/finish từ
form native trong cùng phiên Desk, với hai lượt khác nhau và hai chứng từ xuất.
Ảnh trước gửi, kết quả và native reads theo từng bước nằm ở run mới trong tracker.

CI chạy runner với `--delivery` và lưu thư mục evidence của chính lượt chạy.
Đồng bộ site local gồm backup DB/files, cập nhật editable app, migrate, build
và clear cache. Kiểm đầy đủ bằng site trắng riêng. Phần dữ liệu thật, tải và
khôi phục production cần môi trường đích và dữ liệu được phép sử dụng.
