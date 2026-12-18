# Rà soát UI/UX M02, M03, M04 và M08

Status: Active | Scope: Desk Home và M01–M10 | Updated: 2026-12-12

Tài liệu duy trì phân tích màn hình, tab và form theo yêu cầu người dùng.
**Người dùng đã giao triển khai; bố cục tiếp tục được tinh gọn theo OI-D04.** Phần giảm
nhập liệu đã làm theo OI-D01/02 là phạm vi riêng, không chứng minh UI đã gọn.
Trạng thái thực hiện ở [tracker](../delivery/README.md), lý do ở
[OI-D03](../decisions/operations-input-assist.md).

Yêu cầu ứng dụng ngày12/12 được thực hiện theo
[RW-D01–03](../decisions/role-workspaces.md): bố cục/controller nghiệp vụ bên
dưới dùng chung trong khung `/ops` và phần quản lý `/tech`. Điểm vào chính là
`/login`; chính sách đưa mọi nhân viên vào Desk của OI-D08 đã được thay.
Token/bố cục danh sách→chi tiết và command guards giữ nguyên; contract route,
source navigation, native finance và role admin ở [plan](../delivery/role-workspaces/plan.md).

## Bố cục được chọn sau phản hồi giao diện còn nhiều cụm

Người dùng yêu cầu một màn ít thông tin, bỏ cách danh sách/chi tiết chia đôi.
Thiết kế trước khi sửa tiếp, theo OI-D04:

```text
MÀN DANH SÁCH                         MÀN CHI TIẾT / THỰC HIỆN
Tên module                 Tạo mới    ← Danh sách        Hành động chính
Đang mở · Lịch sử                    Tên việc / máy             Trạng thái
Tìm kiếm            Bộ lọc           Ngữ cảnh ngắn · hạn cần chú ý
Nội dung / máy     Trạng thái   Hạn    Nội dung tác vụ đang chọn
Nội dung / máy     Trạng thái   Hạn    Thao tác khác · Tiến trình · Nguồn
Trang trước                 Trang sau
```

- M02: danh sách toàn chiều rộng, không tự mở yêu cầu đầu tiên. Chọn dòng mở
  chi tiết toàn chiều rộng; Quay lại giữ tìm kiếm/trang. Một hành động chính,
  hành động phụ trong menu rõ tên. Bất cứ nút nào có hiện phải có phản hồi khi
  mở form/lỗi; không im lặng nếu catalog không có lệnh hoặc bản ghi chưa tải.
- M04: danh mục máy hoặc kỳ chiếm một màn. Hồ sơ máy/kỳ được mở riêng, không
  đặt danh sách cạnh checklist. Bỏ mô tả, model/site và số đếm bị nhắc lại;
  giữ hạn/cảnh báo ngay trong ngữ cảnh đang thực hiện.
- M03: danh sách chờ hoặc lịch là hai chế độ, form phân công chỉ hiện khi
  chọn việc. Tác nghiệp gồm danh sách rồi màn ca riêng; giữ từng form theo
  trạng thái. Nghiệm thu/lịch sử cũng không mở đôi danh sách và chi tiết.
- M08: tổng quan chỉ có kỳ, bốn tỷ lệ kèm tử/mẫu và tín hiệu ngoại lệ. Bỏ các
  đoạn giải thích lặp và hàng nút dày ở mặc định; xem danh sách nguồn qua chỉ
  số đã chọn. Tài chính/bản lưu/nguồn vẫn có điểm vào riêng.
- Bỏ phần thừa trên màn mặc định, không xóa chứng từ, trường nghiệp vụ hay
  lịch sử. Các capability trong bảng form của tài liệu vẫn phải có đường vào.

## Thiết kế chi tiết M03/M04 theo OI-D06

**Selected theo OI-D06; người dùng đã giao triển khai sau lượt phân tích.**
Phần này thay hướng đọc các đề xuất M03/M04 cũ khi triển khai tiếp; giữ các
khả năng và ràng buộc nghiệp vụ ở bên dưới. Đây là thiết kế theo source hiện
tại và đọc runtime; kết quả triển khai theo lớp ở tracker, chưa đồng nghĩa
toàn bộ giao diện đã đạt nghiệm thu trực quan trên Edge.
[Run khảo sát mới](../evidence/runs/2026-12-12-m03-m04-detail-audit-001/result.json)
ghi rõ giới hạn kết nối và các quan sát nguồn.

### Vấn đề ghi nhận trước khi triển khai OI-D06

Bảng này giữ finding của lượt khảo sát; trạng thái bản sửa hiện tại ở tracker.

| Quan sát có nguồn | Tác động với người dùng | Hướng xử lý |
|---|---|---|
| M04 mỗi dòng lịch sử có menu Tác nghiệp KTV/Điều phối/Nguồn, không kiểm trạng thái/quyền ngay lúc tạo menu | Xem việc cũ nhưng gặp lối vào công cụ xử lý; phải tự đoán nút nào có ích | Dòng chỉ mở chi tiết công việc; thao tác ghi đặt trong chi tiết, theo capability và mục đích |
| Tiêu đề công việc mở native Form; Tác nghiệp KTV mở dialog lớn; Điều phối chuyển trang | Cùng một dòng có nhiều cách mở với nội dung và cách quay lại khác nhau | Một điểm mở chi tiết nghiệp vụ toàn chiều rộng; native Form nằm trong menu Nguồn của bản ghi đang chọn |
| `summary.open_work_orders` loại Closed/Cancelled nhưng vẫn đếm Customer accepted; M03 lại đưa Customer accepted vào Lịch sử | Máy có nhiều việc đã nghiệm thu vẫn trông như còn nhiều việc cần làm | Tách số Đang xử lý/Chờ nghiệm thu/Đã nghiệm thu; giữ trạng thái và các field API cũ cho tương thích |
| Mẫu runtime BOM-02-01 có open=13, gồm 10 Customer accepted, 2 Planned, 1 Assigned | Một số lớn không giúp nhận ra còn 3 việc ở trạng thái chuẩn bị/thực hiện | Chỉ số hành động phải có định nghĩa và bấm được để lọc đúng nhóm; không gọi tất cả chưa Closed là việc đang xử lý |
| Query lịch sử sắp theo `creation`; DTO dòng thiếu kết quả lượt và số lượt; UI ưu tiên tên/KTV/trạng thái | Khó biết đã làm gì, kết quả ra sao, lần nào trước/sau, nhất là nhập lịch sử | Ngày nghiệp vụ có nhãn rõ, kết quả nguồn và số lượt theo yêu cầu; không dùng ngày import làm ngày sửa |
| M03 điều phối dựng cả fieldset phân công bị disabled cho gói không được đổi lịch | Thấy form dài nhưng không làm được gì | Xem lịch/người hiện tại mặc định; chỉ mở form khi chọn Phân công/Đổi lịch và capability cho phép |
| M03 tác nghiệp được chia section nhưng vẫn có nhiều tab ngang; phần mặc định có thể chọn Giờ công khi còn lượt đang làm | Có chỗ đi nhưng chưa nêu việc nào đang cần ưu tiên và vì sao | Một dòng Việc tiếp theo, một hành động chính theo trạng thái thực tế; các tác vụ bổ trợ giữ đường vào |
| M03 Nghiệm thu/Lịch sử dùng phần chi tiết riêng rồi đưa sang Tác nghiệp để đọc đầy đủ lượt | Phải đổi màn chỉ để xem dữ liệu lịch sử | Dùng chung một chi tiết công việc; chế độ nghiệm thu đưa bằng chứng và xác nhận lên trước |
| PM chưa thực hiện hiện checklist cùng nút disabled và cả Điều phối/Tác nghiệp; finding lặp liên kết ca/nguồn trên các thẻ | Không biết cần phân công, bắt đầu lượt hay điền checklist | Một thông báo chặn có lý do và đúng điểm chuyển; kỳ hoàn thành mặc định xem kết quả |

Nguồn trọng tâm: `operations.js` renderInspector/arrangeTech/renderProfile/
renderFindingCardHtml/renderDetail của PM; `shd_dispatch.js` WorkReview;
`service_queries.py` get_equipment_profile/_build_wo_execution_detail.
Backend hiện có tái kiểm quyền; vấn đề menu gây hiểu nhầm không có nghĩa người
dùng đã có quyền ghi trái phép.

### Nguyên tắc hiển thị

