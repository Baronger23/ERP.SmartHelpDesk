# Local setup, vận hành và demo

Status: Active | Scope: existing WSL runtime và synthetic demo | Updated: 2026-12-11

## Môi trường showcase đang dùng

Bộ demo tổng hợp theo SaaS-D21 ở `/home/viettrung1404/.local/share/shd-platform/demo`.
Bench source/env: `/home/viettrung1404/frappe-bench`; source Windows:
`D:/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk`. Runtime `dec09a` và dữ liệu
P0–P7 trước đây giữ nguyên. Hai pool dùng cùng cổng8444/8445 nên chạy từng pool.

| Địa chỉ | Vai trò |
|---|---|
| `https://console.smarthelpdesk.localhost:8444/console/` | Platform Admin và chủ doanh nghiệp đăng ký/phê duyệt tenant |
| `https://ais.smarthelpdesk.localhost:8445/ops/` | Công ty Cổ phần Dịch vụ Kỹ thuật AIS |
| `https://bms.smarthelpdesk.localhost:8445/ops/` | Công ty TNHH Dịch vụ Bảo trì BMS |
| `https://minhphat.smarthelpdesk.localhost:8445/ops/` | Showcase lịch sử Minh Phát được bảo toàn |

Đổi `/ops/` thành `/tech/`, `/portal/` hoặc `/desk/` theo vai trò. Domain local dùng
CA hiện có; email `.example` không gửi thư. Tên người/doanh nghiệp/địa chỉ/đơn giá
phục vụ mô phỏng, không khẳng định quan hệ với doanh nghiệp có thật.

## Khởi động và dừng từ PowerShell

Chạy tại root repository sau khi đã có Ubuntu/Bench/MariaDB và CA local:

```powershell
.\scripts\demo\saas.ps1 start
.\scripts\demo\saas.ps1 verify
.\scripts\demo\saas.ps1 access
```

`start` reuse process đúng marker; `verify` kiểm native/HTTPS và đăng nhập từng
vai trò; `access` xuất account guide private ở `runtime/operator/showcase-logins.md`.
Mật khẩu từng người độc lập, chỉ tạo một lần. Platform Admin, owner trên Console
và Tenant Admin trên ERP cần đúng host/realm và mật khẩu tương ứng.

```powershell
.\scripts\demo\saas.ps1 stop
```

`stop` chỉ dừng pool demo, giữ database/files. RQ có thể cần55 giây để kết thúc
queue poll. Root operator phục vụ UID/service ownership, không là quyền ERP.
Services gồm nginx, Control web/cache/queue, provisioning worker, executor,
Data web/cache/queue/realtime/native RQ/scheduler. MariaDB chung server, mỗi site
có DB principal riêng. Credentials/config/keys/DB dumps luôn ngoài Git.

## Dựng lần đầu và chạy lại seed

```powershell
.\scripts\demo\saas.ps1 setup
```

`setup` tạo runtime/site mới hoặc reuse đúng marker, harden/start, đăng ký/approve
qua API thật, seed hai tenant, verify rồi xuất account guide. Đây là bootstrap cho
**máy hiện tại**, phụ thuộc Bench/apps, MariaDB, `~/.dbpass`, Nginx/Redis/OpenSSL,
Node và CA private đã có; chưa là installer máy trắng. Port bận thì báo lỗi, không
tắt pool/process khác. Sau khi có dữ liệu dùng `start`.

Nguồn duy nhất: [seed nghiệp vụ](../../../apps/smart_helpdesk/smart_helpdesk/saas_demo.py)
và [operator](../../../scripts/demo/saas.py). Mỗi tenant có 2 khách hàng/2 địa điểm,
6 thiết bị,8 mã hàng/dịch vụ,2 nhà cung cấp,9 tài khoản nghiệp vụ,15 yêu cầu và12 WO.
Có ca Closed/đã nghiệm thu với invoice/payment native, ca đang làm, chờ duyệt phí,
thiếu vật tư với PO/PR nhập một phần và hàng cách ly, PM finding→repair, lịch PM
kế tiếp, 2 bài tri thức đã review và KPI snapshot sau thanh toán.

