# Lộ trình triển khai và nghiệm thu SaaS

Status: Active | Scope: tiêu chí tám phase P0–P7 và trạng thái implementation | Updated: 2026-12-10

P0/P1 Verified trong profile local synthetic tại [pack P0/P1](p1-multi-tenancy/README.md). P2 Verified local, P2_COMPLETE=YES/P3_READY=YES tại [pack P2](p2-control-plane/README.md); P3_COMPLETE=YES/P4_READY=YES local synthetic tại [pack P3](p3-customer-portal/README.md), với core32 bước trên final source/bundle và gate security/recovery/regression/docs được map. P4 Verified local, P4_COMPLETE=YES/P5_READY=YES tại [pack P4](p4-operations-technician/README.md), với raw formatting-oracle FAIL và same-run review được giữ công khai. P5 đã verified local tại [pack P5](p5-enterprise-onboarding/README.md). P6 được ủy quyền bằng prompt mới: implementation/native tests có tại [pack P6](p6-ai-multi-tenancy/README.md), browser BLOCKED và live model NOT RUN; P6_COMPLETE=NO. D20 mở P7 Experimental Evaluation & Final Acceptance làm phase cuối; production operations chuyển Future Work. Quyết định một sản phẩm và Orbit được cập nhật vào tiêu chí, không sửa evidence lịch sử. Fresh wrapper P1 bổ sung đạt109/109 PASS. Mỗi phase dưới giữ mục tiêu, scope/files/dependencies, acceptance/tests/regression, deliverables, rủi ro và rollback; current run khác kế hoạch. Trạng thái chung ở [delivery tracker](../delivery/README.md).

~~~mermaid
flowchart LR
    P0["P0 SaaS Readiness"] --> P1["P1 Multi-tenancy Foundation"]
    P1 --> P2["P2 SaaS Control Plane"]
    P2 --> P3["P3 React Customer Portal"]
    P3 --> P4["P4 React Operations & Technician"]
    P2 --> P5["P5 Enterprise Onboarding & Access Approval"]
    P5 --> P6["P6 AI Multi-tenancy & Resource Governance"]
    P4 --> P7["P7 Experimental Evaluation & Final Acceptance"]
    P5 --> P7
    P6 --> P7
    P0 -. "frozen baseline and protocol" .-> P7
~~~

P7 thực nghiệm local trên hạ tầng đang có. Không có dependency vào production deployment/cloud/HA/DR hoặc model trả phí. Live model giữ NOT RUN theo người dùng; native/HTTP/contract và UI evidence có gates riêng. Không tự thêm phase sau P7. [D20](decisions.md) thay roadmap cũ, historical handovers giữ kết quả tại mốc phase.

## Cổng hồi quy dùng chung

| ID | Suite giữ lại và outcome cần chứng minh |
|---|---|
| R-DOC | `python scripts/docs/check_docs.py`, unit checker, link và diagram, version/decision/phase refs đồng nhất. |
| R-DOM | Bench native và C delivery, B02–B07, IC-01/02/03/04/06/07 theo phần ảnh hưởng. DC-01…07 theo domain design. Đặc biệt concurrent hold, idempotent replay và revoke, approval stale, one invoice per binding, Return/PO/Payment và Bin/SLE/GL. Business outcome và source IDs giữ parity. |
| R-SEC | Tenant A/B dùng same email, same business document names, same file basenames, trùng command key và job IDs. Kết hợp user Guest, Portal, Dispatcher, Technician, Accountant, Manager, tenant admin, service users và platform operators. So direct read/list, download, notifications, jobs, login/CSRF/logout, capability và mutation. Oracle có positive control, denial và số trước/sau authoritative. |
| R-UI | UI parity theo luồng M01–M10 ở phạm vi sửa, browser thực qua site synthetic, desktop/mobile. Ghi từng bước với ảnh, expected/actual và source IDs, như quy tắc dự án. |
| R-OPS | Fresh install/upgrade/rerun/canary/restore và fault recovery, với DB/files/version/keys, default deny, state transitions và operation receipts. |
| R-AI | Agent/approval/receipt/conflict, RAG active/revoke, schema contracts offline, scoped tools và provider scenarios. Live test tách khỏi mock. |

