# Sửa giao diện và luồng thành viên 2 — 04/12/2026

Đã sửa bảy nhóm lỗi trong [báo cáo kiểm thử trước](member2_browser_review_2026-12-04.md) và kiểm tra lại trên cửa sổ Microsoft Edge 158 bằng MCP `chrome-devtools`. Kết quả dưới đây là kiểm tra trực tiếp của agent, chưa phải xác nhận nghiệm thu của người dùng.

Site kiểm thử: http://shd-test.member2-demo.localhost:8004/desk/smart-helpdesk. Bench chính tại http://shd.localhost:8000 vẫn chạy. Các thay đổi và dữ liệu có sẵn trong workspace được giữ lại.

## Kết quả theo từng lỗi

| Lỗi | Đã sửa | Bằng chứng kiểm tra lại |
| --- | --- | --- |
| F01 — Màn nghiệp vụ khó thoát, thiếu quay lại | Dùng chung cách đóng cho bảy workspace: nút X, Đóng/Quay lại và Escape. Mở màn con tạm ẩn màn cha rồi khôi phục khi quay lại. Hỏi trước khi bỏ bản nháp. | PM → Hồ sơ thiết bị → Quay lại giữ nguyên lý do hoãn đang nhập. Escape → Tiếp tục nhập giữ nội dung. Đóng và bỏ nội dung dọn sạch cả modal lẫn `frappe.ui.open_dialogs`. Đã thử đóng SLA, điều phối, kỹ thuật viên và KPI. |
| F02 — Liên kết `/desk#Form/...` mở sai màn | Chuyển sang route Desk hiện hành qua `deskRouteUrl`. | Bấm yêu cầu từ SLA mở đúng `/desk/shd-request/t8vd655ufi`; tên hồ sơ trong `cur_frm` khớp. Không còn chuỗi route cũ trong `operations.js`, màn điều phối cũng không chứa liên kết kiểu cũ. |
| F03 — Lọc trạng thái SLA trả sai | Giá trị gửi server dùng `Received`, `Ready`, `Active`, `Restored`, `Accepted`; nhãn hiển thị bằng tiếng Việt. | Chọn **Đang xử lý** gửi `Active`, nhận 4 ca, phân trang báo **1–4 trên 4**. |
| F04 — Toolbar chật, mobile khó thao tác | Một nút chính theo loại hồ sơ/vai trò; các chức năng khác gom vào menu. Cột thao tác SLA giữ bên phải trên desktop. Ở màn hẹp, chuyển hàng thành thẻ, thêm nội dung yêu cầu và đặt thao tác dưới tiêu đề. Các bước kỹ thuật viên bấm được để cuộn tới phần tương ứng. | Toolbar danh sách yêu cầu nằm trong 1366 px. Ở 375 px, chiều rộng tài liệu cũng là 375 px, nút thao tác đầu tiên cao 36 px và nằm trọn trong màn hình. |
| F05 — Số thông báo đã đọc không đồng bộ | Server trả số chưa đọc toàn cục của đúng tài khoản và phát sự kiện riêng sau commit. Cập nhật bộ đếm Frappe cùng huy hiệu sidebar, đồng bộ qua realtime. | Đọc một mục: cả hai tab 14 → 13. Đọc tất cả: cả hai tab về 0 và ẩn badge. Đã khôi phục 14 thông báo demo về trạng thái ban đầu. Kiểm tra server từ chối đánh dấu thông báo của người khác. |
| F06 — Nhãn và chi tiết kỹ thuật lẫn trong luồng nghiệp vụ | Chuẩn hóa nhãn chính, trạng thái, ưu tiên, loại dịch vụ và thông báo thiếu dữ liệu. Giữ nguyên enum/payload server. Thu gọn JSON, công thức và thông tin kết nối; có menu mở lại chi tiết kỹ thuật. Dùng màu hành động chính `#1D4ED8`. | Gửi form phản hồi rỗng hiện **Vui lòng nhập: Nội dung phản hồi**. Form hiển thị **Đang xử lý / Cao / Sửa chữa**. JSON mặc định ẩn; menu kỹ thuật mở lại được. KPI phiên bản 2 tải đúng, chi tiết nguồn mặc định đóng, cảnh báo chưa kết nối kế toán vẫn hiển thị. |
| F07 — Hết thời lượng vẫn gợi ý ghi 0,25 giờ | Server chỉ bật ghi giờ khi còn lượt đã kết thúc có thời lượng chưa ghi. UI lọc cùng điều kiện, giới hạn giờ nhập theo thời lượng còn lại và bỏ giá trị mặc định 0,25 giờ. | Gói `ths5e3t34i`, lượt `esb1tsep3o` còn 0 giờ: hiện **Giờ công đã ghi đủ**, không có ô nhập hay nút ghi thêm. Server trả `can_log_time=false`. |

## Luồng sử dụng sau khi sửa

