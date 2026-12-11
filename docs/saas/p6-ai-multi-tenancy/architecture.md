# Architecture, data-flow và threat model

Status: Active | Scope: P6 source hiện tại, giới hạn local | Updated: 2026-12-10

## Trước và sau P6

Trước P6 đã có một orchestrator, tám intents US-41–48, typed registry, fenced run/checkpoint, proposal/approval/receipt, Bedrock Converse, Titan512 và hybrid BM25/cosine/RRF trong DB site. P6 tái sử dụng các thành phần đó; không thêm LLM framework, global conversation store, vector service, backend hoặc commercial tier.

Source thực thi: [runtime](../../../apps/smart_helpdesk/smart_helpdesk/agent_runtime.py), [policy](../../../apps/smart_helpdesk/smart_helpdesk/agent_policy.py), [tools](../../../apps/smart_helpdesk/smart_helpdesk/agent_tools.py), [proposals](../../../apps/smart_helpdesk/smart_helpdesk/agent_proposals.py), [assistant](../../../apps/smart_helpdesk/smart_helpdesk/assistant.py), [RAG](../../../apps/smart_helpdesk/smart_helpdesk/rag.py). P6 thêm [ai_governance](../../../apps/smart_helpdesk/smart_helpdesk/ai_governance.py), một DocType SHD AI Usage, fresh admission và trusted namespace tại các điểm I/O. [Security](../../../apps/smart_helpdesk/smart_helpdesk/security.py) chặn Customer đọc internal Knowledge kể cả có All grant, gồm native CRUD và File parent permission.

~~~mermaid
flowchart LR
    UI[React / Desk; native session] --> I[Trusted host ingress + P5 admission]
    I --> A[Named actor + role + scoped grant]
    A --> R[Site DB: Run / Steps / Checkpoints]
    R --> T[Fixed typed read tools]
    T --> K[Same-site reviewed Knowledge / Active Generation / private File]
    K --> G[Minimize egress + reserve usage + recheck sources/policy]
    G --> P[Explicit site provider]
    P --> V[Validate output / citations / lease / current access]
    V --> R
    R --> H[Exact proposal + different named manager]
    H --> C[Revalidate actor / scope / versions / expiry]
    C --> D[Existing draft command + atomic receipt]
~~~

## Ownership và trusted identifiers

| Dữ liệu | Identity và boundary |
|---|---|
| Tenant | Frappe initialized site + `SELECT DATABASE()` phải trùng fresh config db_name; immutable platform tenant/generation từ config sealed |
| Customer/site/equipment | DB riêng của tenant, scope từ backend resolved document; Access Grant hiện tại vẫn bắt buộc |
| Actor/role/session | Native User/session trong DB site, enabled/roles fresh; không lấy actor từ model/input; Administrator không làm AI actor |
| Contact Authority | Chỉ existing business commands/decision đúng domain dùng authority; AI không tạo quyền mới |
| Knowledge/document/file | Native doc permission, reviewed effective source, private parent binding, file hash/path confinement |
| Generation/chunk | Cùng DB site; model/parser/dimensions/source hash và Active state hợp lệ |
| Conversation | Chính durable Agent Run/context hiện có; không thêm global chat memory; history được kiểm quyền lại |
| External provider | Untrusted output; API credentials riêng site, external-data opt-in, allowlisted model; provider không có ERP credentials |

## Namespace inventory

| Thành phần | Đã triển khai / bằng chứng / giới hạn |
|---|---|
| Vector index, generations, chunks | SQL trong DB site; cùng Knowledge/Generation IDs ở Alpha/Beta vẫn ra canary đúng scope |
| Embedding/answer cache | Không có shared result cache trong implementation này; không tạo mới cache |
| Redis rate/reservation/ingest/build/create locks | `frappe.cache.make_key` prefix db_name + trusted digest; raw Redis pipeline/lock không tự thêm prefix nên caller thêm rõ |
| Circuit/failure counters | DB-prefixed key + namespace + provider policy hash; fresh cache read, TTL hữu hạn |
| Run/checkpoint/approval/receipt | DB site; namespace/provider hash trong run details; binding proposal thêm namespace cho record mới; old binding giữ tương thích |
| Job IDs/context | Native Frappe site-bound RQ; job kwargs mang namespace do backend tạo, kiểm trước lookup; không chấp nhận tenant từ RPC/model |
| Provider request IDs | Digest gồm namespace + provider reference; provider ID trùng không trở thành khóa authority hoặc cross-site cache |
| Scheduler | P5 site registry và admission; recover_runs không tiếp tục khi AI disabled; native before_job chặn tenant paused |
| Storage | Private files dưới site, native parent permissions; không mount/lookup theo tenant ID do client chỉ định |

## Threat model theo trust boundary

| Boundary / nguy cơ | Control thực / kiểm thử |
|---|---|
| Browser→host: SID/email/tenant giả | Ingress site selection, native session DB, closed input schema; SID A→B bị403 |
| Actor→data: grant All vượt knowledge role/customer | Knowledge staff role và scope cả query/document/File; grant revoke cắt quyền, saved history bị ẩn |
| Queue→worker: cùng run IDs hoặc stale job | Native site context + expected namespace + named actor revalidation + fenced lease; duplicate-ID/recovery fixtures |
| Source→retrieval: stale/corrupt/revoked index | Reviewed source/hash/revision/effective + Active gen, chunk hash, permission; publication lock Knowledge trước Generation |
| Untrusted prose→model | Structured question/evidence là data; normalized instruction screening là lớp phụ; fixed plan/typed tools/approval mới là authority |
| Provider→ERP: invented tool/approval/citation | Tool-use output bị chặn, schema/quote/evidence validation, maker-checker; model không dispatch write tool |
| Provider I/O→resources | Durable reservation trước I/O, concurrent lock + SQL window, timeout/rate/circuit, unknown conservative accounting |
| Configuration→provider | Managed sites chỉ local config; không AWS env/instance-profile fallback; loopback-only opt-in stub không redirect/proxy |
| Logging→operator | Meter chỉ hash/IDs/status/units, không prompt/credential; provider stub payload logs chỉ synthetic/private ngoài Git |

Egress chỉ gồm câu hỏi và excerpt đã kiểm quyền, opaque E1… IDs, model settings. Không gửi native auth/session, structured actor/company/customer/site/file URL/path hoặc known config secrets; scrub thêm email/AWS key patterns. Free-text có thể còn PII hoặc thông tin nghiệp vụ: không coi regex là DLP hoàn chỉnh. Bedrock external opt-in không phải bằng chứng provider retention/data residency đã được thẩm định; điều kiện đó thuộc live/production gate.

Không tuyên bố chặn mọi prompt injection, suy luận bí mật hoặc chứng minh isolation ngoài workload đã chạy. Host/DB/operator compromise, malicious installed app, provider retention và distributed multi-pool DR chưa được nghiệm thu ở P6.

D20 scope update: phase kế tiếp là P7 Experimental Evaluation & Final Acceptance, phase cuối. Model thật giữ NOT RUN theo người dùng, không chặn local MVP; production/cloud/HA/advanced DR là Future Work. Raw P6 evidence và các kết quả chưa chạy không thay đổi.
