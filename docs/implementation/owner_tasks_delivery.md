# Bàn giao phần việc người 1

Ngày cập nhật 30/11/2026. App `0.2.0`. Mốc đầu vào `eeecbeb`.

## 1. Phần đã hiện thực

| Task | Kết quả hiện tại | Phần cần tiếp tục trong mốc tích hợp |
|---|---|---|
| A01 | Cấu hình staging tách fixture test, nạp lặp được; khách/site/máy/hợp đồng, user/grant/authority, kho/item/giá/supplier và service identity. Có regression thay hợp đồng và giữ snapshot quyền lợi cũ. | Chính sách, danh mục và số dư ban đầu của nơi triển khai cần được xác nhận. File ví dụ dùng dữ liệu tổng hợp. |
| A02 | Hạn chế chứng từ native có nguồn SHD bằng scope; thu hẹp quyền KTV cho gate dự toán, giữ cost ngoài quyền; kiểm tài khoản disabled, log AI theo actor, tệp riêng tư. | Nghiệm thu ma trận role native của nơi triển khai và mọi nhánh mới do thành viên 2/3 thêm, gồm Payment Entry thực tế. |
| A03 | Portal khách tại `/shd_portal`, danh sách và chi tiết theo scope, tiếp nhận, xem/duyệt/từ chối dự toán, nghiệm thu WO bằng command hiện có. | Nối queue/ETA mua mới của các thành viên khi có API tương ứng. |
| A04 | Trợ lý tại `/shd_assistant`, workflow đọc nguồn → một lượt Bedrock Converse → kiểm citation và đọc lại nguồn → kết quả. Có log SHD AI Run, quota theo user, model/token/duration/prompt version. | Cần cấu hình AWS credentials, region và model trước khi gọi live; corpus thật do M09 cung cấp. |
| A05 | Kiểm nguồn giả, model lỗi, nguồn thu hồi trong lúc model chạy, cách ly user/khách. Adapter Converse có 7 test dùng botocore Stubber. | Kiểm model Bedrock thật sau khi có credentials và bộ gold chuyên gia với M09. |
| A06 | Runner ghi phiên bản runtime thật; build assets; workflow CI cho runner Bench riêng; script backup/restore đã chạy thành công trên site tổng hợp. | Đăng ký self-hosted runner và cấu hình secret trên GitHub. Tài khoản dịch vụ cần được bật scheduler/worker trên staging đích. |
| A07 | Các thay đổi của người 1 được kiểm với ba luồng API baseline và UI portal/AI. | Chờ PR của thành viên 2/3 để nghiệm thu UI điều phối, kho/mua/kế toán, KPI, notification và bản phát hành toàn nhóm. |

## 2. Cài nâng cấp trên Bench

Trong WSL/Linux, từ thư mục Bench đã đăng ký app hiện tại thực hiện các lệnh sau. Sao lưu site cần giữ trước khi migrate.

```bash
bench --site <site> backup --with-files
bench --site <site> migrate
bench build --app smart_helpdesk
```

Khởi động lại các process web/worker sau khi đổi code. Với local development, chạy `bench start` từ thư mục Bench. App thêm DocType chuẩn SHD AI Run qua migration. Website page được nạp từ custom app. Các tài liệu cũ mô tả 28 DocType tương ứng mốc trước `0.2.0`.

## 3. Nạp cấu hình staging

Sao chép [staging.example.json](../../deploy/staging.example.json) thành file riêng, kiểm danh mục/policy/user/grant trước khi dùng. Ví dụ dùng VND, SLA 24x7 và thời lượng minh họa, hiệu lực cố định 2026–2027. Những giá trị đó chỉ áp dụng khi chủ site chủ động chọn file cấu hình này.

```bash
bench --site <staging-site> execute smart_helpdesk.provision.apply_config \
  --kwargs '{"path":"/absolute/path/to/reviewed-staging.json"}'
```

Chạy bằng Administrator của site. Hàm nạp chỉ có entry point CLI, không được whitelist HTTP. User mẫu có email `.invalid`, không được tự đặt mật khẩu chung hoặc gửi email chào mừng. Quản trị đặt mật khẩu riêng qua kênh quản trị hoặc quy trình reset đã cấu hình.

File tạo master records, bảng giá/item price và các hồ sơ SHD. Tồn kho ban đầu được nhập/đối soát bằng chứng từ ERPNext native có chứng cứ. Customer/site, hợp đồng và grant có lookup để tránh trùng khi chạy lại. Nếu cấu hình hồ sơ SHD khác bản hiện có, hàm yêu cầu review phiên bản mới. Dữ liệu native đã có được giữ nguyên; người triển khai đối chiếu trước khi dùng lại danh mục cũ. Chạy từng lượt cấu hình trên site.

