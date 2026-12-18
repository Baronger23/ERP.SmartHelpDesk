# Nghiệm thu giảm nhập liệu tác nghiệp

Status: Active | Scope: M02/M03/M04/M08 | Updated: 2026-12-12

Theo [OI-D01/02](../../decisions/operations-input-assist.md). Bằng chứng thực và
giới hạn nằm trong run được dẫn từ [tracker](../README.md).

| ID | Tiêu chí bắt buộc |
|---|---|
| OI04-1 | Kỳ tiếp theo hiển thị máy/ngày, không yêu cầu biết ordinal; retry không nhân bản PM/WO. |
| OI04-2 | Checklist ban đầu chưa đánh giá; 0 khác trống; unit lấy template; vượt ngưỡng gợi ý bất thường; chưa đủ kết quả/finding không hoàn tất. |
| OI04-3 | Preview job không ghi; cutover bỏ kỳ trước mốc; horizon có giới hạn; service identity đúng scope; job lặp không nhân bản. |
| OI08-1 | Vào M08 mặc định live kỳ hiện tại; preset hôm nay/tuần/tháng đúng timezone và end exclusive. |
| OI08-2 | Mở bản chốt cũ giữ số liệu/as_of/nguồn sau refresh; lập báo cáo mới không ghi đè bản cũ. |
| OI08-3 | Daily report chỉ sinh ngày hoàn chỉnh từ cutover, đúng site, lặp không nhân bản. |
| OI02-1 | Chọn máy kế thừa site/customer/company; đổi site xóa máy sai scope; vẫn nhận được khi chưa rõ máy. |
| OI02-2 | Gợi ý agreement đúng hiệu lực/loại/scope; chỉ auto khi duy nhất; owner có role/grant; nguồn WO kế thừa. |
| OI03-1 | Slot gợi ý đúng skill/availability, loại conflict/material thiếu; gợi ý không ghi; assign vẫn tái kiểm revision/quyền. |
| OI03-2 | Start/finish dùng giờ server lúc bấm, cho khai báo mốc thực tế khác; công còn lại gợi ý, không mặc định 1 giờ hoặc coi toàn bộ là tính phí. |
| OI-SAFE | Fingerprint chứng từ/snapshot/kho/kế toán site chính không đổi; không reset site cũ; giữ diff portal. |
| OI-BR | Browser test trên Edge hiện có, ảnh/mục đích/expected/actual/ID nguồn từng bước; quyền ngoài scope bị chặn. |

## Ánh xạ nghiệm thu UI/UX theo OI-D03/04

Tiêu chí đầy đủ ở [thiết kế UI/UX](../../design/operations-ui-ux.md); các run
thực được dẫn từ [tracker](../README.md). Không thay bộ OI/nghiệp vụ module.

| Gate | Đã kiểm | Giới hạn hiện hành |
|---|---|---|
| UX-ID | Native9 label/security; Edge tìm/chọn máy bằng tên/serial, giữ ID; tên người/WO/PM/báo cáo | Chưa đủ trường hợp trùng tên và thu hồi quyền sau đọc |
| UX-NAV | Bảy thao tác M02 ghi thực; M04 checklist/finding/plan, M03 phân công/tác nghiệp/đọc nghiệm thu; chế độ M08 | Inventory source giữ capability; chưa chạy lại từng nhánh nghiệp vụ lịch sử qua UI |
| UX-FORM | Required plan, ngưỡng 0, PM 0/2, nhiều số đo restore, kết quả chuyến rõ, ETA picker, guard hủy chuyển việc | Không coi mọi form/nhánh conditional đã đủ browser PASS |
| UX-WRITE | Native acceptance/B02–B06, calendar/adapter; UI ghi synthetic qua command cũ, receipt được đối chiếu | Chưa chạy riêng mọi tình huống double-click/retry/stale trong UI mới |
| UX-PM | Checklist hoàn tất giữ finding mở và due gốc, tên máy/kỳ/plan Draft | Nhánh PM→ca sửa/hoãn có native baseline; chưa đủ UI mới mọi nhánh |
| UX-KPI | Tổng quan/tài chính/bản lưu/nguồn, tử/mẫu/N/A; xác nhận lưu/refresh giữ ID/as_of/chỉ số | Không phải phép đối soát toàn bộ ledger hoặc kiểm mọi lineage qua browser |
| UX-ACCESS | Desktop hiện có, 1366×768, 390×844 bốn module không overflow; ArrowRight chuyển tab/focus M08 | Tablet, screen reader, mobile ghi và audit accessibility đầy đủ NOT RUN |
| UX-DATA | Tất cả record gốc còn; test ghi trên site mới; stock/accounting/snapshot/PM không đổi | Main có ba assign song song làm một WO đổi; strict fingerprint không PASS, giữ nguyên không rollback |

