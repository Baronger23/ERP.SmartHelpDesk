# FP02 Applicant self-registration

Status: Active | Scope: Control Plane local implementation and native/HTTPS verification | Updated: 2026-12-11

Implementation: [applicants.py](../../../apps/shd_platform/shd_platform/applicants.py),
[Console](../../../frontends/saas-console/src/Applicant.tsx), bootstrap/types và User hooks.
Đây là additive extension của P5, không thay tenant review/worker/registry/license contracts.

1. Guest mở `/console/sign-up`, nhập tên/email. Site phải opt-in `shd_applicant_signup`, native signup phải mở, Portal Settings không có default privileged role.
2. Native `User.sign_up` thực hiện email validation/User lifecycle/hourly cap; endpoint thêm rate limit 5 lượt/giờ. Password ngẫu nhiên native không trả cho caller. Existing/disabled/new email có public response chung.
3. Welcome link dùng native `/update-password`: hash, expiry, one-time key và password policy do Frappe kiểm. User event chỉ ghi verification khi đúng native POST handler đã xác minh key; reset-email request hoặc generic document method không đủ điều kiện.
4. `/console/complete-registration` gọi POST `complete`: chỉ enabled, self-registered, verified User mới được server cấp đúng `SHD Tenant Owner`. User tự sửa verification fields bị chặn. Không nhận role/actor từ payload.
5. Owner gửi company/contact/slug bằng request_tenant; theo dõi review reason, job/state/ERP URLs. Admin manual confirm/reject giữ version/idempotency và P5 automatic provisioning/health/activation. CP và ERP giữ hai session/account realms.

Custom Fields User: `shd_applicant`, `shd_applicant_verified_at` (hidden/read-only;
server guard). Native historical CP chưa có metadata vẫn bootstrap được và signup
mặc định tắt. [Operator preparation](../final-delivery/local-operation-and-demo.md)
backup CP, sync additive fields và graceful reload đúng owned web process.

Local demo có User mixin chuyển bản sao native welcome/reset link vào
`control/sites/<site>/private/applicant-mailbox/<sha256-email>.json`, mode0600.
Chỉ dùng khi synthetic + `.localhost` + mute_emails + explicit opt-in. Không API
đọc mailbox/token; người vận hành mở private link. Đây không là external SMTP proof.

Actual evidence: `2026-12-11-applicant-003` trong [regressions](regression-results.md):
15 check rows PASS, gồm duplicate/no Owner trước verify, wrong/replayed key,
manual approval, automatic Active và tenant mới có zero showcase business rows.
Run001 config permission failure và run002 native role protection failure giữ nguyên;
fix dùng fixed server role assignment qua native User save, không nới DocPerm.
Browser execution hiện có ở [FP05](fp05-final-browser-journey.md). Phát hiện native
web bundle gọi POST `/` với exact `cmd=frappe.core.doctype.user.user.update_password`,
khác API path dùng trong native runner. Hook nhận thêm root RPC/v1 exact method,
vẫn yêu cầu POST/key/self-registered User/native key đã consumed. Browser native
recovery→complete→company→Admin approval→Owner Active đã thực hiện; original403
giữ trong raw exploration, không sửa evidence lịch sử. Không nới auth/DocPerm.
Thư tenant setup hết hạn1200giây được cấp lại bằng native reset cho synthetic User;
SMTP thực và public rollout vẫn không được chứng minh.
