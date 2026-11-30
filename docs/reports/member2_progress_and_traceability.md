# Theo dõi tiến độ Thành viên 2, Contract Traceability Matrix & Dependency Report

Cập nhật: 30/11/2026 · Nhánh hiện tại: `codex/b06-kpi-dashboard`

---

## 1. Progress Tracker (Thành viên 2: M02, M03, M04, M08)

| Task | Module | Trạng thái | Nhánh / Commit | Ghi chú nghiệm thu |
|---|---|---|---|---|
| **B01** — Smoke test Desk & sửa lỗi UI theo vai trò | M02/M03/M04/M08 | **DONE** | `codex/b01-smoke-test` (`9cdbc08`) | Sửa mặc định dialog, xử lý lỗi form, auto-reload form, pre-load checklist PM. |
| **B02** — Tiếp nhận & hàng đợi SLA/ETA | M02 | **DONE** | `codex/b02-sla-queue` (`5886942`, `bdbf601`, `8d3f416`) | Màn hình 12 cột, 6 trạng thái SLA, phân trang server, chống tampering, IC-06 `list_attention_items`. |
| **B03** — Lịch điều phối & cập nhật lịch | M03 | **DONE** | `codex/b03-dispatch-schedule` (`1854bf5`) | Timeline KTV × ngày, precheck, `assign` + `expected_revision` (`STALE_VERSION`), live MariaDB concurrency + Desk browser verified; chờ nối IC-02 thật khi C01 xong. |
| **B04** — Luồng KTV & bằng chứng hiện trường | M03 | **DONE** | `codex/b04-technician-flow` (`de47f79`) | `get_technician_workspace`, `upload_evidence` (`is_private=1`), `get_evidence_files`, UI `openTechnicianWorkspace` desktop + mobile (`375×812` không tràn ngang, đồng bộ `server_now_local`), tách `restore` vs `accept_work`, che `unit_cost`/`cost_rate`/giá dự toán; kiểm thử backend, HTTP `/private/files/` & trình duyệt mobile/desktop PASS. |
| **B05** — Hồ sơ máy & PM vận hành được | M04 | **DONE** (staging A06 **PENDING_INTEGRATION**) | `codex/b05-equipment-pm` (`7cd8169`) | `get_equipment_directory`, `get_equipment_profile`, `get_pm_workspace`, `openEquipmentProfile`, `openPmWorkspace` (desktop & mobile `375×812`), checklist số đo `0` vs `null`, multi-finding, `postpone_pm` giữ `due_original`, `classify_finding` → `create_work_order`, IC-06 `PM`/`FINDING`, scheduler `generate_due_pm` + live MariaDB race PASS. Xác minh scheduler với cấu hình A06 thật trên staging đánh dấu `PENDING_INTEGRATION`. |
| **B06** — Dashboard & drill-down KPI | M08 | **DONE** (IC-04 / C04 **PENDING_INTEGRATION**) | `codex/b06-kpi-dashboard` (hiện tại) | `get_kpi_dashboard`, `get_kpi_drilldown`, `openKpiDashboard` (desktop & mobile `375×812`): 4 trụ cột SLA/FTFR/PM + Finance Cohort tách Draft (`docstatus=0`) / Submitted (`1`) / Cancelled (`2`), revision bất biến `auto_revision` (`delta_vs_previous`), phân trang drill-down server, cô lập `LIVE_OPERATIONAL` cho Dispatcher và cross-customer/scope check; đối soát `test_b06_kpi_dashboard` + Browser E2E PASS; chờ C04 `finance_queries`. |
| **B07** — Cảnh báo & notification có người nhận | M02/M04/M08 | **NOT_STARTED** | — | Chưa chuyển sang (giữ đúng ranh giới task). |

---

## 2. Contract Traceability Matrix (Phạm vi Thành viên 2 tới B06)

