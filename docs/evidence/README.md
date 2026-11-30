# Quy ước bằng chứng

Status: Active | Scope: whole product | Updated: 2026-11-30

Một kết quả cần chỉ rõ kiểm cái gì, phiên bản nào, ở đâu và giới hạn nào. Không
tạo bằng chứng giả để lấp kết quả đã kể trong chat nhưng chưa có artifact. Report
cũ trong `data/` giữ nguyên như lịch sử; không gán thành kết quả của diff mới.

## Mỗi lần chạy thực

Dùng `docs/evidence/runs/<run-id>/result.json`, run-id có ngày + task + hậu tố duy
nhất. Ví dụ tên minh họa `2026-11-30-s01-001`, không tạo một thư mục PASS chỉ vì
tên ví dụ này xuất hiện trong rule. Artifact lớn/riêng tư ở vị trí an toàn; result
chỉ chứa reference không có token/password/cookie/dữ liệu khách thật.

Trường bắt buộc:

- `run_id`, `started_at`/`finished_at` ISO timestamp có offset và `task_ids`.
- `code_ref`: SHA cơ sở, branch, dirty=true/false; nếu dirty, có patch/artifact
  reference hoặc digest diff để xác định đúng code đã chạy. Không nói base SHA
  chính là toàn bộ diff chưa commit.
- `layer`: documentation/offline/native/http/concurrency/browser/migration/restore.
- `environment`: loại môi trường, version runtime thực; site/cổng khi có.
- `commands`: lệnh đã chạy, exit code và log reference đã loại bí mật.
- `results`: acceptance/test IDs, status PASS/FAIL/BLOCKED/NOT RUN, expected/actual
  và artifact/document refs cần để kiểm chứng.
- `limitations`: phần chưa được chứng minh; `overall_status` không được PASS khi
  một tiêu chí bắt buộc của run còn FAIL/BLOCKED/NOT RUN.

Run kiểm docs không cần site/MariaDB. Run offline không được ghi layer native.
Run chưa thực hiện không có started_at giả; trạng thái NOT RUN nằm trong tracker/
acceptance cho tới khi có lượt chạy thật.

## Cập nhật hiện trạng

Delivery tracker dẫn tới run mới phù hợp, mô tả phạm vi đã đạt và phần còn thiếu.
Không sửa run cũ để làm mất lần FAIL; chạy lại tạo run ID mới và liên kết supersedes
hoặc rerun_of. “Done” dựa toàn bộ tiêu chí bắt buộc, không dựa overall PASS của
một run chỉ kiểm một lớp.

Schema/evidence tooling có thể bổ sung khi có run thực cần tự động hóa. Không
viết một công cụ lưu credential hoặc tự thu screenshot toàn bộ môi trường chỉ
để thỏa format. Checker tài liệu hiện chỉ kiểm cấu trúc/link/manifest; không
xác minh runtime và không được quảng bá là test nghiệp vụ.
