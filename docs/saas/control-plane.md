# Control Plane và provisioning

Status: Active | Scope: thiết kế đề xuất shd_platform | Updated: 2026-12-09

Frappe custom app `shd_platform` chạy trên site riêng. Data Plane nhận cấu hình phiên bản và có adapter nhỏ theo site cho outbox và feature gates. Ứng dụng platform giữ trạng thái mong muốn và receipt thực thi. Executor trong pool thực thi thao tác system qua giao diện nội bộ hẹp. Người dùng console giao tiếp qua whitelisted methods có phân quyền. Các tên DocType và contract bên dưới là đề xuất.

## Mô hình dữ liệu

| DocType | Trường/khóa thiết yếu | Bất biến/quyền |
|---|---|---|
| Platform Tenant | `tenant_uuid` PK, slug, company display, owner ref, region, state, version | Slug unique/reserved khi chờ xác minh. UUID bất biến. Platform Ops cập nhật qua commands. |
| Platform Membership | unique(tenant, principal), role, status, invited/accepted_at | Principal thuộc Control Plane. Account owner quản trị thuê bao của chính tenant. |
| Platform Pool / Site Binding | Pool ID, release cohort, capacity state. Binding gồm tenant, site key, DB ref, pool, generation, installed release, status | Unique site key và DB identity theo pool. Một active binding được đảm bảo bằng con trỏ active trên hàng Tenant có lock/CAS. Giữ lịch sử generation. Chỉ lưu opaque ref đến secret. |
| Platform Domain | unique canonical host, tenant, proof state, cert state, route generation | Chỉ sở hữu domain đã xác nhận mới publish được. Tombstone và cooldown sau retire để bảo vệ URL cũ. |
| Platform Plan Revision / Price Revision | unique(code, revision), feature set, metric, caps, effective interval, currency và integer minor units | Revision đã bán bất biến, thêm revision mới. Theo dõi provider price mapping. |
| Platform Subscription | tenant, plan/price revision, provider refs, status, period UTC, version, effective_at | Unique(provider account, environment, subscription ref). Một subscription hiệu lực được giữ bằng con trỏ trên tenant. Receipt và event ordering riêng. |
| Platform Policy Snapshot | unique(tenant, policy_version), generation, features, quotas, issued/not-before/expiry, signature/key ID, revoke status | Chỉ nhận snapshot xác thực và tăng version. Override có actor/reason/hạn và audit. Scope SaaS feature riêng với Agreement. |
| Platform Provisioning Operation / Step | Operation ID, tenant, generation, kind, desired hash, release digest, current step, state, retries, lease/fence, timestamps. Step unique(operation, code) và result fingerprint | Operation row claim bằng CAS/lock. Operation active theo tenant. Receipt được ghi khi kiểm xong postcondition. Immutable attempts lưu theo số phiên chạy. |
| Platform Request Receipt / Outbox / Inbox | unique(principal, method, key), body hash; outbox event ID và attempts; inbox unique(producer, event_id) | Idempotency receipt + intent/outbox trong cùng commit. Inbox và hiệu ứng trong một commit ở receiver. |
| Platform Usage Event / Rollup | unique(tenant, producer, event_id), metric/version, quantity, event time, recorded time, period, watermark | Source event append-only, correction qua event tham chiếu. Rollup có revision và reconcile. Stream key gồm tenant và producer generation. |
| Platform SaaS Invoice / Billing Event | invoice/period, price revision, currency, quantity, totals, provider refs, adjustment refs; inbox event metadata & hash | Unique tenant/subscription/kỳ/loại phát hành và unique provider invoice reference. Invoice đã phát được điều chỉnh bằng adjustment có audit. |
| Platform Audit / Backup Catalog | actor/workload, op, tenant, generation, correlation, result code, timestamp; manifest refs, checksum, checkpoint/version | Ghi audit append-only kèm xuất log sang storage giới hạn quyền sửa. Backup catalog lưu metadata, dữ liệu và khóa ở kho riêng. |