1. Header chỉ nhận diện đúng việc/máy, trạng thái, người phụ trách và mốc cần
   chú ý. Không lặp company/site/model/nguồn trong từng khối con.
2. Nội dung đầu trả lời: **đang ở đâu, cần làm gì tiếp, có gì đang chặn**.
   Chỉ nêu cảnh báo thật; trạng thái bình thường dùng chữ trung tính.
3. Mặc định xem là thông tin; bấm hành động mới mở form. Không dựng hàng loạt
   form disabled hoặc đưa mọi khả năng vào một menu Thao tác chung.
4. Một hành động chính ở mỗi ngữ cảnh. Không bắt buộc phải có nút màu xanh
   khi hồ sơ chỉ cần tra cứu. Hành động độc lập vẫn có điểm vào có tên rõ.
5. Phân biệt đọc kết quả cũ với ghi bổ sung hồ sơ. Có ca Customer accepted
   vẫn `can_log_time=true` trong runtime: giữ Bổ sung giờ công khi server cho
   phép, không tự coi nghiệm thu nghĩa mọi ghi chép đã xong.
6. Chuyển giữa M04 và M03 có ngữ cảnh quay lại máy/kỳ/dòng vừa mở; giữ filter,
   phân trang và nội dung chưa lưu. Không mở một workspace có cả danh sách
   khác trong dialog lớn chỉ để đọc một công việc.

### Hồ sơ máy M04: bốn mục rõ mục đích

Header: **Tên/mã máy · model**, serial và vị trí; trạng thái máy. Mức quan
trọng đầy đủ nằm trong Hồ sơ, tín hiệu ảnh hưởng nghiêm trọng vẫn hiện tại nơi
quyết định. Một hàng liên kết gọn thay ba thẻ số lớn: **3 việc đang xử lý ·
1 kỳ PM cần làm · 1 bất thường**; số minh họa, phải lấy đúng nguồn và quyền.
Không mặc định gợi ý mở toàn workspace PM khi người dùng chỉ xem lịch sử.

| Mục | Câu hỏi người dùng | Nội dung mặc định |
|---|---|---|
| Công việc | Máy đang có việc gì? Trước đây đã sửa gì? | Nhóm Đang xử lý / Lịch sử, tên việc, loại Sửa chữa/Bảo trì/Yêu cầu, ngày có nhãn, KTV, trạng thái. Một dòng là một điểm mở chi tiết |
| Bảo trì | Lần tới khi nào? Lần trước kiểm ra sao? | Kế hoạch hiệu lực tóm tắt, kỳ kế tiếp, danh sách kỳ cũ. Sửa/tạo/kích hoạt plan ở hành động theo quyền, không trộn biểu mẫu plan vào lịch sử kỳ |
| Bất thường | Còn vấn đề gì chưa giải quyết? Ai theo tiếp? | Mô tả, mức độ, người chịu trách nhiệm, hạn, hướng xử lý. Xem finding cụ thể trước khi phân loại hoặc chuyển ca |
| Hồ sơ | Thông số, vị trí, serial, tài liệu/phụ tùng ở đâu? | Thông tin kỹ thuật và cấu hình có nhãn; mã/key nội bộ và nguồn mở thêm; quyền Inventory vẫn kiểm riêng |

Đang xử lý gồm Planned/Assigned/In progress; Technically complete thành
nhóm Chờ nghiệm thu riêng trong cùng bộ lọc. Lịch sử gồm Customer accepted/
Closed/Cancelled. Phân nhóm UI không tự đổi trạng thái của WO, Request hoặc
KPI; hồ sơ thiếu công/bằng chứng được đánh dấu riêng khi có nguồn và quyền.

### Lịch sử công việc theo máy: ưu tiên kết quả

```text
← Danh sách máy
Bơm tuần hoàn · BOM-02-01                    Đang hoạt động
Serial … · Nhà máy …
3 việc đang xử lý · 1 PM cần làm · 1 bất thường

Công việc   Bảo trì   Bất thường   Hồ sơ
Đang xử lý | Lịch sử             Tìm kiếm · Bộ lọc
Ngày thực hiện   Công việc / loại       KTV         Trạng thái
08/12/2026       Xử lý rò cụm phớt       Minh Khôi   Đã nghiệm thu
                 Kết quả gần nhất: …
05/12/2026       Bảo trì định kỳ         Quốc Bảo   Đã nghiệm thu
```

Wireframe dùng ví dụ giả định, không phải ảnh site hoặc kết quả đo UX.
Không có Điều phối/Tác nghiệp/Nguồn lặp trên mỗi dòng. Bấm dòng mở:

- Tóm tắt: nội dung việc, trạng thái cuối, người làm, thời điểm thực hiện,
  kết quả gần nhất từ `Visit.outcome`/evidence đã lưu, không tự sinh kết luận.
- **Các lượt thực hiện**: từng lượt gọn ngày/người/kết quả; mở một lượt mới
  thấy công thực/công tính phí, vật tư, tệp và số đo. Không trộn nhiều lượt
  thành một kết quả giả hoặc tự kết luận callback.
- **Hồ sơ liên quan**: yêu cầu/incident/PM, ca gốc/tái phát, nghiệm thu và
  native source theo quyền. Metadata ID/revision/recorded_at trong nguồn.
- Chỉ có **Tiếp tục xử lý** hoặc tác vụ cụ thể khi còn việc và actor có
  capability. Với ca đã nghiệm thu nhưng còn công, hiện **Bổ sung giờ công**
  ở ngữ cảnh hồ sơ; không đưa Điều phối lên ca đã xong. Nghiệp vụ correction
  nào chưa có command không được tự bổ sung nút sửa trực tiếp.

Ngày danh sách phải có nghĩa: lượt đã kết thúc dùng thời điểm kết thúc lượt,
ca đã nghiệm thu có mốc nghiệm thu riêng; công việc chưa làm ghi Ngày dự kiến.
Nếu thiếu mốc hiển thị Chưa có thời điểm thực hiện, không thay bằng ngày import.
Sắp lịch sử theo mốc nghiệp vụ được công bố, tie-break bằng nguồn ổn định;
giữ recorded_at/creation để kiểm audit trong chi tiết nguồn.

### Chi tiết M03: một công việc, một vùng hành động

Các điểm vào Điều phối/Tác nghiệp/Nghiệm thu/Lịch sử vẫn tồn tại theo vai
trò, nhưng dùng cùng ngữ cảnh nhận diện và chi tiết đọc của một công việc.
Mặc định danh sách vẫn toàn chiều rộng; mở chi tiết có Quay lại.

| Ngữ cảnh | Nội dung cần thấy trước | Hành động hoặc điểm mở |
|---|---|---|
| Chờ phân công | Máy, phạm vi, hạn, thiếu vật tư/điều kiện | Phân công nếu có quyền; bấm mới mở người/slot/kỹ năng/precheck |
| Đã phân công | KTV, lịch, điều kiện chuẩn bị | KTV đúng người Bắt đầu lượt; Điều phối có thể Đổi lịch theo capability |
| Lượt đang chạy | Lượt hiện tại, giờ bắt đầu, thông tin cần thu thập | Tiếp tục lượt; vật tư/bằng chứng có điểm vào gọn, Kết thúc lượt ở cuối nội dung thực hiện |
| Kết thúc lượt, còn công | Kết quả lượt và phần thời lượng chưa phân loại | Ghi giờ công; giữ công thực/tính phí/chờ/di chuyển riêng |
| Đủ điều kiện thử máy | Kết quả chẩn đoán/lượt, thiếu sót còn lại | Ghi kết quả thử máy, sau đó xác nhận hoàn tất kỹ thuật; không gộp với nghiệm thu khách |
| Chờ nghiệm thu | Tiêu chí, số đo, bằng chứng và người có thẩm quyền | Xác nhận nghiệm thu chỉ khi authority hợp lệ; người khác xem lý do chờ |
| Đã nghiệm thu/đóng/hủy | Kết quả và các lượt là chính | Xem hồ sơ; chỉ tác vụ bổ sung/correction được backend cho phép, không hiển thị form điều phối bị khóa |

