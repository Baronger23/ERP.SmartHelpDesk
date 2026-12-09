# Kiến trúc mục tiêu

Status: Active | Scope: đề xuất topology và ranh giới SaaS | Updated: 2026-12-09

## Ranh giới triển khai và sở hữu

~~~mermaid
flowchart LR
    PA["Platform operator / SaaS account owner"] --> CPedge["Control origin"]
    TU["Tenant staff / end customers"] --> Dedge["Tenant ingress and host registry"]
    subgraph Control["Control Plane riêng"]
        CPedge --> Console["React SaaS Console"]
        CPedge --> CPAPI["Frappe site + shd_platform"]
        Console --> CPAPI
        CPAPI --> CPDB[("Platform DB")]
        CPAPI --> Outbox["Durable jobs / outbox"]
        Outbox --> Prov["Provisioning reconciler"]
    end
    Billing["Payment provider"] --> CPedge
    Prov --> Executor["Pool executor with fenced operations"]
    Executor --> P1
    Executor --> P2
    CPAPI -->|"Signed routes and feature policy"| Dedge
    subgraph Pool["Data Plane pool"]
        Dedge --> Web["Immutable assets / Frappe web / realtime"]
        Web --> P1["Site A: ERPNext + smart_helpdesk"]
        Web --> P2["Site B: ERPNext + smart_helpdesk"]
        P1 --> DB1[("DB A + File namespace A")]
        P2 --> DB2[("DB B + File namespace B")]
        Jobs["Pool scheduler and workers"] --> P1
        Jobs --> P2
        P1 --> Meter["Usage outboxes per site"]
        P2 --> Meter
    end
    Meter -->|"Authenticated aggregate events"| CPAPI
~~~

| Đối tượng | Authority | Ràng buộc |
|---|---|---|
| Tenant, domain, region/pool, lifecycle, subscription, platform entitlement | Control Plane `shd_platform` | `tenant_uuid` bất biến. Một production site active map duy nhất, restore clone cô lập và được theo dõi bằng generation. |
| ERPNext Company, fiscal/tax/ledger và master data | Data Plane site của tenant | Có thể nhiều Company trong một tenant. Tiền tệ và quy trình chỉ trong profile đã có acceptance. |
| Customer, SHD Site, Equipment, Agreement và SHD Entitlement | M01 trong site | Tham chiếu theo site context. Giữ scope Company/Customer/SHD Site. |
| Roles, Access Grant, Contact Authority | ERPNext và M10 trong site | Cùng email ở hai tenant có hai User records và scope độc lập. |
| Tác nghiệp, stock, mua, kế toán dịch vụ, KPI, tri thức, Agent | M02–M09 và runtime hiện hành | Cùng handler/DB transaction, idempotency, approval binding, ERP ledger và event semantics. |
| Payment intent, invoice thuê bao, usage tổng hợp | Control Plane + provider, theo [contract](control-plane.md) | Payload giới hạn SKU/metric, số lượng và kỳ. Platform DB tách khỏi ledger tenant. |

