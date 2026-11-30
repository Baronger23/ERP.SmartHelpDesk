# Delivery tracker

Status: Active | Scope: whole product | Updated: 2026-11-30

Đây là nơi duy nhất duy trì trạng thái hiện tại và bước tiếp. Plan giữ thiết
kế/thứ tự, decision giữ lý do, evidence giữ kết quả từng lần chạy. Cập nhật bảng
này khi code/check/bằng chứng thay đổi; không tạo status report theo ngày cạnh tranh.

## Baseline được biết

Remote `develop@eeecbeb223ace94877b2ff3757c3979185ed1e08` được kiểm ở lượt khảo sát
30/11. Nhánh bàn giao `codex/c01-c06-delivery` chứa IC-02 và triển khai C cùng
bằng chứng kiểm thử; dùng Git/remote để lấy SHA và trạng thái push hiện hành.
Chưa ghi nhận merge hoặc triển khai live. Agent phải kiểm Git/runtime
lại trước thao tác tiếp theo. Code nằm ở `D:\PROJECT\ERP.SmartHelpDesk`; workspace
ERPNext upstream trước đó là repo khác, không dùng để viết custom app này.

## Tình trạng công việc

| Phần/lát | Status | Bằng chứng hiện có | Còn thiếu / bước tiếp |
|---|---|---|---|
| Khung tài liệu DOC-GOV-001 | Verified (documentation) | Docs home/AGENTS/rule/manifest/task pack; checker đạt, 9 kiểm thử công cụ đạt. [Run artifact](../evidence/runs/2026-11-30-docs-001/result.json) | Duy trì theo rule; kết quả này không xác minh nghiệp vụ/runtime và không làm C01–C06 Done. |
| 14 quyết định C-D01…14 | Selected | [Sổ quyết định](../decisions/c01-c06.md), chọn bởi agent theo ủy quyền | Áp dụng vào từng lát; không hỏi lại lựa chọn A. Chưa có team review/merge được ghi nhận. |
| S00 — Bench baseline | Verified (native) | [Baseline trắng](../evidence/runs/2026-11-30-baseline-004/business_validation.json): Frappe 16.33.1/ERPNext 16.34.2, Python 3.14.10/Node 24.22.3, MariaDB 10.11.14; 21 integration tests, concurrency, HTTP, ba flow theo vai trò và AI context đạt | Bản app gốc từ archive eeecbeb; các lượt dựng/keep-site lỗi giữ trong evidence, không thay PASS của site trắng. |
| S01 — IC-02 v1/v2 | Verified (native/HTTP) | [Run cuối trên site trắng](../evidence/runs/2026-11-30-delivery-011/result.json), [contract](../implementation/contracts/IC-02/README.md); v1 giữ semantics, v2 custody/remaining; schema kiểm được DTO runtime | UI hồi quy giao Muse, không suy thành toàn bộ C01 Done. |
| S02/S02b — C02 | Implemented; browser verified một phần | Native 011 đạt count/freeze/recount; Muse M03/M05/M06 ghi nhận expiry release, pending freeze và kiểm kê đã ghi sổ; review native xác nhận tồn cuối1/hold0 | R01: chưa quan sát chặn count1 khi hold còn2; không suy negative này từ trạng thái cuối. |
| S03 — C01/C05 | Implemented; browser verified một phần | Native 011 đạt return/race/fault; Muse M01–M04/M17/M18 ghi nhận trả1, scope, xóa bảng cũ và mobile dùng được | R04: M19 mất response/double-click NOT RUN; B02 là ghi nhận mobile không chặn. |
| S04/S05 — C03/C05 | Implemented; browser verified một phần | Muse M07–M10 ghi nhận ETA/revision, return hàng lỗi, đóng PO gốc, mua bù; native review xác nhận demand Fulfilled/allocate5 | R02: dual-role và native Submit bypass chưa có browser proof; M10 hiện chỉ chứng minh nút không được cung cấp. B01 là cảnh báo cấu hình email site test. |
| S06/S07 — C04/C05 | Implemented; browser verified một phần | Muse M11–M13/M16 ghi nhận bỏ nháp/lập lại, thanh toán50+70 và private file A/B; native review xác nhận revenue120 đúng một lần, SLE0 | R05: khôi phục hoặc kiểm lại bằng chứng cancel có payment dependency; ảnh được dẫn chưa tồn tại. Không gọi là production accounting/thuế đã được duyệt. |
| S08 — C06 | Implemented; browser/domain QA còn thiếu | Muse M14–M16 ghi nhận catalog A/B, publish/revoke và private file; native 011 có lesson/source/maker-checker và corpus tổng hợp | R03: lesson từ WO Customer accepted chưa chạy browser; A05 model evaluation và domain expert review chưa chạy. |
| S09 — tích hợp/UI/upgrade | Implemented; browser QA PARTIAL | [Migration bản cuối hai lần](../evidence/runs/2026-11-30-upgrade-002/result.json) giữ hash 28 bảng cũ; [restore DB/files](../evidence/runs/2026-11-30-restore-001/result.json), [rollback DB/source cũ](../evidence/runs/2026-11-30-rollback-001/result.json) đạt. Native 011 có14 mục runner PASS, gồm44 unittest cases; Muse báo19 PASS/1 NOT RUN | [Review tiếp nhận](../evidence/runs/2026-11-30-muse-review-001/result.json) giữ PARTIAL; follow-up trong [phiếu Muse](c01-c06/muse.md). Portal A01 và independent review T46 chưa đủ bằng chứng. |
| Nhóm A/B ngoài giao điểm với C | Not assessed | [Phân công](../implementation/phan_cong_3_nguoi_hoan_thien_du_an.md) và [contract](../implementation/contract_tich_hop_nhom_3_nguoi.md) | Không suy trạng thái từ việc chưa thấy commit hoặc từ kết quả test cũ. |

