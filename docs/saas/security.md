# Bảo mật và cách ly tenant

Status: Active | Scope: P1–P7 local theo layer, hardening Future Work đề xuất | Updated: 2026-12-10

Tenant được chọn tại ingress trước authentication. Frappe session/auth xác định actor trong database đã chọn, sau đó ERPNext permissions và M10 quyết định action và scope. Một sản phẩm cung cấp đầy đủ M01–M10; license và technical limits không cấp quyền ERP. AI cần policy vận hành hợp lệ và actor vẫn phải được phép đọc equipment, evidence và scope tool hiện tại. Tenant mặc định AI off; P6 chỉ opt-in theo site/provider/actor policy. P7 fresh boundary27checks và governance/recovery44checks PASS; [acceptance hiện hành](p7-experimental-evaluation/acceptance.md) tách model thật NOT RUN. [Hiện trạng F03–F09](current-state.md#danh-mục-phát-hiện-và-điều-kiện-giải-quyết)

## Boundary P2 đã triển khai

Control site/DB/session và Redis tách Data Plane. Admin chỉ có quyền metadata, Owner chỉ tenant có membership Active; native CRUD của các DocType platform bị chặn ngoài command handlers. Idempotent replay kiểm lại quyền trong current locking read, không dùng snapshot RR cũ. Các mutation có CSRF, key/hash, expected version, reason và audit. Không có credential database/root/ingress trong DTO.

Worker UID chỉ đọc Control realm và capability executor; không đọc Data config/broker/signing/operator credentials. Executor UID độc lập nhận HMAC envelope với audience/TTL/nonce, kiểm DB lease/fence/last operation/generation/owner/binding và allowlisted step. Broker DB chỉ USAGE + EXECUTE trên procedure `SQL SECURITY DEFINER` cố định: tên database/principal được suy ra từ binding, ledger ownership và secret hash; không nhận arbitrary SQL, không DROP. Native installer chạy trong subprocess riêng, khác các web workers.

Ingress chỉ công bố site đã verify. Registry HMAC/generation, pool lock, `nginx -t`, atomic symlink, reload/health và last-good rollback; policy config thuộc executor, backend không ghi được. Data HTTP và native `before_job` đọc policy tươi; scheduler chỉ đọc projection được xuất. `/files/` và internal `/protected/` qua `auth_request` để tránh alias tĩnh bỏ qua expiry; permission parent/native File tiếp tục có hiệu lực. Job đã admission được hoàn tất; queued job kiểm lại policy ở lúc bắt đầu. Disable policy thu hồi native sessions.

**Giới hạn local**: các UID/file/DB denials chứng minh quyền được kiểm trong run, không chứng minh containment trước RCE hoặc malicious application code. Cùng WSL kernel, Windows source mount, interop, PID/process metadata và shared Data runtime vẫn thuộc trusted pool. Future Work cần container/VM PID+mount isolation, code read-only, mạng/vault, hạn chế metadata và kiểm argv của native installer. Local HMAC keys dài hạn, operator accounts và synthetic credentials không thay workload identity/MFA/invite production. Audit append-only ở API boundary, chưa WORM trước root. Không tuyên bố production hardening từ test local. [Control Plane](control-plane.md) · [Bằng chứng P2](p2-control-plane/README.md)

## Authentication flow

~~~mermaid
sequenceDiagram
    participant B as Browser
    participant E as Tenant ingress
    participant F as Frappe site tenant
    participant M as M10 + ERPNext
    B->>E: HTTPS known tenant host
    E->>F: Internal route by canonical host and generation
    F-->>B: Frappe login or private SPA shell
    B->>F: Existing Frappe sign-in on same host through ingress
    F-->>B: Host-only Secure HttpOnly sid cookie
    B->>E: Same-origin RPC plus CSRF token for POST
    E->>F: Verified site context
    F->>M: Validate user, role, scope and command binding
    M-->>B: Scoped data or permission error
~~~

- Frappe login riêng theo host, role landing và redirect tương đối đã kiểm. Bootstrap shell từ Frappe cấp CSRF token đúng session cho frontend. Cookie `sid` host-only, `Secure`, `HttpOnly`, `SameSite=Lax` theo kiểm sau TLS proxy. Không chia cookie theo parent domain. Giữ CSRF check và origin chặt, bao gồm các POST đọc. Vite dev chỉ proxy đến synthetic site được chọn, có kiểm Host. [Frappe auth v16.33.1](https://github.com/frappe/frappe/blob/v16.33.1/frappe/auth.py)
- SaaS Console có origin và session riêng cho platform. Account owner là membership của Control Plane, tenant admin là User tại Data Plane. P2 accounts được operator chuẩn bị; chưa public signup/invite delivery. Production invite cần one-time/hạn ngắn, audit và xác minh đích ở Future Work. Console chỉ liên kết đến host hợp lệ, người dùng qua login của site. OIDC có thể bổ sung sau bằng auth code + PKCE và mapping issuer/subject/membership; chưa triển khai SSO.
- Service auth mục tiêu dùng identity short-lived và scope nhỏ theo từng plane, tenant/pool, audience và environment. Người quản trị platform mặc định chỉ truy cập metadata vận hành/onboarding, không được quyền ERP. Khi cần hỗ trợ data plane, workflow cấp named access tạm thời theo tenant, có phê duyệt, hết hạn và audit; workflow này chưa triển khai trong P5. Break-glass/MFA quản trị là gate production (Deferred Future Work).

## Ranh giới và kiểm soát

| Bề mặt | Kiểm soát đề xuất | Oracle ở staging |
|---|---|---|
| Host, DNS, realtime | Canonicalize host, đồng thuận TLS/SNI, allowlist chính xác, loại header định tuyến/forwarded từ client, chỉ trusted ingress được đặt site header cho backend. Unknown, suspended và drift generation có route policy rõ. Cấm direct reachability backend, file roots, DB và Redis. Socket handshake xác thực session và site route đồng nhất với HTTP. | Unknown host không vào ERP, mọi session/notification chỉ vào tenant đã bind. Ghi test với hai site synthetic có user và ID trùng. |
| Quyền ERP/M10 | Giữ hook trên native và SHD list/doc, tái kiểm grant/authority/state/assignment tại command và lúc replay. Dữ liệu UI, name/path, flags và query params đều chưa đáng tin. Profile Role/Company/Contact Authority test trong mỗi site, ngay cả với người dùng kiêm role. | Cùng thao tác Desk và React có kết quả giống nhau. Revocation chặn truy cập mới, truy cập tệp và replay, không thay đổi ledger vì thao tác bị từ chối. |
| Session và HTTP cache | Cookie host-only, CSRF token trong bộ nhớ phiên, CSP và referrer policy, no-store cho shell/session/login/API/private files, versioned static assets có hash. Logout/quyền đổi xóa state, taint/in-flight cache. Lọc exception và error metadata. | Hai tab A/B không chia kênh logout/bộ nhớ dữ liệu. Sau logout hoặc revoke, access bị chặn theo semantics đã kiểm của Frappe và app. Proxy không phát response private từ cache. |
| DB/Redis/workers | DB login scope database site, credentials riêng, clear context trong finally, kiểm site và provisioning generation tại adapter/job admission, tenant+generation cho custom Redis key/lock/rate limiter. Frappe `make_key` cho cache API liên site, kiểm method thô. Hạn mức queue per tenant, `after_commit` cho outbox; replay safe và check state khi bắt đầu. | Hai site trùng job/run/generation/work order ID, jobs xen kẽ thực thi đúng DB. Scheduler/recovery dừng nhận việc sau suspend, queued job bị chặn tại admission. |
| File | File private trong filesystem/site mount hoặc object namespace có IAM theo site/pool. Giữ quyền parent và private guard, content hash, MIME/size, scan và retention. Ingress phân biệt /assets, /files, /private/files. Khi chuyển object storage, tạo URL ngắn hạn sau khi authorize và giới hạn tài nguyên, proxy nếu quyền phải thu hồi tức thì. | Tên file giống nhau ở A/B cho đúng hash mỗi site; principal sai scope không tải được bằng URL trực tiếp, snapshot restore giữ nguyên liên kết và privacy. |
| Secret và network | Secret manager, scope/workload identity và rotation cho DB, signing key, account delivery và AI, reference trong CP/job/config. Package/image public không chứa secrets; redaction cho CLI/monitoring. Dùng network rules tách CP/web/worker/executor. | Tenant DB user chỉ thấy DB của tenant; non-provision worker không có quyền create DB hoặc đổi route. Rotation chạy kiểm với canary, không ghi token vào evidence. |
| Audit/privacy | Audit ghi correlation ID, tenant UUID/generation, actor ID, action và outcome. Hạn chế xuất DTO/customer data ra platform logs. Hạn chế access và retention riêng cho ERP, usage, support và backups. | Reconstruct một operation từ intent đến state sau redaction; restore chỉ với approver/target hợp lệ, truy cập đã audit. |

Site-per-DB là ranh giới dữ liệu và kết nối. Các site trong cùng pool vẫn chia sẻ process/runtime và có thể chia sẻ Redis/queue, host tài nguyên. Isolation giữa tenant phụ thuộc trusted app và operator trong pool. Tenant có yêu cầu blast radius riêng dùng pool/DB instance/credentials riêng theo policy. Custom code/Server Script và app install do platform kiểm soát. Tenant admin được cấp quyền cấu hình đã hỗ trợ theo profile, quyền chạy code/sysadmin dành cho vai trò vận hành.

## AI và RAG

1. **Admission**. Kiểm entitlement hiệu lực, service identity và budget ở create run, step phục hồi, upload/index, embed/retrieval và mọi model invocation, kể cả standalone assistant. Revalidate actor/grants, source revision và approval binding qua code hiện tại. Giữ model, profile, region và policy version trong receipt run, khi thay profile thì xử lý resume rõ ràng.
2. **Provider**. Chọn profile per tenant từ pinned allowlist, ưu tiên IAM workload role hoặc broker TTL ngắn cấp scope theo tenant/model/region. Profile thiếu thì báo unavailable. Quota per tenant và global concurrency hạn chế noisy neighbor. Kiểm hợp đồng dữ liệu/provider region trước enable, thu metadata usage tối thiểu, không bật full prompt/output log cho pool mặc định. [Bedrock invocation logging](https://docs.aws.amazon.com/bedrock/latest/userguide/model-invocation-logging.html)
3. **Corpus**. Giữ knowledge, vector, prompt/evidence, approval và Agent Run trong site. Chỉ embedding source đã qua kiểm quyền/trạng thái parsing. Bảo vệ ngày hiệu lực, content hash và Active generation. Delete/revoke loại nguồn ngay khỏi retrieval/citations, xử lý reindex/retention có receipt. Test generation ID trùng để bắt khóa Redis ở F05.
4. **Scale**. Nếu độ bao phủ hoặc latency không đạt khi benchmark, thử dedicated index/collection mỗi tenant với credential giới hạn, tenant+generation trong index/queue/cache, lọc company/customer/site và hiệu lực trước retrieval, reread source tại site trước trả câu trả lời hoặc dùng tool. Tạo shadow index và so recall/freshness/ACL trước switch. DB vẫn giữ source-level authority. Restore rebuild theo manifest và publication flags, chỉ serve generation sau completeness check.
5. **Guardrails**. Giữ tool allowlist, validation input, approval và provenance. Prompt/doc untrusted được loại hoặc đóng gói đúng ranh giới, replay commit vẫn yêu cầu thẩm quyền, không thêm write path qua model. Phase test provider mock kiểm denial, timeout, identity drift, receipt và redaction. Chỉ pilot live provider sau khi test staging và duyệt policy. [Agent storage](../../apps/smart_helpdesk/smart_helpdesk/agent_storage.py) · [Agent proposals](../../apps/smart_helpdesk/smart_helpdesk/agent_proposals.py) · [RAG](../../apps/smart_helpdesk/smart_helpdesk/rag.py)

## Customer Portal P3

React dùng native tenant session/CSRF; backend adapter tái dùng scope queries và per-record permits. `command_outcome` chỉ đọc receipt của actor, recheck saved scope ngay cả sau rollback flag. Timeline không trả payload, actor hoặc raw event; File list kiểm cả parent và native File ACL. UI route guards không cấp quyền. [Security isolation P3](p3-customer-portal/security-isolation.md) liên kết ca cross-site SID, repeated emails/equipment/private-file names, hai customer scope/site, revoked authority/grant/session, stale quote và admission. Không gọi paid AI/provider.

Nginx local executor dùng private0700 `registry/nginx-temp/{client,proxy}` cho request/response buffering; không dùng directory distro mà UID này không được ghi. Giới hạn body8MiB, signed routing/admission và registry publication không thay đổi. Request lớn201 dòng đã phát hiện lỗi permission và được kiểm lại qua HTTPS sau sửa; không tăng quyền web/worker hoặc sửa registry manifest bằng tay.

## P5 approval và account delivery — Verified local synthetic

Admin-only confirm/reject dùng existing atomic receipt/row version/command guard; applicant không thể chọn owner khác hoặc gọi provisioning shell. Auto-activate chỉ cho request Verified đã gắn approver, không dựa payment/expiry giả. Legacy license fields vẫn là technical admission và không cấp quyền ERP. NULL expiry là hợp lệ; bounded legacy expiry vẫn enforce.

Request details/history chỉ owner membership Active hoặc Platform Admin được đọc; query/filter/cursor scope nằm server, không frontend route guards. Native reset URL là bearer secret: private executor mailbox mode0600, không response/audit/receipt/source/evidence. Browser snapshot phải redact query key, không chụp password fields đã điền; dùng native one-time reset thay auth mới. Local mailbox không chứng minh SMTP delivery. Source/runtime evidence và giới hạn trong [P5](p5-enterprise-onboarding/README.md).

## P6 AI boundaries

[P6 architecture/threat model](p6-ai-multi-tenancy/architecture.md) và [governance](p6-ai-multi-tenancy/governance.md) là nguồn chuẩn cho namespace/provider/usage/approval. Native Knowledge/File permissions, managed per-site credentials và admission/reservation đã implement; actual scope/negative evidence tại [acceptance](p6-ai-multi-tenancy/acceptance.md). Không suy live/production safety từ stub.

## Final evaluation theo D20

Tám phase chính thức P0–P7; P7 là [Experimental Evaluation & Final Acceptance](p7-experimental-evaluation/README.md). Production cloud/HA/CI-CD/advanced monitoring/DR là Deferred Future Work, không prerequisite local MVP. Model thật NOT RUN theo người dùng. [Final delivery](final-delivery/README.md) dẫn current source/acceptance; historical reports không thay fresh tests.

## FP01 Customer Access Grant — conditional scope contract

[SaaS-D22](decisions.md) giới hạn target `AIS Customer Portal` vào grant có
Company/Customer hợp lệ và quan hệ qua SHD Site; Site/Warehouse cụ thể phải khớp.
Customer rỗng không bao giờ là Company-wide grant cho Portal, kể cả legacy grant
hoặc role thêm sau issuance. Validation ở `operations.register` và native validate
hook; bộ lọc chung `security.grants` bảo vệ document/list/portal/AI/native SHD-origin
consumers. Customer scope là explicit management-issued delegation, không suy từ
email hoặc Contact Authority. Authority approve/accept vẫn là gate độc lập.

Staff System User không có Portal role vẫn được cấp grant Company-wide và nhiều
internal roles hợp lệ. Portal trộn AIS internal roles bị reject khi lưu User,
legacy conflict không dùng được SHD grants. Schema Customer vẫn optional cho staff;
không đổi DocPerm/native ERP permissions hoặc tenant site/database boundary.
Audit read-only, không tự sửa legacy grants. [FP01 review](final-hardening/fp01-customer-access-grant.md)
ghi source, native regression và residual risks; Daybreak scan BLOCKED, chưa có
fresh HTTP/browser/production signoff.

### Customer Portal role in the WSL SaaS demo

Install and migrate both reconcile `AIS Customer Portal.desk_access` to zero
even when Frappe created the Role during DocType import. Saving the Role through
Frappe recalculates affected user types and revokes sessions when a customer
becomes a Website User. Staff Desk eligibility remains determined by the user's
other roles. In the WSL demo, a fresh customer session opened its allowed Portal
record and received HTTP 403 for Desk routes. Both tenant administrators opened
Desk successfully. [Local regression](../evidence/runs/2026-12-11-saas-portal-desk-role-001/result.json)
