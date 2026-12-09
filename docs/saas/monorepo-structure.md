# Cấu trúc monorepo mục tiêu

Status: Active | Scope: layout P2 thực thi và phần mở rộng P3–P7 | Updated: 2026-12-09

P2 dùng **npm workspaces**, một `package-lock.json` ở root, Node `>=22.14 <25`. Chỉ `frontends/saas-console/` và ba package `frappe-client`, `platform-contracts`, `ui` đã được tạo. Orbit tham khảo được giữ nguyên tại `docs/ui-reference/orbit-v1.0.0/`; phần trích xuất có attribution và fingerprint trong `packages/ui/`. Các frontend nghiệp vụ, package `shd-contracts`, images và production deployment phía dưới là mục tiêu tương lai.

```text
apps/
  smart_helpdesk/                    Frappe app hiện tại, M01–M10 và AI
    smart_helpdesk/
      platform_bridge/              policy receiver, usage outbox, health
      www/                           server-rendered shell, legacy routes
  shd_platform/                      Frappe app mới, chỉ cài ở Control Plane
    shd_platform/
      api/v1.py
      service.py                    commands, receipts, license events
      jobs.py                       durable jobs, leases, fencing, recovery
      security.py                   roles, memberships, native CRUD boundary
      shd_platform/doctype/         12 DocTypes, generated từ schema.py
      www/                          Console manifest shell
frontends/
  customer-portal/
  operations-dashboard/
  technician-app/
  saas-console/
packages/
  frappe-client/                     same-origin client/auth/error handling
  shd-contracts/                     typed existing projections and commands
  platform-contracts/                typed Platform API v1
  ui/                                component/theme Orbit thực sự sử dụng
  tooling/                           shared frontend lint/test configs
infra/
  images/                            pinned Control/Data/Executor images
  ingress/                           registry consumer and proxy templates
  provisioning-executor/             pool-scoped system operations
  deploy/                            declarative env/pool profiles
scripts/
  docs/                              giữ checker hiện tại
  tests/                             Bench legacy + isolated SaaS suites
docs/
  implementation/contracts/           nguồn chuẩn IC hiện có
  saas/
.github/workflows/                   split checks / images / promotion
package.json                         npm workspaces, scripts build/typecheck
package-lock.json
```

`deploy/`, `docker/` và script Bench dev hiện có tiếp tục phục vụ người dùng local. P2 có coordinator `infra/deploy/platform_local.py`, executor native và bridge trong `apps/smart_helpdesk/smart_helpdesk/platform_bridge/`. Config, DB, credentials, TLS và process state của pool ở ngoài repo dưới `~/.local/share/shd-platform/<run-id>`. Console build vào `apps/shd_platform/shd_platform/public/console/`, bị Git ignore; release phải build trước khi start. Vault, immutable images và promotion production thuộc P7.

P1 đã thêm static ingress template, registry example và runners tại `scripts/tests/saas/`, với runtime nằm ngoài repository. [Pack P0/P1](p1-multi-tenancy/README.md) ghi layout thực thi và phần đã kiểm.

| Boundary | Quy tắc build/dependency |
|---|---|
| Data Plane | Frappe/ERPNext ghim + `smart_helpdesk` và Data Plane browser manifests; module bridge chỉ phụ thuộc interface platform v1 qua network. Hooks/handlers và schema domain ở app hiện tại. Không import app platform tại runtime tenant. |
| Control Plane | Frappe + `shd_platform` + SaaS Console. Quản lý tenant metadata, provider clients và typed jobs. Không import handlers tenant hoặc mở kết nối tenant DB từ web. |
| Executor | Service/binary đóng gói riêng, gọi thao tác Bench và resource provider giới hạn. Nhận release manifest signed, không build từ request. Có test riêng với fake provider và isolated pool thật. |
| Frontend workspace | npm với single lockfile; `npm ci`, `npm run typecheck`, `npm run build`. Orbit Button/Card/Badge/Input, theme, cn được chia sẻ qua package `ui`; không sao chép bốn template. Platform DTO v1 ở `packages/platform-contracts`, transport session/CSRF ở `frappe-client`; authority backend ở `shd_platform`. `shd-contracts` chỉ thêm khi có caller P3. |
| Release | Tuple `frappe, erpnext, smart_helpdesk, shd_platform, executor protocol, policy schema, asset digests`. P2 là shared-source local runtime, có source fingerprints; chưa phải immutable image hay rolling upgrade. Build hiện tại xóa output cũ: đóng/reload Console khi rebuild; giữ assets nhiều generation và compatibility window là gate P7. Mỗi PR ghi dependency, compatibility, migration và evidence. |

Ưu tiên thêm package khi có caller thực tế. Không di chuyển đồng loạt app hoặc các docs nghiệp vụ để đạt layout. [Roadmap](implementation-roadmap.md) · [CI/CD](deployment-and-recovery.md#cicd-và-phát-hành)
