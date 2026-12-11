# Frontend performance observations

Status: Reference | Scope: measured local descriptive observations | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

[Final-bundle measurements](../../evidence/runs/2026-12-10-p3-performance-002/observations.json) use the existing Edge, Alpha/ApproverA,1440×1000, normal network,20 rows/page, three sequential navigations per surface, without forced cache eviction. These are warm/local observations, not a capacity/SLO benchmark or a claim that React is faster. Legacy also renders intake/catalog; React list is a different surface. Performance001 observations remain historical before the recovery fix.

| Surface | DCL ms, three samples | fetch/XHR count, three samples | Median last API responseEnd ms from navigation | Median automation-ready ms |
|---|---|---|---|---|
| react list | 315.1 / 295.5 / 321.9 | 2 / 2 / 2 | 746.7 | 908.2 |
| legacy list | 456.4 / 336.5 / 385.9 | 2 / 2 / 2 | 498 | 802.5 |

Legacy uses two Frappe POST XHRs to `/`; equal URLs do not prove duplicate methods. React list makes bootstrap + one paginated request, with no duplicate list read in these samples. Detail client navigation loads its lazy detail/command chunks and three projections: request_detail, timeline and files; no per-visible-row frontend request was observed. Actual paths/durations/sizes are in the raw observations, with query strings/headers/cookies/bodies excluded. `automation_ready_ms` and detail `automation_task_ms` include Python/MCP waits and cannot be treated as end-user latency. Detail's measured automation task was 682.2ms.

Build sizes below are bytes and offline gzip estimates, not measured wire compression. This local Nginx profile does not promise production gzip/Brotli/CDN behavior.

| Generated asset | Bytes | Offline gzip bytes |
|---|---|---|
| `CreateRequest-jAlUvyLQ.js` | 3869 | 1773 |
| `Equipment-k02f6VZ0.js` | 2194 | 978 |
| `index-BCGphDTJ.css` | 41723 | 6810 |
| `index-CumMwgbq.js` | 298415 | 95567 |
| `RequestDetail-XK7Bon6K.js` | 11992 | 4020 |
| `Requests-DW-93bkM.js` | 1352 | 851 |
| `useCommand-CL3hnRxr.js` | 905 | 537 |

List bounds20 default/50 max, selectors50, timeline/files20 default/50 max. Details authorize at most100 linked parents per category and200 current quote lines, refusing oversize rather than truncating a financial approval. Backend ORM permission checks/projection can issue bounded reads per linked parent; SQL query counts were not profiled, so backend N+1 elimination is not claimed.

No persistent business-data cache or per-row polling. Mutation/reload invalidates detail/timeline/files. Bootstrap is deduplicated on entry/focus/visibility/session recheck plus60s; auth epoch/abort and same-origin identity broadcast drop previous-principal data. Browser005 verifies real Slow3G loading, offline/error/online retry, pagination and history. BrowserRecovery001 separately covers unresolved opaque key retention through logout/account switches, real receipt resolution and refresh. Fleet load, noisy-neighbor, cold-cache browser distribution, mobile device CPU and production performance budgets remain P7/P8 work.
