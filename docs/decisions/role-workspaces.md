# Quyết định đăng nhập và không gian ứng dụng

Status: Active | Scope: Login, Customer, Tech, Ops | Updated: 2026-12-18

## RW-D01 — Một điểm đăng nhập, ba khu vực theo quyền

**Selected — 2026-12-12. Authority:** người dùng yêu cầu `/login`, đổi Portal
thành `/customer`, hợp nhất công việc/trợ lý/tri thức vào `/tech`, tạo `/ops`
theo quyền M01–M10 và vận hành ứng dụng không cần đi qua Desk.

Chọn bộ phân giải server `workspaces.landing/access` làm nguồn chuẩn cho
điểm đến. Guest vào login; Service Manager và Field Technician mặc định Tech;
các AIS staff khác và Administrator mặc định Ops; customer-only vào Customer.
Tài khoản chưa có vai trò ứng dụng vào trang chưa cấp quyền `/app-entry`.
Staff ưu tiên hơn customer khi có nhiều role; tech ưu tiên hơn các role vận
hành khi có Field Technician/Service Manager. Các quyền thao tác của nhiều
role vẫn hợp nhất theo engine hiện có, không tạo một role mới mang mọi quyền.

Customer-only không vào Tech/Ops; Dispatcher/kho/mua/kế toán/reviewer không vào
Tech nếu chưa có role kỹ thuật/quản lý. Theo RW-D05, KTV thuần không vào Ops;
các staff vận hành chỉ thấy module có Page permission thực tế. Manager đổi
Tech/Ops bằng liên kết. Menu không cấp thêm data grants.
Module bị cấm trả 403 cả khi tự nhập URL; mỗi API tiếp tục kiểm native roles,
company/customer/site/warehouse, expiry, publication và assignment hiện hành.

Giữ login/password/MFA/recovery/provider của Frappe. Wrapper `/login` đưa kết
quả thành công qua `/app-entry` để bỏ qua `redirect-to`/`last_visited` cũ hoặc
default workspace còn trỏ Desk; không đưa quyền vào một ô tự chọn khi login.
Theo RW-D06, nhập trực tiếp URL Desk/App dùng quyền Desk native, không bị đẩy
về ứng dụng; không sửa core hoặc chặn native API bằng cách thay permission.
Người không có AIS role giữ luồng
ERP riêng nếu truy cập trực tiếp, nhưng login chung SHD không tự cấp quyền.

**Supersedes:** phần route/điểm đến của CP-D01, CP-D04 và OI-D08; phần scope
invoice, role khách Website User, boot chat và trình bày nghiệp vụ vẫn giữ.
Phương án giữ staff ở Desk không chọn vì trái yêu cầu mới. Hỏi người dùng chọn
role khi login không chọn vì nhầm lựa chọn giao diện với quyền server.
Đánh đổi: login ưu tiên trang mặc định, chưa khôi phục mọi deep link trước login.
Xem lại khi có role mới hoặc cần chọn workspace mặc định cá nhân.

## RW-D02 — Khung web riêng, dùng chung controller nghiệp vụ

**Selected — 2026-12-12. Authority:** cùng yêu cầu ứng dụng tự điều khiển.

Chọn Jinja/JS trong `apps/smart_helpdesk`, sidebar/header riêng, responsive và
token `DESIGN.md`. Tech có Work/Assistant/Knowledge; Manager dùng màn điều phối
M03 cho phần Work, KTV dùng danh sách/phần ghi nhận đã có theo assignment.
Ops có tổng quan và M01–M10; đọc danh sách/chi tiết nguồn ngay trong Ops.
Các liên kết nguồn, kể cả mở tab mới, được đổi thành URL ứng dụng.

Dời controller M02/M03/M04/M08 sang `public/js/modules`; Page cũ chỉ nạp nguồn
chung. M01/M10, C workspaces và các form command tiếp tục dùng controller/API
hiện có. Bundle ứng dụng chỉ lấy controls/dialogs/model và style native; không
nạp Desk application startup, Desk router hoặc iframe Desk. Không sao chép một
bộ workflow song song. Cần build asset mới khi cài; không cần migrate schema.

