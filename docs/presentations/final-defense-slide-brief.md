# Hướng dẫn generate slide bảo vệ — Smart HelpDesk & Maintenance

Status: Reference | Scope: final-defense | Updated: 2026-12-12

## 1. Đầu vào và đầu ra

Tạo một bài thuyết trình bảo vệ cuối kỳ bằng tiếng Việt, **đúng 14 slide, tính cả bìa**, theo [file nội dung đã chốt](final-defense-content.md). Đây là hướng dẫn sản xuất slide, không phải yêu cầu tạo thêm kế hoạch hoặc hỏi lại cấu trúc.

**Đầu vào bắt buộc:** file nội dung, file hướng dẫn này và ba ảnh kiến trúc A01–A03. Công cụ không truy cập filesystem cần được đính kèm đủ hai file Markdown và ba ảnh; không chỉ gửi đường dẫn máy cá nhân.

**Đầu ra mong muốn:** PPTX có chữ/bảng/hình khối chỉnh sửa được và PDF tương ứng. Ba ảnh kiến trúc được phép giữ raster. Nếu công cụ chỉ tạo được ảnh hoặc không có speaker notes, nêu rõ giới hạn định dạng khi bàn giao; không gọi đó là PPTX chỉnh sửa đầy đủ.

**Nội dung chính:** lấy đúng mục “Nội dung trên slide” của từng slide trong file nội dung. Được chỉnh xuống dòng, phân cấp chữ và rút hư từ khi không đổi nghĩa. “Lời thuyết trình”, nguồn và ghi chú chuyển vào speaker notes. Không đổ phụ lục lên màn hình, không tạo slide thứ 15.

Các bản trình bày cũ trong repository là tài liệu lịch sử. Không dùng chúng để thay thứ tự, số slide hoặc phát biểu của hai file này.

## 2. Định hướng hình ảnh và hệ thống trình bày

**Phong cách:** sáng, rõ, chuyên nghiệp, phù hợp bảo vệ đồ án hệ thống thông tin. Tập trung vào luồng nghiệp vụ, quyết định kiến trúc và đóng góp kỹ thuật. Không dùng ảnh robot hoặc ảnh stock công nghiệp chỉ để lấp khoảng trống.

| Thành phần | Quy định |
|---|---|
| Tỷ lệ | 16:9; khuyến nghị 1920 × 1080 khi xuất ảnh |
| Nền | Trắng `#FFFFFF`; mảng phụ `#F8FAFC` hoặc `#F1F5F9` |
| Chữ chính | Xanh đen `#0F172A` |
| Màu chủ đạo | Xanh `#1D4ED8`, xanh phụ `#0284C7` |
| Trạng thái | Xanh lá `#047857`, vàng nâu `#B45309`; luôn có nhãn chữ |
| AI | Tím `#7C3AED` dùng tiết chế cho luồng AI và đề nghị |
| Font | Aptos hoặc Segoe UI; dùng một họ nhất quán, hỗ trợ đầy đủ dấu tiếng Việt |
| Tiêu đề | 30–36 pt, đậm; tối đa hai dòng |
| Nội dung | 20–24 pt; bảng chính 18–21 pt |
| Chú thích | 13–15 pt; không chứa luận điểm chính chỉ ở cỡ chữ nhỏ |
| Khoảng an toàn | Cách mép tối thiểu khoảng 0,4 inch; tránh đặt chữ sát hình |
| Footer | Smart HelpDesk · số slide dạng 01/14; gọn và nhất quán |

Màu tham chiếu theo [DESIGN.md](../../DESIGN.md), đã điều chỉnh cỡ chữ cho màn chiếu. Không dùng typography của giao diện web như cỡ chữ slide mặc định.

**Nguyên tắc:** mỗi slide có một ý chính, một vùng thị giác chính và khoảng trắng đủ rõ. Dùng bảng khi so sánh, sơ đồ khi giải thích luồng, ảnh khi trình bày kiến trúc đã có. Tránh áp cùng một bố cục bốn thẻ cho mọi trang. Dùng icon vector đơn giản cùng nét; không dùng emoji thay icon.

