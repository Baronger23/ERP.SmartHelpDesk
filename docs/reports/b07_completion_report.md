# Báo cáo hoàn thành Task B07 — Cảnh báo và Notification có người nhận

- **Nhánh Git**: `codex/b07-alerts-notifications` (tách từ `codex/b06-kpi-dashboard` `06236ac`)
- **Ngày hoàn thành**: 30/11/2026
- **Phạm vi**: Thành viên 2 — Module M02, M04, M08 (`alerts.py`, `tasks.py`, `hooks.py`, `install.py`, `security.py`, `service_queries.py`, `public/js/operations.js`)

---

## 1. Phân loại trạng thái các hạng mục B07

| Hạng mục | Trạng thái | Điều khoản liên quan | Chi tiết |
|---|---|---|---|
| **Cảnh báo SLA phản hồi & khôi phục (`SLA_RESPONSE`, `SLA_RESTORATION`)** | **DONE** | Mục 3, 4; M02 AC-08.1; Contract IC-07 | Cảnh báo `DUE_SOON` và `OVERDUE` theo `shd_due_soon_minutes`, tuân thủ `No pause` (ca `Waiting` vẫn giữ deadline và hiển thị lý do chờ + ETA trong nội dung). Ngừng nhắc ngay khi `acknowledged_at`/`restored_at` được ghi hoặc ca chuyển terminal (`Closed`/`Rejected`/`Cancelled`/`Duplicate`). |
| **Cảnh báo PM tới hạn (`PM_DUE`)** | **DONE** | Mục 3; M04 AC-14.1; IC-06, IC-07 | Đánh giá `DUE_SOON`/`OVERDUE` nghiêm ngặt theo `due_original` (giữ `due_adjusted` trong mô tả nếu đã hoãn), ngừng khi `Completed`/`Cancelled`. |
| **Cảnh báo Finding quá hạn (`FINDING_DUE`)** | **DONE** | Mục 3; M04; IC-06, IC-07 | Đánh giá trên `SHD Finding` chưa xử lý (`Open`, `Monitoring`, `Repair pending`) quá `due_at` (`OVERDUE`, hỗ trợ `notify_due_soon` qua `shd_alert_policy`), ngừng khi phân loại/đóng finding hoặc dời `due_at`. |
| **Cảnh báo Hợp đồng sắp hết hiệu lực (`AGREEMENT_EXPIRY`)** | **DONE** | Mục 3; M01; IC-07 | Kiểm trên `SHD Agreement` `Active` trong ngưỡng `shd_agreement_expiry_days` (theo các mốc `buckets_days`), tự bỏ qua nếu đã có bản `SHD Agreement` `Active` kế tiếp cùng phạm vi/dịch vụ/thiết bị. |
| **Tích hợp ETA vật tư (`SUPPLY_ETA` từ C03 / IC-03)** | **PENDING_INTEGRATION** (adapter & contract test **DONE**) | Mục 8; Contract IC-03, IC-07 | Điểm nối `_get_ic03_provider()` tự kết nối `smart_helpdesk.supply_queries.get_supply_status`; không tự tạo nguồn ETA riêng và không coi `eta=None` là 0/quá hạn. Trên `develop` (`eeecbeb`) chưa có `supply_queries.py`, nên runtime thực tế đánh dấu `c03_eta_status: PENDING_INTEGRATION` và đã kiểm chứng đầy đủ bằng mock IC-03 contract provider trong `test_b07_alerts_notifications`. |
| **Xác định người nhận động, Bảo mật & Thu hồi quyền** | **DONE** | Mục 5; Contract Mục 5 #10, IC-07, CT-07 | Lấy người nhận động theo `service_owner`, `technician` đang gán, `AIS Dispatcher` / `AIS Service Manager` đúng scope `(company, customer, site)` (`permits(doc, "read", user)` + `User.enabled=1` + `Notification Settings.enabled`). Không lộ thông tin nhạy cảm trong `Notification Log.title`; API `get_user_notifications` che nội dung + ẩn link khi quyền bị thu hồi, và `notification_has_permission` chặn HTTP 403 trên `/desk/notification-log/<id>`. |
| **Scheduler Service Identity, Idempotency & Race Guard** | **DONE** (trên `shd-test.localhost`); Staging A06 **PENDING_INTEGRATION** | Mục 7, 9; Contract IC-07, IC-08; A06 | `tasks.dispatch_due_alerts` chạy `hourly` qua `service_user("shd_notification_user")` (chặn `Administrator`/`Guest`/disabled). Chống gửi trùng bằng khóa SHA-256 `(doctype, name, rule, due_at_key, recipient, bucket)` (không chứa `revision`) + DB `UNIQUE INDEX shd_notification_dedup_unique` trên `Notification Log.custom_shd_dedup_key`; commit từng item + xử lý `DuplicateEntryError`/`UniqueValidationError` & retry deadlock; log kết quả bền vững qua `DefaultValue`, báo `PARTIAL_ERROR` khi có lỗi. |
| **Giao diện thông báo trong app (`openNotificationsCenter` + Desk `Notification Log`)** | **DONE** | Mục 6; `DESIGN.md` | Màn hình `Trung tâm Cảnh báo & Thông báo (B07)` có lọc `Chưa đọc`/`Đã đọc`/`Loại cảnh báo`, tìm kiếm, phân trang server, loading/empty/error states, responsive Mobile `375×812`, `Đánh dấu đã đọc` không sửa trạng thái chứng từ gốc, mở đúng hồ sơ nguồn có kiểm quyền, và panel giám sát job cho `AIS Dispatcher`/`AIS Service Manager`. |
| **Kênh Email / SMTP** | **PARTIAL / NOT_VERIFIED** (chờ SMTP) | Mục 10 | Hệ thống sử dụng `type="Alert"` (`notification_skip_email_types = ["Alert"]` của Frappe) nên ưu tiên thông báo trong app, không gửi email khi SMTP chưa sẵn sàng và không phát sinh `OutgoingEmailError`. |

