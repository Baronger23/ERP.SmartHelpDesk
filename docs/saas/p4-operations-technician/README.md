# P4 — Operations và Technician

Status: Reference | Scope: local synthetic implementation | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

P4 đã được kiểm chứng trong **local synthetic profile** trên nhánh người dùng đặt tên `saas`, base `ba8bc7c`. P0–P3 và thay đổi chưa commit được giữ lại. **P4_COMPLETE=YES, P5_READY=YES** trong scope của [acceptance](acceptance.md). Không commit/push/merge, gateway, provider AI hoặc cloud deployment.

| Nguồn chuẩn | Nội dung |
|---|---|
| [Role và feature](role-feature-matrix.md) | M01–M10, roles, screens, commands, native fallback |
| [Architecture](architecture.md) | Entries, shared workspace, read/write boundaries |
| [API](api-integration.md) | Contract, permissions, versions, intent và receipt |
| [UI và ảnh](ui-screenshots.md) | Browser runs, business steps và ảnh thật |
| [Security](security-isolation.md) | Scope, assignment, realm, files và oracle |
| [Performance](performance.md) | Build/lazy chunks và giới hạn quan sát |
| [Acceptance](acceptance.md) | Gates, actual results, phần chưa chạy |
| [Regression](regression.md) | Historical FAIL và follow-up |
| [Operations](operations.md) | Runtime, URL, private accounts, checks |
| [Rollback](rollback.md) | Independent flags, receipt và fallback |
| [Closeout](closeout.md) | Kết luận bàn giao và giới hạn |

Authority: [roadmap](../implementation-roadmap.md), [baseline](../../product/baseline.md). Mỗi doanh nghiệp vẫn một Frappe Site/database riêng; Customer/Site/Warehouse bên trong site dùng quyền hiện hành.


Final003 hoàn thành toàn bộ chuỗi trên483 source files và114 files của bốn bundle sets, start=end. Raw115PASS/1FAIL là oracle so `3` với `3.0`; [review cùng snapshot](../../evidence/runs/2026-12-10-p4-final-003/oracle-review.json) xác minh bằng Decimal, giữ rawFAIL. Native ledger10 + final state7 checks PASS, nguồn/quantity/cost/GL/payment được đối chiếu độc lập. Không ghép source versions để tạo PASS.

Final [verification](../../evidence/runs/2026-12-10-p4-final-003/verification.json) và [documentation/static checks](../../evidence/runs/2026-12-10-p4-docs-001/result.json) giữ verdict và lớp bằng chứng, không đổi raw browserFAIL.

Phạm vi bàn giao hiện tại chỉ là P4; các prompt P5–P7 được bỏ qua theo chỉ đạo mới nhất. [Handoff check](../../evidence/runs/2026-12-10-p4-handoff-001/result.json) đối chiếu source/bundle với final003, kiểm URL HTTPS và tính nhất quán tài liệu sau khi chốt phạm vi; không thay thế hoặc chạy lại giao dịch của hành trình đã hoàn tất.
