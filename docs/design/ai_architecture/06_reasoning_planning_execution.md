# Reasoning, planning và bounded execution

## Phạm vi triển khai ais-frappe-v4

Form và chat dùng chung `agent_runtime.start_run`. Với US-41 đến US-47,
server kiểm tài khoản, vai trò, hồ sơ gốc và thiết bị rồi chạy
`resolve_equipment`. US-48 chỉ đọc rủi ro của một snapshot nên bỏ lượt lập
kế hoạch. Lượt cũ tiếp tục dùng plan đã lưu.

1. `agent_planner.options` lọc công cụ đọc theo nghiệp vụ và loại bước đã
   thử. Planner nhận câu hỏi, số lượng yêu cầu nếu có, các tên công cụ
   còn lại, nhóm bắt buộc và kết quả tóm tắt như tồn khả dụng, số nguồn,
   cờ xung đột hoặc mã lỗi. Nội dung PDF gốc không đi vào planner.
2. Bedrock trả một lựa chọn, ví dụ `{"next":"get_available_stock"}`.
   Server chỉ chấp nhận giá trị trong enum hiện hành. `finish` chỉ xuất
   hiện khi đã thử đủ bước tối thiểu. Sau lượt đầu, `complete_required`
   cho phép model yêu cầu cả nhóm kiểm tra còn bắt buộc. Server quyết định
   thành viên của nhóm. Khi US-42 còn đúng một nguồn tùy chọn, `more`
   chỉ mở nguồn đó. Tên ngoài danh sách, tham số bổ sung, lặp bước và
   dừng khi thiếu bước bắt buộc đều bị chặn.
3. Controller tự cấp tham số từ ngữ cảnh, kiểm phiên bản nguồn và quyền
   quanh mỗi lần lập kế hoạch. Mỗi nhóm mới nối vào cuối plan, tăng phiên
   bản và lưu checkpoint. Sau khi đọc xong một nhóm, planner có thể đổi
   hướng. Tồn khả dụng và số lượng yêu cầu được so bằng Decimal. Khi đã
   kiểm nguồn cung, kể cả không có đơn nào, planner thấy đã kiểm. Lỗi
   đọc hiện trong kết quả, không được suy diễn thành tồn bằng 0.
   Nếu vòng cuối chỉ còn lựa chọn hoàn thành kiểm tra bắt buộc, controller
   tự xếp nhóm bước đó và ghi `by=policy`. Giao diện tách rõ nhóm này
   khỏi các bước AI chọn. `reads=[]` trong trace là quyết định kết thúc.
4. Tối đa 4 lượt lập kế hoạch trong 6 lượt model cho một run, dành chỗ
   cho tổng hợp và một lần thử lại định dạng. Giới hạn chung là 12 bước,
   16 lần thử công cụ, 12.000 token, 90 giây xử lý và 3 lần tiếp tục.
   Phân loại chat trước khi tạo run nằm ngoài bộ đếm này.
5. Chat chỉ tra cứu. Khi người dùng chọn tạo đề nghị trên form hợp lệ,
   mọi công cụ đọc của nghiệp vụ phải thành công. Server bổ sung bước
   chuẩn bị và bước chờ duyệt. Chỉ phê duyệt hợp lệ gắn đúng nội dung mới
   cho phép lưu nháp theo contract hiện có. Model không thể duyệt, tự chọn
   người thực hiện hay truyền đối số cho thao tác ghi.

Các mục sau mô tả thiết kế tổng thể. Ví dụ DAG minh họa quan hệ phụ thuộc.
Phiên bản v4 chạy tuần tự và lưu lựa chọn công cụ cùng vị trí trong plan.

## 1. Phân biệt các công việc

Reasoning ở đây là đánh giá facts/assumptions và chọn bước tiếp theo trong policy; planning là cấu trúc mục tiêu/dependencies; acting là gọi tool được phép; observing là đọc dữ liệu/lỗi thực; evaluating là so objective với evidence. Chúng không đồng nghĩa để model tự suy nghĩ/gọi tools không giới hạn.

Lưu decision summary ngắn và evidence refs, không yêu cầu ghi raw chain-of-thought. Model gợi ý plan; code kiểm allowlist, DAG, input refs, risk, quyền/budget và conditions. Policy/permission/quantity/idempotency checks không được chuyển thành câu hỏi “LLM có nghĩ là an toàn không”.

## 2. Plan contract

Plan có goal, plan_version, assumptions, success_predicate, steps và failure strategy. Step có stable ID, kind, tool/version, dependencies, input_refs, expected_observation, risk và bounded retry/refinement. Không có chuỗi code tùy ý hoặc tool name lấy từ SOP.

```json
{
  "run_id": "run-demo-001",
  "plan_version": 1,
  "goal": "Phân tích máy demo và chuẩn bị đề nghị vật tư nếu đủ căn cứ",
  "steps": [
    {"step_id": "resolve", "tool": "resolve_equipment", "depends_on": [], "success": "UNAMBIGUOUS_AUTHORIZED_EQUIPMENT"},
    {"step_id": "sop", "tool": "search_approved_knowledge", "depends_on": ["resolve"], "success": "ELIGIBLE_EVIDENCE"},
    {"step_id": "history", "tool": "get_work_history", "depends_on": ["resolve"], "success": "SCOPED_HISTORY"},
    {"step_id": "compatibility", "tool": "verify_compatibility", "depends_on": ["sop"], "success": "VERIFIED_ITEM_COMPATIBILITY"},
    {"step_id": "stock", "tool": "get_available_stock", "depends_on": ["compatibility"], "success": "FRESH_AVAILABLE_STOCK"},
    {"step_id": "proposal", "tool": "prepare_proposal", "depends_on": ["stock", "history"], "success": "IMMUTABLE_PROPOSAL"}
  ]
}
```

