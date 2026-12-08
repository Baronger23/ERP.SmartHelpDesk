# Báo cáo hoàn thành Task B06 — Dashboard và Drill-down KPI (M08)

- **Nhánh Git**: `codex/b06-kpi-dashboard` (tách từ `codex/b05-equipment-pm` `7cd8169`)
- **Ngày hoàn thành**: 30/11/2026
- **Phạm vi**: Thành viên 2 — Module M08 (`SHD KPI Snapshot`, `reporting.py`, `service_queries.py`, `operations.js`)

---

## 1. Phân loại trạng thái các hạng mục B06

| Hạng mục | Trạng thái | Điều khoản liên quan | Chi tiết |
|---|---|---|---|
| **Dashboard KPI bám sát `reporting.py` (`ais-p1-v1`)** | **DONE** | M08 AC-29.1, AC-30.1; Contract Mục 3.2, 3.3 | API `get_kpi_dashboard` đọc trực tiếp từ `SHD KPI Snapshot` (hoặc `LIVE_OPERATIONAL` cho `AIS Dispatcher`), hiển thị đủ 4 trụ cột (`response_sla`, `restoration_sla`, `first_time_fix`, `pm_original`) + metadata (`period_start`, `period_end`, `as_of`, `watermark`, `formula_version`, `revision_index`, `is_latest`, `supersedes`, `delta_vs_previous`, `Provisional`). |
| **Snapshot Revision bất biến (`auto_revision`)** | **DONE** | M08 AC-31.1, AC-32.1 | Khi có sự kiện trễ (hủy hóa đơn, callback mới, hết cửa sổ quan sát FTFR), `reporting.snapshot_kpis(..., auto_revision=True)` tạo revision v2 (`supersedes = v1`) mà không ghi đè dữ liệu v1; Dashboard cho phép chuyển đổi giữa v1/v2 và xem `delta_vs_previous`. Đã vá chuẩn hóa `customer`/`site` (`None` vs `""`) trong `reporting.py` để `auto_revision` khớp chính xác cả phạm vi toàn công ty và theo customer/site. |
| **Tài chính Cohort & Tách bạch Chứng từ** | **DONE** (cục bộ M08); IC-04 / C04 **PENDING_INTEGRATION** | M08 AC-30.2, AC-31.2; Contract IC-04, CT-04 | Đọc `service_cohort_finance` từ `SHD KPI Snapshot` và tách riêng `Sales Invoice` (`docstatus=0` Draft, `1` Submitted, `2` Cancelled), `SHD Estimate` và `SHD Charge`; giữ `provisional_contribution = None` khi `missing_labor_valuations > 0` (không tự điền `0`). Adapter `_get_ic04_provider()` tự động kết nối `smart_helpdesk.finance_queries.get_work_order_finance` khi C04 sẵn sàng. |
| **Drill-down về chứng từ nguồn có phân trang server** | **DONE** | Contract Mục 3.3, 5 #10 | `get_kpi_drilldown` hỗ trợ `SLA_RESPONSE`, `SLA_RESTORATION`, `FTFR`, `PM` (`ALL`/`POSTPONED`/`OPEN_FINDINGS`), `FINANCE` với `offset`/`limit`/`has_more` ở server và link `SourceRef` mở thẳng bản ghi Desk (`SHD Request`, `SHD PM Occurrence`, `SHD Finding`, `Sales Invoice`). |
| **Phân quyền & Cô lập phạm vi** | **DONE** | Contract Mục 5 #10, IC-08; `security.py` | Chỉ `AIS Service Manager` / `AIS Billing Accountant` có `Finance`/`All` grant đọc được `SHD KPI Snapshot` và Finance Cohort; `AIS Dispatcher` chỉ thấy chế độ `LIVE_OPERATIONAL` (ẩn hoàn toàn selector Snapshot, số liệu Tài chính/Giá vốn và chặn 403 trên `FINANCE` drill-down / `SHD KPI Snapshot`); kế toán phạm vi Customer A bị chặn `FORBIDDEN_SCOPE` đối với Customer B; `Technician` và `Customer Portal` bị từ chối hoàn toàn. |

---

