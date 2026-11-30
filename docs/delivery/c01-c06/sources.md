# Nguồn và hiện trạng dùng cho kế hoạch C01–C06

Status: Reference | Scope: C01–C06 | Updated: 2026-11-30

Thu thập ngày 30/11/2026, múi giờ Asia/Saigon. Không truy cập/sửa dữ liệu site live.
Đọc GitHub bằng GitHub CLI theo skill agent-reach; đối chiếu tài liệu chính thức
bằng web reader và Jina Reader. Nguồn bên ngoài chỉ cung cấp bằng chứng kỹ thuật,
không tự quyết định chính sách của nhóm.

## Nguồn dự án

| ID | Nguồn | Điều dùng trong kế hoạch |
|---|---|---|
| P01 | [Phân công](../../implementation/phan_cong_3_nguoi_hoan_thien_du_an.md) | Phạm vi bắt buộc C01–C06, mốc, người giữ module, nghiệm thu UI. |
| P02 | [Contract tích hợp v0.1](../../implementation/contract_tich_hop_nhom_3_nguoi.md) | IC-02/03/04/05, CT-02/03/04/05, D01–D03/D06 và versioning. |
| P03 | [README](../../../README.md), [vận hành](../../implementation/business_modules.md) | Bench là đường chính; phiên bản ghim; runner dựng lại site thử. |
| P04 | [Domain/workflow](../../design/05_domain_workflow_contracts.md) và [module M05–M09](../../design/readme.md) | Bất biến tồn, duyệt chi phí, nguồn và quyền; tách thiết kế mục tiêu khỏi baseline. |
| P05 | [inventory.py](../../../apps/smart_helpdesk/smart_helpdesk/inventory.py) | reserve/transfer/consume/release; demand/MR/PO/PR; chưa có allocation đầy đủ hoặc lệnh trả thừa. |
| P06 | [commercial.py](../../../apps/smart_helpdesk/smart_helpdesk/commercial.py) | Estimate hash/expiry; charge; invoice draft; hủy invoice submitted. |
| P07 | [operations.py](../../../apps/smart_helpdesk/smart_helpdesk/operations.py), [security.py](../../../apps/smart_helpdesk/smart_helpdesk/security.py) | register/lesson; assign/start_visit; phạm vi và hạn chế KTV theo phân công. |
| P08 | [schema.py](../../../apps/smart_helpdesk/smart_helpdesk/schema.py), [install.py](../../../apps/smart_helpdesk/smart_helpdesk/install.py), [hooks.py](../../../apps/smart_helpdesk/smart_helpdesk/hooks.py) | Unique demand theo WO/item/kho; liên kết custom native; các guard hiện có. |
| P09 | [acceptance.py](../../../apps/smart_helpdesk/smart_helpdesk/tests/acceptance.py), [integration.py](../../../apps/smart_helpdesk/smart_helpdesk/tests/integration.py) | Persona, dữ liệu tổng hợp, luồng nền và kiểm tranh tồn. Không thay cho UAT trình duyệt. |
| P10 | [AI context](../../implementation/ai1_erp_context.md), [ai_context.py](../../../apps/smart_helpdesk/smart_helpdesk/ai_context.py), [reporting.py](../../../apps/smart_helpdesk/smart_helpdesk/reporting.py) | Giới hạn corpus 5 mục/8.000 ký tự, quyền KTV; KPI lấy doanh thu net từ invoice submitted. |
| P11 | [DESIGN.md](../../../DESIGN.md) | UI kế thừa Desk; phong cách, nhãn, bảng, trạng thái rõ ràng. |
| P12 | [Rà soát đầu](../../archive/2026-11-30/c01-c06-review.md), [lát IC-02 local](../../implementation/contracts/IC-02/README.md) | Code chưa commit/push; 14 test giả lập đạt, schema đạt; HTTP chưa chạy. |

