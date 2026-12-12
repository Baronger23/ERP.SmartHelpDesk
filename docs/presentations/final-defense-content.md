# Nội dung bảo vệ cuối kỳ — Smart HelpDesk & Maintenance

Status: Reference | Scope: final-defense | Updated: 2026-12-12

## Cách sử dụng

Đây là bản nội dung đã chốt cho bài bảo vệ **14 slide, bao gồm bìa**. Mỗi slide có thông điệp, phần chữ để đưa lên màn hình và lời thuyết trình. Phần giải thích dài, nguồn và lưu ý dành cho người trình bày; không đưa nguyên văn tất cả lên slide.

File đi kèm: [Hướng dẫn generate slide](final-defense-slide-brief.md). Khi tạo slide, dùng file này làm nguồn nội dung và file hướng dẫn làm nguồn bố cục. Tài liệu này tổng hợp phục vụ bảo vệ, không thay thế baseline, contract hoặc tracker của dự án.

**Thông điệp xuyên suốt:** Smart HelpDesk kết nối vòng đời dịch vụ bảo trì từ cam kết với khách hàng, tiếp nhận và thực hiện đến vật tư, chi phí và cải tiến chất lượng, trên nền tảng Frappe/ERPNext.

**Ranh giới phát biểu:** AIS là bối cảnh doanh nghiệp giả định; chưa có khảo sát xác nhận pain point hoặc phép đo cải thiện trước–sau. Kết quả kiểm thử được dẫn theo từng run, môi trường và phạm vi. Kiến trúc production là mục tiêu thiết kế. Phần AI có runtime theo workflow được kiểm soát, không được mô tả thành model tự quyết mọi hành động.

## Mục lục 14 slide

| Slide | Tiêu đề | Câu hỏi cần trả lời |
|---|---|---|
| 01 | Smart HelpDesk & Maintenance | Đề tài làm gì? |
| 02 | Bối cảnh và mục tiêu đề tài | Phục vụ ai và tạo giá trị gì? |
| 03 | Những vấn đề đặt ra trong quy trình hiện tại | Vì sao cần thay đổi? |
| 04 | Chuyển đổi quy trình As-is → To-be | Cải thiện bằng cơ chế nào? |
| 05 | Bốn trụ cột nghiệp vụ | Các nhóm năng lực phối hợp thế nào? |
| 06 | Frappe, ERPNext và Smart HelpDesk | Nền tảng có sẵn và phần nhóm phát triển là gì? |
| 07 | Kiến trúc tổng thể hệ thống | Ai sử dụng và tương tác với các khối nào? |
| 08 | Kiến trúc logic và luồng phối hợp | Các module bàn giao dữ liệu và kết quả thế nào? |
| 09 | Kiến trúc triển khai mục tiêu | Các thành phần được tổ chức để vận hành ở đâu? |
| 10 | Kế thừa nghiệp vụ chuẩn từ ERPNext | Nhóm tận dụng những gì và vì sao? |
| 11 | Tùy chỉnh và mở rộng ERPNext | Nhóm kết nối, kiểm soát và cải thiện trải nghiệm thế nào? |
| 12 | Xây mới nghiệp vụ đặc thù bảo trì | Vì sao cần các hồ sơ SHD riêng? |
| 13 | AI Agent hỗ trợ nghiệp vụ có kiểm soát | AI sử dụng dữ liệu và hỗ trợ người dùng thế nào? |
| 14 | Kết quả, giới hạn và hướng phát triển | Đã chứng minh điều gì và còn cần hoàn thiện gì? |

## Slide 01 — Smart HelpDesk & Maintenance

### Thông điệp

Một hệ thống tích hợp để quản lý dịch vụ bảo trì công nghiệp B2B trên nền tảng ERPNext, có trợ lý AI hỗ trợ nghiệp vụ.

### Nội dung trên slide

**SMART HELPDESK & MAINTENANCE**

Hệ thống quản lý dịch vụ bảo trì công nghiệp B2B

**Nền tảng Frappe/ERPNext · Tích hợp trợ lý AI**

Cam kết → Thực hiện → Vật tư & chi phí → Cải tiến

### Lời thuyết trình

Đề tài của nhóm là Smart HelpDesk & Maintenance, hướng đến doanh nghiệp cung cấp dịch vụ bảo trì cho các khách hàng công nghiệp. Hệ thống kết nối quá trình tiếp nhận yêu cầu, điều phối kỹ thuật viên, sửa chữa hoặc bảo trì, quản lý vật tư và đối soát chi phí. Nhóm sử dụng Frappe và ERPNext làm nền tảng, phát triển thêm các nghiệp vụ đặc thù và tích hợp trợ lý AI để hỗ trợ tra cứu, tổng hợp và chuẩn bị đề nghị. Điểm trọng tâm của đề tài là sự liên thông giữa các bộ phận trong cùng một vòng đời dịch vụ.

### Ghi chú cho người trình bày

Chưa có thông tin chính thức về tên học phần, lớp, giảng viên và thành viên trong yêu cầu này. Chỉ bổ sung các mục đó khi có dữ liệu xác nhận; không tự suy ra tên hoặc phân công cá nhân từ mã nguồn.

Nguồn: [Baseline sản phẩm](../product/baseline.md), [Tổng quan thiết kế](../design/00_tong_quan_he_thong.md).

## Slide 02 — Bối cảnh và mục tiêu đề tài

### Thông điệp

Khách hàng cần thiết bị hoạt động trở lại đúng cam kết, đồng thời hiểu tiến độ và chi phí phục vụ.

### Nội dung trên slide

**Bối cảnh nghiên cứu: doanh nghiệp dịch vụ bảo trì công nghiệp B2B**

- Một khách hàng có nhiều địa điểm và thiết bị.
- Dịch vụ gồm sửa chữa đột xuất, bảo trì định kỳ và kiểm tra theo yêu cầu.
- Nhiều bộ phận cùng tham gia một ca dịch vụ.

**Ba mục tiêu**

1. Minh bạch cam kết và trách nhiệm xử lý.
2. Liên thông tác nghiệp, vật tư và tài chính.
3. Đo lường chất lượng và tái sử dụng tri thức.

