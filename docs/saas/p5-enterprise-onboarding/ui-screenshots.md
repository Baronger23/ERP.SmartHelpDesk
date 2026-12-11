# Bằng chứng giao diện P5

Status: Reference | Scope: real existing Edge, synthetic backend | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Nguồn duy nhất là [browser001 result](../../evidence/runs/2026-12-10-p5-browser-001/result.json), [steps](../../evidence/runs/2026-12-10-p5-browser-001/steps.json), snapshots/screenshots cùng run. Raw26PASS/5FAIL được giữ; bảng dưới chọn đúng bước có ảnh thật, không dựng ảnh hoặc chạy lại giao dịch để bổ sung. Run exploratory có source/bundle start/end, nhưng đã sửa source trong lúc xử lý lỗi nên không tuyên bố một frozen build cho cả run.

| Bước/actor | Mục đích và actual | Ảnh thật |
|---|---|---|
|03–04 Applicant | Form thông tin doanh nghiệp, email gắn identity, contact/slug/needs; không pricing/payment | [Form trước submit](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/04-application-filled.png) |
|05b Applicant | Double-click request cho một hồ sơ, chờ xét duyệt, chưa URL/tự activate | [Pending](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/05b-review-pending-ready.png) |
|07 Admin | Search slug + pending filter backend trả đúng Alpha | [List](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/07-admin-search-filter.png) |
|08–09 Admin | Đọc contact, approve/reject controls, reason confirmation đúng company/slug | [Confirm](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/09-approval-confirmation.png) |
|10–11 Admin/Owner | Review Verified và durable job progress; không gọi activate thủ công | [Progress](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/11-owner-progress.png) |
|12 Owner | Auto Active, ngày kích hoạt, Desk/Ops/Tech/Portal links, không expiry/payment | [Active](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/12-active-open-ended.png) |
|13 Owner | Native Set Password tại tenant origin; key trong snapshot được redacted; không chụp mật khẩu đã nhập | [Native setup](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/13-native-account-setup.png) |
|14b Tenant Admin | Thiết lập mật khẩu thật rồi native Desk, user/company đúng; ảnh qua reconnect MCP vào cùng Edge | [Desk](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/14b-native-desk-background.png) |
|18 Tenant Admin | Đăng nhập mới vào Operations bằng mật khẩu vừa đặt | [Operations](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/18-owner-operations.png) |
|20 Technician | Technician surface đúng company, không seed job giả khi chưa có assigned work | [Technician](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/20-technician-surface.png) |
|24–26 Customer | Scope/site/equipment thật → confirmation → một Request dù double-click | [Confirmation](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/25-customer-confirmation.png), [Result](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/26-customer-request-created.png) |
|27 Tenant Admin | Suspend/resume đã revoke SID cũ, refresh yêu cầu login | [Session](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/27-session-revoked-after-suspend.png) |
|28b Tenant Admin | Sau native hook publication, hard-refresh deep Ops đọc cùng Request amm6qn8dcp | [Same request](../../evidence/runs/2026-12-10-p5-browser-001/screenshots/28b-operations-deep-link-fixed.png) |

02b/05 chụp trước dữ liệu/navigation hoàn tất; bước02c/05b giữ ảnh sau load.22/23 dùng oracle nhãn sai (thực tế là Tạo yêu cầu và Hiện tượng / nội dung cần hỗ trợ), snapshot gốc vẫn giữ.28 là lỗi404 thật do stale native route cache; fix có source/postcondition và fresh native/HTTP regression, không đổi rawFAIL. Bước14 gốc có snapshot nhưng screenshot treo, [interrupted capture](../../evidence/runs/2026-12-10-p5-browser-001/interrupted-capture.json) ghi giới hạn;14b là read-only capture reconnect, không replay password mutation.

Theo yêu cầu browser mới, đã sửa global AGENTS/skill và helper để dùng tab nền/bringToFront=false, đóng chỉ auxiliary task tabs, dùng tuần tự tài khoản trong tab hiện có. Không tự foreground, maximize hoặc restart Edge. Lần kiểm cuối MCP trả `Network.enable timed out` sau bounded reconnect; final terminal-failure/retry/archive kiểm HTTPS/native, không nhận là browser evidence. Luồng browser Alpha từ đăng ký→review→auto provision→native password→login đã có trước lỗi kết nối này.
