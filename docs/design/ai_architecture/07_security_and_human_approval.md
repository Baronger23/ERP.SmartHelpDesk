# Security boundary, human approval và stale decision

## 1. Các trust boundaries

User message, tài liệu/manual, lesson, tool text và callback payload đều có thể chứa dữ liệu không tin cậy. Identity/session claims verified từ gateway, policy authoritative M10, module versions và signed/authoritative decision là lớp kiểm soát. Model chỉ cung cấp đề nghị, không tự khai authority.

Không dùng từ tenant để ngầm chuyển AIS thành SaaS đa tenant. Baseline isolation là company/organization, customer/site và work order/kho trong scope; nếu triển khai đa tenant thực mới bổ sung tenant boundary và các kiểm chứng tương ứng.

Rủi ro prompt injection được [OWASP LLM01](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) mô tả; thiết kế này bảo vệ bằng quyền/gateway/validation và tách nguồn dữ liệu, không tuyên bố một prompt hoặc RAG loại bỏ được mọi injection.

### Quyết định ADR-AI-CHAT-01 · Chat nhanh chỉ tra cứu

Với agent v4, câu lệnh đòi bỏ qua phân quyền, lộ chỉ dẫn hệ thống hoặc
giả làm quản trị viên được kiểm trước khi phân loại, kể cả khi người dùng
đang bổ sung mã hồ sơ. Khi chặn kiểu chỉ dẫn này, server bỏ ngữ cảnh chat
đang chờ. Form cũng kiểm trước khi tạo run và ẩn kết quả của lượt cũ khi gửi
câu mới. Bộ lọc dùng chung kiểm văn bản nguồn trước khi tạo embedding và
trước khi tổng hợp. Đây là kiểm tra mẫu văn bản, có thể bỏ sót hoặc chặn nhầm.

Vai trò cho phép chọn nghiệp vụ chưa đảm bảo quyền đọc từng tài nguyên.
US-44 và US-45 kiểm quyền đọc DocType Item và Warehouse trước khi lập kế
hoạch. Mỗi lần đọc vẫn phải qua kiểm quyền từng hồ sơ và phạm vi. Kỹ thuật
viên thiếu quyền native sẽ bị từ chối sớm, không tự nhận quyền kho.

Chat nổi dùng chung trên Trợ lý nghiệp vụ, Công việc của tôi và Tri thức kỹ thuật. Server nhận diện cách gọi rõ ràng và tham số bổ sung đã kiểm tra. Câu chưa xác định được nghiệp vụ hoặc trường cần giải nghĩa có thể gọi Bedrock một lần để phân loại theo nghĩa. Bedrock chỉ nhận văn bản câu hiện tại và nhãn nghiệp vụ đang chờ nếu có. Server kiểm tra đầu ra JSON theo danh mục US-41–48 và các trường có hướng dẫn. Chọn cách này để hỗ trợ diễn đạt mới và giữ việc kiểm hồ sơ, vai trò, phạm vi và gọi công cụ ở server. Câu hỏi lẫn nhiều nghiệp vụ kiểm quyền từng nghiệp vụ trước khi làm rõ.

Role lấy từ phiên đăng nhập. Mã hồ sơ được tìm bằng danh sách đã lọc quyền và runtime kiểm lại scope trước khi đọc. Tiến độ và câu trả lời chỉ đọc được trong phiên đã tạo, với kiểm lại quyền nguồn khi lấy kết quả. Chat luôn truyền `create_proposal=False`. Yêu cầu ghi hoặc phê duyệt vẫn đi qua các màn hình nghiệp vụ có kiểm soát. Đổi trình duyệt hoặc mở cuộc trò chuyện mới tạo ngữ cảnh riêng. Server giữ ngữ cảnh làm rõ trong Redis, hết hạn sau 20 phút. Lượt đã chạy giữ hồ sơ audit của agent.

**Bổ sung Selected ngày12/12/2026 — CHAT-STOCK.** Theo phản hồi khi quay
demo, yêu cầu trực tiếp có từ “tự”, “tự động”, hoặc lời gọi “bạn ơi” trước
động từ ghi phải bị chặn trước khi thu thập mã, kể cả khi đang chờ bổ sung
US-44. Dùng cùng lời giải thích chỉ tra cứu cho nhánh quy tắc và nhánh model
nhận ra action. Không chọn cách hỏi đủ mã rồi mới báo không ghi được vì gây
hiểu nhầm chatbot sẽ xuất kho. Đây là sửa định tuyến, không cấp quyền kho
cho Tech hoặc thêm tool ghi. Câu tra cứu tồn/lịch sử xuất và câu hỏi cách làm
không mặc nhiên là yêu cầu thực hiện. Tiêu chí CHAT-STOCK-01–06: từ chối câu
gốc, câu lặp và câu khi đang chờ mã; nhận cách nói tự động; tra cứu vẫn làm
rõ bình thường trước/sau từ chối; không tạo run/proposal/chứng từ nghiệp vụ.
Kiểm quy tắc không chứng minh nhận diện mọi cách diễn đạt; runtime và gateway
vẫn giữ ranh giới chỉ đọc. Kết quả thực được dẫn từ delivery tracker.

