# Nghiệm thu đăng nhập và ứng dụng theo vai trò

Status: Active | Scope: Login, Customer, Tech, Ops | Updated: 2026-12-18

Theo [quyết định](../../decisions/role-workspaces.md) và [plan/contract](plan.md).
Mỗi kết quả cần run thật; không coi menu hiển thị là bằng chứng quyền dữ liệu.

| ID | Tiêu chí bắt buộc | Lớp kiểm |
|---|---|---|
| RW01 | `/login` chung, native password/MFA/recovery/provider không bị thay; không chọn role để tự cấp quyền. | Source/native + browser form. MFA/provider chỉ Verified khi có cấu hình và chạy thật. |
| RW02 | Customer→Customer; Field Technician/Manager→Tech; vận hành/Admin→Ops; mixed deterministic; unassigned fail closed. | Native real roles + login browser. |
| RW03 | Tech có Work/Assistant/Knowledge; KTV theo assignment, Manager có giám sát M03; nguồn mở trong ứng dụng. | Native + browser. |
| RW04 | Ops có M01–M10; các module và thao tác chỉ hiện/cho phép theo quyền runtime; không Desk navigation. | Browser mười module + native Page/API. |
| RW05 | List/detail nguồn, phân trang, native field-level permissions, không arbitrary DocType. | Native + HTTP/browser. |
| RW06 | Khách không vào Tech/Ops; Dispatcher không vào finance/admin; cross-scope/revoked không lộ dữ liệu. | Native/HTTP + browser denial. |
| RW07 | Desktop và390px: menu, list/detail/form, focus và không tràn toàn trang. | Browser ảnh từng bước. |
| RW08 | Thao tác ghi mới qua app, đúng actor/source/receipt; giữ revision/binding/idempotency/transaction. | Browser trước/sau ghi + native/audit. |
| RW09 | Submit invoice/partial payment thực sự có GL/outstanding đúng, không xuất kho lần hai, replay không lặp, trái quyền/stale/overpayment bị chặn. | Native MariaDB rollback + browser form; không suy full production accounting. |
| RW10 | M10 role admin chỉ native System Manager/Admin; giữ auth/native roles phù hợp, role xung đột chỉ thu hồi khi chọn rõ; cấm tự nâng quyền/self/system; đổi AIS role cập nhật landing. | Native rollback + browser form. |
| RW11 | Legacy URL chuyển đúng, giữ source parameters; theo RW-D06, nhập URL Desk/App trực tiếp dùng quyền native và không bị ép về app; login/logout giữ mặc định hiện có. | HTTP/browser. |
| RW12 | Demo KTV không Stock User/Finance/All, vẫn đọc vật tư ca và consume đúng assignment; Keeper chỉ Stock User, Purchasing chỉ Purchase User ngoài AIS role; grant/role normalize lặp không đổi auth hoặc ledger. | Native real roles, scope/negative matrix, giao dịch mới rollback và browser. |
| RW13 | M02 có dòng trắng, M03 danh sách toàn chiều rộng; M05/M06 lấy nhãn/đơn vị theo ca, không popup Item denial hoặc trả cost/valuation; source không hiện field cấm bằng0. | Chrome DevTools CSS/network, API positive/negative và desktop/mobile. |
| RW14 | KTV thuần chỉ Tech, Ops/M05 và API Ops bị chặn; mọi role/module khớp Page JSON/runtime, sync metadata lặp không đổi. | Native47 actors/Guest + Chrome từng role/URL. |
| RW15 | Doc/list của KTV chỉ nguồn liên quan assignment; grant All không mở Estimate; mixed role đọc rộng vẫn không ghi lượt/PM của người khác. | Native source/scope và command phủ định. |
| RW16 | KTV có chi tiết/vật tư/PM trong Tech, consume mới có receipt đúng actor, Stock Entry/SLE đúng một lần; không lộ cost hoặc mở kho. | Browser form trước/sau + native ledger. |
| RW17 | Đổi Keeper→Tech chặn Stock/Purchase roles còn sót; thu hồi rõ ràng thành Tech-only, không tự cấp native roles; replay không lặp. | Native transaction rollback + browser form M10. |
| RW18 | Reviewer/Manager từ M09 Ops/Desk bấm Upload PDF và nguồn AI tới form trong Ops; M09 vẫn được đánh dấu. Tech/Dispatcher không có form upload hoặc quyền Tech mới cho Reviewer. | Browser thật, chỉ mở form, không upload/inference. |
| RW19 | Form và chat chọn nguồn theo kết quả. US-42 hỏi cả SOP và lịch sử phải đọc đủ hai nguồn. US-44 có thể đổi bước theo tồn kho. Chặn tool lạ, tham số giả, lặp bước, vượt hạn mức, mất quyền và ghi khi chưa duyệt. Resume giữ kế hoạch và ngân sách. | Offline planner + SDK, native protocol trên site cô lập, browser và Bedrock thật đối chiếu trace, nguồn, approval và receipt. |