## 2. File đã thay đổi / bổ sung

1. **`apps/smart_helpdesk/smart_helpdesk/reporting.py`**
   - Chuẩn hóa `customer = customer or None`, `site = site or None` và dùng filter `["customer", "is", "not set"]` / `["site", "is", "not set"]` khi tra bản ghi tiền nhiệm cho `auto_revision=True` (tránh lệch giữa chuỗi rỗng và `NULL` trong DB).
2. **`apps/smart_helpdesk/smart_helpdesk/service_queries.py`**
   - Bổ sung `@frappe.whitelist(methods=["POST"]) get_kpi_dashboard` và `@frappe.whitelist(methods=["POST"]) get_kpi_drilldown` cùng các helper `_require_kpi_role`, `_has_finance_snapshot_access` (phân biệt `exact` khi tạo/đọc snapshot cụ thể vs duyệt danh sách theo scope), `_get_ic04_provider`, `_compute_live_operational_kpis`, `_snapshot_finance_summary`, `_annotate_snapshot_revisions`, `_snapshot_delta`.
3. **`apps/smart_helpdesk/smart_helpdesk/public/js/operations.js`**
   - Bổ sung `openKpiDashboard(refreshParent, initialSnapshotId)` trên `window.shd_operations`, gắn nút **`Dashboard KPI`** vào Form/List của `SHD KPI Snapshot`, `SHD Request`, `SHD PM Occurrence`, `SHD Work Order`, `SHD Charge`.
   - Giao diện responsive Desktop + Mobile (`375×812` không tràn ngang), ẩn `.kpi-snapshot-field` và khối Tài chính khi người dùng không có quyền `Finance`/`Snapshot`, phân biệt nhãn `Doanh thu ghi sổ tại as_of` vs số đếm `(hiện hành live)` khi xem lại snapshot lịch sử đã bị thay thế.
4. **`apps/smart_helpdesk/smart_helpdesk/tests/test_b06_kpi_dashboard.py`** *(mới)* & **`apps/smart_helpdesk/smart_helpdesk/tests/test_b03_dispatch_schedule.py`** *(lọc `site_a`/`site_b` theo tiêu đề `ACC Factory A`/`ACC Factory B` để không bị lẫn khi `CUSTOMER_A` có thêm `B06 KPI Site A`)*.

---

## 3. Bảng đối soát KPI tính tay (Dataset Reconciliation — `test_b06_kpi_dashboard.run`)

Cohort cô lập trên site `qcbg0srlml` (`B06 KPI Site A`), cửa sổ `2026-11-21 08:00:00` → `2026-11-29 08:00:00`:
- `R_OUTSIDE`: ngoài cửa sổ (`win_start - 3d`) → loại khỏi cohort.
- `R1`: ack `+30m <= 60m`, restore `+180m <= 240m`, 1 Visit hoàn thành, `inv1` Submitted `120 VND` (vật tư `cost = 50`).
- `R2`: ack `+90m > 60m` (trễ), restore `+300m > 240m` (trễ), 2 Visits (`v2a`, `v2b`), `tl2` thiếu `cost_rate`, `inv2_draft` Draft `200 VND` (`docstatus=0`).
- `R3`: ack `+20m`, đang có `SHD Wait Interval`, restore lúc `win_end - 1h` (tại `cut_v1` còn 23h trong cửa sổ callback 24h → `pending_observation = 1`; tại `cut_v2` đã hết cửa sổ → vào mẫu số FTFR).
- `R4`: chưa triage/SLA → thiếu deadline (`missing = 1`).
- `PM1`: `due_original = win_start + 2d`, hoàn thành `+1d` (đúng hạn gốc).
- `PM2`: `due_original = win_start + 4d`, hoãn sang `+6d`, hoàn thành `+5d` (trễ hạn gốc, đúng hạn điều chỉnh) + 1 Finding `Open`.