| Contract / Invariant | Yêu cầu chính | Thành phần cài đặt | Kiểm chứng | Trạng thái |
|---|---|---|---|---|
| **Mục 3.2 `SourceRef` & 3.3 `Envelope`** | `contract_version: "1.0"`, `observed_at` UTC, `timezone`, `SourceRef(doctype, name, revision, modified)` | `sla.py`, `service_queries.py` | `test_b02_sla_queue`, `test_b03`, `test_b04`, `test_b05` | **DONE** |
| **Mục 4.1 `api.execute`** | `POST`, `Content-Type: application/json`, `idempotency_key` 8–160 ký tự, chỉ báo UI thành công sau receipt | `operations.js` (`executeCommand`), `api.py` | `http_smoke.run`, `test_b03`, `test_b04`, `test_b05`, Desk browser tests | **DONE** |
| **Mục 4.2 `STALE_VERSION`** | Chống ghi đè khi WO đã đổi từ lúc mở UI | `operations.py: assign(expected_revision)` + UI reload button | `test_b03` Test 2 & Test 6b (live MariaDB race) | **DONE** |
| **Mục 5 #1 (`WorkSource` XOR)** | Tra thiết bị qua `SHD Work Source` (`INCIDENT`, `SERVICE_REQUEST`, `PM_OCCURRENCE`), không join đoán | `service_queries.py` (`_batch_work_order_context`, `_equipment_work_orders_query`) | `test_b03`, `test_b04`, `test_b05`, `integration.test_02` | **DONE** |
| **Mục 5 #2 (Server re-check)** | API đọc chỉ hỗ trợ; `assign`, `complete_pm`, `postpone_pm`, `classify_finding` tái kiểm dưới `FOR UPDATE` | `service_queries.py`, `operations.py`, `maintenance.py` | `test_b03`, `test_b05` | **DONE** |
| **Mục 5 #4 (Wait & No pause)** | Giữ `waits` không gộp thành 1 ETA giả; `No pause` vẫn báo trễ nếu quá hạn | `sla.py: active_waits_by_request`, `operations.js` | `test_b02` Test 2 & Test 7 | **DONE** |
| **Mục 5 #5 (Hold expiry)** | Hold hết hạn trước `needed_at` vẫn tính vào held nhưng không đạt sẵn sàng; không `consume` hold hết hạn | `service_queries._batch_material_readiness`, `inventory.consume` | `test_b03` Test 3, `test_b04_technician_flow` | **DONE** |
| **Mục 5 #10 (Permission query)** | Read dùng `get_query(..., ignore_permissions=False)`, không lọc ở browser; private `File`; tương thích vật tư kiểm `Inventory` | `sla.py`, `service_queries.py` (`get_equipment_directory`, `get_equipment_profile`, `get_pm_workspace`) | `test_b02` Test 6, `test_b03` Test 5, `test_b04`, `test_b05` | **DONE** |
| **D06 (Tách M03 vs M06/M07)** | KTV không thấy `unit_cost`, `cost_rate`, giá/dòng dự toán; không có nút `accept_work` / `close_request` | `service_queries._estimate_gate_summary`, `_build_wo_execution_detail`, `operations.js` | `test_b04_technician_flow` + Browser E2E (`acc.tech`) | **DONE** |
| **IC-02 (Vật tư cho lịch & KTV)** | Gọi `supply_queries.get_material_readiness(work_order_id, needed_at)`; không lộ kho ngoài scope | `service_queries._batch_material_readiness` (delegates to IC-02 when present + scoped fallback) | Fallback verified in `test_b03` & `test_b04` | **PENDING_INTEGRATION** |
| **IC-06 (`list_attention_items`)** | `POST smart_helpdesk.service_queries.list_attention_items`, tách `RESPONSE`/`RESTORATION`/`PM_ORIGINAL`/`FINDING`, thứ tự chuẩn | `service_queries.py` | `test_b02` Test 8, `test_b05` (`PM`, `FINDING`) | **DONE** |
| **IC-08 (Ma trận persona)** | Dispatcher/Manager thao tác; KTV chỉ xem/tác nghiệp WO mình; Customer/Guest bị chặn; scheduler dùng service user có grant hẹp | `service_queries.py`, `operations.py`, `maintenance.py`, `tasks.py`, `security.py` | `test_b03`, `test_b04`, `test_b05`, Browser E2E (`acc.dispatch`, `acc.tech`) | **DONE** (trên grant fixture hiện tại) |
| **CT-02 (Lịch/KTV + Inventory)** | Kiểm `ready` theo `needed_at`, `consume` trừ tồn `Bin` + `Stock Entry`; tách `release_reservation` | `operations.py`, `inventory.py`, `service_queries.py`, `operations.js` | `test_b03` Test 3, `test_b04` (phát hiện giới hạn `check_material_readiness` khi Visit 2 mở sau khi Visit 1 đã `consume` một phần) | **PARTIAL** (chờ C01 `supply_queries` & xử lý M05 multi-visit partial consume) |
| **CT-06 (PM/Visit/Finding + WorkSource)** | Sinh kỳ lặp không trùng, nhiều finding trong 1 kỳ PM, hoãn giữ `due_original`, ca sửa đi qua `Incident` + `WorkSource`, scheduler service identity | `maintenance.py`, `tasks.py`, `service_queries.py`, `operations.js` | `test_b05_equipment_pm.run`, `integration.test_08` & `test_19`, Browser E2E (`acc.tech`, `acc.dispatch`) | **DONE** (phần bật scheduler staging A06 đánh dấu `PENDING_INTEGRATION`) |
| **IC-04 / CT-04 (KPI & Tài chính Cohort)** | KPI bám `reporting.py` (`ais-p1-v1`), tách Draft/Submitted/Cancelled invoice, không fake cost rate thiếu, nối `finance_queries.get_work_order_finance` khi C04 có | `reporting.py`, `service_queries.py` (`get_kpi_dashboard`, `get_kpi_drilldown`), `operations.js` (`openKpiDashboard`) | `test_b06_kpi_dashboard.run`, `integration.test_11` & `test_13`, Browser E2E (`acc.accounting`, `acc.dispatch`) | **PENDING_INTEGRATION** (M08 KPI & Invoice breakdown cục bộ **DONE**; chờ C04 `finance_queries`) |