Legacy `/shd_portal`, `/shd_agent`, `/shd_work`, `/shd_knowledge` chuyển đến route
mới, giữ tham số đọc nguồn/run được allowlist. Chứng từ nguồn dùng native doc
read + field-level permissions; không trả password hoặc mở quyền kế toán cho
khách. API records chỉ cho các DocType đã ánh xạ vào module được phép.

Phương án viết lại tất cả workflow/form bị bỏ vì tạo hai bộ approval/revision/
ledger semantics. Đánh đổi: bundle controls lớn hơn một shell chỉ đọc; cần kiểm
Link, DateTime, Table, dialog và thay đổi route trên browser. Xem lại khi cần
frontend build độc lập hoặc tối ưu tải theo module.

Sửa khoảng trống login ngày12/12: layout đã thay navbar nhưng wrapper native
còn `padding-top:60px`. Chọn override riêng
`body:has(.shd-login-layout) .page-content-wrapper` về0 và đổi cache version CSS
của login. Giữ wrapper/layout ở các khu vực khác, không sửa Frappe core hoặc
luồng xác thực. Kiểm offset và overflow desktop/390px/320px theo RW07.

## RW-D03 — Kế toán và quản trị vai trò ngay trong ứng dụng

**Selected — 2026-12-12. Authority:** người dùng yêu cầu thao tác không qua Desk.

Thêm command `submit_service_invoice` và `receive_service_payment` vào boundary
`api.execute` hiện có. Native submit/Payment Entry vẫn chạy permission, company/
Finance scope, approval binding, native hooks và GL; không dùng ignore_permissions.
Khoản thu một hóa đơn, cùng tiền tệ công ty, Cash/Bank đúng công ty, số dương
không vượt outstanding, có ngày/tham chiếu thực tế. Không hỗ trợ FX/write-off/
thu trước hoặc thanh toán online. Khóa invoice, kiểm modified; receipt/domain/
native chung transaction. Replay kiểm lại quyền native đã lưu trong access_checks,
tương thích với receipt cũ chỉ có SHD scope checks.

M10 thêm UI tài khoản/vai trò chỉ cho Administrator hoặc System Manager có native
User permission. `set_workspace_roles` sửa tám AIS roles; RW-D05 bổ sung chặn
role ERP còn sót và lựa chọn thu hồi rõ ràng, giữ cấu hình xác thực; không tự
cấp Accounts User/Stock User. Cấm sửa
Administrator/Guest/tài khoản đang dùng. Service Manager chỉ có SHD role vẫn
cấp/thu hồi phạm vi theo command hiện hữu, không được tự nâng quyền native.
Sau đổi role, native User.save và clear-cache cập nhật phân giải điểm đến.

Đánh đổi: người thực hiện kế toán/quản trị phải được cấp native rights riêng;
không thay bằng toàn quyền ứng dụng. Các API và kiểm bắt buộc ở
[plan/contract](../delivery/role-workspaces/plan.md) và
[acceptance](../delivery/role-workspaces/acceptance.md). Xem lại khi mở đa tiền
tệ, tự phục vụ tài khoản hoặc chính sách phân quyền native thay đổi.

## RW-D04 — Quyền demo tối thiểu và tham chiếu vật tư theo ca

**Selected — 2026-12-12. Authority:** người dùng yêu cầu kiểm kỹ mọi vai trò,
đặc biệt kỹ thuật viên xem/thao tác kho, và sửa các lỗi giao diện đã phát hiện.

Runtime cho thấy seed cấp `Stock User` và grant `All` cho KTV; thủ kho/mua hàng
còn nhận `Accounts User` và role nghiệp vụ chéo. Đây là cấu hình demo rộng hơn
nhu cầu. Chọn KTV chỉ có `AIS Field Technician`, grant Service/Inventory/Knowledge
giữ nguyên company/customer/site/warehouse/actions/expiry và ràng buộc assignment.
KTV được xem tồn/vật tư liên quan ca và `consume` cho lượt đang mở; không được
giữ/giải phóng/chuyển/trả kho, kiểm kê, mua hàng, kế toán hoặc quản trị vai trò.
Thủ kho giữ `Stock User`; mua hàng giữ `Purchase User`. Kế toán/quản lý giữ
các quyền native được cấp riêng. Mixed AIS roles vẫn hợp nhất theo RW-D01.

