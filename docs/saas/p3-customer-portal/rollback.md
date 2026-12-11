# P3 operations and rollback

Status: Reference | Scope: owned local runtime | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Runtime: `/home/viettrung1404/.local/share/shd-platform/dec09a`. [P2 operations](../p2-control-plane/operations.md) remains authoritative for pool start/stop/credentials. From repo root use `npm ci`, `npm run typecheck`, `npm test`, `npm run build`. Portal assets are ignored generated output; build before serving, and refresh tabs after a build because old asset generations are not retained locally. Do not rebuild during a recorded business journey.

```powershell
wsl -d Ubuntu -u root -- /usr/bin/python3 /mnt/d/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk/infra/deploy/platform_local.py start --run-id dec09a --runtime /home/viettrung1404/.local/share/shd-platform/dec09a
```

Open `/portal/` on either Active P3 host. Synthetic credentials/fixture ownership are in `operator/p3-fixtures.json`, operator-only. A private browser-test copy is under `C:\Users\ACER\.codex\tmp\shd-p3\fixtures-private.json`; do not copy values to reports/screenshots. CP credentials remain in their separate P2 export.

Rollback the customer entry by setting `shd_react_portal=0` through the owned operator/configuration path, invalidating native app_hooks/routing cache and gracefully reloading the owned Data web worker. Existing Role IDs, grants, authorities, command receipts, databases and files are retained. Native customer landing returns to `/shd_portal`. The local `portal_operator.py flag` action is restricted to the two owned seeded P3 sites; it is not a product API or a production deployment mechanism.

Before cutover/rollback, resolve pending ambiguous mutations with the original actor and key. The additive `command_outcome` reader stays available with the UI flag off and rechecks access; Unknown is not proof of cancellation. Do not re-enter an unresolved React intent in legacy with a new key. Preserve opaque metadata/private audit references until outcome is known. The current bundle retains unresolved keys by hashed actor across logout/account switches; signing out clears business data, not unresolved receipt metadata. Legacy command handling itself is unchanged.

There is no domain schema migration to reverse. To roll back a bundle, serve its complete matching manifest/assets and refresh; to roll back code, keep additive receipt/read compatibility while pending work is resolved. Do not mix hashed assets from different builds or deploy older schema assumptions over data. Production backup, immutable artifact promotion and DR remain P7 work.

For synthetic flag operation, pass JSON stdin to WSL `portal_operator.py flag --runtime <owned-root>` with `{"tenant":"alpha","enabled":false}` (or beta); true restores React. Contract004 verifies legacy/react native landing plus the flag-off receipt reader. Pending/unpublished profile canaries intentionally remain as retained provisioning evidence. Revokable personas intentionally retain revoked grants/authorities; use the primary approver/viewer/other personas for demos, not those historical negative-test accounts.

Local ingress buffering fix uses private executor-owned0700 `registry/nginx-temp/client` and `proxy`, with8MiB body maximum unchanged. Apply canonical `initialize` under executor identity, validate Nginx before reload, retain last config for failure recovery; do not manually edit signed route generations. Reverting the buffering directives alone reintroduces large-body500 and is not a functional business rollback. Never delete tenant files/DBs or reset setup to roll back the UI.