Các cổng còn giới hạn không được đánh dấu Done. Run có một ảnh hỏng giữ trạng
thái bằng chứng thiếu dù các thao tác liên quan đã có kết quả chức năng.

## Seed demo theo OI-D05

| ID | Bắt buộc kiểm |
|---|---|
| SD-01 | Đúng 10 khách/20 site/60 máy/16 KTV/400 yêu cầu/240 kỳ PM, sáu tháng và các trạng thái có điểm thao tác tiếp; không double-book KTV. |
| SD-02 | SHD qua command, tồn/hóa đơn/thu tiền qua native controller; đơn vị/số 0/checklist/hạn gốc/finding và nguồn ca sửa còn hợp lệ. |
| SD-03 | Có dự toán chờ/duyệt/từ chối, invoice draft/submitted/cancelled, thu đủ/một phần/chưa thu; payment references khớp outstanding, GL cân, Bin khớp SLE, invoice không xuất kho lần hai. |
| SD-04 | SLA/PM/revenue/labor KPI đối chiếu độc lập nguồn, v1 giữ metrics/as_of sau v2; thiếu giá vốn không bị coi là 0; dữ liệu ngoài scope bị chặn. |
| SD-05 | Rerun không thêm/đổi business/native rows hoặc đặt lại password/API credentials; không reset các trạng thái đã demo. |
| SD-06 | Backup cũ đủ DB/config/public/private, native cleanup chỉ ở staging; main thay sau validation và backup mới. User/roles/auth gốc và config hệ thống/AI giữ nguyên ngoài ngoại lệ VND đã cho phép. |
| SD-07 | Edge đọc thực M02/M03/M04/M08 và phần finance, dùng ảnh/mục đích/expected/actual/source IDs; ghi rõ nếu browser bị chặn. |

[Run 12/12](../../evidence/runs/2026-12-12-operations-demo-v2-001/result.json):
SD-01–06 PASS theo native/HTTP/restore và đối soát nguồn; SD-07 BLOCKED do
kết nối Edge quá hạn. Trạng thái cùng bước còn lại duy trì ở tracker; không
gọi toàn bộ acceptance Done hoặc dùng HTTP thay ảnh/thao tác browser.

## Nghiệm thu chi tiết M03/M04 — OI-D06

Đã triển khai theo ủy quyền sau lượt phân tích. Kết quả native/HTTP/DOM và
bằng chứng Edge nằm trong [run thực](../../evidence/runs/2026-12-12-operations-details-001/result.json).
Không gọi HTTP-backed DOM là browser acceptance hoặc toàn bộ DT đã Done.

