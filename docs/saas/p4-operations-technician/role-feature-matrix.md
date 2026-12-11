# Role–feature–screen–API–command

Status: Reference | Scope: source mapping; runtime gates in acceptance | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Role IDs AIS giữ nguyên. Service Manager được command decorator cho phép nhưng grants/native checks vẫn chạy. Customer Website User dùng P3, không có staff capability. Bảng ánh xạ source đã có, không tự đánh dấu toàn bộ luồng đã nghiệm thu.

| Module / role chính | React screen | Existing read / command | Native fallback |
|---|---|---|---|
| M01 Dispatcher, Manager | /ops/customers, /ops/assets, detail | scoped Site/Equipment/Agreement/Compatibility; register/activate/revoke theo authority | Customer native nếu có quyền ERP; complex SHD master qua Desk command UI |
| M02 Dispatcher, Manager | /ops/service, Request/Incident/timeline | SLA queue, IC-06; triage, acknowledge, waits, work package, callback/correction/close theo catalog | Legacy operations, SHD Desk |
| M03 Dispatcher, Manager, Field Technician | /ops/dispatch, /tech/schedule, /tech/work/:id | schedule/candidates; assign revision, visits, time, restore, acceptance | /shd_work, native forms |
| M04 Dispatcher, Field Technician | /ops/maintenance, mobile checklist | generate/postpone/complete_pm, classify_finding | Plan/version/history Desk |
| M05 Warehouse Keeper, Dispatcher, Field Technician theo action | /ops/inventory, reservation detail, mobile materials | IC-02v2; declare/reserve/consume/release/transfer/return, stock review | Native Stock Entry/Reconciliation |
| M06 Purchasing, Warehouse Keeper, Manager | /ops/procurement, demand/supply detail | requisition, prepare/approve PO, receive, supplement/ETA/allocation/close/return | Native MR/PO/PR |
| M07 Billing Accountant, Manager | /ops/finance?work_order=:id | IC-04; reconcile_charge, prepare_invoice, abandon/cancel command | SI submit và Payment Entry trong ERPNext; không gateway |
| M08 Dispatcher, Accountant, Manager | /ops/reports | KPI dashboard/drilldown, snapshot_kpis với Company/kỳ rõ | Snapshot và report native |
| M09 Knowledge Reviewer, Dispatcher, Field Technician | /ops/knowledge, /tech/knowledge | Publication/effective catalog, activate/revoke theo maker/reviewer | Soạn version mới trong Desk; RAG/provider P6 |
| M10 Manager; staff theo scope | /ops/administration, /account, /notifications | Grant/Authority/Technician reads, notifications | Native Users/Roles và audit |

Một sản phẩm đầy đủ M01–M10, không plan tier. Capability UI phản ánh role, không thay backend. Dispatcher synthetic không có native Customer read: thấy Site/Agreement; Manager với quyền ERP thấy tab Customer.

Company-only Technician profile không nằm trong grant Customer/Site của Dispatcher. Fixture đầu chứng minh403; giữ nguyên các profile/grants đó và thêm actor fieldtech/racefieldtech có profile đúng scope bằng register, không mở rộng grant để làm test đạt.


## Native catalog được kiểm lại

Nguồn runtime: [Alpha role catalog](../../evidence/runs/2026-12-10-p4-surfaces-001/alpha-role-catalog.json) và [Beta](../../evidence/runs/2026-12-10-p4-surfaces-001/beta-role-catalog.json). Đây là command catalog theo role; Access Grant read-only, assignment, warehouse, revision và native permission vẫn có thể từ chối thao tác. UI không sử dụng catalog để cấp quyền. `readonly` cùng role Dispatcher nhưng không có operate grant. Customer dùng ba command P3, không có staff capability.

