# Bộ demo nghiệp vụ M02/M03/M04/M08 trên Bench local

Bộ `operations-demo-v2` là dữ liệu **giả lập** cho `shd.localhost`, công ty
`GlowUP (Demo)` hiện có. Giữ Company/accounts/cấu hình, tài khoản và mật khẩu
cũ; người dùng đã cho phép thay dữ liệu nghiệp vụ/demo qua quy trình staging
và backup theo [OI-D05](../decisions/operations-input-assist.md).
Trạng thái nạp/kiểm thực tế ở [tracker](../delivery/README.md), không suy từ
các số lượng thiết kế dưới đây rằng site đã nạp thành công.

## Quy mô và luồng dữ liệu

| Phần | Bộ đầy đặn |
|---|---|
| Khách hàng | 10 doanh nghiệp giả lập ở các ngành bao bì, thực phẩm, cơ khí, dệt, nhựa, điện tử, kho lạnh, gỗ, môi trường và nông sản |
| Địa điểm / máy | 20 nhà máy/xưởng, 60 máy, sáu nhóm model và serial riêng; có máy nén, bơm, chiller, tủ điều khiển, băng tải, quạt hút |
| Nhân sự | 16 KTV có nhóm kỹ năng/khả dụng, hai điều phối, quản lý, kho, mua hàng, kế toán và đại diện từng khách |
| M02 | 400 yêu cầu trong sáu tháng; mới nhận, đã phân loại, chưa phản hồi, chờ vật tư/cửa sổ khách, đang xử lý, khôi phục, nghiệm thu, đóng |
| M03 | WO từ yêu cầu và PM/finding; ca chưa gán/đã gán/đang làm, một hoặc nhiều lượt, tái phát có ca gốc, giờ thực/tính phí riêng |
| M04 | 240 kỳ PM, plan Active và Draft; đúng hạn/trễ/hoãn giữ hạn gốc, checklist đủ bước và số 0, finding Open/Monitoring/Repair pending/Reviewed |
| M08 vận hành | Snapshot tháng có v1/v2, báo cáo theo khách/site/tuần; live vẫn tính từ nguồn hiện hành, có ca đạt/trễ/thiếu mốc và FTFR chưa đủ thời gian |
| M08 tài chính | Dự toán chờ/duyệt/từ chối, vật tư/công và giá vốn, thiếu giá vốn, phí chưa lập hóa đơn; hóa đơn nháp/ghi sổ/hủy; thu đủ/một phần/chưa thu và công nợ |

Số WO/visit/finding/charge/invoice/payment/event được sinh từ các luồng, không
ấn định bằng các bản ghi rời. Manifest sau seed ghi số lượng thực và các ID.
Tiền/định mức/model/ngưỡng đo chỉ minh họa, không phải chính sách giá/thuế hoặc
hướng dẫn vận hành máy thật. Seed không gọi Bedrock/model và không gửi email.

## Chạy lại seed và kiểm dữ liệu

