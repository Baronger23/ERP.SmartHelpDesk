# Delivery tracker

Status: Active | Scope: whole product | Updated: 2026-12-08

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

## Chat nhanh cho Trợ lý nghiệp vụ — 12/12/2026

Đã triển khai popup chỉ tra cứu, nhận diện US-41–48 phía server và hỏi lại khi
thiếu hoặc trùng mã hồ sơ. Chrome trên site demo `8001` xác minh 16 ca, gồm
quyền KTV, ranh giới phiên, số liệu kho và bố cục mobile. Xem
[quyết định phân quyền](../design/ai_architecture/07_security_and_human_approval.md)
và [kết quả kiểm](../evidence/runs/2026-12-12-agent-chat-002/result.json).

Lượt rà guardrail bổ sung sửa câu ngoài chủ đề lẫn mã máy, phân biệt báo cáo
lỗi với KPI, ngăn dùng lại mã cũ hoặc tự điền sai vật tư/kho khi người dùng
đã nêu mã. Chrome DevTools kiểm 54 ca và thêm 64 tổ hợp vai trò–nghiệp vụ
qua API thật. Đối chiếu MariaDB xác nhận 44 câu hỏi cần chặn hoặc làm rõ
không phát sinh lượt, còn 12 lượt chạy đều chỉ đọc.
[Bằng chứng guardrail](../evidence/runs/2026-12-12-agent-chat-guardrails-002/result.json).

Popup nay dùng chung trên Trợ lý nghiệp vụ, Công việc của tôi và Tri thức kỹ
thuật. Chrome xác nhận bốn ca về bố cục, gửi câu hỏi và hiển thị theo quyền.
Ma trận quyền 64 tổ hợp đạt sau khi dùng chung điều kiện hiển thị.
[Bằng chứng dùng chung popup](../evidence/runs/2026-12-12-agent-chat-pages-001/result.json).

Desk có nút **Hỏi trợ lý** ở Smart Helpdesk, M01–M10 và các trang chuyên biệt
của app. Chrome kiểm bốn ca về điều hướng, vùng thao tác cạnh cột chat, biểu mẫu
ở 1280 px, hộp thoại ở 390 px và quyền KTV. Bốn ca hồi quy trên các trang nhân
viên cũng đạt.
[Kiểm Desk](../evidence/runs/2026-12-12-agent-chat-desk-003/result.json) ·
[Hồi quy trang nhân viên](../evidence/runs/2026-12-12-agent-chat-desk-web-regression/result.json).

Chat trả lời câu hỏi giải nghĩa mã và giữ riêng thông tin đang chờ của từng
nghiệp vụ. Chrome kiểm bốn ca, gồm đối chiếu đúng WO, khoảng giờ và kỹ năng
sau khi tiếp tục tra lịch. 38 ca hồi quy guardrail đạt.
[Kiểm ngữ cảnh](../evidence/runs/2026-12-12-agent-chat-context-001/result.json) ·
[Hồi quy guardrail](../evidence/runs/2026-12-12-agent-chat-context-guardrails/result.json).

Đã xử lý cách nói “điều tra lịch làm” và câu gộp “mã lệnh công việc là gì
kiếm ở đâu”. Chrome kiểm lại bốn ca giữ ngữ cảnh và 38 ca guardrail.
[Kiểm câu hỏi thực tế](../evidence/runs/2026-12-12-agent-chat-context-002/result.json) ·
[Hồi quy guardrail](../evidence/runs/2026-12-12-agent-chat-context-guardrails-002/result.json).

Các câu chưa nhận diện được bằng quy tắc cục bộ dùng Bedrock để phân loại
nghiệp vụ hoặc trường cần giải nghĩa. Server kiểm JSON, quyền và tham số trước
khi tra cứu. Chrome đã kiểm sáu ca ngữ cảnh và diễn đạt, cùng 38 ca hồi quy.
17 kiểm thử Bedrock có mô phỏng đạt, gồm đầu ra sai schema và lỗi nhà cung cấp.
[Kiểm diễn đạt mới](../evidence/runs/2026-12-12-agent-chat-semantic-002/result.json) ·
[Hồi quy guardrail](../evidence/runs/2026-12-12-agent-chat-semantic-guardrails-002/result.json).

Ma trận Chrome với ba cách hỏi tự nhiên cho mỗi US-41–48 đạt 42/48.
US-42, US-44 và US-48 có ca định tuyến sai hoặc làm rõ chung. Ba ca thiếu
quyền trả làm rõ chung thay vì từ chối. MariaDB xác nhận không có lượt xử lý
được tạo cho các câu trong lần chạy này.
[Ma trận Bedrock US-41–48](../evidence/runs/2026-12-12-bedrock-us41-48-001/result.json).

Tiêu chí Bedrock tách lịch sử một máy khỏi phát hiện PM, kiểm độ phù hợp
linh kiện khỏi tính lượng cần mua, và nguy cơ trễ cam kết khỏi lịch nhân sự.
Máy chủ giữ mã nghiệp vụ để kiểm quyền kể cả khi model kèm trường gợi ý.
Trên cổng 8001, lượt kiểm lại đạt 60/60, gồm cả sáu ca lỗi cũ và 12 lượt với
cách diễn đạt mới. MariaDB ghi nhận 0 lượt tra cứu cho 30 câu thử. Bộ
guardrail đạt 38/38 và kiểm thử Bedrock đạt 21/21. Bộ hội thoại đạt 5/6
trong lượt kiểm cuối. Câu ngoài nghiệp vụ về nấu ăn nhận câu hỏi làm rõ
và dừng trước tra cứu.
[Ma trận sau sửa](../evidence/runs/2026-12-12-bedrock-us41-48-004/result.json) ·
[Guardrail](../evidence/runs/2026-12-12-bedrock-route-guardrails-002/result.json) ·
[Hội thoại](../evidence/runs/2026-12-12-bedrock-route-conversation-002/result.json).

US-42 giữ lệnh sửa có thời điểm khôi phục gần nhất trong cửa sổ lịch sử 5 lệnh.
Lớp trả lời US-41–48 dùng mã nguồn do Bedrock xếp và dữ kiện do server dựng.
Chrome cổng 8001 xác minh cả ba ca, gồm máy DEMO-AIR-001 có biên bản thay lọc,
máy thiếu biên bản và mở lại lượt cũ. 16 ca hồi quy trình duyệt và 23 kiểm thử
Bedrock đạt. API US-42 trực tiếp cũng trả đúng biên bản ca sửa qua HTTP.
[Kiểm lịch sử sửa](../evidence/runs/2026-12-12-grounding-repair-001/result.json) ·
[Hồi quy US-41–48](../evidence/runs/2026-12-12-grounding-us41-48-regression/result.json).

Đối chiếu Chrome với hồ sơ gốc trên cổng 8001 đạt 15/17 ca. Tám ca chuẩn
US-41–48 khớp trường đối chiếu. Hai nguồn tri thức mâu thuẫn được báo rõ
và đã thu hồi sau kiểm. Còn lỗi US-46 dẫn finding của kỳ khác vào kỳ
chưa có finding, và US-48 gán giờ tiếp nhận vào `deadline` của tool khi
hạn khôi phục đang trống. Mã lượt, dữ liệu đối chiếu và ảnh lưu trong
[bằng chứng tổng hợp](../evidence/runs/2026-12-12-source-audit-us41-48-003/result.json).

