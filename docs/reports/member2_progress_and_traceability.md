# Theo dõi tiến độ Thành viên 2, Contract Traceability Matrix & Dependency Report

Cập nhật: 30/11/2026 · Nhánh hiện tại: `codex/b07-alerts-notifications`

## Kết quả B08 đang áp dụng

| B01 | B02 | B03 | B04 | B05 | B06 | B07 |
|---|---|---|---|---|---|---|
| PARTIAL | PARTIAL | PARTIAL | PARTIAL | PARTIAL | PARTIAL | PENDING_INTEGRATION |

- [Trạng thái bàn giao theo task](../implementation/member_2_final_completion_report.md) ghi điều kiện còn mở cho từng trạng thái.
- [Ma trận contract](../implementation/member_2_contract_compliance_report.md) có điều khoản, oracle, source, mức tuân thủ và 17 phát hiện của B08.
- [Dependency report](../implementation/member_2_integration_status.md) đối chiếu bên cung cấp A01–A07 và C01–C04.
- [Test plan và kết quả chạy](../implementation/member_2_regression_test_report.md) ghi môi trường, lệnh, phạm vi PASS và các ca chưa xác minh.

Các mục 1–3 dưới đây lưu trạng thái báo cáo trước B08 để truy xuất bằng chứng lịch sử của từng task. Khi quyết định ghép nhánh, dùng kết quả B08 ở trên.

---

## 1. Progress Tracker (Thành viên 2: M02, M03, M04, M08)

| Task | Module | Trạng thái | Nhánh / Commit | Ghi chú nghiệm thu |
|---|---|---|---|---|
| **B01** — Smoke test Desk & sửa lỗi UI theo vai trò | M02/M03/M04/M08 | **DONE** | `codex/b01-smoke-test` (`9cdbc08`) | Sửa mặc định dialog, xử lý lỗi form, auto-reload form, pre-load checklist PM. |
| **B02** — Tiếp nhận & hàng đợi SLA/ETA | M02 | **DONE** | `codex/b02-sla-queue` (`5886942`, `bdbf601`, `8d3f416`) | Màn hình 12 cột, 6 trạng thái SLA, phân trang server, chống tampering, IC-06 `list_attention_items`. |
| **B03** — Lịch điều phối & cập nhật lịch | M03 | **DONE** | `codex/b03-dispatch-schedule` (`1854bf5`) | Timeline KTV × ngày, precheck, `assign` + `expected_revision` (`STALE_VERSION`), live MariaDB concurrency + Desk browser verified; chờ nối IC-02 thật khi C01 xong. |
| **B04** — Luồng KTV & bằng chứng hiện trường | M03 | **DONE** | `codex/b04-technician-flow` (`de47f79`) | `get_technician_workspace`, `upload_evidence` (`is_private=1`), `get_evidence_files`, UI `openTechnicianWorkspace` desktop + mobile (`375×812` không tràn ngang, đồng bộ `server_now_local`), tách `restore` vs `accept_work`, che `unit_cost`/`cost_rate`/giá dự toán; kiểm thử backend, HTTP `/private/files/` & trình duyệt mobile/desktop PASS. |
| **B05** — Hồ sơ máy & PM vận hành được | M04 | **DONE** (staging A06 **PENDING_INTEGRATION**) | `codex/b05-equipment-pm` (`7cd8169`) | `get_equipment_directory`, `get_equipment_profile`, `get_pm_workspace`, `openEquipmentProfile`, `openPmWorkspace` (desktop & mobile `375×812`), checklist số đo `0` vs `null`, multi-finding, `postpone_pm` giữ `due_original`, `classify_finding` → `create_work_order`, IC-06 `PM`/`FINDING`, scheduler `generate_due_pm` + live MariaDB race PASS. Xác minh scheduler với cấu hình A06 thật trên staging đánh dấu `PENDING_INTEGRATION`. |
| **B06** — Dashboard & drill-down KPI | M08 | **DONE** (IC-04 / C04 **PENDING_INTEGRATION**) | `codex/b06-kpi-dashboard` (`06236ac`) | `get_kpi_dashboard`, `get_kpi_drilldown`, `openKpiDashboard` (desktop & mobile `375×812`): 4 trụ cột SLA/FTFR/PM + Finance Cohort tách Draft (`docstatus=0`) / Submitted (`1`) / Cancelled (`2`), revision bất biến `auto_revision` (`delta_vs_previous`), phân trang drill-down server, cô lập `LIVE_OPERATIONAL` cho Dispatcher và cross-customer/scope check; đối soát `test_b06_kpi_dashboard` + Browser E2E PASS; chờ C04 `finance_queries`. |
| **B07** — Cảnh báo & notification có người nhận | M02/M04/M08 | **DONE** (C03 ETA & staging A06 **PENDING_INTEGRATION**) | `codex/b07-alerts-notifications` (hiện tại) | `alerts.py` 6 rules (`SLA_RESPONSE`, `SLA_RESTORATION`, `SUPPLY_ETA` adapter IC-03, `PM_DUE`, `FINDING_DUE`, `AGREEMENT_EXPIRY`), `tasks.dispatch_due_alerts` (`shd_notification_user`), `UNIQUE INDEX shd_notification_dedup_unique` chống race + nhắc theo chu kỳ, `get_user_notifications` + `notification_has_permission` chặn/che khi thu hồi quyền, `openNotificationsCenter` (desktop & mobile `375×812`); Email/SMTP ghi nhận là phần mở rộng. |

