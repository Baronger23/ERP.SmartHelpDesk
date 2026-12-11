# P2 closeout

Status: Reference | Scope: bàn giao local synthetic | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

**P2_COMPLETE=YES — P3_READY=YES trong local synthetic runtime.** [Acceptance](acceptance.md) map các gate P2, [aggregate JSON](../../evidence/runs/2026-12-09-p2-closeout-001/result.json) giữ từng assertion/run. P3–P8 chưa hoàn thành. Snapshot nghiệm thu dùng HEAD `e2379c1` cùng working tree P2. Ngày2026-12-10 người dùng yêu cầu commit toàn bộ thay đổi hiện tại với message `implement p2` trên nhánh `saas`; chưa push/merge. Source fingerprints và raw evidence tiếp tục mô tả đúng snapshot đã kiểm. Không sửa core Frappe/ERPNext hoặc schema production.

## Mở và chạy

| Mục | Địa chỉ/vị trí |
|---|---|
| Platform Console | `https://platform.p2-dec09a.localhost:8444/console/` |
| Tenant UI end-to-end, Active | `https://hung-phat-ui-9e507f.p2-dec09a.localhost:8445/desk` |
| Tenant API/recovery, Active | `https://minh-an-2b794ec.p2-dec09a.localhost:8445/desk` |
| Runtime riêng | `/home/viettrung1404/.local/share/shd-platform/dec09a` |
| CP Admin/Owner credentials | `operator/demo-credentials.json` trong runtime, chỉ operator |
| Tenant Admin credentials | `operator/tenant-credentials.json`, export riêng tư đã cập nhật sau rotation |

Từ repo root: `npm ci`, `npm run typecheck`, `npm run build`. Start pool:

```powershell
wsl -d Ubuntu -u root -- /usr/bin/python3 /mnt/d/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk/infra/deploy/platform_local.py start --run-id dec09a --runtime /home/viettrung1404/.local/share/shd-platform/dec09a
```

Pool giữ chạy cho demo. [Operations](operations.md) có stop/harden/export, recovery, rollback và backup design. Không setup/reset site đang dùng. Console và tenant login riêng, kể cả cùng email.

Năm site provision thực: Hung Phat/Minh An Active; `dong-tam-5d51215` Ready/Pending chưa publish; `dong-tam-8a17337` quarantined ManualReview sau controlled manifest tamper; `dong-tam-9499ce7` Archived, DB/files và hai Customer synthetic còn nguyên. Không tự xóa để làm sạch bài test. Không còn provisioning job Running/Queued; historical Failed/ManualReview giữ audit. [Policies/counts](../../evidence/runs/2026-12-09-p2-closeout-001/runtime-sites-post-rotation.json) · [Native summary](../../evidence/runs/2026-12-09-p2-closeout-001/native-summary-final.json).

## Kiểm chứng và provenance