Invoice mỗi tenant 2.575.000 VND; AIS thu đủ, BMS thu 1.545.000 VND/còn
1.030.000 VND. Profile VND0/6/6 **không thuế để demo**, không phải chính sách thuế
thực tế. Tồn lọc 18, vòng bi đạt 4, vòng bi cách ly 1; giữ lọc 2 cho ca chờ duyệt.
Tồn đến từ Stock Entry/Purchase Receipt, không sửa Bin/SLE/GL trực tiếp.
Invoice dịch vụ không xuất kho lần hai.

```powershell
.\scripts\demo\saas.ps1 seed
```

Seed chỉ cho profile local được operator opt-in, Administrator và company
đúng profile; site có dữ liệu mà chưa có manifest thì từ chối. Manifest DB commit
cùng dữ liệu. Chạy lại giữ mọi thao tác demo, không nhân đôi request/PO/PR/invoice/
payment hoặc đổi password. Ngày được cố định khi seed lần đầu; SLA/expiry thay
đổi theo thời gian thực. Kết quả ban đầu không thay cho kiểm tra hiện trạng mới.

## Bench trong mô hình SaaS

`bench start` ở `~/frappe-bench` chỉ chạy Bench dev cũ, không tự dựng Console,
trusted ingress và Data Plane SaaS. Dùng wrapper trên để chạy ứng dụng. Để xem
apps trong Data Bench:

```powershell
wsl -d Ubuntu -u root
cd /home/viettrung1404/.local/share/shd-platform/demo/data/sites
export FRAPPE_BENCH_ROOT=/home/viettrung1404/.local/share/shd-platform/demo/data
/home/viettrung1404/frappe-bench/env/bin/python -m frappe.utils.bench_helper frappe --site ais.smarthelpdesk.localhost list-apps
/home/viettrung1404/frappe-bench/env/bin/python -m frappe.utils.bench_helper frappe --site minhphat.smarthelpdesk.localhost list-apps
exit
```

Đây là native command group của Bench, chạy bằng đúng Python env từ thư mục
`sites`; không phụ thuộc package CLI `bench` được cài riêng cho user WSL.
Không chạy site-recreating test runner với showcase. Backup đúng site/files/
config trước migration; giữ UID/config ownership của pool. Build từ root:
`npm ci`, `npm run typecheck`, `npm test`, `npm run build`; artifact phải khớp source.
Không rebuild giữa browser journey. P7 cũ giữ private `operator/p7-fixtures.json`
trong runtime `dec09a`, có hướng dẫn tái hiện ở pack P7.

## Demo theo nghiệp vụ

1. Applicant tạo tài khoản tại `/console/sign-up`, mở native email verification link để đặt mật khẩu, hoàn tất tài khoản rồi gửi tên doanh nghiệp/slug/contact; Platform Admin approve/reject với reason/version. Worker tự provision→health→Active. Approval mode không có bước mua phần mềm hoặc manual activate.
2. Tenant Admin dùng native account setup/login đúng host, kiểm Company/users/roles. Bootstrap không có Customer/Equipment demo; tạo master data bằng native/SHD commands. Để tạo Customer, vào User → Roles & Permissions cấp ERPNext `Sales Master Manager` cho người làm master; System Manager riêng chỉ đủ quản trị User/role. Demo P7 đã cấu hình bằng UI, không bypass permission.
3. Customer tạo yêu cầu scoped trên Portal. Dispatcher xử lý SLA/entitlement/Work Order/schedule trên Ops; Warehouse/Purchasing xử lý reservation/demand/native PO/PR khi fixture cần.
4. Customer duyệt đúng estimate theo Contact Authority. Technician dùng Tech cho assigned visit/checklist/time/material/private evidence và xác nhận hoàn tất kỹ thuật; Customer nghiệm thu độc lập.
5. Accountant đối chiếu charges, Sales Invoice/Payment Entry và ledgers ở Desk; Manager xem KPI và approved knowledge. M09 author cần reviewer độc lập.
6. AI chỉ cho named authorized staff với provider policy hợp lệ. Stub hiển thị fixture notice; actual model NOT RUN, không claim LLM quality. Sources/tool states/approval/usage phải có records thật.

