# Delivery tracker

Status: Active | Scope: whole product | Updated: 2026-12-11

Đây là nơi duy nhất duy trì trạng thái hiện tại và bước tiếp. Plan giữ thiết
kế/thứ tự, decision giữ lý do, evidence giữ kết quả từng lần chạy. Cập nhật bảng
này khi code/check/bằng chứng thay đổi; không tạo status report theo ngày cạnh tranh.

## Showcase SaaS local — 11/12/2026

[SaaS-D21](../saas/decisions.md): runtime `demo` riêng với Console và hai tenant
AIS/Minh Phát dưới `*.smarthelpdesk.localhost`, reuse Bench/env hiện có, giữ
runtime/evidence P0–P7. Seed implemented và Verified **native/HTTPS** theo
[run showcase001](../evidence/runs/2026-12-11-saas-showcase-001/result.json).
Mỗi tenant 2 khách hàng/6 thiết bị/15 requests/12 WO/9 named accounts; native stock,
PO/PR một phần/cách ly, PM finding→repair, reviewed knowledge, SI/PE và KPI thật.
Invoice 2.575.000 VND; AIS outstanding 0, Minh Phát1.030.000 VND.

Đã kiểm18 account logins và workspace có dữ liệu qua HTTPS, customer scope,
foreign SID 403, GL cân bằng/invoice không xuất kho lần hai; seed lặp và
stop/start giữ hash 61 business tables mỗi tenant cùng credential digest.
Domain guards/default compatibility, PowerShell wrapper/native Bench helper
đã chạy. Browser **BLOCKED**: MCP `list_pages` timeout hai lần, không ảnh hoặc UI
PASS. Live AI NOT RUN/disabled. [Runbook hiện hành](../saas/final-delivery/local-operation-and-demo.md)
giữ lệnh start/stop/seed/verify/access, file account private và kịch bản trình diễn.
Triển khai ở nhánh `codex/saas-realistic-demo`; chưa commit/push/merge hoặc có
review của thành viên khác. Bước tiếp nếu kiểm UI: kết nối lại Edge hiện có,
capture từng bước mới trên showcase; không replay ca P7 để bù ảnh.

## Baseline được biết

Remote `develop@eeecbeb223ace94877b2ff3757c3979185ed1e08` được kiểm ở lượt khảo sát
30/11. Nhánh bàn giao `codex/c01-c06-delivery` chứa IC-02 và triển khai C cùng
bằng chứng kiểm thử; dùng Git/remote để lấy SHA và trạng thái push hiện hành.
Chưa ghi nhận merge hoặc triển khai live. Agent phải kiểm Git/runtime
lại trước thao tác tiếp theo. Code nằm ở `D:\PROJECT\ERP.SmartHelpDesk`; workspace
ERPNext upstream trước đó là repo khác, không dùng để viết custom app này.

## Nhánh tích hợp nhóm — 08/12/2026

`codex/team-integration` chứa Portal và AI tại `4b9135b`, nhánh B tại
`6787490` và nhánh C tại `582e3fd`. Bản vá tích hợp `21f470e` nối bộ
tính sẵn sàng vật tư theo lượng còn cần với M03, IC-03 với lịch cảnh báo và
Payment Entry với KPI tài chính. Hồi quy sử dụng các site `shd-test.*` độc lập
trên Bench. [Kết quả Bench](../evidence/runs/2026-12-08-team-integration-bench-001/result.json)
và [kết quả Chrome](../evidence/runs/2026-12-08-team-integration-browser-001/result.json)
ghi phạm vi đã chạy và chứng từ mẫu.

## Đồng bộ develop và kiểm lại UI — 09/12/2026

Local cập nhật từ `develop@2bbbc4a`, sửa trên nhánh `codex/develop-local-ui-ci`.
`shd.localhost` đã backup DB/public/private files trước migrate, cài editable
app 0.2.0, build và clear cache. Web local tại cổng8000 có stylesheet tải đủ.
[Metadata đồng bộ](../evidence/runs/2026-12-09-develop-ui-001/local-sync.json)
ghi fingerprint backup ngoài Git.

[Bench trắng cuối](../evidence/runs/2026-12-09-develop-bench-002/result.json)
đạt23/23 mục, gồm suite nền, C delivery và B02–B07. Lượt001 có22/23 đạt,
test corpus `has_more` thất bại. Kiểm riêng test đó10 lần đạt, rồi toàn bộ lượt002
đạt. Nguyên nhân của lần thất bại đầu chưa xác định; giữ evidence gốc.

[UI và đối chiếu native](../evidence/runs/2026-12-09-develop-ui-001/result.json)
kiểm bằng Edge qua MCP trên site synthetic riêng. C-BR-002 retest PASS trong
ca hai lượt, hai use, đúng ID/trạng thái sau chuyển route, không cần reload.
Nguyên nhân lỗi lịch sử chưa xác định. C-BR-003 FIXED/VERIFIED LOCAL theo C-D21,
giữ ảnh FAIL trước sửa; form lấy expiry microsecond mở được và gửi thành công
bằng ngày mặc định. Kiểm dialog offline14 assertions và23 unit thuần đạt.

Workflow CI thêm `--delivery`, checks docs/offline và upload thư mục evidence
của lượt chạy. GitHub run48220659840 tại commit2bbbc4a vẫn Queued ở lần kiểm;
API xem runner trả403. Bản sửa workflow hiện ở local, chưa push/merge;
xác nhận thực thi CI trên GitHub còn chờ runner và bản sửa được đưa lên remote.

[Drill restore local](../evidence/runs/2026-12-09-develop-restore-002/result.json)
đạt đối chiếu bảng SHD và hash hai file public/private sau cố ý sửa sentinel rồi
restore DB/files. Lượt chuẩn bị001 lỗi tìm executable Bench trong shell thiếu
PATH, được giữ riêng. Site đích của drill là `shd-test.develop-1209.localhost`.

Ảnh/mô tả trước gửi và sau gửi ở `steps.json` của run UI. Phiên test có lỗi
Socket.IO trên hostname riêng; HTTP và native reads xác nhận kết quả nghiệp vụ.
Dữ liệu thật, tải production, topology/retention/failover và restore production
chưa được kiểm trong lượt này. C01–C06 và UX01 còn các tiêu chí khác ở bảng dưới.

## Tình trạng công việc

P0/P1 SaaS Verified local, với P0_COMPLETE=YES, P1_COMPLETE=YES và P2_READY=YES trong profile synthetic. Pool AIS/BMS có kiểm native/HTTP/queue/migration/restore/browser. Lệch clock Windows/WSL, future-event rejection và retry nguyên intent được ghi riêng, chưa xác minh đồng bộ clock bền vững. Xem [pack P0/P1](../saas/p1-multi-tenancy/README.md) và [ma trận bằng chứng](../saas/p1-multi-tenancy/acceptance.md).

