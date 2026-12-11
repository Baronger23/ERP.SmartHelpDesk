# P0/P1 — Multi-tenancy Foundation

Status: Reference | Scope: P0/P1 local synthetic delivery | Updated: 2026-12-09

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Hai tenant dùng chung Frappe/ERPNext/Smart HelpDesk code và Python environment đã ghim, cùng hai Gunicorn worker processes, một RQ SimpleWorker và một Node realtime service. Pool có sites directory, Redis, build manifests và tiến trình riêng tại `~/.local/share/shd-saas/dec09a`. Baseline Git là `2bbbc4add8deafebc63fed6a97c3a553b5b404b5` trên nhánh `codex/develop-local-ui-ci`, có các thay đổi của người dùng và bản vá P0/P1 trong working tree.

## Closeout

`P0_COMPLETE=YES`, `P1_COMPLETE=YES`, `P2_READY=YES` cho nền tảng local với hai tenant synthetic và profile đã kiểm. [Kết quả tổng hợp](../../evidence/runs/2026-12-09-p1-closeout-001/result.json) ghi các run được dùng, số mục PASS/FAIL/NOT RUN, source fingerprint, file thay đổi và giới hạn. P2_READY biểu diễn điều kiện vào phase Control Plane của roadmap.

| Nhóm kiểm | Kết quả cuối |
|---|---|
| P0 readiness | 5/5 mục PASS, có baseline Portal và KPI. |
| Bench regression | 23/23 nhóm PASS trên site trắng, gồm các kiểm native và adapter offline được nêu trong report. |
| Isolation | 48/48 mục PASS. |
| Ingress/network/pause/logout | 11/11 mục PASS. |
| Transport/CSRF/realtime/native IDs | 8/8 mục PASS. |
| Migration/worker/scheduler/recovery | 13/13 mục PASS. |
| Worker sau chu kỳ rảnh | PASS, heartbeat đổi và cùng PID xử lý AIS/BMS sau 50 giây. |
| DB/public/private restore | PASS, 2 file hashes và SHD row hashes được đối chiếu. |
| Browser tổng hợp | 20/20 bước PASS, có ảnh trước/sau và source IDs. |

[Danh sách file thay đổi của phase](../../evidence/runs/2026-12-09-p1-closeout-001/changed-files.json) phân biệt bản vá P0/P1 và diff đã có của người dùng. [Fingerprint source](../../evidence/runs/2026-12-09-p1-closeout-001/source-manifest.json) và [framework](../../evidence/runs/2026-12-09-p1-closeout-001/framework-boundaries.json) ghi mã được đối chiếu. Các lượt FAIL trước đó được giữ trong danh sách historical_runs của closeout.

Pool cũng có một periodic scheduler process chỉ đọc hai tenant trong static registry, gọi native scheduler khi site đủ điều kiện. Demo giữ periodic jobs ở pause mặc định, ca kiểm đã bật từng site để xác minh tạo occurrence, service identity và resume.

Smoke cuối phát hiện worker đã thoát với log Redis connection timeout khi rảnh. Worker local được đổi sang chu kỳ dequeue 45 giây, kiểm heartbeat và xử lý hai site sau khi rảnh đạt trong [idle-worker run](../../evidence/runs/2026-12-09-p1-worker-idle-001/result.json). [Smoke trước sửa](../../evidence/runs/2026-12-09-p1-closeout-001/runtime-smoke-001.json) được giữ; [smoke cuối](../../evidence/runs/2026-12-09-p1-closeout-001/final-runtime-smoke.json) kiểm web và các process. Nguyên nhân transport của timeout ban đầu chưa được xác minh riêng.

Lệch clock Windows/WSL và lỗi future-event trong Portal được giữ trong evidence. Sau khi người dùng cho phép, clock WSL được đẩy tiến 250 ms rồi hiệu chỉnh thêm khoảng 1.42 giây theo phép đo IPC với Windows. Các lượt browser sau đó vẫn quan sát được nhánh từ chối và gửi lại thành công. Đồng bộ clock bền vững chưa được chứng minh trong phase này. Domain future-event guard tiếp tục hoạt động đúng điều kiện hiện có.

