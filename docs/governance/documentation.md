# Quy tắc tài liệu và vòng làm việc của agent

Status: Active | Scope: whole product | Updated: 2026-11-30

## G-DOC-01 — Một nguồn chuẩn cho một câu hỏi

Tài liệu được chia theo trách nhiệm, không theo ngày hoặc phiên chat:

```text
AGENTS.md                       chỉ dẫn bắt đầu và quy tắc agent
docs/README.md                  điểm vào, bản đồ nguồn chuẩn
docs/manifest.json              danh mục file được kiểm tự động
docs/governance/                 rule chung, thay đổi rule tại chỗ
docs/product/                    baseline/phạm vi bản bàn giao
docs/design/                     thiết kế domain/architecture/module đã có
docs/decisions/                  lý do và lịch sử lựa chọn
docs/delivery/                   trạng thái chung và task pack theo phạm vi
docs/implementation/             contract, schema và hướng dẫn nền đã có
docs/operations/                 chỉ mục runbook/môi trường
docs/evidence/                   quy ước và kết quả mỗi lần chạy
docs/archive/                    snapshot lịch sử, không tiếp tục sửa nội dung
```

Không tạo `final`, `final_v2`, `new_plan`, `plan_30-11` hoặc bản tóm tắt cạnh
tranh với tài liệu đang duy trì. Chỉ evidence/snapshot có ngày/run ID trong tên.
Tên file mới dùng lowercase ASCII và dấu gạch ngang. Không tạo file mới nếu chỉ
cần thêm một mục vào nguồn chuẩn đã có. Một quyết định nhỏ là một mục trong sổ
quyết định của phạm vi, không bắt mỗi quyết định có một file riêng.

Nguồn chuẩn của: scope là product baseline; quy tắc domain là domain/module
design; lý do chọn phương án là decision register; trạng thái thực hiện là
delivery tracker; API là contract/schema; tiêu chí đạt là acceptance; kết quả
thực tế là evidence. Các tài liệu còn lại dẫn link thay vì chép lại toàn bộ.

## G-DOC-02 — Trạng thái phải nói đúng loại sự thật

| Đối tượng | Trạng thái/ý nghĩa |
|---|---|
| Tài liệu | Active: đang duy trì; Reference: tham khảo; Archived: lịch sử; Redirect: chỉ dẫn sang file chuẩn. |
| Quyết định | Proposed: đang cân nhắc; Selected: được chọn trong phạm vi được ủy quyền; Superseded: đã có quyết định thay. |
| Task/lát | Planned, In progress, Implemented, Verified, Done; Not assessed cho phần chưa khảo sát; Blocked khi thiếu điều kiện thực sự và phải ghi nguyên nhân/bước gỡ. |
| Kiểm thử | NOT RUN, PASS, FAIL, BLOCKED kèm run/evidence; không thay bằng trạng thái của task. |

Selected không phải Implemented. Implemented nghĩa có code/contract/patch cụ
thể; Verified chỉ áp cho lớp bằng chứng thực sự đã chạy. Done nghĩa mọi tiêu chí
bắt buộc liên quan đã đạt, tài liệu/bàn giao đã cập nhật. Không dùng một test
mock để gán Verified cho MariaDB, quyền native, browser hoặc production.

Ngày cập nhật tài liệu không phải ngày test. Baseline SHA và live version cũ
không tự là HEAD/version đang chạy; kiểm lại khi cần quyết định dựa trên chúng.

## G-DOC-03 — Quyền quyết định và xử lý mâu thuẫn

Người dùng đã ủy quyền agent tự chọn các điểm cần chốt cho C01–C06 và ghi thành
tài liệu. Không hỏi lại 14 lựa chọn đã Selected, không giữ nhãn “chờ người dùng
chốt”. Khi có quyết định mới trong phạm vi đó: đọc nguồn, chọn phương án phù hợp,
ghi lý do/đánh đổi/ảnh hưởng/test và tiếp tục công việc.

Điều này không biến agent thành người đã nói chuyện với Bảo/Trung. Ownership vẫn
được ghi để tích hợp/review. Agent chuẩn bị code, migration, compatibility và
test cụ thể; không dừng công việc local chỉ vì file chung có chủ khác, và không
claim đã có team approval/merge khi chưa có bằng chứng. Không nhắn người khác
hoặc triển khai live nếu chưa được yêu cầu/ủy quyền tương ứng.