History và SOP có thể đọc độc lập sau resolve. Đọc tồn kho trước khi kiểm tra
tương thích chỉ cho biết số lượng. Việc xuất hiện bước lưu nháp trong kế hoạch
không cấp quyền thực hiện bước này. Controller kiểm phê duyệt ngay trước khi ghi.

## 3. Vòng execution do controller quản lý

```mermaid
flowchart TD
    A["Trusted context + versioned plan"] --> B{"Limits, lease, permission còn hợp lệ?"}
    B -->|"Không"| STOP["Stop với reason/outcome"]
    B -->|"Có"| C["Chọn ready step và kiểm tool schema/policy"]
    C --> D["Act: dispatch bounded attempt"]
    D --> E["Observe: typed fact/error/unknown/conflict"]
    E --> F["Persist evidence, counters và checkpoint"]
    F --> G{"Objective đủ bằng chứng?"}
    G -->|"Có"| V["Verify claims + final policy check"]
    V --> END["Finalize kết quả / pending effect rõ ràng"]
    G -->|"Không"| H{"Cần người hoặc outcome reconciliation?"}
    H -->|"Có"| W["Checkpoint waiting hoặc reconcile cùng command"]
    H -->|"Không"| R["Replan có lý do, tăng version, không reset budget"]
    R --> B
```

Pseudocode contract:

```text
acquire_fenced_lease(run)
while ready_and_within_limits(run):
    step = choose_ready_step(validated_plan)
    enforce_trusted_scope_and_pinned_registry(step)
    persist_attempt_before_dispatch(step)
    observation = dispatch_with_remaining_deadline(step)
    validate_envelope_and_domain_observation(observation)
    checkpoint(observation, evidence_refs, cumulative_counters)
    decision = evaluate_objective_and_failure_policy()
    if needs_human: persist_wait_condition_and_release_lease(); return
    if unknown_write: reconcile_stable_command_before_other_write()
    if done_or_blocked: break
    if replan: validate_new_plan_and_preserve_old_versions()
finalize_only_verified_claims_and_known_effects()
```

## 4. Stop conditions và giữ budget cho reconciliation

Mỗi retry/model turn tăng cumulative counters; replan/resume không reset. Controller ngăn vòng lặp không có tiến bộ: cùng query/context/output hash liên tiếp chỉ được refinement trong giới hạn, sau đó PARTIAL/BLOCKED. Planner không bypass bằng tạo step ID mới cho cùng read vô ích.

Trước write, dành tối thiểu 2 remaining tool attempts trong 16 của profile baseline cho dispatch và outcome lookup; không dispatch khi không còn room reconciliation. Nếu lookup vẫn unknown và hết budget, trả pending/manual reconciliation, giữ command ID; background recovery có budget riêng được khai báo, không lén reset run counters.

Waiting approval có expiry/resume limits, không tiêu active token/wall-time liên tục. Context/model policy đổi incompatibly thì checkpoint migration hoặc new run được ghi, không “resume” với một bundle mới mà không audit.

## 5. Bằng chứng, conflicts và replan

Observation typed error được đưa vào failure policy. Stock timeout sau max_attempts → PARTIAL nếu SOP/history đủ căn cứ; không infer stock=0 hoặc tạo mua. Item compatibility UNKNOWN/CONFLICTED → hỏi chuyên gia, không dùng similarity. Scope denied → không tìm tool/credential khác để lấy dữ liệu.

Replan cần reason, evidence delta và các bước giữ/thay/bỏ. Không đổi payload của proposal đang approved; nếu cần đổi phải supersede proposal và xin approval mới sau reconcile lệnh cũ nếu outcome unknown. Plan mới không làm các actions trước đó biến mất.

## 6. Finalization contract

Kết quả gồm outcome, claims/evidence, completed actions có receipt, missing data/failed steps, pending approval/command IDs và bước người dùng cần làm. “Đã chuẩn bị” phải nêu control-plane proposal hay ERP draft; “đã tạo draft” có docstatus=0, không đồng nghĩa đã submit hoặc giữ hàng.

Không chuyển failure thành câu trả lời mơ hồ “có thể hết hàng”. Không trình bày technical diagnosis như đã xác nhận nếu chỉ là hypothesis. Người dùng thấy summary plan/evidence/actions cần thiết, không raw hidden reasoning.

## 7. Nghiệm thu

PE-01 DAG cycle/unknown dependency rejected; PE-02 malformed model plan/unsupported tool bị chặn trước call; PE-03 không progress hết limit dừng đúng; PE-04 timeout observation không tạo shortage; PE-05 counters giữ qua replan/resume; PE-06 proposal mutation cần hash/approval mới; PE-07 completed chỉ đạt declared objective với evidence/action receipts; PE-08 pending write unknown không được bỏ khỏi finalizer.
