# P2 implementation và compatibility

Status: Reference | Scope: local synthetic Control Plane | Updated: 2026-12-09

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

P2 được triển khai trên nhánh `saas`, baseline P1 `e2379c1`. Chưa push/merge. Mọi test dùng pool owned riêng, giữ site demo P1 và Bench gốc. Đây là source/runtime local, chưa production deployment.

## Nguồn chuẩn theo câu hỏi

| Nội dung | Authority và implementation |
|---|---|
| Architecture/ownership | [Target architecture](../target-architecture.md), [security](../security.md). CP Frappe site + app riêng; Data site-per-DB. |
| Data model/API/lifecycle | [Control Plane](../control-plane.md); `schema.py`, `service.py`, `jobs.py`, `api/v1.py`, `security.py` trong `apps/shd_platform/shd_platform/`. 12 DocTypes, không multi-plan. |
| Provisioning | `infra/provisioning-executor/server.py`, `site_action.py`, `broker_setup.py`, `ingress.py`, `permissions.py`; durable worker ở `worker.py`. |
| Data bridge | `smart_helpdesk/platform_bridge/bootstrap.py`, `admission.py` và opt-in `tenant_boundary.py`. `_native` từ `provision.py` được dùng để khởi tạo native records; không gọi demo seed. |
| Console | [Frontend integration](../frontend-integration.md), `frontends/saas-console`, ba shared packages và root npm lockfile. |
| Vận hành/kiểm chứng | [Operations](operations.md), [acceptance](acceptance.md), [UI report](ui-integration.md), [closeout](closeout.md). |

## Hành vi đã implement

Registration chỉ ghi tenant/membership/onboarding/receipt/audit trong CP transaction. Admin confirm tạo binding và durable job; HTTP không gọi shell. Worker claim bằng native SQL locks, lease/fence/attempt và DB receipts. Executor nhận HMAC request, kiểm operation/owner/binding/site/generation/pool và chỉ chạy fixed verb. Bootstrap tạo Company/profile, Fiscal Year, roles/defaults, service identity và Tenant Admin, không Customer/Equipment/Agreement/chứng từ. Native install/migrate dùng pinned Bench/app source.

Ready/Pending chưa có route ERP sử dụng. Admin activation kiểm site rồi publish/enable; frontend chỉ hiển thị URL authoritative khi operation hoàn tất. Suspend disable admission, scheduler và native sessions trước khi route 403. Renewal/expiry là license policy, không thay RBAC. Decommission freeze/unpublish/Archived, giữ DB/files. Technical usage ghi site count/attempt; không invoice/payment gateway hoặc live AI.

CP Admin có native Desk role cho administration nhưng không được CRUD bypass DocTypes platform và không có account ERP mặc định. Owner là Website User với scoped membership. Native ERP permissions, M10 grants/contact authority, API/command workflow, transactions và idempotency nghiệp vụ không refactor.

## Findings và correction có kiểm chứng

| Finding | Correction và bằng chứng |
|---|---|
| Duplicate receipt/race và stale RR snapshot | SQL upsert + current locked row, replay reauthorization. HTTP suite cuối `p2-http-004`: 37 PASS; fencing native 13 PASS. |
| Native install gián đoạn, admin-password/patch semantics/context sau migration | Safe owned checkpoints, resume empty DB, native fresh-install semantics, reconnect sau migrate. Crash suite 18 PASS; adoption 19 PASS; giữ historical failures. |
| Worker có quyền quá rộng nếu cùng UID/global DB admin | Tách UID, read-only config, EXECUTE-only bounded allocator. `p2-privileges-006`: 106 PASS, năm Data DB principals, deny đọc CP/AIS/BMS và đối chiếu Company P1 với baseline lịch sử. Không coi đây là RCE sandbox. |
| Read-only CP config thiếu encryption key | Tạo key an toàn trước serving; không rotate khi đã có. Signed cursor HTTP004 PASS. |
| Static file alias bỏ qua local license expiry | P2 `auth_request` admission cho /files và internal /protected. Đối chiếu gate thực ở acceptance, không suy từ source thành PASS. |
| Desk HTTP200 nhưng loop setup-wizard | Native setup completion default; bổ sung verify. UI22 Desktop và UI23 Company thật; repair giữ business counts. |
| Root test operator switch CP→Data dùng global Redis client cũ | Reconnect globals trong harness; product dùng subprocess/plane riêng. Raw repair ban đầu và lượt đã sửa được giữ riêng. |
| Drawer đóng nhưng aria-expanded vẫn true, Escape chưa trả focus qua inert boundary | Điều kiện aria theo isMobile, callback ổn định và focus sau render commit. Browser002 6 PASS với DOM assertions và ảnh trên bundle cuối. |
| Credential synthetic xuất nhầm trong tool output chẩn đoán | Rotate credential Tenant Admin/service của Minh An, thu hồi phiên, cập nhật export riêng tư; old login401/new login200, CP audit. Không lưu giá trị trong Git. |

## Ranh giới và phần chưa triển khai

Profile hiện tại Vietnam/VND, một Company khi onboard, không chứng minh mọi tax/currency/locale. VND không phải giá SaaS. Demo accounts được operator chuẩn bị; production invite, MFA/SSO, custom domains, multi-pool migrations, vault/workload identity, WORM audit, purge/retention/export, HA, immutable image và DR production thuộc P5/P7. Data runtime là trusted shared pool, Windows mount/interop và process metadata chưa được container hóa. AI disabled; P6 mới có provider/quota evaluation. Không tuyên bố đã có human payment approval.
