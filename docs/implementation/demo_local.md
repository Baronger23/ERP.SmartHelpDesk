# Dữ liệu demo và site kiểm thử local

## Site đầy đủ M01–M10, Portal và AI — 12/12/2026

Chính sách hiện hành [RW-D05](../decisions/role-workspaces.md): KTV thuần chỉ
vào `/tech`, không Ops/M05; xem vật tư/ghi tiêu hao/checklist ngay trong Công
việc được giao. Mật khẩu giữ nguyên. Ca QA mới `44h8n6i83s` còn giữ1 và đã
dùng1 bộ lọc; một chứng từ xuất kho hợp lệ, tồn vật tư giảm1. Không replay hoặc
sửa ca cũ. Menu/nguồn/API và native permissions được kiểm lại trong
[run chính sách](../evidence/runs/2026-12-12-permissions-policy-001/result.json).

Quyền demo đã được thu hẹp theo [RW-D04](../decisions/role-workspaces.md).
KTV chỉ có AIS Field Technician và Service/Inventory/Knowledge theo ca được
giao, xem vật tư và ghi tiêu hao; không giữ/chuyển/trả/kiểm kê kho hoặc xem giá
vốn. Thủ kho giữ Stock User, mua hàng giữ Purchase User; hai nhóm này không
có Accounts User. Mật khẩu cũ vẫn dùng được. Dữ liệu nghiệp vụ giữ nguyên;
grant và audit có thay đổi hợp lệ của đợt chuẩn hóa. Xem
[run kiểm quyền](../evidence/runs/2026-12-12-permissions-ui-audit-001/result.json).

