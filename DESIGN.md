---
version: "1.0"
name: "AIS Smart Helpdesk & Maintenance"
description: "Hệ thống thiết kế cho cổng dịch vụ khách hàng, giao diện nghiệp vụ và workspace Frappe Desk của AIS."
colors:
  primary: "#1D4ED8"
  on-primary: "#FFFFFF"
  primary-hover: "#1E40AF"
  secondary: "#10233E"
  on-secondary: "#FFFFFF"
  tertiary: "#006B91"
  on-tertiary: "#FFFFFF"
  neutral: "#F3F6FB"
  surface: "#FFFFFF"
  on-surface: "#10233E"
  body: "#334760"
  muted: "#4E627B"
  surface-variant: "#ECF2FF"
  border: "#DCE4EF"
  control-border: "#7889A0"
  navigation: "#10243F"
  navigation-active: "#243E61"
  on-navigation: "#D6E4F7"
  success: "#096449"
  on-success: "#FFFFFF"
  success-surface: "#E8F6EE"
  warning: "#845008"
  on-warning: "#FFFFFF"
  warning-surface: "#FFF3DB"
  error: "#A32635"
  on-error: "#FFFFFF"
  error-surface: "#FCECEF"
typography:
  h1:
    fontFamily: "Inter"
    fontSize: "44px"
    fontWeight: 760
    lineHeight: 1.1
  h2:
    fontFamily: "Inter"
    fontSize: "21px"
    fontWeight: 720
    lineHeight: 1.25
  h3:
    fontFamily: "Inter"
    fontSize: "16px"
    fontWeight: 680
    lineHeight: 1.35
  body-lg:
    fontFamily: "Inter"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.55
  body-md:
    fontFamily: "Inter"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.55
  data:
    fontFamily: "JetBrains Mono"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.55
rounded:
  sm: "5px"
  md: "8px"
  lg: "14px"
  full: "9999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
  xl: "32px"
  2xl: "48px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.md}"
    height: "44px"
  button-primary-hover:
    backgroundColor: "{colors.primary-hover}"
    textColor: "{colors.on-primary}"
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    rounded: "{rounded.lg}"
    padding: "24px"
  navigation:
    backgroundColor: "{colors.navigation}"
    textColor: "{colors.on-navigation}"
    rounded: "{rounded.md}"
  navigation-current:
    backgroundColor: "{colors.navigation-active}"
    textColor: "{colors.on-navigation}"
  page:
    backgroundColor: "{colors.neutral}"
    textColor: "{colors.body}"
  metadata:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.muted}"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    rounded: "{rounded.md}"
    height: "44px"
  control-outline:
    backgroundColor: "{colors.control-border}"
    width: "1px"
  badge-success:
    backgroundColor: "{colors.success-surface}"
    textColor: "{colors.success}"
    rounded: "{rounded.sm}"
  badge-warning:
    backgroundColor: "{colors.warning-surface}"
    textColor: "{colors.warning}"
    rounded: "{rounded.sm}"
  badge-error:
    backgroundColor: "{colors.error-surface}"
    textColor: "{colors.error}"
    rounded: "{rounded.sm}"
  divider:
    backgroundColor: "{colors.border}"
    height: "1px"
---

# Smart Helpdesk & Maintenance

Người dùng cần biết hồ sơ nào đang chờ, ai xử lý và việc tiếp theo là gì. Màn hình mở bằng tên công việc và dữ liệu liên quan. Nền xanh đậm nhận diện AIS và đánh dấu khu vực điều hướng. Trên bề mặt sáng, xanh cobalt dành cho thao tác chính, còn màu trạng thái luôn đi cùng nhãn.

## Bố cục theo màn hình

