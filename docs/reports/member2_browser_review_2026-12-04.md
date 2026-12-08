# Kiểm tra Bench, giao diện và luồng Thành viên 2 — 04/12/2026

## Kết quả chính

Các thao tác nghiệp vụ chính đã ghi dữ liệu thật trên site demo qua Microsoft Edge và `browser-harness`. Luồng sử dụng hiện có ba lỗi cần sửa trước: màn nghiệp vụ không có đường đóng, liên kết SLA dùng route cũ, và bộ lọc trạng thái SLA gửi giá trị không khớp trạng thái Request thực tế. Ngoài ra có vấn đề về thanh công cụ, số thông báo chưa đọc và cách đặt tên/hiển thị thông tin.

Đây là kiểm tra khám phá trên dữ liệu tổng hợp, có đối chiếu source và DB. Không phải kết luận toàn bộ B01–B08 đã đạt nghiệm thu hoặc toàn bộ tích hợp liên nhóm đã hoàn tất. Source ứng dụng không được sửa trong lượt này.

## Kiểm tra khởi động Bench

| Hạng mục | Đã xác nhận |
|---|---|
| Môi trường | Native WSL2 Ubuntu, `/home/viettrung1404/frappe-bench`; app liên kết tới workspace Windows hiện tại |
| Phiên bản | Frappe 16.33.1; ERPNext 16.34.2; smart_helpdesk 0.1.0 |
| Site chính | [shd.localhost:8000](http://shd.localhost:8000/desk/smart-helpdesk), login HTTP 200 |
| Site kiểm thử | [Workspace demo Thành viên 2](http://shd-test.member2-demo.localhost:8004/desk/smart-helpdesk), có sẵn dữ liệu tổng hợp |
| Tiến trình | Bench trong tmux `codex-member2-20261204`; web 8000, demo 8004, socketio 9000, Redis 13000/11000 |
| CSS | Ba stylesheet login site chính đều được áp dụng; font Inter; không thấy resource HTTP >=400 trong mẫu kiểm tra CSS cuối lượt |
| Cách chạy | Procfile tạm bỏ `watch:` nhằm giữ bộ asset đã build ổn định; không đổi Procfile hay code trong repo |

[Bằng chứng CSS cuối lượt](../../data/member2-browser-review-20261204/final-css-check.json) · [Ảnh login site chính](../../data/member2-browser-review-20261204/85-main-site-login-css.png).

Bench được để chạy sau khi kiểm tra. Không chạy runner dựng/xóa lại site và không ghi đè `data/business_validation.json` hay bằng chứng B08 cũ. Các thay đổi nghiệp vụ dưới đây chỉ nằm trong site `shd-test.member2-demo.localhost`.

## Kiểm tra chức năng theo vai trò

Desktop: khoảng 1366×768 CSS px. Mobile: 375×812 CSS px trong Edge, chưa phải thiết bị di động thật. Dispatcher, KTV, kế toán và hai owner dùng các phiên browser riêng với tài khoản fixture, không dùng Administrator cho thao tác nghiệp vụ.

| Phạm vi | Thao tác và kết quả thực tế | Bằng chứng |
|---|---|---|
| B01 · Dispatcher | Bỏ trống phản hồi: bị chặn. Điền phản hồi và gửi: HTTP 200, Request `t8vd655ufi` tăng revision 3→4, có `acknowledged_at` và `first_response` | [Validation](../../data/member2-browser-review-20261204/12-acknowledge-validation.png), [sau ghi](../../data/member2-browser-review-20261204/19-acknowledge-saved.json) |
| B02 · SLA | Tìm `B03 Browser Planned` còn đúng một ca; đổi 10 dòng/trang rồi bấm Sau: hiển thị 11–14/14, trang 2/2 | [Tìm kiếm](../../data/member2-browser-review-20261204/06-queue-search.png), [trang 2](../../data/member2-browser-review-20261204/83-queue-pagination-page2.png) |
| B02 · SLA | Mở hồ sơ bằng link trong hàng đợi và lọc trạng thái: **có lỗi**, xem F02/F03 | [Route sai](../../data/member2-browser-review-20261204/08-request-link-broken.png), [lọc sai](../../data/member2-browser-review-20261204/81-queue-status-mismatch.png) |
| B03 · Điều phối | Kiểm tra slot 02/12, 09:00–11:00: thấy KTV trùng lịch; KTV điện không đủ kỹ năng compressor. Cố xác nhận slot trùng: server trả 417 `Technician is already booked` | [Precheck](../../data/member2-browser-review-20261204/24-dispatch-occupied-precheck.json), [từ chối](../../data/member2-browser-review-20261204/25-dispatch-conflict-rejected.json) |
| B03 · Điều phối | Chọn slot trống 04/12, 13:00–15:00 theo giờ site; WO `t8vj273bc5` Planned→Assigned, revision 1→2; booking xuất hiện trên lịch | [Sau phân công](../../data/member2-browser-review-20261204/26-dispatch-assigned.json) |
| B04 · KTV mobile | Từ menu dấu ba chấm mở Tác nghiệp KTV; chọn WO `ths5e3t34i`; mở Visit `esb1tsep3o`, WO chuyển In progress | [Màn mobile](../../data/member2-browser-review-20261204/39-technician-mobile-detail.png), [Visit mở](../../data/member2-browser-review-20261204/40-technician-visit-started.json) |
| B04 · Bằng chứng | Upload `evidence.txt` 78 bytes gắn vào Visit, `is_private=1`; KTV tải file HTTP 200, owner đã revoke nhận HTTP 403 | [Ảnh](../../data/member2-browser-review-20261204/41-private-evidence-uploaded.png), [HTTP theo user](../../data/member2-browser-review-20261204/private-file-access.json) |
| B04 · Vật tư | Xuất dùng 1 ACC-PART từ Reservation `ti0d4bv0f0`; Held→Consumed, còn 0; tạo Material Use và Stock Entry `MAT-STE-2026-00007` | [Sau tiêu hao](../../data/member2-browser-review-20261204/46-technician-finish-ready.png), [đối chiếu DB](../../data/member2-browser-review-20261204/database-verification.json) |
| B04 · Kết thúc | Kết thúc Visit Completed, ghi 0.0336 giờ công; xác nhận khôi phục: WO Technically complete, hiện hướng dẫn chờ nghiệm thu của người có thẩm quyền | [Visit](../../data/member2-browser-review-20261204/47-technician-visit-finished.json), [khôi phục](../../data/member2-browser-review-20261204/51-technician-restored.json) |
| B05 · Hồ sơ thiết bị | Danh mục và lịch sử tải được; thấy WO, phụ tùng, kế hoạch PM và Finding theo máy | [Hồ sơ máy](../../data/member2-browser-review-20261204/29-equipment-profile.png) |
| B05 · Checklist mobile | Lưu `suction_pressure=0 bar`, `vibration=0.3 mm/s`, safety_interlock Passed; kỳ `tgqif4jali` Scheduled→Completed; số 0 được giữ đúng; tạo Finding `h2vqau39bj` Open | [Sau ghi checklist](../../data/member2-browser-review-20261204/58-pm-checklist-saved.png), [chi tiết](../../data/member2-browser-review-20261204/58-pm-checklist-saved.json) |
| B05 · Bàn giao | Dispatcher phân loại Finding Repair: sinh Incident `hk1ufpl88i`; bấm tạo WO sửa: sinh `hnmb7gqc1t` Planned; Finding vẫn Repair pending | [Phân loại](../../data/member2-browser-review-20261204/61-finding-repair-classified.png), [WO sửa](../../data/member2-browser-review-20261204/62-pm-create-repair.json) |
| B06 · Phân quyền | Dispatcher thấy Live Operational Cohort và phần tài chính bị ẩn; kế toán thấy snapshot và finance | [Dispatcher](../../data/member2-browser-review-20261204/32-kpi-dispatcher.png), [kế toán](../../data/member2-browser-review-20261204/68-kpi-finance.png) |
| B06 · Revision | Chọn v1/v2 cùng kỳ: response/restoration 2/3=66.7% → 2/5=40%; FTFR 1/2=50% → 1/3=33.3%; bản cũ và drill-down còn truy được | [v1](../../data/member2-browser-review-20261204/66-kpi-v1.json), [v2](../../data/member2-browser-review-20261204/67-kpi-v2.json) |
| B07 · Owner hợp lệ | Trung tâm tải trên desktop/mobile; đánh dấu một thông báo đã đọc làm số trong trung tâm 13→12; mở nguồn đi đúng form Agreement | [Mobile](../../data/member2-browser-review-20261204/72-owner-notifications-mobile.png), [đã đọc](../../data/member2-browser-review-20261204/73-owner-mark-read.json), [nguồn](../../data/member2-browser-review-20261204/74-owner-open-source.json) |
| B07 · Owner revoke | Trung tâm hiện thông báo đã che tên/ID nguồn, không cho mở. Tìm chính xác mã nguồn bị revoke trả 0 kết quả | [Đã che nguồn](../../data/member2-browser-review-20261204/77-revoked-notification-center.png), [tìm mã nguồn](../../data/member2-browser-review-20261204/78-revoked-source-id-search.json) |

Đối chiếu DB sau thao tác được lưu riêng tại [database-verification.json](../../data/member2-browser-review-20261204/database-verification.json); script đọc thực hiện rollback khi kết thúc. Mọi dữ liệu ghi ở trên được giữ lại trên site demo để có thể xem lại, không giả lập thành công bằng cách sửa DB trực tiếp.

## Giao diện và luồng: lỗi đã tái hiện

### F01 · P1 — Không thoát được các màn nghiệp vụ

Mở hàng đợi, lịch hoặc hồ sơ thiết bị → không có nút X/Đóng; Esc và click nền đều không đóng. Đã thử trên lịch và hồ sơ máy; những màn còn lại cũng không có nút X ở ảnh thực tế.

Source `operations.js` đặt `static: true` ở cả 7 dialog nghiệp vụ: dòng 400, 818, 1489, 2217, 2643, 3289, 3900. Source Frappe đang chạy (`frappe/public/js/frappe/ui/dialog.js`, phần `make`) xử lý static bằng `keyboard: false`, backdrop static và `get_close_btn().hide()`. Không thấy đường đóng riêng trong các màn này. Phải chuyển URL/tải lại để tiếp tục kiểm thử.

**Đề nghị:** có Đóng/Quay lại thống nhất, hỗ trợ Esc khi không có thay đổi chưa lưu; mở màn con phải có đường trở về đúng màn cha. [Bằng chứng thao tác không thoát](../../data/member2-browser-review-20261204/30-equipment-no-close.json).

### F02 · P1 — Link trong SLA đưa về màn chọn ứng dụng

SLA → tìm B03 Browser Planned → bấm mã Request `t8vd655ufi` → URL thành `/desk#Form/SHD%20Request/t8vd655ufi`; Edge hiện launcher ứng dụng và không mở hồ sơ. Chuyển cùng ID sang `/desk/shd-request/t8vd655ufi` thì hồ sơ tải được.

Source [operations.js](../../apps/smart_helpdesk/smart_helpdesk/public/js/operations.js) vẫn chứa route cũ tại 596, 600, 616 và các link điều phối tại 990, 1039, 1099, 1112. Các màn sau dùng helper `deskRouteUrl` ở 2159. Lỗi click đã xác nhận ở link Request; các link cũ còn lại cần được sửa và kiểm lại theo từng đường đi.

**Đề nghị:** dùng một helper route tương thích Frappe v16 cho mọi link và thao tác mở hồ sơ. [Route sai](../../data/member2-browser-review-20261204/08-request-link-broken.png) · [route mới mở được](../../data/member2-browser-review-20261204/09-request-direct-route.png).

### F03 · P1 — Bộ lọc trạng thái SLA không khớp dữ liệu

Dropdown hiện `Open`, `Triage`, `In progress`, `Waiting`, `Restored`, `Accepted`; thiếu `Received`, `Ready`, `Active` đang hiện trong chính hàng đợi. Chọn `In progress` trả HTTP 200 và 0 dòng.

Đối chiếu bằng phiên Dispatcher, gọi API đọc với cùng quyền: `Active` trả 4, `Ready` trả 5, `Received` trả 1. Source `operations.js:445` khai báo option; `sla.py:181` lọc bằng chính giá trị status nhận vào, không ánh xạ tên hiển thị. Đây là lỗi contract UI/API, không phải dữ liệu mất.

**Đề nghị:** thống nhất enum theo trạng thái Request của server; tách bộ lọc “đang chờ” theo Wait Interval khỏi trạng thái hồ sơ khi cần. [Ảnh lọc](../../data/member2-browser-review-20261204/81-queue-status-mismatch.png) · [đối chiếu API](../../data/member2-browser-review-20261204/queue-status-contract.json).

### F04 · P2 — Thanh công cụ bị cắt; thao tác chính nằm ngoài vùng nhìn

Ở 1366×768, danh sách Request và PM có quá nhiều nút trên một hàng: nút “Thao tác nghiệp vụ” bị cắt ở mép phải. Bảng SLA có 13 cột; thao tác ở bên phải cần cuộn ngang, tên ca không hiện trong bảng dù tìm kiếm theo nội dung được. Mobile chỉ hiện ID và trạng thái ở danh sách WO; phải mở menu dấu ba chấm để tìm màn dành cho KTV.

**Đề nghị:** giữ 1 hành động chính và một nhóm “Thêm”; hiện tên ca/khách/thiết bị, cố định cột thao tác hoặc dùng card trên mobile. [Thanh công cụ](../../data/member2-browser-review-20261204/04-request-list.png) · [mobile](../../data/member2-browser-review-20261204/36-technician-mobile-toolbar.png).

### F05 · P2 — Hai nơi hiển thị số thông báo chưa đọc không đồng bộ

Owner Two đánh dấu một thông báo đã đọc: trung tâm 13→12, DB xác nhận còn 12, nhưng badge Notification vẫn 13; sau khi chuyển form và kiểm lại vẫn 13. Source `operations.js:4112` tải lại trung tâm và danh sách cha; `alerts.py:1305` chỉ set `Notification Log.read`, không đồng bộ counter của Desk.

**Đề nghị:** sau đánh dấu đã đọc, cập nhật counter dùng chung của Frappe và trung tâm từ cùng trạng thái server. [Sau đánh dấu](../../data/member2-browser-review-20261204/73-owner-mark-read.json) · [kiểm lại](../../data/member2-browser-review-20261204/84-notification-badge-after-delay.json) · [DB](../../data/member2-browser-review-20261204/database-verification.json).

### F06 · P2 — Ngôn ngữ và tầng thông tin chưa thống nhất

Form hồ sơ dùng Company/Customer/Revision, các ID hash, Details/Checklist JSON; dialog nghiệp vụ dùng tiếng Việt nhưng còn tên trường `response`, `occurred_at`, tên API `consume`, `complete_pm`, `restore`, và `is_private = 1`. Validation phản hồi trống hiện “Missing Values Required” và `response`. KPI hiển thị tên biến, watermark, cohort và mã tích hợp trong cùng vùng thao tác của người dùng.

Source `operations.js:214` lấy `fieldLabels[name] || name`; bảng nhãn chưa có `response`. Các màn viết HTML riêng với mật độ, màu nút và cách ghi trạng thái khác nhau.

**Đề nghị:** bộ từ vựng tiếng Việt và component dùng chung; đặt ID/audit/JSON vào vùng “Chi tiết”; tên API dành cho chế độ kỹ thuật. Trạng thái nghiệp vụ và tình trạng SLA có nhãn riêng. [Validation](../../data/member2-browser-review-20261204/12-acknowledge-validation.png) · [form](../../data/member2-browser-review-20261204/09-request-direct-route.png) · [màn KTV](../../data/member2-browser-review-20261204/44-technician-scroll-finish.png).

### F07 · P2 — Form giờ công gợi ý giá trị không còn hợp lệ

Sau khi ghi hết 0.0336 giờ khả dụng, dropdown Visit báo tối đa còn 0 giờ nhưng form vẫn gợi ý 0.25 giờ và còn nút ghi. Source `operations.js:1799` dùng 0.25 khi phần còn lại không dương. Chưa bấm gửi lần hai, nên đây là lỗi trạng thái/giá trị gợi ý đã quan sát, không kết luận server chấp nhận ghi vượt.

**Đề nghị:** khi không còn giờ có thể ghi, ẩn/disable form và giải thích đã ghi đủ; giá trị khởi tạo phải tôn trọng giới hạn còn lại. [Ảnh sau ghi giờ](../../data/member2-browser-review-20261204/50-technician-restore-form.png).

## Luồng hiện tại và cách nên dẫn người dùng

### Sửa chữa

`Tiếp nhận yêu cầu → Phân loại/quyền lợi → Phản hồi khách → Tạo WO → Chuẩn bị vật tư → Phân công → KTV bắt đầu lượt → Bằng chứng/vật tư → Kết thúc lượt → Giờ công → Khôi phục → Người có thẩm quyền nghiệm thu → Đóng yêu cầu`.

Lượt này đã kiểm thao tác phản hồi, phân công và từ bắt đầu lượt tới khôi phục trên các bản ghi fixture phù hợp. Chưa kiểm lại toàn chuỗi từ tạo Request đến khách nghiệm thu/đóng yêu cầu trong một ca duy nhất.

### Bảo trì phát sinh sửa chữa

`Kỳ PM đã phân công → Checklist/số đo → Hoàn thành PM → Finding mở → Điều phối phân loại Repair → Incident → WO sửa → Điều phối tiếp`.

Đoạn checklist → Finding → Incident → WO sửa đã chạy thật xuyên hai vai trò. Hoàn PM không tự đóng Finding, và trạng thái PM Completed không đồng nghĩa WO kỹ thuật/ca sửa đã hoàn tất.

### Cách thống nhất giao diện

1. Sửa F01–F03 trước để người dùng đi qua màn hình, mở đúng hồ sơ và lọc đúng ca.
2. Home theo vai trò: Dispatcher thấy hàng đợi/lịch/Finding cần xử lý; KTV thấy công việc hôm nay/đang làm; kế toán thấy báo cáo theo kỳ; thông báo có một lối vào chung.
3. Mỗi công việc có tiêu đề rõ, trạng thái hiện tại, bước tiếp theo và hành động phù hợp; sau thành công giữ ngữ cảnh, cập nhật trạng thái và dẫn tới bước kế tiếp.
4. Dùng một bố cục danh sách–chi tiết và các thành phần filter/card/badge/error/receipt dùng chung. Màn dài có điều hướng bước thật; các pill bước KTV hiện là span trạng thái, chưa phải nút chuyển bước.
5. Định dạng ngày, timezone và ngôn ngữ thống nhất; tách nội dung kỹ thuật ra khỏi thao tác thường ngày.

## Cấu hình và giới hạn còn mở

- Runtime site demo đang trả `Asia/Kolkata` (+05:30), trong policy hợp đồng mẫu có `Asia/Ho_Chi_Minh`. Đây là cấu hình demo cần rà soát trước khi dùng giờ thực tế; lượt kiểm tra không tự chuyển timezone hoặc sửa timestamp đã lưu.
- Finance hiện báo IC-04/C04 `PENDING_INTEGRATION`, chưa có `smart_helpdesk.finance_queries` cho chi tiết phân bổ Payment Entry. Snapshot/Sales Invoice baseline có dữ liệu; chưa xác nhận tích hợp tài chính hoàn chỉnh.
- Trung tâm cảnh báo báo `shd_notification_user` chưa cấu hình và ngưỡng fallback. Đã thử đọc/quyền/đánh dấu thông báo hiện có; chưa chứng minh job định kỳ tự sinh cảnh báo mới, provider ETA live, cap/dedup hoặc giao email trong lượt này.
- Chưa kiểm lại: race/stale-version hai người dùng đồng thời, retry khi mất phản hồi mạng, PM hoãn/sinh kỳ mới, file trên mọi tổ hợp quyền, khách nghiệm thu và hóa đơn/thanh toán xuyên portal/supply, tải cao hay thiết bị mobile thật.
- Một số native select/date và file input dùng helper DOM/CDP của harness; các hành động nghiệp vụ vẫn đi qua nút UI và endpoint thật. Hai kiểm tra bổ sung (contract status và tải file theo quyền) là request đọc trong phiên browser, không tính là click UI.
- Công cụ có lần bị hạn chế cuộn tab chạy nền; đã dùng focus emulation và xác nhận lại bằng ảnh. Không dùng thời gian gọi công cụ làm số đo hiệu năng ứng dụng.

Toàn bộ ảnh và snapshot JSON của lượt kiểm tra nằm trong [thư mục bằng chứng riêng](../../data/member2-browser-review-20261204/). Các lỗi ở trên vẫn còn để sửa; báo cáo này không đánh dấu chúng là đã khắc phục.
