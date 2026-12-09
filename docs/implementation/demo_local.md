# Dữ liệu demo trên Bench local

Bộ `shd-local-demo-v1` được nạp vào **`shd.localhost`**, công ty **SHD Demo**. Khách hàng, vật tư và tiêu đề hồ sơ có tiền tố `DEMO`. Dữ liệu giả lập dùng để xem và thao tác trên 10 module ở Desk, độc lập với các site nghiệm thu `shd-test.*`.

## Chạy và nạp dữ liệu

Trong Ubuntu WSL, sau khi cài app và khi MariaDB/Redis của Bench đã hoạt động:

```bash
cd ~/frappe-bench
bench --site shd.localhost backup --with-files
bench --site shd.localhost migrate
bench --site shd.localhost execute smart_helpdesk.demo.seed
```

Nếu site cũ báo thiếu cột `Contact.is_billing_contact`, chạy hàm cài đặt chính thức của ERPNext rồi nạp lại:

```bash
bench --site shd.localhost execute erpnext.setup.install.create_address_and_contact_custom_fields
bench --site shd.localhost execute smart_helpdesk.demo.seed
```

Khởi động `bench start` trong terminal riêng và mở [Smart Helpdesk](http://shd.localhost:8000/desk/smart-helpdesk). Nếu đang mở Desk, nhấn **Ctrl+F5**. Đăng nhập bằng tài khoản Administrator đang sử dụng trên site.

Seeder yêu cầu Administrator. Site được phép là `shd.localhost` hoặc site `shd-test.*` đã bật `allow_tests` dành riêng cho thử nghiệm. Các nghiệp vụ SHD đi qua `smart_helpdesk.api.execute`; các chứng từ tồn đầu, mua hàng và hóa đơn dùng DocType native của ERPNext. Lệnh không drop site hoặc xóa dữ liệu hiện có. Biên nhận có khóa cố định để chạy lại không cộng tồn, tạo thêm PO/hóa đơn hay đặt lại trạng thái các hồ sơ đã trình diễn. Chạy lại cũng không gia hạn hợp đồng hoặc duyệt lại hồ sơ đã hết hạn.

### Cấu hình VND cho ca hóa đơn trên site demo mới

Nếu gặp `MONEY_PROFILE_UNAVAILABLE`, mở **System Settings** trên site demo
bằng Administrator. Đặt **Currency Precision** bằng **0** và **Rounding Method**
là **Banker's Rounding**. Bật **Use Number Format from Currency** và kiểm
**Number Format** của VND là `#,###`. Trong **Customize Form** của
**Sales Invoice Item**, kiểm **Precision** của `rate` và `qty` bằng **6**.
ERPNext cần Currency VND đang bật và invoice demo dùng cấu hình không thuế. Cấu hình fixture Bench nằm ở [fixtures.py](../../apps/smart_helpdesk/smart_helpdesk/tests/fixtures.py).
Dùng site demo đã cấu hình trước khi chạy lại seed hoặc lập chứng từ mới.

## Dữ liệu theo module

| Module | Dữ liệu khi vừa nạp |
| --- | --- |
| M01 Khách hàng và hợp đồng | Hai khách An Phú/Bình Minh, hai địa điểm, hai hợp đồng Repair đang Active, bốn Contact Authority |
| M02 Tiếp nhận và SLA | Năm yêu cầu: đã đóng, đang thực hiện, chờ vật tư, chờ duyệt chi phí, mới tiếp nhận; deadline từ policy hợp đồng |
| M03 Điều phối và tác nghiệp | Bảy Work Order, một kỹ thuật viên, ba Visit, một Time Log và hai Acceptance |
| M04 Thiết bị và PM | Hai máy nén `DEMO-AIR-001/002`, một kế hoạch PM, hai kỳ PM; một kỳ hoàn thành có finding và WO sửa chữa, một kỳ sắp tới |
| M05 Kho và vật tư | Hai mã vật tư và một mã giờ công; tồn lọc 18, vòng bi kho chính 4, vòng bi cách ly 1; hai lọc đang được giữ cho WO chờ duyệt |
| M06 Mua hàng | Demand 5 vòng bi, trừ tồn sẵn có 1 → MR/PO mua 4; PO được quản lý duyệt, nhận 3 tốt và 1 cách ly; demand Partially fulfilled |
| M07 Chi phí và hóa đơn | Hai dự toán: 600.000 VND đã duyệt và 300.000 VND chờ duyệt; hai Charge; hóa đơn nháp 600.000 VND |
| M08 Báo cáo và KPI | Một snapshot tính từ journal thật; chưa có doanh thu hóa đơn đã submit |
| M09 Tri thức kỹ thuật | Hai tài liệu giả lập đã Published cho model `DEMO-AIR-15`, có liên kết WO nguồn; không gọi Bedrock khi seed |
| M10 Quản trị và kiểm soát | Chín user demo, 17 Access Grant; 94 Command receipt và 136 Event sau lần nạp đầu |

Các số liệu trên mô tả trạng thái khởi tạo. Sau khi thao tác, số lượng và trạng thái có thể thay đổi; dùng danh sách thực tế trên Desk để theo dõi.

## Gợi ý trình diễn

Nếu mới dùng giao diện, bắt đầu bằng [hướng dẫn bấm từng bước](demo_giao_dien_tung_buoc.md): mở đúng ca mẫu, lần theo chứng từ và tự xử lý yêu cầu mới.

1. **M01**: mở hợp đồng An Phú để xem policy phản hồi 30 phút, phục hồi 240 phút, lịch 24x7 và `No pause`.
2. **M02 → M03 → M07**: chọn yêu cầu “Máy nén áp suất thấp — đã sửa và nghiệm thu”, lần theo Incident, WO, dự toán, tiêu hao hai lọc, 1,5 giờ công và nghiệm thu. Hóa đơn nháp bằng 2 × 150.000 + 1,5 × 200.000 = **600.000 VND**, `update_stock=0`.
3. **M05 → M06**: chọn ca “Rung vòng bi — chờ bổ sung vật tư”, xem mua ròng, duyệt PO và biên nhận tách hàng tốt/hàng lỗi. Kho cách ly được đặt riêng trong bộ demo.
4. **M04**: mở kỳ PM hoàn thành, xem checklist áp suất/rung/ngoại quan, finding rung 7,2 mm/s và WO sửa chữa phát sinh.
5. **M08 → M09 → M10**: xem KPI, hai tài liệu Published và actor/biên nhận của từng thao tác.

Seeder tạo các user `demo.manager`, `demo.dispatch`, `demo.tech`, `demo.keeper`, `demo.purchase`, `demo.accounting`, `demo.reviewer`, `demo.customer.a`, `demo.customer.b` với đuôi `@example.invalid`. Không đặt mật khẩu chung và không gửi email. Để trình diễn đăng nhập theo vai trò, Administrator đặt mật khẩu riêng cho user cần dùng tại danh sách User. Hai tài khoản khách có scope riêng theo khách hàng; kỹ thuật viên có scope WO được phân công.

## Đối chiếu sau khi nạp

```bash
bench --site shd.localhost execute smart_helpdesk.demo.validate
```

Lệnh chỉ đọc, đối chiếu 11 điều kiện của trạng thái ban đầu: hợp đồng, số hồ sơ, dự toán/hóa đơn, tồn/giữ hàng, PO, kỳ PM, tri thức, audit và khách Bình Minh chỉ thấy yêu cầu của mình. Sau khi đã thao tác demo, một số điều kiện có thể không còn đúng với trạng thái ban đầu.

Manifest chứa ID hồ sơ và biên nhận nằm tại `sites/shd.localhost/private/files/shd_demo_v1.json` trong Bench. Đây là tài liệu local, không đưa mật khẩu hoặc AWS key vào repo. Hóa đơn mẫu chưa submit, chưa có thanh toán; AI Run chỉ phát sinh khi thực sự gọi trợ lý với cấu hình Bedrock hợp lệ.
