# Phiếu kiểm thử Muse — C01–C06

Status: Active | Scope: C01–C06 browser QA | Updated: 2026-11-30

Phiếu này giữ hướng dẫn batch gốc và đợt bổ sung bên dưới. Trạng thái hiện tại và
kết quả tiếp nhận nằm ở [delivery tracker](../README.md); không dùng trạng thái
chuẩn bị ban đầu để suy rằng Muse chưa chạy.
Mục tiêu là nghiệm thu UI và truy nguồn trên dữ liệu giả, không triển khai production.
Đọc [quy tắc phối hợp](../../governance/testing.md) và dùng tiêu chí chuẩn trong
[acceptance T01–T46](acceptance.md); không cần đọc toàn bộ lịch sử chat.

## Điểm vào và dữ liệu sẵn sàng

| Thành phần | Giá trị |
|---|---|
| Repo Windows | `D:\PROJECT\ERP.SmartHelpDesk` — không phải repo `D:\PROJECT\erpnext`. |
| Branch | `codex/c01-c06-delivery`, có diff chưa commit; lấy code_ref/file hashes trong result của prep run. |
| Runtime | WSL `Ubuntu-24.04`, user `shd`, Bench `/home/shd/frappe-bench`; Frappe 16.33.1 / ERPNext 16.34.2. |
| Site browser | `shd-test.final.localhost`; mở `http://shd-test.final.localhost:8000/desk` trên browser của máy người dùng. |
| Dữ liệu thật của lượt QA | [scenario-inputs.json](../../evidence/runs/2026-11-30-muse-prep-001/scenario-inputs.json). Ký hiệu `materials.work_order` bên dưới nghĩa là lấy đúng trường đó trong JSON. |
| Preflight đã chạy | [result.json](../../evidence/runs/2026-11-30-muse-prep-001/result.json): chỉ chứng minh trạng thái đầu và scope A/B bằng native reads, không phải kết quả Muse/browser. |
| Tài khoản | Lấy `users` trong JSON: keeper, purchasing, accounting, manager, dispatcher, tech_a, tech_b. Hai KTV có grant khách/site riêng, không có Finance. |
| Password | Đọc file riêng `/home/shd/.shd-browser-password` qua kết nối đã được cấp; không gửi nội dung file vào report/chat. |
| Hạn dữ liệu | Xem `valid_until` và thời điểm estimate/hold. Nếu hết hạn, báo cần seed lại; không tự gia hạn record để vượt guard. |
| Múi giờ site | `Asia/Ho_Chi_Minh` (UTC+7); timestamp naive trong fixture là giờ site. API cần offset phải gửi giờ có offset. |
| Bằng chứng Muse trả | Run mới, ví dụ `D:\PROJECT\ERP.SmartHelpDesk\docs\evidence\runs\2026-11-30-muse-ui-001\`; không ghi đè prep result hoặc run trước. |

Chỉ dùng dataset này khi Codex đã kết thúc kiểm tra tự động và trả server về site
`shd-test.final.localhost`. Nếu thấy site/build khác hoặc có bên khác đang ghi,
báo BLOCKED và tiếp tục phần đọc độc lập; không tự kill process lạ.

Preflight qua SSH/terminal của máy người dùng, từ PowerShell:

```powershell
wsl -d Ubuntu-24.04 -u shd --cd /home/shd/frappe-bench -- env PATH=/home/shd/.local/bin:/usr/local/bin:/usr/bin:/bin bench --site shd-test.final.localhost list-apps
wsl -d Ubuntu-24.04 -u shd --cd /home/shd/frappe-bench/sites -- /home/shd/frappe-bench/env/bin/python /mnt/d/PROJECT/ERP.SmartHelpDesk/scripts/tests/check_muse_qa.py /mnt/d/PROJECT/ERP.SmartHelpDesk/docs/evidence/runs/2026-11-30-muse-prep-001/scenario-inputs.json
```

Lệnh thứ hai dành **trước khi thử**. Sau khi test đã đổi dữ liệu, precondition ban
đầu có thể không còn đúng; không dùng nó để kết luận app lỗi hoặc tự reset site.
Nếu cần server và cổng 8000 đang rảnh, chạy foreground trong phiên SSH giữ mở:

```powershell
wsl -d Ubuntu-24.04 -u shd --cd /home/shd/frappe-bench -- env CI=1 PATH=/home/shd/.local/bin:/usr/local/bin:/usr/bin:/bin bench --site shd-test.final.localhost serve --port 8000 --noreload
```

Redis theo `sites/common_site_config.json` và realtime port 9000 phải đang chạy;
thiếu dịch vụ thì báo rõ, không tự sửa cấu hình. Asset sau thay đổi cần build ở
Bench rồi reload; hard refresh đơn thuần có thể giữ version URL cũ của Frappe.
Không giả định SSH làm localhost của browser máy riêng trỏ về máy này.

## Phạm vi thao tác

Được đăng nhập các test account, đọc nguồn và thực hiện command/native document
trên đúng ID trong input; được upload file `count-evidence.txt` của prep run làm
bằng chứng tổng hợp cho count. Được chụp ảnh, lưu report và đọc kiểm chứng có giới hạn.
Không được sửa code, cấp thêm role/grant, đổi policy/thuế, mở tunnel, public app,
đụng site live hoặc chạy runner dựng lại site đang kiểm thử. Fixture tài chính đã
được seed qua API, gồm quyết định khách; việc đó không chứng minh portal A01 chạy.

## Bảng thực thi

Thực hiện M01–M04 theo thứ tự, M05–M06 theo thứ tự, M07–M10 theo thứ tự.
Nhánh tài chính/catalog có thể độc lập. Tên command ở đây là tên thật trong
dialog **Thao tác nghiệp vụ / Thao tác dịch vụ**, không yêu cầu gọi API thay browser.

| Ca / độ ưu tiên | Persona, điểm vào và input | Bước thực hiện | Kết quả bắt buộc / bằng chứng |
|---|---|---|---|
| M01 · P0 · T41 | keeper; `/desk/shd-materials`; `materials.work_order` | Đăng nhập, chọn WO, giữ needed_at trong hạn hold, Tải lại. | Plan=2, đã dùng=0, còn cần=2, usable=2, shortage=0. Van actual/held=2/2; Stores actual/held=1/1 (hold khác đã quá hạn). Ảnh bảng + đúng user/WO. |
| M02 · P0 · T12/T13 | keeper; reservation `materials.reservation_on_van` | Từ hàng Van chọn Thao tác → Trả vật tư chưa dùng; quantity=1, đích `materials.stores`, reason có `MUSE-QA`. Ghi một lần. | Một SHD Material Return và native Material Transfer có WO/reservation/reason/actor. Van actual/held=1/1; Stores actual/held=2/1; kế hoạch vẫn2, shortage=1. Ghi IDs nguồn, không có Material Receipt hay Material Use mới. |
| M03 · P0 · T01/T02 | keeper; Giữ chỗ quá hạn; `materials.expired_hold` | Tìm đúng ID (queue có thể có record của run khác), xác nhận quá hạn vẫn held. Release có lý do. | Remaining=0, status Released; stock actual không đổi, Stores available từ1→2. Queue không còn ID này. Không tự release các row khác. |
| M04 · P1 · T15/T27/T42 | tech_a rồi tech_b; WO của M01 | tech_a xem WO được giao và materials; mở nguồn Stock Entry nếu có. tech_b thử URL WO/materials của A. | tech_a thấy vật tư, không thấy giá vốn/IC-04/native entry có valuation. tech_b bị từ chối, không hiện dữ liệu A còn lưu từ phiên trước. Ghi route + user + lỗi. |
| M05 · P0 · T09/T10 | keeper; `count.work_order`, item/warehouse trong `count` | Từ WO chọn `create_stock_count`, counted quantity=1; đính kèm count-evidence.txt riêng tư. `prepare_stock_review` với File ID, reason; giữ review/hash để manager dùng. Thử reserve/consume cùng item/kho. | Draft chưa đổi actual2; hold2 vẫn còn; có Pending Review/freeze. Cấp thêm bị chặn, không làm số đếm thành2. Keeper không có native Submit; không tự cấp Stock Manager. |
| M06 · P0 · T09–T11 | manager khác maker; review và `count.hold` | Thử duyệt count1 khi hold2: phải bị từ chối. Manager release hold có reason, rồi duyệt đúng review/hash/native modified. Thử sửa/delete/cancel count đã gắn review. | Sau duyệt: count submitted, review Resolved, actual1/held0; có evidence/actor. Các đường sửa lịch sử bị chặn. Nếu recount cần đổi, dùng `revise_stock_review`; người recount không tự approve. Lưu count/review/Stock Ledger refs. |
| M07 · P0 · T17/T22 | purchasing; `/desk/shd-purchasing`; `purchasing.work_order` | Tải demand và mở từng nguồn mua từ bảng. | Requested5, PO4, accepted3, rejected1, usable allocated4, còn thiếu1. PO received tổng4 không làm demand Fulfilled. Các link đúng company/demand. |
| M08 · P1 · T20 | purchasing; `purchasing.demand` | Cập nhật ETA thành ngày hợp lệ sau ngày hiện tại, reason có `MUSE-QA`. Kiểm default revision; thử gửi revision cũ trong một dialog khác nếu UI hỗ trợ. | Một update có actor/reason, revision tăng; stale bị từ chối. Không sửa SLA/ETA xử lý khách. Ghi giá trị cũ/mới và event/source. |
| M09 · P0 · T21–T23 | keeper → manager → purchasing → manager → keeper | Trả 1 lỗi theo `purchasing.purchase_receipt`; manager dùng `close_purchase_supply` cho residual PO gốc nếu native return mở lại lượng chưa nhận. Purchasing chuẩn bị supplementary1; manager khác maker approve đúng hash; keeper nhận1 tốt từ PO bổ sung. | Cùng demand gốc, không đổi con trỏ PO gốc. Reject warehouse giảm1, usable vẫn4 sau return, rồi5 sau nhận bù; shortage0 và Fulfilled. Không đặt thêm khi open supply đã đủ. Ghi PR return, PO supplement, approval và receipt IDs. |
| M10 · P0 · T25/T43 | purchasing; PO bổ sung đang draft của M09 | Trước khi manager duyệt, tìm command approve và thử native Submit nếu có nút. | Purchasing không được tự duyệt; native Submit bỏ qua service approval bị chặn. Không thêm role để thử dual-role; fixture dual-role chưa có thì ghi NOT RUN cho biến thể đó. |
| M11 · P0 · T26/T31 | accounting; `/desk/shd-finance`; `finance.work_order` | Tải dữ liệu, mở charge/invoice và kiểm state trước submit. | Draft total120 VND, update_stock=0, charge Allocated, chưa có revenue/GL vì draft. Giá vốn100 được hiển thị cho kế toán, không lấy lượng hàng trả làm chi phí. Ghi SI/charge/source IDs. |
| M12 · P0 · T32/T33 | accounting; `finance.sales_invoice` | Thao tác Bỏ hóa đơn nháp có lý do; lập nháp mới từ cùng WO. Thử submit/delete bản đã bỏ; kiểm charge thuộc nháp mới. | Bản cũ giữ marker/audit, không submit/xóa; charge chỉ mở lại một lần rồi allocate nháp mới. Không có duplicate charge/native stock effect. Giữ cả hai SI IDs. |
| M13 · P0 · T34/T35 | accounting; nháp mới M12 | Submit SI120 bằng native UI, tạo Payment Entry50 rồi70, chọn Cash/account đúng company; refresh công nợ. Thử hủy SI có payment dependency bằng luồng manager nếu cần negative case. | Outstanding70 rồi0; thu tiền không tăng revenue lần nữa; không phát sinh stock issue khi submit SI. Cancel có dependency phải bị native chặn. Không xóa payment để ép test pass. Lưu SI/PE/GL/SLE refs hoặc đánh dấu lớp ledger cần Codex kiểm. |
| M14 · P0 · T38/T40 | tech_a rồi tech_b; `/desk/shd-knowledge`; model và `catalog_title_filter` | Lọc model ACC-R1 và tiêu đề có fixture key. Chuyển account; tải lại cùng filter. | A chỉ thấy `knowledge.published_a`; B chỉ thấy `knowledge.published_b`. Draft/revoked/expired/future không xuất hiện trong catalog hiện hành. Đối chiếu ID, không chỉ đếm row. |
| M15 · P1 · T36/T37 | manager; catalog status Draft | Tìm `knowledge.draft_a`, mở source/version rồi publish; quay lại tech_a, tải lại; manager revoke có reason, tech_a tải lại lần nữa. | Có reviewer khác tác giả; published xuất hiện, revoked biến mất ngay ở lượt fetch mới. Lesson chỉ từ WO Customer accepted, cùng model/scope; biến thể lesson không có fixture thì ghi NOT RUN, không chế record bằng sửa trực tiếp. |
| M16 · P0 · T26/T38/T43 | tech_a và tech_b; `private_file.url` | A mở file riêng tư; B thử đúng URL đó và record Knowledge A. Không đổi is_private/attachment origin để lách quyền. | A đọc được; B không lấy được content. Không chụp credential/network header. Native source/export probes đã có runner; browser không tự thay bằng API PASS. |
| M17 · P1 · T42 | keeper/purchasing; các trang đã tải | Xóa WO filter; thử WO không tồn tại hoặc ngoài scope. Lỗi request phải bỏ bảng cũ. Thử empty catalog bằng tiêu đề không có. | Không hiện success/empty giả khi lỗi; empty có thông báo riêng, không còn dữ liệu WO cũ sau filter trống hoặc denied. Ghi lỗi/stale dễ tái hiện. |
| M18 · P1 · T42 | tech_a; viewport khoảng390×844 rồi desktop | Xem materials và catalog, cuộn bảng ngang, chọn source và dialog phù hợp. Trả viewport về mặc định sau test. | Không có control bị kẹt ngoài viewport; bảng đọc/scroll được, không chồng nút. Một ảnh mobile và một ảnh desktop đủ khi đạt. |
| M19 · P1 · T13/T42 | một write còn hợp lệ, cùng persona | Nếu công cụ Muse hỗ trợ fault mạng, mô phỏng mất response sau gửi/double-click. Kiểm kết quả trước retry; giữ nguyên dialog/payload/key khi chưa rõ kết quả. | Một business/native effect, cùng receipt khi retry; không tạo ý định mới sau timeout chưa đối soát. Không có khả năng fault injection thì NOT RUN, không báo PASS từ click nhanh. Native concurrency/fault suite là bằng chứng bổ sung riêng. |
| M20 · P0 · T41/T46 | toàn batch | Tổng hợp kết quả, trạng thái dữ liệu sau test, các IDs mới và lỗi có bước tái hiện. Nêu rõ phần không chạy. | Giao artifact đủ để Codex review mà không phải thao tác lại toàn bộ browser. Portal A01, human/domain review và model A05 không được gộp vào PASS của C UI. |

M09/M10 dùng cùng PO draft: thực hiện negative M10 trước approval của manager
ở M09. Nếu một nhánh đã tiêu hao dữ liệu, giữ ID/state và báo, không tự chạy lại
fixture cùng thư mục. Gói mới được seed bằng `prepare_muse_qa.py` với run directory
mới; chỉ operator được giao chuẩn bị môi trường thực hiện khi không có người dùng chung.

## Đầu ra cần trả

Tạo `result.json` theo [evidence convention](../../evidence/README.md), thêm
`case-results.json` với `case_id`, `acceptance_ids`, `status`, `actor`, `inputs`,
`expected`, `actual`, `document_ids`, `artifacts`. Lỗi lưu `bugs.json` có mức ảnh
hưởng và bước tái hiện. Screenshot chỉ cần mốc quan trọng/lỗi; console/network log
phải lọc token, cookie, password và traceback có biến. Không ghi đè prep run.

Kết luận ngắn: bao nhiêu ca PASS/FAIL/BLOCKED/NOT RUN, bug nào chặn bàn giao,
đường dẫn artifact và những gì chưa được chứng minh. Codex đọc artifact trước,
chỉ tái hiện ca có bug hoặc bằng chứng thiếu; không mặc định xem lại mọi ảnh.

## Prompt ngắn để giao Muse

> Kiểm thử UI C01–C06 của Smart Helpdesk theo
> `D:\PROJECT\ERP.SmartHelpDesk\docs\delivery\c01-c06\muse.md`.
> Dùng `scenario-inputs.json` được phiếu dẫn tới, kiểm build/site/persona trước.
> Bạn được thao tác dữ liệu synthetic trong site ghi rõ, không sửa code/grant/policy
> hay đụng production. Dùng browser trên máy người dùng cho localhost; tự xác minh
> kết nối thực tế. Chạy batch theo bảng, lưu kết quả/bug/ảnh đã lọc bí mật vào run
> mới trong docs/evidence/runs. Báo blocker, lỗi rõ hoặc kết thúc batch; không gửi
> DOM/ảnh sau từng click. Không coi bước chưa chạy là PASS.

## Đợt bổ sung sau review run muse-ui-001

Đối chiếu [review artifact](../../evidence/runs/2026-11-30-muse-review-001/result.json)
trước khi chạy. Chỉ kiểm các nhánh thiếu trong bảng này, không chạy lại M01–M20.
Dataset gốc đã bị tiêu hao bởi lượt đầu, dù hạn ghi là 02/12/2026 17:51:58 UTC+7.
Codex phải chuẩn bị fixture cô lập mới, file input có ID cụ thể và preflight đạt
cho từng hàng trước khi giao thực thi; bảng này chưa phải một pack sẵn chạy.
Không reset site hoặc sửa dữ liệu gốc để tạo lại điều kiện đầu.

| ID / acceptance | Chuẩn bị bởi Codex | Muse thực hiện qua browser | Tiêu chí và bằng chứng |
|---|---|---|---|
| R01 · M06 / T09–T11 | Kho/item mới actual=2, hold còn hiệu lực=2; keeper tạo kiểm kê count=1, có bằng chứng; checker là manager khác maker. | Trong khi hold vẫn=2, thử duyệt/ghi sổ theo luồng kiểm kê. Chỉ sau khi ghi nhận bị chặn mới giải phóng hold theo workflow và tiếp tục duyệt. | Lần đầu bị chặn do tồn dưới hold, reconciliation chưa submitted, tồn chưa đổi; sau xử lý hold mới ghi sổ được. Lưu hold/count/review IDs, lỗi và trạng thái trước/sau. |
| R02 · M10 / T25/T43 | User synthetic có cả purchasing và manager, PO bổ sung chưa submit do chính user đó tạo; checker thứ hai riêng. Codex cấp role lúc setup, Muse không tự cấp. | Với user hai role, thử tự approve rồi thử native Submit PO để bỏ qua service approval. Sau negative, checker riêng duyệt và submit hợp lệ. | Cả hai đường tự duyệt/bypass bị server từ chối, PO vẫn draft trước checker; actor/reason/hash đúng sau duyệt hợp lệ. Chỉ thiếu nút không đủ chứng minh server guard; nếu UI không thể gửi thao tác thì ghi NOT RUN cho negative server, dẫn native evidence riêng. |
| R03 · M15 / T36/T37 | WO Customer accepted có lesson/source và model/scope A; WO chưa accepted làm đối chứng; author và reviewer riêng; account B ngoài scope. | Tạo lesson từ WO hợp lệ; thử nguồn WO chưa accepted và tự publish; reviewer riêng publish, kiểm A thấy và B không thấy; revoke rồi refresh A. | Lesson ràng đúng nguồn/model/scope; chặn nguồn chưa accepted và tự publish; publish/revoke cập nhật catalog đúng quyền. Lưu source/lesson/reviewer IDs, lỗi và hàng catalog. |
| R04 · M19 / T13/T42 | Một write mới còn hợp lệ, ID/key và số lượng trước rõ ràng; Playwright có route interception thực. | Gửi write một lần; cho server hoàn tất rồi cố ý làm mất response; giữ dialog/payload/key, retry và thử double-click theo khả năng công cụ. | Chỉ một business/native effect; retry trả cùng receipt/ID; số lượng/sổ không nhân đôi, UI hết pending đúng lúc. Không fault được sau commit thì NOT RUN, không thay bằng click nhanh hoặc API test. |
| R05 · M13 / T35 | Trước hết tìm lại bằng chứng cancel từ lượt gốc; nếu không có thì dùng SI/PE synthetic mới có payment dependency, đủ quyền manager. | Thử cancel SI còn payment dependency; không hủy/xóa PE để vượt guard. | Có lỗi từ native guard và SI vẫn submitted, payments còn nguyên. Lưu ảnh/lỗi và IDs. Kiểm tra ledger cuối đã có trong review không thay bằng chứng negative này. |

R04 có thể dùng Playwright `route.fetch()` cho đúng một POST execute của fixture,
đợi phản hồi thành công từ server rồi `route.abort('failed')` để browser mất
response. Chỉ sau đó bỏ interception và retry cùng ý định. Đây là phương án
đề xuất, chưa chạy; kiểm khả năng route trên công cụ thực tế trước. Lọc theo
command và fixture ID, không làm mất response của request khác hoặc ghi headers
chứa cookie/token. Codex đối soát bản ghi/sổ sau batch, Muse ghi browser behavior.

Thu hồi artifact/metadata trước khi tái kiểm: ba file được report gốc dẫn tới
nhưng chưa thấy là `m10-approve-after.png`, `m10-submit-after.png`,
`m13-cancel-after.png`. Nếu có bản gốc, bổ sung ở run mới và dẫn nguồn; không tạo
ảnh mới giả là ảnh cũ. M10 hiện chỉ có bằng chứng nút không được cung cấp, chưa
chứng minh lần gọi server bị chặn. Giải thích timestamp bắt đầu trước fixture
và tổng M20 khác nhau giữa hai JSON bằng phụ lục mới, giữ nguyên báo cáo gốc.

Run bổ sung phải có app-source hash trước/sau và input IDs, timestamp có offset
đúng, kết quả từng assertion (kể cả NOT RUN), một ảnh tại mốc quan trọng/lỗi và
document IDs. Không gửi DOM sau từng click. Không gộp nhánh chưa thử vào PASS
của ca mẹ. Chỉ chạy hồi quy rộng hơn nếu phát hiện bug hoặc code thay đổi.
