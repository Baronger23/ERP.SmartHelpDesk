# Lộ trình triển khai và nghiệm thu SaaS

Status: Active | Scope: tiêu chí P0–P8 và trạng thái implementation | Updated: 2026-12-09

P0/P1 Verified trong profile local synthetic tại [pack P0/P1](p1-multi-tenancy/README.md). P2 Verified local, P2_COMPLETE=YES/P3_READY=YES tại [pack P2](p2-control-plane/README.md); P3–P8 Planned/NOT RUN. Quyết định một sản phẩm và Orbit được cập nhật vào tiêu chí, không sửa evidence lịch sử. Fresh wrapper P1 bổ sung đạt109/109 PASS. Mỗi phase dưới giữ mục tiêu, scope/files/dependencies, acceptance/tests/regression, deliverables, rủi ro và rollback; current run khác kế hoạch. Trạng thái chung ở [delivery tracker](../delivery/README.md).

~~~mermaid
flowchart LR
    P0["P0 SaaS Readiness"] --> P1["P1 Multi-tenancy Foundation"]
    P1 --> P2["P2 Control Plane"]
    P2 --> P3["P3 React Customer Portal"]
    P3 --> P4["P4 React Operations + Technician"]
    P2 --> P5["P5 Subscription and Billing"]
    P5 --> P6["P6 AI Multi-tenancy"]
    P4 --> P7["P7 Production Deployment"]
    P5 --> P7
    P6 --> P7
    P0 -. "capture baseline" .-> P8["P8 Experimental Evaluation"]
    P7 --> P8
~~~

P3/P4 và P5/P6 có thể phát triển song song sau P2 theo dependency. P7 core pilot có thể đi trước AI activation nếu feature AI tắt và đã có test phủ lý do deny ở tất cả entry points. P8 chuẩn bị dataset và pre-register oracle từ P0, đo chính thức trên staging có cấu hình tương đương pilot sau P7. Mở rộng ra ngoài pilot sau khi các gate đã cam kết có evidence.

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
- **Phạm vi**. Lập inventory deployment, config precedence, vai trò, auth, job, data/file bindings, pin upstream và contract. So Console expectations với C01–C06. Tách copy AIS khỏi UI pilot qua config/label tương thích, giới hạn seed và config staging. Xây fixture A/B có cùng ID, profile VND/rounding đúng baseline, Company/branding khác và quyền khác. Capture baseline R-DOM và KPI latency cho P8.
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
- **Phạm vi**. Tenant/Binding/Membership/onboarding, lifecycle, license/validity, audit, durable receipts/jobs, reconciler/executor và platform v1. Một sản phẩm M01–M10, không multi-plan hoặc pricing feature gate. React Console Orbit là deliverable bắt buộc, đăng nhập thực và phân biệt Admin/Owner. Manual confirm/activate/suspend/resume/renew, usage vận hành. Không thanh toán/provider AI thật; commercial policy chưa quyết định.
- **File và dependency**. `apps/shd_platform/`, `infra/provisioning-executor/`, `infra/deploy/platform_local.py`, `apps/smart_helpdesk/smart_helpdesk/platform_bridge/`, `tenant_boundary.py`, `frontends/saas-console/`, ba shared packages, npm lockfile và `scripts/tests/saas/platform_*.py`. Tái sử dụng `_native` từ `provision.py`, giữ bootstrap doanh nghiệp tách demo. Cần P1 ingress/DB/session, bounded broker, account matrix và profile `vn-vnd-1`; VND là profile ERP, không phải quyết định tiền tệ bán SaaS.
- **Acceptance**. Đăng ký từ UI/API thật → Admin confirm → site/database/principal riêng, cài/migrate Frappe/ERPNext/SHD, Company/roles/defaults/service/Admin, không seed customer/equipment/chứng từ → Ready/Pending chưa mở ERP → Admin manual activation → Tenant Admin đăng nhập Desk. Mọi operation có audit, duplicate/retry hội tụ một binding/route. Edge/worker chỉ nhận policy đã xác thực; executor allowlist không nhận shell/SQL tùy ý. Hai tenant song song, suspend/resume/session/queued jobs, recovery và quarantine đúng postconditions. Console typecheck/build, responsive/light-dark/keyboard/deep-refresh và errors/loading/empty có bằng chứng thật.
- **Test cases và hồi quy**. P2-T1 hai signup cùng slug nhận một reservation; key/payload conflict. P2-T2 inject crash sau mỗi side effect, trước ghi receipt, mất Redis và lease takeover. P2-T3 stale fence hoặc mismatched site/owner bị từ chối, ManualReview không auto delete. P2-T4 control outage và suspend race, auth scope Console, config commit boundary, attach site có dữ liệu. Chạy R-DOM, R-SEC, R-OPS và versioned platform contract tests.
- **Deliverables**. 12 DocTypes/schema, typed API, worker/executor/broker, Console Orbit, canonical architecture/security/model/lifecycle/API, operations guide, acceptance/regression, illustrated UI report và closeout tại [P2](p2-control-plane/README.md). Current implementation và từng run tách khỏi tiêu chí, chưa chạy không đánh PASS.
- **Rủi ro / rollback**. Chiếm domain, orphan DB hoặc split brain. Kill switch enrollment/worker, drain, giữ mapping last-good, cách ly incomplete sites. Pause/freeze desired state và reconcile thủ công có audit.