| Persona fixture | AIS / native roles thực tế | Giao diện / capability | Commands trong catalog |
|---|---|---|---|
| manager | AIS Service Manager, Accounts Manager, All, Desk User, Guest, Purchase Manager, Stock Manager | service, dispatch, inventory, procurement, finance, kpi, knowledge, masters, administration | 54 |
| dispatcher | AIS Dispatcher, All, Desk User, Guest | service, dispatch, inventory, kpi, knowledge, masters | 25 |
| warehouse | AIS Warehouse Keeper, All, Desk User, Guest, Stock User | inventory, procurement | 11 |
| purchasing | AIS Purchasing, All, Desk User, Guest, Purchase User | inventory, procurement | 7 |
| accountant | AIS Billing Accountant, Accounts User, All, Desk User, Guest | finance, kpi | 5 |
| reviewer | AIS Knowledge Reviewer, All, Desk User, Guest | knowledge | 4 |
| fieldtech | AIS Field Technician, All, Desk User, Guest | inventory, knowledge | 9 |
| readonly | AIS Dispatcher, All, Desk User, Guest | service, dispatch, inventory, kpi, knowledge, masters | 25 |
| approver | AIS Customer Portal, All, Desk User, Guest |  | 0 |

Tất cả mutation gọi cùng `smart_helpdesk.api.execute(command, payload, idempotency_key)`. Hai read-style command legacy không đi qua receipt reader mới. `register`/`revise` và editor dữ liệu chủ phức tạp dùng command editor/Desk hiện có; native ERP stock/accounting giữ workflow của ERPNext. Bảng dưới ghi toàn bộ handler có trong catalog, không tuyên bố mọi command là một màn hình React riêng.

