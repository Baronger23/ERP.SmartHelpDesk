# Kế hoạch và contract không gian ứng dụng

Status: Active | Scope: Login, Customer, Tech, Ops | Updated: 2026-12-18

Theo [RW-D01–03](../../decisions/role-workspaces.md). Trạng thái và bằng chứng
ở [tracker](../README.md), tiêu chí ở [acceptance](acceptance.md).

1. Kiểm Git/runtime, giữ mọi diff và dữ liệu hiện có. Nhánh `codex/role-workspaces`;
   triển khai custom app, không sửa ERPNext/Frappe core hoặc dựng lại site.
2. Một login native và resolver server. Customer canonical; Tech hợp nhất ba
   màn hình; Ops dùng Page permissions hiện có và nguồn module chuẩn.
3. Shell riêng và controller dùng chung; nguồn/list/detail, Link, DateTime,
   bảng, command dialogs, role UI và native finance ngay trong ứng dụng.
4. Native rollback kiểm role/mixed/unassigned, scope/source, idempotency/GL;
   browser site synthetic hiện có, login/menu, cả mười module, phủ định, mobile,
   form trước/sau ghi mới, nguồn chứng từ. Không replay ca học cũ để bổ sung ảnh.
5. Ghi evidence từng bước và giới hạn; kiểm docs/design/syntax và JS phù hợp.

## Agent tra cứu trong form và chat

Theo [RW-D08](../../decisions/role-workspaces.md), triển khai trên nhánh
`codex/agent-planning`. Bắt đầu từ ngữ cảnh đã kiểm quyền, thêm từng nhóm
bước đọc theo [contract](../../design/ai_architecture/06_reasoning_planning_execution.md).
`get_run` trả `planning[]` gồm `after_step` và `reads` khi còn quyền nguồn.
Màn trợ lý hiển thị lựa chọn và tổng lượt model. Trước khi nghiệm thu RW19,
kiểm offline, kiểm giao dịch và thu hồi quyền trên site cô lập, sau đó
đối chiếu trace với kết quả Bedrock và nguồn thật trong trình duyệt.

## Contract route và quyền

| Route | Quyền vào | Nội dung |
|---|---|---|
| `/login` | Guest; đã đăng nhập chuyển qua resolver | Native auth với phần giới thiệu ba khu vực. |
| `/app-entry` | Mọi user | Resolver; unassigned có hướng dẫn liên hệ quản lý/đăng xuất. |
| `/customer` | AIS Customer Portal và không có AIS staff | Dashboard/yêu cầu/hợp đồng/thiết bị/hóa đơn hiện có. |
| `/tech?view=work\|assistant\|knowledge` | Field Technician, Service Manager, Administrator | Work theo assignment hoặc M03 cho quản lý; AI/tri thức theo quyền API hiện có. |
| `/ops` | AIS vận hành, Manager, System Manager hoặc Administrator | KTV thuần không được vào; tổng quan và sidebar theo Page permissions. |
| `/ops?module=M01…M10` | Quyền Ops + module tương ứng | Controller nghiệp vụ dùng chung; sai module trả 403. |
| `/ops?doctype=…&name=…` | Quyền Ops + module ánh xạ + native doc read | List/detail nguồn; field-level permissions vẫn áp. |
| `/desk`, `/desk/*`, legacy `/app/*` | Native Frappe Desk permission | Nhập URL trực tiếp không bị ứng dụng ép chuyển về Tech/Ops; không thêm UI hoặc quyền. |

Theo RW-D07, M09 Ops/Desk có nút **Upload PDF và nguồn AI** cho Reviewer,
Service Manager/Admin, mở `/ops?view=knowledge`. Reviewer ở Ops dùng cùng
form nguồn mà không cần quyền Tech. Sidebar giữ M09 đang chọn; capability
upload/công bố vẫn do các API nguồn kiểm theo role/scope/người tạo.

Module capability lấy `workspace_api.modules()` → Page permission runtime.
Không tạo một ma trận role thứ hai lệch Page JSON. Role chỉ chọn khu vực/module;
grant quyết định tập record, command vẫn kiểm state/revision/authority/binding.
Giữ chữ ký/payload API Portal và workflow hiện hữu.

