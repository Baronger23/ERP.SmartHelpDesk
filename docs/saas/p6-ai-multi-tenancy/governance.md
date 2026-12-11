# Tool, approval và resource governance

Status: Active | Scope: P6 implementation | Updated: 2026-12-10

## Tools và human approval

[Registry/policy](../../../apps/smart_helpdesk/smart_helpdesk/agent_policy.py), [tool contracts](../../../apps/smart_helpdesk/smart_helpdesk/agent_contracts/schemas/tool_contracts.schema.json), [runtime](../../../apps/smart_helpdesk/smart_helpdesk/agent_runtime.py) và [proposals](../../../apps/smart_helpdesk/smart_helpdesk/agent_proposals.py) tiếp tục là authority. Intent→plan gồm allowlisted typed reads; model chỉ tổng hợp/select evidence. Không có dynamic tool registration, arbitrary SQL/HTTP/shell, model-owned actor hoặc Administrator credential.

Write frontier hiện hữu chỉ tạo TRIAGE/DISPATCH/WORK_ORDER/MATERIAL_ALLOCATION recommendation draft hoặc native Material Request draft qua command đã có. Không submit stock/accounting, invoice hay payment. M07 giữ nguyên. Payload/target/scope được server xây; model không xác nhận đã có approval thay người dùng.

Binding gồm initiating actor, trusted tenant namespace với record mới, run/scope, command/domain, exact payload, expected versions, evidence refs, execution metadata, expiry và registry version. Named Service Manager khác actor quyết định; actor account/role/grant/scope/source/stock versions và approver quyền được kiểm lại ngay trước effect. Modified/expired/revoked approval không tạo receipt. Original receipt replay giữ đúng actor/binding và một effect, kể cả không được tạo effect mới khi AI disabled. Old stored bindings không tự rehash/migrate phá replay.

Actual local worker đã dừng WAITING_APPROVAL, từ chối maker/wrong binding/disabled initiating actor, named manager approve rồi tạo một native draft docstatus0 và receipt; replay không tăng draft count. Native legacy protocol kiểm approval expiry, sources/revisions, revocation, cancellation, command outcomes và ledger boundaries. Đây không phải browser acceptance.

## Admission và policy changes

`ai_governance.admit` yêu cầu named enabled staff; `policy` kiểm fresh platform activation, paused, AI-disable và provider configuration. Entrypoints start/continue/assistant/generate/embed/build/publish/approval/worker/recovery kiểm admission tương ứng. Catalog/history/usage/knowledge Draft management có thể đọc/quản lý theo quyền khi AI tắt; không dispatch provider. Cancel/Revoke vẫn là hành động thu hồi, không cấp quyền mới.

Queued jobs qua native before_job; runtime còn kiểm trusted namespace trước lookup và run policy hash/actor. Suspend chặn HTTP/files/new queued jobs, không kill transaction đang chạy. Mỗi provider dispatch kiểm policy/source lại; response thành công đã gửi trước policy change vẫn settle usage nhưng bị withheld. Không thể hoàn tác dữ liệu đã rời provider hoặc yêu cầu provider chắc chắn hủy inference. Unknown remote outcomes giữ reserve.

Actual P5 suspend/resume đã chạy trên P6 Alpha; Beta tiếp tục, old SID không sống lại, old-policy run BLOCKED sau resume. AI-disable giữa một HTTP stub call cũng withheld response sau settlement. Pending approval từ policy cũ cần fresh run; namespace không đổi khi suspend nên không reset budget. Executor readiness giờ dùng `configured_policy` để validate cấu hình trong lúc site còn paused, không bỏ admission cho runtime hoặc gọi provider lúc verify.

## Metering và reservation

Một model [SHD AI Usage](../../../apps/smart_helpdesk/smart_helpdesk/schema.py) giữ UTC Window aggregate và mỗi accepted provider reservation. `ai_governance.py` dùng DB-prefixed reservation lock qua cả UTC midnight, SQL row lock Window, durable reservation commit trước I/O. Giới hạn concurrency xét mọi Reserved chưa expiry, kể cả ngày trước; quota requests/tokens theo ngày UTC. Không có commercial entitlement/tier hoặc SaaS charge.

| Limit mặc định | Giá trị |
|---|---|
| Requests | 12/phút,500/ngày/tenant |
| Daily units | 500.000 token budget; input UTF-8 bytes + configured maximum output là estimate bảo thủ trước I/O |
| Concurrency / timeout | 2 / 30s; existing Agent per-run limits giữ nguyên |
| Input / output | 32.000 bytes payload / 2.048 maximum output tokens |
| Circuit | 3 dispatched provider errors,60s; scoped namespace + policy hash |

Policy có validation/clamps trong source; fixture dùng limits cao hơn để chạy acceptance, không đổi product default. Rate denial/budget denial không dispatch. Requests đã reserve tính vào request budget kể cả cancelled trước dispatch. Kết quả có provider-reported units mới reconcile: usage_source=Provider hoặc Stub; Unknown không được báo 0 actual tokens và giữ reserve tới cuối window hoặc late reconciliation. Duplicate settlement không trừ reserve/cộng usage hai lần; provider request reference được namespace-hash.

Window units có thể gồm Stub; không coi aggregate đó là production token measurement. UI trả actual_tokens chỉ khi basis Provider; cost luôn NULL vì chưa có verified pricing/cost ingestion. Crash/timeout không đo được remote usage: expiry giải phóng concurrency lease, không xóa daily reservation. Token estimate không phải bằng chứng tokenizer thực; remote service có thể tiếp tục xử lý sau client timeout. Alerting/remote usage import/production retention là Future Work, không có fabricated cost.

Managed Bedrock cần local site region/model/access key/secret, allowed models gồm inference+embedding và explicit external-data opt-in. Không kế thừa process AWS profile. Local stub chỉ được bật rõ, loopback URL, per-namespace bearer, no redirect/proxy. [Example](../../../deploy/bedrock.site_config.example.json) mặc định AI disabled/external opt-in false; không chứa credential thật.

Legacy Assistant v1 giữ token_count hiện có để tương thích, bổ sung usage_source/reported_tokens/actual_tokens theo journal. Output bị reject và sources bị ẩn vẫn ghi đúng dispatched usage; không suy NotDispatched từ danh sách sources rỗng. Actual_tokens chỉ có khi provider thật report; Stub/Unknown là NULL. Native legacy-assistant-001 xác minh positive và rejected tool output.

D20 scope update: phase kế tiếp là P7 Experimental Evaluation & Final Acceptance, phase cuối. Model thật giữ NOT RUN theo người dùng, không chặn local MVP; production/cloud/HA/advanced DR là Future Work. Raw P6 evidence và các kết quả chưa chạy không thay đổi.
