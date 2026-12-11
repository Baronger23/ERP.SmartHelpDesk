# Chạy, kiểm lại và rollback P1

Status: Reference | Scope: owned local synthetic pool | Updated: 2026-12-09

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

## Khởi động và tài khoản demo

Chạy từ repository bằng PowerShell. Runtime hiện tại nằm trong home của user WSL `viettrung1404`.

```powershell
wsl -d Ubuntu -- bash -lc 'cd /mnt/d/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk && ~/frappe-bench/env/bin/python scripts/tests/saas/pool.py start --run-id dec09a'
```

Tài khoản staff ở cả hai tenant gồm `manager@p1.example.invalid`, `dispatch@p1.example.invalid`, `tech@p1.example.invalid` và `accounting@p1.example.invalid`. Portal dùng `customer@p1.example.invalid`. Password tổng hợp ở file private `~/.local/share/shd-saas/dec09a/demo-credentials.json`, có bản local cho người dùng tại `C:\Users\ACER\.codex\tmp\shd-p1-demo-credentials.json`. Các user cùng email ở hai database có session/roles độc lập. Service identity là `service@p1.example.invalid`.

CA local “SHD P1 Local Test CA” có fingerprint `49420B4674FA9C688E9A3600ACC2E1B208F4FDCA`, đã được người dùng xác nhận cài vào CurrentUser Root của Windows. CA/key và leaf certificate chỉ ở runtime private, thời hạn 30 ngày. `/etc/hosts` WSL chỉ bổ sung hai tên synthetic về loopback. Edge profile kiểm thử ở `C:\Users\ACER\.codex\tmp\shd-p1-edge`.

Nginx1.24.0 được cài bổ sung trong WSL. Default system service do package tạo đã được tắt, pool dùng process riêng ở8443. Theo xác nhận người dùng, clock WSL được hiệu chỉnh tiến tổng khoảng1.67 giây qua hai lần đo/chỉnh. Lệch clock vẫn xuất hiện trong Portal, ca từ chối future-event và retry cùng intent đạt trong Browser017. Cần kiểm đồng bộ host/guest clock dài hạn ở giai đoạn vận hành.

## Dựng lại với run riêng

Điều kiện có sẵn gồm WSL Ubuntu, Bench/env/apps đúng version, MariaDB, private DB administrator file `~/.dbpass`, Nginx, Redis, OpenSSL và Node. Giải phóng cổng của pool cũ bằng stop trước khi dựng pool mới trên các cổng cố định của profile local.

```powershell
./scripts/tests/saas/run.ps1 -RunId dec09b
```

Wrapper xác minh run ID, bổ sung đúng loopback hosts bằng WSL root rồi chạy pool setup và các bộ P0/P1 runtime. Dùng run ID mới để có nguồn bằng chứng mới. Bootstrap logs có thể chứa thông tin DB nên chỉ ở runtime private. Các output evidence công khai có result/fixture/source manifests đã lọc.

Các thành phần của runner đã được thực thi riêng theo evidence. Wrapper cuối chưa có một lượt fresh end-to-end sau toàn bộ các sửa harness; không dùng kết quả từng thành phần để tuyên bố đã chạy lại wrapper này.

Browser acceptance chạy trên Windows Python có requests và websocket-client, với Edge profile riêng được mở có remote debugging local. MCP được ưu tiên khi kết nối được. Lệnh CDP fallback được dùng trong lượt này đọc credential từ runtime private và chụp trạng thái trước/sau nhập password.

```powershell
python scripts/tests/saas/browser.py --runtime '\\wsl.localhost\Ubuntu\home\viettrung1404\.local\share\shd-saas\dec09a' --port-file C:/Users/ACER/.codex/tmp/shd-p1-edge/DevToolsActivePort --evidence docs/evidence/runs/<new-browser-run>
```

## Pause, recovery và rollback

- Pause tenant bằng trạng thái `shd_tenant_paused=true` trong site config đã được owner kiểm, đồng thời `pause_scheduler=true`. Các lần admission HTTP/job tiếp theo đọc policy hiện hành. Job đã bắt đầu giữ transaction/rollback hiện tại. Rejected queued jobs giữ failure record để operator requeue sau resume.
- Khi resume, xác minh DB/file/config và identity, ghi `shd_tenant_paused=false`. Scheduler chỉ bật khi service user/grants và pending periods được kiểm. Demo hiện giữ native periodic scheduler ở pause, có thể chạy tick có kiểm trong operations suite.
- Redis và worker của P1 có thể restart riêng. `pool.py start` chỉ khởi động process thiếu thuộc runtime. Stale Unix socket chỉ được bỏ sau kiểm connection-refused và ownership. Redis shutdown graceful lưu RDB; ca queued-recovery kiểm job còn chạy được sau restart. Đây là local recovery drill.
- Worker dùng TTL 60 giây, tương ứng blocking dequeue 45 giây. Smoke cũ ghi nhận Redis timeout và worker thoát khi rảnh; thay đổi này đã qua kiểm heartbeat và nhận lại job cả hai site. Dùng `operations.py --worker-idle-only` để kiểm lại. Production process supervision thuộc P7; nguyên nhân transport ban đầu chưa được xác minh riêng.
- Muốn dừng demo, dùng lệnh bên dưới. Data và site được giữ để xem lại. Rollback source dùng diff hẹp trong apps/smart_helpdesk và infra/scripts, giữ các thay đổi sẵn có của người dùng. Vì đây là schema tương thích, native site dữ liệu giữ nguyên. Core ERP ledger/commands dùng contract hiện tại.

```powershell
wsl -d Ubuntu -- bash -lc 'cd /mnt/d/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk && ~/frappe-bench/env/bin/python scripts/tests/saas/pool.py stop --run-id dec09a'
```

Khi kết thúc toàn bộ demo, operator có thể gỡ đúng CA fingerprint và các dòng `# shd-p1-dec09a` khỏi hosts. Xóa site/database là tác vụ hủy riêng, cần xác minh owner/backup và đường dẫn trước thao tác. Runner của phase này giữ tài nguyên sau kiểm thử để phục vụ demo và điều tra.
