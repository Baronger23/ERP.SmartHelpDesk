# Báo cáo hoàn thành Task B03 — Lịch điều phối và cập nhật lịch (M03)

**Ngày báo cáo:** 30/11/2026  
**Nhánh Git:** `codex/b03-dispatch-schedule`  
**Phạm vi:** Thành viên 2 — Module M03 (`SHD Work Order`, `SHD Technician`, `assign`)  
**Phiên bản Contract đối chiếu:** `docs/implementation/contract_tich_hop_nhom_3_nguoi.md` (`0.1`), `docs/design/05_domain_workflow_contracts.md` (`3.0`), `docs/design/modules/m03_dieu_phoi_va_tac_nghiep.md`

---

## 1. Phân loại trạng thái từng hạng mục

| Hạng mục | Trạng thái | Ghi chú & bằng chứng |
|---|---|---|
| API đọc lịch điều phối theo khoảng ngày & KTV (`service_queries.get_dispatch_schedule`) | **DONE** | Giới hạn cửa sổ `<= 31 ngày`, batch queries (không N+1), ép `ignore_permissions=False`, trả envelope `1.0` + `SourceRef`. |
| API tiền kiểm ứng viên & vật tư (`service_queries.check_dispatch_candidates`) | **DONE** | Kiểm tra kỹ năng, khả dụng, user active, xung đột booking và vật tư theo `needed_at = ends_at`. |
| Nối & nâng cấp an toàn concurrency cho command `assign` (`operations.py`) | **DONE** | Tái sử dụng command `assign`, khóa `FOR UPDATE` trên WO/Technician/conflict/Bin, bổ sung `expected_revision` (`STALE_VERSION`) và kiểm user `enabled = 1`. |
| Giao diện Lịch điều phối Frappe Desk (`openDispatchSchedule` trong `operations.js`) | **DONE** | Timeline KTV × ngày, backlog chờ/đã gán, bộ lọc đa chiều, chi tiết WO/vật tư, precheck, gán/đổi KTV, guard chống submit lặp, loading/empty/error state. Đã sửa lỗi `frappe.datetime.add_to_date` và chuyển lệnh ghi sang `Content-Type: application/json`. |
| Đổi lịch / đổi KTV ở trạng thái cho phép (`Planned`, `Assigned`) và giải phóng lịch cũ | **DONE** | Chuyển KTV/slot giải phóng slot cũ ngay lập tức, bảo toàn lịch cũ khi thao tác thất bại, chặn đổi KTV khi `In progress`. |
| Kiểm thử tự động + Live MariaDB Concurrency + HTTP + Browser UI | **DONE** | `test_b03_dispatch_schedule.run` (6/6 + 2 race tests live MariaDB), `test_b02_sla_queue.run` (8/8), `test_calendar` (5/5), `integration.run_concurrency` (PASS), `http_smoke` (PASS), và browser test thật trên `shd-test.localhost:8000`. |
| Tích hợp endpoint vật tư IC-02 (`supply_queries.get_material_readiness`) | **PENDING_INTEGRATION** | `smart_helpdesk/supply_queries.py` của Thành viên 3 (C01) chưa tồn tại trên nhánh; đã cài adapter tự động nhận nếu có và fallback kiểm quyền `SHD Reservation` theo đúng quy tắc IC-02. |
| Baseline `integration.test_14_purchase_partial_receipt_reject_and_retry` & `ai_context.run` | **NOT_VERIFIED / PRE-EXISTING** | `test_14` lỗi tiền tệ `INR to VND` thuộc M06/fixtures có sẵn trước B03; `ai_context.run` gặp `repair_and_pm_history: false` do `shd-test.localhost` tích lũy >5 WO trên `ACC-EQ-001` vượt `LIMIT=5` của test (thuộc AI-1/A01, chạy chuẩn trên site dựng từ trắng). |

---

## 2. Chức năng đã hoàn thành & Contract áp dụng