## API mới — authenticated POST

| Method trong `smart_helpdesk.workspace_api` | Input/Output và giới hạn |
|---|---|
| `bootstrap()` | Minimal user/roles/access/modules/sysdefaults/time_zone cho controls; không Desk boot. |
| `records(doctype,offset=0,query='')` | Allowlist module + native read; 20 records, `has_more`, offset0…100000, query≤200. |
| `record(doctype,name)` | Native doc read/field-level, mô tả field/table và `can_submit`; không arbitrary User/File access. |
| `users(query='',offset=0)` | Native role admin + User list quyền thật; 20 records; name/full_name/enabled/user_type/AIS roles/managed_native_roles/landing; không secret. |

## Command mới trong `smart_helpdesk.api.execute`

| Command | Payload | Guard/kết quả |
|---|---|---|
| `submit_service_invoice` | invoice, expected_modified | AIS Billing Accountant/Manager + native invoice submit + Service/Finance operate; source WO, native binding/state; SourceRef/docstatus. |
| `receive_service_payment` | invoice, expected_modified, amount, paid_to, reference_no, reference_date | Native Payment create/submit + invoice read + scope operate; một allocation, amount dương≤outstanding, same-currency Cash/Bank; Payment SourceRef/invoice/amount. |
| `set_workspace_roles` | user, roles:list, remove_conflicting_native_roles:bool=false | Native System Manager/Administrator + User write; tám AIS roles; chặn ERP role không phù hợp hoặc thu hồi rõ ràng theo RW-D05; cấm self/system; user/roles/landing/removed_native_roles. |

Execute vẫn POST, transaction và key8…160 ký tự. `access_checks` cho receipt mới
có thể thêm `native_permission` thay `action`; replay kiểm native doc permission.
Receipt cũ tiếp tục đường SHD `require`. Không migration dữ liệu/schema, không
đổi schema. Với site cài mới/cập nhật, chạy `bench build --app smart_helpdesk`
và clear-cache, restart web app theo runbook; không seed để có giao diện.

Compatibility: Page cũ nạp public controller chung, legacy URL chuyển hướng;
thao tác server giữ các contract C, kế toán/kho không được nới guard. Quyền
phát hành/thu tiền không được suy từ nút hiển thị. UI role admin không thay thế
grant/Contact Authority của khách.

## Hồi quy quyền và giao diện — RW-D04

Theo yêu cầu kiểm lại ngày12/12, dùng Chrome DevTools trên site `8002` và tài
khoản tổng hợp hiện có. Lưu hiện trạng lỗi trước sửa. Kiểm mọi AIS role, Guest,
native generic writes/exports, command role gates, Page/source, assignment,
cross-company, grant revoked/expired/read-only và quyền quản trị native.
Giao dịch tiêu hao/mua/nhận/thu tiền dùng ý định mới trong MariaDB transaction
rollback; không replay ca demo đã hoàn tất để lấy ảnh.

Chuẩn hóa demo qua `demo_permissions.restrict_technicians()` và
`restrict_finance_roles()` trong phiên Administrator có transaction. Đối chiếu
auth và fingerprint, chỉ chấp nhận delta grant/command/event của việc thu hẹp
quyền; không gọi seed hoặc test runner dựng lại site. Sửa seed cho lần nạp mới.

`smart_helpdesk.supply_queries.get_material_item_info(work_order_id,items)` là
POST authenticated, trả `{items:[{name,item_name,stock_uom}]}`. Input1…100 mã,
mỗi mã dài1…140, phải xuất hiện trong Plan Line/Reservation/Use/Return/Demand
của WO được phép. Manager/Dispatcher/KTV/Keeper/Purchasing theo quyền ca và
record; mã lạ/ngoài ca bị từ chối. API không trả giá hoặc nới quyền đọc Item
native. Kiểm endpoint cùng luồng M05/M06 sau bỏ các role ERP dư.

Browser kiểm mười module desktop/mobile, cả tám AIS role, Admin/Guest, menu,
URL bị cấm và ca vật tư cụ thể. CSS M02/M03 dùng chung nguồn public với Page
legacy; bản source đọc bỏ field ngoài permlevel được phép. Ghi kết quả và giới
hạn trong tracker và run kiểm quyền, không gán kiểm role gate thành full UAT
mọi trạng thái giao dịch.