Chú thích: AIS là bối cảnh giả định phục vụ thiết kế và kiểm thử.

### Lời thuyết trình

Trong bối cảnh nghiên cứu, doanh nghiệp cung cấp dịch vụ cho nhiều nhà máy, mỗi nhà máy có nhiều thiết bị. Khi một thiết bị gặp sự cố, người báo lỗi, người nghiệm thu và người duyệt chi phí có thể là ba người khác nhau. Phía cung cấp dịch vụ cũng phải phối hợp điều phối, kỹ thuật viên, kho, mua hàng và kế toán. Vì vậy, mục tiêu của nhóm là quản lý cả kết quả kỹ thuật, cam kết phục vụ và thông tin thương mại. Một ca sửa chữa cần được biết rõ ai đang phụ trách, còn vướng gì, đã dùng những nguồn lực nào và khách hàng đã chấp thuận phần nào.

### Ghi chú cho người trình bày

Không dùng quy mô bộ seed/demo để kết luận quy mô doanh nghiệp. Các mục tiêu là mục tiêu thiết kế, chưa phải số liệu hiệu quả kinh doanh sau triển khai.

Nguồn: [Phân tích doanh nghiệp](../design/01_phan_tich_doanh_nghiep_va_yeu_cau.md), [Mục tiêu kinh doanh](../design/00_tong_quan_he_thong.md).

## Slide 03 — Những vấn đề đặt ra trong quy trình hiện tại

### Thông điệp

Các điểm bàn giao thiếu dữ liệu và kiểm soát có thể làm gián đoạn toàn bộ quá trình phục vụ.

### Nội dung trên slide

| Vấn đề trong bối cảnh nghiên cứu | Hệ quả có thể xảy ra |
|---|---|
| Thông tin yêu cầu, hợp đồng và máy phân tán | Khó xác định quyền lợi và người phụ trách |
| Điều phối thiếu dữ liệu lịch, kỹ năng và vật tư | Trùng lịch, thiếu chuẩn bị hoặc phải đi lại |
| Công, vật tư và khoản phí theo dõi rời rạc | Khó đối soát, dễ bỏ sót hoặc tranh chấp |
| Báo cáo và tri thức thiếu liên kết nguồn | Khó giải thích số liệu và tái sử dụng kinh nghiệm |

Chú thích: Đây là giả thuyết vấn đề; chưa phải kết quả khảo sát doanh nghiệp.

### Lời thuyết trình

Nhóm phân tích các rủi ro có thể xuất hiện tại điểm bàn giao giữa các bộ phận. Ví dụ, nếu chỉ ghi người được giao việc mà chưa kiểm lịch và vật tư, kỹ thuật viên vẫn có thể đến hiện trường trong tình trạng thiếu chuẩn bị. Nếu công thực hiện và vật tư tiêu hao không gắn với ca, kế toán phải tập hợp lại từ nhiều nguồn. Nếu một báo cáo chỉ có con số tổng mà không dẫn về hồ sơ gốc, quản lý khó xác minh nguyên nhân. Đây là các giả thuyết dùng để xây dựng bài toán và thiết kế giải pháp, chưa được trình bày như kết luận khảo sát thực tế.

### Ghi chú cho người trình bày

Khi hỏi về “thực trạng”, nói rõ nhóm phân tích quy trình trên bối cảnh mô phỏng. Không khẳng định doanh nghiệp thật đang dùng Excel/Zalo hoặc có tỷ lệ thất thoát cụ thể. Hotline/Zalo có thể là ví dụ kênh tiếp nhận trong phân tích; tích hợp tự động các kênh đó chưa phải năng lực đã chứng minh của bản hiện tại.

Nguồn: [Độ tin cậy và danh mục pain point](../design/01_phan_tich_doanh_nghiep_va_yeu_cau.md).

## Slide 04 — Chuyển đổi quy trình As-is → To-be

### Thông điệp

Chuẩn hóa dữ liệu, trách nhiệm và điều kiện chuyển bước để các bộ phận phối hợp trên cùng hồ sơ dịch vụ.

### Nội dung trên slide

| As-is giả định | To-be đề xuất | Cải thiện hướng tới |
|---|---|---|
| Báo lỗi và nhắc tiến độ rời rạc | Yêu cầu có owner, mốc thời gian và SLA | Minh bạch trách nhiệm |
| Giao việc dựa vào trao đổi thủ công | Kiểm kỹ năng, lịch và vật tư | Giảm xung đột, thiếu chuẩn bị |
| Kho và mua hàng tách khỏi ca | Giữ chỗ, nhu cầu mua gắn công việc | Kiểm soát nguồn lực |
| Tập hợp phí sau khi làm | Ghi nguồn công/vật tư, duyệt phát sinh | Đối soát có căn cứ |
| Kinh nghiệm khó tra lại | KPI truy nguồn và tri thức được duyệt | Hỗ trợ cải tiến |

**Luồng To-be:** Tiếp nhận → Chuẩn bị → Tác nghiệp → Nghiệm thu & đối soát → Cải tiến

### Lời thuyết trình

Sự thay đổi chính nằm ở cách các bước được kết nối. Sau khi tiếp nhận, hệ thống xác định nguồn việc, quyền lợi và trách nhiệm xử lý. Khi chuẩn bị, điều phối có dữ liệu về người, lịch và vật tư; thiếu hàng thì tạo nhu cầu mua theo ca. Trong khi thực hiện, kỹ thuật viên ghi nhận các lượt tác nghiệp, giờ công, vật tư và kết quả. Nếu có phát sinh, phần thay đổi phải được người có thẩm quyền chấp thuận. Sau đó, kết quả kỹ thuật, nghiệm thu và đối soát tài chính được theo dõi riêng nhưng có liên kết. Dữ liệu này tiếp tục phục vụ KPI và tri thức. Các lợi ích ở đây là kết quả hướng tới của cơ chế thiết kế; nhóm chưa có phép đo để công bố tỷ lệ cải thiện.

### Ghi chú cho người trình bày