**Khả năng chỉnh sửa:** chữ, bảng, mũi tên và nhãn bổ sung là thành phần native của slide. Giữ speaker notes. Không chuyển cả trang thành ảnh chỉ để dễ xuất PPTX.

## 3. Tài nguyên có sẵn và cách dùng

Đường dẫn tương đối trong bảng được tính từ thư mục chứa file hướng dẫn này. Khi công cụ làm việc từ root repository, dùng cột đường dẫn root.

| ID | Tài nguyên | Đường dẫn từ root repository | Kích thước và mục đích |
|---|---|---|---|
| A01 | [Kiến trúc tổng thể](../design/system-architeture.png) | `docs/design/system-architeture.png` | 1536 × 1024, ảnh ngang; slide 07 |
| A02 | [Kiến trúc logic](../design/system-logic.png) | `docs/design/system-logic.png` | 1024 × 1536, ảnh dọc; slide 08 |
| A03 | [Triển khai mục tiêu](../design/deployment-architecture.png) | `docs/design/deployment-architecture.png` | 1920 × 1280, ảnh ngang; slide 09 |

Ba ảnh đã được xem trực tiếp khi soạn brief. Giữ nguyên chữ và quan hệ trong ảnh, giữ đúng tỷ lệ; không tự vẽ lại, tô lại hoặc sửa ảnh gốc để hợp thức hóa phạm vi triển khai. Có thể thêm nhãn, số dẫn hoặc hiệu ứng nhấn bằng đối tượng riêng ở ngoài ảnh. Chỉ cắt khoảng trắng ngoài, không cắt mất nội dung của bản toàn cảnh.

Ảnh chứa nhiều chữ; không yêu cầu người xem đọc hết mọi nhãn nhỏ. Mỗi slide kiến trúc phải có các điểm dẫn đọc được ở cỡ chữ chính và liên kết từ ảnh đến file gốc. Dùng notes để giải thích chi tiết. Hình kiến trúc là hình tham chiếu, không phải screenshot runtime.

**Screenshot sản phẩm:** không bắt buộc trong bản 14 slide. Nếu dùng, chỉ lấy ảnh thật từ evidence phù hợp, ghi đúng phạm vi, không thay bằng giao diện do AI tưởng tượng. Không tái chạy giao dịch đã hoàn tất để chụp bổ sung. Mặc định slide 14 dùng bảng bằng chứng ngắn để tránh phụ thuộc ảnh mới.

## 4. Các ràng buộc nội dung bắt buộc

1. AIS là bối cảnh giả định. Giữ chú thích này ở slide 02 và cách diễn đạt giả thuyết ở slide 03–04.
2. Không thêm số phần trăm tiết kiệm, giảm downtime, tăng năng suất, uptime hoặc độ chính xác AI khi chưa có phép đo được dẫn nguồn.
3. Mười module là ranh giới nghiệp vụ, không mặc định là mười microservice.
4. Phân biệt rõ Frappe, ERPNext và custom app Smart HelpDesk. Phân biệt cả “kế thừa”, “tùy chỉnh/mở rộng” và “xây mới”.
5. `SHD Work Order` là hồ sơ công việc dịch vụ riêng; không nói đây là Work Order sản xuất được đổi tên. `SHD Equipment` không mặc định là Asset kế toán.
6. Giữ phân biệt tồn native, giữ chỗ và tiêu hao. Hóa đơn dịch vụ không được minh họa thành lần xuất kho thứ hai.
7. Khôi phục kỹ thuật, nghiệm thu, đóng yêu cầu, hóa đơn và thanh toán là các mốc khác nhau.
8. Slide 09 phải có nhãn **“THIẾT KẾ PRODUCTION MỤC TIÊU”**. Hạ tầng local đã có bằng chứng được trình bày riêng; không biến replica, WAF, vector DB độc lập, SSO hoặc Zalo trên hình thành chức năng đang chạy.
9. AI hiện tại là một orchestrator theo workflow được backend xác định. Không biến thành multi-agent tự chủ, model tự chọn công cụ tùy ý hoặc model truy cập trực tiếp DB.
10. Nháp sau duyệt chưa phải reservation, consume, assign, submit hoặc invoice đã ghi nhận. Giữ nhãn phân biệt này ở slide 13.
11. Kết quả kiểm thử thuộc từng snapshot/run/phạm vi. Run UI M03/M04 ngày 12/12 có các kiểm thành phần đạt nhưng overall `BLOCKED`; không gắn PASS toàn bộ UAT.
12. Chưa có dữ liệu xác nhận về tên thành viên, lớp, giảng viên, phân công cá nhân. Không tự thêm. Nếu thiếu, bìa chỉ dùng tên đề tài và mô tả đã có.
13. Nội dung chính không đưa credential, email tài khoản thử, ID ca hoặc log kỹ thuật dài. Nguồn và run ID để trong notes, không biến thành nội dung người xem phải đọc.

