# P3 — React Customer Portal

Status: Reference | Scope: P3 local synthetic implementation | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

**P3_COMPLETE=YES, P4_READY=YES trong profile local synthetic.** Final gates và giới hạn ở [acceptance](acceptance.md), bàn giao ở [closeout](closeout.md). Baseline `ba8bc7c` (`implement p2`), branch `saas`, clean worktree at entry. No commit/push/merge is authorized in this phase. The [baseline comparison](../../evidence/runs/2026-12-10-p3-baseline-001/result.json) matched all 387 P2 source fingerprints and existing Console bundle files.

| Maintained topic | Document |
|---|---|
| Legacy parity and scope | [Feature parity](feature-parity.md) |
| Frontend and serving architecture | [Architecture](architecture.md) |
| Read DTOs, commands and session contracts | [API integration](api-integration.md) |
| Tenant/customer isolation and evidence | [Security](security-isolation.md) |
| Screens and illustrated browser steps | [UI integration](ui-integration.md) |
| Measured frontend observations | [Performance](performance.md) |
| Gate mapping | [Acceptance](acceptance.md) |
| Regressions and historical failures | [Regression](regression.md) |
| Build, run and rollback | [Rollback and operations](rollback.md) |
| Final verdict and limitations | [Closeout](closeout.md) |

Two new P3-owned tenants are `p3-alpha-6e73e4.p2-dec09a.localhost:8445` and `p3-beta-042ce0.p2-dec09a.localhost:8445`, React entry `/portal/`, legacy `/shd_portal`. Both have separate native databases, two Customer scopes and deliberately repeated emails/equipment codes. Initial private fixture/credential state is in `/home/viettrung1404/.local/share/shd-platform/dec09a/operator/p3-fixtures.json`; no credential values belong in Git or this pack. Two additional P3 profile canaries intentionally remain Ready/Pending and unpublished.

One complete product M01–M10, no commercial tiers/payment/provider AI/React Operations/React Technician/production deployment. Desk and legacy flows continue to own their existing workflows. Current test progress is maintained in acceptance, not inferred from the presence of a screen.