---

## 2. Đặc tả chi tiết 6 loại cảnh báo (`alerts.py`)

| Rule (`IC-07`) | Nguồn dữ liệu | Nguồn cấu hình | Điều kiện kích hoạt | Người nhận động (đã lọc scope & active) | Khóa chống trùng (`due_at` + `bucket`) & Điều kiện ngừng |
|---|---|---|---|---|---|
| `SLA_RESPONSE` | `SHD Request` | `shd_due_soon_minutes.RESPONSE` (fallback 60m), `shd_alert_policy.SLA_RESPONSE` | `status` chưa terminal, `acknowledged_at` trống, có `response_due`; `DUE_SOON` hoặc `OVERDUE` (`No pause`) | `service_owner`; nếu `OVERDUE` hoặc trống owner thêm `AIS Dispatcher` đúng scope | `due_at=response_due`, `bucket=DUE_SOON:0` / `OVERDUE:<cycle>` (`repeat_hours=24`, `max=3`). Ngừng khi đã ack hoặc đóng/hủy. |
| `SLA_RESTORATION` | `SHD Request`, `SHD Wait Interval`, `SHD Work Order` | `shd_due_soon_minutes.RESTORATION` (fallback 60m), `shd_alert_policy.SLA_RESTORATION` | `status` chưa terminal, `restored_at` trống, có `restoration_due`; `DUE_SOON` hoặc `OVERDUE` (`No pause`, kèm Wait ETA) | `service_owner`, `technician` WO đang mở, và khi `OVERDUE` thêm `AIS Dispatcher` + `AIS Service Manager` đúng scope | `due_at=restoration_due`, `bucket=DUE_SOON:0` / `OVERDUE:<cycle>`. Ngừng khi đã restore hoặc đóng/hủy. |
| `SUPPLY_ETA` | `SHD Demand` + `IC-03` (`supply_queries.get_supply_status`) | `shd_alert_policy.SUPPLY_ETA` (`PENDING_INTEGRATION` khi chưa có C03) | `status` mở, `remaining_to_fulfil_qty > 0`, `eta != null`, và `eta > needed_at` hoặc `today > eta` hoặc `eta > restoration_due` | `service_owner` Request liên kết + `AIS Dispatcher` có quyền đọc cả `SHD Demand` (`Inventory`) & `SHD Work Order` (`Service`) | `due_at="<eta>\|<target>"`, `bucket=ETA_EXCEEDED:0`. Đổi ETA phát cảnh báo mới; sửa ghi chú giữ nguyên. Ngừng khi `Fulfilled`/`Cancelled` hoặc đủ lượng. |
| `PM_DUE` | `SHD PM Occurrence`, `SHD PM Plan`, `SHD Work Order` | `shd_due_soon_minutes.PM_ORIGINAL`, `shd_alert_policy.PM_DUE` | `status not in ('Completed','Cancelled')`, đánh giá trên `due_original` (`due_d <= today` hoặc trong ngưỡng) | `SHD PM Plan.service_owner`, `technician` WO `PM_MAIN` đang mở; nếu `OVERDUE` thêm `AIS Dispatcher` đúng scope | `due_at=str(due_original)`, `bucket=DUE_SOON:0` / `OVERDUE:<cycle>`. Ngừng khi `Completed`/`Cancelled`. |
| `FINDING_DUE` | `SHD Finding` | `shd_alert_policy.FINDING_DUE` (`notify_due_soon` mặc định `False`) | `status in ('Open','Monitoring','Repair pending')`, `now > due_at` | `service_owner`; nếu `OVERDUE` thêm `AIS Dispatcher` + `AIS Service Manager` đúng scope | `due_at=iso(due_at)`, `bucket=OVERDUE:<cycle>`. Ngừng khi phân loại/đóng xong hoặc dời hạn. |
| `AGREEMENT_EXPIRY` | `SHD Agreement` | `shd_agreement_expiry_days` (fallback `30`), `shd_alert_policy.AGREEMENT_EXPIRY` | `status == 'Active'`, `now < valid_until <= now + days`, chưa có bản `Active` kế tiếp | `AIS Service Manager` & `AIS Dispatcher` đúng `(company, customer, site)` | `due_at=iso(valid_until)`, `bucket=EXPIRING_<mốc>D`. Ngừng khi hết hạn, bị thu hồi hoặc đã có bản `Active` gia hạn. |

