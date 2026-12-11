# FP03 UI and UX polish

Status: Active | Scope: four Orbit React frontends; selected browser regression verified | Updated: 2026-12-11

Orbit giữ nguyên. Edge hiện có đã kết nối được ngày11/12; Codex dùng một tab nền,
không foreground/restart/profile mới. [Evidence index](../../evidence/runs/2026-12-11-fp03-fp05-browser-001/result.json) dẫn raw ảnh/snapshot,
steps, source/bundle fingerprints và adjudication. Giữ nguyên cả raw FAIL và lỗi oracle.

| ID | Finding đã quan sát | Fix / current validation |
|---|---|---|
| UI-01 | Historical strict Tab loop/trigger restore | Shared native modal + explicit trap. Fresh Tab/Shift+Tab/Escape/trigger restore PASS ở Ops; Portal cancel cũng trả focus về nút Duyệt chi phí |
| UI-02 | Request priority Data hiển thị High; estimate Awaiting approval; Confirmed/Fulfilled/Allocated chưa dịch | Enum whitelist trong Value, nhãn contextual và map bổ sung. Browser Cao/Chờ duyệt/Đã xác nhận PASS; giữ nguyên backend values |
| UI-03 | amount, plan_line, usable_reserved_qty và related Source/Entitlement còn raw | Nhãn và tên loại hồ sơ bổ sung; browser Số tiền/Nguồn công việc PASS. ID chứng từ vẫn là tham chiếu kỹ thuật |
| UI-04 | Audit step_allocate/claim/queue/complete hiển thị raw | Audit action labels; browser Owner thấy display name, kết quả xét duyệt và lịch sử đã dịch PASS |
| UI-05 | Chuyển CommandForm sang review làm focus về BODY khi field bị disabled | Focus theo bước/busy/locked; checkbox review, quay lại sửa, Tab hai chiều, Escape/trigger restore PASS. Chỉ kiểm tra draft rồi hủy, không sửa WO đã hoàn tất |
| UI-06 | platform-page max-width1320 ghi đè utility auth max-width | platform-auth-page640px. Auth screenshot/viewport sau fix và Console360px light/dark đã kiểm |
| UI-07 | HTML pattern slug không hợp lệ dưới regex v flag của Edge | Pattern dùng alternation, giữ nguyên backend validation. INVALID_SLUG bị patternMismatch; bao-tri-fp05 hợp lệ; không submit hồ sơ thứ hai |
| UI-08 | Review estimate hiển thị 658500.0 VND, grid Thêm dòng dòng dự toán | Dùng decimal formatter và bỏ tiền tố lặp. Review dự toán1.300.000VND PASS rồi hủy; grid text sửa source/build |
| UI-09 | Uploader dùng raw doctype, chưa rõ đối tượng xem | Nhãn lượt/gói và giải thích Visit dành cho nội bộ. Giữ native File/private/parent contracts; upload Visit thực tế không công bố cho Customer là đúng hành vi |
| UI-10 | Light/dark, responsive, empty/error feedback cần kiểm thực tế | Selected screens cả4apps ở360px light/dark không tràn trang. Ops empty search, offline/error/retry recovery PASS. Desktop journey có ảnh riêng |
| UI-11 | Lịch sử WO còn Material Requirements Declared | Dịch các event kho/mua/PM/finance, fallback Cập nhật hồ sơ; technical event giữ trong details. Final browser desktop/mobile PASS |

Ảnh đối chiếu thực tế (không replay giao dịch đã hoàn tất để tạo ảnh):

| Before | After |
|---|---|
| [Review focus rơi về BODY](../../evidence/runs/2026-12-11-fp03-fp05-browser-001/screenshots/focus-before.png) | [Review focus trong dialog](../../evidence/runs/2026-12-11-fp03-fp05-browser-001/screenshots/focus-after.png) |
| [Timeline raw event](../../evidence/runs/2026-12-11-fp03-fp05-browser-001/screenshots/timeline-before.png) | [Timeline nhãn nghiệp vụ](../../evidence/runs/2026-12-11-fp03-fp05-browser-001/screenshots/timeline-after.png) |

Focus pair kiểm cùng shared CommandForm trên hai command draft khác nhau; không
khẳng định cùng input nghiệp vụ. Các ảnh còn lại ở raw archive theo step IDs.
Không mọi issue đều có paired image: invalid HTML pattern ban đầu có console/source
observation, grid/uploader wording kiểm source/build; không dựng ảnh before.

Giới hạn: đây là selected role/screen regression, không phải toàn bộ tổ hợp màn hình,
viewport/state, WCAG certification hay security signoff. Technical reference IDs còn
hiển thị có chủ đích. PM/finding/knowledge browser lượt này chỉ xem, không replay
workflow đã seed; Reviewer mutation, full cold-start master setup và fault matrix
chưa được chứng minh bằng browser hiện hành.
