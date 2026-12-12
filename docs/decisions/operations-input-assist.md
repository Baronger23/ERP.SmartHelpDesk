# Quyết định giảm nhập liệu tác nghiệp

Status: Active | Scope: M02/M03/M04/M08 | Updated: 2026-12-12

## OI-D01 — Kế thừa ngữ cảnh, gợi ý có xác nhận

Selected — 11/12/2026. Người dùng giao cải thiện M04/M08 trước, tiếp M02/M03,
giữ dữ liệu và kiểm browser. Giữ Desk/custom app, các command, quyền, revision,
idempotency, mốc gốc và snapshot bất biến. Nguồn và mã kỹ thuật kế thừa từ hồ sơ;
gợi ý không có quyền ghi. Hợp đồng chỉ tự chọn khi duy nhất đủ scope/hiệu lực;
trùng coverage giữ lỗi hiện có. Điều phối xác nhận người/lịch; KTV xác nhận số
đo, kết quả và giờ công; nghiệm thu vẫn đúng authority.

Checklist bắt đầu chưa đánh giá; đơn vị theo template kỳ đã sinh; số đo ngoài
ngưỡng gợi ý Abnormal, không tạo finding hay hoàn PM tự động. KPI mở live theo kỳ
hiện tại, bản chốt truy cập rõ ràng và không bị tính lại khi refresh. Giờ lượt
chỉ là gợi ý công chưa phân loại; không suy mọi thời gian là giờ tính phí.

Không chọn tự gán KTV, tự đạt checklist hoặc tự nghiệm thu vì thiếu xác nhận
nghiệp vụ. Xem lại khi có chính sách năng lực, giờ công/tính phí và cảm biến đã
được phê duyệt. Kiểm theo [nghiệm thu](../delivery/operations-input-assist/acceptance.md).

## OI-D02 — Bật tự động hóa có mốc bắt đầu

Selected — 11/12/2026, cùng ủy quyền. Job PM/KPI có sẵn được giữ tương thích;
cấu hình mới bổ sung mốc bắt đầu, horizon PM có giới hạn và dry-run. Kích hoạt
site chính từ ngày kế tiếp, không sinh bù PM trước mốc và không tạo revision cho
kỳ báo cáo cũ. Danh tính dịch vụ riêng có grant theo từng site hiện hành; không
dùng Administrator, không mở rộng quyền người dùng hiện có. Scheduler/worker
hiện hành được tái sử dụng; không khởi động lại dịch vụ người dùng.

Giữ mọi chứng từ, snapshot, dữ liệu kho/kế toán trước đó bằng fingerprint trước/
sau. Chỉ thêm cấu hình/danh tính phục vụ job; kỳ phát sinh sau mốc là dữ liệu mới
có command/event nguồn. Nơi chưa cấu hình tiếp tục hiện đúng trạng thái chưa bật.
Không chọn catch-up toàn lịch sử vì có thể tạo hàng loạt công việc ngoài ý muốn.

## OI-D03 — Tổ chức UI theo công việc và tên nghiệp vụ

Selected — 11/12/2026 theo yêu cầu triển khai sau bản phân tích. Người dùng yêu cầu phân tích từng module/tab/form M02,
M03, M04, M08 vì rối, nhiều ID và thông tin. Bản phân tích ban đầu đã được
ủy quyền triển khai; bố cục chia đôi sau đó được OI-D04 thay thế. Phân tích duy trì ở
[thiết kế UI/UX](../design/operations-ui-ux.md); evidence chỉ đọc trong tracker.

Đề xuất tên/ngữ cảnh làm nhận diện chính, ID có thể mở/copy trong nguồn; phân
tầng thông tin và form theo tác vụ/trạng thái, dùng chung component trong app.
Giữ command, khóa dữ liệu, quyền, native secondary lists và mọi năng lực theo
bảng form của thiết kế. Phần nền label trước, sau đó M04 → M08 → M02 → M03.

Lý do: đổi màu/ẩn cột đơn thuần không giải quyết việc chọn đúng bản ghi hoặc
nhiều form cùng mở; viết lại toàn bộ frontend/backend làm tăng phạm vi và rủi
ro mất nghiệp vụ. Phương án theo ngữ cảnh cần thêm thao tác mở chi tiết cho
thông tin ít dùng; cảnh báo SLA/vật tư/bất thường/quyền và dữ liệu mẫu số vẫn
phải thấy tại nơi quyết định. Không thay trạng thái Draft thành đã phê duyệt.

