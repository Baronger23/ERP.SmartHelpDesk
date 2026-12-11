# Final Hardening acceptance

Status: Active | Scope: Final Hardening supplementary local closeout | Updated: 2026-12-11

In progress. Functional browser/native đã chạy; comprehensive final signoff còn mở; xem [tracker](README.md).

## FP01

| Gate | Trạng thái | Nguồn |
|---|---|---|
| SEC-01 source diagnosis và backend patch | Confirmed / implemented trong working tree | [FP01](fp01-customer-access-grant.md) |
| Conditional scope validation, legacy fail-closed, internal permissions compatibility | PASS targeted native,25 tests mỗi database synthetic | [Evidence](../../evidence/runs/2026-12-11-fp01-review-001/result.json) |
| Standard local Daybreak scan | BLOCKED: access denied, localSecurityEnabled=false | Bootstrap trong FP01 report; chưa có scan ID |
| HTTP/browser/full integration hoặc production signoff | NOT RUN trong FP01 | Không dùng historical P3/P4/P6 evidence thay fresh verification |

FP01 native subset không đóng FP05 hoặc Final Hardening tổng thể.


## FP02–FP06 current gates

| ID | Mandatory criterion | Current status / evidence |
|---|---|---|
| FP02-N | Native applicant signup/verification/Owner; manual approval→Active; no automatic demo | PASS native/HTTPS run applicant-003 (15 rows); current smoke separate |
| FP02-B | Applicant/Admin browser journey and result tracking/screenshots | Executed with native recovery after root-RPC fix; Admin approval→Owner Active; original failure retained in FP05 |
| FP03-S | Four Orbit apps compile/tests/production builds; focus/status/labels/display/theme changes | Implemented; static/build PASS in [regressions](regression-results.md) |
| FP03-B | Role exploratory + before/after images, mobile/desktop/light/dark/modal/error/navigation | Selected four-app screens/360px/themes/modal/offline/empty verified; not exhaustive matrix; see FP03 |
| FP04-N | AIS+BMS M01–M10, command/native workflows, manifest/preflight/replay/ledger consistency | PASS native/HTTPS showcase-002; original showcase001 failure retained |
| FP04-I | Replay keeps business tables, native finance/stock, manifests/passwords and historical Minh Phát | PASS whole-table digest before/after; no reset/rename |
| FP05-P | Protocol/inputs/source freeze/evidence schema prepared | Prepared in [FP05](fp05-final-browser-journey.md) |
| FP05-B | Integrated current browser journey + backend/native reconciliation | Executed AIS repair→native SI/PE658.500VND/outstanding0; separate purchase/onboarding branches, native11/11PASS; remaining coverage in FP05 |
| FP05-D | Separately managed security review resolved before comprehensive final acceptance | OPEN dependency; no Daybreak verdict claimed |
| FP06-D | Current contract/docs/access/local/role/demo scripts and P6 disposition | Implemented; docs checker PASS recorded separately |
| FP06-A | Final candidate signoff against all mandatory acceptance criteria | NOT RUN until dependencies/browser complete |

**FINAL_HARDENING_COMPLETE=NO.** P0–P7 histories and mandatory criteria remain;
current targeted passes do not erase remaining browser coverage or security dependency.
