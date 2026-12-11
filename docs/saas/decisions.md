# Sổ quyết định kiến trúc SaaS

Status: Active | Scope: official P0–P7 local MVP decisions | Updated: 2026-12-11

SaaS-D01–D08 là các phương án mục tiêu ban đầu; site-per-DB D01 được cụ thể hóa/Selected trong local P1 bởi D09, CP/executor D02 trong P2 bởi D14, frontend D03 bởi D13. Các phần fleet/production còn Proposed. Nội dung multi-plan cũ của D04/D05 được thay bằng D12; định hướng commercial billing/licensing của D05 và phần thương mại D12 được **Superseded bởi D18**. Policy kỹ thuật, admission và tách M07 vẫn giữ. D09–D11 Selected cho P0/P1; D12–D15 Selected trong P2. Historical evidence P0/P1 giữ nguyên.

| ID | Quyết định và lý do | Phương án khác và đánh đổi | Kiểm chứng và điều kiện xem lại |
|---|---|---|---|
| SaaS-D01 | Site + DB + DB user riêng, pool theo cohort. Giữ ERP native và per-site migration/restore, giảm cost web/worker lúc đầu. | Shared schema có tenant column đòi đổi domain và SQL. Dedicated pool mọi tenant giảm blast radius, tăng chi phí/phức tạp vận hành. | P1 kiểm route/DB/session/jobs; P7 đo noisy neighbor và capacity. Mở pool dedicated theo yêu cầu isolation, region hoặc SLO. |
| SaaS-D02 | Control Plane Frappe site với `shd_platform`, data ownership tách rời. Executor nội bộ có điều phối durable và quyền hạn hẹp. | Cài platform trên mọi site làm nhiều nơi quyết định. Dịch vụ Go/Node quản trị riêng có thể hợp lý nếu CP scale/ops yêu cầu, nhưng tăng stack. Frappe giữ admin primitives/DocTypes. | P2 race, crash, duplicate delivery và drift. Xem lại khi volume ops/upgrade vượt worker capacity hoặc yêu cầu HA control cao hơn. |
| SaaS-D03 | Same-origin Vite SPA theo bề mặt, Frappe login và Desk tồn tại song song. | SPA origin riêng + OAuth/BFF linh hoạt edge hơn và có thêm token/session choreography. Gắn vào Desk tăng coupling CSS, auth và boot. Same-origin yêu cầu ghép assets manifest với host và kiểm cookie. | P3/P4 test parity. Xem lại khi có federated enterprise SSO hoặc mobile native. |
| SaaS-D04 | Policy snapshot signed/versioned và service usage outbox. Core ERP hoạt động trong continuity window, high-cost features hết TTL thì deny. | Query Control Plane trên mỗi request hội tụ nhanh nhưng đưa lỗi Control vào critical path. Async snapshot có bounded stale window và cần revoke acknowledgement. | P2/P5/P7 test control outage và revocation. Xem lại TTL nếu regulator/cost yêu cầu nhanh hơn. |
| SaaS-D05 | **Superseded bởi D18**: không xây SaaS invoice/payment pipeline. Technical metering vẫn tách M07. | Đề xuất thương mại ban đầu giữ như lịch sử; không dùng Sales Invoice tenant làm SaaS billing. | P5 hiện kiểm approval/provisioning/admission; không payment sandbox hoặc charge. |
| SaaS-D06 | Giữ RAG per-site DB, dùng provider profile theo tenant và giữ approval path. | Vector DB nhiều tenant chung tối ưu vận hành nhưng tạo thêm boundary và đường leak. Dedicated collection tăng provision/restore cost. Per-site DB có giới hạn recall/latency. | P6 đo coverage và latency với dataset có expected evidence. Mở lại nếu đạt giới hạn candidate và quality/SLO suy giảm. |
| SaaS-D07 | Giữ role IDs AIS, tách copy/config demo khỏi pilot, dùng profile tiền tệ đã có acceptance. | Đổi role ID hàng loạt chạm nhiều JSON, filters và site data. Mở locale/currency mới ảnh hưởng finance ledger. Cấu hình labels mà giữ IDs giảm migration. | P0 pin schema/fixtures, P1/P4 chạy scope/branding. Đổi permission/profile qua migration và contract có chủ đích khi có thị trường cụ thể. |
| SaaS-D08 | Canary per pool, artifact bất biến và backup theo tenant. | Rollout toàn fleet đơn giản hơn nhưng tăng blast radius và khóa DDL. Online expand/contract giúp giảm downtime khi tương thích schema có chứng minh. | Deferred Future Work theo D20, không là gate P7 Experimental Evaluation. Chỉ reconsider rollout/DR khi mở scope production. |