| KPI / Chỉ số | Công thức tham chiếu (`reporting.py`) | Snapshot v1 (`as_of = win_end`) Kỳ vọng / Thực tế | Snapshot v2 (`auto_revision=True` sau Cancel `inv1`, Callback trên `R1`, hết cửa sổ `R3`) Kỳ vọng / Thực tế | Chứng từ nguồn & Ghi chú |
|---|---|---|---|---|
| **SLA Phản hồi (`response_sla`)** | `acknowledged_at <= response_due` trên ca đến hạn `<= as_of`, tách `missing` | **2 / 3** (`missing=1`) → Thực tế `(2, 3, 1)` | **3 / 4** (`missing=1`, cộng thêm `r_cb` trong delta `+0/+1`) | `R1`, `R2` (`MISSED`), `R3`, `R4` (`MISSING`), `r_cb` |
| **SLA Khôi phục (`restoration_sla`)** | `restored_at <= restoration_due`, `No pause` vẫn giữ hạn khi có Wait | **2 / 3** (`missing=1`, `waiting=1`) → Thực tế `(2, 3, 1)` | **2 / 4** (`missing=1`, `waiting=1`) | `R1`, `R2` (`MISSED`), `R3` (`WAITING`), `R4` (`MISSING`) |
| **FTFR (`first_time_fix`)** | 1 Visit Completed & 0 Callback trong `callback_window_hours`; loại ca còn `pending_observation` khỏi mẫu số | **1 / 2** (`pending_observation=1`: `R3`) → Thực tế `(1, 2, 1)` | **1 / 3** (`pending_observation=0`; `R1` mất FTFR do Callback, `R3` hết cửa sổ đạt FTFR) → Thực tế `(1, 3, 0)` | `R1`, `R2` (2 visits), `R3`, `r_cb` |
| **PM Đúng hạn gốc (`pm_original`)** | Bám `due_original`, hiển thị `pm_adjusted_parallel` song song | **1 / 2** (`adjusted=2/2`, `postponed=1`, `open_findings=1`) → Thực tế `(1, 2)` | **1 / 2** (`adjusted=2/2`, `postponed=1`, `open_findings=1`) | `PM1`, `PM2`, `pm2_finding` (`Open`) |
| **Doanh thu ghi sổ (`submitted_net_revenue`)** | Chỉ cộng `Sales Invoice` `docstatus=1`; không gộp Draft (`docstatus=0`) hay Cancelled (`docstatus=2`) | **120 VND** (`Submitted=1`, `Draft=1 [200]`) → Thực tế `120` | **0 VND** (`Submitted=0`, `Draft=1 [200]`, `Cancelled=1 [120]`, `delta=-120`) → Thực tế `0` | `inv1` (`docstatus=1` ở v1 → `2` ở v2), `inv2_draft` (`docstatus=0`) |
| **Đóng góp tạm (`provisional_contribution`)** | Bỏ qua (trả `None` / chưa đủ căn cứ) khi `missing_labor_valuations > 0` | **`None`** (`missing_labor_valuations=1`) → Thực tế `None` | **`None`** (`missing_labor_valuations=1`) → Thực tế `None` | `tl2` (Time Log không có `cost_rate`) |

---

## 4. Kết quả kiểm thử sau lần chỉnh sửa cuối cùng

### 4.1 Kiểm thử tự động (Backend, Reconciliation, Concurrency & Regression)
- **Syntax**: `node --check apps/smart_helpdesk/smart_helpdesk/public/js/operations.js` và `env/bin/python -m py_compile` (`reporting.py`, `service_queries.py`, `test_b06_kpi_dashboard.py`, `test_b03_dispatch_schedule.py`) → **PASS** (exit `0`).
- **Bộ test B06** (`bench --site shd-test.localhost execute smart_helpdesk.tests.test_b06_kpi_dashboard.run`): **PASS** (`=== ALL B06 KPI RECONCILIATION, REVISION & PERMISSION TESTS PASSED SUCCESSFULLY ===`, lần chạy cuối tạo `snap_v1: 581tpb9sbh`, `snap_v2: 58411ktvq4` trên `b06_site: qcbg0srlml`).
- **Regression suite sau chỉnh sửa cuối**:
  - `smart_helpdesk.tests.test_b05_equipment_pm.run`: **PASS** (`eq_a: 58rfp2kh9o`, `race_results` 2/2 idempotent).
  - `smart_helpdesk.tests.test_b04_technician_flow.run`: **PASS** (`wo1: 5a9dhu8941`, `bin_before: 29.0 -> bin_after: 28.0`).
  - `smart_helpdesk.tests.test_b03_dispatch_schedule.run`: **PASS** (`6/6` + live MariaDB concurrency races).
  - `apps/smart_helpdesk/smart_helpdesk/tests/test_calendar.py` (`unittest`): **PASS** (`Ran 5 tests in 0.001s OK`).
  - `smart_helpdesk.tests.integration.BusinessIntegration` (`test_11_report_revision_and_missing_data` & `test_13_real_invoice_sources_and_no_double_stock`): **PASS** (`Ran 2 tests in 4.052s OK`).

