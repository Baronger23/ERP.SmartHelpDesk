# Quy ước bằng chứng

Status: Active | Scope: whole product | Updated: 2026-12-10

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

## Bằng chứng browser từng bước

Từ02/12/2026, mỗi run browser mới lưu ảnh của từng bước kiểm thử vào
`screenshots/<case-id>-<step>-<screen>.png` và mục lục `steps.json` trong thư mục
run. Dẫn mục lục từ result.json; không thay schema case-results hiện có.
Mỗi entry gồm case_id, step_id, thời điểm có offset, actor/role, màn hình/route,
mục đích nghiệp vụ, thao tác/dữ liệu tổng hợp, expected, actual, status,
document_ids và đường dẫn ảnh tương đối. Tách bước xem form đã điền trước submit
và bước xem kết quả sau submit. Ghi riêng lỗi và trạng thái bị từ chối.

Ảnh phải từ màn hình thực tế của bước đó, đủ đọc form/thông báo quan trọng;
không dùng ảnh dựng hoặc ảnh của run khác. Chỉ chụp vùng ứng dụng liên quan,
không lưu password/token/cookie hay tab riêng tư. Với bước nhập bí mật, ghi thao
tác nhưng chỉ chụp trạng thái an toàn trước/sau; nêu rõ phần ảnh đã lược bỏ.
Nếu công cụ không lưu được ảnh, ghi thiếu bằng chứng và giới hạn, không âm thầm bỏ.

Mục lục giữ đúng thứ tự để ghép báo cáo từng luồng: bối cảnh → vai trò → từng
screen và giải thích → kết quả/ID nguồn → lỗi hoặc giới hạn. Chỉ tạo báo cáo
tổng hợp khi được yêu cầu; ảnh và mô tả được lưu ngay trong lần kiểm thử.
Không tái chạy ca học đã kết thúc hoặc sửa evidence cũ để lấp ảnh thiếu.

## Cập nhật hiện trạng

Delivery tracker dẫn tới run mới phù hợp, mô tả phạm vi đã đạt và phần còn thiếu.
Không sửa run cũ để làm mất lần FAIL; chạy lại tạo run ID mới và liên kết supersedes
hoặc rerun_of. “Done” dựa toàn bộ tiêu chí bắt buộc, không dựa overall PASS của
một run chỉ kiểm một lớp.

Schema/evidence tooling có thể bổ sung khi có run thực cần tự động hóa. Không
viết một công cụ lưu credential hoặc tự thu screenshot toàn bộ môi trường chỉ
để thỏa format. Checker tài liệu hiện chỉ kiểm cấu trúc/link/manifest; không
xác minh runtime và không được quảng bá là test nghiệp vụ.

## Giữ repo gọn

Theo yêu cầu dọn change ngày10/12/2026, raw artifact P3–P5 được lưu trong một
archive ngoài repo. [Chỉ mục](saas-local-artifacts.json) ghi tên archive, SHA256,
run IDs và cả trạng thái FAIL; manifest từng file nằm trong archive. Thư mục lưu
ở cạnh checkout: `../ERP.SmartHelpDesk-artifacts/`. Kết quả/ảnh được tài liệu
tham chiếu trực tiếp vẫn ở vị trí cũ; logs, snapshots và manifests còn lại lấy
từ archive khi cần tra sâu hoặc chạy lại audit lịch sử. Dữ liệu không bị sửa
để đổi verdict; các audit cũ mô tả mốc trước lần thu gọn này.

Các lần chạy sau ghi raw output ngoài repo, chỉ đưa kết quả nghiệm thu cần dùng
và ảnh được báo cáo tham chiếu vào Git. Không tạo thêm bản build/report chỉ để
nhắc lại kết quả đã có. Không đưa credentials hoặc dữ liệu riêng vào archive này.
