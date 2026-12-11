# P3 acceptance mapping

Status: Reference | Scope: required local gates | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Authority: [P3 roadmap](../implementation-roadmap.md), user requirements and [evidence convention](../../evidence/README.md). Tests marked native/HTTP/browser actually ran; unit stubs are not permission/concurrency proof. **P3_COMPLETE=YES, P4_READY=YES in the local synthetic profile.**

| Gate | Evidence and scope | Status |
|---|---|---|
| P2 starting baseline | Baseline001387 source fingerprints and Console bundle match ba8bc7c at entry | PASS |
| P3-T1 legacy parity, two sites/two customers, positive intake/read/approve/reject/accept | HTTP00593 checks; Core00232 steps entirely on final source/bundle, Customer and staff Desk; Browser006 current-version rejection | PASS |
| P3-T2 double-click, lost response, reload/retry/key replay | Core002 + Smoke003 exactly one Accepted request; HTTP005 native concurrent same-key intake/decision/accept replay; Wire-loss001 real committed TLS response discarded; Recovery0016 browser steps; Build003 intent/epoch unit tests | PASS within the stated layers |
| P3-T3 role/grant/authority/stale/ID/File/native/admission | Security00173; Profile00211 mapped checks incl Pending route/API/private denial + native defaults; Contract00419; Smoke00320 affected final checks; Browser006 actual stale/readonly/expiry | PASS |
| P3-T4 mobile/keyboard/login/logout/no-store/history/deep routes | Browser0036PASS/1 historical assertionFAIL;0044PASS follow-up;00514PASS;00614PASS/1 numeric expectationFAIL; Recovery0016PASS; Core002 | PASS with historical assertion dispositions |
| Relevant P1 native regression | Fresh isolated wrapper6 runs109PASS, including23 native business records, liveAWS/model false | PASS in tested scope |
| Current build/type/unit/dependency/syntax | Build0035 commands PASS,12 frontend tests; Static001 Python syntax,9 docs-tool tests,14 legacy dialog checks PASS | PASS; unit scopes explicit |
| Performance/lazy/network requests/rollback/landing | Performance0023 samples/surface + lazy detail; Contract004 flag-off receipt and native landing, real expiry; Console continuity0012 screenshots | PASS as descriptive/local observations |
| Final source/Orbit/secrets/protected files/documentation consistency | [Audit003](../../evidence/runs/2026-12-10-p3-audit-003/result.json) known-secret scan +48 Orbit; [Preservation001](../../evidence/runs/2026-12-10-p3-preservation-001/result.json)5 mapped checks; [Docs001](../../evidence/runs/2026-12-10-p3-docs-001/) final checker | PASS |

Counts above are mapped records, not a fabricated single test suite total. Profile002 result.json has11 mapped checks, including registration/confirmation and fresh profile/admission checks. Historical FAIL/BLOCKED remain under their original run IDs; [regression](regression.md) links the real follow-up or corrected expectation. Full P2 fault injection, every native ERP browser flow, browser packet-loss emulation, OS save destination, SQL query counts, fleet load, production migration/backup/DR, payment/liveAI and React Ops/Tech are NOT RUN/out of this phase. P4_READY concerns the validated client/session/contracts base, not authorization to deploy or proof of P4 completion.
