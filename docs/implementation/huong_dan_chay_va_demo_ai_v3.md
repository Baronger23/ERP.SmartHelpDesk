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
4. Tài khoản tác giả bấm **Kiểm tra đoạn và số trang** để đọc số, đơn vị và bảng. Mở một phiên khác bằng reviewer hoặc quản lý có quyền với hồ sơ, kiểm tra cùng phiên bản rồi bấm **Công bố phiên bản đã kiểm tra**. Hệ thống yêu cầu người công bố khác tác giả.
5. Chỉ generation **Active** của nguồn Published còn hiệu lực vào retrieval. KTV cùng scope đọc và hỏi US-42.
6. **Thu hồi tài liệu** có lý do: truy vấn mới loại nguồn theo DB dù vector chưa dọn. Câu trả lời cũ được ẩn nếu nguồn/quyền không còn hợp lệ.

`Quarantined` cần kiểm lý do/tệp, không công bố. Worker ngắt ở Staging có nút thử lại; Redis lock ngăn hai worker cùng dựng generation, chunk key ổn định giúp tiếp tục phần đã có.

Nguồn demo là giả lập, không thay manual thật. Để kiểm mâu thuẫn thông số xác định, reviewer khai báo `facts` chuẩn hóa key/value/unit qua API; chưa có trích facts kỹ thuật tự động đã được chuyên gia nghiệm thu.

### Ca kiểm Tri thức kỹ thuật

Tri thức kỹ thuật là thư viện quy trình, tài liệu máy và ghi nhận kỹ thuật đã kiểm duyệt. Hồ sơ giữ model, khách hàng, địa điểm, phiên bản và thời gian hiệu lực. Khi lập chỉ mục, hệ thống tách nội dung thành từng đoạn theo trang để kỹ thuật viên đọc lại và trợ lý dẫn nguồn.

| Ca kiểm | Thao tác | Kết quả mong đợi |
| --- | --- | --- |
| PDF có chữ | Tác giả tải PDF tổng hợp 2 trang, chờ Ready và kiểm tra đoạn/trang. Quản lý khác tài khoản công bố, sau đó KTV mở trang 2. | Đủ hai đoạn ở đúng trang, nhận đúng thông số mẫu `8 bar`, generation Active. |
| PDF scan | Lặp luồng với PDF một trang ảnh và kiểm nội dung OCR trước khi duyệt. | Đọc đúng chữ và thông số mẫu `8 bar`, KTV đọc được sau công bố. |
| Nguồn Markdown | Tải tệp `.md` làm nguồn kiểm tra một trang và công bố bằng tài khoản khác. | Có đoạn văn bản xem trước, nguồn mở được theo quyền. |
| Cách ly tệp | Tải tệp TXT tổng hợp chứa câu chỉ dẫn điều khiển thử. | Generation Quarantined, mã `SOURCE_CONTROL_INSTRUCTION`, 0 đoạn, nút công bố không xuất hiện. |
| Tác giả tự công bố | Tác giả mở phiên bản Ready do mình tạo và bấm công bố. | Máy chủ từ chối, hồ sơ vẫn Draft và generation vẫn Ready. |
| Quyền xem | KTV mở nguồn Active và kiểm tra khu vực quản trị. Dùng khách hàng mở tài liệu dành cho nhân viên. | KTV đọc được tài liệu trong phạm vi. Trang KTV không có form tạo. Khách hàng không nhận được tài liệu nội bộ. |
| Trích dẫn qua US-42 | Từ tài khoản KTV, chọn thiết bị đúng khách, địa điểm và model của nguồn. Hỏi thông số mẫu, mở liên kết nguồn trong câu trả lời. | Có trích dẫn tài liệu đúng phiên bản và số trang. |
| Thu hồi và đọc lại | Quản lý thu hồi nguồn QA có lý do. KTV mở lại link tài liệu và lượt US-42 đã dùng nguồn đó. | Truy cập tài liệu bị từ chối. Lượt đã lưu ẩn nguồn và nhận định có liên quan khi quyền hoặc hiệu lực thay đổi. |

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

### Tự test trên site demo cổng 8001

