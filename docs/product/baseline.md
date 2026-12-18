# Baseline sản phẩm Smart HelpDesk

Status: Active | Scope: whole product | Updated: 2026-12-13

## Sản phẩm và nguồn yêu cầu

Dịch vụ bảo trì công nghiệp B2B trên Frappe/ERPNext: tiếp nhận/SLA → điều phối/
tác nghiệp/PM → vật tư/mua → duyệt phí/hóa đơn/thanh toán → KPI và tri thức.
Custom app `apps/smart_helpdesk` mở rộng ở viền; không fork/sửa lõi ERPNext.
Thiết kế doanh nghiệp AIS là bối cảnh giả định; không biến các giả thuyết hoặc
dữ liệu mẫu thành sự kiện vận hành thật.

Nguồn yêu cầu/kiến trúc là [design v3](../design/readme.md),
[domain/workflow](../design/05_domain_workflow_contracts.md) và từng module.
Phạm vi lần bàn giao theo [phân công ba người](../implementation/phan_cong_3_nguoi_hoan_thien_du_an.md).
Quyết định thực hiện C trong [sổ C](../decisions/c01-c06.md) cụ thể hóa phần mở;
giữ compatibility với [contract liên nhóm](../implementation/contract_tich_hop_nhom_3_nguoi.md).

## Phạm vi hoàn thiện

Ngày12/12/2026, người dùng yêu cầu giữ nguyên giao diện nhưng nhập URL được
vào Desk. [RW-D06](../decisions/role-workspaces.md) bỏ ép chuyển hướng Desk/App;
login và ba khu vực mặc định giữ nguyên, quyền Desk theo Frappe native.

Ngày12/12/2026, người dùng yêu cầu kiểm lại giao diện bằng Chrome DevTools và
toàn bộ quyền theo vai trò, đặc biệt kho của kỹ thuật viên. Phạm vi gồm quyền
module/source/command/native, scope/assignment, chuẩn hóa quyền demo tối thiểu
và sửa lỗi M02/M03/tham chiếu vật tư theo [RW-D04–05](../decisions/role-workspaces.md).
Yêu cầu sửa toàn bộ quyền tiếp đó chốt KTV thuần chỉ dùng Tech, không Ops/M05;
vật tư/checklist nằm trong ca được giao. Đồng bộ Page/module, doc/list assignment,
command ownership và ngăn role ERP còn sót khi đổi nhiệm vụ theo RW-D05.
Kết quả thực, delta cấu hình và giới hạn được ghi ở tracker/evidence; không
thay toàn bộ UAT vòng đời của mười module bằng một ma trận quyền.

Ngày12/12/2026, người dùng mở rộng phạm vi thành ứng dụng có ba khu vực sau
đăng nhập: khách `/customer`, kỹ thuật/quản lý `/tech`, vận hành `/ops` theo
quyền M01–M10, thao tác không cần Desk. Điều này thay chính sách landing Desk
của CP-D01/04. Nguồn chuẩn ở [RW-D01–03](../decisions/role-workspaces.md),
[plan/contract](../delivery/role-workspaces/plan.md) và
[acceptance](../delivery/role-workspaces/acceptance.md); không thay native
stock/accounting, auth hoặc data-scope engine. Trạng thái thực ở tracker.

