# Customer Portal — feature parity

Status: Reference | Scope: P3 implementation mapping | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Baseline source: `ba8bc7c`, legacy `www/shd_portal.py/html`, `public/js/customer_portal.js`, `public/css/customer.css`, `portal_queries.py`, `api.execute`, `operations.py`, `commercial.py`, `security.py`, `native_security.py`, `hooks.py`. This mapping is a design/implementation inventory; acceptance results are recorded separately. Legacy remains available.

| Existing behavior / gap | Source and real boundary | Role/scope/authority | React surface / selected treatment |
|---|---|---|---|
| Login and role landing | Native login; `shd_portal.get_context`, `hooks.role_home_page` | AIS Customer Portal; Website User; tenant host | Native session login in `/portal/`; opt-in route, legacy landing retained |
| Intake site/equipment selectors | `portal_queries.intake_catalog` | Scoped `get_list`, Active site/equipment | Paginated catalog adapter; no unbounded select download |
| Create request | `api.execute:receive_request` | Service operate grant; linked site/equipment same scope | Request form, immutable payload/key on retry, busy guard |
| Request list/load more | `portal_queries.list_requests` | Service read grant, permission query conditions | Paginated requests and completed service history; bounded filter adapter |
| Request detail/status/SLA | `portal_queries.get_request` | Same nonexistent/out-of-scope denial; per-record permits | Detail, deadlines, current work packages and waits; reuse existing projection within explicit size bound |
| Current estimates (multiple packages) | `get_request.estimates`; `decide_estimate` | Finance read/operate, WO operate, effective Approve Cost authority and amount limit | Visible customer quote lines/expiry, explicit confirm/reason, unchanged binding hash |
| Acceptance | `get_request.work_orders`; `accept_work` | Technically complete, operate, effective Accept authority | Explicit evidence/confirm; unchanged timestamp and command receipt contract |
| Dashboard (new projection) | Scoped counts/recent request rows | Read only, same permission queries | Counts are scoped; no cost/profit/stock/customer directory |
| Timeline (legacy only shows current state) | `SHD Event` internal; request milestone fields | Authorize each parent before selecting allowlisted event metadata | Bounded timeline; real event IDs/type/version/time, no payload/actor/command disclosure |
| Equipment list/detail (new surface) | SHD Equipment + scoped requests | Service read grant | Model/serial/site and paginated history; no configuration/internal JSON |
| Files (legacy has no upload UI) | Private native File + parent permission, `security.protect_file`; staff `service_queries.upload_evidence` | Customer reads authorized parent; upload remains staff/technician boundary | Private file list/download on detail; no customer upload/delete/reassignment or privilege expansion |
| Account (new surface) | Current native session user only | Own account; no authority/grant administration | Identity/timezone, logout; contact administrator for account changes |
| Staff execution/native ERP | Existing Desk commands and native permissions | Staff roles and grants | Desk retained; never proxy customer through staff account |
| Technician/AI/material/ledger | `/shd_work`, native ERP, separate APIs | Existing role/scope controls | Outside P3; no new routes or workflow |

P3 projections add only bounded read DTOs/bootstrap. Mutations stay on `smart_helpdesk.api.execute`. Route guards supplement backend authorization. Feature availability and test completion must be checked against the final acceptance pack, not inferred from this table.
