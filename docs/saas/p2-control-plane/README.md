# P2 — SaaS Control Plane

Status: Reference | Scope: P2 implementation | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

**P2_COMPLETE=YES, P3_READY=YES trong local synthetic runtime.** Baseline nghiệm thu `e2379c1` cùng working tree P2 trước commit. Người dùng yêu cầu gom toàn bộ thay đổi hiện tại vào commit `implement p2` trên nhánh `saas` ngày2026-12-10; chưa push/merge. User work và evidence develop được giữ. Fingerprint 334 file closeout P1 khớp khi bắt đầu. P2 dùng site/DB riêng, giữ demo AIS/BMS. P3_READY là điều kiện bắt đầu phase Customer Portal; P3–P8 chưa hoàn thành.

[Bàn giao](closeout.md) · [Implementation](implementation.md) · [Operations](operations.md) · [Acceptance](acceptance.md) · [UI có ảnh](ui-integration.md). Architecture/model/API/lifecycle/security dùng nguồn chuẩn ở [Control Plane](../control-plane.md), [target architecture](../target-architecture.md), [security](../security.md), [monorepo](../monorepo-structure.md) và [frontend](../frontend-integration.md).

## Quyết định bắt buộc

- Một sản phẩm Smart HelpDesk đầy đủ M01–M10. Quyền RBAC/scope, thời hạn license và giới hạn vận hành vẫn có hiệu lực. P2 không chọn giá, tiền tệ thương mại, chu kỳ, trial hoặc hình thức mua.
- Platform Admin xác nhận onboarding và kích hoạt thủ công, có audit. Tài chính M07 của tenant tách khỏi quyền sử dụng SaaS. Không mở payment gateway/live AI.
- Console React dùng Orbit v1.0.0 do người dùng cung cấp; giữ nguyên thư mục tham khảo. Package/Readme ghi MIT, tác giả Benjamin Njami, phân phối ThemeWagon. Giữ copyright/attribution trong phần trích xuất; auth mẫu và mock data không được đưa vào runtime.

## Tiến độ và điều kiện bàn giao

Fresh wrapper P1 hoàn tất trên pool `p2-ready-final` (TLS8493, Redis11461/11462): **109/109 PASS** trong sáu report `2026-12-09-p1-131714-459611-*`, gồm 23 native ERP regressions. Không thay raw evidence lịch sử P1.

| Lớp đã chạy | Run | Kết quả |
|---|---|---|
| HTTP/CSRF/native permissions/concurrency/cursor/rate | [p2-http-004](../../evidence/runs/2026-12-09-p2-http-004/result.json) | 37 PASS |
| UID/DB/execute-only allocator/AIS-BMS continuity | [p2-privileges-006](../../evidence/runs/2026-12-09-p2-privileges-006/result.json) | 106 PASS, năm DB Data riêng; deny CP/AIS/BMS, P1 Company khớp baseline; không implicit ERP admin. |
| Crash trước receipt | [p2-crashes-002](../../evidence/runs/2026-12-09-p2-crashes-002/result.json) | 18 PASS: allocate/install/bootstrap/verify/publish/enable/disable và retry resume. |
| Existing-data adoption | [p2-adoption-001](../../evidence/runs/2026-12-09-p2-adoption-001/result.json) | 19 PASS: quarantine, inspect, hash mismatch/change, adopt rồi manual activation. |
| Native Desk login | [p2-recovery-007](../../evidence/runs/2026-12-09-p2-recovery-007/result.json) | Cài/migrate, Ready/Pending, activate và Tenant Admin mở Desk qua HTTPS thật. |
| Native RR fencing/executor protocol | [p2-fencing-001](../../evidence/runs/2026-12-09-p2-fencing-001/result.json) | 13 PASS |
| Registry rollback/stale/forged | [operations002](../../evidence/runs/2026-12-09-p2-operations-002/result.json), [review003](../../evidence/runs/2026-12-09-p2-operations-003/result.json) | 8 mapped PASS từ run002 có runner FAIL, 4 PASS follow-up xác minh ManualReview không blind retry. |
| CP/Redis outage, jobs, expiry/files, retirement | [operations005](../../evidence/runs/2026-12-09-p2-operations-005/result.json) | 18 PASS |
| Native scheduler/per-site admission | [scheduler002](../../evidence/runs/2026-12-09-p2-scheduler-002/result.json) | 5 PASS |
| Fresh bootstrap sau sửa setup default | [bootstrap001](../../evidence/runs/2026-12-09-p2-bootstrap-001/result.json) | 6 PASS, Ready/Pending chưa publish |
| Native File/ingress/cross-session | [boundary001](../../evidence/runs/2026-12-09-p2-boundary-001/result.json) | 11 PASS |
| Console browser | [browser001](../../evidence/runs/2026-12-09-p2-browser-001/result.json), [browser002](../../evidence/runs/2026-12-09-p2-browser-002/result.json) | 46 PASS/5 FAIL lịch sử; 6 PASS follow-up trên bundle cuối (390px, aria/inert/focus/wrap, light/dark). |

**307 assertion PASS được map vào gate hiện hành; 0 unresolved mandatory FAIL, 0 required P2 NOT RUN.** Đây là mapping có disposition, không phải một lượt test duy nhất. [Aggregate](../../evidence/runs/2026-12-09-p2-closeout-001/result.json) giữ từng test ID; gồm thêm hai check credential rotation. Raw p2-prefix trước aggregate có **812 PASS/36 FAIL**, gồm runner/preflight/lượt lặp; không xóa/đổi FAIL. Bảy gate phase/external ngoài P2 giữ NOT RUN. Dialog regression14 PASS, docs unit9 PASS. Không dùng tổng assertion làm performance benchmark.

Source/bundle fingerprints, known credential scan, Orbit48 và user-work preservation đạt trong [closeout](closeout.md). Local shared-source pool chưa có immutable runtime release pin/RCE containment/HA/DR. Windows đi trước WSL khoảng81,27ms trong đo cuối chỉ đọc; P3 phải preflight clock trước business browser tests. Không chỉnh clock P2. Giá/tiền tệ thương mại/chu kỳ/trial/hình thức mua, provider và production policies còn chờ quyết định phase sau.

Các gate cần chứng minh gồm quyền Control Plane/native REST; idempotency/concurrent signup/slug; provisioning thực với Company/User/service identities và không có dữ liệu demo; fencing/retry/recovery; registry atomic publication/rollback; activate/suspend/resume/session; Console session/CSRF, refresh/mobile/theme/keyboard; P1 isolation và native ERP regression. Kết quả chưa chạy phải giữ NOT RUN.

Nguồn quy tắc: [roadmap](../implementation-roadmap.md), [Control Plane](../control-plane.md), [P1](../p1-multi-tenancy/README.md), [testing](../../governance/testing.md).

Nguồn license được kiểm ngày 2026-12-09: [Orbit v1.0.0](https://themewagon.com/themes/orbit/), [điều khoản ThemeWagon](https://themewagon.com/license/). GitHub được ghi trong Readme; endpoint GitHub/raw không truy cập được qua web tool trong lần kiểm đầu, chưa khẳng định SHA upstream.