| Tenant | URL | Company |
|---|---|---|
| AIS | [Desk AIS](https://shd-test.p1-dec09a-ais.localhost:8443/desk), [Portal AIS](https://shd-test.p1-dec09a-ais.localhost:8443/shd_portal) | AIS Synthetic |
| BMS | [Desk BMS](https://shd-test.p1-dec09a-bms.localhost:8443/desk), [Portal BMS](https://shd-test.p1-dec09a-bms.localhost:8443/shd_portal) | BMS Synthetic |

[Acceptance và findings](acceptance.md) ghi các gate và evidence. [Vận hành và rollback](operations.md) ghi lệnh dựng/chạy, credential location và giới hạn. [Readiness](readiness.md) giữ config classification và supported profiles.

## Topology thực thi

```mermaid
flowchart LR
    Edge["Edge / HTTP clients"] --> N["Nginx TLS :8443, static host registry"]
    N -->|"Unix web.sock"| G["Gunicorn shared web pool"]
    N -->|"Unix realtime.sock"| S["Node Socket.IO namespaces"]
    G --> A["AIS site / config / private files"]
    G --> B["BMS site / config / private files"]
    A --> DA[("AIS DB and DB user")]
    B --> DB[("BMS DB and DB user")]
    W["One RQ SimpleWorker process"] --> A
    W --> B
    R["Owned Redis cache :11411 / queue :11412"] --> W
    R --> S
```

`registry.json` trong runtime là danh sách chính xác hai host/site và generation 1. Mẫu công khai ở [registry example](../../../infra/deploy/p1-registry.example.json). Nginx render mỗi host từ [template](../../../infra/ingress/p1-nginx.conf.template), ghi routing header và ingress token riêng qua Unix socket. SNI/Host phải khớp. Origins realtime có bảng host/origin chính xác, chấp nhận polling GET cùng origin thiếu Origin header rồi cấp canonical Origin cho backend. DB và Redis loopback, socket/config directories có owner và runtime root mode 0700.

Browser acceptance dùng Edge có cửa sổ hiển thị và profile kiểm thử riêng. Công cụ MCP chrome-devtools timeout hai lần khi kết nối. CDP cục bộ điều khiển Edge profile đó và lưu ảnh thực, với giới hạn trong evidence browser.

## Thay đổi triển khai

| File/phần | Hành vi |
|---|---|
| [tenant_boundary.py](../../../apps/smart_helpdesk/smart_helpdesk/tenant_boundary.py), [hooks.py](../../../apps/smart_helpdesk/smart_helpdesk/hooks.py) | Opt-in trusted ingress và pause tại HTTP/job admission. Đọc cấu hình hiện hành tại boundary để tránh cache site config của web. Dọn context khi before_job từ chối, do Frappe 16 gọi hook trước try/finally của execute_job. |
| [rag.py](../../../apps/smart_helpdesk/smart_helpdesk/rag.py) | Namespace raw Redis lock bằng make_key theo DB. |
| [assistant.py](../../../apps/smart_helpdesk/smart_helpdesk/assistant.py), rag client | Gate `shd_disable_ai` ở provider boundary cho P1. |
| [operations.js](../../../apps/smart_helpdesk/smart_helpdesk/public/js/operations.js) | Nhãn tiếp nhận dùng tên đơn vị dịch vụ trung tính. Diff dialog Datetime sẵn có của người dùng được giữ. |
| [Docker README](../../../docker/README.md) | Ví dụ key/secret dùng placeholder. Hiệu lực của giá trị cũ chưa được kiểm, lịch sử Git nằm ngoài scan working tree. |
| [runner](../../../scripts/tests/saas/run.py), pool/fixtures/probes | Root/port/site ownership guard, fresh install, migrate/rerun, fixture adversarial, HTTP/DB/queue/socket tests và private logs. |

## Fixture adversarial

[Manifest thực](../../evidence/runs/2026-12-09-p1-isolation-005/fixtures.json) ghi DB identities, scope, receipt payload và hash tệp. Dữ liệu tạo qua commands/native API. Test-only name override tại fixture tạo trùng định danh xuyên hai database.

| Đối tượng | Định danh chung | Khác biệt quan sát |
|---|---|---|
| Customer / SHD Site / Equipment / Agreement | SHD Shared Customer, P1-SHARED-SITE, P1-SHARED-EQUIPMENT, P1-SHARED-AGREEMENT | Company, site title và equipment serial riêng AIS/BMS. |
| User / Grant / Authority | manager/customer/dispatch/tech/accounting/service/switched @p1.example.invalid | User records, sessions và grants riêng. switched có role Dispatcher ở AIS, Portal ở BMS. |
| Request / command key | P1-SHARED-REQUEST / p1-shared-command-key | Subject AIS ONLY hoặc BMS ONLY, receipt riêng DB. Có request tên riêng để kiểm guessed ID ngoài tenant. |
| Private file | p1-shared.txt | Nội dung và SHA256 khác nhau, cùng URL path được phân giải trong site. |
| Stock Entry | P1-SHARED-STOCK-ENTRY | Company và quantity 3/5 khác nhau, native ledger thực trong từng DB. |
| Agent Run / Generation | P1-SHARED-RUN / P1-SHARED-GENERATION | Objective/source hash khác nhau. Run terminal/manual, generation staging, provider bị tắt. |
| Queue / cache / lock | P1-CONCURRENT-SHARED, p1-shared-cache, cùng generation lock suffix | Frappe job ID và Redis namespace riêng site/database, cùng worker PID. |

Native regression cuối dùng site trắng `shd-test.p1-dec09a-regression2.localhost` trong cùng owned Bench, ngoài ingress registry. Các site regression của những lượt trước được giữ lại. Các suite hiện có dùng Company SHD Integration và dataset C/B riêng của chúng. [Kết quả 23 nhóm](../../evidence/runs/2026-12-09-p1-regression-003/result.json)
