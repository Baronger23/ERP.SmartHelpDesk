# Chạy Bench và demo AI v3 bằng giao diện

Ngày bàn giao: 01/12/2026. Site local: **shd.localhost**. Hướng dẫn dành cho bản đang có trên máy Windows/WSL; không tạo lại site hoặc chạy setup wizard lần nữa.

## 1. Mở chương trình

Trong PowerShell:

```powershell
wsl -d Ubuntu
```

Trong Ubuntu:

```bash
cd /home/frappe/frappe-bench
sudo service mariadb start
bench start
```

Giữ cửa sổ này mở. Khi web lắng nghe cổng 8000, vào http://shd.localhost:8000/login. Nếu chương trình đã chạy, mở trình duyệt luôn; không chạy thêm một Bench trên cùng cổng. Ctrl+C trong cửa sổ đang chạy để dừng.

| Đường dẫn | Người dùng | Mục đích |
| --- | --- | --- |
| `/desk/smart-helpdesk` | Administrator / nhân viên có quyền Desk | Quản trị, hồ sơ và 10 module |
| `/shd_work` | KTV | Công việc được giao, visit, giờ công, tiêu hao, phục hồi |
| `/shd_agent` | Nhân viên theo vai trò | Tám nghiệp vụ AI, tiến độ, nguồn, đề nghị/duyệt/nháp |
| `/shd_knowledge` | KTV đọc; quản lý/reviewer quản lý nguồn | Upload, xem đoạn/trang, công bố, thu hồi |
| `/shd_portal` | Khách hàng | Yêu cầu, duyệt chi phí, nghiệm thu đúng khách/site |
| `/shd_assistant` | KTV | US-42 cũ; demo kiến trúc v3 dùng `/shd_agent` |

Đây là **ứng dụng web nghiệp vụ trên Frappe**, dùng ERPNext trong cùng site. Bench chạy các dịch vụ; site giữ DB/cấu hình/tệp riêng. Không cần app điện thoại riêng để demo.

## 2. Tài khoản demo

AI dùng tài khoản nhân viên có tên, không dùng Administrator để đóng vai người thực hiện/duyệt. Lấy username và mật khẩu trong tệp riêng của site:

```powershell
notepad "\\wsl.localhost\Ubuntu\home\frappe\frappe-bench\sites\shd.localhost\private\files\demo_logins.md"
```

Không đưa tệp mật khẩu vào Git/slide. Bộ chuẩn bị AI không đổi mật khẩu Administrator, cấu hình AWS hoặc doanh nghiệp mặc định của bạn. Demo hai vai trò bằng Edge thường cho KTV và cửa sổ InPrivate/trình duyệt khác cho quản lý; hai tab cùng cửa sổ thường dùng chung phiên đăng nhập.

Dữ liệu hai ca AI:

```bash
cat sites/shd.localhost/private/files/agent_demo.json
```

Tệp chỉ chứa ID nghiệp vụ: `material_case` là ca vật tư; `procurement_case` là ca mua hàng. Dùng ID đối chiếu lựa chọn UI.

## 3. Demo đầu tiên: KTV tra SOP và lịch sử

1. Đăng nhập KTV theo tệp mật khẩu. Mở http://shd.localhost:8000/shd_work để thấy công việc được giao.
2. Mở **Trợ lý nghiệp vụ**, chọn **US-42 · Tra SOP và lịch sử máy**.
3. Chọn `DEMO-AIR-001`. Nhập: “Máy có lịch sử rung bất thường. SOP đã duyệt và các ca trước ghi nhận gì? Còn cần kiểm tra điều gì?”.
4. Bấm **Phân tích**. Theo dõi xác định thiết bị → lịch sử → tri thức → tổng hợp.
5. Đọc câu trả lời và **Cần xác minh**. Bấm nguồn tri thức để mở đúng phiên bản/trang; nguồn ERP mở hồ sơ theo quyền.

`PARTIAL` là có kết quả nhưng vẫn thiếu thông tin hoặc dữ liệu đưa vào model có giới hạn. Đây không phải lỗi Bench. `BLOCKED`/`FAILED` có lý do riêng và không được xem là hoàn tất.

Để trình bày từng bước, bấm **Tạo kế hoạch để chạy từng bước**, sau đó **Chạy bước tiếp**. Scheduler không tự chạy kế hoạch manual.

## 4. Demo vật tư → quản lý duyệt → nháp

