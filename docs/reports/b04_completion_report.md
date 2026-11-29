# Báo cáo hoàn thành Task B04 — Luồng Kỹ thuật viên & Bằng chứng hiện trường

- **Nhánh Git**: `codex/b04-technician-flow` (tách từ `codex/b03-dispatch-schedule` `1854bf5`, đã bao gồm `develop` `eeecbeb`)
- **Ngày hoàn thành**: 30/11/2026
- **Phạm vi**: Thành viên 2 — Module M03 (`SHD Work Order`, `SHD Visit`, `SHD Time Log`, `SHD Material Use`, `SHD Reservation`, Private `File`, Callback/FTFR awareness)

---

## 1. Thành phần đã triển khai

### 1.1 Backend (`apps/smart_helpdesk/smart_helpdesk/service_queries.py`)
- **`get_technician_workspace(work_order_id=None, status=None, include_completed=False)`** (`POST`):
  - Kiểm tra vai trò `SCHEDULE_ROLES`; KTV thuần túy (`AIS Field Technician` không có `AIS Dispatcher`/`AIS Service Manager`) bị khóa `technician == user` kết hợp `frappe.qb.get_query(..., ignore_permissions=False)`.
  - Trả về Envelope chuẩn hợp đồng (`contract_version: "1.0"`, `observed_at`, `timezone`, `server_now_local`) cùng danh sách WO và chi tiết `detail` (`visits`, `reservations`, `wo_attachments`, `estimate_gate`, `workflow_state`, `callback_context`).
  - **D06 / Bảo mật tài chính**: Tuyệt đối không select hay trả `SHD Material Use.unit_cost`, `SHD Time Log.cost_rate`, hoặc dòng/giá trị tiền của `SHD Estimate`.
  - Tách bạch trạng thái kỹ thuật (`Technically complete`, `awaiting_customer_acceptance=True`, `can_accept_work=False`) với nghiệm thu khách hàng (`accept_work`) và đóng ca (`close_request`).
  - Hiển thị read-only ngữ cảnh Callback & FTFR (`_batch_callback_and_visit_counts`).
- **`upload_evidence(attached_to_doctype, attached_to_name, is_private=1, content_base64=None, file_name=None)`** (`POST`):
  - Chặn mọi file không phải `is_private == 1`, sai extension (chỉ cho `.jpg,.jpeg,.png,.gif,.webp,.pdf,.txt,.csv`), file rỗng hoặc vượt `MAX_EVIDENCE_BYTES` (10MB).
  - Kiểm tra `read(doctype, docname, "operate")`, đúng KTV được gán (nếu là KTV thuần túy) và đúng trạng thái hợp lệ (`SHD Visit` phải đang `Started`; `SHD Work Order` phải `Assigned` hoặc `In progress`).
  - Hỗ trợ cả `multipart/form-data` (trình duyệt desktop/mobile) và `content_base64` JSON; đi qua hook `File.validate -> security.protect_file`.
- **`get_evidence_files(work_order_id)`** (`POST`): Liệt kê file riêng tư (`is_private=1`) thuộc `SHD Work Order` và các `SHD Visit` trong phạm vi quyền `read`.

### 1.2 Giao diện Desk Responsive (`apps/smart_helpdesk/smart_helpdesk/public/js/operations.js`)
- **`openTechnicianWorkspace(refreshParent, initialWorkOrder)`** gắn vào nút **`Tác nghiệp KTV`** trên Form & List của `SHD Work Order`, `SHD Visit`, `SHD Time Log` và export qua `window.shd_operations`.
- **Responsive Desktop & Mobile (`375×812`)**: CSS Grid (`.shd-tech-grid`, `.shd-tech-row-2`, `.shd-tech-row-3`) tự gập về 1 cột trên `<768px`, ràng buộc `min-width: 0; max-width: 100%` cho `<select>`, `<input type="file">`, `overflow-x: hidden` trên `.shd-tech-card` để tránh tràn ngang sau khi danh sách file và lịch sử lượt đi hiển thị.
- **Đồng bộ đồng hồ server (`server_now_local`)**: Tính `serverClockDeltaMs` từ `wsData.server_now_local` giúp các ô `occurred_at` điền sẵn khớp múi giờ site trên server, tránh lỗi `"Business event cannot be in the future"` khi múi giờ trình duyệt khác server.
- **Hướng dẫn quy trình 5 bước**:
  1. `start_visit` -> 2. `upload_evidence` (`is_private=1`) & `consume` vật tư giữ chỗ (kèm giải thích tách biệt với `release_reservation`) -> 3. `finish_visit` (`Completed` hoặc `Incomplete`) -> 4. `log_time` -> 5. `restore` (`Technically complete`, không hiển thị nút `accept_work` cho KTV).
  - Khoá gửi trùng `isSubmitting` và giữ `idempotency_key` theo ý định (`b04-<uuid>`).