Tạo hợp đồng thay thế bằng `register` và `activate` với tiêu đề/phiên bản riêng; chốt khoảng hiệu lực và xử lý overlap trước khi triage ca mới. Không sửa policy của entitlement đã áp vào ca cũ. Regression kiểm hai ca với policy phản hồi 30 và 45 phút qua hai phiên bản, bản cũ vẫn giữ policy gốc.

Các trường `services` ghi cấu hình site cho user sinh PM và KPI. Bật scheduler và worker sau khi kiểm scope.

```bash
bench --site <staging-site> enable-scheduler
bench doctor
```

Job notification của B07 được nối khi thành viên 2 bàn giao. Cấu hình hiện tại có PM/KPI theo hooks của app.

## 4. Quyền và tài khoản

Tạo user cá nhân, cấp role AIS và grant theo company/customer/site/resource. Cấp role native cần cho chứng từ công việc. Grant trống ở một chiều mở rộng phạm vi chiều đó, vì vậy cần đối chiếu với nhiệm vụ thực tế.

| Vị trí | Role AIS và native nền | Grant cần có |
|---|---|---|
| Khách hàng | AIS Customer Portal, Website User | Service read/operate đúng khách/site. Finance read/operate cho xem và quyết định estimate. Contact Authority Accept/Approve Cost có hiệu lực và hạn mức riêng. |
| KTV | AIS Field Technician; Stock User khi làm vật tư | Service đúng site và WO phân công; Inventory đúng kho; Knowledge read. Gate estimate được kiểm nội bộ cho KTV được giao mà không cấp Finance read toàn cục. |
| Điều phối | AIS Dispatcher | Service và Inventory cần cho lịch/vật tư trong scope. Quyền tạo dự toán cần Finance tương ứng. |
| Kho | AIS Warehouse Keeper; Stock User và role native cần khi nhận | Service cần cho WO, Inventory đúng kho. |
| Mua | AIS Purchasing; Purchase User/Stock User và Accounts User nếu ERPNext mapping cần | Service/Inventory đúng phạm vi. Duyệt PO yêu cầu Service Manager. |
| Kế toán | AIS Billing Accountant; Accounts User | Service, Finance và Inventory cần cho nguồn material/charge; kiểm từng endpoint native. |
| Reviewer | AIS Knowledge Reviewer | Knowledge theo nguồn và Service cần cho hồ sơ lesson gắn WO. |
| User PM/KPI | AIS Dispatcher hoặc AIS Billing Accountant | Các grant riêng theo task; user được bật và không phải Administrator/Guest. |

Đường đọc trực tiếp và list của Stock Entry, Material Request, Purchase Order, Purchase Receipt, Sales Invoice và Payment Entry có nguồn SHD được bổ sung điều kiện scope. Native DocPerm vẫn được áp dụng. Tệp gắn chứng từ SHD/native liên quan phải riêng tư. Những chứng từ native độc lập không mang nguồn SHD tiếp tục dùng chính sách ERPNext đã cấu hình.

Thu hồi tài khoản qua disable User và thu hồi/đổi API secret. Thu hồi grant/authority bằng lệnh revoke có lý do. Bàn giao WO ở Planned/Assigned qua command assign. WO đang làm hoặc đã nghiệm thu cần quy trình review của M03, theo phạm vi trạng thái hiện có. Giữ user và chứng từ cũ để truy actor lịch sử.

## 5. Portal và contract IC-01

Phần mở rộng ERP 11/12/2026 có [plan và contract bổ sung](../delivery/customer-portal/plan.md),
[CP-D01/02](../decisions/customer-portal.md). `/customer` là lối vào, `/shd_portal`
có dashboard, hợp đồng, thiết bị, hóa đơn/công nợ. Native quyền kế toán không
được cấp cho khách; API projection mới không đổi các IC-01 method cũ bên dưới.

- `/shd_portal` yêu cầu đăng nhập user có AIS Customer Portal.
- `portal_queries.list_requests(offset=0, limit=20)` trả envelope 1.0, items và page.
- `portal_queries.intake_catalog()` trả site và thiết bị đang hoạt động đã lọc quyền.
- `portal_queries.get_request(request)` trả cấu trúc IC-01. Bổ sung `estimates[]` để hỗ trợ nhiều work package trong một incident và `can_decide` ở từng estimate, `can_accept` ở từng WO. Trường `estimate` chỉ có giá trị khi đúng một estimate được phép đọc.
- Không có Finance read thì phần estimate ẩn. Quyết định vẫn qua `api.execute` với hash/idempotency key và kiểm lại authority/expiry phía server.
- API command nhận cả object JSON và chuỗi JSON do Desk/form POST truyền lên. JSON sai bị trả validation error. UI giữ nguyên key và payload cho lần gửi lại sau lỗi chưa xác định kết quả.