Tác động: bổ sung label trong query đúng scope, bố cục/form/format thời
gian; không rename/migrate lịch sử, không nới quyền hoặc đổi công thức KPI.
Cổng kiểm UX-ID/NAV/FORM/WRITE/PM/KPI/ACCESS/DATA ở thiết kế; kết quả thực
tách theo lớp trong tracker, không suy đầy đủ từ một lượt browser.
Xem lại phương án nếu thử với vai trò thực cho thấy khó tìm chức năng, mobile
quá nhiều bước hoặc cần dữ liệu nhận diện chưa được phép đọc.

## OI-D04 — Một vùng làm việc, mở chi tiết theo nhu cầu

Selected — 11/12/2026, người dùng phản hồi màn chia đôi vẫn quá nhiều cụm,
yêu cầu tự thiết kế trước, bỏ chi tiết thừa và sửa các nút M02 không hoạt động.
Thay bố cục chia đôi ở OI-D03 bằng danh sách toàn chiều rộng → chi tiết toàn
chiều rộng có Quay lại; không tự mở record đầu. M03 lịch/danh sách là hai
chế độ, inspector không hiện cùng mọi khối. M08 bỏ nội dung giải thích/nút lặp
ở tổng quan; ngoại lệ và tử/mẫu vẫn thấy. Thiết kế cụ thể tại
[UI/UX](../design/operations-ui-ux.md).

Không chọn thu nhỏ chữ hoặc thêm nhiều accordion trên hai cột vì vẫn gây rối.
Đánh đổi là thêm một bước mở chi tiết, bù bằng giữ bộ lọc/trang khi quay lại.
Không bỏ capability, scope, native lists, command hoặc nguồn audit. Nút chỉ
hiện khi có ngữ cảnh/quyền phù hợp; mở form phải trả Promise và báo lỗi rõ,
không nuốt trạng thái chưa tải hoặc command không còn hợp lệ. Kiểm trực tiếp
từng nhóm nút M02 bằng dataset synthetic; không sửa main data để biến PASS.

## OI-D05 — Bộ demo liên kết đủ nghiệp vụ và tài chính

Selected — 12/12/2026. Người dùng chọn 10 khách, 20 địa điểm, 60 máy, 16 KTV,
400 yêu cầu, 240 kỳ PM và sáu tháng lịch sử; bổ sung đầy đủ tài chính M08.
Người dùng yêu cầu **thay dữ liệu nghiệp vụ/demo trên `shd.localhost`**, giữ
tài khoản/mật khẩu và cấu hình hệ thống/AI. Đây là ủy quyền thay dữ liệu cho
đợt này, không thay lịch sử bằng chứng bảo toàn ở OI-D01–04.

Dựng trên bản sao staging trước: sao lưu DB/config/public/private files, dùng
Transaction Deletion Record native để dọn nghiệp vụ trên staging, giữ Company,
Account, User/role/credential và cấu hình. Chỉ phục hồi bộ staging đã kiểm vào
site chính sau sao lưu mới tại thời điểm chuyển và maintenance gate. Không
dùng runner dựng lại main, không thay source Frappe/ERPNext hoặc xóa backup cũ.

Seed thường là **bổ sung và chạy lại an toàn**, không tự xóa: khóa batch/ngày
cố định, SHD qua command receipt; tồn/hóa đơn/phiếu thu qua native controller
và checkpoint cùng transaction. Chạy lại không đặt lại mật khẩu hay đưa ca đã
demo về trạng thái đầu. Các user mới dùng danh tính giả, mật khẩu ngẫu nhiên
trong file private; không gửi email, không gọi AI/model khi seed.

Lịch sử gồm đạt/trễ SLA, nhiều lượt, tái phát; ca hiện hành có điểm tiếp tục
thao tác. PM gồm hạn gốc/hoãn, checklist/số 0, finding độc lập và việc sửa liên
kết. Tài chính có dự toán được duyệt/chờ/từ chối, giá vốn, chưa có giá vốn, hóa
đơn nháp/ghi sổ/hủy và thu đủ/một phần/chưa thu. Snapshot lấy journal/native
sources, có v1/v2; không gán trực tiếp tỷ lệ hoặc giả thời điểm recorded_at.

