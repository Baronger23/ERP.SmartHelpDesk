# Known issues, limitations and Future Work

Status: Active | Scope: final local MVP limits | Updated: 2026-12-10

No actual-model credential is configured: **LIVE_AI_VERIFIED=NOT RUN** by user instruction. No semantic model quality, real token/cost, human review or paid-provider success is asserted. New tenants retain AI-off defaults; opt-in requires operational provider/actor/resource policy. HTTP stub evidence is explicitly labeled.

Known UI debt: generic Agreement Active copy appears as “Đang xử lý”; some technician material-readiness detail headings still expose technical field keys. Strict native-dialog Tab-loop QA observed BODY focus, although the native top layer remained modal and no application background control received focus in the follow-up. These are disclosed usability/accessibility limits, not stock/accounting corruption or authorization bypass. There is no WCAG certification or human preference study.

The integrated browser run uses explicitly created synthetic fixtures. Initial roles/Customer A/B/site/equipment/stock came from native acceptance commands after the clean-site check; GUI-created Agreement and supplementary User/Customer C/Site C/Equipment C are separate actual actions. This is not a wholly manual, unseeded cold-start study. Native PM/checklist and shortage/partial-purchase branches passed regression; their GUI execution is not claimed from the core repair journey.

Tenant Admin must configure native master permissions: System Manager can manage User/roles, but creating Customer requires ERPNext Sales Master Manager. The actual demo assigned that role through User UI; no global role bypass or automatic grant to customer/staff accounts was added. Synthetic invitation mailbox does not prove public SMTP delivery, anonymous registration, SSO or custom-domain support.

Shared local compute permits noisy-neighbor impact. Tests cover1/2active benchmark tenants and1/2/4closed-loop clients, not the full deployed-site count or production-scale ERP writes. Manual baseline has one clean create and one recovery after failures. The machine has2CPU/2.35GiB RAM; starting new sites/build/test workers can increase swap pressure. No universal latency, availability, RPO/RTO or capacity promise follows from these runs.

Fresh tests establish transactions/receipt replay/selected races/native permissions and injected expired-lease recovery, not power-loss, actual process-kill recovery, off-site retention or fleet failover. Existing backup/restore tools and historical drill evidence are retained. No production database or existing tenant was reset/deleted; owned new synthetic resources remain for inspection. No commit/push/merge was performed.

Public Production Deployment was removed from the mandatory roadmap by D20; P7 is the final phase. Public cloud/Kubernetes, production promotion/image signing/CI-CD, HA, advanced telemetry/alerting, per-tenant compute scheduling, encrypted off-site backups/PITR and advanced disaster recovery are **Future Work**, not local-MVP blockers. Existing Docker, infrastructure and backup mechanisms remain. PUBLIC_PRODUCTION_READY and CLOUD_DEPLOYED are out of scope/unverified, not claimed YES.

Rollback within current scope: return to the compatible recorded release/flags for affected frontend/provider policy, leave AI off when unsure, fence the named tenant if needed, and preserve DB/files/receipts/usage/audit. Do not revert native ledgers, drop additive schema or replay ambiguous writes to restore a visual state. Detailed rollback procedures remain in the relevant P1–P6 packs and [local operations](local-operation-and-demo.md).


## Current supplement — FP02–FP06

The P7 findings remain historical. Current existing-Edge browser execution and
fixes are recorded in the [UI register](../final-hardening/fp03-ui-ux-polish.md)
and [FP05 journey](../final-hardening/fp05-final-browser-journey.md). Selected
four-app themes/mobile, dialog keyboard, form/empty/offline/denied feedback and
real repair→native SI/PE settlement have evidence. This is not exhaustive screen/
role/state coverage, fresh PM/finding/knowledge mutation or full cold-start master
setup. Raw failures and mistaken oracles are preserved separately from review.

Anonymous registration uses native Frappe verification/password and a private
synthetic operator mailbox; external SMTP/public delivery remains unverified.
Native setup links expire after1200seconds in the current runtime; expired links
require a fresh native reset, not an expiry bypass or database verification edit.
Visit evidence remains internal/private; Portal does not republish Visit files.
AIS+BMS showcase is explicitly seeded; the ordinary browser-created tenant has
zero demo rows. Existing data remains. Comprehensive final acceptance waits for
the independently managed security review and remaining browser prerequisites.
FINAL_HARDENING_COMPLETE=NO; no historical result was rewritten.
