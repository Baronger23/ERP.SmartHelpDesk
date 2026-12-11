# P4 acceptance

Status: Reference | Scope: local synthetic gates | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

**P4_COMPLETE=YES; P5_READY=YES** cho local synthetic profile, với raw oracle caveat được công khai bên dưới. Implementation và kết quả test được phân biệt dưới đây.

| Gate | Actual evidence | Status |
|---|---|---|
| Baseline và runtime | baseline001 / preflight002, không reset P3 hoặc chỉnh clock | PASS |
| Hai tenant / roles / repeated IDs | provision002, fixtures002, extension001, surfaces001 và Beta browser UX00316–19 | PASS local |
| P4-T1 scoped dispatch/stale/replay | [HTTP003](../../evidence/runs/2026-12-10-p4-http-003/result.json)70 + [distinct actors](../../evidence/runs/2026-12-10-p4-concurrency-001/result.json)24 checks | PASS native HTTP/MariaDB |
| P4-T2 visits/time/materials/return/idempotency | final003, ledger00310 checks + final-oracles0017; concurrency001 custody return trên cả hai site | Verified; raw oracle caveat bên dưới |
| P4-T3 role/grant/session/warehouse/assignment/files/admission | [Security004](../../evidence/runs/2026-12-10-p4-security-004/result.json)99; [expiry001](../../evidence/runs/2026-12-10-p4-expiry-001/result.json)4; PM checks assignment | PASS |
| P4-T4 PM/KPI/notification/drilldown | PM001 + [PM checks001](../../evidence/runs/2026-12-10-p4-pm-checks-001/result.json)21; UX00103–08, UX004 catalog/admin | Verified; historical assertion FAIL giữ nguyên |
| Customer→Ops→Tech→Customer→native ERP | [Final003](../../evidence/runs/2026-12-10-p4-final-003/journey.json): shortage/reject/supplement, two visits, private PNG, acceptance, SI/PE375000, closed | Full single-source journey verified with same-run oracle review |
| Final source / four bundles frozen | final003 start/end JSON byte hashes equal,115 source-step PASS và1 formatting oracle FAIL | PASS fingerprint; raw run vẫn FAIL |
| Desktop/tablet768px/mobile390px/themes/keyboard/loading/empty/offline/paging | [UX003](../../evidence/runs/2026-12-10-p4-ux-003/result.json),18b thay expectation18; [UX004](../../evidence/runs/2026-12-10-p4-ux-004/result.json)3 | Verified tested cases |
| Ambiguous response recovery | [Native](../../evidence/runs/2026-12-10-p4-recovery-native-001/result.json)4 checks real TLS body discarded + [browser](../../evidence/runs/2026-12-10-p4-recovery-browser-001/result.json)3 | PASS; browser uses opaque metadata fixture, not packet-loss claim |
| Build / tests / audit | [Build006](../../evidence/runs/2026-12-10-p4-build-006/result.json): npm ci/typecheck/29 tests/production build/audit | PASS |
| P0/P1 business/isolation regression | [Fresh wrapper](../../evidence/runs/2026-12-10-p1-055139-094408-regression/result.json)23 business groups +86 other mapped checks =109 | PASS separate owned pool |
| P2/P3 continuity / assets | [Surfaces001](../../evidence/runs/2026-12-10-p4-surfaces-001/result.json)31: both P3 sites, Console, roles, shells and old P4 hashes | PASS |
| Original work / Orbit / secrets / docs | [Audit003](../../evidence/runs/2026-12-10-p4-audit-003/result.json):11 checks,3015-file baseline,48 Orbit files, original ZIP, moved P3 implementations và upstream cores; docs check final | PASS; docs final report liên kết trong closeout |

Không cộng raw rows thành một “tổng unit tests” chung. Native, controlled-fetch/unit, browser và independent ledger là các lớp riêng.

Raw final003 có116 rows:115 PASS,1 FAIL ở25b do so chuỗi `3` với `3.0`. [Review Decimal cùng snapshot](../../evidence/runs/2026-12-10-p4-final-003/oracle-review.json) xác nhận planned3, consumed0, remaining3, held1, shortage2. Giữ result.json FAIL và ảnh/snapshot gốc; không gọi raw run xanh, không replay để thay ảnh hoặc ghép version. Full journey và hash đều từ final003; ledger003/final-oracles001 là phép đọc độc lập sau đúng journey này.

Time Log0.01 giờ bị native417 vì visit chạy nhanh chỉ khoảng27s;49a ghi nhận negative case,49b ghi0.001 giờ hợp lệ. Không backdate/nới workflow. Ngày cần hàng là Date theo schema/native getdate; final003 kiểm đúng date widget. Final001/002 là các run trước khi chốt widget, không dùng thay bước của final003.

Không phải production signoff, không test fleet/load/SLO/backup/DR, cloud rollout, gateway, paid AI, offline write, mọi ERP form/role permutation hoặc toàn bộ WCAG. P5_READY chỉ đánh giá nền tảng kỹ thuật sau P4 của một sản phẩm M01–M10. Theo chỉ đạo mới nhất, công việc dừng ở P4 và bỏ qua các prompt P5–P7; readiness không có nghĩa phase sau đã triển khai hoặc được phép tiếp tục.

Final [verification](../../evidence/runs/2026-12-10-p4-final-003/verification.json) và [documentation/static checks](../../evidence/runs/2026-12-10-p4-docs-001/result.json) giữ verdict và lớp bằng chứng, không đổi raw browserFAIL.

[Handoff check](../../evidence/runs/2026-12-10-p4-handoff-001/result.json) ghi kiểm tra fingerprint, URL HTTPS và tài liệu tại thời điểm bàn giao; không bổ sung một lượt browser journey hoặc native mutation mới.
