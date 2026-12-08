# Rà soát C01–C06 và lát triển khai đầu tiên

Status: Archived | Scope: C01–C06 | Snapshot: 2026-11-30

Snapshot rà soát trước khi chọn baseline. Không dùng các câu hỏi hoặc thứ tự
trong snapshot làm chỉ dẫn hiện tại; xem [tracker](../../delivery/README.md)
và [quyết định hiện hành](../../decisions/c01-c06.md).

Ngày rà soát: 30/11/2026 (+07). Baseline: `develop` tại
`eeecbeb223ace94877b2ff3757c3979185ed1e08` (24/11/2026).
Người dùng xác nhận đã nhận C01–C06 trong phiên làm việc này.

Phạm vi: đọc mã app, kế hoạch phân công, contract tích hợp, domain/workflow,
tài liệu vận hành và các suite hiện có. Đây là rà soát tĩnh, không phải nghiệm
thu lại site live. Kết quả kiểm thử cũ trong `data/` không được coi là lần chạy mới.

## Phát hiện cần xử lý

| Ưu tiên | Task | Phát hiện từ code | Hệ quả / lát sửa đề xuất |
|---|---|---|---|
| P1 | C02 | `inventory.reserve` và `transfer_reserved` chỉ kiểm kho active/leaf/company + grant, chưa nhận diện kho cách ly; `receive_purchase` chỉ đòi kho reject khác kho nhận. | Nếu được cấp grant vào kho reject, hàng lỗi có thể đi vào đường giữ/cấp như hàng dùng được. Chốt cấu hình nhận diện quarantine với A01 rồi chặn ở cả reserve và đích transfer, có test native/workflow. Hiện tài liệu cũng yêu cầu quản trị kho cách ly; chưa có chặn bằng code. |
| P2 | C04 | `prepare_invoice` đổi charge sang Allocated; `cancel_service_invoice` chỉ nhận invoice đã submit. Hooks chưa có recovery khi invoice nháp bị xóa/bỏ dở. | Charge có thể không quay lại Reconciled để lập hóa đơn khác. Chốt D03 rồi thêm command bỏ nháp với khóa, audit và retry; không tự mở charge của invoice đã submit. |
| P2 | C03 | Demand chỉ giữ một MR/PO; `requisition` trừ tồn khả dụng tại thời điểm đọc nhưng không lưu phân bổ tồn đó cho demand. DTO IC-03 và command đổi ETA chưa có. | Không thể suy chắc lượng đã đáp ứng từ tổng tồn hiện tại, nhất là PO đủ tổng nhưng có hàng reject. Chốt D02, thêm allocation có căn cứ; trước đó trả null thay vì suy đoán số còn thiếu. |
| P2 | C06 | `operations.register` cho nhập `lesson_work_order` theo schema nhưng chưa đọc/kiểm scope hay trạng thái hoàn tất của WO này. | Bài học có thể gắn nguồn WO không hợp lệ. Thêm kiểm WO cùng company/customer/site, quyền đọc nguồn và trạng thái được phép trước khi tạo draft. |
| P2 | C01 | Chưa có `supply_queries.get_material_readiness` theo IC-02; `available_stock` là command với receipt/khóa và chỉ đọc từng item/kho. | B03/B04 thiếu DTO thống nhất theo WO/needed_at. Lát trong nhánh này bổ sung API đọc và gói contract. |
| P2 | C01/C05 | UI hiện là dialog command dùng chung; chưa có màn hình đối chiếu vật tư theo WO và chưa có command trả vật tư chưa dùng kèm lý do/nguồn trả. | Hoàn thiện UI kho và đường trả bằng Stock Entry native sau khi API đọc được nghiệm thu. Không coi transfer hiện có là đã hoàn thành yêu cầu trả thừa có truy vết. |

## Lát đã triển khai: C01 / IC-02

Nhánh local: `codex/c01-material-readiness`, tại
`D:\PROJECT\ERP.SmartHelpDesk`. Repo `D:\PROJECT\erpnext` là upstream ERPNext,
không được dùng để sửa custom app này.

- Endpoint POST `smart_helpdesk.supply_queries.get_material_readiness` trả
  envelope v1.0, SourceRef, số lượng decimal string và timestamp có offset.
- Kiểm role, Service read trên WO và Inventory read trên mọi kho yêu cầu.
  Không tồn tại/ngoài scope dùng cùng lỗi RESOURCE_UNAVAILABLE. Chỉ xuất nguồn
  reservation của WO được yêu cầu; tổng held vẫn tính toàn kho.
- Hold quá hạn vẫn held; chỉ hold mở có expiry > needed_at tính sẵn sàng.
  Không tạo Bin, command receipt hay chứng từ; không khóa hàng bằng query đọc.
- Gói JSON Schema và ví dụ tổng hợp cho success/empty/expired/transfer, hướng dẫn
  stale/timeout/forbidden và suite HTTP riêng nằm trong `contracts/IC-02/`.
- Không sửa schema, hooks, quyền chung hay runner của người tích hợp.

## Thứ tự tiếp theo

1. Chạy suite IC-02 trên Bench cùng baseline concurrency; bàn giao DTO cho
   Trung để nối B03/B04. Người tích hợp thêm suite mới vào runner chung.
2. C02: chốt quarantine và D01. Giữ manual release theo baseline cho tới khi có
   policy khác; ưu tiên chặn cấp hàng cách ly và hiển thị hold quá hạn.
3. C01/C05: UI tồn/hold theo WO, chuyển kho dùng ID hold đích, trả thừa có lý do;
   nghiệm thu kho tổng → xe → dùng một phần → trả phần dư bằng ledger thật.
4. C03: chốt D02, lưu allocation rồi IC-03 + ETA; nghiệm thu demand 5 / có sẵn 1 /
   mua 4 / nhận tốt 3 + lỗi 1 còn thiếu 1, cùng đường mua bù.
5. C04: chốt D03, IC-04, bỏ invoice nháp an toàn và đối soát submit/payment native.
   Cùng Bảo xử lý D06 về quyền Finance tối thiểu cho KTV consume.
6. C06 làm song song: kiểm nguồn lesson, chuẩn bị SOP tổng hợp có reviewer và
   bộ câu hỏi/nguồn kỳ vọng để A04/A05 sử dụng. UI catalog sau khi nguồn đúng.

## Kiểm chứng và giới hạn

- 14 kiểm thử provider độc lập đã chạy đạt trên Python Windows, dùng lớp giả cho
  Frappe/DB. Các ca gồm scope từng kho, missing ID, hết hạn, ranh giới expiry,
  timezone, số thập phân, trạng thái đóng, Bin chưa có và input sai.
- JSON Schema 2020-12 đã kiểm trên bốn fixture và output provider độc lập.
- Suite HTTP mới đã viết nhưng **chưa chạy**: máy hiện chỉ có WSL docker-desktop,
  chưa có Ubuntu/Bench, Docker engine chưa hoạt động. Chưa kiểm quyền thực tế,
  snapshot MariaDB, ledger, cạnh tranh hay trình duyệt của thay đổi mới.
- C01 chưa hoàn tất toàn bộ; C02–C06 chưa được triển khai bởi lát này. Không có
  thay đổi nào được push, merge hoặc triển khai lên live trong phiên này.