Native preflight phát hiện Currency Precision trống. Người dùng đã cho phép
riêng hồ sơ tiền VND cần thiết: precision tiền 0, giữ Banker's Rounding, rate/
qty Sales Invoice Item 6, dùng number format VND không có số lẻ. Các cấu hình
khác phải đối chiếu giữ nguyên. Thuế theo profile demo hiện có, không suy là
chính sách thuế thật. Hướng dẫn duy trì ở [demo local](../implementation/demo_local.md).

Không chọn nhân bản bản ghi bằng SQL hoặc sửa audit để dựng KPI đẹp vì không
chứng minh được chuỗi nguồn/quyền/sổ kho/kế toán. Không giữ data cũ trộn trong
demo mới vì người dùng đã chọn thay; giữ bản sao lưu thay vì mất lịch sử.
Các cổng số lượng, liên kết, ledger, quyền, rerun, bảo toàn cấu hình và browser
ở acceptance; trạng thái thực tế chỉ ở tracker/evidence.

## OI-D06 — Chi tiết theo mục đích, hành động theo trạng thái

Selected — 12/12/2026. Sau lượt phân tích, người dùng đã giao triển khai theo
thứ tự lịch sử máy/số đếm → chi tiết M03 → PM/bất thường, giữ dữ liệu và kiểm
trên Edge. Người dùng yêu cầu phân tích lại màn chi tiết M03/M04,
đặc biệt lịch sử công việc từng máy; nhìn vào biết việc tiếp theo và nơi tra
cứu thông tin. Bố cục và bản đồ khả năng ở
[thiết kế UI/UX](../design/operations-ui-ux.md); kết quả thực thi ở tracker.

Đề xuất một chi tiết công việc dùng chung; lịch sử ưu tiên kết quả/lượt,
hành động ghi chỉ mở theo capability và ngữ cảnh. Bỏ hàng nút workspace lặp
trên mỗi dòng, form disabled không cần thiết và ngữ cảnh nhắc lại; giữ chức
năng ở điểm vào phù hợp. Tách Đang xử lý/Chờ nghiệm thu/Đã nghiệm thu thay
vì gọi mọi WO chưa Closed/Cancelled là đang mở. Không sửa trạng thái/KPI để
làm số đếm nhỏ đi; Customer accepted còn công có thể vẫn có tác vụ bổ sung.

Không chọn thêm accordion cho mọi thẻ vì chỉ che bớt nội dung, chưa giải quyết
đường đi và việc cần làm tiếp. Không xóa command, native source, audit, quyền,
giờ công, nhiều lượt hoặc finding còn mở. Các nhãn/số/ngày mới phải có nguồn
và giữ tương thích API cũ. Trạng thái thực hiện và giới hạn Edge ở tracker.

Triển khai bằng projection đọc `work_details.get_work_order_detail` v1.1 và
trường/bộ lọc bổ sung trên equipment profile v1.0, không đổi schema/command.
`open_work_orders` cũ giữ nguyên; UI dùng active/awaiting/history. Lịch sử
sắp theo mốc nghiệm thu/khôi phục/lượt/kế hoạch, không theo import. Private
evidence giữ ranh giới staff của API cũ; tên người/vật tư chỉ resolve từ
parent đã được phép đọc. Tiếp tục kiểm quyền/authority/revision/ledger native.

PM giữ kết quả đang nhập khi ghi một nghiệp vụ liên quan của cùng kỳ; chưa
có lưu nháp server. Trong lúc gửi và tải trạng thái mới, workspace chặn tương
tác để không mất input hoặc bỏ qua lượt bấm. B05 fixture dùng hợp đồng đã
có thay vì tạo coverage trùng; ca catch-up tách horizon/cutover trong context
test và khôi phục ngay. Không nới guard entitlement hay sửa cấu hình main.

Kiểm tra Edge phát hiện cần đặt lại đầy đủ nhóm lọc khi chọn máy, đọc lại số
đếm khi quay về hồ sơ và giữ focus trên nút mục mới sau render. Các điểm này
được sửa ở lớp trình bày, không thay dữ liệu để làm khớp số. Scope checklist
PM tự sinh dùng mô tả nghiệp vụ ở tóm tắt; giá trị gốc vẫn xem được trong
Hồ sơ/Thông tin nguồn. Khi mở form, ẩn điểm mở trùng với thao tác đang nhập.