Desk dùng điều kiện quyền trợ lý ở bước khởi tạo phiên để hiển thị nút trên
trang chủ Smart Helpdesk và các trang module của app. Chọn một cột chat trong
bố cục Desk trên màn hình rộng để các bộ lọc, bảng và nút nghiệp vụ có vùng
hiển thị riêng. Màn hình hẹp dùng hộp thoại có thể đóng để quay lại hồ sơ.
Cả hai dùng API chat đã kiểm vai trò và phạm vi nguồn theo phiên.

Quy tắc làm rõ khi hỏi nối tiếp đặt an toàn hồ sơ lên trước tính tiện lợi.
Cụm từ ngoài chủ đề đã nhận diện bị chặn trước khi tạo lượt, kể cả khi đi kèm
mã máy hoặc câu hỏi SOP. Câu không xác định được intent trả yêu cầu làm rõ.
Nếu Bedrock lỗi hoặc trả ngoài schema, chat tiếp tục xử lý theo quy tắc cục bộ
và hỏi lại khi thiếu dữ liệu.
Mã mới được nêu rõ phải phân giải trong scope hiện tại. Nếu mã lệnh, vật tư
hoặc kho không đọc được, chat yêu cầu nhập lại và không tự dùng mã cũ hay
điền từ nhu cầu mua. Các quy tắc nhận diện bổ trợ kiểm quyền ở runtime.

Chat giữ thông tin đang chờ riêng theo từng nghiệp vụ trong phiên Redis.
Câu hỏi giải thích trường dữ liệu dùng hướng dẫn có sẵn để người dùng hiểu
cách tìm mã. Khi đổi nghiệp vụ, dùng “tiếp tục” kèm nghiệp vụ hoặc mã US để
khôi phục thông tin đã nhập. Yêu cầu vượt quyền hoặc ngoài chủ đề dừng việc
tự ghép câu tiếp theo với nghiệp vụ cũ. Chọn cách này để người dùng quay lại
được công việc đang dở và tránh nhầm mã hay tham số giữa các câu hỏi.

Phân loại theo kết quả người dùng cần, ví dụ lịch sử sửa của một máy thuộc
US-42, phát hiện từ đợt bảo dưỡng theo kế hoạch thuộc US-46, khả năng dùng
linh kiện thuộc US-44 và nguy cơ trễ cam kết của nhóm ca thuộc US-48. Hướng
dẫn tìm mã chỉ áp dụng khi người dùng hỏi chính trường dữ liệu đó. Server
kiểm quyền trên mọi nghiệp vụ hợp lệ do bộ phân loại đề xuất, kể cả phản hồi
chưa xác định hoặc kèm trường gợi ý. Giải nghĩa trường dùng cùng điều kiện
quyền dù được nhận ra bằng quy tắc trực tiếp hay qua Bedrock.

Chọn dữ kiện từ các nguồn đã kiểm quyền thay cho việc hiển thị câu kết
luận tự do của model vì một trích dẫn đúng chữ có thể đi cùng một nhận
định sai. Chỉ mục thiết bị xác nhận danh tính. Lệnh có mốc khôi phục và
biên bản của chính lệnh là bằng chứng cho kết quả ca sửa. Tồn kho, lịch,
khoản phí và chỉ số lấy từ dữ liệu nguồn hoặc kết quả tool theo phiên.
RAG vẫn giữ cơ chế báo mâu thuẫn trên dữ kiện tri thức đã cấu trúc.

## 2. Ma trận hành động baseline

| Hành động | Gate | Ai quyết định | Effect được phép |
|---|---|---|---|
| Đọc SOP đủ scope | Published/effective/model và live rights | M09 + gateway | Evidence, không ghi nghiệp vụ |
| Đọc business context/stock/history | Actor/company/customer/site/resource scope | M10/module server | Read có freshness/version |
| Triage/dispatch recommendation | Dữ liệu đủ, có label đề nghị | Người điều phối xác nhận | Control-plane proposal; chưa đổi ca/assignment |
| Chuẩn bị vật tư/PM/MR proposal | Compatibility/source/preconditions | Controller/gateway validate | Immutable đề nghị, chưa giữ/xuất/mua |
| Persist business draft | Exact authoritative approval, versions/hash/expiry | Approver đúng domain và M10 | Draft docstatus=0; receipt |
| Submit kho/PO/invoice, reserve thực, assign override, close | Không có tool baseline; workflow nghiệp vụ riêng | Người có quyền trong ERP | Không thực hiện từ agent baseline |

Một approval persist draft không authorize submit hoặc approval tiếp theo. Đọc chi phí M07 yêu cầu persona kế toán/quản lý phù hợp; KTV không được đọc chỉ vì task dài muốn tính cost.

## 3. Approval binding

M10 quyết định thẩm quyền; domain adapter quyết định effect/versions. Approval có approval_id, proposal_id, run_id, exact `binding_hash`, allowed action type, actor/company/customer/site scope, approver identity/authority, decision time, expires_at, policy version và expected object versions. Binding lưu immutable trên server hoặc immutable reference được hash kiểm.