Khôi phục kỹ thuật, khách nghiệm thu, đóng yêu cầu, xuất hóa đơn và thanh toán là các mốc khác nhau. Đóng yêu cầu không bị đồng nhất với đã thu tiền. Không gọi kiểm điều kiện lịch là thuật toán tối ưu tuyến hoặc tối ưu lịch toàn cục.

Nguồn: [Domain/workflow](../design/05_domain_workflow_contracts.md), [Luồng triển khai](../implementation/business_modules.md).

## Slide 05 — Bốn trụ cột nghiệp vụ

### Thông điệp

Mười module được tổ chức thành bốn nhóm giá trị, có quyền và kiểm soát áp dụng xuyên suốt.

### Nội dung trên slide

| Trụ cột | Module | Giá trị chính |
|---|---|---|
| Cam kết và phục vụ khách hàng | M01–M02 | Phục vụ đúng phạm vi, theo dõi đúng hạn |
| Vận hành sửa chữa và bảo trì | M03–M04 | Giao đúng việc, ghi nhận kết quả kỹ thuật |
| Vật tư và tài chính dịch vụ | M05–M07 | Kiểm soát nguồn lực, mua và khoản phí |
| Đo lường và tích lũy tri thức | M08–M09 | Đánh giá chất lượng, tái sử dụng kinh nghiệm |

**M10: danh tính, phạm vi quyền, phê duyệt và kiểm soát xuyên suốt.**

AI Agent hỗ trợ tra cứu, tổng hợp và đề nghị trong các trụ cột.

### Lời thuyết trình

Để dễ theo dõi, nhóm trình bày mười module theo bốn trụ cột. M01 và M02 quản lý cam kết với khách hàng và quá trình tiếp nhận. M03 và M04 quản lý công việc, kỹ thuật viên, thiết bị và bảo trì định kỳ. M05 đến M07 kết nối vật tư, mua hàng và tài chính dịch vụ. M08 và M09 đo lường hiệu quả, đồng thời lưu tri thức để sử dụng cho các ca sau. M10 cung cấp quyền, phê duyệt và dấu vết kiểm soát cho toàn bộ hệ thống. AI là lớp hỗ trợ các nhóm nghiệp vụ; dữ liệu và quyết định ghi nhận vẫn thuộc module nguồn.

### Ghi chú cho người trình bày

Bốn trụ cột là cách gom nội dung để bảo vệ, phù hợp phân vùng thiết kế. Không suy từ mười module thành mười ứng dụng, mười máy chủ hoặc mười microservice.

Nguồn: [Phân vùng logic](../design/02_kien_truc_logic_va_du_lieu.md), [Ánh xạ M01–M10](../implementation/business_modules.md).

## Slide 06 — Frappe, ERPNext và Smart HelpDesk

### Thông điệp

Frappe cung cấp nền tảng phát triển, ERPNext cung cấp nghiệp vụ chuẩn, Smart HelpDesk bổ sung quy trình dịch vụ bảo trì.

### Nội dung trên slide

**Frappe — nền tảng kỹ thuật**

DocType · Giao diện quản trị · API · Tài khoản và phân quyền · Tác vụ nền

**ERPNext — ứng dụng quản trị doanh nghiệp**

Danh mục · Kho · Mua hàng · Hóa đơn · Thanh toán

**Smart HelpDesk — custom app của dự án**

Cam kết dịch vụ · Điều phối · Bảo trì · Đối soát theo ca · KPI · AI

**DocType:** mô hình mô tả trường dữ liệu, quan hệ và hành vi của một loại hồ sơ.

### Lời thuyết trình

Frappe là framework phát triển ứng dụng bằng Python và JavaScript. Một cơ chế trung tâm là DocType, dùng để mô tả cấu trúc của loại hồ sơ và làm cơ sở cho dữ liệu, giao diện và xử lý liên quan. ERPNext là ứng dụng quản trị doanh nghiệp xây trên Frappe, cung cấp sẵn những nghiệp vụ như kho, mua hàng và kế toán. Smart HelpDesk được phát triển thành một custom app trên cùng nền tảng. Nhóm tận dụng chứng từ chuẩn của ERPNext, đồng thời bổ sung dữ liệu và workflow riêng cho dịch vụ bảo trì. Cách tổ chức này cho phép mở rộng nghiệp vụ mà không fork hoặc sửa lõi ERPNext.

### Ghi chú cho người trình bày

Đây là ba lớp trách nhiệm để giải thích giải pháp; không phải ba máy chủ bắt buộc. `User`, `Role`, `File`, DocType, ORM và cơ chế job là năng lực Frappe; cần phân biệt với chứng từ nghiệp vụ ERPNext. Nguồn chính thức dưới đây được tham khảo ngày 12/12/2026, không dùng để suy ra cấu hình runtime của dự án.

