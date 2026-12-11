# Final candidate regressions

Status: Active | Scope: Final Hardening supplementary local closeout | Updated: 2026-12-11

Current native/HTTPS/static layers có evidence riêng; comprehensive browser/security signoff còn mở. Xem [tracker](README.md).

## FP01 targeted native regression

[Run2026-12-11-fp01-review-001](../../evidence/runs/2026-12-11-fp01-review-001/result.json)
ghi25 tests/site trên hai database synthetic, baseline SEC-01 reproduction và
giới hạn từng lớp. Suite dùng Frappe/ERPNext/MariaDB thật và rollback; không
recreate/drop database. [FP01 report](fp01-customer-access-grant.md) giữ disposition
cho preflight errors/File-hook harness error và archive reference. Daybreak scan
BLOCKED; chưa có HTTP/browser/full final-candidate regression.


## FP02–FP06 actual runs

Raw root: sibling `ERP.SmartHelpDesk-artifacts/final-hardening/`; each run retains
result.json and start/end source+bundle fingerprints. [Published summary](../../evidence/runs/2026-12-11-final-hardening-001/result.json)
references the raw results by digest. Private operator diagnostics/mailbox/credentials
stay in the owned WSL runtime and are not copied into this package.

| Run / command | Actual result | Scope / limitation |
|---|---|---|
| 2026-12-11-applicant-001 | FAIL | Config rewritten as root0600 prevented CP web access; fixed config owner/group/mode and graceful reload |
| 2026-12-11-applicant-002 | FAIL after 8 PASS rows | Native self-service User save correctly stripped role change; fixed server-controlled assignment of the sole Owner role after native verification |
| 2026-12-11-applicant-003 | 15/15 PASS | Real native signup/mailbox/key verification, duplicate, invalid/replayed key, Admin-only review→Active, ordinary tenant zero demo rows. 5 source files changed during development; this is not a frozen final-candidate full journey |
| First BMS seed | FAIL before business writes | Strict preflight counted P2 bootstrap grants/receipts/events as foreign data. Corrected to validate exactly the two native bootstrap grants/events/commands, not ignore arbitrary site data |
| Second BMS seed | PASS | BMS created through P5, seed uses real commands/native ledger; AIS and Minh Phát preserved |
| 2026-12-11-showcase-001 | FAIL after 2 PASS rows | Oracle expected WO Closed; source workflow closes Request while WO remains Customer accepted. Corrected oracle; no business state was changed to satisfy it |
| 2026-12-11-showcase-002 | 3/3 PASS | Replay digests identical; wrong profile denied; current stock/GL/SI/PE/manifest/27 named-role HTTPS logins. Backend source stable; frontend build changed during this native-only run |
| 2026-12-11-candidate-smoke-001 | 9/9 PASS | Final source+all four bundle fingerprints unchanged. Completion replay/protected verification state, four HTTPS shells, 28 emitted JS/CSS files match served bytes, AIS SID rejected on BMS |
| npm test | 33/33 PASS | Offline transport/contracts/intent/action fixtures; not 33 fresh business journeys |
| npm run typecheck | exit0 for all four apps | After final label/status changes |
| npm run build | exit0 for four production Vite builds | Final log final-hardening-build-final-002.log; later HTTPS byte-level check uses these emitted assets |
| Python domain guard unittest | 2/2 PASS | External/malformed domain rejected before runtime creation; existing domain identity immutable |
| Python AST | 7 files parsed | Syntax only, native imports/functions exercised separately |
| python scripts/docs/check_docs.py | PASS,108 managed documents | Local structure/manifest/links; no business/runtime/security certification |
| Initial browser connection attempts | BLOCKED historically | Existing Edge attachment later restored; original attempts unchanged |
| browser-exploration-001 | Raw failures retained | Found native root-RPC verification403 and auth width; some early screenshot path requests rejected by MCP roots |
| browser-regression-001 | Raw FAIL retained | Raw96PASS/15FAIL, frozen source/bundles; new AIS repair→SI/PE submit and separate purchase/onboarding; UI defects + oracle errors classified separately |
| browser-polish-001 | Raw FAIL retained | Raw35PASS/4FAIL plus2 captured supplemental steps (interrupted index); focus/theme/mobile/slug/error/retry/role checks; expired native invitation and wrong-label/persona oracles retained |
| browser-final-001 | 4/4 PASS | Final timeline/status regression + same paid invoice; source/bundles unchanged |
| browser-native-001 | 11/11 PASS | Read-only real DB reconciliation: stock/GL/SI/PE/PR/roles/private file/new tenant zero demo; frontend rebuild occurred concurrently, native-only proof |
| candidate-smoke-002 and003 | 9/9 each PASS | Before/after last timeline fix; final003 all emitted assets match HTTPS bytes |
| Current build/typecheck/offline | exit0;33/33PASS | Four builds; later shared timeline change rebuilt Ops/Tech with tsc; logs in raw archive |
| Security review/final comprehensive acceptance | OPEN / NOT RUN | Managed separately; no Daybreak verdict fabricated |

Runtime read from BMS: Frappe16.33.1, ERPNext16.34.2, smart_helpdesk0.2.0,
Python3.14.10, MariaDB10.11.14. No model/provider calls or paid services were used.
Source/bundle manifests distinguish development runs from the frozen smoke; the
base commit alone does not identify dirty candidate behavior. All historical
failures remain, and no assertion counts from different layers are summed.

Current browser details, raw counts/digests, step IDs and separate failure review:
[published index](../../evidence/runs/2026-12-11-fp03-fp05-browser-001/result.json).
Every selected functional/UX claim is scoped in FP03/FP05; none closes the security
dependency. Do not replace historical result.json values with reviewed verdicts.

Current package:166 browser step records including2 supplemental captures,163 screenshots;3 early MCP-path captures are explicitly missing. Final archive002 was re-read against every entry SHA256. Raw counts are not all green.