## Đồng bộ chính sách — RW-D05

Page JSON duy trì một ma trận module, sync vào Page roles và thu hẹp Custom
Role qua `install.sync_application_page_roles()` (được gọi từ sync_workspace).
Site hiện có chỉ sync metadata/cache, không reset hoặc nạp lại seed.

| Vai trò thuần | Khu vực | Module Ops |
|---|---|---|
| Field Technician | Tech | Không có |
| Service Manager | Tech/Ops | M01–M10 |
| Dispatcher | Ops | M01–M06, M08, M09 |
| Warehouse Keeper | Ops | M05, M06 |
| Purchasing | Ops | M06 |
| Billing Accountant | Ops | M07, M08 |
| Knowledge Reviewer | Ops | M09 |
| Customer Portal | Customer | Không có |
| System Manager không AIS | Ops | M10 quản trị tài khoản |

Admin là native superuser. Mixed staff roles hợp nhất capability, không thay
grants. `assigned_scope` dùng chung cho doc/list của KTV thuần; command ghi
kỹ thuật kiểm người được giao kể cả khi actor có thêm role đọc rộng.

POST `tech_api.work_detail(work_order_id)` trả order/visits/reservations/uses/
allowed_actions/pm/has_more, tối đa100 dòng mỗi nhóm. Cần Tech area + native
read + đúng kỹ thuật viên; không cost/rate/valuation/tồn toàn kho. Các thao
tác start/finish/log/consume/restore/complete_pm vẫn qua api.execute hiện hữu.
Checklist bắt buộc kết quả chủ động; bất thường cần finding, không mặc định Đạt.
POST `tech_api.source(doctype,name)` chỉ allowlist hồ sơ công việc/vật tư/PM/
tri thức, native doc/field read; không User/File/native stock/Finance/Admin.
Route `/tech?view=source&doctype=…&name=…` chỉ đọc. Nguồn không có/không quyền
trả403 chung và thông báo inline, không popup lỗi nội bộ.

Kiểm native trên site tổng hợp hiện có bằng `tests.role_permissions.run` và
workspace/finance regressions, không runner tạo site. Browser ảnh từng role,
URL từ chối, chi tiết/PM/mobile và ca consume mới; đối chiếu native Stock Entry,
SLE/GL, receipt/actor và bảo toàn ca cũ. Không suy ra full lifecycle UAT.

## Khoảng đệm login — 12/12/2026

Áp selector riêng cho login để bỏ khoảng60px dành cho navbar native đã ẩn;
tăng version CSS, clear website cache. Kiểm Guest chỉ đọc trên alias preview
cùng site main, đối chiếu viewport desktop/390/320 và lưu ảnh/geometry. Không
đăng nhập, gửi form hoặc đổi quyền/data để kiểm một thay đổi spacing.

## Sidebar Tech và sort công việc — RW-D09

GET `smart_helpdesk.agent_api.my_work(sort='schedule')` chấp nhận `schedule`
và `newest`; enum sai bị từ chối. Giữ Named Field Technician, technician=current
user, get_list/scope, visits≤10 và reservations≤20 từng việc. Schedule giữ
`scheduled_start desc` và response cũ; newest thêm creation, dùng
`creation desc,name desc` trước giới hạn50. Không đổi write command/schema.

Tech có class shell riêng cho sidebar fixed; nội dung giữ cột tương ứng, menu
mobile dùng breakpoint700. Client hiển thị tiêu chí, giới hạn và mốc tạo ở mode
mới, giữ sort qua deep link/detail/back; token lượt đọc chống response muộn.

Kiểm native chỉ đọc trên site synthetic có sẵn với hai KTV159/84việc; browser
trên alias riêng cùng site main chỉ GET/list/detail, không business command.
Đối chiếu API với toàn danh sách có quyền, scope/default payload, rapid-sort,
lỗi đọc client có kiểm soát và viewport1528/710/390/320. Giữ ảnh, giới hạn và
lượt điều hướng chưa có precondition rõ trong evidence; không seed/migrate.