## 5. Mô tả chi tiết từng slide

Mỗi mục dưới đây tương ứng đúng slide cùng số và tiêu đề trong file nội dung. Chữ hiển thị và lời thuyết trình lấy ở file nội dung; hướng dẫn dưới đây xác định cách thể hiện.

## Slide 01 — Smart HelpDesk & Maintenance

**Mục tiêu:** cho biết đề tài và định vị sản phẩm trong vài giây.

**Bố cục:** tên đề tài chiếm khoảng 60% vùng trên trái. Dưới tên là mô tả B2B và dòng nền tảng/AI. Nửa dưới dùng một luồng bốn bước native: Cam kết → Thực hiện → Vật tư & chi phí → Cải tiến. Các bước có một icon mảnh tương ứng, không cần ảnh nền.

**Nhấn:** từ “Smart HelpDesk” và thông điệp tích hợp vòng đời dịch vụ. Không nhồi danh sách mười module ở bìa.

**Notes:** lời mở đầu slide 01; tên nhóm/giảng viên chỉ bổ sung khi có thông tin được cung cấp.

## Slide 02 — Bối cảnh và mục tiêu đề tài

**Mục tiêu:** xác lập khách hàng, loại dịch vụ và mục tiêu trước khi nói về công nghệ.

**Bố cục:** bên trái khoảng 55% vẽ sơ đồ quan hệ native: doanh nghiệp dịch vụ ↔ khách hàng → địa điểm → thiết bị. Dùng nhãn “nhiều” hoặc ký hiệu 1–n để thể hiện quan hệ, không thêm số lượng demo. Bên phải là ba mục tiêu, đánh số 01–03, mỗi mục một câu.

**Nhấn:** một ca cần phối hợp nhiều bên. Giữ dòng chú thích “AIS là bối cảnh giả định phục vụ thiết kế và kiểm thử” ở vị trí dễ thấy.

**Notes:** nội dung ba loại dịch vụ và sự khác nhau giữa người báo lỗi, nghiệm thu, duyệt phí. Không viết thành lời xác nhận đã khảo sát doanh nghiệp.

## Slide 03 — Những vấn đề đặt ra trong quy trình hiện tại

**Mục tiêu:** người xem hiểu hệ quả của các điểm bàn giao thiếu thông tin.

**Bố cục:** bảng hai cột “Vấn đề” và “Hệ quả”, bốn hàng theo file nội dung. Cột hệ quả có mũi tên ngắn hoặc dấu nối trực quan từ nguyên nhân. Chỉ dùng vàng nâu để nhấn rủi ro, nền giữ sáng.

**Nhấn:** thông tin phân tán; điều phối thiếu dữ liệu; đối soát rời rạc; khó truy nguồn. Dòng giả thuyết đặt ngay dưới bảng.

**Không thêm:** khảo sát giả, biểu đồ tổn thất, tên doanh nghiệp thực, tỷ lệ giao việc sai hoặc ảnh chat cá nhân.

## Slide 04 — Chuyển đổi quy trình As-is → To-be

**Mục tiêu:** giải thích cơ chế thay đổi và lợi ích hướng tới.

**Bố cục:** bảng ba cột với năm hàng theo nội dung; As-is dùng xám, To-be dùng xanh, cột cuối ghi lợi ích bằng chữ. Dải dưới đặt luồng To-be năm bước, dùng hình khối và connector chỉnh sửa được.

**Nhấn:** cùng một hàng phải nối được vấn đề → thay đổi → lợi ích. Giữ “As-is giả định” trong tiêu đề cột. Không biến lợi ích thành phần trăm hiệu quả đã đạt.

