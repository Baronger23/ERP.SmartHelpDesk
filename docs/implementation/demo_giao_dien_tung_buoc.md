# Demo trên giao diện: bấm theo một ca dịch vụ

Hướng dẫn cho bộ dữ liệu `shd-local-demo-v1` trên `shd.localhost`, nạp ngày 01/12/2026. Các link hồ sơ bên dưới là ID thực tế của lần nạp này; nếu dựng site khác, tìm theo tiêu đề DEMO tương ứng.

## 1. Hiểu cách dùng giao diện trước

Đăng nhập Administrator đang dùng trên site, mở [Desk Smart Helpdesk](http://shd.localhost:8000/desk/smart-helpdesk).

- Menu trái M01–M10 mở các **danh sách hồ sơ** theo module.
- Trong danh sách, **bấm mã ID của một dòng** để mở hồ sơ. Tiêu đề mô tả nằm ở các cột bên cạnh.
- Form SHD hiển thị dữ liệu để xem. Muốn xử lý nghiệp vụ, bấm **Thao tác nghiệp vụ → chọn thao tác → Tiếp tục → nhập thông tin → Ghi nhận**.
- Các trường liên kết có mã màu xanh: bấm mã để mở hồ sơ liên quan. Dùng nút Back của trình duyệt để quay lại.
- **Tạo hồ sơ** dùng cho danh mục như địa điểm, thiết bị, hợp đồng. Yêu cầu mới được tạo qua lệnh **Tiếp nhận yêu cầu**.
- Các lệnh hiển thị được lọc theo vai trò và loại hồ sơ. Server kiểm tra trạng thái khi ghi; một lệnh xuất hiện trong danh sách chưa có nghĩa hồ sơ đã đủ điều kiện thực hiện lệnh đó.

Một ca dịch vụ đi qua các vai trò và hồ sơ sau:

```mermaid
flowchart LR
    A["Khách gửi yêu cầu<br/>Request"] --> B["Điều phối phân loại<br/>Incident + SLA"]
    B --> C["Điều phối giao việc<br/>Work Order"]
    C --> D["Dự toán và khách duyệt<br/>Estimate"]
    D --> E["Chuẩn bị vật tư<br/>Reservation"]
    E --> F["Kỹ thuật viên thực hiện<br/>Visit + Material Use + Time Log"]
    F --> G["Khôi phục và khách nghiệm thu<br/>Acceptance"]
    G --> H["Kế toán đối soát và lập hóa đơn<br/>Charge + Sales Invoice"]
```

Đây là ca có phát sinh chi phí/vật tư. Một số công việc khác có thể không cần các bước dự toán hoặc vật tư.

## 2. Lượt đầu: xem một ca đã hoàn tất trong khoảng 5 phút

Ca chính: **DEMO - Máy nén áp suất thấp — đã sửa và nghiệm thu**, khách An Phú. Lượt này chỉ mở hồ sơ để hiểu các liên kết và kết quả; không cần thực hiện lại các lệnh đã chạy.

| Bước | Bấm ở đâu | Xem gì và nói gì |
| --- | --- | --- |
| 1 | M02 → dòng ID [`oee4l2aht8`](http://shd.localhost:8000/desk/shd-request/oee4l2aht8) | Đây là yêu cầu từ An Phú; xem Subject, Equipment, Priority, Service Owner, Response Due, Restoration Due. Status hiện tại là Closed vì toàn bộ ca đã xử lý xong. |
| 2 | Trong Request, bấm trường Incident [`oefac5qq5f`](http://shd.localhost:8000/desk/shd-incident/oefac5qq5f) | Yêu cầu đã được điều phối xác nhận là sự cố của máy. Request lưu việc khách báo; Incident gom việc xử lý sự cố. |
| 3 | M03 → ID [`oeh070bcc2`](http://shd.localhost:8000/desk/shd-work-order/oeh070bcc2) | Xem Scope, Technician, Scheduled Start/End, Estimate và Status Customer accepted. Cuộn xuống Activity để thấy lịch sử Planned → Assigned → In progress → Technically complete → Customer accepted và người thực hiện. |
| 4 | Trong WO, bấm Estimate [`oei7igb8iv`](http://shd.localhost:8000/desk/shd-estimate/oei7igb8iv) | Dự toán Approved: hai lọc × 150.000 VND và 1,5 giờ công × 200.000 VND = 600.000 VND. Có người duyệt, thời điểm duyệt và hạn hiệu lực. |
| 5 | M05 để xem Reservation; mở thêm danh sách [Material Use](http://shd.localhost:8000/desk/shd-material-use) và [Time Log](http://shd.localhost:8000/desk/shd-time-log) | Ở hai danh sách bổ sung, chọn dòng có Work Order `oeh070bcc2`. Tiêu hao thực tế hai lọc có Stock Entry liên kết; giờ công thực tế/tính phí là 1,5 giờ. Có thể bấm liên kết Stock Entry để xem chứng từ xuất vật tư native ERPNext. |
| 6 | M07 → hai Charge có Work Order `oeh070bcc2` | Hai nguồn phí là Material và Time; cùng gắn hóa đơn. Đây là bước đối chiếu phí thực tế với dự toán đã được khách duyệt. |
| 7 | Bấm Sales Invoice trên Charge hoặc [mở hóa đơn mẫu](http://shd.localhost:8000/desk/sales-invoice/ACC-SINV-2026-00001) | Tổng 600.000 VND, trạng thái Draft. Hóa đơn dùng DocType ERPNext và `update_stock=0`, vì vật tư đã được xuất ở bước tác nghiệp. Hóa đơn nháp chưa tạo doanh thu đã submit hoặc thanh toán. |

Để xem chi tiết nghiệm thu, mở danh sách [Acceptance](http://shd.localhost:8000/desk/shd-acceptance), chọn dòng có Work Order `oeh070bcc2`. Người nghiệm thu của ca này là `demo.customer.a@example.invalid`.

Nếu danh sách có nhiều hồ sơ: dùng **Filter → Work Order → bằng `oeh070bcc2`** để giữ đúng ca đang trình bày. Mã khác ở cùng module có thể thuộc tình huống demo khác.

## 3. Lượt hai: tự xử lý một yêu cầu mới

Ca mới còn ở trạng thái Received: **DEMO - Máy nén báo lỗi — yêu cầu mới từ Bình Minh**, ID `ofgvkkhkpn`.

Trên site hiện còn có yêu cầu **“máy bị hư”**, ID [`e227kfmhga`](http://shd.localhost:8000/desk/shd-request/e227kfmhga), tạo bởi Administrator lúc 14:35 ngày 01/12/2026. Yêu cầu này cũng thuộc Bình Minh, máy `oea1neerld`, trạng thái Received. Bạn có thể dùng ngay yêu cầu này để thực hành: **thay `ofgvkkhkpn` bằng `e227kfmhga` trong các bước A–C**; hợp đồng vẫn là `oeaavsim7h`.

Phần này có thể làm bằng Administrator để học cách bấm. Các lượt ghi sẽ có actor Administrator trong audit. Khi nghiệm thu theo vai trò, dùng user điều phối tương ứng. Các bước dưới đây thay đổi hồ sơ; hướng dẫn chỉ mở kiểm tra hộp thoại, chưa ghi thay bạn.

### A. Phân loại yêu cầu

1. Mở [yêu cầu mới Bình Minh](http://shd.localhost:8000/desk/shd-request/ofgvkkhkpn).
2. Bấm **Thao tác nghiệp vụ** ở phía trên.
3. Chọn **Phân loại và xác nhận quyền lợi** → **Tiếp tục**.
4. Điền như sau:

| Trường trên hộp thoại | Giá trị |
| --- | --- |
| Yêu cầu | `ofgvkkhkpn` — đã được điền từ hồ sơ đang mở |
| Mức ưu tiên | `Medium` |
| Lý do / căn cứ | `Máy nén báo lỗi, cần kiểm tra trong ca làm việc` |
| Người chịu trách nhiệm | `demo.dispatch@example.invalid` |
| Phiên bản hợp đồng | `oeaavsim7h` — hợp đồng của Bình Minh |
| Sự cố | Để trống để hệ thống tạo Incident mới |

5. Bấm **Ghi nhận**.
6. Kiểm tra Request có Incident, Entitlement, deadline phản hồi/phục hồi và trạng thái Ready. Nếu báo lỗi, xử lý theo thông báo rồi mới chuyển bước.

### B. Ghi phản hồi đầu tiên cho khách

1. Ngay trên Request, bấm **Thao tác nghiệp vụ → Ghi phản hồi khách → Tiếp tục**.
2. Yêu cầu: `ofgvkkhkpn`; nội dung phản hồi: `Đã tiếp nhận và đang bố trí kỹ thuật viên kiểm tra`.
3. Thời điểm thực tế: chọn thời điểm hiện tại, sau Received At và không ở tương lai.
4. Bấm **Ghi nhận**; kiểm tra trường Acknowledged At.

### C. Tạo Work Order

1. Trở lại Request `ofgvkkhkpn`.
2. Bấm **Thao tác nghiệp vụ → Tạo gói công việc → Tiếp tục**.
3. Loại nguồn việc phải là `INCIDENT`; Nguồn việc là ID Incident vừa tạo. Giao diện tự điền hai giá trị khi mở lệnh từ Request đã gắn Incident.
4. Phạm vi công việc: `DEMO - Kiểm tra mã lỗi và chạy thử máy nén Bình Minh`.
5. Giữ mã gói `MAIN` và bật **Bắt buộc để khôi phục**.
6. Bấm **Ghi nhận**. Giao diện mở Work Order vừa tạo, Status Planned. Từ M03 cũng tìm thấy hồ sơ này.

Sau ba thao tác này, bạn đã tự đi qua Request → Incident/SLA → Work Order bằng giao diện. Các ID Incident/WO mới do hệ thống sinh, hãy dùng các liên kết vừa xuất hiện trên hồ sơ.

## 4. Những bước tiếp theo dùng nút nào

Đây là bản đồ thao tác cho một ca đầy đủ. Thực hiện theo điều kiện của hồ sơ đang xử lý; các bước kỹ thuật/khách duyệt thuộc đúng người được phân công hoặc có thẩm quyền.

| Công việc | Mở hồ sơ | Lệnh trong Thao tác nghiệp vụ | Kết quả |
| --- | --- | --- | --- |
| Lập dự toán khi có phí | Work Order | Lập dự toán phát sinh | Estimate Awaiting approval |
| Khách duyệt đúng nội dung | Estimate | Khách quyết định dự toán | Estimate Approved; dùng tài khoản khách có Contact Authority |
| Khai nhu cầu vật tư | Work Order | Khai báo vật tư cần chuẩn bị | Danh sách vật tư theo WO |
| Giữ vật tư | Work Order | Giữ chỗ vật tư | Reservation Held |
| Phân công | Work Order | Phân công kỹ thuật viên | WO Assigned; phải đủ kỹ năng, lịch trống và đủ vật tư |
| Bắt đầu thực hiện | Work Order | Bắt đầu lượt tác nghiệp | Visit Started, WO In progress |
| Tiêu hao tại hiện trường | Visit hoặc Reservation | Ghi tiêu hao vật tư | Material Use và Stock Entry native |
| Kết thúc lượt | Visit | Kết thúc lượt tác nghiệp | Visit Completed và bằng chứng |
| Ghi công | Visit đã kết thúc | Ghi giờ công | Time Log; số giờ không vượt thời lượng Visit |
| Xác nhận phục hồi | Work Order | Xác nhận khôi phục | WO Technically complete |
| Nghiệm thu | Work Order | Khách nghiệm thu | Acceptance, WO Customer accepted |
| Đối soát phí | Material Use / Time Log | Đối soát khoản phí | Charge từ nguồn thực tế, trong phạm vi đã duyệt |
| Lập hóa đơn | Work Order | Lập hóa đơn từ nguồn đã đối soát | Sales Invoice nháp; dùng bảng giá `DEMO Selling VND` |
| Đóng yêu cầu | Request | Đóng yêu cầu | Request Closed; cần nghiệm thu và hết khoảng chờ |

Đối soát phí phải xong trước khi lập hóa đơn. Trong dữ liệu mẫu, bước này đã được thực hiện sau khi có vật tư/giờ công thực tế. Một WO có thể có nhiều Visit; hoàn thành một Visit và phục hồi toàn bộ ca là hai mốc riêng.

Để thao tác bằng user demo, Administrator đặt mật khẩu riêng trong [User](http://shd.localhost:8000/desk/user), rồi đăng nhập tài khoản phù hợp trong cửa sổ riêng. Bộ seed không đặt mật khẩu chung. Administrator vẫn cần Contact Authority nếu muốn quyết định chi phí/nghiệm thu; bộ demo cấp thẩm quyền này cho các user khách, vì vậy hãy dùng `demo.customer.a@example.invalid` hoặc `demo.customer.b@example.invalid` đúng khách hàng.

## 5. Sau khi hiểu luồng chính, xem thêm ba nhánh

| Nhánh | Hồ sơ mở đầu | Lần theo kết quả |
| --- | --- | --- |
| Thiếu vật tư → mua hàng → cách ly | [Demand](http://shd.localhost:8000/desk/shd-demand/oeu17a2v4v) | Demand 5, MR mua ròng 4, PO được duyệt, Purchase Receipt nhận 3 tốt + 1 cách ly; demand Partially fulfilled |
| PM → bất thường → sửa chữa | [Kỳ PM đã hoàn thành](http://shd.localhost:8000/desk/shd-pm-occurrence/ofioom0h2h) | Checklist rung 7,2 mm/s → [Finding](http://shd.localhost:8000/desk/shd-finding/ofjhhn99rp) → [WO sửa chữa](http://shd.localhost:8000/desk/shd-work-order/ofkb84elc0) |
| Dữ liệu vận hành → KPI và tri thức | [KPI Snapshot](http://shd.localhost:8000/desk/shd-kpi-snapshot/ofnomitvfj), [Knowledge](http://shd.localhost:8000/desk/shd-knowledge) | Snapshot có nguồn và công thức; Knowledge đã review theo model máy; mở M10 hoặc SHD Command để xem actor/biên nhận |

Trang [Portal khách](http://shd.localhost:8000/shd_portal) và [trợ lý KTV](http://shd.localhost:8000/shd_assistant) là các giao diện riêng. Trình diễn portal bằng đúng user khách để thấy scope; trợ lý cần cấu hình Bedrock hợp lệ trước khi trình diễn lượt gọi model thật.
