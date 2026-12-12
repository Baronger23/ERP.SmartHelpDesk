# Orchestration, lifecycle và transaction protocol

## 1. Lifecycle run và outcome

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> RUNNING: authorize and acquire lease
    RUNNING --> WAITING_INPUT: context insufficient
    RUNNING --> WAITING_APPROVAL: proposal checkpointed
    WAITING_INPUT --> RESUMING: authorized input event
    WAITING_APPROVAL --> RESUMING: valid decision event
    RESUMING --> RUNNING: CAS, new lease, revalidate
    RUNNING --> VERIFYING: enough observations
    VERIFYING --> RUNNING: bounded replan
    VERIFYING --> COMPLETED: objective satisfied
    VERIFYING --> PARTIAL: verified subset and missing evidence
    RUNNING --> BLOCKED: permission, conflict or budget
    RUNNING --> FAILED: unrecoverable system error
    WAITING_APPROVAL --> BLOCKED: expired or rejected
    CREATED --> CANCELLED: cancel before dispatch
    RESUMING --> CANCELLED: cancel event
    VERIFYING --> CANCELLED: cancel event
    RUNNING --> CANCELLED: cancel event
    WAITING_INPUT --> CANCELLED: cancel event
    WAITING_APPROVAL --> CANCELLED: cancel event
    COMPLETED --> [*]
    PARTIAL --> [*]
    BLOCKED --> [*]
    FAILED --> [*]
    CANCELLED --> [*]
```

Terminal states không được sửa thành success khi một tool chạy lại. Một yêu cầu tiếp tục sau terminal tạo run mới liên kết run trước và context mới; key lệnh cũ vẫn không đổi khi chỉ reconcile cùng command. CREATED có run persisted; chỉ RUNNING/RESUMING có worker lease. WAITING không giữ request mở.

COMPLETED nghĩa objective đã đạt theo success predicate, có thể chỉ “đã chuẩn bị draft”; không suy ra kho đã giữ hay chứng từ submitted. PARTIAL có verified facts và thiếu bước; BLOCKED không đủ điều kiện tiếp tục; FAILED là lỗi hạ tầng/hợp đồng không khôi phục được; reason_code đi kèm để không gộp lỗi vào shortage.

## 2. Luồng chính nhiều bước

Chat nhanh bổ sung điểm vào `agent_chat.ask` (POST) và `agent_chat.result` (GET).
POST nhận mã cuộc trò chuyện, câu hỏi và khóa lượt từ trình duyệt. Phản hồi
`clarify` yêu cầu thông tin còn thiếu trước khi tạo run. Phản hồi `denied` báo
nghiệp vụ vượt quyền. Phản hồi `running` có mã lượt đã tạo và dùng cùng luồng
worker như form. GET chỉ trả kết quả khi mã lượt thuộc cuộc trò chuyện của
phiên hiện tại và người hỏi vẫn đọc được nguồn. Số liệu tồn, tương thích và
lịch lấy từ kết quả công cụ đã kiểm, với phần tổng hợp model mở riêng để đọc.
Desk và các trang nhân viên dùng chung hai điểm vào này. Trong Desk, chat giữ
ngữ cảnh khi chuyển giữa các module trong cùng phiên SPA.
Phản hồi `explain` giải nghĩa trường dữ liệu theo quyền hiện tại, giữ câu hỏi
đang dở và không có mã lượt. “Tiếp tục” kèm nghiệp vụ lấy lại các tham số của
nghiệp vụ đó. `clarify` hỏi phần còn thiếu, rồi runtime kiểm scope trước khi tra cứu.
Gợi ý nhập liệu nêu định dạng và nơi lấy mã từ site đang dùng. Mã, kho, kỹ năng,
số lượng và thời điểm cụ thể đến từ yêu cầu hoặc hồ sơ trong phạm vi đọc.
Khi phân tuyến cần Bedrock, server chỉ nhận một trong các dạng đã khai báo
trong JSON, gồm loại yêu cầu, mã US liên quan và mã trường cần giải nghĩa.
Giới hạn đọc phản hồi phân tuyến là tám giây. Hồ sơ và tham số được kiểm
bằng nguồn Frappe ở bước riêng. Workflow tra cứu vẫn dùng ngân sách model
của chính lượt chạy.
Khi Bedrock chọn workflow kèm trường cần bổ sung, server giữ mã nghiệp vụ
để kiểm quyền và xác định lại trường còn thiếu từ schema. Trường gợi ý của
model không được sử dụng như một giá trị đầu vào.

Ở bước tổng hợp dùng chung US-41–48, Bedrock trả mã nguồn đã cấp và cờ
thiếu bằng chứng. Máy chủ dựng phần hiển thị từ đoạn trích hoặc dữ kiện
có cấu trúc trong hồ sơ. US-42 ưu tiên nguồn khôi phục và biên bản cùng
lệnh sửa gần nhất trước tập nguồn gửi đi. Kết quả cũ được dựng lại từ
nguồn còn quyền khi mở. Dữ liệu và kết quả audit đã lưu giữ nguyên.

Trong US-46, kỳ bảo trì đã chọn xác định tập finding và biên bản. Lịch sử
của luồng này chỉ đọc công việc đi từ Work Source của chính kỳ đó. Câu
trả lời dẫn finding đã được tool xác nhận thuộc kỳ, kể cả khi mở lại lượt
cũ. Tool chuẩn hóa mức độ theo danh mục hiện hành và phân loại kết quả theo
trạng thái của M04. `severity` hoặc `outcome` là JSON `null` khi giá trị
tương ứng chưa xác định được. Trạng thái chờ sửa chỉ có outcome `INCIDENT`
khi hồ sơ có sự cố liên kết. Câu trả lời trích mức độ và trạng thái gốc từ
finding. Nếu lượt đọc thành công và tập finding rỗng thì báo kỳ chưa có
phát hiện trong phạm vi đọc. Trong US-48, `deadline` dùng hạn khôi phục của
phiếu theo trường `restoration_due`, với giá trị JSON `null` khi bỏ trống.

```mermaid
sequenceDiagram
    actor U as User
    participant H as Harness
    participant S as State store
    participant T as Tool gateway
    participant E as ERP / M09
    U->>H: Goal + authenticated session
    H->>S: Create run, limits and lease
    H->>T: Resolve equipment / scoped reads
    T->>E: Authorize and query authoritative facts
    E-->>T: Typed data, versions, observed_at
    T-->>H: Observation envelope
    H->>S: Persist plan and evidence references
    loop Bounded ready steps
        H->>T: Typed tool call with pinned version
        T-->>H: Data or classified error
        H->>S: Step outcome, counters and checkpoint
        H->>H: Verify, evaluate, bounded replan or stop
    end
    H-->>U: Verified result / partial / waiting outcome