| Phần/lát | Status | Bằng chứng hiện có | Còn thiếu / bước tiếp |
|---|---|---|---|
| Khung tài liệu DOC-GOV-001 | Verified (documentation) | Docs home/AGENTS/rule/manifest/task pack; checker đạt, 9 kiểm thử công cụ đạt. [Run artifact](../evidence/runs/2026-11-30-docs-001/result.json) | Duy trì theo rule; kết quả này không xác minh nghiệp vụ/runtime và không làm C01–C06 Done. |
| 15 quyết định C-D01…15 | Selected | [Sổ quyết định](../decisions/c01-c06.md), gồm C-D15 sau finding R05 | Áp dụng vào từng lát; không hỏi lại lựa chọn. Chưa có team review/merge được ghi nhận. |
| S00 — Bench baseline | Verified (native) | [Baseline trắng](../evidence/runs/2026-11-30-baseline-004/business_validation.json): Frappe 16.33.1/ERPNext 16.34.2, Python 3.14.10/Node 24.22.3, MariaDB 10.11.14; 21 integration tests, concurrency, HTTP, ba flow theo vai trò và AI context đạt | Bản app gốc từ archive eeecbeb; các lượt dựng/keep-site lỗi giữ trong evidence, không thay PASS của site trắng. |
| S01 — IC-02 v1/v2 | Verified (native/HTTP) | [Run cuối trên site trắng](../evidence/runs/2026-11-30-delivery-011/result.json), [contract](../implementation/contracts/IC-02/README.md); v1 giữ semantics, v2 custody/remaining; schema kiểm được DTO runtime | UI hồi quy giao Muse, không suy thành toàn bộ C01 Done. |
| S02/S02b — C02 | Implemented; browser verified một phần | Native 011 đạt count/freeze/recount; Muse M03/M05/M06 có evidence cũ. [R01 browser mới](../evidence/runs/2026-12-02-browser-r01-001/result.json) trực tiếp thấy chặn count1/hold2, rồi manager release và duyệt hợp lệ; 21 ảnh và native reads xác nhận | R01 đã PASS trong nhánh bổ sung; không suy toàn bộ T09–T11 hoặc C02 Done. |
| S03 — C01/C05 | Implemented; browser verified một phần | Native 011 đạt return/race/fault; Muse M01–M04/M17/M18 ghi nhận trả1, scope, xóa bảng cũ và mobile dùng được | R04 mất phản hồi mạng được người dùng loại khỏi đợt browser02/12; không tính PASS. B02 mobile là ghi nhận không chặn. |
| S04/S05 — C03/C05 | Implemented; browser verified một phần | Muse M07–M10 có evidence cũ; [R02 mới](../evidence/runs/2026-12-02-browser-followups-001/result.json) thấy server chặn tự duyệt với hai role và native Submit; checker khác duyệt thành công | R02 PASS cho nhánh bổ sung; không suy toàn bộ C03 Done. B01 email site test vẫn là ghi nhận không chặn. |
| S06/S07 — C04/C05 | Implemented; R05 fixed và retest PASS | Giữ [run FAIL](../evidence/runs/2026-12-02-browser-followups-001/result.json); guard C-D15 có [11 native tests PASS](../evidence/runs/2026-12-02-cancel-gate-001/result.json), [browser retest mới PASS](../evidence/runs/2026-12-02-browser-r05-retest-001/result.json) | C-BR-001 fixed/verified local; code chưa commit/push. Không suy toàn bộ C04/C05 Done hoặc production accounting/thuế đã duyệt. |
| S08 — C06 | Implemented; browser verified một phần, domain QA còn thiếu | [R03 mới](../evidence/runs/2026-12-02-browser-followups-001/result.json) thấy chặn WO chưa accepted và tự publish; lesson từ WO accepted được reviewer khác publish; A tìm1/B tìm0 và URL denied; revoke rồi A tìm0 | R03 PASS cho nhánh lesson/approved search; chưa thay layout catalog độc lập, A05 model evaluation hoặc domain expert review. |
| S09 — tích hợp/UI/upgrade | Implemented; browser QA PARTIAL | [Migration bản cuối hai lần](../evidence/runs/2026-11-30-upgrade-002/result.json) giữ hash 28 bảng cũ; [restore DB/files](../evidence/runs/2026-11-30-restore-001/result.json), [rollback DB/source cũ](../evidence/runs/2026-11-30-rollback-001/result.json) đạt. Native 011 có14 mục runner PASS, gồm44 unittest cases; Muse báo19 PASS/1 NOT RUN | [Review tiếp nhận](../evidence/runs/2026-11-30-muse-review-001/result.json) giữ PARTIAL; follow-up trong [phiếu Muse](c01-c06/muse.md). Portal A01 và independent review T46 chưa đủ bằng chứng. |
| Nhóm A/B ngoài giao điểm với C | Not assessed | [Phân công](../implementation/phan_cong_3_nguoi_hoan_thien_du_an.md) và [contract](../implementation/contract_tich_hop_nhom_3_nguoi.md) | Không suy trạng thái từ việc chưa thấy commit hoặc từ kết quả test cũ. |
| UX01 — thao tác theo ca | In progress; tổng quan chỉ đọc đã kiểm | Thực hành có hướng dẫn01/12 bộc lộ việc nhập ID/JSON, picker User rộng, lỗi khó hiểu và ký hiệu tiền sai; [phạm vi UX](c01-c06/plan.md#11-ux-ghi-nhận-từ-thực-hành-có-hướng-dẫn) | Đã triển khai/kiểm lát tổng quan chỉ đọc theo C-D20; form ghi theo vai trò/trạng thái và tài chính còn tiếp. Giữ các gate nghiệp vụ và evidence cũ. |

Mốc kiểm chứng hiện hành là [native/HTTP 011](../evidence/runs/2026-11-30-delivery-011/result.json)
và [offline/docs/schema/lint](../evidence/runs/2026-11-30-validation-001/result.json).
Giữ các lượt FAIL trước để đối chiếu. Metadata Git của vài run đầu chưa lấy được
do WSL safe-directory; không dùng chúng thay nhận dạng source đầy đủ ở run cuối.
Muse đã trả [run browser](../evidence/runs/2026-11-30-muse-ui-001/result.json),
291 file, 20 case records: **19 PASS / 0 FAIL / 0 BLOCKED / 1 NOT RUN** theo
báo cáo gốc, overall **PARTIAL**. [Review độc lập](../evidence/runs/2026-11-30-muse-review-001/result.json)
đối chiếu artifact và 7 nhóm trạng thái cuối bằng native reads; không chạy lại
batch UI. Nhánh thiếu của M06/M10/M15 và negative cancel M13 vẫn chưa được chứng
minh dù ca mẹ báo PASS. Ba ảnh được dẫn thiếu, timestamp bắt đầu trước fixture,
tổng M20 không nhất quán và code_ref Muse thiếu digest diff/app hash; giữ nguyên
artifact gốc, không sửa hồi tố. Tại mốc review30/11, app khớp toàn bộ file manifest native011;
điều này không chứng minh byte nguồn trong thời gian Muse chạy.

## SaaS WSL — vật tư khi đóng yêu cầu

Đã sửa ánh xạ lý do từ chối khai báo kế hoạch và xử lý phần dư khi đóng ca.
Phạm vi quyết định và nghiệm thu nằm trong [C-D08](../decisions/c01-c06.md#c-d08--trả-vật-tư-chưa-dùng-về-kho-tổng)
và các ca T16a–T16c của [ma trận C01–C06](c01-c06/acceptance.md).
Lượt kiểm trên tenant demo baotrianhbao có [bằng chứng Chrome và đối chiếu native](../evidence/runs/2026-12-11-baotrianhbao-material-close-001/result.json).

## Bước tiếp theo đã chọn

Ca thực hành có hướng dẫn ngày01/12 đã hoàn tất: Request `lrm5vku72r` Closed,
WO `q5segem5qj` Customer accepted, xuất dùng1, invoice00005 Paid120, hai PE50+70.
[Kiểm tra cuối chỉ đọc](../evidence/runs/2026-12-01-walkthrough-001/result.json)
đạt9assertions, gồm income120 và invoice không tạo SLE; người dùng tự thao tác
browser và gửi ảnh/text. Trong ca đã sửa scope hồ sơ KTV và quyền chọn Price List
của fixture riêng, cùng patch restore gate. Đây là một happy path có sẵn vật tư,
không tính phí công, VND demo không thuế; không đóng các gap R01–R05 hoặc toàn C.

1. R01–R03 đã PASS ở các run02/12 bên dưới. R05 FAIL cũ đã được sửa guard và
   retest PASS bằng fixture mới. Người dùng loại R04 về mất phản hồi mạng khỏi
   đợt browser này; không tìm công cụ hoặc chạy thêm ca mạng. Xem [phiếu browser](c01-c06/muse.md).
   Dataset ban đầu đã tiêu hao; không tái chạy preflight đầu hoặc reset nó dù
   hạn 02/12/2026 17:51:58 UTC+7 chưa tới. Giữ các fixture mới đã tiêu hao để truy vết.
2. Giữ B01 cấu hình email và B02 khả năng tìm nút mobile là ghi nhận không chặn;
   không sửa code hoặc cấu hình SMTP trong lượt review. Chỉ mở hồi quy rộng khi
   có bug/code thay đổi; native suite không cần chạy lại cho cập nhật tài liệu.
3. Ghi handoff giao điểm A/B, không thay bước portal hoặc domain/model review bằng
   thao tác Administrator và không đánh dấu toàn bộ T01–T46 PASS từ suite hẹp.

Baseline tài liệu/quyết định C đã đủ để agent tiếp tục mà không hỏi lại 14 điểm.
C01–C06 chưa được đánh dấu Done ở thời điểm này.
Ngày01/12 có patch local cho gate restore theo C-D10: KTV không cần Finance để
xác nhận khôi phục, vẫn kiểm đúng approval hiện hành. [Run mới](../evidence/runs/2026-12-01-restore-gate-001/result.json)
đạt6finance native cases trên site verify riêng. Người dùng đã thực hiện restore
trong ca học ở run walkthrough001; code này mới hơn commit71ace0d, chưa push. Bằng chứng cũ không
tự xác minh toàn bộ diff mới.
Code có thể đưa lên nhánh riêng để review và phối hợp kiểm bổ sung. Việc push
không đóng các khoảng trống nghiệm thu, không đồng nghĩa merge vào develop
hoặc cho phép triển khai production.

## Điểm tiếp tục khi đổi phiên — 02/12/2026

- Repo thực: `D:\PROJECT\ERP.SmartHelpDesk`, khác workspace upstream
  `D:\PROJECT\erpnext`. Nhánh `codex/c01-c06-delivery`, HEAD đã push `71ace0d`.
  Có thay đổi chưa commit: commercial.py, operations.py, finance_delivery.py,
  decision/tracker/plan/muse; script prepare_walkthrough và3run evidence01/12.
  Giữ nguyên toàn bộ; chưa tự commit/push/merge hoặc reset.
- Người dùng mới học kiểm thử, cần giải thích mục đích trước mỗi bước và hướng
  dẫn một ca/lượt. Phạm vi được giao là C01–C06 theo file phân công. Ca vừa học
  chủ yếu C04/C05 và một phần C01; M01–M04/M10 là dependency minh họa, không nhận
  thay toàn bộ việc nhóm A/B. Gợi ý trang chi tiết ca UX01 mới Proposed; cải thiện
  trực tiếp trong scope C05 trước, không coi trang tổng hợp toàn sản phẩm là task đã giao.
- Ca học đã kết thúc, không tiếp tục submit hoặc thu thêm: Request `lrm5vku72r`
  Closed; WO `q5segem5qj` Customer accepted; invoice `ACC-SINV-2026-00005` Paid120;
  PE `ACC-PAY-2026-00004`/`00005` lần lượt50/70. Native post-state9checks PASS.
  Tài khoản/ID/master/file password riêng trong input của walkthrough-prep-001;
  không in giá trị credential, không reset hoặc tái sử dụng input đã tiêu hao.
- Bug restore thực: KTV có Service/Inventory nhưng không Finance bị chặn khi xác
  nhận khôi phục. Local patch đưa restore vào gate nội bộ C-D10 như consume/start;
  giữ các kiểm hash/expiry/authority và quyền đọc Finance. Run restore-gate-001
  có6native tests PASS; người dùng sau đó thực hiện restore thành công trên UI.
- Lỗi fixture đã sửa riêng: scope customer/site của hồ sơ KTV; dispatcher cần
  quyền chọn Customer/Company native; accountant cần read/select Price List.
  Không xem các điều chỉnh fixture này là bằng chứng bộ quyền tối thiểu production.
  Customer có Desk role chỉ để thực hành, không chứng minh portal A03.
- Vướng UX còn lại: nhập mã/hash/JSON, picker liệt kê mọi User, ký hiệu rupee trên
  form SHD dù currencyVND, Evidence bị bọc JSON, trang trắng thoáng qua sau command.
  Chưa sửa UI rộng; ghi quan sát trong mục11 của plan, không tự tuyên bố tất cả là bug đã tái hiện.
- Runtime: WSL Ubuntu-24.04, user shd, Bench `/home/shd/frappe-bench`, site
  `shd-test.final.localhost`, web8000/realtime9000. Web đã restart sau patch bằng
  bench serve --noreload; phiên mới kiểm lại port/process, không kill/restart mù.
  Dùng site verify/disposable riêng nếu cần native regression, không chạy runner
  drop/recreate trên final. Browser QA mặc định Codex trực tiếp theo cập nhật dưới;
  đọc report trước, không
  mặc định chạy lại20ca. Trạng thái mới: R01–R03 PASS, R05 retest PASS, R04 NOT RUN;
  xem cập nhật dưới.
- Điểm bắt đầu phiên mới: đọc AGENTS, tracker, file phân công phần C và phiếu Muse;
  xác nhận scope với trạng thái đã có. Sau đó hướng dẫn ca C01 đầy đủ (kho→xe→dùng
  một phần→trả thừa) hoặc ca C02/C03 với fixture mới khi người dùng chọn tiếp.

## Cập nhật cách kiểm thử browser — 02/12/2026

Người dùng chọn Codex trực tiếp thực hiện browser QA; không ưu tiên giao batch
Muse nữa. Chỉ dùng Muse khi người dùng yêu cầu riêng. Mỗi bước kiểm thử mới lưu
ảnh màn hình thực tế và giải thích nghiệp vụ, thao tác, expected/actual, actor
và ID chứng từ để sau này lập báo cáo luồng có ảnh từng screen. Quy trình tại
[testing](../governance/testing.md), format tại [evidence](../evidence/README.md).

Bản cập nhật quy trình này tự nó không phải bằng chứng PASS; lượt R01 thực tế
được ghi riêng bên dưới. Ca học đã kết thúc được giữ nguyên, không chạy
lại để lấy ảnh. Giữ diff chưa commit, chưa commit/push/reset hoặc mở rộng A/B.

## R01 — kiểm kê dưới lượng giữ chỗ — 02/12/2026

Codex trực tiếp chạy browser bằng keeper/manager riêng trên fixture mới,
không reset hoặc dùng lại ca học cũ. [Run R01](../evidence/runs/2026-12-02-browser-r01-001/result.json)
PASS: server chặn `STOCK_COUNT_BELOW_HOLDS` khi count1/hold2; native read ngay
sau từ chối xác nhận actual2/hold2, phiếu Draft và review Pending. Manager khác
maker release có lý do rồi duyệt cùng binding: reconciliation Submitted,
review Resolved, actual1/hold0; sổ kho có đúng nguồn reconciliation về quantity1.

WO `906s2k26kd`, hold `90csd1tect`, count `MAT-RECO-2026-00002`, review `cm92ch5o61`.
[21 ảnh và giải thích theo bước](../evidence/runs/2026-12-02-browser-r01-001/steps.json)
được lưu, gồm form trước gửi, lỗi bị chặn và trạng thái cuối. Gián đoạn upload
đã được người dùng bật quyền file URL; tiếp tục đúng phiếu nháp, không tạo lại.
Hash app được lấy sau lần bị chặn và ở cuối, khớp nhau; chưa có manifest trước
bước browser đầu. Đây là giới hạn metadata, không suy hash hồi tố.

R01 đóng gap browser cụ thể; R02–R05 còn mở. Không đánh dấu toàn bộ T09–T11,
C02 hoặc C01–C06 Done. Không thay code nghiệp vụ hoặc chạy lại native suite.

## R02–R05 — lượt browser tiếp theo — 02/12/2026

[Run followups](../evidence/runs/2026-12-02-browser-followups-001/result.json):
R02 PASS, R03 PASS, R05 FAIL, R04 NOT RUN; overall FAIL. Có
[35 ảnh và mô tả](../evidence/runs/2026-12-02-browser-followups-001/steps.json),
[bản xem theo bước](../evidence/runs/2026-12-02-browser-followups-001/screens.html),
[bug và cách tái hiện](../evidence/runs/2026-12-02-browser-followups-001/bugs.json).
Tổng với R01 là56ảnh. App manifest trước/sau khớp; không thay code nghiệp vụ.

R02 dùng PO `PUR-ORD-2026-00004`, supply `ha7tp3uikq`: maker có Purchasing/Manager
bị chặn tự duyệt và native Submit, checker khác duyệt cùng hash thành công.
R03 lesson `ll6jg3ot85` từ WO `ha78fe3gme` Customer accepted: chặn nguồn Planned,
chặn tác giả tự publish, reviewer khác publish/revoke; KTV được giao WO tìm1→0,
người B tìm0 và không đọc được URL A. Fixture tác giả ban đầu có role KTV chưa
được giao nguồn nên picker chặn đúng; chỉnh riêng fixture tác giả thành reviewer,
người đọc A dùng KTV được giao thật. Cảnh báo native Customer picker của B giữ
trong observation; không suy bộ quyền tối thiểu production từ lượt này.

R05 invoice `ACC-SINV-2026-00006`/PE `ACC-PAY-2026-00006` là fixture riêng, total120,
paid50/outstanding70 trước thử. Khi manager gọi `cancel_service_invoice`, invoice
thành Cancelled, PE còn Submitted50 nhưng references rỗng, charge Reconciled và
mất sales_invoice. Site có `unlink_payment_on_cancellation_of_invoice=1`; custom
command gọi native cancel chưa kiểm dependency trước. C-BR-001 cần chặn bằng
guard server độc lập cấu hình và regression trên site disposable, rồi retest
browser với input mới. Không sửa thủ công dữ liệu FAIL hoặc đổi Accounts Settings.

R04 không có route.fetch/abort/network interception trong API browser được cấp;
ghi NOT RUN, chưa gửi write, không dùng click nhanh/API PASS thay thế. Không
đánh dấu toàn bộ C01–C06 Done; ca học01/12 và evidence gốc giữ nguyên.

## C-BR-001 — sửa guard và kiểm lại R05 — 02/12/2026

Người dùng đã đồng ý sửa và retest. `cancel_service_invoice` kiểm linked PE/JE
draft/submitted trước native cancel, trả `PAYMENT_DEPENDENCY` khi còn reference,
độc lập native auto-unlink setting. Không đổi Accounts Settings hoặc core ERPNext.
Decision C-D15, plan/IC-04/T35 được cập nhật; giữ patch restore có sẵn và toàn bộ diff.

[Run trước sửa](../evidence/runs/2026-12-02-cancel-gate-before-001/result.json)
tái hiện thiếu guard. [FinanceDelivery sau sửa](../evidence/runs/2026-12-02-cancel-gate-001/result.json)
đạt11tests trên site verify riêng: PE unlink bật/tắt, draft PE, draft JE và unpaid
cancel/replay cùng các regression tài chính có sẵn. Không chạy runner drop/recreate.

[Browser retest](../evidence/runs/2026-12-02-browser-r05-retest-001/result.json)
PASS trên fixture mới: invoice `ACC-SINV-2026-00007`, PE `ACC-PAY-2026-00007`.
Server chặn PAYMENT_DEPENDENCY; native before/after xác nhận invoice còn docstatus1,
outstanding70, PE Submitted50/reference giữ nguyên, charge Allocated và GL không đổi,
SLE invoice0. Có [7 ảnh/mô tả](../evidence/runs/2026-12-02-browser-r05-retest-001/steps.json)
và [bản xem](../evidence/runs/2026-12-02-browser-r05-retest-001/screens.html).

C-BR-001 Fixed/verified local, chưa commit/push. Run FAIL và dữ liệu invoice00006
không sửa hồi tố. R01–R03 và R05 có browser proof tại các mốc nguồn đã ghi;
R04 không chạy và sau đó được người dùng loại khỏi đợt này như cập nhật dưới;
chưa kiểm race payment/cancel hai connection hoặc toàn bộ C.

## Điều chỉnh phạm vi R04 theo người dùng — 02/12/2026

Người dùng xác nhận không cần kiểm thử mạng chập chờn. Loại R04/M19 về mất
response sau commit và retry qua browser khỏi đợt kiểm thử hiện tại; trạng thái
thực thi vẫn NOT RUN, lý do hiện hành là ngoài phạm vi theo yêu cầu người dùng,
không phải PASS và không còn là blocker của đợt này. Không tiếp tục tìm/cài công
cụ fault mạng. Giữ bằng chứng/native retry và các guard idempotency hiện có.

R01/R02/R03 và R05 retest đã PASS tại các mốc nguồn ghi trong run; đợt bổ sung
đã xử lý xong trong phạm vi điều chỉnh. Không suy toàn bộ T01–T46 hoặc C01–C06
Done; các giới hạn domain/model, portal và review khác vẫn theo tracker.

## Kiểm tiếp các luồng C còn thiếu — 02/12/2026

Người dùng cho phép Codex thực hiện liên tục các nhóm còn thiếu bằng fixture mới,
lưu ảnh/giải thích từng bước và bổ sung báo cáo. Không chạy mạng chập chờn,
không replay ca học, không commit/push/reset hoặc mở rộng toàn phần A/B.

G01 custody browser [PASS](../evidence/runs/2026-12-02-browser-inventory-001/result.json):
manager khai nhu cầu2; keeper reserve2/chuyển xe2; KTV được giao start và consume1;
keeper trả1. [23 ảnh/mô tả](../evidence/runs/2026-12-02-browser-inventory-001/screens.html),
native cuối xác nhận Stores1/Van0, một use1 và một return1, issue cost100,
hold remaining0. WO `kqebck2v9d`, visit `u1j2sbklf2`, transfer/issue/return
`MAT-STE-2026-00031`/`00032`/`00033`. Phân công trước reserve bị chặn đúng;
sau reserve/chuyển xe thì Assigned/Started được. KTV không có grant Finance.
WO mới vẫn In progress/visit Started, kế hoạch còn1 sau trả; không tạo invoice
hoặc kết luận charge/KPI đã đối soát. Manifest đầu run lấy sau khai kế hoạch,
trước reserve/transfer/consume/return; giới hạn metadata ghi trong result.

G02 [run nhiều visit](../evidence/runs/2026-12-02-browser-inventory-002/result.json)
có22ảnh: assign ở Stores rồi chuyển2 sang Van, hai lượt dùng mỗi lượt1;
Stores0/Van0/hold0, issue00036/00037 mỗi phiếu100. Consume2 khi còn1 bị chặn,
native sau từ chối vẫn một use. T07 custody đạt trong phạm vi này; cả hai visit
thực lưu Completed nên chưa thay bằng chứng cho nhánh Incomplete của T08.
Run overall FAIL vì C-BR-002: route mới nhưng trang trống hoặc hiện visit cũ;
read-only reload khôi phục bản ghi đúng, không gửi lại giao dịch. Chưa xác định
nguyên nhân và chưa sửa code để ép PASS.

G03 [trả sau hết hạn/hoàn tất kỹ thuật](../evidence/runs/2026-12-02-browser-inventory-003/result.json)
PASS trong phạm vi ghi:18ảnh, chặn trả vượt/âm/stale/cùng kho/quarantine;
native sau5lần từ chối giữ Stores0/Van1/Reject1 và return0. Trả đúng1 thành công
`85i5ft1mpn`, transfer00042, Stores1/Van0, một use1/return1; WO6bgo16mfie vẫn
Technically complete. Native Submit draft issue00041 từ Reject bị guard
QUARANTINED_STOCK chặn; draft0 và Reject1 giữ nguyên. Các bước trước trả là
API/native prerequisites, không tính browser PASS. Chưa kiểm Closed/Cancelled,
wrong-WO hoặc mọi nhánh quarantine của T04 bằng run này.

G04 [run Incomplete](../evidence/runs/2026-12-02-browser-inventory-004/result.json)
có24ảnh: WO `93cma1gesl`, visit1 `9kfv286q8s` Incomplete dùng1; release phần
còn1 làm shortage1 và start tiếp bị readiness chặn, native vẫn chỉ1visit/1use.
Keeper reserve thêm1 `fh99p8ual1`, KTV start visit2 `g20vasjhk0`, consume1 rồi
finish Completed. Plan2/used2/remaining0/hold0/shortage0; native Stores0, đúng
2issue00044/00045. T08 nhánh Incomplete/thiếu thật/giữ bổ sung phần còn cần đạt.
Overall FAIL vì C-BR-003: mở reserve từ phiếu có expiry chứa microseconds hiện
cảnh báo định dạng ngày mặc định; nhập lại đến giây thì thao tác hợp lệ. Chưa sửa.

G05 đang chạy fixture mua bù mới `h772ad5fk7` (prep005), run
`2026-12-02-browser-procurement-001`: keeper reserve từ Reject bị chặn,
reserve Stores1 thành công `ih16th206j`, transfer hold1 vào Reject bị chặn.
Purchaser tạo demand5 `jk1u0g9u5k`, requisition phân bổ1/net4/MR00006, PO00005
qty4 rate100; manager khác người lập đã approve, demand Ordered revision5.
Manager đóng thiếu khi PO còn chờ nhận bị server chặn; reason trống bị UI chặn.
Chưa receive/close-short hợp lệ trong ca này; không replay các bước đã thành công.
Các nhóm còn lại chưa được đóng bởi các run trên. Không gọi C01–C06 Done.

### Bàn giao task Muse theo yêu cầu mới — 02/12/2026

Sau gián đoạn máy/môi trường, Codex kiểm WSL Stopped và khởi động đúng Redis
13000/11000, web8000/realtime9000; MariaDB3306 active. Không reset/migrate site.
Browser tải lại đúng demandjk1u0g9u5k Ordered revision5 và manager8c1856f3;
native recovery read giữ ca đang dở. Không tính sự cố môi trường là test fault mạng.

Người dùng yêu cầu chuẩn bị task/file tại máy để tự gửi prompt cho Muse qua SSH.
[Phiếu chi tiết hiện hành](c01-c06/muse.md#muse-tiếp-quản-các-luồng-c-còn-thiếu--02122026)
gồm MC01–MC18, dữ liệu sẵn sàng Batch1, nhánh cần fixture/persona riêng, ảnh từng
bước, expected/actual, native source và báo cáo. Prompt sẵn tại
`output/muse-c01-c06-handoff/Prompt-giao-Muse.txt`.
Ban đầu **Prepared**: Codex xóa bản nháp khi người dùng chọn tự gửi. Sau đó
người dùng chuyển lại kết quả Muse; Codex đã kiểm chứng độc lập bằng ảnh, dump,
script tại máy và native read lúc 16:55 ngày 02/12/2026.

Run `2026-12-02-muse-c-remaining-001` có 61 file, 32 bước, 25 ảnh; 24 bước
tham chiếu ảnh hợp lệ. Không đồng nghĩa 32 màn hình đều có ảnh. MC01/MC02/MC04
có bằng chứng PASS; tổng hợp của Muse là 3 PASS / 0 FAIL / 3 BLOCKED, PARTIAL.
MC03 đã thực thi nhưng nhận hàng hợp lệ bị lỗi quyền Account; MC05 chỉ đạt
nhánh menu purchasing, chưa chạy manager đóng thiếu; MC06 chưa có fixture nên
chưa chạy. Chống gửi lặp chưa được chứng minh vì lần nhận đầu đã bị từ chối.

Native hiện tại: demand `jk1u0g9u5k` Ordered revision6, ETA08/12/2026; PO00005
Submitted qty4 rate100, received0; MR00006 Submitted, PR0; Stores1/Van0/Reject1,
hold `ih16th206j` còn1. App source hash khớp snapshot trước Muse. Keeper thiếu
Account select/read được kiểm lại trực tiếp. Chưa đủ căn cứ kết luận B01 chỉ do
fixture: nghiệp vụ nhận hàng của persona kho tối thiểu đang bị chặn; cần rà hợp
đồng quyền và adapter, không tự cấp Accounts User hoặc bỏ kiểm quyền để ép PASS.
`inventory.receive_purchase` gọi mapper trước khi đặt ignore_permissions cho PR.

Đối chiếu lưu tại `docs/evidence/runs/2026-12-02-muse-c-review-001/` gồm
native-live.json và review.json. Giữ nguyên evidence Muse, ca cũ, code và quyền;
R04/M19 tiếp tục NOT RUN theo yêu cầu bỏ phần mạng chập chờn. MC07–MC18 chưa có
bằng chứng thực thi trong run này. Chưa cập nhật báo cáo Word tổng hợp.

### Sửa B01 và chuẩn bị kiểm lại trên fixture mới — 02/12/2026

Theo yêu cầu người dùng, B01 đã Implemented theo [C-D16](../decisions/c01-c06.md#c-d16--thủ-kho-nhậntrả-hàng-mua-không-cần-quyền-kế-toán):
keeper không nhận thêm quyền Account/Accounts User. `inventory.receive_purchase`
và `procurement.return_rejected_purchase` kiểm source/scope/company/item/kho trước
adapter posting native; khôi phục request trong finally, business actor ở SHD
Command/Event vẫn là keeper. Native PR owner/modified_by là tác nhân hệ thống,
không giả người tạo native là keeper. Không đổi Frappe/ERPNext core/schema/API.

Native verify riêng `2026-12-02-receipt-permission-004` **4/4 PASS**: keeper tối
thiểu nhận/retry/trả lỗi/mua bù, guard role/scope/quarantine/PO binding, rollback
và phục hồi session khi mapper lỗi, nhánh legacy Administrator. Các run001/002
FAIL trước sửa cuối giữ nguyên; run003 đạt3/3 trước bổ sung hồi quy legacy.
`handoff-ready.json` cùng run004 **29/29 PASS** kiểm fixture và bảo toàn ca cũ.
Browser sau fix vẫn NOT RUN, không đóng B01 browser acceptance trước khi Muse chạy.

Hai input mới, mỗi bộ demand5/allocated1/PO4×100 đã duyệt độc lập, PR0 và tồn
Stores1/Van0/Reject1:

- prep006: WO `gmnc6lq6fs`, demand `gmq1o300od`, MR00007/PO00006;
  dành MC03 nhận3+1 và MC05 manager đóng thiếu.
- prep007: WO `grpigjgt1f`, demand `grqlamov4k`, MR00008/PO00007;
  dành MC06 trả1 lỗi, đóng nguồn PO, mua bù/duyệt/nhận1 tốt.

Đường input đầy đủ tại [task Muse hiện hành](c01-c06/muse.md#tiếp-tục-sau-sửa-b01--02122026).
Native-ready nằm cùng mỗi input. `jk1u0g9u5k` và ca học đã Paid vẫn nguyên,
chỉ đọc; không nhận tiếp PO00005, không chạy lại MC01/MC02/MC04 để lấy ảnh.
Server ping kiểm thật200/pong; cần Muse preflight lại browser/site/source trước ghi.
Task và `output/muse-c01-c06-handoff/Prompt-giao-Muse.txt` đã **Prepared để người
dùng tự gửi**, Codex chưa dispatch/Started. Task yêu cầu ảnh từng bước UI, lời
giải thích nghiệp vụ, native đối soát từng mốc, run mới và tiếp các nhánh thiếu
MC07–MC18 có input riêng; bỏ mạng chập chờn. Chưa cập nhật Word tổng hợp, chưa
commit/push/reset. File handoff.md Muse001 được đăng ký evidence Reference trong
manifest, không sửa evidence lịch sử.

### Muse002 và sửa B02 để tiếp tục MC06 — 03/12/2026

Đối chiếu run `2026-12-02-muse-c-remaining-002`: PARTIAL, 2 PASS/13 BLOCKED/
1 NOT RUN; 59 steps, 24 ảnh, 77 file tại lúc review. MC03 và MC05 PASS; B01 đã
có browser evidence persona keeper không Accounts User. MC06 đã nhận3+1
(PR00006) và trả1 lỗi (PR00007), bị B02 trước đóng nguồn PO. Nhánh còn lại chưa
được coi PASS. Native live sau sửa vẫn khớp checkpoint: prep006 Closed short
rev7/tồn4/0/2; prep007 Partially fulfilled rev7/tồn4/0/1/usable4/thiếu1.

B02 **Implemented, native verified**, theo [C-D17](../decisions/c01-c06.md#c-d17--manager-đóng-nguồn-po-theo-quyền-shd-không-cần-quyền-sửa-po-native).
Không gán là lỗi fixture đơn thuần: native manager thiếu cả PO read/write; UI
Link và server write gate đều cản quyền manager nghiệp vụ. Form đóng nguồn dùng
Data prefill từ demand đã đọc; command kiểm role/Service/Inventory scope, revision,
state, reason, exact PO/company/item/kho trước native updater, audit dưới manager.
Không cấp native PO read/write, không thay role/grant, không sửa core/schema.

Run `2026-12-03-purchase-supply-permission-001`: **5/5 native PASS** trên verify
riêng, gồm manager profile giống prep007 và manager chỉ AIS Service Manager đều
không PO read/select/write/submit, full replacement, guard negatives và atomic
rollback, cùng hồi quy keeper B01. `dialog-check.json` đạt7checks offline UI
schema/default/không gọi lookup; không thay browser acceptance. `resume-ready.json`
đạt 43checks chỉ đọc: checkpoint MC06 đúng, old005/prep006/ca học Paid giữ nguyên.
Browser sau sửa B02 vẫn NOT RUN; cache giao diện site đã clear để lấy form mới,
không reset hoặc migrate site.

Task hiện hành [tiếp tục MC06 sau B02](c01-c06/muse.md#tiếp-tục-mc06-sau-sửa-b02--03122026)
và prompt `output/muse-c01-c06-handoff/Prompt-giao-Muse.txt` đã **Prepared để
người dùng tự gửi**, chưa dispatch/Started. Tiếp tục chính demand grqlamov4k
revision7 sau trả lỗi: manager đóng PO00007 → purchaser mua bù1 → manager khác
maker duyệt → keeper nhận1 tốt; không replay nhận/trả đã xong, không tạo fixture
thay thế. Run Muse mới, ảnh từng bước và business explanation/native từng mốc.
Chỉ nhánh còn thiếu MC06 trong đợt này, không mở MC07–MC18 hoặc A/B. Bỏ mạng
chập chờn/R04/M19, giữ mọi diff chưa commit, chưa commit/push và chưa ghép Word.

### Review MC06 sau Muse resume — 03/12/2026

Run `2026-12-03-muse-mc06-resume-001` có53file/58steps/21ảnh (19ở thư mục
screenshots chính và2trong probe), không thiếu ảnh được tham chiếu. Muse tổng hợp
PASS; Codex đối chiếu ảnh/native và đọc live: **B02 browser PASS**, manager đóng
PO00007 dưới đúng actor mà vẫn không native PO read/write. **MC06 posting PASS**:
demand grqlamov4k Fulfilled rev11, allocated5/open supply0, tồn5/0/1; Supply
668e8rkj6n → MR00009/PO00008 qty1 → PR00008; maker purchaser khác checker manager.
Có đúng2PR nhận và1PR return, không lặp PR nhận/trả cũ. MC07–MC18 chưa chạy,
network fault ngoài scope; chưa ghép Word.

**Review tổng thể PARTIAL do C-BR-004 mới, mức medium:** ảnh cuối
`screenshots/mc06r-purchasing-final.png` hiển thị Nhận tốt3/Nhận lỗi ròng1, trong
khi đã nhận3+1 tốt và trả1 lỗi thì phải là4/0. `supply_queries.py` cộng qty và
rejected_qty của mọi PR mà không phân loại return lỗi: PR00007 có qty=-1,
rejected_qty=0, nên trừ nhầm accepted và chưa giảm rejected. Bin/SLE/allocation
đúng; lỗi nằm ở tổng hợp dữ liệu hiển thị, chưa sửa trong lượt review này.
Không ghi đè PASS do Muse báo; giữ evidence gốc và ghi giới hạn ở đây.
`details.net_quantity=4` là lượng cần mua ròng ban đầu (5 trừ allocated1), không
phải usable hiện hành; usable5 phải lấy theo allocation. Sáu bước FAIL lịch sử
có các lần tool/assert đọc sai trường được hiệu chỉnh sau; không vì thế bỏ qua
lỗi tổng hợp thật trên màn cuối. Không replay ca để sửa ảnh.

Đối chiếu: `docs/evidence/runs/2026-12-03-codex-mc06-review-001/review.json`.
Bước tiếp: sửa/read-only retest số tổng hợp sau return lỗi và bổ sung báo cáo;
không tạo thêm giao dịch trên ca Fulfilled đã xong. Giữ nguyên code/dữ liệu trong
lượt review, mọi diff chưa commit và các ca đã hoàn tất.

### C-BR-004 đã sửa, Codex trực tiếp kiểm browser chỉ đọc — 03/12/2026

Theo yêu cầu mới, `supply_queries.get_supply_status` đã sửa tổng accepted/rejected
theo PR is_return và cờ native return_qty_from_rejected_warehouse (C-D18). Return
lỗi có qty âm giảm rejected net thay vì accepted; normal/accepted/mixed return
giữ đúng phép tính Decimal. Không thay allocation/shortage, scope, dữ liệu PR,
Bin/SLE hay metadata demand lịch sử; không sửa Frappe/ERPNext core.

Run `2026-12-03-browser-procurement-summary-001` **PASS trong phạm vi C-BR-004**:
6/6 pure unit tests không tạo DB records, native/API chỉ đọc trước/sau và Codex
trực tiếp dùng Chrome bằng purchaser51faa76d kiểm ca MC06 đã xong. Màn hình thật
hiện **Nhận tốt4 / Nhận lỗi ròng0 / Đáp ứng5 / Còn thiếu0**, statusFulfilled rev11.
7ảnh mới và lời giải thích từng bước tại
[screens.html](../evidence/runs/2026-12-03-browser-procurement-summary-001/screens.html),
[kết quả máy](../evidence/runs/2026-12-03-browser-procurement-summary-001/result.json).

Native transaction đặt READ ONLY; business SHA trước/sau trùng
`63fd0e1abd46adf4935a7c20ef09b7b16769974c0c5a6e242ad478a3e57e9678`, toàn bộ
counts chứng từ/command/event được theo dõi không đổi, roles/grants giữ nguyên.
Fingerprint bao gồm old005, prep006, prep007, ca học Paid, Bin/SLE/hold/nguồn.
Không tạo MR/PO/PR/return/hold/visit/consume/invoice/payment mới hoặc replay nhận/
trả/mua bù. Cross-scope vẫn bị từ chối. Lỗi thao tác công cụ khi chuẩn bị login
được ghi riêng, không phải FAIL sản phẩm; không lưu secret hoặc file credential tạm.

C-BR-004 **Fixed + browser verified**; review PARTIAL trước đó được giải quyết
riêng cho lỗi này bằng run mới, không sửa/xóa evidence cũ. B01/B02 và MC06 giao
dịch giữ bằng chứng Muse; MC07–MC18/C-BR-002/003 chưa được suy Done. R04/M19 mạng
chập chờn vẫn ngoài scope; Codex chưa commit/push/reset, chưa cập nhật Word tổng.

### Kiểm nhanh MC15–MC18 chỉ đọc — 03/12/2026

Theo yêu cầu người dùng, Codex trực tiếp kiểm browser bằng dữ liệu/persona sẵn
có; run `2026-12-03-browser-mc15-mc18-quick-001` **PARTIAL, không có full-case
PASS**: MC15/MC16 có các nhánh đạt nhưng còn thiếu, MC17 FAIL, MC18 còn BLOCKED.
22bước/22ảnh mới và giải thích theo luồng tại
[screens.html](../evidence/runs/2026-12-03-browser-mc15-mc18-quick-001/screens.html);
[case-results.json](../evidence/runs/2026-12-03-browser-mc15-mc18-quick-001/case-results.json)
ghi rõ đã kiểm/chưa kiểm, không dùng các ảnh FAIL lặp làm số bug độc lập.

- MC15: purchaser51faa76d đọc PO00008, list chỉ PO00007/00008; URL PO00005 ngoài
  site bị controller từ chối; file synthetic riêng tư ngoài scope trả403.
  Export server guard chưa chạy vì không có flow/persona export phù hợp; chưa
  có fixture kho giới hạn và company độc lập. Chỉ ẩn nút không coi server PASS.
- MC16: filter hợp lệ có nguồn; Link không chọn được WO ngoài scope và xóa bảng
  cũ. KTV đọc tri thức ở390×844 được sau đóng sidebar, cuộn được và đã reset
  viewport. Không suy PASS mobile visit/consume, stale write/double-click hoặc
  đổi quyền sau đọc; cần fixture/ý định ghi riêng. C-BR-002/003 chưa sửa.
- MC17: reviewer đọc được lịch sử Revoked/version/source; KTV đọc được Published
  hợp lệ và bị chặn nguồn customerB. Native API catalog lọc đúng KTVA/B, reviewer
  có quyền đọc lịch sử. **C-BR-005 mới, medium:** Catalog tri thức và Desk search
  mở native List SHD Knowledge thay delivery catalog, thiếu controls lọc.
  **C-BR-006 mới, high:** KTVA mở native list/form và đọc Content của Draft
  `2cn8mdnim9`/Revoked `2co1t6v5rr`; đây là lỗi publication guard trong scope,
  không phải cross-customer leak (nguồn B vẫn bị từ chối). Ảnh21/22 thấy Content;
  native-publication-check xác nhận guard read=true cho Draft/Revoked. Sửa đường
  vào catalog đơn thuần chưa chặn được URL native đã biết. Hai bug còn OPEN,
  chưa sửa code trong lượt test này.
- MC18: static lesson `ll6jg3ot85` ngoài site bị chặn; chưa chứng minh nhánh
  Knowledge grant còn nhưng quyền WO nguồn bị rút sau đọc. Thiếu user/grant riêng
  cho revoke-after-read và wrong-model lesson; không thu hồi/sửa grant của R03
  đã hoàn tất. Nhánh browser guest/customer/multi-version lineage chưa đủ bằng
  chứng, không suy từ native API.

Business SHA/counts của các ca theo dõi, corpus/grants/roles/file fingerprint và
app source hash đều trùng trước/sau. Không tạo hoặc sửa giao dịch, không reset,
không đổi quyền/credential. Corpus sẵn có14record:6current/1future/7expired theo
thời gian kiểm, phân biệt effective window với publication status. Dữ liệu SOP
là synthetic, không đánh giá domain/A05. R04/M19 mạng chập chờn ngoài phạm vi;
không commit/push, chưa ghép Word. Ưu tiên gỡ C-BR-006, sau đó C-BR-005 rồi mới
kiểm tiếp các nhánh catalog và fixture còn thiếu.

## Sửa C-BR-006 và C-BR-005 — 03/12/2026

**Hiện trạng mới nhất:** hai bug FIXED / VERIFIED LOCAL, theo C-D19.
[Run kiểm lại](../evidence/runs/2026-12-03-browser-knowledge-fixes-001/result.json)
có unit8/8, native18/18 và22 bước browser với
[ảnh và giải thích nghiệp vụ](../evidence/runs/2026-12-03-browser-knowledge-fixes-001/screens.html).
Giữ nguyên run quick FAIL phía trên làm lịch sử.

C-BR-006: native list/form và file nguồn dùng publication guard; KTV chỉ đọc
Published còn hạn đúng scope, Draft/Revoked/future/expired bị chặn. Quản lý vẫn
xem lịch sử, native kiểm cả reviewer sai site bị chặn. C-BR-005: sidebar và Desk
search mở shd-knowledge-catalog; lọc model ACC-R1, tìm rỗng và phục hồi đạt.

Ca học/MC06/các bộ procurement và corpus/role/grant/file có SHA/counts trùng trước
sau; không tạo giao dịch. Chỉ đổi metadata Page/Workspace/Sidebar cho điều hướng.
MC15–MC18 vẫn chưa full PASS: export/company/kho độc lập, mobile ghi, cache sau
đổi quyền, revoke-after-read/WO-source và wrong-model lesson còn thiếu fixture/
bằng chứng; guest/customer và lineage nhiều phiên bản chưa đủ. C-BR-002/003 còn
mở. Không chạy mạng chập chờn; không commit/push/reset; Word chưa ghép.

## Chuyển sang UX01 — 04/12/2026

Người dùng cho phép commit/push phần đã hoàn tất và chuyển sang giao diện nếu
phần thiếu bằng chứng không chặn việc đó. Bản sửa C-D15–C-D19 và các evidence
browser/native hiện có được bàn giao trên nhánh codex/c01-c06-delivery; không
đồng nghĩa toàn bộ C01–C06 Done. Kiểm trước commit:14 unit thuần bộ nhớ,7 check
form mua hàng offline và docs checker PASS; không chạy lại giao dịch ca cũ.

UX01 được ưu tiên triển khai tiếp trong Desk: chọn ca, xem ngữ cảnh và nguồn,
đi tới vật tư/mua hàng/tài chính mà không sao chép mã. Quyền server, approval,
transaction và audit giữ nguyên. Các nhánh export/company/kho, revoke-after-read,
WO-source, guest/customer và lineage chưa đủ bằng chứng vẫn bắt buộc trước khi
kết luận nghiệm thu đầy đủ; chúng không chặn xây UI. Mobile ghi/stale/double-click
chỉ kiểm với fixture riêng khi được phép, không replay ca đã xong. C-BR-002/003
là lỗi UI còn mở cần xử lý trong đợt giao diện. R04/M19 mạng ngoài phạm vi.

### UX01 lát đầu đã triển khai và kiểm — 04/12/2026

Phần sửa C01–C06 và evidence đã commit/push thành công `ca93988` lên
`origin/codex/c01-c06-delivery` theo yêu cầu người dùng. Sau đó triển khai C-D20:
Desk **Tổng quan ca** (`/desk/shd-case`), shortcut/sidebar và nút từ WO. Chọn ca
xem bối cảnh, lượt tác nghiệp, vật tư giữ chỗ và nhu cầu mua, mở native source.
[Run UX01](../evidence/runs/2026-12-04-browser-ux01-001/result.json) và
[ảnh từng bước](../evidence/runs/2026-12-04-browser-ux01-001/screens.html)
ghi bản cuối browser PASS cho lát chỉ đọc; giữ2 lần context FAIL trung gian.
Ca học và MC06/số chứng từ SHA không đổi. Web/realtime bật, không bật scheduler.

UX01 **In progress**: mới có tổng quan đọc, chưa có form ghi mới, finance tổng hợp,
display names site/KTV hoặc next-action theo trạng thái. C-BR-002/003 chưa đóng;
các negative security/fixture còn thiếu vẫn giữ cổng nghiệm thu, không bỏ là
"không quan trọng". Bước UI tiếp: tên dễ đọc, hành động đúng trạng thái/vai trò
và form vật tư trong ngữ cảnh, rồi finance theo đúng quyền. Không chạy lại ca cũ.


## P2 SaaS Control Plane — 09/12/2026

Implementation local synthetic trên nhánh `saas`: một sản phẩm M01–M10, app Control Plane riêng, worker/executor/bounded allocator và React Console Orbit. [Pack P2](../saas/p2-control-plane/README.md) giữ trạng thái P2_COMPLETE/P3_READY, [acceptance](../saas/p2-control-plane/acceptance.md) giữ mapping gate, [closeout](../saas/p2-control-plane/closeout.md) giữ kết quả bàn giao. Native/HTTP/crash/outage/browser evidence tách từng run; historical FAIL không bị ghi đè. Main Bench và demo P1 được giữ. React nghiệp vụ, billing/provider AI và production là phase sau.


## P3 React Customer Portal — 10/12/2026

Triển khai local synthetic trên nhánh saas, chưa commit/push/merge. [Pack P3](../saas/p3-customer-portal/README.md) là mục lục bàn giao; [acceptance](../saas/p3-customer-portal/acceptance.md) giữ gate và verdict hiện hành. Hai siteP3 mới, hai customer/site, same-origin native session/CSRF và ba command hiện hành; Desk/legacy/Technician/P2Console giữ lại. Final Core00232/32PASS có source/bundle start=end; real receipt recovery/logout/account switch và TLS response-loss/replay được kiểm riêng. Native/P1/HTTP/browser/unit và historical FAIL tách lớp. P3_COMPLETE=YES/P4_READY=YES trong local synthetic, final audit48 Orbit/known-secret/protected source PASS và docs checker đạt; tại mốc P3, P4 chưa triển khai. Không có production migration hoặc dịch vụ trả phí.

## P4 React Operations và Technician — 10/12/2026

**Verified local synthetic**, chưa commit/push/merge. [Pack P4](../saas/p4-operations-technician/README.md) và [acceptance](../saas/p4-operations-technician/acceptance.md) giữ kết quả. Final003 hoàn thành xuyên Customer/Ops/Tech/Customer/native ERP với483 source/114 bundle files start=end; raw115PASS/1FAIL là oracle3/3.0, same-run Decimal reviewPASS, không đổi raw history. Native ledger10 + final-state7, HTTP70, distinct-actor race/custody24, security99, expiry4 và fresh P0/P1 regression109 checks PASS theo layer. P4_COMPLETE=YES/P5_READY=YES trong scope local; không gateway/liveAI/cloud. Tại mốc bàn giao P4, phạm vi dừng ở P4; prompt P5 mới sau đó tái mở Enterprise Onboarding như mục bên dưới. Pack/evidence P4 được giữ nguyên lịch sử.

## P5 Enterprise Onboarding — historical handover 10/12/2026

**Verified local synthetic**, theo prompt P5 mới sau chỉ đạo dừng ở P4. [Pack P5](../saas/p5-enterprise-onboarding/README.md) và gap analysis trước code ghi phần tái sử dụng/thiếu. D18 thay hướng commercial billing bằng đăng ký→Admin approval/reject→automatic provisioning→activation không bắt buộc expiry. P5_COMPLETE=YES/P6_READY=YES trong local synthetic; [acceptance](../saas/p5-enterprise-onboarding/acceptance.md) giữ evidence và giới hạn browser/HTTP/native. Tại mốc P5 chưa triển khai P6–P8/paid services; external mail/public signup/production/remote CI chưa chạy.

## P6 AI Multi-tenancy — historical handover 10/12/2026

**Implemented, verified theo layer local; chưa Done**. Prompt P6 mới ủy quyền D19, bảo toàn P3–P5 dirty baseline trên `saas`. [Pack P6](../saas/p6-ai-multi-tenancy/README.md) giữ architecture/threat/namespace/retrieval/approval/resource/evaluation/UI và actual evidence. Native two-tenant positive/negative controls, usage concurrency/reconciliation, P5 suspend/resume, one-effect draft và fresh Bench regression đã PASS. Browser MCP Network.enable timeout và actual model NOT RUN vẫn mở, không fabricated evidence/cost. P6_COMPLETE=NO; P7_READY=YES cho Experimental Evaluation & Final Acceptance theo D20, không production/AI signoff. Không triển khai P7/paid services/commit/push/merge.

## Final local SaaS MVP scope — D20

[D20](../saas/decisions.md) quy định tám phase P0–P7; P7 là [Experimental Evaluation & Final Acceptance](../saas/p7-experimental-evaluation/README.md), phase cuối. Production deployment/cloud/production CI-CD/HA/advanced monitoring/DR là Future Work, không prerequisite local MVP. Hạ tầng/backup/Docker hiện có được giữ. Model thật thiếu credential giữ NOT RUN theo người dùng, không blocker cho các mục tiêu local đã đạt. [Final delivery](../saas/final-delivery/README.md) ghi current acceptance riêng từng lớp; chưa có fresh gate thì không nhận PASS.

P7 fresh final verification: native23/23groups; security27; AI retrieval/ACL22 và governance/recovery44checks PASS; raw browser113PASS/8FAIL có review và recovery2PASS,24responsive/theme cases PASS. [Final acceptance](../saas/p7-experimental-evaluation/acceptance.md) là current status; các số P5/P6 phía trên thuộc handover lịch sử. Model thật NOT RUN, không đổi thành PASS.

## FP01 targeted defensive review — 11/12/2026

[FP01](../saas/final-hardening/fp01-customer-access-grant.md), [SaaS-D22](../saas/decisions.md):
SEC-01 confirmed trên committed baseline; giữ/review phần grant filter và User/native
validation đã có trong dirty working tree, thêm command validation sớm và regression
synthetic.25 native tests/site trên hai database local đạt; before/after hashes của
sáu bảng User/roles/grants/customer/site/request không đổi sau rollback.
[Evidence](../evidence/runs/2026-12-11-fp01-review-001/result.json) gắn đúng code hashes.

Daybreak bootstrap `access=denied`, `localSecurityEnabled=false`: standard local
scan BLOCKED, không cloud/paid fallback. Chưa kiểm HTTP/browser/concurrency/full
ERP workflow trong FP01. Fix prepared/targeted native verified, chưa đóng final
signoff; không commit/push/merge hoặc thay roadmap P0–P7. Các thay đổi ngoài FP01
đang tồn tại/song song được giữ nguyên; kiểm lại fingerprints khi tích hợp.


## FP02–FP06 current local completion

[Final Hardening tracker](../saas/final-hardening/README.md) records native applicant
signup/verification and P5 approval/provisioning, shared Orbit UI polish and the
explicit AIS+BMS showcase. Additive code preserves existing dirty work and
Minh Phát/dec09a data. [Role/access/local/demo guide](../saas/final-delivery/local-operation-and-demo.md)
contains both 12–15-minute and 5-minute scripts. [Regression evidence](../saas/final-hardening/regression-results.md)
distinguishes actual runs, retained failures and historical P7 outcomes.
Existing Edge browser execution is recorded in the [FP03 issue register](../saas/final-hardening/fp03-ui-ux-polish.md)
and [FP05 journey](../saas/final-hardening/fp05-final-browser-journey.md): selected
four-app UX regression, Applicant approval/provisioning, AIS repair to native
invoice/payment settlement, separate purchase top-up and KPI reads. Raw failures
and coverage limits remain explicit. Comprehensive final acceptance stays open
pending the separately managed security review and remaining acceptance coverage.
No P8/cloud/paid services. Git integration into develop is authorized by the user;
it does not close these acceptance gates.