1. KTV chọn **US-44**, công việc “DEMO - AI - Kiểm tra và chuẩn bị vật tư”.
2. Chọn `DEMO-FILTER-001`, kho `DEMO Kho chính - SDM`, lượng `1`; nhập mục tiêu kiểm tra tương thích/tồn và chuẩn bị vật tư.
3. Tích **Chuẩn bị đề nghị để người có quyền duyệt trước khi lưu nháp** rồi **Phân tích**.
4. Hệ thống đọc WO, quyền lợi, lịch sử, tri thức, tương thích, tồn và nguồn cung. Đủ điều kiện thì **WAITING_APPROVAL**; chưa reservation/xuất kho.
5. Trong cửa sổ quản lý, mở `/shd_agent`, chọn lượt US-44 của KTV trong lịch sử. Đọc payload/nguồn/hạn duyệt, tích xác nhận, điền lý do rồi **Duyệt đề nghị**.
6. Quay lại KTV: **Tải lại tiến độ** / **Tiếp tục sau phê duyệt** nếu cần. Scheduler cũng tiếp tục lượt queued đã được duyệt.
7. UI hiện **Đã lưu chứng từ nháp**. Bấm mở **SHD Agent Draft**. Nhân viên thực hiện tiếp qua nghiệp vụ M05; AI chưa giữ hàng/tiêu hao.

Hết hạn hoặc nguồn/quyền/phiên bản đổi thì cần phân tích lại. Tiếp tục cùng lượt không tạo thêm nháp. Người đề nghị không tự duyệt.

## 5. Demo mua phần thiếu bằng chứng từ ERPNext

Mua hàng chọn **US-45**, công việc “DEMO - AI - Mua phần thiếu theo demand”, `DEMO-BEARING-001`, cùng kho, lượng Demand `20`, tích đề nghị. Trên máy hiện tại đã chuẩn bị riêng **“lượt demo mới”**, WO `48e0csctmv`, Demand `48hkdbh5pt`, chưa có MR; chọn ca này để tự diễn lần đầu. ID mới nhất luôn ở `agent_demo.json`. Phải có đúng một Demand đang mở khớp WO/vật tư/kho/lượng. Hệ thống trừ tồn khả dụng và PO còn mở để tính mua ròng.

Quản lý duyệt như mục 4. Kết quả là **Material Request native ở docstatus=0**, liên kết Demand; không tự submit/tạo PO. Số mua không mặc định là 20: xem payload đã duyệt.

Ca này tạo MR một lần. Nếu đã có MR từ nghiệm thu/demo trước, `EXISTING_MATERIAL_REQUEST_REVIEW_REQUIRED` là chặn mua trùng đúng thiết kế. Dùng M06 tạo Demand mới cho WO khác để diễn lại; không xóa chứng từ cũ. US-44 có thể chạy lại mà không xuất kho.

## 6. Tám nghiệp vụ AI

| Story | Vai trò | Dữ liệu chọn | Kết quả / ranh giới |
| --- | --- | --- | --- |
| US-41 | Điều phối | Request | Gợi ý phân loại; tùy chọn nháp triage có duyệt, không tự triage |
| US-42 | KTV | Mã máy | SOP + lịch sử + dẫn nguồn; chỉ đọc |
| US-43 | Điều phối | WO, kỹ năng, giờ | KTV đủ kỹ năng/rảnh; tùy chọn nháp điều phối, không tự assign |
| US-44 | KTV/thủ kho | WO, vật tư, kho, lượng | Tương thích/tồn/nguồn cung; tùy chọn nháp phân bổ, không reserve/consume |
| US-45 | Mua hàng | WO, vật tư, kho, lượng Demand | Thiếu ròng và MR native nháp sau duyệt |
| US-46 | Điều phối | Kỳ PM | Findings/lịch sử/tri thức; tùy chọn nháp follow-up, không tự mở ca/đóng finding |
| US-47 | Kế toán | WO có chi phí | Giải thích snapshot hợp đồng, charge/dự toán/hóa đơn; chỉ đọc |
| US-48 | Kế toán/quản lý | KPI snapshot | Phân tích kỳ chụp, không tự sửa ngưỡng/công thức |

Service Manager xem theo grant. UI chỉ hiện dữ liệu/vai trò được cấp; prompt không cấp quyền. Quản lý khởi tạo đề nghị của mình cần quản lý khác duyệt.

## 7. Demo RAG: upload → xem trang → công bố → thu hồi

1. Đăng nhập reviewer/quản lý, mở `/shd_knowledge`.
2. Tạo nguồn đúng customer/site, model `DEMO-AIR-15`, phiên bản/tham chiếu/hiệu lực; tải PDF/TXT/MD private, tối đa 10 MiB.
3. Chờ **Staging → Ready**. PDF có chữ trích layout; trang ảnh OCR bằng Tesseract `vie+eng`.
4. **Kiểm tra đoạn và số trang**, đọc số/đơn vị/bảng trước **Công bố phiên bản đã kiểm tra**.
5. Chỉ generation **Active** của nguồn Published còn hiệu lực vào retrieval. KTV cùng scope đọc và hỏi US-42.
6. **Thu hồi tài liệu** có lý do: truy vấn mới loại nguồn theo DB dù vector chưa dọn. Câu trả lời cũ được ẩn nếu nguồn/quyền không còn hợp lệ.