Remote `develop` kiểm lại trong phiên này vẫn là
`eeecbeb223ace94877b2ff3757c3979185ed1e08`, ngày commit 24/11/2026.
[Baseline cố định](https://github.com/Baronger23/ERP.SmartHelpDesk/tree/eeecbeb223ace94877b2ff3757c3979185ed1e08).

## Nguồn chính thức và mã phiên bản ghim

| ID | Nguồn | Kết luận có căn cứ / giới hạn |
|---|---|---|
| F01 | [Stock Entry](https://docs.frappe.io/erpnext/stock-entry) | Material Transfer chuyển vị trí nội bộ; Material Issue ghi xuất tiêu hao. Work Order native ở đây phục vụ sản xuất. |
| F02 | [Stock Reconciliation](https://docs.frappe.io/erpnext/stock-reconciliation) | Kiểm kê bằng chứng từ native, đối chiếu Stock Ledger sau submit. |
| F03 | [Purchase Receipt](https://docs.frappe.io/erpnext/purchase-receipt) | Nhận tốt/lỗi tách kho; nhận hàng và ghi công nợ NCC là hai bước khác nhau. |
| F04 | [Purchase Return](https://docs.frappe.io/erpnext/purchase-return) | Trả vật lý có nguồn receipt; nếu đã có bill thì xử lý kế toán riêng. |
| F05 | [Sales Invoice](https://docs.frappe.io/erpnext/sales-invoice) | Draft chưa ghi sổ; submit có ledger; Update Stock có thể phát sinh xuất kho nếu bật. |
| F06 | [Payment Entry](https://docs.frappe.io/erpnext/payment-entry) | Ghi nhận và phân bổ tiền vào invoice; hỗ trợ thanh toán một phần. |
| F07 | [Database API](https://docs.frappe.io/framework/user/en/api/database) | Commit/rollback theo request; bắt exception cần tự bảo đảm rollback đúng. |
| F08 | [Users and Permissions](https://docs.frappe.io/framework/user/en/basics/users-and-permissions) | Role/field/document/page/report đều cần kiểm; ẩn nút không phải kiểm quyền server. |
| F09 | [Docstatus](https://docs.frappe.io/framework/doctypes/docstatus) | 0 draft, 1 submitted, 2 cancelled; không gọi invoice bỏ nháp là native cancelled. |
| F10 | [Invoice rounding](https://docs.frappe.io/erpnext/invoice-rounding-issue), [tax template](https://docs.frappe.io/erpnext/sales-taxes-and-charges-template) | Kiểm Currency, precision, tổng, template và cấu hình giao dịch; không suy mức thuế Việt Nam từ ví dụ tài liệu. |
| F11 | [Installation](https://docs.frappe.io/framework/user/en/installation) | Hướng dẫn môi trường; trang hiện hành có thể thay đổi, cần kiểm version ghim. |
| V01 | [Warehouse v16.34.2](https://github.com/frappe/erpnext/blob/v16.34.2/erpnext/stock/doctype/warehouse/warehouse.json), [v16.34.1](https://github.com/frappe/erpnext/blob/v16.34.1/erpnext/stock/doctype/warehouse/warehouse.json) | Cả hai có Check `is_rejected_warehouse`. Nên dùng trước khi thêm custom field nhận diện quarantine. Sự tồn tại field không chứng minh mọi command SHD đã chặn cấp hàng lỗi. |
| V02 | [Stock Reconciliation v16.34.2](https://github.com/frappe/erpnext/blob/v16.34.2/erpnext/stock/doctype/stock_reconciliation/stock_reconciliation.py) | `validate_reserved_stock` dùng Stock Reservation Entry native; không đọc `SHD Reservation`. Cần kiểm riêng integration SHD. |
| V03 | [Purchase Order v16.34.2](https://github.com/frappe/erpnext/blob/v16.34.2/erpnext/buying/doctype/purchase_order/purchase_order.py), [Purchase Receipt](https://github.com/frappe/erpnext/blob/v16.34.2/erpnext/stock/doctype/purchase_receipt/purchase_receipt.py) | Mapper dựa lượng còn nhận của dòng PO; có helper return hàng ở kho reject. Dùng mapper native rồi giữ liên kết demand/dòng nguồn. |
| V04 | [Payment Entry v16.34.2](https://github.com/frappe/erpnext/blob/v16.34.2/erpnext/accounts/doctype/payment_entry/payment_entry.py) | Có kiểm reference/allocation/outstanding; không tự viết ledger thanh toán SHD thay native. |
| V05 | [Frappe pyproject v16.33.1](https://github.com/frappe/frappe/blob/v16.33.1/pyproject.toml), [package.json](https://github.com/frappe/frappe/blob/v16.33.1/package.json) | Đã đọc yêu cầu Python >=3.14,<3.15 và Node >=24, khớp README dự án. |
| V06 | [Rounding v16.33.1](https://github.com/frappe/frappe/blob/v16.33.1/frappe/utils/data.py) | Có rounding theo System Settings; phải ghim cách làm tròn dùng chung thay vì tự viết cách khác ở UI. |

Tài liệu docs.frappe.io là bản đang công bố, có thể mô tả phiên bản mới hơn.
Các kết luận phụ thuộc field/hàm được đối chiếu tag ghim ở trên; những hành vi
khác vẫn phải chạy Bench xác nhận. Chỉ xác minh `is_rejected_warehouse` ở cả hai
ERPNext tags; không tuyên bố đã kiểm hồi quy toàn bộ app trên cả hai phiên bản.

## Phát hiện bổ sung sau lượt rà soát đầu

1. `check_material_readiness` so theo item/kho và toàn lượng khai trong
   `material_requirements`; `transfer_reserved` không chuyển khai báo kho đó;
   `consume` không trừ lượng khai. `declare_materials` chỉ cho WO Planned.
   Đây là nguy cơ kẹt lịch/visit sau chuyển xe hoặc tiêu hao một phần, suy ra từ
   code; chưa tái hiện trên Bench. Quyết định C-D07 và test T07/T08 xử lý điểm này.
2. Schema tạo unique demand trên WO/item/kho, kể cả record đã kết thúc; không thể
   chỉ sửa tìm kiếm open demand rồi tạo thêm demand cùng key. C-D03 giữ demand gốc,
   thêm nhiều chứng từ mua để tránh phá unique một cách vô tình.
3. Estimate hiện chỉ cộng quantity × rate, chưa bind toàn bộ thuế/rounding vào
   quyết định khách. Không bật thuế thực trên invoice rồi mặc định khách đã duyệt.
4. `valid_approval` được dùng khi consume/start_visit/invoice và đọc Finance.
   Không giải quyết quyền KTV bằng cách cấp grant All/Finance rộng.
5. Bản ngữ cảnh người dùng cung cấp ghi version/site live ở thời điểm trước.
   Chưa kiểm lại live, chưa có bằng chứng quyền/thuế/DB/runtime thực tế tại đó.

## Cách sử dụng sau khi chọn baseline

Đây là sổ nguồn khảo sát, không giữ trạng thái hiện tại hoặc các câu hỏi chờ chốt.
Quyết định hiện hành ở [sổ C](../../decisions/c01-c06.md); trạng thái thực tế ở
[tracker](../README.md). Khi nguồn mới thay đổi kết luận, cập nhật mục nguồn và
quyết định bị ảnh hưởng; không tạo một tài liệu khảo sát bản sao có ngày mới.
