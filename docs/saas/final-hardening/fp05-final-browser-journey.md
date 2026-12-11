# FP05 Integrated browser journey

Status: Active | Scope: functional browser journey executed; comprehensive signoff open | Updated: 2026-12-11

[Evidence index](../../evidence/runs/2026-12-11-fp03-fp05-browser-001/result.json) lưu raw runs/failures/adjudication, từng bước có ảnh thực,
purpose/expected/actual/actor/source IDs và source+bundle hashes. Browser đã kết nối
Edge hiện có; dùng tab61 ở nền, login/logout tuần tự. Secret entry không chụp.
Không rebuild/migrate giữa run; regression001, polish001 và final001 có fingerprint
source/bundle đầu-cuối giống nhau. Final001 chỉ là affected-case regression.

| ID | Actual execution | Disposition / limits |
|---|---|---|
| J01 | Guest tạo Applicant; native welcome/reset/password; complete Owner; gửi company | Phát hiện native bundle POST root cmd chưa được hook nhận. Fix chỉ nhận exact native method/path/key; recovery qua native Forgot Password, không ghi verification marker trực tiếp. Original FAIL giữ nguyên |
| J02 | Platform Admin manual approval; worker provision/activate; Owner xem Active/reason/URLs | PASS. Tenant07b00ce4-ad1d-4528-8dc5-114fcd7bf61a Active, DB/site riêng; native zero demo/business rows |
| J03 | Native tenant setup; CustomerA tạo Request mới trên AIS Portal | PASS theo hai nhánh độc lập. Thư tenant hết hạn1200giây đúng native policy; cấp lại native key bằng operator cho đúng synthetic User, rồi browser set password/login. Không coi AIS masters là tự tạo bằng UI |
| J04 | Dispatcher triage/acknowledge→WO→estimate; Customer duyệt | Request kdhpvruk7g, WO n04u9cme0n, Estimate nh67ddhl05. Dự toán658.500VND; đúng Contact Authority và binding |
| J05 | Keeper reserve; Dispatcher assign; Tech visit/consume/upload/finish/time/restore | Booking conflict bị chặn đúng. Tạo Technician synthetic riêng để không sửa lịch demo đang dùng. Visit v1fk9khntu, Material Use vb99g3qu2g, Time Log00e7ffigl6. One native stock issue;0,01giờ billable nằm trong thời lượng visit thật |
| J06 | Purchasing mua bù→Manager độc lập duyệt→Keeper nhận accepted1/rejected0 | Nhánh shortage riêng của demo AIS, không cùng WO mới. Supply rr1grhviqk; MR/PO/PR00002. Native docstatus/qty và maker/checker PASS. Fresh partial/quarantine write không thực hiện lại; seed evidence riêng |
| J07 | Customer nghiệm thu→Dispatcher đóng Request→Accountant charges→native SI/PE submit | SI ACC-SINV-2026-00002, PE ACC-PAY-2026-00002;658.500VND, outstanding0. WO Customer accepted, Request Closed; balanced GL, không xuất kho lại khi lập SI |
| J08 | KPI live theo Company/kỳ; Manager xem PM, knowledge và AI-off | KPI10/10response,2/5restore,1/1PM tại mốc quan sát. Live không đại diện finance snapshot. PM/finding→repair/knowledge publication không có fresh browser mutation; không dùng view thay proof workflow |
| J09 | CustomerB biết ID vẫn bị403; BMS yêu cầu session riêng; four-app themes/mobile; modal/offline/empty | Selected checks PASS sau adjudication đúng thông báo. Không thay deep security/FP01/full negative matrix |

Native reconciliation riêng:11/11PASS. Các SLE/GL/SI/PE/PR được đọc từ database
thật, không cập nhật ledger trực tiếp. Tệp TXT upload trong lượt thực hiện thuộc
SHD Visit/is_private1, không tự công bố lên Portal. Giữ giới hạn inventory/finance
của Dispatcher/Tech; không thêm quyền chỉ để làm UI test xanh.

Raw verdicts không được đổi: sai native English label/format, expectation về Visit
file, role và toast sau redirect được phân loại riêng; lỗi focus/raw labels được
sửa ở run sau. Một raw PASS ở guessed /pm chỉ khớp navigation text bị bác bỏ khi
review; PM thực tế mở qua /maintenance có bước riêng.

Comprehensive final acceptance **NOT RUN**, chờ security review riêng và các
phần browser chưa phủ. Không coi dependency chưa hoàn thành là PASS; không gọi
chuỗi này là toàn bộ cold-start master setup hoặc toàn bộ M01–M10 browser acceptance.
