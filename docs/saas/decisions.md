# Sổ quyết định kiến trúc SaaS

Status: Active | Scope: quyết định SaaS và local implementation P0–P2 | Updated: 2026-12-09

SaaS-D01–D08 là các phương án mục tiêu ban đầu; site-per-DB D01 được cụ thể hóa/Selected trong local P1 bởi D09, CP/executor D02 trong P2 bởi D14, frontend D03 bởi D13. Các phần fleet/production còn Proposed. Nội dung multi-plan cũ của D04/D05 được thay bằng D12; policy kỹ thuật và tách M07 vẫn giữ. D09–D11 Selected cho P0/P1; D12–D15 Selected trong P2. Historical evidence P0/P1 giữ nguyên.

| ID | Quyết định và lý do | Phương án khác và đánh đổi | Kiểm chứng và điều kiện xem lại |
|---|---|---|---|
| SaaS-D01 | Site + DB + DB user riêng, pool theo cohort. Giữ ERP native và per-site migration/restore, giảm cost web/worker lúc đầu. | Shared schema có tenant column đòi đổi domain và SQL. Dedicated pool mọi tenant giảm blast radius, tăng chi phí/phức tạp vận hành. | P1 kiểm route/DB/session/jobs; P7 đo noisy neighbor và capacity. Mở pool dedicated theo yêu cầu isolation, region hoặc SLO. |
| SaaS-D02 | Control Plane Frappe site với `shd_platform`, data ownership tách rời. Executor nội bộ có điều phối durable và quyền hạn hẹp. | Cài platform trên mọi site làm nhiều nơi quyết định. Dịch vụ Go/Node quản trị riêng có thể hợp lý nếu CP scale/ops yêu cầu, nhưng tăng stack. Frappe giữ admin primitives/DocTypes. | P2 race, crash, duplicate delivery và drift. Xem lại khi volume ops/upgrade vượt worker capacity hoặc yêu cầu HA control cao hơn. |
| SaaS-D03 | Same-origin Vite SPA theo bề mặt, Frappe login và Desk tồn tại song song. | SPA origin riêng + OAuth/BFF linh hoạt edge hơn và có thêm token/session choreography. Gắn vào Desk tăng coupling CSS, auth và boot. Same-origin yêu cầu ghép assets manifest với host và kiểm cookie. | P3/P4 test parity. Xem lại khi có federated enterprise SSO hoặc mobile native. |
| SaaS-D04 | Policy snapshot signed/versioned và service usage outbox. Core ERP hoạt động trong continuity window, high-cost features hết TTL thì deny. | Query Control Plane trên mỗi request hội tụ nhanh nhưng đưa lỗi Control vào critical path. Async snapshot có bounded stale window và cần revoke acknowledgement. | P2/P5/P7 test control outage và revocation. Xem lại TTL nếu regulator/cost yêu cầu nhanh hơn. |
| SaaS-D05 | Tách SaaS invoice và metering khỏi M07, reconcile provider theo revision. | Ghi bởi Sales Invoice của tenant gây lẫn hai loại revenue. Tự xây payment processing tăng scope và burden vận hành. Provider adapter có lock-in, giữ internal ledger để reconcile. | P5 sandbox, late/dup webhook, watermark, failed payment; trước charge thật chốt provider và pháp lý. |
| SaaS-D06 | Giữ RAG per-site DB, dùng provider profile theo tenant và giữ approval path. | Vector DB nhiều tenant chung tối ưu vận hành nhưng tạo thêm boundary và đường leak. Dedicated collection tăng provision/restore cost. Per-site DB có giới hạn recall/latency. | P6 đo coverage và latency với dataset có expected evidence. Mở lại nếu đạt giới hạn candidate và quality/SLO suy giảm. |
| SaaS-D07 | Giữ role IDs AIS, tách copy/config demo khỏi pilot, dùng profile tiền tệ đã có acceptance. | Đổi role ID hàng loạt chạm nhiều JSON, filters và site data. Mở locale/currency mới ảnh hưởng finance ledger. Cấu hình labels mà giữ IDs giảm migration. | P0 pin schema/fixtures, P1/P4 chạy scope/branding. Đổi permission/profile qua migration và contract có chủ đích khi có thị trường cụ thể. |
| SaaS-D08 | Canary per pool, artifact bất biến và backup theo tenant. | Rollout toàn fleet đơn giản hơn nhưng tăng blast radius và khóa DDL. Online expand/contract giúp giảm downtime khi tương thích schema có chứng minh. | P7 đo upgrade và restore. Tăng mức rollout tự động khi đạt canary và DR; thay cadence nếu native migration dài. |

## SaaS-D09 — Pool local P1 và static routing

Status Selected, 2026-12-09, theo ủy quyền triển khai P0/P1. Dùng Bench root riêng, chia sẻ upstream/app source và Python env, cùng web/worker pool cho AIS/BMS, DB principals và files/config riêng. Redis/process/build manifests riêng với Bench gốc, backend web và realtime qua Unix sockets. Lựa chọn giữ giới hạn thao tác restart và regression trong tài nguyên synthetic. Dùng cổng TLS 8443 và host run-scoped tránh xung đột site có sẵn. Phương án thêm hai site vào Bench đang dùng đỡ cấu hình nhưng gây phụ thuộc Redis/process và tăng ảnh hưởng restart. Kiểm ở P1-T1…T4, xem lại khi chuyển sang staging container/pool P7. [Topology](p1-multi-tenancy/README.md)

## SaaS-D10 — Pause admission đọc policy hiện hành

