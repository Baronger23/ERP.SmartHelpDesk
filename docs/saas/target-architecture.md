# Kiến trúc mục tiêu

Status: Active | Scope: P2–P6 local theo layer và topology production (Deferred Future Work) | Updated: 2026-12-10

P2 đã có Control site Frappe + shd_platform, Console Orbit và Data pool site-per-database; P3/P4 bổ sung các React surfaces. P5 đã verified local approval-based onboarding theo [D18](decisions.md): registration→Admin review→automatic provisioning→health→activation không bắt buộc expiry. Một sản phẩm M01–M10, AI theo operational policy, không SaaS billing/payment/subscription. Native M07 giữ nguyên. [Pack P5](p5-enterprise-onboarding/README.md) phân biệt implementation và runtime evidence; immutable images/HA/DR vẫn thuộc Future Work, chưa triển khai.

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
    Prov --> Executor["Pool executor with fenced operations"]
    Executor --> P1
    Executor --> P2
    Executor -->|"Signed registry + local license policy"| Dedge
    subgraph Pool["Data Plane pool"]
        Dedge --> Web["Immutable assets / Frappe web / realtime"]
        Web --> P1["Site A: ERPNext + smart_helpdesk"]
        Web --> P2["Site B: ERPNext + smart_helpdesk"]
        P1 --> DB1[("DB A + File namespace A")]
        P2 --> DB2[("DB B + File namespace B")]
        Jobs["Pool scheduler and workers"] --> P1
        Jobs --> P2
        P1 --> UsageA["Tenant A usage in DB A"]
        P2 --> UsageB["Tenant B usage in DB B"]
    end
    Meter -.->|"Future aggregate events"| CPAPI
~~~

| Đối tượng | Authority | Ràng buộc |
|---|---|---|
| Tenant, canonical host/pool, lifecycle, license/validity, technical limits | Control Plane `shd_platform` | `tenant_uuid` bất biến; một binding cho site đang phục vụ. P2 dùng suffix local thuộc pool, không custom domain. Restore clone/generation cutover production thuộc Future Work. |
| ERPNext Company, fiscal/tax/ledger và master data | Data Plane site của tenant | Có thể nhiều Company trong một tenant. Tiền tệ và quy trình chỉ trong profile đã có acceptance. |
| Customer, SHD Site, Equipment, Agreement và SHD Entitlement | M01 trong site | Tham chiếu theo site context. Giữ scope Company/Customer/SHD Site. |
| Roles, Access Grant, Contact Authority | ERPNext và M10 trong site | Cùng email ở hai tenant có hai User records và scope độc lập. |
| Tác nghiệp, stock, mua, kế toán dịch vụ, KPI, tri thức, Agent | M02–M09 và runtime hiện hành | Cùng handler/DB transaction, idempotency, approval binding, ERP ledger và event semantics. |
| Approval, activation/admission và operation usage | Control Plane, theo [contract](control-plane.md) | P5 không commercial payment/billing; legacy manual/reference history giữ tương thích. Native ledger M07 ở tenant, technical AI usage thuộc P6. |

