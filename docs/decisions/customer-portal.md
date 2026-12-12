# Quyết định portal khách hàng ERP

Status: Active | Scope: Customer portal | Updated: 2026-12-11

## CP-D01 — Portal trong custom app, Desk cho nhân viên

**Selected — 2026-12-11. Authority:** người dùng yêu cầu hoàn thiện portal ERP,
tham khảo nhánh `saas`, giữ Desk và kiểm thử khách thực tế.

Chọn trang công khai `/customer`, dùng đăng nhập Frappe với redirect cố định về
`/shd_portal`; customer-only về portal, các AIS staff/mixed roles về Desk. Giữ các
trang KTV/AI hiện có để truy cập trực tiếp. Không thay cơ chế mật khẩu, MFA hoặc
khôi phục mật khẩu của Frappe. Root guest dùng home hook về `/customer`.

Tham khảo `saas:frontends/customer-portal/src/App.tsx`, `features/Dashboard.tsx`,
`portal.css` và `portal_workspace.py`: sidebar, dashboard, danh sách/chi tiết,
empty/error, mobile. Áp màu sáng DESIGN.md. Chọn Jinja/JS trong app hiện tại thay
vì mang tenant gateway, provision hoặc một frontend build riêng sang ERP.

Đánh đổi: không tái sử dụng nguyên React components; giữ deployment/static assets
hiện có. Xem lại khi người dùng yêu cầu frontend độc lập hoặc đa tenant.

## CP-D02 — Bản đọc hóa đơn khách hàng có giới hạn

**Selected — 2026-12-11. Authority:** phạm vi hợp đồng, thiết bị, hóa đơn/công nợ
được người dùng giao; giữ nguyên native stock/accounting và scope.

Khách không được cấp Accounts User hay quyền native Sales Invoice. API chỉ đọc
hóa đơn dịch vụ `docstatus=1`, `is_return=0`, liên kết WO đúng company/customer,
thỏa cả Service read và Finance read theo engine grant hiện có. List, detail,
dashboard và tổng dư nợ dùng cùng predicate, tái kiểm mỗi request. Draft/cancelled,
hóa đơn không có WO và nguồn ngoài quyền không được chiếu. Unknown/forbidden dùng
cùng lỗi công khai. Không trả cost, tài khoản hạch toán, GL, Payment Entry hoặc
private file URL.

Tổng/rounded total/outstanding lấy native; tiền truyền chuỗi thập phân. Tổng dư
nợ nhóm theo currency, không cộng khác tiền tệ. `total - outstanding` được gọi là
đã thanh toán/đối trừ, không gọi riêng doanh thu hoặc tiền mặt đã thu. Hóa đơn
trả hàng/credit note và thanh toán online ngoài scope; outstanding native vẫn
phản ánh các khoản đối trừ được ERPNext ghi nhận.

Phương án mở native quyền kế toán không chọn vì lộ bề mặt nghiệp vụ nội bộ.
Xem lại nếu cần hóa đơn ngoài dịch vụ, credit note, file/print hoặc thanh toán
trực tuyến; khi đó phải bổ sung contract và ca quyền tương ứng.

Tiêu chí kiểm: [CP01–CP09](../delivery/customer-portal/acceptance.md).

## CP-D03 — Vai trò khách cũ và bố cục portal toàn chiều ngang

**Selected — 2026-12-11. Authority:** người dùng yêu cầu tài khoản khách trên site
hiện tại và sửa thanh trên cùng/form gửi yêu cầu theo ảnh thực tế.

Site cũ có `AIS Customer Portal.desk_access=1`: hook trước chỉ tạo role khi chưa
có, nên không sửa role đã được tự tạo/kế thừa. Chọn helper idempotent
`install.sync_customer_portal_role`, gọi cả khi install/migrate và khi chuẩn bị
tài khoản theo yêu cầu này. Helper dùng native Role.save để đặt role khách về
desk_access=0 và để Frappe tự xét lại user_type. Nhân viên giữ Desk qua các role
Desk khác; không sửa ERPNext/Frappe core hoặc cấp thêm quyền native.

Đây là patch compatibility của installer: giảm quyền Desk của role khách đúng
thiết kế đã chọn, không tự tạo demo account khi migrate. Tài khoản demo chỉ được
tạo riêng theo yêu cầu, Website User với Service/Finance và Contact Authority
trong đúng xưởng synthetic; credential nằm ngoài Git. Không reset mật khẩu các
tài khoản hiện hữu.

Khung thực tế là `main.container` của Frappe, max-width1290px; `.page-container`
trong CSS trước không khớp phần tử đó. Chọn override được giới hạn bởi
`:has(.portal-shell)` để shell/header phủ vùng màn hình khả dụng, giữ bề rộng
đọc của nội dung. Form có hai nhóm nhập liệu, thông tin máy, hướng dẫn, bộ đếm
và vùng hành động; giữ payload, command và idempotency. Tiêu chí mới CP10/CP11
không được gán ngược vào kết quả CP01–CP09 cũ.
