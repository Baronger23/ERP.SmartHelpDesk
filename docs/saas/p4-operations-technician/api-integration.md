# API và command integration

Status: Reference | Scope: additive P4 APIs, existing contracts | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

`smart_helpdesk.staff_workspace.<method>`: bootstrap GET cho Guest/user, các read còn lại POST với native cookie/CSRF/same-origin. Không tenant selector. Body/filter equality/search được whitelist; page limit1–50, offset≤100000. Missing và inaccessible direct IDs đều403.

| Adapter | Boundary / bound |
|---|---|
| bootstrap | Roles/capabilities/flags/timezone/server time/CSRF, existing catalog/master catalog; native_read_types phản ánh native Customer permission |
| records | Compiled types, native query + M10; Customer cần native read và scoped Site; pure technician PM/Finding qua assigned WO |
| record | Parent authorized, field/cost allowlist; related independently checked;200 JSON rows,512KiB |
| timeline | Parent authorization trước, event ID/type/version/timestamps; không payload/actor |
| execution | Tech role/flag, one assigned WO, B04 helpers;200 mỗi child collection |
| dashboard | Counts/groups từ permission query, định nghĩa metric cùng DTO |
| lookup | Native Item/Warehouse/Supplier/Price List cần parent; kho theo company/customer/site/action/expiry |
| command_outcome | Actor+command+key digest; fresh role/saved scope; Applied/Unknown; vẫn đọc khi UI flag off |

Giữ IC-02 readiness **2.0**, IC-04 finance **1.0**, service/knowledge envelopes1.0. SLA queue có legacy shape riêng, không forge version/timestamp. Code: `packages/shd-contracts/src/staff.ts` và `packages/frappe-client/src/staff.ts`.

Mutations dùng existing `api.execute(command,payload,idempotency_key)`. Confirmation giữ revision/binding/decimal text, actual server time tại intent creation. Retry giữ key/payload/time. Auth epoch chặn response cũ. Session storage chỉ hashed actor, command, key, fingerprint, timestamp; không payload. Definitive400/409/417 cho sửa lại sau kiểm;403/transport ambiguity giữ intent để tra receipt. Có thể đóng form để kiểm receipt/đăng nhập.

Upload B04 tối đa5MB, private, không auto-retry/idempotency/offline protocol riêng; sau ambiguity phải đối chiếu files. Mark-read dùng existing notification API.


Native DTO guard `nativeProjection` kiểm cả nested arrays/bounds, private file URLs, eligibility booleans, KPI finite numbers, decimal strings của stock/money. Runtime samples003 gồm18 DTO từ HTTPS trên hai site; native B03/B04 ref.modified null và native ERP ref.revision null được giữ, không bịa revision.29 Node tests gồm12 P3 và17 P4; controlled-fetch được phân biệt với native HTTP/MariaDB/browser.

PM record thêm advisory `bindings.pm_work_status` sau scoped WO lookup; execution thêm pm_occurrence_status để tránh hiện nút checklist sau Completed. Quyết định cuối vẫn tại complete_pm/restore. Date controls theo native schema: needed_at/ETA của Demand, delivery_date và new_due dùng date; ETA của Wait Interval và các thời điểm tác nghiệp dùng datetime-local. Native create_demand chuẩn hóa bằng getdate, không có contract lưu giờ cần hàng.
