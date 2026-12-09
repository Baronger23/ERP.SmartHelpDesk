# Smart HelpDesk ERP SaaS

Status: Active | Scope: kiến trúc SaaS và implementation local P0–P2 | Updated: 2026-12-09

Mỗi doanh nghiệp thuê bao có một Frappe Site, một database và một danh tính kết nối DB riêng. Site tiếp tục chạy ERPNext và `smart_helpdesk`. `Customer`, `SHD Site` (địa điểm dịch vụ), Equipment, Agreement, Access Grant và Contact Authority tiếp tục biểu diễn phạm vi nghiệp vụ bên trong site. Một doanh nghiệp có thể quản lý nhiều pháp nhân ERPNext `Company` theo cấu hình hiện hành. Tenant ID dùng ở ranh giới nền tảng.

P2 đã cài `shd_platform` trên Control site riêng, có worker/executor, database allocator giới hạn và React SaaS Console dùng Orbit. Smart HelpDesk cung cấp **một sản phẩm đầy đủ M01–M10**, giữ RBAC, scope, license và giới hạn kỹ thuật. Chưa quyết định giá, tiền tệ thương mại, chu kỳ/trial hoặc hình thức mua; activation P2 do Platform Admin xác nhận có audit, không thanh toán thật. Customer Portal, Operations và Technician React thuộc P3/P4. Desk và các luồng nghiệp vụ hiện hữu tiếp tục phục vụ ERP.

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
| [P0/P1 implementation](p1-multi-tenancy/README.md) | Pool AIS/BMS thực, readiness, acceptance, raw evidence, hướng dẫn chạy và rollback. |
| [P2 Control Plane](p2-control-plane/README.md) | Implementation, operations, acceptance/regression, UI và closeout của Console/provisioning local. |

**Trạng thái**. P0/P1 complete trong profile local synthetic tại [pack P0/P1](p1-multi-tenancy/README.md). **P2_COMPLETE=YES, P3_READY=YES trong local synthetic** tại [pack P2](p2-control-plane/README.md), với307 assertions PASS được map và historical FAIL giữ nguyên. P3–P8 Planned/NOT RUN. Fresh wrapper P1 bổ sung đạt109/109 PASS. Snapshot trước P1 tại current-state không mô tả code P2. Bất biến nghiệp vụ tra [baseline](../product/baseline.md), [hợp đồng](../design/05_domain_workflow_contracts.md), [contract tích hợp](../implementation/contract_tich_hop_nhom_3_nguoi.md) và [delivery tracker](../delivery/README.md).

**Kiểm tài liệu**. `python scripts/docs/check_docs.py` kiểm manifest, local paths và authorities. `python -m unittest discover -s scripts/tests -p test_docs.py` đạt 9/9. Kiểm bổ sung đối chiếu mục lục, fragment local, bảng, toàn bộ 13 phát hiện với roadmap và các trường yêu cầu ở cả chín phase. Sáu sơ đồ Mermaid render thành công bằng Mermaid CLI 11.12.0. Các kiểm tra này áp dụng cho tài liệu của đề xuất.