**Notes:** nhấn sự khác nhau giữa khôi phục, nghiệm thu và tài chính. Nếu hiệu ứng có, xuất hiện theo từng hàng, không xoay hoặc bay chữ.

## Slide 05 — Bốn trụ cột nghiệp vụ

**Mục tiêu:** cung cấp bản đồ nghiệp vụ để người xem theo dõi những slide sau.

**Bố cục:** bốn cột dạng trụ, mỗi cột có tên trụ cột, dải module và một câu giá trị. Dùng vùng chân chung tên “M10 — Quyền, phê duyệt và kiểm soát”. Một nét mảnh phía trên hoặc dưới ghi “AI Agent hỗ trợ xuyên suốt”.

**Nhấn:** các trụ có cùng trọng lượng thị giác; M10 là nền chung. M09 nằm ở trụ cột tri thức, Agent là lớp hỗ trợ riêng; không nhập hai khái niệm thành một.

**Notes:** giải thích gom nhóm để trình bày. Không tạo sơ đồ hạ tầng từ bảng module.

## Slide 06 — Frappe, ERPNext và Smart HelpDesk

**Mục tiêu:** hội đồng phân biệt nền tảng kỹ thuật, nghiệp vụ chuẩn và đóng góp của nhóm.

**Bố cục:** ba lớp native xếp dọc: Smart HelpDesk ở trên, ERPNext ở giữa, Frappe ở dưới. Mỗi lớp có tên, vai trò và một dòng ví dụ đúng file nội dung. Bên cạnh đặt callout ngắn giải thích DocType. Khoảng giữa các lớp có nhãn “xây trên / tận dụng”, không dùng icon server.

**Nhấn:** phần nhóm phát triển là custom app. Dưới sơ đồ có dòng ngắn “Mở rộng qua custom app, giữ lõi ERPNext”.

**Notes:** chứa link tài liệu Frappe/ERPNext và định nghĩa DocType. Giải thích ba lớp trách nhiệm không đồng nghĩa ba hệ thống triển khai độc lập.

## Slide 07 — Kiến trúc tổng thể hệ thống

**Mục tiêu:** đọc được các lớp chính của ảnh tổng thể.

**Tài nguyên bắt buộc:** A01, giữ đúng tỷ lệ 3:2.

**Bố cục:** ảnh chiếm khoảng 72–75% chiều rộng và phần lớn chiều cao nội dung. Bên phải là ba điểm dẫn cỡ 20–22 pt: Người dùng & kênh; Chuỗi nghiệp vụ; Hỗ trợ & kiểm soát. Dùng các số 1–3 đặt ngoài ảnh, canh theo ba vùng tương ứng. Có hyperlink từ ảnh đến bản gốc.

**Nhấn:** người trình bày chỉ dẫn một luồng chính, không đọc từng ô. Caption “Sơ đồ năng lực và định hướng” để người xem không nhầm đây là ảnh chụp tính năng đã chạy.

**Đọc trên màn chiếu:** coi chữ nhỏ trong ảnh là tham chiếu; luận điểm chính được tái diễn bằng ba điểm dẫn lớn. Có thể dùng hiệu ứng spotlight bằng đối tượng riêng nếu công cụ hỗ trợ, không sửa nội dung ảnh.

## Slide 08 — Kiến trúc logic và luồng phối hợp

**Mục tiêu:** giải thích sáu giai đoạn và điểm tách nhánh kỹ thuật/tài chính.

**Tài nguyên bắt buộc:** A02, ảnh dọc tỷ lệ 2:3. Không kéo dãn ảnh thành khung ngang.

**Bố cục:** ảnh gốc toàn cảnh ở bên phải, cao tối đa vùng nội dung và giữ nguyên tỷ lệ; chiếm khoảng 30–33% chiều rộng. Bên trái dùng danh sách native sáu bước, số lớn 1–6 tương ứng đúng tên giai đoạn trong ảnh. Đặt một callout nổi bật dưới danh sách: “Hoàn thành kỹ thuật ≠ Đã lập hóa đơn ≠ Đã thanh toán”.