- Gate mapping P2: **307 PASS, 0 unresolved mandatory FAIL, 0 required NOT RUN**; [README](README.md) liệt kê các run. Historical raw p2-prefix **812 PASS/36 FAIL**, gồm assertion/runner failures và lượt lặp, giữ nguyên. Browser001 vẫn overall FAIL (46/5), browser002 sáu ca sửa/ảnh hưởng PASS.
- P1 fresh wrapper **109 PASS**, gồm23 native ERP regressions. Native HTTP/file/CSRF/DB/Redis/worker/transport/scheduler không thay bằng mock. Dialog offline14 PASS, docs unit9 PASS.
- Bảy gate ngoài scope **NOT RUN**: Customer React P3, Operations/Technician P4, commercial provider billing P5, live AI P6, production HA/DR P7, formal evaluation P8 và GitHub Actions remote. Không human payment approval, production sign-off hoặc SLO/DR benchmark.
- Typecheck/build thành công Node22.14.0/npm10.9.2/Vite6.4.6; npm audit0 vulnerabilities. Python compile/diff/docs checks đạt. [Validation](../../evidence/runs/2026-12-09-p2-closeout-001/source-validation.json) · [Build](../../evidence/runs/2026-12-09-p2-closeout-001/build-observation.json) · [Final consistency](../../evidence/runs/2026-12-09-p2-closeout-001/final-consistency-002.json). Custom anchor check lượt đầu nhầm source-line L26 thành heading; follow-up kiểm đúng line/heading, giữ artifact ban đầu.
- **387 source + 5 bundle files** tại [manifest cuối](../../evidence/runs/2026-12-09-p2-closeout-001/source-manifest-post-rotation.json). Frappe16.33.1/ERPNext16.34.2 clean Git, Smart HelpDesk0.2.0/shd_platform0.1.0, Python3.14.10/Node24.22.2 WSL. [Upstream/critical hashes](../../evidence/runs/2026-12-09-p2-closeout-001/upstream-runtime.json). Runtime release pin còn unset, chưa immutable image.
- [Credential scan cuối](../../evidence/runs/2026-12-09-p2-closeout-001/credential-scan-post-rotation.json) không match known runtime values/key encodings trong text source/evidence Git; không thay general detector/OCR. [Orbit48](../../evidence/runs/2026-12-09-p2-closeout-001/orbit-reference-check-post-rotation.json) khớp, không file thừa/sửa reference.
- Một output tool chẩn đoán đã in nhầm credential synthetic Minh An. Đã rotate Tenant Admin/service, revoke sessions, export riêng tư và ghi CP audit. Old-login401/new200, retired value không có trong Git. [Correction](../../evidence/runs/2026-12-09-p2-closeout-001/credential-rotation.json).
- Tám file user pre-existing giữ đúng nội dung; delivery/operations index chỉ append P2, nguyên prefix khớp hash. Workflow Bench, operations.js, C decisions/plan/acceptance và dialog checker không ghi đè. [Preservation](../../evidence/runs/2026-12-09-p2-closeout-001/protected-files-final.json).

## File thay đổi và giới hạn

Thay đổi chính: `apps/shd_platform/`; bridge mới/guard license opt-in trong `smart_helpdesk`; `infra/provisioning-executor/` và coordinator; Console/shared npm packages/lockfile; P1 runner port/worker descriptor compatibility; P2 tests/evidence; workflow source/Console riêng và canonical docs. [Danh sách/hash](../../evidence/runs/2026-12-09-p2-closeout-001/changed-files-post-rotation.json) phân biệt dirty files có user work với source set. [Implementation](implementation.md) có từng boundary/fix, [UI report](ui-integration.md) có ảnh/UID từng bước.

Local UID/DB denial chưa chứng minh malicious-code sandbox: WSL kernel, Windows mount/interop, shared Data processes và native installer process metadata vẫn trusted. P7 cần read-only source, container/VM PID/mount/network isolation, vault/workload identity/key rotation/MFA và restore drills. Không force bypass ManualReview hoặc purge production. Bootstrap chỉ Vietnam/VND, chưa hỗ trợ mọi tax/currency.

Windows đi trước WSL khoảng **81,27ms**, best bounds81,20–81,34ms; không chỉnh clock P2. [Read-only measurement](../../evidence/runs/2026-12-09-p2-closeout-001/clock-observation.json). P3 phải preflight clock trước business browser flow; không nới future-event rule để ép PASS. Idle-worker issue giữ lịch sử, fresh wrapper đã PASS, chưa soak test dài ngày.

Quyết định sau này: giá/tiền tệ thương mại, kỳ hạn/chu kỳ, trial, mua một lần hay định kỳ; provider/thuế/grace; production region/SLO, invite/SSO/MFA, retention/legal hold/export/purge và DR. P2 không tự chọn các điều khoản đó. Một sản phẩm M01–M10 giữ nguyên; M07 tách SaaS billing.