## P3 — React Customer Portal

- **Mục tiêu**. Portal same-origin có parity end-to-end với `/shd_portal`. F04/F07, F11.
- **Phạm vi**. Build workspace/typed client, Vite manifest, server shell/CSRF, danh sách/chi tiết, intake, quyết định dự toán và nghiệm thu. Role navigation, UI responsive/accessibility và typed payload/version. Chỉ thêm projection/bootstrap nếu gap có contract test.
- **File và dependency**. `frontends/customer-portal/`, `packages/frappe-client/`, `packages/shd-contracts/`, `packages/ui/`, npm workspace/lockfile, `www/` shell mới và assets builder. Dùng lại Orbit và transport P2. Đối chiếu `portal_queries.py`, `api.py`, `customer_portal.js` và IC-01. Cần P2 tenant routing/policy và compatibility gate cho schema business.
- **Acceptance**. Website User scoped hoàn tất intake và đọc progress, duyệt/từ chối hồ sơ hợp lệ và nghiệm thu đúng thẩm quyền. Reload/retry không nhân request/decision. Website User không vào staff capabilities. A/B host/session độc lập.
- **Test cases và hồi quy**. P3-T1 so Portal mới/cũ với cùng oracle projection. P3-T2 double click và mất response, key replay cùng ID. P3-T3 revoke role/grant/authority giữa read và submit, stale estimate, inaccessible ID. P3-T4 mobile/keyboard/login/logout/no-store/history và relative deep link. Chạy R-SEC, R-UI, R-DOM M01/M02/M03/M07.
- **Deliverables**. Portal bundle, typed adapter, mock schema fixtures, browser report và flag rollout.
- **Rủi ro / rollback**. Mất CSRF hoặc thay payload semantics. Kill flag frontend, chuyển entry về legacy Portal, giữ pending intents có key để tra outcome trước khi tái gửi.

## P4 — React Operations và Technician

- **Mục tiêu**. Dashboard điều phối và ứng dụng KTV có parity trong hành trình công việc, Desk vẫn phục vụ ERP. F04/F06/F07/F11.
- **Phạm vi**. Stage read-only dashboard, links native, lịch và attention. KTV mobile online, checklist/form actions và tệp riêng, trạng thái in-flight/retry. Bật lệnh Ops từng flow sau khi so role và case. Thêm UI tenant branding và focus tests.
- **File và dependency**. `frontends/operations-dashboard/`, `frontends/technician-app/`, shared packages từ P3, shell/flag trong `www/`. Đối chiếu `service_queries.py`, `supply_queries.py`, `finance_queries.py`, `api.py`, `public/js/work.js`. Cần P3 client/session và native contracts đã test.
- **Acceptance**. Dispatcher thấy queue/lịch scoped, KTV thực hiện đúng assignment/visit/revision và upload chứng cứ riêng. KPI/material/ETA giống projection hiện hành. C04 Finance được giữ ở Desk hoặc DTO trong scope, không cấp quyền native rộng.
- **Test cases và hồi quy**. P4-T1 assign cùng thời điểm, roster/timezone và lịch trên hai site. P4-T2 hai visit, vật tư consume/return, race và retry, tránh duplicate logs. P4-T3 upload thiếu quyền, revoked grant, stock/finance scopes và Desk deep link. P4-T4 notification và KPI refresh/drilldown qua cùng source ID. Chạy R-DOM, R-SEC, R-UI.
- **Deliverables**. Hai app build, matrix quyền Dashboard/KTV, browser evidence cho M02–M08 và guide chuyển về Desk.
- **Rủi ro / rollback**. UI bỏ gate tài chính/nghiệp vụ hoặc cache cũ. Tắt action flags rồi routes, về `/shd_work` hoặc Desk, giữ server authority và ledger.

## P5 — License, Subscription và Billing cho một sản phẩm

