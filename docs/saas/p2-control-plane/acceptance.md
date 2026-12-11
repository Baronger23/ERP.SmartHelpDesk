# Acceptance và regression P2

Status: Reference | Scope: gate local synthetic theo roadmap P2 | Updated: 2026-12-09

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Authority tiêu chí là [roadmap P2](../implementation-roadmap.md); bảng này ánh xạ tiêu chí sang source và run thật. Raw evidence có FAIL lịch sử được giữ nguyên. Một run có runner FAIL không được đổi thành PASS; chỉ các test ID có kết quả rõ và follow-up đã sửa được dùng cho gate tương ứng. Không có human payment approval, production sign-off hoặc GitHub CI run trong bằng chứng local.

## Ma trận gate

| Gate | Source/behavior | Bằng chứng hiện có | Trạng thái |
|---|---|---|---|
| P2-T1 registration/idempotency/concurrency/slug | `service.atomic_intent`, receipt/current membership reads, pool capacity lock | [HTTP004](../../evidence/runs/2026-12-09-p2-http-004/result.json): 37 PASS gồm auth, role, CSRF, native CRUD, duplicate HTTP threads, collision, cursor, rate. | PASS |
| P2-T2 site/DB/principal/install/migrate/no seed | Native installer + `platform_bridge.bootstrap`, initial clean verify, license Pending | UI06→14 đăng ký thật; recovery007/crashes002. [bootstrap001](../../evidence/runs/2026-12-09-p2-bootstrap-001/result.json) **6 PASS** trên site mới sau sửa native setup; Ready/Pending, Company/Admin, không demo seed. | PASS |
| P2-T2 crash/retry/lease recovery | Durable jobs/receipts, worker thật exit97 sau effect | [crashes002](../../evidence/runs/2026-12-09-p2-crashes-002/result.json): 18 PASS, allocate/install/bootstrap/verify/publish/enable/disable và transient resume retry. | PASS |
| P2-T2 CP Redis/services outage | Durable operation còn MariaDB khi mất cache/queue, Data vẫn phục vụ | [operations005](../../evidence/runs/2026-12-09-p2-operations-005/result.json): stop worker/executor/web/Redis, CP FLUSHDB thật, restart nhận lại đúng operation. | PASS |
| P2-T3 fencing/ownership/audience | Current-row lock sau stale RR view; signed Unix protocol | [fencing001](../../evidence/runs/2026-12-09-p2-fencing-001/result.json): 13 PASS với hai kết nối MariaDB thật. | PASS |
| P2-T3 privilege/DB boundaries | UID/config/keys/process, execute-only allocator, separate principals | [privileges006](../../evidence/runs/2026-12-09-p2-privileges-006/result.json): **106 PASS**, năm Data sites deny cross-DB/CP/AIS/BMS; Company P1 khớp baseline và hai ingress P1 online; không implicit ERP Platform Admin. | PASS |
| P2-T3 registry validation/rollback/stale/tamper | Pool lock/monotonic signed pointer, nginx validation/health/rollback | [operations002](../../evidence/runs/2026-12-09-p2-operations-002/result.json) các ID validation/health/stale/forged PASS; runner FAIL do kỳ vọng auto-retry ManualReview sai. [operations003](../../evidence/runs/2026-12-09-p2-operations-003/result.json): 4 PASS, giữ quarantine và retry409. | PASS |
| P2-T3 unsafe existing data | Owned inspection/hash, no auto seed/delete/adopt | [adoption001](../../evidence/runs/2026-12-09-p2-adoption-001/result.json): 19 PASS, stale hash bị chặn, inspect lại rồi explicit adopt/activate. | PASS |
| P2-T4 trusted ingress/session/files | Canonical host/SNI; cross-CP/tenant SID; native private File + parent Company | [boundary001](../../evidence/runs/2026-12-09-p2-boundary-001/result.json): 11 PASS, direct backend/unknown/forged/header/cookie/private/protected checks. | PASS |
| P2-T4 suspend/jobs/scheduler/expiry | Fresh local policy, sessions cleared, scheduler projection, running vs queued | [operations005](../../evidence/runs/2026-12-09-p2-operations-005/result.json) **18 PASS**; UI26–33 session revoked. [scheduler002](../../evidence/runs/2026-12-09-p2-scheduler-002/result.json) **5 PASS**: native lock/fresh heartbeat, suspended site deny, site khác tiếp tục, resume/pending admission. | PASS |
| P2-T4 retirement | Freeze/unpublish, no destructive deletion | operations005 Archived, route421, DB còn và Customer count=2. | PASS |
| P2-UI real end-to-end/roles | Orbit Console, Frappe session/CSRF, authoritative operation/URL | [browser001](../../evidence/runs/2026-12-09-p2-browser-001/result.json): UI03–19, UI22/23 Desk/Company, UI26–33 suspend/resume. Raw FAIL UI02/13/21/36/38 giữ nguyên. | PASS cho gate đã map, không đổi overall run FAIL |
| P2-UI responsive/theme/keyboard/loading/errors/empty/logout | Real MCP/Edge; 390px viewport; no auth storage | UI39 loading, UI41 offline, UI45 empty, UI46 scoped404, UI48 capability denial; browser002 **6 PASS**, data-ready390, aria/inert/focus/wrap, light/dark và desktop sau sửa UI36. | PASS |
| R-SEC/R-OPS/R-DOM P1 relevant | Fresh wrapper pool riêng, không recreate site demo | Sáu run `2026-12-09-p1-131714-459611-*`: **109/109 PASS**, gồm 23 native ERP regressions, 48 verify, 11 boundary, 14 operations, 5 readiness, 8 transport. | PASS |
| R-DOC/build/source/credential consistency | Docs checker, npm typecheck/build/audit, source/bundle/ref manifests, protected diff scan | [Closeout](closeout.md): source387/bundle5, Orbit48 khớp; credential scan không match; eight user files/prefix preserved; typecheck/build/audit/compile/docs checks đạt. | PASS |