## SaaS-D09 — Pool local P1 và static routing

Status Selected, 2026-12-09, theo ủy quyền triển khai P0/P1. Dùng Bench root riêng, chia sẻ upstream/app source và Python env, cùng web/worker pool cho AIS/BMS, DB principals và files/config riêng. Redis/process/build manifests riêng với Bench gốc, backend web và realtime qua Unix sockets. Lựa chọn giữ giới hạn thao tác restart và regression trong tài nguyên synthetic. Dùng cổng TLS 8443 và host run-scoped tránh xung đột site có sẵn. Phương án thêm hai site vào Bench đang dùng đỡ cấu hình nhưng gây phụ thuộc Redis/process và tăng ảnh hưởng restart. Kiểm ở P1-T1…T4, xem lại khi chuyển sang staging container/pool trong Future Work. [Topology](p1-multi-tenancy/README.md)

## SaaS-D10 — Pause admission đọc policy hiện hành

Status Selected, 2026-12-09. Kiểm HTTP thực phát hiện web process giữ config cache sau ghi pause. Guard opt-in đọc site config uncached ở HTTP/job boundary. Job đã bắt đầu giữ transaction hiện tại, job bị từ chối để lại failure record và operator requeue sau resume. Frappe 16 gọi before_job ngoài try/finally nên guard từ chối phải đóng site context. Đánh đổi là một lần đọc config ở mỗi admission trên site đã bật guard. Phương án cache TTL có stale window không đạt ca pause hiện tại. Kiểm native worker cùng PID, failure/recovery, pause/resume HTTP và scheduler. P2 có thể thay nguồn policy bằng snapshot có version/ack theo thiết kế.

## SaaS-D11 — TLS và browser verification local

Status Selected, 2026-12-09. CA 30 ngày được người dùng xác nhận vào CurrentUser Root. Secrets và keys ở runtime private. Nginx giới hạn SNI/Host và origin, cấp canonical origin cho polling GET cùng site thiếu Origin header. Hai lần MCP timeout dẫn đến fallback CDP trên Edge profile kiểm thử riêng có cửa sổ hiển thị. Mọi HTTP/DB/queue vẫn là runtime thật và provider AI tắt. Giới hạn driver và clock môi trường được ghi ở browser evidence. [Vận hành](p1-multi-tenancy/operations.md)

## SaaS-D12 — Một sản phẩm và kích hoạt thủ công

Status **Superseded một phần bởi D18**, selected lịch sử ngày2026-12-09 cho P2. Một sản phẩm M01–M10, không tier/upgrade/downgrade/feature gating, RBAC và technical admission vẫn giữ. P2 manual activation/bounded validity/reference history và renew API tiếp tục tương thích cho tenant cũ, không phải quy trình thương mại mục tiêu. Từ P5, đăng ký Approval được Admin duyệt, provision/health rồi tự activate open-ended; không payment hoặc renewal UI. M07 vẫn trong ERP của tenant. Evidence P2 không sửa/xóa; chi tiết quyết định hiện hành tại D18.

## SaaS-D13 — Orbit v1.0.0 và auth Frappe

Status Selected, 2026-12-09, theo template người dùng cung cấp tại `docs/ui-reference/orbit-v1.0.0/`. React 19/TypeScript/Vite/Tailwind 4 và các component/layout Orbit được trích xuất theo nhu cầu vào workspace dùng chung, giữ nguyên reference. Package/Readme ghi MIT, copyright Benjamin Njami, phân phối ThemeWagon; giữ attribution trong phần tái sử dụng. Không dùng auth timeout, mock data, localStorage bearer token hay endpoint mẫu. Console dùng cookie session, CSRF và origin riêng của Control Plane; backend quyết định quyền. Route guard phục vụ UX. P2 chỉ làm Platform Console, các frontend ERP giữ ở P3/P4. License/upstream fingerprint và checks build/browser phải được ghi trong pack P2; không coi Selected là UI đã triển khai.

## SaaS-D14 — Bounded allocator, fencing và registry P2

Status Selected, 2026-12-09, trong ủy quyền implement/nghiệm thu P2. Bốn UID cho CP web, provisioning worker, executor và Data runtime; CP/Data Redis tách. DB broker dùng EXECUTE-only procedure có ownership ledger thay global CREATE USER/GRANT OPTION cho worker. Frappe installer chạy với DB đã được allocator tạo; không DROP hoặc nhận tên DB/SQL từ HTTP. Đánh đổi: cần operator cài/review definer procedure và backup allocator ledger cùng CP. Root/OS vẫn trusted, container containment thuộc Future Work.

