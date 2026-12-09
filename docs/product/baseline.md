# Baseline sản phẩm Smart HelpDesk

Status: Active | Scope: whole product | Updated: 2026-11-30

## Sản phẩm và nguồn yêu cầu

Dịch vụ bảo trì công nghiệp B2B trên Frappe/ERPNext: tiếp nhận/SLA → điều phối/
tác nghiệp/PM → vật tư/mua → duyệt phí/hóa đơn/thanh toán → KPI và tri thức.
Custom app `apps/smart_helpdesk` mở rộng ở viền; không fork/sửa lõi ERPNext.
Thiết kế doanh nghiệp AIS là bối cảnh giả định; không biến các giả thuyết hoặc
dữ liệu mẫu thành sự kiện vận hành thật.

Nguồn yêu cầu/kiến trúc là [design v3](../design/readme.md),
[domain/workflow](../design/05_domain_workflow_contracts.md) và từng module.
Phạm vi lần bàn giao theo [phân công ba người](../implementation/phan_cong_3_nguoi_hoan_thien_du_an.md).
Quyết định thực hiện C trong [sổ C](../decisions/c01-c06.md) cụ thể hóa phần mở;
giữ compatibility với [contract liên nhóm](../implementation/contract_tich_hop_nhom_3_nguoi.md).

## Phạm vi hoàn thiện

| Phần | Ownership theo phân công | Tài liệu thực hiện |
|---|---|---|
| M01/M10, portal/AI runtime, môi trường/tích hợp | Nhóm A — Bảo | Phân công/contract hiện có; chưa có task pack A mới được xác minh trong phiên này. |
| M02/M03/M04/M08, lịch/KTV/PM/KPI | Nhóm B — Trung | Phân công/contract hiện có; C cung cấp IC-02/03/04 và ca phối hợp. |
| M05/M06/M07/M09 | Nhóm C — người dùng xác nhận đã nhận | [C plan](../delivery/c01-c06/plan.md), [decisions](../decisions/c01-c06.md), [acceptance](../delivery/c01-c06/acceptance.md). |

C01–C06 gồm kho/custody/return, expiry/quarantine/kiểm kê, demand/ETA/reject/mua
bù, finance/invoice/payment, UI acceptance và catalog/lesson/corpus. Serial/core
return, gom nhiều demand một PO, credit-note/đa ngoại tệ/chia charge, OCR/hybrid
retrieval thuộc backlog X trừ khi có quyết định scope mới. Mua bù nhiều chứng từ
cho **một** demand vẫn thuộc C03, không được bỏ với lý do X05 chưa chọn.

AI context chỉ đọc hiện có không đồng nghĩa runtime model/Harness/hybrid RAG đã
được xây dựng. Kiến trúc production/HA trong thiết kế không chứng minh môi
trường production đã được dựng/restore/load-test.

## Những ràng buộc giữ xuyên sản phẩm

Native Bin/SLE/GL và chứng từ ERPNext giữ facts tồn/kế toán; SHD giữ workflow,
scope, quyền, approval bindings, reservation và audit. Write có transaction/
idempotency và tái kiểm server; không thay bằng trạng thái UI hay dữ liệu đọc cũ.
Invoice dịch vụ không xuất kho lần hai. Nguồn tri thức đúng quyền/hiệu lực và có
review; dữ liệu nguồn không điều khiển tool agent. Chi tiết invariants chỉ duy
trì trong domain/contract và plan có liên quan, không sao chép toàn bộ vào đây.

## Profile môi trường đã chọn, chưa phải xác nhận đã cài

- Bench riêng WSL2 Ubuntu 24.04 LTS; Frappe v16.33.1, ERPNext v16.34.2,
  Python 3.14.x, Node 24.x theo C-D13, đáp ứng README/code ghim.
- Site dev để giữ thao tác; site `shd-test.*` với dữ liệu tổng hợp cho runner
  dựng lại. Ghi DB/Redis/runtime thực khi S00 chạy, không bịa phiên bản từ tên image.
- Demo VND không tính thuế, Banker's Rounding native hiện đại theo C-D06, có
  nhãn mô phỏng. Không suy đây là chính
  sách thuế thật; profile live phải có dữ liệu cấu hình thực tế phù hợp.
- Context trước ghi live ERPNext v16.34.1/Frappe v16.33.0; đây là tham chiếu cũ,
  chưa kiểm lại live trong lượt thiết lập tài liệu. Endpoint trong tài liệu cũ/
  skill không tự là endpoint hiện hành; runbook/runtime được kiểm là nguồn vận hành.

## Phân biệt thiết kế và hiện trạng

Người dùng mở rộng phạm vi sang triển khai P0/P1 SaaS ngày09/12/2026, với site/database riêng và shared application pool trên hai tenant synthetic. [Pack P0/P1](../saas/p1-multi-tenancy/README.md) giữ topology/evidence lịch sử. Yêu cầu tiếp theo trong cùng ngày mở rộng sang **P2 Control Plane và React SaaS Console Orbit**, một sản phẩm M01–M10, manual activation có audit; [pack P2](../saas/p2-control-plane/README.md) ghi implementation/gate hiện hành. Profile ERP Vietnam/VND không quyết định giá hoặc tiền tệ bán SaaS. React nghiệp vụ P3/P4, commercial billing P5, live AI P6 và production P7 tiếp tục ở phase sau. [SaaS roadmap](../saas/implementation-roadmap.md) giữ acceptance; không thay business workflow/contract/RBAC hiện hữu.

[Tracker](../delivery/README.md) là nơi duy nhất duy trì trạng thái công việc,
phần đã kiểm và bước tiếp. [Evidence](../evidence/README.md) định nghĩa bằng chứng.
Code hiện tại có thể thiếu rule đã Selected; đó là gap phải triển khai, không
phải lý do âm thầm đổi nghiệp vụ để phù hợp code cũ.

Chưa áp phạm vi C để tuyên bố toàn bộ A/B đã được chốt hoặc Done. Agent mới có
thể tiếp tục phần được giao, cập nhật baseline này khi người dùng mở rộng scope;
không tự phát hành/merge/live hoặc nói các thành viên khác đã review.
