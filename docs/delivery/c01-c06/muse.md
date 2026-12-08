# Phiếu kiểm thử browser — C01–C06

Status: Active | Scope: C01–C06 browser QA | Updated: 2026-12-03

**Task hiện hành:** Codex đã sửa và kiểm C-BR-006 → C-BR-005 chỉ đọc.
Đọc mục [kiểm lại hai bug](#kiểm-lại-c-br-006-và-c-br-005--03122026) cuối file
trước các bảng lịch sử. Không giao Muse mới hoặc chạy lại MC06 đã hoàn tất.

**Phạm vi mới nhất02/12:** người dùng không cần thử mạng chập chờn. Không thực
thi R04/M19 về mất response sau commit trong đợt này; giữ NOT RUN, ngoài phạm vi
theo yêu cầu, không PASS và không còn blocker. Hướng dẫn fault mạng bên dưới
chỉ giữ để truy vết kế hoạch cũ, không phải yêu cầu tiếp tục tìm/cài công cụ.

Từ02/12/2026, Codex trực tiếp chạy browser theo yêu cầu người dùng; Muse chỉ dùng
khi được yêu cầu riêng. Giữ đường dẫn file và tên M/R để bảo toàn liên kết, report
Muse cũ và acceptance mapping. Các hướng dẫn giao Muse bên dưới chỉ áp dụng khi
được giao; người thực thi mặc định các ca mới, gồm R01–R05, là Codex.
Mỗi bước phải lưu ảnh màn hình và giải thích nghiệp vụ/thao tác/expected/actual
theo [quy ước evidence](../../evidence/README.md#bằng-chứng-browser-từng-bước).
Không chạy lại ca đã hoàn tất để chụp ảnh bổ sung; dùng fixture mới cho nhánh thiếu.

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
| Branch | `codex/c01-c06-delivery`; mốc bàn giao đã push `71ace0d`. Kiểm Git và app-source hash trước mỗi run mới. |
| Runtime | WSL `Ubuntu-24.04`, user `shd`, Bench `/home/shd/frappe-bench`; Frappe 16.33.1 / ERPNext 16.34.2. |
| Site browser | `shd-test.final.localhost`; mở `http://shd-test.final.localhost:8000/desk` trên browser của máy người dùng. |
| Dữ liệu của lượt QA gốc | [scenario-inputs.json](../../evidence/runs/2026-11-30-muse-prep-001/scenario-inputs.json), đã tiêu hao bởi muse-ui-001. Chỉ xem lại; lượt ghi mới phải tạo input mới. Ký hiệu `materials.work_order` bên dưới nghĩa là trường đó trong input của lượt đang chạy. |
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
```

Lệnh kiểm dataset chỉ dành **trước khi thử** với input mới (xem phần tự kiểm bên
dưới). Sau khi test đã đổi dữ liệu, precondition ban đầu có thể không còn đúng;
không dùng nó để kết luận app lỗi hoặc tự reset site.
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
hưởng và bước tái hiện. Lưu screenshots và steps.json cho từng bước; console/network log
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

R01 đã được Codex thực hiện trực tiếp và PASS ngày02/12/2026 trên fixture mới:
[result](../../evidence/runs/2026-12-02-browser-r01-001/result.json),
[21 ảnh/mô tả từng bước](../../evidence/runs/2026-12-02-browser-r01-001/steps.json).
Đã thấy server chặn count1/hold2 trước release; sau đó manager khác maker release
có lý do và duyệt hợp lệ, actual1/hold0, review Resolved. Không chạy lại R01 trên
fixture đã tiêu hao; giữ hàng R01 dưới đây làm tiêu chí truy vết.

Lượt tiếp theo02/12: [R02/R03 PASS, R05 FAIL, R04 NOT RUN](../../evidence/runs/2026-12-02-browser-followups-001/result.json).
[35 ảnh/mô tả](../../evidence/runs/2026-12-02-browser-followups-001/steps.json)
và [bug C-BR-001](../../evidence/runs/2026-12-02-browser-followups-001/bugs.json)
được giữ riêng; bảng dưới là tiêu chí, không có nghĩa mọi hàng còn chưa chạy.
Không replay R02/R03. R05 đã sửa guard C-D15 và [retest PASS với fixture mới](../../evidence/runs/2026-12-02-browser-r05-retest-001/result.json):
PAYMENT_DEPENDENCY chặn trước native cancel, invoice/PE/reference/charge/GL giữ
nguyên; [11 native tests PASS](../../evidence/runs/2026-12-02-cancel-gate-001/result.json).
Giữ run FAIL cũ để truy vết. Không đổi Accounts Settings. R04 chưa có công cụ network interception sau commit, không
được thay bằng API hoặc double-click nhanh rồi báo PASS.

| ID / acceptance | Chuẩn bị bởi Codex | Thực hiện qua browser (mặc định Codex) | Tiêu chí và bằng chứng |
|---|---|---|---|
| R01 · M06 / T09–T11 | Kho/item mới actual=2, hold còn hiệu lực=2; keeper tạo kiểm kê count=1, có bằng chứng; checker là manager khác maker. | Trong khi hold vẫn=2, thử duyệt/ghi sổ theo luồng kiểm kê. Chỉ sau khi ghi nhận bị chặn mới giải phóng hold theo workflow và tiếp tục duyệt. | Lần đầu bị chặn do tồn dưới hold, reconciliation chưa submitted, tồn chưa đổi; sau xử lý hold mới ghi sổ được. Lưu hold/count/review IDs, lỗi và trạng thái trước/sau. |
| R02 · M10 / T25/T43 | User synthetic có cả purchasing và manager, PO bổ sung chưa submit do chính user đó tạo; checker thứ hai riêng. Codex cấp role lúc setup, Muse không tự cấp. | Với user hai role, thử tự approve rồi thử native Submit PO để bỏ qua service approval. Sau negative, checker riêng duyệt và submit hợp lệ. | Cả hai đường tự duyệt/bypass bị server từ chối, PO vẫn draft trước checker; actor/reason/hash đúng sau duyệt hợp lệ. Chỉ thiếu nút không đủ chứng minh server guard; nếu UI không thể gửi thao tác thì ghi NOT RUN cho negative server, dẫn native evidence riêng. |
| R03 · M15 / T36/T37 | WO Customer accepted có lesson/source và model/scope A; WO chưa accepted làm đối chứng; author và reviewer riêng; account B ngoài scope. | Tạo lesson từ WO hợp lệ; thử nguồn WO chưa accepted và tự publish; reviewer riêng publish, kiểm A thấy và B không thấy; revoke rồi refresh A. | Lesson ràng đúng nguồn/model/scope; chặn nguồn chưa accepted và tự publish; publish/revoke cập nhật catalog đúng quyền. Lưu source/lesson/reviewer IDs, lỗi và hàng catalog. |
| R04 · M19 / T13/T42 | Một write mới còn hợp lệ, ID/key và số lượng trước rõ ràng; Playwright có route interception thực. | Gửi write một lần; cho server hoàn tất rồi cố ý làm mất response; giữ dialog/payload/key, retry và thử double-click theo khả năng công cụ. | Chỉ một business/native effect; retry trả cùng receipt/ID; số lượng/sổ không nhân đôi, UI hết pending đúng lúc. Không fault được sau commit thì NOT RUN, không thay bằng click nhanh hoặc API test. |
| R05 · M13 / T35 | SI/PE synthetic mới có payment dependency, đủ quyền manager; giữ run FAIL cũ. | Thử cancel SI còn payment dependency; không hủy/xóa PE để vượt guard. | Guard C-D15 trả PAYMENT_DEPENDENCY trước native cancel, độc lập auto-unlink setting; SI vẫn submitted, payment/reference/charge/GL còn nguyên. Lưu ảnh/lỗi và IDs. Kiểm tra ledger không thay bằng chứng browser. |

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

## Hướng dẫn người dùng tự kiểm lại bản đã bàn giao

Chọn một mục tiêu: **xem lại kết quả cũ**, **thao tác browser trên dataset mới**,
hoặc **chạy suite tự động**. Các bước dưới là hướng dẫn, không phải bằng chứng
đã chạy lại. Phạm vi nghiệm thu nhóm C và phần còn thiếu xem delivery tracker.

### Khởi động môi trường local

Kiểm tra chỉ đọc ngày 01/12: app đã cài đúng version; MariaDB port3306 mở,
Redis13000/11000 và web8000/realtime9000 đóng. Kiểm DNS từ Python Windows chưa
phân giải hostname test; đây không phải phép thử resolver của Chrome/Edge.
Trước khi khởi động lại phải kiểm port, không chạy thêm process nếu đã có bên dùng.

Khi các port trên vẫn đóng, mở bốn cửa sổ PowerShell, mỗi cửa sổ chạy một lệnh
và giữ mở. Không dùng `bench start` song song với các process này.

```powershell
wsl -d Ubuntu-24.04 -u shd --cd /home/shd/frappe-bench -- redis-server config/redis_cache.conf
```

```powershell
wsl -d Ubuntu-24.04 -u shd --cd /home/shd/frappe-bench -- redis-server config/redis_queue.conf
```

```powershell
wsl -d Ubuntu-24.04 -u shd --cd /home/shd/frappe-bench -- env PATH=/home/shd/.local/bin:/usr/local/bin:/usr/bin:/bin node apps/frappe/socketio.js
```

```powershell
wsl -d Ubuntu-24.04 -u shd --cd /home/shd/frappe-bench -- env CI=1 PATH=/home/shd/.local/bin:/usr/local/bin:/usr/bin:/bin bench --site shd-test.final.localhost serve --port 8000 --noreload
```

Mở Chrome/Edge trên máy Windows tại `http://shd-test.final.localhost:8000/desk`.
Nếu browser không phân giải được, có thể thử `http://127.0.0.1:8000/desk` vì lệnh
web ở trên chỉ định site; xác nhận đúng site/build trước khi ghi. Không sửa hosts
hoặc mở tunnel chỉ để thử. Thiếu dịch vụ hoặc vào nhầm site thì ghi BLOCKED.

### Xem lại kết quả cũ, không tạo giao dịch

Người mới học luồng từ đầu dùng [ca thực hành riêng](../../evidence/runs/2026-12-01-walkthrough-prep-001/scenario-inputs.json).
Setup chỉ provision master/users/kho mở đầu, chưa tạo Request/WO/Charge/invoice.
Các account `learn-*` và password file riêng trong input không thay account Muse.
Tiến độ ban đầu: người dùng tự tạo Request bằng dispatcher, rồi triage áp hợp đồng,
acknowledge, lập WO, khai vật tư/giữ hàng, phân công, duyệt estimate, thực hiện visit,
nghiệm thu và đối soát hóa đơn. Đây là bài thực hành một ca có sẵn1 linh kiện;
nhánh thiếu hàng/mua sẽ học riêng. Customer synthetic có role Desk phục vụ bài học,
không dùng kết quả này để xác minh customer portal production.

Tài khoản lấy từ `users` của input gốc. Mật khẩu nằm trong file riêng
`/home/shd/.shd-browser-password`; người dùng đọc tại terminal riêng nếu cần,
không đưa vào ảnh/report/chat. Không dùng Administrator để đánh giá quyền vai trò.

| Vai trò / trang | Chọn hoặc mở record | Đối chiếu với bằng chứng đã kiểm |
|---|---|---|
| keeper; `/desk/shd-materials` | WO `l92ohoo58l`; return `8896ikrq62`, Stock Entry `MAT-STE-2026-00022` | Đã trả1 bằng Material Transfer; plan vẫn2, đã dùng0. Readiness hiện tại còn phụ thuộc hạn hold, không ép phải giống snapshot ban đầu. |
| manager/keeper; Stock Reconciliation | `MAT-RECO-2026-00001`, review `t6dr5oi04g` | Reconciliation submitted, review Resolved; tại lần review tồn1 và hold0. Không thử submit lại. |
| purchasing; `/desk/shd-purchasing` | WO `la16dfsl4h`, demand `la23qerp63` | Fulfilled, đã phân bổ5; PO gốc `PUR-ORD-2026-00002` Closed, PO bổ sung `PUR-ORD-2026-00003`. |
| accounting; `/desk/shd-finance` | WO `l8mbe10a5b`, SI `ACC-SINV-2026-00004` | SI submitted/đã trả đủ, outstanding0, PE `ACC-PAY-2026-00002` và `00003` lần lượt50/70. SI cũ `00003` đã bỏ nháp. |
| tech_a rồi tech_b; `/desk/shd-knowledge` | model `ACC-R1`, query `0efc9a4d` | A chỉ thấy nguồn A `lak9mo5h2b`, B chỉ thấy nguồn B `lal63mr7g1`; draft đã revoke `lakcrb0vkb` không xuất hiện. Kết quả còn phụ thuộc hiệu lực tại thời điểm xem. |

Số liệu trên là expected đối chiếu run cũ, không phải một quan sát live mới.
Nếu gặp lệch phải ghi thời điểm, actor và ID rồi kiểm nguyên nhân; không sửa dữ
liệu để khớp bảng. GL/SLE đã có native proof; giao diện Paid không tự chứng minh
revenue chỉ ghi một lần.

### Chuẩn bị dataset mới để thử thao tác browser

Chỉ operator chạy setup khi không có phiên QA khác: script thêm bộ record mới,
đồng thời provision test users và đổi password/logout các account test dùng chung.
Lệnh sau không reset site. Thư mục phải mới, script từ chối ghi đè input đã có.

```powershell
wsl -d Ubuntu-24.04 -u shd --cd /home/shd/frappe-bench/sites -- /home/shd/frappe-bench/env/bin/python /mnt/d/PROJECT/ERP.SmartHelpDesk/scripts/tests/prepare_muse_qa.py --site shd-test.final.localhost --output /mnt/d/PROJECT/ERP.SmartHelpDesk/docs/evidence/runs/2026-12-01-muse-prep-002 --password-file /home/shd/.shd-browser-password
```

```powershell
wsl -d Ubuntu-24.04 -u shd --cd /home/shd/frappe-bench/sites -- /home/shd/frappe-bench/env/bin/python /mnt/d/PROJECT/ERP.SmartHelpDesk/scripts/tests/check_muse_qa.py /mnt/d/PROJECT/ERP.SmartHelpDesk/docs/evidence/runs/2026-12-01-muse-prep-002/scenario-inputs.json
```

Chỉ bắt đầu nếu preflight `success=true`, đủ8checks. Dùng IDs trong input mới,
không dùng IDs của bảng xem lại. Chạy M01–M20 theo bảng phía trên; M10 negative
phải thực hiện khi PO draft của M09 chưa được manager duyệt. Nếu mục tiêu chỉ
đóng gap thì dùng R01–R05, không replay toàn batch. Script prep hiện có không
cấp đủ fixture mới cho mọi R: đặc biệt R01 hold khi duyệt, R02 dual-role và
R03 lesson cần Codex chuẩn bị bổ sung; R04 cần công cụ fault injection.

### Các assertion cần xem khi trình diễn nghiệp vụ

| Chủ đề | Thử hợp lệ | Thử bị chặn / điều kiện cần thêm |
|---|---|---|
| Demand/net buy | Đọc allocated và open PO cùng demand; lượng mua mới=max(0,target-allocated-open). Nhận tốt rồi đọc lại. | Không tính hàng lỗi là usable; không mua thêm nếu nguồn mở đã đủ. Không xóa liên kết PO để làm giảm nguồn cung. |
| Estimate theo phiên bản | Trên WO mới còn mở, kế toán/dispatcher đề xuất, customer có authority duyệt; đề xuất mới làm bản cũ Superseded. | Thử duyệt bản cũ/hash cũ và bản hết hạn phải bị chặn. Cần fixture customer Approve Cost; pack C gốc không phải pack đầy đủ cho thao tác này. |
| Acceptance | Chỉ customer có authority Accept và đúng scope xác nhận sau Technically complete, có evidence. | Trước restored hoặc khách B xác nhận ca A phải bị chặn. Không dùng manager role thay thẩm quyền khách. |
| Charge/invoice | Kế toán đối soát nguồn Time Log/Material Use đúng dự toán; xem charge trước khi lập invoice. | Cùng nguồn không tạo charge lần2; sai rate/lượng vượt dự toán bị chặn; Warranty/Goodwill không thu giá bán. |
| M10 scope | Dùng hai profile browser riêng cho tech_a và tech_b; A đọc ca/tài liệu A, B đọc B. | B mở cùng ID/file riêng A phải bị từ chối; quyền Service không tự cho Finance/Inventory. Mỗi test role/grant cần ghi cấu hình thực. |

### Kiểm tra tự động

Các kiểm tra dưới chạy từ repo Windows, không dựng lại site:

```powershell
Set-Location D:\PROJECT\ERP.SmartHelpDesk
python scripts/docs/check_docs.py
python -m unittest discover -s scripts/tests -p 'test_*.py'
python scripts/tests/check_ic02_contracts.py
```

Native/HTTP/concurrency regression dùng runner `scripts/tests/run_bench_checks.py`
với `--delivery` trên **site disposable mới**, không dùng `shd-test.final.localhost`.
Runner mặc định drop/recreate site chỉ định. Chọn port8001 còn trống để không
đụng phiên browser8000; dùng file DB password, không truyền giá trị vào command.
Không chạy chỉ để xem lại bằng chứng đã PASS; chỉ dùng khi cần kiểm code mới hoặc
tái hiện lỗi. Run sẽ tạo evidence mới; không lấy kết quả cũ làm lần chạy hiện tại.

### Ghi kết quả

Mỗi ca ghi ID, user/role, input ID, expected, actual, PASS/FAIL/BLOCKED/NOT RUN,
ID chứng từ phát sinh, ảnh và giải thích từng bước trong steps.json. Giữ nhánh thiếu NOT RUN, kể cả
khi luồng chính đạt. Dùng output run mới, không sửa result của Muse cũ. Xem được
record sau test là kiểm tra trạng thái; không chứng minh lại từng negative/race.

## Muse tiếp quản các luồng C còn thiếu — 02/12/2026

### Mục tiêu, quyền và trạng thái giao

Người dùng yêu cầu Codex bật server rồi giao Muse task kiểm thử chi tiết. Đợt này
Muse tiếp tục **các nhánh browser còn thiếu của C01–C06**, bắt đầu ca mua hàng
đang mở bên dưới, rồi kho/kiểm kê còn thiếu, tài chính, quyền và tri thức. Không
chạy lại cả bộ M01–M20 hoặc các ca đã hoàn tất. Codex ngừng ghi nghiệp vụ vào
fixture này trong thời gian Muse thực thi. Trạng thái giao tại lúc soạn: Prepared;
chỉ cập nhật Dispatched/Accepted khi có bằng chứng thật từ giao diện Muse.

Đọc AGENTS.md, docs/governance/testing.md, docs/evidence/README.md, phần C của
docs/implementation/phan_cong_3_nguoi_hoan_thien_du_an.md, plan.md, acceptance.md
và docs/decisions/c01-c06.md. Các bảng cũ bên trên là lịch sử, không phải danh
sách cần replay. Chính sách đã chọn không cần hỏi lại người dùng.

- Chỉ site `shd-test.final.localhost`, repo `D:\PROJECT\ERP.SmartHelpDesk`.
- Không commit/push, reset/drop/recreate site, migrate, sửa code/core, sửa thuế,
  thay policy, mở tunnel/public endpoint hoặc mở rộng toàn bộ A/B.
- Không sửa role/grant/master dùng chung, không tự gia hạn approval/hold đã hết
  hạn để ép qua guard. Không sửa dữ liệu FAIL hoặc ca đã kết thúc.
- **Loại hoàn toàn mạng chập chờn, mất response, abort/intercept/throttle mạng.**
  R04/M19 vẫn NOT RUN theo yêu cầu, không PASS. Double click thông thường và
  stale revision vẫn trong phạm vi nếu có bước mới và đối soát một hiệu ứng.
- Không sử dụng node tạo ảnh/video hoặc tạo media tốn credit để kiểm UI.
- Được đăng nhập tài khoản thử nghiệm trong input, thao tác nghiệp vụ synthetic
  đúng scope, xem native source, chụp/lưu ảnh và ghi kết quả. Không gửi email,
  thông báo hay giao dịch ra tài khoản/dịch vụ thật ngoài bài kiểm thử.
- Có thể chuẩn bị **business records mới** trong scope synthetic của input hiện
  hành bằng command API/native, ghi rõ chúng là prerequisites và lưu IDs trước
  browser. Không tính bước API đó là browser PASS. Nếu nhánh cần persona/grant
  hoặc fixture chưa có, ghi BLOCKED cụ thể để Codex chuẩn bị; không đổi quyền.

### Server đã phục hồi, kiểm lại trước khi ghi

Ngày02/12 Codex xác nhận WSL trước đó Stopped, MariaDB lên lại; đã bật Redis
13000/11000, web8000 và realtime9000. Native source sau phục hồi được lưu tại
`docs/evidence/runs/2026-12-02-browser-procurement-001/native-after-runtime-recovery.json`.
Browser đã tải lại đúng demand `jk1u0g9u5k`, **Ordered revision5**, tài khoản
`inv-manager-8c1856f3@example.invalid`. Không dựng lại hoặc seed lại ca đang mở.

URL: `http://shd-test.final.localhost:8000/desk/shd-demand/jk1u0g9u5k`.
Dùng browser trên máy người dùng. Localhost máy Muse không tự là localhost máy
người dùng; chỉ dùng forwarding đã tồn tại và kiểm được. Không đoán SSH host/key,
không mở tunnel mới. Nếu không vào được đúng site thì dừng write và báo rõ.

Mỗi run cần Git base/branch/dirty diff digest và app-source digest thực tế.
Branch dự kiến `codex/c01-c06-delivery`, base `71ace0d`; diff chưa commit là một
phần build, không suy base SHA bằng toàn bộ source đang chạy. Không chạy đồng
thời test runner hoặc thay source trong browser acceptance.

### Dữ liệu sẵn sàng để bắt đầu ngay

Input chính:
`docs/evidence/runs/2026-12-02-browser-inventory-prep-005/scenario-inputs.json`.
Credential chỉ đọc qua SSH/local từ đường `password_file` trong input; không
paste password vào Muse/chat/report/screenshot. Nếu không đọc được file riêng,
báo Codex cần đường credential, không đổi mật khẩu. Account roles lấy đúng JSON.

| Thành phần | ID/trạng thái đã đối chiếu |
|---|---|
| Company/customer/site | SHD Acceptance / ACC Customer A / h6v13f7n8u |
| Model | INV-QA-8C1856F3 |
| WO | h772ad5fk7, Planned, revision2; chưa giao KTV |
| Demand | jk1u0g9u5k, quantity5, Ordered, revision5 |
| Kho tốt/xe/cách ly | Inv 8c1856f3 Stores - SAC / Van - SAC / Reject - SAC |
| Tồn trước nhận | Stores1, Van0, Reject1 tổng hợp có từ opening |
| Hold tốt | ih16th206j, Held, quantity1, remaining1, Stores |
| Allocation | Đã khởi tạo; hold1 được phân bổ cho demand; net cần mua4 |
| MR | MAT-MR-2026-00006, Submitted sau prepare PO, một dòng qty4 |
| PO | PUR-ORD-2026-00005, Submitted; qty4 rate100, chưa nhận |
| Người lập/duyệt | inv-purchaser-8c1856f3@example.invalid / inv-manager-8c1856f3@example.invalid |
| Binding hash | 91ec9d2c81231c713cce4c6642043efac9be3dec9c9214b880a61526a85fbd91 |
| Hạn | Input/hold/grant đến07/12/2026; kiểm giờ thực, không dùng giờ02h cũ |
| Personas | users.keeper / purchaser / manager / tech / customer trong input |

Nguồn Codex đã chạy:
`docs/evidence/runs/2026-12-02-browser-procurement-001/steps.json` (20ảnh),
`document-ids.json`, native-after-po-prepared.json,
native-after-close-short-denied.json và native-after-runtime-recovery.json.
Các ảnh/chứng từ đó chỉ đọc. Đã thử đóng thiếu khi PO còn mở: server từ chối
`Resolve or close pending purchase supply before closing demand short`;
reason trống bị UI chặn. Không gửi lại các bước đó để lấy ảnh.

### Batch 1 — chạy tiếp ngay ca mua hàng đang dở

Giải thích bằng lời dễ hiểu trước mỗi chặng: tổng cần5, có1 tốt, mua4; nhà cung
cấp giao đủ4 nhưng một hàng lỗi thì mới có4 dùng được, vẫn thiếu1 cho ca sửa.

| Mã / acceptance | Persona và bước thực hiện | Mong đợi và đối soát |
|---|---|---|
| MC01 / T18,T22 | Purchasing hoặc manager theo quyền catalog: thử chuẩn bị mua bù cho demand hiện tại khi PO4 đã Submitted và chưa nhận. Lưu form lý do/giá/ngày trước gửi. | Không đặt thêm vì allocated1 + open supply4 đã đủ5. Server từ chối; MR/PO/Demand Supply không tăng, tồn/hold không đổi. Không gọi prepare_primary lần nữa. |
| MC02 / T22,T04 | Keeper mở Nhận và kiểm tra hàng mua, đúng demand/PO00005. Nhập accepted3 rejected1. Trước gửi hợp lệ, thử rejected_warehouse là kho Stores (không có marker rejected) rồi ghi từ chối. | Kho nhận lỗi phải đúng quarantine; lần từ chối không tạo PR/hold/ledger. Nếu đường UI không cho chọn đầu vào sai, ghi chỉ kiểm UI, không giả server proof. |
| MC03 / T22,T41,T42 | Keeper nhận accepted3/rejected1 vào đúng Reject. Chụp form đầy đủ trước gửi. Có thể thực hiện **một double click** trên nút gửi của ý định mới này để kiểm chống gửi lặp thông thường; không fault mạng. | Một PR Submitted duy nhất, accepted3/rejected1; Stores4, Van0, Reject2 (đã có1 opening +1 mới lỗi). Allocated usable4, shortage1, demand Partially fulfilled. PO có thể received đủ4 nhưng demand chưa Fulfilled. Native source chứng minh không double PR/hold. |
| MC04 / T21,T24 | Purchasing sửa ETA bằng command với expected_revision hiện hành, ngày và lý do synthetic. Lưu actor/ETA cũ/mới và consumer trang mua hàng. Thử **phiên bản cũ** ở một ý định riêng khi đủ dữ liệu xác định. | Hiện ETA/actor/reason đúng; stale bị từ chối, không ghi đè ETA mới. Không nhầm ETA là usable supply. Không dùng thời điểm/modified cũ ở bảng này làm phiên bản mới. |
| MC05 / T24,T43 | Purchasing đọc danh sách hành động: không có quyền đóng thiếu. Không cấp thêm manager. Sau đó manager quyết định kết thúc phần thiếu1 khi đã không còn open supply; có lý do rõ và expected_revision mới. | Purchasing không có action; chỉ kết luận UI nếu chưa có server negative. Manager đóng đúng1, state Closed short, closure actor/reason/qty giữ trong audit. Usable vẫn4, không giả5 và không tăng tồn. Không tạo đơn mua bù trên demand đã Closed short. |
| MC06 / T23 | **Nhánh thay thế độc lập, dùng demand mới**: chuẩn bị input tương tự5/1/4, nhận3good1bad; keeper trả1 rejected về NCC, manager đóng phần PO không còn giao, purchaser mua bù1, người khác duyệt, keeper nhận tốt1. Giữ liên kết demand gốc/MR/PO/PR/return/supplement. Không dùng MC05 đã Closed short. | Trả hàng lỗi không trừ usable lần hai; mua bù đúng1, sau nhận tốt shortage0/usable5. Một nguồn phân bổ cho mỗi lượng cung; lưu IDs source-row/receipt. Nhánh nào đã có bằng chứng browser cũ đầy đủ thì chỉ tham chiếu, không replay để lấy ảnh. |

Sau MC03 và MC05 lưu native read mới, không dùng native-before để suy PASS sau
write. Lệnh **chỉ đọc** có thể dùng, thay `<new-file>` bằng tên chưa tồn tại:

```powershell
wsl -d Ubuntu-24.04 -u shd --cd /home/shd/frappe-bench/sites -- /home/shd/frappe-bench/env/bin/python /mnt/d/PROJECT/ERP.SmartHelpDesk/scripts/tests/read_browser_inventory.py --inputs /mnt/d/PROJECT/ERP.SmartHelpDesk/docs/evidence/runs/2026-12-02-browser-inventory-prep-005/scenario-inputs.json --output /mnt/d/PROJECT/ERP.SmartHelpDesk/docs/evidence/runs/2026-12-02-muse-c-remaining-001/<new-file>.json
```

Script đọc hiện có WO/Bin/SLE/holds/uses/returns/visits/demands/allocations và
native MR/PO/PR. Không gọi runner BusinessIntegration/acceptance dựng lại site.

### Batch 2–5 — các nhánh còn thiếu, dùng fixture mới phù hợp

Đối chiếu bằng chứng trước khi tạo mỗi fixture; một dòng sau có nhiều nhánh,
không tính dòng là một test case đã PASS. Lưu từng nhánh vào ma trận coverage.
Được tiếp tục nhánh độc lập khi một nhánh lỗi/chưa có fixture; không dừng cả batch
và cũng không sửa code/quyền để ép PASS. Persona tối thiểu chưa đủ thì báo Codex.

| Thứ tự / mã | Nghiệp vụ và nhánh cần browser proof | Tiêu chí đạt / giới hạn |
|---|---|---|
| 2.1 MC07 C01/T15 | Consume quá hạn; visit đang hoạt động nhưng thuộc WO khác; kho khác company; trả unused khi Closed/Cancelled nếu policy cho phép. Dùng hold/visit mới, đầu vào sai chỉ đổi một điều kiện mỗi nhánh. | Server từ chối đúng guard trước native write; Bin/SLE/use/return/receipt không đổi. Trả unused terminal đúng policy C-D08; không gọi Technically complete là Closed/Cancelled. Không tạo legacy hold sai bằng cách phá metadata để giả có luồng tự nhiên. |
| 2.2 MC08 C02/T04 | Quarantine consume còn thiếu; receipt kho rejected/company sai; tách trường hợp UI không thể chọn và server có input sai. | Không đưa hàng lỗi thành usable qua custom/native; grant đúng không vượt marker quarantine. Native issue quarantine đã PASS G03, reserve/transfer đã chạy G05, không replay các bước đó. |
| 2.3 MC09 C02/T09–T11 | Count>=held, người lập và người duyệt khác nhau; draft đã duyệt rồi bị sửa; native submit/cancel/backdate ảnh hưởng hold. Chỉ thử nhánh chưa có R01/G01 proof. | Draft không đổi ledger; stale hash/tamper bị chặn; native đường rộng không phá cam kết; actor/reason/evidence và SRE/SLE được lưu. Không backdate shared warehouse, không chạy repost/job rộng. Count<hold/release/approve R01 đã xong, giữ nguyên. |
| 2.4 MC10 C03/T25 | PO draft bị đổi nội dung sau binding: người quản lý dùng hash cũ phải bị STALE_APPROVAL; đường tạo quyết định mới/reapprove cần có bằng chứng. Legacy allocation unknown hiển thị null/unknown. | Không sửa DB/hash/binding để cứu flow; nếu UI không có đường prepare decision mới thì ghi FAIL/BLOCKED và giữ draft sai làm evidence. Không làm trên PO00005 đang dùng MC01–05. Unknown khác0. |
| 3.1 MC11 C04/T29,T31 | Ca billable mới: dùng1/trả1, actual hours3/billable2; charge/labor basis rồi prepare invoice draft. Visit prerequisite phải đủ3giờ thật trong input synthetic, không sửa completed visit cũ. | Material cost theo1, không tính phần trả; actual/billable khác nhau đúng; labor cost theo basis3 nếu có; invoice draft chưa GL/revenue, update_stock0 và không xuất kho lần hai. Không ghi time log3h cho visit vài phút. |
| 3.2 MC12 C04/T30 | Warranty đúng entitlement; Goodwill có manager/reason; labor cost chưa biết giữ provisional. | Dòng miễn không thu khách nhưng cost vẫn giữ; wrong entitlement/actor bị chặn; unknown không bị ép0. Nếu thiếu cấu hình hợp lệ, ghi prerequisite BLOCKED, không tự thay policy. |
| 3.3 MC13 C04/T27,T28 | Estimate superseded/expired/revoked; approver/grant hết hiệu lực; VND quantity/rate lẻ và tổng đối chiếu invoice. | Đúng bản binding mới được làm tiếp; nội dung vượt duyệt yêu cầu quyết định mới. Tổng nhất quán precision/rounding đã chốt. Không sửa settings/thuế để làm tròn khác. Ca valid trước đó không cần replay. |
| 3.4 MC14 C04/T35 | Unpaid submitted invoice không dependency: manager cancel hợp lệ; riêng fixture có draft PE, riêng fixture có draft JE phải bị PAYMENT_DEPENDENCY. | Cancel hợp lệ native reversal/reopen charge đúng1, giữ audit/snapshot; dependency invoice/PE/JE/reference/GL/charge không đổi. Submitted PE retestR05 đã PASS, không chạy lại hay unlink payment. Không thanh toán thật/tài khoản ngân hàng thật. |
| 4.1 MC15 C05/T26,T43 | Personas có native role rộng nhưng thiếu SHD scope: wrong warehouse/company/customer, list/form/export/private-file nguồn; đối chiếu đúng scope vẫn dùng được. | Không lộ nội dung/cost/nguồn qua URL/file/export. Chỉ ẩn menu không chứng minh server guard; không Administrator thay persona tối thiểu. Tạo file tổng hợp riêng nếu có quyền, không dùng file cá nhân. |
| 4.2 MC16 C05/T42 | Stale screen, forbidden vs empty, đổi filter/đổi user, double click một write mới (MC03 có thể bao phủ), mobile màn KTV còn thiếu. | Không show success/empty giả, không giữ nguồn người trước sau đổi quyền; một side effect. Chụp viewport đủ control/nút gửi và kết quả; trả viewport về bình thường khi xong. Không mạng chập chờn. C-BR-002/003 giữ FAIL chưa sửa, không gọi tải lại là đã fix. |
| 5.1 MC17 C06/T38 | Corpus synthetic cho model chính và model khác, Published hiện hành, draft/future/expired/revoked, versions và lịch sử. Search/filter model/version/effective date/status/reviewer/source bằng persona KTV A/B/customer/guest phù hợp. | Chỉ nguồn published đúng scope/model/time được cấp hiện hành; lịch sử bản cũ theo quyền, không xóa lịch sử. Ghi ID cụ thể thay vì chỉ đếm row. Dữ liệu SOP gắn nhãn minh họa, không giả domain reviewer. |
| 5.2 MC18 C06/T36,T40 | Lesson sai WO scope/model; revoke Knowledge grant hoặc mất quyền WO nguồn **sau một lần đã đọc**. Dùng user/grant riêng cho ca thu hồi. | Lần đọc/search/file mới không cấp nguồn đã mất quyền, không dùng cache cấp tiếp. Không thu hồi grant đang dùng cho các ca khác; thiếu grant riêng thì Codex chuẩn bị, không sửa role/master. Author tự publish/source Planned/revoke publication R03 đã có, chỉ tham chiếu. |

A05 đánh giá model AI/domain, nghiệm thu độc lập T46, migration/concurrency không
được suy PASS từ browser. Ghi ngoài phạm vi hoặc người phụ trách chưa thực hiện;
không mở rộng làm toàn phần A/B để đóng các mục đó.

### Các ca phải giữ nguyên

- Ca học: Request `lrm5vku72r` Closed, WO `q5segem5qj` Customer accepted,
  invoice00005 Paid120, PE00004=50/00005=70. **Không write/replay.**
- R01/R02/R03; invoice00006 FAIL và invoice00007/PE00007 R05 retest PASS.
- G01 `kqebck2v9d` kho2→xe2→use1→return1, 23ảnh, PASS custody hạn chế.
- G02 `07io070b6r`, 22ảnh, hai visit Completed/use1 mỗi lượt; T07 đạt nhưng
  overallFAIL vì C-BR-002. Không gọi đây là Incomplete.
- G03 `6bgo16mfie`, 18ảnh: trả expired/Technically complete và negative
  return, native quarantine issue Draft00041 bị chặn; PASS trong phạm vi ghi.
- G04 `93cma1gesl`, 24ảnh: visit1 Incomplete, thiếu thật bị chặn, reserve thêm1,
  visit2 Completed, tổnguse2; T08 đạt, overallFAIL vì C-BR-003 date default.

Không gửi lại write của những ca này để lấy ảnh thiếu. Chỉ đọc evidence/source
khi cần xác định coverage. Nếu tái hiện bug trên fixture mới thì dùng run mới.

### Bằng chứng và báo cáo bắt buộc

Tạo run mới `docs/evidence/runs/2026-12-02-muse-c-remaining-001/` nếu chưa tồn
tại; nếu đã tồn tại chọn hậu tố mới và ghi lý do. Không ghi đè run Codex/prep.
Mỗi bước mở màn hình → nhập/chọn dữ liệu → xác nhận → xem kết quả phải có ảnh
thật và mô tả. Không cần ảnh từng phím. Chụp form đã nhập trước submit và kết quả
sau submit; không thay bằng ảnh form rỗng, ảnh cũ hay ảnh dựng.

`steps.json` mỗi entry có case_id, step_id, at có offset, actor/role, route,
purpose giải thích nghiệp vụ tiếng Việt dễ hiểu, action/input, expected, actual,
status, document_ids và screenshot relative path. Lược Chrome tabs/bookmarks
riêng tư, không chụp password/token/cookie. Thiếu ảnh thì ghi thiếu, không replay.

`result.json` theo evidence convention: thời gian thực, C task/acceptance IDs,
source SHA/dirty digest, environment, commands/exit/log refs, từng nhánh
PASS/FAIL/BLOCKED/NOT RUN, giới hạn và overall trung thực. `document-ids.json`
và native before/after cho write/negative quan trọng. `coverage.json` đối chiếu
MC01–18 và từng subcase, nêu đã bao phủ từ run cũ hay thực chạy mới.

Bug file ghi mức ảnh hưởng, tối đa khoảng5bước tái hiện, expected/actual, ID và
ảnh, mốc source; không đoán HTTP/causes khi không đo được. Không paste Error Log
traceback/DB password. Lỗi chặn một nhánh thì ghi rõ, tiếp tục nhánh độc lập.

Tạo `screens.html` xem theo luồng với ảnh và lời giải thích từng bước, cộng
`handoff.md` ngắn: kết quả, bug, nhánh còn thiếu, lý do và file. Bổ sung bản báo
cáo duy trì tại `output/browser-qa-report-2026-12-02/` nếu có đủ công cụ; giữ
bản chụp cũ nội bộ trước thay, đọc builder `_internal/build_report.py` và không
làm mất lịch sử FAIL. DOCX phải render/kiểm từng trang; nếu chưa làm được thì
bàn giao ảnh/index để Codex tích hợp, không tuyên bố Word đã cập nhật.

Muse báo Started sau preflight kết nối thật, báo mốc hoàn tất mỗi batch và bàn
giao file. Tự báo PASS chưa phải Codex đã review. Codex kiểm file/ảnh/native và
cập nhật tracker sau, không đổi status toàn C01–C06 chỉ vì một batch PASS.

## Tiếp tục sau sửa B01 — 02/12/2026

Đây là phần ưu tiên hiện hành, thay input và thứ tự Batch1 ở mục trước.
Người dùng yêu cầu sửa B01, chuẩn bị MC06 và tự gửi task cho Muse. **Prepared**;
không suy rằng Muse đã nhận việc. Chạy browser trên máy người dùng qua SSH hiện
có, đúng test site, không public app/tunnel mới. Nếu dùng Playwright trên máy đó,
ghi rõ headless/headed/version/viewport; không nhầm browser máy Muse với localhost.

### Bối cảnh nghiệp vụ và bản sửa

Một ca sửa cần5 vật tư: đã giữ1 tốt, PO mua thêm4 đã được người khác duyệt.
Nhận3 tốt +1 lỗi chỉ tạo4 dùng được; hàng lỗi vào Reject và không tính usable.
Nhánh MC05: manager chấp nhận kết thúc thiếu1 có lý do, không giả đủ5. Nhánh
MC06 độc lập: trả hàng lỗi cho nhà cung cấp, chấm dứt phần giao tiếp của PO cũ,
mua bù đúng1, người khác duyệt, nhận1 tốt để đủ5. Không làm hai quyết định kết
thúc thiếu và mua bù trên cùng một demand terminal.

B01 sửa theo C-D16 trong inventory.py/procurement.py: keeper vẫn chỉ AIS Warehouse
Keeper + Stock User, scope Service/Inventory, không Accounts User. Native PR nhận
và PR trả chạy qua adapter sau role/scope/PO/PR/company/item/warehouse/quarantine
guards. Native owner/modified_by là Administrator vì posting hệ thống; **SHD
Command và Event phải ghi keeper**, source PR/return đúng. Đó không phải cho phép
đăng nhập Administrator để kiểm browser. Bất cứ đổi actor/scope hoặc mở quyền
Account cho keeper là FAIL, không tự sửa grant. Native4/4 tại
`docs/evidence/runs/2026-12-02-receipt-permission-004/` chỉ là native evidence;
browser sau fix còn NOT RUN.

### Giữ nguyên ca cũ; chỉ ghi vào hai fixture mới

Không ghi lại demand `jk1u0g9u5k` (Ordered revision6, ETA08/12), WO `h772ad5fk7`,
MR00006/PO00005 hoặc run Muse001. Không lặp MC01/MC02/MC04 đã PASS để lấy ảnh.
Ca học `lrm5vku72r`/`q5segem5qj`/invoice00005/PE00004–00005 và các run kho,
R01/R02/R03/R05 giữ nguyên. Không sửa source/evidence cũ, role, master, config,
không commit/push/reset/migrate/site recreation; không mở rộng sang A/B.
R04/M19 và mọi mô phỏng mạng chập chờn/lost response tiếp tục NOT RUN, ngoài scope.

| Nhánh | MC03 kiểm lại + MC05 đóng thiếu | MC06 mua bù độc lập |
|---|---|---|
| Input | `docs/evidence/runs/2026-12-02-browser-inventory-prep-006/scenario-inputs.json` | `docs/evidence/runs/2026-12-02-browser-inventory-prep-007/scenario-inputs.json` |
| Key | 85e11808 | 51faa76d |
| WO | gmnc6lq6fs | grpigjgt1f |
| Demand | gmq1o300od | grqlamov4k |
| Hold gốc | gmqkn063g3 | grqd0i3l80 |
| MR Submitted | MAT-MR-2026-00007 | MAT-MR-2026-00008 |
| PO Submitted | PUR-ORD-2026-00006 | PUR-ORD-2026-00007 |
| Kho | Inv 85e11808 Stores/Van/Reject - SAC | Inv 51faa76d Stores/Van/Reject - SAC |
| Trước browser | Ordered revision5, qty5; allocated1/open supply4; PO4×100; PR0; Stores1/Van0/Reject1 | Ordered revision5, qty5; allocated1/open supply4; PO4×100; PR0; Stores1/Van0/Reject1 |

Mỗi input có users/roles, scope riêng, password_file riêng và `procurement` chứa
IDs/hash. Đọc credential qua SSH vào bộ nhớ; không in/ghi/chụp credential. Không
đổi password. `native-ready.json` cùng thư mục ghi nguồn lúc chuẩn bị; preflight
đọc live revision, grants/expiry, Bin/hold/PR trước ghi. Dữ liệu chuẩn bị bằng
API/native, **không tính các bước mua/duyệt prerequisite là browser PASS**.

### Thứ tự kiểm lại và ảnh bắt buộc

1. **Preflight:** đúng repo `D:/PROJECT/ERP.SmartHelpDesk`, branch
   `codex/c01-c06-delivery`, base HEAD71ace0d và dirty source hash hiện hành từ
   native-ready/result; không chỉ dựa HEAD. Site
   `http://shd-test.final.localhost:8000/desk`. Tạo run mới
   `2026-12-02-muse-c-remaining-002` (nếu tồn tại thì suffix mới). Chụp landing
   an toàn sau login, role/persona và demand/PO; đọc native-before riêng từng input.
   Không coi HTTP ping hoặc SSH là bằng chứng đã dùng được browser.
2. **MC03 trên prep006:** keeper mở demand gmq1o300od, Nhận hàng mua;
   PO00006, accepted3/rejected1, đúng Reject. Chụp form đầy đủ **trước gửi**.
   Một ý định mới được thử hai click liên tiếp thông thường, không fault mạng;
   nếu tool không thực hiện được thì ghi NOT RUN cho double click. Chụp kết quả
   và PR Submitted; native phải có đúng1 PR nhận, accepted3/rejected1, Stores4,
   Van0/Reject2, allocated4, shortage1, demand Partially fulfilled. Đếm source
   allocations/holds và receipt/event để chứng minh không lặp. Bị lỗi quyền thì
   ghi FAIL/BLOCKED đúng cấp, dừng nhánh, không cấp quyền để làm tiếp.
3. **MC05 trên prep006:** purchasing mở menu và chụp không có quyền đóng thiếu
   (chỉ UI negative, không suy server). Đổi manager, đọc live demand revision và
   open supply. Nếu PO còn nguồn mở, dùng **close_purchase_supply** với lý do
   nhà cung cấp không giao tiếp; nếu đã hết thì không tạo bước giả. Sau đó
   **close_remaining_demand** với revision mới và lý do chấp nhận thiếu1.
   Chụp form trước gửi, kết quả sau gửi, audit actor/reason/waived_quantity1.
   Demand Closed short, requested5, usable4, tồn vẫn4/0/2, không tạo mua bù.
   Phân biệt đóng nguồn PO với kết thúc phần nhu cầu thiếu.
4. **MC06 trên prep007:** keeper nhận3 tốt+1 lỗi của PO00007 như bước2, ghi
   PR gốc riêng. Chụp form/kết quả/native sau nhận (4/0/2, usable4, shortage1).
   Keeper dùng **return_rejected_purchase** trả đúng1 từ PR gốc vào nhà cung cấp,
   chụp form quantity/reason/source và PR return Submitted. Reject2→1 (1 opening
   vẫn còn), Stores4, usable4 và shortage1 giữ nguyên: không trừ usable lần hai.
5. **MC06 đóng nguồn và mua bù:** manager dùng **close_purchase_supply** trên
   đúng PO00007, revision live, lý do NCC không thay hàng; không dùng
   close_remaining_demand. Purchasing dùng **prepare_supplementary_purchase**,
   ngày giao/rate100/lý do, expected_revision mới. Chụp MR/PO/Supply mới qty1,
   demand gốc giữ nguyên. Manager khác người lập duyệt
   **approve_supplementary_purchase** đúng Supply revision/binding_hash.
   Chụp form/hash, kết quả PO Submitted và actor maker/checker.
6. **MC06 nhận bù:** keeper **receive_purchase** với demand grqlamov4k và
   **purchase_order là PO bổ sung mới**, accepted1/rejected0. Không mặc định PO
   primary. Chụp form đầy đủ, PR mới Submitted, trang cung ứng và audit nguồn.
   Native Stores5/Van0/Reject1, allocated usable5, shortage0, demand Fulfilled;
   PR return và PR nhận không bị đếm lẫn, mỗi lượng hàng chỉ phân bổ một lần.
7. Đối chiếu native-after riêng hai fixture, sau đó kiểm MC07–MC18 theo mục
   Batch2–5 bên trên, chỉ các nhánh thiếu, dùng fixture riêng phù hợp. Thiếu input
   thì ghi BLOCKED/NOT RUN và tiếp tục nhánh độc lập, không ghi vào ca cũ. Chưa có
   fixture MC07–MC18 trong hai input mới; không coi chúng được chuẩn bị ngầm.

Mỗi bước UI có ảnh thật trước gửi và sau gửi, thêm ảnh màn kết quả/audit liên quan;
không chỉ một ảnh cuối ca. Giải thích bằng tiếng Việt: vai trò, mục đích nghiệp
vụ, dữ liệu, thao tác, expected/actual và ID nguồn. Login bí mật chỉ chụp trạng
thái an toàn trước/sau. Bước native-only ghi `layer=native`, không giả ảnh UI.
Không đánh dấu bước submit PASS khi server từ chối một thao tác hợp lệ.

### Đọc native và bàn giao

Từ PowerShell repo, tạo thư mục run mới rồi đọc; thay NNN bằng006 hoặc007 và
FILE bằng tên mới chưa tồn tại sau từng mốc:

```powershell
wsl -d Ubuntu-24.04 -u shd --cd /home/shd/frappe-bench/sites -- /home/shd/frappe-bench/env/bin/python /mnt/d/PROJECT/ERP.SmartHelpDesk/scripts/tests/read_browser_inventory.py --inputs /mnt/d/PROJECT/ERP.SmartHelpDesk/docs/evidence/runs/2026-12-02-browser-inventory-prep-NNN/scenario-inputs.json --output /mnt/d/PROJECT/ERP.SmartHelpDesk/docs/evidence/runs/2026-12-02-muse-c-remaining-002/FILE.json
```

Lưu result.json/case-results.json/coverage.json/bugs.json/document-ids.json,
steps.json, screenshots và screens.html; gồm `rerun_of` Muse001, source SHA/dirty
hash/runtime/actual layer, số ảnh/bước/file thật và links không thiếu. Không sửa
Muse001 để thay status cũ. Phân biệt FAIL hợp lệ bị chặn, BLOCKED do dependency,
NOT RUN thiếu input và nhánh đã PASS. Kiểm native Account read/select của keeper
vẫn false; SHD Command/Event actor đúng; native creator là hệ thống theo C-D16.
Không claim concurrency hay fault mạng từ double click thông thường.

Handoff dạng JSON hoặc nếu tạo handoff.md thì đăng ký evidence Reference đúng
docs/manifest.json; không bỏ lỗi checker. Chạy scripts/docs/check_docs.py. Báo
cáo screens.html theo luồng có ảnh và giải thích; Word chỉ cập nhật nếu giữ bản
cũ và render/kiểm từng trang, nếu chưa thì bàn giao ảnh/index cho Codex ghép.
Báo Started sau preflight thực tế; báo kết quả từng nhánh và file cuối, không
tự gọi toàn C01–C06 Done. Không gửi mật khẩu hoặc raw Error Log/traceback locals.

## Tiếp tục MC06 sau sửa B02 — 03/12/2026

**Prepared để người dùng tự gửi; chưa dispatch/Started.** Mục này thay hướng dẫn
đợt trước. Chỉ tiếp tục phần MC06 chưa xong, không chạy MC07–MC18 trong đợt này.
Không tạo fixture mới và không lặp nhận3+1/trả1 để lấy ảnh. Không network fault,
lost response/R04/M19; không sửa role/grant/code/master/config/commit/push/reset.

### Checkpoint đã đọc lại sau sửa

Repo `D:/PROJECT/ERP.SmartHelpDesk`, WSL Ubuntu-24.04 user shd, bench
`/home/shd/frappe-bench`; URL trên máy người dùng
`http://shd-test.final.localhost:8000/desk/shd-demand/grqlamov4k`.
Input vẫn là `docs/evidence/runs/2026-12-02-browser-inventory-prep-007/scenario-inputs.json`.
Đọc users/roles/password_file từ input qua SSH, credential chỉ vào bộ nhớ,
không chụp/ghi/paste, không đổi mật khẩu.

| Nguồn | Trạng thái trước tiếp tục |
|---|---|
| WO | grpigjgt1f, Planned; không tạo visit/consume/invoice |
| Demand | grqlamov4k, Partially fulfilled revision7, quantity5 |
| MR/PO gốc | MAT-MR-2026-00008 / PUR-ORD-2026-00007, PO Submitted chưa Closed |
| PR gốc đã nhận | MAT-PRE-2026-00006, Submitted, tốt3/lỗi1; chỉ đọc |
| PR trả lỗi đã xong | MAT-PRE-2026-00007, Submitted, return_against PR00006; chỉ đọc |
| Kho | Inv 51faa76d Stores - SAC / Van - SAC / Reject - SAC |
| Tồn và căn cứ | Stores4/Van0/Reject1, usable4, thiếu1, chưa có Supplement |
| Personas | inv-manager-51faa76d@example.invalid / inv-purchaser-51faa76d@example.invalid / inv-keeper-51faa76d@example.invalid |
| Bằng chứng gốc | Run 2026-12-02-muse-c-remaining-002; không ghi đè |

Đối chiếu mới `docs/evidence/runs/2026-12-03-purchase-supply-permission-001/resume-ready.json`
đạt43checks chỉ đọc; native regression result.json cùng thư mục đạt5/5, gồm manager
profile hiện có và manager chỉ AIS Service Manager, đều không PO read/write.
Offline dialog-check.json chỉ là schema/default check, không browser PASS.
Preflight source SHA/dirty hash/runtime phải khớp native evidence mới; branch
codex/c01-c06-delivery, base71ace0d không đại diện source dirty đã sửa.
Nếu revision/PR/stock/supply khác checkpoint, dừng ghi và báo drift; không reset.

B02 sửa cả hai lớp: form đóng nguồn dùng Data prefill PO, server dùng quyền
manager SHD trong scope, không native PO write. Manager vẫn không được mở PO
native; **không coi hạn chế đó là bug B02 còn tái hiện**. Xem native PO bằng
purchaser/keeper đúng quyền hoặc native read, manager xác nhận qua SHD source
và audit. Không thêm Purchase User/Purchase Manager/Stock User cho manager.
Native đóng nguồn chạy dưới manager, không Administrator; SHD Command/Event và
details.purchase_closed_by phải đúng manager. B01/C-D16 cho PR nhận mới vẫn giữ
native creator hệ thống và SHD actor keeper.

### Luồng còn thiếu, giải thích và chụp từng bước

Tạo run mới `2026-12-03-muse-mc06-resume-001` (nếu tồn tại thì suffix mới),
`continuation_of=2026-12-02-muse-c-remaining-002`; không trộn ảnh vào run002.
Dùng browser trên máy người dùng/forwarding đã xác minh; browser máy Muse không
tự chia sẻ localhost. Refresh trang để tải operations.js mới sau cache clear.

1. **Xem trước, không giao dịch:** manager login, chụp màn an toàn sau login và
   demand hiện tại, đọc revision live. Lưu native-before bằng read script dưới.
   Giải thích: cần5, đã có4 tốt; hàng lỗi đã trả nên không trả thêm lần nữa.
2. **Manager kết thúc nguồn PO cũ:** mở Thao tác nghiệp vụ → Kết thúc phần đơn
   mua còn mở (`close_purchase_supply`). Ảnh form đầy đủ phải thấy demand,
   revision live, **Đơn mua cần kết thúc=PUR-ORD-2026-00007**, reason NCC không
   thay hàng nữa. Không có lỗi Link lookup; nút Ghi nhận dùng được. Gửi một ý định
   mới, chụp toast xanh/kết quả ngay, rồi SHD audit sau lưu (không chỉ chờ modal).
   Native PO Closed, open supply0, usable4/thiếu1, tồn4/0/1 không đổi.
   Demand vẫn mở để mua bù; không dùng close_remaining_demand.
3. **Purchaser mua bù đúng1:** login đúng purchaser; chụp demand/trang nguồn,
   form `prepare_supplementary_purchase` trước gửi: revision mới, ACC Supplier,
   rate100, ngày giao synthetic hợp lệ, lý do thay1 hàng lỗi. Chụp kết quả và
   SHD Demand Supply/MR/PO bổ sung mới qty1, giữ demand grqlamov4k. Không dùng
   lại MR/PO primary, không tạo demand mới; ghi IDs mới ngay.
4. **Manager khác maker duyệt:** dùng manager hiện có (khác purchaser), mở
   SHD Demand Supply vừa tạo, lấy revision/binding_hash mới từ record và duyệt
   `approve_supplementary_purchase`. Chụp form trước gửi, kết quả SHD record
   và audit maker/checker. Đối chiếu PO bổ sung Submitted qua purchaser/native
   read. Không lấy binding/revision của primary, không cấp quyền PO native.
5. **Keeper nhận1 tốt:** trên demand chọn Nhận và kiểm tra hàng mua;
   `purchase_order` phải là **PO BỔ SUNG mới**, accepted1/rejected0. Chụp form
   trước gửi có rõ PO, chụp kết quả và PR Submitted mới. Một ý định, không fault
   mạng và không lặp PR gốc. B01 vẫn được giữ: keeper không Accounts User,
   Account read/select vẫn false; SHD actor keeper, PR creator hệ thống.
6. **Đối soát cuối và giải thích:** chụp trang cung ứng demand và audit nguồn;
   native-after phải có Fulfilled, usable5/shortage0, Stores5/Van0/Reject1.
   Với demand này có2 PR nhận (PR00006 + PR bù mới) và1 PR return00007; các
   source-row/hold/allocation đúng1 lần, return không trừ usable lần hai. MR/PO
   bổ sung đúng1, PO primary vẫn là00007; không đóng thiếu, không tạo visit,
   consume, invoice hoặc thu tiền. Kiểm MC03/MC05 cũ và ca học vẫn nguyên bằng
   read-only nếu cần, không mở lại để tạo giao dịch hay ảnh thay thế.

Mỗi bước UI có ảnh thật cho form đã điền trước gửi và kết quả sau gửi, kể cả lỗi.
Ảnh phải đủ đọc controls/toast/audit, không lộ bí mật. steps.json ghi timestamp
có timezone, actor/role/route, mục đích nghiệp vụ, action/input, expected/actual,
IDs và screenshot tương đối; giải thích tiếng Việt dễ hiểu. Native-only ghi
layer riêng, không giả ảnh. Nếu action hợp lệ bị từ chối thì không gán PASS.
Không tái chạy bước đã thành công nếu script nhận nhầm toast; kiểm native trước.

### Đối soát, giao kết quả

Tạo thư mục run mới trước khi dùng lệnh chỉ đọc, thay FILE bằng tên mới:

```powershell
wsl -d Ubuntu-24.04 -u shd --cd /home/shd/frappe-bench/sites -- /home/shd/frappe-bench/env/bin/python /mnt/d/PROJECT/ERP.SmartHelpDesk/scripts/tests/read_browser_inventory.py --inputs /mnt/d/PROJECT/ERP.SmartHelpDesk/docs/evidence/runs/2026-12-02-browser-inventory-prep-007/scenario-inputs.json --output /mnt/d/PROJECT/ERP.SmartHelpDesk/docs/evidence/runs/2026-12-03-muse-mc06-resume-001/FILE.json
```

Lưu native sau đóng nguồn, sau tạo PO bù, sau duyệt và sau nhận tốt; không dùng
native-before suy kết quả sau write. result/case-results/bugs/coverage/document-ids/
steps JSON + screenshots + screens.html có ảnh và lời giải thích theo luồng.
Coverage phân biệt phần nhận/trả kế thừa run002 với bốn bước browser mới. Cập nhật
trạng thái B02 và MC06 đúng phạm vi, không tự kết luận toàn C Done. MC07–MC18
chưa chạy ở đợt này; R04/M19 NOT RUN ngoài scope, không blocker.
Không sửa run002 hoặc bản Word cũ; bàn giao screens.html/ảnh để Codex ghép sau.
Báo Started sau preflight thật, kết quả cuối kèm ID và số file/ảnh thật. JSON
handoff tránh thêm Markdown chưa đăng ký; chạy docs checker sau sửa tài liệu.

## MC06 đã hoàn tất; C-BR-004 kiểm chỉ đọc — 03/12/2026

Muse mc06-resume-001 đã hoàn tất giao dịch MC06/B02. Demand grqlamov4k Fulfilled
revision11; MR00009/PO00008/PR00008 là nguồn bù1 tốt, tồn5/0/1, tổng2PR nhận và
1PR trả lỗi. Các hướng dẫn mua/duyệt/nhận/trả phía trên và prompt cũ là lịch sử,
không còn là lệnh tiếp tục. Không replay ca học, prep006 hoặc MC06 để lấy ảnh.

C-BR-004 mới trong trang tổng hợp nhận tốt/lỗi ròng đã được Codex sửa theo C-D18
và trực tiếp kiểm chỉ đọc trên browser, không giao Muse đợt này. Run
`docs/evidence/runs/2026-12-03-browser-procurement-summary-001/` có6pure tests,
native trước/sau và7ảnh, screens.html từng bước giải thích. Kết quả đọc:
accepted4/rejected0/usable5/shortage0, statusFulfilled11; business SHA và counts
chứng từ/command/event trùng trước/sau, roles/grants và ca cũ giữ nguyên.
R04/M19 mạng chập chờn tiếp tục ngoài phạm vi. Không suy toàn C01–C06 Done;
MC07–MC18 và các bug khác chỉ theo tracker/task mới khi được giao.

## Kết quả kiểm nhanh MC15–MC18 — 03/12/2026

Codex trực tiếp chạy browser chỉ đọc theo yêu cầu người dùng; run
`2026-12-03-browser-mc15-mc18-quick-001` có22bước/22ảnh và screens.html giải thích.
MC15/MC16 đạt các nhánh đã kiểm nhưng còn thiếu fixture/ý định cho export, kho/
company, stale/double-click và mobile ghi dữ liệu. MC17 FAIL: Catalog route mở
native list (C-BR-005), KTV đọc Content Draft/Revoked qua native form (C-BR-006).
MC18 chỉ đạt static wrong-site deny, còn thiếu fixture revoke grant/source sau
đọc và wrong-model lesson. Không full-case PASS hoặc task Muse mới tự động.
Xem tracker/case-results/bugs của run để biết trạng thái hiện hành; không tạo
fixture hay thay quyền ngầm, không dùng API PASS thay browser. Ca cũ và source
code giữ nguyên, viewport đã reset, không network fault/R04/M19 hay A/B expansion.

## Kiểm lại C-BR-006 và C-BR-005 — 03/12/2026

Codex sửa theo C-D19 và trực tiếp kiểm22 bước browser chỉ đọc; hai bug
FIXED/VERIFIED LOCAL. Xem [kết quả](../../evidence/runs/2026-12-03-browser-knowledge-fixes-001/result.json)
và [ảnh/giải thích từng bước](../../evidence/runs/2026-12-03-browser-knowledge-fixes-001/screens.html).
Catalog mới `/desk/shd-knowledge-catalog`; `/desk/shd-knowledge` là native list,
không dùng làm đường vào Catalog. Bảng lịch sử bên trên giữ route cũ theo run.
Tài liệu Muse mang nhãn published_a/future_a có thể đã hết hạn; luôn đọc thời gian
live, không sửa lại ngày trên ca cũ. KTV không được đọc file của source hết hạn,
không còn dùng expected A-read cũ của M16 nếu source đã expired.
Không giao Muse mới trong lượt này. MC15–MC18 chưa full PASS, thiếu fixture/bằng
chứng như tracker; không revoke grant/publish/replay ca R03 hoặc MC06 đã xong.
Giữ R04/M19 ngoài phạm vi, không giao dịch mới để chụp ảnh bổ sung.
