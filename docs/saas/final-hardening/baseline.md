# Final Hardening baseline

Status: Active | Scope: supplementary completion after P7 | Updated: 2026-12-11

Đây là hoàn thiện sản phẩm local hiện có, không thêm phase. Giữ approval-based SaaS,
Control Plane `shd_platform`, Data Plane `smart_helpdesk` + ERPNext, database/site
riêng từng tenant, một sản phẩm M01–M10 và Orbit cho bốn React apps.

Nguồn yêu cầu: [product baseline](../../product/baseline.md), [thiết kế nghiệp vụ](../../design/05_domain_workflow_contracts.md),
[roadmap](../implementation-roadmap.md), các acceptance P0–P7 và yêu cầu FP02–FP06 hiện tại.
Không giảm mandatory criteria để đóng gate. Security assessment chuyên sâu do
Daybreak quản lý riêng; chưa có verdict thì final acceptance vẫn mở.

| Phạm vi | Điều kiện hoàn tất |
|---|---|
| FP02 | Native signup/email verification, applicant tracking, Admin-only review, reuse P5 provision/activate; chưa verified không có Owner role |
| FP03 | Orbit bốn apps; modal Tab/Shift+Tab/Escape/focus restoration, labels/status/display names, responsive/themes/errors/forms; có browser before/after |
| FP04 | AIS + BMS synthetic, M01–M10, native stock/finance, preflight/idempotency/manifest/live validation; không auto seed tenant thường |
| FP05 | Frozen candidate, real browser từng role, React/backend/native reconciliation, raw steps/screenshots/fingerprints; security dependency đạt trước comprehensive signoff |
| FP06 | Canonical docs khớp source/evidence, P6 disposition, access/local/roles/demo 12–15 phút và 5 phút |

Không cloud deploy, paid services, commercial plans/billing/gateway, module mới,
commit/push/merge hoặc reset tenant. Giữ toàn bộ dirty work có trước, Minh Phát
historical showcase và các database `dec09a`. Baseline commit `bdff6af` chỉ là
base: từng run ghi fingerprint của working tree đang có thay đổi song song.
