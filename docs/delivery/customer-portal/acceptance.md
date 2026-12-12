# Nghiệm thu portal khách hàng ERP

Status: Active | Scope: Customer portal | Updated: 2026-12-11

Theo [quyết định](../../decisions/customer-portal.md) và [plan/contract](plan.md).
Mọi kết quả cần run thật; một ca hẹp không thay toàn bộ nghiệm thu C01–C06.

| ID | Ca bắt buộc | Kết quả cần chứng minh |
|---|---|---|
| CP01 | Guest → trang dịch vụ → login → customer-only | Lối vào rõ, quay về dashboard; đăng xuất; staff về Desk. |
| CP02 | Tổng quan và điều hướng | Số liệu đúng scope; các mục đầy đủ; lỗi tải không thành dữ liệu trống. |
| CP03 | Khách tạo yêu cầu mới | Đúng site/equipment, một command receipt; detail và M02 cùng mã. |
| CP04 | Dự toán chờ quyết định | Khách đọc nội dung, xác nhận duyệt; hash/authority server vẫn bắt buộc. |
| CP05 | WO hoàn tất kỹ thuật | Khách ghi nhận nghiệm thu, native/domain/audit khớp actor; không replay ca cũ. |
| CP06 | Hợp đồng và thiết bị | List/detail/history đúng scope, không Draft/config nội bộ; khách B không đọc ID A. |
| CP07 | Hóa đơn/công nợ | Submitted-only, tổng/partial-payment outstanding khớp native; không cost/native quyền; nhóm theo currency. |
| CP08 | Quyền đọc | Guest/staff-only/cross-customer/unknown/revoked Finance bị chặn hoặc không xuất hiện; detail/balances đồng nhất. |
| CP09 | Điện thoại và bằng chứng | Điều hướng, form, bảng dùng được ở 390px; ảnh và mô tả từng bước; không đổi dữ liệu ca lịch sử. |
| CP10 | Cấp tài khoản trên site hiện tại và chuẩn hóa role cũ | Portal role desk_access=0; khách Website User đúng scope, login được, không Accounts User/Desk User; helper lặp không đổi, nhân viên giữ user_type. |
| CP11 | Thanh trên cùng và form mới | Header sát sidebar/mép phải; desktop/mobile không tràn ngang; form có ngữ cảnh thiết bị, bộ đếm đúng và gửi một Request demo đúng actor. |

Kết quả hiện hành xem [tracker](../README.md). Backend native và browser là hai
lớp riêng; mock không thay permission, ledger hoặc giao dịch MariaDB thật.

## Kết quả local 11/12/2026

[Run CP](../../evidence/runs/2026-12-11-customer-portal-001/result.json) ghi CP01–CP09
PASS trong phạm vi synthetic/local, cùng [ảnh từng bước](../../evidence/runs/2026-12-11-customer-portal-001/screens.html).
Native16checks, HTTP16checks và9đối chiếu biên nhận/domain đạt; run giữ40bước,
gồm3FAIL và2BLOCKED trung gian đã có bước xử lý/kiểm lại, không sửa chúng thành
PASS. Các bước khách ghi chạy trên browser, bước nhân viên trung gian qua
command đúng persona. Điện thoại kiểm menu, bảng, form nhập và đọc kết quả;
luồng ghi đầy đủ chạy ở desktop. Không tuyên bố production hoặc realtime Desk.

CP10/CP11 bổ sung sau phản hồi người dùng: xem
[run UI/account](../../evidence/runs/2026-12-11-customer-portal-ui-002/result.json).
Đây là kiểm riêng trên site dev hiện tại theo yêu cầu, chỉ tạo user/grant/authority
và một Request synthetic mới; không replay các ca đã hoàn tất.

## Hồi quy tích hợp develop — CP-D04

CP12 kiểm Guest/khách/nhân viên về đúng điểm đến và boot chat tuân policy đã
có trên develop; dữ liệu main giữ nguyên. Run thực và giới hạn tại
[kết quả tích hợp](../../evidence/runs/2026-12-12-portal-develop-integration-001/result.json).
Các kết quả browser CP01–CP11 ở trên không được gọi là lượt browser mới cho
bản merge này. Thiếu persona native cho Knowledge Reviewer được ghi NOT RUN;
không tạo user hoặc nới quyền chỉ để lấp độ phủ.