### 2.1. Backend API & Command Boundary
1. **`smart_helpdesk/operations.py` — Command `assign(work_order_id, technician, starts_at, ends_at, required_skill, expected_revision=None)`**:
   - Giữ nguyên signature tương thích ngược với Phụ lục contract; chỉ bổ sung tham số tùy chọn `expected_revision=None`.
   - Kiểm tra khóa `FOR UPDATE` trên `SHD Work Order` (`work_order()`), kiểm tra `expected_revision` (trả `STALE_VERSION` nếu có người khác cập nhật từ lúc mở UI), chỉ cho phép ở trạng thái `Planned` hoặc `Assigned`, xác minh User `enabled=1`, khóa `SHD Technician` `FOR UPDATE`, kiểm tra `available_from..available_until`, kiểm tra `required_skill` trong `skills`, khóa & kiểm tra xung đột khung giờ giao nhau (`scheduled_start < end AND scheduled_end > start`) trên `tabSHD Work Order`, và kiểm tra `inventory.check_material_readiness(wo, end)`.
   - Mọi thao tác đi qua `POST /api/method/smart_helpdesk.api.execute` với idempotency key 8–160 ký tự, `binding_hash`, transaction savepoint và audit `SHD Command` + `SHD Event` (`WorkOrderAssigned`).

