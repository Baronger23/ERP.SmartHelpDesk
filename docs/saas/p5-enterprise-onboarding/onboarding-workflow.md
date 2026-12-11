# Quy trình đăng ký và cấp quyền

Status: Reference | Scope: Approval mode và compatibility P2 | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Người đăng ký đăng nhập bằng native CP account có role SHD Tenant Owner như P2; chưa có public anonymous signup/email verification. Doanh nghiệp gửi tên, slug, email quản trị gắn CP actor, người liên hệ, điện thoại và nhu cầu optional. Backend validate, giữ slug unique và trả tenant/request duy nhất theo actor+method+key/body hash. Đăng ký chưa tạo DB hoặc cấp quyền ERP.

~~~mermaid
sequenceDiagram
    participant Owner as Người đăng ký
    participant CP as Console + shd_platform
    participant Admin as Platform Admin
    participant W as Worker giới hạn
    participant X as Executor + DB broker
    participant DP as Site/database doanh nghiệp
    Owner->>CP: request_tenant Approval + idempotency key
    CP-->>Owner: Requested review, chưa có site URL
    Admin->>CP: confirm/reject + reason + expected_version + key
    alt Rejected
        CP-->>Owner: Rejected + reason, không binding/job
    else Verified
        CP->>W: durable provision job
        W->>X: allocate/install/bootstrap/verify fenced steps
        X->>DP: ERPNext + SHD + Company + Tenant Admin + invitation
        W->>CP: parent Succeeded + child activate atomically
        W->>X: verify/publish/enable + HTTPS deep-shell health
        X->>DP: Active policy, signed ingress, open-ended
        CP-->>Owner: Active + activated_at + workspace URLs
        Owner->>DP: Native one-time password setup, separate login
    end
~~~

| Trục | Giá trị/ý nghĩa |
|---|---|
| Onboarding request | Requested: chờ xét duyệt; Verified: Admin đã chấp thuận; Rejected: có reason, giữ history/slug. Rejected không phải tenant Archived. |
| Tenant lifecycle | Existing P2 Requested→Verified→Provisioning→Ready→Active; Failed có retry/inspection; Suspended và Decommissioning→Archived vẫn hiện hữu. Requested được UI gọi Chưa khởi tạo để không lẫn Chờ xét duyệt. |
| Provisioning state/job | Ready khác Active; Queued/Running/Succeeded/Failed/ManualReview, step/attempt/error và durable receipts độc lập review. Transient retry chưa phải terminal failure. |
| License/admission | Technical Pending/Active/Suspended; Approval activate dùng valid_until=NULL, không expiry/payment giả. Legacy Manual/bounded validity tiếp tục enforce. |

Parent completion có current row lock, generation/fence và last_operation check. Child activate được tạo trong cùng transaction với parent success nên worker chết trước commit sẽ replay parent, chết sau commit sẽ thấy child; không có khoảng parent đã commit nhưng mất intent activation. Broker chỉ nhận fixed verbs, check immutable binding và resource ownership; repeated step recheck native postcondition/receipt. Hai approval cùng version chỉ một bên thắng, duplicate key/body trả operation cũ; khác body hoặc stale version409.

Executor tạo native reset link bằng User._reset_password(send_email=False), giữ hash trong native User, bearer URL chỉ trong private synthetic mailbox. Native DB commit đi trước file publication; crash giữa hai bước chỉ tạo lại link chưa giao. Replay giữ link hợp lệ và không rotate key đã dùng. Native update-password tiêu thụ key một lần; không đưa link vào Console API/audit/receipt/screenshots. Đây là local delivery transport, external SMTP chưa triển khai.

Suspend disable local policy, revoke sessions, ingress deny và scheduler/job admission; job đã được admit được hoàn tất, không kill transaction. Resume đòi fresh login, không sống lại SID cũ. Archive disable+unpublish, giữ database/config/files, không purge. [Authorization](authorization-model.md), [operations/rollback](operations-rollback.md), [acceptance](acceptance.md).
