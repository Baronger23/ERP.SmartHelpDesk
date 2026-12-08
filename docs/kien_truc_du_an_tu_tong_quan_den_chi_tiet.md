# Kiến trúc Smart HelpDesk & Maintenance từ tổng quan đến chi tiết

Cập nhật 01/12/2026: phần AI đã tiến từ hỏi đáp US-42 lên baseline tám workflow US-41–48, RAG PDF/OCR/Titan, checkpoint/resume, phê duyệt và nháp. Xem [kiến trúc hiện thực và demo](implementation/huong_dan_chay_va_demo_ai_v3.md), [bằng chứng/giới hạn](implementation/ai_v3_progress.md). Các đoạn mô tả AI chỉ đọc/backlog bên dưới phản ánh mốc 30/11; chưa phải cam kết chất lượng khuyến nghị production.

Ngày tổng hợp 30/11/2026 · Dành cho cả nhóm phát triển, người review và người mới tiếp cận dự án.

Tài liệu mô tả kiến trúc dựa trên mã nguồn trong workspace, gồm phần `smart_helpdesk 0.2.0` đang chờ commit. Mốc Git đã commit gần nhất khi tổng hợp là `eeecbeb`. Người lấy repo cần đối chiếu phiên bản để có đủ portal, adapter Bedrock và các thành phần mới nêu dưới đây.

Các phần **Đã có** nói về thành phần đã hiện thực trong source. Các phần **Cần hoàn thiện** ghi phạm vi còn mở. **Thiết kế mở rộng** mô tả hướng kiến trúc đã có tài liệu và còn cần triển khai/kiểm chứng. Tên và số lượng khách, máy, người dùng trong dữ liệu nghiệm thu là dữ liệu tổng hợp.

## Cách đọc theo mức độ

| Mức | Câu hỏi được giải thích | Phần nên đọc |
|---|---|---|
| 1 — Bài toán | Hệ thống phục vụ ai, xử lý công việc gì và tạo giá trị gì? | Phần 1–2 |
| 2 — Toàn hệ thống | Những khối nào phối hợp, công nghệ nằm ở đâu? | Phần 3–5 |
| 3 — Nghiệp vụ | Mỗi module giữ dữ liệu và trách nhiệm gì? | Phần 6–8 |
| 4 — Thực thi | Một thao tác đi qua API, quyền và database như thế nào? | Phần 9–12 |
| 5 — Vận hành và phát triển | Cài/chạy, kiểm thử, chia việc và mở rộng ra sao? | Phần 13–16 |

Mục lục