DNS dạng `<slug>.erp.example.com`, internal site name sinh từ ID bất biến và tách public host. Env dev/staging/prod có suffix và keys riêng. Registry chỉ xuất phiên bản đã xác nhận `host → tenant_uuid, internal_site, pool, generation, routing_state`. Ingress cấp trusted site context cho cả web, realtime và file. Ban đầu một pool ứng dụng dùng chung bản code ghim, DB riêng từng tenant và DB account chỉ có quyền trong database đó. Scale qua pool/ring theo capacity, region và yêu cầu bảo mật. SaaS Console và executor dùng deployment, DB grants, queue và mạng riêng. [Frappe Sites](https://docs.frappe.io/framework/user/en/basics/sites) · [Frappe multi-tenancy](https://docs.frappe.io/framework/user/en/bench/guides/setup-multitenancy)

Luồng nghiệp vụ tenant chạy trực tiếp khi Control Plane tạm gián đoạn, dựa vào route đã xác thực và snapshot theo [chính sách](control-plane.md#subscription-entitlement-và-usage). Enrollment, đổi plan và provisioning cần Control Plane. Khóa bảo mật/suspend đã xác nhận hội tụ tại ingress và tại chỗ dispatch worker trước khi operation hoàn tất. Xem tiêu chí đồng bộ và giới hạn khi mất kết nối trong [Control Plane](control-plane.md).

## API trong Data Plane

Frappe whitelist giữ method, tham số, envelope `message`, exception và quyền hiện có. Client gửi POST JSON đến `/api/method/smart_helpdesk.api.execute` với `command`, `payload` (object hoặc JSON string theo caller) và `idempotency_key` 8–160 ký tự. Scope từ host/session và tham số nghiệp vụ được server kiểm, nên client không truyền tenant selector. Nếu mất mạng sau commit, client gửi đúng payload và key cũ. Với thay đổi payload/ý định, tạo key mới. Nếu xử lý conflict hoặc stale revision, tải lại dữ liệu và yêu cầu quyết định lại trước ghi. `IDEMPOTENCY_CONFLICT` và `CONCURRENCY_CONFLICT` dùng semantics/transport hiện hành. Adapter UI phân loại có kiểm contract; schema và mã lỗi platform mới ở namespace riêng.

Đọc theo projection/contract có sẵn, ví dụ `portal_queries.get_request`, `service_queries.get_dispatch_schedule`, `supply_queries.get_material_readiness_v2` và `finance_queries.get_work_order_finance`. IC-02 v1/v2 sống song song. Dùng POST cho các read đã được whitelist POST. Bổ sung projection có version chỉ khi gap thực sự cản flow và có acceptance về quyền, fields, paging và semantics. Native Desk dùng quyền Frappe/ERPNext và hooks hiện tại. [API code](../../apps/smart_helpdesk/smart_helpdesk/api.py) · [REST Frappe](https://docs.frappe.io/framework/user/en/api/rest) · [IC-02](../implementation/contracts/IC-02/README.md) · [Ma trận UI](frontend-integration.md)

## Tenant đầu tiên từ site ERP đang vận hành

1. Đo version, app, site config và profile tài chính. Kiểm tra ownership domain, principal, kho, Company, keys, file, scheduler và integration. Lập baseline phân quyền, số lượng/số dư và business events để dùng làm oracle.
2. Rehearse trên site restore cô lập, cùng version và encryption key được quản lý an toàn. Dừng outbound email/webhooks, scheduler/queues trong clone. Kiểm workflow M01–M10 và dữ liệu, đặc biệt native Bin/SLE/GL, invoices/payments, các quyền ngoài scope và tệp riêng.
3. Tạo tenant registration và site binding trong Control Plane. Nếu site đáp ứng pool profile và routing, ưu tiên đăng ký tại chỗ, giữ ID nội bộ. Nếu cần chuyển pool, freeze ghi, tạo checkpoint DB/files/config, restore và xác nhận trong pool mới rồi kích hoạt một route/generation. Khóa site cũ để tránh hai writer. Đối chiếu command receipt và integration queues trước khi mở.
4. Trước khi cho ghi ở đích, có thể đưa route về site nguồn đã xác minh. Sau khi có ghi ở đích, freeze hai bên và reconcile dữ liệu phát sinh trước khi quyết định forward fix hay restore. [Chi tiết vận hành](deployment-and-recovery.md#migration-và-cutover)

## Nguồn ngoài repo

Đối chiếu ngày 2026-12-09. Thiết lập site/header và worker được kiểm với Frappe ghim ở baseline. Tài liệu Framework dùng để hiểu mô hình được hỗ trợ. Hành vi ở môi trường phát hành do test P1/P7 xác minh. [Frappe app.py v16.33.1](https://github.com/frappe/frappe/blob/v16.33.1/frappe/app.py) · [Frappe Background Jobs](https://docs.frappe.io/framework/user/en/api/background_jobs)
