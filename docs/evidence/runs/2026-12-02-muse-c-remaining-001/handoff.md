# Handoff — Batch 1 (MC01–MC06), run 2026-12-02-muse-c-remaining-001

Ngày: 2026-12-02 (16:22–16:40:24 +07). Fixture 8c1856f3. Demand jk1u0g9u5k, PO PUR-ORD-2026-00005, MR MAT-MR-2026-00006, WO h772ad5fk7.

## Kết quả

| Case | Trạng thái | Tóm tắt |
|---|---|---|
| MC01 (T18,T22) | PASS | Mua bù bị từ chối: "Existing allocation or open supply covers demand". Không tạo MR/PO mới; bins 1/0/1; demand Ordered rev 5. |
| MC02 (T22,T04) | PASS | Nhận hàng với kho lỗi = Stores bị từ chối: "Rejected stock must go to a separate quarantine warehouse". Không tạo PR. |
| MC03 (T22,T41,T42) | BLOCKED | Keeper bị từ chối nhận hàng: "User don't have permissions to select/read this account." — thiếu quyền Account trên "Creditors - SAC" (bug B01). Không tạo PR; bins 1/0/1; demand Ordered rev 5. |
| MC04 (T21,T24) | PASS | ETA 2026-12-07 -> 2026-12-08, revision 5 -> 6, actor/reason ghi trong details; lần thử revision cũ (5) bị từ chối "STALE_VERSION: resource changed"; ETA vẫn 2026-12-08 (đã xác minh native). |
| MC05 (T24,T43) | BLOCKED | Purchasing không có lệnh đóng thiếu (kiểm tra UI, PASS). Manager đóng thiếu BLOCKED vì MC03 chưa xong: PO vẫn mở, còn 4 chưa nhận. |
| MC06 (T23) | BLOCKED | Chưa có fixture demand 5/1/4 mới; và các bước nhận của keeper sẽ vướng cùng B01. Không chạy bước browser nào. |

**Tổng thể: PARTIAL — 3 PASS / 0 FAIL / 3 BLOCKED.**

## Bug

- **B01 (high): Keeper bị từ chối nhận hàng vì thiếu quyền đọc Account của nhà cung cấp.** Xem bugs.json. Nguyên nhân đã xác minh native: keeper (AIS Warehouse Keeper + Stock User) select=False/read=False trên "Creditors - SAC"; manager và purchaser (có Accounts User) đều True. Code receive_purchase không đổi từ 30/11 mà keeper ở run 30/11 đã nhận thành công, nên đây là thiếu grant ở fixture mới. Hướng sửa (Codex quyết định): cấp quyền Account cho keeper, hoặc sửa receive_purchase để chạy make_purchase_receipt với ignore_permissions. Không tự sửa role/grant.

## Trạng thái cuối (native, native-after-mc04.json)

Demand jk1u0g9u5k: Ordered, revision 6, ETA 2026-12-08. MR 1, PO 1, PR 0. Bins Stores 1 / Van 0 / Reject 1. Hold ih16th206j Held qty 1.

Lưu ý: ETA đã đổi (07/12 -> 08/12) và revision đã lên 6 — lần chạy tiếp theo phải đọc revision trực tiếp, không giả định là 5.

## Còn lại chưa chứng minh

1. MC03: nhận 3 tốt + 1 lỗi vào kho cách ly (chờ B01 được sửa).
2. MC05: manager đóng thiếu 1 khi hết open supply; usable vẫn 4; không mua bù trên demand Closed short (chờ MC03).
3. MC06: toàn bộ nhánh thay thế trên demand 5/1/4 mới (chờ Codex chuẩn bị fixture + B01 được sửa).
4. R04/M19: không chạy theo thiết kế (không kiểm thử lỗi mạng).

## Tệp

Run dir (laptop): D:\PROJECT\ERP.SmartHelpDesk\docs\evidence\runs\2026-12-02-muse-c-remaining-001\ — result.json, case-results.json, steps.json, bugs.json, document-ids.json, coverage.json, screens.html, handoff.md, native-*.json, native-permission-check-mc03.txt, screenshots/, dumps/.

## Quy tắc đã tuân thủ

- Không commit/push/reset, không sửa code/quyền/dữ liệu để ép PASS. Không kiểm thử lỗi mạng. Không phát lại các ca đã xong (R01/R02/R03/R05, G01–G04). Ảnh thật trước/sau mỗi bước; giải thích tiếng Việt trong steps.json. Không có mật khẩu/token/cookie trong ảnh hay log.