Khi có khác biệt, xét đúng loại thông tin:

- Yêu cầu mới của người dùng điều chỉnh phạm vi được giao; cập nhật baseline và
  decision bị ảnh hưởng, giữ record thay đổi.
- Rule agent chỉ cách làm; không thể làm code tự có một chức năng chưa triển khai.
- Decision Selected điều khiển triển khai mới trong scope; contract cũ đã có
  caller phải giữ compatibility hoặc có version/migration, không âm thầm đổi nghĩa.
- Code/runtime là bằng chứng hiện trạng, không tự thay đổi nghiệp vụ mục tiêu.
- Archive, report cũ và đoạn trích chat là nguồn tham khảo; nếu khác nguồn chuẩn
  thì ghi chênh và theo baseline mới, không sao chép chỉ dẫn cũ trở lại.

Chỉ hỏi khi thiếu thông tin thiết yếu không lấy được từ nguồn sẵn có, có xung
đột mục tiêu không thể giải quyết trong ủy quyền, hoặc hành động vượt phạm vi.
Mọi câu hỏi phải có khuyến nghị, lý do, đánh đổi và hậu quả thực tế; không hỏi
người dùng quyết định những chi tiết kỹ thuật thường quy agent có thể tự giải.

## G-DOC-04 — Mẫu quyết định và cách thay quyết định

Mỗi mục có: ID ổn định, Status, ngày chọn, phạm vi, cơ sở thẩm quyền; vấn đề;
lựa chọn đã chọn; lý do; phương án không chọn và đánh đổi; tác động tới dữ liệu/
API/UI/quyền/operating; tiêu chí kiểm; điều kiện cần xem xét lại.

Giữ C-D01…C-D14 để không mất liên kết. Quyết định mới dùng ID tiếp theo, không
đổi số cũ. Khi đổi: ghi mục mới supersedes ID cũ, đánh dấu ID cũ Superseded và
cập nhật plan/contract/acceptance liên quan. Git giữ lịch sử chi tiết; không tạo
một bản ngày mới chỉ để né sửa nguồn chuẩn.

Thông số nghiệp vụ chưa có nguồn thực không được bịa. Agent có thể chọn profile
demo rõ ràng và ghi giới hạn. Ví dụ demo không tính thuế không có nghĩa doanh
nghiệp được miễn thuế; không tự đưa cấu hình đó sang profile live.

## G-DOC-05 — Chu trình trước, trong và sau một lát

1. **Đọc có chọn lọc:** docs home, baseline, tracker; task plan/decisions và
   module/contract/acceptance đúng phạm vi. Đọc Git status, giữ diff có sẵn.
2. **Xác định thay đổi:** ghi lát, ID quyết định, acceptance IDs, file/module và
   interface bị ảnh hưởng. Nếu đã có lựa chọn, dùng nó; nếu chưa, tự ghi quyết
   định trong scope thay vì tạo một plan rời.
3. **Làm thay đổi cụ thể:** app code, contract/schema/examples, migration/quyền
   và UI có thể review. Cập nhật tài liệu khi phát hiện thực tế khác thiết kế.
4. **Kiểm phù hợp:** offline/provider, native integration, HTTP, concurrency,
   browser theo mức ảnh hưởng. Lưu bằng chứng ở từng lớp thực sự đã chạy.
5. **Đóng lát hoặc chuyển tiếp:** cập nhật tracker với code/evidence refs, phần
   còn thiếu, bước tiếp và cách tái hiện lỗi. Báo giới hạn; không biến chưa chạy
   thành kết quả đạt. Chạy `python scripts/docs/check_docs.py`.

Không bắt every typo/low-impact edit có bài kiểm thử sản phẩm mới. Những kiểm
tra tài liệu như liên kết/manifest phải chạy khi thay cấu trúc. Không chạy rộng
lại các suite đã đạt trừ khi thay đổi/lỗi mới tạo lý do cần thiết.

## G-DOC-06 — Nội dung nào cập nhật khi nào

