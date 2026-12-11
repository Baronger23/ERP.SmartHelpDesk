# Customer frontend architecture

Status: Reference | Scope: implemented P3 boundaries | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

The tenant browser runs React 19/TypeScript/Vite/Tailwind/Router from the root npm workspace and lockfile. Orbit v1.0.0 remains immutable; shared components, palette, theme, sidebar state and button variants come from `packages/ui`. Copyright remains in that package and the Portal footer. No new state/UI library was introduced. Console remains a separate application and origin.

~~~mermaid
flowchart LR
    B[Customer browser] --> I[Canonical tenant TLS ingress]
    I --> A[Fresh P2 admission]
    A --> S[Frappe portal shell]
    S --> R[React feature routes]
    R --> Q[portal_workspace bounded DTOs]
    R --> C[Existing api.execute commands]
    Q --> P[Native RBAC and M10 scope]
    C --> P
    P --> D[(Tenant MariaDB and private files)]
    E[ERPNext Desk staff] --> C
~~~

`frontends/customer-portal/src/features` separates dashboard, request list/intake/detail, equipment/history and command intents. `lib` contains session context, read lifecycle, exact decimal/timezone presentation and opaque pending-intent metadata. `components` contains customer layout primitives and native accessible confirmation dialogs. Route bundles are lazy except the initial dashboard/layout. The API adapter is `packages/frappe-client/src/tenant.ts`; runtime DTO checks/types are `packages/shd-contracts` (`@shd/contracts`). This is an additive base for P4; the customer command allowlist stays narrow.

Vite asset base is `/assets/smart_helpdesk/portal/`, router basename `/portal`, output is ignored `smart_helpdesk/public/portal`, with hashed assets and a Vite manifest. `www/portal.py/html` serve the isolated shell. A Frappe website route rule maps `/portal/<path>` to that shell; React handles unknown UI routes. API/private-file URLs retain their native handlers. Desk does not load Orbit/React assets.

The site setting `shd_react_portal=1` opts into the route and customer landing; default remains legacy. Native `staff_home.home` changes only the existing customer branch. Staff/technician/agent branches keep their precedence. Guest shell contains no business data; native login plus bootstrap establish the tenant session. Admission runs before both guest and authenticated business access. Static JavaScript/CSS contain no tenant business data.

No persistent business-data cache is used. Query responses belong to the mounted route and authentication epoch; late responses are discarded. Logout/login broadcasts an identity-change signal to other Portal tabs on the same origin, clears state and aborts requests. Theme is the only localStorage entry. Unresolved opaque metadata survives logout/account switches, keyed by the hashed actor, and only that actor can resolve its real receipt. It is cleared after a confirmed result or definitive rollback, not merely on logout. SessionStorage contains only an opaque command key, command name, hashes and server-issued intent time, never the payload/password/CSRF/session cookie.

Commands retain the existing transaction/idempotency/authority boundary. The Portal takes an actual tenant server timestamp when creating an intent, freezes it with the payload/key and reuses it on retry. Backend future-event validation remains unchanged. Exact decimal strings are formatted without binary-number conversion; displayed dates use the bootstrap tenant timezone.
