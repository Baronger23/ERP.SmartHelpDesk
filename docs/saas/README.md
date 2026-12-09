# Smart HelpDesk ERP SaaS

Status: Active | Scope: đề xuất kiến trúc SaaS | Updated: 2026-12-09

Mỗi doanh nghiệp thuê bao có một Frappe Site, một database và một danh tính kết nối DB riêng. Site tiếp tục chạy ERPNext và `smart_helpdesk`. `Customer`, `SHD Site` (địa điểm dịch vụ), Equipment, Agreement, Access Grant và Contact Authority tiếp tục biểu diễn phạm vi nghiệp vụ bên trong site. Một doanh nghiệp có thể quản lý nhiều pháp nhân ERPNext `Company` theo cấu hình hiện hành. Tenant ID dùng ở ranh giới nền tảng.

Đề xuất cài `shd_platform` trên site Control Plane riêng. Provisioning chạy qua worker và executor giới hạn quyền. React phục vụ bốn bề mặt theo vai trò, gọi API hiện tại trên đúng origin. Desk tiếp tục phục vụ chứng từ và cấu hình ERP native. Khởi đầu với pool tenant theo cụm, staging hai site có dữ liệu trùng định danh và pilot có thể thu hồi routing.

| Tài liệu | Nội dung được duy trì |
|---|---|
| [Hiện trạng](current-state.md) | Phạm vi khảo sát, bằng chứng repo/runtime, M01–M10, điểm tái sử dụng và danh mục phát hiện F01–F13. |
| [Kiến trúc mục tiêu](target-architecture.md) | Sơ đồ, ownership, API nghiệp vụ hiện hữu, ranh giới và phương án nhập tenant đầu tiên. |
| [Control Plane](control-plane.md) | Mô hình dữ liệu, lifecycle, API mới, worker, subscription, entitlement, usage và billing. |
| [Bảo mật](security.md) | Luồng xác thực, ranh giới truy cập, jobs/cache/files/AI và các oracle cách ly. |
| [Frontend](frontend-integration.md) | Bốn bề mặt React, ánh xạ API, session/CSRF và rollout cùng Desk. |
| [Monorepo](monorepo-structure.md) | Layout, dependency, build ownership và release compatibility. |
| [Triển khai và khôi phục](deployment-and-recovery.md) | Topology, CI/CD, migration, backup, disaster recovery và SLO mục tiêu. |
| [Lộ trình](implementation-roadmap.md) | Chín phase, dependency, công việc, file, acceptance, tests, rollback và thiết kế thực nghiệm. |
| [Sổ quyết định SaaS](decisions.md) | Các lựa chọn đề xuất, phương án thay thế, đánh đổi và điều kiện mở lại. |

**Trạng thái**. Commit P0 giữ phân tích kiến trúc, [readiness/profile matrix](p1-multi-tenancy/readiness.md), baseline measurement, config classification và secret/seed guards. Kết quả runtime và triển khai Multi-tenancy Foundation được bổ sung cùng commit P1. P2–P8 tiếp tục theo kế hoạch trong roadmap. Phạm vi nghiệp vụ tiếp tục theo [baseline sản phẩm](../product/baseline.md) và [delivery tracker](../delivery/README.md).

**Kiểm tài liệu**. `python scripts/docs/check_docs.py` kiểm manifest, local paths và authorities. `python -m unittest discover -s scripts/tests -p test_docs.py` đạt 9/9. Kiểm bổ sung đối chiếu mục lục, fragment local, bảng, toàn bộ 13 phát hiện với roadmap và các trường yêu cầu ở cả chín phase. Năm sơ đồ Mermaid render thành công bằng Mermaid CLI 11.12.0. Các kiểm tra này áp dụng cho tài liệu của đề xuất.
