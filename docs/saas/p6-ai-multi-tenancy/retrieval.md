# Retrieval và vòng đời tri thức

Status: Active | Scope: site-local M09/RAG | Updated: 2026-12-10

Implementation giữ [rag.py](../../../apps/smart_helpdesk/smart_helpdesk/rag.py), [security.py](../../../apps/smart_helpdesk/smart_helpdesk/security.py), [agent_tools.py](../../../apps/smart_helpdesk/smart_helpdesk/agent_tools.py); không thêm vector backend. Titan512, BM25/cosine/RRF, tối đa200 documents/500 candidate chunks và bounded excerpts giữ nguyên. Empty/zero-score evidence không biến thành một nguồn được bịa.

| Bước | Invariant thực thi |
|---|---|
| Draft/upload | Named reviewer/manager và scope, private parent-bound TXT/MD/PDF, giới hạn size/path; native M09 source version không được sửa để né review |
| Ingest | Lock DB-prefixed theo Knowledge; source/model/parser fingerprint, unique `(knowledge, source_hash, embedding_model)` giữ nguyên; replay cùng generation |
| Build | Native RQ cùng site + expected namespace; reviewer/AI admission fresh, kiểm whole page trước embedding, per-call source hash/status recheck |
| Recovery | Build lock và stable chunk keys; missing chunks tiếp tục, complete count bắt buộc; replay job của non-Staging gen không revive index |
| Review/publication | Source phải Published/effective theo M09; Draft author không được tự activate; row-lock Knowledge trước Generation, chỉ complete unchanged Ready/Superseded/Active |
| Atomic switch | Chuyển Active cũ→Superseded và gen được chọn→Active trong cùng transaction; không commit giữa hai thao tác; publish replay idempotent |
| Rollback | Reviewer có thể publish Superseded nếu model/source hash/current workflow vẫn hợp lệ; không khôi phục nguồn revoked bằng rollback index |
| Retrieval | Backend equipment scope + native permissions, effective Published source, Active gen/current revision/model/parser/dimensions; selected file hash và chunk text hash kiểm lại |
| Revoke/retire | M09 source revoke vẫn authoritative; `retire_index` là logical withdrawal có actor/time/reason, giữ source/chunks/audit |
| Explicit rebuild | Giữ content-addressed unique generation identity và retirement metadata; chuyển Staging, ghi rebuild actor/time, cần build và publication lại; không physical purge |

Logical withdrawal và purge là hai việc khác nhau. P6 không xóa source/evidence/chunks lịch sử hoặc đổi unique index hiện hành. Retention, physical deletion, encrypted backup và pháp lý xóa dữ liệu cần quyết định Future Work; retired bytes không được retrieval trong lúc inactive.

Các phiên bản/parser/model đổi làm fingerprint hoặc eligibility thay đổi, không tự dùng vectors từ profile khác. Nguồn mất file, hash sai hoặc quyền bị thu hồi phải fail closed; thiếu file có thể làm run fail thay vì tự fallback sang bản cache. Không có result cache cần invalidation; native query + source rechecks là boundary thực.

Run history/API không chỉ trả snapshot cũ: `_source_access` kiểm source/grant/index hiện tại; khi mất quyền, answer/sources/step observations bị ẩn hoặc cả document bị403. Revalidation ngay trước inference và trước draft commit kiểm versions thật, không dựa vào model đã đọc nguồn trước đó.

Đã chạy actual native worker/HTTP stub cho hai tenant, canary hai customer scopes, file tamper, grant revoke, retire/rebuild, repeated/concurrent ingest và publication replay. Legacy native protocol29 assertions có conflict/revoke/stale approval/rollback-index cases. Cưỡng bức kill giữa từng chunk và concurrent publish hai generation khác nhau chưa có fresh P6 fault-run; không suy PASS từ code hoặc replay test. Xem [acceptance](acceptance.md).

D20 scope update: phase kế tiếp là P7 Experimental Evaluation & Final Acceptance, phase cuối. Model thật giữ NOT RUN theo người dùng, không chặn local MVP; production/cloud/HA/advanced DR là Future Work. Raw P6 evidence và các kết quả chưa chạy không thay đổi.