```

Reads độc lập được chạy song song trong limit; evidence phụ thuộc model/scope không được retrieval trước resolve máy rồi coi là khớp. Async dispatch lưu logical step/attempt ID trước call; kết quả trễ của worker mất lease không được ghi đè state mới.

## 3. Prepare → approve → revalidate → commit

Prepare tạo proposal immutable trong control plane: target type, payload, trusted scope, object versions, policy/tool versions, evidence references và payload_hash. Nó không tiêu hao/giữ vật tư hoặc submit ERP. Hash tính `SHA-256(JCS(approval_binding))`; JCS theo [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785). Human summary không phải bytes được authorize.

Approval authoritative thuộc M10/ERP, bind proposal/hash, actor scope, expected versions, policy version, expiry và approver. AgentApproval trong state là reference. Resume event chỉ là tín hiệu; controller tải quyết định authoritative, kiểm chữ ký/identity, run/checkpoint và duplicate event ID, không tin payload callback khai approved.

```mermaid
sequenceDiagram
    participant H as Harness
    participant S as State store
    actor A as Approver
    participant G as ERP gateway
    participant B as Business DB / M10
    H->>S: Persist proposal + checkpoint WAITING_APPROVAL
    H-->>A: Exact action, versions, evidence and limits
    A->>B: Approve exact binding through authenticated UI
    B-->>H: Decision notification with event ID
    H->>B: Read authoritative decision
    H->>S: CAS checkpoint, acquire fenced lease
    H->>G: Commit approved proposal, stable idempotency key
    G->>B: Lock key, scoped hash lookup for stored receipt
    alt Already APPLIED with same hash and authorized receipt scope
        B-->>G: Stored APPLIED receipt, no second effect
        G-->>H: Previous draft ID and receipt
    else New command has stale payload, policy, scope or versions
        B-->>G: Reject STALE_APPROVAL / PRECONDITION_FAILED
        G-->>H: No business effect, replan/reapproval
    else New command authorized, approval/preconditions locked and valid
        G->>B: Draft effect + consume approval + receipt + outbox in one transaction
        B-->>G: APPLIED receipt, draft ID and version
        G-->>H: Typed receipt
        H->>S: Persist command observation and checkpoint
    end