Ở màn thực hiện chỉ ba mục chính: **Thực hiện · Các lượt · Hồ sơ**.
Thực hiện chứa tác vụ đang chọn; Vật tư và Bằng chứng mở đúng phần bằng nút
có số lượng, không tạo thêm một dãy tab ngang tương đương mọi trạng thái.
Đây không phải wizard khóa bước: người dùng vẫn có thể bổ sung vật tư/tệp/
công của lượt phù hợp. Gợi ý Việc tiếp theo phải xét lượt đang chạy trước,
không ưu tiên Giờ công của lượt cũ chỉ vì form tồn tại trong DOM.

Nghiệm thu có kết quả thử máy + bằng chứng + xác nhận trong cùng màn. Lịch
sử đọc các thông tin đó trực tiếp, không buộc chuyển sang Tác nghiệp. Ca hủy
ưu tiên lý do/mốc hủy nếu có nguồn, không dựng kết quả khôi phục trống.

### Kỳ PM và bất thường M04

- Header kỳ: máy, kỳ/hạn, KTV và trạng thái. Khi có hoãn, giữ cả hạn gốc và
  hạn điều chỉnh ở đây; version/ID/nguồn mở thêm. Không lặp WO và cùng các
  lối Điều phối/Tác nghiệp trong nhiều thẻ.
- Chưa phân công: tóm tắt checklist và **Cần phân công KTV**; đúng vai trò
  mới có Phân công. Chưa bắt đầu lượt: **Bắt đầu lượt ở M03** rồi quay về
  đúng kỳ. Trạng thái không đủ điều kiện có một thông báo và điểm chuyển,
  thay cho toàn bộ form nhập cùng nút disabled.
- Đang kiểm: checklist dạng dòng Chỉ tiêu / Số đo + đơn vị / Đánh giá.
  Ghi chú/lý do mở khi cần; vượt ngưỡng chỉ gợi ý và phải xác nhận finding
  có owner/hạn. Footer tiến độ và Hoàn thành kiểm tra; không thêm Lưu nháp
  nếu chưa có backend lưu nháp kết quả.
- Đã hoàn thành: mở **Kết quả kiểm tra**, ai/lúc nào, số đo và bất thường;
  không gợi ý bắt đầu hoặc điều phối lại kỳ đã xong. Finding còn mở có liên
  kết riêng, không đổi nhãn PM thành chưa hoàn thành vì còn finding.
- Finding: bấm dòng mở chi tiết; Open ưu tiên **Phân loại hướng xử lý**,
  Repair pending ưu tiên **Tạo ca sửa** khi chưa có/được phép hoặc **Xem ca
  sửa** khi đã có. Monitoring/Reviewed hiển thị kết luận/owner/hạn tương ứng.
  Form phân loại chỉ mở khi chọn; không lặp incident/WO/PM thành hàng nút.

### Bản đồ bỏ/chuyển/giữ và kiểm khi triển khai

| Thành phần hiện tại | Đề xuất |
|---|---|
| Menu thao tác trên mọi dòng lịch sử | Bỏ khỏi dòng; mở chi tiết và chọn hành động phù hợp nếu còn capability |
| Tên việc vừa link Form vừa có nút workspace | Dòng mở chi tiết nghiệp vụ; Form trong Nguồn của record đang chọn |
| Form phân công disabled ở ca không sửa được | Bỏ khỏi chế độ xem; giữ lý do và thông tin phân công đã có |
| Ba thẻ số đếm máy / nhãn generic open | Một dòng số có ý nghĩa và bộ lọc tương ứng; số đếm theo quyền |
| Các thông tin model/site/ID/nguồn lặp | Giữ một lần trong header/Hồ sơ/Nguồn; không xóa dữ liệu |
| Capability ghi công/vật tư/tệp/thử máy/nghiệm thu/PM/finding | Giữ nguyên command, scope/role/authority, revision/idempotency và native guards |

Ưu tiên: **lịch sử máy và định nghĩa số đếm → chi tiết công việc dùng chung
→ Điều phối/Tác nghiệp/Nghiệm thu M03 → kỳ PM/finding M04**. Tái dùng query
và bố cục hiện có; chỉ bổ sung projection đọc nếu thiếu result/visit count/
action availability, batch theo trang và sau kiểm quyền parent. Không gọi
execution workspace cho từng dòng hoặc tải tất cả lịch sử để tổng hợp ở UI.

Khi thực hiện, ánh xạ mọi hành động cũ sang điểm vào mới; thử Manager,
Dispatcher, KTV được giao/không được giao và người chỉ đọc; cả ca đã nghiệm
thu còn công chưa ghi. Kiểm nguồn giờ/ngày, zero/null, PM đã xong còn finding,
quay lại đúng bộ lọc và draft, quyền nguồn, và ledger/dữ liệu không đổi khi
chỉ xem. Browser desktop/mobile và ảnh từng bước vẫn phải chạy thật.

Phần khảo sát dưới đây mô tả baseline trước triển khai, không phải bằng chứng
bản bố cục mới đã đạt; xem run hiện hành được dẫn từ tracker.

## 1. Cơ sở và giới hạn khảo sát

- Đọc trực tiếp Edge đang mở, tab công việc 17, `shd.localhost:8000`, tài khoản
  Administrator. Chỉ mở tab, chọn bản ghi/bản báo cáo, đọc form rồi đóng; không
  submit nghiệp vụ, sửa dữ liệu hay quyền. Không thay code ứng dụng trong lượt này.
- [Run rà soát](../evidence/runs/2026-12-11-ui-ux-review-001/result.json) và
  [mục lục ảnh](../evidence/runs/2026-12-11-ui-ux-review-001/steps.json) phân biệt
  quan sát browser với đọc source. Ảnh có thể chứa email người phụ trách nên lưu
  riêng ngoài Git; đường dẫn nằm trong mục lục. Không chép dữ liệu cá nhân vào tài liệu.
- Có 17 ảnh đã kiểm đọc được; hai quan sát đầu M04 thiếu ảnh dùng được do lỗi
  lưu/chuyển ảnh. Giữ artifact lỗi, không chạy lại ca đã xong để bổ sung ảnh.
- Browser gồm hai tab M02, bốn tab M03, hai tab chính/ba tab con hồ sơ M04,
  M08 hiện tại/bản lưu/tài chính/nguồn. Đã mở form tiếp nhận, phân loại, phân
  công, checklist, kết thúc lượt và nghiệm thu. Các form/trạng thái khác được
  kiểm source, không giả định đã thử đầy đủ trên browser.
- Chưa chạy usability với nhân viên thực, mobile, keyboard/screen reader hay
  browser từng vai trò trong lượt này. Mức ưu tiên là đánh giá thiết kế dựa trên
  bằng chứng hiện có; chưa có số đo thời gian thao tác hoặc tỷ lệ lỗi người dùng.
- Không đồng nhất thiết kế nghiệp vụ tương lai với chức năng đang có. Những
  nhánh thiết kế chưa có UI/command không được tính thành chức năng đã triển khai.

Nguồn hiện trạng:
[M02](../../apps/smart_helpdesk/smart_helpdesk/smart_helpdesk/page/shd_intake/shd_intake.js),
[M03](../../apps/smart_helpdesk/smart_helpdesk/smart_helpdesk/page/shd_dispatch/shd_dispatch.js),
[M04](../../apps/smart_helpdesk/smart_helpdesk/smart_helpdesk/page/shd_maintenance/shd_maintenance.js),
[M08](../../apps/smart_helpdesk/smart_helpdesk/smart_helpdesk/page/shd_kpi/shd_kpi.js),
[workspace/form dùng chung](../../apps/smart_helpdesk/smart_helpdesk/public/js/operations.js),
[query theo quyền](../../apps/smart_helpdesk/smart_helpdesk/service_queries.py).
Hash nguồn tại lúc khảo sát nằm trong source-manifest của run; base SHA không
đại diện toàn bộ các thay đổi chưa commit của workspace.

## 2. Chẩn đoán chung

