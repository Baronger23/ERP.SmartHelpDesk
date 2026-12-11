# Console Orbit và browser acceptance

Status: Reference | Scope: React SaaS Console P2 trên Edge thật | Updated: 2026-12-09

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Console dùng Orbit theme/layout/sidebar/topbar, bốn component UI cần dùng, responsive navigation, light/dark, Lucide/motion và Recharts từ dữ liệu thật. Auth mẫu, mock data và bearer localStorage của template không được dùng. React nghiệp vụ Portal/Ops/Technician chưa triển khai. [Frontend contract/build](../frontend-integration.md) · [Source/license](../../../packages/ui/orbit-source.json).

## Môi trường và phương pháp

Browser thật là Edge đang mở của người dùng, không khởi chạy profile mới để tránh lỗi kết nối. MCP `list_pages` trước, giữ các tab cá nhân. Owner dùng phiên gốc; Admin và Tenant Admin có isolated browser contexts trong cùng Edge để đăng nhập đồng thời. Cửa sổ/browser của người dùng không bị restart. Các hộp thoại remote-debugging được tự bấm khi đã xác định đúng consent theo ủy quyền người dùng.

Official chrome-devtools MCP autoConnect bị timeout khi khởi tạo các target không liên quan. Dùng bản **copy tạm** chrome-devtools-mcp 1.15.0 với targetFilter chỉ attach P2 task domains/about:blank. Metadata before/after SHA ở evidence; package global và Orbit reference không sửa. Transport là stdio MCP qua bridge localhost riêng tư. Không thay network response/DOM để giả dữ liệu. Một probe CDP chỉ đọc initiator của request document tenant đã xác định để tìm native setup-wizard reload; UI actions/captures vẫn do MCP tools.

Snapshot giữ UID, tool log giữ RPC/page/source IDs, screenshot PNG thật cho mỗi bước. Không ghi password input vào tool-evidence arguments; không lấy screenshot khi đang điền secret. Raw MCP server logs có thể chứa credential được giữ ngoài Git. Test throttle/offline dùng network emulation thật trên tab, không mock API. UI34–37 yêu cầu window390 nhưng Edge minimum tạo viewport494. UI38 đo được390 nhưng capture còn loading nên giữ FAIL về dữ liệu. Lượt browser002 chờ data loaded rồi kiểm viewport390/không overflow, closed aria, inert và focus bằng evaluate assertion thật.

Run [browser001](../../evidence/runs/2026-12-09-p2-browser-001/result.json) giữ nguyên **46 PASS, 5 FAIL** lịch sử (UI02/13/21/36/38). UI36 phát hiện bug aria-expanded/focus Escape; sửa `App.tsx` và callback sidebar rồi build lại, [browser002](../../evidence/runs/2026-12-09-p2-browser-002/result.json) **6/6 PASS**, gồm focus wrap và restore sau inert. Disposition ở [acceptance](acceptance.md); không replay completed case chỉ để thêm ảnh hay xóa FAIL. Current flow gồm đăng ký → confirm → native provision → Ready/Pending → manual activation → Desk/Company → suspend/resume/session revoke → mobile/theme/keyboard → loading/error/empty/scope/worker denial/logout.

## Luồng minh họa

Owner gửi doanh nghiệp mới, backend xác nhận Requested; Admin xác nhận, worker thực cài site/database riêng. Ready/Pending vẫn chưa có quyền truy cập ERP.

![Registration thật](../../evidence/runs/2026-12-09-p2-browser-001/ui-06-request-accepted.png)

![Ready chờ kích hoạt](../../evidence/runs/2026-12-09-p2-browser-001/ui-14-owner-ready-pending.png)

Admin xác nhận activation trong synthetic test với audit; agent đóng vai Platform Admin, không tuyên bố người dùng đã xác nhận thanh toán. Workspace link chỉ xuất sau backend completed.

![Tenant Active](../../evidence/runs/2026-12-09-p2-browser-001/ui-19-owner-active.png)

Tenant Admin dùng credential khác CP. Native Company chỉ có Hung Phat; Desk/realtime đã hoạt động sau native setup correction.

![Native Company](../../evidence/runs/2026-12-09-p2-browser-001/ui-23-native-company-isolation.png)

Sau suspend ERP bị chặn; sau resume phiên cũ phải login lại.