## 6. AI-1 và cấu hình Amazon Bedrock Converse

Ghép các field của [bedrock.site_config.example.json](../../deploy/bedrock.site_config.example.json) vào `sites/<site>/site_config.json` riêng của Bench. Giữ các field DB và encryption key đang có. Điền các giá trị sau ở phía server và giữ file cấu hình riêng ngoài Git.

| Field | Giá trị cần điền |
|---|---|
| `shd_bedrock_region` | AWS region sử dụng để gọi Bedrock Runtime. |
| `shd_ai_model` | Model ID, inference profile ID hoặc ARN có quyền gọi Converse trong tài khoản/region của bạn. |
| `shd_bedrock_access_key_id` | AWS Access Key ID. |
| `shd_bedrock_secret_access_key` | AWS Secret Access Key đi cùng access key đó. |
| `shd_bedrock_session_token` | Thêm khi dùng temporary credentials. |
| `shd_bedrock_structured_output` | Mặc định `false`. Bật khi model được chọn hỗ trợ JSON Schema qua `outputConfig` của Converse. |

File ví dụ có placeholder để bạn điền trong cấu hình site riêng. Quyền IAM cần cho Converse là `bedrock:InvokeModel` trên tài nguyên model/inference profile liên quan. Model và inference profile cần dùng đúng region và quyền truy cập của tài khoản.

```bash
cd ~/frappe-bench
./env/bin/pip install -e apps/smart_helpdesk
bench --site <site> set-config shd_bedrock_region <region>
bench --site <site> set-config shd_ai_model <model-or-inference-profile-id>
```

Cũng có thể dùng AWS credential chain của Boto3. Khi bỏ các field access key/secret/session token khỏi site config, SDK lấy credentials từ `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN` nếu cần, AWS profile hoặc IAM role của process server. Region có thể lấy từ `AWS_REGION`/`AWS_DEFAULT_REGION`, model từ `BEDROCK_MODEL_ID` khi chưa đặt field site tương ứng. Biến môi trường cần có trong process Bench ở WSL/Linux. Khởi động lại web/worker sau khi cập nhật cấu hình.

Adapter gọi `boto3.Session().client("bedrock-runtime").converse(...)`. Không gửi tools tới model. Output được yêu cầu tuân theo JSON Schema trong system prompt, sau đó kiểm JSON, ID nguồn và quote phía server. Khi bật structured output, schema còn được gửi qua `outputConfig.textFormat` của Converse. Các trường hợp model không hỗ trợ cấu hình, thiếu quyền, hết hạn token, throttling hoặc nội dung bị guardrail chặn được trả thành mã lỗi tường minh, giữ thông tin credentials ở phía server.

API `POST smart_helpdesk.assistant.ask` nhận `equipment_code` và `question` theo giới hạn AI context hiện có. Chỉ KTV được quyền đọc máy mới tới bước model. Mỗi user tối đa 5 lượt mỗi phút lịch, một model call/lượt, socket timeout 30 giây, output token cap 2048 và mỗi mảng output tối đa 8 mục. Văn bản bằng chứng đưa vào model được giới hạn 4.000 ký tự mỗi nguồn và 24.000 ký tự tổng. Khi nguồn bị cắt hoặc danh sách chưa đầy đủ, kết quả có nhãn Partial và ghi giới hạn.

Kết quả gồm `run_id`, `status` Completed/Partial/Failed, `error_code`, `answer` với claims/missing/conflicts, sources, duration_ms và token_count. Từng claim có source_id và quote phải xuất hiện nguyên văn trong nguồn. Trước khi trả, runtime đọc lại context sau khi kết thúc read snapshot cũ. Nếu nguồn/revision/quyền thay đổi, bỏ câu trả lời và trả lỗi tường minh.

SHD AI Run giữ actor, scope, model, prompt version, question hash, token, thời lượng, mã lỗi và tham chiếu nguồn. Log giữ provenance, không lưu API key, toàn bộ câu hỏi hoặc toàn bộ câu trả lời. User đọc log riêng theo grant Knowledge và actor; Service Manager xem log trong scope được giao.

