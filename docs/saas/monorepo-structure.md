# Cấu trúc monorepo hiện hành và phần mở rộng mục tiêu

Status: Active | Scope: layout P2–P5 thực thi và phần mở rộng tương lai | Updated: 2026-12-10

P2 dùng **npm workspaces**, một `package-lock.json` ở root, Node `>=22.14 <25`. Đã có bốn frontend Console/Customer/Operations/Technician và năm packages frappe-client/platform-contracts/shd-contracts/ui/erp-workspace. Orbit tham khảo giữ nguyên tại `docs/ui-reference/orbit-v1.0.0/`, attribution/fingerprint trong packages/ui. P5 mở rộng app/worker/Console hiện có, không thêm module/DocType trùng lặp. Tree phân biệt source hiện có với dòng future-only; immutable images/production promotion là Deferred Future Work.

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
  erp-workspace/                     Operations/Technician shared workspace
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

`deploy/`, `docker/` và script Bench dev hiện có tiếp tục phục vụ người dùng local. P2 có coordinator `infra/deploy/platform_local.py`, executor native và bridge trong `apps/smart_helpdesk/smart_helpdesk/platform_bridge/`. Config, DB, credentials, TLS và process state của pool ở ngoài repo dưới `~/.local/share/shd-platform/<run-id>`. Console build vào `apps/shd_platform/shd_platform/public/console/`, bị Git ignore; release phải build trước khi start. Vault, immutable images và promotion production thuộc Future Work.

P1 đã thêm static ingress template, registry example và runners tại `scripts/tests/saas/`, với runtime nằm ngoài repository. [Pack P0/P1](p1-multi-tenancy/README.md) ghi layout thực thi và phần đã kiểm.

| Boundary | Quy tắc build/dependency |
|---|---|
| Data Plane | Frappe/ERPNext ghim + `smart_helpdesk` và Data Plane browser manifests; module bridge chỉ phụ thuộc interface platform v1 qua network. Hooks/handlers và schema domain ở app hiện tại. Không import app platform tại runtime tenant. |
| Control Plane | Frappe + `shd_platform` + SaaS Console. Quản lý tenant metadata, provider clients và typed jobs. Không import handlers tenant hoặc mở kết nối tenant DB từ web. |
| Executor | Service/binary đóng gói riêng, gọi thao tác Bench và resource provider giới hạn. Nhận release manifest signed, không build từ request. Có test riêng với fake provider và isolated pool thật. |
| Frontend workspace | npm với single lockfile; `npm ci`, `npm run typecheck`, `npm run build`. Orbit Button/Card/Badge/Input, theme, cn được chia sẻ qua package `ui`; không sao chép bốn template. Platform DTO v1 ở `packages/platform-contracts`, transport session/CSRF ở `frappe-client`; authority backend ở `shd_platform`. `shd-contracts` có callers P3/P4 hiện tại. |
| Release | Tuple `frappe, erpnext, smart_helpdesk, shd_platform, executor protocol, policy schema, asset digests`. P2 là shared-source local runtime, có source fingerprints; chưa phải immutable image hay rolling upgrade. Local Vite build hiện giữ hashed assets cũ (`emptyOutDir:false`); atomic promotion/retention production là Future Work, không gate local MVP. Mỗi PR ghi dependency, compatibility, migration và evidence. |

Ưu tiên thêm package khi có caller thực tế. Không di chuyển đồng loạt app hoặc các docs nghiệp vụ để đạt layout. [Roadmap](implementation-roadmap.md) · [CI/CD](deployment-and-recovery.md#cicd-và-phát-hành)

## P3 build và ownership

Customer Portal là workspace độc lập, tái sử dụng Orbit component/theme và tenant export riêng; không import Console/auth Platform. `npm run typecheck`, `npm test`, `npm run build` tại root kiểm/build cả frontend đang triển khai. Generated Portal nằm ở `apps/smart_helpdesk/smart_helpdesk/public/portal/` và bị ignore; root lockfile pin dependency. Hashed assets và manifest phải cùng release. P4 đã giữ old hashed assets trong local build để tab cũ còn dùng được; atomic fleet promotion/retention/GC production vẫn thuộc Future Work. [P3 architecture](p3-customer-portal/architecture.md), [P4 acceptance](p4-operations-technician/acceptance.md).

## P4 source hiện tại

Canonical operations-dashboard và technician-app cùng tiêu thụ packages/erp-workspace. Shared client thêm staff adapter và trích intent/format byte-identical từ Portal, file P3 re-export để giữ imports. shd-contracts thêm staff và pinned legacy UI metadata; native handlers không refactor. Hai bundles xuất public/ops và public/tech, ignored như Portal/Console. [P4 architecture](p4-operations-technician/architecture.md) mô tả source; [acceptance](p4-operations-technician/acceptance.md) ghi các gate đã kiểm chứng local và giới hạn chưa kiểm production.

## P5 source hiện tại

Extend service/schema/jobs/api trong shd_platform, ba executor files và Console Register/Tenants/Detail. Hai existing generated DocType JSON được mở rộng, không app mới. Test drivers onboarding_*.py và pack [enterprise onboarding](p5-enterprise-onboarding/README.md) giữ source/evidence mapping. Không billing/payment package, provider webhook hoặc commercial renewal; M07 nằm nguyên trong Data Plane.

## Final evaluation theo D20

Tám phase chính thức P0–P7; P7 là [Experimental Evaluation & Final Acceptance](p7-experimental-evaluation/README.md). Production cloud/HA/CI-CD/advanced monitoring/DR là Deferred Future Work, không prerequisite local MVP. Model thật NOT RUN theo người dùng. [Final delivery](final-delivery/README.md) dẫn current source/acceptance; historical reports không thay fresh tests.
