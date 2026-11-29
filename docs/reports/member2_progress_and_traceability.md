# Theo dõi tiến độ Thành viên 2, Contract Traceability Matrix & Dependency Report

Cập nhật: 30/11/2026 · Nhánh hiện tại: `codex/b03-dispatch-schedule`

---

## 1. Progress Tracker (Thành viên 2: M02, M03, M04, M08)

| Task | Module | Trạng thái | Nhánh / Commit | Ghi chú nghiệm thu |
|---|---|---|---|---|
| **B01** — Smoke test Desk & sửa lỗi UI theo vai trò | M02/M03/M04/M08 | **DONE** | `codex/b01-smoke-test` (`9cdbc08`) | Sửa mặc định dialog, xử lý lỗi form, auto-reload form, pre-load checklist PM. |
| **B02** — Tiếp nhận & hàng đợi SLA/ETA | M02 | **DONE** | `codex/b02-sla-queue` (`5886942`, `bdbf601`, `8d3f416`) | Màn hình 12 cột, 6 trạng thái SLA, phân trang server, chống tampering, IC-06 `list_attention_items` (`8/8` tests PASS). |
| **B03** — Lịch điều phối & cập nhật lịch | M03 | **DONE** | `codex/b03-dispatch-schedule` (hiện tại) | Timeline KTV × ngày, precheck, `assign` + `expected_revision` (`STALE_VERSION`), live MariaDB concurrency + Desk browser verified; chờ nối IC-02 thật khi C01 xong. |
| **B04** — Luồng KTV & bằng chứng hiện trường | M03 | **NOT_STARTED** | — | Chưa chuyển sang (giữ đúng ranh giới task). |
| **B05** — Hồ sơ máy & PM vận hành được | M04 | **NOT_STARTED** | — | Chưa chuyển sang. |
| **B06** — Dashboard & drill-down KPI | M08 | **NOT_STARTED** | — | Chưa chuyển sang. |
| **B07** — Cảnh báo & notification có người nhận | M02/M04/M08 | **NOT_STARTED** | — | Chưa chuyển sang. |

---

## 2. Contract Traceability Matrix (Phạm vi Thành viên 2 tới B03)

| Contract / Invariant | Yêu cầu chính | Thành phần cài đặt | Kiểm chứng | Trạng thái |
|---|---|---|---|---|
| **Mục 3.2 `SourceRef` & 3.3 `Envelope`** | `contract_version: "1.0"`, `observed_at` UTC, `timezone`, `SourceRef(doctype, name, revision, modified)` | `sla.py`, `service_queries.py` | `test_b02_sla_queue`, `test_b03_dispatch_schedule` | **DONE** |
| **Mục 4.1 `api.execute`** | `POST`, `Content-Type: application/json`, `idempotency_key` 8–160 ký tự, chỉ báo UI thành công sau receipt | `operations.js` (`executeCommand`), `api.py` | `http_smoke.run`, `test_b03`, Desk browser test | **DONE** |
| **Mục 4.2 `STALE_VERSION`** | Chống ghi đè khi WO đã đổi từ lúc mở UI | `operations.py: assign(expected_revision)` + UI reload button | `test_b03` Test 2 & Test 6b (live MariaDB race) | **DONE** |
| **Mục 5 #1 (`WorkSource` XOR)** | Tra thiết bị qua `SHD Work Source`, không join đoán | `service_queries.py: _batch_work_order_context` | `test_b03` + `integration.test_02` | **DONE** |
| **Mục 5 #2 (Server re-check)** | API đọc chỉ hỗ trợ; `assign` tái kiểm dưới `FOR UPDATE` | `service_queries.check_dispatch_candidates` (advisory) + `operations.assign` | `test_b03` Test 1, 2, 6 | **DONE** |
| **Mục 5 #4 (Wait & No pause)** | Giữ `waits` không gộp thành 1 ETA giả; `No pause` vẫn báo trễ nếu quá hạn | `sla.py: active_waits_by_request`, `operations.js` | `test_b02` Test 2 & Test 7 | **DONE** |
| **Mục 5 #5 (Hold expiry)** | Hold hết hạn trước `needed_at` vẫn tính vào held nhưng không đạt sẵn sàng | `service_queries._batch_material_readiness`, `inventory.check_material_readiness` | `test_b03` Test 3 | **DONE** |
| **Mục 5 #10 (Permission query)** | Read dùng `get_query(..., ignore_permissions=False)`, không lọc ở browser | `sla.py`, `service_queries.py` | `test_b02` Test 6, `test_b03` Test 5 | **DONE** |
| **IC-02 (Vật tư cho lịch & KTV)** | Gọi `supply_queries.get_material_readiness(work_order_id, needed_at)`; không lộ kho ngoài scope | `service_queries._batch_material_readiness` (delegates to IC-02 when present + scoped fallback) | Fallback verified in `test_b03` Test 3 & Test 5 | **PENDING_INTEGRATION** |
| **IC-06 (`list_attention_items`)** | `POST smart_helpdesk.service_queries.list_attention_items`, tách `RESPONSE`/`RESTORATION`, thứ tự chuẩn | `service_queries.py` | `test_b02` Test 8 | **DONE** (REQUEST; PM/FINDING nối tiếp ở B05) |
| **IC-08 (Ma trận persona)** | Dispatcher/Manager thao tác; KTV chỉ xem WO mình; Customer/Keeper/Guest bị chặn | `service_queries.py`, `operations.py`, `security.py` | `test_b03` Test 5 + Browser test `acc.dispatch` | **DONE** (trên grant fixture hiện tại) |
| **CT-02 (Lịch/KTV + Inventory)** | Kiểm `ready` theo `needed_at`, chặn khi hold hết hạn trước giờ kết thúc | `operations.assign`, `service_queries.check_dispatch_candidates` | `test_b03` Test 3 | **PARTIAL** (chờ endpoint IC-02 thật từ C01) |

---

## 3. Dependency Report

| Dependency | Chủ sở hữu | Tình trạng hiện tại | Ảnh hưởng tới Thành viên 2 | Giải pháp tạm / Bàn giao |
|---|---|---|---|---|
| **A01** — Dữ liệu bàn giao & ngưỡng cảnh báo | Người 1 | Chưa có code/config trên `develop` (`eeecbeb`) | Ngưỡng `DUE_SOON` & bộ dữ liệu demo thật | `sla.due_soon_threshold(due_kind)` đọc `frappe.conf.shd_due_soon_minutes`, fallback 60 phút. |
| **A02** — Thu hẹp grant `All` trong fixture | Người 1 | Chưa có thay đổi trên `develop` | Kiểm tra lại quyền sau khi bỏ grant `All` của Dispatcher/Tech | Code B02/B03 đã test với Dispatcher chỉ có `Service` grant (không có `Inventory`) và KTV bị chặn roster `SHD Technician`. |
| **C01 / IC-02** — `smart_helpdesk.supply_queries.get_material_readiness` | Thành viên 3 | Chưa có file `supply_queries.py` | Cột/chi tiết tình trạng vật tư trong B03 (và bước tiêu hao B04) | `service_queries.py` có adapter tự nối khi `supply_queries` xuất hiện; tạm đọc có kiểm `permits` trên `SHD Reservation`. |
| **C03 / IC-03** — `supply_queries.get_supply_status` | Thành viên 3 | Chưa có | Cần cho ETA cung ứng trên B02/B07 | Chưa nối (đánh dấu cho đợt ghép C03/B07). |
| **C04 / IC-04** — `finance_queries.get_work_order_finance` | Thành viên 3 | Chưa có | Cần cho drill-down tài chính ở B06 | Chưa tới task B06. |
