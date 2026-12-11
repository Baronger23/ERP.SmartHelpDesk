# Portal API integration

Status: Reference | Scope: P3 additive read contract | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Legacy `portal_queries` and `api.execute` signatures/semantics are unchanged. New endpoints live in `smart_helpdesk.portal_workspace`; their wrapper follows IC-01 (`contract_version`, `observed_at`, `timezone`, `data`, optional `page`) with separately typed DTOs in `packages/shd-contracts`. They do not replace the strict legacy IC-01 response schema. `request_detail` reuses the legacy projection after checking explicit size bounds and adds public site/receipt/milestone fields.

| Endpoint | Method/input | Output and bounds |
|---|---|---|
| bootstrap | GET, native guest/auth session | Current identity/capability, CSRF, timezone, no customer data for Guest |
| dashboard | POST, no arguments | Scoped status counts, pending estimate count, five recent requests; counts describe read scope, not approval authority |
| requests | POST offset/limit, optional equipment/completed | 20 default, 50 maximum, deterministic order, `has_more`; equipment reauthorized |
| catalog | POST sites or equipment, site, offset/limit | Active scoped selectors, maximum50 per page; no unbounded catalog download |
| equipment_list / equipment_detail | POST pagination / equipment ID | Public model/serial/site, no configuration JSON or internal stock data |
| request_detail | POST request ID | Current estimates/work packages/waits and server capabilities; at most100 parents per category, at most200 lines per current quote; oversized quotes are rejected whole |
| timeline | POST request ID, offset/limit | Allowlisted real event metadata for independently authorized request/work/wait/estimate/visit parents, including supersession; no actor/payload/command snapshot |
| files | POST request ID, offset/limit | Private attachments of authorized request/work/current estimates, maximum50; no visit evidence automatically republished |
| command_outcome | POST command/key | Actor-bound receipt result after reauthorizing every saved access check; remains available when UI rollout flag is off |

All POST reads require native CSRF. Scope/missing valid-shape IDs use the same403 boundary; malformed/page/unexpected arguments use native validation errors. File downloads retain native File/parent checks and fresh ingress admission. This phase offers customer read/download; staff evidence upload remains on the existing staff/KTV endpoint. Direct forged upload is tested separately.

`api.execute` remains the only customer business write entry: `receive_request` with company/customer/site/equipment/subject and immutable timestamps; `decide_estimate` with estimate/binding_hash/approve/reason; `accept_work` with work_order_id/evidence/occurred_at. Linked scopes, live Contact Authority/amount limit, status/expiry and idempotent replay are checked by existing handlers. No generic SHD CRUD is used by React.

Network ambiguity retains the same intent/key/payload. Opaque metadata is retained per hashed actor across logout/account switches; another account neither displays nor deletes the unresolved key. Reload recovers from the actor's receipt using opaque metadata, without persisting business text. `Unknown` means no committed receipt was observed, not proof that an in-flight transaction was cancelled. A different payload cannot silently reuse or replace the pending intent. Definitive native validation rollback releases the failed intent for correction; receipt replay still rechecks scope.

The client validates envelope/version/page and nested public DTO fields, drops old authentication epochs, uses same-origin credentials/no-store and sends CSRF only to the current origin. It translates selected compiled stale/authority/idempotency/concurrency/future-event/size messages into safe codes; logs only method/status/code, without native traceback/locals, tokens or payloads.

One compatibility fix was required: P2 bootstrap had written System Settings rows without all native defaults/precision metadata needed by the already-selected VND profile. `platform_bridge.bootstrap.configure_vnd_profile` now establishes the existing0/6/6 contract and refuses automatic reinterpretation when monetary documents already exist. [Fresh canary](../../evidence/runs/2026-12-10-p3-profile-002/result.json) verifies fresh install, native precision and no demo business seed. Precision repair was confined to the new P3 sites before their first monetary document. A later native display-currency default repair set VND without changing the already-correct numeric profile. Fresh Profile002 also verifies that default; existing P2 demo tenants were not migrated.

Native `SHD Request.subject` is Data/varchar(140). Bootstrap exposes `subject_max_length`; the form obeys140, with the existing native overlength error unchanged. Contract004 tests141 rejection,201 quote-line whole-refusal,200 complete lines, real quote expiry/dashboard exclusion, flag-off receipt and both native landing choices.

Ingress compatibility: large native proposal bodies exposed executor permission denial at distro `/var/lib/nginx/body`. The canonical local config now uses executor-owned0700 client/proxy buffers; body8MiB, trusted ingress headers, admission and signed registry stay unchanged. Contract004 executes the positive large body and bounds after `nginx -t` and a graceful reload.