US-46 đã giới hạn finding và biên bản theo kỳ được chọn. US-48 dùng
trường hạn khôi phục và trả `null` khi hồ sơ trống. Browser cổng 8001
đạt cả ba ca chọn tự động từ dữ liệu trong quyền đọc. Bộ hồi quy
US-41–48 đạt 16/16 và bộ kiểm Python đạt 25/25, gồm trường hợp có hạn
và trường hợp trống hạn qua JSON Schema.
[Phạm vi kỳ và hạn](../evidence/runs/2026-12-12-scope-deadline-001/result.json) ·
[Hồi quy](../evidence/runs/2026-12-12-scope-deadline-regression/result.json).

Gợi ý trong chat dùng định dạng và cách tìm trường trên site hiện tại.
US-46 dẫn nhãn mức độ và trạng thái gốc, với phân loại `null` khi chưa có
ánh xạ. Chrome cổng 8001 đạt ba ca về nhập lịch, tra vật tư và finding có
nhãn mới sinh khi kiểm. Ba ca hồi quy phạm vi kỳ và hạn, 54 ca hồi quy
chat và phân quyền, cùng 26 kiểm thử Python đều đạt. Ma trận Bedrock đạt
60/60 khi hỏi 30 cách diễn đạt với vai trò đủ quyền và thiếu quyền.
[Gợi ý và nhãn mới](../evidence/runs/2026-12-12-chat-dynamic-data-003/result.json) ·
[Phạm vi kỳ và hạn](../evidence/runs/2026-12-12-chat-dynamic-pm-regression-002/result.json) ·
[Hồi quy chat](../evidence/runs/2026-12-12-chat-dynamic-regression-003/result.json) ·
[Ma trận Bedrock](../evidence/runs/2026-12-12-chat-dynamic-bedrock-matrix-002/result.json).

## Nghiệm thu Trợ lý và Tri thức trên site demo — 11/12/2026

Trên `shd-test.fresh.localhost:8001`, Chrome kiểm đủ US-41–48, năm luồng duyệt
và lưu nháp, các ca chặn truy cập và vòng đời nguồn PDF chữ, PDF scan, Markdown.
Hai lượt đối chiếu hoàn tất 24 ca theo phạm vi demo. Quy tắc tách tác giả khỏi
người công bố đã được xác nhận. Nguồn QA đã thu hồi sau khi kiểm trích dẫn và
quyền đọc lại. [Kết quả và giới hạn](../evidence/runs/2026-12-11-shd-ai-full-001/result.json).

## Nhánh tích hợp nhóm — 08/12/2026

`codex/team-integration` chứa Portal và AI tại `4b9135b`, nhánh B tại
`6787490` và nhánh C tại `582e3fd`. Bản vá tích hợp `21f470e` nối bộ
tính sẵn sàng vật tư theo lượng còn cần với M03, IC-03 với lịch cảnh báo và
Payment Entry với KPI tài chính. Hồi quy sử dụng các site `shd-test.*` độc lập
trên Bench. [Kết quả Bench](../evidence/runs/2026-12-08-team-integration-bench-001/result.json)
và [kết quả Chrome](../evidence/runs/2026-12-08-team-integration-browser-001/result.json)
ghi phạm vi đã chạy và chứng từ mẫu.

## Tình trạng công việc