---

## 2. Contract Traceability Matrix (Phạm vi Thành viên 2 tới B07)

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
| **IC-07 / CT-07 (Job cảnh báo & quyền người nhận)** | 6 rules cảnh báo, người nhận động theo scope, dedup key không chứa revision, DB UNIQUE guard chống race, thu hồi quyền che/chặn, `SUPPLY_ETA` qua IC-03 | `alerts.py`, `tasks.py`, `hooks.py`, `install.py`, `security.py`, `service_queries.py`, `operations.js` | `test_b07_alerts_notifications.run` (kể cả live MariaDB 2-thread race `28/28`), Browser E2E (`acc.dispatch`, `b07.owner1` revoked, `b07.owner2`) | **DONE** (phần `SUPPLY_ETA` thật chờ C03 **PENDING_INTEGRATION**; staging A06 chờ Người 1) |

---

## 3. Dependency Report

| Dependency | Chủ sở hữu | Tình trạng hiện tại | Ảnh hưởng tới Thành viên 2 | Giải pháp tạm / Bàn giao |
|---|---|---|---|---|
| **A01** — Dữ liệu bàn giao & ngưỡng cảnh báo | Người 1 | Chưa có code/config trên `develop` (`eeecbeb`) | Ngưỡng `DUE_SOON`, `shd_agreement_expiry_days` & chính sách nhắc lại D04 | Đọc `shd_due_soon_minutes`, `shd_agreement_expiry_days`, `shd_alert_policy` từ `frappe.conf` kèm nhãn `fallback_pending_a01_d04`. |
| **A02** — Thu hẹp grant `All` trong fixture & `File.has_permission` | Người 1 | Chưa có thay đổi trên `develop` | `TECH` trong `acceptance.py` đang giữ grant `"All"`; ngoài ra core Frappe `File.has_permission` cho phép `doc.owner == user` | B04 đã ẩn hoàn toàn `amount`/`lines`/`rate`, `unit_cost`, `cost_rate`; B07 bổ sung `notification_has_permission` chặn đọc `Notification Log` khi grant nguồn bị thu hồi. |
| **A06** — Cấu hình Service Identity & Scheduler trên Staging | Người 1 | Đã kiểm chứng logic trong `tasks.py` với `b05.scheduler@example.invalid` và `b07.notifier@example.invalid` trên `shd-test.localhost`; chưa có cấu hình staging thật từ A06 | Xác minh `bench enable-scheduler`, `shd_scheduler_user`, `shd_notification_user`, `shd_alert_max_per_run`, SMTP (nếu bật kênh email) trên staging | Đánh dấu **PENDING_INTEGRATION** cho bước vận hành staging và mở rộng SMTP. |
| **C01 / IC-02** — `smart_helpdesk.supply_queries.get_material_readiness` | Thành viên 3 | Chưa có file `supply_queries.py` | Cột/chi tiết tình trạng vật tư trong B03 & B04 | `service_queries.py` có adapter tự nối khi `supply_queries` xuất hiện; tạm đọc có kiểm `permits` trên `SHD Reservation`. |
| **M05 (`inventory.check_material_readiness`)** — Tiêu hao một phần qua nhiều Visit | Thành viên 3 | `check_material_readiness` chỉ cộng `remaining_qty` của reservation, chưa cộng `SHD Material Use` đã xuất ở lượt trước | Khi `material_requirements` đòi `qty=2`, Visit 1 `consume(1)` thì Visit 2 `start_visit` bị `inventory.py:87` chặn | Không tự ý sửa `inventory.py` của Thành viên 3; đã ghi nhận để Thành viên 3 xử lý trong M05. |
| **C03 / IC-03** — `supply_queries.get_supply_status` | Thành viên 3 | Chưa có file `supply_queries.py` trên `develop` (`eeecbeb`) | Nguồn ETA cung ứng thật cho `SUPPLY_ETA` trong B07 (và cột ETA trên B02) | `_get_ic03_provider()` sẵn sàng tự nối `supply_queries.get_supply_status`; không coi `eta=None` là quá hạn; đánh dấu **PENDING_INTEGRATION** (đã kiểm adapter bằng mock IC-03 trong `test_b07`). |
| **C04 / IC-04** — `finance_queries.get_work_order_finance` | Thành viên 3 | Chưa có file `finance_queries.py` trên `develop` (`eeecbeb`) | Bổ sung thông tin thu chi Payment Entry / phân bổ chi phí mở rộng cho B06 | B06 đọc trực tiếp `SHD KPI Snapshot.metrics.service_cohort_finance` và `Sales Invoice` (`docstatus` 0/1/2) theo quyền; đã cài `_get_ic04_provider()` để tự nối khi C04 sẵn sàng (**PENDING_INTEGRATION**). |
