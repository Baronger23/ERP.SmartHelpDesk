# Kiến trúc P4

Status: Reference | Scope: implemented source, verified local synthetic | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Canonical entries `frontends/operations-dashboard` và `frontends/technician-app` cùng dùng `packages/erp-workspace`, `packages/ui`, `packages/frappe-client`, `packages/shd-contracts`. Không copy toàn bộ Orbit; reference v1.0.0 giữ nguyên. Console ở Control Plane riêng, không import Platform client vào tenant workspace.

```mermaid
flowchart LR
    C[Customer /portal] --> I[Trusted tenant ingress]
    O[Operations /ops] --> I
    T[Technician /tech] --> I
    D[Desk và legacy] --> I
    I --> F[Frappe session và admission]
    F --> R[Bounded staff reads]
    F --> Q[Service / Supply / Finance / Knowledge queries]
    F --> W[Existing api.execute]
    W --> B[M01–M10 transactions và audit]
    B --> N[Native stock / accounting]
    R --> DB[(Site database và private files)]
    Q --> DB
    N --> DB
```

`www/ops`, `www/tech` và `workspace_shell.py` đọc Vite manifest; hooks cung cấp SPA fallback; CSS không gắn vào Desk. Flags phục vụ cutover UI, RBAC/grants/native permission giữ authority. `staff_home.py` landing theo role/flag; Administrator vẫn Desk.

`staff_workspace.py` chỉ thêm read projections, parent-authorized event metadata và actor-bound receipt. Execution gọi B04 helpers trên một WO sau kiểm assignment và bounds, không đổi API B04 cũ. Business writes dùng existing handlers; private upload và notification mark-read dùng API hiện tại.

Chưa có offline transaction protocol. Browser giữ theme/sidebar và opaque intent metadata, payload/files/hồ sơ ở RAM. Compile, runtime permission, native ledger và browser là các lớp bằng chứng riêng.


P4 bootstrap dùng site config public `shd_tenant_display_name` hoặc tên trung lập SmartHelpDesk; không chọn Company đầu tiên. `authority_epoch` băm role/grant để scoped views được dựng lại sau identity refresh. Không công khai raw grants trong bootstrap. Native ref có modified/revision null được giữ đúng contract; các DTO native được kiểm nested tại `nativeProjection`, money/stock là decimal strings.

CSS hai app mới dùng một import graph từ Orbit/Tailwind. Chỉ adapter mới đặt default Button type=button; shared UI/P3 behavior được giữ. Native modal, inert drawer, error boundary và lazy route chunks; asset build giữ chunks cũ để tab đang mở tiếp tục tải lazy modules.
