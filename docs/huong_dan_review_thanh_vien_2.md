# Review phần việc thành viên 2 trên Smart Helpdesk

## M02 và M03 trên site chính

Ở Smart Helpdesk, mỗi module mở cùng một màn từ ô trang chủ và menu trái. Bộ dữ liệu `[DEMO M02-M03]` trên site chính gồm các yêu cầu, gói công việc và kỹ thuật viên mẫu để bạn xem và thử. [Mở M02](http://shd.localhost:8000/desk/shd-intake) · [Mở M03](http://shd.localhost:8000/desk/shd-dispatch)

1. Trong **M02**, tìm `ihb0qv0icl` để xem yêu cầu đã lưu và phân loại. Bấm **Mở hồ sơ** nếu cần đối chiếu mốc SLA. Khi tạo gói mới từ M02, Frappe mở **M03** và chọn sẵn gói vừa tạo.
2. Trong **M03**, đặt **Từ ngày/Đến ngày** bao gồm **07/12/2026**, rồi chọn gói **`i7ea293vot` · Kiểm tra tiếng rung cần phân công**. Nhập kỹ năng **Máy nén khí**, giờ **09:00–10:00**, bấm **Kiểm tra điều kiện**. Minh An đang có lịch `i7d2mn9sum`. Thu Hà đã nhận ca `ihtta9f1pv`, được tạo từ yêu cầu ở bước 1.
3. **Có ghi dữ liệu nếu bấm xác nhận.** Để thử gán ca còn chờ, đổi sang **11:00–12:00**, kiểm tra lại rồi chọn một kỹ thuật viên đủ điều kiện và bấm **Xác nhận phân công**. Kiểm gói xuất hiện ở lịch của người vừa chọn.

### Tác nghiệp, nghiệm thu và lịch sử trên site chính

| Màn | Bấm gì | Kết quả để đối chiếu |
|---|---|---|
| **M03 → Tác nghiệp KTV** | Từ **Lịch điều phối**, chọn gói rồi bấm **Tác nghiệp KTV** trong khung chi tiết. Có thể chuyển trực tiếp bằng tab **Tác nghiệp KTV**. | Công việc và lịch sử lượt hiện trong M03. Gói hoàn tất kỹ thuật có nút **Mở nghiệm thu**. |
| **M03 → Nghiệm thu** | Chọn `hapfe6skbf` để xem thời điểm khôi phục, tiêu chí và kết quả thử máy. Người có thẩm quyền bấm **Khách nghiệm thu**, nhập bằng chứng và xác nhận. | Gói chuyển vào **Lịch sử gói**. Tài khoản cần thẩm quyền nghiệm thu do khách cấp cho đúng địa điểm. Ca đã kiểm thử là `gc802ov8hg`. |
| **M03 → Lịch sử gói** | Chọn trạng thái **Đã đóng** và tìm `gc8nin0s4i`. Chọn **Khách đã nghiệm thu** để tìm `gc802ov8hg`. | Hai trạng thái hiển thị riêng. Có thể mở lịch sử tác nghiệp hoặc hồ sơ Frappe của gói đã chọn. |
| **M02 → Đang mở** | Chọn yêu cầu đã nghiệm thu, kết thúc các lượt chờ còn mở rồi bấm **Đóng yêu cầu**. Nhập lý do và xác nhận. | Yêu cầu chuyển sang **Lịch sử**, hiện giờ đóng, người đóng và lý do. Ca đã kiểm thử là `gc2q6so39b`. |

Hai danh sách gốc vẫn mở được từ **⋯ → Danh sách đầy đủ (gồm ca đã đóng)** ở M02 và **⋯ → Danh sách gói công việc** ở M03.

## M04 và M08 trên site chính

M04 và M08 đều mở từ ô trang chủ hoặc menu trái. Dữ liệu bên dưới nằm trong phạm vi mẫu **GlowUP (Demo) · [DEMO M02-M03] Xưởng cơ khí**.

| Bạn muốn xem | Thao tác trên site chính | Kết quả |
|---|---|---|
| Tìm máy và lần sang ca sửa | Mở [M04](http://shd.localhost:8000/desk/shd-maintenance) → ở **Hồ sơ thiết bị** tìm serial `DEMO-M03-EQ01` → **Mở bảo trì và bất thường** → chọn `vcjvn85gd9`. | Checklist có áp suất **0 bar** và độ rung **2,5 mm/s**. Bất thường `01ods96lvn` có gói sửa `01tqr5nvh6`. **Điều phối WO** mở đúng gói trong M03. |
| Kiểm tra hoãn kỳ | Ở M04 → **Kỳ bảo trì & bất thường** → chọn `vcl49redmp`. | Hạn gốc **14/12/2026** được giữ, hạn điều chỉnh là **15/12/2026** và có lý do hoãn. |
| Giải thích KPI bảo trì | Mở [M08](http://shd.localhost:8000/desk/shd-kpi) → đổi **Bản báo cáo / Phiên bản** giữa `vd5lku5tbd` (v1) và `0l9m9ngor2` (v2). Bấm **Kỳ PM trong hạn** ở v2. | **PM đúng hạn gốc** là **0/1** ở v1 và **1/1** ở v2. Hồ sơ nguồn là `vcjvn85gd9`. Chọn **Tác nghiệp hiện tại** trong cùng danh sách để xem dữ liệu đang chạy. |

## Bấm thử thiết kế đề xuất

[Mở bản xem trước tương tác trên Edge](http://shd-test.member2-demo.localhost:8004/assets/smart_helpdesk/member2-preview/index.html). Trang mở ở vai trò **Điều phối**. Bạn có thể lưu, đổi vai trò và tải lại trang trong cùng tab. **Đặt lại dữ liệu** đưa bốn màn về bộ mẫu ban đầu. Phần từ “Chuẩn bị trước khi bấm” bên dưới hướng dẫn review site nghiệp vụ Frappe.

| Muốn xem | Thử trên bản thiết kế | Kết quả để đối chiếu |
|---|---|---|
| Một ca trễ được giao cho ai? | Ở **M02**, bấm **Trễ phản hồi** → **YC-024** → **Mở WO-014** → **Phân công**. Giữ Minh An và 09:00–10:00 ngày 06/12, bấm **Kiểm tra lịch và kỹ năng**. Đổi sang Thu Hà, kiểm tra lại rồi **Lưu phân công**. | Lần đầu báo trùng **WO-013**. Sau khi lưu, lịch Thu Hà có **WO-014**. |
| Kỹ thuật viên báo xong thế nào? | Đổi **Vai trò** thành **Kỹ thuật viên**, chọn **Thu Hà** → **WO-014** → **Bắt đầu lượt đến**. Bấm **Kết thúc lượt đến**, nhập việc đã làm và giờ công → **Lưu lượt đến** → **Ghi nhận khôi phục**, nhập số đo và kết quả. | Chi tiết giữ lịch sử lượt đến, tổng giờ công và trạng thái **Chờ nghiệm thu**. |
| Máy có bất thường thì đi đâu? | Ở **M04**, nhập serial **SN-B05-UI-A9B0B**, mở **EQ-003** → **PM-012**. Chọn kỹ thuật viên **Minh An** → **Điền checklist**. Thử áp suất **0**, độ rung **2**, kết luận **Bất thường**, ghi “Rung ở đầu nén” rồi lưu. Đổi về **Điều phối** → **M04** → **Bất thường** → chọn dòng vừa tạo → **Phân loại bất thường** → **Cần sửa chữa** → **Tạo gói sửa chữa**. | Giá trị 0 được giữ. Kỳ PM, bất thường và gói sửa có đường mở ngược về hồ sơ nguồn. |
| Vì sao doanh thu thay đổi? | Chọn vai trò **Kế toán** → **So sánh v1 và v2** → **Doanh thu ghi nhận**. Đổi **Phiên bản** giữa v1 và v2 rồi bấm **HĐ-007** ở mỗi bản. | V1 ghi nhận **120 triệu đồng**. V2 ghi nhận **0** và cho biết hóa đơn đã hủy sau lần chốt đầu. |

**Bắt đầu ở M02 bằng tài khoản Điều phối.** Hãy thử trả lời một câu hỏi cụ thể: “Khách đã báo sự cố máy nào, ai đang xử lý và bao giờ phải khôi phục?” Sau đó đi theo công việc sang M03. M04 có một điểm xuất phát khác: kiểm tra máy theo lịch, phát hiện bất thường rồi chuyển sang sửa chữa nếu cần. Cuối cùng, dùng M08 để kiểm tra con số trên báo cáo có khớp với ca nguồn hay không.

| Bạn muốn kiểm tra việc gì? | Mở từ trang chủ | Màn hình đầu tiên thực sự mở |
|---|---|---|
| [Tiếp nhận và theo dõi hạn xử lý](#m02) | M02 · Tiếp nhận & SLA | **Hàng đợi dịch vụ** |
| [Xếp lịch và kiểm tra kết quả của kỹ thuật viên](#m03) | M03 · Điều phối & tác nghiệp | **Lịch điều phối** |
| [Xem lịch sử máy, kỳ bảo trì và bất thường](#m04) | M04 · Thiết bị & bảo trì | **Hồ sơ thiết bị** |
| [Đọc báo cáo và truy về hồ sơ nguồn](#m08) | M08 · Báo cáo & KPI | **Báo cáo dịch vụ** |

## Chuẩn bị trước khi bấm

1. Mở [workspace demo thành viên 2](http://shd-test.member2-demo.localhost:8004/desk/smart-helpdesk). Dùng cổng **8004** để tìm được các mã mẫu bên dưới.
2. Đăng nhập bằng một trong ba tài khoản demo. Muốn so sánh hai vai trò cùng lúc, dùng hai phiên trình duyệt riêng, chẳng hạn cửa sổ thường và InPrivate. Hai tab thường trong cùng profile dùng chung tài khoản.

   | Vai trò | Tài khoản | Mật khẩu demo | Dùng ở đâu |
   |---|---|---|---|
   | Điều phối | `acc.dispatch@example.invalid` | `Dispatch@2026` | M02, xếp lịch M03, hồ sơ máy M04, KPI tác nghiệp |
   | Kỹ thuật viên (KTV) | `acc.tech@example.invalid` | `Tech@2026` | Công việc được giao ở M03, checklist ở M04 |
   | Kế toán | `acc.accounting@example.invalid` | `Account@2026` | Bản báo cáo theo kỳ và số liệu tài chính M08 |

3. Ở trang chủ, bấm **M02**, **M03**, **M04** hoặc **M08** để vào màn làm việc. Bấm **mã trên một dòng** để mở hồ sơ chi tiết. Hồ sơ SHD ở chế độ chỉ xem. Menu **Chức năng** chứa các thao tác phù hợp.
4. Các bài **xem lại** dưới đây dùng được trên dữ liệu đã có. Bước ghi được đánh dấu **có ghi dữ liệu**. Người review có thể hoàn thành lượt đầu chỉ bằng các bài xem lại. Các số đếm là mốc đối chiếu ngày **06/12/2026** và có thể đổi khi có người tiếp tục làm việc. Khi so khung giờ, dùng múi giờ site đang hiện trên lịch là **Asia/Kolkata (+05:30)**.

**Cách hiểu bằng chứng.** Lượt này đã đăng nhập và mở màn thật trên Edge với cả ba vai trò, thử lọc SLA, kiểm tra xung đột lịch, đọc kỳ PM, giờ công và hai phiên bản KPI. Các thao tác phát sinh chứng từ được mô tả riêng dựa trên form, mã nguồn và lần chạy nghiệp vụ đã lưu. Mỗi mục **Đề xuất thiết kế** là phương án để duyệt trước khi sửa giao diện.

<a id="m02"></a>
## M02 · Tiếp nhận & SLA

**Câu hỏi của Điều phối:** “Ca nào cần phản hồi trước? Ca này đang chờ ai?” *SLA* là cam kết thời hạn dịch vụ. *ETA* là thời điểm dự kiến có thể đáp ứng hoặc tiếp tục. Hạn phản hồi, hạn khôi phục và ETA là ba thông tin khác nhau.

### Đang có · Test hàng đợi, hồ sơ và tiếp nhận

1. Đăng nhập **Điều phối** trên site thử. Từ **Smart Helpdesk**, bấm **M02 · Tiếp nhận & SLA**. Thử bấm **Trễ phản hồi** và chọn một dòng để xem hạn, người phụ trách và tiến trình bên cạnh. [Mở M02 trên site thử](http://shd-test.member2-demo.localhost:8004/desk/shd-intake)
2. Bấm **Tất cả ca đang mở**. Tìm `B03 Browser Planned Task` rồi chọn dòng `t8vd655ufi`. Đối chiếu khách hàng, thiết bị và hai hạn SLA. Bấm **Mở hồ sơ** để kiểm tra mã và nội dung. Menu **⋯ → Danh sách đầy đủ (gồm ca đã đóng)** mở danh sách SHD Request.
3. Tìm **B07 Waiting Overdue Restoration** để kiểm ca vừa chờ vừa trễ khôi phục. Tìm **B06 Outside Window** để kiểm ca thiếu hạn. Xóa từ khóa để trở về hàng đợi. Dùng **Trang trước** và **Trang sau** khi có hơn 12 kết quả.
4. **Có ghi dữ liệu trên site thử.** Bấm **Tiếp nhận yêu cầu**. Nhập nội dung có tiền tố `REVIEW-M02`, chọn loại dịch vụ và địa điểm. Popup hiện khách hàng và công ty theo địa điểm. Có thể chọn thiết bị thuộc địa điểm đó.
5. Thử nhập giờ AIS nhận sớm hơn giờ khách báo và bấm **Lưu yêu cầu**. Form giữ dữ liệu và báo lỗi cạnh ô thời gian. Sửa lại hai giờ theo thứ tự đúng rồi lưu. **Đạt** khi hàng đợi hiện đúng mã vừa tạo, trạng thái **Mới tiếp nhận** và hai mốc trong tiến trình. Tải lại trang và tìm mã đó để kiểm tra dữ liệu còn lưu.
6. **Có ghi dữ liệu nếu bấm Ghi nhận.** Với ca thử, chọn **Phân loại**. Ca sửa chữa cần chọn máy trước. Sau khi phân loại, có thể dùng **Tạo gói công việc** để chuyển qua M03. **Phản hồi khách** và **Ghi nhận chờ** mở popup riêng trên ca.

Trong lượt tích hợp, tài khoản Điều phối đã lưu yêu cầu `871jlovoe2` tại **B06 KPI Site A** và tìm lại được sau khi tải trang. [Mở hồ sơ thử](http://shd-test.member2-demo.localhost:8004/desk/shd-request/871jlovoe2)

**Cảnh báo dùng chung (B07).** Từ M02 → **⋯ → Danh sách đầy đủ (gồm ca đã đóng)** → **Chức năng → Cảnh báo & Thông báo**. Chọn **Chưa đọc**, lọc **SLA Phản hồi**, bấm **Làm mới**, đối chiếu loại, hạn và mã nguồn trên thẻ. Bấm **Mở [mã]** để xem đúng hồ sơ. Nếu thử **Đánh dấu đã đọc**, số chưa đọc phải giảm và mục đó rời danh sách đang lọc. Nút **Đánh dấu tất cả đã đọc** tác động đến nhiều mục. Các thông báo mẫu chứng minh màn đọc hoạt động; cần lượt kiểm job theo lịch riêng để kết luận cảnh báo mới tự sinh.

### Phương án thiết kế M02 đã duyệt qua bản xem trước

| Màn hình | Dữ liệu và nút nên nhìn thấy ngay | Khi bấm |
|---|---|---|
| Hàng đợi của Điều phối | Mở thẳng hàng đợi từ ô M02. Đầu mỗi dòng là nội dung khách báo, tên máy/site; kế đến là người xử lý, hạn gần nhất và việc đang chờ. Nút chính **Tiếp nhận yêu cầu**. | Bấm thẻ **Trễ phản hồi** để lọc và thấy điều kiện đang bật. Chọn dòng mở chi tiết bên cạnh, giữ nguyên bộ lọc và vị trí cuộn. |
| Form tiếp nhận | Nhóm **Khách báo gì?** và **AIS nhận khi nào?**; chọn địa điểm để lấy khách hàng, công ty và thu hẹp danh sách thiết bị. Hai nút **Lưu yêu cầu** và **Hủy**. | Lỗi gắn ngay dưới ô, ví dụ giờ nhận sớm hơn giờ báo. Lưu thành công hiện mã ca và nút **Phân loại**. Hủy form có nội dung thì hỏi có bỏ nháp không. |
| Chi tiết ca | Timeline báo → nhận → phản hồi → khôi phục → nghiệm thu. Hiện nguồn và người ghi mỗi mốc. Đặt **Phản hồi khách**, **Ghi nhận chờ**, **Tạo gói công việc** theo quyền/trạng thái. | Mỗi thao tác mở form ngắn với nội dung riêng. Sau khi lưu, cập nhật timeline; ca chờ hiện lý do, ETA và người theo tiếp ngay trên dòng. |

<a id="m03"></a>
## M03 · Điều phối & tác nghiệp

M02 ghi nhận việc khách cần; M03 tách việc đó thành **gói công việc** và các **lượt đến hiện trường**. Điều phối xếp người/lịch. KTV ghi việc đã làm. Một lượt kết thúc, máy được khôi phục và khách nghiệm thu là ba mốc riêng.

### Đang có · Test lịch bằng vai Điều phối

1. Vào **M03 · Điều phối & tác nghiệp**. Nhập **`t8vj273bc5`** vào ô **Gói công việc** rồi chọn dòng tìm được. Tên mẫu là **B03 Browser Planned Task**, trạng thái hiện tại **Đã phân công**. Xem máy **ACC-EQ-001**, KTV **acc.tech**, lịch **04/12/2026 13:00–15:00** và vật tư **Không cần vật tư**. [Mở lịch trên site thử](http://shd-test.member2-demo.localhost:8004/desk/shd-dispatch)
2. Nếu lịch phía trên trống, đặt **Từ ngày = 02/12/2026**, **Đến ngày = 04/12/2026**, bấm **Làm mới**. Đây là khoảng ngày để **xem**. Phần **Bắt đầu/Kết thúc** ở dưới dùng để **thử một lịch gán**.
3. Tại phần gán của WO, nhập **Kỹ năng yêu cầu = compressor**, **Bắt đầu = 02/12/2026 09:00**, **Kết thúc = 02/12/2026 11:00**. Bấm **Kiểm tra điều kiện**. Kết quả thực tế: **tech** trùng lịch với `t8ul077npm`, **elec** thiếu kỹ năng compressor, **b03.tech2** đủ điều kiện. **Đạt** khi thấy lý do riêng cho từng người và lịch đã lưu vẫn là ngày 04/12. Dừng tại đây nếu chỉ review.
4. **Có ghi dữ liệu – thử gán trên WO dành riêng cho lượt test:** chọn ứng viên đủ điều kiện → **Xác nhận phân công** với WO chờ gán, hoặc **Cập nhật lịch / Đổi KTV** với WO đã gán. Mở lại WO và xem cả khung cũ lẫn khung mới. Kiểm người, giờ, booking cũ đã giải phóng, booking mới xuất hiện đúng một lần. Nếu một người khác vừa đổi lịch, tải lại hồ sơ trước khi quyết định gán tiếp.

### Đang có · Test hiện trường bằng vai KTV

1. Đổi sang **KTV** → **M03** → tab **Tác nghiệp KTV**. Chọn `ths5e3t34i` (**B04 Browser Repair & Consume**). [Mở WO của KTV](http://shd-test.member2-demo.localhost:8004/desk/shd-work-order/ths5e3t34i)
2. Bấm **2. Vật tư & Bằng chứng**. Đối chiếu tệp riêng tư **evidence.txt**, lượt `esb1tsep3o`, vật tư **ACC-PART**, số còn **0/1**. Bấm **4. Ghi giờ công**. Kết quả mẫu là **Giờ công đã ghi đủ**. Ở lịch sử lượt, kiểm **0,0336 giờ** và **1 ACC-PART**. Các nút đánh số giúp đi đến phần tương ứng trên cùng màn.
3. Bấm **5. Hoàn tất kỹ thuật**. Mẫu đã khôi phục và đang chờ người có thẩm quyền nghiệm thu. KTV không cần thao tác tiếp trên mẫu này. [Ảnh ca đã ghi đủ giờ](../data/member2-browser-fixes-20261204/tech-fully-logged.jpg)
4. **Có ghi dữ liệu – thử một lượt mới:** chọn WO **Đã phân công** cho chính KTV, chẳng hạn **B04 Browser Multi-Visit** (`ti1e2vgncq`) nếu trạng thái còn phù hợp. Bấm **Bắt đầu chuyến**, kiểm lượt mới trong lịch sử → **Tải tệp bằng chứng riêng tư** với tệp thử → nhập kết quả, ghi chú và bấm **Kết thúc chuyến**. Với bài thử đi lại, chọn kết quả chưa hoàn thành, kiểm lượt trước vẫn còn khi bắt đầu lượt kế tiếp. Chỉ dùng **Xuất dùng vật tư** nếu ca thử có giữ chỗ hợp lệ và cần test xuất kho thật.
5. Sau khi kết thúc lượt, chọn lượt còn thời lượng → nhập số giờ thực tế và phần tính phí → **Ghi nhận giờ công**. Đối chiếu tổng với thời gian lượt. Trên ca thử đủ điều kiện, nhập tiêu chí, thời điểm khôi phục, chỉ tiêu, giá trị, đơn vị rồi bấm **Xác nhận hoàn tất kỹ thuật**. Việc nghiệm thu cần người có thẩm quyền; kiểm riêng mốc khôi phục và mốc nghiệm thu trên hồ sơ. [Quy trình nghiệp vụ và các nhánh ngoại lệ M03](design/modules/m03_dieu_phoi_va_tac_nghiep.md)
6. **Bàn giao cho người nghiệm thu (có ghi dữ liệu):** với tài khoản có thẩm quyền trên đúng WO đã hoàn tất kỹ thuật, mở WO → **Chức năng → Thao tác nghiệp vụ → Khách nghiệm thu** → nhập bằng chứng và thời điểm. Sau **Ghi nhận**, kiểm mốc nghiệm thu trên WO và Request. Điều phối chỉ dùng **Đóng yêu cầu** sau khi đủ kết quả của các gói bắt buộc, các khoảng chờ đã kết thúc và có lý do đóng. Ba tài khoản ở đầu tài liệu phục vụ các bài chính; thẩm quyền nghiệm thu cần xác minh riêng cho từng ca.

**Ca tái phát để đối chiếu B04 với B06.** Trên M02, tìm **B06 Late Callback on R1** → bấm mã ở cột **Sự cố**. Với Điều phối, vào **Chức năng → Thao tác nghiệp vụ → Phân loại tái phát → Tiếp tục** để xem các trường sự cố gốc, phân loại và lý do. Khi review mẫu đã dùng lập KPI, đóng form sau khi xem. Nếu kiểm một ca riêng, hai sự cố phải khác mã, cùng máy, có căn cứ về lần khôi phục gốc và cửa sổ theo dõi. Kết quả phân loại là đầu vào cho FTFR ở M08.

### Đề xuất thiết kế M03

| Màn hình | Bố cục và hành động chính | Popup và kết quả cần thấy |
|---|---|---|
| Bàn điều phối | Trái là việc chờ gán, giữa là lịch theo người/ngày, phải là chi tiết WO. Hàng chờ hiện tên việc, site, kỹ năng, vật tư và hạn cần đáp ứng. Đánh dấu ngày có booking của WO đang chọn. | **Phân công** mở form người + khung giờ; có **Kiểm tra điều kiện** và **Xác nhận**. Với việc đã gán, **Đổi lịch** hiển thị lịch cũ và mới cạnh nhau. Nếu vừa phát sinh xung đột, giữ dữ liệu nhập và nêu rõ người, giờ trùng. |
| Công việc của tôi (KTV) | Trên điện thoại, mở danh sách việc được giao; mỗi thẻ có máy/site, giờ hẹn, trạng thái, bước tiếp theo. Đầu chi tiết chỉ có hành động chính phù hợp với lượt hiện tại. | **Bắt đầu lượt** ghi giờ và hiện lượt đang mở. **Kết thúc lượt** hỏi kết quả, lý do cần quay lại, bằng chứng và thời gian. Ghi thành công trả về lịch sử lượt; đủ giờ thì hiển thị tổng đã ghi. |
| Khôi phục và bàn giao | Hiện kết quả thử máy cạnh tiêu chí, người ghi, giờ và bằng chứng. Tách người kiểm tra kỹ thuật với người nghiệm thu phía khách. | **Ghi kết quả thử máy** yêu cầu số đo/đơn vị phù hợp. Sau khi ghi, hiện **Chờ khách nghiệm thu** và người cần xử lý. |

<a id="m04"></a>
## M04 · Thiết bị & bảo trì

**Máy → kỳ bảo trì → checklist → bất thường → ca sửa.** Một máy có nhiều kỳ. Một kỳ đã làm xong vẫn có thể có bất thường cần theo dõi. M04 mở **Hồ sơ thiết bị** và có tab **Kỳ bảo trì & bất thường**.

### Đang có · Test một kỳ đã hoàn thành và lần theo ca sửa

1. **Điều phối** → **M04 → Hồ sơ thiết bị**. Nhập **B05-UI-A9B0B** vào **Tìm mã máy / model / serial**, chọn thẻ đúng máy. Kiểm model **ACC-R1**, serial **SN-B05-UI-A9B0B**, khách **ACC Customer A** và site **ACC Factory A**. Có ba phần **Lịch sử công việc**, **Kế hoạch & Lịch sử PM**, **Bất thường & Ca sửa**. [Mở M04 trên site thử](http://shd-test.member2-demo.localhost:8004/desk/shd-maintenance)
2. Từ máy, bấm **Mở bảo trì và bất thường** → chọn kỳ **`tgqif4jali`**. Hoặc mở hồ sơ kỳ rồi bấm **Bảo trì & Bất thường**. Đọc hạn gốc **30/11/2026**, trạng thái **Hoàn tất trễ hạn**, phiên bản kế hoạch **2**. Kiểm ba dòng đã lưu: **suction_pressure = 0 bar**, **vibration = 0,3 mm/s**, **safety_interlock = Passed**, giá trị **Không đo**. Số đo 0 phải đọc được khác với ô không đo. [Mở kỳ mẫu](http://shd-test.member2-demo.localhost:8004/desk/shd-pm-occurrence/tgqif4jali)
3. Cuộn tới **Bất thường của kỳ này**. Tìm `h2vqau39bj` (**Chờ sửa chữa**), xem owner, hạn và sự cố `hk1ufpl88i`. Với Điều phối, thấy **WO sửa `hnmb7gqc1t`** → bấm **Điều phối WO** để đối chiếu gói đang **Chờ phân công** ở M03. Bấm **Quay lại** nếu đang ở cửa sổ con. **Đạt** khi lần được từ kỳ đến đúng gói sửa và bất thường vẫn mở.
4. Đăng nhập **KTV**, mở lại cùng kỳ. Kiểm checklist **Đã hoàn thành — chỉ xem**. Nếu gói sửa nằm ngoài phạm vi của KTV, chỉ những gói tài khoản được quyền xem sẽ hiện trong phần bất thường.
5. **Thử bản nháp hoãn kỳ:** với Điều phối chọn **`tgtgvbonpv`** (kỳ #1, hạn gốc **30/12/2026**). Nhập lý do vào phần hoãn → **Xem hồ sơ máy → Quay lại**. Kiểm lý do vẫn còn. Đóng và chọn bỏ nội dung để kết thúc bài thử. **Có ghi dữ liệu:** nếu duyệt hoãn một kỳ test, nhập hạn mới/lý do, bấm **Xác nhận hoãn kỳ PM**, mở lại để kiểm cả hạn gốc lẫn hạn điều chỉnh.
6. **Có ghi dữ liệu – thử checklist mới:** cần một kỳ **Đang mở**, WO bảo trì đã giao đúng KTV và đủ điều kiện thực hiện. Chọn kỳ đó → điền kết quả từng bước, số đo và đơn vị. Thử giá trị **0** và thử bỏ một bước: trường hợp bỏ cần lý do. Nếu chọn **Abnormal**, bấm **+ Thêm bất thường** cho từng phát hiện, nhập mô tả, mức độ, người theo dõi và hạn → **Hoàn thành checklist PM**. Tải lại, kiểm từng số đo/bất thường. Điều phối mở một bất thường mới → chọn **Repair (Chuyển thành ca sửa)**, nhập lý do → **Xác nhận phân loại Finding** → **Tạo gói sửa chữa** khi có sự cố đủ điều kiện. Đối chiếu ID sự cố và WO. Kỳ mẫu ở bước 2 đã hoàn tất; dùng kỳ khác cho bài ghi này.

### Đề xuất thiết kế M04

| Màn hình | Dữ liệu và nút | Popup và phản hồi |
|---|---|---|
| Trang Thiết bị & bảo trì | Ba lối vào rõ tên: **Tìm máy**, **Kỳ cần làm**, **Bất thường cần xử lý**. Kết quả tìm có mã máy, serial, site, kỳ gần nhất và số bất thường mở. | Chọn máy mở hồ sơ có lịch sử. Chọn kỳ hoặc bất thường giữ ngữ cảnh máy, có đường về kết quả tìm kiếm. |
| Chi tiết kỳ PM | Hiện máy, người được giao, hạn gốc và hạn điều chỉnh ở đầu. Mỗi bước checklist có kết quả, số đo, đơn vị và lý do bỏ qua. | **Hoãn kỳ** mở popup hiển thị hạn gốc, yêu cầu hạn mới và lý do. **Hoàn thành checklist** tóm tắt số bước đã đo/bỏ qua và số bất thường trước khi xác nhận. |
| Danh sách bất thường | Mỗi dòng có mô tả, mức độ, người phụ trách, hạn, trạng thái và liên kết công việc theo quyền. | **Phân loại** cho chọn theo dõi, chuyển sửa hoặc kết luận không lỗi. Sau khi chuyển sửa, hiện mã nguồn được phép xem. Với thông tin ngoài quyền, dùng lời giải thích phù hợp phạm vi; tránh kết luận “chưa tạo” từ danh sách WO người dùng được xem. |

<a id="m08"></a>
## M08 · Báo cáo & KPI

Điều phối cần biết **ca nào cần xử lý lúc này**. Kế toán cần biết **ở một kỳ và một mốc chốt cụ thể, con số đến từ những hồ sơ nào**. Hai người có đường vào và phạm vi dữ liệu khác nhau.

### Đang có · Test số liệu tác nghiệp và hai bản báo cáo

1. **Điều phối:** mở **M08 · Báo cáo & KPI**. Đọc dòng **Nguồn dữ liệu: Tác nghiệp hiện tại**. Bấm **Trễ hạn** trên thẻ **SLA Phản hồi** và xem danh sách hồ sơ nguồn phía dưới. Khu vực tài chính hiện giải thích giới hạn quyền.
2. **Kế toán:** vào **M08 · Báo cáo & KPI** → chọn **`tf4elkg5fp`** trong **Bản báo cáo / Phiên bản**. Xem **Kỳ**, **Dữ liệu đến** và **Chi tiết nguồn số liệu**. Chọn đúng cặp ID trong bảng dưới vì demo còn có cặp v1/v2 khác hiển thị N/A. [Mở M08 trên site thử](http://shd-test.member2-demo.localhost:8004/desk/shd-kpi)
3. Ghi lại số v1 → ở **Bản báo cáo / Phiên bản**, chọn **`tfi2c9bbf2`** → kiểm dòng **Đang xem bản báo cáo** và mã mới. Có thể mở trực tiếp hồ sơ v2 rồi bấm **Báo cáo KPI**. **Đạt** khi mở lại v1 vẫn ra số cũ và v2 cho biết nó kế thừa bản nào. [Mở bản v2 mẫu](http://shd-test.member2-demo.localhost:8004/desk/shd-kpi-snapshot/tfi2c9bbf2)

   | Chỉ số cần đọc | v1 · tf4elkg5fp | v2 · tfi2c9bbf2 |
   |---|---|---|
   | SLA phản hồi và SLA khôi phục (hai thẻ riêng) | Mỗi thẻ 2/3 = 66,7% | Mỗi thẻ 2/5 = 40% |
   | Sửa thành công ngay lượt đầu (FTFR) | 1/2 = 50%, còn 1 ca chờ đủ cửa sổ theo dõi | 1/3 = 33,3%, có 1 ca tái phát |
   | PM đúng hạn gốc | 1/2 = 50% | 1/2 = 50%; nếu xét hạn điều chỉnh thì 2/2 |
   | Doanh thu đã ghi sổ đến mốc báo cáo | 120 VND | 0 VND |

4. Ở **v2 → SLA Phản hồi → Xem tất cả**. Trong phần **Drill-down nguồn**, tìm `tek65k06i4`: **MISSED**, hạn **22/11 21:00**, hoàn thành **21:30**. So với `tdv3eqva1m`: **MET**, hoàn thành **11:30** trước hạn **12:00**. Thử **Trễ hạn** và đối chiếu tập dòng. **Đạt** khi giải thích được vì sao một ca trễ và vì sao mẫu số v2 tăng, dù tử số vẫn bằng 2.
5. Mở **Tài chính dịch vụ theo kỳ → Hóa đơn nháp / đã hủy**. Đối chiếu hóa đơn nháp **200 VND** và đã hủy **120 VND** với doanh thu v2 bằng **0**. Bấm **Giờ công thiếu giá vốn**; kiểm báo cáo giải thích vì sao chưa đủ căn cứ tính đóng góp. Dòng **Chưa kết nối đối soát kế toán** là giới hạn tích hợp C04. Để review bản lưu, chỉ đổi phiên bản hoặc **Làm mới**; **Tạo bản báo cáo mới** là thao tác có ghi dữ liệu.

### Đề xuất thiết kế M08

| Màn hình | Dữ liệu và nút | Khi bấm |
|---|---|---|
| Trang KPI theo vai trò | Điều phối vào thẳng **Tác nghiệp hiện tại**. Người có quyền báo cáo có thêm **Báo cáo theo kỳ**. Ghim bộ lọc kỳ, site, mốc chốt và phiên bản ở đầu. | **Áp dụng** cập nhật cả nhãn phạm vi lẫn các thẻ. Kỳ rỗng hiện lý do và cách chọn lại. **So sánh phiên bản** chỉ đưa ra các bản cùng kỳ/phạm vi. |
| Thẻ chỉ số và hồ sơ giải thích | Trên mỗi thẻ: tên tiếng Việt, tử/mẫu, tỷ lệ, số thiếu và số đang chờ quan sát. | **Xem các ca trễ** mở bảng ngay cạnh thẻ trên desktop, màn chi tiết có **Quay lại** trên điện thoại. Bảng có tên ca, hạn, thời điểm thực tế và lý do được tính. |
| Tài chính theo kỳ | Phân biệt doanh thu tại mốc chốt với tình trạng hóa đơn hiện hành. Hiện riêng nháp, đã hủy và chi phí còn thiếu căn cứ. | **Xem chứng từ nguồn** đưa tới đúng chứng từ theo quyền. Khi thiếu tích hợp C04, ghi rõ khoản nào đối chiếu được và khoản nào đang chờ. |

## Thứ tự nên duyệt thiết kế

Ưu tiên đầu tiên là **đường tiếp nhận M02**: duyệt cách lấy công ty trong phạm vi được cấp rồi thử lại với chính tài khoản Điều phối đang gặp lỗi. Kế tiếp là **nhãn WO theo quyền ở M04** và **lối vào KPI của Điều phối ở M08**. Hai trường hợp này có dữ liệu thật nhưng giao diện khiến người đọc dễ kết luận là chưa có. Ở M03, giữ phép **Kiểm tra điều kiện** đang trả đúng ba kết quả khác nhau; phần cần làm rõ là khoảng ngày xem lịch và khung giờ định gán.

1. **Duyệt đường vào trước.** Cho một người mới thử bốn việc từ Home: tìm một ca trễ, tìm người rảnh cho một WO, tìm máy theo serial, giải thích một KPI. Ghi lại lần đầu họ phải đoán nút nào. Đích của M02/M03/M04/M08 nên là màn làm việc theo vai trò ở các bảng đề xuất.
2. **Duyệt bốn màn chính và các popup có ghi.** Dùng cùng một quy tắc: một hành động chính theo trạng thái; nút ghi nói rõ kết quả; lỗi nằm cạnh trường cần sửa; quay lại giữ bộ lọc/bản nháp. Theo hệ thống thiết kế hiện có, dùng Inter cho nội dung, monospace cho mã, xanh #1D4ED8 cho hành động chính. Trạng thái cần nhãn chữ đi kèm màu. [DESIGN.md](../DESIGN.md)
3. **Duyệt bằng cùng bộ ca trên desktop và màn hình hẹp.** Trên màn hẹp, kiểm nút hành động còn nhìn thấy, dữ liệu chính đọc được và người dùng quay lại đúng ca. Khi ghi lỗi, lưu **mã bài/bước · vai trò · mã hồ sơ · nút đã bấm · mong đợi · thực tế · ảnh**. Có thể đánh dấu **Đạt / Lỗi / Thiếu dữ liệu để thử**. [Ảnh SLA trên màn hình hẹp](../data/member2-browser-fixes-20261204/sla-mobile.jpg)

## Phạm vi khi kết luận nghiệm thu

| Phần giao | Có thể đối chiếu bằng hướng dẫn này | Phần còn cần bài kiểm riêng |
|---|---|---|
| B01–B02 · Desk, tiếp nhận và SLA | Form theo vai trò, tìm/lọc, mốc thời gian, trạng thái chờ và hạn | Policy SLA đã duyệt, quyền ngoài phạm vi, quy trình portal khách của thành viên 1 |
| B03–B04 · Điều phối và KTV | Kiểm tra ứng viên, booking mẫu, nhiều lượt, bằng chứng, công, vật tư, khôi phục | Hai người gán đồng thời, gửi lại sau lỗi mạng, quyền file sau thu hồi, khách nghiệm thu, đối chiếu kho C01 |
| B05 · Máy và PM | Máy → kỳ → số đo → bất thường → WO sửa | Job sinh kỳ đúng lịch và chạy lại không trùng, phối hợp vận hành A06 |
| B06 · KPI | Số tác nghiệp theo quyền, v1/v2 cùng kỳ, kiểm tử/mẫu và nguồn | Phân bổ thanh toán/chi phí C04, nhiều công ty, dữ liệu lớn và staging |
| B07 · Cảnh báo xuyên module | Bộ lọc, mã nguồn, trạng thái đã đọc và quyền xem | Tài khoản dịch vụ, chống gửi trùng, ETA thật từ C03 và chuyển phát theo lịch |

Thành viên 2 phụ trách **M02, M03, M04, M08** và phần cảnh báo nghiệp vụ liên quan. Thành viên 1 giữ quyền, portal khách và vận hành nền; thành viên 3 cung cấp dữ liệu kho, ETA mua và đối soát tài chính. Những nâng cấp như QR/chuyển site, điều phối tối ưu, mobile offline và SLA tạm dừng nâng cao nằm trong phần mở rộng của bảng phân công. [Phân công ba người, mục 4, 6 và 8](implementation/phan_cong_3_nguoi_hoan_thien_du_an.md) · [Trạng thái các điểm tích hợp](implementation/member_2_integration_status.md)

**Nguồn thiết kế và bằng chứng:** [Tổng quan bộ thiết kế](design/readme.md) · [Quyền sở hữu sự kiện và dữ liệu](design/05_domain_workflow_contracts.md) · [M02](design/modules/m02_tiep_nhan_va_sla.md) · [M03](design/modules/m03_dieu_phoi_va_tac_nghiep.md) · [M04](design/modules/m04_thiet_bi_va_bao_tri.md) · [M08](design/modules/m08_bao_cao_va_kpi.md). Nhãn nút dùng trong hướng dẫn được đối chiếu với [mã giao diện Desk](../apps/smart_helpdesk/smart_helpdesk/public/js/operations.js). Khi xem ảnh cũ, dùng [báo cáo sửa giao diện](reports/member2_browser_fixes_2026-12-04.md) để đối chiếu những nhãn và luồng đã đổi sau [lần thử nghiệp vụ có ghi dữ liệu](reports/member2_browser_review_2026-12-04.md).