[Khởi động Bench](../../README.md#chay-bench-hang-ngay) trước. Mở terminal Ubuntu
thứ hai khi MariaDB/Redis đang hoạt động:

```bash
cd /home/viettrung1404/frappe-bench
export PATH="$HOME/.local/bin:$PATH"
bench --site shd.localhost backup --with-files --compress
bench --site shd.localhost execute smart_helpdesk.operations_demo.seed
bench --site shd.localhost execute smart_helpdesk.operations_demo.validate
```

Seeder yêu cầu Administrator, chỉ cho `shd.localhost` hoặc `shd-test.*` bật
`allow_tests`. Lệnh seed **không tự xóa** và không drop/reinstall site; không
cần chạy nó mỗi lần mở Bench. Batch giữ ngày và số lượng cố định. SHD có
command receipts; native vouchers có checkpoint cùng transaction. Chạy lại
không cộng tồn, thu tiền lần hai, tạo trùng hoặc đặt lại ca/mật khẩu đã demo.
Nếu gián đoạn, chạy lại cùng lệnh để tiếp tục, không đổi ngày/batch bằng tay.

`validate` chỉ đọc: đối chiếu trạng thái, liên kết, booking, native invoice/
payment/GL/stock, nguồn KPI và quyền khách. Các kiểm về trạng thái ban đầu có
thể thay đổi sau khi người trình diễn thao tác; không reset ca để biến chúng
thành PASS. `verify_rerun` dành cho site thử, không chạy trên main để giả UAT.

Hồ sơ tiền được backend hỗ trợ là VND, Currency Precision **0**, Banker's
Rounding, Sales Invoice Item `rate`/`qty` precision **6** và format VND không
có phần lẻ. Đợt thay dữ liệu này chỉ được phép đổi các thiết lập tiền đó; giữ
cấu hình AI/tài khoản khác. Nếu seed trên môi trường khác báo
`MONEY_PROFILE_UNAVAILABLE`, cấu hình đúng profile đã duyệt, không bỏ guard.
Invoice demo không thuế, `update_stock=0`: vật tư đã xuất qua Stock Entry nên
hóa đơn không xuất kho thêm lần nữa.

## Mở màn hình và lấy tài khoản

- [M02 Tiếp nhận và SLA](http://shd.localhost:8000/desk/shd-intake).
- [M03 Điều phối và tác nghiệp](http://shd.localhost:8000/desk/shd-dispatch).
- [M04 Thiết bị và PM](http://shd.localhost:8000/desk/shd-maintenance).
- [M08 KPI và tài chính](http://shd.localhost:8000/desk/shd-kpi).

Administrator tiếp tục dùng mật khẩu hiện có. Các user mới có dạng
`demo.ops.manager@example.invalid`, `demo.ops.dispatch.1@example.invalid`,
`demo.ops.accounting@example.invalid`, `demo.ops.tech.01@example.invalid` và
`demo.ops.customer.01@example.invalid`. Mỗi user mới có mật khẩu ngẫu nhiên
riêng, được lưu **ngoài Git, trong private files**. Mở bằng PowerShell trên
máy đang chạy WSL:

```powershell
notepad "\\wsl.localhost\Ubuntu\home\viettrung1404\frappe-bench\sites\shd.localhost\private\files\operations_demo_v2_logins.json"
```

Không đăng file này lên Git, chép vào thư mục public hoặc chụp ảnh trường mật
khẩu. Khách có scope theo khách/site và authority Accept/Approve Cost; KTV chỉ
thao tác WO được giao; kế toán có grant đọc nguồn vật tư để đối soát giá vốn.

## Các câu chuyện để demo

Manifest `sites/shd.localhost/private/files/operations_demo_v2.json` có mục
`examples` trỏ tới ID thực. Dùng tìm kiếm hoặc Mở hồ sơ nguồn, không cần nhớ ID.

| Câu chuyện | Khóa trong examples | Mục tiêu trình diễn |
|---|---|---|
| Tiếp nhận / phân loại | `received`, `ready`, `unacknowledged` | Chọn máy/site, hợp đồng/owner, hạn và phản hồi khách |
| Điều phối | `planned`, `assigned` | Chọn người/kỹ năng/slot, precheck; thiếu vật tư vẫn bị chặn |
| KTV đang làm | `in_progress` | Lượt Started còn mở, vật tư/bằng chứng, kết thúc lượt/công/thử máy |
| Nhiều lượt / tái phát | `multi_visit`, `callback` | Giữ Visit cũ, ca gốc và quyết định callback; FTFR không đồng nhất với đã khôi phục |
| Chờ / dự toán | `waiting_material`, `waiting_customer`, `awaiting_approval`, `rejected_estimate` | Lý do/ETA/owner, duyệt đúng nội dung; chờ không tự dừng SLA |
| Chờ khách nghiệm thu | `restored`, `accepted` | KTV không tự nghiệm thu; chỉ đóng yêu cầu khi đủ facts và không còn chờ |
| Checklist PM đang mở | `pm_in_progress` | Chưa đánh giá; nhập số đo, 0 khác trống, Abnormal phải có finding |
| Lịch PM | `pm_scheduled`, `pm_postponed`, `pm_completed_on_time`, `pm_completed_late`, `pm_draft_plan` | Hạn gốc/điều chỉnh và version; tạo plan Draft không tự kích hoạt |
| Bất thường | `finding_open`, `finding_monitor`, `finding_repair`, `finding_no_fault` | Phân loại, owner/hạn, liên kết Incident/Repair WO; hoàn PM không tự đóng finding |
| Hóa đơn / công nợ | `paid`, `partial`, `unpaid`, `draft`, `cancelled` | Native invoice và phiếu thu; số thu phân bổ khớp outstanding; nháp/hủy không tính doanh thu |
| Giá vốn / ghi nhận muộn | `unpriced`, `unbilled`, `goodwill`, `late_finance` | Thiếu giá vốn phải báo thiếu, phí chưa lập hóa đơn, hỗ trợ khách và revision mới |

**Demo tài chính M08:** mặc định là live vận hành. Mở **Tùy chỉnh kỳ / chọn
bản lưu**, chọn bản tháng hiện tại **Bản 2**, rồi chọn **Tài chính**. Xem doanh
thu đã ghi sổ, vật tư/nhân công, dữ liệu thiếu giá vốn, hóa đơn nháp/hủy và thu
ngân/công nợ. Bấm Chi tiết nguồn để mở WO, invoice và chứng từ liên quan.
Không gọi tổng tiền dự toán hay hóa đơn nháp là doanh thu đã thực hiện.

Trong `periods`, mỗi tháng có `v1` và `v2`. V1 được chốt trước khi ghi nhận
phân loại callback và một nhóm chứng từ tài chính; v2 sau cập nhật. Chọn lại v1
và làm mới vẫn giữ metrics/as_of; delta cùng kỳ không phải tăng trưởng tháng.
Các thời điểm nhận ca/visit/PM có thể là lịch sử qua command hỗ trợ; thời điểm
import, approval và recorded_at giữ thời gian máy chủ thực, không được giả lùi.

## Thay dữ liệu cũ và bảo toàn

Đợt thay theo OI-D05 được thực hiện bằng bản sao staging: HTTP được chặn trong
lúc chuẩn bị, scheduler tắt, cleanup native có record; seed/validate/rerun trước
khi thay main. Trước chuyển phải backup mới đủ DB/config/public/private files
và đối chiếu tài khoản/role/auth/cấu hình. Không chạy `purge_staging` trên main;
helper có chặn cứng site. Không dùng `reinstall` hoặc runner dựng lại site để
chạy demo hằng ngày. Backup/credentials/log chi tiết giữ riêng, không vào Git.

Các bản backup của đợt thay nằm trong
`sites/shd.localhost/private/operations_demo_backups/`, gồm bản trước chuẩn bị
và bản mới ngay trước chuyển. Audit và hash được dẫn từ tracker. Không đặt
thư mục con chứa backup trong `private/backups`: native cleanup của phiên
bản Bench hiện tại xử lý các mục trong đó như file; dùng thư mục lưu riêng
khi muốn gom một bộ DB/config/public/private thành nhóm.

Bộ v1 trước đây có 5 yêu cầu, 2 máy, 1 KTV và một snapshot; hàm
`smart_helpdesk.demo.seed` còn giữ để tương thích. Không chạy v1 để bổ sung vào
bộ mới nếu muốn demo sạch. Report/evidence cũ vẫn là lịch sử; số lượng hiện tại
và kết quả chuyển site được dẫn từ tracker.
