# Vận hành P2 local synthetic

Status: Reference | Scope: owned runtime dec09a | Updated: 2026-12-09

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

## Địa chỉ và credentials

Console: `https://platform.p2-dec09a.localhost:8444/console/`. Active demo tenant đã đăng ký từ browser: `https://hung-phat-ui-9e507f.p2-dec09a.localhost:8445/desk`. Tenant API/recovery: `https://minh-an-2b794ec.p2-dec09a.localhost:8445/desk`. Đây là local URLs với CA đã được người dùng tin cậy, không phải public domains. Dùng Edge hiện có. Console Admin/Owner và Tenant Admin là các phiên đăng nhập riêng.

Runtime ở `/home/viettrung1404/.local/share/shd-platform/dec09a`, ngoài Git. CP login accounts/password synthetic trong `operator/demo-credentials.json`; Tenant Admin theo từng site trong `operator/tenant-credentials.json`. Mở riêng bằng operator, không copy password vào docs/chat/screenshot. File export không chứa DB password, Administrator password hoặc ingress secret. Hai realm có thể cùng email nhưng password tenant sinh riêng theo binding; không dùng credential CP để suy quyền ERP.

## Build, start và stop

Từ root repository trên Windows, `npm ci`, `npm run typecheck`, `npm run build`. Build tạo manifest/hashed assets vào app public/console, không commit output. Không rebuild khi đang capture browser acceptance; build hiện tại không giữ assets generation cũ, cần refresh tab sau build.

```powershell
wsl -d Ubuntu -u root -- /usr/bin/python3 /mnt/d/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk/infra/deploy/platform_local.py start --run-id dec09a --runtime /home/viettrung1404/.local/share/shd-platform/dec09a
```

Đổi `start` thành `stop` để dừng **owned pool này**; PID/cwd được kiểm. Không dừng WSL, Bench gốc hay demo P1. `harden` chỉ chạy sau stop, giữ identities/password/key đã có; không rotate credential khi restart. `setup` tạo pool mới, không dùng để reset pool đang phục vụ demo. Existing encryption key phải backup/giữ nguyên; thiếu key cùng encrypted rows phải recovery.

Để xuất lại synthetic Tenant Admin credentials mới được provision:

```powershell
wsl -d Ubuntu -u root -- /usr/bin/python3 /mnt/d/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk/infra/deploy/platform_local.py credentials --run-id dec09a --runtime /home/viettrung1404/.local/share/shd-platform/dec09a
```

## Lifecycle và recovery

Owner đăng ký, Admin confirm có reason, worker tự claim durable DB job. Ready/Pending không truy cập ERP. Admin activate có reason/reference/thời hạn nếu được xác nhận; để trống thời hạn là chưa ấn định trong synthetic drill, không phải cam kết license vĩnh viễn. DTO/polling quyết định trạng thái, không suy từ notification đã tiếp nhận.

Transient retry dùng lại operation và receipts, exponential+jitter, tối đa năm automatic attempts. Worker crash sau side effect được successor kiểm resource thực rồi resume; không xóa để cài lại. Lease 900 giây, test harness có shortening synthetic được audit; production không tự rút lease để vượt side effect đang chạy. Manual retry Failed cần Admin/reason/expected version, không xóa lịch sử attempt. ManualReview từ ownership/manifest/release mismatch không blind retry. Giữ tenant quarantined, kiểm signed last-good/DB ownership/config/desired hash; recovery production cần operator review cụ thể. P2 không có nút force-resume bypass. Decommission chỉ freeze/unpublish, dữ liệu còn nguyên.

Existing-data adoption P2 chỉ cho binding đã allocated đúng pool/site/generation. Inspect trả counts/hash, Admin review hash; dữ liệu đổi trước adopt thì fail. Không attach AIS/BMS/site đang dùng vào pool P2. Snapshot raw rows không trả ra frontend.

Mất CP web/executor/worker/Redis không chặn tenant Active có license còn hiệu lực. Durable intent ở MariaDB được worker nhận lại sau start; Redis không phải source of truth của provisioning. Local policy kiểm UTC expiry kể cả CP ngừng. Disable thu hồi sessions, queued jobs fail ở admission; job đang chạy được giữ native transaction. Các failure records cần requeue riêng sau resume, không tự replay command nghiệp vụ.

## Registry, diagnostics và backup

Registry executor-owned dưới `registry/`: immutable generation dirs, signed manifest, atomic `active` pointer, nginx validation/reload/health và last-good rollback. Không sửa file live bằng editor. Invalid config không đổi generation đang phục vụ; health failure rollback; stale/forged manifest bị từ chối. `data/config/platform-registry.json` chỉ là scheduler projection, không signing authority. Scheduler state ở `data/run/scheduler-state.json`, worker descriptor ở `data/run/worker-state.json`.

Logs private dưới `logs/` có thể chứa native tracebacks/CLI details, không đưa nguyên vào evidence. Chỉ trích mã lỗi, IDs, states/counts/hashes đã lọc. `scripts/tests/saas/platform_test_control.py` là root synthetic harness, không installed/whitelisted API; fault, lease, Redis FLUSHDB và probe không phải capability sản phẩm.

P2 chưa chạy DR production. Backup consistency set phải gồm CP DB + allocator ledger DB/procedure + tenant DBs + files + site configs/encryption keys + registry generations/signing key + job/audit state + release/source manifest. Redis restore không thay database recovery. Restore clone mặc định outbound/scheduler/routes disabled; một writer duy nhất, reconcile resources/receipts trước publish. Native restore/canary, retention/RPO/RTO và vault/key rotation thuộc [P7 runbook design](../deployment-and-recovery.md), không được suy từ process restart test.

## CI và rollback

`platform-checks.yml` bổ sung npm install/typecheck/build/audit, Python compile và docs check; không sửa workflow Bench có sẵn của người dùng. Workflow mới chưa chạy GitHub Actions trong lượt local. Native HTTPS/MariaDB/RQ/browser evidence vẫn là gate riêng.

Rollback Console: stop entry/serve last compatible built artifact rồi refresh; không đổi API business. Rollback enrollment: dừng owned provisioning worker, giữ CP intent/audit/resources và last-good ingress. Khi schema/app version rollback không tương thích, freeze và restore checkpoint đã kiểm; không git-revert code rồi chạy schema cũ lên DB mới. P2 không migrate production hoặc tự DROP dữ liệu. Quy trình production/cutover riêng ở P7.
