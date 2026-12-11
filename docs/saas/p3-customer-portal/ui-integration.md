# Portal UI and browser evidence

Status: Reference | Scope: real Edge P3 integration | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Screens implemented: native-session login/role denial, scoped dashboard, paginated requests/intake/detail, public event timeline, current quotes/approve/reject, authorized acceptance, equipment directory/detail/history, completed service history, private file download and own account. Orbit supplies dark/light theme, responsive navigation, mobile drawer with explicit close/inert/focus trap/Escape/restoration, loading/empty/errors and native confirmation dialogs. Staff operations remain in Desk.

The user's existing visible Edge is controlled through chrome-devtools. Official autoConnect timed out; the private task-scoped MCP copy already used for P2 was reused, filtered to SHD task hosts/about:blank. No personal tabs/profiles were closed/restarted. Staff uses a separate context for simultaneous authentication. UIDs/tool event IDs, expected/actual results, explanations and source IDs are in each run's steps.json. Screenshots are actual MCP captures, not fabricated UI. Password entry has no screenshot; a capture guard rejects filled secret fields. Task tabs are foregrounded before capture because Chromium can defer rendering in background tabs.

## Final bundle core journey

[Core002 result](../../evidence/runs/2026-12-10-p3-core-002/result.json):32/32 PASS. [Source/bundle manifests](../../evidence/runs/2026-12-10-p3-core-002/source-manifest-end.json) exactly match start through the journey; final entry `/assets/smart_helpdesk/portal/assets/index-CumMwgbq.js`. Request `qqfos43but`, Work Order `rl2c1mldi0`, Estimate `s5sncehbbd`, Visit `stmg4dj91n`. [Final smoke](../../evidence/runs/2026-12-10-p3-smoke-003/result.json) independently finds exactly one Accepted request for the double-click subject through the real Customer session. A private credential-file ACL preflight error before the accept stage was repaired and recorded in runner-events.json; no command was replayed and source/bundle remained unchanged.

![Khách nhập yêu cầu với dữ liệu thiết bị thật](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-03-intake-filled.png)

![Nhân viên phân loại và nhận SLA trong Desk](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-09-triaged.png)

![Khách xác nhận đúng dự toánVND](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-17-approve-confirm.png)

![Desk xác nhận hoàn tất kỹ thuật](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-27-restored.png)

![Khách nghiệm thu và theo dõi timeline thật](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-30-accepted.png)

| Bước | Ý nghĩa nghiệp vụ | Kết quả / ảnh |
|---|---|---|
| core-01-login | Khách mở Portal Beta đúng canonical host trước đăng nhập. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-01-login.png) |
| core-02-dashboard | Khách thấy dashboard thật của Beta, độc lập tenant Alpha. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-02-dashboard.png) |
| core-03-intake-filled | Khách chọn thiết bị Beta và kiểm nội dung trong giới hạn schema140 ký tự. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-03-intake-filled.png) |
| core-04-intake-confirm | Khách xác nhận gửi yêu cầu; tiếp theo dùng double-click thật để kiểm busy guard. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-04-intake-confirm.png) |
| core-05-received | Double-click chỉ đưa tới một mã yêu cầu; timeline dùng sự kiện backend. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-05-received.png) |
| core-06-staff-login | Nhân viên đăng nhập Desk trong context riêng, không proxy quyền cho khách. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-06-staff-login.png) |
| core-07-native-request | Desk nhận đúng yêu cầu khách vừa tạo trên React. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-07-native-request.png) |
| core-08-triage-filled | Nhân viên xác nhận hợp đồng, mức ưu tiên và người phụ trách trước ghi. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-08-triage-filled.png) |
| core-09-triaged | Backend tính SLA và phân loại bằng command hiện tại. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-09-triaged.png) |
| core-10-response-filled | Nhân viên ghi nội dung phản hồi cùng thời gian thực lấy từ server. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-10-response-filled.png) |
| core-11-response-recorded | Lần phản hồi đầu tiên được lưu vào hồ sơ. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-11-response-recorded.png) |
| core-12-package-filled | Nhân viên lập gói bắt buộc cho nguồn incident của yêu cầu. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-12-package-filled.png) |
| core-13-package-created | Desk tạo đúng Work Order Planned và giữ nguồn. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-13-package-created.png) |
| core-14-quote-filled | Nhân viên lập125.000 VND cho một dịch vụ và thời hạn tương lai. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-14-quote-filled.png) |
| core-15-quote-created | Dự toán chờ duyệt thật được tạo trong Desk. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-15-quote-created.png) |
| core-16-customer-quote | Khách nhận đúng dự toán, giá bán và capability server. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-16-customer-quote.png) |
| core-17-approve-confirm | Khách xác nhận nội dung và số tiền trước quyết định có binding hash. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-17-approve-confirm.png) |
| core-18-approved | Duyệt thành công và timeline ghi sự kiện thật. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-18-approved.png) |
| core-19-desk-approved | Desk đọc cùng quyết định do khách ghi qua React. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-19-desk-approved.png) |
| core-20-assignment-filled | Lịch synthetic riêng không trùng; KTV có đúng kỹ năng và availability. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-20-assignment-filled.png) |
| core-21-assigned | Phân công giữ kiểm revision và kiểm lịch native. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-21-assigned.png) |
| core-22-start-filled | KTV bắt đầu lượt sau approval/material checks; thời điểm là server clock thật. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-22-start-filled.png) |
| core-23-visit-started | Backend tạo lượt thực hiện thật. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-23-visit-started.png) |
| core-24-finish-filled | KTV ghi kết quả và bằng chứng trước khi hoàn tất lượt. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-24-finish-filled.png) |
| core-25-visit-completed | Lượt hoàn tất trước xác nhận khôi phục. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-25-visit-completed.png) |
| core-26-restore-filled | KTV kiểm tiêu chí và số đo trước khi khôi phục. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-26-restore-filled.png) |
| core-27-restored | Work Order hoàn tất kỹ thuật qua command và projection thực. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-27-restored.png) |
| core-28-customer-restored | Khách nhận tiến độ kỹ thuật và hành động nghiệm thu đúng quyền. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-28-customer-restored.png) |
| core-29-accept-confirm | Khách ghi bằng chứng và xác nhận nghiệm thu. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-29-accept-confirm.png) |
| core-30-accepted | Backend ghi acceptance; Portal tải lại trạng thái và timeline. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-30-accepted.png) |
| core-31-desk-accepted | Desk đọc cùng kết quả nghiệm thu của khách. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-31-desk-accepted.png) |
| core-32-history | Hồ sơ đã nghiệm thu nằm trong lịch sử dịch vụ scoped. | [PASS](../../evidence/runs/2026-12-10-p3-core-002/screenshots/core-32-history.png) |