```

Commit baseline tạo business draft docstatus=0; không thực hiện R3. Scope/preconditions authority không lấy từ model. Receipt ghi actual effect, không chỉ “request accepted”. Gateway recheck hiện trạng cả khi approval hợp lệ; approve lúc 09:00 không chứng minh hàng vẫn đủ lúc 11:00.

## 4. Idempotency và cửa sổ crash sau ERP commit

Unique key scope gồm company/actor/command type/idempotency_key, kèm payload_hash. Retry/resume cùng logical command phải cùng key. Same key/different hash → IDEMPOTENCY_CONFLICT. Record key, business effect, approval consumption và result nằm trong **cùng transaction ERP**; runtime checkpoint ở database khác không thay transaction này.

Nếu gateway timeout sau dispatch, command=OUTCOME_UNKNOWN; không gửi key mới, không báo thất bại chắc chắn, không compensation mù. `get_command_outcome` tra record ERP cùng key/hash/scope. APPLIED → dùng receipt cũ; NOT_FOUND authoritative → retry cùng key trong budget; APPLYING → poll bounded/backoff; UNKNOWN → giữ RECONCILING và báo pending determination. Read replica lag không được dùng để kết luận NOT_FOUND.

Worker chết sau ERP commit nhưng trước checkpoint: worker mới CAS lease, kiểm command key cũ, đọc receipt và chỉ ghi observation còn thiếu. Hai worker cùng retry: DB unique/lock serialize; một effect. Nếu adapter không có server idempotency/result lookup, **không được đưa vào baseline write manifest**.

## 5. Retry, compensation và cancellation

| Lỗi | Hành vi | Không được làm |
|---|---|---|
| Timeout/429/5xx trên read | Retry tối đa 2, backoff jitter, giới hạn retry_after và budget | Trả stock=0 hoặc đoán dữ liệu |
| Permission denied/not found trong scoped read | Stop phần đó; ẩn existence theo policy | Tăng quyền hoặc tìm ID khác ngoài scope |
| Schema invalid/unsupported tool version | Fail step; không retry cùng input lỗi | Gửi raw payload ngoài schema |
| Stale evidence/version/conflicting sources | Refresh/replan trong limit; có thể xin duyệt lại | Chọn nguồn similarity cao hơn để bỏ conflict |
| Write timeout | Reconcile cùng command key trước mọi retry | Key mới hoặc undo khi chưa biết outcome |
| Approval rejected/expired | BLOCKED với reason; release runtime resources | Tự approve hoặc replay approval cũ |

Compensation chỉ có cho effect đã được xác nhận và adapter/approval cụ thể; baseline không tự cancel kho/hóa đơn. Hủy run trước commit ngăn dispatch; hủy cạnh tranh commit được serialize bằng command/approval row, kết quả committed trước vẫn hiển thị APPLIED và cần quyết định nghiệp vụ nếu muốn điều chỉnh. CANCELLED không là rollback.

## 6. Resume, webhook và delivery

Notification inbox có unique event_id và run/approval reference; source authenticated, replay window và scope kiểm tại gateway. Mất notification có poll/recovery job đọc authoritative pending approvals. Một checkpoint chỉ được consume đúng state_version; stale resume bị bỏ, quyết định không mất. Outbox delivery có thể at-least-once; consumer inbox/CAS bảo đảm không dispatch gấp đôi theo logical command.

## 7. Nghiệm thu protocol

OW-01 worker crash sau APPLIED trước checkpoint cho đúng một draft; OW-02 approval callback trùng chỉ resume một logical transition; OW-03 scope/policy/object version đổi buộc reapproval; OW-04 write timeout không kết luận shortage hoặc tạo key mới; OW-05 cancellation sau commit giữ receipt/effect; OW-06 WAITING không giữ process/LLM request; OW-07 counters còn nguyên sau resume. Các oracle được đưa vào [test plan](08_observability_and_evaluation.md).