2. **`smart_helpdesk/service_queries.py`**:
   - **`POST smart_helpdesk.service_queries.get_dispatch_schedule`**:
     - Trả envelope chuẩn mục 3.3 (`contract_version: "1.0"`, `observed_at` UTC, `timezone`, `data`), `SourceRef` chuẩn mục 3.2, timestamp ISO 8601 có offset.
     - Giới hạn cửa sổ thời gian tối đa 31 ngày (`window_start..window_end`), không tải toàn bộ lịch sử booking.
     - Truy vấn theo lô (batch queries trên `SHD Technician`, `User`, `SHD Work Order`, `SHD Work Source`, `SHD Incident`, `SHD Request`, `SHD PM Occurrence`, `SHD Equipment`, `SHD Site`, `SHD Reservation`), tránh hoàn toàn N+1 query và truy vết thiết bị đúng qua `SHD Work Source` (Bất biến mục 5 #1).
     - Tích hợp IC-02: tự gọi `smart_helpdesk.supply_queries.get_material_readiness` khi module của Thành viên 3 sẵn sàng; nếu chưa có, dùng fallback có kiểm `permits(..., "read")` cho từng kho (`RESOURCE_UNAVAILABLE` nếu thiếu quyền bất kỳ kho nào, không tự loại kho hay lộ số tồn) và tách riêng `expired_before_needed_at_qty` (Bất biến mục 5 #5).
   - **`POST smart_helpdesk.service_queries.check_dispatch_candidates`**:
     - API tiền kiểm tư vấn cho điều phối viên (không thay thế kiểm tra server của `assign` — Bất biến mục 5 #2), trả chi tiết từng kỹ thuật viên (`has_skill`, `is_available`, `has_conflict`, `conflicting_work_orders`, `eligible`, `reasons`) và `material_readiness` theo `needed_at = ends_at`.

### 2.2. Giao diện Frappe Desk (`smart_helpdesk/public/js/operations.js`)
- Gắn nút **`Lịch điều phối`** trên List view của `SHD Work Order`, `SHD Technician`, `SHD Request` và trên Form view của `SHD Work Order`, `SHD Technician` (tự chọn sẵn WO khi mở từ Form).
- **Lịch KTV × ngày & Backlog:** Hiển thị danh sách KTV khả dụng, kỹ năng, khung làm việc, các booking theo khung giờ kèm mã WO, khách hàng/site, kỹ năng, trạng thái và badge vật tư.
- **Bộ lọc đa chiều:** Khoảng ngày (`Từ ngày` / `Đến ngày`, preset `Hôm nay`, `+3 ngày`, `+7 ngày`), Kỹ thuật viên, Trạng thái WO, Kỹ năng, Mã WO, Khách hàng.
- **Bảng chi tiết & Điều phối:** Hiển thị thông tin nguồn (`Incident`/`Request`/`PM`), thiết bị, lịch hiện tại, chi tiết giữ chỗ vật tư; hỗ trợ `Kiểm tra điều kiện` (precheck) và `Xác nhận phân công` / `Cập nhật lịch / Đổi KTV`.
- **An toàn giao diện & Protocol:** Cờ `isSubmitting` khóa double-submit; giữ cùng `idempotency_key` khi retry lỗi xung đột tạm thời và xoay key khi đổi payload; chỉ báo thành công sau khi nhận receipt hợp lệ từ `api.execute` (gửi `Content-Type: application/json` + `X-Frappe-CSRF-Token`); nút `Tải lại lịch mới nhất` khi gặp `STALE_VERSION`.
- **Sửa lỗi dùng chung phát hiện khi test Desk thật:** Thay `frappe.datetime.add_to_date` (không tồn tại ở client Frappe v16) bằng `addHoursStr()`, và chuyển `submit()` sang `Content-Type: application/json` qua `executeCommand()` để khớp type hint `payload: dict` trên `api.execute`.

---

## 3. Danh sách file đã sửa và tạo mới

| File | Hành động | Mục đích |
|---|---|---|
| [apps/smart_helpdesk/smart_helpdesk/operations.py](file:///d:/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk/apps/smart_helpdesk/smart_helpdesk/operations.py#L210-L240) | Sửa | Thêm `expected_revision=None` (`STALE_VERSION`), kiểm `User.enabled`, giữ nguyên logic `assign` |
| [apps/smart_helpdesk/smart_helpdesk/service_queries.py](file:///d:/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk/apps/smart_helpdesk/smart_helpdesk/service_queries.py#L295-L861) | Sửa | Thêm `get_dispatch_schedule`, `check_dispatch_candidates`, batch enrichment & fallback IC-02 |
| [apps/smart_helpdesk/smart_helpdesk/public/js/operations.js](file:///d:/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk/apps/smart_helpdesk/smart_helpdesk/public/js/operations.js#L89-L175) | Sửa | `executeCommand` (`application/json`), `addHoursStr`, giao diện `openDispatchSchedule` & gắn nút Desk |
| [apps/smart_helpdesk/smart_helpdesk/tests/test_b03_dispatch_schedule.py](file:///d:/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk/apps/smart_helpdesk/smart_helpdesk/tests/test_b03_dispatch_schedule.py) | Tạo mới | Bộ test nghiệp vụ, phân quyền, vật tư, đổi lịch, idempotency và live MariaDB 2-connection race |
| [apps/smart_helpdesk/smart_helpdesk/tests/test_b02_sla_queue.py](file:///d:/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk/apps/smart_helpdesk/smart_helpdesk/tests/test_b02_sla_queue.py) | Sửa nhỏ | Lọc `search="B02 "` và lặp page `IC-06` để không bị trượt trang khi nhiều test chạy trên cùng site |
| [docs/reports/member2_progress_and_traceability.md](file:///d:/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk/docs/reports/member2_progress_and_traceability.md) | Tạo mới | Bảng theo dõi tiến độ Thành viên 2, Contract Traceability Matrix & Dependency Report |

---

## 4. Kết quả kiểm thử thực tế (sau lượt chỉnh sửa code cuối cùng)

### 4.1. Automated Tests & Live MariaDB Concurrency (`shd-test.localhost`)
1. `env/bin/python -m py_compile ...` (4 file Python) và `node --check operations.js`: **exit 0**.
2. `env/bin/python -m unittest smart_helpdesk.tests.test_calendar -v`: **5/5 OK** (`0.001s`).
3. `bench --site shd-test.localhost execute smart_helpdesk.tests.test_b02_sla_queue.run`: **8/8 PASS**.
4. `bench --site shd-test.localhost execute smart_helpdesk.tests.test_b03_dispatch_schedule.run`: **ALL PASS**:
   - Test 1 (Precheck, thiếu kỹ năng, ngoài khung khả dụng, assign hợp lệ, retry cùng key & conflict đổi payload): **PASS**.
   - Test 2 (Chặn slot đã bị chiếm, chặn `STALE_VERSION`, bảo toàn booking cũ khi lỗi, đổi KTV giải phóng slot cũ): **PASS**.
   - Test 3 (Chặn thiếu giữ chỗ vật tư, chặn reservation hết hạn trước `scheduled_end` với `expired_before_needed_at_qty=1.0`, mở khóa sau reserve hợp lệ): **PASS**.
   - Test 4 (Chặn đổi KTV/slot khi WO đã `In progress`): **PASS**.
   - Test 5 (Giới hạn cửa sổ ngày, chặn Customer Portal/Keeper/Guest, KTV chỉ thấy WO của mình và không thấy roster nội bộ, chặn tampering khách hàng & không lộ tồn kho khi thiếu grant Inventory): **PASS**.
   - Test 6 (Live MariaDB 2-connection `ThreadPoolExecutor` + `Barrier(2)`):
     - Tranh chấp 2 WO khác nhau cùng KTV & cùng slot: `slot=[{'outcome': 'Rejected', 'reason': 'Technician is already booked'}, {'outcome': 'Assigned', 'wo': 's2hve7vkce'}]`.
     - Tranh chấp 2 điều phối viên sửa đồng thời cùng 1 WO với `expected_revision=1`: `same_wo=[{'outcome': 'Assigned', 'tech': 'acc.tech@example.invalid', 'rev': 2}, {'outcome': 'Rejected', 'reason': 'STALE_VERSION: Work order booking has changed since you loaded it; refresh and retry'}]`.
   - Document IDs (đợt chạy cuối): `wo1=s1vlppncg9`, `wo2=s200garjm4`, `wo3=s21snc2fft`, `wo_b=s22ddhdo9p`, `race_wo_a=s2gbgue021`, `race_wo_b=s2hve7vkce`, `race_wo_same=s2i1cr2j40`.
5. `bench --site shd-test.localhost execute smart_helpdesk.tests.integration.run_concurrency`: **PASS** (`total_held: 2.0`, 1 `Held` / 1 `Rejected`).
6. `bench --site shd-test.localhost execute smart_helpdesk.tests.http_smoke.run` (chạy trên HTTP server sống trước vòng self-review cuối): **5/5 PASS**.

### 4.2. Kiểm thử giao diện trình duyệt thật (`http://shd-test.localhost:8000`)
Thực hiện bằng tài khoản Điều phối viên `acc.dispatch@example.invalid` (`AIS Dispatcher`) qua `browser` subagent:
- **Đăng nhập & Mở màn hình:** Đăng nhập Desk thành công (sau khi bật `setup_complete` trên site test), mở `/desk/shd-work-order` → nhấn `Lịch điều phối`.
- **Hiển thị dữ liệu:** Lịch hiển thị đúng 3 KTV (`acc.tech@example.invalid`, `b03.tech2@example.invalid`, `b03.tech.elec@example.invalid`), booking đã chiếm `k5c3fvfd7h` (`2026-11-30 09:00 → 11:00`) và WO chờ gán `k5fujjf88n`.
- **Tiền kiểm & Chặn trùng lịch:** Chọn `k5fujjf88n`, thử gán `acc.tech@example.invalid` trùng khung `09:00–11:00` → `Kiểm tra điều kiện` báo `Trùng lịch với k5c3fvfd7h`; nhấn `Xác nhận phân công` nhận banner lỗi đỏ `Từ chối phân công: Technician is already booked`, `k5fujjf88n` giữ nguyên `Planned`.
- **Gán lịch & Reload trang:** Đổi sang `b03.tech2@example.invalid` cùng khung giờ → nhận `Assigned (rev 2)`, hiển thị trên timeline `b03.tech2`; tải lại trang và mở lại `Lịch điều phối` xác nhận trạng thái `Assigned` vẫn còn.
- **Đổi lịch & Giải phóng slot cũ:** Đổi `k5fujjf88n` sang `acc.tech@example.invalid` khung `14:00–16:00` → HTTP 200 (`revision: 3`), booking di chuyển sang `acc.tech` và cột `b03.tech2` trở về `Chưa có booking trong khoảng ngày đã chọn`.
- **Bằng chứng host-verified:** Origin `http://shd-test.localhost:8000`, `blocked_origins: none`, ảnh cuối phiên: `C:/Users/ACER/.gemini/antigravity/brain/6b39207c-e703-4bfd-89f2-54e27841abeb/browser_evidence/10cdd4a0-4c7b-46fc-8f4e-c0164fef0eeb/final_step_85.png`.

---

## 5. Dependency còn thiếu & Đề xuất ngoài phạm vi B03

1. **IC-02 (`smart_helpdesk.supply_queries.get_material_readiness`) — Thành viên 3 (C01):** Chưa tồn tại trong repo; B03 đã có adapter và fallback tuân thủ IC-02. Khi C01 xong chỉ cần đối chiếu lại `CT-02`.
2. **A01/A02 — Người 1:** Bộ dữ liệu bàn giao thật và thu hẹp grant `All` trong fixture nghiệm thu chưa được đẩy lên `develop`.
3. **Đề xuất nghiệp vụ riêng (không tự ý mở rộng trong B03):**
   - Hỗ trợ **gỡ lịch / hoàn trả WO từ `Assigned` về `Planned`** (hiện `assign` chỉ đổi sang KTV/slot khác, chưa có command `unassign`).
   - Hỗ trợ **đổi kỹ thuật viên khi WO đang `In progress`** (cần quyết định nghiệp vụ riêng về xử lý `SHD Visit` đang mở / `SHD Time Log` / reservation đã cấp cho KTV cũ trước khi cho phép chuyển người).
