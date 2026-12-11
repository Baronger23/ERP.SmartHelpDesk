# Acceptance và regression P6

Status: Active | Scope: layers có bằng chứng, local gate evidence, production ngoài scope | Updated: 2026-12-10

Raw: `../ERP.SmartHelpDesk-artifacts/p6/`; [evidence index](evidence.json) ghi hashes/counts. Mọi run có source manifests/dirty HEAD. Source thay trong development nên không tuyên bố tất cả history chạy trên cùng source/bundle; final checks và preservation audit ghi mốc cuối.

| Gate | Actual evidence | Kết luận theo scope |
|---|---|---|
| P1/P5 prerequisites | provision-001:6; seed-001:6 | PASS: real request/approve/auto provision/activate hai site DB mới, bốn index native |
| Positive retrieval/Agent + replay | smoke-001:16 | PASS: real native RQ→HTTP stub→literal citations, no foreign/customer canary |
| Role/session/input isolation | security-001:19 | PASS: Customer/foreign SID/other scope/forged actor/tools/tenant denied |
| Quota/rate/unknown/circuit | governance-003:17 | PASS: durable cap, unknown hold/late exactly-once settle, timeout/429, peer isolation, Administrator denied |
| Rights/stale source/rebuild | revocation-001:12 | PASS: grants, file hash, history redaction, native rebuild, namespace mismatch |
| Identical conversation/checkpoints | persistence-001:8 | PASS: same IDs hai DB, expired lease recovery và exact scoped canary |
| Human approval/one draft | approvals-001:7 | PASS: maker/wrong hash/disabled actor denied, named manager tạo một draft/receipt, duplicate replay |
| Concurrent DB/index | concurrency-004:6 | PASS: two processes/two DB connections, one admitted provider, one gen, publication replay, retired job no-op, explicit rebuild giữ audit |
| Suspend/resume/license/RQ | lifecycle-002:10 | PASS: real P5 transitions, ingress/job denial, zero dispatch, peer available, old SID invalid, old-policy run blocked |
| Egress/private files/audit/injection | adversarial-003:17 | PASS: no ambient credentials/SSRF, scrub, in-flight disable withhold, native File/Usage scope, aggregate exact, knowledge/attachment quarantine before provider; ticket/tool-output injection và Unicode obfuscation được kiểm riêng trong pure Python26 |
| Synthetic evaluation | evaluation-001:4 | PASS fixture metrics, không model quality |
| Legacy business/AI/native | bench-005:10 suite groups | PASS trên fresh `shd-test.p6c-20261210.localhost`: integration21, real stock race, acceptance intake→invoice, AI-context10, Agent/RAG29, native scope9, SLA5, SDK15; fixture groups riêng |
| Pure Python / Node / build | python-unit-004:26; node-tests-003:33; build-002 | PASS layers tương ứng; TypeScript cả bốn apps và Vite production bundles |
| Actual HTTP DTOs / current worker / legacy Assistant | contracts-001:8 + client-validation8; final-runtime-001:4; legacy-assistant-001:2; final-http-001:4 | PASS: real projections parsed by shipped client, warm-restarted worker rebuild, legacy rejected output vẫn metered |
| Browser | browser-blocked.json | BLOCKED: current Edge MCP page attachment timeout; chưa có P6 screenshots/journey |
| Actual model/provider/semantic review | evaluation settings + provider inventory | NOT RUN: thiếu authorized zero-cost credential/budget; không phát sinh model charges |
| Production/HA/multi-pool/chaos/remote CI | Không có fresh run | NOT RUN; không tự triển khai P7 |

Counter trong bảng là assertion counts của đúng run, không cộng lẫn thành số business scenarios độc lập. `evidence.json` và raw giữ exact denominator. Last shared baseline M07/stock/accounting invariants giữ nguyên, không dựa vào fake tool success.

## Failures giữ lại và sửa có bằng chứng

- Node001:5fail vì fixture P3/P4 đã archive; chuyển nguyên inputs vào test fixtures, Node002/00333pass; không xóa test khó.
- Governance001 dùng payload nhỏ nên chưa vượt token cap,002 unpack nhầm vector; sửa harness và00317pass. Không hạ quota hoặc reset usage cho PASS.
- State001 có tên method trùng state dictionary; chưa thực hiện test, đổi tên persistence và0018pass.
- Concurrency001 chặn author self-publish đúng M09;002 duplicate source version trong fixture;003 unique generation không cho tạo identity mới cùng hash. Giữ unique/index contract, sửa explicit rebuild dùng identity cũ + audit + publication,0046pass. Không drop index hoặc nới review.
- Lifecycle001 resume lỗi SITE_NOT_READY: P2 verify hardcoded AI-off. Thêm offline validated AI policy readiness; resume-recovery-0013pass, lifecycle00210pass; không chỉnh activation/license bypass.
- Bench002/004 failures là deterministic fixture chưa nhận callback/expected queued namespace mới; cập nhật đúng signature/expected kwargs, fresh005 toàn suite PASS. Bench003 thử replay fixed fixture gặp duplicate version; không dùng kết quả đó thay native pass.
- Adversarial001 yêu cầu403 ở list nhưng native permission-query trả200 empty;002 kiểm cả empty list và known-ID403, không làm yếu native document permission.

## Remaining acceptance

Browser steps tại [UI pack](ui-integration.md), actual model + semantic reviewer tại [evaluation](evaluation.md). Fresh P6 chưa hard-kill worker mid-chunk/in-flight effect, chưa concurrent-publish hai gen riêng, chưa chạy tải nhiều instance/UTC midnight transition thực, và chưa full-browser P1–P5 regression trên final bundles. Logical code paths/legacy recovery và SQL races không được đổi thành PASS cho các fault workloads này. Chính vì vậy P6_COMPLETE chưa YES.

Final preservation: không mất baseline file, chỉ33 existing files trong phạm vi AI/UI/test/docs/config và23 files mới; Frappe/ERPNext core git clean. Known-secret scan 2.997 source/bundle files với66 giá trị, không match. Final code manifest và preservation hashes nằm ngoài Git; historical raw giữ nguyên.

D20 scope update: phase kế tiếp là P7 Experimental Evaluation & Final Acceptance, phase cuối. Model thật giữ NOT RUN theo người dùng, không chặn local MVP; production/cloud/HA/advanced DR là Future Work. Raw P6 evidence và các kết quả chưa chạy không thay đổi.
