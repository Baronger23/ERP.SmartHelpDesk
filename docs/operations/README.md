# Operations index

Status: Active | Scope: whole product | Updated: 2026-11-30

Đây là chỉ mục runbook, không sao chép lệnh cài/khởi động sang nhiều tài liệu.
Agent đọc đúng runbook và kiểm lại runtime trước thực thi; port, site và version
trong ví dụ không phải thông tin kết nối live.

| Việc | Runbook chuẩn | Giới hạn cần nhớ |
|---|---|---|
| Dựng Bench, cài app, chạy baseline | [README repo](../../README.md) | Theo profile ghim ở product baseline; root DB secret ở ngoài Git. |
| Cấu hình nghiệp vụ/scope/authority/scheduler | [business_modules](../implementation/business_modules.md) | Fixture demo không phải policy đã duyệt; bổ sung C theo decision register. |
| Môi trường Docker phụ | [Docker README](../../docker/README.md) | Kiểm app mount/apps.txt/version, không dùng thay profile Bench một cách ngầm định. |
| Runner dựng site thử | [run_bench_checks.py](../../scripts/tests/run_bench_checks.py) | Có thể dựng lại site thử; không chạy với live hoặc site dev dùng chung. |
| HTTP IC-02 và C delivery | [IC-02 run instructions](../implementation/contracts/IC-02/README.md), runner `--delivery` | Web do runner quản lý; scope của từng suite ghi trong report, không coi là browser acceptance. |
| Khôi phục và phát hành | Drill scripts bên dưới; A06/A07 trong [phân công](../implementation/phan_cong_3_nguoi_hoan_thien_du_an.md) | Có bằng chứng site thử trong tracker; chưa xác nhận quy trình production hoặc review của người phụ trách. |

Quy trình site thử: [check_upgrade.py](../../scripts/tests/check_upgrade.py) chụp
hash/cột/ID SHD trước migration, so lại sau từng lần; không ghi payload khách hàng.
[check_restore.py](../../scripts/tests/check_restore.py) chạy bằng Python của Bench
từ thư mục `sites`, nhận `--site shd-test.<tên>.localhost --bench <bench>
--output <evidence-dir> --db-root-password-file <file-riêng>`. Lượt đầu tạo sentinel
DB/files rồi backup; thêm `--restore` để cố ý sửa sentinel, restore DB + public/private
files cùng snapshot và kiểm hash. DB dump/config ở private/backups ngoài Git. Không
chỉ reset app rồi giữ DB đã migration. Với rollback app cũ, chạy đúng app source
đã ghim và truyền `--app-path`; phải kiểm import path trước khi thao tác.

Đã có drill site tổng hợp trong tracker; topology production, lịch giữ backup và
quy trình phát hành A06/A07 vẫn cần người phụ trách review. Frappe development
static middleware của phiên bản ghim trả 500 cho đường `/files` không tồn tại;
test kiểm cả HTTP không trả nội dung và file public không tồn tại trên đĩa.
Không dùng hành vi này để mô tả 404 của Nginx production.

Ngày09/12/2026, [drill develop local](../evidence/runs/2026-12-09-develop-restore-002/result.json)
trên `shd-test.develop-1209.localhost` khôi phục DB/public/private files sau sửa
sentinel và đạt so hash. Cần shell có executable `bench` trong PATH khi dùng
script drill. `shd.localhost` đã có backup trước migrate lên app0.2.0;
[metadata đồng bộ](../evidence/runs/2026-12-09-develop-ui-001/local-sync.json)
ghi các fingerprint và đường dẫn backup riêng.

Khi thực hiện S00 hoặc bổ sung restore: cập nhật runbook tương ứng hoặc thêm
file vận hành khi thực sự có quy trình mới, đăng ký manifest và dẫn link từ đây.
Phần topology production trong thiết kế là mục tiêu kiến trúc; không gọi đó là
hệ thống đã được deploy/backup/restore thành công.


## P2 SaaS local pool

[Operations P2](../saas/p2-control-plane/operations.md) là runbook chuẩn cho Console, owned pool dec09a, start/stop/harden/credential export, durable recovery và registry rollback. Credentials nằm ngoài Git. Không dùng lệnh setup hoặc site-recreating Bench runner để reset site đang demo. Production DR/HA còn là thiết kế ở P7.
