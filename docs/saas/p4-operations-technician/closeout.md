# P4 closeout

Status: Reference | Scope: verified local synthetic baseline | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

**P4_COMPLETE=YES; P5_READY=YES.** P4 cung cấp Operations `/ops/` và Technician `/tech/`, giữ Customer `/portal/`, Console, Desk, legacy và `/shd_work`. Một sản phẩm M01–M10; finance/stock native, không provider AI/gateway/cloud.

[Acceptance](acceptance.md) là gate map, [role matrix](role-feature-matrix.md) ghi React/native fallback và live role catalog. Phạm vi port ưu tiên các nhánh đã kiểm chứng; correction/callback, data-master revisions, return sau release/expiry, cancel/abandon invoice và các ERP form phức tạp tiếp tục command editor/Desk/legacy. Không tuyên bố mọi command/state đều là một React screen riêng.

Bằng chứng chính: Build0065 commands PASS gồm29 Node tests; fresh P0/P1 wrapper109 checks gồm23 native business groups; HTTP00370, distinct-actor concurrency/custody24, Security00499, PM checks21, expiry4, surfaces31, discarded TLS response/replay4 và browser recovery3. Các con số là run/layer độc lập, không cộng thành một suite giả.

Final003 dùng cùng483 source files và114 bundle files từ đầu tới cuối, không thay source/build giữa hành trình. Request → entitlement/SLA → estimate375000 → Customer approve → thiếu3/tồn1 → PO2/nhận đạt1 reject1 → mua bù1 → assign →3 native issues → private PNG →2 visits →0.001 actual/0 billable → restore/Customer accept →3 charges → SI/PE native375000 → requestClosed. [Native ledger](../../evidence/runs/2026-12-10-p4-ledger-003/result.json)10 và [final oracles](../../evidence/runs/2026-12-10-p4-final-oracles-001/result.json)7 PASS: source cost110000 khớp SLE,5 voucher GL đủ/cân bằng, invoice không issue kho lần hai, outstanding0, main0/quarantine1, không duplicate request/time/charge.

Raw final003 vẫn115PASS/1FAIL do driver so chuỗi3 với3.0 tại readiness. [Independent same-run Decimal review](../../evidence/runs/2026-12-10-p4-final-003/oracle-review.json) xác nhận dữ liệu đúng từ snapshot gốc; không sửa rawFAIL/ảnh, không dùng bước từ final001/002. Negative time case49a bị417 vì0.01 giờ vượt27s thực;49b ghi0.001 giờ sau rollback xác định, không nới invariant.

[Audit003](../../evidence/runs/2026-12-10-p4-audit-003/result.json)11 checks PASS: protected history/ZIP/48 Orbit, business/security/schema/install/AI Python giữ nguyên từ baseline P3 (ngoài hooks/landing P4 được công bố), moved P3 intent/format byte-identical, known-runtime secrets không xuất hiện trong text/source/JS, Frappe/ERPNext worktrees clean. Audit001 thiếu CI path trong allowlist, giữ FAIL và disposition. Docs final check được thực hiện trước bàn giao; canonical tracker/roadmap dẫn tới pack này.

[Chạy và URL](operations.md), [rollback](rollback.md), [ảnh](ui-screenshots.md), [performance](performance.md). Credentials chỉ ở runtime operator mode0600. Không commit/push/merge/reset/xóa tài nguyên đang dùng; giữ runtime để demo.

Giới hạn: local synthetic, không production signoff/HA/DR/fleet-load/remote CI; không live AI, full offline writes, mọi ERP form hoặc toàn bộ WCAG. Known-secret scan không chứng minh mọi secret chưa biết. SHD grants không thay native ERP User Permissions cho chứng từ không gắn SHD origin. Old hash retention từ các build P4 đã kiểm, chưa phải atomic fleet promotion/GC policy P7. Browser lost-response recovery dùng metadata fixture gắn command TLS đã commit/discard, không giả rằng đã inject packet loss vào trình duyệt.

Theo chỉ đạo mới nhất ngày10/12/2026, công việc dừng ở hoàn tất P4 và bỏ qua các prompt P5–P7. P5_READY chỉ đánh giá nền tảng kỹ thuật sau P4, không xác nhận triển khai hoặc mở phạm vi phase mới. Chưa có implementation P5; baseline evidence đã thu trước khi thu hẹp phạm vi được giữ như lịch sử.

Final [verification](../../evidence/runs/2026-12-10-p4-final-003/verification.json) và [documentation/static checks](../../evidence/runs/2026-12-10-p4-docs-001/result.json) giữ verdict và lớp bằng chứng, không đổi raw browserFAIL.

[Handoff check](../../evidence/runs/2026-12-10-p4-handoff-001/result.json) kiểm lại source/bundle, URL HTTPS và tài liệu sau khi chốt phạm vi chỉ P4. Không replay giao dịch hoặc thay bằng chứng browser cũ.
