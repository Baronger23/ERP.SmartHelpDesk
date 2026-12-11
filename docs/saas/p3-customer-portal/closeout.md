# P3 closeout

Status: Reference | Scope: local synthetic handoff | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

**P3_COMPLETE=YES — P4_READY=YES in the local synthetic profile.** Runtime, frozen final-bundle journey, security/preservation and documentation gates have passed; mapping is recorded in [acceptance](acceptance.md). This verdict is local synthetic readiness, not production deployment readiness or P4 implementation.

| Tenant | React Customer Portal | Existing surfaces |
|---|---|---|
| Alpha — P3 An Phúc Synthetic | [Open Alpha](https://p3-alpha-6e73e4.p2-dec09a.localhost:8445/portal/) | Same host `/shd_portal`, staff `/desk`, `/shd_work` |
| Beta — P3 Bình Minh Synthetic | [Open Beta](https://p3-beta-042ce0.p2-dec09a.localhost:8445/portal/) | Same host legacy/Desk/Technician |
| Control Plane | [SaaS Console](https://platform.p2-dec09a.localhost:8444/console/) | Separate native realm; no Customer credentials from CP |

Both new sites are owned P3 synthetic databases, two Customer scopes each, duplicated emails/equipment codes across sites, repeated private filenames with different content hashes. Existing P2 demo tenants and the P1/main Bench are retained. Primary approver/viewer/other/empty/expired/staff fixtures and passwords are stored privately in `/home/viettrung1404/.local/share/shd-platform/dec09a/operator/p3-fixtures.json`; no values appear here. Revokable personas deliberately remain revoked; two fresh profile canaries remain Pending/unpublished. A Windows test copy is restricted to the current user's file ACL under `.codex/tmp/shd-p3`, outside Git.

[Operations/rollback](rollback.md) contains the exact start command, build prerequisites and flag procedure. The owned pool remains running for demonstration; do not rerun setup/reset against it. `npm ci`, `npm run typecheck`, `npm test`, `npm run build` build both deployed frontends. Refresh tabs after a build because this local output does not retain old hash generations. Keep production backup/artifact rollout/DR as P7 work.

Implemented screens: login/role denial, scoped dashboard, paginated requests/intake/detail, true event timeline, quote approval/rejection, work acceptance, equipment directory/detail/history, completed service history, private attachment download and own account. [Parity](feature-parity.md) maps each to the legacy/native behavior. [UI report](ui-integration.md) indexes real screenshots and expected/actual/source IDs, including the final32-step Customer→Desk→Customer journey.

API integration uses native login/logout and `portal_workspace` bootstrap/dashboard/requests/catalog/equipment_list/equipment_detail/request_detail/timeline/files/command_outcome. Business writes remain exactly `api.execute` receive_request/decide_estimate/accept_work. Site hostname/trusted ingress chooses tenant; RBAC/grant/authority/parent/native File checks stay in backend. No CP proxy or generic business CRUD. Unresolved opaque receipt metadata survives logout/account changes under actor hashes; private business payloads/tokens/passwords never enter persistent storage.

Evidence: HTTP00593PASS, Security00173PASS, Profile00211PASS, Contract00419PASS, Build00312 frontend tests and5 command gates, Static001 syntax/9 docs-tool tests/14 dialog checks, final Core00232PASS, Recovery0016PASS, real TLS response-loss/replay1PASS, final Smoke00320PASS, P2 Console continuity2PASS and fresh isolated P1 wrapper109PASS. These are different layers, not one invented aggregate suite. [Acceptance](acceptance.md), [regression](regression.md) and raw results retain failed earlier attempts and corrected expectations. [Performance](performance.md) records the same-browser/fixture resource observations and final lazy chunks without a speed-superiority claim.

Compatibility fixes: complete the already-selected VND native defaults/precision profile with a guard against automatic reinterpretation of existing monetary data; use private executor Nginx buffering paths after a proven large-body permission500; derive subject140 from actual schema; use real server time per immutable intent; retain per-actor recovery metadata after logout. Domain workflow/security/idempotency/transaction handlers, DocType schemas and ERPNext/Frappe core were not refactored.

Limits/NOT RUN: every P2 crash/fence/registry fault combination was not repeated in P3; every M01–M10 browser workflow, browser packet-drop emulation, OS file-save destination, SQL query profiling, fleet/device performance, remote CI, production migration/backup/DR, MFA/public onboarding, payment/providerAI and React Operations/Technician remain unverified or outside this phase. Local shared-source operator/WSL trust is not RCE containment or immutable fleet release. No commit, push or merge was performed; baseline is ba8bc7c on saas, and the final dirty source/bundle is fingerprinted in Core002.

[Final audit003](../../evidence/runs/2026-12-10-p3-audit-003/result.json) passes known-secret textual scan and all48 immutable Orbit reference hashes. [Preservation001](../../evidence/runs/2026-12-10-p3-preservation-001/result.json) passes generated Portal secret scan, all10 documented changes among387 P2 source paths, unchanged five Console bundle files, protected business/security/schema/legacy paths and current final-core fingerprints. Upstream Frappe/ERPNext worktrees are clean in Smoke003. [Docs001](../../evidence/runs/2026-12-10-p3-docs-001/) contains the final documentation checker run. Earlier scan checkpoints remain retained.
