# Smart HelpDesk & Maintenance

[Bắt đầu với bộ tài liệu sản phẩm](docs/README.md) ·
[Rule cho agent](AGENTS.md) · [Trạng thái triển khai](docs/delivery/README.md).
README này giữ hướng dẫn dựng/chạy nền; quyết định và task hiện hành đi từ docs home.

Baseline SaaS local P0–P5: [Operations/Technician và evidence](docs/saas/p4-operations-technician/README.md), [khởi động/URLs](docs/saas/p4-operations-technician/operations.md). P4_COMPLETE=YES trong profile synthetic; P5_COMPLETE=YES trong scope local synthetic: Enterprise Onboarding đã kiểm theo yêu cầu mới tại [pack P5](docs/saas/p5-enterprise-onboarding/README.md). P6/P7 đã có implementation và local evidence; đọc [final delivery](docs/saas/final-delivery/README.md) và [Final Hardening](docs/saas/final-hardening/README.md) để phân biệt historical/current gates. M07 ERP native giữ nguyên.

Hệ thống dịch vụ bảo trì công nghiệp B2B trên ERPNext/Frappe. Custom app `apps/smart_helpdesk` hiện thực lõi nghiệp vụ theo bộ thiết kế v3, [API đọc ngữ cảnh ERP](docs/implementation/ai1_erp_context.md) và trợ lý KTV gọi model có dẫn nguồn. AI v3 hiện có tám workflow US-41–48, Hybrid RAG với Titan embedding, checkpoint/resume và tạo nháp sau phê duyệt; xem [cách chạy và demo UI](docs/implementation/huong_dan_chay_va_demo_ai_v3.md) cùng [bằng chứng và giới hạn](docs/implementation/ai_v3_progress.md).

Bản `0.2.0` thêm portal khách `/shd_portal`, trợ lý KTV `/shd_assistant` dùng Amazon Bedrock Converse, cấu hình staging, bảo vệ scope chứng từ native và kiểm thử phục hồi. [Hướng dẫn bàn giao phần người 1](docs/implementation/owner_tasks_delivery.md) ghi cách cấu hình AWS credentials, region, model, quyền, CI và phạm vi đã kiểm chứng.

## Vận hành local (bench — đường chính)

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

Mở [workspace Smart Helpdesk](http://shd.localhost:8000/desk/smart-helpdesk),
đăng nhập `Administrator` / `admin`, dùng **Tạo hồ sơ** và **Thao tác nghiệp vụ**.
Cài đặt xong, bench có các DocType SHD gồm Agent Run/Step/Checkpoint/Proposal/Approval/Receipt/Draft và Knowledge Generation/Chunk, workspace Smart Helpdesk và 8 vai trò AIS.

Để có dữ liệu trình diễn trên site local, khi MariaDB/Redis đang chạy:

```bash
bench --site shd.localhost execute smart_helpdesk.demo.seed
```

Bộ demo gồm hai khách hàng, hợp đồng, ca sửa chữa đến hóa đơn nháp, ca chờ vật tư, PM, KPI và tri thức. Lệnh chạy lại không tạo trùng nghiệp vụ. Xem [dữ liệu demo và kịch bản trình diễn](docs/implementation/demo_local.md) để sao lưu, chuẩn bị site và đối chiếu số liệu. Khi tự thao tác, mở [hướng dẫn kiểm thử UI M01–M10, Portal và AI](docs/implementation/demo_giao_dien_tung_buoc.md).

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


## Local SaaS MVP final scope

Roadmap chính thức gồm tám phase P0–P7; P7 là Experimental Evaluation & Final Acceptance. Production/cloud/HA/advanced DR là Future Work; giữ infrastructure/Docker/runtime hiện có. Model thật NOT RUN khi thiếu credential, không gọi paid service. [SaaS index](docs/saas/README.md), [P7 evaluation](docs/saas/p7-experimental-evaluation/README.md), [final delivery](docs/saas/final-delivery/README.md). Không coi historical COMPLETE là current runtime verification.

P7 final local verification: [consolidated acceptance](docs/saas/p7-experimental-evaluation/acceptance.md) giữ23/23native groups, actual browser/native ledger, bounded experiments và raw failures; model thật NOT RUN. Production cloud/HA/advanced DR là Future Work, không prerequisite.