Mốc kiểm chứng hiện hành là [native/HTTP 011](../evidence/runs/2026-11-30-delivery-011/result.json)
và [offline/docs/schema/lint](../evidence/runs/2026-11-30-validation-001/result.json).
Giữ các lượt FAIL trước để đối chiếu. Metadata Git của vài run đầu chưa lấy được
do WSL safe-directory; không dùng chúng thay nhận dạng source đầy đủ ở run cuối.
Muse đã trả [run browser](../evidence/runs/2026-11-30-muse-ui-001/result.json),
291 file, 20 case records: **19 PASS / 0 FAIL / 0 BLOCKED / 1 NOT RUN** theo
báo cáo gốc, overall **PARTIAL**. [Review độc lập](../evidence/runs/2026-11-30-muse-review-001/result.json)
đối chiếu artifact và 7 nhóm trạng thái cuối bằng native reads; không chạy lại
batch UI. Nhánh thiếu của M06/M10/M15 và negative cancel M13 vẫn chưa được chứng
minh dù ca mẹ báo PASS. Ba ảnh được dẫn thiếu, timestamp bắt đầu trước fixture,
tổng M20 không nhất quán và code_ref Muse thiếu digest diff/app hash; giữ nguyên
artifact gốc, không sửa hồi tố. App hiện tại khớp toàn bộ file manifest native011;
điều này không chứng minh byte nguồn trong thời gian Muse chạy.

## Bước tiếp theo đã chọn

1. Thu hồi ảnh/giải thích metadata bị thiếu; chuẩn bị fixture cô lập mới cho
   R01–R05 trong [phiếu Muse](c01-c06/muse.md), chỉ chạy các assertion còn thiếu.
   Dataset ban đầu đã tiêu hao; không tái chạy preflight đầu hoặc reset nó dù
   hạn 02/12/2026 17:51:58 UTC+7 chưa tới. Pack bổ sung chưa được seed/chạy.
2. Giữ B01 cấu hình email và B02 khả năng tìm nút mobile là ghi nhận không chặn;
   không sửa code hoặc cấu hình SMTP trong lượt review. Chỉ mở hồi quy rộng khi
   có bug/code thay đổi; native suite không cần chạy lại cho cập nhật tài liệu.
3. Ghi handoff giao điểm A/B, không thay bước portal hoặc domain/model review bằng
   thao tác Administrator và không đánh dấu toàn bộ T01–T46 PASS từ suite hẹp.

Baseline tài liệu/quyết định C đã đủ để agent tiếp tục mà không hỏi lại 14 điểm.
C01–C06 chưa được đánh dấu Done ở thời điểm này.
Code có thể đưa lên nhánh riêng để review và phối hợp kiểm bổ sung. Việc push
không đóng các khoảng trống nghiệm thu, không đồng nghĩa merge vào develop
hoặc cho phép triển khai production.
