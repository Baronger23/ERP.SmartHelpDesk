# UI, screenshots và journeys

Status: Reference | Scope: actual visible Edge / local synthetic | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Dùng chính Edge có cửa sổ hiển thị. Official autoConnect timeout được chẩn đoán; task-scoped chrome-devtools MCP bridge cũ tiếp tục cùng browser/profile, chỉ nhận target SHD. Không restart Edge/đè tab cá nhân; contexts riêng dành cho các tài khoản đồng thời. MCP file IO chỉ cho OS TEMP: screenshot vào TEMP rồi copy vào evidence, upload dùng đúng PNG TEMP. Không tắt permission check.

[Final003 steps](../../evidence/runs/2026-12-10-p4-final-003/steps.json) có actor, business purpose, expected/actual, source IDs, ảnh và AX snapshot từng bước.115 PASS/1 raw formatting-oracle FAIL; [same-run Decimal review](../../evidence/runs/2026-12-10-p4-final-003/oracle-review.json) giữ nguyên ảnh/FAIL và đối chiếu giá trị thật. Không ghép final001/002 vào final003. [Journey IDs/hash gate](../../evidence/runs/2026-12-10-p4-final-003/journey.json).

| Bước / nghiệp vụ | Ảnh thật |
|---|---|
| Khách gửi, triage và SLA | [Customer](../../evidence/runs/2026-12-10-p4-final-003/screenshots/01-intake-filled.png), [triage](../../evidence/runs/2026-12-10-p4-final-003/screenshots/06-triaged.png) |
| Dự toán và thẩm quyền duyệt | [Quote](../../evidence/runs/2026-12-10-p4-final-003/screenshots/15-customer-quote.png), [decision](../../evidence/runs/2026-12-10-p4-final-003/screenshots/16-quote-confirm.png) |
| Thiếu, PO, nhận reject và mua bù | [Readiness](../../evidence/runs/2026-12-10-p4-final-003/screenshots/25b-real-shortage.png), [receipt](../../evidence/runs/2026-12-10-p4-final-003/screenshots/26-primary-receipt-filled.png), [supplement](../../evidence/runs/2026-12-10-p4-final-003/screenshots/29-supplement-draft.png) |
| Dispatch / mobile preparation | [Candidates](../../evidence/runs/2026-12-10-p4-final-003/screenshots/35-candidates.png), [jobs390px](../../evidence/runs/2026-12-10-p4-final-003/screenshots/38-mobile-jobs.png) |
| Native issue / private file / duration gate | [Issue](../../evidence/runs/2026-12-10-p4-final-003/screenshots/43-consumed-3.png), [preview](../../evidence/runs/2026-12-10-p4-final-003/screenshots/46-preview.png), [duration guard](../../evidence/runs/2026-12-10-p4-final-003/screenshots/49a-duration-guard.png) |
| Hai visit / nghiệm thu / hóa đơn | [Visit2](../../evidence/runs/2026-12-10-p4-final-003/screenshots/54-second-complete.png), [accept](../../evidence/runs/2026-12-10-p4-final-003/screenshots/59-accepted.png), [native SI](../../evidence/runs/2026-12-10-p4-final-003/screenshots/65-native-invoice.png) |
| Thanh toán và đóng | [Native PE](../../evidence/runs/2026-12-10-p4-final-003/screenshots/71-payment-submitted.png), [Finance parity](../../evidence/runs/2026-12-10-p4-final-003/screenshots/72-payment-reflected.png), [closed](../../evidence/runs/2026-12-10-p4-final-003/screenshots/75-customer-final.png) |

Ảnh là viewport thật; vùng main/modal có scroll riêng nên AX snapshot giữ các dòng ngoài viewport. Không dựng lại giao diện/ảnh để bù lịch sử. PNG upload là ảnh UI synthetic trong bảng trên, không phải ảnh chứng minh sửa máy thật.

[UX003](../../evidence/runs/2026-12-10-p4-ux-003/steps.json) bao gồm hai theme (canvas sRGB cho oklch,36 text nodes/theme; light min7.10, dark min4.50), page2/empty, tablet768/mobile390, drawer inert/Escape focus, native modal Tab trap/Escape restore, Slow3G loading, Offline error/recovery, PM completed và Beta repeated equipment/private file. Row18 đợi branding trong drawer đóng là assertion sai;18b kiểm scope/job thật, rawFAIL giữ nguyên. [UX004](../../evidence/runs/2026-12-10-p4-ux-004/steps.json) kiểm catalog, administration và native master fallback.

![Mobile Technician](../../evidence/runs/2026-12-10-p4-final-003/screenshots/38-mobile-jobs.png)

![Light Orbit workspace](../../evidence/runs/2026-12-10-p4-ux-003/screenshots/01-contrast-light.png)

Không công khai secret inputs/network headers. Logs chỉ giữ tool/page/source UID/RPC ID; login capture sau password form unmount. Xem [regression](regression.md) cho toàn bộ lỗi thực và lỗi expectation.
