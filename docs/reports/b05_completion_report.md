# Báo cáo hoàn thành Task B05 — Hồ sơ thiết bị và PM vận hành được

- **Nhánh Git**: `codex/b05-equipment-pm` (tách từ `codex/b04-technician-flow` `de47f79`)
- **Ngày hoàn thành**: 30/11/2026
- **Phạm vi**: Thành viên 2 — Module M04 (`SHD Equipment`, `SHD PM Plan`, `SHD PM Occurrence`, `SHD Finding`, `SHD Work Source`, Scheduler `tasks.generate_due_pm`)

---

## 1. Phân loại trạng thái các hạng mục B05

| Hạng mục | Trạng thái | Điều khoản liên quan | Chi tiết |
|---|---|---|---|
| **Hồ sơ thiết bị & truy vết nguồn** (`get_equipment_directory`, `get_equipment_profile`, `openEquipmentProfile`) | **DONE** | Mục 3, 8; Contract Mục 3.2, 3.3, 5 #1, #10 | Hiển thị nhận diện, thông số cấu hình JSON, phụ tùng tương thích (khóa theo `Inventory` grant), lịch sử Work Order qua `SHD Work Source` XOR, lịch sử PM và Findings có phân trang server và link mở chứng từ nguồn theo quyền. |
| **Thực hiện Checklist PM & Multi-Finding** (`maintenance.complete_pm`, `get_pm_workspace`, `openPmWorkspace`) | **DONE** | Mục 4, 8; M04 AC-15.1, AC-15.2 | Nhập kết quả (`Passed`/`Abnormal`/`Not applicable`/`Not performed`), kiểm số đo hữu hạn & đơn vị khớp template (`0` hợp lệ và bảo toàn sau reload), bắt buộc lý do không rỗng khi bỏ bước, kiểm ngưỡng `min`/`max` nếu template có định nghĩa, thêm nhiều Finding và giao diện chạy mượt trên mobile `375×812` + desktop. |
| **Quản lý kỳ PM, Hoãn lịch & Giữ hạn gốc** (`generate_pm`, `postpone_pm`, IC-06 `PM_ORIGINAL`) | **DONE** | Mục 5; M04 AC-14.1, AC-14.2; CT-06; IC-06 | Tách bạch `due_original` và `due_adjusted`, không ghi đè `due_original` khi hoãn lịch, lưu `PMPostponed` history, bảo toàn tính `pm_original` trong `reporting.snapshot_kpis`. |
| **Quản lý Finding & Chuyển thành ca sửa** (`classify_finding`, `create_work_order`) | **DONE** | Mục 6; Contract Mục 2, 5 #1; CT-06 | Hoàn thành PM giữ nguyên các Finding ở trạng thái `Open`; phân loại `Repair` sinh 1 `SHD Incident` (`Repair pending`), sau đó `create_work_order` (`INCIDENT`) sinh Repair Work Order không trùng lặp khi retry. |
| **Scheduler & Service Identity** (`tasks.generate_due_pm`) | **DONE** (trên `shd-test.localhost`); staging A06 **PENDING_INTEGRATION** | Mục 7; Contract IC-08; `business_modules.md` | Sử dụng `shd_scheduler_user` (`AIS Dispatcher` + grant `Service` hẹp, chặn `Administrator`/`Guest`/disabled user), bỏ qua thiết bị `Revoked`, xử lý bù có giới hạn (`shd_pm_max_per_run`, mặc định 50), lặp lại không trùng kỳ, an toàn trước MariaDB concurrency race. |

---

## 2. File đã thay đổi / bổ sung

1. **`apps/smart_helpdesk/smart_helpdesk/maintenance.py`**
   - `postpone_pm`: siết trạng thái chỉ cho phép `Scheduled` (`!= "Scheduled"` bị từ chối), giữ `due_original` nguyên vẹn, cập nhật `due_adjusted` + lý do + `approved_by`.
   - `complete_pm`: kiểm tra finite `Decimal` cho bước có `unit` (giữ `0` hợp lệ, chặn chuỗi rỗng/không phải số), bắt buộc `reason.strip()` khi bỏ bước, kiểm `min`/`max` nếu template có định nghĩa, kiểm `description`/`severity`/enabled `User` (`service_owner`)/`due_at` cho mỗi Finding.