| ID | Kết quả cần kiểm khi triển khai |
|---|---|
| DT-01 | Mỗi dòng lịch sử máy chỉ một điểm mở chi tiết nghiệp vụ; không menu Điều phối/Tác nghiệp không phù hợp, native source vẫn truy cập theo quyền. |
| DT-02 | Số đang xử lý/chờ nghiệm thu/đã nghiệm thu đúng định nghĩa và nguồn; không đổi trạng thái WO/Request hoặc công thức KPI để đổi số đếm. |
| DT-03 | Lịch sử có ngày nghiệp vụ, kết quả theo nguồn và nhiều lượt; thiếu mốc không thay bằng ngày import, không tự kết luận nguyên nhân/callback. |
| DT-04 | M03 nêu việc tiếp theo theo lượt/capability; không form phân công disabled ở ca đã xong; ca đã nghiệm thu còn công vẫn có đường bổ sung đúng quyền. |
| DT-05 | PM chưa phân công/chưa bắt đầu/đang kiểm/đã hoàn thành có nội dung và hành động đúng; PM đã xong còn finding không mất theo dõi; không hứa lưu nháp khi chưa có backend. |
| DT-06 | Từ M04 sang M03 và quay lại đúng máy/kỳ/bộ lọc/phân trang, bảo vệ draft và tránh dialog workspace lồng danh sách; thao tác bàn phím/mobile được kiểm thực. |
| DT-07 | Đủ capability cũ, zero/null/công thực-tính phí/authority/revision/idempotency, private file/stock/native sources; người chỉ đọc/KTV không được giao không thấy hành động ghi không phù hợp. |
| DT-08 | Tiêu đề dòng ở Tác nghiệp KTV/Nghiệm thu/Lịch sử gói dùng chữ tối trên nền sáng; hover/đã chọn vẫn đọc được,390px không tràn ngang. |

| Phạm vi đã kiểm | Kết quả và giới hạn |
|---|---|
| DT-08 | [Run màu chữ](../../evidence/runs/2026-12-12-m03-row-color-001/result.json): ba tab có dữ liệu đọc được, hover/chọn giữ chữ tối,390px lịch sử không tràn; ảnh thực và computed styles. Không suy thành accessibility hoặc toàn bộ nghiệp vụ PASS. |
| DT-01–05, DT-07 | 17 kiểm projection/security native, B04/B05 native, 13 ca đọc,7 ca ghi và1 đường chọn máy qua HTTP-backed DOM đạt; Edge đã thực hiện các luồng chính và 4 command có receipt. Các khả năng cũ có ánh xạ điểm vào trong run. Chưa đủ mọi vai trò UI. |
| DT-06 | 8 ca DOM điều hướng/deep-link/draft/focus/làm mới số đếm đạt. Edge giữ trang2/dòng máy và PM/finding khi quay lại; phím thật1366×768 đạt, viewport390×844 không overflow ở các màn đã xem. Chưa thiết bị touch/screen reader. |
| Bảo toàn | Main 59 bảng/33.129 row nghiệp vụ/native/auth trùng trước/sau; chỉ ghi ca thử trên hai clone mới, giữ backup và các site lịch sử. |
| Edge | Đã kết nối Edge hiện có,50 ảnh thực và 4 command UI được đối chiếu native. Gate tổng vẫn BLOCKED vì thiếu 5 ảnh capture nền, chưa đầy đủ vai trò UI/touch/screen reader; giữ lỗi ban đầu, không replay giao dịch đã xong. |

## Nghiệm thu Home và các module Desk — OI-D08

| ID | Kết quả cần kiểm |
|---|---|
| DS-01 | Home có nguồn count theo actor/company, module chỉ hiện theo quyền Page; company khác scope bị chặn. |
| DS-02 | Home/M01/M10 có Page nghiệp vụ, M02–M09 nhận cùng typography/màu/nút; menu không lặp bốn liên kết chuẩn và nhãn desktop đọc đủ; nhãn nhiều dòng nằm trong khung link/hàng, không chồng nhau. |
| DS-03 | M01/M10 có tabs, search, company/status, phân trang, mở nguồn; create-dialog chỉ xuất hiện theo master catalog và đúng loại hồ sơ. |
| DS-04 | M10/authority tab được chặn theo vai trò, Customer/Guest không đọc API, payload command/event không được trả qua projection. |
| DS-05 | Home legacy route chuyển đúng một lần; sau PR #6, nhân viên AIS gồm KTV/mixed role vào Desk theo CP-D04, khách vào Portal; fallback workspace khi chưa có Home Page; lặp sync không đổi navigation thêm. |
| DS-06 | Desktop/mobile không overflow ngoài table region, focus có chỉ báo; fingerprint dữ liệu SHD/native giữ nguyên qua các lượt chỉ đọc. |