## Historical failures và disposition

- P1 preflight worker transport/name failure được giữ; runner mới dùng descriptor/unique worker name, fresh wrapper109 PASS. Clock Windows/WSL không được chỉnh trong P2; chưa chứng minh hết drift tương lai.
- HTTP001 concurrent replay dưới MariaDB RR và HTTP003 missing encryption key là lỗi thực; current locked reads và bootstrap key sửa, HTTP004 PASS. Các run recovery001–006/install partial failure được giữ, recovery007/crash/adoption có native success tiếp theo.
- operations001 tạo forged file bằng root khiến executor không đọc được; sửa ownership trong harness, operations002 đã nhận đúng MANIFEST_MISMATCH. Runner002 tiếp tục nhầm ManualReview thành auto retry; operations003 xác minh đúng reject409/quarantine. Không nới security để biến test xanh.
- operations004 dùng dotted test function không thuộc installed app nên native Frappe từ chối. Harness dùng callable allowlisted, vẫn đi qua native `execute_job`/before_job; operations005 đạt running/queued/cross-site gates.
- Browser UI02 chụp trước login response, UI13 kỳ vọng Provisioning ngay ack trong khi vẫn Verified, UI21 chụp trước native navigation và phát hiện Desk reload loop. UI03/14 và native setup correction/UI22–23 là follow-up. UI36 là bug aria-expanded/focus sau Escape, đã sửa callback ổn định và focus sau commit; UI38 capture390 còn loading. Browser002 xác minh lại sáu ca bị ảnh hưởng, tất cả PASS; không xóa hay đổi raw FAIL.
- Scheduler001 dùng `runuser` ngoài sanitized PATH của harness nên chưa chạy native probe; đổi thành absolute `/usr/sbin/runuser`, scheduler002 PASS. Coordinator chỉ cấp quyền ghi cho một scheduler lock file, không mở config directory; native health và custom scheduler giữ cùng lock.
- Privileges005 áp sai kỳ vọng P1 chỉ có một Company; baseline P1-isolation005 từ trước P2 đã có `SHD Integration` cùng AIS/BMS Synthetic. Privileges006 kiểm **đúng tập Company lịch sử**, 106 PASS; không xóa/sửa dữ liệu để ép count=1.

## Giới hạn phạm vi kiểm

Synthetic local đơn máy, một supported profile Vietnam/VND; không production HA/DR, public invitation, custom domain, live payment/AI, fleet cutover, malicious-code sandbox hoặc SLO benchmark. Các gate P3–P8 giữ NOT RUN. Runbook recovery không có force bypass ManualReview. Native RQ admission test dùng probe không viết ERP transactions; native ledger/workflow regressions dùng suite P1 riêng. [Closeout](closeout.md) ghi số lượng cuối và trạng thái P2_COMPLETE/P3_READY.