Receipt/tenant/job dùng current row `SELECT ... FOR UPDATE` dưới MariaDB RR, fenced lease và check last-operation sau lock/side effect. Kết quả race/crash phải được native tests chứng minh. Registry ký HMAC, generation monotonic, atomic pointer, validate/health/rollback; manifest mismatch vào ManualReview và không blind retry. Operator giữ site quarantined cho đến review riêng; không tự xóa/adopt dữ liệu. Lỗi transient giữ job ID/receipts và có bounded attempts. Adoption chỉ với tài nguyên đã allocated đúng binding, inspection hash review và recheck dữ liệu. Không attach site ERP tùy ý. Xem lại khi multi-pool/HA hoặc key rotation production.

## SaaS-D15 — Hoàn tất native setup và bảo toàn encryption key

Status Selected, 2026-12-09, dựa trên kiểm thử thật P2. Bootstrap gọi native `disable_future_access` sau khi hoàn tất các app để xóa default `setup-wizard`; chỉ set `setup_complete` gây vòng reload Desk dù HTTP 200. Verify kiểm cả setup state và default. Dùng native behavior thay sửa core/Desk JS. Repair các site synthetic owned giữ nguyên số business records; evidence environment ghi riêng từng lần.

Site config được executor seal read-only với backend. Vì vậy tạo Fernet encryption key trong bootstrap trước khi runtime cần signed cursor/password secret. Giữ key đã có; thiếu key khi `__Auth` có encrypted rows phải recovery, không tự rotate. Phương án cho web ghi site config làm rộng quyền và không được chọn. Kiểm cursor thực và native Desk; backup/restore key cùng database trong local smoke hiện có hoặc Future Work.

## SaaS-D16 — Customer Portal P3, Selected và implemented local

Chọn same-origin React Customer Portal opt-in trên tenant host, Orbit hiện có, bounded additive DTO và ba business command hiện hành. Giữ legacy/Desk/KTV và receipt reader tương thích rollback. Phương án origin riêng/BFF cần thêm auth realm không cần thiết cho P3; generic CRUD sẽ bỏ qua domain nên không dùng. Tenant không lấy từ query/storage/header tùy ý. [Pack P3](p3-customer-portal/README.md) phân biệt implementation và evidence.

Hai sửa tương thích được chứng minh trên runtime: native defaults/metadata cho profile VND0/6/6 đã chọn (guard manual review nếu tài liệu tiền tệ tồn tại và precision sai), và thư mục Nginx buffering private của executor để xử lý body lớn. Không đổi schema hoặc domain invariants. Giới hạn subject lấy đúng metadata140, không nới varchar để khớp legacy maxlength1000. Customer timestamp lấy giờ server tại intent creation, retry giữ nguyên timestamp/key/payload; không giảm future-event validation. Các lựa chọn retention assets immutable, public account onboarding/MFA, productionHA/DR và AI thuộc phase sau.

## SaaS-D17 — Operations/Technician P4, Selected, verified local

Hai canonical entries dùng shared erp-workspace thay copy app/template. Same-origin native session, flags độc lập, đọc bounded additive và ghi bằng existing commands; Desk giữ native stock/accounting. Phương án generic CRUD hoặc backend riêng bỏ domain authority nên không chọn. Native Customer read tách khỏi SHD Site permission, UI chỉ hiện native Customer tab theo capability; không thêm quyền ERP cho Dispatcher. Technician PM/Finding adapter nối assigned WO để có cùng boundary như execution.

Giữ exact decimal text, server timestamp, auth epoch và opaque intent metadata dùng chung P3; native contract IC-02v2 được giữ version, SLA legacy kiểm riêng. Form ambiguity cho đóng để tra receipt/đăng nhập, giữ nguyên intent; upload không auto-retry và không claim idempotent/offline protocol. Fixture Company-only technician bị scoped Dispatcher từ chối được giữ làm ca âm; thêm scoped synthetic actors qua register thay nới grant. Kiểm chứng theo [P4 acceptance](p4-operations-technician/acceptance.md), verdict local giữ tại acceptance; không suy production readiness.

## SaaS-D18 — Approval-based enterprise onboarding P5

Status Selected, 2026-12-10, theo prompt P5 mới của người dùng. Supersedes định hướng SaaS commercial Billing & Licensing (D05 và phần thương mại D12), không sửa evidence P2–P4. Người dùng cho phép P5 sau lần trước chỉ đạo dừng ở P4; P6/P7 vẫn chỉ cập nhật kế hoạch dependency.