2. **`apps/smart_helpdesk/smart_helpdesk/tasks.py`**
   - `generate_due_pm`: sắp xếp `SHD PM Plan` xác định (`first_due asc, name asc`), hỗ trợ giới hạn xử lý bù cấu hình (`shd_pm_max_per_run` giới hạn 1..200, mặc định 50), bỏ qua kế hoạch có `interval_days <= 0` hoặc `SHD Equipment` không ở trạng thái `Active` qua `frappe.get_list`.
3. **`apps/smart_helpdesk/smart_helpdesk/service_queries.py`**
   - `_pm_attention_items` (`IC-06`): chuẩn hóa đánh giá hạn ngày `due_original` (`due_d < today` là `OVERDUE`, `due_d == today` hoặc trong ngưỡng là `DUE_SOON`), khớp với `reporting.py`.
   - Bổ sung API `@frappe.whitelist(methods=["POST"])`: `get_equipment_directory`, `get_equipment_profile`, `get_pm_workspace` kèm helper `_pm_due_state`, `_equipment_work_orders_query`, `_enrich_pm_occurrences`, `_enrich_findings`, `_fetch_postpone_history`.
4. **`apps/smart_helpdesk/smart_helpdesk/public/js/operations.js`**
   - Bổ sung `openEquipmentProfile(refreshParent, initialEquipment)` và `openPmWorkspace(refreshParent, initialOccurrence, initialEquipment)` trên `window.shd_operations`, gắn nút **`Hồ sơ thiết bị`** và **`Bảo trì định kỳ & Finding`** vào Form/List của các DocType liên quan (`SHD Equipment`, `SHD PM Plan`, `SHD PM Occurrence`, `SHD Finding`, `SHD Incident`, `SHD Work Order`), đồng bộ `server_now_local` và sử dụng grid responsive `<768px`.
5. **`apps/smart_helpdesk/smart_helpdesk/tests/test_b05_equipment_pm.py`** *(mới)* & **`apps/smart_helpdesk/smart_helpdesk/tests/test_b03_dispatch_schedule.py`** *(chỉnh 1 dòng chọn `ACC-EQ-001` để không bị lẫn khi `site_a` có thêm thiết bị mới từ B05)*.

---

## 3. Kết quả kiểm thử đã quan sát

### 3.1 Kiểm thử backend, scheduler, concurrency & regression (sau chỉnh sửa cuối)
- **Syntax**: `node --check operations.js` và `env/bin/python -m py_compile` (`maintenance.py`, `tasks.py`, `service_queries.py`, `test_b05_equipment_pm.py`, `test_b03_dispatch_schedule.py`) → **PASS** (exit `0`).
- **Bộ test B05** (`bench --site shd-test.localhost execute smart_helpdesk.tests.test_b05_equipment_pm.run`): **PASS** (`=== ALL B05 AUTOMATED, SCHEDULER & CONCURRENCY TESTS PASSED SUCCESSFULLY ===`):
  - Equipment ID thử nghiệm: `k0it1j0rsc`, PM Occurrence `k14tj1oe1h`, PM WO `k14h6tiqgu`, 2 Findings `k178nspcp8`, `k171ca8jq7`, Repair WO `k18bdscqr0`, Plan scheduler `k1dsnu972n`.
  - Xác minh `value=0` bảo toàn sau reload (`obs0["value"] == 0`), `due_original` giữ nguyên sau `postpone_pm`, `reporting.snapshot_kpis` tính `pm_original` theo `due_original`, `disp_a` thiếu quyền Inventory bị ẩn `compatible_items` và bị chặn truy cập `eq_b`/`occ_b0`, IC-06 `list_attention_items` trả đúng `PM_ORIGINAL` & `FINDING`.
  - Scheduler (`b05.scheduler@example.invalid`): `run1` tạo đúng giới hạn `3` (`catchup_may_remain=True`), `run2` hoàn tất phần bù còn lại, `run3` tạo `0` (`catchup_may_remain=False`), bỏ qua thiết bị `Revoked`, `SHD Event.actor` đúng là `b05.scheduler@example.invalid`; chạy đua 2 kết nối MariaDB song song cho kỳ `99` tạo đúng 1 occurrence `k1he32k2qq`, 1 `SHD Work Source`, 1 `SHD Work Order`.