| Màn hình | Nội dung chính | Thao tác và phản hồi |
| --- | --- | --- |
| Cổng dịch vụ `/shd_portal` | Biểu mẫu gửi yêu cầu cạnh danh sách và chi tiết yêu cầu | Chọn địa điểm và thiết bị trước khi gửi. Chi tiết nhóm hạn phản hồi, hạn khôi phục, dự toán và công việc. Từ chối chi phí và nghiệm thu mở ô nhập ngay dưới thao tác. |
| Công việc `/shd_work` | Lịch được phân công theo thẻ, có khách hàng và trạng thái | Mở hồ sơ hoặc ghi nhận tác nghiệp. Khi mở biểu mẫu, bàn phím chuyển tới tiêu đề. Nút Hủy trả tiêu điểm về công việc vừa chọn. |
| Trợ lý nghiệp vụ `/shd_agent` | Biểu mẫu và kết quả ở luồng chính, các lượt xử lý ở cột phụ | Hiển thị trường theo nghiệp vụ. Đặt bằng chứng cạnh nội dung giải thích. Đề nghị, phê duyệt, chứng từ nháp và tiến độ vẫn đọc được trong cùng lượt. |
| Tri thức `/shd_knowledge` | Danh mục tài liệu và trình đọc nguồn | Vai trò có quyền mở phần chuẩn bị tài liệu. Phiên bản, số đoạn, trạng thái và thao tác nằm cùng nhóm. Liên kết trích dẫn đưa tới đúng trang nguồn. |
| Trợ lý kỹ thuật `/shd_assistant` | Tra thiết bị và đọc kết quả cạnh câu hỏi | Hiển thị từng nhận định, trích dẫn và đường dẫn đến hồ sơ nguồn. |
| Frappe Desk `/desk/smart-helpdesk` | Workspace AIS với lối tắt đến 10 module và các trang web theo vai trò | Dùng danh sách, bộ lọc và trang hồ sơ của Frappe. Giao diện hồ sơ SHD và hộp thoại nghiệp vụ dùng cùng kiểu chữ, đường phân cách và nút chính. |

## Thành phần

- **Điều hướng.** Desktop có thanh bên cho các trang nhân viên, với tên trang hiện tại và điểm vào Desk. Trên màn hình nhỏ, điều hướng nằm trên nội dung và có thể dùng bằng cảm ứng. Cổng khách dùng thanh tiêu đề riêng.
- **Chữ và định dạng.** Inter hỗ trợ tiếng Việt và được phục vụ từ tài nguyên Frappe. Viết nhãn theo cách nhân viên và khách hàng gọi công việc. Dùng kiểu monospace cho mã hồ sơ và giá trị kiểm tra nguồn.
- **Bảng và thẻ.** Dùng lưới hai cột khi đủ chiều rộng, chuyển về một cột trên thiết bị nhỏ. Giữ đích thao tác đi cùng tiêu đề, trạng thái và thời hạn của hồ sơ. Giữ từng giá trị dài trong phạm vi khung của nó.
- **Trạng thái.** Dùng nhãn để mô tả đang tải, trống, đang chờ, hoàn tất và lỗi. Trong khi đang ghi nhận, khóa thao tác đang gửi. Giữ nội dung người dùng nhập để họ có thể thử lại khi chưa xác nhận được kết quả.
- **Khả năng tiếp cận.** Mục tiêu 4,5:1 cho chữ thường và 3:1 cho viền điều khiển tương tác. Nút và điều hướng có vùng nhấn tối thiểu 44 px. Giữ tiêu điểm rõ, nhãn trường luôn nhìn thấy, và tôn trọng `prefers-reduced-motion`.

## Nguồn triển khai

- [Token CSS dùng chung](apps/smart_helpdesk/smart_helpdesk/public/css/tokens.css) và [khung trang web](apps/smart_helpdesk/smart_helpdesk/templates/includes/shd_shell.html)
- [Thành phần web và portal](apps/smart_helpdesk/smart_helpdesk/public/css/customer.css), [trang nhân viên](apps/smart_helpdesk/smart_helpdesk/public/css/staff.css), [giao diện Desk](apps/smart_helpdesk/smart_helpdesk/public/css/desk.css)

Bố cục ứng dụng, cách ưu tiên danh sách và tiêu điểm bàn phím được tham chiếu từ UI UX Pro Max với truy vấn `industrial helpdesk operations dashboard` ở mật độ 8/10. Các lựa chọn màu và kiểu chữ dùng nhận diện AIS và nội dung tiếng Việt của dự án.

Chạy kiểm tra token bằng `node ./node_modules/@google/design.md/dist/index.js lint DESIGN.md`. Khi chỉnh giao diện, kiểm tra các điểm nhìn 375, 768, 1024 và 1440 px, các trạng thái có dữ liệu và trống, cùng ít nhất một luồng bàn phím qua thao tác chính của mỗi trang.