Một sản phẩm đầy đủ M01–M10 và các React surfaces; AI chỉ khi có operational policy hợp lệ. Không checkout, SaaS payment/invoice/webhook/subscription/pricing tier/payment attempt/renewal order; M07 native của tenant giữ nguyên. Quyền truy cập được cấp sau Admin approval + provisioning + verify/health, open-ended valid_until=NULL; legacy bounded/manual tenants không bị xóa/chuyển trạng thái hàng loạt.

Tái sử dụng tenant/request/job/receipt/audit P2. Extend request contact/rejection metadata, approval activation policy trên tenant (legacy Manual). Requested→Verified/Rejected là request review; lifecycle tenant và job status vẫn riêng. Rejected giữ slug/history, không tạo site hoặc consume physical pool reservation. Admin-only confirm/reject, expected_version/key/reason và row locks giữ nguyên. Auto-activate Approval mode bằng child job activate được ghi atomically với parent success sau verify, không web shell/SQL hoặc quyền mới cho worker. Không auto-activate legacy tenants.

Dùng native account reset UI, token chỉ private executor delivery outbox/mailbox cho local synthetic, không CP APIs/receipts/logs. Public SMTP delivery/anonymous identity signup không được giả định có sẵn; local evidence tách khỏi production. Bật ba React surface flags cho site Approval mới là cutover kỹ thuật, không plan gating. Search/filter/history bounded, scope và signed cursor theo actor/filter. Console không có renewal/payment UI.

Không chọn rewrite provisioning/new onboarding module/payment dependencies vì P2 đã cung cấp durable workflow. Đánh đổi: hai existing jobs provision→activate thay một job mới; owner CP identity vẫn cần native account được cấp như P2. Acceptance gồm true browser setup/login, reject/collision/unauthorized/race/crash/retry, NULL validity, isolation/admission và P1–P4 regression. Xem lại account delivery trước public rollout, không gọi local mailbox là production email.

## SaaS-D19 — Site-bound AI governance P6

Status Selected, 2026-12-10, theo prompt P6 mới, thay giới hạn chỉ lập kế hoạch P6 tại mốc P5. Giữ D18 một sản phẩm approval-based, M01–M10/tool/approval/command/native ledger contracts. P7 chưa được triển khai.

Chọn site DB RAG và durable Agent hiện có, trusted namespace từ initialized site/database/platform generation, provider config local với managed sites, một usage journal và UTC reservation/reconciliation. Không chọn shared vector/cache/global conversation hoặc LLM framework mới vì chưa có benchmark chứng minh cần và sẽ mở thêm cross-tenant boundary. Không AWS ambient fallback trong managed pool, không Administrator AI actor, không giả cost/Provider tokens. Known Provider/Stub/Unknown được phân biệt.

Giữ unique content-addressed generation/index contract: logical retirement không purge audit; explicit rebuild cùng identity chuyển Staging và phải publish lại. Fresh source/grant checks và backend fixed tools/approval là authority; regex injection screening chỉ phụ trợ. Giữ old proposal binding/receipt replay tương thích; record mới bind namespace/profile. Executor verify chấp nhận AI-off hoặc explicit valid AI configuration, không dispatch và không bỏ runtime admission.

Orbit shared erp-workspace thêm AI lazy route và native client; không commercial tiers/new auth. Pure contracts, actual runtime+HTTP stub và actual model là ba lớp. Không gọi paid model khi thiếu quyền/budget. [P6 pack](p6-ai-multi-tenancy/README.md) ghi source/tests/limits; browser BLOCKED và live model NOT RUN không được coi PASS. D20 thay phase kế tiếp bằng P7 Experimental Evaluation; live model NOT RUN không chặn local MVP, AI production signoff vẫn ngoài scope. Xem lại khi có live quality/privacy/IAM/scale/retention và multi-pool evidence.

## SaaS-D20 — Final roadmap P0–P7 và local MVP evaluation

Status Selected, 2026-12-10, quyết định chính thức Product Owner trong prompt phase cuối. Supersedes phần production-phase/dependency trong D01/D04/D08/D09/D14/D15/D19 và roadmap cũ; không xóa infrastructure hoặc historical evidence. Tám phase chính thức: P0 SaaS Readiness; P1 Multi-tenancy Foundation; P2 SaaS Control Plane; P3 React Customer Portal; P4 React Operations & Technician; P5 Enterprise Onboarding & Access Approval; P6 AI Multi-tenancy & Resource Governance; P7 Experimental Evaluation & Final Acceptance, phase cuối.

