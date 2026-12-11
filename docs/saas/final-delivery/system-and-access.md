# Implemented system, repository and access boundaries

Status: Active | Scope: final local architecture, roles and lifecycle | Updated: 2026-12-10

Đây là mô tả implementation local được kiểm tra trong P7; [target architecture](../target-architecture.md) vẫn phân biệt các hướng thiết kế chưa triển khai. Quyết định phạm vi [D20](../decisions.md) xác định một sản phẩm đầy đủ M01–M10, mỗi doanh nghiệp một Frappe Site/database. Customer, SHD Site, Equipment, Agreement, Access Grant và Contact Authority tiếp tục là domain *bên trong* doanh nghiệp. Production Deployment không còn là phase bắt buộc.

```mermaid
flowchart LR
  Browser[Existing Edge] --> Console[React SaaS Console]
  Browser --> UI[React Portal / Operations / Technician]
  Browser --> Desk[Native ERPNext Desk]
  Console --> CP[Control Plane Frappe + shd_platform]
  CP --> CPDB[(Control database)]
  CP --> CPQ[Control Redis / worker]
  CPQ --> Broker[Validated operations / signed executor broker]
  Broker --> Exec[Provisioning executor: separate OS identity]
  Exec --> Registry[Binding / host / activation registry]
  UI --> Ingress[TLS ingress / Host-SNI / signed site selection]
  Desk --> Ingress
  Registry --> Ingress
  Ingress --> Pool[Frappe + ERPNext + smart_helpdesk]
  Pool --> A[(Tenant A database + site files)]
  Pool --> B[(Tenant B database + site files)]
  Pool --> DQ[Data Redis: native site namespaces / RQ]
  DQ --> DW[Data workers: site + actor context]
```

Source: [local runtime builder](../../../infra/deploy/platform_local.py), [executor](../../../infra/provisioning-executor), [Control Plane app](../../../apps/shd_platform/shd_platform), [tenant hooks](../../../apps/smart_helpdesk/smart_helpdesk/hooks.py), [ingress/security design](../security.md). Shared Data workers/processes are not container isolation per tenant; finite shared CPU/RAM creates the noisy-neighbor effect measured in P7. CP and Data Redis identities are separate; within Data, native site/database prefixes and site-bound jobs supply isolation. P7 directly checked same logical cache/lock/job identifiers and cross-database denial.

## Repository and frontend responsibilities

| Actual directory | Responsibility and boundary |
|---|---|
| `apps/smart_helpdesk/` | M01–M10, domain commands, native guards/hooks, scoped portal/staff queries, RAG/Agent and site governance. No replacement of stock/accounting ledgers. |
| `apps/shd_platform/` | Control Plane tenant/onboarding/pool/binding/operation/audit records and permission checks. Separate site; no Customer business-data aggregation. |
| `frontends/customer-portal/` | React/TypeScript/Vite customer views, intake, estimate decision and acceptance. |
| `frontends/operations/`, `frontends/technician/` | Internal operational surfaces and technician assignments/visits. |
| `frontends/saas-console/` | Applicant and Platform Admin registration/review/provisioning/lifecycle. |
| `packages/erp-workspace/` | Shared operational routes, record actions, forms, confirmation, KPI, AI UI. |
| `packages/frappe-client/`, `packages/shd-contracts/`, `packages/ui/` | Same-origin Frappe transport, typed DTO validation, Orbit UI primitives/tokens. |
| `infra/provisioning-executor/`, `infra/deploy/` | Restricted local worker/broker/ingress and owned runtime operation. Existing Docker/deployment material is retained. |
| `scripts/tests/saas/`, `docs/` | Reproducible checks; maintained contracts, decisions, acceptance and evidence indexes. Raw P7 data lives outside Git. |

See the maintained [monorepo mapping](../monorepo-structure.md) and [frontend integration](../frontend-integration.md) for file-level detail. Orbit is the current visual baseline; selecting React, Tailwind and shared primitives does not mean every screen is a shadcn/ui component. Native Desk remains the operational fallback for ERP documents, user administration and complex native forms.

React uses same-origin cookie sessions, CSRF and scoped read DTOs. Writes reuse `smart_helpdesk.api.execute` and its command allowlist/transactions/revision/idempotency contract; confirmation UI is an affordance, not authorization. Pending intent survives ambiguous outcomes and checks the server receipt. See [API boundary](../../../apps/smart_helpdesk/smart_helpdesk/api.py), [portal](../../../apps/smart_helpdesk/smart_helpdesk/portal_workspace.py), [staff](../../../apps/smart_helpdesk/smart_helpdesk/staff_workspace.py) and [client](../../../packages/frappe-client/src).