---

## 3. Dependency Report

| Dependency | Chủ sở hữu | Tình trạng hiện tại | Ảnh hưởng tới Thành viên 2 | Giải pháp tạm / Bàn giao |
|---|---|---|---|---|
| **A01** — Dữ liệu bàn giao & ngưỡng cảnh báo | Người 1 | Chưa có code/config trên `develop` (`eeecbeb`) | Ngưỡng `DUE_SOON` & bộ dữ liệu demo thật | `sla.due_soon_threshold(due_kind)` đọc `frappe.conf.shd_due_soon_minutes`, fallback 60 phút. |
| **A02** — Thu hẹp grant `All` trong fixture & `File.has_permission` | Người 1 | Chưa có thay đổi trên `develop` | `TECH` trong `acceptance.py` đang giữ grant `"All"`; ngoài ra core Frappe `File.has_permission` cho phép `doc.owner == user` | B04 đã ẩn hoàn toàn `amount`/`lines`/`rate`, `unit_cost`, `cost_rate`; `tech2`/`cust_b`/`Guest` bị chặn HTTP 403 trên `/private/files/...`; ghi nhận trường hợp `doc.owner` cho Người 1 rà soát. |
| **A06** — Cấu hình Service Identity & Scheduler trên Staging | Người 1 | Đã kiểm chứng logic trong `tasks.py` với `b05.scheduler@example.invalid` trên `shd-test.localhost`; chưa có cấu hình staging thật từ A06 | Xác minh `bench enable-scheduler` và `shd_scheduler_user` / `shd_pm_max_per_run` trên môi trường vận hành thật | Đánh dấu **PENDING_INTEGRATION** cho bước vận hành staging; logic nghiệp vụ và concurrency đã test trên site thử. |
| **C01 / IC-02** — `smart_helpdesk.supply_queries.get_material_readiness` | Thành viên 3 | Chưa có file `supply_queries.py` | Cột/chi tiết tình trạng vật tư trong B03 & B04 | `service_queries.py` có adapter tự nối khi `supply_queries` xuất hiện; tạm đọc có kiểm `permits` trên `SHD Reservation`. |
| **M05 (`inventory.check_material_readiness`)** — Tiêu hao một phần qua nhiều Visit | Thành viên 3 | `check_material_readiness` chỉ cộng `remaining_qty` của reservation, chưa cộng `SHD Material Use` đã xuất ở lượt trước | Khi `material_requirements` đòi `qty=2`, Visit 1 `consume(1)` thì Visit 2 `start_visit` bị `inventory.py:87` chặn | Không tự ý sửa `inventory.py` của Thành viên 3; đã ghi nhận để Thành viên 3 xử lý trong M05. |
| **C03 / IC-03** — `supply_queries.get_supply_status` | Thành viên 3 | Chưa có | Cần cho ETA cung ứng trên B02/B07 | Chưa nối (đánh dấu cho đợt ghép C03/B07). |
| **C04 / IC-04** — `finance_queries.get_work_order_finance` | Thành viên 3 | Chưa có file `finance_queries.py` trên `develop` (`eeecbeb`) | Bổ sung thông tin thu chi Payment Entry / phân bổ chi phí mở rộng cho B06 | B06 đọc trực tiếp `SHD KPI Snapshot.metrics.service_cohort_finance` và `Sales Invoice` (`docstatus` 0/1/2) theo quyền; đã cài `_get_ic04_provider()` để tự nối khi C04 sẵn sàng (**PENDING_INTEGRATION**). |