**Nhấn:** toàn cảnh ảnh dùng để đối chiếu, sáu bước chữ lớn là nội dung phải đọc được. Có thể lần lượt nhấn các nhóm 1–2, 3–4, 5–6 bằng hiệu ứng không đổi cấu trúc. Liên kết ảnh đến bản gốc để mở khi hỏi đáp.

**Không làm:** thu nhỏ toàn bộ chữ slide cho vừa ảnh; vẽ lại quan hệ của ảnh từ trí nhớ; tự gộp PM vào sự cố; nói kỳ PM hoàn thành thì mọi finding cũng đã đóng.

## Slide 09 — Kiến trúc triển khai mục tiêu

**Mục tiêu:** giải thích nơi thành phần chạy và tách thiết kế production khỏi bằng chứng local.

**Tài nguyên bắt buộc:** A03, giữ tỷ lệ 3:2.

**Bố cục:** ảnh bên trái khoảng 70–74% vùng ngang. Bên phải có hai khối khác màu nhẹ: “Mục tiêu production” và “Bằng chứng local”. Khối production ghi gọn lớp truy cập → ứng dụng → dữ liệu riêng; khối local ghi Bench/WSL2, Frappe/ERPNext + custom app, API Bedrock. Nhãn “THIẾT KẾ PRODUCTION MỤC TIÊU” phải rõ ở gần tiêu đề hoặc trên vùng ảnh.

**Nhấn:** ba vùng truy cập, xử lý và dữ liệu; năng lực vận hành đặt thành một dòng dưới. Dùng notes để giải thích Redis/worker/scheduler thay vì thêm một bảng cấu hình thứ hai.

**Không làm:** gắn dấu “đã triển khai” lên replica, vector DB riêng, WAF hoặc SSO. Không dùng logo AWS để khẳng định toàn bộ ứng dụng đã chạy trên AWS; phần đã có bằng chứng dùng API Bedrock được ghi riêng.

## Slide 10 — Kế thừa nghiệp vụ chuẩn từ ERPNext

**Mục tiêu:** cho thấy phần giá trị nhóm tận dụng từ ERPNext.

**Bố cục:** bảng bốn hàng “Danh mục / Kho / Mua hàng / Tài chính”. Giữ tên DocType chính xác, xuống dòng giữa các tên thay vì nén chữ. Bên dưới có dải kết luận: “Chứng từ chuẩn giữ facts kho và kế toán; SHD giữ bối cảnh và workflow dịch vụ”.

**Nhấn:** bảng là ánh xạ nghiệp vụ, không phải danh sách logo. Khi có cặp “Stock Entry – tiêu hao” hoặc “Sales Invoice – hóa đơn”, trình bày bằng chữ để dễ hiểu với người không biết ERPNext.

**Notes:** Bin/SLE/GL là dữ liệu/sổ native, không phải màn hình nhập liệu thay chứng từ; hóa đơn dịch vụ không xuất kho lần nữa.

## Slide 11 — Tùy chỉnh và mở rộng ERPNext

**Mục tiêu:** giải thích nhóm đã bổ sung gì vào cách sử dụng nền tảng.

**Bố cục:** bốn hàng theo file nội dung: liên kết nguồn, điều kiện ghi, phạm vi truy cập, giao diện nghiệp vụ. Mỗi hàng có ba vùng “Phần mở rộng → Ví dụ → Lý do”. Tô xanh vùng liên kết ở hàng đầu, dùng ba mũi tên nhỏ minh họa Stock Entry / PO / Sales Invoice nối về công việc hoặc demand.

**Nhấn:** tên ca/công việc/nhu cầu là bối cảnh nghiệp vụ. Không đưa code field dài lên cả bảng; dùng các tên `custom_shd_*` trong notes nếu cần hỏi sâu.

**Dòng chốt hiển thị:** “Custom app · Custom Fields · Hooks · Permission adapters · UI”. Ghi rõ “Không fork/sửa lõi ERPNext”.

## Slide 12 — Xây mới nghiệp vụ đặc thù bảo trì

**Mục tiêu:** gắn mỗi nhóm hồ sơ mới với lý do nghiệp vụ.

**Bố cục:** bảng ba cột theo file nội dung, năm hàng. Tên nhóm nghiệp vụ là nội dung chính; tên hồ sơ là ví dụ. Dưới bảng đặt hai nhãn ngắn: “SHD Work Order: công việc dịch vụ” và “SHD Equipment: hồ sơ kỹ thuật máy khách”.