~~~mermaid
erDiagram
    TENANT ||--o{ MEMBERSHIP : authorizes
    TENANT ||--o{ SITE_BINDING : deploys
    POOL ||--o{ SITE_BINDING : hosts
    TENANT ||--o{ DOMAIN : verifies
    TENANT ||--o{ SUBSCRIPTION : owns
    PLAN_REVISION ||--o{ PRICE_REVISION : offers
    PRICE_REVISION ||--o{ SUBSCRIPTION : prices
    SUBSCRIPTION ||--o{ SAAS_INVOICE : bills
    TENANT ||--o{ POLICY_SNAPSHOT : receives
    TENANT ||--o{ USAGE_EVENT : meters
    TENANT ||--o{ OPERATION : requests
    OPERATION ||--o{ STEP_ATTEMPT : records
    TENANT ||--o{ BACKUP_MANIFEST : protects
~~~

Binding là identity của một deployment. `generation` là epoch của binding phục vụ route, fencing và restore. Giữ cùng binding khi suspend/resume, tăng version của policy/route publication. Tăng generation và cấp binding mới khi chuyển pool/restore thay writer. Với provision đang thất bại mà thay manifest, cấp epoch mới sau drain và reconcile tài nguyên, lưu lịch sử. Tham chiếu giữa DocTypes platform dùng UUID hay Link local. Giá trị trỏ tài nguyên tenant đi qua opaque binding, tránh foreign key xuyên database.

## Lifecycle và routing

~~~mermaid
stateDiagram-v2
    [*] --> Requested
    Requested --> Verified
    Verified --> Provisioning
    Provisioning --> Active
    Provisioning --> Failed
    Failed --> Provisioning: same desired hash and generation
    Active --> Suspended
    Suspended --> Active: reinstate and health check
    Active --> Offboarding
    Suspended --> Offboarding
    Failed --> Offboarding
    Offboarding --> Archived
    Archived --> Purged: retention and approved purge
~~~

| State | Điều kiện và hiệu ứng |
|---|---|
| Requested / Verified | Xác minh account owner, slug/domain, profile/region. Activation cần quota pool và bootstrap manifest duyệt. Chưa mở route. |
| Provisioning / Failed | Quản trị chỉ thấy bước, nguyên nhân đã lọc và operation ID. Retry cùng desired hash. Nếu thay desired state, drain operation, tăng generation và re-verify. |
| Active | DB/apps/files/config đã kiểm, tenant owner claim mời theo Frappe, route certificate và health đã xác minh. Enable scheduler có kiểm identity và policy. |
| Suspended | Có reason `payment`, `operator` hoặc `security`. Payment delinquency đi qua grace period trước khi suspend. Suspend đưa route về trang trạng thái và dừng admission của tenant jobs/AI, cho transaction đã admission hoàn tất hoặc rollback theo giới hạn, ghi trạng thái drain. Resume yêu cầu qua health và bảo đảm event version mới. |
| Offboarding / Archived | Freeze và thu hồi route, job dispatch, service credentials, upload/export mới. Kênh export riêng có quyền, archive snapshot đúng tenant, retention theo hợp đồng và pháp luật được xác nhận, tombstone domain. |
| Purged | Operation hủy riêng có hai người duyệt, hết hạn lưu trữ, legal hold đã giải quyết, receipt qua DB/file/index/backups theo retention policy. Không đưa purge vào retry đền bù tự động. |

Subscription state `trialing → active → past_due → canceled` (có thể quay lại Active khi reconcile Payment). Subscription đặt *desired change*, operation mới có quyền cập nhật tenant state và route. Một webhook đến trễ không tự đổi route của tenant đang bị khóa bảo mật. Suspend chỉ báo hoàn tất khi ingress, scheduler/worker dispatch và site policy đã xác nhận cùng version. Nếu một replica mất kết nối, loại khỏi route/service trước khi xác nhận hoàn tất.

## Worker, lease, retry và recovery

1. Control Plane kiểm membership/role, policy và expected version, khóa tenant row để reserve domain/pool và ghi operation/receipt/outbox. Trả operation ID sau commit. Delivery ít nhất một lần, reconciler quét operation chưa có dispatch và lease hết hạn.
2. Claim theo DB clock và cấp monotonic fencing token. Payload theo allowlist gồm operation ID, site key do registry cấp, generation, pool, artifact/profile digest, step và thời hạn. Worker chạy identity riêng trên queue provisioning. Executor xác minh chữ ký/workload, generation, pool, fence, domain binding và state. Mỗi resource write dưới lock riêng hoặc CAS/generation precondition ở hệ thống đích. Khi backend thiếu CAS, serialize đường ghi, giữ ownership đến khi thao tác kết thúc và reconcile kết quả không rõ trước khi cho attempt mới.
3. Executor chỉ có các động từ `allocate_site`, `install_release`, `apply_bootstrap`, `verify_site`, `publish_route`, `set_dispatch`, `archive_site`. Cấu hình dựa trên enum/manifest schema và server-generated paths. Mỗi call kiểm postcondition của bước trước và receipt theo operation/step/desired hash. Routing/DNS broker chỉ cấp quyền cho zone/record đã reserve. DB broker tạo DB và DB user chỉ có scope một tenant, nhận short-lived quyền quản trị trong sandbox phù hợp. Quyền Administrator cần bởi hook/Bench chỉ cấp bên trong action bootstrap có giám sát, chạy trên **site đích**, không lộ credential cho web/Control Plane worker.
4. Chạy theo thứ tự **allocate** (site dir + DB identity + per-site secret) → **install** (release đã ký + `new-site`/ERPNext/SHD, scheduler tắt) → **bootstrap** (validate → apply → reconcile DB/config, owner invite một lần) → **verify** (DB identity, app versions, profile, ACL, keys, file/route và scheduler config) → **publish** (versioned route vào tenant maintenance state) → **activate** (mở ingress/dispatch bằng authorization version và xác nhận). Adopt site có workflow riêng với read-only validation và approval cho existing data. [Gap bootstrap](current-state.md#các-file-trọng-tâm)
5. Sau timeout/worker crash, mới lấy lease sau khi kiểm system-of-record theo step. Ví dụ DB đã tồn tại thì kiểm ownership marker và user grants, cài app đã xong thì kiểm manifest/app version, route đã publish thì so generation và receipt từ ingress. DB commit rồi ghi file thất bại thì dùng manifest hash kiểm record hiện hữu và ghi lại config nguyên tử. Không tạo site thứ hai khi thư mục/DB đã tồn tại mà ownership chưa rõ. Thay đổi bất ngờ chuyển ManualReview với site cách ly.
6. Retry lỗi tạm theo exponential backoff có jitter, cap thời lượng/lần (đề xuất 5 attempts tự động trong 30 phút, kiểm ở P2). Lỗi validation, conflicting ownership và sai release giữ trạng thái Failed/ManualReview. Manual retry có reason, audit và cùng desired fingerprint. Compensation tự động chỉ thu hồi route/invitation chưa dùng, stop dispatch và cách ly tài nguyên đã xác nhận thuộc operation. Cleanup destructive theo lifecycle. Worker cũ đã mất lease không được viết receipt, đổi route hay tiếp tục step. Giữ correlation xuyên từng attempt và audit kết quả sanitized. Recovery từ mất Redis dùng operation/outbox DB.

## Hợp đồng mới Platform API v1

Triển khai trên `/api/method/shd_platform.api.v1.<method>` của Control Plane, trừ đường webhook riêng. Frappe RPC success bọc `message`. Success payload chứa `api_version: 1`, `request_id`, `data`; lỗi app được chuẩn hóa tại adapter thành `error.code`, `retryable` và `request_id` với HTTP status tương ứng. HTTP 202 trả về sau commit của operation dài, sử dụng `get_operation` polling có backoff. Adapter/hook auth errors của Frappe vẫn được kiểm trong contract P2. Pagination theo opaque cursor ràng buộc scope/sort; UUID và UTC RFC3339. `idempotency_key` là trường ngoài payload cho RPC mutation của console. Digest canonical của intent, actor và method được ghi cùng receipt. Mutation đổi trạng thái yêu cầu `expected_version`. Key cũ và hash trùng trả cùng resource ID sau re-auth, khác hash trả 409; xung đột version trả 409.

| Method | Contract đề xuất | Principal |
|---|---|---|
| POST `request_tenant` | `slug, display_name, region, profile_id, idempotency_key` → 201 tenant/version/state Requested. Identity lấy từ session. | Verified signup principal. |
| GET `get_tenant`, `list_tenants` | `tenant_id` hoặc `cursor, limit` → state, domain, plan, ops summary, version. Filter quyền ở query. | Platform Ops hoặc owner có membership. |
| POST `request_operation` | `tenant_id, kind, expected_version, reason, idempotency_key` → 202 `operation_id, state`. Actions enable/suspend/resume/retry/archive giới hạn theo state và actor. Purge có approval flow riêng. | Ops có role phù hợp, self-service chỉ hành động đã grant. |
| GET `get_operation` | `operation_id` → tenant, state, step, attempts, retry_at, safe error. | Ops hoặc owner cùng tenant với DTO giới hạn. |
| POST `change_subscription` | `tenant_id, plan_revision, expected_version, idempotency_key` → pending change và checkout ref nếu cần. | SaaS Account Owner/Billing. |
| GET `get_billing_summary` | `tenant_id, period` → subscription state, usage watermark, invoice/checkout refs được phép. | Billing hoặc owner cùng tenant. |
| GET internal `get_policy` | Auth bằng workload/site credential, `If-None-Match` → snapshot/304. Binding server-side từ caller đến tenant và generation; không tin tenant field caller. | Site workload. |
| POST internal `ingest_usage` | Bounded list `event_id, metric, metric_version, quantity, occurred_at, producer_version`, trả ack/duplicate theo ID; sai fingerprint conflict. Tenant lấy từ binding, mismatch reject batch. | Site workload có usage scope. |
| POST provider webhook | Kênh dedicated, xác minh signature trên raw body và timestamp bằng secret của provider account/env. Ghi inbox unique trước ack, reconcile canonical state provider. | Payment provider. |

Các lỗi mới gồm 400 schema, 401 chưa xác thực, 403 thiếu quyền hành động, 404 ID ngoài scope hoặc không tồn tại, 409 conflict, 429 giới hạn lưu lượng, 503 dependency tạm gián đoạn. Response/log bỏ stack trace, secret, đường nội bộ và dữ liệu ERP. Webhook receipt và job receipt dùng identity riêng với idempotency của console. Platform workers dùng service auth có audience, tenant/pool scope, expiry và chống replay; protocol thực thi là internal.

Ví dụ request từ Platform Ops có session, CSRF và quyền suspend. Cả việc request và retry sau mất response đều trả cùng operation ID khi actor, key và payload khớp. HTTP 202 chứng tỏ operation đã được chấp nhận.

```http
POST /api/method/shd_platform.api.v1.request_operation
Content-Type: application/json

{
  "tenant_id": "11111111-1111-4111-8111-111111111111",
  "kind": "suspend",
  "expected_version": 12,
  "reason": "Operator-requested maintenance",
  "idempotency_key": "4701fd17-34e6-4a35-9b12-6ecfe46b4ad6"
}
```

```json
{
  "message": {
    "api_version": 1,
    "request_id": "rq-000041",
    "data": {
      "operation_id": "22222222-2222-4222-8222-222222222222",
      "state": "Queued"
    }
  }
}
```

## Subscription, entitlement và usage

- **Policy snapshot**. Control Plane ký các feature/cap cho tenant+generation với version, effective date và TTL. Site/edge nhận qua private channel, xác minh issuer/audience/version và cập nhật nguyên tử. Pilot P2 dùng snapshot mặc định. P5 thêm policy từ plan/override. Core ERP tiếp tục theo route active đã xác thực trong cửa sổ continuity có cấu hình, kể cả khi entitlement service lỗi. Feature tính phí có admission mới như model/embedding giữ last-good đến hết TTL rồi từ chối; billing/provision commands chờ Control Plane. Explicit revoke version thắng snapshot cache. Thời gian hội tụ và TTL là thông số nghiệm thu P5/P7.
- **Metering**. Chọn đơn vị rõ (active seats tại kỳ, AI input/output tokens thực, bytes lưu trữ theo snapshot), có version và event time UTC. Bắt đầu metering ở chế độ đối chiếu. Mỗi producer ghi transactional outbox cho facts DB hoặc durable intent/receipt cho external call. Bảo toàn provider request ID, actual usage và trạng thái Unknown sau timeout. Reconcile manual/provider trước khi tính charge từ outcome chưa chắc chắn. Reservation quota AI nguyên tử theo tenant+metric+period, reconcile actuals và giải phóng reservation có TTL/receipt. Tách guard quota khỏi billing ledger, metric delivery ít nhất một lần.
- **Billing**. Sum theo tenant/metric/kỳ và price revision, dùng integer minor units, reference hóa đơn/charge tại provider, webhook duplicate/out-of-order chỉ cập nhật theo canonical reconciliation. Close kỳ tại watermark, late events vào revision/adjustment có audit. Refund, proration, thuế, hóa đơn hợp lệ và retention phải qua provider/policy review theo thị trường trước charge thật. Tenant M07 giữ logic giá/dịch vụ và ledger riêng. Bật tính phí sau khi shadow rollup khớp canonical invoice theo test.
