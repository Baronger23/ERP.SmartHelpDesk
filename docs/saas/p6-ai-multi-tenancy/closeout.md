# Closeout, migration và rollback P6

Status: Active | Scope: implemented; verification còn blockers | Updated: 2026-12-10

| Verdict | Kết luận và phạm vi |
|---|---|
| P6_COMPLETE | **NO**: implementation/native/contract checks đã có; browser journey và các fault gates được nêu vẫn chưa hoàn tất; model thật NOT RUN được loại khỏi blocking local-MVP gate theo D20 |
| P7_READY | **YES cho bắt đầu P7 Experimental Evaluation & Final Acceptance**; không có nghĩa production approval hoặc AI activation ready; P7 final evaluation đang được thực hiện theo D20 |
| AI_ISOLATION_VERIFIED | **YES trong hai tenant/local workload đã chạy**; native DB/Redis/RQ/File/RBAC positive+negative controls, không là chứng minh tuyệt đối |
| LIVE_MODEL_VERIFIED | **NO — NOT RUN**; thiếu credential và zero-cost budget được cho phép |
| AI_PRODUCTION_READY | **NO**; cần live model/privacy/IAM/semantic quality/browser/load/recovery/production operations gates |

Không có model thật/paid service được gọi; không tải model hoặc tạo key/account. `cost=NULL` nghĩa không có dữ liệu chi phí provider được xác minh, không là hóa đơn0đ giả. Local stub do test harness sở hữu và hiển thị rõ fixture. P1–P5 histories, M01–M10/native finance workflow, core Frappe/ERPNext và user dirty work được preservation audit riêng; không commit/push/merge.

## Migration và vận hành

Additive SHD AI Usage standard DocType + index `(window_date,status,expires_at)` trong `schema.py`, `gen_doctypes.py`, `install.py`. Chỉ các site synthetic mới trong test được install/migrate. Shared/live ERP sites không migrate trong task. Bản mới fail closed `AI_GOVERNANCE_MIGRATION_REQUIRED` nếu muốn bật AI trước khi có table; ERP native không phụ thuộc table để chạy business.

Trước rollout operator: backup DB/private files/encryption key theo tenant, AI disabled, drain owned AI jobs, apply normal site migration bằng existing release process, verify table/index/config và quota, run scoped tests, rồi mới cân nhắc enable. Không dùng Bench test runner recreate site để migrate. Default P5 new tenant vẫn AI-off. Provider example giữ AI/external opt-in off. Kế hoạch production backup/restore, retention, observability/alert và provider-key rotation thuộc Deferred Future Work, không được claim đã triển khai.

AI Usage giữ UTC windows, metadata/request hash không prompts; giới hạn có clamp, Provider/Stub/Unknown không đồng nhất. Monitor Unknown reservations/circuit, không tự xóa để mở budget. Khi đổi model/region/keys/limits/admission version, old runs/proposals bị stale; tạo run mới, rebuild embeddings nếu profile/model thay đổi. Đổi config chỉ qua privileged deployment/operator, không từ browser/model. CP không tự giữ AWS secrets hoặc đọc tenant data bằng một global AI account.

## Rollback không mất audit

1. Set `shd_disable_ai=true` bằng privileged site config process; admission fresh chặn dispatch, in-flight settle rồi withhold theo policy. Suspend/resume dùng P5 nếu cần chặn toàn tenant.
2. Drain/revoke pending approvals và cancel named runs khi còn quyền; không kill business transaction hoặc xóa receipt đã Applied.
3. Giữ DB/files/generations/usage/keys và snapshots để điều tra. Rollback UI lazy route/assets qua existing release switch; native Desk vẫn là ERP entry.
4. Quay lại compatible code/release đã xác minh; không drop Usage hoặc rehash old proposal/command keys. Giữ AI-off nếu old release thiếu governance hoặc chưa migrate.
5. Nếu chỉ index lỗi, publish Superseded đã kiểm lại source/model/effective; revoked source không được rollback để vượt quyền. Logical retirement giữ audit, explicit reindex cần publish lại.

Preservation:2.821 baseline files không mất,33 existing files đổi đúng scope P6 và23 files mới (gồm9 tài liệu/index, hai test fixtures nhỏ). Hai core repos sạch; known-secret scan 2.997 files/66 values không match. Raw evidence lớn nằm ngoài repo theo [index](evidence.json); lỗi historical giữ nguyên. Chưa có human independent review/remote CI/production deployment hoặc Edge UI signoff, và không tự ghi đã có. Browser transport cần được khôi phục để thực hiện [journey còn mở](ui-integration.md); live gate cần authorized credentials/budget. D20 đã ủy quyền P7 final evaluation; không tiếp tục sang production phase.

D20 scope update: phase kế tiếp là P7 Experimental Evaluation & Final Acceptance, phase cuối. Model thật giữ NOT RUN theo người dùng, không chặn local MVP; production/cloud/HA/advanced DR là Future Work. Raw P6 evidence và các kết quả chưa chạy không thay đổi.