Browser reuse một task tab Edge ở nền, sequential login/logout. Mỗi bước có actual screenshot, purpose/expected/actual/source IDs; không capture secret fields. [P7](../p7-experimental-evaluation/README.md) giữ browser gate và transport limits.

Negative demo: applicant không tự approve; Rejected không có site; suspend chặn ingress/jobs và revoke SID; foreign SID/customer scope không đọc doc/file hoặc ghi command. Chỉ dùng showcase-owned synthetic resources; giữ prior tenants/files/receipts. Cloud/HA/advanced DR là Future Work theo D20.

## Applicant self-registration trên runtime hiện có

```powershell
.\scripts\demo\saas.ps1 prepare-applicants
.\scripts\demo\saas.ps1 preflight
```

`prepare-applicants` backup CP trước additive User metadata, opt-in native signup
và graceful reload đúng owned CP web. `setup` runtime mới gọi bước này trước seed.
Không đổi native auth/CSRF/password policy, không migrate/reset Data Plane.
Signup gửi thư native; demo không có SMTP nên operator đọc private mailbox dưới
`control/sites/console.smarthelpdesk.localhost/private/applicant-mailbox/`.
Mở `link` của đúng recipient để đặt mật khẩu một lần; không đưa link/token vào ảnh
hoặc Git. Sau đó `/console/complete-registration` cấp Owner, đăng ký company và
chờ Admin xét duyệt. Console có state/review reason/ERP URLs; ERP login là realm khác.
Tenant mới không có showcase tự động. Native forgot-password: `/login#forgot`.

## Hướng dẫn sử dụng theo role

| Role | Surface và thao tác chính | Đối chiếu |
|---|---|---|
| Applicant/Owner | Console: signup→verify→company request→theo dõi Requested/Active/Rejected | Review reason, current lifecycle và operation; Owner không approve |
| Platform Admin | Console: lọc Requested, kiểm contact/company, confirm/reject có reason; theo dõi job | Chỉ mở ERP khi authoritative site_url có; suspend/resume qua commands |
| Tenant Admin | Desk: Company/User/roles và master setup; Ops: master/grant tools theo quyền | Customer Portal cần explicit Customer-scoped grant, Contact Authority riêng |
| Customer A/B | Portal: thiết bị/Request, gửi yêu cầu, xem tiến độ, duyệt dự toán/nghiệm thu khi được phép | Chỉ đúng Customer/Site, không xem khách còn lại; giữ approval binding |
| Dispatcher | Ops: SLA queue, triage/acknowledge, WO, declare material, assign và close Request | Kiểm entitlement/SLA, available stock, tech conflict và revision |
| Technician | Tech: assigned WO, start/finish visit, checklist/time/material/private evidence | Hoàn tất kỹ thuật trước Customer acceptance; native stock consumption một lần |
| Warehouse | Ops inventory + Desk Stock Entry: reserve, issue, return/quarantine | Bin/SLE/native voucher; không chỉnh số tồn thủ công để khớp demo |
| Purchasing | Ops purchasing: shortage/demand/approval/native PO/partial PR | Maker/checker, accepted/rejected warehouses, supply/ETA |
| Accountant | Ops finance→Desk: reconcile charges, tạo SI draft, submit SI và PE native | Approval scope/currency/rate, paid/outstanding, balanced GL, invoice không xuất kho |
| Manager/Reviewer | Ops KPI/drilldown, PM/finding, review/publish knowledge | Snapshot observation windows, độc lập author/reviewer; AI-off là trạng thái hợp lệ |

## Manifest phục vụ trình diễn