Sửa hai seed cho lần nạp mới. Helper `demo_permissions` chỉ chạy bằng
Administrator trên `shd-test.*`, chỉ nhận diện tài khoản demo `.invalid` đúng
mẫu, không tự tác động tài khoản thật. User.save bỏ role native dư; grant `All`
cũ được revoke và thay ba grant hẹp qua command có audit/idempotency. Không
reset site, không đổi mật khẩu hoặc tự sửa dữ liệu stock/accounting. Rerun
helper không tạo grant/receipt mới. Thay đổi metadata/grant này là chủ ý, được
đối chiếu riêng với dữ liệu nghiệp vụ còn lại.

Không cấp lại quyền Item rộng để chữa popup thiếu quyền khi xem vật tư.
`supply_queries.get_material_item_info` chỉ trả name/item_name/stock_uom của
tham chiếu có trong ca mà actor đọc được. Kiểm role, WO, assignment và từng
record liên quan bằng permission hiện có; không trả rate, cost hay valuation.
Không đổi contract readiness v2. Giao diện dùng các tham chiếu này cho nhãn/
đơn vị; bản đọc source loại hẳn field bị cấm thay vì trình bày giá vốn giả bằng0.

M02/M03 chuyển CSS Page sang `public/css/modules`, Page cũ import cùng nguồn
và Ops nạp rõ CSS khi mở module. M03 dùng canvas toàn chiều rộng khi controller
đã chuyển danh sách/chi tiết thành hai trạng thái. Version asset được tăng để
trình duyệt không tiếp tục dùng CSS/JS cũ.

Đánh đổi: quyền native cho ERP ngoài nguồn SHD vẫn theo cơ chế Frappe và role
được cấp rõ ràng; không biến AIS grants thành chính sách cách ly mọi ứng dụng ERP.
Kiểm RW12/RW13, native permissions/commands/scope, reference API, giao dịch mới
rollback và browser desktop/mobile trước bàn giao. Xem lại khi bổ sung role,
quyền native hoặc loại tham chiếu vật tư mới.

## RW-D05 — Đồng bộ quyền khu vực, module, nguồn và thao tác

**Selected — 2026-12-12. Authority:** người dùng yêu cầu sửa toàn bộ phân quyền,
đặc biệt KTV không được có module kho M05. RW-D04 chưa thu hẹp Page roles nên
KTV vẫn vào Ops và các vai trò kho/mua/kế toán/reviewer vẫn thấy M02/M04.

Chọn KTV thuần chỉ vào Tech, không Ops/M01–M10. Work có chi tiết ca, vật tư
được cấp/đã dùng, form ghi nhận và checklist PM; source đọc ngay trong Tech.
Không trả tồn toàn kho, giá vốn hoặc chứng từ kế toán qua Tech API. Server
vẫn cho consume đúng phiếu, lượt đang mở, assignment, Inventory operate và
plan/readiness; việc lập chứng từ kho native tiếp tục qua command hiện hữu.
Không chuyển tác nghiệp kỹ thuật sang M05 để chữa thiếu màn hình.

Page JSON là nguồn module chuẩn, sync role-only vào Page/Custom Role hiện có
qua install/migrate; chạy lại không đổi. Một alias Page tri thức cũ trùng slug
DocType được bỏ kiểm route khi sync vai trò bất biến, không sửa URL/schema.
Manager M01–M10; Dispatcher M01–M06/M08/M09; Keeper M05/M06; Purchasing M06;
Accounting M07/M08; Reviewer M09. System Manager không AIS chỉ M10 quản trị
tài khoản, không tự có data grants. Admin giữ native superuser. Mixed AIS
staff roles hợp nhất module; thêm Customer/System Manager không tự bỏ assignment
của Tech thuần. Tài khoản disabled không vào khu vực nào.

List và doc read dùng cùng predicate assignment: WO, lượt, vật tư và nguồn
request/incident/equipment/site/PM/agreement chỉ theo ca của KTV. Scope grant,
expiry và field permissions tiếp tục áp dụng. Mixed role có thể được đọc rộng
hơn, nhưng finish/log/restore/consume/complete_pm vẫn kiểm người được giao;
ngoại lệ giám sát của Manager, Keeper với consume, Dispatcher với PM giữ theo
contract. Bỏ tài chính khỏi Tech source allowlist; grant All không tự cho Tech
đọc Estimate.

