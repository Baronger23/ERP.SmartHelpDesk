# Smart HelpDesk ERP SaaS

Status: Active | Scope: eight-phase P0–P7 local SaaS MVP | Updated: 2026-12-10

Mỗi doanh nghiệp được cấp quyền có một Frappe Site, một database và một danh tính kết nối DB riêng. Site tiếp tục chạy ERPNext và `smart_helpdesk`. `Customer`, `SHD Site` (địa điểm dịch vụ), Equipment, Agreement, Access Grant và Contact Authority tiếp tục biểu diễn phạm vi nghiệp vụ bên trong site. Một doanh nghiệp có thể quản lý nhiều pháp nhân ERPNext `Company` theo cấu hình hiện hành. Tenant ID dùng ở ranh giới nền tảng.

P2 đã cài `shd_platform` trên Control site riêng, có worker/executor, database allocator giới hạn và React SaaS Console dùng Orbit. Smart HelpDesk cung cấp **một sản phẩm đầy đủ M01–M10**, giữ RBAC, scope, license và giới hạn kỹ thuật. D18 supersedes commercial billing/licensing: không SaaS payment/subscription/pricing/renewal. Manual activation/history P2 giữ tương thích; P5 Approval tự activate open-ended sau Admin review và provisioning/health. P3 đã bổ sung React Customer Portal; Operations/Technician React P4 đã được kiểm chứng local theo acceptance bên dưới. Desk và các luồng nghiệp vụ hiện hữu tiếp tục phục vụ ERP.

| Tài liệu | Nội dung được duy trì |
|---|---|
| [Hiện trạng](current-state.md) | Phạm vi khảo sát, bằng chứng repo/runtime, M01–M10, điểm tái sử dụng và danh mục phát hiện F01–F13. |
| [Kiến trúc mục tiêu](target-architecture.md) | Sơ đồ, ownership, API nghiệp vụ hiện hữu, ranh giới và phương án nhập tenant đầu tiên. |
| [Control Plane](control-plane.md) | Mô hình dữ liệu, review/lifecycle, API, durable worker, technical admission và operational usage. |
| [Bảo mật](security.md) | Luồng xác thực, ranh giới truy cập, jobs/cache/files/AI và các oracle cách ly. |
| [Frontend](frontend-integration.md) | Bốn bề mặt React, ánh xạ API, session/CSRF và rollout cùng Desk. |
| [Monorepo](monorepo-structure.md) | Layout, dependency, build ownership và release compatibility. |
| [Triển khai và khôi phục](deployment-and-recovery.md) | Vận hành local/migration/backup hiện có; production/cloud/HA/advanced DR deferred, không acceptance gate. |
| [Lộ trình](implementation-roadmap.md) | Tám phase P0–P7, dependency, công việc, file, acceptance, tests, rollback và thiết kế thực nghiệm. |
| [P7 final evaluation](p7-experimental-evaluation/README.md) | Preregistered protocol, current native/HTTP/browser evidence, descriptive measurements và limits. |
| [Final delivery](final-delivery/README.md) | Actual architecture, M01–M10 coverage, setup/demo và independent-review package. |
| [Sổ quyết định SaaS](decisions.md) | D18/D19/D20 và lịch sử lựa chọn; D20 quy định scope P0–P7 hiện hành. |
| [P0/P1 implementation](p1-multi-tenancy/README.md) | Pool AIS/BMS thực, readiness, acceptance, raw evidence, hướng dẫn chạy và rollback. |
| [P2 Control Plane](p2-control-plane/README.md) | Implementation, operations, acceptance/regression, UI và closeout của Console/provisioning local. |
| [P3 Customer Portal](p3-customer-portal/README.md) | Parity, architecture/API/security/UI/performance, acceptance, regression, rollback và closeout hiện hành. |
| [P6 AI Multi-tenancy](p6-ai-multi-tenancy/README.md) | Provider namespace, resource governance, Orbit AI, native tests và unverified browser/live gates. |
| [P5 Enterprise Onboarding](p5-enterprise-onboarding/README.md) | Gap trước code, mở rộng P2 approval/provisioning, acceptance, ảnh, regression, rollback và closeout verified local. |
| [P4 Operations và Technician](p4-operations-technician/README.md) | Role matrix, source/API/UI/security, actual evidence, acceptance, rollback và closeout local đã kiểm chứng. |

**Roadmap hiện hành**. P0 SaaS Readiness → P1 Multi-tenancy Foundation → P2 SaaS Control Plane → P3 React Customer Portal → P4 React Operations & Technician → P5 Enterprise Onboarding & Access Approval → P6 AI Multi-tenancy & Resource Governance → P7 Experimental Evaluation & Final Acceptance. Model thật NOT RUN theo người dùng; production operations là Future Work.

**Trạng thái theo evidence từng phase**. P0/P1 complete trong profile local synthetic tại [pack P0/P1](p1-multi-tenancy/README.md). **P2_COMPLETE=YES, P3_READY=YES trong local synthetic** tại [pack P2](p2-control-plane/README.md), với307 assertions PASS được map và historical FAIL giữ nguyên. **P3_COMPLETE=YES, P4_READY=YES trong local synthetic** tại [pack P3](p3-customer-portal/README.md), với core32 bước final source/bundle, recovery/real TLS lost-response và các gate [acceptance P3](p3-customer-portal/acceptance.md). **P4_COMPLETE=YES, P5_READY=YES trong local synthetic** tại [pack Operations/Technician](p4-operations-technician/README.md), có single-source final journey và same-run oracle review giữ rawFAIL. Theo prompt mới, P5 Enterprise Onboarding đã verified local synthetic tại [pack P5](p5-enterprise-onboarding/README.md); P5_COMPLETE=YES/P6_READY=YES trong scope local; P6 handover có native evidence và browser blocker lịch sử; [P7 fresh acceptance](p7-experimental-evaluation/acceptance.md) đã kiểm native23groups, full repair→native payment/KPI browser, AI stub UI, responsive/themes và experiments. Model thật vẫn NOT RUN; P7 là phase cuối theo D20. D18 thay hướng commercial billing bằng approval-based access. Wrapper P1 lịch sử trong P2 đạt109/109 PASS; P5 dùng fresh isolated parts109, wrapper bị chặn DNS sau23 native groups nên không gọi toàn wrapper là green. Snapshot trước P1 tại current-state không mô tả code P2. Bất biến nghiệp vụ tra [baseline](../product/baseline.md), [hợp đồng](../design/05_domain_workflow_contracts.md), [contract tích hợp](../implementation/contract_tich_hop_nhom_3_nguoi.md) và [delivery tracker](../delivery/README.md).

**Kiểm tài liệu** (các số liệu render proposal dưới là historical, không chứng minh P7 runtime). `python scripts/docs/check_docs.py` kiểm manifest, local paths và authorities. `python -m unittest discover -s scripts/tests -p test_docs.py` đạt 9/9. Kiểm bổ sung đối chiếu mục lục, fragment local, bảng, toàn bộ 13 phát hiện với roadmap và các trường yêu cầu ở tám phase. Sáu sơ đồ Mermaid render thành công bằng Mermaid CLI 11.12.0. Các kiểm tra này áp dụng cho tài liệu của đề xuất.

## Current Final Hardening supplement — FP02–FP06

[Current tracker](final-hardening/README.md) bổ sung applicant self-registration native, shared Orbit UI polish, AIS+BMS explicit showcase và updated role/local/demo handover. P7 historical evidence giữ nguyên; current browser và separately managed security review vẫn là dependencies cho comprehensive final acceptance. Không P8 hoặc cloud/paid services.