![ERP bị chặn](../../evidence/runs/2026-12-09-p2-browser-001/ui-28-erp-denied-when-suspended.png)

![Phiên ERP cũ bị thu hồi](../../evidence/runs/2026-12-09-p2-browser-001/ui-33-erp-session-revoked.png)

Owner mobile, empty/error states đều đọc từ backend/session thực.

![Mobile 390px đã tải dữ liệu](../../evidence/runs/2026-12-09-p2-browser-002/ui-01-mobile-390-ready.png)

![Empty Owner](../../evidence/runs/2026-12-09-p2-browser-001/ui-45-empty-owner.png)

## Toàn bộ bước và artifact

Danh mục dưới được sinh từ raw `result.json`, không thay expected/actual lịch sử. Mỗi snapshot chứa ID nguồn, ảnh chụp và mô tả nghiệp vụ ở cùng run. Accessibility kiểm ở mức responsive, labelled controls, keyboard/Escape, focus và state; chưa chứng nhận WCAG đầy đủ hoặc screen reader audit.

| Bước | Kết quả | Mục đích nghiệp vụ | Artifacts |
|---|---|---|---|
| ui-01-console-login | PASS | Mở Console thực trên host Control Plane; hiển thị form đăng nhập Frappe và branding Smart HelpDesk. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-01-console-login.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-01-console-login.png) |
| ui-02-owner-tenants | FAIL | Tenant Owner đăng nhập bằng session Frappe và xem danh sách doanh nghiệp trong phạm vi của mình. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-02-owner-tenants.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-02-owner-tenants.png) |
| ui-03-owner-session-ready | PASS | Chờ đăng nhập được backend xác nhận; trên desktop hiển thị vai trò Tenant Owner và danh sách scoped. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-03-owner-session-ready.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-03-owner-session-ready.png) |
| ui-04-registration-form | PASS | Mở form đăng ký doanh nghiệp; chỉ có tên/mã và một sản phẩm M01–M10. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-04-registration-form.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-04-registration-form.png) |
| ui-05-registration-intent | PASS | Điền tên/mã doanh nghiệp tổng hợp, không có giá hoặc lựa chọn tier. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-05-registration-intent.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-05-registration-intent.png) |
| ui-06-request-accepted | PASS | Backend xác nhận yêu cầu ở trạng thái chờ; Owner chưa có quyền kích hoạt hoặc đường dẫn ERP. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-06-request-accepted.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-06-request-accepted.png) |
| ui-07-admin-separate-login | PASS | Mở phiên trình duyệt riêng trong chính Edge cho Platform Admin, đồng thời giữ phiên Owner. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-07-admin-separate-login.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-07-admin-separate-login.png) |
| ui-08-admin-session | PASS | Platform Admin đăng nhập trong phiên riêng, có màn hình quản trị; Owner vẫn đăng nhập trên tab 1. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-08-admin-session.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-08-admin-session.png) |
| ui-09-admin-review | PASS | Platform Admin xem doanh nghiệp do Owner đăng ký và được backend cấp action xác nhận khởi tạo. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-09-admin-review.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-09-admin-review.png) |
| ui-10-admin-deep-refresh | PASS | Refresh trực tiếp đường dẫn chi tiết sau build mới; session và SPA fallback hoạt động. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-10-admin-deep-refresh.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-10-admin-deep-refresh.png) |
| ui-11-admin-confirmation-form | PASS | Admin phải nhập lý do trước khi xác nhận provisioning; action chưa chạy khi mới mở form. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-11-admin-confirmation-form.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-11-admin-confirmation-form.png) |
| ui-12-admin-reason | PASS | Ghi lý do xác nhận có audit trước khi gửi yêu cầu khởi tạo. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-12-admin-reason.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-12-admin-reason.png) |
| ui-13-provisioning-accepted | FAIL | API xác nhận tiếp nhận; Console báo đang xử lý và tự poll thay vì báo đã Active. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-13-provisioning-accepted.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-13-provisioning-accepted.png) |
| ui-14-owner-ready-pending | PASS | Owner quan sát cập nhật tự động: provisioning hoàn tất, vẫn Pending và chưa có link ERP. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-14-owner-ready-pending.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-14-owner-ready-pending.png) |
| ui-15-admin-ready-pending | PASS | Admin thấy site Ready và action kích hoạt riêng sau provisioning; không tự cấp quyền sử dụng. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-15-admin-ready-pending.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-15-admin-ready-pending.png) |
| ui-16-license-review | PASS | Mở xác nhận kích hoạt riêng; thời hạn/tham chiếu là tùy chọn chưa có mặc định thương mại. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-16-license-review.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-16-license-review.png) |
| ui-17-license-intent | PASS | Ghi xác nhận phi thương mại cho ca tổng hợp; không tạo price, trial hoặc payment giả. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-17-license-intent.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-17-license-intent.png) |
| ui-18-admin-active | PASS | Chỉ khi operation activation được backend hoàn tất mới hiện link ERP và trạng thái Active. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-18-admin-active.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-18-admin-active.png) |
| ui-19-owner-active | PASS | Owner ở phiên độc lập tự thấy activation và link ERP, không có controls quản trị platform. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-19-owner-active.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-19-owner-active.png) |
| ui-20-tenant-native-login | PASS | Tenant Owner mở workspace đã Active; ERP yêu cầu đăng nhập riêng. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-20-tenant-native-login.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-20-tenant-native-login.png) |
| ui-21-tenant-native-desk | FAIL | Tenant Admin đăng nhập bằng credential riêng của site mới và mở ERPNext Desk. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-21-tenant-native-desk.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-21-tenant-native-desk.png) |
| ui-22-native-desk-ready | PASS | Sau native setup completion, Tenant Admin thấy Desktop, Smart Helpdesk và các workspace ERP. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-22-native-desk-ready.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-22-native-desk-ready.png) |
| ui-23-native-company-isolation | PASS | Danh sách Company trong tenant mới chỉ có doanh nghiệp đã đăng ký. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-23-native-company-isolation.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-23-native-company-isolation.png) |
| ui-24-suspend-review | PASS | Platform Admin mở xác nhận tạm ngưng và cần ghi lý do. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-24-suspend-review.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-24-suspend-review.png) |
| ui-25-suspend-intent | PASS | Admin ghi lý do tạm ngưng trước khi gửi. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-25-suspend-intent.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-25-suspend-intent.png) |
| ui-26-admin-suspended | PASS | Tạm ngưng đã hoàn tất; backend cho phép Tiếp tục cung cấp. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-26-admin-suspended.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-26-admin-suspended.png) |
| ui-27-owner-suspended | PASS | Owner thấy tạm ngưng; workspace URL được rút. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-27-owner-suspended.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-27-owner-suspended.png) |
| ui-28-erp-denied-when-suspended | PASS | Phiên ERP cũ bị chặn sau suspend. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-28-erp-denied-when-suspended.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-28-erp-denied-when-suspended.png) |
| ui-29-resume-review | PASS | Admin mở form tiếp tục cung cấp sau kiểm tra. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-29-resume-review.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-29-resume-review.png) |
| ui-30-resume-intent | PASS | Admin ghi lý do phục hồi trước khi gửi, không xác lập giá hoặc kỳ hạn. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-30-resume-intent.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-30-resume-intent.png) |
| ui-31-admin-resumed | PASS | Backend đã xác nhận resume và workspace URL được cấp lại. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-31-admin-resumed.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-31-admin-resumed.png) |
| ui-32-owner-resumed | PASS | Owner nhận trạng thái Active tự động và URL đúng tenant. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-32-owner-resumed.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-32-owner-resumed.png) |
| ui-33-erp-session-revoked | PASS | Sau resume, phiên ERP trước suspend phải đăng nhập lại. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-33-erp-session-revoked.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-33-erp-session-revoked.png) |
| ui-34-owner-mobile-dark | PASS | Owner đọc trạng thái và mở workspace trên màn hình 390px. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-34-owner-mobile-dark.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-34-owner-mobile-dark.png) |
| ui-35-mobile-navigation | PASS | Drawer mobile mở và điều hướng Owner trong đúng role. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-35-mobile-navigation.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-35-mobile-navigation.png) |
| ui-36-keyboard-escape | FAIL | Escape đóng drawer và trả focus về nút điều hướng. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-36-keyboard-escape.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-36-keyboard-escape.png) |
| ui-37-mobile-light | PASS | Chuyển theme sáng giữ nguyên dữ liệu thực. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-37-mobile-light.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-37-mobile-light.png) |
| ui-38-emulated-390-light | FAIL | Emulation viewport thật 390px, sau khi phát hiện cửa sổ Edge có minimum width 494px. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-38-emulated-390-light.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-38-emulated-390-light.png) |
| ui-39-real-network-loading | PASS | Chuyển tới danh sách với mạng Slow 3G để quan sát loading thật, không dùng mock. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-39-real-network-loading.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-39-real-network-loading.png) |
| ui-40-owner-mobile-list | PASS | Sau response thật, Owner thấy danh sách theo membership. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-40-owner-mobile-list.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-40-owner-mobile-list.png) |
| ui-41-network-error | PASS | Mất mạng thật trên tab: hiển thị lỗi, không báo thao tác thành công. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-41-network-error.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-41-network-error.png) |
| ui-42-network-recovered | PASS | Mạng phục hồi, danh sách được tải lại từ backend. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-42-network-recovered.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-42-network-recovered.png) |
| ui-43-owner-logout | PASS | CP logout quay về login, không còn dữ liệu tenant. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-43-owner-logout.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-43-owner-logout.png) |
| ui-44-back-after-logout | PASS | Back không mở lại dữ liệu trước logout. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-44-back-after-logout.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-44-back-after-logout.png) |
| ui-45-empty-owner | PASS | Owner chưa có membership nhìn thấy empty state thật và CTA đăng ký. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-45-empty-owner.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-45-empty-owner.png) |
| ui-46-owner-scope-denial | PASS | Owner không có membership không đọc được tenant bằng URL sâu. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-46-owner-scope-denial.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-46-owner-scope-denial.png) |
| ui-47-empty-owner-logout | PASS | Kết thúc account empty trước khi kiểm tài khoản không có quyền Console. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-47-empty-owner-logout.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-47-empty-owner-logout.png) |
| ui-48-worker-console-denied | PASS | Service worker account không có Admin/Owner capability bị chặn cả UI. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-48-worker-console-denied.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-48-worker-console-denied.png) |
| ui-49-worker-logout | PASS | Tài khoản bị chặn vẫn có thể đăng xuất an toàn. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-49-worker-logout.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-49-worker-logout.png) |
| ui-50-owner-restored-desktop | PASS | Trở lại Owner thật ở desktop sau các ca negative; dữ liệu tải từ backend. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-50-owner-restored-desktop.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-50-owner-restored-desktop.png) |
| ui-51-native-relogin-after-resume | PASS | Tenant Admin đăng nhập lại sau revoke và thấy Company đúng site. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-001/ui-51-native-relogin-after-resume.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-001/ui-51-native-relogin-after-resume.png) |