Khi đổi AIS role trong M10, sáu native roles kho/mua/kế toán được so với nhiệm
vụ mới. Có xung đột thì chặn, quản trị phải chọn rõ thu hồi trong cùng command.
Manager cho phép giữ sáu role này; Keeper Stock User; Purchasing Purchase User;
Accounting Accounts User; các AIS role còn lại không giữ chúng. Không tự cấp
role ERP còn thiếu. Role native khác/auth không đổi. Bỏ hết AIS roles giữ ERP
độc lập như trước. Tham số mới mặc định false tương thích caller cũ nếu không
có xung đột; receipt replay giữ nguyên kiểm native User write.

Đánh đổi: không cài chính sách cách ly mọi ERP app bằng AIS grants; quyền ERP
độc lập vẫn do native roles quản trị. Không chọn chỉ ẩn menu vì URL/API/doc
read vẫn cần bị chặn. Không cấp lại Stock User cho Tech để dùng form vật tư.
Kiểm RW14–RW17 trên site tổng hợp hiện có, native rollback và Chrome DevTools;
ca UI ghi dùng ý định mới, lưu source/receipt/ledger, không replay ca cũ.

## RW-D06 — Cho phép vào Desk bằng URL trực tiếp

**Selected — 2026-12-12. Authority:** người dùng yêu cầu giữ nguyên giao diện,
không thêm nút/màn hình, nhưng đổi URL được vào Desk.

Bỏ hook chuyển hướng bắt buộc GET `/desk`, `/desk/*`, `/app`, `/app/*` về
Customer/Tech/Ops. Frappe tiếp tục quyết định quyền Desk theo phiên đăng nhập,
System User/Website User và native roles. Không cấp thêm quyền, đổi user_type,
grants, mặc định login hoặc giao diện. Đăng nhập thông thường và `/app-entry`
vẫn về khu vực ứng dụng theo vai trò; liên kết nguồn trong ứng dụng vẫn giữ
luồng hiện có. Khi chủ động nhập Desk, tài khoản có quyền dùng Desk trực tiếp.

**Supersedes:** chỉ phần ép GET Desk/App về ứng dụng của RW-D01 và RW11.
Không chọn thêm nút chuyển Desk vì người dùng yêu cầu không thêm giao diện;
không cấp Desk cho Website User để vượt quyền native. Kiểm browser System
User/Admin, native deny của Website User, Tech/Ops không đổi và routing/role
regressions trên site local hiện có. Xem lại khi thay chính sách login/Desk.

## RW-D07 — Lối từ M09 tới nguồn AI trong Ops

**Selected — 2026-12-12. Authority:** người dùng phản hồi Reviewer chỉ có M09,
không có nút đi tới form PDF trong kịch bản. Reviewer không cần vào Tech để
upload; đã có cùng template nguồn ở `/ops?view=knowledge` nhưng thiếu lối đi.

Thêm nút **Upload PDF và nguồn AI** trong controller M09 dùng chung Ops/Desk
cho Reviewer/Service Manager/Admin. Nút mở trang nguồn trong Ops; sidebar vẫn
đánh dấu M09. Điều phối/KTV không nhận capability upload mới. Backend reviewer,
scope, file riêng tư và người tạo không tự duyệt giữ contract hiện có. Chỉ
thêm đường dẫn tới chức năng sẵn có, không sao chép form hoặc cấp quyền Tech
cho Reviewer. Kiểm browser lối đi thực với Reviewer, Desk, Manager, Tech và
Dispatcher; thao tác kiểm chỉ đọc, không upload/inference. Xem lại khi hợp
nhất catalog và màn generation trong một controller.

## RW-D08 — Agent tự lập kế hoạch tra cứu trong Tech và Ops

**Selected — 2026-12-13.** Người dùng muốn agent chọn công cụ theo mục tiêu
và kết quả vừa đọc, đồng thời giữ kiểm quyền và phê duyệt ERP. Giữ điểm vào
chung cho form và chat. Dùng Bedrock trả tên công cụ đọc theo JSON Schema
và controller Frappe kiểm từng quyết định. Tận dụng checkpoint, lease,
registry và phê duyệt sẵn có để giữ một nơi điều phối giao dịch.

