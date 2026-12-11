# Tích hợp React với Frappe và ERPNext

Status: Active | Scope: Console P2/P5, Customer P3, Operations/Technician P4 đã kiểm chứng local | Updated: 2026-12-10

P2 đã triển khai `frontends/saas-console/` trên Orbit v1.0.0: React 19, TypeScript, Vite 6, Tailwind 4, Router 7, Recharts lazy chunk, Lucide và motion. Sidebar/topbar/theme và component cần dùng được trích xuất vào `packages/ui/`; bản tham khảo không sửa. Không đưa auth/mock/localStorage bearer token của template vào sản phẩm. Giấy phép/copyright ở `packages/ui/LICENSE.orbit`; phiên bản chính xác do `package-lock.json` quyết định. P3 bổ sung Customer Portal same-origin tại `/portal/` trên site được bật flag; Desk, legacy `/shd_portal` và `/shd_work` tiếp tục phục vụ. Chi tiết và evidence hiện hành ở [pack P3](p3-customer-portal/README.md).

## Bề mặt người dùng

| Ứng dụng | Người dùng và đường dẫn đề xuất | Đọc từ API/DTO hiện có | Ghi và luồng cần giữ |
|---|---|---|---|
| Customer Portal | Website User, `/portal/` tại host tenant | `portal_workspace` bổ sung DTO bounded, dùng lại `portal_queries.get_request`; timeline mới chỉ công bố event metadata allowlisted. | `api.execute` với `receive_request`, `decide_estimate` (binding hash) và `accept_work` (`work_order_id, evidence, occurred_at`). Ẩn action dựa capability server, action thật luôn kiểm lại. [JS Portal](../../apps/smart_helpdesk/smart_helpdesk/public/js/customer_portal.js) |
| Operations Dashboard | Dispatcher, manager và vai trò scoped, `/ops/` | `api.sla_queue`, `service_queries.list_attention_items`, `get_dispatch_schedule`, `get_equipment_directory`, `get_pm_workspace`, `get_kpi_dashboard`, `get_kpi_drilldown`; bổ sung `supply_queries` và `finance_queries` theo role. | Operations đã có record actions, triage/estimate/material/assign và finance/KPI theo `api.execute`; native SI submit/Payment Entry ở Desk. P7 đã chạy shared-source repair→paid invoice→snapshot, giữ raw oracle corrections. [Service queries](../../apps/smart_helpdesk/smart_helpdesk/service_queries.py) · [Materials & supply](../../apps/smart_helpdesk/smart_helpdesk/supply_queries.py) |
| Technician App | Named technician, `/tech/` mobile-first | `agent_api.my_work`, `service_queries.get_technician_workspace`, `get_evidence_files`, IC-02. | `start_visit`, `finish_visit`, `log_time`, `consume`, `restore` theo công việc, bằng chứng private qua `service_queries.upload_evidence`. MVP online. Giữ `/shd_work` làm đường chuyển lại. [Work JS](../../apps/smart_helpdesk/smart_helpdesk/public/js/work.js) · [File evidence](../../apps/smart_helpdesk/smart_helpdesk/service_queries.py#L1290) |
| SaaS Console (đã triển khai P2) | Platform Admin và Tenant Owner, origin Control Plane `/console/` | Bootstrap/capabilities, scoped tenant list/detail, operation progress, operational usage qua API platform v1. | Đăng ký, Admin approve/reject có lý do, auto activate sau provision/health, suspend/resume/retry/archive, inspect/adopt. Legacy manual APIs giữ tương thích; không renewal/payment controls. Một sản phẩm M01–M10; không pricing catalog. URL ERP chỉ xuất khi backend xác nhận Active, sau đó đăng nhập riêng tại site tenant. [API](control-plane.md) |

Desk giữ chức năng native Company/Fiscal Year, chứng từ stock và accounting, role/grant setup, audit và các list phục vụ vận hành đã có. Link tương đối từ Ops sang Desk theo ID DTO. Dùng deep link theo role, không gửi user Portal vào Desk. [Baseline](../product/baseline.md)

## Tích hợp build và runtime

- **React + TypeScript**. Mỗi app có entry/router rõ, strict types hợp đồng, tách adapter Frappe khỏi UI. TypeScript kiểm compile time, runtime validator kiểm DTO ở boundary. Sinh type theo schema IC-01/02/06 tại repo với kiểm drift. Legacy endpoints có type và fixtures contract nhỏ lấy từ payload đã khử dữ liệu; version thử trước roll-out. Code client bọc `message`, đọc nested contract envelope nếu endpoint có, xử lý HTTP/Frappe errors và không đưa traceback vào toast. Không suy diễn pagination/error shape dùng chung từ một endpoint. [React và TypeScript](https://react.dev/learn/typescript) · [Read envelope trong repo](../../apps/smart_helpdesk/smart_helpdesk/query_contract.py)
- **Vite**. Frappe website shell riêng từng role xử lý session/login/access và manifest path. Vite build manifest + hashed JS/CSS phục vụ qua assets immutable. `base`/router basename và allowlist route rõ cho SPA, 404 trên API/file thật. Không bundle Vite vào mọi trang Desk. Dev HMR qua proxy giới hạn synthetic host. Pin package manager, Node và frontend versions khi P3 scaffold, test cả web target và mobile clients. [Vite Backend Integration](https://vite.dev/guide/backend-integration)
- **Orbit/Tailwind**. P2 giữ Orbit theme/layout và component có sẵn, CSS chỉ đi vào shell Console. Không tải vào Desk. shadcn/ui chỉ cân nhắc khi Orbit thiếu component cụ thể ở P3/P4, không thay design system đã chọn. Tenant branding/contrast policy là phần mở rộng; chưa có editor branding P2. [Quyết định](decisions.md) · [Orbit reference](../ui-reference/orbit-v1.0.0/Readme.md)
- **Session**. Same-origin cookie flow như [mô hình bảo mật](security.md#authentication-flow). Embedded shell có CSRF token được cấp server-side gắn session, API client gửi `X-Frappe-CSRF-Token` cho POST kể cả query. Có thể thêm bootstrap read nhỏ chỉ trả locale, capabilities và CSRF nếu shell route cần. Mọi dữ liệu cá nhân thuộc cache memory theo origin, principal, auth epoch, query. Abort in-flight + clear cache khi logout/phiên đổi. Demo/mock chỉ ở dev. Khi 401/403, làm rõ chưa login/không có quyền theo contract đã kiểm, xác thực lại qua route allowlisted. [Mẫu fetch hiện có](../../apps/smart_helpdesk/smart_helpdesk/public/js/operations.js#L314)
- **Mutations**. Store immutable payload/key cho intent còn pending trong phiên, disable duplicate submit và retry lỗi mạng có kiểm soát bằng key cũ. Giữ expected revision, binding hash, decimal và timestamp contract, hiển thị conflict/refresh thay optimistic update sổ sách. Upload và business command kiểm thành công riêng, file gắn đúng authorized source. Form KTV hỗ trợ reconnect có xác nhận, không queue ghi offline tự động ở MVP.
- **Release**. Feature flags per site cho route entry và navigation, giữ URL legacy. Bật Portal → Ops đọc → Technician → actions Ops, nơi có parity. Test browser với synthetic A/B, roles và screenshots theo quy tắc repo. Fallback là trả navigation về `/shd_portal`, `/shd_work` và Desk, đồng thời giữ nguyên command receipts. [Quy tắc browser](../governance/testing.md) · [Roadmap P3/P4](implementation-roadmap.md)

## Console build và authentication đã triển khai

Root npm workspaces và lockfile dùng chung. `frontends/saas-console/vite.config.ts` đặt asset base `/assets/shd_platform/console/`; React Router basename `/console`. Frappe `www/console.py` đọc Vite manifest, `hooks.py` có SPA fallback chỉ cho route Console. Refresh route sâu dùng cùng shell. CSS Desk không được đưa vào shell Console.

`bootstrap` trả session actor/capabilities và CSRF; login/logout dùng Frappe native, POST có `X-Frappe-CSRF-Token`, cookie same-origin. Client giữ CSRF trong memory, abort in-flight và tăng auth epoch khi logout; localStorage chỉ lưu theme. Frontend guard phân biệt Guest, Owner, Admin và account không có capability. Backend kiểm role/membership lại trên từng request, kể cả idempotent replay. Detail không giữ dữ liệu khi 401/403/404. Không SSO tự động từ CP sang ERP.

P2 có typed DTO TypeScript và kiểm envelope/api_version ở runtime; chưa có bộ validator đầy đủ cho từng field DTO. Runtime schema/fixture parity cho business projections là gate P3; không suy typecheck thành chứng minh mọi response shape.

Intent mutation giữ payload/key trong lúc pending; trạng thái được poll từ backend. Thông báo tiếp nhận không có nghĩa provisioning/activation đã hoàn tất. Chỉ mở workspace từ `site_url` authoritative. Browser evidence và giới hạn tại [P2](p2-control-plane/README.md). Tài liệu thư viện cũ là tham khảo; behavior phát hành do source/lockfile và các run hiện tại xác minh.

## P3 hiện thực hóa

`frontends/customer-portal`, `packages/shd-contracts` và export `@shd/frappe-client/tenant` tách realm khỏi Control Plane. Login/logout native, CSRF, abort/epoch, same-origin BroadcastChannel và bootstrap khi focus/visibility/60s xóa trạng thái khi đổi actor. Dữ liệu chỉ trong memory; sessionStorage chỉ giữ opaque command/key/digest/server-time phục vụ recovery. React không có CP credential hoặc tenant selector. Command vẫn là ba handler hiện hành; không generic SHD CRUD.

Vite base `/assets/smart_helpdesk/portal/`, Router basename `/portal`, manifest shell `www/portal.py/html`, flag `shd_react_portal`. Bật flag đổi duy nhất landing Customer; rollback giữ legacy và receipt reader. UI lấy subject bound140 từ metadata, decimal từ chuỗi server và timezone site. Upload vẫn thuộc staff/KTV; khách xem/download private File sau native ACL. [API](p3-customer-portal/api-integration.md), [UI](p3-customer-portal/ui-integration.md), [rollback](p3-customer-portal/rollback.md).

## P4 implementation đã kiểm chứng local

Operations /ops và Technician /tech dùng shared erp-workspace, bounded staff_workspace read adapters và native commands. [Pack P4](p4-operations-technician/README.md) giữ mapping/architecture/API và evidence; full frozen journey cùng security/regression gates đã được đối chiếu trong [acceptance](p4-operations-technician/acceptance.md), gồm raw oracle FAIL và same-run review. Flags tách surface, Desk/legacy/P3/Console được giữ. P4 evidence giữ nguyên; P5 mới đã mở rộng Console/onboarding theo phần dưới.

## P5 Console extension — Verified local synthetic

[Pack P5](p5-enterprise-onboarding/README.md) tái sử dụng Register/Tenants/Detail và shared packages Orbit. Backend search/filter/cursor, contact form, Requested/Verified/Rejected review tách lifecycle/job, approve/reject reason và bounded audit. Không renew/payment/pricing/upgrade controls. Native session/CSRF và CP realm giữ nguyên; tenant setup link không đi qua Console API. Site Approval mới bật /portal, /ops, /tech cùng native Desk; quyền actor vẫn quyết định quyền dùng từng surface. [P5 acceptance](p5-enterprise-onboarding/acceptance.md) map native/HTTP/browser thật; raw exploratory browserFAIL và last MCP timeout vẫn được công bố.

## P6 AI integration

Shared Orbit AI trong /ops/ai và /tech/ai, native session/CSRF/epoch, compiled methods và typed citations. [UI pack P6](p6-ai-multi-tenancy/ui-integration.md) giữ implementation và journey; build/Node PASS, browser BLOCKED do MCP attach, chưa có P6 screenshots. Không thêm AI tenant-wide cho Customer/Platform Console.

P7 fresh verification: [integrated journey](p7-experimental-evaluation/browser-journey.md) và [frontend evaluation](p7-experimental-evaluation/frontend-evaluation.md) ghi121steps,24layout/theme cases, task performance và offline/keyboard limits. Source/Orbit bundles fixed trong mỗi run; không claim mọi GUI branch hoặc human preference đã kiểm.