- **Mục tiêu**. Mở rộng license/validity/history P2 thành subscription và billing replay-safe sau khi chốt commercial policy. Một sản phẩm M01–M10. F08, F11, F13.
- **Phạm vi**. License/subscription revisions, manual reference/payment history, usage metric/watermark, outbox/inbox và provider sandbox khi được chọn. Không catalog nhiều plan, upgrade/downgrade hoặc bán riêng module. Giá, tiền tệ thương mại, chu kỳ/trial, một lần hay định kỳ, grace/retention/tax và provider phải được quyết định trước phần triển khai phụ thuộc. Console bổ sung billing/usage screens với dữ liệu thật. Shadow metrics trước thu phí.
- **File và dependency**. `apps/shd_platform/shd_platform/{subscriptions,metering,billing,api}/`, `platform_bridge/`, `frontends/saas-console/`, `packages/platform-contracts/`, `scripts/tests/saas/test_billing.py`. Cần P2, provider sandbox, pricing/retention policy và data minimization.
- **Acceptance**. Một sản phẩm billing theo tenant/kỳ/revision, reconcile invoice provider khớp rollup, late/duplicate events và usage corrections có audit. Tenant Desk/UI không cần truy cập CP để ghi ERP. Suspend/resume đúng reason/role; không có chênh invoice/ledger native do billing SaaS.
- **Test cases và hồi quy**. P5-T1 signed webhook, duplicate/out-of-order và timeout sau provider accept nếu gateway được chọn. P5-T2 usage batches theo tenant, duplicate hash conflict, late usage/correction. P5-T3 expiry/rotate signing key/revoke; CP outage theo continuity policy. P5-T4 validity/payment transition theo policy được chốt, security lock thắng payment. Chạy R-DOM M07/M10, R-SEC, R-OPS và Console browser.
- **Deliverables**. Commercial decision record một sản phẩm, license/payment history, sandbox connector nếu được chọn, billing/usage reports và reconciliation evidence. Không invoice SaaS trong ledger M07 của tenant.
- **Rủi ro / rollback**. Overcharge hoặc unintentional suspend. Disable charge emission và automated suspension, giữ ledger/outbox ở shadow, reconciliation trước resume. Invoice đã phát xử lý bằng adjustment phù hợp.

## P6 — AI Multi-tenancy

- **Mục tiêu**. Agent/Assistant/RAG hoạt động theo tenant/provider/quota riêng, giữ approval và evidence. F05–F09.
- **Phạm vi**. Tenant provider resolver, quota/reservation, cost telemetry redacted, tenant lock/index rechecks, replay/admission gated, content logging policy. Giữ generation/chunk trong DB site, đánh giá external index sau benchmark nếu cần.
- **File và dependency**. `agent_runtime.py`, `agent_api.py`, `assistant.py`, `rag.py`, `platform_bridge/`, `deploy/bedrock.site_config.example.json`, AI regression fixtures. Review `agent_storage.py`, `agent_proposals.py`, `agent_tools.py` và registry/schema với approval/commit contract hiện tại. Cần P1/R-SEC, P5 snapshots/usage, provider rules/identity per tenant.
- **Acceptance**. Query, citation, files và artifacts ở đúng scope, hai tenant quota/profile độc lập, RAG revoke cắt retrieval, approval/replay giữ invariant. Disabled/suspended/config-invalid site không gửi request AI. Audit không có prompt/secret thô. Nếu migration index cần reindex, bật sau parity gate.
- **Test cases và hồi quy**. P6-T1 ID trùng và canaries ở A/B không đổi khóa, candidate hoặc citations. P6-T2 source revoke/grant revoke giữa run/retry/publish. P6-T3 unknown provider outcome, quota race và stale lease, kiểm charge/receipt. P6-T4 profile đổi model/region, rotate key, timeout/noisy neighbor. P6-T5 provider mock parity, sau đó controlled live trên synthetic với evidence riêng. Chạy R-AI, R-SEC, R-DOM approval/stock/procurement.
- **Deliverables**. Profile/tenant isolation boundary, AI matrix, live sandbox evidence và quality/coverage benchmark.
- **Rủi ro / rollback**. Prompt/embedding lộ hoặc mất recall. Disable AI policy per tenant, drain jobs/revoke credentials, dùng tri thức curated và giữ site artifacts để điều tra. Quay lại generation đã kiểm nếu vẫn đúng hiệu lực.

## P7 — Production Deployment