Site mới `shd-test.full-dev.localhost` phục vụ tại
[Smart Helpdesk](http://localhost:8002/login). Source app dùng
workspace đã cập nhật `develop@747a25a` (PR #6 Portal), cùng các chỉnh sửa
Home/module local và ứng dụng ba khu vực trên nhánh `codex/role-workspaces`.
Bench thực tế nằm ở
`/home/frappe/frappe-bench` trong Ubuntu WSL. Quyết định phạm vi và quy mô ở
[OI-D07](../decisions/operations-input-assist.md), kết quả nạp và kiểm ở
[tracker](../delivery/README.md).

Portal tại [cổng khách hàng](http://localhost:8002/customer) có tổng
quan, yêu cầu, hợp đồng, thiết bị và hóa đơn/công nợ. Đã chuẩn hóa role khách
theo CP-D03, giữ nguyên mật khẩu. Theo [RW-D01–03](../decisions/role-workspaces.md),
khách vào `/customer`, KTV/Service Manager vào `/tech`, các AIS role vận hành
khác và Administrator vào `/ops`. Manager có liên kết đổi sang Ops; sidebar
chỉ hiện module được cấp quyền. Trang legacy chuyển đến route mới. Quyền
dữ liệu và native kế toán/kho vẫn bắt buộc; không seed lại để có giao diện.
Kết quả các lượt kiểm và giới hạn hiện hành ở [tracker](../delivery/README.md).

Asset mới cần `bench build --app smart_helpdesk`, clear-cache và restart riêng
web site8002 theo runbook. Đây là bước cập nhật code/assets, không migrate
schema hoặc reset dữ liệu. M10 có màn chọn AIS roles cho Administrator/native
System Manager; SHD Service Manager chỉ có quyền SHD không tự có User write.

Công ty `GlowUP (Demo)` có profile vận hành full trong sáu tháng, 10 khách,
20 địa điểm, 60 máy, 16 KTV, 400 yêu cầu và 240 kỳ PM. Chọn công ty này để xem
khối lượng lớn, lịch sử, KPI và tài chính. Công ty `SHD Demo` có các ca nhỏ để
đi qua toàn trình cùng những ca kho/mua/kiểm kê độc lập. Tài khoản theo vai
trò được đặt default company tương ứng.

Tổng sau nạp gồm 12 khách, 22 địa điểm, 62 máy, 17 KTV, 414 yêu cầu,
629 WO, 522 visit, 242 kỳ PM, 235 Sales Invoice, 168 Payment Entry và
70 hồ sơ tri thức. Có 62 generation Active cho nguồn công bố, một generation
Ready để thử công bố, sáu hồ sơ Draft và các nguồn hết hiệu lực/thu hồi.
44 tài khoản dùng để đăng nhập, hai tài khoản job riêng được cấp scope.

Tài khoản Administrator và các persona nằm trong tệp riêng của site. Mở
bằng PowerShell trên máy local.

```powershell
notepad "\\wsl.localhost\Ubuntu\home\frappe\frappe-bench\sites\shd-test.full-dev.localhost\private\files\full_demo_logins.json"
```

Các manifest cùng thư mục ghi ID thực và điểm tiếp tục. Chọn
`operations_demo_v2.json` cho ca vận hành, `shd_demo_v1.json` cho ca toàn trình,
`agent_demo.json` cho hai ca đề nghị AI, `full_demo_c_cases.json` cho kho/mua/
kiểm kê và `full_demo_knowledge.json` cho nguồn tri thức theo máy. File
`full_demo_manifest.json` ghi tổng số bản ghi và kết quả đối chiếu cuối cùng.

| Module hoặc màn hình | Dữ liệu và điểm bắt đầu |
|---|---|
| M01 — khách hàng/hợp đồng | Khách/site/máy, hợp đồng Active, quyền duyệt chi phí và nghiệm thu, ngày hiệu lực theo scope. Mở `/desk/shd-customers`. |
| M02 — tiếp nhận/SLA | Request Received/Ready/Active/Restored/Accepted/Closed, ca chờ vật tư/khách và các mốc SLA. Mở `/ops?module=M02`. |
| M03 — điều phối/tác nghiệp | WO Planned/Assigned/In progress/Technically complete/Customer accepted, nhiều visit, callback và giờ công. Điều phối `/ops?module=M03`, KTV `/tech?view=work`. |
| M04 — thiết bị/PM | Lịch sử 62 máy trên hai công ty, kỳ PM đúng hạn/trễ/hoãn, checklist đang mở, finding Open/Monitoring/Repair pending. Điều phối `/ops?module=M04`, KTV ghi checklist tại `/tech`. |
| M05 — kho | Tồn native, giữ hàng/tiêu hao, kho cách ly, ca bàn giao lên kho xe đã dùng một phần và trả thừa, phiếu giữ hết hạn, kiểm kê chênh lệch chờ quản lý duyệt. Mở `/desk/shd-materials`. |
| M06 — mua hàng | Demand mới, PO nháp chờ duyệt, PO đã duyệt chờ nhận, nhận thiếu/hàng lỗi, trả NCC và PO mua bù đã duyệt. Mở `/desk/shd-purchasing`. |
| M07 — chi phí/hóa đơn | Dự toán chờ/duyệt/từ chối, charge có nguồn công/vật tư, invoice nháp/ghi sổ/hủy, trả đủ/một phần/chưa trả, thiếu giá vốn. Mở `/desk/shd-finance`. |
| M08 — KPI | Live vận hành và snapshot v1/v2 trong sáu tháng, nguồn SLA/FTFR/PM và tài chính. Mở `/ops?module=M08`. |
| M09 — tri thức | Nguồn giả lập theo từng máy trong bộ full, bản nháp để công bố và lesson từ ca đã nghiệm thu. Mở `/desk/shd-knowledge-catalog` hoặc `/shd_knowledge`. |
| M10 — quyền/audit | Nhân sự có vai trò và grant, khách giới hạn theo site, Contact Authority, SHD Command/Event từ các giao dịch thật. Mở `/desk/shd-administration`. |
| Portal | Dùng user `demo.ops.customer.01@example.invalid` hoặc `demo.customer.a@example.invalid` tại `/customer`. Chọn ca chờ duyệt/nghiệm thu từ manifest cùng công ty. |
| AI US-41–48 | Các Request/WO/PM/KPI có nguồn, ca vật tư và demand chưa MR trong `agent_demo.json`, quản lý thứ hai để kiểm maker/checker. Mở `/shd_agent` bằng persona theo story. |

[Hướng dẫn UI từng bước](demo_giao_dien_tung_buoc.md) và
[hướng dẫn AI](huong_dan_chay_va_demo_ai_v3.md) giữ thao tác chi tiết. Thay host
trong các ví dụ bằng `http://localhost:8002`, dùng ID từ manifest site mới.
Dữ liệu này là đầu vào cho nghiệm thu. Mỗi lượt thao tác tiếp theo cần lưu
kết quả theo nguồn thực tế và giữ lịch sử đã tạo.

Web chạy trong tmux `shd-full-dev-web-8002`, worker ở `shd-full-dev-worker`
và realtime ở `shd-full-dev-realtime-9002`. Queue riêng dùng Redis 11002,
realtime dùng 9002, cache Bench dùng Redis 13000. Site tắt email gửi ra và
scheduler `shd-full-dev-scheduler` chỉ enqueue cho site này. Job PM/KPI có
tài khoản riêng và cutover 13/12/2026. Lượt daily sau cutover cần được kiểm
khi thực sự chạy. Script chuẩn bị, log và thông tin vận hành riêng nằm ở
`/home/frappe/.local/share/shd-full-demo-20261212` ngoài Git.

Sau khi WSL dừng, chạy lại bằng PowerShell.

```powershell
wsl -d Ubuntu -u root -- service mariadb start
wsl -d Ubuntu -- /home/frappe/frappe-bench/env/bin/python /home/frappe/.local/share/shd-full-demo-20261212/start.py
```

Helper `start.py` khởi động các process còn thiếu và dùng dữ liệu đã có.
Sau khi nạp xong một site mới và xác nhận các app đã hoàn tất setup, script
chuẩn bị gọi `frappe.desk.page.setup_wizard.setup_wizard.disable_future_access`,
commit và clear-cache. Kiểm `desktop:home_page` đã thành `workspace`. Chỉ đặt
`System Settings.setup_complete` và `Installed Application.is_setup_complete`
sẽ còn để mặc định `setup-wizard`, gây vòng tải lại khi mở `/desk`.
Lượt sửa và kiểm browser ở
[desk reload loop](../evidence/runs/2026-12-12-desk-reload-loop-001/result.json).

Source app dùng workspace chung nên khi đổi branch/code về sau cần đối
chiếu lại SHA đang phục vụ. Lượt seed đã phát hiện bộ kiểm v1 cộng phiếu giữ
của Demand vào `held_filter_quantity`. Bản sửa giới hạn truy vấn theo đúng
item/kho; kết quả kiểm trước/sau được giữ trong evidence của lượt nạp này.

## Bộ vận hành full trên site `shd.localhost`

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

- [Customer — gửi yêu cầu và nghiệm thu](http://shd.localhost:8000/customer).
- [Tech — công việc KTV và checklist](http://shd.localhost:8000/tech?view=work).
- [Ops M02 — tiếp nhận và SLA](http://shd.localhost:8000/ops?module=M02).
- [Ops M03 — điều phối](http://shd.localhost:8000/ops?module=M03).
- [Ops M04 — thiết bị và PM](http://shd.localhost:8000/ops?module=M04).
- [Ops M08 — KPI và tài chính](http://shd.localhost:8000/ops?module=M08).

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

<a id="quay-demo-m02-m03-m04-m08"></a>

## Kịch bản quay demo M02 → M03 → M04 → M08 từ A đến Z

Kịch bản hiện hành dành cho **ba trang ứng dụng mới**, video khoảng
**20–25 phút**. Trang thứ tư là `/login` dùng chung. Quay một ca sửa mới từ
khách gửi yêu cầu, rồi một kỳ PM và báo cáo; giữ rõ vai trò và mã ca xuyên suốt.

| Vai trò / màn hình | Route dùng khi quay | Nút hoặc đường vào chính |
|---|---|---|
| Khách | `/customer` | `+ Gửi yêu cầu`, `Yêu cầu dịch vụ`, `Nghiệm thu công việc` |
| Điều phối M02 | `/ops?module=M02` | `M02 Tiếp nhận & SLA`, mở dòng → `Phân loại`, `Thao tác khác` |
| Điều phối M03 | `/ops?module=M03` | `Lịch điều phối` → dòng công việc → `Phân công` |
| KTV sửa/PM | `/tech?view=work` | `Công việc` → `Chi tiết công việc` → `Ghi nhận thực hiện` → chọn `Thao tác` → `Ghi nhận` |
| Thiết bị/PM | `/ops?module=M04` | `Hồ sơ thiết bị`, `Kỳ bảo trì & bất thường` |
| KPI | `/ops?module=M08` | `Tổng quan`, `Tài chính`, `Bản đã lưu`, `Chi tiết nguồn` |

**Đối chiếu ngày 12/12/2026:** đã kết nối Edge đang mở, xem ba tab tại
`http://shd.localhost:8000` bằng phiên khách/Nguyễn Minh Khôi/điều phối có sẵn;
mở form và các màn M02/M03/M04/M08 ở nền, không gửi lệnh nghiệp vụ. Có
[ảnh đối chiếu](../evidence/runs/2026-12-12-demo-three-workspaces-guide-001/screenshots/)
và [phạm vi quan sát](../evidence/runs/2026-12-12-demo-three-workspaces-guide-001/result.json).
PM ghi mới, nghiệm thu, quyền quản lý và tài chính được đối chiếu thêm từ
controller/contract; chưa chạy lại toàn trình ghi bằng mọi vai trò. Các mã mẫu
thuộc bộ demo hiện có; ca mới lấy mã sau khi bạn thực hiện, không sao chép mã cũ.

### A. Chuẩn bị trước khi bật ghi hình

1. Mở `http://shd.localhost:8000/customer`, `/tech` và `/ops`. Nếu trang hoạt
   động, dùng phiên Bench đang chạy. Các link trong kịch bản dùng host này;
   nếu đang dùng site `localhost:8002`, đổi host đồng loạt và lấy tài khoản/
   manifest của chính site đó, không trộn ID giữa hai site.
   Nếu chưa chạy, làm theo [Chạy Bench hằng ngày](../../README.md#chay-bench-hang-ngay).
   Không cần seed lại để quay; không dùng runner dựng lại site.
2. Mở file tài khoản private bằng lệnh ở phần trên, chuẩn bị các email sau.
   Không đưa cửa sổ chứa mật khẩu vào khung hình.

   | Vai trò | Email | Phần quay |
   |---|---|---|
   | Điều phối | `demo.ops.dispatch.1@example.invalid` | `/ops`: M02, giao việc M03, tạo plan/kỳ và phân loại finding M04 |
   | KTV | `demo.ops.tech.01@example.invalid` hoặc đúng người được phân công | `/tech`: bắt đầu/kết thúc lượt, thử máy, checklist; KTV thuần không vào Ops |
   | Khách An Phúc | `demo.ops.customer.01@example.invalid` | `/customer`: gửi yêu cầu và nghiệm thu |
   | Quản lý | `demo.ops.manager@example.invalid` | Mặc định có thể vào `/tech`; bấm `Chuyển sang vận hành` để kích hoạt plan/xem KPI ở `/ops` |
   | Kế toán | `demo.ops.accounting@example.invalid` | `/ops`: đối chiếu tài chính nếu tách riêng vai trò quản lý |

3. Dùng Edge đang mở. Giữ lại các tab Customer/Tech/Ops đã được chuẩn bị đúng
   tài khoản; không đăng xuất các phiên đó chỉ để tập lại. Nếu dùng cùng một
   profile/phiên, các tab dùng chung đăng nhập: đổi tài khoản tuần tự và kiểm
   tên hiển thị mỗi lần. Việc mở ba tab không tự tạo ba phiên độc lập.
4. Chuẩn bị ghi hình 1920×1080 nếu màn hình hỗ trợ, 30 fps, zoom trình duyệt
   khoảng 100%. Thử mic 10 giây, nghe lại, tắt thông báo cá nhân. Để con trỏ
   dừng một nhịp trước nút quan trọng và giữ kết quả 2–3 giây sau khi lưu.
5. Tập với một tiền tố riêng, ví dụ `TAP-1212-01`. Khi quay chính thức, tạo
   Request và plan mới tên `QUAY-1212-01`. Lần quay khác đổi hậu tố; không sửa
   ngược ca đã hoàn thành hoặc chạy seed để khôi phục trạng thái trước quay.
6. Chuẩn bị một giấy nhắc: Request → Incident → WO → Visit; Plan → kỳ PM →
   finding → Incident sửa. Ghi các mã ngay sau khi tạo; tên trên video nên đọc
   theo nghiệp vụ, chỉ dùng mã để chứng minh các phần nối cùng hồ sơ.

**Bối cảnh thống nhất cho ca mới:** Company `GlowUP (Demo)`, khách
`Bao bì An Phúc (Demo)`, site `Nhà máy sản xuất An Phúc`, máy `MNK-01-01`,
model `MP Air-45`, serial `MP-2026-00001`. Hợp đồng Active là
`Dịch vụ Ưu tiên — Nhà máy sản xuất An Phúc` (ID `a4gaai1n3g`). Bản được
đối chiếu có SLA phản hồi **30 phút**, khôi phục **240 phút**, tính từ lúc
nhận, lịch 24×7, `No pause`, cửa sổ callback **72 giờ**. Các số này thuộc
hợp đồng mẫu này; khi chọn hợp đồng khác phải đọc đúng policy của nó.

Ca chính là **kiểm tra, vệ sinh và điều chỉnh**, không thay phụ tùng và
không lập dự toán riêng. Như vậy video tập trung bốn module đang trình bày.
Nếu tự chọn ca có dự toán/vật tư, phải hoàn thành các điều kiện M07/M05 tương
ứng trước khi giao việc hoặc bắt đầu; không bỏ điều kiện để quay tiếp.

### B. Mở đầu video — khoảng 30 giây

Mở trang Smart HelpDesk, giới thiệu bốn module và câu chuyện chung:

> “Em trình bày chuỗi vận hành dịch vụ bảo trì: tiếp nhận yêu cầu và theo dõi
> SLA ở M02; giao việc và ghi nhận kết quả ở M03; quản lý hồ sơ máy, bảo trì
> định kỳ và bất thường ở M04; cuối cùng đối chiếu chất lượng dịch vụ và
> tài chính ở M08. Toàn bộ dữ liệu trong phần trình diễn là giả lập.”

### C. Customer → Ops M02 — báo sự cố, phản hồi và tạo việc, khoảng 4–5 phút

**Khách:** mở `/customer` → **+ Gửi yêu cầu** (hoặc `/customer#new`). Chọn
**Địa điểm = Nhà máy sản xuất An Phúc**, sau đó chọn **Thiết bị = MNK-01-01 ·
MP Air-45**. Không chọn máy đầu danh sách theo mặc định: Xưởng phụ trợ An Phúc
có máy BT/BOM, khác máy nén của câu chuyện này. Nhập **Nội dung yêu cầu**
`QUAY-1212-01 — Áp suất đường khí giảm khi chạy đủ tải`, trong giới hạn
**140 ký tự** đang hiển thị. Bấm **Gửi yêu cầu →**. Giữ trang chi tiết kết quả,
ghi **Mã yêu cầu**; khách không nhập các mốc thời gian trong form mới này.

**Điều phối:** mở `/ops` → sidebar **M02 Tiếp nhận & SLA**. Chọn **Đang mở**,
**Tiếp nhận = Mới tiếp nhận — chưa phân loại**, **Tình trạng SLA = Tất cả ca
đang mở**, có thể chọn **Sắp xếp = Mới tạo nhất**, nhập mã ở **Tìm yêu cầu**.
Đợi danh sách cập nhật rồi bấm dòng mới. Hai bộ lọc kết hợp với nhau; bộ lọc
trễ hạn cũ có thể che mất ca mới chưa có SLA. Chưa có hạn không phải trong hạn.

Trong chi tiết có một nút ưu tiên; các lệnh còn lại nằm trong **Thao tác khác
của hồ sơ**. Menu **Thao tác khác** ở đầu trang là menu chung, khác menu này.

| Bước / thao tác | Nội dung nhập hoặc điều cần chỉ | Kết quả cần giữ trong khung hình |
|---|---|---|
| 1. Kiểm yêu cầu khách vừa gửi | Đúng mã, máy MNK-01-01, site và nội dung. Không bấm Tiếp nhận yêu cầu để nhập lần hai. | Request Mới tiếp nhận, chưa có SLA trước phân loại. |
| 2. Phân loại → form Phân loại và xác nhận quyền lợi | Mức ưu tiên **Cao**; Lý do / căn cứ “Ảnh hưởng áp suất dây chuyền chính”; Người chịu trách nhiệm điều phối; Phiên bản hợp đồng An Phúc đang gợi ý. Không chọn sự cố cũ trong mục tùy chọn. Bấm **Ghi nhận**. | Có Incident, quyền lợi/Entitlement và hai hạn SLA. Xem Tiến trình yêu cầu / Thông tin nguồn khi cần đối chiếu ID. |
| 3. Phản hồi khách, hoặc Thao tác khác → Phản hồi khách | “Đã tiếp nhận; đang bố trí KTV kiểm tra máy nén khí.” Giữ thời điểm thực tế được gợi ý → **Ghi nhận**. | Có mốc phản hồi và kết quả nghĩa vụ phản hồi. |
| 4. Thao tác khác → Ghi nhận chờ | “Chờ khách bàn giao cửa sổ dừng máy”; owner điều phối; ETA hợp lý, ví dụ sau 15 phút → **Ghi nhận**. | Có lý do, owner, ETA và khoảng chờ. Hai hạn SLA không đổi với No pause. |
| 5. Kết thúc chờ | Sau khi mô tả khách đã cho phép tiếp cận máy, bấm Kết thúc chờ trên khoảng chờ đó. | Khoảng chờ đã kết thúc, ca tiếp tục xử lý. |
| 6. Tạo gói công việc, hoặc Thao tác khác → Tạo gói công việc | Nhập **Phạm vi công việc** “Kiểm tra, vệ sinh và điều chỉnh cụm lọc/điều áp; thử máy sau xử lý”. Nguồn được kế thừa; trong **Tùy chọn gói công việc** giữ gói MAIN và Bắt buộc để khôi phục → **Ghi nhận**. | WO Planned/Chờ phân công; chuyển sang điều phối M03. Lưu mã WO, không tạo lại nếu đã có kết quả. |

Lời thuyết minh:

> “M02 tách lúc khách báo, lúc tiếp nhận và lúc nhập hệ thống. Sau phân loại,
> hệ thống áp đúng hợp đồng để tính hạn phản hồi và hạn khôi phục. Việc ghi
> chờ giúp thấy nguyên nhân chậm, người chịu trách nhiệm và ETA. Với hợp đồng
> No pause này, thời gian chờ vẫn tính SLA. Gói công việc vừa tạo sẽ được
> điều phối sang kỹ thuật viên ở M03.”

Không cần đợi 30 phút để quay cảnh quá hạn: có thể mở bộ lọc Trễ phản hồi /
Trễ khôi phục và một hồ sơ có sẵn, giới thiệu rõ đó là **ca mẫu khác**.
Sau đó quay lại đúng Request mới trước khi chuyển M03.

### D. M03 — giao việc, thực hiện và nghiệm thu, khoảng 5–6 phút

1. **Điều phối:** mở `/ops?module=M03` → **Lịch điều phối** → tab **Công việc
   cần điều phối** → tìm WO vừa tạo; mở **Bộ lọc thêm: kỹ năng, gói, khách hàng**
   nếu cần tìm theo mã. Bấm tên công việc → **Phân công** để mở form.
   Chọn kỹ năng `compressor`, bấm **Gợi ý người & giờ trống**, chọn một gợi ý.
   `demo.ops.tech.01@example.invalid` là lựa chọn ban đầu; nếu không khả dụng,
   chọn người hợp lệ khác và dùng đúng tài khoản đó ở bước kế. Kiểm đầu/cuối
   lịch, kỹ năng và điều kiện vật tư; bấm **Xác nhận phân công** để WO thành
   **Assigned / Đã phân công**. Đổi người/lịch dùng **Đổi lịch / kỹ thuật viên**
   rồi **Cập nhật lịch / Đổi KTV**; chọn gợi ý chưa phải đã lưu phân công.
2. Chỉ lịch vừa có việc và nói: “Lịch phân công phải phù hợp kỹ năng, khả dụng,
   không chồng việc và đủ điều kiện vật tư.” Không cần tạo thêm ca xung đột
   trong video chính; có thể dành nhánh này cho đoạn phụ sau khi tập trước.
3. **KTV đã được phân công:** mở `/tech` → **Công việc** → chọn Sắp xếp
   **Mới tạo nhất** nếu cần → **Chi tiết công việc** của đúng WO.
   Bấm **Ghi nhận thực hiện** → **Thao tác = Bắt đầu lượt tác nghiệp** → kiểm
   **Thời điểm thực tế** → **Ghi nhận**. Kiểm thông báo thành công và trạng thái
   **Đang thực hiện**. Các thao tác sau đều mở lại bằng Ghi nhận thực hiện;
   không tìm các nút Thử máy/Tiếp tục lượt của màn Desk cũ trên Tech.
4. Bấm **Ghi nhận thực hiện** → **Thao tác = Kết thúc lượt tác nghiệp**.
   Chọn **Lượt tác nghiệp** đang mở; nhập **Kết quả / tiêu chí thử máy**
   “Đã vệ sinh cụm lọc và điều chỉnh van điều áp; máy chạy thử ổn định”,
   **Bằng chứng / ghi nhận** “Chạy thử, theo dõi áp suất ổn định”,
   **Kết quả lượt = Hoàn thành công việc**, kiểm thời điểm → **Ghi nhận**.
   Nếu chọn Cần quay lại, đó là lượt Incomplete; cần lượt hoàn thành sau để
   khôi phục. Tech hiện không có tab Các lượt như chi tiết quản lý ở Ops;
   đối chiếu lịch sử Visit qua công việc/nguồn ở Ops khi cần trình diễn sâu.
5. **Giờ công là phần tùy chọn:** Ghi nhận thực hiện → Thao tác **Ghi giờ công**
   → chọn lượt đã kết thúc, nhập **Giờ thực tế**, **Giờ tính phí** → Ghi nhận.
   Ca không tính phí riêng thì giờ tính phí bằng 0. Không nhập
   0,25 giờ cho một lượt chỉ mới chạy một phút. Để minh họa lịch sử công dài,
   mở ca mẫu nhiều lượt ở bảng cuối mục này, thay vì sửa thời gian ca mới.
6. **Ghi nhận thực hiện → Thao tác = Xác nhận khôi phục**. Nhập
   **Kết quả / tiêu chí thử máy** “Áp suất ổn định sau vệ sinh/điều chỉnh”,
   **Tên thông số đo = pressure_bar**, **Giá trị đo = 7.4**, kiểm thời điểm
   không trước khi kết thúc Visit → **Ghi nhận**. Form Tech hiện không có ô
   đơn vị riêng; pressure_bar thể hiện thông số áp suất bar của ca minh họa.
   Kiểm WO **Technically complete /
   Hoàn tất kỹ thuật**. Giải thích kết thúc lượt và xác nhận khôi phục là hai mốc.
7. **Khách An Phúc:** `/customer` → **Yêu cầu dịch vụ** → mở đúng Request mới,
   bấm **Làm mới** nếu trạng thái chưa cập nhật. Trong **Công việc bảo trì**,
   chọn **Nghiệm thu công việc** của đúng WO. Hộp xác nhận có **Ghi nhận / lý do**:
   nhập “Đã kiểm tra, máy vận hành ổn định và đồng ý nghiệm thu” → **Xác nhận**.
   Kiểm có xác nhận nghiệm thu. Tài khoản phải có
   Contact Authority `Accept` còn hiệu lực đúng scope.
8. **Điều phối:** `/ops?module=M02` → **Đang mở**, xóa bộ lọc Mới tiếp nhận
   và lọc SLA cũ, tìm Request mới → **Đóng yêu cầu** (hoặc Thao tác khác nếu
   đang là lệnh phụ) → lý do → **Ghi nhận**. Lý do “Đã khôi
   phục, khách đã nghiệm thu, không còn khoảng chờ”. Kiểm **Closed** trong
   Lịch sử. Nếu có nhiều gói bắt buộc, phải nghiệm thu đủ tất cả trước khi đóng.

Lời thuyết minh:

> “Một yêu cầu có thể có nhiều gói công việc và nhiều lượt đến hiện trường.
> KTV ghi nhận từng lượt cùng bằng chứng; hoàn tất kỹ thuật chưa đồng nghĩa
> khách đã nghiệm thu. Khách xác nhận bằng thẩm quyền riêng, sau đó điều phối
> mới đóng yêu cầu khi không còn khoảng chờ.”

Đoạn phụ 30–45 giây: mở WO `a839dqmtd3` từ ví dụ `multi_visit`, xem **Các
lượt** và kết quả đã có. Đây là ca khác, thuộc khách Phú Hòa; chỉ đọc để
minh họa lịch sử. Không trình bày như các lượt của ca An Phúc mới tạo.

### E. M04 — hồ sơ máy, PM và bất thường, khoảng 6–7 phút

**E1. Hồ sơ máy.** Điều phối mở `/ops` → sidebar **M04 Thiết bị & bảo trì**
(`/ops?module=M04`) → **Hồ sơ thiết bị**,
tìm `MNK-01-01`. Chỉ model/serial/khách/site và bốn mục **Công việc / Bảo trì /
Bất thường / Hồ sơ**. Trong Công việc, mở lịch sử để tìm ca mới đã nghiệm thu;
nó thuộc lịch sử, không còn là việc đang xử lý. Mở một dòng để thấy kết quả,
số lượt và ngày nghiệp vụ; quay lại đúng máy.

Lời nói: “Hồ sơ máy gom lịch sử theo cùng thiết bị. Việc đang xử lý, chờ nghiệm
thu và đã hoàn tất được tách riêng để điều phối nhìn đúng khối lượng tồn.”

**E2. Tạo một kế hoạch riêng cho lần quay.** Từ chi tiết máy bấm **← Danh sách**
để về danh mục nếu không thấy nút tạo; điều phối bấm **Tạo kế hoạch bảo trì**.
Chọn máy An Phúc, đặt tên nếu form có trường tên
`QUAY-1212-01 — PM máy nén khí`, hạn đầu là ngày quay, chu kỳ 30 ngày, owner
điều phối. Nhập checklist bằng bảng dòng; kiểm đơn vị/ngưỡng trước khi lưu:

| Bước | Đơn vị | Ngưỡng minh họa | Dữ liệu sẽ nhập khi thực hiện |
|---|---|---|---|
| Áp suất đầu ra | bar | 6.5–8.5 | 7.4 — Đạt |
| Độ rung gối đỡ | mm/s | 0–4.5 | 7.2 — Bất thường |
| Ngoại quan | Không dùng đơn vị | Không có | Đạt, không rò rỉ |

Đây là checklist riêng của ca mới, khác checklist bốn bước của plan đã seed.
Nhập số thập phân bằng dấu chấm; mã từng bước do form tự tạo. Không áp các
giá trị này cho model/đơn vị khác.

**E3. Kích hoạt và sinh kỳ.** Lưu plan **Draft**, ghi mã plan. Đổi **quản lý**;
nếu vào Tech, bấm **Chuyển sang vận hành** → M04 → mở máy → Hồ sơ / Kế hoạch
bảo trì → **Kích hoạt kế hoạch**; trên hồ sơ nguồn trong Ops có thể dùng
**Duyệt và công bố phiên bản**. Kiểm **Active**. Đổi **điều phối**,
vào **Kỳ bảo trì & bất thường** → mở **Chuẩn bị kỳ kế tiếp**, chọn đúng plan
mới và kiểm ngày đề xuất → **Chuẩn bị kỳ kế tiếp**. Lưu mã occurrence và WO
`PM_MAIN`. Đổi sang chế độ PM có thể cần chọn lại thiết bị trong bộ lọc.

Lời nói: “Kế hoạch phải được kích hoạt mới sinh kỳ. Mỗi kỳ giữ checklist và
phiên bản kế hoạch nguồn. Chuẩn bị kỳ chưa tự phân công hoặc hoàn thành việc.”

**E4. Phân công và bắt đầu PM.** Điều phối từ kỳ mới bấm **Phân công** để
sang M03 trong Ops; chọn KTV có compressor và slot hợp lệ, xác nhận phân công.
KTV mở **`/tech` → Công việc → Chi tiết công việc** của WO PM. Bảng
**Checklist bảo trì** lúc này dùng để xem. Bấm **Ghi nhận thực hiện → Thao tác
= Bắt đầu lượt tác nghiệp → Ghi nhận**. KTV tiếp tục tại Tech; không yêu cầu
KTV thuần vào M04 hoặc mở một màn Ops không được cấp quyền.

**E5. Ghi checklist và finding tại Tech.** **Ghi nhận thực hiện → Thao tác =
Ghi nhận checklist bảo trì**. Đánh giá đủ ba bước như bảng. Mỗi bước có
**Kết quả**, **Giá trị đo (đơn vị)** nếu có và **Ghi chú / lý do**. Nhập
7.2 mm/s thì chọn **Bất thường**; form Tech không tự gợi ý ngưỡng như M04.
Khi có bước bất thường, phần **Bất thường cần theo dõi** mở ra: điền **Mô tả
bất thường** “Rung gối đỡ cao khi chạy tải”, **Mức độ = Cao**, kiểm **Người
phụ trách** đã kế thừa, chỉnh **Hạn xử lý** ngày mai → **Ghi nhận**. Owner trên
Tech là chỉ đọc; nếu chưa có/không đúng, điều phối cần kiểm dữ liệu nguồn.
Kết quả checklist xuất hiện lại ở chi tiết công việc. Điều phối M04 → Làm mới
để đối chiếu kỳ **Completed**, finding **Open**. KTV ở Tech ghi kết thúc Visit
PM như phần D. Nếu làm tiếp đến khôi phục/nghiệm thu WO PM, thực hiện đủ các
bước, không suy từ Completed của kỳ PM.

Lời nói: “Checklist bắt đầu ở trạng thái chưa đánh giá; người thực hiện phải
ghi đủ bước. Bất thường phải có người theo dõi và hạn. Hoàn thành kỳ bảo trì
chưa có nghĩa bất thường đã được xử lý xong.”

**E6. Chuyển bất thường thành việc sửa.** Điều phối `/ops?module=M04` →
Kỳ bảo trì & bất thường → mở kỳ/finding vừa tạo → **Xác nhận phân loại bất
thường** → `Repair`, lý do “Cần kiểm tra
căn chỉnh cụm truyền động”. Kiểm finding **Repair pending** và Incident mới.
Nếu muốn minh họa liên thông đầy đủ, mở Incident → **Tạo gói công việc**,
nhập phạm vi sửa và ghi WO mới **Planned**. Bước phân loại tạo Incident;
không nói WO sửa tự được tạo chỉ từ một lần chọn Repair.

**E7. Hoãn vẫn giữ hạn gốc — đoạn xem mẫu 30 giây.** Mở kỳ
`d7k788bh3c` của máy An Phúc qua tìm kiếm / SHD PM Occurrence / liên kết nguồn.
Bản đối chiếu có hạn gốc **07/11/2026**, điều chỉnh **16/12/2026**. Mở Hồ sơ &
lịch sử để chỉ cả hai ngày, lý do và người duyệt. Không ghi thêm hoãn trên kỳ
mẫu chỉ để quay. Nếu minh họa số đo 0, dùng một bước có ngưỡng chấp nhận 0
trên kỳ thử riêng; 0 là dữ liệu hợp lệ, trống là thiếu số đo, vượt ngưỡng
thì phải đánh giá bất thường.

### F. M08 — đọc đúng KPI và truy về nguồn, khoảng 4–5 phút

1. Đăng nhập **quản lý**, từ Tech bấm **Chuyển sang vận hành** nếu cần → sidebar
   **M08 Báo cáo & KPI** (`/ops?module=M08`). Mở **Phạm vi: công ty, khách hàng,
   địa điểm**, chọn Company `GlowUP (Demo)`.
   Xem **live / dữ liệu hiện tại** trước; chọn Hôm nay để cô lập ca vừa quay,
   hoặc kỳ tháng 12/2026 để thấy toàn bộ bộ demo. Kỳ tháng là
   `[01/12/2026 00:00, 01/01/2027 00:00)` theo giờ site. Nếu quay ở tháng khác,
   chuyển kỳ về tháng có dữ liệu mẫu thay vì kỳ hiện tại rỗng.
2. Tab **Tổng quan**: chỉ lần lượt **SLA phản hồi / SLA khôi phục / FTFR /
   PM đúng hạn gốc**. Bấm trực tiếp một ô KPI để chuyển sang **Chi tiết nguồn**;
   chọn **Chỉ số**, **Nhóm nguồn** và dùng **Sau →** nếu cần.
   Đọc tử số, mẫu số và ngoại lệ cùng với tỷ lệ. Mở Chi tiết nguồn, chọn nhóm
   và bucket phù hợp rồi mở Request/WO/PM. Tìm ca mới bằng khách/site và mã
   vừa ghi; nếu không nằm trong bucket đang xem, đổi nhóm/bucket.
3. Với ca mới vừa hoàn tất, chỉ phần **Chờ quan sát** của FTFR nếu được tính
   vào tập này. Hợp đồng mẫu An Phúc có cửa sổ 72 giờ; không tuyên bố ngay
   “sửa thành công lần đầu, không tái phát” chỉ vì đã khôi phục. Cửa sổ thực
   của ca vẫn lấy từ hợp đồng/entitlement, không dùng 72 giờ cho mọi ca.
4. Mở **Tùy chỉnh kỳ / chọn bản lưu**, chọn bản tháng 12/2026 **Bản 2**
   (`eud9mgtb93`). Scope toàn công ty: bỏ bộ lọc khách/site nếu trước đó đã
   cô lập An Phúc. Sang **Tài chính**, chỉ doanh thu ghi sổ, giá vốn/công,
   dữ liệu thiếu giá vốn và các nguồn. Live vận hành không có đầy đủ payload
   tài chính như bản lưu; không hiểu ô thiếu payload là doanh thu bằng 0.
5. Mở nguồn hóa đơn để đối chiếu ba trường hợp đã có, không ghi nhận thu mới:

   | Hóa đơn mẫu | Khách | Tổng hóa đơn | Đã phân bổ thanh toán | Còn nợ |
   |---|---|---:|---:|---:|
   | `ACC-SINV-2026-00006` | Bao bì An Phúc | 788.750 VND | 788.750 VND | 0 VND |
   | `ACC-SINV-2026-00007` | Thực phẩm Bình An | 1.155.000 VND | 462.000 VND | 693.000 VND |
   | `ACC-SINV-2026-00008` | Cơ khí Hải Sơn | 817.500 VND | 0 VND | 817.500 VND |

   Các hóa đơn thuộc các khách khác nhau và là ca mẫu có sẵn. Giữ phạm vi đọc
   toàn công ty của quản lý/kế toán để đối chiếu; không dùng khách An Phúc để
   mở hóa đơn khách khác. Kỳ doanh thu và cohort thanh toán có thể khác kỳ ca;
   nếu không thấy trong nhóm nguồn đang lọc, mở đúng hóa đơn native bằng Search
   và đọc ngày ghi sổ/phạm vi trước khi so sánh tổng.
6. Tab **Bản đã lưu** hoặc bộ chọn bản lưu: chọn lại **Bản 1** tháng 12
   (`eaha7vs1n3`), chỉ mốc dữ liệu/as_of và phiên
   bản, làm mới và kiểm vẫn là bản đã chọn. Quay Bản 2 để giải thích cập nhật
   cùng kỳ có lineage; không gọi chênh lệch v1/v2 là tăng trưởng tháng.
   KPI/doanh thu theo mốc bản lưu; công nợ và phân bổ thanh toán có phần đọc
   hiện hành, phải đọc nhãn nguồn/mốc và mở invoice để đối chiếu.
7. Nếu muốn trình diễn **Tạo bản báo cáo mới** sau ca vừa quay, dùng quản lý
   hoặc kế toán; kiểm scope/kỳ trong hộp xác nhận rồi ghi. Bản lưu tháng 12
   đã seed không tự chứa giao dịch mới vừa quay. Tạo/đối chiếu phiên bản theo
   dữ liệu thực; không hứa luôn có số phiên bản mới khi nguồn chưa thay đổi.

Lời thuyết minh:

> “M08 giúp quản lý xem chất lượng và tìm đúng hồ sơ cần can thiệp. Một tỷ lệ
> phải đi kèm số ca đủ điều kiện và dữ liệu thiếu. Live phục vụ theo dõi hiện
> tại, bản lưu ghi mốc và phiên bản để đối chiếu. Doanh thu, tiền đã thu và
> công nợ là các khái niệm khác nhau; mỗi số phải truy được về chứng từ.”

### G. Kết thúc, xuất video và kiểm lại

Lời kết khoảng 20 giây:

> “Ca sự cố được nối từ yêu cầu đến điều phối, lượt tác nghiệp, khôi phục và
> nghiệm thu. Hồ sơ máy giữ lịch sử sửa chữa và PM; bất thường được theo dõi
> thành việc riêng. Báo cáo tổng hợp từ các nguồn đó, có phạm vi, thời điểm
> và phiên bản để kiểm tra lại.”

Trước xuất video, kiểm đủ các cảnh: Request mới và deadline; WO Assigned;
Visit và kết quả thử máy; khách nghiệm thu; Request Closed; hồ sơ máy có lịch
sử; kỳ PM cùng checklist/finding; kỳ hoãn có hai hạn; KPI có tử/mẫu và nguồn;
bản lưu có mốc/phiên bản và một đối chiếu hóa đơn. Cắt thời gian chờ/đăng nhập,
giữ cảnh chuyển vai trò. Nghe lại âm thanh, xem thử chữ ở độ phân giải xuất,
kiểm không có mật khẩu/token hoặc cửa sổ cá nhân trong video.

### H. Điểm tiếp tục khi gặp lỗi trong lúc tập/quay

| Hiện tượng | Kiểm và cách tiếp tục |
|---|---|
| Không thấy nút hoặc hồ sơ | Kiểm tài khoản/phạm vi/trạng thái. Ops: xem Thao tác khác trong hồ sơ, phân biệt menu chung đầu trang. Tech: mở Ghi nhận thực hiện rồi chọn Thao tác; không tìm nút trực tiếp của Desk cũ. |
| Yêu cầu khách vừa gửi không xuất hiện | Ops M02: xóa lọc trễ hạn, chọn Đang mở, Mới tiếp nhận — chưa phân loại và Mới tạo nhất; nhập đúng mã, đợi tìm kiếm cập nhật. Sau phân loại/khôi phục, xóa lọc Mới tiếp nhận để tìm lại. |
| Chọn sai máy so với câu chuyện | Customer: đổi Địa điểm trước, chọn đúng mã/model sau; không mặc định máy đầu danh sách là máy nén. |
| Không phân công được | Xem kỹ năng, khung khả dụng, lịch trùng và điều kiện vật tư; chọn slot/người hợp lệ được gợi ý. |
| Không bắt đầu lượt | WO phải Assigned; đăng nhập đúng KTV, không có Visit Started khác; nếu có dự toán/giữ chỗ phải còn hợp lệ. |
| Không ghi khôi phục được | Kết thúc lượt đang mở, có ít nhất một Visit Completed, đủ tiêu chí/số đo và mốc không trước kết thúc lượt. |
| Không nghiệm thu/đóng yêu cầu được | Authority Accept đúng scope/còn hiệu lực; tất cả WO bắt buộc đã nghiệm thu; kết thúc mọi khoảng chờ. Đóng yêu cầu không phụ thuộc việc đã thu tiền. |
| Checklist chỉ xem được / ghi bị chặn | KTV tại Tech: Ghi nhận thực hiện → Ghi nhận checklist bảo trì sau khi bắt đầu WO PM. Ghi đủ bước, số đo/đơn vị, finding và hạn. Phần bảng trong Chi tiết công việc là kết quả chỉ đọc. |
| STALE_VERSION / STALE_APPROVAL | Tải lại và đọc nội dung mới trước khi thao tác; không gửi lại nội dung duyệt cũ. |
| KPI rỗng / tài chính không có | Kiểm kỳ có dữ liệu, scope, live hay bản lưu và quyền Finance; chọn bản tháng 12 Bản 2 theo hướng dẫn. Không gọi N/A là 0%. |
| Đã bấm ghi nhưng chưa rõ kết quả | Làm mới, kiểm trạng thái và biên nhận trước; không liên tục tạo thao tác mới. |
| Cần quay lại đoạn đã hoàn tất | Quay cảnh đọc kết quả cũ hoặc tạo ca/plan mới với hậu tố khác. Giữ lịch sử ca cũ. |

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