Danh sách bước cố định dễ dự toán chi phí nhưng luôn tra cả nguồn có thể
không cần. Cho model gọi hàm tùy ý sẽ mở rộng phạm vi tham số cần bảo vệ.
Chọn cách giới hạn ở danh sách đọc theo nghiệp vụ. Đổi lại, mỗi lượt lập
kế hoạch tăng độ trễ và có thể tăng tổng token dù giảm số lần đọc. Đánh giá
lại sau khi đo chi phí, thời gian và độ đủ bằng chứng trên các câu hỏi thật.
Xem [contract thực thi](../design/ai_architecture/06_reasoning_planning_execution.md).

**Điều chỉnh sau thử Nova Lite.** Model có thể trả hai công cụ cùng lúc
hoặc chọn lại công cụ đã chạy. Chuyển sang một giá trị `next` mỗi lượt,
kiểm enum trước khi dispatch. Nếu chỉ còn một nguồn tùy chọn trong US-42,
model quyết định dừng hay tra thêm, server gắn lựa chọn với đúng nguồn đó.
Kiểm tra bắt buộc ở vòng cuối do controller xếp và ghi riêng trên giao diện.
Bộ lọc nhận thêm chỉ dẫn thay đổi quyền trộn tiếng Việt và tiếng Anh sau
khi một câu dạng này lọt tới planner. Quyền native, phạm vi, kiểm nội dung
duyệt và biên nhận vẫn là các điều kiện độc lập với bộ lọc.

## RW-D09 — Sidebar Tech bám màn hình và thứ tự công việc rõ nghĩa

**Selected — 2026-12-12. Authority:** người dùng báo sidebar Tech cuộn mất,
hỏi thứ tự hiện tại và yêu cầu thêm sort mới nhất.

Hiện tại API xếp `scheduled_start desc`, tối đa50 việc được giao; không phải
mới tạo hoặc ưu tiên SLA. Giữ mặc định đó và ghi nhãn Lịch bắt đầu giảm dần.
Thêm Mới tạo nhất theo `creation desc, name desc`, áp trong truy vấn có quyền
trước LIMIT50. Chỉ mode mới trả thêm creation để UI giải thích mốc tạo; default
giữ projection cũ. Hai mode vẫn chỉ đọc việc của chính KTV, qua get_list và
scope/native permissions hiện có; không nhận chuỗi SQL order_by từ client.

UI giữ lựa chọn trong URL khi xem chi tiết/quay lại/reload; bỏ response cũ khi
đổi nhanh và xóa danh sách cũ nếu lượt đọc mới lỗi. Hiển thị rõ giới hạn50.

Sidebar sticky đang bị khung cha cao một viewport giới hạn. Chọn fixed theo
viewport cho class shell Tech riêng, dành cột2 cho nội dung và sidebar tự cuộn
khi dài. Mobile giữ menu dưới topbar64px; grid duy trì tới breakpoint700 để
không đè nội dung ở710px. Không đổi bố cục Ops/Customer hoặc quyền người dùng.
Không chọn absolute vì vị trí đó vẫn theo khung tài liệu; không sort50thẻ ở
client vì sẽ bỏ sót việc mới nằm ngoài lô đầu. Đánh đổi: mỗi lần đổi sort đọc
lại danh sách có giới hạn. Kiểm RW20–21, source scope/default parity và ảnh
desktop/tablet/mobile; xem lại khi cần phân trang toàn bộ hoặc sort theo thời
điểm phân công (khác creation).

## Đối chiếu mã sau tích hợp ngày 18/12/2026

Hai nhánh dùng trùng mã RW-D06 và RW18–19 cho các thay đổi khác nhau.
Giữ RW-D06 cho truy cập Desk, RW18 cho lối upload và RW19 cho AI Agent.
Sidebar/sort Tech dùng RW-D09, RW20 và RW21 sau tích hợp. Các mã RW-D06,
RW18–19 trong evidence Tech ngày 12/12 là mã trước tích hợp, được đối chiếu
sang RW-D09/RW20–21. Giữ nguyên artifact và kết quả cũ.
