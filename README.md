# Smart HelpDesk & Maintenance

[Bắt đầu với bộ tài liệu sản phẩm](docs/README.md) ·
[Rule cho agent](AGENTS.md) · [Trạng thái triển khai](docs/delivery/README.md).
README này giữ hướng dẫn dựng/chạy nền; quyết định và task hiện hành đi từ docs home.

**Đã cài Bench trên máy này? [Chạy Bench hằng ngày](#chay-bench-hang-ngay).**

**Demo M02/M03/M04/M08:** [Dữ liệu, tài khoản và các ca trình diễn](docs/implementation/demo_local.md)
· [Kết quả nạp/kiểm tra trên site chính](docs/delivery/README.md#seed-demo-day-du-theo-oi-d05).

Hệ thống dịch vụ bảo trì công nghiệp B2B trên ERPNext/Frappe. Custom app `apps/smart_helpdesk` hiện thực lõi nghiệp vụ theo bộ thiết kế v3, [API đọc ngữ cảnh ERP](docs/implementation/ai1_erp_context.md) và trợ lý KTV gọi model có dẫn nguồn. AI v3 hiện có tám workflow US-41–48, Hybrid RAG với Titan embedding, checkpoint/resume và tạo nháp sau phê duyệt; xem [cách chạy và demo UI](docs/implementation/huong_dan_chay_va_demo_ai_v3.md) cùng [bằng chứng và giới hạn](docs/implementation/ai_v3_progress.md).

Bản `0.2.0` thêm portal khách `/shd_portal`, trợ lý KTV `/shd_assistant` dùng Amazon Bedrock Converse, cấu hình staging, bảo vệ scope chứng từ native và kiểm thử phục hồi. [Hướng dẫn bàn giao phần người 1](docs/implementation/owner_tasks_delivery.md) ghi cách cấu hình AWS credentials, region, model, quyền, CI và phạm vi đã kiểm chứng.

## Vận hành local (bench — đường chính)

<a id="chay-bench-hang-ngay"></a>

### Chạy Bench hằng ngày trên Windows / WSL

Dùng phần này khi Bench và site đã được cài. Cấu hình trên máy hiện tại đã
được kiểm tra ngày **12/12/2026**: Ubuntu WSL, user `viettrung1404`, Bench tại
`/home/viettrung1404/frappe-bench`, site `shd.localhost`. Source app trong Bench
trỏ tới `D:\VS_Code\problems.Python\CSHTTT\ERP.SmartHelpDesk\apps\smart_helpdesk`.
Chạy lệnh Bench trong thư mục Bench ở Ubuntu, không chạy tại thư mục repo trên ổ D.

**1. Mở Terminal hoặc PowerShell trên Windows rồi vào Ubuntu:**

```powershell
wsl -d Ubuntu
```

**2. Trong terminal Ubuntu vừa mở, chạy:**

```bash
cd /home/viettrung1404/frappe-bench
export PATH="$HOME/.local/bin:$PATH"
sudo service mariadb start
bench start
```

`sudo` có thể hỏi mật khẩu user Ubuntu; khi gõ sẽ không hiện ký tự. Giữ terminal
này mở trong lúc dùng ứng dụng. `bench start` chạy các process trong `Procfile`:
web cổng **8000**, realtime cổng **9000**, Redis, theo dõi assets, scheduler và
worker. Lệnh `bench serve` chỉ bật web, không thay cho toàn bộ nhóm process này.

**3. Mở Edge và truy cập:**

- [Không gian vận hành](http://shd.localhost:8000/ops).
- [Công việc, trợ lý và tri thức cho kỹ thuật viên](http://shd.localhost:8000/tech).
- [Cổng khách hàng](http://shd.localhost:8000/customer).
- Mở thẳng [M02](http://shd.localhost:8000/ops?module=M02),
  [M03](http://shd.localhost:8000/ops?module=M03),
  [M04](http://shd.localhost:8000/ops?module=M04) hoặc
  [M08](http://shd.localhost:8000/ops?module=M08), theo quyền tài khoản.

[Đăng nhập chung](http://shd.localhost:8000/login) tự chuyển đến khu vực theo
vai trò. Quản lý vào Tech và có nút chuyển sang vận hành; kỹ thuật viên thuần
chỉ dùng Tech. URL Desk cũ chuyển về khu vực được phép. Không cần đặt lại tài
khoản hoặc nạp demo để dùng giao diện mới.

Đăng nhập bằng tài khoản và mật khẩu đang dùng trên site; không đặt lại mật
khẩu để khởi động. Các site thử `shd-test.*` là dữ liệu riêng, không phải site chính.

**Dừng / chạy lại:** bấm **Ctrl+C** trong terminal đang chạy `bench start`, đợi
các process dừng. Khi cần chạy lại, đứng trong cùng thư mục và chạy `bench start`.
Nếu vừa mở terminal Ubuntu mới, thực hiện lại bước 2. Dừng Bench không xóa dữ
liệu. Không cần chạy lại `new-site`, `install-app`, seed demo hay runner kiểm thử
để mở ứng dụng hằng ngày.

**Nếu gặp lỗi:**

- `bench: command not found`: chạy lại dòng `export PATH=...` ở bước 2 rồi thử
  `bench --version`. Thư mục cài lệnh trên máy này là `/home/viettrung1404/.local/bin`.
- `Address already in use` / cổng bị chiếm: kiểm tra terminal Bench đang mở và
  thử URL trước; dùng lại phiên đang chạy. Không mở thêm một `bench start` cùng
  thư mục/cổng. Bấm Ctrl+C trong đúng terminal của phiên bạn muốn dừng.
- Trang không kết nối được: xem log terminal, kiểm tra MariaDB đã bật và có
  dòng web phục vụ cổng 8000; dùng đúng URL `shd.localhost:8000`.
- Giao diện cũ hoặc thiếu CSS sau cập nhật source: bấm **Ctrl+F5** trên Edge.
  Nếu assets vẫn thiếu, dừng Bench bằng Ctrl+C rồi chạy trong thư mục Bench:

  ```bash
  bench build
  bench --site shd.localhost clear-cache
  bench start
  ```

### Sau khi pull bản cập nhật trên site hiện có

Trong thư mục Bench ở Ubuntu, sao lưu trước rồi đồng bộ app/metadata và assets:

```bash
bench --site shd.localhost backup --with-files
env/bin/pip install -e apps/smart_helpdesk
bench --site shd.localhost migrate
bench build --app smart_helpdesk
bench --site shd.localhost clear-cache
bench --site shd.localhost clear-website-cache
```

Nếu Bench đã chạy, dùng lại phiên đó và tải lại trang. Nếu chưa chạy, dùng bước
khởi động ở trên. `migrate` đồng bộ cả Page roles của bản mới; không chạy
`new-site`, seed hoặc runner dựng lại site để cập nhật. Bằng chứng local và
giới hạn kiểm gần nhất nằm trong [delivery tracker](docs/delivery/README.md).

Khi kiểm trên site thử, đổi hostname ở cổng8000 chưa bảo đảm đổi site: phiên
web hiện tại đã được xác nhận vẫn phục vụ `shd.localhost` qua alias thử. Dùng
web riêng có `bench --site shd-test.<tên>.localhost serve --port <cổng-trống>`
và đối chiếu `workspace_api.bootstrap().sitename`/`frappe.boot.sitename` trước
khi ghi. Giữ scheduler site thử tắt và hoàn trả maintenance sau kiểm; chỉ dừng
web kiểm thử do tác vụ tạo, không dừng Bench chính.

### Cài mới Bench và site

Phần dưới dành cho môi trường chưa có Bench/site, không phải các bước khởi
động hằng ngày của site đang có dữ liệu.

Môi trường phát triển chuẩn là **bench native trong WSL2/Ubuntu** (trên Windows)
hoặc Linux. Frappe v16 yêu cầu **Python 3.14** và **Node ≥ 24**; cần thêm MariaDB
(đã cấu hình utf8mb4 cho Frappe), Redis, yarn và wkhtmltopdf. Các phiên bản được
ghim cho profile phát triển/kiểm thử: Frappe `v16.33.1`, ERPNext `v16.34.2`.
Không suy phiên bản live từ profile này. Trên Ubuntu/WSL riêng có thể dùng
`sudo bash scripts/setup/bootstrap_bench.sh` để cài prerequisites, user `shd`
và DB user local `shd_bench`; secret nằm ngoài Git tại `/home/shd/.shd-db-root`.
Script chỉ dùng cho distro riêng, cần quyền quản trị hệ điều hành.

```bash
# 1. Tạo bench và lấy ERPNext
bench init --frappe-branch v16.33.1 --python python3.14 frappe-bench
cd frappe-bench
bench get-app --branch v16.34.2 erpnext

# 2. Tạo site và cài ERPNext
bench new-site shd.localhost --mariadb-root-password <root-password> --admin-password admin
bench --site shd.localhost install-app erpnext

# 3. Đưa app này vào bench (repo đã clone sẵn ở một thư mục khác)
ln -s /duong/dan/toi/repo/apps/smart_helpdesk apps/smart_helpdesk
./env/bin/pip install -e apps/smart_helpdesk
printf 'frappe\nerpnext\nsmart_helpdesk\n' > sites/apps.txt   # hoặc thêm dòng smart_helpdesk vào apps.txt sẵn có
bench --site shd.localhost install-app smart_helpdesk
bench --site shd.localhost migrate

# 4. Chạy
bench start
```

Mở [Smart Helpdesk](http://shd.localhost:8000/app-entry),
đăng nhập `Administrator` bằng mật khẩu đã đặt lúc tạo site (`admin` chỉ là
giá trị trong ví dụ cài mới ở trên), dùng **Tạo hồ sơ** và **Thao tác nghiệp vụ**.
Cài đặt xong, bench có các DocType SHD gồm Agent Run/Step/Checkpoint/Proposal/Approval/Receipt/Draft và Knowledge Generation/Chunk, workspace Smart Helpdesk và 8 vai trò AIS.

Để nạp bộ demo đầy đặn M02/M03/M04/M08 và tài chính (10 khách, 20 địa điểm,
60 máy, 16 KTV, 400 yêu cầu, 240 kỳ PM, sáu tháng), khi MariaDB/Redis đang chạy:

```bash
bench --site shd.localhost execute smart_helpdesk.operations_demo.seed
```

Seed này không tự xóa dữ liệu, không đặt lại mật khẩu và chạy lại không tạo
trùng. Việc thay dữ liệu cũ là thủ tục backup/staging riêng, không phải cách
khởi động Bench. Xem [dữ liệu demo và kịch bản trình diễn](docs/implementation/demo_local.md)
cho vai trò, ca mẫu, chứng từ tài chính, validate và vị trí mật khẩu private.
Bộ nhỏ v1 còn ở `smart_helpdesk.demo.seed` để tương thích, không phải bộ demo mới.
Khi tự thao tác, mở [hướng dẫn UI M01–M10, Portal và AI](docs/implementation/demo_giao_dien_tung_buoc.md).

[Hướng dẫn triển khai và vận hành](docs/implementation/business_modules.md) mô tả cấu hình scope/authority, policy SLA, chuỗi nghiệp vụ, API, giới hạn và phần chưa triển khai. Cần cấu hình khách/site/máy, hợp đồng, người duyệt và quyền trước vận hành; dữ liệu demo không tự thành chính sách đã duyệt.

### Môi trường Docker (phụ)

Docker chỉ còn là môi trường phụ để demo/kiểm thử nhanh: khởi động stack
`frappe_docker` rồi cài app chuẩn bằng `docker/install_business_app.py`
(script sao lưu DB, chạy `bench install-app smart_helpdesk` + migrate trong
container). Lưu ý: app được gắn vào container qua `docker/compose.business.yml`
và phải có tên trong `sites/apps.txt` của bench trong container thì
`install-app` mới nhận. Chi tiết: [docker/README.md](docker/README.md).

## Module nghiệp vụ

M01 khách hàng/hợp đồng · M02 tiếp nhận/SLA · M03 điều phối/tác nghiệp · M04 thiết bị/PM · M05 kho/reservation · M06 mua hàng · M07 chi phí/hóa đơn · M08 báo cáo/KPI · M09 catalog tri thức · M10 quyền/audit.

Request, incident, work order và visit có dữ liệu riêng. Reservation kiểm tra đồng thời trên Bin native. Approval gắn nội dung/version/expiry, mua/kho/hóa đơn dùng chứng từ ERPNext native; command và journal có transaction/idempotency. Tài liệu triển khai phân biệt thiết kế mục tiêu với mức hiện thực.

## Kiểm thử

Đường kiểm chứng chuẩn trên bench — một lệnh, dựng site thử từ trắng:

```bash
python scripts/tests/run_bench_checks.py --delivery
```

Lệnh dựng lại site `shd-test.localhost`, cài ERPNext + smart_helpdesk, nạp fixture và token kiểm thử trước khi chạy web. Runner chạy SLA, ERPNext/MariaDB, concurrency, HTTP, ba luồng theo vai trò, [API đọc AI-1](docs/implementation/ai1_erp_context.md) và các bộ C delivery. Mỗi lượt ghi thư mục riêng dưới [evidence/runs](docs/evidence/runs/), trả exit code 1 khi thất bại. DB secret qua file/biến môi trường; ví dụ WSL dùng `--db-root-username shd_bench --db-root-password-file /home/shd/.shd-db-root`. Có thể chỉ định `--bench`, `--app-path`, `--site shd-test.<tên>.localhost`, `--output`. Runner từ chối nguồn app khác và cổng web đã bị chiếm. `--keep-site --suite <method>` dành cho chạy lại bộ cụ thể; ba luồng acceptance cần dataset trắng, không chạy lặp trên dữ liệu còn giao dịch của lượt trước. Những report cũ trong `data/` là lịch sử.

Chạy riêng bộ test đơn vị trên site dev (cần bật một lần: `bench --site shd.localhost set-config allow_tests true`):

```bash
bench --site shd.localhost run-tests --app smart_helpdesk
```

Đường Docker (phụ): `python scripts/tests/run_business_checks.py` chạy cùng các suite trên site thử trong container. Conformance AI offline không phải bằng chứng nghiệp vụ runtime.

## Cấu trúc

```text
apps/smart_helpdesk/          Custom app, schema, commands, permissions, Desk UI, tests
docs/design/                 Thiết kế nghiệp vụ, contracts, kiến trúc, sơ đồ
docs/implementation/         Ánh xạ thiết kế → code, cài đặt và vận hành
docker/compose.business.yml   Mount app vào các process ERP local
docker/install_business_app.py   Installer Docker (backup + install-app chuẩn)
scripts/tests/               Runner kiểm thử tích hợp
data/                        Bằng chứng kiểm thử và snapshot demo theo tên file
```

## Thiết kế

[Tổng quan](docs/design/00_tong_quan_he_thong.md) · [Yêu cầu](docs/design/01_phan_tich_doanh_nghiep_va_yeu_cau.md) · [10 module](docs/design/readme.md) · [Domain/workflow](docs/design/05_domain_workflow_contracts.md) · [Deployment mục tiêu](docs/design/07_kien_truc_trien_khai.md) · [Sổ sơ đồ](docs/design/diagrams/index.html).

