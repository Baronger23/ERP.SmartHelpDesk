# Smart HelpDesk — documentation home

Status: Active | Scope: whole product | Updated: 2026-12-12

Đây là điểm vào duy nhất để tìm tài liệu đang được duy trì. Bộ tài liệu là nền
để agent hiểu sản phẩm, quyết định, triển khai, kiểm chứng và bàn giao qua nhiều
phiên làm việc. Không cần đọc mọi file hoặc lịch sử chat trước mỗi task.

## Đường đọc

1. [Rule tài liệu và vòng làm việc của agent](governance/documentation.md).
2. [Baseline sản phẩm](product/baseline.md): phạm vi, nguồn chuẩn, giới hạn hiện có.
3. [Bảng triển khai](delivery/README.md): task nào đang ở trạng thái nào, bước tiếp.
4. Đọc module/contract, quyết định và bộ nghiệm thu của task đang thực hiện.

## Bản đồ nguồn chuẩn

| Cần biết | Nguồn duy nhất được duy trì | Vai trò |
|---|---|---|
| Cách agent làm việc/cập nhật tài liệu | [AGENTS.md](../AGENTS.md), [rule chi tiết](governance/documentation.md) | Quy tắc thực thi và quản trị tài liệu. |
| Phạm vi bản bàn giao và ranh giới sản phẩm | [Product baseline](product/baseline.md) | Phân biệt thiết kế mục tiêu, phạm vi thực hiện và khả năng đã chứng minh. |
| Nghiệp vụ, kiến trúc và mười module | [Bộ thiết kế v3](design/readme.md), [domain/workflow](design/05_domain_workflow_contracts.md) | Giữ các tài liệu thiết kế đã có ở vị trí ổn định, không sao chép sang thư mục mới. |
| Phân công và giao tiếp liên nhóm | [Phân công](implementation/phan_cong_3_nguoi_hoan_thien_du_an.md), [contract](implementation/contract_tich_hop_nhom_3_nguoi.md) | Ownership, IC/CT, compatibility. Quyết định C được ghi ở sổ bên dưới. |
| Lý do chọn/chuyển phương án | [Sổ quyết định C](decisions/c01-c06.md) | 14 quyết định đã chọn cho baseline C; không đồng nghĩa đã code hoặc team đã merge. |
| Thứ tự và trạng thái triển khai | [Delivery tracker](delivery/README.md) | Một bảng hiện trạng; kế hoạch chỉ mô tả thứ tự/phụ thuộc. |
| Làm C01–C06 | [Plan](delivery/c01-c06/plan.md), [acceptance](delivery/c01-c06/acceptance.md), [sources](delivery/c01-c06/sources.md) | Task pack: cách làm, cách chứng minh và nguồn tham khảo. |
| Schema và mẫu API | [Contract nhóm](implementation/contract_tich_hop_nhom_3_nguoi.md), [IC-02](implementation/contracts/IC-02/README.md), [AI-1](implementation/ai1_erp_context.md) | Contract thực thi phải được version; mẫu không phải bằng chứng runtime. |
| Cài/chạy/kiểm thử/phục hồi | [Operations index](operations/README.md) | Trỏ tới hướng dẫn vận hành hiện có; không duy trì hai bản lệnh cài. |
| Tự kiểm thử trên giao diện | [Hướng dẫn thao tác M01–M10, Portal và AI](implementation/demo_giao_dien_tung_buoc.md) | Tài khoản, đường dẫn, ca thành công, ca bị chặn và đối chiếu chứng từ. |
| Học, thuyết trình và quay demo AI Agent | [Kiến thức AI Agent, chatbot, RAG và kịch bản kiểm](implementation/huong_dan_chay_va_demo_ai_v3.md) | Harness, vector/MariaDB/pgvector, cosine/BM25, lời thuyết trình, thao tác theo vai trò, PDF, guardrail và phê duyệt. |
| Kết quả đã kiểm chứng | [Evidence convention](evidence/README.md), report run có metadata | Giữ từng lần chạy và giới hạn, không ghi đè lịch sử. |
| Chia kiểm thử browser cho Muse | [Testing rule](governance/testing.md), [phiếu C](delivery/c01-c06/muse.md) | Một gói theo batch, input thật và mẫu kết quả; không phải gửi DOM sau từng click. |
| UI và design tokens | [DESIGN.md](../DESIGN.md) | Dùng trong Desk hiện có; không tạo một frontend riêng chỉ vì có bộ token. |
| Đăng nhập và ba khu vực ứng dụng | [Quyết định](decisions/role-workspaces.md), [plan/contract](delivery/role-workspaces/plan.md), [acceptance](delivery/role-workspaces/acceptance.md) | Customer/Tech/Ops theo yêu cầu mới, controller dùng chung và quyền server. |

Danh sách file được quản lý và vai trò nằm trong [manifest.json](manifest.json).
`python scripts/docs/check_docs.py` kiểm manifest, liên kết, redirect và cấu trúc.

## Vị trí của tài liệu cũ

- `docs/design/` vẫn là bộ thiết kế chuẩn; những năng lực mục tiêu trong đó chưa
  mặc nhiên thành phạm vi đã triển khai. Sơ đồ minh họa phải theo nội dung chuẩn.
- `docs/implementation/business_modules.md` và README giữ hướng dẫn nền hiện có;
  delivery tracker ghi tình trạng của thay đổi mới.
- `docs/reports/`, `docs/presentation/`, `docs/presentations/`,
  `docs/specifications/` và các nghiên cứu có ngày là tham chiếu lịch sử. Version,
  company, domain, endpoint hoặc số liệu ở đó không tự trở thành cấu hình hiện tại.
- `docs/archive/` chứa snapshot đã ngừng duy trì. Những đường dẫn C cũ chỉ là
  trang chuyển hướng một bước để các link trước đây còn mở được.

Không di chuyển hàng loạt tài liệu thiết kế/sơ đồ đã được tham chiếu. Áp khung
này lên chúng bằng bản đồ nguồn chuẩn và cập nhật có chủ đích, thay vì tạo lại
toàn bộ một bộ thiết kế thứ hai.
