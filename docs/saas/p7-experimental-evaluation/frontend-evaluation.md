# Frontend task measurement and UI QA — RQ5

Status: Active | Scope: real background Edge observations | Updated: 2026-12-10

`frontend-performance-002`: three repetitions/condition, randomized order seed20261210, Alpha Customer A, same12 requests/limit20,1440×900, light theme, warm HTTP/application cache. Task: open own first-page request list. React `/portal/requests` and legacy Frappe `/shd_portal` use existing scoped APIs; legacy also loads intake/catalog, so feature cost is not identical. No source/bundle change within runs. No users participated in a preference/usability study.

| Observed metric | Legacy mean | React mean | Interpretation |
|---|---:|---:|---|
| MCP navigation→ready wall time | 802.47ms | 874.52ms | Includes MCP/automation overhead; React not faster in this sample |
| In-page observed ready time | 682.27ms | 751.10ms | Upper bound until automation observes readiness, not pure rendering time |
| First contentful paint | 356.00ms | 330.67ms | Browser Performance API; first paint is not full task completion |
| DOMContentLoaded | 379.63ms | 301.77ms | Different document/application startup paths |
| TTFB | 81.63ms | 89.47ms | Same shared local ingress/hardware, not isolated server benchmarks |
| API/RPC requests | 2.00 | 2.33 | React one repeat includes an additional bootstrap; not removed from result |
| API transfer size | 2,702B | 3,475.33B | ResourceTiming transferSize, warm-cache measured conditions |
| Decoded API body size | 2,102B | 2,775.33B | Not total page/HTML bytes, not cold-cache download budget |

Raw rows, sample SD/variance/linear percentiles and source hash: `analysis/frontend-summary.json`, `frontend.csv`; n=3 means p99 absent and no inferential confidence interval or significance claim. The task completes6/6 times, with no foreign tenant canary. This is one task/fixture/browser; no generalized React productivity, cold-start, technician device or network-capacity claim.

Instrumentation correction is explicit: `frontend-performance-001` counted only URLs containing `/api/`, but pinned legacy Frappe RPC posts to `/`. `frontend-interactions-001` diagnostic recorded two actual root XHRs200. The corrected driver includes root XHR/fetch and `/api/`, captures its source/plan before new measurements, and preserves the first six rows separately; the sets are not pooled. Explanatory amendment JSON was written after initial cells, while driver and measurement plan were already frozen before them. Both performance drivers subsequently failed in their separate post-measurement offline test because controls were inspected before the asynchronous page settled; those exit failures remain in `driver-exit.json`. Six successful measurement rows are not represented as a successful whole script. Offline/recovery was verified in the independent interactions run, without rerunning measurements for images.

## QA results and actual screenshots

`frontend-qa-001`: **24/24 captured cases PASS**: Console, Customer Portal, Operations and Technician entry screens ×1440×900/820×1180/390×844 ×light/dark. Real DOM measures viewport, global horizontal overflow, theme state, current heading/alerts and foreign canaries. Screenshots are actual Edge, background only. Selected mobile light and desktop dark images were visually inspected; this is not a full visual/accessibility audit or exhaustive traversal of every screen at every width.

`frontend-interactions-001`: **4/4 PASS**, including root-XHR diagnostic, online-before-offline, actual failed read/error UI while offline, then successful online recovery. No offline ERP write replay is implemented or exercised. `frontend-keyboard-001`: **4PASS/1FAIL**. Mobile navigation opens and Escape closes it, confirmation draft is captured, Escape cancels without submission; strict “activeElement always inside dialog” fails at BODY for two Tab observations. A separate diagnostic **2/2PASS** verifies the dialog remains native `:modal`, focus never goes to an application background control (inside dialog or BODY only), and Escape closes it. BODY observations are not silently recoded as strict-loop PASS; full browser-chrome focus behavior and WCAG conformance remain unverified.

Integrated journey/recovery additionally checks role-specific actions, native SI/PE fallback, empty master/knowledge/procurement states, foreign customer/tenant denial, suspended ingress and prior-session invalidation. Repair uses visit evidence and restoration measurements; GUI PM checklist and partial-purchase branches are not claimed from these captures. Actual business coverage is [mapped by module](../final-delivery/module-coverage.md).

![Frontend measurements, request latency distributions and raw control outcomes](frontend-and-controls.png)

Figure source files and standalone SVG/PNG live in `analysis/`; raw failures, seven text-oracle corrections and the async recovery follow-up are explained in [browser journey](browser-journey.md). The figure's UI bar deliberately shows original113/121PASS, not rewritten results.