Ngày 12/12/2026, người dùng yêu cầu pull commit mới để kiểm tra Portal trên
site full `8002`. Đã cập nhật `develop@747a25a` (PR #6), ghép Home Desk local
với điều hướng CP-D04 và kiểm UI thực tế. Phạm vi lần cập nhật là Portal
đọc/điều hướng và hồi quy Home; kết quả và giới hạn ở tracker.

Ngày 12/12/2026, người dùng yêu cầu đồng bộ Home và giao diện module còn mặc
định. Phạm vi gồm Home Desk riêng, trang M01/M10, điều hướng M01–M10 và lớp
trình bày chung theo `DESIGN.md`. Theo
[OI-D08](../decisions/operations-input-assist.md) và
[thiết kế Desk](../design/operations-ui-ux.md); trạng thái kiểm ở tracker.

Ngày 12/12/2026, người dùng yêu cầu dựng site mới từ `develop` mới nhất và
nạp bộ dữ liệu đầy đủ để tự kiểm M01–M10, Portal và tám workflow AI. Chọn
profile vận hành `full`, bổ sung ca kho/mua/kiểm kê và nguồn tri thức tổng hợp
trên site `shd-test.full-dev.localhost`. Hướng dẫn ở
[demo local](../implementation/demo_local.md), quyết định môi trường ở
[OI-D07](../decisions/operations-input-assist.md). Khả năng sẵn sàng của dữ liệu
và các lượt kiểm thực tế được ghi trong tracker.

Ngày 12/12/2026, người dùng giao tiếp tục tinh gọn chi tiết M03/M04 theo
[OI-D06](../decisions/operations-input-assist.md): lịch sử máy/số đếm trước,
rồi chi tiết M03 và PM/bất thường. Giữ dữ liệu demo vừa nạp, đủ khả năng và
kiểm trên Edge hiện có; không áp lại quyền thay dữ liệu của đợt seed vào
lượt UI này. Bố cục ở [thiết kế](../design/operations-ui-ux.md), trạng thái
và giới hạn kiểm thực ở tracker.

Ngày 12/12/2026, người dùng chọn bộ seed đầy đặn cho M02/M03/M04/M08 và tài
chính: 10 khách, 20 địa điểm, 60 máy, 16 KTV, 400 yêu cầu, 240 kỳ PM trong
sáu tháng. Cho phép thay dữ liệu nghiệp vụ/demo trên `shd.localhost` sau backup,
giữ tài khoản/mật khẩu và cấu hình hệ thống/AI; cho phép riêng hồ sơ tiền VND
cần thiết. Theo [OI-D05](../decisions/operations-input-assist.md) và
[runbook demo](../implementation/demo_local.md). Không thay dữ liệu bằng cách
giả event, sửa tỷ lệ KPI hoặc bỏ guard native.

Ngày 11/12/2026, người dùng giao giảm nhập liệu M04/M08 rồi M02/M03, giữ dữ liệu
hiện có và kiểm trên Edge. Phạm vi, quyền gợi ý và cutover tự động hóa theo
[OI-D01/02](../decisions/operations-input-assist.md),
[kế hoạch](../delivery/operations-input-assist/plan.md) và
[nghiệm thu](../delivery/operations-input-assist/acceptance.md).

Ngày 11–12/12/2026, người dùng giao triển khai UI/UX M02/M03/M04/M08 theo
bản phân tích, rồi yêu cầu bỏ bố cục chia đôi và sửa nút M02 không mở được.
Phạm vi gồm nhãn nghiệp vụ dùng chung, danh sách → màn chi tiết toàn chiều
rộng, form theo trạng thái và tổng quan KPI gọn; giữ mọi capability, native
secondary lists, command, ID, quyền và dữ liệu gốc. Theo
[OI-D03/04](../decisions/operations-input-assist.md) và
[thiết kế UI/UX](../design/operations-ui-ux.md). Không đồng nghĩa toàn bộ UAT,
mobile ghi hoặc screen reader đã được nghiệm thu.

Ngày 11/12/2026, người dùng giao hoàn thiện portal khách trên app ERP: lối đăng
nhập rõ ràng, dashboard, yêu cầu, hợp đồng, thiết bị, hóa đơn/công nợ; giữ Desk
cho nhân viên. Tham khảo UI nhánh `saas`, không đưa kiến trúc SaaS vào baseline.
Xem [plan portal](../delivery/customer-portal/plan.md),
[quyết định](../decisions/customer-portal.md) và
[nghiệm thu](../delivery/customer-portal/acceptance.md).

| Phần | Ownership theo phân công | Tài liệu thực hiện |
|---|---|---|
| M01/M10, portal/AI runtime, môi trường/tích hợp | Nhóm A — Bảo | Phân công/contract hiện có; chưa có task pack A mới được xác minh trong phiên này. |
| M02/M03/M04/M08, lịch/KTV/PM/KPI | Nhóm B — Trung | Phân công/contract hiện có; C cung cấp IC-02/03/04 và ca phối hợp. |
| M05/M06/M07/M09 | Nhóm C — người dùng xác nhận đã nhận | [C plan](../delivery/c01-c06/plan.md), [decisions](../decisions/c01-c06.md), [acceptance](../delivery/c01-c06/acceptance.md). |

C01–C06 gồm kho/custody/return, expiry/quarantine/kiểm kê, demand/ETA/reject/mua
bù, finance/invoice/payment, UI acceptance và catalog/lesson/corpus. Serial/core
return, gom nhiều demand một PO, credit-note/đa ngoại tệ/chia charge, OCR/hybrid
retrieval thuộc backlog X trừ khi có quyết định scope mới. Mua bù nhiều chứng từ
cho **một** demand vẫn thuộc C03, không được bỏ với lý do X05 chưa chọn.

Theo [RW-D08](../decisions/role-workspaces.md), agent chọn công cụ đọc trong
phạm vi nghiệp vụ. ERP kiểm quyền, tham số và phê duyệt lưu nháp. Chat chỉ
tra cứu. Xem [tracker](../delivery/README.md) để phân biệt code và các lớp
đã kiểm. Kiến trúc production/HA trong thiết kế không chứng minh môi
trường production đã được dựng/restore/load-test.

## Những ràng buộc giữ xuyên sản phẩm

Native Bin/SLE/GL và chứng từ ERPNext giữ facts tồn/kế toán; SHD giữ workflow,
scope, quyền, approval bindings, reservation và audit. Write có transaction/
idempotency và tái kiểm server; không thay bằng trạng thái UI hay dữ liệu đọc cũ.
Invoice dịch vụ không xuất kho lần hai. Nguồn tri thức đúng quyền/hiệu lực và có
review; dữ liệu nguồn không điều khiển tool agent. Chi tiết invariants chỉ duy
trì trong domain/contract và plan có liên quan, không sao chép toàn bộ vào đây.

## Profile môi trường đã chọn, chưa phải xác nhận đã cài

- Bench riêng WSL2 Ubuntu 24.04 LTS; Frappe v16.33.1, ERPNext v16.34.2,
  Python 3.14.x, Node 24.x theo C-D13, đáp ứng README/code ghim.
- Site dev để giữ thao tác; site `shd-test.*` với dữ liệu tổng hợp cho runner
  dựng lại. Ghi DB/Redis/runtime thực khi S00 chạy, không bịa phiên bản từ tên image.
- Demo VND không tính thuế, Banker's Rounding native hiện đại theo C-D06, có
  nhãn mô phỏng. Không suy đây là chính
  sách thuế thật; profile live phải có dữ liệu cấu hình thực tế phù hợp.
- Context trước ghi live ERPNext v16.34.1/Frappe v16.33.0; đây là tham chiếu cũ,
  chưa kiểm lại live trong lượt thiết lập tài liệu. Endpoint trong tài liệu cũ/
  skill không tự là endpoint hiện hành; runbook/runtime được kiểm là nguồn vận hành.

## Phân biệt thiết kế và hiện trạng

[Tracker](../delivery/README.md) là nơi duy nhất duy trì trạng thái công việc,
phần đã kiểm và bước tiếp. [Evidence](../evidence/README.md) định nghĩa bằng chứng.
Code hiện tại có thể thiếu rule đã Selected; đó là gap phải triển khai, không
phải lý do âm thầm đổi nghiệp vụ để phù hợp code cũ.

Chưa áp phạm vi C để tuyên bố toàn bộ A/B đã được chốt hoặc Done. Agent mới có
thể tiếp tục phần được giao, cập nhật baseline này khi người dùng mở rộng scope;
không tự phát hành/merge/live hoặc nói các thành viên khác đã review.