## Responsive, boundaries and fault flows

Each link below opens the screenshot captured at that actual step; the run's result/steps/snapshot records provide expected/actual checks and source IDs. Historical failed assertions remain FAIL, with dispositions in [regression](regression.md). Browser003 predates the final subject/recovery-only changes; Core002 verifies the final product path. Browser004 supplies the data-ready desktop follow-up. No completed historical case was replayed just to invent a missing image.

| Run / step | Business purpose | Actual / screenshot |
|---|---|---|
| browser-003 / ux-01-mobile-list | Khách đọc danh sách thật trên viewport 390px, không tràn ngang và drawer đóng đúng aria. | [PASS](../../evidence/runs/2026-12-10-p3-browser-003/screenshots/ux-01-mobile-list.png) |
| browser-003 / ux-02-drawer-open | Drawer mở, focus vào nút đóng và nội dung phía sau không thể tương tác. | [PASS](../../evidence/runs/2026-12-10-p3-browser-003/screenshots/ux-02-drawer-open.png) |
| browser-003 / ux-03-focus-wrap | Shift+Tab vòng từ phần tử đầu sang link cuối trong drawer. | [PASS](../../evidence/runs/2026-12-10-p3-browser-003/screenshots/ux-03-focus-wrap.png) |
| browser-003 / ux-04-escape-restores-focus | Escape đóng drawer và trả focus về toggle sau khi bỏ inert. | [PASS](../../evidence/runs/2026-12-10-p3-browser-003/screenshots/ux-04-escape-restores-focus.png) |
| browser-003 / ux-05-mobile-light | Chuyển theme sáng trên 390px giữ nguyên dữ liệu thực. | [PASS](../../evidence/runs/2026-12-10-p3-browser-003/screenshots/ux-05-mobile-light.png) |
| browser-003 / ux-06-tablet | Danh sách và điều hướng thích ứng tablet. | [PASS](../../evidence/runs/2026-12-10-p3-browser-003/screenshots/ux-06-tablet.png) |
| browser-003 / ux-07-desktop-light | Trở lại desktop, sidebar và danh sách giữ trạng thái cùng dữ liệu. | [FAIL](../../evidence/runs/2026-12-10-p3-browser-003/screenshots/ux-07-desktop-light.png) |
| browser-004 / ux-08-desktop-ready | Sau khi viewport chuyển từ mobile và tải lại, danh sách desktop đã nhận dữ liệu thật. | [PASS](../../evidence/runs/2026-12-10-p3-browser-004/screenshots/ux-08-desktop-ready.png) |
| browser-004 / ux-09-equipment-directory | Khách chỉ thấy thiết bị A thuộc scope; không có thiết bị B. | [PASS](../../evidence/runs/2026-12-10-p3-browser-004/screenshots/ux-09-equipment-directory.png) |
| browser-004 / ux-10-equipment-detail | Thông tin serial/địa điểm và lịch sử yêu cầu gắn đúng thiết bị A. | [PASS](../../evidence/runs/2026-12-10-p3-browser-004/screenshots/ux-10-equipment-detail.png) |
| browser-004 / ux-11-account | Khách chỉ xem thông tin tài khoản của chính mình và múi giờ site. | [PASS](../../evidence/runs/2026-12-10-p3-browser-004/screenshots/ux-11-account.png) |
| browser-005 / ux-12-private-file | Khách xem tệp private thuộc yêu cầu A; link tải giữ nguyên quyền native. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-12-private-file.png) |
| browser-005 / ux-13-download-action | Khách bấm tải tệp bằng native URL, Portal vẫn giữ hồ sơ. Nội dung/hash được kiểm độc lập qua HTTPS. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-13-download-action.png) |
| browser-005 / ux-14-page-one | Trang đầu có tối đa20 hồ sơ thuộc đúng phạm vi. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-14-page-one.png) |
| browser-005 / ux-15-page-two | Trang sau không lặp mã và URL giữ số trang. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-15-page-two.png) |
| browser-005 / ux-16-page-two-detail | Mở hồ sơ từ trang hai qua API có scope. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-16-page-two-detail.png) |
| browser-005 / ux-17-back-keeps-page | Back giữ đúng trang hai và tập mã. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-17-back-keeps-page.png) |
| browser-005 / ux-18-refresh-keeps-page | Refresh route sâu giữ số trang và dữ liệu scoped. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-18-refresh-keeps-page.png) |
| browser-005 / ux-19-forward-detail | Forward mở lại đúng hồ sơ đã chọn, dữ liệu vẫn phải qua API scoped. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-19-forward-detail.png) |
| browser-005 / ux-20-forbidden-detail | Đường dẫn biết trước của customer B bị backend chặn, không hiển thị dữ liệu cũ. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-20-forbidden-detail.png) |
| browser-005 / ux-21-slow-network-loading | Mạng Slow3G thật làm query chậm; danh sách chuyển sang skeleton thay vì giữ dữ liệu như thể đã tải xong. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-21-slow-network-loading.png) |
| browser-005 / ux-22-slow-network-ready | Khi phản hồi thật tới, danh sách hiển thị lại các hồ sơ scoped. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-22-slow-network-ready.png) |
| browser-005 / ux-23-offline-error | Mất mạng thật: UI báo chưa xác nhận kết quả và có nút thử lại, không giả thành công. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-23-offline-error.png) |
| browser-005 / ux-24-online-retry | Mạng khôi phục; retry đọc lại dữ liệu thật thành công. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-24-online-retry.png) |
| browser-005 / ux-25-query-cannot-select-tenant | Query tenant do người dùng nhập không thay tenant lấy từ canonical hostname. | [PASS](../../evidence/runs/2026-12-10-p3-browser-005/screenshots/ux-25-query-cannot-select-tenant.png) |
| browser-006 / ux26-old-quote-confirm | Khách đang giữ dự toán cũ khi nhân viên chuẩn bị công bố phiên bản mới. | [FAIL](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux26-old-quote-confirm.png) |
| browser-006 / ux27-stale-denied | Backend từ chối binding cũ; không ghi quyết định nhầm dự toán. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux27-stale-denied.png) |
| browser-006 / ux28-reject-confirm | Khách xác nhận từ chối đúng phiên bản180.000VND hiện tại. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux28-reject-confirm.png) |
| browser-006 / ux29-reject-recorded | Quyết định từ chối được lưu và projection cập nhật. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux29-reject-recorded.png) |
| browser-006 / ux30-viewer-dashboard | Tài khoản viewer nhận danh sách đúng quyền. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux30-viewer-dashboard.png) |
| browser-006 / ux31-viewer-readonly | Người chỉ xem đọc hồ sơ; không có nút quyết định hoặc nghiệm thu. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux31-viewer-readonly.png) |
| browser-006 / ux30-empty-dashboard | Tài khoản empty nhận danh sách đúng quyền. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux30-empty-dashboard.png) |
| browser-006 / ux32-empty-intake | Tài khoản chưa có grant thấy empty state và không chọn được địa điểm. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux32-empty-intake.png) |
| browser-006 / ux33-session-expired | Phiên bị thu hồi ở server; lần đọc tiếp theo xóa nội dung và yêu cầu đăng nhập. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux33-session-expired.png) |
| browser-006 / ux34-expiry-back-private | Back sau khi hết phiên không phục hồi dữ liệu khách. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux34-expiry-back-private.png) |
| browser-006 / ux35-two-tabs-before | Hai tab cùng origin đang đọc cùng phiênApproverA. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux35-two-tabs-before.png) |
| browser-006 / ux36-broadcast-logout | Đăng xuất ở tab1 xóa dữ liệu ở tab2 qua thay đổi định danh cùng origin. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux36-broadcast-logout.png) |
| browser-006 / ux37-switch-user-isolated | Đăng nhập kháchB ở tab1 tự chuyển tab2 sang dashboardB; không còn hồ sơA. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux37-switch-user-isolated.png) |
| browser-006 / ux38-required-subject | Nội dung trống giữ nút gửi disabled; giới hạn140 ký tự lấy từ metadata. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux38-required-subject.png) |
| browser-006 / ux39-restore-approver | Khôi phục phiên demoApproverA sau kiểm thử đổi tài khoản. | [PASS](../../evidence/runs/2026-12-10-p3-browser-006/screenshots/ux39-restore-approver.png) |
| recovery-001 / recovery01-unknown | Fixture chỉ đặt opaque key/time/hash; backend thật trảUnknown, không coi là cancelled. Không mock session/API/response. | [PASS](../../evidence/runs/2026-12-10-p3-recovery-001/screenshots/recovery01-unknown.png) |
| recovery-001 / recovery02-logout-retains-key | Logout xóa dữ liệu phiên nhưng giữ khóa chưa biết kết quả để tra sau đăng nhập. | [PASS](../../evidence/runs/2026-12-10-p3-recovery-001/screenshots/recovery02-logout-retains-key.png) |
| recovery-001 / recovery03-other-actor-hidden | KháchB không được xem hoặc xóa receipt củaA. | [PASS](../../evidence/runs/2026-12-10-p3-recovery-001/screenshots/recovery03-other-actor-hidden.png) |
| recovery-001 / recovery04-owner-return | A đăng nhập lại vẫn giữ cùng unresolved key; không sinh lệnh mới. | [PASS](../../evidence/runs/2026-12-10-p3-recovery-001/screenshots/recovery04-owner-return.png) |
| recovery-001 / recovery05-applied-receipt | Tra receipt thật đưa khách về đúng hồ sơ, xóa opaque metadata đã giải quyết. | [PASS](../../evidence/runs/2026-12-10-p3-recovery-001/screenshots/recovery05-applied-receipt.png) |
| recovery-001 / recovery06-refresh-no-duplicate | Refresh chỉ đọc lại hồ sơ đã nhận, không gửi lệnh tạo khác. | [PASS](../../evidence/runs/2026-12-10-p3-recovery-001/screenshots/recovery06-refresh-no-duplicate.png) |
| continuity-001 / continuity01-console-owner-list | SaaS Console P2 vẫn dùng phiênOwner riêng, hiển thị danh sách thật sau buildroot. | [PASS](../../evidence/runs/2026-12-10-p3-continuity-001/screenshots/continuity01-console-owner-list.png) |
| continuity-001 / continuity02-console-tenant-detail | ConsoleOwner đọc tenantBeta và linkDesk thật; realmControl vẫn độc lập. | [PASS](../../evidence/runs/2026-12-10-p3-continuity-001/screenshots/continuity02-console-tenant-detail.png) |