P2 local dùng `site_key = slug + owned suffix`, slug không đổi sau registration; chưa có rename/custom domains. Production đề xuất DNS `<slug>.erp.example.com`, internal site name sinh từ ID bất biến và tách public host, suffix/keys riêng từng environment. Registry chỉ xuất mapping đã xác nhận host/tenant/site/pool/generation/state. Ingress cấp trusted context cho web, realtime và file. Pool dùng chung bản code, DB/account riêng từng tenant; scale qua cohort/region/capacity ở Future Work. Console và executor tách quyền/deployment. [Frappe Sites](https://docs.frappe.io/framework/user/en/basics/sites) · [Frappe multi-tenancy](https://docs.frappe.io/framework/user/en/bench/guides/setup-multitenancy)

Luồng nghiệp vụ tenant chạy trực tiếp khi Control Plane tạm gián đoạn, dựa vào registry đã xác thực và license policy local. Enrollment, review, lifecycle và provisioning cần Control Plane; legacy renew API tiếp tục tương thích. Expiry UTC được Data Plane kiểm mà không gọi CP. Suspend hoàn tất khi local policy, sessions và ingress đã hội tụ; queued job kiểm policy trước admission, job đã admission được hoàn tất. P2 dùng UDS web/realtime, bốn Redis endpoint tách hai plane, UID web/worker/executor và bounded DB allocator. Đây là local synthetic deployment, chưa immutable/container RCE isolation hoặc HA. [Chi tiết](control-plane.md) · [Security](security.md)

## API trong Data Plane

Frappe whitelist giữ method, tham số, envelope `message`, exception và quyền hiện có. Client gửi POST JSON đến `/api/method/smart_helpdesk.api.execute` với `command`, `payload` (object hoặc JSON string theo caller) và `idempotency_key` 8–160 ký tự. Scope từ host/session và tham số nghiệp vụ được server kiểm, nên client không truyền tenant selector. Nếu mất mạng sau commit, client gửi đúng payload và key cũ. Với thay đổi payload/ý định, tạo key mới. Nếu xử lý conflict hoặc stale revision, tải lại dữ liệu và yêu cầu quyết định lại trước ghi. `IDEMPOTENCY_CONFLICT` và `CONCURRENCY_CONFLICT` dùng semantics/transport hiện hành. Adapter UI phân loại có kiểm contract; schema và mã lỗi platform mới ở namespace riêng.

Đọc theo projection/contract có sẵn, ví dụ `portal_queries.get_request`, `service_queries.get_dispatch_schedule`, `supply_queries.get_material_readiness_v2` và `finance_queries.get_work_order_finance`. IC-02 v1/v2 sống song song. Dùng POST cho các read đã được whitelist POST. Bổ sung projection có version chỉ khi gap thực sự cản flow và có acceptance về quyền, fields, paging và semantics. Native Desk dùng quyền Frappe/ERPNext và hooks hiện tại. [API code](../../apps/smart_helpdesk/smart_helpdesk/api.py) · [REST Frappe](https://docs.frappe.io/framework/user/en/api/rest) · [IC-02](../implementation/contracts/IC-02/README.md) · [Ma trận UI](frontend-integration.md)

## Tenant đầu tiên từ site ERP đang vận hành

1. Đo version, app, site config và profile tài chính. Kiểm tra ownership domain, principal, kho, Company, keys, file, scheduler và integration. Lập baseline phân quyền, số lượng/số dư và business events để dùng làm oracle.
2. Rehearse trên site restore cô lập, cùng version và encryption key được quản lý an toàn. Dừng outbound email/webhooks, scheduler/queues trong clone. Kiểm workflow M01–M10 và dữ liệu, đặc biệt native Bin/SLE/GL, invoices/payments, các quyền ngoài scope và tệp riêng.
3. Tạo tenant registration và site binding trong Control Plane. Nếu site đáp ứng pool profile và routing, ưu tiên đăng ký tại chỗ, giữ ID nội bộ. Nếu cần chuyển pool, freeze ghi, tạo checkpoint DB/files/config, restore và xác nhận trong pool mới rồi kích hoạt một route/generation. Khóa site cũ để tránh hai writer. Đối chiếu command receipt và integration queues trước khi mở.
4. Trước khi cho ghi ở đích, có thể đưa route về site nguồn đã xác minh. Sau khi có ghi ở đích, freeze hai bên và reconcile dữ liệu phát sinh trước khi quyết định forward fix hay restore. [Chi tiết vận hành](deployment-and-recovery.md#migration-và-cutover)

## Nguồn ngoài repo

Đối chiếu ngày 2026-12-09. Thiết lập site/header và worker được kiểm với Frappe ghim ở baseline. Tài liệu Framework dùng để hiểu mô hình được hỗ trợ. Hành vi ở môi trường phát hành do test P1/Future Work xác minh. [Frappe app.py v16.33.1](https://github.com/frappe/frappe/blob/v16.33.1/frappe/app.py) · [Frappe Background Jobs](https://docs.frappe.io/framework/user/en/api/background_jobs)

## P6 implementation boundary

[P6](p6-ai-multi-tenancy/architecture.md) giữ durable Agent và site-local SQL RAG, thêm trusted provider namespace/reservation. Không shared vector service/global model credentials; CP chỉ quản tenant metadata. Native checks và stub evaluation tách live model/browser gate; topology production/DR vẫn planned Future Work.

## Final evaluation theo D20

Tám phase chính thức P0–P7; P7 là [Experimental Evaluation & Final Acceptance](p7-experimental-evaluation/README.md). Production cloud/HA/CI-CD/advanced monitoring/DR là Deferred Future Work, không prerequisite local MVP. Model thật NOT RUN theo người dùng. [Final delivery](final-delivery/README.md) dẫn current source/acceptance; historical reports không thay fresh tests.
