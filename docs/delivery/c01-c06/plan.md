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

Điểm vào UI hiện theo [RW-D01–03](../../decisions/role-workspaces.md) và
[contract web app](../role-workspaces/plan.md): M05/M06/M07/M09 dùng controller
chung trong `/ops`, nguồn chứng từ đọc ngay trong ứng dụng. Hai command native
phát hành/thu tiền giữ quyền/transaction/binding của phần C04. Các tham chiếu
Desk bên dưới mô tả nền/bằng chứng cũ, không phải chính sách landing hiện hành.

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

### 8.2 Ma trận quyền mục tiêu

Chính sách khu vực/module và assignment hiện hành được chốt theo yêu cầu người
dùng tại [RW-D05](../../decisions/role-workspaces.md). KTV thuần dùng vật tư trong
Tech, không vào Ops/M05; không cần hỏi lại lựa chọn này. Bảng dưới giữ contract
scope/native nghiệp vụ, không cấp module bằng grant.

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


## 14. UX01 — màn làm việc M05/M06/M07/M09

Theo yêu cầu11/12/2026, dùng cùng khung shd-module-page của các màn module đã có:
heading/hướng dẫn, bộ lọc nội trang, thẻ tổng quan, tab và bảng nguồn. M05 tách
kho/plan/custody/quá hạn, M06 đọc demand và PO/PR, M07 tách charge/invoice,
M09 lọc catalog. Các số đếm ghi rõ phạm vi; không cộng khác UOM/tiền tệ và không
biến null thành số0. Không có dòng kế hoạch khác tồn kho0. Chọn/xóa WO và tải
lỗi xóa cả thẻ và bảng cũ; response version vẫn loại dữ liệu đến trễ.

Bốn liên kết module C đi tới Page riêng qua sync_module_navigation; các layout
khác được giữ. API/command/approval/native source và quyền không đổi, form ghi
hiện có vẫn sử dụng. [Run UI](../../evidence/runs/2026-12-11-c-ui-workspaces-001/result.json)
ghi desktop đọc/filter/tab đã kiểm và lần gián đoạn phiên; không suy mobile,
ma trận persona hay luồng ghi đã nghiệm thu.


## 15. UX01 — form thao tác kho/mua/kế toán

Bổ sung11/12/2026 theo yêu cầu người dùng: C commands dùng form thống nhất với
module workspace. Profile theo command chỉ tổ chức trường đã được catalog cấp:
nguồn, nội dung, lý do/bằng chứng, đối chiếu. Menu Page lọc domain, còn menu theo
dòng giao với actionsByType; quyền/điều kiện trạng thái vẫn kiểm server. Ngữ cảnh
WO truyền vào argument work_order_id khi phù hợp, không gán nhầm ID nguồn khác.

Bằng chứng kiểm kê dùng bảng File, chọn private và attached_to đúng phiếu, adapter
chuyển rows về list[str] theo API hiện tại. Không upload/tạo File tự động. Mốc
expected_modified lấy từ chứng từ đang xem; stock review/supply giữ native binding
trong details. Dirty close có xác nhận, tiếp tục nhập giữ dữ liệu. Bỏ thu gọn nhóm
đối chiếu vì Frappe v16 lỗi khi dựng mandatory section trong Dialog không có doc.

[Run form](../../evidence/runs/2026-12-11-c-command-forms-001/result.json) lưu22 bước
ảnh, lỗi render/retest và32 check offline. Giữ ca cũ; chỉ mở/điền thử/bỏ nội dung.
Không suy live submit, mobile hoặc đủ ma trận persona đã được kiểm.


## 16. Dữ liệu thực hành có tên dễ hiểu

Theo yêu cầu người dùng, lượt thực hành mới dùng tên tiếng Việt mô tả khách,
thiết bị, kho, vật tư và vai trò thay các nhãn kỹ thuật khó nhớ. Định nghĩa mẫu
ở [c-friendly-demo.json](../../../scripts/tests/fixtures/c-friendly-demo.json),
đây là định nghĩa fixture, loader mặc định không ghi và cần --apply trên site test.
Người dùng đã yêu cầu nạp Minh An để học C01; trạng thái nạp thực nằm ở run bên dưới.
Không ghi đè hoặc tái chạy trên ca đã bắt đầu.

Câu chuyện mẫu: Công ty May Minh An, cụm bơm P-01, gioăng G-25, kho trung tâm/xe01/
cách ly; Lan thủ kho, Hùng mua hàng, Mai quản lý, Thảo kế toán, Nam KTV. Đây là
mô phỏng nghiệp vụ, không phải cấu hình kỹ thuật thực. Mỗi thực thể có tên đọc
được và mã đối chiếu; không đổi ID hay gán nhãn giả cho các bản ghi lịch sử.
Hạn quyền/hợp đồng khi triển khai fixture phải tính theo thời điểm tạo thực,
không sao chép thời hạn đã hết của ca trước. Không coi định nghĩa mẫu là dữ liệu
đã được cài hay một ca PASS.


### 16.1 Minh An C01 — dữ liệu riêng và luồng đã thực hiện