![390px light theme](../../evidence/runs/2026-12-10-p3-browser-003/screenshots/ux-05-mobile-light.png)

Browser003:390px/no horizontal overflow, drawer/aria/inert, Tab/ShiftTab/Escape/focus restoration, light/dark, tablet; desktop loading assertion retained FAIL and Browser004 correct data-ready state PASS. Browser005: native private download link/click, real HTTPS hash in HTTP/final smoke, page20/paging/back/forward/refresh,403 detail/no previous data, real Slow3G loading and offline/online retry, query tenant selector ignored. OS download save location was not inspected.

Browser006: real stale quote while confirmation open, current quote rejection, viewer no decisions, empty scope, real session invalidation and back, same-origin multi-tab logout/account switch, required subject140. One exact-amount text expectation170000 vs170000.0 is retained FAIL; subsequent actual stale denial/current rejection pass.

Recovery001 seeds only opaque pending-key metadata as a deliberate client-state fixture, not an auth/API mock. Backend truly returns Unknown; logout and B login preserve A's unresolved key without exposing it. A returns; a real Customer command uses that same key/time/payload and is replayed unchanged, then the browser resolves the real Applied receipt and refreshes without another write. [Wire-loss001](../../evidence/runs/2026-12-10-p3-wire-loss-001/result.json) separately discards the application response on a real TLS connection after an independently observed commit, then retries to one record. No claim of a browser-level packet-drop emulator is made.

Core001 earlier bundle32PASS is retained; final acceptance uses Core002. Exploratory Browser001 was BLOCKED on screenshot path and Browser002 had two assertion faults; neither is rewritten or silently counted as all-PASS. Source changes, test harness corrections and provenance limits are explained in the regression mapping.
