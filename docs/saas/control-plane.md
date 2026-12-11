# Control Plane và provisioning

Status: Active | Scope: P2–P5 local synthetic và ranh giới Future Work | Updated: 2026-12-11

`shd_platform` chạy trên Frappe site/database riêng; site này không cài ERPNext hoặc `smart_helpdesk`. Một doanh nghiệp tương ứng một Data Plane site, database, DB principal và thư mục files riêng. Customer, SHD Site, Equipment, Agreement, Access Grant và Contact Authority vẫn là dữ liệu bên trong doanh nghiệp. [Kiến trúc](target-architecture.md), [quyết định D12/D13](decisions.md), [bàn giao P2](p2-control-plane/README.md).

Một sản phẩm Smart HelpDesk đầy đủ M01–M10, không model Plan/Price Revision, tier, upgrade/downgrade hoặc entitlement theo gói. `license_state` và technical admission vẫn áp dụng. Currency VND trong onboarding profile là tiền tệ ERP được kiểm thử. [D18](decisions.md) thay định hướng thương mại bằng Approval-based SaaS: không SaaS payment/invoice/subscription và không bắt buộc expiry. P2 manual activation/renew/history giữ tương thích; P5 Approval tự activate sau verify/health. Native M07 giữ nguyên.

## Model đã triển khai

Nguồn schema duy nhất: [schema.py](../../apps/shd_platform/shd_platform/schema.py); JSON/controller chuẩn được sinh bằng [gen_doctypes.py](../../apps/shd_platform/gen_doctypes.py). UUID là `name` trong Frappe. Unique indexes được sync tại [install.py](../../apps/shd_platform/shd_platform/install.py).

| DocType | Trường/khóa quan trọng | Vai trò |
|---|---|---|
| Platform Pool | region, capacity, Enabled/Quarantined, release_digest | Pool local cap kỹ thuật20 reservations chưa Archived, loại review Rejected; không quota thương mại. |
| Platform Tenant | slug unique, canonical_host unique, principal, region/profile, lifecycle, provisioning_state, license_state, valid_until, version/generation, binding, last_operation, activation_policy, activated_at | Identity và desired state; Manual legacy/Approval mới. Version đổi khi command/operation hoàn tất; generation định danh binding. |
| Platform Membership | unique(tenant, principal), Owner, Active/Revoked | Scope của principal trong Control Plane, không cấp quyền ERP. |
| Platform Onboarding Request | tenant unique, principal, Requested/Verified/Rejected, request_hash, confirmed_by/at, admin_email/contact_name/contact_phone/requirements/review_reason | Chứng cứ đăng ký/xét duyệt; principal là tài khoản Console đã xác thực; WSL synthetic hỗ trợ tự đăng ký demo, còn chế độ email yêu cầu xác minh. |
| Platform Site Binding | site_key unique, unique(tenant, generation), pool, opaque resource_ref, db_identity, release_digest, Allocated/Ready/Published/Retired | Liên kết deployment; không lưu DB/Admin password. |
| Platform Provisioning Job | kind, status/step, desired_hash/payload, generation, fence, lease_until, attempts, next_retry_at, error_code, receipts | Durable queue trong MariaDB; không phụ thuộc Redis để giữ intent. |
| Platform Operation Attempt | unique(operation, attempt), fence, Running/Succeeded/Failed/LeaseLost, UTC timestamps | Giữ các lần thử, không ghi đè kết quả cũ bằng một nhãn PASS. |
| Platform Request Receipt | unique(principal, method, idempotency_key), body_hash, response, http_status | Serialize replay; receipt, intent và audit commit cùng transaction HTTP. |
| Platform Audit Log | principal, tenant/operation, action/outcome/reason, correlation_id, recorded_at, details | Lịch sử quản trị; native CRUD bị chặn. External immutable archive thuộc Future Work. |
| Platform Usage Event | unique(tenant, producer, event_id), site_count/provisioning_attempt, quantity, timestamps/hash | Operational usage được worker ghi, chưa phải invoice hay AI metering. |
| Platform License Event | tenant, action, before/after_state, effective_at, valid_until, reference, reason, confirmed_by | Kích hoạt, ngưng, tiếp tục, gia hạn, hết hạn; không tự suy ra đã thanh toán. |
| Platform Registry Publication | unique(pool, generation), Prepared/Published/RolledBack/Failed, hash, manifest, details | Ledger công bố ingress, độc lập binding generation. |

