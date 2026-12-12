# Kế hoạch portal khách hàng ERP

Status: Active | Scope: Customer portal | Updated: 2026-12-11

Phạm vi theo [CP-D01/02](../../decisions/customer-portal.md). Trạng thái thực tế
duy trì tại [delivery tracker](../README.md); kết quả thực trong evidence.

1. Portal canonical `/customer`, login Frappe; landing staff hiện theo
   [ứng dụng ba khu vực](../role-workspaces/plan.md), thay chính sách Desk cũ.
2. Sidebar và dashboard, yêu cầu/chi tiết/gửi mới, hợp đồng list/detail, thiết bị
   list/detail/lịch sử, hóa đơn/công nợ list/detail; responsive, loading/empty/error.
3. API customer-only, trường dữ liệu allowlist và scope theo từng nguồn; Finance
   không kéo theo quyền kế toán. Giữ command/hash/authority/idempotency hiện có.
4. Site thử riêng `shd-test.customer-portal-*`; kiểm native balance, cross-customer,
   revoke và HTTP. Edge hiện có, tab nền, khách A/B đăng nhập tuần tự; nhân viên
   thực hiện bước trung gian qua command theo đúng persona. Không replay ca cũ.
5. Ghi ảnh/mô tả từng bước, đối chiếu native/audit, cập nhật acceptance/tracker,
   chạy docs checker và kiểm code. Không tái tạo site dev/shared.

API mới `smart_helpdesk.portal_workspace.*` dùng POST, envelope IC-01 v1.0,
`timezone`, `observed_at`; list có `offset/limit/has_more`, limit tối đa 50.
Các method: `profile`, `dashboard`, `requests(search,equipment)`, `agreements`,
`agreement_detail(agreement)`, `equipment_list`, `equipment_detail(equipment)`,
`invoices`, `invoice_detail(invoice)`. Method cũ `portal_queries.*` và command
`receive_request`, `decide_estimate`, `accept_work` giữ compatibility.

Hợp đồng chỉ công bố Active/Revoked, ẩn Draft; policy chỉ phản hồi/khôi phục,
timezone/calendar/pause policy. Thiết bị không trả configuration nội bộ. Invoice
projection tuân CP-D02. Render bằng textContent, không đưa nội dung nguồn vào
HTML. Intent ghi giữ key/payload trong sessionStorage theo actor và thao tác;
retry cùng nội dung dùng cùng key, kết quả thành công mới xóa.

Thời điểm gửi yêu cầu/nghiệm thu lấy từ observed_at của server ngay trước khi tạo
intent, giữ nguyên trong retry; không phụ thuộc đồng hồ trình duyệt và không
nới guard backend cấm sự kiện tương lai.

## Điều chỉnh theo phản hồi UI và tài khoản trên site hiện tại

Theo CP-D03, sửa đúng outer `main.container` của Frappe, giữ header phủ chiều
ngang; bố cục form và thông tin thiết bị responsive. Counter chỉ hỗ trợ nhập,
không thay subject_max_length hoặc backend validation. Payload/command và intent
giữ nguyên. Installer chuẩn hóa riêng role khách đã tồn tại qua Role.save;
không chạy toàn bộ migrate hoặc nạp fixture vào site dev chỉ để cấp tài khoản.

Người dùng yêu cầu tài khoản thử trên `shd.localhost:8000`: cấp Website User riêng
cho xưởng `[DEMO M02-M03]`, grant/authority 30ngày, hạn mức duyệt demo1.000.000VND.
Thông tin đăng nhập lưu private files ngoài Git và bàn giao trực tiếp cho người
dùng. Khi test browser, alias localhost đã xác nhận dùng cùng site/record IDs;
cookie riêng giữ nguyên phiên nhân viên trên shd.localhost. Chỉ tạo một Request
demo mới cho kiểm submit; không sửa trạng thái ca cũ.

## Tích hợp develop sau bàn giao operations

Theo CP-D04, giữ snapshot các thay đổi còn lại trước khi merge develop vào
nhánh portal; ghép điều hướng với boot hook chat thay vì chọn nguyên một phía.
Giữ tất cả thay đổi C UI, AI và bằng chứng của develop. Kiểm docs, cú pháp,
JS helpers, portal native và route/chat theo role thực; luôn rollback ở site
synthetic. Đối chiếu fingerprint main, so đúng các file PR, push nhánh mới và
mở PR nháp tới develop; chưa tự merge PR hoặc tuyên bố browser/CI mới đạt.