Hồ sơ SHD là màn chỉ xem. Dùng nút chính phía trên để vào workspace phù hợp; dùng **Chức năng** cho thao tác khác. Những thao tác thay đổi trạng thái vẫn đi qua command và kiểm tra quyền của server.

```mermaid
flowchart LR
  A[Yêu cầu / Hàng đợi SLA] --> B[Phân loại và tạo gói việc]
  B --> C[Lịch điều phối / Phân công]
  C --> D[Kỹ thuật viên: bắt đầu lượt]
  D --> E[Bằng chứng và vật tư]
  E --> F[Kết thúc lượt và ghi giờ]
  F --> G[Hoàn tất kỹ thuật]
  G --> H[Khách nghiệm thu / Đóng yêu cầu]
  I[Hồ sơ thiết bị / Kỳ bảo trì] --> C
  I --> J[Checklist và bất thường]
  J --> B
  H --> K[Báo cáo KPI theo kỳ]
```

Màn bảo trì, hồ sơ máy, điều phối và tác nghiệp có thể mở qua nhau. **Quay lại** trở về màn đã mở trước đó; không cần dùng nút Back của trình duyệt. Hoàn tất kỹ thuật và khách nghiệm thu vẫn là hai bước riêng. Hoàn thành bảo trì không tự đóng bất thường.

## Kiểm chứng và phạm vi

- Thao tác thật bằng `click`, `fill_form`, `fill`, `press_key` của MCP `chrome-devtools`; dùng DOM và ảnh để xác minh kết quả. Tài khoản kiểm thử gồm điều phối viên, kỹ thuật viên và kế toán.
- Viewport desktop 1366×768 và responsive 375×812. Ca 375 px là kiểm tra trình duyệt thu hẹp, không phải thiết bị điện thoại vật lý.
- `node --check operations.js`, Python compile cho hai file backend và `git diff --check` đều qua. So sánh với bản sao trước sửa xác nhận các bảng `links`, `actionsByType`, `selects` giữ nguyên định danh nghiệp vụ.
- [Kiểm tra backend](../../data/member2-browser-fixes-20261204/backend_checks.py) xác nhận receipt đọc một/tất cả, phạm vi sự kiện đúng tài khoản sau commit, từ chối đọc chéo tài khoản và trạng thái lượt đã ghi đủ. [Kết quả JSON](../../data/member2-browser-fixes-20261204/backend_checks.json) có `passed=true`; các thay đổi đọc thông báo trong kiểm tra backend được rollback.
- Main và demo trả HTTP 200 sau redirect; realtime kết nối thành công. Đã bổ sung hai tên miền localhost vào `/etc/hosts` của WSL để Node socket.io gọi được server. Chỉ khởi động lại web demo do tiến trình dùng `--noreload`.
- Không chạy lại runner tạo/xóa site hoặc các bộ chuẩn bị fixture trên dữ liệu đang dùng. Đợt này là regression cho bảy lỗi giao diện/luồng, không phải một lượt nghiệm thu nghiệp vụ đầy đủ hay benchmark tải mới.

Tệp thay đổi nghiệp vụ: `public/js/operations.js`, `alerts.py`, `service_queries.py`. Các tệp backend khác đã có thay đổi từ trước và không bị thay thế.

## Ảnh và dữ liệu kiểm thử

- [SLA desktop](../../data/member2-browser-fixes-20261204/sla-desktop-final.jpg)
- [SLA 375 px](../../data/member2-browser-fixes-20261204/sla-mobile.jpg)
- [Xác nhận bỏ bản nháp](../../data/member2-browser-fixes-20261204/discard-confirmation.jpg)
- [Kỹ thuật viên — giờ công đã ghi đủ](../../data/member2-browser-fixes-20261204/tech-fully-logged.jpg)
- [Báo cáo KPI](../../data/member2-browser-fixes-20261204/kpi.jpg)
- [Các ca xác minh trình duyệt](../../data/member2-browser-fixes-20261204/browser_verification.json)

## Giới hạn còn lại

Kết nối đối soát kế toán C04 và tài khoản vận hành cảnh báo tự động chưa được cấu hình đầy đủ; không coi chúng là đã hoàn tất chỉ vì UI tải được. Site demo vẫn dùng timezone `Asia/Kolkata`; đợt sửa này không đổi cách diễn giải dữ liệu thời gian cũ.

Lệnh lint `DESIGN.md` theo skill không chạy được vì chưa có `node_modules/@google/design.md`. Việc đối chiếu màu, bố cục và responsive được kiểm tra bằng source và Edge. Trong lúc kiểm thử có một lần công cụ chụp ảnh bị treo khi giả lập mobile, đã phục hồi riêng cửa sổ MCP; một lỗi tài nguyên trình duyệt `ERR_NO_BUFFER_SPACE` khi nạp hồ sơ KPI hết sau reload. Lần kiểm tra cuối của kế toán và kỹ thuật viên không có console error.