1. [Bài toán và giá trị của chương trình](#phan-1)
2. [Hành trình nghiệp vụ nhìn từ người sử dụng](#phan-2)
3. [Sơ đồ kiến trúc toàn hệ thống](#phan-3)
4. [Bench, Frappe, ERPNext và custom app](#phan-4)
5. [Phân tầng logic bên trong ứng dụng](#phan-5)
6. [Bản đồ 10 module và quan hệ](#phan-6)
7. [Chi tiết từng module M01–M10](#phan-7)
8. [Các luồng nghiệp vụ xuyên module](#phan-8)
9. [Mô hình dữ liệu và phiên bản](#phan-9)
10. [API, command, transaction và chống ghi trùng](#phan-10)
11. [Quyền, thẩm quyền và bảo vệ dữ liệu](#phan-11)
12. [Kiến trúc AI-1 với Amazon Bedrock Converse](#phan-12)
13. [Deploy — sơ đồ triển khai và vận hành bằng Bench](#phan-13)
14. [Kiểm thử và bằng chứng hiện tại](#phan-14)
15. [Bản đồ mã nguồn và cách phát triển tiếp](#phan-15)
16. [Trạng thái hoàn thiện và hướng nâng cấp](#phan-16)
17. [Thuật ngữ và tài liệu đọc tiếp](#phan-17)

<a id="phan-1"></a>

## 1. Bài toán và giá trị của chương trình

### 1.1. Doanh nghiệp được mô hình hóa

Smart HelpDesk & Maintenance phục vụ một doanh nghiệp cung cấp dịch vụ bảo trì công nghiệp B2B, được gọi là AIS trong tài liệu thiết kế. Khách hàng có nhà máy, địa điểm và thiết bị cần được bảo trì hoặc sửa chữa. AIS có điều phối, kỹ thuật viên, kho vật tư, mua hàng, kế toán, quản lý dịch vụ và quản trị hệ thống.

Chương trình quản lý quá trình từ lúc xác lập cam kết với khách đến khi thực hiện công việc, ghi nhận vật tư/công, nghiệm thu và đối soát thương mại. Lịch sử kết quả còn được dùng cho KPI, bảo trì phòng ngừa và tri thức kỹ thuật.

### 1.2. Ba nhóm dịch vụ

| Nhóm dịch vụ | Nguồn phát sinh | Kết quả cần theo dõi |
|---|---|---|
| Sửa chữa đột xuất | Khách báo hiện tượng hoặc phát hiện kỹ thuật cần xử lý | Sự cố, hạn đáp ứng, công việc, khôi phục và nghiệm thu |
| Bảo trì định kỳ — PM | Kế hoạch đã công bố và kỳ đến hạn | Checklist, số đo, finding và hành động theo tiếp |
| Kiểm tra/tư vấn | Yêu cầu dịch vụ phù hợp hợp đồng | Phạm vi công việc, lượt thực hiện và kết quả bàn giao |

Một ca sửa có thể cần nhiều gói việc và nhiều lần đến hiện trường. Trong quá trình đó có thể thiếu vật tư, cần xin duyệt chi phí, phải chờ khách hoặc phải mua bổ sung. Những bước này được lưu thành hồ sơ có quan hệ với nhau.

### 1.3. Giá trị hệ thống cần bảo đảm

- Khách theo dõi được yêu cầu và nội dung cần quyết định.
- Điều phối biết cam kết, người phụ trách, lịch, kỹ năng và vật tư trước khi giao việc.
- KTV có hồ sơ máy, phạm vi thực hiện và nơi ghi bằng chứng.
- Kho biết hàng ở đâu, dành cho ca nào và lượng thực dùng.
- Mua hàng truy được nguồn nhu cầu và tình trạng cung ứng.
- Kế toán nối được phí với công/vật tư, dự toán được duyệt và chứng từ native.
- Quản lý xem được số liệu có nguồn, phiên bản và phần dữ liệu còn thiếu.

Nguồn phân tích doanh nghiệp và user story nằm ở bộ thiết kế tổng quan. [Thiết kế hệ thống](design/00_tong_quan_he_thong.md), [phân tích yêu cầu](design/01_phan_tich_doanh_nghiep_va_yeu_cau.md).

<a id="phan-2"></a>

## 2. Hành trình nghiệp vụ nhìn từ người sử dụng

```mermaid
flowchart LR
    A["Khách, nhà máy, thiết bị · và hợp đồng"] --> B["Tiếp nhận · và xác định cam kết"]
    B --> C["Chuẩn bị vật tư · và điều phối KTV"]
    C --> D["Thực hiện, ghi công · và kiểm tra máy"]
    D --> E["Khách nghiệm thu · và đối soát phí"]
    E --> F["Hóa đơn, báo cáo · và bài học kỹ thuật"]
    C --> G["Mua bổ sung · khi thiếu hàng"]
    G --> C
    H["Kế hoạch PM"] --> I["Thực hiện checklist · và ghi finding"]
    I --> J["Phân loại finding"]
    J --> B
```

Hình mô tả hành trình nghiệp vụ tổng quát. Mũi tên là bước bàn giao thông tin hoặc công việc. Từng bàn giao được hiện thực bằng các hồ sơ và command ở phần 7–10.

Ví dụ xuyên suốt tài liệu là một khách báo máy rung cao. Điều phối xác định hợp đồng áp dụng, tạo công việc, chuẩn bị phụ tùng và gán KTV. KTV thực hiện, ghi số đo và vật tư. Nếu có chi phí phát sinh thì người có thẩm quyền phía khách quyết định dự toán. Sau khi máy được kiểm tra và khôi phục, khách nghiệm thu, kế toán đối soát và lập hóa đơn.

Ba kết quả kỹ thuật, nghiệm thu và thương mại được theo dõi riêng. WO có thể hoàn tất kỹ thuật trong khi khách còn chờ xác nhận. Hóa đơn có thể ở nháp sau khi khách đã nghiệm thu. Thanh toán tiếp tục được ghi theo nghiệp vụ kế toán.

<a id="phan-3"></a>

## 3. Sơ đồ kiến trúc toàn hệ thống

```mermaid
flowchart TB
    USERS["Khách hàng · Điều phối · KTV · Kho · Mua hàng · Kế toán · Quản lý"]
    USERS --> BROWSER["Trình duyệt trên máy tính hoặc điện thoại"]
    subgraph SITE["Site Frappe"]
        UI["Desk / Workspace · Portal khách / Trợ lý KTV"]
        FRAMEWORK["Frappe Framework · Web, session, API, ORM, quyền, job"]
        SHD["Custom app smart_helpdesk · M01–M10 và workflow AI-1"]
        ERP["ERPNext · Danh mục, kho, mua hàng, kế toán"]
        JOB["Scheduler và worker · PM, KPI và tác vụ nền"]
        UI --> FRAMEWORK
        FRAMEWORK --> SHD
        SHD --> ERP
        FRAMEWORK --> JOB
        JOB --> SHD
    end
    BROWSER --> UI
    FRAMEWORK --> DB[("MariaDB của site")]
    ERP --> DB
    SHD --> DB
    FRAMEWORK --> REDIS["Redis · Cache và hàng đợi"]
    FRAMEWORK --> FILES["Tệp của site · public / private"]
    SHD -->|"SDK boto3 phía server"| AWS["Amazon Bedrock Runtime · Converse API"]
```

### Cách đọc hình

1. Người dùng thao tác qua trình duyệt. Frappe cung cấp điểm nhận HTTP, xác thực và session.
2. Custom app xử lý quy tắc dịch vụ, trạng thái hồ sơ và quyền theo phạm vi nghiệp vụ.
3. Khi phát sinh nhập/xuất kho, mua hàng hoặc hóa đơn, app tạo và xử lý chứng từ ERPNext tương ứng.
4. Hồ sơ SHD và chứng từ ERPNext trên cùng site lưu trong database MariaDB của site đó.
5. Frappe quản lý cache, hàng đợi, worker, scheduler và tệp đính kèm.
6. Phần AI phía server chọn bằng chứng được phép đọc rồi gọi Amazon Bedrock Converse bằng AWS credentials được cấu hình.

Các ô Frappe, ERPNext và smart_helpdesk biểu diễn lớp phần mềm cùng tham gia thực thi trong môi trường Frappe. Số ô trong hình thể hiện trách nhiệm, còn số process triển khai được giải thích ở phần 13.

**Quyết định kiến trúc hiện tại** là ứng dụng ERP tích hợp theo các module nghiệp vụ. M01–M10 cùng nằm trong custom app và tận dụng nền tảng Frappe/ERPNext. Các lệnh gọi liên module chủ yếu là hàm Python trong cùng môi trường và transaction.

<a id="phan-4"></a>

## 4. Bench, Frappe, ERPNext và custom app

### 4.1. Bốn thành phần giữ vai trò gì?

| Thành phần | Vai trò | Ví dụ trong dự án |
|---|---|---|
| **Frappe Framework** | Nền tảng phát triển và vận hành ứng dụng | DocType, ORM, session, API, Desk, website, quyền, scheduler và job |
| **ERPNext** | App ERP xây trên Frappe, cung cấp nghiệp vụ chuẩn | Customer, Item, Warehouse, Stock Entry, Material Request, Purchase Order, Sales Invoice |
| **smart_helpdesk** | App riêng của dự án, bổ sung domain dịch vụ AIS | Hợp đồng dịch vụ, request/incident, WO/visit, reservation, estimate, KPI và trợ lý |
| **Bench** | Bộ công cụ quản lý môi trường Frappe, app, site và process | `bench init`, `get-app`, `new-site`, `install-app`, `migrate`, `start` |

Frappe quyết định ứng dụng được mô hình hóa và thực thi như thế nào. ERPNext cung cấp các nghiệp vụ ERP đã có. Custom app bổ sung các quyết định riêng của dịch vụ bảo trì. Bench được dùng để cài đặt, phát triển và vận hành môi trường chứa các thành phần này.

### 4.2. App, site và database

Một Bench có thư mục `apps/` chứa mã các app và thư mục `sites/` chứa cấu hình/dữ liệu theo site. Một site là một bản hệ thống với danh sách app đã cài, database và tệp riêng. Trong thiết lập MariaDB của dự án, tạo site mới tạo database cho site đó.

```text
frappe-bench/
├── apps/
│   ├── frappe/
│   ├── erpnext/
│   └── smart_helpdesk/       mã app từ repo này
├── sites/
│   ├── apps.txt
│   ├── common_site_config.json
│   ├── shd.localhost/        site phát triển
│   │   ├── site_config.json
│   │   ├── public/
│   │   └── private/
│   └── shd-test.…/           các site kiểm thử biệt lập
├── env/                     Python environment của Bench
├── config/
├── logs/
└── Procfile
```

Tên **site Frappe** như `shd.localhost` chỉ bản hệ thống đang chạy. Hồ sơ **SHD Site** chỉ một nhà máy/địa điểm của khách hàng bên trong hệ thống đó. Một site Frappe có thể quản lý nhiều khách hàng và nhiều SHD Site theo scope.

### 4.3. Dự án dùng những cơ chế nào của Frappe?

| Cơ chế | Cách dự án sử dụng |
|---|---|
| DocType chuẩn | JSON mô tả trường và quyền; Frappe đồng bộ vào database khi cài/migrate |
| ORM và Document | Đọc/tạo/lưu hồ sơ, kiểm validation và xử lý lifecycle |
| Desk, List, Form, Workspace | Giao diện vận hành và 10 lối tắt module |
| Website pages | Portal khách `/shd_portal` và trợ lý `/shd_assistant` |
| Whitelisted method | Điểm API được phép gọi từ browser hoặc client xác thực |
| Hooks | Nối quyền, kiểm ghi, kiểm stock/invoice/PO và job định kỳ |
| Role và permission hooks | Kiểm vai trò cùng company/customer/site/warehouse/resource |
| File | Lưu và kiểm truy cập bằng chứng/tài liệu, áp private files cho hồ sơ dịch vụ |
| Scheduler/worker | Thực thi tác vụ định kỳ như sinh kỳ PM và tạo/revise KPI |
| Transaction của database | Giữ thay đổi domain, journal và receipt nhất quán trong một command |

App khai báo `required_apps = ["erpnext"]`. Frappe phải có ERPNext trên site trước khi hoàn tất việc cài custom app và xử lý các liên kết tới DocType native.

### 4.4. Dự án tận dụng ERPNext ra sao?

| Nhu cầu | Thành phần ERPNext/Frappe được tái sử dụng | Phần SHD bổ sung |
|---|---|---|
| Khách hàng và đơn vị phục vụ | Customer, Company | Site, quyền đại diện, hợp đồng/entitlement |
| Danh mục phụ tùng/dịch vụ | Item, UOM, Price List, Item Price | Compatibility và vật tư yêu cầu theo WO |
| Tồn kho và giá vốn | Warehouse, Bin, Stock Entry, Stock Ledger Entry | Reservation, custody và Material Use theo visit |
| Mua hàng | Supplier, Material Request, Purchase Order, Purchase Receipt | Demand theo WO, duyệt đúng nội dung và liên kết nguồn |
| Bán hàng và phải thu | Sales Invoice, Payment Entry, sổ kế toán native | Estimate, Charge, kiểm phí đã duyệt và allocation tới invoice |
| Tài khoản và tệp | User, Role, File | Access Grant, Contact Authority, scope native, audit domain |
| Kiểm soát thời điểm kế toán | Fiscal Year và validation chứng từ native | Dữ liệu nền và bước đối soát của dịch vụ |

Chứng từ native tiếp tục chạy validation, tính toán và lifecycle của ERPNext. App sử dụng ORM và các hàm mapping của ERPNext cho chuỗi mua hàng, đồng thời giữ liên kết về hồ sơ dịch vụ.

### 4.5. Vì sao vẫn cần DocType riêng?

Nghiệp vụ AIS yêu cầu tách người báo lỗi, sự cố thực tế, gói việc, lần đến hiện trường, vật tư giữ chỗ và quyết định chi phí. Các hồ sơ SHD mô hình hóa những quan hệ này để kiểm deadline, quyền, phiên bản và trạng thái tại từng bước.

Ví dụ, `SHD Equipment` lưu hồ sơ kỹ thuật máy được phục vụ tại khách. ERPNext Asset tiếp tục mang ý nghĩa tài sản kế toán khi một tổ chức sử dụng nghiệp vụ Asset. Quyền sở hữu kế toán của máy khách và trách nhiệm bảo trì được quản lý theo từng loại hồ sơ tương ứng.

Nguồn Request/Incident hiện hành là các DocType SHD. Các bằng chứng Issue/Asset của lớp demo cũ trong repo cần được hiểu theo thời điểm tạo; việc chuyển dữ liệu lịch sử được xử lý bằng một kế hoạch mapping/migration riêng.

<a id="phan-5"></a>

## 5. Phân tầng logic bên trong ứng dụng

```mermaid
flowchart TB
    UI["Giao diện · Desk, portal khách, trợ lý"]
    API["Điểm vào server · Business commands, portal queries, assistant.ask"]
    DOMAIN["Domain services · operations, inventory, commercial, maintenance, reporting"]
    CONTROL["Kiểm soát dùng chung · security, core, native permissions, SLA"]
    DATA["Frappe Document / ORM / Query Builder · DocType SHD và chứng từ ERPNext"]
    DB[("MariaDB và tệp của site")]
    UI --> API
    API --> DOMAIN
    DOMAIN --> CONTROL
    CONTROL --> DATA
    DATA --> DB
```

### 5.1. Giao diện

Desk phục vụ người vận hành nội bộ, với danh sách, form và dialog thao tác nghiệp vụ. Form SHD được dùng để xem hồ sơ, còn nút thao tác gọi lệnh server để tạo/chuyển trạng thái.

Portal khách cung cấp danh mục site/máy trong scope, gửi yêu cầu, xem tiến độ, xem dự toán được phép đọc và quyết định khi có authority. Trợ lý KTV nhận câu hỏi gắn mã máy và hiển thị kết quả có nguồn.

### 5.2. Điểm vào server

- `api.execute` là điểm vào chung cho 40 command nghiệp vụ hiện có.
- `api.catalog` và `master_catalog` cung cấp thao tác/đầu vào phù hợp vai trò cho Desk.
- `portal_queries` cung cấp dữ liệu đọc theo IC-01 cho portal.
- `ai_context.get_context` lấy bằng chứng ERP theo quyền KTV.
- `assistant.ask` chạy workflow hỏi model và ghi log lượt tra cứu.

### 5.3. Domain services và kiểm soát

`operations.py` giữ luồng hồ sơ/tiếp nhận/tác nghiệp. `inventory.py` giữ kho và mua hàng. `commercial.py` giữ dự toán/charge/invoice. `maintenance.py` giữ PM và tìm catalog tri thức. `reporting.py` dựng KPI từ nguồn đã ghi nhận.

`core.py` cung cấp thao tác đọc có kiểm quyền, lock, tạo/thay đổi hồ sơ và journal. `security.py` giữ quyền SHD, `native_permissions.py` nối scope tới chứng từ ERPNext và `sla.py` tính deadline theo policy/lịch.

Một module nghiệp vụ có thể dùng nhiều file kỹ thuật. App đang có một Module Def `Smart Helpdesk`; M01–M10 là cách phân ranh trách nhiệm và trình bày nghiệp vụ trong cùng app. Workspace cung cấp 10 lối vào theo cách phân ranh này.

<a id="phan-6"></a>

## 6. Bản đồ 10 module và quan hệ

| Module | Trả lời câu hỏi | Đầu ra chính |
|---|---|---|
| M01 — Khách hàng/hợp đồng | Khách và máy được hưởng cam kết nào, ai có quyền quyết định? | Scope khách/site và entitlement tại thời điểm áp dụng |
| M02 — Tiếp nhận/SLA | Yêu cầu gì, ai chịu trách nhiệm, hạn nào cần đáp ứng? | Request/Incident đã triage và timeline dịch vụ |
| M03 — Điều phối/tác nghiệp | Ai làm, làm việc gì, trong lần nào, kết quả ra sao? | WO, visit, giờ công, khôi phục và nghiệm thu |
| M04 — Thiết bị/PM | Hồ sơ máy và lịch bảo trì/phát hiện cần theo tiếp là gì? | Kỳ PM, checklist và finding |
| M05 — Kho/vật tư | Có thể cấp bao nhiêu, giữ cho ca nào, ai đang giữ, đã dùng bao nhiêu? | Reservation, chuyển kho và tiêu hao có nguồn |
| M06 — Mua/bổ sung | Nhu cầu thiếu nào cần mua và hàng về đến đâu? | Demand nối MR/PO/PR và tình trạng nhận |
| M07 — Chi phí/hóa đơn | Khoản nào được duyệt, phát sinh từ đâu và đã lập hóa đơn chưa? | Estimate, Charge và Sales Invoice liên quan |
| M08 — Báo cáo/KPI | Dịch vụ và tài chính đang đạt gì, dựa trên dữ liệu nào? | Snapshot có kỳ/as_of/formula/source |
| M09 — Tri thức | SOP/bài học nào áp dụng đúng máy, phiên bản và quyền? | Catalog tri thức đã review, có nguồn |
| M10 — Quản trị/kiểm soát | Ai được làm gì, trong scope nào và kiểm lại lịch sử thế nào? | Quyền, authority, journal, receipt và vận hành |

```mermaid
flowchart LR
    M01["M01 · Khách và hợp đồng"] --> M02["M02 · Tiếp nhận và SLA"]
    M02 --> M03["M03 · Điều phối và tác nghiệp"]
    M04["M04 · Thiết bị và PM"] --> M03
    M04 --> M02
    M03 --> M05["M05 · Kho và vật tư"]
    M05 --> M06["M06 · Mua và bổ sung"]
    M06 --> M05
    M03 --> M07["M07 · Chi phí và hóa đơn"]
    M05 --> M07
    M07 --> M03
    M02 --> M08["M08 · Báo cáo và KPI"]
    M04 --> M08
    M07 --> M08
    M03 --> M09["M09 · Tri thức"]
    M09 --> AI["AI-1 · Trợ lý KTV"]
    M03 --> AI
    M10["M10 · Quyền, authority, audit"] -.-> M02
    M10 -.-> M05
    M10 -.-> M07
    M10 -.-> AI
```

Mũi tên liền biểu diễn bàn giao dữ liệu hoặc nghiệp vụ. Mũi tên nét đứt biểu diễn kiểm soát dùng chung. M10 áp dụng cho cả các module còn lại, các nét trong hình là những điểm minh họa.

AI-1 nằm ngang các nguồn dữ liệu mà KTV được phép đọc. M09 giữ quyền sở hữu tri thức, các module nghiệp vụ giữ quyền sở hữu fact dịch vụ và thương mại.

<a id="phan-7"></a>

## 7. Chi tiết từng module nghiệp vụ

Mỗi module bắt đầu bằng một sơ đồ để đọc trước phần mô tả chi tiết. Tên trong ô chỉ hồ sơ hoặc bước xử lý chính; nhãn trên mũi tên giải thích cách chúng phối hợp. Các hình ở phần này mô tả luồng nghiệp vụ và liên kết dữ liệu; phần 9 trình bày quan hệ ER và số lượng liên kết.

### 7.1. M01 — Khách hàng và hợp đồng

**Trách nhiệm** là xác lập khách/site/máy được phục vụ, policy cam kết và người đại diện được quyết định. ERPNext Customer/Company giữ danh mục nền; `SHD Site`, `SHD Agreement`, `SHD Entitlement`, `SHD Contact Authority` giữ domain dịch vụ.

```mermaid
flowchart TD
    CUSTOMER["ERPNext Customer · Khách hàng"] --> SITE["SHD Site · Nhà máy / địa điểm"]
    SITE --> EQUIPMENT["M04 · SHD Equipment · Máy được phục vụ"]
    COMPANY["ERPNext Company · Đơn vị cung cấp dịch vụ"] --> AGREEMENT["SHD Agreement · Hợp đồng và policy đã công bố"]
    CUSTOMER --> AGREEMENT
    SITE --> AGREEMENT
    AGREEMENT -->|"Áp theo thời điểm và phạm vi"| ENTITLEMENT["SHD Entitlement · Snapshot quyền lợi của ca"]
    EQUIPMENT -->|"Đối chiếu phạm vi máy"| ENTITLEMENT
    ENTITLEMENT --> INTAKE["M02 · Triage và tính SLA"]
    CUSTOMER --> AUTHORITY["SHD Contact Authority · Người đại diện có hiệu lực"]
    AUTHORITY -->|"Approve Cost"| ESTIMATE["M07 · Quyết định dự toán"]
    AUTHORITY -->|"Accept"| ACCEPTANCE["M03 · Khách nghiệm thu"]
```

Đọc hình từ danh mục khách/site/máy tới hợp đồng được áp cho một ca. Authority xác định ai được quyết định phía khách; entitlement giữ policy áp dụng cho ca đó.

**Luồng chính** đi từ tạo hồ sơ và hợp đồng nháp, công bố hợp đồng, xác định quyền lợi khi triage, rồi lưu entitlement snapshot gắn với ca. Snapshot có agreement ID, revision và policy đã áp dụng.

**Quy tắc quan trọng** gồm đúng customer/site/equipment/service type, đúng hiệu lực tại anchor của yêu cầu và xử lý rõ hợp đồng chồng lấn. Việc tạo phiên bản hợp đồng mới giữ nguyên policy trong snapshot của ca đã tiếp nhận. `Accept` và `Approve Cost` là hai quyền đại diện riêng, có thời hạn/hạn mức.

**Bàn giao** sang M02 để tính SLA và sang M07 để xác định coverage/duyệt phí. M10 kiểm quyền truy cập và authority ở các thao tác liên quan.

**Đã có** schema, command tạo/công bố/thu hồi, snapshot và cấu hình staging nạp lặp được. **Cần hoàn thiện** cấu hình chính sách thực tế, cảnh báo hợp đồng sắp hết hạn và các nhánh thay đổi phạm vi nâng cao.

Mã liên quan nằm trong `operations.py`, `security.py`, `sla.py` và `provision.py`. [Thiết kế M01](design/modules/m01_khach_hang_va_hop_dong.md).

### 7.2. M02 — Tiếp nhận yêu cầu và SLA

**Trách nhiệm** là ghi đầy đủ nội dung/thời điểm tiếp nhận, xác định sự cố và nghĩa vụ đáp ứng. Hồ sơ gồm `SHD Request`, `SHD Incident`, `SHD Wait Interval`.

```mermaid
flowchart TD
    IN["Khách / Điều phối · Nội dung và thời điểm báo"] --> REQUEST["SHD Request · Tiếp nhận yêu cầu"]
    REQUEST --> TRIAGE["Triage · Phân loại, ưu tiên và người phụ trách"]
    POLICY["M01 · Hợp đồng và entitlement"] --> TRIAGE
    TRIAGE --> SLA["SLA · Deadline phản hồi / khôi phục"]
    TRIAGE --> INCIDENT["SHD Incident · Sự cố được xác định / liên kết"]
    TRIAGE --> ACK["Acknowledge · Ghi nhận phản hồi"]
    INCIDENT --> WORK["M03 · Mở và thực hiện công việc"]
    REQUEST --> WAIT["SHD Wait Interval · Lý do, owner và ETA chờ"]
    WAIT -->|"No pause"| SLA
    WORK --> RESULT["Projection khôi phục và nghiệm thu"]
    ACK --> CLOSE["Close Request · Kiểm đủ điều kiện đóng"]
    RESULT --> CLOSE
    WAIT -->|"Khoảng chờ phải kết thúc"| CLOSE
```

Request giữ yêu cầu khách, Incident gom sự cố kỹ thuật, còn kết quả tác nghiệp quay về từ M03. Đường chờ có ETA riêng và tiếp tục chịu deadline SLA theo policy hiện tại.

Một Request thể hiện một yêu cầu/liên hệ. Incident thể hiện sự cố kỹ thuật chung. Khi nhiều Request được xác định cùng sự cố, chúng có thể liên kết cùng Incident để dùng chung nguồn công việc.

**Luồng chính** dùng `receive_request` → `triage` → `acknowledge`, rồi theo dõi khôi phục/nghiệm thu do M03 ghi nhận và `close_request` khi đủ điều kiện. Chờ được ghi bằng `wait`/`end_wait` với reason, owner và ETA.

**SLA** lấy anchor `reported_at` hoặc `received_at` từ policy hợp đồng, tính theo timezone/lịch/ngày nghỉ và lưu deadline vào ca. Policy hiện tại dùng `No pause`, nên thời gian chờ tiếp tục nằm trên đồng hồ SLA. ETA cung ứng hoặc ETA hẹn khách được theo dõi riêng với deadline.

**Đã có** command tiếp nhận/triage/phản hồi/chờ/đóng, lịch SLA được kiểm thử và portal khách đọc yêu cầu. **Cần hoàn thiện** hàng đợi điều phối, cảnh báo/escalation và các kênh tiếp nhận ngoài portal/Desk/API.

Mã liên quan nằm trong `operations.py`, `sla.py` và `portal_queries.py`. [Thiết kế M02](design/modules/m02_tiep_nhan_va_sla.md).

### 7.3. M03 — Điều phối và tác nghiệp

**Trách nhiệm** là phân chia công việc, bố trí KTV và giữ bằng chứng thực hiện. Hồ sơ gồm `SHD Work Source`, `SHD Work Order`, `SHD Technician`, `SHD Visit`, `SHD Time Log`, `SHD Acceptance`.

```mermaid
flowchart TD
    ORIGIN["Nguồn · Incident / Request dịch vụ / PM Occurrence"] --> SOURCE["SHD Work Source · Nguồn công việc"]
    SOURCE --> WO["SHD Work Order · Một gói việc"]
    WO --> ASSIGN["Phân công · Kiểm kỹ năng, lịch và nguồn lực"]
    TECH["SHD Technician · Hồ sơ KTV"] --> ASSIGN
    STOCK["M05 · Vật tư được giữ đủ"] --> ASSIGN
    ASSIGN --> VISIT["SHD Visit · Lượt thực hiện"]
    VISIT --> TIME["SHD Time Log · Công và giờ billable"]
    VISIT --> USE["M05 · Tiêu hao vật tư tại hiện trường"]
    VISIT --> RESTORE["Kiểm tra và khôi phục kỹ thuật"]
    RESTORE --> ACCEPT["SHD Acceptance · Khách nghiệm thu"]
    ACCEPT --> INTAKE["M02 · Cập nhật kết quả của yêu cầu"]
    TIME --> FINANCE["M07 · Đối soát phí theo nguồn"]
    USE --> FINANCE
```

Đọc hình theo nguồn → gói việc → lượt thực hiện → kết quả. Một WO có thể có nhiều visit; công và vật tư của các visit là đầu vào đối soát thương mại.

WorkSource xác định công việc xuất phát từ Incident, Request dịch vụ hoặc một kỳ PM. Một nguồn có thể có nhiều gói WO, mỗi gói có phạm vi và yêu cầu riêng. Visit ghi một lần thực hiện, cho phép một WO có nhiều lần đến hiện trường.

**Luồng chính** là tạo WO, khai báo vật tư, phân công, bắt đầu/kết thúc visit, ghi công, kiểm tra khôi phục và khách nghiệm thu. Server kiểm kỹ năng, khả dụng, lịch trùng và vật tư được giữ đủ qua thời điểm cần thiết. Giờ billable được tách với giờ thực tế.

**Bàn giao** nhu cầu và lượt dùng vật tư sang M05, công/vật tư có nguồn sang M07, fact khôi phục/nghiệm thu sang projection M02 và lịch sử sang M08/M09/AI-1. Callback có incident gốc, phân loại và cửa sổ quan sát.

**Đã có** các command và validation lõi, nhiều visit, correction và phân loại callback. **Cần hoàn thiện** màn hình lịch, UX KTV, đổi lịch/người trong phạm vi trạng thái hỗ trợ và workflow thay đổi phạm vi công việc đã thực hiện.

Mã liên quan chủ yếu ở `operations.py`, phối hợp `inventory.py` và `commercial.py`. [Thiết kế M03](design/modules/m03_dieu_phoi_va_tac_nghiep.md).

### 7.4. M04 — Thiết bị và bảo trì định kỳ

**Trách nhiệm** là giữ hồ sơ kỹ thuật máy và tổ chức PM có checklist/phiên bản. Hồ sơ gồm `SHD Equipment`, `SHD PM Plan`, `SHD PM Occurrence`, `SHD Finding`.

```mermaid
flowchart TD
    EQUIPMENT["SHD Equipment · Máy, model và địa điểm"] --> PLAN["SHD PM Plan · Lịch và checklist đã công bố"]
    PLAN -->|"Sinh theo version và ordinal"| OCC["SHD PM Occurrence · Kỳ PM và hạn gốc"]
    OCC --> WO["M03 · WorkSource và WO PM_MAIN"]
    WO --> CHECK["KTV · Visit, checklist và số đo"]
    CHECK --> COMPLETE["Occurrence Completed · Lưu kết quả kỳ"]
    CHECK --> FINDING["SHD Finding · Bất thường, owner và hạn"]
    FINDING --> CLASSIFY["Điều phối · Phân loại và ghi lý do"]
    CLASSIFY --> MONITOR["Monitor / No fault · Theo dõi hoặc kết luận"]
    CLASSIFY -->|"Repair"| INCIDENT["SHD Incident · Sự cố cần sửa"]
    INCIDENT --> REPAIR["M03 · Điều phối mở WO sửa chữa"]
    COMPLETE --> KPI["M08 · Đo PM theo hạn gốc"]
```

Kỳ PM giữ checklist/kết quả của lần bảo trì, còn finding giữ công việc cần theo tiếp. Nhánh Repair tạo Incident trước khi điều phối mở gói sửa chữa.

**Luồng chính** là tạo/công bố plan → sinh kỳ theo ordinal → tạo WO `PM_MAIN` qua WorkSource → KTV thực hiện checklist → hoàn kỳ và ghi finding → phân loại hành động tiếp.

Một plan áp dụng cho thiết bị và có first_due/interval_days/checklist. Occurrence lưu kỳ cụ thể cùng plan version, due gốc và checklist đã áp. Hoãn kỳ lưu hạn điều chỉnh và giữ hạn gốc để đo PM đúng hạn.

Finding phải có mô tả, mức độ, owner và hạn theo tiếp. Nhánh `Repair` hiện tạo Incident; điều phối tiếp tục mở WO từ Incident đó. Khi cần cam kết/SLA cho ca phát hiện từ PM, nhóm cần nối intake/entitlement tương ứng theo workflow đã chọn.

**Đã có** sinh kỳ chống trùng, hoãn, kiểm số đo/đơn vị, nhiều finding và job PM theo user dịch vụ. **Cần hoàn thiện** màn hình hồ sơ máy/checklist và vận hành scheduler trên staging đích. Lịch sử chuyển site, meter-based PM và IoT thuộc nâng cấp.

Mã liên quan nằm trong `maintenance.py`, `operations.py` và `tasks.py`. [Thiết kế M04](design/modules/m04_thiet_bi_va_bao_tri.md).

### 7.5. M05 — Kho và vật tư

**Trách nhiệm** là giữ được cam kết vật tư cho WO và đối chiếu lượng thực dùng với sổ kho. ERPNext giữ Item, Warehouse, Bin, Stock Entry và Stock Ledger Entry. SHD thêm `Reservation`, `Material Use`, `Compatibility` và yêu cầu vật tư trong WO.

```mermaid
flowchart TD
    WO["M03 · WO và yêu cầu vật tư"] --> CHECK["Kiểm mặt hàng, compatibility và tồn khả dụng"]
    MASTER["ERPNext Item / Warehouse / Bin"] --> CHECK
    CHECK -->|"Đủ hàng: reserve"| HOLD["SHD Reservation · Lượng giữ cho WO"]
    CHECK -->|"Thiếu hàng: lập nhu cầu"| DEMAND["M06 · SHD Demand và mua bổ sung"]
    HOLD -->|"transfer_reserved khi cần"| TRANSFER["Stock Entry · Material Transfer"]
    TRANSFER --> TARGET["Reservation tại kho đích"]
    HOLD -->|"consume tại visit"| USE["SHD Material Use · Lượng thực dùng"]
    TARGET --> USE
    USE --> ISSUE["Stock Entry · Material Issue đã submit"]
    ISSUE --> LEDGER["Stock Ledger / Bin · Tồn vật lý và giá vốn"]
    USE --> FINANCE["M07 · Charge có nguồn vật tư"]
    HOLD -->|"release phần còn lại"| RELEASE["Giải phóng lượng giữ có lý do"]
```

Reservation cam kết lượng có thể cấp, Material Use ghi lượng thực dùng, còn Stock Entry làm thay đổi tồn vật lý. Khi thiếu hàng, người phụ trách tiếp tục luồng bổ sung của M06.

| Hành động | Tác động nghiệp vụ | Chứng từ/số dư |
|---|---|---|
| `reserve` | Giữ lượng cho WO | Tạo reservation, giữ nguyên tồn vật lý |
| `transfer_reserved` | Bàn giao lượng đang giữ sang kho khác | Material Transfer và reservation kho đích |
| `consume` | Ghi thực dùng tại visit đang mở | Material Use và Material Issue đã submit |
| `release_reservation` | Kết thúc lượng giữ còn lại có lý do | Cập nhật reservation, giữ nguyên vị trí vật lý |

**Tồn khả dụng** hiện được tính từ actual trong Bin trừ các reservation trạng thái đang giữ. Giữ chỗ có thời điểm hết hạn; trạng thái được giải phóng qua chuyển đổi rõ ràng. Command kiểm lock Bin/hold để hai ca cạnh tranh không cùng giữ vượt lượng có thể cấp.

**Bàn giao** sang M06 khi cần bổ sung và sang M07 khi có Material Use để đối soát cost/charge. Invoice dịch vụ giữ `update_stock=0` vì vật tư đã được xuất qua consume.

**Đã có** luồng giữ/chuyển/dùng/release và stock guard trên các đường native liên quan. **Cần hoàn thiện** quản lý hold hết hạn, trả hàng chưa dùng có chứng từ, quy tắc kho cách ly và kiểm kê trong bối cảnh hold đang mở. Serial/batch/core return cần workflow chuyên biệt.

Mã liên quan nằm trong `inventory.py` và hooks kiểm chứng từ/sổ kho. [Thiết kế M05](design/modules/m05_kho_va_vat_tu.md).

### 7.6. M06 — Mua hàng và bổ sung

**Trách nhiệm** là truy nguồn nhu cầu từ WO tới đơn mua và hàng nhận. `SHD Demand` giữ nguồn công việc; ERPNext Material Request, Purchase Order và Purchase Receipt giữ chứng từ mua.

```mermaid
flowchart TD
    WO["M03 / M05 · Nhu cầu vật tư của WO"] --> DEMAND["SHD Demand · Nhu cầu có nguồn"]
    DEMAND --> NET["Tính lượng cần mua sau đối chiếu tồn / cung"]
    NET --> MR["Material Request · Nháp đề nghị mua"]
    MR -->|"Submit MR và map"| PO["Purchase Order · Nháp đặt mua"]
    SUPPLIER["ERPNext Supplier · Nhà cung cấp"] --> PO
    PO --> APPROVE["Service Manager · Duyệt đúng hash PO"]
    APPROVE --> ORDER["Purchase Order · Submitted"]
    ORDER --> RECEIPT["Purchase Receipt · Nhận từng đợt"]
    RECEIPT --> GOOD["Hàng tốt · Kho sử dụng"]
    RECEIPT --> REJECT["Hàng bị loại · Kho cách ly"]
    GOOD --> STOCK["M05 · Tiếp tục giữ / cấp cho WO"]
    RECEIPT --> STATUS["Demand · Đối chiếu lượng đáp ứng"]
```

Demand nối nhu cầu dịch vụ với chuỗi chứng từ mua ERPNext. Tổng lượng nhận của PO và lượng hàng tốt có thể dùng cho WO được đối chiếu riêng.

**Luồng chính** là `create_demand` → `requisition` → `prepare_purchase_order` → `approve_purchase_order` → `receive_purchase`.

`requisition` tạo MR nháp sau khi tính net theo stock/supply trong phạm vi baseline. `prepare_purchase_order` submit MR khi cần để map sang PO nháp. Manager duyệt đúng hash của nội dung PO; sau đó PO được submit. Nhận hàng tạo Purchase Receipt, tách lượng tốt và lượng bị loại vào kho cách ly riêng.

**Bàn giao** tình trạng nhu cầu/hàng về cho M05, và ETA cho điều phối khi phần IC-03 được hoàn thiện. M10 kiểm vai trò, nguồn demand và kho được phép dùng.

**Đã có** chuỗi MR/PO/PR, duyệt hash, retry và nhận một phần. Baseline hỗ trợ một demand/item trên PO. **Cần hoàn thiện** thay ETA có lịch sử, mua bù/nhận thay thế sau reject, kết thúc demand thiếu và allocation nhiều nguồn cung. Việc PO nhận đủ tổng lượng tốt + lỗi vẫn phải được đối chiếu với lượng dùng được để đáp ứng nhu cầu.

Mã liên quan chủ yếu ở `inventory.py`. [Thiết kế M06](design/modules/m06_mua_hang_va_bo_sung.md).

### 7.7. M07 — Chi phí, dự toán và hóa đơn

**Trách nhiệm** là chứng minh khoản tính phí có nguồn, được duyệt và được lập chứng từ đúng. SHD giữ `Estimate`, `Charge`; ERPNext giữ Sales Invoice, Payment Entry và nghiệp vụ kế toán native.

```mermaid
flowchart TD
    WO["M03 · Phạm vi WO và vật tư / công dự kiến"] --> ESTIMATE["SHD Estimate · Nội dung và binding hash"]
    ESTIMATE --> DECISION["Khách có authority · Quyết định đúng hash / hạn"]
    DECISION -->|"Được duyệt khi cần"| EXEC["M03 / M05 · Thực hiện qua gate approval"]
    EXEC --> SOURCE["SHD Time Log / Material Use · Nguồn thực tế"]
    SOURCE --> CHARGE["SHD Charge · Cost, policy và số được tính phí"]
    ESTIMATE -->|"Đối chiếu lượng / giá đã duyệt"| CHARGE
    CHARGE --> INVOICE["Sales Invoice · Nháp, update_stock = 0"]
    ACCEPT["M03 · Khách đã nghiệm thu"] --> INVOICE
    INVOICE --> SUBMIT["ERPNext · Kiểm tra và submit hóa đơn"]
    SUBMIT --> PAYMENT["ERPNext · Payment Entry / theo dõi phải thu"]
    SUBMIT --> KPI["M08 · Fact doanh thu đã submit"]
```

Dự toán giữ nội dung được quyết định; charge giữ khoản có nguồn thực tế; invoice giữ chứng từ bán hàng. Nhánh thanh toán dùng nghiệp vụ native và còn cần nghiệm thu riêng theo phạm vi bàn giao.

**Luồng chính** gồm lập dự toán có line item/quantity/rate, khách quyết định đúng hash, đối soát nguồn Material Use/Time Log, lập invoice nháp và submit native sau kiểm tra.

Charge gắn một nguồn công hoặc vật tư. Vật tư có giá vốn từ giao dịch kho; công có cost basis được xác nhận. Warranty, Goodwill và Billable có quy tắc riêng. Charge billable phải nằm trong item/lượng/giá đã được duyệt.

**Kiểm soát** gồm estimate hết hạn/đổi nội dung phải quyết định lại, người duyệt còn authority, source không bị đối soát trùng, invoice khớp charge và không xuất kho thêm. KTV được phân công có thể qua gate kiểm dự toán khi thực hiện mà quyền đọc Finance tiếp tục được kiểm riêng.

**Đã có** core dự toán/charge/invoice, guard submit và hủy invoice đã submit qua manager review. `prepare_invoice` trả draft `docstatus=0`. **Cần hoàn thiện** UI kế toán, nghiệm thu Payment Entry, giải phóng allocation của invoice nháp bỏ dở và luồng điều chỉnh nâng cao. Credit note, nhiều invoice cho một nguồn phí và ngoại tệ cần chính sách bổ sung.

Mã liên quan nằm trong `commercial.py` và quyền native. [Thiết kế M07](design/modules/m07_chi_phi_va_hoa_don.md).

### 7.8. M08 — Báo cáo và KPI

**Trách nhiệm** là tạo số đo có thể truy nguồn và tái đối chiếu theo thời điểm. `SHD KPI Snapshot` giữ kỳ, as_of, formula version, watermark, metrics, source_events và bản bị thay thế.

```mermaid
flowchart TD
    SERVICE["M02 / M03 / M04 · Fact dịch vụ, callback và PM"] --> EVENTS["SHD Event · Journal có actor và thời gian"]
    FINANCE["M05 / M07 · Fact cost và invoice"] --> EVENTS
    EVENTS --> ENGINE["Reporting · Lọc scope và tính theo formula"]
    CUT["Đầu vào · Kỳ báo cáo, as_of và quyền người chạy"] --> ENGINE
    ENGINE --> SNAPSHOT["SHD KPI Snapshot · Provisional"]
    SNAPSHOT --> METRICS["SLA / PM / FTFR / Tài chính và phần dữ liệu thiếu"]
    SNAPSHOT --> TRACE["source_events / watermark · Truy nguồn số liệu"]
    LATE["Event muộn hoặc yêu cầu revise"] --> REVISE["Tính lại theo thời điểm mới"]
    SNAPSHOT --> REVISE
    REVISE --> NEXT["Snapshot mới · supersedes bản trước"]
```

Engine dựng kết quả từ journal theo phạm vi và thời điểm cắt. Khi có dữ liệu bổ sung, bản revise nối về snapshot trước để giữ lịch sử cách số liệu được hình thành.

Reporting đọc các fact từ SHD Event trong phạm vi được cấp rồi tính SLA phản hồi/khôi phục, PM theo hạn gốc, FTFR có cửa sổ callback và tài chính theo cohort ca dịch vụ. Các tỷ lệ có tử số/mẫu số, phần thiếu và trạng thái chưa đủ cửa sổ.

Snapshot lưu ở trạng thái Provisional. Khi có event muộn hoặc cần revise, hệ thống tạo snapshot mới nối về bản trước qua supersedes. Revenue dùng invoice đã submit. Cost vật tư/công và phần thiếu định giá được thể hiện riêng.

**Đã có** engine snapshot và job tạo/revise theo lookback cấu hình. **Cần hoàn thiện** dashboard, drill-down thuận tiện, queue hành động và chính sách chốt kỳ. Phần `operational_exceptions` trong metrics hiện có cung cấp đầu vào cho giao diện queue tiếp theo.

Mã liên quan nằm trong `reporting.py`, `tasks.py`, journal và invoice hooks. [Thiết kế M08](design/modules/m08_bao_cao_va_kpi.md).

### 7.9. M09 — Tri thức kỹ thuật

**Trách nhiệm** là quản lý nguồn tri thức dùng được theo model, phiên bản, người review, hiệu lực và scope. Hồ sơ hiện có là `SHD Knowledge`, với title/content/document_version/source_reference/reviewed_by và liên kết lesson_work_order khi áp dụng.

```mermaid
flowchart TD
    AUTHOR["Người có quyền · Soạn SOP / nội dung kỹ thuật"] --> DRAFT["SHD Knowledge · Draft và phiên bản tài liệu"]
    DRAFT --> REVIEW["Knowledge Reviewer · Review nguồn và phạm vi áp dụng"]
    REVIEW --> PUBLISHED["SHD Knowledge · Published"]
    PUBLISHED --> FILTER["Lọc theo model, hiệu lực, trạng thái và scope"]
    FILTER --> SEARCH["search_knowledge · Tra cứu keyword"]
    SEARCH --> KTV["KTV · Đọc tri thức phù hợp"]
    FILTER --> CONTEXT["ai_context · Tập SOP được phép dùng"]
    HISTORY["M03 / M04 · Visit và finding đúng quyền"] --> CONTEXT
    CONTEXT --> AI["AI-1 · Tổng hợp có nguồn qua Bedrock"]
    PUBLISHED --> REVOKE["Thu hồi · Ngừng cung cấp nguồn cho tra cứu mới"]
```

Luồng chính đi từ nội dung được review tới catalog có hiệu lực. AI lấy SOP từ catalog cùng bằng chứng nghiệp vụ; module sở hữu fact vẫn kiểm quyền của bằng chứng đó.

**Luồng chính** gồm tạo nháp → review/công bố → tra cứu → thu hồi hoặc công bố bản mới. Tra cứu keyword hiện tại lọc trạng thái Published, model, ngày hiệu lực và quyền đọc.

**Bàn giao** catalog và nguồn cho KTV/AI-1. AI context lấy tập SOP hợp lệ cùng lịch sử đã lọc quyền. Nguồn dữ liệu live như stock/charge/state vẫn được đọc từ module nghiệp vụ sở hữu chúng.

**Đã có** catalog phiên bản, publish/revoke, keyword search và đầu đọc cho trợ lý. **Cần hoàn thiện** corpus được kiểm duyệt, UX catalog và luồng tạo bài học từ WO có kiểm quyền nguồn. Parse/OCR, chunk, index generation, vector search và hybrid retrieval nằm trong thiết kế mở rộng.

Mã liên quan nằm trong `maintenance.py`, `ai_context.py` và cấu hình DocType. [Thiết kế M09](design/modules/m09_tri_thuc_va_tro_ly_ai.md).

### 7.10. M10 — Quản trị và kiểm soát

**Trách nhiệm** là kiểm vai trò, phạm vi dữ liệu, thẩm quyền quyết định, lịch sử và khả năng vận hành. Hồ sơ chính gồm `SHD Access Grant`, `SHD Contact Authority`, `SHD Event`, `SHD Command`; `SHD AI Run` giữ audit của lượt AI.

```mermaid
flowchart TD
    USER["Frappe User / Role · Danh tính và vai trò"] --> API["Business API · Thao tác nghiệp vụ"]
    API --> CHECK["Kiểm role, scope, phân công và điều kiện trạng thái"]
    GRANT["SHD Access Grant · Phạm vi tài nguyên"] --> CHECK
    AUTHORITY["SHD Contact Authority · Thẩm quyền phía khách"] -->|"Khi quyết định chi phí / nghiệm thu"| CHECK
    CHECK --> DOMAIN["M01–M09 · Handler được phép thực hiện"]
    DOMAIN --> COMMAND["SHD Command · Receipt và chống ghi trùng"]
    DOMAIN --> EVENT["SHD Event · Actor và lịch sử thay đổi"]
    DOMAIN --> NATIVE["ERPNext / File · Quyền native và scope SHD"]
    USER --> ASSISTANT["AI-1 · Đọc bằng chứng theo quyền KTV"]
    GRANT --> ASSISTANT
    ASSISTANT --> AIRUN["SHD AI Run · Audit lượt hỏi theo actor"]
```

Hình gom các lớp kiểm soát dùng chung quanh thao tác nghiệp vụ và AI. Receipt, thay đổi domain và event thuộc cùng transaction command; AI Run theo dõi lượt hỏi trong workflow AI riêng.

Frappe User/Role/File và các quyền native là nền tảng. SHD thêm grant company/customer/site/warehouse/resource, authority có hiệu lực/hạn mức, quy tắc chống direct write và điều kiện đọc/list trên chứng từ native mang nguồn SHD.

**Bàn giao** chính sách kiểm soát tới mọi entry point, gồm Desk, portal, API, file, scheduler và AI. Command journal/receipt giúp đối soát actor và lần gửi lặp. Backup/restore được kiểm bằng dữ liệu, liên kết, file và quyền sau phục hồi.

**Đã có** role/grant/authority, journal/receipt, native permission hooks, log AI theo actor và script kiểm restore local. **Cần hoàn thiện** onboarding/offboarding thực tế, audit dữ liệu legacy/native độc lập, cấu hình runner CI và kiểm vận hành trên môi trường bàn giao. Duyệt nhiều cấp/delegation/SSO thuộc nâng cấp.

Mã liên quan nằm trong `security.py`, `native_permissions.py`, `core.py`, `api.py`, `install.py` và `recovery.py`. [Thiết kế M10](design/modules/m10_quan_tri_va_kiem_soat.md).

<a id="phan-8"></a>

## 8. Các luồng nghiệp vụ xuyên module

### 8.1. Ca sửa chữa từ khách báo tới hóa đơn

```mermaid
flowchart TD
    A["M01 · Khách, máy, hợp đồng và authority"] --> B["M02 · Receive request và triage"]
    B --> C["Entitlement snapshot · Incident và deadline"]
    C --> D["M03 · WorkSource và Work Order"]
    D --> E["M07 · Dự toán và quyết định khách khi cần"]
    D --> F["M05 · Khai vật tư và giữ chỗ"]
    E --> G["M03 · Assign và bắt đầu visit"]
    F --> G
    G --> H["KTV · Ghi công, tiêu hao, kết quả và thử máy"]
    H --> I["M03 · Khôi phục kỹ thuật"]
    I --> J["Khách nghiệm thu"]
    J --> K["M02 · Đủ điều kiện đóng Request"]
    H --> L["M07 · Đối soát charge theo nguồn"]
    J --> M["Sales Invoice nháp"]
    L --> M
    M --> N["Submit và thanh toán native"]
    K --> O["M08 · Snapshot theo nguồn và thời điểm"]
    N --> O
```

Thứ tự cụ thể của dự toán và chuẩn bị có thể khác theo ca, nhưng command thực hiện phải qua gate trạng thái/approval đang áp dụng. Khi WO đã có estimate, start/consume/restore kiểm tính hợp lệ của quyết định trước khi tiếp tục.

Một Request có thể liên quan nhiều gói việc bắt buộc. Projection chỉ ghi khôi phục/nghiệm thu tổng hợp khi các gói bắt buộc đã đạt mốc tương ứng. Đóng Request còn kiểm các khoảng chờ đang mở.

### 8.2. Thiếu vật tư và mua bổ sung

```mermaid
flowchart LR
    WO["Work Order thiếu vật tư"] --> DEMAND["SHD Demand"]
    DEMAND --> MR["Material Request nháp"]
    MR --> PO["Submit MR và map · Purchase Order nháp"]
    PO --> REVIEW["Manager duyệt hash PO"]
    REVIEW --> ORDERED["PO submitted"]
    ORDERED --> PR["Purchase Receipt submitted"]
    PR --> GOOD["Hàng tốt · Kho sử dụng"]
    PR --> REJECT["Hàng bị loại · Kho cách ly"]
    GOOD --> HOLD["Giữ vật tư cho WO · và điều phối tiếp"]
```

Ví dụ nghiệm thu có demand 5, tồn ban đầu 1 và MR/PO mua 4. Khi nhận 3 tốt + 1 lỗi, Purchase Receipt ghi đủ tổng lượng nhận, còn nhu cầu sử dụng cần được đối chiếu theo lượng tốt. Nhánh mua bù/nhận thay thế và allocation là phần C03 đang được phân công hoàn thiện.

### 8.3. PM phát hiện bất thường

```mermaid
flowchart LR
    PLAN["PM Plan đã công bố"] --> OCC["PM Occurrence · đúng plan version và ordinal"]
    OCC --> SOURCE["WorkSource PM"]
    SOURCE --> PMWO["WO PM_MAIN và visit"]
    PMWO --> CHECK["Checklist, số đo · và nhiều finding"]
    CHECK --> COMPLETE["Occurrence Completed"]
    CHECK --> FINDING["Finding có owner và hạn"]
    FINDING --> CLASSIFY["Monitor / Repair / No fault"]
    CLASSIFY --> INC["Nhánh Repair · tạo Incident"]
    INC --> REPAIR["Mở WorkSource và WO sửa"]
```

Hoàn một kỳ PM giữ được checklist/kết quả đã áp dụng. Finding tiếp tục có vòng đời riêng để người phụ trách theo dõi. SLA/coverage cho phần sửa phát sinh cần được xử lý theo quy trình intake/hợp đồng tương ứng.

### 8.4. Một chuỗi truy nguồn thương mại

```text
WO → Visit → Material Use → Stock Entry → giá vốn vật tư
           → Time Log → giờ công và cost basis
                            ↓
Estimate được duyệt → Charge theo nguồn → Sales Invoice nháp
                                         ↓
                                  Submit native
                                         ↓
                               Payment Entry / phải thu
```

Chuỗi này giúp trả lời một khoản trên hóa đơn xuất phát từ vật tư/công nào, người nào đã thực hiện và khách đã đồng ý nội dung nào. Cost, giá bán, invoice net total và tiền đã thanh toán là các đại lượng có nguồn riêng.

<a id="phan-9"></a>

## 9. Mô hình dữ liệu và phiên bản

### 9.1. Nhóm 29 DocType SHD trong workspace 0.2.0

| Nhóm sở hữu | DocType |
|---|---|
| M01 | SHD Site, SHD Agreement, SHD Entitlement, SHD Contact Authority |
| M02 | SHD Request, SHD Incident, SHD Wait Interval |
| M03 | SHD Work Source, SHD Work Order, SHD Technician, SHD Visit, SHD Time Log, SHD Acceptance |
| M04 | SHD Equipment, SHD PM Plan, SHD PM Occurrence, SHD Finding |
| M05 | SHD Reservation, SHD Material Use, SHD Compatibility |
| M06 | SHD Demand |
| M07 | SHD Estimate, SHD Charge |
| M08 | SHD KPI Snapshot |
| M09 | SHD Knowledge |
| M10 | SHD Access Grant, SHD Event, SHD Command |
| AI/audit | SHD AI Run |

Contact Authority được M01 dùng cho quyết định khách, M10 kiểm soát. Log AI dùng resource Knowledge trong permission mapping hiện tại và thêm giới hạn actor. Bảng trên là cách phân nhóm đọc tài liệu; các DocType có thể tham gia nhiều module.

### 9.2. Các quan hệ cần hiểu trước khi đọc ER chi tiết

```mermaid
erDiagram
    CUSTOMER ||--o{ SHD_SITE : operates
    SHD_SITE ||--o{ EQUIPMENT : hosts
    AGREEMENT ||--o{ ENTITLEMENT : applied_as
    ENTITLEMENT o|--o{ REQUEST : governs
    INCIDENT o|--o{ REQUEST : receives_reports
    INCIDENT o|--o| WORK_SOURCE : origin
    REQUEST o|--o| WORK_SOURCE : origin
    PM_OCCURRENCE o|--o| WORK_SOURCE : origin
    WORK_SOURCE ||--o{ WORK_ORDER : packages
    WORK_ORDER ||--o{ VISIT : performed_in
    VISIT ||--o{ TIME_LOG : records
    WORK_ORDER ||--o{ RESERVATION : holds
    RESERVATION ||--o{ MATERIAL_USE : consumed_as
    VISIT ||--o{ MATERIAL_USE : uses
    WORK_ORDER ||--o{ ESTIMATE : proposed_for
    WORK_ORDER ||--o{ CHARGE : reconciles
    WORK_ORDER ||--o{ DEMAND : requests_supply
    WORK_ORDER ||--o{ ACCEPTANCE : accepted_in
    PM_PLAN ||--o{ PM_OCCURRENCE : schedules
    PM_OCCURRENCE ||--o{ FINDING : discovers
```

Hình tập trung vào quan hệ domain chính. WorkSource có ràng buộc chọn đúng một trong ba FK nguồn. Một request sửa đã nối Incident dùng nguồn Incident để gom đúng công việc. Unique key của nguồn/package/generation và của kỳ PM bảo vệ việc tạo lặp.

### 9.3. Trường dùng chung và khóa

Phần lớn hồ sơ SHD dùng company/customer/site, status, revision và details. DocType riêng bổ sung các Link, timestamp, quantity hoặc policy cần thiết. Company là đơn vị thực hiện dịch vụ; Customer là khách; SHD Site là địa điểm phục vụ.

Frappe cấp `name` làm ID hồ sơ, đa số SHD dùng tên dạng hash. SHD Command dùng ID tính từ actor/command/idempotency key. Field `equipment_code` là mã nghiệp vụ để KTV tra cứu máy.

Mỗi DocType chuẩn tương ứng bảng có tiền tố `tab` trong MariaDB, ví dụ `tabSHD Work Order`. Link là tham chiếu tới tên hồ sơ của DocType đích. Validation/unique/check/locking được phối hợp theo từng bất biến.

### 9.4. Version và snapshot

| Cơ chế | Dùng để giữ điều gì? |
|---|---|
| `revision` | Phiên bản thay đổi của hồ sơ SHD |
| Entitlement snapshot | Policy hợp đồng đã áp vào ca tại anchor |
| Checklist trên occurrence | Nội dung PM đã áp cho kỳ cụ thể |
| Estimate và binding hash | Phạm vi/item/lượng/giá/hạn được quyết định |
| SHD Event | Payload phiên bản của thay đổi nghiệp vụ cùng actor/thời gian/command |
| KPI snapshot và supersedes | Kết quả tính theo kỳ/as_of và bản revise |
| Knowledge document_version | Phiên bản tài liệu được review và áp dụng |

Các DocType nghiệp vụ giữ trạng thái hiện hành. Journal giữ lịch sử phiên bản để truy nguồn và dựng báo cáo theo thời điểm. Hiện các projection chính được cập nhật đồng bộ trong command; kế hoạch outbox/broker nằm ở thiết kế mở rộng.

### 9.5. Các mốc thời gian

`reported_at` là lúc khách báo sự việc; `received_at` là lúc AIS nhận; `recorded_at` là lúc ghi nhận trong hệ thống. `occurred_at` của event ghi thời điểm nghiệp vụ thực tế. `as_of` của báo cáo xác định dữ liệu đã biết đến thời điểm cắt.

Timestamp có offset được chuẩn hóa theo timezone site trước khi lưu. API đọc portal xuất ISO 8601 có offset qua `query_contract.py`. AI context hiện có quy ước timestamp riêng được ghi trong contract của endpoint. Khi tích hợp cần dùng đúng contract của giao diện đang gọi.

<a id="phan-10"></a>

## 10. API, command, transaction và chống ghi trùng

### 10.1. Một thao tác ghi đi qua đâu?

```mermaid
sequenceDiagram
    actor User as Người dùng
    participant UI as Desk hoặc Portal
    participant API as api.execute
    participant SEC as Role, scope, authority
    participant DOM as Domain handler
    participant DB as MariaDB
    User->>UI: Chọn thao tác và nhập dữ liệu
    UI->>API: POST command, payload, idempotency_key
    API->>SEC: Kiểm danh tính và role
    API->>DB: Tạo hoặc đọc command receipt theo khóa
    API->>DOM: Gọi handler đã đăng ký
    DOM->>SEC: Kiểm scope, state và authority liên quan
    DOM->>DB: Lock, thay đổi domain và chứng từ native
    DOM->>DB: Ghi SHD Event
    API->>DB: Ghi kết quả vào receipt
    API-->>UI: Trả ID, trạng thái và kết quả
    UI-->>User: Hiển thị kết quả hoặc lỗi cần xử lý
```

HTTP POST thành công được commit theo transaction của Frappe. Khi validation thất bại, logic command rollback về savepoint phù hợp. Deadlock/timeout giao dịch được xử lý bằng rollback và lỗi có thể retry.

### 10.2. Giao diện business command

```http
POST /api/method/smart_helpdesk.api.execute
Content-Type: application/json
```

```json
{
  "command": "reserve",
  "payload": {
    "work_order_id": "ID-WO-DO-SERVER-TRA",
    "item": "MA-VAT-TU",
    "warehouse": "TEN-KHO",
    "quantity": "1",
    "expires_at": "2026-12-01T17:00:00+07:00"
  },
  "idempotency_key": "intent-reserve-demo-001"
}
```

Đây là ví dụ cấu trúc, các ID cần lấy từ site thực tế. Browser dùng session và CSRF. Client được cấu hình hợp lệ có thể dùng token user. API chấp nhận object payload JSON hoặc chuỗi JSON do form/Desk truyền lên, rồi kiểm đối số handler và loại nội dung.

### 10.3. Idempotency và cạnh tranh

Một ý định ghi giữ ổn định key dài 8–160 ký tự. Cùng actor/command/key/payload trả receipt cũ sau khi kiểm lại quyền truy nguồn. Cùng key nhưng payload khác trả `IDEMPOTENCY_CONFLICT`.

Nếu timeout làm client chưa biết kết quả, retry giữ nguyên ý định và key. Unique key và row locks bảo vệ các nhánh command, nguồn WO, kỳ PM, demand và charge. Riêng stock dùng khóa trên Bin/hold để tính theo dữ liệu đang có hiệu lực khi cạnh tranh.

`SHD Command`, thay đổi domain và `SHD Event` được lưu trong cùng transaction command. AI ask có log lượt hỏi riêng; mỗi lượt model hiện được quản lý bằng quota và giới hạn một dispatch.

### 10.4. Các nhóm API hiện có

| Nhóm | Điểm vào | Mục đích |
|---|---|---|
| Business commands | `smart_helpdesk.api.execute` | 40 lệnh gồm cả một số tra cứu nghiệp vụ có receipt |
| Catalog | `smart_helpdesk.api.catalog`, `master_catalog` | Đầu vào thao tác Desk theo vai trò |
| Portal đọc | `portal_queries.list_requests`, `intake_catalog`, `get_request` | Dữ liệu khách theo scope và IC-01 |
| AI context | `ai_context.get_context` | Hồ sơ máy, lịch sử và SOP cho KTV |
| AI runtime | `assistant.ask` | Gọi Bedrock, kiểm kết quả và lưu AI Run |
| Native Frappe/ERPNext | Entry point native được cấp quyền | Xem/submit/chứng từ kế toán và các thao tác chuẩn |

### 10.5. Contract giữa ba người phát triển

IC-01 mô tả portal; IC-02 vật tư/lịch; IC-03 cung ứng/ETA; IC-04 tài chính/KPI; IC-05 tri thức/AI; IC-06 queue; IC-07 notification; IC-08 quyền/bootstrap.

IC-01 và IC-05 đã có API tương ứng. Các interface mới còn lại giữ trạng thái đề xuất trong contract cho tới khi người phụ trách hiện thực. Nhóm dùng schema/mock để làm UI và consumer test song song; sau đó nối provider và kiểm integration.

Quy ước SourceRef gồm doctype/name/revision/modified để drill-down, còn quyền ghi và duyệt được xác minh riêng ở command. Thay kiểu/đơn vị/semantics cần cập nhật phiên bản và consumer liên quan. [Contract tích hợp](implementation/contract_tich_hop_nhom_3_nguoi.md), [schema IC-01](implementation/contracts/IC-01/response.schema.json).

<a id="phan-11"></a>

## 11. Quyền, thẩm quyền và bảo vệ dữ liệu

### 11.1. Các lớp kiểm tra

```text
User được xác thực và còn enabled
             ↓
Role có quyền gọi loại thao tác
             ↓
Grant đúng company / customer / site / warehouse / resource
             ↓
Quan hệ dữ liệu và phân công WO hợp lệ
             ↓
State / version / hash / expiry hợp lệ
             ↓
Contact Authority nếu là quyết định phía khách
             ↓
Native DocPerm / validation khi đi qua ERPNext
```

Role trả lời loại thao tác người dùng được làm. Grant giới hạn phạm vi tài nguyên. Authority xác định người đại diện được duyệt chi phí hoặc nghiệm thu cho khách/site nào, đến khi nào và trong hạn mức nào.

### 11.2. Tám vai trò AIS hiện có

| Role | Trách nhiệm chính |
|---|---|
| AIS Service Manager | Quản lý dịch vụ, công bố chính sách, duyệt mua/ngoại lệ trong scope |
| AIS Dispatcher | Triage, nguồn việc, lịch và điều phối |
| AIS Field Technician | Visit, công, kết quả kỹ thuật, vật tư hiện trường và trợ lý |
| AIS Warehouse Keeper | Giữ/bàn giao/nhận vật tư theo kho |
| AIS Purchasing | Demand và chuẩn bị chứng từ mua |
| AIS Billing Accountant | Dự toán, charge, invoice và báo cáo tài chính |
| AIS Customer Portal | Tiếp nhận/theo dõi và quyết định khi có authority |
| AIS Knowledge Reviewer | Review và công bố tri thức |

Các resource của grant gồm Service, Inventory, Finance, Knowledge, Administration và All. Bảng cấu hình triển khai thu hẹp grant theo nhiệm vụ cụ thể. Một người có thể giữ nhiều role nhưng từng lệnh vẫn kiểm scope và điều kiện liên quan.

### 11.3. Quyền native và file

Người dùng nghiệp vụ còn cần role ERPNext như Stock User, Purchase User hoặc Accounts User khi mapping/chi tiết/chứng từ native yêu cầu. Các chứng từ có nguồn SHD được gắn thêm permission hooks trên Stock Entry, MR, PO, PR, Sales Invoice và Payment Entry.

SHD giữ liên kết native qua các custom field như `custom_shd_work_order`, `custom_shd_demand`. Các đường đọc/list của chứng từ liên quan được kiểm scope. Tệp dịch vụ được yêu cầu private và phải gắn hồ sơ mà user có quyền đọc. Chính sách cho chứng từ native độc lập và dữ liệu cũ cần audit riêng theo môi trường triển khai.

### 11.4. Quyền trong scheduler và AI

Job PM/KPI chạy bằng user dịch vụ được cấu hình và có grant hữu hạn. AI đọc theo phiên KTV, giữ giới hạn WO được phân công và tri thức hợp lệ. Log AI thêm điều kiện actor bên cạnh scope.

Khóa AWS được đặt trong cấu hình site riêng hoặc môi trường của process server. Browser nhận kết quả nghiệp vụ và mã lỗi đã chuẩn hóa. Quyền trên model AWS được kiểm bằng credentials/IAM của backend. [Hướng dẫn quyền và vận hành](implementation/owner_tasks_delivery.md).

<a id="phan-12"></a>

## 12. Kiến trúc AI-1 với Amazon Bedrock Converse

### 12.1. Mục tiêu hiện tại

AI-1 thực hiện user story US-42 cho KTV. Người dùng đưa mã máy và câu hỏi, hệ thống lấy SOP/lịch sử phù hợp rồi tổng hợp nhận định có căn cứ cùng phần thông tin còn thiếu.

Phạm vi hiện tại là workflow tra cứu có giới hạn. Agent Harness mở rộng trong bộ thiết kế có planner, gateway typed tools, durable state/checkpoint, HITL và các gates đánh giá. Những năng lực đó được triển khai theo các lát nâng cấp tiếp theo.

### 12.2. Luồng thực thi đang có

```mermaid
sequenceDiagram
    actor KTV
    participant PAGE as shd_assistant
    participant ASK as assistant.ask
    participant CTX as ai_context.get_context
    participant ERP as Hồ sơ SHD và catalog
    participant AWS as Bedrock Converse
    participant LOG as SHD AI Run
    KTV->>PAGE: Mã máy và câu hỏi
    PAGE->>ASK: POST bằng phiên KTV
    ASK->>CTX: Đọc context theo quyền
    CTX->>ERP: Máy, WO/visit, finding và SOP hợp lệ
    ERP-->>ASK: Bằng chứng và revision nguồn
    ASK->>ASK: Kiểm quota và giới hạn văn bản
    ASK->>AWS: Một Converse request từ server
    AWS-->>ASK: JSON claims/missing/conflicts và token usage
    ASK->>ASK: Kiểm cấu trúc, source ID và quote
    ASK->>CTX: Đọc lại nguồn và quyền khi hoàn tất
    CTX-->>ASK: Context hiện hành
    ASK->>LOG: Ghi actor, model, trạng thái, nguồn và thời lượng
    ASK-->>PAGE: Kết quả hoặc lỗi tường minh
    PAGE-->>KTV: Nhận định, trích nguồn và phần cần xác minh
```

### 12.3. Tập bằng chứng

`ai_context.get_context` trả equipment, history.work_orders với visit, history.findings và knowledge. Các nguồn được lọc theo scope, model, công bố và hiệu lực. Danh sách có giới hạn và cờ `has_more`; knowledge có `content_truncated`.

`assistant.evidence` chuẩn bị các nguồn có ID/revision, lấy văn bản từ SOP, finding và outcome visit. Mỗi nguồn tối đa 4.000 ký tự, toàn bộ văn bản bằng chứng tối đa 24.000 ký tự. Khi dữ liệu bị giới hạn, kết quả ghi phần cần đọc thêm.

### 12.4. Gọi Bedrock ở đâu?

Backend Python dùng `boto3`, tạo client `bedrock-runtime` theo AWS region và gọi `converse`. `modelId` lấy từ cấu hình, hỗ trợ model ID, inference profile ID hoặc ARN.

```text
Frappe session của KTV
       ↓ kiểm quyền ERP
assistant.py
       ↓ AWS SDK và credentials phía server
Amazon Bedrock Runtime / Converse
       ↓ output có cấu trúc
verify + đọc lại context + AI Run log
```

Các field cấu hình gồm `shd_bedrock_region`, `shd_ai_model`, access key/secret và session token nếu dùng temporary credentials. Khi chọn credential chain, Boto3 lấy từ môi trường/profile/IAM role của process server. Structured output native có cờ opt-in khi model hỗ trợ; workflow vẫn kiểm JSON và citation ở backend.

File mẫu và cách điền được giữ trong tài liệu triển khai. [Mẫu Bedrock config](../deploy/bedrock.site_config.example.json), [hướng dẫn cấu hình](implementation/owner_tasks_delivery.md).

### 12.5. Giới hạn và mức kiểm chứng

- Mỗi user tối đa 5 lượt trong một phút lịch.
- Mỗi lượt có một model dispatch, SDK được cấu hình một tổng attempt.
- Connect timeout 5 giây, read timeout 30 giây, output cap 2048 token.
- Output gồm claims, missing và conflicts; các mảng có giới hạn số mục.
- Claim phải dùng source ID trong tập được cấp và quote xuất hiện nguyên văn trong nguồn.
- Trước khi trả, runtime kết thúc snapshot đọc cũ và đọc lại quyền/nguồn. Nguồn đổi hoặc bị thu hồi làm câu trả lời bị loại trong lượt đó.
- Log giữ actor/scope/model/prompt version/question hash/token/duration/error/source refs.

Kiểm ID và quote chứng minh xuất xứ ở mức cơ học. Độ đúng của suy luận kỹ thuật vẫn cần bộ gold và người có chuyên môn review trên corpus thực tế. Các câu trả lời ghi giả thuyết và phần cần xác minh, còn việc xác nhận kết quả hiện trường nằm trong nghiệp vụ M03.

**Trạng thái kiểm chứng Bedrock** hiện là adapter đã đạt test Stubber với AWS request/response schema. Lượt gọi AWS thật chờ credentials, region và model do người triển khai điền. Những báo cáo live model từ provider trước đó được giữ theo scope/thời điểm của chúng.

### 12.6. Kiến trúc AI mở rộng đã thiết kế

| Năng lực mục tiêu | Phần hiện tại | Phần cần phát triển thêm |
|---|---|---|
| Context và intent | Context gắn mã máy/câu hỏi | Chọn workflow theo nhiệm vụ và ngữ cảnh rộng hơn |
| Planning/execution | Một workflow đọc/tổng hợp cố định | Bounded planner, dependency, replan và typed tool registry runtime |
| Memory/state | Log AI Run | Durable run/step/checkpoint, resume và fencing |
| RAG | Catalog được duyệt và tập nguồn theo máy | Ingestion/OCR/chunk/index/hybrid retrieval/rerank |
| Approval | Quyết định nghiệp vụ có hash/authority ở ERP | Proposal AI bất biến, HITL, revalidate và approved draft |
| Evaluation | Regression scope/citation/provider lỗi | Holdout chuyên gia, task success, chi phí, pilot và fault injection |

Bộ thiết kế baseline chọn single orchestrator với capability chuyên môn và gateway kiểm soát. Việc đưa multi-agent vào tương lai cần dữ liệu đánh giá và lý do về nhiệm vụ/ngữ cảnh. [Kiến trúc AI mục tiêu](design/ai_architecture/readme.md).

<a id="phan-13"></a>

## 13. Deploy — sơ đồ triển khai và vận hành bằng Bench

Phần này trả lời câu hỏi **phần mềm nằm trên máy nào, process nào chạy phần gì, dữ liệu nằm ở đâu và các thành phần kết nối bằng đường nào**. Các module M01–M10 được triển khai cùng custom app trong môi trường Frappe; web và worker cùng nạp mã của Frappe, ERPNext và smart_helpdesk.

| Sơ đồ | Mức triển khai | Trạng thái |
|---|---|---|
| Local Windows/WSL ở mục 13.2 | Máy phát triển và các process Bench | Đường vận hành hiện tại; các suite kiểm chỉ bật process cần cho lượt chạy |
| Backup/restore ở mục 13.6 | Dữ liệu bền vững và điểm phục hồi | Đã có drill trên site thử; kho backup ngoài máy cần cấu hình khi bàn giao |
| Máy chủ Linux ở mục 13.7 | Một VPS/VM cho staging hoặc pilot | Đề xuất triển khai bằng Bench, còn cần cấu hình và nghiệm thu trên máy đích |
| Release ở mục 13.9 | Từ commit qua kiểm thử tới cập nhật site | Đã có workflow CI; các bước triển khai staging/production còn cần hiện thực |

### 13.1. Môi trường phát triển chính

Trên Windows, Bench chạy trong WSL2/Ubuntu; source repo có thể nằm ở ổ E và được liên kết vào Bench. Linux có thể chạy Bench trực tiếp. Phiên bản app nền được ghim trong README là Frappe `16.33.1` và ERPNext `16.34.2`; môi trường đang dùng Python 3.14 và Node 24 theo quy trình đã kiểm.

MariaDB của lượt kiểm mới ghi trong report là `10.11.14-MariaDB-0ubuntu0.24.04.1`. Các report Docker cũ có phiên bản database riêng, vì vậy cần đọc environment của đúng báo cáo khi tái lập.

### 13.2. Sơ đồ deploy local — Windows, WSL và Bench

```mermaid
flowchart TB
    subgraph PC["Windows"]
        BROWSER["Trình duyệt · Desk / Portal / Trợ lý"]
        SOURCE["Repo trên ổ E · apps/smart_helpdesk"]
        subgraph LINUX["WSL2 Ubuntu"]
            BENCH["frappe-bench · env, apps và sites"]
            WEB["Frappe web · HTTP và API"]
            SOCKET["Node / Socket.IO · Realtime"]
            SCHED["Scheduler · Lên lịch job"]
            WORKER["Workers · Thực hiện job"]
            REDIS["Redis · Cache và queue"]
            DB[("MariaDB · Database từng site")]
            FILES["sites · Cấu hình, public và private files"]
            BENCH -.->|"bench start"| WEB
            BENCH -.-> SOCKET
            BENCH -.-> SCHED
            BENCH -.-> WORKER
            BENCH -.-> REDIS
        end
        SOURCE -->|"Liên kết app qua /mnt/e"| BENCH
        BROWSER -->|"HTTP local · thường cổng 8000"| WEB
    end
    SCHED --> REDIS
    REDIS --> WORKER
    WEB --> REDIS
    SOCKET --> REDIS
    WEB --> DB
    WORKER --> DB
    WEB --> FILES
    WORKER --> FILES
    WEB -->|"boto3 · HTTPS 443"| BEDROCK["AWS · Bedrock Runtime / Converse"]
```

Các khung lồng nhau chỉ vị trí triển khai: Windows chứa trình duyệt/source; WSL chứa môi trường Linux và Bench. Mũi tên nét đứt biểu diễn khởi động/quản lý process, mũi tên liền biểu diễn truy cập hoặc sử dụng dữ liệu. Trên máy Linux trực tiếp, repo và Bench cùng nằm trong filesystem Linux.

`bench start` dùng cấu hình phát triển để đưa các process trong Procfile lên. MariaDB được chuẩn bị như dịch vụ của môi trường. Port web local thường là 8000; Redis dùng các endpoint trong common_site_config. Các job chạy bằng user dịch vụ đã cấu hình, còn Bedrock cần credentials trong process gọi model.

`apps/` giữ mã dùng chung của các app; `sites/<site>/` giữ cấu hình và tệp riêng của site. Database thực tế do dịch vụ MariaDB quản lý. Site kiểm thử có database/tệp riêng, nhưng các site trong cùng Bench vẫn dùng chung mã app và có thể dùng chung dịch vụ Redis/process. Vì vậy, các lượt kiểm dựng lại site cần được xếp lịch nếu dùng cùng Bench.

Sơ đồ thể hiện đầy đủ vai trò process khi vận hành local. Runner kiểm thử có thể bật riêng web/Redis và gọi tác vụ bằng CLI; report site trắng xác nhận các nhóm kiểm đã chạy trong phạm vi đó.

### 13.3. Cài và cập nhật app

```bash
# Từ thư mục Bench đã có Frappe và ERPNext
./env/bin/pip install -e apps/smart_helpdesk
bench --site <site> install-app smart_helpdesk
bench --site <site> migrate
bench build --app smart_helpdesk
bench start
```

`sites/apps.txt` cần có app để Bench nhận diện. `install-app` áp cấu trúc app lên site. `migrate` đồng bộ schema và chạy hook bổ sung index/constraint/custom fields/workspace. `build` chuẩn bị assets. Các process web/worker được khởi động lại theo cách vận hành sau khi cập nhật code/dependency.

DocType JSON chuẩn được sinh từ `schema.py` bằng `gen_doctypes.py`. Hook `install.sync` bổ sung role, composite unique, WorkSource XOR, index, custom field native và Workspace theo cách lặp lại được. Dữ liệu demo không được tự nhập trong migrate.

### 13.4. Cấu hình và dữ liệu

`sites/<site>/site_config.json` giữ cấu hình riêng cho site, như kết nối DB và các field SHD được lựa chọn. `sites/common_site_config.json` giữ cấu hình chung của Bench. Các biến môi trường phải có trong process ở WSL/Linux khi được runtime đọc.

`deploy/staging.example.json` là cấu hình danh mục/policy/user tổng hợp, được áp qua `provision.apply_config` bằng CLI quản trị. Người triển khai review giá trị rồi dùng file riêng. Khoản tồn đầu kỳ được nhập/đối soát bằng chứng từ kho có căn cứ.

### 13.5. Scheduler và báo cáo

`shd_scheduler_user` dùng cho sinh kỳ PM. `shd_report_user` và `shd_report_lookback_days` dùng cho tạo/revise báo cáo. User phải được bật, có role/grant phù hợp và được kiểm scope ở job. Scheduler/worker cần được vận hành cùng cấu hình đó.

Job PM xử lý bù tối đa 50 kỳ mỗi lượt theo baseline. Job KPI dùng lookback được cấu hình và key ổn định để chống tạo lặp trong cùng ý định. Notification/escalation thuộc phần việc tiếp theo của nhóm.

### 13.6. Backup, restore và CI

Backup cần DB, public/private files và cấu hình/khóa mã hóa cần để phục hồi. Script `verify_bench_restore.py` thực hiện drill trên hai site thử khác nhau, restore lên target mới và đối chiếu manifest.

```mermaid
flowchart LR
    DB[("Database của site")]
    FILES["Public / private files"]
    CONFIG["Site config và encryption key"]
    DB --> BUNDLE["Bộ backup nhất quán · Gắn site, thời điểm và phiên bản app"]
    FILES --> BUNDLE
    CONFIG --> BUNDLE
    BUNDLE --> STORE["Kho backup ngoài máy · Cần cấu hình khi bàn giao"]
    STORE --> TARGET["Site phục hồi · Đúng phiên bản và cấu hình"]
    TARGET --> VERIFY["Đối chiếu dữ liệu, file, liên kết, quyền và giải mã"]
```

Bộ backup phải đủ để khôi phục cả hồ sơ, bằng chứng và credential đã mã hóa. Drill hiện tại đã kiểm phục hồi trên site tổng hợp; kho lưu ngoài máy, lịch sao lưu, thời gian giữ bản và mục tiêu mất dữ liệu/thời gian khôi phục cần được cấu hình cho môi trường đích. Redis giữ vai trò cache/queue; sau phục hồi cần kiểm job tồn đọng và đối soát receipt trước khi chạy lại tác vụ có ghi.

CI hiện có workflow cho self-hosted Linux runner mang label `shd-bench`, Bench riêng và secret DB tương ứng. Runner liên kết app tới checkout, thực hiện kiểm chứng và lưu report. Cấu hình đăng ký runner trên GitHub còn cần thực hiện ở nơi vận hành.

### 13.7. Sơ đồ deploy staging/production ban đầu — Bench trên máy chủ Linux

**Đề xuất bàn giao ban đầu** là một VPS/VM Linux chạy Bench với Nginx ở phía trước và Supervisor quản lý các process Frappe. Mô hình này tiếp tục dùng app/DocType/command hiện có. AI-1 chạy trong backend Python và gọi Bedrock bằng SDK; việc tách Agent Harness thành dịch vụ riêng thuộc bước mở rộng sau.

```mermaid
flowchart TB
    DNS["DNS · Tên miền của hệ thống"] -.->|"Phân giải tên miền"| USER["Khách / Nhân viên · Trình duyệt"]
    USER -->|"HTTPS 443"| NGINX
    subgraph SERVER["Linux · Đề xuất"]
        NGINX["Nginx · TLS, assets và reverse proxy"]
        MANAGER["Supervisor · Quản lý process"]
        WEB["Gunicorn / Frappe web · ERPNext và smart_helpdesk"]
        SOCKET["Node / Socket.IO · Realtime"]
        WORKER["Frappe workers · Các queue được cấu hình"]
        SCHED["Scheduler · Một process active"]
        REDIS["Redis · Endpoint cache và queue"]
        DB[("MariaDB · Database của site")]
        FILES["Persistent storage · Assets, site config và public/private files"]
        NGINX -->|"Web / API qua nội bộ"| WEB
        NGINX -->|"WebSocket proxy"| SOCKET
        NGINX -->|"Assets / nội dung public"| FILES
        MANAGER -.-> WEB
        MANAGER -.-> SOCKET
        MANAGER -.-> WORKER
        MANAGER -.-> SCHED
        WEB --> DB
        WORKER --> DB
        WEB --> REDIS
        SCHED --> REDIS
        REDIS --> WORKER
        SOCKET --> REDIS
        WEB --> FILES
        WORKER --> FILES
    end
    WEB -->|"Outbound HTTPS 443 · boto3"| AWS["Amazon Bedrock Runtime · Region và model được chọn"]
    DB -.->|"Backup theo lịch"| BACKUP["Kho backup ngoài máy chủ"]
    FILES -.->|"Backup theo lịch"| BACKUP
```

Nginx là điểm nhận traffic người dùng và chuyển tiếp vào web/realtime qua kết nối nội bộ. Supervisor giữ web, realtime, worker và scheduler chạy liên tục; dịch vụ hệ điều hành quản lý MariaDB và Redis theo cấu hình triển khai. Phân vai Nginx/Supervisor và các process này dựa trên tài liệu [Frappe Setup Production](https://docs.frappe.io/framework/user/en/bench/guides/setup-production) và [Background Services](https://docs.frappe.io/framework/user/en/bench/resources/background-services).

Các file private đi qua kiểm quyền Frappe/SHD trước khi được phục vụ. `site_config.json` giữ cấu hình riêng, encryption key và AWS credentials khi chọn cách cấu hình đó; người dùng cuối truy cập AI qua API của app. Backend hiện là process gọi Converse, vì vậy cần giới hạn concurrency và theo dõi thời gian chờ model khi nghiệm thu tải.

Đây là **topology một máy chủ**, có thể dùng để triển khai staging/pilot sau khi kiểm trên máy đích. CPU/RAM/dung lượng và số web/worker process được chọn theo tải đo được. Mất máy chủ ảnh hưởng toàn dịch vụ; backup ngoài máy cung cấp đường phục hồi. Mức khả dụng cao hơn cần tách DB/storage, bổ sung node ứng dụng và kiểm failover.

Bản production nhiều node trong [thiết kế triển khai mục tiêu](design/07_kien_truc_trien_khai.md) mô tả thêm edge/load balancer, replica, storage và vùng AI riêng. Đó là hướng mở rộng sau mô hình Bench ban đầu, với cấu hình cụ thể được chốt khi có nhu cầu tải/khả dụng. Docker trong repo tiếp tục phục vụ các môi trường phụ đã nêu trong README.

### 13.8. Ánh xạ thành phần, dữ liệu và kết nối

| Thành phần | Vị trí trong mô hình một máy chủ | Trách nhiệm / đường kết nối |
|---|---|---|
| Nginx và TLS | Máy chủ Linux, nhận traffic công khai | HTTPS 443; HTTP 80 nếu dùng redirect/xác thực chứng thư; proxy web và realtime vào nội bộ |
| Frappe web | Python environment của Bench | Cùng nạp Frappe, ERPNext và smart_helpdesk; xử lý Desk, portal, API và AI-1 |
| Node/Socket.IO | Process realtime của Bench | Nhận kết nối được Nginx proxy và dùng Redis cho realtime |
| Workers và scheduler | Process nền của Bench | Scheduler enqueue, worker nhận job; job dùng user dịch vụ SHD đã cấu hình |
| MariaDB | Dịch vụ nội bộ hoặc DB server riêng khi tách máy | Lưu bảng SHD/native theo site; ứng dụng kết nối bằng cấu hình DB của site |
| Redis cache/queue | Dịch vụ nội bộ theo common_site_config | Cache, queue và realtime; port thực tế lấy từ cấu hình Bench |
| Mã nguồn / assets | Thư mục apps và assets của bản release | Web/worker dùng cùng phiên bản code; assets được build cùng release |
| Dữ liệu site | Persistent storage của sites và MariaDB | Giữ cấu hình, encryption key, public/private files và database qua các lần cập nhật |
| Bedrock | AWS bên ngoài máy chủ | Backend gọi HTTPS 443; dùng region/model và credential chain hoặc cấu hình site đã chọn |
| CI và backup | Runner Bench riêng; nơi lưu backup ngoài máy | CI dùng site tổng hợp, backup được bảo vệ và có đường restore kiểm chứng |

Cổng web/realtime nội bộ, DB và Redis phải khớp cấu hình sinh cho Bench; sơ đồ không ấn định một bộ port cho mọi môi trường. Đường công khai phục vụ người dùng tập trung ở Nginx; truy cập quản trị máy chủ dùng kênh quản trị đã cấu hình riêng.

Local, CI, staging và production có site, dữ liệu và credentials riêng. CI cần Bench riêng để checkout/link app/migrate thử không thay đổi mã đang được các process phục vụ người dùng nạp. Khi tăng nhiều node ứng dụng, chúng phải cùng version và cùng truy cập được dữ liệu site/storage đã cấu hình; việc chia sẻ storage cần được hiện thực trước khi mở replica.

### 13.9. Sơ đồ cập nhật một bản release

```mermaid
flowchart TD
    GIT["Commit / PR · Code và migration có phiên bản"] --> CI["CI Bench riêng · Dựng site trắng và chạy kiểm"]
    CI -->|"Đạt các kiểm tra"| RELEASE["Chọn release · Ghim commit và dependency"]
    RELEASE --> STAGING["Staging · Cài dependency, migrate và build assets"]
    STAGING --> ACCEPT["Kiểm theo vai trò, job, native và Bedrock đã cấu hình"]
    ACCEPT --> BACKUP["Production · Chuẩn bị bộ backup và điểm quay lại"]
    BACKUP --> PAUSE["Cửa sổ cập nhật · Kiểm soát request ghi và job đang chạy"]
    PAUSE --> APPLY["Áp release · Migrate một lần và chuẩn bị assets"]
    APPLY --> RESTART["Khởi động lại web / worker / realtime theo cấu hình"]
    RESTART --> SMOKE["Smoke check · Đăng nhập, API, file, quyền và job"]
    SMOKE --> OPEN["Mở lại phục vụ · Theo dõi lỗi, queue và thời gian đáp ứng"]
```

Workflow repo hiện thực bước CI với site tổng hợp; các bước staging/production trong hình là quy trình đề xuất cần đóng gói thành script/runbook triển khai. Bản kiểm không đạt được sửa và chạy lại trước khi chọn release. Site nhận dữ liệu thật dùng bước cài/nâng cấp ở mục 13.3 và cấu hình riêng ở mục 13.4.

Trong cửa sổ cập nhật cần ngăn ghi không tương thích và xử lý job đang thực thi trước khi đổi schema/code. Migration chạy một lần cho mỗi site của release; web và worker được đưa về cùng phiên bản trước khi mở lại phục vụ. Bản cập nhật cần ghi commit, kết quả migration/build, cấu hình áp dụng và kết quả smoke để có thể đối chiếu.

Nếu bản mới lỗi, quay về code cũ chỉ phù hợp khi schema/dữ liệu còn tương thích. Khi cần khôi phục database và file, dùng bộ backup nhất quán cùng cấu hình/encryption key và phiên bản app tương ứng, sau đó đối chiếu các giao dịch phát sinh sau mốc backup. Script kiểm site trắng có hành vi dựng lại site thử; quá trình release dùng riêng quy trình nâng cấp/restore của site cần giữ.

### 13.10. Những phần deploy còn cần hoàn thiện để bàn giao

| Phần việc | Đầu ra cần có |
|---|---|
| Máy chủ và domain | Chốt môi trường Linux, DNS, TLS, persistent storage và cấu hình process cho Bench |
| Cấu hình vận hành | User/grant/authority/policy thực tế; scheduler/report user; AWS region/model/credentials và kết quả gọi live |
| Tự động hóa release | Script cài/nâng cấp có version, kiểm cấu hình, migration/build/restart và smoke check |
| CI trên hạ tầng đích | Đăng ký runner shd-bench riêng, cấu hình secrets/variables và có lượt workflow thành công trên GitHub |
| Backup và phục hồi | Kho backup ngoài máy, lịch/retention, mục tiêu RPO/RTO và một lượt restore trên môi trường bàn giao |
| Quan sát và nghiệm thu | Log/lỗi, queue/job, dung lượng DB/file, độ trễ Bedrock; kiểm tải và luồng theo vai trò qua HTTPS |

Mốc đã có hiện tại là source, cấu hình mẫu, kiểm Bench site trắng và restore local. Nginx/TLS, process manager, lưu backup ngoài máy và pipeline triển khai lên server cần được cấu hình, ghi lại bằng chứng và nghiệm thu trên môi trường đích.

<a id="phan-14"></a>

## 14. Kiểm thử và bằng chứng hiện tại

### 14.1. Một lệnh kiểm toàn trình

```bash
# Chạy từ repo trong WSL/Linux, dùng Bench đã chuẩn bị
python3 scripts/tests/run_bench_checks.py
```

Runner dựng lại site thử có tiền tố `shd-test.`, cài/migrate/build, nạp dữ liệu và token trước khi chạy web, thực thi suite và ghi `data/business_validation.json`. Lỗi trả exit khác 0 để dùng trong CI. Runner kiểm app path và port nhằm bảo đảm thử đúng checkout/site.

### 14.2. Các nhóm kiểm hiện có

| Nhóm | Phạm vi bằng chứng |
|---|---|
| Pre-web fixtures | Danh mục/giá mua/tiền tệ được chuẩn bị |
| Pre-web HTTP token | Credentials kiểm HTTP sẵn trước web |
| Business integration | 21 ca ERPNext/MariaDB về domain và invariants |
| Concurrency | Hai connection tranh giữ chỗ cùng số dư |
| Authenticated HTTP | Xác thực, retry, payload conflict, GET ghi, Guest |
| Role acceptance | Ba luồng sửa → hóa đơn, thiếu hàng → cách ly, PM → finding → sửa theo user vai trò |
| AI context | Máy/lịch sử/SOP đúng scope/model/hiệu lực và các ca từ chối |
| Owner tasks | Portal, quyền native, KTV hẹp quyền, snapshot hợp đồng, citation và nguồn thu hồi |
| SLA calendar | 5 test lịch, ngày nghỉ, giờ nghỉ, timezone và policy lỗi |
| Bedrock adapter | 7 test botocore Stubber cho Converse, cấu hình và lỗi AWS |

Report hiện tại ghi **10/10 nhóm đạt** từ site trắng. Trong đó pre-web là bước chuẩn bị; kết quả theo role API và theo browser có phạm vi bằng chứng riêng. AWS adapter ghi `live_aws=false`, báo cáo tổng ghi `live_model_included=false`.

Đã có smoke browser cho khách gửi/duyệt/nghiệm thu và kiểm cách ly khách, cùng kiểm giao diện KTV trên điện thoại. Restore local đã kiểm counts, liên kết, private file, quyền nhìn thấy và giải mã credential. Bedrock live sẽ có report riêng sau khi điền tài khoản/region/model.

### 14.3. Phân biệt thiết kế, mã và nghiệm thu

Một capability trong tài liệu kiến trúc có thể còn cần API, UI hoặc workflow bổ sung. Một API đạt test tự động còn cần được kiểm ở entry point sử dụng thực tế. Bộ schemas/fixtures AI offline kiểm hợp đồng thiết kế; bộ Stubber kiểm request/response SDK; lượt AWS thật kiểm cấu hình và tích hợp tài khoản/model.

Mỗi lần bàn giao cần ghi rõ version, môi trường, loại dữ liệu, câu lệnh và kết quả. [Report nghiệp vụ](../data/business_validation.json), [runner](../scripts/tests/run_bench_checks.py), [bàn giao người 1](implementation/owner_tasks_delivery.md).

<a id="phan-15"></a>

## 15. Bản đồ mã nguồn và cách phát triển tiếp

### 15.1. Các vị trí cần biết

```text
apps/smart_helpdesk/
├── pyproject.toml                 package/dependency, gồm boto3
├── gen_doctypes.py                sinh DocType chuẩn từ schema.py
└── smart_helpdesk/
    ├── hooks.py                  đăng ký permission, lifecycle, scheduler
    ├── schema.py                 29 schema SHD và vai trò nền
    ├── install.py                sync role/index/constraint/custom field/workspace
    ├── api.py                    command boundary và catalog
    ├── core.py                   đọc/lock/tạo/thay đổi/journal
    ├── security.py               quyền SHD, authority và guard
    ├── native_permissions.py     scope chứng từ ERPNext mang nguồn SHD
    ├── operations.py             M01/M02/M03 và master workflows
    ├── sla.py                    lịch và deadline SLA
    ├── maintenance.py            PM/finding và catalog search
    ├── inventory.py              kho, reservation và mua hàng
    ├── commercial.py             estimate/charge/invoice
    ├── reporting.py              KPI snapshot theo nguồn
    ├── tasks.py                  job PM/KPI
    ├── portal_queries.py         IC-01 và đầu đọc portal
    ├── query_contract.py         envelope/SourceRef/timestamp
    ├── ai_context.py             context có quyền cho US-42
    ├── assistant.py              Bedrock Converse và finalization
    ├── provision.py              cấu hình staging qua CLI
    ├── recovery.py               manifest kiểm restore
    ├── runtime_versions.py       phiên bản thực tế cho report
    ├── www/                      trang portal và trợ lý
    ├── public/                   JS/CSS giao diện
    ├── smart_helpdesk/doctype/    JSON và controller chuẩn
    ├── smart_helpdesk/workspace/  Workspace Smart Helpdesk
    └── tests/                    kiểm domain/HTTP/AI/vai trò

scripts/tests/                     runner Bench/Docker và restore drill
deploy/                            file cấu hình mẫu staging/Bedrock
docs/design/                       mục tiêu nghiệp vụ/kiến trúc/AI
docs/implementation/               contract, mapping, phân việc, bàn giao
data/                              report/snapshot có phiên bản trong repo
output/                            kết quả kiểm cục bộ, Git ignore
.github/workflows/                 workflow kiểm chứng Bench
```

### 15.2. Khi thêm một tính năng

1. Xác định người dùng, quyết định nghiệp vụ và module giữ dữ liệu.
2. Kiểm năng lực ERPNext có thể tái sử dụng và xác định phần SHD cần bổ sung.
3. Chốt contract với bên gọi, gồm input/output, scope, state, version, lỗi và retry.
4. Thêm schema/migration nếu cần, bảo đảm dữ liệu cũ có đường xử lý.
5. Hiện thực handler/entry point server và guard trước khi nối UI.
6. Kiểm ca thành công, từ chối, retry/cạnh tranh có liên quan và nâng cấp dữ liệu.
7. Chạy kiểm entry point thật bằng persona, lưu ID chứng từ và bằng chứng.

Ví dụ thêm cập nhật ETA mua cần M06 giữ state/revision/reason, M02 dùng read contract để hiển thị và B07 dùng dữ liệu đó để tính cảnh báo. Việc cập nhật ETA vẫn giữ policy deadline SLA của ca đã áp dụng.

### 15.3. Phân công ba người trong kiến trúc này

| Người | Phạm vi chính | Điểm phối hợp |
|---|---|---|
| Bạn | M01, M10, portal, runtime AI-1 và tích hợp | Quyền/migration/runner dùng chung; M09 cấp corpus; M07 cấp dữ liệu quyết định |
| Thành viên 2 | M02, M03, M04, M08 | Dịch vụ/lịch/KTV/PM/KPI, nhận vật tư/ETA/tài chính từ thành viên 3 |
| Thành viên 3 | M05, M06, M07, M09 | Kho/mua/chi phí/tri thức, cung cấp contract cho portal/dịch vụ/AI |

Mỗi người làm branch/PR theo task và giữ test của module. Các thay đổi schema, hooks, permission và runner được tích hợp theo thứ tự chung. Bench/site riêng giúp nhóm kiểm độc lập; Bench chung cần xếp lượt dựng site thử. [Bảng phân công](implementation/phan_cong_3_nguoi_hoan_thien_du_an.md), [contract tích hợp](implementation/contract_tich_hop_nhom_3_nguoi.md).

<a id="phan-16"></a>

## 16. Trạng thái hoàn thiện và hướng nâng cấp

| Tầng/năng lực | Trạng thái hiện tại | Mốc tiếp theo |
|---|---|---|
| Frappe/ERPNext/Bench | App chạy theo cấu trúc chuẩn, có runner site trắng | Bàn giao môi trường staging với policy/user thực tế |
| M01–M07 core | Có hồ sơ, command và ba luồng liên module đã kiểm | Hoàn thiện các UI và nhánh thương mại/vật tư còn mở |
| Portal khách | Có intake/tracking/decision/acceptance và IC-01 | Nối queue/ETA mới và nghiệm thu với người dùng đích |
| M08 | Engine snapshot và job hiện có | Dashboard, drill-down, notification và chính sách chốt kỳ |
| M09 | Catalog được duyệt và đầu đọc context | Corpus, lesson workflow và retrieval nâng cao |
| AI-1 | Runtime Bedrock/quote/source check/log đã có; SDK stub test đạt | Điền AWS config, chạy live, đánh giá gold và pilot |
| M10/vận hành | Scope/authority/journal/native guard/restore local đã có | Audit toàn môi trường, CI runner, scheduler và quy trình vận hành đích |
| Harness mở rộng | Có kiến trúc/contracts thiết kế | Planner/tool gateway/durable resume/HITL theo task đã chọn |

Các nâng cấp còn lại đã có chủ sở hữu trong bảng phân công, gồm SLA pause, đổi phạm vi/generation sau thực hiện, chuyển site máy, serial/batch/core return, gom demand, điều chỉnh hóa đơn/FX, hybrid RAG, AI approved draft, nhiều cấp duyệt và tích hợp kênh ngoài.

Khi trình bày dự án, có thể dùng sơ đồ toàn hệ thống ở phần 3, bản đồ module ở phần 6 và một luồng ca sửa ở phần 8 làm tuyến kể chính. Sau đó đi vào chi tiết module, transaction, quyền hoặc AI theo câu hỏi của người nghe.

<a id="phan-17"></a>

## 17. Thuật ngữ và tài liệu đọc tiếp

| Thuật ngữ | Nghĩa trong dự án |
|---|---|
| DocType | Mô hình hồ sơ/trường/quyền được Frappe đồng bộ và xử lý |
| Native | Thành phần chuẩn của Frappe/ERPNext đang được tái sử dụng |
| Custom app | Package smart_helpdesk chứa domain và phần mở rộng của dự án |
| Scope | Phạm vi company/customer/site/warehouse/resource của người dùng |
| Authority | Thẩm quyền đại diện khách cho loại quyết định cụ thể |
| Entitlement | Quyền lợi/cam kết hợp đồng được áp vào một ca theo thời điểm |
| WorkSource | Nguồn chuẩn của công việc, chọn một loại nguồn hợp lệ |
| WO | Work Order, gói công việc có phạm vi, người và nguồn lực |
| Visit | Một lượt thực hiện tại hiện trường |
| PM | Preventive Maintenance, bảo trì phòng ngừa theo kế hoạch |
| Finding | Phát hiện có owner và hướng xử lý tiếp |
| Reservation | Lượng vật tư dành cho công việc trong kho/phạm vi xác định |
| Charge | Khoản đối soát có nguồn và policy tính phí |
| Idempotency | Gửi lại cùng ý định với cùng key giữ một kết quả giao dịch |
| Projection | Trạng thái tổng hợp cập nhật từ fact của hồ sơ sở hữu nghiệp vụ |
| Snapshot | Bản dữ liệu/kết quả được giữ tại thời điểm hoặc phiên bản xác định |
| FTFR | Chỉ số sửa được ở lần thực hiện đầu, xét điều kiện/cửa sổ callback |
| RAG | Truy hồi nguồn để bổ sung bằng chứng cho model khi trả lời |
| HITL | Bước có con người tham gia xem xét/quyết định |
| Converse | API hội thoại của Amazon Bedrock được backend gọi qua AWS SDK |

Nguồn đọc tiếp theo chủ đề

- [README và quy trình cài/chạy](../README.md).
- [Phân tích doanh nghiệp và yêu cầu](design/01_phan_tich_doanh_nghiep_va_yeu_cau.md).
- [Kiến trúc logic/domain mục tiêu](design/02_kien_truc_logic_va_du_lieu.md).
- [Hợp đồng nguồn việc, workflow và bất biến](design/05_domain_workflow_contracts.md).
- [Thiết kế production](design/07_kien_truc_trien_khai.md).
- [Ánh xạ module sang triển khai](implementation/business_modules.md).
- [Bàn giao runtime 0.2.0 và cấu hình Bedrock](implementation/owner_tasks_delivery.md).
- [Contract API context AI-1](implementation/ai1_erp_context.md).
- [Kiến trúc Agent Harness mở rộng](design/ai_architecture/readme.md).
- [Contract để ba người làm song song](implementation/contract_tich_hop_nhom_3_nguoi.md).
- [Phân công hoàn thiện chương trình](implementation/phan_cong_3_nguoi_hoan_thien_du_an.md).