[Run thực hành](../../evidence/runs/2026-12-11-minh-an-c01-teaching-001/result.json)
ghi các master tên dễ hiểu,6 tài khoản mới scoped Minh An,3 kho riêng C01 và1
opening Stock Entry với2 gioăng. Kế hoạch thực dùng1, mang thêm1 dự phòng; dự toán
cho1 đã duyệt bằng API để làm điều kiện tác nghiệp, không phải portal PASS.
WO Planned, không có hold/visit/use/return. Không chuẩn bị giao dịch C03/C04.

Đã mở màn bằng Lan, kiểm2/0/2 và điền form giữ2; chưa gửi. Hướng dẫn một bước/lượt:
reserve → Mai assign Nam → transfer2 → Nam start/consume1 → Lan return1. Lấy ID mới
từ kết quả thật, không replay nếu người học đã bấm. Reader
[read_minh_an_c01.py](../../../scripts/tests/read_minh_an_c01.py) chỉ đọc hiện trạng;
[loader](../../../scripts/tests/prepare_minh_an_c01.py) từ chối ghi đè fixture đã có.
Nguồn tên công việc trên UI lấy từ native get có kiểm quyền, render text/escape;
ID vẫn giữ để đối chiếu, không rename ca cũ.32 offline form checks vẫn đạt.


Người dùng đã giữ2 rồi yêu cầu Codex thao tác các bước còn lại. [Run custody](../../evidence/runs/2026-12-11-minh-an-c01-custody-001/result.json)
ghi assign/transfer/start/consume/return trên browser,38 ảnh toàn hành trình,
20 native checks. Kết thúc trung tâm1/xe0/hold0, dùng1, old case state unchanged.
WO/visit vẫn đang thực hiện; không replay ca này. Bản chuẩn bị7ảnh được giữ lịch
sử riêng. Findings về default lượng trả và giờ kết thúc lịch không đổi invariant
server; không ghi là đã sửa UI. Không coi luồng này thay toàn bộ nghiệm thu C01.


## 17. UX01 — chi tiết phiếu custody

Reservation, Material Use và Material Return dùng card chỉ đọc, số lượng theo
đúng nghĩa từng phiếu và tên WO/site/item lấy qua native get có quyền. Liên kết
get_list cùng WO/item hiển thị tối đa50 mỗi loại, báo khi cắt hoặc đọc lỗi;
không dùng danh sách rỗng kết luận toàn bộ nghiệp vụ. Không cộng quantity của
phiếu giữ chỗ thành tiêu hao. Trường gốc và timeline giữ để đối chiếu; nút
ẩn/hiện chỉ điều khiển phần trường gốc. Liên kết về kho mang WO bằng query và
reload theo C-D20. Không đọc User để lấy tên khi persona không có quyền.
[Run](../../evidence/runs/2026-12-11-c-custody-detail-ui-001/result.json) ghi
20 ảnh, kết quả desktop Lan và giới hạn native Stock Settings; không giao dịch mới.


### 17.1 Quyền cấu hình native tối thiểu cho thủ kho

C-D21 thêm Read Stock Settings cho AIS Warehouse Keeper vì form Stock Entry
native cần đọc hai thiết lập. Rule dedicated chỉ Read; migration tắt rõ quyền
Export mặc định và quyền phụ, giữ rules của role khác. Không gọi toàn sync
để áp một quyền. Native22checks đạt; browser retest còn BLOCKED theo
[run](../../evidence/runs/2026-12-11-stock-settings-keeper-read-001/result.json).


17.1 đã có [browser retest](../../evidence/runs/2026-12-11-stock-settings-browser-retest-001/result.json)
đọc hai nguồn00051/52 bằng Lan,10 ảnh; web dừng ban đầu đã bật lại, không thêm
quyền hoặc giao dịch. Không dùng kết quả này thay các nghiệm thu rộng hơn.


## 18. UX01 — chi tiết nhu cầu mua hàng

Dùng contract get_supply_status theo quyền hiện có làm projection, chọn đúng
demand.source.name, không đọc details.net_quantity như số nhận/đáp ứng. Tách
đã đặt, tốt ròng, lỗi ròng, phân bổ và chưa đáp ứng. Closed short giải thích
phần thiếu về hàng hóa khác yêu cầu mua tiếp. Không có projection/null lượng
thì hiện Chưa xác định, giữ trường gốc; không đổi thành0. Nguồn native chỉ
theo documents API trả về; không tự nâng quyền để mở. Tên WO/site/item dùng
get có kiểm quyền; không đổi tên ca cũ. Quay M06 mang WO theo C-D20, giữ URL
chứng từ và command nguyên bản. [Run](../../evidence/runs/2026-12-11-demand-detail-ui-001/result.json)
kiểm17 ảnh manager/ba trạng thái và điều hướng; mobile/persona/fallback chưa kiểm.


## 19. UX01 — chi tiết dự toán và khoản phí