---

## 3. File đã thay đổi / bổ sung

1. **`apps/smart_helpdesk/smart_helpdesk/alerts.py`** *(mới)*: Toàn bộ Alert Engine 6 rules, dynamic recipient & permission validation, IC-03 adapter, stale-source re-check, DB unique dedup + deadlock retry, persistent run monitor log.
2. **`apps/smart_helpdesk/smart_helpdesk/install.py`**: Thêm `custom_shd_dedup_key` + `custom_shd_alert_meta` trên `Notification Log` và `UNIQUE INDEX shd_notification_dedup_unique`.
3. **`apps/smart_helpdesk/smart_helpdesk/security.py`** & **`hooks.py`**: Thêm `notification_has_permission` cho `Notification Log` (`has_permission["Notification Log"]`), thêm `doctype_list_js["Notification Log"]` và lịch `"hourly": ["smart_helpdesk.tasks.dispatch_due_alerts"]`.
4. **`apps/smart_helpdesk/smart_helpdesk/tasks.py`**: Thêm `dispatch_due_alerts()` chạy bằng `service_user("shd_notification_user")`.
5. **`apps/smart_helpdesk/smart_helpdesk/service_queries.py`**: Bổ sung `get_user_notifications`, `mark_user_notification_read`, `run_alert_monitor` (`@frappe.whitelist(methods=["POST"])`).
6. **`apps/smart_helpdesk/smart_helpdesk/public/js/operations.js`**: Bổ sung `openNotificationsCenter` và nút `Cảnh báo & Thông báo` / `Trung tâm Cảnh báo SHD`.
7. **`apps/smart_helpdesk/smart_helpdesk/tests/test_b07_alerts_notifications.py`** *(mới)*.

---

## 4. Kết quả kiểm thử sau lần chỉnh sửa cuối cùng

### 4.1 Migration, Syntax & Bộ test tự động B07 + Regression
- **Migration CT-08**: `bench --site shd-test.localhost migrate` chạy 2 lần liên tiếp → **PASS** (exit `0`).
- **Syntax**: `node --check operations.js` & `py_compile` (`alerts.py`, `install.py`, `tasks.py`, `hooks.py`, `security.py`, `service_queries.py`, `test_b07_alerts_notifications.py`) → **PASS**.
- **Bộ test B07 (`smart_helpdesk.tests.test_b07_alerts_notifications.run`)**: **PASS** (`=== ALL B07 ALERTS, DEDUP, CONCURRENCY, PERMISSION & REVOCATION TESTS PASSED ===`):
  - Site cô lập `bqu7vavk4n` (`req_resp_late: ncq86dubo7`, `pm_occ_over: nd3gkhkipr`, `finding_over: nd3fqbsvck`, `ag_exp: ncm4as3fnp`).
  - Xác minh đủ cả 6 rule (`SLA_RESPONSE`, `SLA_RESTORATION`, `SUPPLY_ETA` với mock IC-03, `PM_DUE`, `FINDING_DUE`, `AGREEMENT_EXPIRY`); loại trừ `req_safe` chưa đến ngưỡng, loại trừ hợp đồng đã có bản `Active` kế tiếp, bỏ qua `SUPPLY_ETA` khi `eta=None`.
  - **Concurrency race** (2 MariaDB threads song song qua `ThreadPoolExecutor` + `Barrier(2)`): `race_sent = 28`, `race_dedup = 28`, `0` lỗi, `0` bản ghi trùng (bắt cả `DuplicateEntryError` & `UniqueValidationError` từ `shd_notification_dedup_unique`).
  - **Idempotency & Lifecycle**: chạy lại `sent=0`; tăng `revision` không gửi lại; đổi `eta` phát thông báo mới; hoàn tất ca ngừng nhắc; đổi `service_owner` gửi đúng `owner_a2`; nhắc lại ở `+25h`/`+49h` và ngừng khi đạt `max_reminders=3` ở `+75h`; lỗi `QueryDeadlockError` đánh dấu `PARTIAL_ERROR` (`retryable_errors=1`) rồi retry thành công; `0` lỗi `send_notification_email`.
  - **Thu hồi quyền**: `owner_a1` bị thu hồi grant không nhận cảnh báo mới, `get_user_notifications` che toàn bộ mô tả & link cũ, `frappe.has_permission("Notification Log", "read", ...)` trả `False`, `Notification Log.title` không lộ `B07`/`Expiring`, và `disp_b` (Khách B) không thấy bất kỳ cảnh báo nào của Khách A.