Trạng thái thực và giới hạn duy trì ở [tracker](../README.md); evidence không
được sửa mất FAIL. Đây là nghiệm thu lớp điều hướng/app integration, không
tự thay toàn bộ UAT giao dịch của mười module hoặc kiểm MFA/OAuth chưa cấu hình.

RW19 có [lượt kiểm 17/12](../../evidence/runs/2026-12-17-agent-demo-retest-001/result.json)
cho tám nghiệp vụ, chọn nguồn, clarification/manual, PDF v1/v2/cách ly/thu
hồi, 80 cặp tài khoản/nghiệp vụ, phê duyệt thành công, từ chối và replay
tuần tự. Native protocol trên site dựng riêng và concurrency chưa kiểm
trong lượt này. [Hướng dẫn thao tác](../../implementation/huong_dan_chay_va_demo_ai_v3.md)
là tài liệu hiện hành để thực hành và quay lại.

Lượt tích hợp trước: [run009](../../evidence/runs/2026-12-12-role-workspaces-009/result.json)
giữ source snapshot, native50+14 và hồi quy browser cuối; mapping tới các lượt
ghi role/request, mobile, source/detail và form finance được giữ trong cùng
result. Các lỗi và giới hạn ảnh của lượt trung gian không bị ghi đè.

Lượt kiểm quyền hiện hành theo RW-D04 tại
[permissions/UI audit](../../evidence/runs/2026-12-12-permissions-ui-audit-001/result.json).
Phủ ma trận role/command/source và native CRUD/export/print cho tài khoản AIS
hiện có, cùng browser theo từng vai trò/module; không đồng nghĩa mọi trạng thái
ghi M01–M10, IdP/MFA hoặc dữ liệu ERP không gắn nguồn SHD đã nghiệm thu lại.

RW-D05/RW14–RW17 được kiểm trong
[permissions policy](../../evidence/runs/2026-12-12-permissions-policy-001/result.json).
Các FAIL trước sửa được giữ trong steps; kết quả cuối và giới hạn ở result.

Lát spacing login của RW07 tại
[run login spacing](../../evidence/runs/2026-12-12-login-spacing-001/result.json):
desktop1451×690,390×844 và320×568 có layout top0/padding0, không overflow ngang.
Chỉ xác nhận bố cục Guest; không gán PASS toàn RW07 hoặc kiểm lại auth/MFA từ
lượt CSS này. Ảnh ban đầu bị chuyển sang Tech do tài khoản đang đăng nhập ở
tab người dùng được loại khỏi acceptance; giữ đo DOM60px và ảnh người dùng
làm finding, không dựng lại ảnh trước sửa.

## Tech sidebar/sort — RW-D09

| ID | Tiêu chí | Lớp kiểm |
|---|---|---|
| RW20 | Sidebar Tech giữ top0 khi cuộn dài, nội dung không nằm dưới sidebar; tablet710 giữ grid,390/320 menu không tràn và mở dưới topbar. | Browser geometry + screenshots. |
| RW21 | Default schedule giữ order/projection; newest xếp toàn tập được giao trước50, đúng creation/name và không mở scope; URL/detail/back/reload giữ sort; response cũ không đè mới, lỗi đọc không trình bày dữ liệu cũ thành sort mới. | Native28 + browser/controlled client race/error. |

[Run Tech](../../evidence/runs/2026-12-12-tech-work-sort-001/result.json) đạt
native28, sidebar sau cuộn836px vẫn top0 và menu narrow không overflow. Browser
đối chiếu IDs trực tiếp API, giữ newest qua detail/back/reload, request lịch
chậm và một lần lỗi client được phục hồi. Hai ảnh điều hướng đầu thực tế ở
mode schedule, không dùng chứng minh newest; lượt09 xác nhận precondition và
giữ đúng nguồn/sort. Không suy full lifecycle UAT, server outage resilience,
assignment-time sort hoặc phân trang mọi công việc từ lượt chỉ đọc này.

Mã Tech RW18/RW19 trong evidence trước tích hợp tương ứng RW20/RW21 ở
bảng hiện hành. Xem phần đối chiếu mã trong sổ quyết định.