Estimate dùng amount/currency/lines đã lưu, bảng qty/rate thay JSON, không tính
lại tiền/thuế; status lịch sử tách hạn và binding server. Charge tách qty/rate
với tổng cost nguồn, chính sách và nguồn Material Use/Time Log, nối estimate/
invoice. IC04 hiện có cung cấp invoice/paid/outstanding/payment sources; luôn
ghi rõ số tiền toàn invoice, không coi là phân bổ riêng cho charge. Thiếu
projection/currency không biến thành0/VND giả. get có quyền cho tên WO/site/item,
không đọc User để trang trí. Formatter readonly local cho trường amount/cost/
rate dùng currency nguồn; không đổi global default hoặc chứng từ. Giữ trường
gốc/timeline và M07 back cùngWO theo C-D20. [Run](../../evidence/runs/2026-12-11-finance-detail-ui-001/result.json)
kiểm20ảnh manager và preservation; các persona/mobile/nhánh chưa có fixture
giữ NOT RUN, không tạo giao dịch chỉ để có ảnh.


## 20. UX01 — các trang C còn lại và đường vào từ module

StockReview đọc phiếu native có quyền, hiển thị current_qty/qty/quantity_difference
lưu tại phiếu, không tính thành tồn hiện tại; quyết định/evidence giữ IDnguồn.
DemandSupply táchPrimary/Supplement/Replacement, actor/lýdo/source/đóng nguồn;
SupplyAllocation tách tồn sẵn/PR, không coi allocated_qty lịch sử là lượng hiện
còn dùng được. PlanLine dùng IC02v2 đúng plan_line.name cho used/remaining/holds.
Knowledge giữ status và cửa sổ hiệu lực riêng, reviewer/source/lesson vàtext
inert; historylọc exacttitle/model/company/customer/site, không claim full lineage.
Estimate history giữ các amount/currency/lines/expiry từngbản, markerWO hiện hành,
không cộng total giữa versions. Lists bounded50, lỗi đọc không giả danh sáchrỗng.

M05 thêm tabStockReview và sourceButton cho plan; M06 thêmSupply/Allocation;
M07 thêmEstimate. Dùngget_list theoWO vàquerypermissions, không endpoint/schema/
grantmới. Catalog nhãn tiếngViệt gửi giá trị gốc. [Run](../../evidence/runs/2026-12-11-remaining-c-detail-ui-001/result.json)
36ảnh desktopmanager vàpreservation. Những nhánh/mobile/persona chưa kiểm vẫn
giữ gaps, không suy4workspace+11detail là full nghiệp vụDone.


## 21. Mục tiêu hoàn thiện UI theo nghiên cứu

Mục tiêu đang active theo yêu cầu người dùng: hoàn thiện 4 workspace, 11 detail
và các form C01–C06/M05/M06/M07/M09 theo UX01–UX15 của audit, không chỉ thêm
trang hoặc làm đẹp. Giữ UI A/B, ca cũ, native ledger và approval/scope gates.
Không reset, replay, commit/push hay kiểm mạng chập chờn. Có thể tạo fixture mới
và quyền tối thiểu khi thực sự cần, nhưng không sửa fixture để biến lỗi thành PASS.

Quy định chưa commit/push ở đoạn trên là mốc lịch sử của nghiên cứu ban đầu:
người dùng sau đó đã yêu cầu đẩy nhánh mới, bản bàn giao ở
`codex/c-ui-research-closeout-2026-12-12` / `5861fc5`. Lát bổ sung C-D42 bên dưới
là diff mới theo yêu cầu khi thực hành; không tự coi nhánh đã có đủ thay đổi mới.

| Giai đoạn | Tiêu chí hoàn thành cần chứng minh | Phát hiện |
|---|---|---|
| G1 · Phòng sai thao tác | Action theo trạng thái, đúng lượng hợp lệ, source context/UOM, revision tự mang; trạng thái không xác định không mặc định thành0; browser kiểm form và native giữ ca cũ | UX05/06 |
| G2 · Đọc và tìm dễ hiểu | Tìm ca bằng tên/ngữ cảnh, tên nguồn thay mã khi có quyền, đơn vị/tiền/ngày thống nhất, phân biệt chưa có/không đọc được, nút có tên dễ hiểu | UX01/03/07/09/10 |
| G3 · Kho theo hành trình | Lọc item/kho/ca, điểm vào dùng/trả, lịch sử actor/thời điểm/nguồn và lượng; không cộng quantity lịch sử thành tồn | UX02/04 |
| G4 · Mua hàng | Cam kết còn mở/nhận tốt–lỗi ròng theo nguồn; ETA/đóng thiếu có actor/lý do; không đổi thuật toán native mua/nhận | UX08 |
| G5 · Tài chính | Đối chiếu duyệt–phí–hóa đơn đúng cấp dòng/cả hóa đơn, so sánh version, trạng thái duyệt tách hiệu lực, nút chính sát công việc | UX11/12 |
| G6 · Tri thức | Lọc phiên bản, tạo nháp đúng Knowledge và gắn ca nguồn, nhãn/hướng dẫn dễ hiểu, SOP giữ cấu trúc an toàn, lineage có căn cứ | UX13/14 |
| G7 · Kiểm khả năng sử dụng | Kiểm từng persona C theo nhiệm vụ, keyboard/focus/status, 320px/desktop và các form; ảnh và giải thích từng screen, ghi rõ nhánh thiếu fixture; không tự chứng nhận WCAG hay bịa user study | UX15 + toàn bộ |