## Roles and lifecycle

| Actor | Authority | Important exclusion |
|---|---|---|
| Applicant / SHD Tenant Owner | Own CP applications and progress | No approval or tenant-business session inherited from CP |
| Platform Admin | Review and audited tenant lifecycle operations | CP role does not grant native ERP Customer/stock/finance reads |
| Tenant Admin | Site-local users, roles and master setup | Cannot select another database/site via request payload |
| Service Manager / Dispatcher | Scoped service, triage, entitlement, scheduling and KPI | Server verifies grants, state, current assignment and revisions |
| Field Technician | Assigned work, visits, material/time/evidence and restoration | Native stock role does not bypass SHD scope or customer approval |
| Warehouse / Purchasing | Reservation, custody, demand, procurement and native stock/purchase documents as granted | ERPNext and SHD checks both apply |
| Billing Accountant | Estimate, charge, native invoice/payment with scoped ERP roles | No SaaS checkout/subscription billing workflow |
| Customer Contact | Own scoped service records; cost/acceptance only with valid Contact Authority | Other customer and other tenant records/files denied |
| AI reviewer / worker | Approved tools/knowledge and actor/site-bound execution | Model/source text cannot grant authority or approve its own proposal |

Actual AIS role names are retained for compatibility; their existence is not a hardcoded enterprise Company binding. Native permissions remain in [security.py](../../../apps/smart_helpdesk/smart_helpdesk/security.py) and [native_security.py](../../../apps/smart_helpdesk/smart_helpdesk/native_security.py). Administrator is a site-local privileged identity, so operator/secret separation remains essential.

Applicant signs into CP → submits application → Requested with no Data Site → Platform Admin confirms or rejects → worker reserves immutable binding and executes idempotent create/install/bootstrap/health steps → automatic open-ended Active after successful health. Synthetic account-setup URL is delivered in a private local mailbox; real SMTP/delivery is not claimed. CP password/session is not copied into tenant. Suspend fences admission and revokes sessions; resume restores supply without a commercial renewal flow. Retry/recovery/audit use operation/binding/version checks; an arbitrary browser shell/path is not accepted. See [Control Plane](../control-plane.md), [onboarding service](../../../apps/shd_platform/shd_platform/service.py) and [site action](../../../infra/provisioning-executor/site_action.py).

## AI architecture and verification limit

[Agent runtime](../../../apps/smart_helpdesk/smart_helpdesk/agent_runtime.py) stores runs/steps/checkpoints in the tenant DB, queues after commit, restores actor/site context and uses leases/checkpoints for recovery. [Proposals](../../../apps/smart_helpdesk/smart_helpdesk/agent_proposals.py) bind human decisions to current inputs and execute through existing commands. [Governance](../../../apps/smart_helpdesk/smart_helpdesk/ai_governance.py) checks tenant opt-in, allowed provider/model, request/concurrency/budget, usage reservation/settlement and circuit state before dispatch and after relevant changes.

[RAG](../../../apps/smart_helpdesk/smart_helpdesk/rag.py) keeps generation/chunks/embedding metadata inside each site's database, filters publication/validity/revision/model/company/customer/site before use, and preserves citations/provenance. A separate external vector service is not part of this verified local path. P7 reuses frozen P6 duplicate-ID fixtures to test retrieval and HTTP-stub orchestration. Recall/MRR and literal citation validity are measured; actual model semantic quality, real tokens and cost remain **NOT RUN**. Newly provisioned business tenants default to AI off.


## Current local access guide — FP02–FP06

Use the [maintained local setup and role guide](local-operation-and-demo.md) for
Console/AIS/BMS URLs, private credentials, native mailbox handling, startup and
12–15/5-minute demo scripts. All example companies/accounts are fictional.
Console now permits opted-in self-registration through native email verification;
company approval remains manual. Owner and tenant ERP sessions/passwords are
separate. A received request is not an Active ERP tenant.

Role entry: Applicant/Platform Admin→Console; Customer→Portal;
Dispatcher/Warehouse/Purchasing/Accountant/Manager/Reviewer→Ops and role-appropriate
native Desk; Technician→Tech. Tenant Admin configures native roles and explicit
scopes. Portal scope must identify the correct Customer/Site; Contact Authority
for approve/accept remains independent. [FP01](../final-hardening/fp01-customer-access-grant.md)
holds the current security contract and its own evidence, not a general scan PASS.

Current feature/test limitations and source revisions are in [Final Hardening](../final-hardening/README.md).
Historical P7 accounts/results above remain historical; never copy credentials,
private bearer setup URLs or DB config into the report.