Nguồn: [Frappe Framework](https://docs.frappe.io/framework/user/en/basics), [Understanding DocTypes](https://docs.frappe.io/framework/user/en/basics/doctypes), [ERPNext](https://docs.frappe.io/erpnext/introduction), [Baseline custom app](../product/baseline.md).

## Slide 07 — Kiến trúc tổng thể hệ thống

### Thông điệp

Các vai trò truy cập vào cùng hệ thống nghiệp vụ; AI, tri thức và kiểm soát hỗ trợ xuyên suốt.

### Nội dung trên slide

**Hình chính:** [Sơ đồ kiến trúc tổng thể](../design/system-architeture.png).

Ba điểm dẫn khi trình bày:

1. **Người dùng và kênh truy cập:** khách hàng, kỹ thuật viên, điều phối, kho/mua, kế toán, quản lý.
2. **Chuỗi nghiệp vụ:** cam kết → yêu cầu → thực hiện → nguồn lực & tài chính → báo cáo.
3. **Năng lực xuyên suốt:** tri thức, AI, danh tính, quyền và audit.

Chú thích: Sơ đồ năng lực; các mục định hướng không đồng nghĩa đã tích hợp vận hành.

### Lời thuyết trình

Sơ đồ này được đọc từ trên xuống. Phía trên là các nhóm người dùng và kênh truy cập. Ở giữa là các nghiệp vụ phối hợp để xử lý một ca dịch vụ, trong đó thiết bị và hợp đồng cung cấp ngữ cảnh, điều phối tổ chức thực hiện, kho và mua hàng bảo đảm nguồn lực, còn tài chính và báo cáo sử dụng kết quả phát sinh. Phía dưới là tri thức, AI và kiểm soát quyền dùng chung. Mục đích của hình là cho thấy các phần liên kết với nhau. Các thành phần định hướng như ứng dụng di động riêng hoặc tích hợp đối tác cần được hiểu theo phạm vi thiết kế, không mặc định là chức năng đã chạy.

### Ghi chú cho người trình bày

Không đọc từng ô trong ảnh. Chỉ theo ba lớp: người dùng → chuỗi nghiệp vụ → hỗ trợ và kiểm soát. Chữ “nháp đề nghị” trong sơ đồ không được diễn giải thành AI đã tự tạo và submit mọi loại chứng từ. Phạm vi nháp thực tế giải thích tại slide 13.

Nguồn: [Ảnh tổng thể](../design/system-architeture.png), [Thiết kế tổng quan](../design/00_tong_quan_he_thong.md), [Baseline](../product/baseline.md).

## Slide 08 — Kiến trúc logic và luồng phối hợp

### Thông điệp

Mỗi giai đoạn bàn giao dữ liệu và kết quả rõ ràng; kết quả kỹ thuật và tài chính được theo dõi riêng.

### Nội dung trên slide

**Hình chính:** [Sơ đồ kiến trúc logic](../design/system-logic.png).

**Sáu giai đoạn**

1. Xác lập dữ liệu và cam kết.
2. Tiếp nhận nhu cầu sửa chữa hoặc kỳ PM.
3. Điều phối và chuẩn bị nguồn lực.
4. Duyệt phát sinh và thực hiện.
5. Nghiệm thu và đối soát.
6. Báo cáo và cải tiến.

**Hoàn thành kỹ thuật ≠ Đã lập hóa đơn ≠ Đã thanh toán.**

### Lời thuyết trình

Trong kiến trúc logic, thông tin được bàn giao theo sáu giai đoạn. Thiết bị và cam kết tạo nền cho việc tiếp nhận. Nguồn công việc có thể đến từ yêu cầu của khách hoặc một kỳ bảo trì, sau đó cùng chuyển sang điều phối. Khi chuẩn bị, công việc liên kết đến vật tư và nguồn cung. Trong tác nghiệp, hệ thống ghi nhận công thực hiện, vật tư và kết quả; thay đổi phạm vi hoặc phí phải theo thẩm quyền. Đến giai đoạn nghiệm thu, nhánh dịch vụ sử dụng kết quả kỹ thuật và xác nhận của khách, còn nhánh tài chính đối soát nguồn để lập hóa đơn. Hai nhánh có liên hệ nhưng không dùng chung một trạng thái hoàn tất. Sau cùng, dữ liệu được đưa vào báo cáo và tri thức.

### Ghi chú cho người trình bày

PM là bảo trì phòng ngừa theo kỳ/checklist. Phát hiện bất thường có thể được phân loại để mở việc sửa; hoàn thành kỳ PM không có nghĩa mọi finding đã được xử lý xong. Các module có thể xuất hiện ở nhiều giai đoạn vì cùng cung cấp dữ liệu cho nhiều quyết định.

Nguồn: [Ảnh logic](../design/system-logic.png), [Kiến trúc logic](../design/02_kien_truc_logic_va_du_lieu.md), [Domain/workflow](../design/05_domain_workflow_contracts.md).

## Slide 09 — Kiến trúc triển khai mục tiêu

### Thông điệp

Thiết kế production tách đường truy cập, xử lý ứng dụng, dữ liệu và vận hành; bản demo hiện tại có phạm vi triển khai riêng.

### Nội dung trên slide

**Hình chính:** [Sơ đồ kiến trúc triển khai](../design/deployment-architecture.png).

**THIẾT KẾ PRODUCTION MỤC TIÊU**

Người dùng → Lớp truy cập bảo vệ → Web / ERP / Worker / AI → Dữ liệu riêng

Giám sát · Quản lý bí mật · Backup/restore · Phát hành theo phiên bản

**Bằng chứng local:** Bench trên WSL2, Frappe/ERPNext + custom app; AI dùng API Bedrock.

### Lời thuyết trình

Sơ đồ này mô tả kiến trúc production mục tiêu. Người dùng đi qua lớp truy cập được bảo vệ, sau đó yêu cầu được xử lý bởi web và backend. Các worker xử lý công việc nền; nhóm thành phần AI hỗ trợ truy xuất và tổng hợp. Dữ liệu được đặt trong vùng riêng và có các năng lực vận hành như giám sát, quản lý bí mật và phục hồi. Các node pool, replica, WAF, object storage và vector database riêng trên hình là phương án thiết kế. Bằng chứng thực thi của dự án hiện tập trung ở môi trường local dùng Bench trên WSL2, Frappe/ERPNext và custom app. Runtime AI gọi Bedrock; dữ liệu vector của baseline AI được lưu trong MariaDB theo giới hạn hiện có. Nhóm chưa dùng hình này để khẳng định đã triển khai production hoặc kiểm chứng HA.

### Ghi chú cho người trình bày

Phân biệt kiến trúc mục tiêu và hiện thực local ngay khi mở slide. Không suy từ hình rằng đã có cloud/VPC, cluster nhiều replica, SSO, email/SMS/Zalo, IoT hoặc vector DB độc lập đang vận hành. Việc “AI node” tách riêng trong thiết kế cũng không chứng minh runtime local đã là microservice riêng. Cấu hình local nêu theo các run đã lưu; lượt soạn tài liệu này không chạy lại môi trường.

Nguồn: [Ảnh triển khai](../design/deployment-architecture.png), [Thiết kế triển khai mục tiêu](../design/07_kien_truc_trien_khai.md), [Run local 12/12](../evidence/runs/2026-12-12-operations-details-001/result.json), [AI v3](../implementation/ai_v3_progress.md).

## Slide 10 — Kế thừa nghiệp vụ chuẩn từ ERPNext

### Thông điệp

Giữ ERPNext làm nguồn ghi nhận chuẩn cho kho, mua hàng và kế toán; lớp SHD tổ chức workflow theo ca dịch vụ.

### Nội dung trên slide

| Nhóm kế thừa | DocType / dữ liệu chính | Vai trò |
|---|---|---|
| Danh mục | Company, Customer, Item, Warehouse, Supplier | Dùng chung thông tin nền |
| Kho | Stock Entry, Stock Reconciliation, Bin, Stock Ledger Entry | Điều chuyển, tiêu hao, kiểm kê và tồn |
| Mua hàng | Material Request, Purchase Order, Purchase Receipt | Đề nghị, đặt và nhận hàng |
| Tài chính | Sales Invoice, Payment Entry, GL Entry | Hóa đơn, thanh toán và sổ kế toán |

**Lý do:** tận dụng chứng từ và cơ chế ghi sổ chuẩn, duy trì truy vết về nguồn.

### Lời thuyết trình

Nhóm kế thừa các danh mục và chứng từ nền của ERPNext. Với kho, việc chuyển hoặc tiêu hao vật tư dùng Stock Entry; số liệu tồn và sổ kho do ERPNext duy trì. Với mua hàng, nhu cầu được nối đến Material Request, Purchase Order và Purchase Receipt. Với tài chính, hóa đơn và thanh toán sử dụng chứng từ native. Các hồ sơ SHD bổ sung bối cảnh ca dịch vụ, điều kiện thao tác và liên kết nguồn; không lập thêm một sổ tồn hoặc sổ kế toán cạnh tranh. Một nguyên tắc cụ thể là vật tư đã tiêu hao bằng chứng từ kho thì hóa đơn dịch vụ không xuất kho lần nữa. Cách làm này giúp nhóm tập trung vào nghiệp vụ đặc thù mà vẫn giữ nền ghi nhận chuẩn.

### Ghi chú cho người trình bày

- Bin, Stock Ledger Entry và GL Entry là dữ liệu/sổ do cơ chế native duy trì, không phải form để người dùng tự nhập thay cho chứng từ.
- User, Role, File và ORM thuộc Frappe, đã giải thích ở slide 06.
- Không đưa Issue, Asset, Work Order sản xuất hoặc Service Level Agreement native vào danh sách “đã dùng làm lõi” chỉ vì tên gần giống nghiệp vụ dự án.
- Bảng thể hiện nhóm năng lực được dùng, không hàm ý mỗi Stock Entry đều phát sinh GL; việc hạch toán phụ thuộc cấu hình và nghiệp vụ native.

Nguồn: [Ánh xạ nghiệp vụ](../implementation/business_modules.md), [inventory.py](../../apps/smart_helpdesk/smart_helpdesk/inventory.py), [commercial.py](../../apps/smart_helpdesk/smart_helpdesk/commercial.py), [finance_queries.py](../../apps/smart_helpdesk/smart_helpdesk/finance_queries.py), [stock_review.py](../../apps/smart_helpdesk/smart_helpdesk/stock_review.py).

## Slide 11 — Tùy chỉnh và mở rộng ERPNext

### Thông điệp

Mở rộng liên kết và kiểm soát tại custom app để chứng từ chuẩn phục vụ đúng quy trình bảo trì.

### Nội dung trên slide

| Phần mở rộng | Ví dụ | Vì sao cần? |
|---|---|---|
| Liên kết nguồn | Stock Entry / Sales Invoice ↔ công việc; MR / PO / PR ↔ nhu cầu | Truy vết giao dịch về ca |
| Quy tắc và điều kiện ghi | Kiểm quyền, nguồn, phiên bản duyệt; hóa đơn không xuất kho lại | Giữ giao dịch đúng quy trình |
| Phạm vi truy cập | Theo company, khách, địa điểm, nguồn lực và kho | Phân biệt quyền từng bên |
| Giao diện nghiệp vụ | Desk theo vai trò, Portal khách, chi tiết theo ngữ cảnh | Giảm chuyển màn và nhập lại |

**Triển khai trong custom app; không fork/sửa lõi ERPNext.**

### Lời thuyết trình

Phần tùy chỉnh tập trung vào bốn nhóm. Thứ nhất là thêm trường liên kết để biết một chứng từ kho, mua hoặc hóa đơn thuộc công việc và nhu cầu nào. Thứ hai là bổ sung kiểm tra khi lưu hoặc chuyển trạng thái, để giao dịch tuân thủ nguồn, quyền và nội dung đã được duyệt. Thứ ba là giới hạn truy cập theo phạm vi, vì người dùng cùng một vai trò vẫn có thể chỉ được xem một số khách, địa điểm hoặc kho. Thứ tư là xây giao diện theo hành trình công việc, giúp nhân viên thao tác trong đúng ngữ cảnh và khách hàng theo dõi dữ liệu được phép xem. Những thay đổi này nằm trong custom app và các cơ chế mở rộng của Frappe.

### Ghi chú cho người trình bày

Từ “tùy chỉnh” ở slide này gồm cả Custom Field, hooks, permission adapters và giao diện chuyên biệt. Không diễn đạt thành chỉ kéo thả cấu hình, đổi nhãn hoặc sửa file core. Tên trường tiêu biểu đã có trong source:

- `custom_shd_work_order`: liên kết Stock Entry, Stock Reconciliation, Sales Invoice về công việc.
- `custom_shd_demand`: liên kết Material Request, Purchase Order, Purchase Receipt về nhu cầu vật tư.
- `custom_shd_reservation`: liên kết Stock Entry về giữ chỗ.
- Các trường binding/lý do hỗ trợ kiểm soát vòng đời hóa đơn dịch vụ.

Không khẳng định đã chứng nhận toàn bộ quyền của các app ERPNext khác ngoài phạm vi SHD được kiểm.

Nguồn: [install.py](../../apps/smart_helpdesk/smart_helpdesk/install.py), [hooks.py](../../apps/smart_helpdesk/smart_helpdesk/hooks.py), [native_security.py](../../apps/smart_helpdesk/smart_helpdesk/native_security.py), [Thiết kế UI/UX](../design/operations-ui-ux.md), [Quyết định Portal](../decisions/customer-portal.md).

## Slide 12 — Xây mới nghiệp vụ đặc thù bảo trì

### Thông điệp

Xây hồ sơ SHD riêng khi cần biểu diễn trạng thái, trách nhiệm và điều kiện nghiệp vụ đặc thù của dịch vụ bảo trì.

### Nội dung trên slide

| Nghiệp vụ xây mới | Hồ sơ tiêu biểu | Lý do |
|---|---|---|
| Cam kết và quyền đại diện | Agreement, Entitlement, Contact Authority | Giữ quyền lợi, phiên bản và thẩm quyền |
| Yêu cầu và thực hiện | Request, Incident, Work Order, Visit, Acceptance | Tách tiếp nhận, công việc, lượt làm và nghiệm thu |
| Thiết bị và PM | Equipment, PM Plan, PM Occurrence, Finding | Lịch sử kỹ thuật, bảo trì theo kỳ, bất thường |
| Nguồn lực và khoản phí | Reservation, Demand, Estimate, Charge | Giữ chỗ, thiếu hụt, duyệt phí và đối soát |
| KPI, tri thức và Agent | KPI Snapshot, Knowledge, Run / Proposal / Approval | Truy nguồn số liệu, tri thức và quyết định |

Chú thích: Các hồ sơ trên thuộc namespace **SHD**; tên trong bảng được rút gọn.

### Lời thuyết trình

Các hồ sơ xây mới phản ánh cách một dịch vụ bảo trì được tổ chức. Một yêu cầu của khách chưa phải là công việc đã giao; một công việc có thể cần nhiều lượt tác nghiệp; kết quả sửa chữa còn cần nghiệm thu. Vì vậy nhóm tách Request, Incident, Work Order, Visit và Acceptance. Hồ sơ Equipment lưu thông tin kỹ thuật máy khách, còn kế hoạch, kỳ PM và finding quản lý bảo trì phòng ngừa. Giữ chỗ vật tư khác với xuất kho; nhu cầu mua khác với đơn đặt hàng; chấp thuận khoản phí khác với hóa đơn. Các đối tượng SHD biểu diễn những quan hệ đó rồi nối đến chứng từ native. Nhóm chọn xây mới theo yêu cầu và quy tắc cần kiểm soát, sau khi xem xét khả năng tận dụng nền tảng.

### Ghi chú cho người trình bày

- `Work Order` chuẩn ERPNext thuộc nghiệp vụ sản xuất. `SHD Work Order` của dự án là công việc dịch vụ hiện trường; không phải đổi tên Work Order sản xuất.
- `SHD Equipment` quản lý máy khách theo góc độ kỹ thuật, tách khỏi việc hạch toán tài sản sở hữu của doanh nghiệp dịch vụ.
- Có Issue, SLA, Asset hoặc Maintenance trong hệ sinh thái không có nghĩa chúng đã đáp ứng trọn bộ hợp đồng domain của dự án. Lý do chọn hồ sơ SHD là phạm vi tích hợp và các quy tắc cụ thể, không phải khẳng định ERPNext hoàn toàn không có chức năng liên quan.
- Tồn thực, sổ kho và sổ kế toán vẫn thuộc ERPNext. Giữ chỗ không được tự cộng/trừ tồn native.

Nguồn: [schema.py](../../apps/smart_helpdesk/smart_helpdesk/schema.py), [Domain/workflow](../design/05_domain_workflow_contracts.md), [Thiết kế thiết bị](../design/modules/m04_thiet_bi_va_bao_tri.md), [Work Order chuẩn ERPNext](https://docs.frappe.io/erpnext/work-order).

## Slide 13 — AI Agent hỗ trợ nghiệp vụ có kiểm soát

### Thông điệp

AI giúp tổng hợp đúng ngữ cảnh và chuẩn bị đề nghị; backend giữ quyền, điều kiện nghiệp vụ và thẩm quyền ghi nhận.

### Nội dung trên slide

**Tình huống minh họa: kỹ thuật viên kiểm tra và chuẩn bị vật tư cho một ca sửa.**

Chọn ca → Lấy ngữ cảnh ERP → Tra SOP & lịch sử → Kiểm tương thích, tồn, nguồn cung → Tổng hợp có nguồn → Đề nghị → Duyệt → Lưu nháp

**Nền AI:** Hybrid RAG · Amazon Titan embedding · Amazon Nova qua Bedrock

**Kiểm soát:** workflow cố định · quyền theo nguồn · checkpoint/retry · phê duyệt trước lưu nháp

**Lưu nháp ≠ giữ hàng / xuất kho / đặt lịch / submit chứng từ.**

### Lời thuyết trình

AI Agent hỗ trợ nhiều tình huống nghiệp vụ; ở đây nhóm minh họa việc chuẩn bị vật tư. Sau khi người dùng chọn ca, backend xác định quyền và ngữ cảnh, lấy lịch sử, tìm tri thức được công bố đúng model và hiệu lực, rồi kiểm tương thích, tồn khả dụng và nguồn cung. Hybrid RAG kết hợp tìm kiếm theo từ khóa và vector; Titan tạo embedding, còn Nova tổng hợp từ nguồn được cung cấp. Thứ tự công cụ được backend xác định theo workflow, không do model tự mở rộng. Nếu cần đề nghị, hệ thống lưu hồ sơ kiểm soát và chờ người có quyền duyệt. Trước khi lưu nháp, hệ thống kiểm lại quyền, nội dung và phiên bản nguồn. Các giao dịch thực như giữ hàng, xuất kho, phân công hay submit vẫn đi qua thao tác nghiệp vụ có quyền.

### Ghi chú cho người trình bày

- M09 quản lý tri thức. Agent Harness điều phối workflow xuyên module; hai phần có trách nhiệm khác nhau.
- Baseline có một orchestrator theo workflow cố định, không phải hệ multi-agent tự chủ. Source còn từ chối phản hồi `toolUse` từ model.
- US-44 sau duyệt tạo `SHD Agent Draft`, không phải reservation đã được thực hiện. US-45 có thể tạo Material Request native ở `docstatus=0` sau khi duyệt và kiểm điều kiện.
- Có Run/Step/Checkpoint, retry giới hạn, đối chiếu receipt và idempotency. Không mô tả thành bảo đảm tự động phục hồi mọi sự cố hạ tầng.
- Trích dẫn đúng và nguồn hợp lệ chưa chứng minh mọi kết luận kỹ thuật của model đúng. Chất lượng tư vấn bảo trì vẫn cần bộ đánh giá và chuyên gia.

Nguồn: [agent_runtime.py](../../apps/smart_helpdesk/smart_helpdesk/agent_runtime.py), [agent_tools.py](../../apps/smart_helpdesk/smart_helpdesk/agent_tools.py), [agent_proposals.py](../../apps/smart_helpdesk/smart_helpdesk/agent_proposals.py), [assistant.py](../../apps/smart_helpdesk/smart_helpdesk/assistant.py), [rag.py](../../apps/smart_helpdesk/smart_helpdesk/rag.py), [Bàn giao và bằng chứng AI v3](../implementation/ai_v3_progress.md).

## Slide 14 — Kết quả, giới hạn và hướng phát triển

### Thông điệp

Dự án có hiện thực và bằng chứng local theo từng lớp; cần tiếp tục xác nhận hiệu quả, chất lượng AI và khả năng vận hành thực tế.

### Nội dung trên slide

**Đã có bằng chứng local**

- Luồng nghiệp vụ và UI được kiểm theo từng phạm vi.
- Chứng từ native liên kết với ca; có kiểm quyền và đối soát.
- AI/RAG có kiểm thử giao diện với Nova/Titan thật.

**Giới hạn còn lại**

- Chưa đo cải thiện trước–sau tại doanh nghiệp.
- Một số cổng nghiệm thu UI/vai trò còn thiếu; chưa xác nhận toàn bộ UAT.
- Chưa chứng minh chất lượng tư vấn chuyên gia, tải production hoặc HA.

**Tiếp theo:** UAT thực tế → Đánh giá AI với chuyên gia → Đo tải và hoàn thiện vận hành.

### Lời thuyết trình

Kết quả chính của đề tài là hiện thực được các phần của vòng đời dịch vụ trên nền tảng ERPNext, có hồ sơ đặc thù, chứng từ native và kiểm soát tại backend. Các run đã lưu cung cấp bằng chứng ở lớp native, HTTP và giao diện cho từng phạm vi cụ thể. Phần AI cũng có bằng chứng gọi Nova và Titan thật trong môi trường demo. Nhóm vẫn giữ rõ giới hạn: chưa có số đo trước–sau ở doanh nghiệp, chưa hoàn tất mọi cổng UAT và chưa kiểm chứng toàn bộ kiến trúc production. Hướng tiếp theo là hoàn thiện nghiệm thu theo vai trò, đánh giá tư vấn AI bằng bộ câu hỏi và chuyên gia, rồi đo tải và hoàn thiện vận hành. Đóng góp của nhóm nằm ở quy trình liên thông, phần mở rộng nghiệp vụ và AI được đặt trong các điều kiện kiểm soát cụ thể.

### Ghi chú cho người trình bày

Không sử dụng một biểu đồ “100% hoàn thành” hoặc cộng số check của nhiều suite khác nhau thành một tỷ lệ chất lượng. Các evidence sau là kết quả đã lưu, không phải kiểm thử được chạy lại trong lượt soạn tài liệu:

| Bằng chứng | Có thể phát biểu | Giới hạn cần giữ |
|---|---|---|
| [Input assist 11/12](../evidence/runs/2026-12-11-input-assist-browser-001/result.json) | Có kiểm tập trung native, JS và browser, kèm đối soát sau UI cho phạm vi giảm nhập liệu | Không suy thành toàn bộ ứng dụng hoặc UAT đã PASS |
| [Chi tiết M03/M04 12/12](../evidence/runs/2026-12-12-operations-details-001/result.json) | Có các kiểm native/HTTP/DOM, thao tác Edge và xác nhận receipt của các lệnh đã chạy | Overall `BLOCKED`: thiếu 5 lần chụp ảnh; chưa đủ ma trận vai trò/touch/screen reader; không gán browser gate PASS |
| [Tri thức 03/12](../evidence/runs/2026-12-03-browser-knowledge-fixes-001/result.json) | Các lỗi publication guard/đường vào catalog được kiểm lại trong phạm vi run | Là bằng chứng của snapshot và phạm vi đó; không phải chứng nhận toàn bộ bảo mật hiện tại |
| [Tổng hợp cung ứng 03/12](../evidence/runs/2026-12-03-browser-procurement-summary-001/result.json) | Có kiểm số tổng hợp sau trả hàng lỗi và đối chiếu native chỉ đọc | Không thay nghiệm thu toàn bộ quy trình mua hàng |
| [AI UI](../../data/ai_ui_validation.json) và [AI guardrail UI 07/12](../../data/ai_guardrail_ui_validation.json) | Có các kiểm browser với Nova/Titan thật, nguồn và nháp có duyệt | Một số lượt Agent là `PARTIAL`; checklist đạt không có nghĩa mọi câu trả lời hoàn chỉnh hoặc đã được chuyên gia xác nhận |

Thứ tự “UAT → đánh giá AI → đo tải” là lộ trình ưu tiên trình bày; các hạng mục có thể tổ chức song song khi đủ điều kiện.

## Phụ lục cho người bảo vệ — Không tạo thêm slide

### A. Tình huống dẫn xuyên bài

**Ví dụ minh họa:** Một máy nén khí tại nhà máy khách hàng phát sinh sự cố. Ví dụ không đại diện cho một vụ việc doanh nghiệp đã khảo sát hoặc một ca demo bắt buộc đã chạy.

1. Khách báo lỗi; điều phối xác định máy, địa điểm và người phụ trách.
2. Hệ thống đối chiếu quyền lợi và chính sách SLA áp dụng cho ca.
3. Công việc được chuẩn bị theo kỹ năng, lịch và vật tư; có thể có nhiều lượt đến.
4. Vật tư có thể được giữ chỗ; thiếu thì tạo nhu cầu cung ứng nối đến MR/PO/PR.
5. Phát sinh về phạm vi/phí cần được người có thẩm quyền chấp thuận trước khi thực hiện phần thay đổi.
6. Kỹ thuật viên ghi kết quả, công và vật tư thực dùng; khách xác nhận theo quyền nghiệm thu.
7. Kế toán đối soát nguồn và hóa đơn; theo dõi thanh toán bằng chứng từ native.
8. Dữ liệu đóng góp vào KPI và có thể thành bài học sau khi được review/công bố.

Ví dụ này dùng để giải thích liên kết module. Không yêu cầu phát sinh giao dịch mới chỉ để có ảnh minh họa; sử dụng evidence đã có phù hợp với phần đang nói.

### B. Phân biệt ba mức đóng góp

| Mức | Định nghĩa dùng trong bài | Ví dụ |
|---|---|---|
| Kế thừa | Sử dụng dữ liệu/chứng từ và cơ chế native cho đúng chức năng | Stock Entry ghi điều chuyển; Sales Invoice và Payment Entry ghi nhận nghiệp vụ tài chính |
| Tùy chỉnh, mở rộng | Bổ sung trường, hooks, điều kiện, quyền, API hoặc giao diện để kết nối quy trình SHD | Liên kết PO về demand; kiểm binding hóa đơn; Portal và Desk chuyên biệt |
| Xây mới | Tạo mô hình/workflow đặc thù trong namespace SHD | Work Source, Visit, Acceptance, PM Occurrence, Reservation, Agent Run |

Một tính năng có thể gồm cả ba mức: giữ chỗ là hồ sơ SHD, tiêu hao dùng Stock Entry, trường và guard nối hai phần. Không dùng ba mức này để đếm một chức năng thành ba đóng góp độc lập.

### C. Câu trả lời ngắn cho các điểm dễ bị hỏi

**Vì sao dùng ERPNext khi nhóm vẫn xây nhiều hồ sơ SHD?**

ERPNext cung cấp phần nền quan trọng là danh mục, chứng từ kho, mua và tài chính. Nhóm xây các hồ sơ cần cho dịch vụ bảo trì rồi liên kết vào nền đó; phạm vi cần xây mới được quyết định theo domain và điều kiện kiểm soát.

**Vì sao không dùng một Issue để quản lý mọi việc?**

Một tin báo, một sự cố, một gói việc, một lượt thực hiện và một lần nghiệm thu có ý nghĩa khác nhau. Tách các đối tượng giúp giữ đúng lịch sử và trách nhiệm, nhất là khi có nhiều tin báo hoặc nhiều lượt tác nghiệp. Đó là lựa chọn thiết kế cho hợp đồng domain của đề tài, không phải kết luận Issue native không thể mở rộng.

**Vì sao Equipment tách khỏi Asset?**

Máy của khách cần lịch sử kỹ thuật, model, serial và PM. Quản lý thông tin này không mặc nhiên có nghĩa doanh nghiệp dịch vụ sở hữu và phải hạch toán khấu hao thiết bị đó.

**“Tối ưu” đã được chứng minh bằng gì?**

Đã có cơ chế giảm nhập lại, lọc theo ngữ cảnh, kiểm xung đột, liên kết nguồn và đối soát. Chưa có baseline doanh nghiệp và đo trước–sau nên không công bố tỷ lệ tăng năng suất, tiết kiệm tiền hoặc giảm downtime.

**AI có tự quyết công cụ và tạo giao dịch không?**

Backend xác định workflow và công cụ được phép. Model tổng hợp từ nguồn. Nháp có phê duyệt và kiểm lại; giữ hàng, tiêu hao, phân công, submit và lập giao dịch vẫn phải đi qua lệnh nghiệp vụ có quyền. Có Agent Harness không đồng nghĩa đây là model tự chủ không giới hạn.

**Hình triển khai có phải môi trường thật đã dựng?**

Hình là kiến trúc production mục tiêu. Những phát biểu về môi trường đã kiểm dựa trên run local, tách khỏi hạng mục HA, replica, WAF và các tích hợp mục tiêu.

### D. Danh mục tài nguyên và nguồn chính

| ID | Tài nguyên | Dùng cho |
|---|---|---|
| A01 | [system-architeture.png](../design/system-architeture.png) | Ảnh gốc slide 07; giữ đúng tên file hiện có |
| A02 | [system-logic.png](../design/system-logic.png) | Ảnh gốc slide 08, bố cục dọc |
| A03 | [deployment-architecture.png](../design/deployment-architecture.png) | Ảnh gốc slide 09, production mục tiêu |
| S01 | [Baseline](../product/baseline.md) | Phạm vi và ranh giới sản phẩm |
| S02 | [Phân tích doanh nghiệp](../design/01_phan_tich_doanh_nghiep_va_yeu_cau.md) | Nguồn pain point và tính giả định |
| S03 | [Domain/workflow](../design/05_domain_workflow_contracts.md) | Trạng thái, ownership và điều kiện liên module |
| S04 | [Ánh xạ nghiệp vụ](../implementation/business_modules.md) | M01–M10 và chứng từ native |
| S05 | [Tracker](../delivery/README.md) | Trạng thái thực hiện, run và phần chưa đủ bằng chứng |
| S06 | [AI v3](../implementation/ai_v3_progress.md) | Runtime, RAG, phê duyệt, bằng chứng và giới hạn AI |
| S07 | [Quy ước evidence](../evidence/README.md) | Cách đọc phạm vi và kết quả từng run |

Các nguồn official và source code đã đặt cạnh nội dung tương ứng. Khi thông tin hiện trạng thay đổi trước buổi bảo vệ, cập nhật từ baseline/tracker/evidence vào tài liệu này; không tự sửa hoặc xóa kết quả lịch sử để làm đẹp slide.