| Vấn đề | Bằng chứng | Hệ quả | Hướng cải thiện |
|---|---|---|---|
| Định danh kỹ thuật đứng trước nội dung | Hash Request/WO/Plan/Occurrence/Finding/Snapshot đứng đầu nhiều dòng và tiêu đề | Phải nhớ hoặc mở nguồn mới biết đang chọn gì | Tên nghiệp vụ + máy/địa điểm làm nhãn chính; ID ở thông tin nguồn/copy |
| Phân cấp thông tin yếu | M04 nhiều thẻ nền/viền tương đương; M08 KPI, metadata, lịch sử và nguồn xếp dọc | Khó tìm việc cần làm tiếp và ngoại lệ | Một vùng làm việc chính; phần hỗ trợ mở theo nhu cầu |
| Lặp ngữ cảnh | Máy/khách/site/hash lặp trong danh sách, chi tiết và thẻ con | Tăng chiều dài và làm loãng cảnh báo | Header ngữ cảnh chung; thẻ con chỉ bổ sung điều mới |
| Ngôn ngữ không đồng nhất | Active, Critical, Owner, Site, Finding, Started, MAIN/PM_MAIN, ISO microseconds | Trộn thuật ngữ nghiệp vụ với cấu trúc triển khai | Nhãn Việt thống nhất; giữ thuật ngữ viết tắt có giải thích khi cần |
| Nhiều form mở cùng lúc | M04 form hoãn luôn nằm trước checklist; M03 các khối bằng chứng/vật tư/kết thúc/giờ công cùng render theo trạng thái | Dễ thao tác nhầm và phải cuộn tìm | Form gọn trong ngữ cảnh, mở đúng hành động/trạng thái |
| Chữ phụ nhỏ và nhiều khung cuộn | operations.js dùng nhiều font 11–12px, danh sách có max-height riêng; header module lặp tên với Desk | Không gian hữu ích ít trên màn 1528×650 CSS px đã xem | Body 14px theo DESIGN.md, tiêu đề gọn, ít vùng cuộn lồng |
| Mặc định mang nội dung nghiệp vụ | Form thử máy có `operating_pressure`, `8.0`, `bar`; kết thúc lượt mặc định đã hoàn thành | Dễ giữ giá trị mẫu thay cho kết quả đo thật | Kết quả thực tế phải nhập/xác nhận; template chỉ định nghĩa chỉ tiêu/đơn vị |