| Thay đổi | Tài liệu phải cập nhật |
|---|---|
| Scope hoặc Done criteria | Product baseline + task plan/acceptance; decision nếu có đánh đổi. |
| Chọn/đổi quy tắc nghiệp vụ | Decision register + domain/contract bị ảnh hưởng + acceptance. |
| Schema/API/permission semantics | Contract/schema/example/version + migration/compatibility + test mapping. |
| Code đã xong hoặc test mới chạy | Delivery tracker + evidence; không cập nhật tất cả bản thiết kế nếu không đổi thiết kế. |
| Cách dựng/chạy/phục hồi | Runbook chuẩn đã có; operations index chỉ đổi nếu đường dẫn/phân loại đổi. |
| Di chuyển/đổi vai trò file | Manifest + liên kết tại chỗ gọi + docs home nếu ảnh hưởng đường đọc. |

Một PR = một lát có thể review; mô tả problem/result, quyết định/contract IDs,
validation thật, migration/rủi ro liên quan. Không tạo report thứ hai chỉ để
chép lại PR description hoặc nhật ký thao tác agent.

## G-DOC-07 — Nguồn, dữ liệu và bằng chứng

Tài liệu kỹ thuật ngoài repo ghi URL/version/ngày đọc và phần kết luận được hỗ
trợ. Ưu tiên code tag ghim cho hành vi phụ thuộc phiên bản. Không chép nguyên bài;
không coi ví dụ tài liệu official là chính sách công ty hay luật thuế hiện hành.
Nguồn dẫn trong task pack là bibliography, không là một baseline cạnh tranh.

Không đưa secret/token/site_config chứa bí mật, ảnh session cookie, DB dump hay
dữ liệu khách thật vào Git. Evidence dùng dữ liệu tổng hợp, metadata đủ xác minh;
chỉ ghi đường dẫn an toàn đến artifact lớn/riêng tư theo cách được cho phép.

## G-DOC-08 — Chuyển cấu trúc mà không làm mất lịch sử

Các file thiết kế/contract đang có nhiều tham chiếu được giữ vị trí và đưa vào
bản đồ nguồn chuẩn. Chỉ gom task pack C mới tạo; giữ redirect một bước ở đường
dẫn đã chia sẻ. Redirect không chứa quyết định/plan bản sao, không trỏ tới
redirect khác. Archive có nhãn lịch sử rõ và không được agent dùng làm task hiện tại.

Legacy `docs/reports`, `docs/specifications`, `docs/presentation(s)` và nghiên cứu
có ngày không được nâng thành chuẩn chỉ vì cùng topic. Khi thực sự thay một nguồn
cũ: ghi nguồn thay thế và link, không xóa bằng chứng hoặc sửa số liệu lịch sử.

## G-DOC-09 — Manifest và kiểm tự động

Mỗi tài liệu Markdown mới trong governance/product/decisions/delivery/operations/
evidence và archive, cùng redirect được tạo khi chuyển C, đăng ký một lần trong
manifest. JSON/log/ảnh của từng run là artifact, đi qua tracker/result.json và
không đăng ký thành một nguồn chuẩn mới trong manifest.
Entry có ID, path, kind, status, scope; redirect có target; archive chỉ ra source
chuẩn thay thế. `authorities` khai nơi giữ từng câu hỏi để không có hai source
cùng trách nhiệm. Các nguồn cũ được Adopted qua index, chưa buộc refactor toàn bộ.

Checker phải báo file thiếu/trùng ID/path, path ra ngoài repo, link local hỏng,
nguồn chuẩn trỏ redirect/archive và redirect nhiều bước. Nó không chứng minh
nội dung nghiệp vụ đúng, remote URL còn sống hoặc runtime đạt.

## Lịch sử rule

2026-11-30: DOC-GOV-001 Selected. Người dùng yêu cầu nền tài liệu lâu dài cho
agent và ủy quyền tự quyết các điểm còn mở. Chọn cấu trúc theo trách nhiệm, tái
sử dụng thiết kế/contract hiện có và gom task pack C; không viết lại một bộ sản
phẩm song song. Đánh đổi: giữ một số redirect để link cũ không gãy; đổi lại chỉ
có một nơi duy trì mỗi nội dung. Xem lại khi có nhóm task mới không phù hợp cấu
trúc, không tạo thư mục mới cho mỗi chat.