Mỗi giai đoạn cập nhật evidence và acceptance thực tế; một lát PASS không đóng
cả mục tiêu. Bản audit là baseline, không sửa hồi tố ảnh/FAIL cũ. Cần phân biệt
lượng còn giữ với lượng chưa sử dụng có thể trả: phiếu Released/Expired có thể
vẫn còn hàng vật lý. Trả phải dựa truy vết quantity trừ chuyển/dùng/trả, không
khóa chỉ dựa remaining_qty=0. Đây là làm rõ UX05/06 sau đọc handler native.

### 21.1 Lát G1 custody

C-D22 dùng query advisory theo quyền để lấy quantity có thể trả từ truy vết
gốc–chuyển–dùng–trả. Không suy physical từ remaining/status. Form module lọc
source đúngWO, đọc lại context khi đổi nguồn, kho/UOM và hai lượng hiển thị,
revision read-only tự mang. Nút khóa cho lượng không hợp lệ, có guard payload
trước transport, server vẫn kiểm nguyên bản. Bump asset C và Frappe Ctrl+Shift+R
để bỏ Page cache; web --noreload cần restart khi thêm Python query.
[Run](../../evidence/runs/2026-12-12-c-ui-g1-state-guards-001/result.json)
60offline/9native/browser manager read-only. G1 broader state actions còn tiếp;
G2–G7 chưa đóng. Không đổi native writes hoặc dữ liệu ca cũ.

### 21.2 Lớp đọc, nối luồng và biên soạn tri thức

C-D23 dùng c_ui helper/asset hash cho15UI C, không global formatter hoặc
metadata UIA/B. M05 thêm namedWO picker, item/kho filters trong ca và tabs
dùng/trả; chronology dùng creation/owner/source, không cộng hold thành tiêu
hao. M06 bảng gọn và disclosure, detail hiện quyết định ETA/đóng thiếu gần
nhất; G4 vẫn cần cam kết/nhận theo từng nguồn và event history. M07 có tiền/
UOM/trạng thái invoice và back đúngca; G5 comparison chưa xong. M09 exactversion
serverfilter trước paging, directlocalizeddraft/facts table, acceptedWO source;
safe SOP giữ cấu trúc trong inerttemplate, không nhúng image/resource/script.
Không đọc User để trang trí actor; định danh source vẫn rõ.

[Run](../../evidence/runs/2026-12-12-c-ui-readability-001/result.json) ghi
ảnh/fix/retest,83form/18display/10native/11DOM/schema và bảo toàn ca/quyền.
M05 320px và một số thao tác Enter đã kiểm; toàn persona/screenreader/contrast/
mobile chưa đủ. G1 module context/hash, G4/G5, G6 lineage và G7 vẫn là việc
của mục tiêu active; không suy nhiều trang đọc được thành toàn nghiệp vụ Done.


### 21.3 Lát G4/G5 — nguồn mua và đối chiếu tài chính

C-D24 triển khai per-PO open/net-good/net-bad, lịch sử ETA/đóng thiếu/nhận/trả/
đóng nguồn/mua bù; source từng sự kiện không lấy PO chính làm fallback. M07 thêm
tab đối chiếu, Estimate có chọn bản so sánh dòng/giá/tổng/hạn và historical
approver; nhãn tiếng Việt. Quyền đọc phiên bản tách finance DTO để khách không
nhận giá vốn hoặc công nợ nội bộ. Native guard và ledger không đổi.
[Run](../../evidence/runs/2026-12-12-c-ui-reconciliation-001/result.json) ghi22ảnh,
manager/browser/read-only và fixture API độc lập2versions; ca cũ và role/grant
không đổi, chỉ fixture thêm6commands/14events. Kiểm mẫu320px và Enter đạt;
chưa chứng minh toàn persona/mobile/accessibility. G1 rộng hơn custody,
G6 lineage/author-reviewer và G7 vẫn tiếp tục; G4/G5 chưa đóng toàn bộ persona.
Không chạy mạng chập chờn, không commit/push/reset.


### 21.4 Lát G1 — form source ngoài custody

C-D25 thêm native-read source context cho các form mua/kiểm kê/decideEstimate/
invoice, revision/hash/timestamp tự lấy và read-only. Picker lọc WO, source khác
WO/terminal/read-error không bật gửi; input thay đổi khóa ngay, reset audit,
async token tránh response cũ. Không tự gửi hay thêm grant. Estimate có bảng
tóm tắt trước quyết định; tên/UOM còn là follow-up G2. [Run](../../evidence/runs/2026-12-12-c-ui-form-context-001/result.json)
10ảnh manager và99offlinechecks; ca cũ/fixture/roles/grants/nativecounts giữ
nguyên. G1 quantity các form khác/các source chưa kiểm và G6/G7 vẫn active;
không coi UI guard thay native authority/lock/permission.


### 21.5 Lát G6 — family theo nguồn và người soạn/duyệt