DB default `shd_showcase_manifest_v1` là manifest chính thức; bản export riêng từng
site ở `private/shd-showcase-v1.json`. Manifest có `cases`, IDs Customer/Site/
Equipment/Agreement, invoice/payment, KPI và named accounts không kèm password.
Private `operator/showcase.json` còn có passwords, không đưa toàn file vào report.
[FP04](../final-hardening/fp04-demo-showcase.md) map M01–M10 và live validation.
Minh Phát/dec09a là dữ liệu lịch sử được giữ; seed mặc định chỉ AIS+BMS.

## Demo 12–15 phút

| Phút | Thao tác và thông điệp |
|---|---|
| 0–2 | Console signup/verify/request bằng fixture mới; Admin confirm. Giải thích CP/DP, mỗi công ty một DB; trong lúc worker chạy chuyển sang AIS đã chuẩn bị. Nếu cần thời gian, dùng Active record có thật và nói rõ đó là dữ liệu chuẩn bị. |
| 2–4 | Customer AIS Portal xem thiết bị, tạo Request mới. Dispatcher mở đúng ID, triage/SLA/entitlement/WO. |
| 4–6 | Mở case awaiting_cost_approval: Customer xem dự toán, authority/binding và quyết định; Warehouse xem reservation. Chỉ chuyển trạng thái khi operator muốn demo ghi thật. |
| 6–8 | Technician mở in_progress case: assigned visit, checklist/time/material. Giải thích tách technical completion và Customer acceptance. |
| 8–10 | Ops inventory/purchasing mở shortage_and_quarantine: native PO/partial PR, usable vs rejected stock và ETA. |
| 10–12 | completed_service: Customer acceptance, closed Request, Accountant mở SI/PE. AIS outstanding0; BMS outstanding1.030.000VND. Đối chiếu GL và không xuất kho lần hai. |
| 12–14 | Manager KPI/drilldown; PM finding→repair; reviewed knowledge. Chuyển tenant BMS để minh họa dữ liệu/công nợ độc lập. AI thật NOT RUN, không gọi model có phí. |
| 14–15 | Trình bày native/HTTP/static evidence và giới hạn browser/security hiện hành; không gọi demo này là comprehensive acceptance. |

Không cố hoàn thành một quy trình sửa chữa nhiều giờ trong 15 phút; dùng nhiều
case có tên rõ trong manifest, nói rõ đâu là dữ liệu chuẩn bị và đâu là thao tác
vừa ghi thật. Chuẩn bị một task tab/role đăng nhập tuần tự, không lộ password.

## Demo rút gọn 5 phút

| Phút | Nội dung |
|---|---|
| 0–1 | Console: requested→manual approval→Active record, CP/DP/site-per-DB và đầy đủ M01–M10. |
| 1–2 | AIS Portal Request và cùng ID tại Dispatcher/WO/SLA. |
| 2–3 | Tech assigned visit + inventory reservation; shortage case native PO/PR/quarantine. |
| 3–4 | completed_service: accepted/closed, submitted SI/PE; AIS paid, BMS partial outstanding và balanced GL. |
| 4–5 | KPI/PM/knowledge, BMS tenant boundary; nêu giới hạn AI/browser/security và vị trí evidence. |

Hai script là hướng dẫn trình diễn đã chuẩn bị, chưa phải video/browser execution
đã nghiệm thu. Mỗi lần demo có thể thay đổi dữ liệu; chạy `verify` để kiểm hiện
trạng, seed replay giữ thay đổi hợp lệ của người trình diễn.

Current browser validation: [FP05](../final-hardening/fp05-final-browser-journey.md)
records the actual658.500VND AIS repair/SI/PE journey, purchase top-up and new-tenant
onboarding separately. Do not imply all masters were configured in that UI run.
Native account-setup invitations expire after1200seconds in this local runtime.
If expired, issue a fresh native User reset invitation for the verified recipient
and deliver it through the private operator channel; never extend the policy or
mark verification directly. Visit-uploaded evidence is internal/private and does
not automatically appear on the Customer Portal. Demo financial snapshots remain
historical until explicitly regenerated for a selected Company/period; live
operational KPI does not establish posted finance totals.
