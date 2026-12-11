# P3 regression and failure disposition

Status: Reference | Scope: compatibility and actual runs | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

The existing business command modules, native security, transaction/idempotency semantics, ERPNext/Frappe core, DocType schemas and legacy Portal implementation were retained. Additions are a bounded projection adapter, opt-in shell/landing, tenant transport/types and React UI. The bounded VND bootstrap correction is documented in [API integration](api-integration.md).

Fresh P1 wrapper used the owned `p2-ready-final` pool and a newly named isolated regression site, never the user's shared/live site. Runs `2026-12-09-p1-181248-187107-{verify,operations,transport,boundary_checks,readiness,regression}` contain48+14+8+11+5+23=109 PASS mapped records. Native business validation reports success, with live model/AWS calls false. Raw results remain under docs/evidence/runs.

| Historical run/finding | Disposition |
|---|---|
| Provision001 unsupported region | Harness now consumes region/profile from the real CP bootstrap; Provision002 succeeded for two new sites |
| Fixtures001 final PID/cwd guard | Both tenant seeds committed correctly; reload guard expected data instead of data/sites. Guard fixed; explicit owned reload succeeded; no fixture reset |
| HTTP001 deep route404 | Native client-cache app_hooks needed explicit invalidation before graceful reload; later deep route200/no-store |
| HTTP002 dashboard417 | Frappe16 requires dictionary aggregate syntax; query corrected, HTTP005 passes scoped counts |
| HTTP003 internal list expected403 | Existing fail-closed lists legitimately return200 with empty rows; expectation corrected; raw event document denial checked independently |
| HTTP004 money profile failure | Fresh bootstrap precision was incomplete; bounded existing-profile correction and fresh canary verify0/6/6/no seed |
| Browser001 screenshot path blocked | Harness uses MCP-allowed OS temp, then copies PNG; missing original image remains explicit BLOCKED |
| Browser002 two assertions | Wrong expected case and premature use of native form global/older toast, not hidden PASS. Subsequent source/Portal state confirms behavior; Core001 later passed32 steps on its frozen bundle; Core002 repeats after the final recovery fix |
| Browser003 desktop capture | Viewport switch reloaded the app; snapshot captured loading. Browser004 data-ready follow-up passed |
| Clock001 residual host skew after allowed250ms adjustment | Future-event rule retained. Customer intents now use actual tenant-server time at intent creation; clock observation remains historical FAIL for its stronger ahead-of-host expectation |

Root npm uses pinned existing dependencies. No ESLint configuration was present; typecheck/build and focused Node tests run instead. npm install initially hit a Windows open/truncate error on the lockfile; replacing it byte-for-byte cleared that filesystem condition, and npm ci succeeded. No lockfile content was discarded.

Final gate mapping, source provenance and audit results are maintained in [acceptance](acceptance.md).

| Later finding/run | Resolution and evidence |
|---|---|
| Contract001 preflight git safe.directory | Per-command safe.directory for the repo, no global trust change; no native writes before failure |
| Contract002 large proposal500 | Nginx error proves executor permission denied at distro body directory. Private buffers configured/validated; Contract00419 PASS includes201 whole-refusal/200 complete lines |
| Contract003 Windows/Linux path mismatch | Fails before runtime login; recovered failure metadata discloses timestamp limits. Contract004 runs in WSL |
| Browser006 ux26 expected170000 vs actual170000.0 | Incorrect numeric text expectation kept FAIL; ux27 records stale denial, ux28/29 current quote reject PASS; no amount/data loss |
| Smoke001 three expected403 vs actual421 | Signed registry confirms those old P2 hosts are unpublished, default server421; Smoke0023 PASS, no state/route change |
| Final review: unresolved metadata erased on logout | Per-hashed-actor preservation, legacy single-key migration, no cross-actor display/delete. Build00312 tests, Recovery0016 browser steps, real committed wire-loss/replay and final Core002 |
| Build002 one unit expected invalid-clock rejection for an existing valid saved intent | Test now explicitly resolves both preserved actors before checking a fresh invalid timestamp; Build00312 PASS. Retry correctly retains its earlier valid server timestamp |

Earlier runs do not automatically prove the final dirty worktree. Core001/Core002 record complete source/bundle start/end sets and require equality. Build003 has source snapshots/logs; Performance002 uses the final product bundle. Exploratory Browser001/002/003 lack an initial full source set and retain that provenance limitation; their UI evidence is used for the unaffected behaviors only. Product commands/security/schema/legacy files are compared against ba8bc7c, not inferred from the filename or base SHA.

Not rerun in P3: every P2 crash/fence/registry fault-injection combination, every M01–M10 browser journey, production migration/backup/DR and providerAI. Fresh P1 native regressions, P3 admission/lifecycle/expiry/canary tests, affected HTTPS smoke and the final customer/Desk journey cover this phase's changes. Stubbed transport/dialog unit tests are explicitly separate from native permissions/concurrency.

Final verification: Audit003 known-runtime secret scan/48 immutable Orbit files PASS; Preservation0015 mapped checks PASS, all10 existing P2 source-path deltas accounted for and five Console generated files unchanged. Smoke00320PASS covers final deep shells/bundle, private File ACL and hashes/denial, page bounds, unique final Accepted request, P2 published/unpublished health, private buffer permissions and clean upstream worktrees. Docs001 records the required canonical documentation checker. A preflight-only Windows private-copy ACL error before Core002 accept was repaired; runner-events.json retains it and the stage resumed without replay or source change.