C-D26 thay exact-title bằng source_reference/model/company/customer/site theo
identity hiện hành. Bản đổi tên cùng nguồn hiển thị được, khác nguồn không
ghép; null scope xử lý rõ. Không có directed replacement trong schema, UI
không hứa quan hệ đó; source đổi không đoán nối. Detail/catalog có author/
reviewer, hướng dẫn nháp của chính tác giả và nhãn chưa có reviewer. Bảng C
detail có vùng cuộn focus/name/keyboard. [Run](../../evidence/runs/2026-12-12-c-ui-knowledge-family-001/result.json)
10ảnh manager/Mai,14pure/99form/18display/5native; mẫu320px đãsửa/retestfocus.
Fixture API2Knowledge độc lập,3commands/3events; old state/quyền giữ nguyên.
G6 đọc family có căn cứ và author-reviewer đã kiểm lát này; toàn G7 persona/
mobile/accessibility, G1 mọi form lượng và G2quote labels/UOM vẫn tiếp tục.


### 21.6 Lát G2/G5/G7 — khách đọc dự toán

C-D27 hoàn thiện tên/UOM form quyết định bằng DTO đã có, ràng revision/current/
hạn/lines trước bật gửi; nút về theo vai trò. Optional Item/PO permissions giữ
false nhưng không in popup mặc định Frappe, không thêm quyền. Lệnh C duy nhất
có default, nhãn nhiệm vụ khách Việt hóa. [Run](../../evidence/runs/2026-12-12-c-ui-quote-customer-001/result.json)
10ảnh Linh/112form/18display/14family/7unit/8native, hai lỗi giữFAIL rồi sửa.
Form320px/document/dialog không tràn và vùngbảng focus; không đo scrollLeft
sauArrowRight, không toànWCAG. Ca/fixture/quyền/nativecounts không đổi.
G2quote summary gap từ21.4 đã xử lý; G1 lượng/context còn lại, G7 từngpersona/
full responsive/accessibility vẫn tiếp tục, không đóng mục tiêu.


### 21.7 Lát G1/G7 — nhận mua đúng nguồn và kho

C-D28 thêm receive_supported/receiving_warehouses optional; form đọc projection
same revision, lọc PO đúng cấu trúc/open, mặc định số đếm0/0, khóa sum/kho sai.
C-D29 sửa blocker native Account tại PO Submit bằng bounded posting sau gates,
giữ actor SHD và không thêm Accounts User. [Run](../../evidence/runs/2026-12-12-c-ui-receive-guards-001/result.json)
15ảnh Lan,130form/12before+14after native/2schema; PR00009 mới nhận1tốt1lỗi,
allocated1/needed2, không nhận tiếp nguồn open0. Kế hoạch2/used0/hold1/short1.
Fixture tách ItemG30, thêm kho UI/grant Inventory hẹp2ngày; mọi old rows/grants/
roles/MinhAnC01 giữ nguyên, counters chỉ đúng new IDs. Native receipt currency
INR theo nguồn, supplier defaultcurrency trống; không suy kiểm profile muaVND.

Bước tiếp còn của mục tiêu: nội dung giá/currency/nguồn trước duyệt mua, các
form lượng khác (phân bổ/đếm/trả lỗi…), Cnav theo quyền và persona Hùng/Thảo/Nam,
full keyboard/responsive/error coverage. Giữ PR00009 đã xong, không nhận lặp
hoặc sửa currency chứng từ này; không đóng toànG1/G7 từ một receive fixture.


### 21.8 Lát G1/G7 — điều hướng theo vai trò

C-D30 dùng policy C chung khớp bốn Page roles, chỉ chào workspace có role;
primary/detail back giữ WO và cùng nhãn rõ nghĩa. Kế toán đọc phiếu dùng về
M07, thủ kho xem Demand về M06; Estimate giữ Customer portal. Không đổi A/B,
server authority hoặc grants. [Run](../../evidence/runs/2026-12-12-c-ui-role-navigation-001/result.json)
Lan/Thảo sáu ảnh đạt, 68navigation/130form/18display/14family offline đạt;
native state/counts/roles/grants và Minh An cũ giữ nguyên. Role khác chỉ offline.
Tiếp G1 form lượng và nội dung giá/currency trước duyệt mua, G7 Hùng/Nam và
keyboard/responsive/error coverage; mục tiêu vẫn In progress.


### 21.9 Lát G1/G2/G7 — nội dung trước duyệt mua

C-D31 bổ sung scoped purchaseDecision1.0; form mua chính/mua bù đọc đủ giá,
currency/thuế/tổng/kho/ngày/maker, so source/revision/hash và khóa khi incomplete
hoặc đổi nội dung. Không cần manager đọc native PO/Account. [Run](../../evidence/runs/2026-12-12-c-ui-purchase-review-001/result.json)
12ảnh Mai: mua mới2×400=800INR và mua bù2×450=900INR đều duyệt thành công;
320px/ArrowRight và bắt buộc lý do đạt mẫu. Nhãn Open sai đã sửa, giữ FAIL.
151form/38native/4schema/13preservation đạt; setup riêng16commands33events,
browser2commands4events, không receipt/SLE/payment/grant, ca cũ/G25 giữ nguyên.
Tiếp form lượng phân bổ/đếm/trả lỗi và G7 Hùng/Nam/Thảo theo nhiệm vụ, lỗi/
keyboard/responsive rộng hơn; kiểm các link native chỉ khi có quyền mở. Không
coi INR fixture là acceptance muaVND/thuế hoặc đóng toànG1/G7.


