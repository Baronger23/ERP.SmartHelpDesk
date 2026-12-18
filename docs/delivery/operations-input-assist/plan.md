# Kế hoạch giảm nhập liệu M02/M03/M04/M08

Status: Active | Scope: M02/M03/M04/M08 | Updated: 2026-12-12

Theo [OI-D01/02](../../decisions/operations-input-assist.md), trạng thái duy trì
ở [tracker](../README.md), không thay bộ nghiệm thu nghiệp vụ module.

1. M04: kế hoạch/tên máy/ngày kế tiếp thay số kỳ; checklist chưa đánh giá, đơn vị
   cố định, gợi ý ngưỡng; bổ sung mốc bắt đầu và preview job, giữ command cũ.
2. M08: live mặc định; hôm nay/tuần/tháng; ngày có picker; bản chốt hiển thị thời
   điểm dữ liệu và nhãn lịch sử; tự động hằng ngày bắt đầu sau cutover.
3. M02: chọn máy trước kế thừa site/scope; triage gợi ý hợp đồng/owner theo quyền;
   nguồn WO đưa vào chi tiết nâng cao. Giữ mốc báo/nhận và lý do phân loại.
4. M03: gợi ý người/slot bằng roster/booking/material hiện có; điều phối xác
   nhận và server tái kiểm. Mốc thực tế lấy lúc bấm; giờ công đề xuất từ thời
   lượng còn lại, giờ tính phí vẫn cần căn cứ/xác nhận.
5. Site thử mới `shd-test.operations-1211.localhost:8008`, dữ liệu synthetic;
   native/HTTP và Edge theo bước/ảnh. Site `shd.localhost:8000` chỉ đọc và so
   fingerprint, ngoài thay đổi cấu hình/danh tính automation theo OI-D02.
6. Cập nhật contract module, acceptance, tracker và docs checker. Không reset
   site cũ, sửa core, commit/push/merge hoặc bỏ diff portal đang có.

## Triển khai UI/UX bổ sung

Theo [OI-D03/04](../../decisions/operations-input-assist.md), triển khai U0–U4
trong [thiết kế UI/UX](../../design/operations-ui-ux.md), giữ thứ tự nền label
→ M04 → M08 → M02 → M03. Phản hồi tiếp theo đã thay hai cột bằng danh sách
→ màn chi tiết riêng có Quay lại, không tự mở record đầu; M08 tổng quan chỉ
bốn chỉ số, nguồn/tài chính/lịch sử có chế độ riêng. Giữ các chức năng trong
inventory form, native secondary lists và command hiện có.

Nhãn chỉ là lớp đọc theo quyền (`presentation.labels/record_query/search`),
ID gốc tiếp tục dùng cho validation/payload. Form số đo, kết quả chuyến và
bản chốt cần xác nhận thực tế, không điền sẵn kết quả mẫu. Kiểm ghi trên site
mới `shd-test.operations-ui-1211.localhost:8010`; main chỉ đọc và đối chiếu
fingerprint. Không chạy lại fixture đã hoàn tất để bổ sung ảnh hoặc reset site.
Trạng thái hiện hành và các giới hạn bằng chứng ở tracker/acceptance.

## Bộ dữ liệu demo theo OI-D05

1. Dựng catalog và seed bổ sung có batch/ngày cố định, receipts và checkpoint
   native; chỉ dùng dữ liệu giả, không gửi email hoặc gọi model.
2. Bản thu nhỏ kiểm hết nhánh và đối chiếu độc lập; chạy lại so hash các bảng
   nghiệp vụ/native và credential. Giữ lỗi setup/trong phát triển làm bằng chứng.
3. Clone site chính sang staging có scheduler tắt và HTTP maintenance. Dọn dữ
   liệu nghiệp vụ bằng cơ chế native, giữ tài khoản/roles/config; áp đúng ngoại
   lệ tiền VND đã được người dùng cho phép. Không dọn trực tiếp main bằng helper.