Hai nguyên tắc tham khảo: giúp người dùng nhận ra lựa chọn qua tên/ngữ cảnh thay
vì nhớ mã ([NN/g: recognition](https://www.nngroup.com/articles/recognition-and-recall/));
đưa tùy chọn ít dùng sang tầng chi tiết có thể tìm thấy
([NN/g: progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/)).
Đây là cơ sở cho đề xuất, không thay thế kết quả kiểm với người dùng.

Không kết luận fieldname như `subject`, `priority` luôn hiện ra màn hình chỉ vì
có trong DOM: chúng còn nằm trong tooltip. Ảnh form tiếp nhận không thấy các tên
này như một dòng thường. Cần căn cứ ảnh/computed visibility khi sửa vấn đề hiển thị.

## 3. Quy tắc nhận diện dùng chung

| Đối tượng | Nhãn chính đề xuất | Dòng phụ / khi trùng tên | Giữ trong chi tiết nguồn |
|---|---|---|---|
| Thiết bị | Máy nén khí · DEMO-M03-EQ01 | Serial · địa điểm | ID thiết bị, cấu hình đầy đủ |
| Yêu cầu | Kiểm tra tiếng rung máy nén | Máy · khách/địa điểm · trạng thái/SLA | Request ID, incident, sự kiện |
| Gói công việc | Kiểm tra tiếng rung / Bảo trì máy nén | Máy · người làm · lịch | WO ID, loại nguồn, package_key, revision |
| Kế hoạch PM | Bảo trì máy nén · 7 ngày/lần | Máy/địa điểm · hiệu lực | Plan ID, phiên bản, checklist gốc |
| Kỳ PM | Bảo trì DEMO-M03-EQ01 · hạn gốc 14/12/2026 | Hoãn đến 15/12 · trạng thái | Occurrence ID, period_key, plan_version |
| Bất thường | Rung cao tại đầu nén | Máy · mức độ · owner · hạn | Finding/Incident/WO ID và liên kết |
| Người | Thu Hà | Kỹ năng/nhóm; email phụ khi cần phân biệt trùng | User ID/email đầy đủ theo quyền |
| Lượt tác nghiệp | Lượt 1 · 07/12 · Đang thực hiện | Thời gian/kết quả | Visit ID và thời điểm đầy đủ |
| Hợp đồng | SLA mẫu · phiên bản hiện hành | Loại dịch vụ · hiệu lực · phạm vi | Agreement ID, version và căn cứ áp dụng |
| Báo cáo đã lưu | Báo cáo 30/11–07/12 · Bản 2 | Dữ liệu đến 07/12 00:22 · Báo cáo tạm | Snapshot ID, công thức, watermark, lineage |
| Vật tư/kho | Tên vật tư · mã hàng; tên kho | Đơn vị và vị trí | Reservation ID, Stock Entry và ledger |

Không đổi khóa chính, naming series, lịch sử hay URL nguồn chỉ để đẹp giao diện.
Mã máy/serial và mã chứng từ doanh nghiệp có nghĩa vẫn được hiển thị/tìm kiếm;
hash nội bộ không làm nhãn chính. Không tạo mã rút gọn giả rồi coi là định danh
duy nhất; nếu cần phân biệt thì dùng ngữ cảnh hoặc mở ID nguồn để đối chiếu.

Dropdown phải tìm theo tên, mã, serial và ngữ cảnh phù hợp; sau chọn vẫn hiện tên
đã chọn, không trở lại hash. Nhãn được giải quyết trong đúng phạm vi được đọc;
không dùng truy vấn bỏ quyền để lấy tên. Tải theo lô, tránh một request cho mỗi
dòng; khi tên không khả dụng hiện trạng thái phù hợp và mã nguồn theo quyền,
không để trống hoặc lộ tên khách/site ngoài scope. Tên giống nhau phải có dòng
phụ để phân biệt. Không tự thay lựa chọn khi refresh hoặc đổi trang.

## 4. M02 — Tiếp nhận và SLA

### 4.1. Từng tab và vùng thông tin

| Vùng hiện có | Nhận xét | Bố cục đề xuất | Chức năng được giữ |
|---|---|---|---|
| Đang mở: thẻ SLA | Các số tổng/trễ/chờ hữu ích; mô tả và tiêu đề chiếm chiều cao | Dải tổng hợp gọn, chọn để lọc; trạng thái lọc đang chọn rõ | Tổng, trễ phản hồi, trễ khôi phục, chờ; các trạng thái còn lại trong bộ lọc |
| Đang mở: danh sách | Hash đầu dòng; mỗi yêu cầu bốn–năm dòng lặp ngữ cảnh | Nội dung là tiêu đề; máy/địa điểm một dòng; trạng thái + hạn cần xử lý một dòng | Search, SLA filter, owner, ETA, phân trang, chọn yêu cầu |
| Đang mở: chi tiết | Khách/site/máy lặp; timeline và các nút cùng mở | Header yêu cầu + SLA; hành động tiếp theo; các mục Thông tin, Tiến trình, Liên quan | Hai hạn phản hồi/khôi phục, ưu tiên, owner, chờ và các mốc nguồn |
| Lịch sử | Có tách tab và status filter; vẫn trình bày như ca đang xử lý | Ưu tiên kết quả cuối, ngày/lý do/người đóng; timeline mở khi xem | Closed/Cancelled/Rejected/Duplicate, tìm kiếm, phân trang, native source |

Không gộp SLA phản hồi và khôi phục thành một “hạn xử lý”. Khi ca trễ phản hồi
và chưa phản hồi, nút Phản hồi khách cần dễ thấy; khi đã nghiệm thu và đủ điều
kiện, Đóng yêu cầu là hành động chính. Các nút không thực hiện được có giải
thích ngắn theo trạng thái/quyền, không biến mọi lệnh trong catalog thành nút.

### 4.2. Từng form

| Form | Vấn đề / quan sát | Cách trình bày đề xuất; dữ liệu vẫn giữ |
|---|---|---|
| Tiếp nhận — browser UX02-02 | Textarea lớn, các trường một cột; phần giờ phải cuộn ở viewport đã xem | Nội dung ngắn trước; máy/serial và địa điểm thành nhóm Nhận diện; tóm tắt khách/công ty chỉ đọc. Giữ loại dịch vụ và đường tiếp nhận chưa biết máy. Nhóm Thời điểm ghi nhận gọn, vẫn phân biệt giờ khách báo/AIS nhận và cho chỉnh đúng nghiệp vụ |
| Phân loại — browser UX02-04 | Nhãn hợp đồng/owner đã cải thiện; giải thích gợi ý dài và form theo tham số | Tóm tắt yêu cầu; ưu tiên + owner; Quyền lợi/hợp đồng kèm căn cứ gợi ý; lý do bắt buộc. Liên kết sự cố cũ trong mục tùy chọn, vẫn tìm bằng subject/máy/ngày |
| Phản hồi khách — source | Lệnh gồm request, response, occurred_at; request Link có thể lặp hash | Header tên yêu cầu chỉ đọc; nội dung phản hồi là trọng tâm; thời điểm có picker trong nhóm ghi nhận. Không đánh đồng phản hồi với khôi phục |
| Ghi nhận chờ — source | reason, owner, eta đều cần nhưng thiếu phân nhóm theo mục tiêu | Lý do → người theo tiếp → ETA; header cảnh báo chính sách SLA hiện hành vẫn tính thời gian chờ. Giữ owner/ETA và lịch sử khoảng chờ |
| Kết thúc chờ — source | interval là tham số kỹ thuật, người dùng cần nhận ra khoảng nào | Hiện lý do chờ, owner, bắt đầu, ETA của khoảng đã chọn và nút Kết thúc chờ; truyền đúng interval gốc |
| Tạo gói công việc — source | Nguồn đã kế thừa/ẩn và có mục tùy chọn; scope vẫn là trường chính | Tóm tắt nguồn/máy, phạm vi công việc và nút Tạo gói; package_key/required_for_restoration trong Tùy chọn gói với mô tả tác động. Không bỏ khả năng tạo nhiều gói |
| Đóng yêu cầu — source | request read-only + reason; cần rõ điều kiện đóng | Tóm tắt nghiệm thu/chờ còn mở; lý do đóng bắt buộc; nút Đóng yêu cầu. Server vẫn kiểm Accepted và không còn khoảng chờ mở |

Không thêm checkbox “đã gọi khách” thay cho nội dung phản hồi; không tự đóng
request sau khi KTV kết thúc lượt hoặc hoàn tất kỹ thuật.

## 5. M03 — Điều phối và tác nghiệp

### 5.1. Bốn tab

| Tab | Vấn đề | Tổ chức lại đề xuất | Năng lực vẫn truy cập được |
|---|---|---|---|
| Lịch điều phối | Bảy trường lọc trước khi chọn gói, lịch/backlog/inspector cùng cạnh tranh; WO/email lặp | Ngày + KTV + trạng thái ở thanh chính; kỹ năng/khách/gói trong Bộ lọc thêm. Lịch là vùng chính, danh sách chờ có vùng rõ; chọn một gói mở inspector/drawer | Preset hôm nay/3/7 ngày, roster, booking, backlog, tình trạng vật tư, tìm/lọc và liên kết tác nghiệp |
| Tác nghiệp KTV | Danh sách trái dài, các thẻ form xếp dọc; “5 bước” chỉ cuộn trang, khối bên dưới đánh số 1–6 | Mặc định Công việc của tôi theo vai; header ca gọn + việc cần làm tiếp; một vùng form chính theo bước, các phần vật tư/bằng chứng/lịch sử có số lượng và mở trực tiếp | Nhiều lượt, chưa hoàn thành, tệp riêng tư, xuất vật tư, giờ thực/tính phí, thử máy, lịch sử và đi nghiệm thu |
| Nghiệm thu | WO hash/email, thông số và hành động ít phân cấp | Danh sách tên việc/máy/khách; chi tiết gồm Kết quả kỹ thuật, Bằng chứng, Xác nhận khách; banner quyền/trạng thái khi cần | Criteria/measurements, kiểm Contact Authority, ghi nghiệm thu, mở tác nghiệp/native |
| Lịch sử gói | Có filter/paging nhưng tiêu đề ID, khó quét kết quả cuối | Tên việc + máy, trạng thái cuối + ngày nghiệm thu, KTV; chi tiết lịch sử mở theo mục | Customer accepted/Closed/Cancelled, tìm/lọc/phân trang, toàn bộ lịch sử nguồn |

Không ép một wizard tuyến tính ngăn KTV quay lại bằng chứng hoặc bổ sung vật tư.
Các bước hoàn tất có thể mở xem; bước hiện tại nổi bật; điều kiện chặn hiển thị
gần hành động liên quan. Giữ liên kết ca/máy và trạng thái khi chuyển tab hoặc quay lại.

### 5.2. Từng form và thao tác

Các dòng chọn công việc ở Tác nghiệp KTV/Nghiệm thu/Lịch sử gói có chữ tối
`#0f172a` trên nền trắng; hover nền `#f8fafc`, đã chọn nền `#eff6ff`.
Foreground khai báo trên dòng riêng để không kế thừa chữ trắng của nút chính.

| Form / thao tác | Đề xuất | Điều bắt buộc giữ |
|---|---|---|
| Phân công / đổi KTV / đổi lịch — browser UX03-01 | Tên công việc ở header; chọn KTV theo tên/kỹ năng; đề xuất người/slot trước, chỉnh tay trong cùng panel. Một nút Xác nhận; precheck tóm tắt cạnh nút, chi tiết mở thêm | KTV, required_skill, giờ đầu/cuối, expected_revision; server kiểm kỹ năng/booking/vật tư lại khi ghi |
| Gợi ý slot và kiểm điều kiện — source + controls browser | Card gợi ý “Thu Hà · 08:00–10:00 · đủ kỹ năng · vật tư sẵn sàng”; lý do không có ứng viên phải cụ thể | Không biến gợi ý thành tự phân công; không mở quyền roster; phân biệt thiếu quyền/không có slot/thiếu vật tư |
| Bắt đầu lượt — source | Tóm tắt máy/địa điểm/lịch + Bắt đầu lượt; chỉnh thời điểm là tùy chọn dễ tìm | Mốc lúc bấm, override hợp lệ, idempotency và gói được giao |
| Tệp bằng chứng — browser UX03-02 | Đích gắn tệp “Lượt hiện tại” hoặc “Gói công việc”; tên tệp/loại/kích thước dễ đọc, trạng thái tải rõ | Liên kết đúng Visit/WO, private authorization, loại/dung lượng hợp lệ; không biến file private thành public |
| Xuất dùng vật tư — source, trạng thái rỗng đã xem | Bảng tên hàng, kho, còn giữ chỗ, nhập lượng; mở xác nhận trên dòng đang xử lý | Reservation ID truyền ngầm, quantity/uom/expiry, visit Started, quyền kho và Stock Entry nguyên bản |
| Kết thúc lượt — browser UX03-03 | Kết quả + bằng chứng/ghi chú; chọn rõ Hoàn thành lượt / Cần quay lại thay checkbox mặc định có câu phủ định; giờ thực tế nhóm riêng | Outcome, completed boolean theo lựa chọn, bằng chứng, ended_at; lượt chưa xong vẫn giữ nguyên lịch sử |
| Ghi giờ công — source | “Lượt 1 · ngày · thời lượng còn lại”; loại công + giờ thực tế; giờ tính phí ở nhóm riêng với giải thích | Labor/Travel/Waiting, tổng giờ không vượt lượt, actual khác billable; gợi ý không tự xác nhận tính phí |
| Hoàn tất kỹ thuật / thử máy — source | Bảng chỉ tiêu/giá trị/đơn vị; criteria theo máy/quy trình được duyệt; nhập kết quả thật, không điền sẵn giá trị mẫu `8.0` | Criteria, measurements, occurred_at; kiểm bước trước/dự toán bắt buộc; khôi phục không tự nghiệm thu |
| Khách nghiệm thu — browser UX03-05 | Tên việc/máy và kết quả thử chỉ đọc; bằng chứng khách ở vùng chính; thời điểm ghi nhận gọn | Work_order_id, evidence, occurred_at và thẩm quyền Accept tái kiểm server |
| Phân loại tái phát — source, menu incident | Chọn ca gốc qua nội dung + máy + ngày; hiển thị so sánh ca, kết luận và căn cứ | Incident gốc/mới, classification, reason; cùng máy không tự kết luận callback |
| Đính chính khôi phục — source, menu WO | Chọn sự kiện có diễn giải/ngày/người; hiển thị nội dung cũ, lý do và thời điểm cần đính chính | Source_event, WO, reason, occurred_at; append correction fact, không ghi đè lịch sử |

Lưu ý thực tế: form thử máy trong source hiện dùng một chỉ tiêu đơn lẻ; command
generic có bảng `measurements`. Nếu thống nhất UI thành bảng nhiều dòng phải
giữ tương thích payload và kiểm regression, không tuyên bố browser đã có nhiều
dòng chỉ vì backend hỗ trợ. Restore source có mốc dạng input text; cần picker
và nhãn rõ, không mặc định cho rằng mọi timestamp đã được giảm nhập giống Start/Finish.

Các lối sang M05/M06/M07/M09 (vật tư, nhu cầu mua, dự toán, hóa đơn, tri thức)
vẫn giữ tại Liên quan hoặc menu nguồn theo quyền. Chưa kiểm toàn bộ form của các
module đó trong lượt này; không đưa các giao dịch tài chính vào form KTV.

## 6. M04 — Thiết bị và bảo trì

### 6.1. Từng tab

| Tab / vùng | Vấn đề | Đề xuất | Giữ đủ chức năng |
|---|---|---|---|
| Hồ sơ thiết bị: danh mục | Thẻ nhiều dòng/counter; trạng thái Active và Critical tiếng Anh | Tên/model + mã/serial; site; trạng thái; cảnh báo cần chú ý. Bộ lọc tên/serial, criticality, lifecycle | Search, phân trang, chọn máy, các số đếm và hồ sơ |
| Hồ sơ máy: đầu trang | Nhắc lại khách/site/serial và ba tổng số; compatibility rỗng chiếm vùng | Header tên máy, mã/serial, địa điểm, trạng thái; PM gần nhất và bất thường mở có thể chọn. Cấu hình/phụ tùng thành mục mở | Company/customer/site, configuration, compatibility và lịch sử máy |
| Lịch sử công việc | ID WO, INCIDENT/PM_OCCURRENCE, MAIN, nguồn, KTV email và giờ đều hiện | Bảng Công việc · Ngày/lịch · KTV · Trạng thái; nguồn loại việc bằng nhãn; chi tiết nguồn mở thêm | Bộ lọc WO, paging, incident/PM source, tác nghiệp/điều phối |
| Kế hoạch & Lịch sử PM | Plan hash, kỳ #0, version, hạn và hash WO dồn vào mỗi thẻ | Hai mục Kế hoạch hiện hành và Lịch sử kỳ; nhãn máy/chu kỳ/hạn. Hạn gốc và hạn điều chỉnh vẫn nhìn thấy khi có hoãn | Hiệu lực/phiên bản/checklist, kỳ Scheduled/Completed, liên kết mở checklist |
| Bất thường & Ca sửa | Chuỗi Finding → PM → Incident → WO toàn ID, Owner email | Mô tả bất thường + mức độ/trạng thái; owner/hạn; dòng tiến độ ca sửa. Nguồn PM trong mục truy vết | Filter/paging, owner/due, incident/repair WO và điều hướng xử lý |
| Kỳ bảo trì & bất thường: tổng thể | Bộ lọc, sinh kỳ, list, hoãn, checklist, finding kỳ và queue xuyên kỳ cùng màn hình | Giữ tab chính; bên trong hai chế độ Kỳ bảo trì / Bất thường cần xử lý. Chuẩn bị kỳ là hành động phụ phía đầu; chọn kỳ mới mở workspace chi tiết | Toàn bộ list/filter và khả năng đi thẳng tới occurrence/finding từ nơi khác |
| Kỳ đã chọn | Header nhiều ID; hoãn đứng trước checklist; finding kỳ và xuyên kỳ có thể lặp | Header máy/hạn/trạng thái; nội dung Kiểm tra / Bất thường / Lịch sử. Hoãn qua nút hành động; queue tổng tách khỏi form kỳ | WO guard, checklist, findings, postpone audit, bản gốc theo version |

Không dùng số thứ tự bắt đầu từ 1 thay giá trị `period_key` trong command một
cách âm thầm. Nhãn ngày hạn là nhận diện chính; số kỳ kỹ thuật giữ nguyên trong
nguồn. Kỳ đã xong mặc định xem kết quả tóm tắt; vẫn mở đầy đủ từng bước.

### 6.2. Từng form

| Form | Cách cải thiện | Dữ liệu/luồng được giữ |
|---|---|---|
| Chuẩn bị kỳ kế tiếp — browser control, không bấm ghi | Mở panel nhỏ: máy/kế hoạch, hạn kế tiếp, trạng thái tự động; một nút Chuẩn bị kỳ | suggested_next_period, plan version, chống trùng kỳ và PM_MAIN; không đổi job/cutover từ form này |
| Hoãn lịch — browser form đã đọc | Chỉ mở khi chọn Hoãn; so sánh hạn gốc/ngày mới và lý do; lịch sử điều chỉnh mở từ đó | new_due, reason, quyền duyệt, hạn gốc bất biến, mỗi lần hoãn có audit |
| Checklist — browser UX04-05 | Dòng gọn: tên bước, số đo + đơn vị đính kèm, kết quả. Lý do chỉ mở/bắt buộc khi Không áp dụng/Chưa thực hiện; Ghi chú mở khi cần | Giá trị 0 khác trống, min/max/template version, Passed/Abnormal/Not applicable/Not performed, lý do/notes |
| Thêm bất thường — source | Form nhỏ gắn bước đang kiểm: mô tả, mức độ, tên người theo tiếp, hạn có picker; sau lưu nháp hiện dòng tóm tắt có sửa/xóa | Các finding có description/severity/service_owner/due_at; ít nhất một finding khi có Abnormal; không tự đóng sau hoàn PM |
| Hoàn thành PM — browser control, không ghi | Tóm tắt bước chưa đánh giá/bất thường trước nút xác nhận; thời gian tự động và override như hiện có | Checklist đủ, findings, completed_at, WO/visit/quyền hợp lệ; không tự hoàn gói kỹ thuật |
| Phân loại bất thường — source | Chọn thẻ bất thường rồi mở hướng xử lý và căn cứ; không mở sẵn form trên mọi dòng | Repair/Monitor/No fault và reason; incident/finding audit, quyền người phân loại |
| Tạo gói sửa / đi điều phối — source | Nhận diện bằng mô tả bất thường và máy; nếu đã có gói thì Mở ca sửa, tránh trông như tạo mới | create_work_order đúng incident; chống trùng; liên kết sang M03; gói và kỳ PM riêng |
| Tạo/sửa hồ sơ máy — source native/generic | Form nghiệp vụ: nhận diện, vị trí, mức quan trọng; cấu hình mở thêm; preview nội dung trước lưu | Company/customer/site, equipment_code/model/serial, configuration, lifecycle/version theo command có sẵn |
| Tạo/phiên bản kế hoạch PM — source native/generic | Chọn máy theo tên, ngày đầu/chu kỳ; checklist có bảng tên bước/loại đo/đơn vị/min/max; JSON cho công cụ kỹ thuật có quyền | Key từng bước, template snapshot, plan version, first_due/interval, owner; activate/revoke có trạng thái và căn cứ |

Hai form master cuối hiện còn đường native/generic `Tạo hồ sơ nghiệp vụ`;
`openMaster` chuyển field JSON thành Code editor. Chúng chưa phải form PM thân
thiện đã quan sát trên trang chính. Đề xuất bảng checklist là cải thiện UI cho
khả năng hiện có, cần kiểm serialization; không bỏ native list/menu kỹ thuật.
Kết quả PM Completed trong source hiện có dòng dùng step.key thay step.label:
cần ưu tiên nhãn bước và giữ key ở chi tiết để lịch sử cũng dễ đọc như lúc nhập.

## 7. M08 — Báo cáo và KPI

M08 hiện **không có các tab Tổng quan/Tài chính/Lịch sử riêng**. Nó là một trang
dài gồm bộ lọc, metadata, bốn nhóm KPI vận hành, tài chính, revision và drill-down.
Các tab dưới đây là đề xuất tổ chức, không mô tả chức năng đã triển khai.

| Khối hiện tại → vị trí đề xuất | Vấn đề | Cách tổ chức và dữ liệu giữ lại |
|---|---|---|
| Bộ lọc chung | Sáu trường + preset + refresh/create, chọn bản lưu lại thấy hash/ISO rất dài | Kỳ nhanh + phạm vi gọn; bộ lọc nâng cao cho company/customer/site và giờ chi tiết. Tách chế độ Hiện tại / Bản đã lưu; báo rõ khi thay kỳ chuyển về live |
| Bốn KPI → Tổng quan | Mỗi card có đoạn giải thích và ba nút; nhiều mục có độ nổi như nhau | Tỷ lệ + tử/mẫu + số ngoại lệ cần chú ý ở card; chọn card/badge để mở danh sách nguồn cùng ngữ cảnh. Định nghĩa mở từ tên chỉ số |
| SLA phản hồi / khôi phục | Dễ bị hiểu thành cùng SLA; mã classification trong nguồn chưa Việt hóa | Giữ hai chỉ số riêng, thiếu deadline/đang chờ rõ; nhãn Đạt/Trễ/Thiếu mốc. Giữ policy thời gian chờ và cohort/as_of |
| FTFR | Diễn giải dài, N/A dễ hiểu là 0; cửa sổ chờ rất quan trọng | Hiện tỷ lệ và số mẫu, Chờ đủ thời gian/Thiếu cửa sổ/Tái phát là badge có nguồn. N/A → Chưa đủ dữ liệu, không vẽ thành 0% |
| PM | Gốc/điều chỉnh và finding đều cần nhưng dồn trên card; nút “Kỳ PM trong hạn” gọi bucket ALL | Tỷ lệ theo hạn gốc là chính; tỷ lệ theo hạn điều chỉnh phụ rõ nghĩa. Đổi nhãn bucket ALL thành Tất cả kỳ PM; giữ hoãn/quá hạn/finding mở |
| Tài chính → mục Tài chính theo quyền | Doanh thu/chi phí/thu tiền/nháp hủy cùng một khối nhiều chữ; live và bản lưu chưa giải thích nhất quán | Doanh thu, chi phí, công nợ/thu tiền có nhãn riêng; nháp/hủy trong nhóm chứng từ. Giữ thiếu giá vốn, provisional contribution, tình trạng tích hợp và từng nguồn |
| Lịch sử revision → Bản đã lưu | Dropdown và danh sách cùng lặp hash/giờ/tỷ lệ; lineage dài | Bảng kỳ/bản/ngày dữ liệu/trạng thái; chọn một bản mở summary + So với bản trước. ID/watermark/formula/source_events trong Chi tiết nguồn |
| Drill-down → panel nguồn của chỉ số | Bảng nguồn tự hiện phía cuối, cách xa nút đã bấm, tên SLA_RESPONSE/ALL/MISSING kỹ thuật | Mở bên cạnh hoặc màn chi tiết trên màn nhỏ; tiêu đề Việt + bộ lọc ngoại lệ; tên việc/máy chính, mã nguồn phụ. Giữ bucket/pagination/open source |

### 7.1. Từng form / hành động

| Form / hành động | Đề xuất | Ràng buộc |
|---|---|---|
| Chọn kỳ và scope | Preset ngày/tuần/tháng, phạm vi tóm tắt; mở tùy chỉnh có picker; Áp dụng/Xóa lọc nhất quán | Không đổi kỳ bắt đầu bao gồm/kết thúc không bao gồm; timezone rõ; giữ scope được cấp quyền |
| Chọn bản đã lưu | Tìm theo kỳ/ngày tạo/phiên bản; luôn hiện tên đã chọn | Refresh giữ đúng snapshot; Hiện tại phải khác Bản mới nhất theo kỳ; không tự tráo số khi chưa giải thích |
| Tạo bản báo cáo mới | Hiện preview kỳ/phạm vi/mốc dữ liệu/phiên bản sẽ nối rồi xác nhận; dùng tên Lưu bản báo cáo khi đúng nghiệp vụ | Hiện tại nút gọi snapshot_kpis trực tiếp; preview là đề xuất. Giữ auto_revision/idempotency/permission, không sửa bản cũ; Draft vẫn là Báo cáo tạm, không giả trạng thái phê duyệt |
| Xem công thức/nguồn | Tử/mẫu ngay cạnh tỷ lệ; định nghĩa, inclusion/exclusion và watermark mở thêm | Không che lỗi chất lượng dữ liệu, không gộp snapshot metrics và phần đối soát live thành một mốc giả |
| So bản trước / mở chứng từ | So bằng nhãn chỉ số, tử/mẫu và chênh lệch có đơn vị rõ; nguồn có tên/link | Delta đang theo cùng lineage, không tự coi là tăng trưởng tháng trước; quyền finance/native source được tái kiểm |

**Finding UX08-F01:** cùng Administrator, live hiện thông báo tài chính “ẩn theo
phân quyền”, nhưng chọn bản lưu v2 xem được tài chính. Source `get_kpi_dashboard`
chỉ gán finance_payload trong nhánh snapshot, còn `renderFinanceArea` dùng chung
thông báo cho thiếu quyền và thiếu payload. Cần tách thông báo “phần tài chính
của bản đã lưu” / “chưa có bản phù hợp” / “không có quyền”; không giải quyết bằng
cách cấp thêm quyền. Khảo sát này chưa kiểm tính đúng mọi số tiền/ledger.

## 8. Bố cục và tương tác xuyên module

Mô hình hai cột bên dưới là đề xuất ban đầu, đã được OI-D04 thay bằng sơ đồ
một màn ở đầu tài liệu; giữ lại để giải thích phản hồi và quyết định:

```text
Tên module / tab công việc                  Hành động cấp module
Bộ lọc thường dùng          Bộ lọc thêm (n)  Xóa lọc
Danh sách có tên dễ đọc    | Header việc/máy + trạng thái + hạn
và tín hiệu ưu tiên       | Việc cần làm tiếp / điều kiện còn thiếu
                         | Form của hành động đang làm
                         | Tiến trình · Liên quan · Chi tiết nguồn
```

- Một hành động chính cho tác vụ đang làm; thao tác bổ sung ở vùng phụ có tên
  rõ. Cảnh báo trễ SLA, bất thường, thiếu vật tư, chưa có quyền nghiệm thu không
  bị giấu vào Chi tiết nâng cao. Cụm thông tin nguồn được mở/copy khi cần.
- Danh sách dài hỗ trợ tìm, lọc, phân trang trên server; giữ mục chọn, bộ lọc,
  scroll và context khi quay lại. Không chỉ truncate ID rồi gây trùng nhãn.
- Thời gian hiển thị `14/12/2026 08:30`, timezone một lần theo ngữ cảnh; ngày
  tương đối kèm ngày thật khi cần. Chi tiết giữ timestamp chính xác, không đổi
  dữ liệu lưu hoặc ngầm lấy timezone máy thay site.
- Field label luôn có, placeholder chỉ là ví dụ. Đơn vị ở cạnh số đo, không
  biến thành ô nhập nếu theo template. Lỗi ngay trường liên quan, giữ dữ liệu
  nhập khi server từ chối; phân biệt chưa lưu/đang gửi/đã ghi/thất bại.
- Giữ xác nhận bỏ thay đổi, chống double-submit và idempotency. Khi stale
  revision, giải thích dữ liệu đã đổi và cho tải lại có kiểm soát; không tự
  gửi lại lệnh có dữ liệu mới hoặc mất bản nhập.
- Theo OI-D04, desktop và màn hẹp đều dùng danh sách → chi tiết riêng có Quay
  lại, không ép hai cột. KTV trên điện thoại ưu tiên ca đang làm, nút bấm đủ lớn,
  camera/file và số đo dễ nhập. Đây là thiết kế cần test, chưa có mobile PASS.
- Đảm bảo bàn phím chọn được từng dòng/tab, có focus rõ và quay về nút mở sau
  đóng form; lỗi/loading có thông báo hỗ trợ công nghệ đọc màn hình. Không
  dựa riêng màu đỏ/xanh để diễn đạt trạng thái. Cần kiểm contrast thực tế.
- Tiếp tục dùng [DESIGN.md](../../DESIGN.md): Inter, body 14px, nền trắng/slate,
  primary xanh cho hành động chính, nhịp 8px và card radius 12px. Gộp CSS dùng
  chung trong app theo component, giảm inline style lặp, giữ Frappe core nguyên bản.

## 9. Không mất chức năng và thứ tự thực hiện đề xuất

| Lát | Phạm vi | Vì sao / đầu ra kiểm được |
|---|---|---|
| U0 — nhận diện chung | Label DTO/Link/list/chi tiết, tiếng Việt, thời gian, component ngữ cảnh | Giải quyết ID trên cả bốn module; giữ raw ID trong payload và nguồn, regression scope/search/trùng tên |
| U1 — M04 | Hồ sơ gọn, workspace kỳ, checklist điều kiện, queue bất thường riêng | Tách nhiều tác vụ đang dồn; kiểm xuyên PM → Finding → Incident → Repair WO |
| U2 — M08 | Hiện tại/bản lưu rõ, tổng quan/tài chính/lịch sử/nguồn có vị trí riêng | Giảm trang dài, sửa nhãn bucket ALL và thông báo finance, giữ cohort/snapshot/permissions |
| U3 — M02 | Queue/detail gọn, form theo ngữ cảnh | Kiểm receive → triage → response/wait → create WO → close cùng lịch sử |
| U4 — M03 | Điều phối/inspector, tác nghiệp theo trạng thái, thử máy không điền mẫu | Rủi ro tương tác nhiều nhất; kiểm nhiều lượt/vật tư/file/công/thử máy/nghiệm thu/correction |

Thứ tự M04 → M08 → M02 → M03 giữ ưu tiên trước đây của người dùng; U0 là phần
nền cần thiết trước khi làm từng module, không phải đợt chỉ đổi màu/font.
Không viết lại framework hoặc backend nghiệp vụ toàn bộ để thay bố cục.

Các cổng khi triển khai (lượt phân tích chưa chạy); kết quả triển khai hiện
hành được ánh xạ tại [acceptance](../delivery/operations-input-assist/acceptance.md):

| ID | Tiêu chí cần kiểm |
|---|---|
| UX-ID | Tìm/chọn theo tên/mã/serial, tên trùng phân biệt được; sau chọn/làm mới không trở về hash; revoked/cross-scope không lộ label |
| UX-NAV | Từng năng lực trong các bảng form vẫn có đường vào đúng vai trò/trạng thái; native secondary lists còn trong menu; deep-link nguồn hoạt động |
| UX-FORM | Required/conditional/zero/null/timezone/override đúng; giá trị đo không bị điền mẫu; dữ liệu nhập được giữ khi lỗi hoặc chuyển bước hợp lệ |
| UX-WRITE | Payload/command cũ tương thích; double-click/retry/stale version không sinh trùng; server vẫn kiểm quyền/authority/booking/stock |
| UX-PM | Hoãn giữ hạn gốc, checklist theo version, bất thường theo tiếp độc lập, liên kết ca sửa đúng; completed xem được nhãn lịch sử |
| UX-KPI | Tỷ lệ/tử mẫu/N/A/FTFR window/PM original không đổi nghĩa; bucket label đúng; bản lưu/hiện tại và dữ liệu tài chính được giải thích theo mode/quyền |
| UX-ACCESS | 1366×768, desktop đang dùng, tablet và mobile; bàn phím, focus, lỗi/loading/empty; không che hành động quan trọng hoặc phát sinh cuộn ngang ngoài ý muốn |
| UX-DATA | Baseline record IDs giữ nguyên, không rename/delete/migrate lịch sử; chỉ giao dịch synthetic mới trong test site riêng; không sửa live để lấy PASS |

Bảng này bổ sung tiêu chí UI, không thay acceptance nghiệp vụ module và
[OI acceptance](../delivery/operations-input-assist/acceptance.md). Cần đánh giá
lại với người tiếp nhận/điều phối/KTV/quản lý khi có bản tương tác; không gán
tỷ lệ cải thiện thời gian hoặc sự hài lòng khi chưa đo.

## Home và tính nhất quán của Desk — OI-D08

Home `shd-home` trình bày bốn số lượng có nguồn theo scope và các module có
quyền truy cập. Mỗi module có tên, mục đích và số hồ sơ đọc được. Bộ lọc company
áp cho số liệu Home. M01 `shd-customers` có tab hợp đồng/địa điểm/thẩm quyền;
M10 `shd-administration` có tab grant/thẩm quyền/biên nhận/nhật ký. Từng trang
có company, tìm kiếm, trạng thái, phân trang 20 dòng và mở nguồn. Tạo hồ sơ
dùng `openMaster` hiện có, xuất hiện theo master catalog của tài khoản.

`public/css/desk.css` cung cấp lớp chung theo `DESIGN.md` cho Home, Page
`shd-*`, List/Form của DocType `SHD *`. Sidebar 264px ở desktop, nhãn đầy đủ
và trạng thái đang chọn màu xanh. Trong sidebar expanded, `.item-anchor` cao
tự động theo nhãn/icon, tối thiểu42px, padding dọc8px; nhãn nhiều dòng phải
nằm trọn trong khung link/hàng, không chồng hàng kế tiếp. Icon không co và
label có min-width0 để xuống dòng đúng. Tiêu đề module 28px, mobile 24px, card 12px,
border Slate 200 và nút chính Cobalt. Bảng dài cuộn trong vùng có nhãn/focus.
Các màn M02–M09 tiếp tục dùng controller nghiệp vụ hiện có.

### Contract đọc Desk v1

`smart_helpdesk.desk_queries.overview(company?)` yêu cầu nhân viên, trả
`modules`, `metrics`, `companies`, `company`. Module có id/title/route/
description/count/count_label, chỉ có Page được phép. Count dùng `get_list`
với aggregate dict của Frappe v16 và permission query hiện hành. Request mở
loại Closed/Cancelled/Rejected/Duplicate; ba số WO theo Planned/In progress/
Technically complete. Count không đổi công thức SLA/KPI.

`smart_helpdesk.desk_queries.register(module, tab?, company?, query?, status?,
offset?)` chỉ nhận `customers` hoặc `administration`, kiểm quyền Page và tab.
Response có doctype, cột, items, tabs, offset/has_more và company. Giới hạn
20 dòng, query tối đa 200 ký tự, offset không âm, sắp modified/name. Các cột
được khai cố định phía server. Command/Event chỉ trả tên, loại, actor, thời
điểm và trạng thái/nguồn; payload/result không thuộc response.

Company phải thuộc grant đọc còn hiệu lực, Administrator dùng danh sách
Company được đọc. Tất cả truy vấn hồ sơ và count dùng permission của actor.
M10 có Page manager; authority tab M01 chỉ có manager. Customer/Guest không
được gọi hai API. Không cấp thêm native role hoặc grant khi mở trang.

Home/M01/M10 cập nhật navigation trong migration app. Bốn mục Page trùng chuẩn
được bỏ khỏi sidebar; đường native form/list vẫn ở Mở hồ sơ/menu. Workspace
cũ tiếp tục giữ layout/data của nó; route cũ chuyển một lần sang Home mới khi
Page đã có trong boot permissions. Site chưa sync Page dùng landing cũ tới
khi app được migrate; source dùng chung vẫn có nhánh tương thích này.
Các tiêu chí DS trong acceptance giữ điều kiện kiểm và giới hạn thực tế.

## Form thiết bị/kế hoạch PM — OI-D09

Thiết bị chọn địa điểm trước rồi kế thừa company/customer chỉ đọc. PM chọn
thiết bị trước rồi kế thừa company/customer/site; owner là danh sách có quyền
trên nguồn. Không mở Link Company/Customer/User native trong hai form này.

POST `smart_helpdesk.workflow_assist.master_context(record_type,source)`:

- Chỉ Dispatcher/Manager/Administrator; `record_type` là SHD Equipment hoặc
  SHD PM Plan, source là tên Site/Equipment tương ứng, dài1–140 ký tự.
- Cần native read và SHD operate trên nguồn và Site liên quan; kiểm association
  company/customer. Không đọc danh mục native Company/Customer cho caller.
- Trả `source:{doctype,name}`, `scope:{company,customer,site}`, `site_title`,
  `owners:[{name,label}]`, `suggested_owner`. Equipment trả owners rỗng. PM dùng
  cùng helper owner với triage, chỉ users enabled và loại scheduler/report/job.
- UI chỉ mở lưu sau khi context khớp nguồn hiện tại và owner được chọn hợp lệ.
  Thay/xóa nguồn xóa field kế thừa, khóa gửi; response cũ không ghi đè lựa chọn
  mới. Payload khác scope/source bị chặn tại form; server vẫn tái kiểm register.

Không đổi chữ ký `api.execute(register)`, schema, approval, native permissions
hoặc cơ chế audit/idempotency. Các master khác giữ form riêng hiện có.