### 21.10 Lát G1/G2/G7 — phân bổ và trả lỗi

C-D32 thêm quantity source picker/limits/whole UOM/revision và giải thích căn
cứ; state unknown/deny không cho gửi. [Run](../../evidence/runs/2026-12-12-c-ui-quantity-sources-001/result.json)
18ảnh Lan: phân bổmax1 khi thiếu3, chặn2/0,5 rồi gán1; nguồn hết eligible.
Returnmax3 chặn4, trả1 từPR00010→PR00011; max mới2, good2/allocated3 giữ.
Layout nguồn đã rộng/formatViệt, retest read-only; một ảnh mởform chưa chuyển
giữ FAIL. 186form/31native/4schema/13preservation đạt. FixtureG32 mới thêm
10commands20events và browser2commands3events; stock3/0/2, không thêm quyền,
ca cũ/G25 giữ. Tiếp kiểm kê và các form lượng còn lại, G7 theo nhiệm vụ Hùng/
Thảo/Nam, link native theo quyền và audit completion G1–G7; chưa đóng toàn UI.


### 21.11 Lát G1/G2/G3/G7 — gửi, đếm lại và duyệt kiểm kê

C-D33 sửa argument duyệt thành reconciliation theo handler thật; source context
đủ bảng/UOM/held/maker/evidence/binding, recount IDreadonly và blank≠0. Duyệt
chéo và history projection giữ ai gửi/đếm lại/duyệt sau khi details được thay.
[Run](../../evidence/runs/2026-12-12-c-ui-stock-count-001/result.json):23ảnh,
Lan gửi4, Mai đếm lại3/bị khóa tựduyệt, managerkhác duyệt; stock3/held2 và
nativeSubmitted/ReviewResolved. 222offline/21native/3schema/13preservation đạt;
setup6commands10events + browser3commands3events, không grant/role mới.
Giữ baFAIL và retest; historyread-only sau xong, không replay. Pending final
childFile readonly browser retest và create_stock_count UI chưa chạy. Tiếp
hai mục này, các form lượng còn thiếu và G7 nhiệm vụ từngpersona; chưa đóng
toànG1–G7. Web38947:8000/socket31286:9000 hiện chạy, không scheduler/worker.


### 21.12 Lát G1/G2/G7 — tạo phiếu kiểm kê trên UI

C-D34 thêm previewStockCount1.0 chỉ đọc, blank≠0/wholeUOM/duplicate/frozen
validation; form bắt đối chiếu trước tạo và invalidates khi sửa. [Run](../../evidence/runs/2026-12-12-c-ui-count-create-001/result.json)
17ảnh:Lan tạo00004đếm4, gửiReviewth4p3aimom, manager2duyệt. NativeSubmitted/
Resolved, stock5→4/held2; Filechilddisabled đã bấm kiểm trênPending bảncuối,
đóng hai gapG33 mà không replay. 237offline/17before+22after native/8schema/
13preservation; tổng8newcommands12events gồmsetup, khôngrole/grantmới.
Các ca cũ gồmG33 giữ nguyên. Web83295:8000/socket31286:9000 hiện chạy.
Tiếp form lượng còn lại và nhiệm vụ Hùng/Nam/Thảo, keyboard/responsive/error
coverage G7; toàn mục tiêu G1–G7 vẫn active, không coi một countflow làDone.


### 21.13 Lát G1/G2/G7 — giữ chỗ và ghi nhu cầu

C-D35 đưa sourcecontext/whole/positive/max vào hai form, phân biệt tổng nhu
cầu với mua bù; hạn giữ trống có hướng dẫn và thông báo lỗi cụ thể. [Run](../../evidence/runs/2026-12-12-c-ui-material-input-001/result.json)
18ảnh Lan/Hùng:stock5/held2→reserve1→held3; Demand5Open, chưaMR/PO/PR;
duplicate nguồn bịkhóa. Mẫu320px khôngtràn, TabLinkđãđọc lại; giữ2FAIL vàretest.
277offline/12before+10after native/4schema/13preservation đạt. Setup5commands/
10events+browser2commands2events, khôngrole/grantmới, ca cũ/G33/G34 giữ.
Tiếp G7 nhiệm vụNam/Thảo và các form C còn thiếu chứng cứ (chuẩnbịmua/dựtoán/
đốisoát), kiểm trạngthái/lượng/currency trước ghi; không mởA/B. Goalactive.
Web79113:8000/socket31286:9000 đang chạy, khôngscheduler/worker.


### 21.14 Lát G1/G2/G3/G7 — Nam dùng và Lan trả dự phòng