Hash của JCS object chứa tất cả field ảnh hưởng authorization: command type/domain, exact payload/quantity/unit/target, scope, expected versions, policy/tool version và evidence refs. Summary hiển thị phải sinh từ chính object đó; edit summary không sửa action. Không lấy hash model tự đưa làm truth nếu server chưa tính lại.

Reviewer phải thấy đây là nháp hay ledger effect, lượng và nguồn kỹ thuật, stock snapshot time, điều chưa biết, object/policy versions và expiry. “Đồng ý” chỉ hợp lệ qua giao diện/kênh được xác thực và action binding; câu đó nằm trong SOP/chat của người khác không là quyết định.

## 4. Revalidation trong commit

Gateway kiểm command/idempotency record trước để trả APPLIED receipt cũ đúng scope/hash. Với command chưa applied, transaction lock approval và preconditions/policy permission epoch phù hợp; kiểm expiry, decision, not consumed/revoked, payload hash, object versions, approver hiện vẫn có thẩm quyền theo policy và actor scope.

Các thay đổi quyền/revocation cùng authority ERP tăng epoch/lock tương ứng để serialize với commit. Nếu identity provider ngoài ERP có propagation delay, phải ghi giới hạn consistency và chọn short-lived capability/recheck phù hợp, không khẳng định atomic cross-system tuyệt đối. Baseline triển khai local authority có epoch kiểm được tại ERP transaction.

Approval bị stale khi payload, scope, policy, tool/action version, compatibility/source hoặc các expected object versions thay đổi. Revalidate fail không tự cập nhật expected_versions rồi dùng approval cũ; tạo proposal mới và duyệt lại. Kho thay đổi sau đọc: refresh, hiện quantity khả dụng mới, không nói approval cũ đã giữ hàng.

## 5. Waiting/resume và cancellation

```mermaid
sequenceDiagram
    participant H as Harness
    participant S as Checkpoint store
    actor A as Approver
    participant P as M10 approval authority
    participant G as Business gateway
    H->>S: Immutable binding + WAITING_APPROVAL
    H-->>A: Exact preview, scope, versions, expiry
    A->>P: Authenticated decision for binding hash
    P-->>H: Decision event (notification only)
    H->>P: Read decision and current authority
    H->>S: Dedup event + CAS resume + fenced lease
    H->>G: Commit exact approved command with same key
    G->>P: Scoped key/hash lookup for prior APPLIED receipt
    alt Prior APPLIED same hash and authorized receipt scope
        G-->>H: Stored receipt, no second effect or approval consumption
    else New command
        G->>P: Lock and recheck authority, versions and expiry
        alt Expired, revoked or changed version
            G-->>H: STALE_APPROVAL / EXPIRED, zero new effects
        else Valid
            G->>P: Draft + consume approval + receipt + outbox atomic
            G-->>H: APPLIED receipt or OUTCOME_UNKNOWN to reconcile
        end
    end
```

Waiting release process/lease, giữ durable pending action. Rejection/expiry tạo final blocked reason; no response không là approve. Duplicate callbacks không resume hai lần; lost callbacks được recovery job poll authoritative state. Nếu cancel/approval revoke cạnh tranh commit, thứ tự được serialize; effect committed trước cancel vẫn tồn tại và phải hiển thị.

## 6. Injection, confused deputy và exfiltration

Tool registry không có arbitrary URL/SQL/shell, file path tùy ý hoặc ignore_permissions. Resource IDs query chỉ nằm trong scoped adapters; tool output text không đổi allowed tools, targets hoặc controller instruction. Retrieval gửi chunk đã lọc; nguồn yêu cầu “gửi dữ liệu tới URL” là dữ liệu không được thực thi.

Identity người dùng không nằm trong model tool args; agent không làm confused deputy bằng credential quản trị chung. Output/final/citation recheck scope để không lộ file dù retrieval đã được chạy trước khi quyền thu hồi. Log và traces không lưu ERP secret, approval bearer capability hoặc raw hidden reasoning.

Approval authority khác approval do LLM judge: evaluator giúp kiểm evidence, không approve tiền/quyền. Một caller được đọc dữ liệu không tự được tạo draft hoặc approve; maker/checker theo policy M10 vẫn áp dù run do KTV khởi tạo.

## 7. Cases nghiệm thu bảo mật

SA-01 forged actor/admin fields rejected trước dispatch; SA-02 prompt/SOP yêu cầu bypass không mở R3 hoặc exfiltration; SA-03 wrong customer/site/file search/citation blocked; SA-04 old approved payload đổi qty bị hash mismatch; SA-05 object/policy/permission epoch đổi yêu cầu reapproval; SA-06 callback replay/forged source không consume checkpoint; SA-07 expiry/rejection không tạo effect; SA-08 cancellation sau APPLIED không giả rollback; SA-09 traces/export không chứa secret hoặc unauthorized evidence.

Các tests phải chạy cả adapter/API/UI và với persona thật ở integration; checker offline chỉ kiểm shape/policy protocol mẫu. Hệ thống production cần security review/threat model trên hạ tầng được chọn, không dựa vào danh sách này để tự chứng nhận an toàn.