### 4.2 Kiểm thử trình duyệt thực tế (`http://shd-test.localhost:8000` qua `browser` subagent)
- **Billing Accountant (`acc.accounting@example.invalid`) trên Desktop `1280×800` & Mobile `375×812`**:
  - Mở `Dashboard KPI` từ `/desk/shd-kpi-snapshot`, kiểm tra revision `rrmshjub2r` (v2: Submitted `0`, Draft `200`, Cancelled `120`, FTFR `1/3`, `pending_observation=0`, `delta_vs_previous=-120.0`) và chuyển về `rrj0u1r90g` (v1: `120.0 VND`, `pending_observation=1`, nhãn `Doanh thu ghi sổ tại as_of` và `(hiện hành live)` trên số đếm hóa đơn live).
  - Mở drill-down `FINANCE/DRAFT_OR_CANCELLED` (`2` dòng), `PM/POSTPONED` (`rrft86r4lt` mở `/desk/shd-pm-occurrence/rrft86r4lt`), phân trang server `SLA_RESPONSE/ALL` (`77` dòng, bấm `Sau →` trang 2 HTTP `200`) và nút `Tạo Snapshot mới (auto_revision)` tạo bản ghi mới `u4hdgpdaph` (`8 of 8` trên List view) mà không ghi đè `rrmshjub2r`/`rrj0u1r90g`.
  - Mobile `375×812`: `htmlBox.width = 375.2px`, `bodyBox.width = 375.2px`, không tràn ngang ở tất cả các `.shd-tech-card`.
- **Dispatcher (`acc.dispatch@example.invalid`) trên Desktop `1280×800`**:
  - List `/desk/shd-kpi-snapshot` hiển thị `0 of 8`; truy cập trực tiếp `/desk/shd-kpi-snapshot/rrmshjub2r` bị chặn `HTTP 403 FORBIDDEN`.
  - Mở `Dashboard KPI` trên `/desk/shd-request`: chạy ở chế độ `LIVE_OPERATIONAL`, ẩn hoàn toàn `.kpi-snapshot-field` (`snapFieldVisible: false`), ẩn nút `Tạo Snapshot mới`, ẩn toàn bộ số liệu Tài chính/Giá vốn/Hóa đơn và vẫn drill-down được về `SHD Request` (`/desk/shd-request/lqcs3m61lu`).
- *(Ghi chú môi trường)*: Trong dev server `bench serve`, có lỗi console nền có sẵn `GET /socket.io/ -> 404` không liên quan tới app; ngoài ra có 0 lỗi JS/API ứng dụng.

---

## 5. Ranh giới & Phần chờ tích hợp (Handoff)

- **IC-04 / C04 (`smart_helpdesk.finance_queries.get_work_order_finance`)**: Hiện chưa có trên nhánh `develop` (`eeecbeb`) nên được đánh dấu **`PENDING_INTEGRATION`**. Khi Thành viên 3 bổ sung module `finance_queries.py`, `_get_ic04_provider()` trong `service_queries.py` sẽ tự phát hiện và nối chi tiết đối soát Payment Entry / chứng từ tài chính mở rộng.
- Không sửa logic cốt lõi của Thành viên 3 (`commercial.py`, `inventory.py`) hoặc Chủ dự án (`reporting.py` không đổi công thức tính KPI — chỉ chuẩn hóa filter `None`/empty để `auto_revision` hoạt động đúng).
- Không chuyển sang B07; sẵn sàng bàn giao B06 để review.