| Command / source handler | Persona có command trong live catalog |
|---|---|
| [abandon_draft_invoice](../../../apps/smart_helpdesk/smart_helpdesk/commercial.py) | manager, accountant |
| [accept_work](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, dispatcher, readonly |
| [acknowledge](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, dispatcher, readonly |
| [activate](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, reviewer |
| [allocate_demand_supply](../../../apps/smart_helpdesk/smart_helpdesk/procurement.py) | manager, dispatcher, warehouse, purchasing, readonly |
| [approve_purchase_order](../../../apps/smart_helpdesk/smart_helpdesk/inventory.py) | manager |
| [approve_supplementary_purchase](../../../apps/smart_helpdesk/smart_helpdesk/procurement.py) | manager |
| [assign](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, dispatcher, readonly |
| [available_stock](../../../apps/smart_helpdesk/smart_helpdesk/inventory.py) | manager, dispatcher, warehouse, fieldtech, readonly |
| [cancel_service_invoice](../../../apps/smart_helpdesk/smart_helpdesk/commercial.py) | manager |
| [classify_callback](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, dispatcher, readonly |
| [classify_finding](../../../apps/smart_helpdesk/smart_helpdesk/maintenance.py) | manager, dispatcher, readonly |
| [close_purchase_supply](../../../apps/smart_helpdesk/smart_helpdesk/procurement.py) | manager |
| [close_remaining_demand](../../../apps/smart_helpdesk/smart_helpdesk/procurement.py) | manager |
| [close_request](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, dispatcher, readonly |
| [complete_pm](../../../apps/smart_helpdesk/smart_helpdesk/maintenance.py) | manager, dispatcher, fieldtech, readonly |
| [consume](../../../apps/smart_helpdesk/smart_helpdesk/inventory.py) | manager, warehouse, fieldtech |
| [correct_restoration](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, dispatcher, readonly |
| [create_demand](../../../apps/smart_helpdesk/smart_helpdesk/inventory.py) | manager, dispatcher, purchasing, readonly |
| [create_stock_count](../../../apps/smart_helpdesk/smart_helpdesk/stock_review.py) | manager, warehouse |
| [create_work_order](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, dispatcher, readonly |
| [decide_estimate](../../../apps/smart_helpdesk/smart_helpdesk/commercial.py) | manager |
| [declare_materials](../../../apps/smart_helpdesk/smart_helpdesk/inventory.py) | manager, dispatcher, readonly |
| [end_wait](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, dispatcher, readonly |
| [finish_visit](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, fieldtech |
| [generate_pm](../../../apps/smart_helpdesk/smart_helpdesk/maintenance.py) | manager, dispatcher, readonly |
| [log_time](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, fieldtech |
| [postpone_pm](../../../apps/smart_helpdesk/smart_helpdesk/maintenance.py) | manager, dispatcher, readonly |
| [prepare_invoice](../../../apps/smart_helpdesk/smart_helpdesk/commercial.py) | manager, accountant |
| [prepare_purchase_order](../../../apps/smart_helpdesk/smart_helpdesk/inventory.py) | manager, purchasing |
| [prepare_stock_review](../../../apps/smart_helpdesk/smart_helpdesk/stock_review.py) | manager, warehouse |
| [prepare_supplementary_purchase](../../../apps/smart_helpdesk/smart_helpdesk/procurement.py) | manager, purchasing |
| [propose_estimate](../../../apps/smart_helpdesk/smart_helpdesk/commercial.py) | manager, dispatcher, accountant, readonly |
| [receive_purchase](../../../apps/smart_helpdesk/smart_helpdesk/inventory.py) | manager, warehouse |
| [receive_request](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, dispatcher, readonly |
| [reconcile_charge](../../../apps/smart_helpdesk/smart_helpdesk/commercial.py) | manager, accountant |
| [refresh_purchase_decision](../../../apps/smart_helpdesk/smart_helpdesk/procurement.py) | manager, purchasing |
| [register](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, dispatcher, reviewer, fieldtech, readonly |
| [release_reservation](../../../apps/smart_helpdesk/smart_helpdesk/inventory.py) | manager, dispatcher, warehouse, readonly |
| [requisition](../../../apps/smart_helpdesk/smart_helpdesk/inventory.py) | manager, purchasing |
| [reserve](../../../apps/smart_helpdesk/smart_helpdesk/inventory.py) | manager, dispatcher, warehouse, readonly |
| [restore](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, fieldtech |
| [return_rejected_purchase](../../../apps/smart_helpdesk/smart_helpdesk/procurement.py) | manager, warehouse |
| [return_unused_material](../../../apps/smart_helpdesk/smart_helpdesk/inventory.py) | manager, warehouse |
| [review_stock_reconciliation](../../../apps/smart_helpdesk/smart_helpdesk/stock_review.py) | manager |
| [revise_stock_review](../../../apps/smart_helpdesk/smart_helpdesk/stock_review.py) | manager |
| [revoke](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, reviewer |
| [search_knowledge](../../../apps/smart_helpdesk/smart_helpdesk/maintenance.py) | manager, dispatcher, reviewer, fieldtech, readonly |
| [snapshot_kpis](../../../apps/smart_helpdesk/smart_helpdesk/reporting.py) | manager, accountant |
| [start_visit](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, dispatcher, fieldtech, readonly |
| [transfer_reserved](../../../apps/smart_helpdesk/smart_helpdesk/inventory.py) | manager, warehouse |
| [triage](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, dispatcher, readonly |
| [update_demand_eta](../../../apps/smart_helpdesk/smart_helpdesk/procurement.py) | manager, purchasing |
| [wait](../../../apps/smart_helpdesk/smart_helpdesk/operations.py) | manager, dispatcher, readonly |

React ưu tiên các nhánh đã nghiệm thu ở acceptance. Native command editor/legacy workspace tiếp tục phục vụ các nhánh đặc biệt (correction/callback, return sau release/expiry, abandon/cancel invoice, revision dữ liệu chủ, audit/support). Không gọi danh sách catalog là mọi state/action đều đã port sang React; footer “Giao diện hiện tại” và native links giữ đường vận hành. Stock/accounting submit và payment luôn native.