- **Mục tiêu**. Pilot SaaS có capacity, observability, canary, backup/restore và rollback đã kiểm. F03/F06/F10–F12.
- **Phạm vi**. Harden CI/CD và infra, signed promotion, TLS/HA, alert/on-call, restore smoke, cutover/adopt site đầu, tenant onboarding và offboarding/export theo retention. Ưu tiên pilot site tổng hợp trước site thật.
- **File và dependency**. `infra/images/`, `infra/deploy/`, `infra/ingress/`, `.github/workflows/`, `scripts/tests/check_upgrade.py`, `check_restore.py` và synthetic SaaS drills, runbooks canonical ở `docs/operations/`. Cần P4/P5, P6 gate cho AI, quyền triển khai/backup từ owner và SLO proposal.
- **Acceptance**. Pin artifact manifest, canary upgrade + rollback bằng native test, restore từng site và CP có bằng chứng checksum và thời gian. Chọn đúng owner data/profile. Giữ một writer active. Mở nghiệp vụ tài chính thật sau xác minh profile, GL và thuế theo tenant; nếu chưa có thì chỉ pilot synthetic. Gate P7 theo mục tiêu tại [Deployment](deployment-and-recovery.md#mục-tiêu-vận-hành-ban-đầu-cần-đo), chốt band và threshold trước run.
- **Test cases và hồi quy**. P7-T1 N−1→N, rerun hooks, failure giữa fleet, stop promotion. P7-T2 backup consistency DB/files/keys, mất Redis, restore tenant A khi B online, restore CP/reconcile webhook. P7-T3 cutover fencing, route và cert renew, scheduler draining, failure zone và load. Chạy R-OPS, R-SEC, R-DOM và R-UI subset canary.
- **Deliverables**. Release images và manifest, audit/evidence, SLO và DR drill, runbooks, pilot cohort và promotion gates.
- **Rủi ro / rollback**. Mất dữ liệu/drift, migration lock, broken routing. Freeze affected site, phục hồi route/image đã xác nhận nếu hợp schema, nếu đã có ghi thì reconcile hoặc restore checkpoint theo playbook.

## P8 — Experimental Evaluation

- **Mục tiêu**. Định lượng ảnh hưởng của cách ly, provisioning và trải nghiệm người dùng, xác minh DR trên môi trường đại diện. F03–F12.
- **Phạm vi**. Baseline single-site + Desk/Portal cũ ở P0. Sau P7 chạy same pinned stack/site volume, (A) một site trong topology mới, (B) hai site tải cân bằng, (C) hai site với một site bùng tải. Tách biến topology khỏi thử nghiệm frontend. Với parity UI, dùng task script chuẩn, randomize thứ tự cũ/mới và giữ fixture/actor đúng scope. Fault scenarios chạy trên staging synthetic.
- **File và dependency**. `scripts/tests/saas/` workload definitions, `docs/evidence/runs/` theo convention, update tracker và roadmap khi có số. Cần baseline P0, fixtures P1, releases P7, provider sandbox/AI corpus và SLO thresholds đã đăng ký trước.
- **Acceptance**. Dataset/run manifest cố định gồm version, hardware/pool, actor/site, seed, workload, concurrency, warm-up, n vòng, triggers, p50/p95/p99, tỷ lệ lỗi, confidence intervals khi dữ liệu đủ. Không leakage trong test được định nghĩa, không chênh ledger nào ngoài fixture change, health/capacity/RTO/RPO theo mục tiêu đã chốt. Báo ảnh hưởng cross-site load, mức phù hợp và giới hạn (hai tenant synthetic, variance provider, không khái quát mọi tenant).
- **Test cases và hồi quy**. P8-T1 API/queue throughput/latency và peak/recovery, ghi tail và queue lag từng site. P8-T2 provisioning one-shot và failure recovery, đếm duplicated side effects. P8-T3 task completion/error/time và keyboard/mobile cùng oracle nghiệp vụ. P8-T4 RAG recall@k theo evidence labels, citation/recall under candidate caps, request cost/latency và cross-tenant violations. P8-T5 backup/restore RPO/RTO qua sentinel/checkpoint (đo từ incident declare đến service usable), fault recovery sau network/DB/Redis outage. Lặp ca có noise, ghi mọi thất bại, chạy R-DOM/R-SEC/R-OPS và R-AI subset khi AI bật.
- **Deliverables**. Workload/seed manifests, evidence theo từng run, bảng baseline vs treatment, analysis với uncertainty, release/go-no-go decision và backlog theo finding.
- **Rủi ro / rollback**. So sai workload hoặc mở kết quả thành production claims. Dừng benchmark khi ảnh hưởng pilot, bỏ synthetic leases/flags, lưu evidence thô đã lọc. Nếu gate thiếu thì giữ cohort, mở lại đúng phase của failure và chạy lại ca liên quan.
