# P0/P1 acceptance và finding resolution

Status: Reference | Scope: P0/P1 runtime verification | Updated: 2026-12-09

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

## Ma trận bằng chứng

| Gate | Kết quả hiện có | Evidence |
|---|---|---|
| P0-T1–T3 | PASS cho hai profile, baseline, malformed config, unsupported currency, seed guard và working-tree secret scan theo patterns đã nêu. | [P0 readiness](../../evidence/runs/2026-12-09-p0-readiness-003/result.json) |
| P1-T1 HTTP/TLS/Host/session | PASS cho cookie host-only/Secure/HttpOnly, forged headers, SNI mismatch/unknown host và cross-site session replay. CSRF được kiểm bằng token từ Desk boot. | [Isolation](../../evidence/runs/2026-12-09-p1-isolation-005/result.json), [transport](../../evidence/runs/2026-12-09-p1-transport-004/result.json) |
| P1-T1 direct backend / origin / logout | PASS cho actual server Unix socket và zero TCP listener, valid/foreign Origin, pause/resume HTTP và POST logout ở AIS không đăng xuất BMS. | [Boundary](../../evidence/runs/2026-12-09-p1-boundary-003/result.json) |
| P1-T2 documents/files/native/roles | PASS với nội dung dương tính khác nhau ở hai site, denied guessed foreign ID và guest file, list/detail hooks, native Company/Stock Entry, switched role và persisted run IDs. | [Isolation](../../evidence/runs/2026-12-09-p1-isolation-005/result.json), [transport](../../evidence/runs/2026-12-09-p1-transport-004/result.json) |
| P1-T2 realtime | PASS cho hai Socket.IO clients thật qua TLS, event user cùng email đi đúng namespace và forged namespace bị từ chối. | [Transport](../../evidence/runs/2026-12-09-p1-transport-004/result.json) |
| P1-T3 worker/lock/cache/restart | PASS A→B→A→B cùng PID và actor đúng, raw lock collision tái hiện, corrected RAG builder vào được B khi A giữ cùng generation key. Exception/recovery và job đã queue sống qua restart Redis/worker được kiểm. | [Isolation](../../evidence/runs/2026-12-09-p1-isolation-005/result.json), các ca restart/error PASS trong [operations 003](../../evidence/runs/2026-12-09-p1-operations-003/result.json) |
| P1-T3 worker idle | PASS heartbeat được gia hạn qua một chu kỳ dequeue và cùng PID xử lý AIS/BMS sau 50 giây rảnh. Worker trước sửa đã thoát với Redis connection timeout trong smoke cuối. | [Idle-worker](../../evidence/runs/2026-12-09-p1-worker-idle-001/result.json), [smoke cuối](../../evidence/runs/2026-12-09-p1-closeout-001/final-runtime-smoke.json) |
| P1-T4 pause và scheduler | PASS cho queued job bị từ chối khi pause, site còn lại vẫn chạy. Native scheduler tick tạo zero occurrence ở A pause, đúng một ở B, actor service user. A resume tạo một, lặp cycle tạo zero. | [Isolation](../../evidence/runs/2026-12-09-p1-isolation-005/result.json), [scheduler 002](../../evidence/runs/2026-12-09-p1-scheduler-002/result.json) |
| R-DOM | 23/23 nhóm PASS, gồm native integration/concurrency, commands, Portal permissions, IC-02, kho/mua/finance/approval, native scope, B02–B07 và adapter tests không gọi provider. | [Regression](../../evidence/runs/2026-12-09-p1-regression-003/result.json) |
| R-OPS migrate/upgrade | SHD rows giữ nguyên sau migrate hai lần trên AIS/BMS, native custom fields và unique index hiện diện. Synthetic DB từ code HEAD baseline giữ dữ liệu khi migrate lên source hiện tại. | Các ca migration PASS trong [operations 003](../../evidence/runs/2026-12-09-p1-operations-003/result.json) |
| R-OPS restore | PASS, sửa sentinel sau backup rồi restore DB/public/private files, đối chiếu SHD row hashes và 2 file hashes. Site đích là regression synthetic. | [Restore](../../evidence/runs/2026-12-09-p1-restore-001/result.json) |
| Browser acceptance | PASS cho Desk/native Company hai tenant, Portal intake và từ chối foreign ID, realtime đúng namespace. Nhánh future-event rejection và gửi lại nguyên intent được kiểm thật. | [Browser tổng hợp017](../../evidence/runs/2026-12-09-p1-browser-017/result.json) |

Operations 001/002 có hai ca scheduler FAIL được giữ nguyên. Harness ban đầu dùng job vừa tạo chưa đến kỳ Daily, rồi được sửa fixture last_execution thành quá khứ. Operations 003 đạt toàn bộ 13 mục, gồm scheduler resume và queued recovery. Transport 001 FAIL vì stale Unix socket sau restart Node, pool startup đã thêm kiểm listener/owner trước bỏ stale socket. Boundary 001 FAIL cho pause do site-config cache và logout harness gửi GET. Bản sửa đọc policy uncached và test POST logout được kiểm ở Boundary 003.

Regression 002 đã dùng keep-site cho bộ suite yêu cầu dataset trắng. Sáu nhóm FAIL ghi nhận các lỗi Agreement không bao phủ request, linked scope khác nhau và vật tư chưa được reserve. Lượt Regression 003 dựng site trắng riêng và đạt23/23. Chưa phân tích riêng toàn bộ trạng thái làm phát sinh từng lỗi ở lượt002. Runner tổng hợp sinh tên regression site mới khi tên trước đã tồn tại. Các lượt browser lỗi ban đầu giữ steps/ảnh và result FAIL. Nguyên nhân đã kiểm gồm setup chưa hoàn tất, navigation wait và lấy ảnh tab nền trong harness, stale realtime client và Nginx origin map chưa reload do bucket size. Cấu hình mới có map_hash_bucket_size256 và nginx -t trước khởi động.

## Finding resolution

| Finding | Xử lý trong phase | Tình trạng |
|---|---|---|
| F02 Company/profile | Hai Company riêng, Company native và scope DTO được kiểm; profile EUR bị từ chối, VND synthetic giữ nguyên. | Verified local trong profile P0. |
| F03 routing/domain | Static registry, TLS allowlist, SNI/Host, rewritten routing/forwarded headers, UDS backend. | Verified HTTP/network. |
| F04 session/CSRF | Cookies, cross-site sid replay, CSRF invalid/valid, POST logout và browser flow. | Verified HTTP/browser trong profile synthetic. |
| F05 Redis/raw lock | make_key cho actual RAG lock, tái hiện va chạm của raw key và kiểm path đã sửa. | Verified real Redis. |
| F06 workers/scheduler/notification | Named service users, same worker PID, native job/site namespace, realtime event routing, pause/restart/recovery. | Verified native/queue/realtime. |
| F07 files/storage | Namespace site/files và hashes khác nhau, private download positive/negative qua ingress. | Verified HTTP/native. |
| F10 bootstrap/migration | Fresh install, migrate/rerun và baseline synthetic upgrade; owned resource checks. | Verified local, provisioning transaction redesign ở P2. |
| F11 CI/deployment gaps | Automated local runner + raw evidence, isolated pool và pinned source manifest. | Local foundation implemented. Immutable images/CI promotion production theo P7. |

P0/P1 verification chỉ gắn với cấu hình và source fingerprint được ghi trong từng run. Tình trạng các phase khác tiếp tục theo [roadmap](../implementation-roadmap.md).