**Nhấn:** có lý do cho việc tách request / work order / visit / acceptance. Tên trong bảng được rút tiền tố để đọc, nhưng chú thích tất cả thuộc namespace SHD phải giữ.

**Notes:** phân biệt Work Order sản xuất và Asset kế toán; không khẳng định ERPNext hoàn toàn không có chức năng helpdesk/bảo trì.

## Slide 13 — AI Agent hỗ trợ nghiệp vụ có kiểm soát

**Mục tiêu:** giải thích một ca dùng AI, cơ chế RAG và ranh giới hành động.

**Bố cục:** dùng sơ đồ native hai hàng có nhãn rõ “A. Thu thập & tổng hợp” và “B. Đề nghị & phê duyệt”. Hàng A: Chọn ca → Ngữ cảnh ERP → SOP & lịch sử → Kiểm vật tư → Tổng hợp có nguồn. Hàng B: Đề nghị → Người có quyền duyệt → Kiểm lại → Lưu nháp. Dùng connector từ cuối hàng A đến đầu hàng B, tránh mũi tên quay ngược gây đọc sai.

**Vùng phụ:** ba nhãn công nghệ nhỏ “Hybrid RAG”, “Titan embedding”, “Nova / Bedrock”; không để tên model chiếm trọng tâm. Dải dưới ghi “Workflow backend · Quyền theo nguồn · Checkpoint/retry”.

**Nhấn:** cổng phê duyệt có biểu tượng người, màu tím dành cho AI, màu xanh dành cho ERP/điều kiện xác định. Dòng “Lưu nháp ≠ giữ hàng / xuất kho / đặt lịch / submit” phải dễ đọc.

**Notes:** workflow cố định một orchestrator; không model-driven tool loop, không multi-agent; US-44 là SHD Agent Draft, US-45 có MR native draft sau duyệt. Có trích dẫn chưa đồng nghĩa chuyên gia đã xác nhận kết luận.

## Slide 14 — Kết quả, giới hạn và hướng phát triển

**Mục tiêu:** kết thúc bằng kết quả có bằng chứng và bước hoàn thiện cụ thể.

**Bố cục:** hai cột “Có bằng chứng local” và “Giới hạn còn lại”, mỗi cột ba ý trong file nội dung. Dải dưới là ba bước tiếp theo: UAT thực tế → Đánh giá AI với chuyên gia → Đo tải & vận hành. Có thể đặt “Cảm ơn — Trao đổi & hỏi đáp” nhỏ ở cuối trang, không tạo trang cảm ơn riêng.

**Nhấn:** cơ chế liên thông, chứng từ native và AI/RAG đã có bằng chứng theo phạm vi. Dùng nhãn văn bản, không dùng huy hiệu PASS toàn sản phẩm.

**Notes bắt buộc:** giữ bảng bằng chứng trong slide 14 của file nội dung, bao gồm giới hạn overall `BLOCKED` của run M03/M04 12/12 và việc một số lượt AI là `PARTIAL`. Không cần in bảng dài này lên màn hình. Không cộng tổng check thành tỷ lệ hoàn thành dự án.

## 6. Quy tắc speaker notes và nguồn

- Notes của từng slide gồm nguyên phần lời thuyết trình, các lưu ý quan trọng và nguồn tương ứng trong file nội dung.
- Có thể chia đoạn lời nói để dễ đọc; không đổi điều kiện, phạm vi hay mức độ chắc chắn.
- Nguồn web dùng URL trang trực tiếp, nguồn nội bộ dùng đường dẫn repository; nguồn không cần phủ kín vùng trình chiếu.
- Nếu trích screenshot hoặc kết quả kiểm thử, ghi run ID, ngày và phạm vi trong notes. Không gọi run lịch sử là phép kiểm được chạy trong lần generate slide.
- Phụ lục hỏi đáp trong file nội dung để tham khảo cho presenter; có thể đặt trong notes slide liên quan. Tổng số slide vẫn là 14.

## 7. Kiểm tra trước khi bàn giao slide

