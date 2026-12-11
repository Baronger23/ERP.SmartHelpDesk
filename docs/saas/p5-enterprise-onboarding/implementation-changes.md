# Thay đổi triển khai P5

Status: Reference | Scope: local synthetic implementation | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

[Gap analysis](gap-analysis.md) được ghi trước code. P5 dùng lại 12 DocType và protocol executor P2, không thêm app, onboarding module hoặc state machine độc lập. Base Git `ba8bc7cad93471320565b645a9b10977f0b38d79`, nhánh `saas`, dirty gồm P3/P4/P5; source/bundle manifests trong từng run mới xác định diff thực tế.

| Source | Thay đổi và compatibility |
|---|---|
| [schema.py](../../../apps/shd_platform/shd_platform/schema.py), hai generated JSON Tenant/Onboarding Request | Tenant thêm `activation_policy` Manual/Approval, `activated_at`; request thêm email/contact/needs/review reason. Không xóa cột/trạng thái/lịch sử. Legacy null/default là Manual. |
| [service.py](../../../apps/shd_platform/shd_platform/service.py) | Backend validation, owner-bound email, reject command, review metadata, registration UTC từ audit gốc, activation UTC từ column hoặc audit legacy. Rejected không chiếm reservation, vẫn giữ slug unique/history. |
| [jobs.py](../../../apps/shd_platform/shd_platform/jobs.py) | Parent provision/adopt success và Approval child activate + technical license event cùng transaction. Giữ lease/fence/attempt/receipt/retry; không tự activate Manual. Chỉ activate lần đầu ghi activated_at, resume/renew không dựng thời điểm lịch sử. |
| [api/v1.py](../../../apps/shd_platform/shd_platform/api/v1.py), [install.py](../../../apps/shd_platform/shd_platform/install.py) | Search/filter backend, signed cursor bound actor/filter, bounded scoped history projection và index tenant/time/name. Giữ v1 envelope, status codes, legacy request payload và cursor không filter. |
| [server.py](../../../infra/provisioning-executor/server.py) | Validate Approval trong desired manifest/resource; enable yêu cầu HTTPS health cả ba deep routes. Receipt chỉ ghi path đã kiểm, không reset URL/credential. |
| [site_action.py](../../../infra/provisioning-executor/site_action.py) | Native installer/bridge P2, bật ba flags/branding cho Approval site, publish current native hooks + invalidate website cache, private idempotent native setup invitation; verify các postconditions. Không thêm shell/SQL verbs. |
| [ingress.py](../../../infra/provisioning-executor/ingress.py) | Health path allowlist `/login`, `/portal/requests`, `/ops/service`, `/tech/schedule`; default giữ `/login`. Failure dùng existing disable/rollback path, không để tenant Active khi health chưa đạt. |
| [Console App.tsx](../../../frontends/saas-console/src/App.tsx), platform.css, [contracts](../../../packages/platform-contracts/src/index.ts) | Extend Register/Tenants/Detail trên Orbit; reason confirmation, contact, ba trục trạng thái, search/filter/history, open-ended activation, retry/suspend/resume/archive; không renewal/payment controls. Shared auth/CSRF/intent giữ nguyên. |
| [platform-checks.yml](../../../.github/workflows/platform-checks.yml), `scripts/tests/saas/onboarding_*.py` | Thêm path trigger/tests mục tiêu; local checks không chứng minh GitHub Actions đã chạy. |
| [portal_browser_tools.py](../../../scripts/tests/saas/portal_browser_tools.py) | Theo yêu cầu riêng của người dùng: capture chọn `bringToFront=False`; global AGENTS và chrome-devtools skill cũng đã được chỉnh. Không sửa sản phẩm để né lỗi browser. |

Phát hiện trong nghiệm thu: source route rules đã có đủ Portal/Ops/Tech nhưng native app_hooks cache của site chỉ giữ Portal, làm hard-refresh deep Ops trả404. Không có evidence xác định writer/thời điểm gây cache cũ; không quy lỗi này cho P5 hoặc sửa Frappe core. Publication dùng native cache APIs đúng site, thêm kiểm postcondition/HTTPS để site mới không phụ thuộc repair thủ công. [Route publication001](../../evidence/runs/2026-12-10-p5-route-publication-001/result.json) sửa hai P5 site đã tạo; [002](../../evidence/runs/2026-12-10-p5-route-publication-002/result.json) giữ nguyên business counts trên hai P4 site. Fresh final run kiểm publisher tự động.

[Migration001](../../evidence/runs/2026-12-10-p5-migration-001/result.json) backup CP DB/config/files trước additive migrate, kiểm cả12 bảng platform và native Users không mất dữ liệu. Backup chứa bí mật nằm private runtime, chỉ digest/metadata vào Git. Không migrate schema Data Plane hoặc sửa business handlers. P3/P4 hooks/landing changes đã có trước P5 được phân biệt trong baseline; không nhận chúng là thay đổi P5.

`get_usage.billing_mode=manual_activation, price=null` và legacy renew/reference fields vẫn giữ để không phá API P2. Đây là compatibility metadata, không payment/subscription implementation. Console P5 không sử dụng chúng làm pricing, charge hoặc điều kiện admission.
