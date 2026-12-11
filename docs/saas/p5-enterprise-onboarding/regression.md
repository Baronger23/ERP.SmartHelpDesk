# Regression và xử lý thất bại

Status: Reference | Scope: actual P5/P1–P4 local runs | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

| Run | Actual | Điều được chứng minh |
|---|---|---|
| [build004](../../evidence/runs/2026-12-10-p5-build-004/result.json) |5PASS, gồm29 Node tests | TypeScript, existing client/intent/format tests, production build, npm audit high, Python compile. Không native/browser acceptance. |
| [HTTP003](../../evidence/runs/2026-12-10-p5-http-003/result.json) |34PASS | Platform contracts/authorization/rejection/search/history thật. |
| [recovery001](../../evidence/runs/2026-12-10-p5-recovery-001/result.json) |8PASS | Actual MariaDB concurrency, transient retry, actual worker crash/restart, idempotent invitation/resource. |
| [admission002](../../evidence/runs/2026-12-10-p5-admission-002/result.json) |29PASS | Real RQ/scheduler + session/file/HTTP isolation and suspend/resume. |
| [P4 continuity002](../../evidence/runs/2026-12-10-p5-p4-continuity-002/result.json) |31PASS | P4 role catalog9/site, deep shells, Desk/legacy, old asset hashes retained; P3 A/B projections/shell và Console. |
| [P1 native regression](../../evidence/runs/2026-12-10-p1-083253-450861-regression/result.json) |23PASS | Fresh owned pool p5-regression-dec10, native business groups, không reset live/shared site. |
| [P1 verify](../../evidence/runs/2026-12-10-p5-p1-verify-001/result.json), [operations](../../evidence/runs/2026-12-10-p5-p1-operations-001/result.json), [transport](../../evidence/runs/2026-12-10-p5-p1-transport-001/result.json), [boundary](../../evidence/runs/2026-12-10-p5-p1-boundary-checks-001/result.json), [readiness](../../evidence/runs/2026-12-10-p5-p1-readiness-001/result.json) |48+14+8+11+5PASS | Cùng owned pool sau hostname prerequisite; native/transport/UID/ingress/license/job/scheduler/admission theo từng runner. Tổng parts109, không gọi là một wrapper green. |

P1 wrapper đầu tiên đã chạy xong23 groups nhưng bước DNS verify lỗi vì thiếu canonical hostnames prerequisite. Dùng existing hostnames.py chỉ thêm hai tên localhost thuộc pool test, rồi chạy năm components còn lại; không replay23 groups để lấy một wrapper đẹp hơn. Hai lỗi environment trước native run (WSL native user timeout, login PATH không có nginx) được sửa bằng root runuser + process-only explicit PATH, không thay security contract.

HTTP001 login500 do root migration tạo database.log sai UID/mode; operator finally phục hồi đúng CP working folders, không mở quyền site config/credentials. HTTP002 collision harness vô tình dùng admin_email người khác nên backend đúng khi trả400 INVALID_ADMIN_EMAIL; sửa test input chứ không nới validation. Giữ [HTTP001](../../evidence/runs/2026-12-10-p5-http-001/result.json), [HTTP002](../../evidence/runs/2026-12-10-p5-http-002/result.json).

[Admission001](../../evidence/runs/2026-12-10-p5-admission-001/result.json) fail vì hold12 ngoài native probe0..8; dùng hold8 ở002, không tăng cap hoặc thay boundary. [P4 continuity001](../../evidence/runs/2026-12-10-p5-p4-continuity-001/result.json) deep route404 là lỗi thật, sửa cache publication với counts giữ nguyên, rồi002 kiểm lại. Không biết writer/thời điểm gây cache stale; không đưa giả thuyết thành RCA chắc chắn.

[Browser dispositions](ui-screenshots.md) giữ5 rawFAIL và capture interruption; current MCP connection timeout được ghi riêng, không thêm screenshots giả. Full P4 single-source business/ledger journey đã nghiệm thu ở [P4 closeout](../p4-operations-technician/closeout.md), protected source/ZIP/evidence sẽ được so digest khi bàn giao P5; không nhận việc không rerun thành PASS mới.

Final bổ sung [fresh failure/retry/archive001](../../evidence/runs/2026-12-10-p5-final-001/result.json)15PASS, [native oracles001](../../evidence/runs/2026-12-10-p5-native-oracles-001/result.json)26PASS, [legacy contract001](../../evidence/runs/2026-12-10-p5-legacy-contract-001/result.json)4PASS và [reject/confirm race001](../../evidence/runs/2026-12-10-p5-review-race-001/result.json)2PASS. [Audit001](../../evidence/runs/2026-12-10-p5-audit-001/result.json)14PASS chứng minh declared deltas/history/domain/upstream/known-secret preservation, frozen final/oracle source/bundles và build product vẫn current. Test drivers mới được compile ở docs/static closeout checks. Không chạy paid services/liveAI/cloud/production migration hoặc remote CI.

[Docs001](../../evidence/runs/2026-12-10-p5-docs-001/result.json) có5 command PASS nhưng semantic phrase checker FAIL vì bắt nhầm câu phủ định D05 “không payment sandbox” thành active dependency. Điều chỉnh checker nhận đúng phủ định explicit này, không xóa quyết định hoặc sửa sản phẩm để đạt test; run001 giữ nguyên. [Docs002](../../evidence/runs/2026-12-10-p5-docs-002/result.json)9PASS gồm74 managed docs/9unit, compile/diff/skill, semantic consistency và verdict evidence map.
