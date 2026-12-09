# Cấu trúc monorepo mục tiêu

Status: Active | Scope: layout và ownership đề xuất | Updated: 2026-12-09

```text
apps/
  smart_helpdesk/                    Frappe app hiện tại, M01–M10 và AI
    smart_helpdesk/
      platform_bridge/              policy receiver, usage outbox, health
      www/                           server-rendered shell, legacy routes
  shd_platform/                      Frappe app mới, chỉ cài ở Control Plane
    shd_platform/
      api/v1.py
      provisioning/
      subscriptions/
      metering/
      billing/
      shd_platform/doctype/
frontends/
  customer-portal/
  operations-dashboard/
  technician-app/
  saas-console/
packages/
  frappe-client/                     same-origin client/auth/error handling
  shd-contracts/                     typed existing projections and commands
  platform-contracts/                typed Platform API v1
  ui/                                accessible components and tokens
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
pnpm-workspace.yaml
pnpm-lock.yaml
```

Các đường dẫn mới là mục tiêu. `deploy/`, `docker/` và script Bench dev hiện có tiếp tục phục vụ người dùng local. `infra/` giữ artifacts triển khai production riêng với ví dụ staging. Config môi trường giữ public defaults và schema, secret trong vault theo environment profile. Bench folders, site snapshots, build dist và generated assets không source control.

P1 đã thêm static ingress template, registry example và runners tại `scripts/tests/saas/`, với runtime nằm ngoài repository. [Pack P0/P1](p1-multi-tenancy/README.md) ghi layout thực thi và phần đã kiểm.

| Boundary | Quy tắc build/dependency |
|---|---|
| Data Plane | Frappe/ERPNext ghim + `smart_helpdesk` và Data Plane browser manifests; module bridge chỉ phụ thuộc interface platform v1 qua network. Hooks/handlers và schema domain ở app hiện tại. Không import app platform tại runtime tenant. |
| Control Plane | Frappe + `shd_platform` + SaaS Console. Quản lý tenant metadata, provider clients và typed jobs. Không import handlers tenant hoặc mở kết nối tenant DB từ web. |
| Executor | Service/binary đóng gói riêng, gọi thao tác Bench và resource provider giới hạn. Nhận release manifest signed, không build từ request. Có test riêng với fake provider và isolated pool thật. |
| Frontend workspace | pnpm đề xuất với single lockfile, build từng app, UI package pin fonts/tokens và CSS per app. `shd-contracts` sinh từ schema/fixtures canonical, package types chỉ là build output. Platform contract v1 có schema canonical trong `shd_platform` hoặc docs contract của app, kiểm client-server parity. |
| Release | Tuple `frappe, erpnext, smart_helpdesk, shd_platform, executor protocol, policy schema, asset digests`. Các plane có thể rollout độc lập trong compatibility window đã test. Side-by-side assets và feature flags hỗ trợ old browser tabs. Mỗi PR ghi dependency, compatibility, migration và evidence. |

Ưu tiên thêm package khi có caller thực tế. Không di chuyển đồng loạt app hoặc các docs nghiệp vụ để đạt layout. [Roadmap](implementation-roadmap.md) · [CI/CD](deployment-and-recovery.md#cicd-và-phát-hành)