- **Regression sau chỉnh sửa cuối**:
  - `test_calendar.py` (`unittest`): **PASS** (`Ran 5 tests OK`).
  - `smart_helpdesk.tests.test_b06_kpi_dashboard.run`: **PASS** (`snap_v1: nh9p94p2uf`, `snap_v2: nhkdl5siaq`).
  - `smart_helpdesk.tests.test_b05_equipment_pm.run`: **PASS** (`eq_a: ni8kgdm1ll`, `race_results` 2/2).
  - `smart_helpdesk.tests.test_b04_technician_flow.run`: **PASS** (`wo1: njn68plqjj`, `bin 26.0 -> 25.0`).
  - `smart_helpdesk.tests.test_b03_dispatch_schedule.run`: **PASS** (`6/6` + live MariaDB concurrency).
  - `smart_helpdesk.tests.integration.BusinessIntegration` (`test_08_pm_period_and_finding_lifecycle`, `test_19_scheduler_uses_scoped_identity_and_is_repeatable`): **PASS** (`Ran 2 tests in 2.086s OK`).

### 4.2 Kiểm thử trình duyệt (`http://shd-test.localhost:8000` qua `browser` subagent)
- **`acc.dispatch@example.invalid` (Desktop `1280×800` & Mobile `375×812`)**:
  - Mở `Cảnh báo & Thông báo` trên `/desk/shd-request` (`unread_count: 14`, phân trang `1–10 / 14`, `11–14 / 14`, lọc `UNREAD`/`PM_DUE`), đánh dấu đã đọc `e61chn134t` (`unread 14 -> 13`) mà `SHD Request` vẫn giữ nguyên `Status: Ready, Revision: 3`, mở thẳng `e61chn134t` và `e6kfsu0o9g`.
  - Panel `Giám sát Job Cảnh báo & Policy` hiển thị các lượt chạy lưu bền vững (`Run 9392611d35ee · SUCCESS ...`, `C03 ETA: PENDING_INTEGRATION`) và ẩn nút trigger thủ công đối với Dispatcher.
  - Mobile `375×812`: container `317.6px`, khối nút hành động wrap xuống `8.0px` dưới khối nội dung (`568.0 >= 560.0`), không chồng lấp badge/chữ và không tràn ngang.
- **`b07.owner1@example.invalid` (tài khoản vừa bị thu hồi quyền)**:
  - Trong `Trung tâm Cảnh báo SHD`: tất cả `12` bản ghi lịch sử hiển thị `Không thể mở (ngoài scope hiện tại)` + mô tả che hoàn toàn và không có link mở hồ sơ.
  - Trên `/desk/notification-log`: tiêu đề chỉ có `[Loại cảnh báo] <ID>`, không lộ subject/tên hợp đồng; mở trực tiếp `/desk/notification-log/lifg0c0a16` và `/desk/shd-request/e61chn134t` đều bị server chặn **`HTTP 403 FORBIDDEN`**.
- **`b07.owner2@example.invalid` (owner mới được bàn giao)**:
  - Thấy `14` bản ghi có nút `Mở ...` hợp lệ, bấm `Đánh dấu tất cả đã đọc` (`HTTP 200 {"marked":"ALL"}`, `unread_count: 0`), mở `/desk/shd-request/e61chn134t` thành công (`Service Owner: b07.owner2@example.invalid`).
- *(Ghi chú môi trường)*: Trong dev server `bench serve` có sẵn 404 `/socket.io/` nền; không có lỗi JS ứng dụng. Khi log in lần đầu sau seed CLI trên `/desk`, chuông Frappe native dùng `GET get_notification_logs` có `@http_cache(60s)` trong khi badge sidebar & `/desk/notification-log` & B07 Modal (`POST`) hiển thị tức thì `14` bản ghi.
