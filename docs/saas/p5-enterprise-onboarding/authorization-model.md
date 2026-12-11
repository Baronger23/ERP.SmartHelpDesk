# Quyền và isolation P5

Status: Reference | Scope: implemented local boundaries và production limits | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

| Actor | Quyền | Boundary thực thi |
|---|---|---|
| Guest CP | Bootstrap/login; không đăng ký hoặc đọc tenant | Native Frappe identity và platform guards. Public signup chưa có. |
| Tenant Owner CP | Đăng ký bằng email của mình, đọc tenant/job/history/usage có active membership | Backend scope, masked404, actor-bound cursor; không confirm/reject/activate/retry/suspend hoặc shell. |
| Platform Admin CP | Review có reason, tenant metadata/actions/history, inspect/adopt có existing safeguards | Native role + service command authorization/version/key/row locks; không có implicit ERP account/session. |
| Provision worker | Claim/checkpoint/complete fixed job, CP DB/RPC identity giới hạn | Fenced lease, desired hash/generation, step protocol; không root/DB-admin/site credentials. |
| Executor/allocator | Owned pool site install/verify/policy/registry qua fixed verbs | P2 UID/UDS separation, signed job checks, bounded DB broker ownership ledger, controlled paths; no HTTP arbitrary shell/SQL. |
| Tenant Admin DP | Native ERP System Manager và scope theo site | Native account/setup/login riêng; CP cookie không xác thực DP. ERP roles không được suy từ CP role. |
| Customer/Technician DP | Portal và assigned/scoped data theo existing role/grant/authority | P3/P4 API/security/native permissions giữ nguyên; bật flag không cấp capability. |

Không nhận tenant từ query/storage/untrusted header. Trusted ingress chọn site/DB; DB principal độc lập và files per site. CP/Data Redis/process/identity tách; SID copy CP→DP hoặc A→B không đăng nhập được. Same customer email/equipment code/private filename trên A/B vẫn có password/data/hash riêng. [Admission002](../../evidence/runs/2026-12-10-p5-admission-002/result.json) kiểm thật HTTP/private files, role denials, session revocation, native RQ và scheduler.

CSRF và cookie session same-origin giữ nguyên. Console route guard chỉ UX; API tự chặn owner approval/activate/direct operations403 và tenant ngoài scope404. Search dùng bound literal, cursor HMAC gắn actor/filter; history chỉ projection metadata, không details/payload, credential/reset URL hoặc ERP data. [HTTP003](../../evidence/runs/2026-12-10-p5-http-003/result.json) có unauthorized/collision/replay/cursor tests.

Audit/receipt/attempt ghi vào MariaDB; native CRUD platform bị chặn theo P2. Review reason/history có thể được Owner cùng tenant xem, UI nói rõ không nhập bí mật. External immutable audit archive, short-lived workload identity, managed KMS/rotation, MFA/break-glass và container containment là P7 proposals, chưa được local tests chứng minh.

Private applicant credentials, invitation reset URL, DB config, backups và diagnostic traceback nằm runtime operator/broker với mode giới hạn, không Git. Email mute trong synthetic sites, không gửi dịch vụ trả phí/live AI. Account delivery ngoài localhost và anonymous public registration cần thiết kế security/recovery riêng trước public rollout; không gọi synthetic mailbox là SMTP production.
