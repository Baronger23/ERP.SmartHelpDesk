# P4 regression và disposition

Status: Reference | Scope: actual runs and unresolved gates | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

| Run | Finding / disposition |
|---|---|
| preflight001 | Runtime tắt; canonical start, không setup/reset; preflight002 CP + P3 hai site đạt |
| provision001 | Runner đợi lifecycle Ready, actual Active/provisioning Ready; sửa assertion, provision002 resume cùng tenant/job |
| fixtures001 | Compatibility thiếu evidence, PM Plan không có title; rollback trước commit; fixtures002 empty check và setup hợp lệ |
| http001 | Kỳ vọng Dispatcher đọc Customer sai; native403 đúng. UI phân biệt native permission; http003 đạt |
| http002 | Assign403 vì profile Company-only; giữ negative fixtures, thêm scoped actors bằng register; http003 mỗi race có1 winner |
| browser-smoke001 step01 | Capture trước lazy chunk xong; giữ FAIL; step02 đợi actual title/metric đạt |
| browser-smoke001 step03 | Đợi Customer name trên home chỉ có user/request; giữ assertion FAIL |

Các sửa UI đã qua final regression: notification_id, bootstrap timezone, Warehouse current scope/expiry/action, immutable binding, upload ambiguity RAM qua refresh, legacy metadata SHA drift. Build006 chạy P3 existing12 và P4 contracts/actions/transport/domain tests (29 tests); final003 dùng source/bundle chốt, các gate native/security được map trong [acceptance](acceptance.md). Controlled-fetch không chứng minh native permissions.

P1 wrapper đã chạy pool riêng `p4-regression-dec10`, port offset250: 109 mapped records PASS, gồm23 business groups và86 P0/P1 checks; [regression root](../../evidence/runs/2026-12-10-p1-055139-094408-regression/result.json). P3 continuity hiện tại: [surfaces001](../../evidence/runs/2026-12-10-p4-surfaces-001/result.json), giữ nguyên dữ liệu/quyền cũ.


P4 exploratory tiếp theo phát hiện/sửa: datetime input DOM/React state lệch khi native tool fill, bổ sung onInput và required-state check (không đổi handler); Frappe cached app_hooks/website rules còn P3, targeted native cache publication/reload P4 sửa deep-link404; partial demand chưa hiện receive action, thêm direct ordered Supply context để giữ đúng demand/PO; CSS graph tách làm rơi Orbit theme tokens, ghép một CSS graph cho hai app mới. visual001 là actual FAIL (primary token rỗng, border currentColor), không phải assertion typo. Core001/002 có các assertion dùng sai nhãn/role, giữ nguyên và chưa dùng làm frozen acceptance.

Legacy design skill lint command không chạy được do dependency @google/design.md không có trong lock/node_modules. Không tự cài để thay design system; yêu cầu Orbit ưu tiên so với DESIGN.md Modern Light cũ. Token/browser/contrast QA P4 được ghi riêng.

| Finding / run | Disposition |
|---|---|
| security001 foreign Origin với token hợp lệ trả200 | Native Frappe chấp nhận token hợp lệ; không CORS.004 kiểm thiếu token và no-CORS đúng semantics |
| security002 role restore nhưng SID cũ không active | Native User.save hủy session;004 đăng nhập account thiếu role để kiểm độc lập, restore bằng login mới |
| contract001 gọi nhầm staff_workspace.dispatch | Runner sửa endpoint thành native service_queries.get_dispatch_schedule;003 lưu18 DTO thực |
| PM001 restore thiếu measurements | Domain417 đúng, không ghi;10b thêm số đo0 bar và hoàn tất. Form mới kiểm measurements trước confirmation |
| Nút thêm/bỏ dòng trong form kích hoạt submit | Wrapper Button của hai workspace đặt type=button; giữ shared UI/P3. Final journey kiểm row add không tự ghi |
| UX001 kỳ vọng nhãn raw Active / Lập báo cáo thay nhãn thực | Assertion sai giữ FAIL; UX003 kiểm actual translated labels |
| UX002 thực hiện giữa flag drill | Capture Denied đúng thời điểm flag off; reload sau restore đạt. Các test phụ thuộc runtime không được song song flag drill |
| UX002 dark contrast parser đọc oklch như RGB | Parser sửa dùng canvas sRGB; UX003 cả hai theme đạt. Light link thực tế4.23 được sửa foreground chỉ trong app mới |
| UX00318 đợi tenant brand trong drawer mobile đóng | Assertion sai: brand không visible.18b kiểm URL Beta + assigned job name,19 private evidence detail |
| final001 needed_at là date, không nhập được giờ | Dừng trước Demand submit, final gate FAIL. Sửa datetime-local và ETA; final002 chạy lại toàn bộ từ Customer intake, không ghép bước PASS |

Các timeout/disabled-click trước intake final001 chưa gửi transaction: form cần chọn rõ Site/Equipment, không suy từ option hiển thị mặc định. Các lỗi tool readiness/label không phải bằng chứng native command thất bại; raw tool-events được giữ.

**Date contract correction:** đối chiếu schema.py123–124 và inventory.create_demand cho thấy needed_at/ETA của Demand là Date (`getdate`), ETA của Wait Interval là Datetime. Nhận định ban đầu final001 về “mất giờ” là kỳ vọng test sai, không phải lỗi native. Run002 dùng datetime input vẫn được native chuẩn hóa thành ngày; không được tuyên bố lưu thời gian. Giao diện chốt lại dùng đúng kiểu theo ngữ cảnh; final003 là lượt được dùng làm gate cuối. Giữ tất cả raw run cũ và nhận định sai như lịch sử có disposition, không ghi lại PASS.

Final003 chạy nhanh: lượt1 dài khoảng27s nên thử log0.01 giờ (36s) bị native417 đúng invariant; giữ screenshot49a và ghi lại0.001 giờ (3.6s) sau rollback xác định. Không backdate, không nới log_time. Raw25b kiểm chuỗi `3/1/2` trong khi DTO/UI là `3.0/1.0/2.0`; đây là oracle formatting error. Cùng snapshot/ảnh có số liệu đúng; review bằng Decimal giữ rawFAIL nguyên trạng, không replay ca cũ để lấy ảnh khác.

Audit001 dừng ở allowlist thiếu `.github/workflows/platform-checks.yml` do P4 thêm triggers/compile cho workspace. Diff này thuộc thay đổi đã chủ đích, được review và đưa vào allowlist; Audit002 tiếp tục preservation và known-secret scan. Không dùng allowlist để bỏ qua thay đổi không xác định.