1. Đúng 14 slide; số và tiêu đề khớp file nội dung, không thêm agenda/thank-you/references riêng.
2. Có đủ bốn phần bài toán và quy trình, nền tảng và kiến trúc, đóng góp phát triển, AI và kết quả.
3. Đủ ba ảnh A01–A03 ở slide 07–09; giữ tỷ lệ, không lỗi liên kết hoặc mất nhãn.
4. Slide 08 có sáu bước đọc được ở cỡ chữ chính; không buộc người xem đọc chữ nhỏ trong ảnh dọc.
5. Slide 09 ghi rõ production mục tiêu và bằng chứng local; slide 03 ghi rõ giả thuyết.
6. Bảng kế thừa/tùy chỉnh/xây mới không đổi tên hoặc phân loại sai DocType.
7. Slide 13 giữ cổng người duyệt và ranh giới lưu nháp; không thêm tác động kho/tài chính tự động.
8. Slide 14 không tuyên bố toàn bộ UAT/production/AI expert review đã đạt.
9. Chữ tiếng Việt đúng dấu, không cắt dòng tên module bất hợp lý, không tràn hoặc chồng đối tượng.
10. Nội dung chính đạt cỡ chữ quy định; nếu thiếu chỗ, rút chữ và đưa diễn giải xuống notes thay vì thu nhỏ toàn trang.
11. Chữ/bảng/hình khối native chỉnh sửa được; ảnh kiến trúc giữ ảnh gốc. Giữ notes khi xuất PPTX.
12. Render kiểm đủ 14 slide và kiểm PDF tương ứng. Chỉ tuyên bố đã kiểm file/render khi thực sự có đầu ra và đã kiểm.

## 8. Prompt dùng trực tiếp cho công cụ tạo slide

Sử dụng đoạn sau cùng hai file Markdown và ba ảnh kiến trúc đính kèm:

```text
Hãy tạo bài thuyết trình bảo vệ cuối kỳ bằng tiếng Việt cho đề tài
Smart HelpDesk & Maintenance, đúng 14 slide, tính cả bìa.

Nguồn nội dung: final-defense-content.md.
Nguồn bố cục và quy tắc sản xuất: final-defense-slide-brief.md.
Ba ảnh gốc: system-architeture.png, system-logic.png,
deployment-architecture.png.

Thực hiện theo thứ tự 14 slide đã chốt. Lấy phần “Nội dung trên slide”
để hiển thị; chuyển “Lời thuyết trình”, nguồn và lưu ý vào speaker notes.
Giữ riêng các phần nội dung và ghi chú, không dán toàn bộ văn bản lên slide.
Không thêm slide agenda, phụ lục, references hoặc cảm ơn riêng.

Dùng bố cục 16:9, phong cách sáng, xanh đậm, chữ tiếng Việt dễ đọc,
đúng hướng dẫn chi tiết từng slide trong brief. Chữ, bảng, mũi tên và
hình khối phải chỉnh sửa được nếu công cụ hỗ trợ. Ba ảnh kiến trúc dùng
nguyên bản, đúng tỷ lệ. Ảnh logic là ảnh dọc: đặt bên phải, dùng sáu
giai đoạn bằng chữ lớn bên trái theo brief, không kéo dãn hình.

Giữ rõ các ranh giới: AIS là bối cảnh giả định; lợi ích là kết quả
hướng tới khi chưa có đo trước–sau; ảnh triển khai là production mục tiêu;
AI theo workflow backend và người có quyền duyệt trước lưu nháp;
kiểm thử local theo phạm vi không phải toàn bộ UAT/production PASS.
Không tự thêm số liệu, khảo sát, kết quả kiểm thử, tính năng, thành viên,
giảng viên hoặc hạ tầng đã vận hành. Không tạo UI screenshot giả.

Xuất PPTX và PDF nếu công cụ hỗ trợ; giữ speaker notes và khả năng
chỉnh sửa. Kiểm render từng slide trước bàn giao. Nêu rõ giới hạn
định dạng nếu công cụ không tạo được PPTX chỉnh sửa hoặc notes.
Nếu thiếu một trong ba ảnh gốc, báo thiếu tài nguyên thay vì tự vẽ
một kiến trúc khác để thay thế.
```