Status Selected, 2026-12-09. Kiểm HTTP thực phát hiện web process giữ config cache sau ghi pause. Guard opt-in đọc site config uncached ở HTTP/job boundary. Job đã bắt đầu giữ transaction hiện tại, job bị từ chối để lại failure record và operator requeue sau resume. Frappe 16 gọi before_job ngoài try/finally nên guard từ chối phải đóng site context. Đánh đổi là một lần đọc config ở mỗi admission trên site đã bật guard. Phương án cache TTL có stale window không đạt ca pause hiện tại. Kiểm native worker cùng PID, failure/recovery, pause/resume HTTP và scheduler. P2 có thể thay nguồn policy bằng snapshot có version/ack theo thiết kế.

## SaaS-D11 — TLS và browser verification local

Status Selected, 2026-12-09. CA 30 ngày được người dùng xác nhận vào CurrentUser Root. Secrets và keys ở runtime private. Nginx giới hạn SNI/Host và origin, cấp canonical origin cho polling GET cùng site thiếu Origin header. Hai lần MCP timeout dẫn đến fallback CDP trên Edge profile kiểm thử riêng có cửa sổ hiển thị. Mọi HTTP/DB/queue vẫn là runtime thật và provider AI tắt. Giới hạn driver và clock môi trường được ghi ở browser evidence. [Vận hành](p1-multi-tenancy/operations.md)

## SaaS-D12 — Một sản phẩm và kích hoạt thủ công

Status Selected, 2026-12-09, quyết định sản phẩm bắt buộc từ yêu cầu P2. Smart HelpDesk có một sản phẩm đầy đủ M01–M10; bỏ Plan/Price Revision, upgrade/downgrade và feature gating theo gói khỏi P2. License/activation, thời hạn do admin xác nhận, suspension, renewal và lịch sử xác nhận/tham chiếu thanh toán vẫn được quản lý độc lập với provisioning. Giữ RBAC, Access Grant, Contact Authority và giới hạn tài nguyên/rate/AI cần thiết. Giá, tiền tệ thương mại, chu kỳ, trial và hình thức mua chưa được chọn. P2 chỉ xác nhận thủ công có audit, không gateway thật. M07 của tenant giữ nguyên. Thay thế phần multi-plan của D04/D05; policy kỹ thuật, usage và versioning tiếp tục cần thiết. Kiểm ở P2: schema không có tier, mọi tenant cùng module set; chưa Ready hoặc chưa Active đều bị chặn ở Data Plane.

## SaaS-D13 — Orbit v1.0.0 và auth Frappe

Status Selected, 2026-12-09, theo template người dùng cung cấp tại `docs/ui-reference/orbit-v1.0.0/`. React 19/TypeScript/Vite/Tailwind 4 và các component/layout Orbit được trích xuất theo nhu cầu vào workspace dùng chung, giữ nguyên reference. Package/Readme ghi MIT, copyright Benjamin Njami, phân phối ThemeWagon; giữ attribution trong phần tái sử dụng. Không dùng auth timeout, mock data, localStorage bearer token hay endpoint mẫu. Console dùng cookie session, CSRF và origin riêng của Control Plane; backend quyết định quyền. Route guard phục vụ UX. P2 chỉ làm Platform Console, các frontend ERP giữ ở P3/P4. License/upstream fingerprint và checks build/browser phải được ghi trong pack P2; không coi Selected là UI đã triển khai.

## SaaS-D14 — Bounded allocator, fencing và registry P2

Status Selected, 2026-12-09, trong ủy quyền implement/nghiệm thu P2. Bốn UID cho CP web, provisioning worker, executor và Data runtime; CP/Data Redis tách. DB broker dùng EXECUTE-only procedure có ownership ledger thay global CREATE USER/GRANT OPTION cho worker. Frappe installer chạy với DB đã được allocator tạo; không DROP hoặc nhận tên DB/SQL từ HTTP. Đánh đổi: cần operator cài/review definer procedure và backup allocator ledger cùng CP. Root/OS vẫn trusted, container containment thuộc P7.

Receipt/tenant/job dùng current row `SELECT ... FOR UPDATE` dưới MariaDB RR, fenced lease và check last-operation sau lock/side effect. Kết quả race/crash phải được native tests chứng minh. Registry ký HMAC, generation monotonic, atomic pointer, validate/health/rollback; manifest mismatch vào ManualReview và không blind retry. Operator giữ site quarantined cho đến review riêng; không tự xóa/adopt dữ liệu. Lỗi transient giữ job ID/receipts và có bounded attempts. Adoption chỉ với tài nguyên đã allocated đúng binding, inspection hash review và recheck dữ liệu. Không attach site ERP tùy ý. Xem lại khi multi-pool/HA hoặc key rotation production.

## SaaS-D15 — Hoàn tất native setup và bảo toàn encryption key

Status Selected, 2026-12-09, dựa trên kiểm thử thật P2. Bootstrap gọi native `disable_future_access` sau khi hoàn tất các app để xóa default `setup-wizard`; chỉ set `setup_complete` gây vòng reload Desk dù HTTP 200. Verify kiểm cả setup state và default. Dùng native behavior thay sửa core/Desk JS. Repair các site synthetic owned giữ nguyên số business records; evidence environment ghi riêng từng lần.

Site config được executor seal read-only với backend. Vì vậy tạo Fernet encryption key trong bootstrap trước khi runtime cần signed cursor/password secret. Giữ key đã có; thiếu key khi `__Auth` có encrypted rows phải recovery, không tự rotate. Phương án cho web ghi site config làm rộng quyền và không được chọn. Kiểm cursor thực và native Desk; backup/restore key cùng database ở P7.