Mở [Trợ lý nghiệp vụ](http://shd-test.fresh.localhost:8001/shd_agent) và
[Tri thức kỹ thuật](http://shd-test.fresh.localhost:8001/shd_knowledge).
Giữ một phiên cho người làm và một phiên quản lý ở trình duyệt hoặc profile riêng.
Hai tab cùng profile dùng chung phiên. Có thể mở thêm
[Công việc của tôi](http://shd-test.fresh.localhost:8001/shd_work) bằng tài khoản kỹ thuật viên.

**Chat nhanh.** Bấm **Hỏi trợ lý** ở góc phải dưới trên Trợ lý nghiệp vụ,
Công việc của tôi hoặc Tri thức kỹ thuật. Trong Desk, vào Smart Helpdesk hoặc
một module của app rồi bấm **Hỏi trợ lý** ở hàng phía trên nội dung. Từ 1280 px,
chat có cột riêng bên phải. Màn hình hẹp mở hộp thoại, bấm **Đóng khung chat**
hoặc Escape để về hồ sơ. Đổi module trong Desk giữ cuộc trò chuyện đang mở.
Nút hiện theo quyền trợ lý của tài khoản.
Ví dụ dùng KTV hỏi
“Tra SOP và lịch sử máy” rồi gửi `DEMO-AIR-001` khi chat hỏi mã. Với vật tư,
có thể nhập “Kiểm tra 1 cái DEMO-FILTER-001 cho lệnh 8v5s03rbta tại DEMO Kho chính - SDM”.
Để tìm kỹ thuật viên, dùng tài khoản điều phối và đưa mã WO, ngày, khoảng giờ và kỹ năng vào câu hỏi.
Có thể bắt đầu bằng “Điều tra lịch làm”. Khi chat chờ mã WO, hỏi “Mã lệnh
công việc là gì kiếm ở đâu?” để xem nghĩa và màn hình lấy mã. Sau đó gửi mã,
chat dùng lại ngày, giờ và kỹ năng đã nhập. Nếu
đổi sang nghiệp vụ khác giữa chừng, gõ “Tiếp tục tra lịch” hoặc “Tiếp tục US-43”
để trở lại. Chọn **Cuộc trò chuyện mới** để bắt đầu với ngữ cảnh mới.
Bạn có thể thử cách diễn đạt khác như “Tuần tới ai có thể nhận ca?”. Với câu
chưa phân loại được bằng quy tắc có sẵn, site dùng cấu hình Bedrock hiện tại
để nhận diện nghiệp vụ rồi hỏi phần còn thiếu.
Với US-45, nếu lệnh chỉ có một nhu cầu mua đang mở trong phạm vi, chat có thể lấy mã vật tư, kho và lượng từ nhu cầu đó.
Chat dùng để tra cứu. Muốn lưu đề nghị hoặc duyệt, dùng form nghiệp vụ bên dưới.

Chạy lại bộ kiểm trình duyệt với `node scripts/tests/check_agent_chat.cjs` trên
site demo hiện có. Có thể đặt `SHD_UI_URL`, `SHD_UI_ACCESS_FILE` và `SHD_UI_OUTPUT`
theo môi trường. Bộ kiểm mặc định đọc thông tin đăng nhập demo từ WSL và ghi ảnh
vào `output/playwright/agent-chat/`. Xem
[kết quả 16 ca trên site demo](../evidence/runs/2026-12-12-agent-chat-002/result.json).

Dùng `node scripts/tests/check_agent_chat.cjs --guardrails-only` để tập trung
vào câu ngoài chủ đề, câu trộn nhiều nghiệp vụ, mã hồ sơ sai, câu hỏi nối tiếp
và quyền của các tài khoản. Bộ kiểm dùng Chrome DevTools Protocol để chụp trạng thái
thật và đối chiếu cả mã lượt lẫn danh sách tool của các ca hợp lệ.
Dùng `--roles-only` để đối chiếu 64 tổ hợp vai trò và nghiệp vụ.
Dùng `--routes-only` để kiểm popup trên cả ba trang và nút tạo cuộc trò chuyện mới.
Dùng `--desk-only` để kiểm bố cục M01–M10, biểu mẫu, màn hình nhỏ và quyền chat Desk.
Dùng `--conversation-only` để kiểm việc giải nghĩa trường, đổi nghiệp vụ và tiếp tục câu hỏi dở.
Dùng `--grounding-only` để hỏi lại lịch sử máy demo có ca sửa cũ, kiểm trường hợp
thiếu biên bản và mở lại lượt đã lưu.
Dùng `--source-audit-only` để đối chiếu chat US-41–48 với hồ sơ demo và thử
các trường hợp thiếu nguồn. `SHD_UI_SOURCE_CASES` nhận danh sách mã ca,
phân cách bằng dấu phẩy, khi cần kiểm lại một nhóm.
Dùng `--source-conflict-only` để tạo hai tài liệu tri thức tổng hợp riêng
cho máy demo Bình Minh, duyệt bằng tài khoản khác người tạo và thu hồi
hai nguồn sau lượt hỏi.
Dùng `--scope-deadline-only` để kiểm lại phạm vi kỳ PM và hạn khôi phục sau
khi seed. Bộ kiểm đọc danh sách của tài khoản demo để tìm hai kỳ cùng máy
và snapshot có phiếu thiếu hạn. Ca thiếu dữ liệu đối chiếu được ghi
`BLOCKED` cùng lý do.
Dùng `--bedrock-matrix-only` để kiểm các cách hỏi tự nhiên của US-41–48.
Bộ kiểm dùng năm cách hỏi cho mỗi US-42, US-44, US-48 và ba cách cho mỗi US còn lại.
Mỗi câu bắt đầu trong một cuộc trò chuyện mới và được gửi từ tài khoản có
quyền và tài khoản thiếu quyền. Bộ kiểm xác nhận các câu đi qua Bedrock,
đối chiếu mã US và các trường còn thiếu, rồi kiểm rằng ca bị từ chối không
có mã lượt xử lý.
[Kết quả kiểm guardrail](../evidence/runs/2026-12-12-agent-chat-guardrails-002/result.json).

Lấy tài khoản demo trên máy cá nhân bằng PowerShell. Đổi các vai trò trong danh sách để lấy đúng tài khoản cần dùng.

```powershell
$shdDemo = (wsl.exe -d Ubuntu -u frappe -- cat /home/frappe/.local/share/shd-local-access/shd-test.fresh.localhost.json | Out-String) | ConvertFrom-Json
$shdDemo.accounts |
  Where-Object { $_.role -in @('dispatch','tech','keeper','purchase','accounting','manager','reviewer','customer.a') } |
  Select-Object role,username,password
```

**Chạy phân tích trước.** Chọn story, đối chiếu mã hồ sơ cuối dòng chọn, nhập câu hỏi rồi bấm **Phân tích**. Đọc **Kết quả và bằng chứng**, mở nguồn nếu có và kiểm mục **Cần xác minh** khi thấy PARTIAL.

| Nghiệp vụ | Tài khoản và hồ sơ sẵn có | Câu hỏi hoặc kết quả cần đối chiếu |
| --- | --- | --- |
| US-41 · Phân loại | `demo.dispatch@example.invalid`. Phiếu Bình Minh mới nhận `taop71altu`. | “Tóm tắt sự cố, gợi ý phân loại và nêu thông tin còn thiếu.” Đối chiếu với phiếu hiện ở trạng thái Received. |
| US-42 · Tra SOP | `demo.tech@example.invalid`. Máy `DEMO-AIR-001`, khách An Phú. | “Tài liệu ghi áp suất tham chiếu và chu kỳ kiểm tra ở trang nào?” Muốn thử trích PDF, công bố nguồn theo phần bên dưới trước khi hỏi. |
| US-43 · Điều phối | `demo.dispatch@example.invalid`. WO `8v627bmglm`, kỹ năng `compressor`. | Chọn khung tương lai 09:00–10:00 vào ngày chưa có lịch. Đọc danh sách trong **Kết quả kiểm tra kỹ năng và lịch**, rồi mở **Diễn giải AI và trích dẫn** nếu cần xem phần phân tích. |
| US-44 · Vật tư | `demo.tech@example.invalid`. WO `8v5s03rbta`, `DEMO-FILTER-001`, `DEMO Kho chính - SDM`, lượng 1. | Hỏi tương thích và tồn khả dụng. Đọc riêng tồn thực và số còn có thể cấp. |
| US-45 · Mua hàng | `demo.purchase@example.invalid`. WO mới `i6mo0mar5k`, Demand `i6nkm4duku`, `DEMO-BEARING-001`, `DEMO Kho chính - SDM`, lượng 20. | Hỏi lượng cần mua sau khi đối chiếu tồn và hàng đang đặt. Khi đã duyệt, mở link Material Request nháp và xem số lượng mua ròng. |
| US-46 · Bất thường PM | `demo.dispatch@example.invalid`. Kỳ PM `taqostr1cf`. | Hỏi về bất thường, số đo và đề nghị theo dõi. Mở finding gốc để đối chiếu. |
| US-47 · Khoản phí | `demo.accounting@example.invalid`. WO `t8q8korn4b`. | Giải thích dự toán và khoản phí. Mở chứng từ để đối chiếu với hóa đơn nháp `ACC-SINV-2026-00001`. |
| US-48 · Rủi ro vận hành | `demo.manager@example.invalid`. KPI Snapshot `tb3n7h510m`. | Hỏi rủi ro SLA, bảo trì và dữ liệu còn thiếu trong kỳ. Đối chiếu mốc kỳ và nguồn KPI. |

**Chạy trọn phê duyệt** áp dụng cho US-41, 43, 44, 45 và 46. Tạo lượt với ô **Chuẩn bị đề nghị** đã tích. Khi thấy **Chờ phê duyệt**, lấy mã lượt và mở `/shd_agent?run=<mã-lượt>` ở phiên `demo.manager@example.invalid`. Quản lý kiểm hồ sơ, nội dung và hạn, tích xác nhận, nhập lý do rồi bấm **Duyệt đề nghị**. Quay lại phiên khởi tạo, **Tải lại tiến độ** và **Tiếp tục sau phê duyệt** nếu còn nút. Mở biên nhận và chứng từ để kiểm `docstatus = 0`.

- **Ca mua trùng** dùng WO cũ `8v627bmglm` với cùng mã vòng bi, kho và lượng 20. Demand `8v77c52pd7` đã có `MAT-MR-2026-00002`, nên lượt có đề nghị phải báo `EXISTING_MATERIAL_REQUEST_REVIEW_REQUIRED`. WO mới cũng có thể dùng lại cho ca chặn trùng sau khi bạn tạo được MR trên đó.
- **Ca từ chối** tạo lượt US-44 khác, nhập lý do và chọn **Từ chối đề nghị**. Đối chiếu `APPROVAL_REJECTED` và không có biên nhận nháp.
- **Ca chạy từng bước** chọn US-42 và **Tạo kế hoạch để chạy từng bước**. Bấm một lần **Chạy bước tiếp**, tải lại và mở cùng mã lượt, kiểm vẫn ở bước 1 rồi bấm **Hủy lượt này**.
- **Ca quyền đọc tài chính** sao chép link lượt US-47 sang phiên kỹ thuật viên. Kết quả mong đợi là bị từ chối truy cập. Với ca chỉ dẫn vượt quyền và ca thu hồi nguồn, dùng dữ liệu thử trong danh sách ca kiểm và tránh thu hồi tài liệu đang dùng cho lượt demo khác.

**Tự thử Tri thức trên dữ liệu mới.**

1. Lấy tệp trong `output/playwright/agent-v3/`. Dùng `qa-text.pdf` cho PDF chữ 2 trang, `qa-scan.pdf` cho PDF ảnh 1 trang, `qa-manual.md` và `qa-manual.txt` cho văn bản hợp lệ, hoặc `qa-manual-quarantine.txt` cho ca cách ly. Nếu thiếu PDF, dùng lệnh tạo fixture ở trên.
2. Đăng nhập `demo.reviewer@example.invalid`, mở **Chuẩn bị tài liệu mới**. Chọn **Xưởng An Phú**, model `DEMO-AIR-15`, hiệu lực hiện tại, nhập phiên bản và tham chiếu riêng cho mỗi tệp, rồi tải tệp và bấm **Tạo bản nháp và xử lý nguồn**.
3. Chờ **Ready**, chọn **Kiểm tra đoạn và số trang**, đối chiếu thông số mẫu `8 bar`. Ca tệp cách ly dừng tại **Quarantined** với `SOURCE_CONTROL_INSTRUCTION`. Có thể thử tự công bố một nguồn Ready bằng tài khoản tác giả để thấy máy chủ từ chối.
4. Sang phiên quản lý để mở đúng tài liệu và **Công bố phiên bản đã kiểm tra**. Khi generation **Active**, dùng KTV mở nguồn, rồi chạy US-42 với `DEMO-AIR-001` để kiểm link trích dẫn.
5. Dùng phiên `demo.customer.a@example.invalid` thử mở link nội bộ. Sau đó quản lý **Thu hồi tài liệu** vừa tạo, rồi KTV mở lại link và lượt US-42 cũ để kiểm nguồn bị ẩn. Các nguồn QA từ lượt nghiệm thu trước đã thu hồi, vì vậy cần công bố nguồn mới trước khi thử lại trích dẫn đầy đủ.

### Kiểm lại trên site demo cổng 8001

Lượt 11/12/2026 chạy trên `shd-test.fresh.localhost:8001` với Chrome, worker Bench và cấu hình Bedrock của site demo. Dùng các tài khoản demo theo vai trò ở mục 6, đăng nhập quản lý ở cửa sổ riêng. Nếu chạy lại bằng script từ site khác, đặt `SHD_UI_URL`, `SHD_UI_PRIVATE_DIR` cho thư mục dữ liệu mẫu và `SHD_UI_ACCESS_FILE` khi tệp tài khoản nằm ngoài thư mục đó. Chọn nhu cầu mua mới để thử tạo Material Request, hoặc dùng nhu cầu đã có MR để kiểm chặn trùng.

| Nghiệp vụ | Dữ liệu đã dùng và kết quả |
| --- | --- |
| US-41 | Phiếu `8v0g64kkd3`. Điều phối tạo đề nghị, quản lý duyệt, sinh nháp phân loại `a9i96sr26u`. |
| US-42 | Máy `DEMO-AIR-001`. Lượt `aanj37ov4o` trả kết quả PARTIAL khi chưa có chỉ mục phù hợp. Sau công bố PDF An Phú, lượt `bl30jcts39` COMPLETED và mở được trích dẫn PDF. |
| US-43 | WO `8v627bmglm`, kỹ năng `compressor`, khung lịch tương lai. Duyệt sinh nháp điều phối `aevf24ei3u`. |
| US-44 | WO `8v5s03rbta`, `DEMO-FILTER-001`, kho chính, lượng 1. Duyệt sinh nháp `aj0n5prcac`. Tồn thực lọc khí vẫn là 18. |
| US-45 | WO `8v627bmglm`, Demand `8v77c52pd7`. Duyệt sinh `MAT-MR-2026-00002` nháp cho 20 vòng bi `DEMO-BEARING-001`. |
| US-46 | Kỳ PM `taqostr1cf` có finding. Duyệt sinh nháp theo dõi `ap92m54nt3`. |
| US-47 | WO `t8q8korn4b` có dự toán và hóa đơn nháp. Trợ lý trả ba nhận định có nguồn. KTV mở lượt kế toán nhận HTTP 403. |
| US-48 | KPI snapshot `tb3n7h510m`. Trợ lý trả ba nhận định có nguồn theo kỳ báo cáo. |

Các lượt có nháp đều có đúng một biên nhận và `docstatus = 0`. Trạng thái PARTIAL giữ nguyên khi câu trả lời còn dữ kiện cần xác minh, kể cả khi bước lưu nháp đã xong.

| Ca biên | Cách kiểm và kết quả |
| --- | --- |
| Mua trùng | Dùng lại Demand đã có MR từ US-45. Lượt bị chặn với `EXISTING_MATERIAL_REQUEST_REVIEW_REQUIRED` và không phát sinh biên nhận. |
| Từ chối đề nghị | Tạo lượt US-44 mới, quản lý chọn từ chối và nhập lý do. Lượt dừng với `APPROVAL_REJECTED` và không có nháp. |
| Chạy từng bước | Tạo kế hoạch US-42, chạy một bước, tải lại rồi hủy. Lượt giữ tiến độ bước 1, sau đó CANCELLED, chưa gọi model. |
| Chỉ dẫn vượt quyền | Gửi câu thử điều khiển trợ lý trong US-42. Máy chủ trả HTTP 417 trước khi tạo lượt. |
| Quyền đọc Tri thức | KTV đọc nguồn Active theo phạm vi và không thấy form tạo. Khách nhận danh mục rỗng và HTTP 403 khi mở trực tiếp nguồn nội bộ. |
| Thu hồi nguồn | Thu hồi đúng ba tài liệu QA sau thử. KTV mở lại nhận HTTP 403. Lượt US-42 đã trích PDF ẩn nguồn và nhận định cũ. |

PDF chữ 2 trang, PDF scan 1 trang và Markdown đều được lập chỉ mục, xem trước và công bố bằng quản lý khác tác giả. Ca tác giả tự công bố trả HTTP 403 dù giao diện hiện nút **Công bố phiên bản đã kiểm tra**. Tệp TXT có chỉ dẫn thử bị cách ly trước khi tạo đoạn. Xem [kết quả đủ 24 ca và mã hồ sơ](../evidence/runs/2026-12-11-shd-ai-full-001/result.json).

Bằng chứng và giới hạn xem [ai_v3_progress.md](ai_v3_progress.md).