C-D36/C-D37 thêm lượngtrống/whole/visitselect/consumableplan và linknative theo
quyền ởdetail+bảng. [Run](../../evidence/runs/2026-12-12-c-ui-technician-custody-001/result.json)
28ảnh: Nam dùng1→Lantrả1, trungtâm1/xe0/held0. Query/native chứngUse1/Return1,
NamnoStockEntryread/Lanread vàAccountdenycảhai. TiêuđềreservationđãViệthóa.
Giữ4FAIL/retest;298offline/68nav/9before+7interim+22after native/8schema/
13preservation. Tổng13commands24events gồmsetup11/20,4StockEntry/6SLE/4GL;
khôngMR/PO/PR/invoice/payment/role/grantmới, ca cũ/G25/G33/G34giữ.
PARTIAL: consume1chạytrước patchconsumableplan; finalmenuclosure đãbrowserkiểm,
finalpositive limitcầnfixturemới (held2/plan1), khôngreplayG36. Tiếp kết hợp
fixturemới vớiThảolậpdựtoán/đốisoát, kiểm đúngnguồn/UOM/currency/giá trướcghi.
UseG36đãsẵnsàng chođốisoát1×150000VND, giávốn100000, chưaCharge/invoice.
ToànG1–G7active. Web76003:8000/socket31286:9000, khôngscheduler/worker.


### 21.15 Lát G1/G2/G5/G7 — Thảo lập dự toán và Nam dùng đúng kế hoạch

C-D38 bổ sung preview dự toán chỉ đọc và guard phiên bản tùy chọn dưới WOlock.
[Run](../../evidence/runs/2026-12-12-c-ui-estimate-compose-001/result.json):18ảnh,
Thảo lập1×150000VND, Linh duyệt bản mới, Nam dùng1 từ giữ2/plan1. Nhập2bị
khóa trên bản cuối; gap FINAL-PLAN-LIMIT-POSITIVE củaG36 đã có bằng chứng mới,
không sửa run cũ hoặc replay. Mẫu320px focus/ArrowRight cuộn40px đạt.
322offline/23native trước/19native sau/14schema/13preservation; tổng12commands/
22events gồm setup9/17,3StockEntry/4SLE/4GL. Giữ1dự phòng tại kho xe, planremaining0.
KhôngCharge/invoice/payment/role/grant mới; ca cũ giữ nguyên. G37 sẵn sàng để
Thảo đối soát MaterialUse pcoo6b2iug, giá bán150000VND/cost100000; chưa đối soát.
Tiếp form reconcile_charge và chuẩn bị mua, rồi audit từng yêu cầuG1–G7.
Mục tiêu vẫn active; web3131:8000/socket31286:9000, khôngscheduler/worker.


### 21.16 Lát G1/G2/G5/G7 — Thảo đối soát vật tư và giờ công

C-D39 thêm chargeSources/chargePreview 1.0 chỉ đọc và form gắn nguồn/nội dung.
[Run](../../evidence/runs/2026-12-12-c-ui-charge-reconcile-001/result.json): 19 ảnh,
Thảo ghi một phí vật tư G37 và một phí công G38. Vật tư: giá vốn 100000,
khoản thu 150000 VND. Công: giờ thực tế 0,1 khác giờ tính khách 0,05; giá vốn
10000, khoản thu 15000 VND. Thiếu căn cứ/bảo hành ngoài phạm vi bị khóa;
nguồn đã ghi không chào lại. Hai lỗi UI đã sửa, ảnh FAIL và retest được giữ.
362 offline/25 before+20 after native/14 schema/13 bảo toàn đạt. Tổng cả setup
11 commands/19 events; browser 2/3, không thêm stock/GL/invoice/payment/role/grant.
G37 giữ một dự phòng; ca cũ không replay. G38 setup API sau thời gian thực,
không tính là acceptance UI A/B. Mẫu 320 px/keyboard đạt, chưa full WCAG.
Tiếp form chuẩn bị mua của Hùng và audit coverage từng G1–G7; mục tiêu active.
Web session24346 đang chạy, không reset/migrate hoặc tự commit/push.


### 21.17 Lát G1/G2/G4/G7 — Hùng chuẩn bị mua mới và mua bù

C-D40 bổ sung purchasePreparationPreview 1.0 chỉ đọc và form xem lại phần mua.
[Run](../../evidence/runs/2026-12-12-c-ui-purchase-prepare-001/result.json): 17 ảnh,
Hùng tạo PO00016 draft 2 × 400 INR; PO00017 draft 4 × 450 INR vì cần5/đã có1/
open0. Form trống khác 0/ngày hôm nay, source/revision tự mang, sửa giá khóa,
thiếu lý do và draft trùng khóa. Native default PO INR khác company VND đã
đọc đúng; preview là ước tính chưa thuế/làm tròn, actual draft được xem lại.
389 offline/34 before+25 after native/21 schema/13 bảo toàn. Browser 2 commands/
4 events; tổng setup 17/35, 3 MR/3 PO/1 setup Stock Entry/1 SLE/2 GL. Không
receipt/invoice/payment/role/grant mới; ca cũ và phí G37/G38 giữ. Giữ FAIL16
quan sát chưa có kết quả/retest17. Mẫu320 px/keyboard đạt, chưa full WCAG.
Tiếp audit coverage G1–G7 theo từng màn/vai trò, không mở UI A/B. Goal active;
web66818/socket31286, không scheduler/worker hoặc tự commit/push.


### 21.18 Lát G1/G2/G6/G7 — soạn, công bố và đọc tri thức