| Phần/lát | Status | Bằng chứng hiện có | Còn thiếu / bước tiếp |
|---|---|---|---|
| Khung tài liệu DOC-GOV-001 | Verified (documentation) | Docs home/AGENTS/rule/manifest/task pack; checker đạt, 9 kiểm thử công cụ đạt. [Run artifact](../evidence/runs/2026-11-30-docs-001/result.json) | Duy trì theo rule; kết quả này không xác minh nghiệp vụ/runtime và không làm C01–C06 Done. |
| 15 quyết định C-D01…15 | Selected | [Sổ quyết định](../decisions/c01-c06.md), gồm C-D15 sau finding R05 | Áp dụng vào từng lát; không hỏi lại lựa chọn. Chưa có team review/merge được ghi nhận. |
| S00 — Bench baseline | Verified (native) | [Baseline trắng](../evidence/runs/2026-11-30-baseline-004/business_validation.json): Frappe 16.33.1/ERPNext 16.34.2, Python 3.14.10/Node 24.22.3, MariaDB 10.11.14; 21 integration tests, concurrency, HTTP, ba flow theo vai trò và AI context đạt | Bản app gốc từ archive eeecbeb; các lượt dựng/keep-site lỗi giữ trong evidence, không thay PASS của site trắng. |
| S01 — IC-02 v1/v2 | Verified (native/HTTP) | [Run cuối trên site trắng](../evidence/runs/2026-11-30-delivery-011/result.json), [contract](../implementation/contracts/IC-02/README.md); v1 giữ semantics, v2 custody/remaining; schema kiểm được DTO runtime | UI hồi quy giao Muse, không suy thành toàn bộ C01 Done. |
| S02/S02b — C02 | Implemented; browser verified một phần | Native 011 đạt count/freeze/recount; Muse M03/M05/M06 có evidence cũ. [R01 browser mới](../evidence/runs/2026-12-02-browser-r01-001/result.json) trực tiếp thấy chặn count1/hold2, rồi manager release và duyệt hợp lệ; 21 ảnh và native reads xác nhận | R01 đã PASS trong nhánh bổ sung; không suy toàn bộ T09–T11 hoặc C02 Done. |
| S03 — C01/C05 | Implemented; browser verified một phần | Native 011 đạt return/race/fault; Muse M01–M04/M17/M18 ghi nhận trả1, scope, xóa bảng cũ và mobile dùng được | R04 mất phản hồi mạng được người dùng loại khỏi đợt browser02/12; không tính PASS. B02 mobile là ghi nhận không chặn. |
| S04/S05 — C03/C05 | Implemented; browser verified một phần | Muse M07–M10 có evidence cũ; [R02 mới](../evidence/runs/2026-12-02-browser-followups-001/result.json) thấy server chặn tự duyệt với hai role và native Submit; checker khác duyệt thành công | R02 PASS cho nhánh bổ sung; không suy toàn bộ C03 Done. B01 email site test vẫn là ghi nhận không chặn. |
| S06/S07 — C04/C05 | Implemented; R05 fixed và retest PASS | Giữ [run FAIL](../evidence/runs/2026-12-02-browser-followups-001/result.json); guard C-D15 có [11 native tests PASS](../evidence/runs/2026-12-02-cancel-gate-001/result.json), [browser retest mới PASS](../evidence/runs/2026-12-02-browser-r05-retest-001/result.json) | C-BR-001 fixed/verified local; code chưa commit/push. Không suy toàn bộ C04/C05 Done hoặc production accounting/thuế đã duyệt. |
| S08 — C06 | Implemented; browser verified một phần, domain QA còn thiếu | [R03 mới](../evidence/runs/2026-12-02-browser-followups-001/result.json) thấy chặn WO chưa accepted và tự publish; lesson từ WO accepted được reviewer khác publish; A tìm1/B tìm0 và URL denied; revoke rồi A tìm0 | R03 PASS cho nhánh lesson/approved search; chưa thay layout catalog độc lập, A05 model evaluation hoặc domain expert review. |
| S09 — tích hợp/UI/upgrade | Implemented; browser QA PARTIAL | [Migration bản cuối hai lần](../evidence/runs/2026-11-30-upgrade-002/result.json) giữ hash 28 bảng cũ; [restore DB/files](../evidence/runs/2026-11-30-restore-001/result.json), [rollback DB/source cũ](../evidence/runs/2026-11-30-rollback-001/result.json) đạt. Native 011 có14 mục runner PASS, gồm44 unittest cases; Muse báo19 PASS/1 NOT RUN | [Review tiếp nhận](../evidence/runs/2026-11-30-muse-review-001/result.json) giữ PARTIAL; follow-up trong [phiếu Muse](c01-c06/muse.md). Portal A01 và independent review T46 chưa đủ bằng chứng. |
| Nhóm A/B ngoài giao điểm với C | Not assessed | [Phân công](../implementation/phan_cong_3_nguoi_hoan_thien_du_an.md) và [contract](../implementation/contract_tich_hop_nhom_3_nguoi.md) | Không suy trạng thái từ việc chưa thấy commit hoặc từ kết quả test cũ. |
| UX01 — thao tác theo ca | In progress; tổng quan chỉ đọc đã kiểm | Thực hành có hướng dẫn01/12 bộc lộ việc nhập ID/JSON, picker User rộng, lỗi khó hiểu và ký hiệu tiền sai; [phạm vi UX](c01-c06/plan.md#11-ux-ghi-nhan-tu-thuc-hanh-co-huong-dan) | Đã triển khai/kiểm lát tổng quan chỉ đọc theo C-D20; form ghi theo vai trò/trạng thái và tài chính còn tiếp. Giữ các gate nghiệp vụ và evidence cũ. |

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
artifact gốc, không sửa hồi tố. Tại mốc review30/11, app khớp toàn bộ file manifest native011;
điều này không chứng minh byte nguồn trong thời gian Muse chạy.

## Bước tiếp theo đã chọn

Ca thực hành có hướng dẫn ngày01/12 đã hoàn tất: Request `lrm5vku72r` Closed,
WO `q5segem5qj` Customer accepted, xuất dùng1, invoice00005 Paid120, hai PE50+70.
[Kiểm tra cuối chỉ đọc](../evidence/runs/2026-12-01-walkthrough-001/result.json)
đạt9assertions, gồm income120 và invoice không tạo SLE; người dùng tự thao tác
browser và gửi ảnh/text. Trong ca đã sửa scope hồ sơ KTV và quyền chọn Price List
của fixture riêng, cùng patch restore gate. Đây là một happy path có sẵn vật tư,
không tính phí công, VND demo không thuế; không đóng các gap R01–R05 hoặc toàn C.

1. R01–R03 đã PASS ở các run02/12 bên dưới. R05 FAIL cũ đã được sửa guard và
   retest PASS bằng fixture mới. Người dùng loại R04 về mất phản hồi mạng khỏi
   đợt browser này; không tìm công cụ hoặc chạy thêm ca mạng. Xem [phiếu browser](c01-c06/muse.md).
   Dataset ban đầu đã tiêu hao; không tái chạy preflight đầu hoặc reset nó dù
   hạn 02/12/2026 17:51:58 UTC+7 chưa tới. Giữ các fixture mới đã tiêu hao để truy vết.
2. Giữ B01 cấu hình email và B02 khả năng tìm nút mobile là ghi nhận không chặn;
   không sửa code hoặc cấu hình SMTP trong lượt review. Chỉ mở hồi quy rộng khi
   có bug/code thay đổi; native suite không cần chạy lại cho cập nhật tài liệu.
3. Ghi handoff giao điểm A/B, không thay bước portal hoặc domain/model review bằng
   thao tác Administrator và không đánh dấu toàn bộ T01–T46 PASS từ suite hẹp.

Baseline tài liệu/quyết định C đã đủ để agent tiếp tục mà không hỏi lại 14 điểm.
C01–C06 chưa được đánh dấu Done ở thời điểm này.
Ngày01/12 có patch local cho gate restore theo C-D10: KTV không cần Finance để
xác nhận khôi phục, vẫn kiểm đúng approval hiện hành. [Run mới](../evidence/runs/2026-12-01-restore-gate-001/result.json)
đạt6finance native cases trên site verify riêng. Người dùng đã thực hiện restore
trong ca học ở run walkthrough001; code này mới hơn commit71ace0d, chưa push. Bằng chứng cũ không
tự xác minh toàn bộ diff mới.
Code có thể đưa lên nhánh riêng để review và phối hợp kiểm bổ sung. Việc push
không đóng các khoảng trống nghiệm thu, không đồng nghĩa merge vào develop
hoặc cho phép triển khai production.

## Điểm tiếp tục khi đổi phiên — 02/12/2026

- Repo thực: `D:\PROJECT\ERP.SmartHelpDesk`, khác workspace upstream
  `D:\PROJECT\erpnext`. Nhánh `codex/c01-c06-delivery`, HEAD đã push `71ace0d`.
  Có thay đổi chưa commit: commercial.py, operations.py, finance_delivery.py,
  decision/tracker/plan/muse; script prepare_walkthrough và3run evidence01/12.
  Giữ nguyên toàn bộ; chưa tự commit/push/merge hoặc reset.
- Người dùng mới học kiểm thử, cần giải thích mục đích trước mỗi bước và hướng
  dẫn một ca/lượt. Phạm vi được giao là C01–C06 theo file phân công. Ca vừa học
  chủ yếu C04/C05 và một phần C01; M01–M04/M10 là dependency minh họa, không nhận
  thay toàn bộ việc nhóm A/B. Gợi ý trang chi tiết ca UX01 mới Proposed; cải thiện
  trực tiếp trong scope C05 trước, không coi trang tổng hợp toàn sản phẩm là task đã giao.
- Ca học đã kết thúc, không tiếp tục submit hoặc thu thêm: Request `lrm5vku72r`
  Closed; WO `q5segem5qj` Customer accepted; invoice `ACC-SINV-2026-00005` Paid120;
  PE `ACC-PAY-2026-00004`/`00005` lần lượt50/70. Native post-state9checks PASS.
  Tài khoản/ID/master/file password riêng trong input của walkthrough-prep-001;
  không in giá trị credential, không reset hoặc tái sử dụng input đã tiêu hao.
- Bug restore thực: KTV có Service/Inventory nhưng không Finance bị chặn khi xác
  nhận khôi phục. Local patch đưa restore vào gate nội bộ C-D10 như consume/start;
  giữ các kiểm hash/expiry/authority và quyền đọc Finance. Run restore-gate-001
  có6native tests PASS; người dùng sau đó thực hiện restore thành công trên UI.
- Lỗi fixture đã sửa riêng: scope customer/site của hồ sơ KTV; dispatcher cần
  quyền chọn Customer/Company native; accountant cần read/select Price List.
  Không xem các điều chỉnh fixture này là bằng chứng bộ quyền tối thiểu production.
  Customer có Desk role chỉ để thực hành, không chứng minh portal A03.
- Vướng UX còn lại: nhập mã/hash/JSON, picker liệt kê mọi User, ký hiệu rupee trên
  form SHD dù currencyVND, Evidence bị bọc JSON, trang trắng thoáng qua sau command.
  Chưa sửa UI rộng; ghi quan sát trong mục11 của plan, không tự tuyên bố tất cả là bug đã tái hiện.
- Runtime: WSL Ubuntu-24.04, user shd, Bench `/home/shd/frappe-bench`, site
  `shd-test.final.localhost`, web8000/realtime9000. Web đã restart sau patch bằng
  bench serve --noreload; phiên mới kiểm lại port/process, không kill/restart mù.
  Dùng site verify/disposable riêng nếu cần native regression, không chạy runner
  drop/recreate trên final. Browser QA mặc định Codex trực tiếp theo cập nhật dưới;
  đọc report trước, không
  mặc định chạy lại20ca. Trạng thái mới: R01–R03 PASS, R05 retest PASS, R04 NOT RUN;
  xem cập nhật dưới.
- Điểm bắt đầu phiên mới: đọc AGENTS, tracker, file phân công phần C và phiếu Muse;
  xác nhận scope với trạng thái đã có. Sau đó hướng dẫn ca C01 đầy đủ (kho→xe→dùng
  một phần→trả thừa) hoặc ca C02/C03 với fixture mới khi người dùng chọn tiếp.

## Cập nhật cách kiểm thử browser — 02/12/2026

Người dùng chọn Codex trực tiếp thực hiện browser QA; không ưu tiên giao batch
Muse nữa. Chỉ dùng Muse khi người dùng yêu cầu riêng. Mỗi bước kiểm thử mới lưu
ảnh màn hình thực tế và giải thích nghiệp vụ, thao tác, expected/actual, actor
và ID chứng từ để sau này lập báo cáo luồng có ảnh từng screen. Quy trình tại
[testing](../governance/testing.md), format tại [evidence](../evidence/README.md).

Bản cập nhật quy trình này tự nó không phải bằng chứng PASS; lượt R01 thực tế
được ghi riêng bên dưới. Ca học đã kết thúc được giữ nguyên, không chạy
lại để lấy ảnh. Giữ diff chưa commit, chưa commit/push/reset hoặc mở rộng A/B.

## R01 — kiểm kê dưới lượng giữ chỗ — 02/12/2026

Codex trực tiếp chạy browser bằng keeper/manager riêng trên fixture mới,
không reset hoặc dùng lại ca học cũ. [Run R01](../evidence/runs/2026-12-02-browser-r01-001/result.json)
PASS: server chặn `STOCK_COUNT_BELOW_HOLDS` khi count1/hold2; native read ngay
sau từ chối xác nhận actual2/hold2, phiếu Draft và review Pending. Manager khác
maker release có lý do rồi duyệt cùng binding: reconciliation Submitted,
review Resolved, actual1/hold0; sổ kho có đúng nguồn reconciliation về quantity1.

WO `906s2k26kd`, hold `90csd1tect`, count `MAT-RECO-2026-00002`, review `cm92ch5o61`.
[21 ảnh và giải thích theo bước](../evidence/runs/2026-12-02-browser-r01-001/steps.json)
được lưu, gồm form trước gửi, lỗi bị chặn và trạng thái cuối. Gián đoạn upload
đã được người dùng bật quyền file URL; tiếp tục đúng phiếu nháp, không tạo lại.
Hash app được lấy sau lần bị chặn và ở cuối, khớp nhau; chưa có manifest trước
bước browser đầu. Đây là giới hạn metadata, không suy hash hồi tố.

R01 đóng gap browser cụ thể; R02–R05 còn mở. Không đánh dấu toàn bộ T09–T11,
C02 hoặc C01–C06 Done. Không thay code nghiệp vụ hoặc chạy lại native suite.

## R02–R05 — lượt browser tiếp theo — 02/12/2026

[Run followups](../evidence/runs/2026-12-02-browser-followups-001/result.json):
R02 PASS, R03 PASS, R05 FAIL, R04 NOT RUN; overall FAIL. Có
[35 ảnh và mô tả](../evidence/runs/2026-12-02-browser-followups-001/steps.json),
[bản xem theo bước](../evidence/runs/2026-12-02-browser-followups-001/screens.html),
[bug và cách tái hiện](../evidence/runs/2026-12-02-browser-followups-001/bugs.json).
Tổng với R01 là56ảnh. App manifest trước/sau khớp; không thay code nghiệp vụ.

R02 dùng PO `PUR-ORD-2026-00004`, supply `ha7tp3uikq`: maker có Purchasing/Manager
bị chặn tự duyệt và native Submit, checker khác duyệt cùng hash thành công.
R03 lesson `ll6jg3ot85` từ WO `ha78fe3gme` Customer accepted: chặn nguồn Planned,
chặn tác giả tự publish, reviewer khác publish/revoke; KTV được giao WO tìm1→0,
người B tìm0 và không đọc được URL A. Fixture tác giả ban đầu có role KTV chưa
được giao nguồn nên picker chặn đúng; chỉnh riêng fixture tác giả thành reviewer,
người đọc A dùng KTV được giao thật. Cảnh báo native Customer picker của B giữ
trong observation; không suy bộ quyền tối thiểu production từ lượt này.

R05 invoice `ACC-SINV-2026-00006`/PE `ACC-PAY-2026-00006` là fixture riêng, total120,
paid50/outstanding70 trước thử. Khi manager gọi `cancel_service_invoice`, invoice
thành Cancelled, PE còn Submitted50 nhưng references rỗng, charge Reconciled và
mất sales_invoice. Site có `unlink_payment_on_cancellation_of_invoice=1`; custom
command gọi native cancel chưa kiểm dependency trước. C-BR-001 cần chặn bằng
guard server độc lập cấu hình và regression trên site disposable, rồi retest
browser với input mới. Không sửa thủ công dữ liệu FAIL hoặc đổi Accounts Settings.

R04 không có route.fetch/abort/network interception trong API browser được cấp;
ghi NOT RUN, chưa gửi write, không dùng click nhanh/API PASS thay thế. Không
đánh dấu toàn bộ C01–C06 Done; ca học01/12 và evidence gốc giữ nguyên.

## C-BR-001 — sửa guard và kiểm lại R05 — 02/12/2026

Người dùng đã đồng ý sửa và retest. `cancel_service_invoice` kiểm linked PE/JE
draft/submitted trước native cancel, trả `PAYMENT_DEPENDENCY` khi còn reference,
độc lập native auto-unlink setting. Không đổi Accounts Settings hoặc core ERPNext.
Decision C-D15, plan/IC-04/T35 được cập nhật; giữ patch restore có sẵn và toàn bộ diff.

[Run trước sửa](../evidence/runs/2026-12-02-cancel-gate-before-001/result.json)
tái hiện thiếu guard. [FinanceDelivery sau sửa](../evidence/runs/2026-12-02-cancel-gate-001/result.json)
đạt11tests trên site verify riêng: PE unlink bật/tắt, draft PE, draft JE và unpaid
cancel/replay cùng các regression tài chính có sẵn. Không chạy runner drop/recreate.

[Browser retest](../evidence/runs/2026-12-02-browser-r05-retest-001/result.json)
PASS trên fixture mới: invoice `ACC-SINV-2026-00007`, PE `ACC-PAY-2026-00007`.
Server chặn PAYMENT_DEPENDENCY; native before/after xác nhận invoice còn docstatus1,
outstanding70, PE Submitted50/reference giữ nguyên, charge Allocated và GL không đổi,
SLE invoice0. Có [7 ảnh/mô tả](../evidence/runs/2026-12-02-browser-r05-retest-001/steps.json)
và [bản xem](../evidence/runs/2026-12-02-browser-r05-retest-001/screens.html).

C-BR-001 Fixed/verified local, chưa commit/push. Run FAIL và dữ liệu invoice00006
không sửa hồi tố. R01–R03 và R05 có browser proof tại các mốc nguồn đã ghi;
R04 không chạy và sau đó được người dùng loại khỏi đợt này như cập nhật dưới;
chưa kiểm race payment/cancel hai connection hoặc toàn bộ C.

## Điều chỉnh phạm vi R04 theo người dùng — 02/12/2026

Người dùng xác nhận không cần kiểm thử mạng chập chờn. Loại R04/M19 về mất
response sau commit và retry qua browser khỏi đợt kiểm thử hiện tại; trạng thái
thực thi vẫn NOT RUN, lý do hiện hành là ngoài phạm vi theo yêu cầu người dùng,
không phải PASS và không còn là blocker của đợt này. Không tiếp tục tìm/cài công
cụ fault mạng. Giữ bằng chứng/native retry và các guard idempotency hiện có.

R01/R02/R03 và R05 retest đã PASS tại các mốc nguồn ghi trong run; đợt bổ sung
đã xử lý xong trong phạm vi điều chỉnh. Không suy toàn bộ T01–T46 hoặc C01–C06
Done; các giới hạn domain/model, portal và review khác vẫn theo tracker.

## Kiểm tiếp các luồng C còn thiếu — 02/12/2026

Người dùng cho phép Codex thực hiện liên tục các nhóm còn thiếu bằng fixture mới,
lưu ảnh/giải thích từng bước và bổ sung báo cáo. Không chạy mạng chập chờn,
không replay ca học, không commit/push/reset hoặc mở rộng toàn phần A/B.

G01 custody browser [PASS](../evidence/runs/2026-12-02-browser-inventory-001/result.json):
manager khai nhu cầu2; keeper reserve2/chuyển xe2; KTV được giao start và consume1;
keeper trả1. [23 ảnh/mô tả](../evidence/runs/2026-12-02-browser-inventory-001/screens.html),
native cuối xác nhận Stores1/Van0, một use1 và một return1, issue cost100,
hold remaining0. WO `kqebck2v9d`, visit `u1j2sbklf2`, transfer/issue/return
`MAT-STE-2026-00031`/`00032`/`00033`. Phân công trước reserve bị chặn đúng;
sau reserve/chuyển xe thì Assigned/Started được. KTV không có grant Finance.
WO mới vẫn In progress/visit Started, kế hoạch còn1 sau trả; không tạo invoice
hoặc kết luận charge/KPI đã đối soát. Manifest đầu run lấy sau khai kế hoạch,
trước reserve/transfer/consume/return; giới hạn metadata ghi trong result.

G02 [run nhiều visit](../evidence/runs/2026-12-02-browser-inventory-002/result.json)
có22ảnh: assign ở Stores rồi chuyển2 sang Van, hai lượt dùng mỗi lượt1;
Stores0/Van0/hold0, issue00036/00037 mỗi phiếu100. Consume2 khi còn1 bị chặn,
native sau từ chối vẫn một use. T07 custody đạt trong phạm vi này; cả hai visit
thực lưu Completed nên chưa thay bằng chứng cho nhánh Incomplete của T08.
Run overall FAIL vì C-BR-002: route mới nhưng trang trống hoặc hiện visit cũ;
read-only reload khôi phục bản ghi đúng, không gửi lại giao dịch. Chưa xác định
nguyên nhân và chưa sửa code để ép PASS.

G03 [trả sau hết hạn/hoàn tất kỹ thuật](../evidence/runs/2026-12-02-browser-inventory-003/result.json)
PASS trong phạm vi ghi:18ảnh, chặn trả vượt/âm/stale/cùng kho/quarantine;
native sau5lần từ chối giữ Stores0/Van1/Reject1 và return0. Trả đúng1 thành công
`85i5ft1mpn`, transfer00042, Stores1/Van0, một use1/return1; WO6bgo16mfie vẫn
Technically complete. Native Submit draft issue00041 từ Reject bị guard
QUARANTINED_STOCK chặn; draft0 và Reject1 giữ nguyên. Các bước trước trả là
API/native prerequisites, không tính browser PASS. Chưa kiểm Closed/Cancelled,
wrong-WO hoặc mọi nhánh quarantine của T04 bằng run này.

G04 [run Incomplete](../evidence/runs/2026-12-02-browser-inventory-004/result.json)
có24ảnh: WO `93cma1gesl`, visit1 `9kfv286q8s` Incomplete dùng1; release phần
còn1 làm shortage1 và start tiếp bị readiness chặn, native vẫn chỉ1visit/1use.
Keeper reserve thêm1 `fh99p8ual1`, KTV start visit2 `g20vasjhk0`, consume1 rồi
finish Completed. Plan2/used2/remaining0/hold0/shortage0; native Stores0, đúng
2issue00044/00045. T08 nhánh Incomplete/thiếu thật/giữ bổ sung phần còn cần đạt.
Overall FAIL vì C-BR-003: mở reserve từ phiếu có expiry chứa microseconds hiện
cảnh báo định dạng ngày mặc định; nhập lại đến giây thì thao tác hợp lệ. Chưa sửa.

G05 đang chạy fixture mua bù mới `h772ad5fk7` (prep005), run
`2026-12-02-browser-procurement-001`: keeper reserve từ Reject bị chặn,
reserve Stores1 thành công `ih16th206j`, transfer hold1 vào Reject bị chặn.
Purchaser tạo demand5 `jk1u0g9u5k`, requisition phân bổ1/net4/MR00006, PO00005
qty4 rate100; manager khác người lập đã approve, demand Ordered revision5.
Manager đóng thiếu khi PO còn chờ nhận bị server chặn; reason trống bị UI chặn.
Chưa receive/close-short hợp lệ trong ca này; không replay các bước đã thành công.
Các nhóm còn lại chưa được đóng bởi các run trên. Không gọi C01–C06 Done.

### Bàn giao task Muse theo yêu cầu mới — 02/12/2026

Sau gián đoạn máy/môi trường, Codex kiểm WSL Stopped và khởi động đúng Redis
13000/11000, web8000/realtime9000; MariaDB3306 active. Không reset/migrate site.
Browser tải lại đúng demandjk1u0g9u5k Ordered revision5 và manager8c1856f3;
native recovery read giữ ca đang dở. Không tính sự cố môi trường là test fault mạng.

Người dùng yêu cầu chuẩn bị task/file tại máy để tự gửi prompt cho Muse qua SSH.
[Phiếu chi tiết hiện hành](c01-c06/muse.md#muse-tiếp-quản-các-luồng-c-còn-thiếu--02122026)
gồm MC01–MC18, dữ liệu sẵn sàng Batch1, nhánh cần fixture/persona riêng, ảnh từng
bước, expected/actual, native source và báo cáo. Prompt sẵn tại
`output/muse-c01-c06-handoff/Prompt-giao-Muse.txt`.
Ban đầu **Prepared**: Codex xóa bản nháp khi người dùng chọn tự gửi. Sau đó
người dùng chuyển lại kết quả Muse; Codex đã kiểm chứng độc lập bằng ảnh, dump,
script tại máy và native read lúc 16:55 ngày 02/12/2026.

Run `2026-12-02-muse-c-remaining-001` có 61 file, 32 bước, 25 ảnh; 24 bước
tham chiếu ảnh hợp lệ. Không đồng nghĩa 32 màn hình đều có ảnh. MC01/MC02/MC04
có bằng chứng PASS; tổng hợp của Muse là 3 PASS / 0 FAIL / 3 BLOCKED, PARTIAL.
MC03 đã thực thi nhưng nhận hàng hợp lệ bị lỗi quyền Account; MC05 chỉ đạt
nhánh menu purchasing, chưa chạy manager đóng thiếu; MC06 chưa có fixture nên
chưa chạy. Chống gửi lặp chưa được chứng minh vì lần nhận đầu đã bị từ chối.

Native hiện tại: demand `jk1u0g9u5k` Ordered revision6, ETA08/12/2026; PO00005
Submitted qty4 rate100, received0; MR00006 Submitted, PR0; Stores1/Van0/Reject1,
hold `ih16th206j` còn1. App source hash khớp snapshot trước Muse. Keeper thiếu
Account select/read được kiểm lại trực tiếp. Chưa đủ căn cứ kết luận B01 chỉ do
fixture: nghiệp vụ nhận hàng của persona kho tối thiểu đang bị chặn; cần rà hợp
đồng quyền và adapter, không tự cấp Accounts User hoặc bỏ kiểm quyền để ép PASS.
`inventory.receive_purchase` gọi mapper trước khi đặt ignore_permissions cho PR.

Đối chiếu lưu tại `docs/evidence/runs/2026-12-02-muse-c-review-001/` gồm
native-live.json và review.json. Giữ nguyên evidence Muse, ca cũ, code và quyền;
R04/M19 tiếp tục NOT RUN theo yêu cầu bỏ phần mạng chập chờn. MC07–MC18 chưa có
bằng chứng thực thi trong run này. Chưa cập nhật báo cáo Word tổng hợp.

### Sửa B01 và chuẩn bị kiểm lại trên fixture mới — 02/12/2026

Theo yêu cầu người dùng, B01 đã Implemented theo [C-D16](../decisions/c01-c06.md#c-d16--thủ-kho-nhậntrả-hàng-mua-không-cần-quyền-kế-toán):
keeper không nhận thêm quyền Account/Accounts User. `inventory.receive_purchase`
và `procurement.return_rejected_purchase` kiểm source/scope/company/item/kho trước
adapter posting native; khôi phục request trong finally, business actor ở SHD
Command/Event vẫn là keeper. Native PR owner/modified_by là tác nhân hệ thống,
không giả người tạo native là keeper. Không đổi Frappe/ERPNext core/schema/API.

Native verify riêng `2026-12-02-receipt-permission-004` **4/4 PASS**: keeper tối
thiểu nhận/retry/trả lỗi/mua bù, guard role/scope/quarantine/PO binding, rollback
và phục hồi session khi mapper lỗi, nhánh legacy Administrator. Các run001/002
FAIL trước sửa cuối giữ nguyên; run003 đạt3/3 trước bổ sung hồi quy legacy.
`handoff-ready.json` cùng run004 **29/29 PASS** kiểm fixture và bảo toàn ca cũ.
Browser sau fix vẫn NOT RUN, không đóng B01 browser acceptance trước khi Muse chạy.

Hai input mới, mỗi bộ demand5/allocated1/PO4×100 đã duyệt độc lập, PR0 và tồn
Stores1/Van0/Reject1:

- prep006: WO `gmnc6lq6fs`, demand `gmq1o300od`, MR00007/PO00006;
  dành MC03 nhận3+1 và MC05 manager đóng thiếu.
- prep007: WO `grpigjgt1f`, demand `grqlamov4k`, MR00008/PO00007;
  dành MC06 trả1 lỗi, đóng nguồn PO, mua bù/duyệt/nhận1 tốt.

Đường input đầy đủ tại [task Muse hiện hành](c01-c06/muse.md#tiếp-tục-sau-sửa-b01--02122026).
Native-ready nằm cùng mỗi input. `jk1u0g9u5k` và ca học đã Paid vẫn nguyên,
chỉ đọc; không nhận tiếp PO00005, không chạy lại MC01/MC02/MC04 để lấy ảnh.
Server ping kiểm thật200/pong; cần Muse preflight lại browser/site/source trước ghi.
Task và `output/muse-c01-c06-handoff/Prompt-giao-Muse.txt` đã **Prepared để người
dùng tự gửi**, Codex chưa dispatch/Started. Task yêu cầu ảnh từng bước UI, lời
giải thích nghiệp vụ, native đối soát từng mốc, run mới và tiếp các nhánh thiếu
MC07–MC18 có input riêng; bỏ mạng chập chờn. Chưa cập nhật Word tổng hợp, chưa
commit/push/reset. File handoff.md Muse001 được đăng ký evidence Reference trong
manifest, không sửa evidence lịch sử.

### Muse002 và sửa B02 để tiếp tục MC06 — 03/12/2026

Đối chiếu run `2026-12-02-muse-c-remaining-002`: PARTIAL, 2 PASS/13 BLOCKED/
1 NOT RUN; 59 steps, 24 ảnh, 77 file tại lúc review. MC03 và MC05 PASS; B01 đã
có browser evidence persona keeper không Accounts User. MC06 đã nhận3+1
(PR00006) và trả1 lỗi (PR00007), bị B02 trước đóng nguồn PO. Nhánh còn lại chưa
được coi PASS. Native live sau sửa vẫn khớp checkpoint: prep006 Closed short
rev7/tồn4/0/2; prep007 Partially fulfilled rev7/tồn4/0/1/usable4/thiếu1.

B02 **Implemented, native verified**, theo [C-D17](../decisions/c01-c06.md#c-d17--manager-đóng-nguồn-po-theo-quyền-shd-không-cần-quyền-sửa-po-native).
Không gán là lỗi fixture đơn thuần: native manager thiếu cả PO read/write; UI
Link và server write gate đều cản quyền manager nghiệp vụ. Form đóng nguồn dùng
Data prefill từ demand đã đọc; command kiểm role/Service/Inventory scope, revision,
state, reason, exact PO/company/item/kho trước native updater, audit dưới manager.
Không cấp native PO read/write, không thay role/grant, không sửa core/schema.

Run `2026-12-03-purchase-supply-permission-001`: **5/5 native PASS** trên verify
riêng, gồm manager profile giống prep007 và manager chỉ AIS Service Manager đều
không PO read/select/write/submit, full replacement, guard negatives và atomic
rollback, cùng hồi quy keeper B01. `dialog-check.json` đạt7checks offline UI
schema/default/không gọi lookup; không thay browser acceptance. `resume-ready.json`
đạt43checks chỉ đọc: checkpoint MC06 đúng, old005/prep006/ca học Paid giữ nguyên.
Browser sau sửa B02 vẫn NOT RUN; cache giao diện site đã clear để lấy form mới,
không reset hoặc migrate site.

Task hiện hành [tiếp tục MC06 sau B02](c01-c06/muse.md#tiếp-tục-mc06-sau-sửa-b02--03122026)
và prompt `output/muse-c01-c06-handoff/Prompt-giao-Muse.txt` đã **Prepared để
người dùng tự gửi**, chưa dispatch/Started. Tiếp tục chính demand grqlamov4k
revision7 sau trả lỗi: manager đóng PO00007 → purchaser mua bù1 → manager khác
maker duyệt → keeper nhận1 tốt; không replay nhận/trả đã xong, không tạo fixture
thay thế. Run Muse mới, ảnh từng bước và business explanation/native từng mốc.
Chỉ nhánh còn thiếu MC06 trong đợt này, không mở MC07–MC18 hoặc A/B. Bỏ mạng
chập chờn/R04/M19, giữ mọi diff chưa commit, chưa commit/push và chưa ghép Word.

### Review MC06 sau Muse resume — 03/12/2026

Run `2026-12-03-muse-mc06-resume-001` có53file/58steps/21ảnh (19ở thư mục
screenshots chính và2trong probe), không thiếu ảnh được tham chiếu. Muse tổng hợp
PASS; Codex đối chiếu ảnh/native và đọc live: **B02 browser PASS**, manager đóng
PO00007 dưới đúng actor mà vẫn không native PO read/write. **MC06 posting PASS**:
demand grqlamov4k Fulfilled rev11, allocated5/open supply0, tồn5/0/1; Supply
668e8rkj6n → MR00009/PO00008 qty1 → PR00008; maker purchaser khác checker manager.
Có đúng2PR nhận và1PR return, không lặp PR nhận/trả cũ. MC07–MC18 chưa chạy,
network fault ngoài scope; chưa ghép Word.

**Review tổng thể PARTIAL do C-BR-004 mới, mức medium:** ảnh cuối
`screenshots/mc06r-purchasing-final.png` hiển thị Nhận tốt3/Nhận lỗi ròng1, trong
khi đã nhận3+1 tốt và trả1 lỗi thì phải là4/0. `supply_queries.py` cộng qty và
rejected_qty của mọi PR mà không phân loại return lỗi: PR00007 có qty=-1,
rejected_qty=0, nên trừ nhầm accepted và chưa giảm rejected. Bin/SLE/allocation
đúng; lỗi nằm ở tổng hợp dữ liệu hiển thị, chưa sửa trong lượt review này.
Không ghi đè PASS do Muse báo; giữ evidence gốc và ghi giới hạn ở đây.
`details.net_quantity=4` là lượng cần mua ròng ban đầu (5 trừ allocated1), không
phải usable hiện hành; usable5 phải lấy theo allocation. Sáu bước FAIL lịch sử
có các lần tool/assert đọc sai trường được hiệu chỉnh sau; không vì thế bỏ qua
lỗi tổng hợp thật trên màn cuối. Không replay ca để sửa ảnh.

Đối chiếu: `docs/evidence/runs/2026-12-03-codex-mc06-review-001/review.json`.
Bước tiếp: sửa/read-only retest số tổng hợp sau return lỗi và bổ sung báo cáo;
không tạo thêm giao dịch trên ca Fulfilled đã xong. Giữ nguyên code/dữ liệu trong
lượt review, mọi diff chưa commit và các ca đã hoàn tất.

### C-BR-004 đã sửa, Codex trực tiếp kiểm browser chỉ đọc — 03/12/2026

Theo yêu cầu mới, `supply_queries.get_supply_status` đã sửa tổng accepted/rejected
theo PR is_return và cờ native return_qty_from_rejected_warehouse (C-D18). Return
lỗi có qty âm giảm rejected net thay vì accepted; normal/accepted/mixed return
giữ đúng phép tính Decimal. Không thay allocation/shortage, scope, dữ liệu PR,
Bin/SLE hay metadata demand lịch sử; không sửa Frappe/ERPNext core.

Run `2026-12-03-browser-procurement-summary-001` **PASS trong phạm vi C-BR-004**:
6/6 pure unit tests không tạo DB records, native/API chỉ đọc trước/sau và Codex
trực tiếp dùng Chrome bằng purchaser51faa76d kiểm ca MC06 đã xong. Màn hình thật
hiện **Nhận tốt4 / Nhận lỗi ròng0 / Đáp ứng5 / Còn thiếu0**, statusFulfilled rev11.
7ảnh mới và lời giải thích từng bước tại
[screens.html](../evidence/runs/2026-12-03-browser-procurement-summary-001/screens.html),
[kết quả máy](../evidence/runs/2026-12-03-browser-procurement-summary-001/result.json).

Native transaction đặt READ ONLY; business SHA trước/sau trùng
`63fd0e1abd46adf4935a7c20ef09b7b16769974c0c5a6e242ad478a3e57e9678`, toàn bộ
counts chứng từ/command/event được theo dõi không đổi, roles/grants giữ nguyên.
Fingerprint bao gồm old005, prep006, prep007, ca học Paid, Bin/SLE/hold/nguồn.
Không tạo MR/PO/PR/return/hold/visit/consume/invoice/payment mới hoặc replay nhận/
trả/mua bù. Cross-scope vẫn bị từ chối. Lỗi thao tác công cụ khi chuẩn bị login
được ghi riêng, không phải FAIL sản phẩm; không lưu secret hoặc file credential tạm.

C-BR-004 **Fixed + browser verified**; review PARTIAL trước đó được giải quyết
riêng cho lỗi này bằng run mới, không sửa/xóa evidence cũ. B01/B02 và MC06 giao
dịch giữ bằng chứng Muse; MC07–MC18/C-BR-002/003 chưa được suy Done. R04/M19 mạng
chập chờn vẫn ngoài scope; Codex chưa commit/push/reset, chưa cập nhật Word tổng.

### Kiểm nhanh MC15–MC18 chỉ đọc — 03/12/2026

Theo yêu cầu người dùng, Codex trực tiếp kiểm browser bằng dữ liệu/persona sẵn
có; run `2026-12-03-browser-mc15-mc18-quick-001` **PARTIAL, không có full-case
PASS**: MC15/MC16 có các nhánh đạt nhưng còn thiếu, MC17 FAIL, MC18 còn BLOCKED.
22bước/22ảnh mới và giải thích theo luồng tại
[screens.html](../evidence/runs/2026-12-03-browser-mc15-mc18-quick-001/screens.html);
[case-results.json](../evidence/runs/2026-12-03-browser-mc15-mc18-quick-001/case-results.json)
ghi rõ đã kiểm/chưa kiểm, không dùng các ảnh FAIL lặp làm số bug độc lập.

- MC15: purchaser51faa76d đọc PO00008, list chỉ PO00007/00008; URL PO00005 ngoài
  site bị controller từ chối; file synthetic riêng tư ngoài scope trả403.
  Export server guard chưa chạy vì không có flow/persona export phù hợp; chưa
  có fixture kho giới hạn và company độc lập. Chỉ ẩn nút không coi server PASS.
- MC16: filter hợp lệ có nguồn; Link không chọn được WO ngoài scope và xóa bảng
  cũ. KTV đọc tri thức ở390×844 được sau đóng sidebar, cuộn được và đã reset
  viewport. Không suy PASS mobile visit/consume, stale write/double-click hoặc
  đổi quyền sau đọc; cần fixture/ý định ghi riêng. C-BR-002/003 chưa sửa.
- MC17: reviewer đọc được lịch sử Revoked/version/source; KTV đọc được Published
  hợp lệ và bị chặn nguồn customerB. Native API catalog lọc đúng KTVA/B, reviewer
  có quyền đọc lịch sử. **C-BR-005 mới, medium:** Catalog tri thức và Desk search
  mở native List SHD Knowledge thay delivery catalog, thiếu controls lọc.
  **C-BR-006 mới, high:** KTVA mở native list/form và đọc Content của Draft
  `2cn8mdnim9`/Revoked `2co1t6v5rr`; đây là lỗi publication guard trong scope,
  không phải cross-customer leak (nguồn B vẫn bị từ chối). Ảnh21/22 thấy Content;
  native-publication-check xác nhận guard read=true cho Draft/Revoked. Sửa đường
  vào catalog đơn thuần chưa chặn được URL native đã biết. Hai bug còn OPEN,
  chưa sửa code trong lượt test này.
- MC18: static lesson `ll6jg3ot85` ngoài site bị chặn; chưa chứng minh nhánh
  Knowledge grant còn nhưng quyền WO nguồn bị rút sau đọc. Thiếu user/grant riêng
  cho revoke-after-read và wrong-model lesson; không thu hồi/sửa grant của R03
  đã hoàn tất. Nhánh browser guest/customer/multi-version lineage chưa đủ bằng
  chứng, không suy từ native API.

Business SHA/counts của các ca theo dõi, corpus/grants/roles/file fingerprint và
app source hash đều trùng trước/sau. Không tạo hoặc sửa giao dịch, không reset,
không đổi quyền/credential. Corpus sẵn có14record:6current/1future/7expired theo
thời gian kiểm, phân biệt effective window với publication status. Dữ liệu SOP
là synthetic, không đánh giá domain/A05. R04/M19 mạng chập chờn ngoài phạm vi;
không commit/push, chưa ghép Word. Ưu tiên gỡ C-BR-006, sau đó C-BR-005 rồi mới
kiểm tiếp các nhánh catalog và fixture còn thiếu.

## Sửa C-BR-006 và C-BR-005 — 03/12/2026

**Hiện trạng mới nhất:** hai bug FIXED / VERIFIED LOCAL, theo C-D19.
[Run kiểm lại](../evidence/runs/2026-12-03-browser-knowledge-fixes-001/result.json)
có unit8/8, native18/18 và22 bước browser với
[ảnh và giải thích nghiệp vụ](../evidence/runs/2026-12-03-browser-knowledge-fixes-001/screens.html).
Giữ nguyên run quick FAIL phía trên làm lịch sử.

C-BR-006: native list/form và file nguồn dùng publication guard; KTV chỉ đọc
Published còn hạn đúng scope, Draft/Revoked/future/expired bị chặn. Quản lý vẫn
xem lịch sử, native kiểm cả reviewer sai site bị chặn. C-BR-005: sidebar và Desk
search mở shd-knowledge-catalog; lọc model ACC-R1, tìm rỗng và phục hồi đạt.

Ca học/MC06/các bộ procurement và corpus/role/grant/file có SHA/counts trùng trước
sau; không tạo giao dịch. Chỉ đổi metadata Page/Workspace/Sidebar cho điều hướng.
MC15–MC18 vẫn chưa full PASS: export/company/kho độc lập, mobile ghi, cache sau
đổi quyền, revoke-after-read/WO-source và wrong-model lesson còn thiếu fixture/
bằng chứng; guest/customer và lineage nhiều phiên bản chưa đủ. C-BR-002/003 còn
mở. Không chạy mạng chập chờn; không commit/push/reset; Word chưa ghép.

## Chuyển sang UX01 — 04/12/2026

Người dùng cho phép commit/push phần đã hoàn tất và chuyển sang giao diện nếu
phần thiếu bằng chứng không chặn việc đó. Bản sửa C-D15–C-D19 và các evidence
browser/native hiện có được bàn giao trên nhánh codex/c01-c06-delivery; không
đồng nghĩa toàn bộ C01–C06 Done. Kiểm trước commit:14 unit thuần bộ nhớ,7 check
form mua hàng offline và docs checker PASS; không chạy lại giao dịch ca cũ.

UX01 được ưu tiên triển khai tiếp trong Desk: chọn ca, xem ngữ cảnh và nguồn,
đi tới vật tư/mua hàng/tài chính mà không sao chép mã. Quyền server, approval,
transaction và audit giữ nguyên. Các nhánh export/company/kho, revoke-after-read,
WO-source, guest/customer và lineage chưa đủ bằng chứng vẫn bắt buộc trước khi
kết luận nghiệm thu đầy đủ; chúng không chặn xây UI. Mobile ghi/stale/double-click
chỉ kiểm với fixture riêng khi được phép, không replay ca đã xong. C-BR-002/003
là lỗi UI còn mở cần xử lý trong đợt giao diện. R04/M19 mạng ngoài phạm vi.

### UX01 lát đầu đã triển khai và kiểm — 04/12/2026

Phần sửa C01–C06 và evidence đã commit/push thành công `ca93988` lên
`origin/codex/c01-c06-delivery` theo yêu cầu người dùng. Sau đó triển khai C-D20:
Desk **Tổng quan ca** (`/desk/shd-case`), shortcut/sidebar và nút từ WO. Chọn ca
xem bối cảnh, lượt tác nghiệp, vật tư giữ chỗ và nhu cầu mua, mở native source.
[Run UX01](../evidence/runs/2026-12-04-browser-ux01-001/result.json) và
[ảnh từng bước](../evidence/runs/2026-12-04-browser-ux01-001/screens.html)
ghi bản cuối browser PASS cho lát chỉ đọc; giữ2 lần context FAIL trung gian.
Ca học và MC06/số chứng từ SHA không đổi. Web/realtime bật, không bật scheduler.

UX01 **In progress**: mới có tổng quan đọc, chưa có form ghi mới, finance tổng hợp,
display names site/KTV hoặc next-action theo trạng thái. C-BR-002/003 chưa đóng;
các negative security/fixture còn thiếu vẫn giữ cổng nghiệm thu, không bỏ là
"không quan trọng". Bước UI tiếp: tên dễ đọc, hành động đúng trạng thái/vai trò
và form vật tư trong ngữ cảnh, rồi finance theo đúng quyền. Không chạy lại ca cũ.
