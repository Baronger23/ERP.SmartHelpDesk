# Sổ quyết định kiến trúc SaaS

Status: Active | Scope: đề xuất SaaS | Updated: 2026-12-09

SaaS-D01–D08 là Proposed cho kiến trúc mục tiêu. SaaS-D09–D11 được Selected trong scope implementation P0/P1 ngày2026-12-09 theo ủy quyền người dùng. Ràng buộc site/database riêng và nghiệp vụ tiếp tục theo baseline.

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