C-D41 sửa scope picker không cần Company native, editor/chooser accessibility,
dán tiêu đề bảng và cảnh báo rich-text chưa lưu. [Run](../../evidence/runs/2026-12-12-c-ui-knowledge-personas-001/result.json)
19 ảnh: Mai soạn qk7cb2j6it, reviewer khác công bố, Nam lọc G41.1/mở bằng Enter/
đọc danh sách+bảng/320 px và bị chặn Draft URL cũ. Không role/grant mới.
PARTIAL: form ban đầu nhập facts nhưng site thiếu trường. Đã vá hẹp metadata
Knowledge theo source, 18 row cũ giữ giá trị, chỉ thêm facts NULL; guard mới
và native register/read/rollback facts đạt. Không sửa Published G41.1; chưa
thêm lượt lưu facts browser sau vá vì người dùng yêu cầu chuẩn bị kết thúc.
400 form/68 nav/18 display/14 family/29 trước+20 sau native/7 schema/13 bảo toàn.
Hai command/two events, không chứng từ kho/mua/finance mới. Web8177/socket31286.

### 21.19 Điểm chốt theo yêu cầu người dùng

Dừng mở luồng mới, chuẩn bị bàn giao kết quả UI hiện có và các giới hạn thật.
Ba run cuối có55ảnh: đối soát19, chuẩn bị mua17, tri thức19; không sửa evidence
cũ. G1–G6 đã có các lát triển khai và ca browser theo nhiệm vụ; G7 là kiểm mẫu,
chưa full matrix keyboard/screen reader/contrast/zoom hoặc toàn trạng thái.
Một việc kiểm cụ thể còn mở: lưu facts từ một bản nháp độc lập trên browser
sau vá schema rồi native đọc lại; không ghi lại Published G41.1 hoặc ca cũ.
Đây là chuẩn bị kết thúc, chưa gán toàn C01–C06/G1–G7 Done. Giữ diff, chưa
commit/push; không full migrate/reset site hoặc kiểm mạng chập chờn.

### 21.20 Rà lại theo thực hành TH02 — tìm việc và nguồn giá

Người dùng phát hiện phải tự tìm WO và nhập giá, yêu cầu rà phần C còn lại và
thực hiện không chờ duyệt. C-D42 thêm worklist bốn workspace, gợi ý theo nguồn
trong quyền và mở ca theo tên; route_options/on_page_show giữ ca qua M05–M06–M07.
Lập dự toán gợi ý ô giá trống từ nguồn bán có quyền; Thảo không đọc native Price
List nên dùng dự toán đã duyệt/current/còn hạn cùng khách/địa điểm/item/quantity
làm tham khảo có nguồn. Không thay quyền hoặc coi nguồn tham khảo là duyệt mới.
Lượng thực, kho nhận, số đếm, ETA, giá mua và căn cứ phí không được đoán để tự điền.
[Rà soát từng nhóm UI và luồng ảnh](../../evidence/runs/2026-12-12-c-ui-worklists-pricing-001/screens.html)
phân biệt rà source với browser Mai/Thảo và native Lan/Hùng/Nam. Không gửi
command; TH02 Request6fcofhp7fr/WOdfbc289l4d vẫn Planned rev1, chưa estimate.
Giữ lỗi/chụp lại chỉ đọc, không replay ca cũ. Không đóng gap facts hoặc full G7
từ lát này; không tự tiếp tục mục tiêu rộng đã được người dùng tạm dừng.

### 21.21 Tích hợp xung đột operations.js của PR #5

Theo yêu cầu người dùng, merge develop`a1df998` vào nhánh PR rồi kiểm lại, chưa
merge PR vào develop. Bốn điểm ghép: commandDialog giữ readableDialog và profile
C; nhãn activation PM và action C cùng tồn tại; openMaster giữ bảng PM và form
Knowledge riêng; hợp nhất export hai phía. Không thiết kế lại nghiệp vụ A/B.
414form cùng test10inputassist/7operations UI và các kiểm C đạt; browser giữ ảnh
danh sách/dự toán/tri thức và layout PM. Lưu PM bằng Mai chưa kiểm do Company read.
Không chạy hai script agent UI thiếu dependency, không gọi full acceptance.
Đối chiếu snapshot giữ chứng từ/quyền nhưng phát hiện dự toán TH02 được gửi đồng
thời từ tài khoản Thảo: i0a6evhn1h, Awaiting approval, WOrev2. Giữ phát sinh;
không replay/sửa snapshot để gán unchanged. [Run](../../evidence/runs/2026-12-12-c-ui-merge-develop-001/result.json).


### 21.22 Chọn kho lập kế hoạch — C-D43

Đã sửa ô kho declare_materials theo quyền Inventory được cấp sẵn, không thêm
quyền native. Browser Mai mở/điền/đọc lại/đóng nháp kiểm đạt; không gửi giao dịch.
54 bảng và TH02 không đổi. [Run](../../evidence/runs/2026-12-12-c-ui-warehouse-picker-001/result.json).
PR5 đã merge; bản sửa phát hiện sau merge giữ local theo yêu cầu kiểm tiếp trước.
