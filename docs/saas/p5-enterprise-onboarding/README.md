# P5 — Enterprise Onboarding & Access Approval

Status: Reference | Scope: verified local synthetic | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

P5 verified local synthetic: đăng ký → Admin approval → automatic provisioning/health → open-ended activation. Một sản phẩm M01–M10, M07 giữ nguyên; không commercial billing hoặc triển khai P6/P7.

[D18](../decisions.md) giữ quyết định; [roadmap](../implementation-roadmap.md) giữ phạm vi, [acceptance](acceptance.md) map evidence, [closeout](closeout.md) giữ verdict và giới hạn. Raw artifacts tra theo [quy ước lưu](../../evidence/README.md#giữ-repo-gọn).

| Tài liệu | Nội dung |
|---|---|
| [Gap analysis](gap-analysis.md) | P2 đã đáp ứng gì và phần thiếu trước code |
| [Implementation changes](implementation-changes.md) | File/model/contract thực thay đổi, migration và compatibility |
| [Onboarding workflow](onboarding-workflow.md) | Registration/review/job/tenant/admission riêng trục, recovery |
| [Authorization model](authorization-model.md) | CP/DP roles, worker/executor và tenant boundaries |
| [UI screenshots](ui-screenshots.md) | Real Edge workflow từng bước, raw failures và giới hạn capture |
| [Acceptance](acceptance.md) | Ma trận gate và năm verdict |
| [Regression](regression.md) | Actual runs, historical failures, source/version limits |
| [Operations/rollback](operations-rollback.md) | URLs/private account setup, drain/recovery, giữ DB/files/history |
| [Closeout](closeout.md) | Kết quả, blockers public rollout và handoff P6 |