~~~mermaid
erDiagram
    POOL ||--o{ SITE_BINDING : hosts
    TENANT ||--o{ SITE_BINDING : deploys
    TENANT ||--o{ MEMBERSHIP : authorizes
    TENANT ||--|| ONBOARDING_REQUEST : requests
    TENANT ||--o{ LICENSE_EVENT : records
    TENANT ||--o{ USAGE_EVENT : meters
    TENANT ||--o{ PROVISIONING_JOB : operates
    PROVISIONING_JOB ||--o{ OPERATION_ATTEMPT : attempts
    POOL ||--o{ REGISTRY_PUBLICATION : publishes
~~~

Model Domain/custom-domain verification, external technical usage ingestion và backup catalog chưa triển khai trong P2. Commercial billing/invoice/provider inbox không thuộc mô hình P5 theo D18. Host local được sinh từ slug và suffix cố định, không nhận domain/path tùy ý. Chưa có pool migration, restore writer mới hoặc purge API.

## Lifecycle và quyền sử dụng

~~~mermaid
stateDiagram-v2
    [*] --> Requested
    Requested --> Verified: Admin confirm
    Verified --> Provisioning: worker claim
    Provisioning --> Ready: install + bootstrap + verify
    Provisioning --> Failed: exhausted or ManualReview
    Failed --> Provisioning: audited retry, same operation
    Failed --> Ready: inspect + reviewed adopt
    Ready --> Active: approved automatic / legacy manual activation
    Active --> Suspended: suspend or license expiry
    Suspended --> Active: resume with valid license
    Active --> Decommissioning
    Suspended --> Decommissioning
    Ready --> Decommissioning
    Failed --> Decommissioning
    Decommissioning --> Archived: disable + unpublish, retain data
~~~

- `lifecycle`, `provisioning_state` và `license_state` là ba trục riêng. Ready/Pending chưa có route sử dụng; P2 legacy provisioning không tự cấp license; P5 Approval mode tự enqueue activate sau verify và Admin approval, trong cùng transaction hoàn tất parent.
- Admin phải gửi `expected_version`, reason và idempotency key. Owner chỉ đăng ký, đọc scope và theo dõi; không được confirm/reject/activate. P5 bổ sung reject có lý do trên Onboarding Request (Requested/Verified/Rejected), không tạo site cho request bị từ chối. Admin Control Plane không được tạo user đọc ERP toàn cục.
- Activate/resume/renew yêu cầu provisioning Ready; thời hạn nếu có phải là RFC3339 có UTC offset và lớn hơn DB UTC clock. Không mặc định trial, tháng/năm hoặc ngày hết hạn thương mại. `site_url` chỉ trả khi lifecycle/activation/time đều hợp lệ.
- Suspend cập nhật policy site trước, tắt scheduler admission và xóa session native; sau đó công bố route 403. HTTP/job admission đọc config mới; queued jobs bị từ chối giữ failure để requeue có kiểm sau resume. Transaction/job đã được admission được hoàn tất/rollback theo workflow native; không kill worker nghiệp vụ để ngắt transaction.
- Guard UTC ở Data Plane chặn request/job hết hạn kể cả Control Plane tạm ngừng. Reconciler ghi Expired/License Event và job `expire` để đồng bộ trạng thái Suspended. Admin có thể resume với thời hạn mới được xác nhận.
- Decommission chỉ freeze/unpublish và Archived; không DROP database, xóa files hoặc purge. Retention/export/purge production phải có policy và operation riêng ở Future Work.

Điều kiện thực thi nằm tại [service.py](../../apps/shd_platform/shd_platform/service.py), [jobs.py](../../apps/shd_platform/shd_platform/jobs.py) và [tenant_boundary.py](../../apps/smart_helpdesk/smart_helpdesk/tenant_boundary.py).

## Durable worker và broker

HTTP không chạy provisioning shell. Command ghi job trong cùng DB transaction với receipt/audit rồi trả 202. Worker UID riêng claim bằng `FOR UPDATE SKIP LOCKED`, DB UTC, fence tăng và lease 900 giây; native action timeout 850 giây. Mỗi bước commit receipt/postcondition riêng. Transport qua Unix socket, HMAC, audience, expiry 120 giây và nonce ràng buộc response. Replay chỉ được hòa giải theo job/step/generation/fence còn hiệu lực; nonce không thay thế idempotency.

| Operation | Allowlisted steps |
|---|---|
| provision | allocate → install → bootstrap → verify |
| activate/resume | verify → publish → enable |
| renew | verify → enable |
| suspend/expire | disable → publish |
| inspect/adopt | inspect / verify_adoption |
| decommission | disable → unpublish |

Executor xác minh operation đang Running, lease/fence, desired hash, binding, owner enabled, pool và generation; lock theo binding trước side effect. Sau chờ lock phải bỏ RR snapshot cũ và kiểm lại. Worker ghi receipt bằng current row read có lock; stale caller không được ghi receipt/failure đè attempt mới. Registry compile lại desired entries sau khi giữ pool publication lock. Lỗi tạm retry exponential+jitter, tối đa năm automatic attempts; manual retry có reason giữ operation ID và thêm attempt. Lease crash quá ngân sách dừng Failed để operator quyết định. Ownership/manifest/release mismatch, partial import và dữ liệu bootstrap bất ngờ chuyển ManualReview; không compensation bằng xóa dữ liệu.

Runtime tách UID web Control / worker / executor / Data. Worker không đọc được Data DB credential, DB broker credential, signing key hoặc operator login. Config/policy site do executor sở hữu, backend chỉ đọc; logs/files/locks được cấp quyền ghi riêng. Redis Control và Data có credential riêng. [Security](security.md) mô tả trust boundary và giới hạn shared Data process.

DB allocator được operator tạo bằng [broker_setup.py](../../infra/provisioning-executor/broker_setup.py). Broker login chỉ có EXECUTE trên một stored procedure `SQL SECURITY DEFINER` cố định của pool; không có global CREATE USER/GRANT OPTION hoặc quyền đọc DB tenant. Procedure nhận binding UUID, tenant UUID và generated password; tự tính database/principal theo prefix/hash, kiểm ledger/ownership và chỉ CREATE/GRANT trên tài nguyên đó. Không nhận SQL/database/user/host từ HTTP. Allocator ledger là một adjunct database phải backup cùng Control Plane. Root password chỉ được operator bootstrap truyền qua stdin; không cấp cho web, worker hoặc executor.

[site_action.py](../../infra/provisioning-executor/site_action.py) tái sử dụng installer native và chạy migrate; [bootstrap.py](../../apps/smart_helpdesk/smart_helpdesk/platform_bridge/bootstrap.py) tái sử dụng `_native` và command `register` để tạo Company VND, fiscal year, defaults, roles, grants, service identities và Tenant Admin. Không gọi demo/seed customer, equipment, agreement hoặc chứng từ. Synthetic password chỉ ở `.localhost` có ownership flag; delivery invitation production chưa có trong profile này.

### Recovery và adopt

Allocation có private resource anchor và secret riêng trước install. Existing site/config/DB phải khớp binding; native install được resume, framework fixtures và installed apps được kiểm. Chỉ import framework vào database rỗng; partial import không rõ trạng thái cần review. Fresh install đánh dấu historical patches như chính `_new_site`, không dùng quy tắc đó để nâng cấp site có business data.

Nếu site đã có business data trong lúc onboarding: cách ly → Admin `inspect` chỉ đọc → nhận snapshot hash/counts → Admin `adopt` với đúng hash và reason. Worker tính lại snapshot trước khi Ready; thay đổi dữ liệu sau inspect bị từ chối. Không nhận arbitrary path hoặc attach AIS/BMS đang phục vụ demo. Sau adopt vẫn Pending, cần kích hoạt thủ công riêng. [Evidence adoption](../evidence/runs/2026-12-09-p2-adoption-001/result.json).

## Registry và ingress

[ingress.py](../../infra/provisioning-executor/ingress.py) giữ file lock theo pool, generation tăng và manifest HMAC. Một immutable generation directory chứa routes, origins và manifest; atomic symlink `active` chọn cả bộ. Chạy `nginx -t` trên candidate trước đổi pointer, reload master có kiểm PID/cwd ownership rồi health check CP và từng host. Validation thất bại giữ generation trước; health thất bại trả pointer cũ, reload và ghi RolledBack. Same operation/entries được reconcile về publication đã có.

Filesystem generation thấp hơn ledger Published bị từ chối; signed effect cao hơn ledger sau crash được reconcile/audit trước khi tiếp tục. Unsigned bootstrap chỉ hợp lệ generation 0 rỗng. Mọi entry phải đúng suffix/slug và matching site tenant/generation. Không chỉ kiểm chữ ký rồi tin một path tùy ý. Secret ingress chỉ nằm trong executor-owned config, không có trong DTO.

Data Plane dùng native web/RQ/realtime và scheduler có registry projection chỉ đọc. Profile local dùng DNS shim chỉ trong Node realtime process để resolve các host đã đăng ký sang loopback; không sửa hosts toàn máy cho mỗi signup và không tắt TLS validation. Production dùng DNS/service networking của Future Work. Unknown host 421, site chưa công bố không được truy cập; suspended host 403. Trusted ingress và session/CSRF giữ contract P1.

## Platform RPC v1

Base: `/api/method/shd_platform.api.v1.<method>` trên Control Plane. Frappe bọc response trong `message`; application envelope `{api_version:1, request_id, data}` hoặc `{api_version:1, request_id, error:{code,retryable}}`. Mutations POST dùng Frappe session và CSRF, không dùng bearer/localStorage auth. Lỗi framework ở RPC được sanitize và no-store. Native ERP API không đổi.

| Method | Input và output | Quyền |
|---|---|---|
| GET bootstrap | user/role capabilities, CSRF, product, single_product, supported region/profile | Guest chỉ nhận bootstrap công khai; không có danh sách tenant. |
| POST request_tenant | Legacy `{payload:{slug,display_name,region,profile}, idempotency_key}` →201; P5 thêm activation_policy/admin_email/contact_name/contact_phone/requirements | Enabled Owner/Admin, identity từ session; Approval yêu cầu admin_email đúng actor và contact_name hợp lệ. |
| GET list_tenants | limit1–100, optional search≤100/review_status/lifecycle/signed cursor → scoped items/next_cursor | Owner chỉ active membership, Admin metadata. Cursor bound actor/role/sort/filter, expiry15 phút. |
| GET get_tenant | tenant_id → states/version/modules/actions/site_url | Scope ngoài quyền trả 404. |
| POST request_operation | `{payload:{tenant_id,kind,expected_version,reason,valid_until?,reference?,adoption_hash?}, idempotency_key}` →202 operation; reject→200, operation_id:null | Admin; reason required, reject giữ history không job; inspect/adopt cần review riêng. Legacy validity/reference vẫn tương thích. |
| GET get_operation | operation_id → state/step/attempts/error/completed_steps | Owner cùng tenant hoặc Admin. Inspection hash/counts chỉ Admin. |
| GET get_usage | tenant_id → site_count/provisioning_attempt totals, manual_activation, price:null | Scoped; deprecated compatibility metadata, không billing pipeline. |
| GET get_history | tenant_id, limit1–100, signed cursor → metadata items/next_cursor | Owner/Admin cùng tenant, newest-first UTC audit, cursor actor/tenant-bound; không details/payload/secrets. |

Không có HTTP shell, arbitrary site config, multi-plan, payment webhook, provider checkout hoặc external usage ingest trong P2. Registration và lifecycle có giới hạn kỹ thuật 120 POST/phút/principal, Redis atomic counter theo Control DB; capacity pool là một giới hạn khác.

```json
{
  "payload": {
    "tenant_id": "11111111-1111-4111-8111-111111111111",
    "kind": "suspend",
    "expected_version": 12,
    "reason": "Operator-confirmed maintenance"
  },
  "idempotency_key": "4701fd17-34e6-4a35-9b12-6ecfe46b4ad6"
}
```

Receipt unique theo actor/method/key. PK upsert và current locking reads serialize duplicate requests dưới MariaDB REPEATABLE READ; cùng body trả đúng resource/HTTP status sau re-authorization. Body khác 409; expected_version sai 409. Các lỗi khác: schema 400, auth 401/403, scope 404, rate/capacity 429, dependency 503. Cần phân biệt 202 với operation Succeeded; Console không được hiển thị thành công provisioning khi mới enqueue.

## Phạm vi đã kiểm và phần còn lại

Các run ở [acceptance P2](p2-control-plane/README.md) phân biệt HTTP/native/OS/process/browser. Source có code không tự tạo PASS. P1 raw evidence giữ nguyên; fresh wrapper trong P2 là một lần kiểm riêng. [P5 acceptance](p5-enterprise-onboarding/acceptance.md) map onboarding/approval/admission. Future Work còn HA, signed image/promotion, managed DNS/TLS, external immutable audit/vault, resource supervision, tested production restore và external invitation delivery; không dependency commercial payment.

## P5 approval-based extensions — Verified local synthetic

[D18](decisions.md) supersedes hướng commercial billing/licensing, giữ các tên field/API license như technical admission contract. Không SaaS thanh toán/invoice/subscription/renewal order và không bắt buộc expiry; NULL valid_until đã được guard P2 hỗ trợ, không dùng ngày giả. Existing bounded/manual tenants và lịch sử giữ nguyên.

Không thêm DocType: Tenant có activation_policy Manual/Approval và activated_at; Onboarding Request có admin_email/contact_name/contact_phone/requirements/review_reason. API request_tenant giữ payload P2 hợp lệ, Console mới gửi Approval + contact; email phải là authenticated CP owner. Confirm/reject Admin-only serialized theo tenant version. Reject giữ history/slug, không cấp binding hoặc physical reservation. Approval provision success và child activate intent được commit cùng transaction; reuse worker fencing/retry/health/registry. Chi tiết implementation và gates tại [P5](p5-enterprise-onboarding/README.md).

Native owner setup dùng Frappe reset key có hash/expiry/one-time và /update-password. Local synthetic outbox private thuộc executor; CP API không nhận URL/token. Vận chuyển link đặt mật khẩu vào ERP vẫn dùng hộp thư riêng local synthetic. Xem mục tự đăng ký tài khoản Console cho bước xác minh email ở Control Plane.

## Tự đăng ký tài khoản Console trên WSL

Bản demo WSL hiện bật `shd_console_signup_enabled` và
`shd_console_demo_signup_without_verification`. Mở `/console/sign-up`,
nhập họ tên, email mẫu thuộc `example.invalid` và mật khẩu, rồi chọn **Tạo
tài khoản demo**. Console gọi `complete_demo_console_signup` để tạo Frappe
`Website User` có role `SHD Tenant Owner`. API chỉ nhận POST cùng origin,
khi site synthetic local đang tắt mail. Email đã có giữ nguyên quyền và mật
khẩu. Backend áp dụng giới hạn theo IP/email và chính sách mật khẩu native.

Sau khi khách đăng nhập, **Đăng ký doanh nghiệp** ghi yêu cầu `Requested`.
Admin duyệt rồi worker tạo/kích hoạt site. User ERP trên site doanh nghiệp
thuộc quy trình cấp quyền tenant riêng. Dữ liệu kiểm lại và ảnh nằm trong
[lượt đăng ký demo WSL](../evidence/runs/2026-12-11-console-demo-direct-001/result.json).

### Chế độ xác minh email

Console ưu tiên luồng xác minh bằng link native khi bật `shd_applicant_signup`
và cấu hình đăng ký native sẵn sàng. Chế độ đăng ký thẳng có thể được bật rõ
ràng trên site synthetic WSL để trình diễn. Môi trường tạo mới giữ cấu hình
đăng ký của `develop`; các cờ demo đặt trong site config của runtime WSL.

Khi site bật `shd_console_signup_enabled` nhưng không dùng link native hoặc chế
độ đăng ký thẳng, RPC
`start_console_signup(email, full_name)` và
`verify_console_signup(challenge_id, code, password)` dùng mã 8 chữ số trong
15 phút. Redis lưu HMAC và TTL; mã dùng một lần, tối đa năm lần nhập sai,
giãn cách gửi lại 60 giây. Với site synthetic tắt mail, mã được giao qua Redis
runtime cho operator. Site gửi mail thật dùng Frappe Email Queue. Lượt kiểm
xác minh trước được giữ tại [evidence Console](../evidence/runs/2026-12-11-console-self-signup-001/result.json).

## Final evaluation theo D20

Tám phase chính thức P0–P7; P7 là [Experimental Evaluation & Final Acceptance](p7-experimental-evaluation/README.md). Production cloud/HA/CI-CD/advanced monitoring/DR là Deferred Future Work, không prerequisite local MVP. Model thật NOT RUN theo người dùng. [Final delivery](final-delivery/README.md) dẫn current source/acceptance; historical reports không thay fresh tests.


## FP02 applicant self-registration supplement

Current local implementation adds [native signup/verification](final-hardening/fp02-applicant-registration.md)
and guest `/console/sign-up` plus `/console/complete-registration`. Two protected
User markers track self-registration/native verification; no role before verification.
POST `shd_platform.applicants.register(email,full_name)` returns a generic
verification_required response. POST `shd_platform.applicants.complete` grants the
fixed Owner role only to the authenticated verified applicant. Native User
password/reset-key/session/CSRF remains authoritative; no new password/token format.
Bootstrap adds full_name/signup_available/applicant_pending; old CP sites without
additive metadata retain existing bootstrap behavior and signup-off default.
P5 review/worker/tenant DTOs and existing manual tenants are compatible.

The opted-in synthetic local mailbox is operator-only; native key expiry/single use
remain enforced. External SMTP and current browser evidence are not claimed.
[D23](decisions.md) and [Final Hardening acceptance](final-hardening/acceptance.md)
qualify current state separately from P2/P5 historical results.
