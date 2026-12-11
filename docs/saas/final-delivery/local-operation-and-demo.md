# Local setup, vận hành và demo

Status: Active | Scope: existing WSL runtime và synthetic demo | Updated: 2026-12-10

Runtime: `/home/viettrung1404/.local/share/shd-platform/dec09a`; Bench source/env: `/home/viettrung1404/frappe-bench`. Source Windows: `D:/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk`. Reuse runtime hiện có:

```powershell
wsl -d Ubuntu -u root -- /usr/bin/python3 /mnt/d/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk/infra/deploy/platform_local.py start --run-id dec09a --runtime /home/viettrung1404/.local/share/shd-platform/dec09a
```

Root operator phục vụ hardened UID/service ownership, không là quyền của ERP user hoặc Agent. Start kiểm ownership marker và reuse processes/sockets/Redis. Services gồm nginx, Control web/cache/queue, provisioning worker, executor, Data web/cache/queue/realtime/native RQ/scheduler. MariaDB là cùng WSL server, mỗi site có DB principal riêng.

Control URL: `https://platform.p2-dec09a.localhost:8444/console/`. Tenant host do registry cấp: `https://<slug>.p2-dec09a.localhost:8445`, entries `/portal/`, `/ops/`, `/tech/`, `/desk`. Lấy P7 URLs từ Console approved tenant detail hoặc private `operator/p7-fixtures.json`. Browser/clients dùng trusted local CA, không tắt TLS validation.

Credentials, native setup links và keys chỉ ở private operator runtime, không docs/Git/reviewer archive. P7 personas có named roles, cùng emails nhưng passwords riêng theo tenant. Synthetic mailbox không chứng minh public signup/SMTP.

Build từ root: `npm ci`, `npm run typecheck`, `npm test`, `npm run build`. Public manifests/assets Git ignored và phải khớp source. Không rebuild giữa measured journey. Native migration cần target ownership/backup; test runner chỉ dùng site mới của runner.

## Demo theo nghiệp vụ

1. Applicant vào Console gửi tên doanh nghiệp/slug/contact; Platform Admin approve/reject với reason/version. Worker tự provision→health→Active. Approval mode không có bước mua phần mềm hoặc manual activate.
2. Tenant Admin dùng native account setup/login đúng host, kiểm Company/users/roles. Bootstrap không có Customer/Equipment demo; tạo master data bằng native/SHD commands. Để tạo Customer, vào User → Roles & Permissions cấp ERPNext `Sales Master Manager` cho người làm master; System Manager riêng chỉ đủ quản trị User/role. Demo P7 đã cấu hình bằng UI, không bypass permission.
3. Customer tạo yêu cầu scoped trên Portal. Dispatcher xử lý SLA/entitlement/Work Order/schedule trên Ops; Warehouse/Purchasing xử lý reservation/demand/native PO/PR khi fixture cần.
4. Customer duyệt đúng estimate theo Contact Authority. Technician dùng Tech cho assigned visit/checklist/time/material/private evidence và xác nhận hoàn tất kỹ thuật; Customer nghiệm thu độc lập.
5. Accountant đối chiếu charges, Sales Invoice/Payment Entry và ledgers ở Desk; Manager xem KPI và approved knowledge. M09 author cần reviewer độc lập.
6. AI chỉ cho named authorized staff với provider policy hợp lệ. Stub hiển thị fixture notice; actual model NOT RUN, không claim LLM quality. Sources/tool states/approval/usage phải có records thật.

Browser reuse một task tab Edge ở nền, sequential login/logout. Mỗi bước có actual screenshot, purpose/expected/actual/source IDs; không capture secret fields. [P7](../p7-experimental-evaluation/README.md) giữ browser gate và transport limits.

Negative demo: applicant không tự approve; Rejected không có site; suspend chặn ingress/jobs và revoke SID; foreign SID/customer scope không đọc doc/file hoặc ghi command. Chỉ dùng P7-owned synthetic resources; giữ prior tenants/files/receipts. Cloud/HA/advanced DR là Future Work theo D20.