4. Nạp bản đầy đủ, đối chiếu số lượng/quyền, SLA/PM, invoice/payment/GL/stock,
   snapshot bất biến và UI M02/M03/M04/M08 qua Edge. Không replay giao dịch đã
   hoàn tất để bổ sung ảnh; browser đọc các trạng thái vừa seed.
5. Trước chuyển: maintenance main, backup mới đủ DB/config/files, kiểm protected
   state không đổi từ nguồn; backup staging đã đạt rồi restore vào main, giữ
   site_config/kết nối hiện có. Clear cache, kiểm lại bảo toàn và dữ liệu thực,
   mở lại site/scheduler theo trạng thái đã ghi trước chuyển.
6. Cập nhật README/runbook/demo case map/tracker và evidence, chạy docs checker;
   giữ toàn bộ backup và site thử, chỉ dừng HTTP helper do tác vụ tạo.

## Triển khai chi tiết M03/M04 theo OI-D06

Người dùng đã giao thực hiện sau lượt phân tích 12/12. Các lý do,
wireframe và bản đồ giữ/chuyển/bỏ ở [thiết kế](../../design/operations-ui-ux.md).
Thứ tự thực hiện: lịch sử máy/số đếm → chi tiết công việc dùng chung →
Điều phối/Tác nghiệp/Nghiệm thu → kỳ PM/finding. Giữ dữ liệu seed hiện tại;
chỉ đọc main trong khảo sát. Các kiểm ghi dùng site synthetic riêng được nêu
trong lượt thực thi, không reset site đã dùng. Không gán Done cho các ca Edge còn thiếu ảnh hoặc chưa chạy. Kết nối
Edge đã khôi phục bằng bản MCP riêng; các luồng chính đã thực thi và giữ ảnh
thực, lỗi ban đầu cùng giới hạn trong run. Đối chiếu fingerprint main, chạy
native trên các clone riêng và HTTP/DOM có phiên đăng nhập thật. Không gán
HTTP-backed DOM thành browser/ảnh/layout acceptance. Kết quả ở tracker.

## Đồng bộ Home và module Desk — OI-D08

Theo yêu cầu 12/12, dùng site tổng hợp `shd-test.full-dev.localhost:8002`
đang có dữ liệu. Đọc controller và chụp baseline Home/M01/M02/M05/M10 bằng
tài khoản quản lý. Triển khai Home, hai Page M01/M10, API đọc theo permission
và CSS Desk chung, rồi cập nhật sidebar/Home legacy route bằng hook app.

Kiểm source count, cross-company, Page/tab permission, phân trang, sync lặp
và landing tương thích trước. Browser kiểm Home/M01–M10 ở desktop/mobile,
search/tabs/pagination/source/create-dialog và vai trò khác. Đối chiếu
fingerprint SHD/native trước/sau các lượt chỉ đọc; ghi kết quả thực theo
DS-01–DS-06 trong acceptance. Các test nghiệp vụ ghi/concurrency cần lượt
riêng khi thay đổi tương ứng tạo lý do kiểm lại. Design lint theo skill và
docs checker chạy trước bàn giao.

Lượt sửa sidebar M01 theo ảnh12/12: kiểm hình học label/link/hàng của cả mười
module, M03 đang chọn/M02 hover, viewport1440 và1024, deviceScaleFactor1.25.
Lưu ảnh site thật và số đo; không coi density emulation là browser zoom/touch.
Chỉ đổi CSS sidebar expanded và phiên bản asset, không cần giao dịch nghiệp vụ.

Khi pull PR #6 (`747a25a`), bảo toàn diff local và ghép `staff_home.py`
theo CP-D04 với Home Page của OI-D08. Áp helper role khách native, sync
navigation và restart riêng web `8002`. Kiểm Portal desktop/mobile chỉ đọc,
Home quản lý, landing/chat và fingerprint dữ liệu; không seed/replay giao
dịch. Kết quả thực được dẫn từ tracker và run riêng của lần pull.