Kết quả và ảnh theo bước được dẫn từ tracker. Kiểm viewport không xác nhận
thiết bị cảm ứng/screen reader hoặc mọi giao dịch cũ. Đánh giá thẩm mỹ/nghiệp
vụ của người dùng tiếp nhận vẫn cần phản hồi thực tế.

## Form master M04 — OI-D09

| ID | Tiêu chí | Lớp kiểm |
|---|---|---|
| MF-01 | Dispatcher không có Company/Customer Read/Select vẫn mở được cả hai form, không tra các Link native đó. | Native + browser. |
| MF-02 | Thiết bị kế thừa Site; PM kế thừa Equipment; clear/đổi nguồn xóa scope, khóa lưu; response muộn/forged payload không gửi. Owner PM theo nguồn được phép. | Offline async + browser + native. |
| MF-03 | Tạo mới thiết bị Active và PM Draft đúng actor/scope; checklist giữ ngưỡng0; replay không thêm receipt/hồ sơ. | Native rollback + browser trước/sau + đọc DB. |
| MF-04 | Guest/Portal/KTV/Keeper, arbitrary type/source, cross-customer, read-only grant và payload scope giả bị chặn; triage owner không đổi policy. | Native + offline. |
| MF-05 | Giữ data/auth/roles/kho/kế toán cũ; đúng site browser trước ghi; dùng site synthetic, không reset hoặc sửa lịch sử, hoàn trả trạng thái runtime. | Fingerprints + site identity + audit. |

[Lần sửa](../../evidence/runs/2026-12-12-dispatcher-master-fix-001/result.json)
ghi24 native,442 offline form và luồng browser cuối trên site được chỉ định
tường minh/cổng8014 đạt;51table existing-row hashes giữ nguyên sau hai create.
MF-05 **FAIL ở lượt browser đầu**: alias8000 vẫn phục vụ main. Hai QA main đã
Revoked qua command/audit,8table stock/accounting/auth/roles giữ nguyên lúc thu
hồi; không xóa lịch sử. Lượt cuối xác nhận actual site trước ghi và hoàn trả
maintenance, dừng helper. Giữ sự cố/rerun riêng; không đánh toàn run PASS hoặc
suy ra toàn bộ M04/realtime/accessibility đã nghiệm thu.


## M02 queue views — OI-D10

| ID | Kết quả cần kiểm | Lớp |
|---|---|---|
| QV-01 | Optional sort mặc định giữ nguyên output cũ trừ created_at mới; SLA/rank/deadlines/summary không đổi. | Native đối chiếu source cũ tại fixed now |
| QV-02 | Newest xếp creation DESC/name ASC trước phân trang, không trùng/mất ca; sort lạ bị từ chối. | Native query độc lập + Edge |
| QV-03 | Received/SLA/search kết hợp; đổi filter/sort về trang1; quay lại chi tiết giữ lựa chọn; History không áp filter mới. | Native + Edge |
| QV-04 | Scope/tập hồ sơ cùng dữ kiện không đổi theo sort, Guest bị chặn; dữ liệu nghiệp vụ/ledger giữ nguyên. | Native real actors + fingerprints |
| QV-05 | Dropdown SLA đúng hạng, nhãn rõ;390px không tràn; loader module khác giữ nguyên và M03 đọc được. | Edge + source/syntax |

[Lượt kiểm](../../evidence/runs/2026-12-12-m02-queue-views-001/result.json)
giữ kết quả từng lớp và giới hạn xuất ảnh. Không chạy lại giao dịch ghi để
kiểm tính năng chỉ đọc; không tuyên bố full regression tất cả module.
