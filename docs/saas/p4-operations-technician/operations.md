# Chạy P4 local

Status: Reference | Scope: owned synthetic runtime dec09a | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Runtime `/home/viettrung1404/.local/share/shd-platform/dec09a`, owner marker synthetic. Start môi trường tồn tại, không setup/reset:

```powershell
wsl -d Ubuntu -u root -- /usr/bin/python3 /mnt/d/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk/infra/deploy/platform_local.py start --run-id dec09a --runtime /home/viettrung1404/.local/share/shd-platform/dec09a
npm ci
npm run typecheck
npm test
npm run build
```

Alpha: [Operations](https://p4-alpha-394203.p2-dec09a.localhost:8445/ops/), [Technician](https://p4-alpha-394203.p2-dec09a.localhost:8445/tech/), [Customer](https://p4-alpha-394203.p2-dec09a.localhost:8445/portal/), [Desk](https://p4-alpha-394203.p2-dec09a.localhost:8445/desk/). Beta URL/source IDs tại [fixture manifest](../../evidence/runs/2026-12-10-p4-fixtures-002/manifest.json). [Console](https://platform.p2-dec09a.localhost:8444/console/) đăng nhập realm riêng.

Password chỉ ở `runtime/operator/p4-fixtures.json` mode0600, không Git/report. Persona manager/dispatcher/warehouse/purchasing/accountant/reviewer; customers approver/viewer/other; technician negative fixtures và scoped fieldtech/racefieldtech. Không dùng Platform credential đăng nhập tenant.

`workspace_operator.py` là local root helper owner P4, không endpoint sản phẩm. HTTP runner dùng Bench Python, --runtime owned và --evidence directory mới. Private p4-http-state giữ durable intents/races để resume, không reset. Không chạy site-recreating Bench runner trên site đang dùng.


CI workflow `platform-checks.yml` theo dõi hai shells, staff adapters, workspace tests và cả bốn frontend; compile không import Frappe, typecheck/tests/build/audit/docs. Source job xanh không thay native MariaDB/TLS/browser checks. Native regression của P4 chạy pool riêng `p4-regression-dec10`, ports offset250, không chạy site-recreating checks vào P3/P4.

Sau đổi hooks/SPA rule, local helper reload chỉ invalidates app_hooks/website cache cho P4 và graceful reload đúng owned web PID. Không restart Edge hoặc Bench người dùng. Runtime giữ lại để demo; fixtures/roles có prefix P4/synthetic, credentials chỉ trong operator mode0600.

Beta hiện tại: [Operations](https://p4-beta-c01fa6.p2-dec09a.localhost:8445/ops/), [Technician](https://p4-beta-c01fa6.p2-dec09a.localhost:8445/tech/), [Customer](https://p4-beta-c01fa6.p2-dec09a.localhost:8445/portal/), [Desk](https://p4-beta-c01fa6.p2-dec09a.localhost:8445/desk/). Native legacy giữ `/desk/smart-helpdesk`, `/shd_work` và `/shd_portal`; ERP routes vẫn do native permission quyết định.