- **Regression sau chỉnh sửa cuối**:
  - `smart_helpdesk.tests.test_b04_technician_flow.run`: **PASS** (`wo1: k28kvlcbur`, `bin_before: 27.0 -> bin_after: 26.0`).
  - `smart_helpdesk.tests.test_b03_dispatch_schedule.run`: **PASS** (6/6 + live MariaDB concurrency races).
  - `smart_helpdesk.tests.test_calendar`: **PASS** (`Ran 5 tests in 0.001s OK`).
  - `smart_helpdesk.tests.integration.BusinessIntegration.test_08_pm_period_and_finding_lifecycle`: **PASS** (1 test OK).
  - `smart_helpdesk.tests.integration.BusinessIntegration.test_19_scheduler_uses_scoped_identity_and_is_repeatable`: **PASS** (1 test OK).
- *Ghi chú*: Chưa chạy lại `test_b02_sla_queue.run` trong lượt cuối cùng của B05 (ở cuối B04 đã ghi nhận Test 3 `page_length=50` bị vượt ngưỡng 50 dòng tích lũy trên DB dùng chung `shd-test.localhost`).

### 3.2 Kiểm thử trình duyệt thực tế (`http://shd-test.localhost:8000` qua `browser` subagent)
- **Dataset trình duyệt**: Thiết bị `f1na3q5c8s` (`B05-UI-0D75A`), Plan `f1p1demp6f`, PM Occurrence KTV `f1rgtdm21o` (WO `f1tmstlgmp`), PM Occurrence hoãn lịch `f1v51ogdu0`.
- **Kỹ thuật viên (`acc.tech@example.invalid`) trên Desktop → Mobile `375×812`**:
  - Kiểm tra không tràn ngang trên Mobile `375×812`: `body` = `375.2px`, `.modal-body` = `347.6px`, `.shd-tech-ws` = `317.6px`, `0` phần tử con trong `.modal-body` vượt `375.5px` (kiểm trên `168` phần tử).
  - Hoàn thành checklist `f1rgtdm21o` với `suction_pressure = 0 bar` (`Passed`), `vibration = 9.2 mm/s` (`Abnormal`), `safety_interlock` (`Not applicable` + lý do) cùng 2 Findings (`h9on9i3k40`, `h9pckq5iln`): HTTP `200`, `f1rgtdm21o` chuyển `Completed`, hiển thị `0 bar` (không mất số 0), cả 2 Findings vẫn giữ trạng thái `Open`.
- **Điều phối (`acc.dispatch@example.invalid`) trên Desktop `1280×800`**:
  - `postpone_pm` trên `f1v51ogdu0`: `due_original = 2026-12-29` giữ nguyên, `due_adjusted = 2027-01-03`, ghi nhận lịch sử `PMPostponed`.
  - `classify_finding` (`h9on9i3k40` → `Repair`, sinh `Incident i6gdrmfnfa`) + `create_work_order` (sinh Repair WO `i6suffd9mk`) và `classify_finding` (`h9pckq5iln` → `Monitor`).
  - `generate_pm` kỳ `#2` trên `f1p1demp6f` sinh `idoaj2jl6d` (WO `idottumq67`).
  - Reload trang (`page.reload()`): Toàn bộ lịch sử WO, PM (`0 bar`, `due_original` & `due_adjusted`) và Findings bảo toàn từ MariaDB.
- **Tệp chụp màn hình**: `C:/Users/ACER/.gemini/antigravity/brain/6b39207c-e703-4bfd-89f2-54e27841abeb/browser_evidence/e4baeaba-f605-4c66-912c-7d873c6e0cfe/final_step_49.png`.

---

## 4. Tồn đọng & Điểm bàn giao
- **A06 (`PENDING_INTEGRATION`)**: Chưa kiểm chứng chạy daemon `bench schedule` thật trên môi trường staging với `site_config.json` của Thành viên 1 (mới chứng minh trên `shd-test.localhost` bằng `generate_due_pm()` với service identity `b05.scheduler@example.invalid`).
- **X03 (Ngoài phạm vi B05)**: Chuyển site thiết bị / QR hồ sơ / PM theo đồng hồ chạy (meter-based PM) thuộc backlog X03 sau bản giao đầu tiên.