`Quarantined` cần kiểm lý do/tệp, không công bố. Worker ngắt ở Staging có nút thử lại; Redis lock ngăn hai worker cùng dựng generation, chunk key ổn định giúp tiếp tục phần đã có.

Nguồn demo là giả lập, không thay manual thật. Để kiểm mâu thuẫn thông số xác định, reviewer khai báo `facts` chuẩn hóa key/value/unit qua API; chưa có trích facts kỹ thuật tự động đã được chuyên gia nghiệm thu.

## 8. Kiến trúc hiện thực

```mermaid
flowchart TB
  U[Trình duyệt theo vai trò] --> W[Frappe web: agent / work / knowledge]
  W --> G[Danh tính + grant + schema + scope]
  G --> R[Single orchestrator: plan + budget]
  R --> DB[(MariaDB: Run / Step / Checkpoint / Approval / Receipt)]
  R --> Q[Redis queue + worker + scheduler]
  R --> T[12 ERP reads + 3 control tools]
  T --> ERP[M01–M10 + ERPNext]
  R --> K[M09: private source / version / Active generation]
  K --> H[BM25 + vector cosine + RRF]
  K --> E[Amazon Titan Embeddings v2]
  R --> L[Bedrock Converse / Nova Lite]
  R --> A[Đề nghị → quản lý duyệt hash/version/expiry]
  A --> D[Nháp + receipt chống ghi trùng]
```

Baseline một orchestrator, workflow cố định theo story, chạy tuần tự. Model tổng hợp bằng chứng; server kiểm quyền và ghi. Không có planner tự viết SQL/shell/tool mới.

Embedding thật, vector/chunk lưu MariaDB; lọc quyền/trạng thái trước lexical/vector. Chưa có ANN riêng: 40 trang/tệp, 64 chunk/generation, tối đa 500 chunk ứng viên/truy vấn. Cần benchmark/nâng index khi corpus tăng. Chưa có corpus vàng được chuyên gia bảo trì chấm để cam kết độ chính xác ngoài demo.

Giới hạn: 12 bước, 16 tool attempts, 6 model turns, 12.000 token cộng dồn, 90 giây active, 3 resumes; approval 24 giờ. Timeout không thành tồn bằng 0. Lease/CAS/checkpoint/receipt phục hồi worker và chống lặp tác động; chờ quản lý không giữ model process.

## 9. Bedrock và phụ thuộc

Config ở `sites/shd.localhost/site_config.json`. Region `us-east-1`, Converse `amazon.nova-lite-v1:0`, embedding `amazon.titan-embed-text-v2:0`; hai model dùng cùng credentials site. Không đưa khóa vào frontend/Git hoặc gửi cả site_config khi chẩn đoán.

Máy hiện tại đã cài thư viện app/PDF/OCR. Máy mới cần:

```bash
cd /home/frappe/frappe-bench
./env/bin/pip install -e apps/smart_helpdesk
sudo apt-get install poppler-utils tesseract-ocr tesseract-ocr-vie
bench --site shd.localhost migrate
```

Sau cập nhật Python/config, dừng và chạy lại Bench. Production cần process manager, proxy/HTTPS, backup, worker/scheduler theo `deploy/`; `bench start` dành phát triển/demo.

## 10. Nghiệm thu lại

Trong Ubuntu, tại repo:

```bash
python3 scripts/tests/run_bench_checks.py --site shd-test.agent.localhost --port 8001
```

Lệnh dựng **site thử từ trắng**; không truyền site thật. Kết quả ở `data/business_validation.json`. AI protocol dùng model/vector giả lập để tiêm lỗi và kiểm ERP thật; tách với nghiệm thu AWS.

Trong PowerShell tại repo khi main Bench đang chạy:

```powershell
node scripts/tests/check_agent_ui.cjs
```

Browser dùng Edge theo nhiều phiên vai trò, gọi Nova/Titan thật, kiểm tám story, phê duyệt/nháp, công việc KTV và upload PDF/OCR. Cần Node `playwright`. Tạo fixture PDF khi chưa có: trong Ubuntu, tại repo chạy `/home/frappe/frappe-bench/env/bin/python scripts/tests/create_agent_pdf_fixtures.py`. Kết quả/ảnh ở `output/playwright/agent-v3/` bị Git ignore.

Bằng chứng và giới hạn xem [ai_v3_progress.md](ai_v3_progress.md).