Kiểm ID/quote là kiểm chứng cơ học về xuất xứ. Độ đúng của suy luận kỹ thuật còn cần bộ gold và review chuyên gia với corpus M09. Workflow hiện tại là tra cứu một lượt model có giới hạn và finalization; durable resume, RAG vector/OCR, HITL ghi draft thuộc các task nâng cấp đã phân công.

Triển khai dựa trên tài liệu [Converse của Boto3](https://docs.aws.amazon.com/boto3/latest/reference/services/bedrock-runtime/client/converse.html), [AWS credential chain](https://docs.aws.amazon.com/boto3/latest/guide/credentials.html) và [quyền gọi inference](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-prereq.html).

## 7. Kiểm thử và phục hồi

```bash
# Từ thư mục repo trên WSL/Linux
python3 scripts/tests/run_bench_checks.py --site shd-test.owner-final.localhost

# Model thật, cần cấu hình AWS credentials, region và model trước
cd ~/frappe-bench
bench --site shd-test.owner-final.localhost execute smart_helpdesk.tests.owner_live.run
```

Runner dùng model giả lập cho hồi quy deterministic, gồm nguồn giả/thu hồi trong lúc chờ model và test adapter bằng botocore Stubber. Báo cáo ghi rõ `live_model_included=false`. Lượt Bedrock thật tạo báo cáo riêng ở `output/owner-live-validation.json`, với scope `real_bedrock_converse_us42`. Những báo cáo model cũ có scope khác là bằng chứng lịch sử của provider trước đó.

```bash
# Từ thư mục repo; target phải là site mới, tên khác source
python3 scripts/tests/verify_bench_restore.py \
  --source shd-test.owner.localhost --target shd-test.restore-owner.localhost
```

Script phục hồi chỉ chấp nhận hai site thử khác nhau và từ chối target đã tồn tại. Nó tạo probe file tổng hợp, backup DB/public/private/config vào thư mục tạm quyền 0700, restore sang target mới, phục hồi encryption key/cấu hình dịch vụ, migrate rồi so manifest. Manifest đối chiếu counts, liên kết chính, nội dung private files, tập Request nhìn thấy của ba persona và khả năng giải mã credential. Nên chạy khi site thử không có lượt ghi khác để hai manifest so cùng trạng thái.

Kết quả nằm ở `output/owner-restore-validation.json`. Site restore và thư mục backup được giữ để kiểm tra. Thư mục backup chứa dữ liệu và khóa cấu hình cần bảo vệ. Dọn các bản thử theo lịch lưu trữ của nhóm sau khi nghiệm thu.

Workflow `.github/workflows/bench-checks.yml` cần self-hosted runner Linux với label `shd-bench`, Bench riêng đã có Frappe/ERPNext, biến `SHD_BENCH_DIR` nếu dùng đường dẫn khác và secret `SHD_DB_ROOT_PASSWORD`. Job liên kết app tới checkout hiện tại, chạy nối tiếp bằng concurrency group và lưu report. Workflow chưa được chạy trên GitHub vì chưa có runner được đăng ký trong phạm vi kiểm tra hiện tại.

## 8. Trạng thái bằng chứng

- Lượt hồi quy sau khi chuyển sang Bedrock đạt 10/10 nhóm, exit 0, trên site trắng `shd-test.bedrock.localhost`. Phần AWS adapter dùng Stubber và báo `live_aws=false`; lượt gọi Bedrock thật chờ credentials/region/model của người triển khai.
- Browser đã kiểm user khách A gửi yêu cầu, duyệt 120 VND, nghiệm thu và user B bị chặn khi truy ID A. Các bước điều phối/khôi phục ở giữa dùng helper Bench theo đúng user vai trò.
- Giao diện KTV đã xem ở kích thước điện thoại 390 × 844. Lượt gọi Bedrock thật và đánh giá câu trả lời cần thực hiện sau khi người triển khai điền credentials/region/model.
- Adapter Bedrock đạt 7/7 test với request Converse được botocore kiểm tra, ARN/inference profile, credential chain/session token, structured output, lỗi IAM/throttling và JSON sai. Các test này không gọi AWS live.
- IC-01 trả dữ liệu live khớp JSON Schema trong `contracts/IC-01`.
- Restore ở site `shd-test.restore-owner.localhost` đạt manifest/file/link/credential checks. Đây là bằng chứng phục hồi local trên dữ liệu tổng hợp.
- Các screenshot và báo cáo kiểm thử bổ sung nằm dưới `output/`, được Git ignore. Report runner chuẩn nằm ở `data/business_validation.json`.
- Tài liệu/bảng contract của các thành viên 2/3 tiếp tục dùng làm đầu vào mốc tích hợp A07.