[Hợp đồng domain](../design/05_domain_workflow_contracts.md#6-hợp-đồng-kiểm-thử-domain) · [C acceptance](../delivery/c01-c06/acceptance.md) · [Quy tắc browser](../governance/testing.md) · [Bench runner](../../scripts/tests/run_bench_checks.py) · [Evidence convention](../evidence/README.md)

## P0 — SaaS Readiness

- **Mục tiêu**. Đóng băng baseline đo được và phân biệt cấu hình tenant, role ID kỹ thuật, branding và synthetic fixtures. Xác minh profile Company/currency/timezone đang hỗ trợ. F01, F02, F08, F10, F11.
- **Phạm vi**. Lập inventory deployment, config precedence, vai trò, auth, job, data/file bindings, pin upstream và contract. So Console expectations với C01–C06. Tách copy AIS khỏi UI pilot qua config/label tương thích, giới hạn seed và config staging. Xây fixture A/B có cùng ID, profile VND/rounding đúng baseline, Company/branding khác và quyền khác. Capture baseline R-DOM và KPI latency cho P7.
- **File và dependency**. `hooks.py`, `schema.py`, `demo.py`, `provision.py`, `commercial.py`, `public/js/operations.js`, `deploy/*.example.json` là điểm kiểm compatibility. Thay branding/fixture ở nơi tương ứng khi cần, giữ các role ID. Chuyển ví dụ credential Docker sang placeholder. Thêm fixtures/runner `scripts/tests/saas/`. Phụ thuộc phiên bản ứng dụng ghim, baseline C và Bench synthetic.
- **Acceptance**. Có baseline snapshot mã/schema/API, catalog config classification và owner, seed guard scoped, bộ A/B lặp lại được. Mọi constraint unsupported như currency khác được ghi rõ; chưa tuyên bố profile đó được hỗ trợ.
- **Test cases và hồi quy**. P0-T1 tạo hai fixture có Company khác, cùng dữ liệu ID và role names. P0-T2 khởi tạo profile thiếu/không hợp lệ, từ chối bootstrap trước mở route. P0-T3 scan artifact/config mẫu, không có secret thật hoặc seed tự chạy. Chạy R-DOC, R-DOM và snapshot contract diff.
- **Deliverables**. Baseline measurement, config map, fixture manifest, regression report, profile matrix, proposal decision updates.
- **Rủi ro / rollback**. Đổi role string vô tình chặn user hoặc tài chính bị đổi precision. Giữ ID/policy, git revert list label/config change; rebuild fixtures trên site synthetic, rollback theo version baseline.

## P1 — Multi-tenancy Foundation

- **Mục tiêu**. Chứng minh hai site thực được cách ly khi dùng chung code/pool, có riêng DB principal, session và storage. F02–F07, F10/F11.
- **Phạm vi**. Registry khai báo tĩnh phục vụ staging trước CP, verified ingress mapping, TLS, host header, private networking, realtime, Redis raw key/lock audit, queue admission, service identity per-site, scheduler boundaries. Cài/migrate/rerun trên hai site. Namespace raw RAG lock hoặc chứng minh Redis endpoint riêng trước bật path đó.
- **File và dependency**. `infra/ingress/`, `infra/deploy/`, `infra/images/`, `scripts/tests/saas/`. Kiểm/chỉnh hẹp quyền bootstrap và dispatch ở `install.py`, `hooks.py`, `tasks.py`, `rag.py` nếu có gap. Giữ domain code và API. Cần P0, wildcard staging DNS/cert, DB và Redis synthetic.
- **Acceptance**. Hai site chạy cùng pool, không có leakage quan sát được và mọi positive control hoạt động. Cùng process worker có thể xử lý A→B, site nào bị pause thì job site ấy không được admission. Cron/email/realtime và role state độc lập. Fresh install và migrate legacy chạy lại ổn định. CI log không có bí mật.
- **Test cases và hồi quy**. P1-T1 host đã biết/không biết và header không đáng tin đi đúng edge policy; cookie/CSRF A/B có oracle host. P1-T2 đọc list/doc/file, private file checksum và realtime A/B. P1-T3 trùng actor/ID/key/lock dưới parallel job, thử Redis và worker restart; RAG test kiểm đi qua lock độc lập, không gọi provider thật. P1-T4 quyền DB chỉ trong site và scheduler suspend/restore. Chạy R-DOM, R-SEC và R-OPS.
- **Deliverables**. Staging topology, bootstrap site, kiểm isolation/permissions và evidence scheduler/cache/file.
- **Rủi ro / rollback**. Routing sai, lock cross-tenant hoặc socket leak. Chặn host ảnh hưởng, disable scheduler/AI, phục hồi config registry/ingress đã ký và giữ site A có route riêng khi cần. Tách Redis/pool trước retest nếu lỗi từ hạ tầng chung.

## P2 — Control Plane

- **Mục tiêu**. Tạo `shd_platform`, provisioning self-service có kiểm, vận hành được khi retry/crash. F03, F10/F11.
- **Phạm vi**. Tenant/Binding/Membership/onboarding, lifecycle, license/validity, audit, durable receipts/jobs, reconciler/executor và platform v1. Một sản phẩm M01–M10, không multi-plan hoặc pricing feature gate. React Console Orbit là deliverable bắt buộc, đăng nhập thực và phân biệt Admin/Owner. Manual compatibility và usage vận hành P2 được giữ; workflow hiện hành D18 là approval→automatic activation, không commercial billing/renewal product.
- **File và dependency**. `apps/shd_platform/`, `infra/provisioning-executor/`, `infra/deploy/platform_local.py`, `apps/smart_helpdesk/smart_helpdesk/platform_bridge/`, `tenant_boundary.py`, `frontends/saas-console/`, ba shared packages, npm lockfile và `scripts/tests/saas/platform_*.py`. Tái sử dụng `_native` từ `provision.py`, giữ bootstrap doanh nghiệp tách demo. Cần P1 ingress/DB/session, bounded broker, account matrix và profile `vn-vnd-1`; VND là profile ERP, không phải quyết định tiền tệ bán SaaS.
- **Acceptance**. Đăng ký từ UI/API thật → Admin confirm → site/database/principal riêng, cài/migrate Frappe/ERPNext/SHD, Company/roles/defaults/service/Admin, không seed customer/equipment/chứng từ → Ready/Pending chưa mở ERP → Admin manual activation → Tenant Admin đăng nhập Desk. Mọi operation có audit, duplicate/retry hội tụ một binding/route. Edge/worker chỉ nhận policy đã xác thực; executor allowlist không nhận shell/SQL tùy ý. Hai tenant song song, suspend/resume/session/queued jobs, recovery và quarantine đúng postconditions. Console typecheck/build, responsive/light-dark/keyboard/deep-refresh và errors/loading/empty có bằng chứng thật.
- **Test cases và hồi quy**. P2-T1 hai signup cùng slug nhận một reservation; key/payload conflict. P2-T2 inject crash sau mỗi side effect, trước ghi receipt, mất Redis và lease takeover. P2-T3 stale fence hoặc mismatched site/owner bị từ chối, ManualReview không auto delete. P2-T4 control outage và suspend race, auth scope Console, config commit boundary, attach site có dữ liệu. Chạy R-DOM, R-SEC, R-OPS và versioned platform contract tests.
- **Deliverables**. 12 DocTypes/schema, typed API, worker/executor/broker, Console Orbit, canonical architecture/security/model/lifecycle/API, operations guide, acceptance/regression, illustrated UI report và closeout tại [P2](p2-control-plane/README.md). Current implementation và từng run tách khỏi tiêu chí, chưa chạy không đánh PASS.
- **Rủi ro / rollback**. Chiếm domain, orphan DB hoặc split brain. Kill switch enrollment/worker, drain, giữ mapping last-good, cách ly incomplete sites. Pause/freeze desired state và reconcile thủ công có audit.

## P3 — React Customer Portal

**Thực thi local**: [implementation/acceptance/closeout](p3-customer-portal/README.md); scope phía dưới là baseline được giữ, không phải bằng chứng tự thân. Native handlers/security/schema giữ nguyên; P3 bổ sung DTO bounded, tenant transport/types và opt-in shell.

- **Mục tiêu**. Portal same-origin có parity end-to-end với `/shd_portal`. F04/F07, F11.
- **Phạm vi**. Build workspace/typed client, Vite manifest, server shell/CSRF, danh sách/chi tiết, intake, quyết định dự toán và nghiệm thu. Role navigation, UI responsive/accessibility và typed payload/version. Chỉ thêm projection/bootstrap nếu gap có contract test.
- **File và dependency**. `frontends/customer-portal/`, `packages/frappe-client/`, `packages/shd-contracts/`, `packages/ui/`, npm workspace/lockfile, `www/` shell mới và assets builder. Dùng lại Orbit và transport P2. Đối chiếu `portal_queries.py`, `api.py`, `customer_portal.js` và IC-01. Cần P2 tenant routing/policy và compatibility gate cho schema business.
- **Acceptance**. Website User scoped hoàn tất intake và đọc progress, duyệt/từ chối hồ sơ hợp lệ và nghiệm thu đúng thẩm quyền. Reload/retry không nhân request/decision. Website User không vào staff capabilities. A/B host/session độc lập.
- **Test cases và hồi quy**. P3-T1 so Portal mới/cũ với cùng oracle projection. P3-T2 double click và mất response, key replay cùng ID. P3-T3 revoke role/grant/authority giữa read và submit, stale estimate, inaccessible ID. P3-T4 mobile/keyboard/login/logout/no-store/history và relative deep link. Chạy R-SEC, R-UI, R-DOM M01/M02/M03/M07.
- **Deliverables**. Portal bundle, typed adapter, sanitized actual HTTPS DTO samples, browser report và flag rollout.
- **Rủi ro / rollback**. Mất CSRF hoặc thay payload semantics. Kill flag frontend, chuyển entry về legacy Portal, giữ pending intents có key để tra outcome trước khi tái gửi.

## P4 — React Operations và Technician

**Verified local synthetic** theo yêu cầu triển khai ngày10/12/2026. [Pack P4](p4-operations-technician/README.md) giữ source/API/role mapping, [acceptance](p4-operations-technician/acceptance.md) giữ kết quả; P4_COMPLETE=YES/P5_READY=YES theo gates đã công khai.

- **Mục tiêu**. Dashboard điều phối và ứng dụng KTV có parity trong hành trình công việc, Desk vẫn phục vụ ERP. F04/F06/F07/F11.
- **Phạm vi**. Stage read-only dashboard, links native, lịch và attention. KTV mobile online, checklist/form actions và tệp riêng, trạng thái in-flight/retry. Bật lệnh Ops từng flow sau khi so role và case. Thêm UI tenant branding và focus tests.
- **File và dependency**. `frontends/operations/`, `frontends/technician/`, shared packages từ P3, shell/flag trong `www/`. Đối chiếu `service_queries.py`, `supply_queries.py`, `finance_queries.py`, `api.py`, `public/js/work.js`. Cần P3 client/session và native contracts đã test.
- **Acceptance**. Dispatcher thấy queue/lịch scoped, KTV thực hiện đúng assignment/visit/revision và upload chứng cứ riêng. KPI/material/ETA giống projection hiện hành. C04 Finance được giữ ở Desk hoặc DTO trong scope, không cấp quyền native rộng.
- **Test cases và hồi quy**. P4-T1 assign cùng thời điểm, roster/timezone và lịch trên hai site. P4-T2 hai visit, vật tư consume/return, race và retry, tránh duplicate logs. P4-T3 upload thiếu quyền, revoked grant, stock/finance scopes và Desk deep link. P4-T4 notification và KPI refresh/drilldown qua cùng source ID. Chạy R-DOM, R-SEC, R-UI.
- **Deliverables**. Hai app build, matrix quyền Dashboard/KTV, browser evidence cho M02–M08 và guide chuyển về Desk.
- **Rủi ro / rollback**. UI bỏ gate tài chính/nghiệp vụ hoặc cache cũ. Tắt action flags rồi routes, về `/shd_work` hoặc Desk, giữ server authority và ledger.

## P5 — Enterprise Onboarding & Access Approval

**Verified local synthetic** theo [D18](decisions.md), supersedes toàn bộ hướng Subscription/Billing thương mại P5 cũ. [Pack P5](p5-enterprise-onboarding/README.md) và gap analysis trước code ghi phần tái sử dụng P2. Không có checkout/payment/subscription/renewal prerequisite.

- **Mục tiêu**. Doanh nghiệp đăng ký → Platform Admin duyệt/từ chối có lý do → tự provisioning → verify/health → kích hoạt open-ended toàn bộ M01–M10. M07 native giữ nguyên.
- **Phạm vi**. Mở rộng tối thiểu request contact/review fields và tenant activation policy, reject command trên lifecycle P2; auto enqueue activation sau provision trong transaction; native owner password setup, Console real filters/search/status/audit. Giữ riêng request review, tenant lifecycle và provisioning job; giữ legacy manual/expiry data và protocols.
- **File và dependency**. `apps/shd_platform/shd_platform/service.py`, `schema.py`, standard DocType JSON, `jobs.py`, `api/v1.py`, `install.py`; `infra/provisioning-executor/server.py`, `site_action.py`, `ingress.py`; `frontends/saas-console/`, `packages/platform-contracts/`, `scripts/tests/saas/onboarding_*.py`. Cần P2 worker/identity/ingress và P3/P4 shells, local mailbox cho synthetic password setup; không provider/gateway hoặc paid services.
- **Acceptance**. Admin-only review có version/key/reason, reject không tạo binding/job/site; một approval tạo đúng một binding/site/database/admin, verify thành công mới phục vụ. Approval mode tự kích hoạt valid_until=NULL, không fake record. Applicant theo dõi scope và setup/login native qua browser thật, đúng quyền các surfaces; CP Admin không có implicit ERP access. Suspend/revoke session/HTTP/job/scheduler đúng contract và không xóa dữ liệu.
- **Test cases và hồi quy**. P5-T1 backend contact/slug/schema/duplicate/hash/conflict. P5-T2 unauthorized approve/reject/CRUD; reject/approve race và duplicate/concurrent approvals. P5-T3 provisioning failure/retry, worker restart/crash giữa receipts và auto-activation, atomic parent/child convergence. P5-T4 true browser registration→review→provision→password setup→native login và các React surfaces. P5-T5 NULL validity positive, legacy bounded negative, suspend/resume/archive, cross-tenant account/file/DB/session và audit cursor scope. Chạy R-DOC, R-SEC, R-OPS, liên quan P1–P4 và M07 preservation.
- **Deliverables**. Existing model/API/Console extensions, source-backed gap, compatibility/migration/rollback notes, native/HTTP/concurrency/browser evidence; verdict P5_COMPLETE/P6_READY/ENTERPRISE_ONBOARDING_VERIFIED/APPROVAL_WORKFLOW_VERIFIED/AUTOMATED_PROVISIONING_VERIFIED tách trạng thái thực.
- **Rủi ro / rollback**. Auto-activation thiếu approval hoặc orphan child; transaction + existing fencing/idempotency và crash tests. Token leak/delivery gap: private native reset outbox, no CP token projection, hash/reuse/used-token recovery. Backup CP trước additive migration, drain jobs và dừng nhận request Approval khi rollback; giữ history/schema/bindings/DB/files, không chạy worker cũ bỏ qua child jobs hoặc xóa metadata.

## P6 — AI Multi-tenancy

Trạng thái implementation/evidence hiện hành: [pack P6](p6-ai-multi-tenancy/README.md). Tiêu chí dưới là acceptance mục tiêu, không ngầm đánh dấu gate chưa chạy PASS.

- **Mục tiêu**. Agent/Assistant/RAG hoạt động theo tenant/provider/quota riêng, giữ approval và evidence. F05–F09.
- **Phạm vi**. Tenant provider resolver, quota/reservation, cost telemetry redacted, tenant lock/index rechecks, replay/admission gated, content logging policy. Giữ generation/chunk trong DB site, đánh giá external index sau benchmark nếu cần.
- **File và dependency**. `agent_runtime.py`, `agent_api.py`, `assistant.py`, `rag.py`, `platform_bridge/`, `deploy/bedrock.site_config.example.json`, AI regression fixtures. Review `agent_storage.py`, `agent_proposals.py`, `agent_tools.py` và registry/schema với approval/commit contract hiện tại. Cần P1/R-SEC, P5 approved/active admission và technical usage; provider rules/identity per tenant, không commercial payment/subscription.
- **Acceptance**. Query, citation, files và artifacts ở đúng scope, hai tenant quota/profile độc lập, RAG revoke cắt retrieval, approval/replay giữ invariant. Disabled/suspended/config-invalid site không gửi request AI. Audit không có prompt/secret thô. Nếu migration index cần reindex, bật sau parity gate.
- **Test cases và hồi quy**. P6-T1 ID trùng và canaries ở A/B không đổi khóa, candidate hoặc citations. P6-T2 source revoke/grant revoke giữa run/retry/publish. P6-T3 unknown provider outcome, quota race và stale lease, kiểm technical usage reservation/receipt (không SaaS charge). P6-T4 profile đổi model/region, rotate key, timeout/noisy neighbor. P6-T5 provider mock parity, sau đó controlled live trên synthetic với evidence riêng. Chạy R-AI, R-SEC, R-DOM approval/stock/procurement.
- **Deliverables**. Profile/tenant isolation boundary, AI matrix, native/stub governance evidence và retrieval/coverage benchmark. Model thật NOT RUN theo người dùng; không là prerequisite của P7 local.
- **Rủi ro / rollback**. Prompt/embedding lộ hoặc mất recall. Disable AI policy per tenant, drain jobs/revoke credentials, dùng tri thức curated và giữ site artifacts để điều tra. Quay lại generation đã kiểm nếu vẫn đúng hiệu lực.

## P7 — Experimental Evaluation & Final Acceptance

- **Mục tiêu**. Đánh giá trung thực local SaaS MVP qua RQ1–RQ7 và final integrated acceptance; phase cuối theo D20.
- **Phạm vi**. Repository/evidence preflight, frozen protocol, isolation, manual/automated provisioning, one/two-tenant bounded load/noisy neighbor, React/native task/heuristic evaluation, AI retrieval/tool/approval và native M01–M10 reliability; final review package.
- **File và dependency**. `scripts/tests/saas/p7_*`, existing native/HTTP suites, `docs/saas/p7-experimental-evaluation/` và `docs/saas/final-delivery/`; P0–P6 source/fixtures/evidence và local WSL/Bench services. Không production/cloud, commercial gateway hoặc live model prerequisite.
- **Acceptance**. Source/bundle/dataset/protocol hashes, raw results, declared hardware/versions/workload/cache/seed/repeats; positive/negative controls; no observed leak/duplicate effect/ledger violation; no fake model/human/browser signoff. Mandatory integrated browser journey chưa chạy thì full final gate chưa PASS. Model thật NOT RUN được chấp nhận và nêu giới hạn AI quality riêng.
- **Test cases và regression**. P7-T1 routing/session/CSRF/role/scope/files/cache/locks/jobs/realtime. P7-T2 register/review/automatic provisioning, duplicate/collision/rejection/retry và manual comparator có confounds. P7-T3 bounded throughput/latency/resources/noisy neighbor + post-load correctness. P7-T4 React/legacy/native equivalent tasks, responsive/themes/keyboard/failure. P7-T5 retrieval/Agent/tool/approval với live model NOT RUN. P7-T6 duplicates/races/restart/network ambiguity/session revocation/native ledgers. P7-T7 final M01–M10 và one-source integrated journey. R-DOC/R-DOM/R-SEC/R-UI/R-AI theo evidence layer.
- **Deliverables**. Research protocol, environment/dataset/workloads, measurements/plots/validity discussion, coverage/acceptance, operation/demo guide, filtered review archive. [P7 pack](p7-experimental-evaluation/README.md) và [final delivery](final-delivery/README.md) giữ results, không sao chép PASS từ history.
- **Rủi ro / rollback**. Shared-machine resource noise, small sample, blocked browser, stub mistaken for model; resource stop/limited concurrency, immutable failed evidence, NOT RUN/BLOCKED rõ. Giữ tất cả existing resources, restore scoped temporary fault/config; không reset sites/DB hoặc disable security. Source fix thì rerun affected gate bằng run mới.

## Future Work — Deferred Scope

Production deployment, public cloud/Kubernetes, production CI/CD/immutable promotion, High Availability, advanced observability/on-call và multi-region/advanced disaster recovery không thuộc roadmap hiện tại. Có thể nghiên cứu sau khi được ủy quyền mới; không có completion flag hay phase identifier bắt buộc cho các hạng mục này. Existing local infrastructure/CI/backup tools vẫn giữ. [Local operation/deferred design](deployment-and-recovery.md).

## Current Final Hardening supplement — FP02–FP06

[Current tracker](final-hardening/README.md) bổ sung applicant self-registration native, shared Orbit UI polish, AIS+BMS explicit showcase và updated role/local/demo handover. P7 historical evidence giữ nguyên; current browser và separately managed security review vẫn là dependencies cho comprehensive final acceptance. Không P8 hoặc cloud/paid services.