## Follow-up trên bundle cuối

| Bước browser002 | Kết quả | Nội dung | Artifacts |
|---|---|---|---|
| ui-01-mobile-390-ready | PASS | 390px sau data loaded; aria đóng đúng và không có auth localStorage. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-002/ui-01-mobile-390-ready.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-002/ui-01-mobile-390-ready.png) |
| ui-02-drawer-open | PASS | Drawer mở, focus ở navigation và nội dung nền inert. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-002/ui-02-drawer-open.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-002/ui-02-drawer-open.png) |
| ui-03-keyboard-wrap | PASS | Shift+Tab từ link đầu quay về link cuối trong drawer. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-002/ui-03-keyboard-wrap.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-002/ui-03-keyboard-wrap.png) |
| ui-04-escape-focus-restored | PASS | Tab vòng về đầu, Escape đóng drawer và focus trả về toggle sau commit. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-002/ui-04-escape-focus-restored.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-002/ui-04-escape-focus-restored.png) |
| ui-05-mobile-dark | PASS | Theme tối trên viewport390 giữ dữ liệu backend thật. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-002/ui-05-mobile-dark.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-002/ui-05-mobile-dark.png) |
| ui-06-desktop-ready | PASS | Trở về desktop trên bundle cuối sau sửa accessibility. | [snapshot](../../evidence/runs/2026-12-09-p2-browser-002/ui-06-desktop-ready.txt), [ảnh](../../evidence/runs/2026-12-09-p2-browser-002/ui-06-desktop-ready.png) |