### 1.3 Kiểm thử (`apps/smart_helpdesk/smart_helpdesk/tests/test_b04_technician_flow.py`)
- Bao phủ: single-visit có `consume` (`Stock Entry Material Issue`, trừ `Bin`, kiểm không lộ `unit_cost`/`cost_rate`/giá `SHD Estimate`, chặn KTV gọi `release_reservation`/`accept_work`/`close_request`, khách hàng gọi `accept_work`), multi-visit (`Incomplete` -> chặn `restore` -> `Completed` -> `restore`, `visit_count=2`, `multi_visit=True`), Callback context read-only, idempotency & `IDEMPOTENCY_CONFLICT`, giữ chỗ hết hạn, từ chối upload công khai/extension cấm/file rỗng, cô lập KTV khác & Khách hàng B, thu hồi `SHD Access Grant`, và hàm `prepare_b04_browser_test()`.

---

## 2. Kết quả kiểm thử đã quan sát

1. **Syntax check** (sau chỉnh sửa cuối):
   - `node --check apps/smart_helpdesk/smart_helpdesk/public/js/operations.js`: **PASS** (exit 0).
   - `env/bin/python -m py_compile service_queries.py test_b04_technician_flow.py`: **PASS** (exit 0).
2. **Backend B04 (`bench --site shd-test.localhost execute smart_helpdesk.tests.test_b04_technician_flow.run`)** (sau chỉnh sửa cuối):
   - **PASS** (`=== ALL B04 AUTOMATED TESTS PASSED SUCCESSFULLY ===`; `bin_before: 22.0 -> bin_after: 21.0`).
3. **Truy cập HTTP trực tiếp `/private/files/...` (`check_private_http.py` trên `http://shd-test.localhost:8000`)**:
   - `acc.tech@example.invalid` (KTV được giao): **HTTP 200** (67 bytes).
   - `b03.tech2@example.invalid` (KTV khác): **HTTP 403**.
   - `acc.customer.b@example.invalid` (Khách hàng B): **HTTP 403**.
   - `Guest` (chưa đăng nhập): **HTTP 403**.
4. **Kiểm thử trình duyệt thực tế (`http://shd-test.localhost:8000` qua `browser` subagent, vai trò `acc.tech@example.invalid`)**:
   - **Mobile `375×812` trên WO `d54r7ir1fs`**: `start_visit` -> upload `field_photo.png` (`is_private=1`, HTTP 200) -> `consume(1)` trên `d58dt4o0nd` (`SHD Material Use jkntvus63t`, `MAT-STE-2026-00017`, `Consumed`) -> kiểm tràn ngang sau khi render history/select (`body: 375.2px`, `.modal-body: 347.6px`, `.shd-tech-ws: 317.6px`, `<select class="tech-log-visit">: 292px`, **0 phần tử vượt `375.5px`**) -> `finish_visit` với `.tech-finish-at` mặc định theo server (`HTTP 200`) -> `log_time(0.5h)` (`HTTP 200`) -> `restore` với `.tech-restore-at` mặc định (`HTTP 200`, `Technically complete`, **0 nút `accept_work`**).
   - **Multi-visit trên WO `d5btdi8c5b`**: Visit #1 `Incomplete` (`restore` bị ẩn) -> Visit #2 `Completed` -> `restore` (`Technically complete`, hiển thị `Số lượt Visit: 2 · Nhiều lượt xử lý (ảnh hưởng FTFR)`).
   - **Desktop `1280×800` + Reload**: Dữ liệu cả 2 WO bảo toàn từ MariaDB sau `page.reload()`.
5. **Regression suite sau chỉnh sửa cuối**:
   - `test_b03_dispatch_schedule.run`: **PASS** (6/6 + live MariaDB concurrency races).
   - `smart_helpdesk.tests.test_calendar`: **PASS** (`Ran 5 tests in 0.001s OK`).
   - `test_b02_sla_queue.run`: Chạy PASS 8/8 ở đầu đợt B04; ở lần chạy gộp sau nhiều lượt tạo dữ liệu thử tích lũy trên `shd-test.localhost`, Test 3 (`get_sla_queue(sla_status="overdue_response", page_length=50)`) hụt tìm `req_overdueresp` do tổng số request test tích lũy chưa `acknowledge` trên DB thử nghiệm vượt quá trang đầu 50 dòng.

---

## 3. Vấn đề tồn đọng & Bàn giao liên module

- **`inventory.check_material_readiness` (M05 — Thành viên 3) [PARTIAL]**: Khi một Work Order có `material_requirements` đòi số lượng `2`, nếu Visit #1 đã `consume(1)` (để lại `remaining_qty = 1`), lần mở Visit #2 (`operations.start_visit`) sẽ bị `inventory.check_material_readiness` từ chối vì hàm này mới cộng `remaining_qty` của reservation mà chưa cộng phần `SHD Material Use` đã xuất ở lượt trước. Thành viên 2 không tự sửa `inventory.py` và bàn giao điểm này cho Thành viên 3 rà soát.
- **IC-02 (`supply_queries.get_material_readiness`) [PENDING_INTEGRATION]**: Thành viên 3 chưa tạo `supply_queries.py`; B04 đang dùng fallback đọc `SHD Reservation` có kiểm `permits`.
- **A02 (`File.has_permission` cho `doc.owner`)**: Core Frappe `File.has_permission` cho phép `doc.owner == user` bất kể thu hồi grant về sau; mọi người dùng khác (`tech2`, `cust_b`, `Guest`) đều đi qua `security.permits` và nhận HTTP 403.
