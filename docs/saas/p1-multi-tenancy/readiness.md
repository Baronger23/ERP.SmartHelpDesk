# P0 readiness và supported profiles

Status: Reference | Scope: P0 configuration and baseline | Updated: 2026-12-09

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

[Measurement và phiên bản](../../evidence/runs/2026-12-09-p0-readiness-003/baseline-measurement.json) ghi Frappe 16.33.1, ERPNext 16.34.2, Python 3.14.10, Node v24.22.2, MariaDB server 10.11.14, Redis 7.0.15 và Nginx 1.24.0. Mỗi tenant có 5 lượt warm-up và 30 lượt đo cho từng query `portal_queries.get_request` và `service_queries.get_kpi_dashboard` qua TLS, concurrency1. Raw samples và p95 nằm trong artifact. Đây là local baseline sequential trên pool hai site hiện tại; P8 cần workload/transport được kiểm soát khi so sánh topology khác. [Source fingerprint](../../evidence/runs/2026-12-09-p0-readiness-003/source-manifest.json)

## Config ownership và precedence

| Nhóm | Scope / owner | Chính sách P1 |
|---|---|---|
| Frappe/ERPNext/app versions và Python packages | Pool release operator | Hai tenant cùng code/env ghim. Cập nhật theo cohort sau native regression. |
| bench_id, redis URLs, UDS, DNS multitenant | Pool config | Một queue namespace `shd-p1-dec09a`, Redis riêng với Bench gốc. Hai site cùng pool workers. |
| db_name/user/password, encryption key | Site / bootstrap operator | Frappe sinh theo site, DB grants riêng. File config nằm ngoài Git. |
| host_name, ingress secret, tenant pause | Site / ingress operator | Host allowlist exact. Trusted ingress token gắn ở proxy. Pause đọc uncached tại request/job boundary. |
| Company, Customer, Site, Agreement, grants, authority | Tenant / ERP operator | Scope và policy hiện tại của SHD. User default Company là metadata/capability, server kiểm scope từng command. |
| shd_scheduler_user/report_user/notification_user và alert policy | Site / service operator | Named enabled user có grant. Native scheduler pause và worker admission gate độc lập. |
| AWS/BEDROCK environment và shd_* provider config | Site / AI operator | Provider gate tắt. Các fallback cấp process và policy profile sẽ xử lý ở P6 trước live enable. |
| Branding, URL mẫu và demo fixtures | UI/demo maintainer | Copy nhận yêu cầu trung tính, AIS role IDs giữ theo contract. Demo chỉ chạy tại site cho phép, fixtures cần shd-test prefix. |

Frappe merge common site config và site config, cùng environment override theo version ghim. Giữ các khóa ảnh hưởng định tuyến/DB/secret ở scope thích hợp. Các config keys đọc từ source và phân loại theo owner nằm trong [catalog](../../evidence/runs/2026-12-09-p0-readiness-003/config-classification.json).

## Ma trận profile

| Profile | Trạng thái kiểm |
|---|---|
| AIS/BMS synthetic, Vietnam, Asia/Ho_Chi_Minh, VND, precision 0, Banker's Rounding, native rate/qty precision 6, untaxed-demo | PASS ở fixture và native suite, với Company khác tên, site/database khác và dữ liệu adversarial. |
| Nhiều Company trong một site | Có AIS/BMS Synthetic và SHD Integration trong mỗi site. Read/control theo scope, native Company visibility và regression giữ đúng Company của chứng từ. |
| ERP tài chính thật / thuế / tiền tệ khác | NOT RUN, cần profile tài chính và acceptance riêng trước phát hành thương mại. |
| Live Bedrock / vector service ngoài DB | NOT RUN, provider gate tắt và runtime P1 không có credentials AI. |
| Internet domain / production HA / RPO-RTO fleet | NOT RUN, nằm ở P7/P8. |

## Scan và preflight

[P0 result](../../evidence/runs/2026-12-09-p0-readiness-003/result.json) ghi scan 1.656 text-file paths với các credential patterns cụ thể, malformed bootstrap bị từ chối trước ghi, seed/demo guard chặn site ngoài chỉ định và EUR bị money_profile từ chối. Scan working tree bao gồm source/config/docs được track và mã mới của phase. Archive của người dùng, binary media, dữ liệu riêng và lịch sử Git nằm ngoài scan này. Hiệu lực API credential từng xuất hiện trong Docker README chưa được xác minh.

Runner tạo owner.json riêng mỗi run, xác minh root/UID/ports và giữ logs có khả năng chứa thông tin DB trong runtime private. Tài liệu/evidence công khai chỉ có versions, IDs, trạng thái, checksums và ảnh đã kiểm.