Bỏ Production Deployment & Operations khỏi roadmap bắt buộc; đổi final evaluation cũ thành P7. Cloud, Kubernetes, production CI/CD, HA, advanced monitoring và DR chuyên sâu chuyển Future Work. Giữ Bench/WSL/Docker/trusted ingress, runtime/backup tools hiện có. Không đánh dấu production phase cũ hoàn tất, không dùng production SLA/HA/DR làm blocker local MVP. D18 một sản phẩm/full M01–M10/no commercial tiers vẫn authoritative; M07 ERP giữ nguyên và legacy activation/renew API chỉ compatibility.

P7 dùng synthetic resources, freeze protocol/hash trước đo, positive/negative controls và representative native business/race/recovery, bounded shared-machine load, UI comparison khi transport thật hoạt động. Không dùng historical COMPLETE/mock làm fresh verification. Scope review độc lập là package để reviewer khác kiểm; agent tự-review không phải external/human signoff.

Người dùng chỉ đạo model thật thiếu credential giữ NOT RUN; không gọi paid provider hoặc download model. Live AI/semantic model quality và public production readiness báo riêng, không chặn đánh giá local MVP đã đạt. Mandatory missing integrated browser journey hoặc observed native invariant failure vẫn chặn full final signoff. Không sửa raw failures/gold hoặc ép PASS.

Local evaluation profile cho tối đa hai tenant mới, provision tuần tự, native manual baseline tối đa hai site mới và load≤4clients theo protocol resource stop. Pool20/20logical reservations nhưng16physical sites: operator có thể tăng technical cap tối thiểu22, có audit, không thay entitlement/security hoặc xóa reservation. Hiệu ứng Bench/allocator/ingress khác nhau ở provisioning comparator phải nêu confound; mẫu nhỏ chỉ descriptive. Không thay production business schema, commit/push/merge hoặc tự triển khai phase tiếp.

Authority: [P7 protocol](p7-experimental-evaluation/protocol.md), [P7 evidence/results](p7-experimental-evaluation/README.md) và [final delivery](final-delivery/README.md). Xem lại scope chỉ khi Product Owner mở yêu cầu mới; không tự thêm phase sau P7.

D20 clarification trước integrated UI measurements: sau khi fresh task tab hoạt động, protocol v2 cho thêm một functional-acceptance tenant riêng, cap23 với physical≤20; hai benchmark tenants và mọi thresholds/gold giữ nguyên. Không gộp sample UI này vào provisioning comparison.

D20 verification notes: Tenant Admin cấu hình ERPNext Sales Master Manager qua native User UI để tạo Customer; System Manager không được giả là quyền tạo mọi ERP master. P7 không đổi default role/bootstrap hoặc security policy để bỏ bước cấu hình. Legacy owner_tasks model double nhận/call before_dispatch theo adapter hiện tại; chỉ test source đổi, không business handler/API. Research failures và same-artifact oracle review giữ riêng, không human/external approval.

## SaaS-D21 — Khách tự xác minh email để tạo tài khoản Console

**Selected · 11/12/2026 · Phạm vi local SaaS WSL.** Bổ sung xác minh email
trước khi cấp `SHD Tenant Owner`, tiếp tục dùng identity và mật khẩu Frappe.
Chỉ tạo tài khoản sau khi dùng đúng mã còn hiệu lực. Phương án cấp tài khoản
thủ công vẫn phục vụ demo sẵn có, nhưng cần người bán can thiệp trước mọi yêu
cầu. Phương án cấp role ngay khi nhập email sẽ cho phép đăng ký doanh nghiệp
bằng địa chỉ chưa xác minh, nên chọn bước xác minh trước.

Vòng đời doanh nghiệp tiếp tục theo D18. Hai loại xác minh tách biệt: mã email
tạo identity Console, còn quyết định của Platform Admin cho phép khởi tạo
một tenant cụ thể. Dùng cờ opt-in Control Plane, Email Queue native và hộp
thư nội bộ có TTL trên bản demo đã tắt gửi mail. [Control Plane](control-plane.md)

### Bổ sung cho chế độ trình diễn WSL

Cho phép đăng ký thẳng khi Control Plane là synthetic local, đang tắt mail,
bật cờ riêng và nhận email mẫu dưới `example.invalid`. So với giao một mã
cho người test qua hộp thư nội bộ, chế độ này giảm bước thao tác. Backend giữ
same-origin, giới hạn yêu cầu, chính sách mật khẩu, role Owner cố định và
ghi audit riêng. [Kết quả kiểm demo](../evidence/runs/2026-12-11-console-demo-direct-001/result.json)
