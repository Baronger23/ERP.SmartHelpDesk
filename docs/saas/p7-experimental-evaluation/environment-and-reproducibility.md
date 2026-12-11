# Environment, datasets and reproducibility

Status: Active | Scope: actual P7 local runs | Updated: 2026-12-10

Raw root: sibling `ERP.SmartHelpDesk-artifacts/p7` next to this checkout, not `docs/evidence/runs`. Files are retained with original run IDs; private runner/debug logs are excluded from public review. A filtered archive and checksum index are produced at closeout. A Git HEAD alone does not identify this dirty working tree.

| Component | Observed condition |
|---|---|
| Git | Branch `saas`, HEAD `ba8bc7cad93471320565b645a9b10977f0b38d79`; baseline hashes cover 2,844 files; existing P3–P6 user work retained |
| Runtime | WSL Ubuntu; Main Bench `/home/viettrung1404/frappe-bench`; owned synthetic runtime `/home/viettrung1404/.local/share/shd-platform/dec09a` |
| CPU / RAM | 2 CPU; 2.35 GiB guest RAM, 2 GiB swap; shared with existing sites/processes |
| Python / DB | Python 3.14.10; MariaDB 10.11.14 |
| Frappe / ERPNext | Source SHAs `988e54f3c4c291e2077a83809663f123731abe76` / `4048fb70e14d1843956fcdabb7c3cca75a1cbcdd` |
| CP / Data ingress | `https://platform.p2-dec09a.localhost:8444/console/`; tenant HTTPS on 8445, suffix `p2-dec09a.localhost` |
| Browser | Existing Edge; one background P7 target, real MCP actions/network/DOM/screenshots; no foreground or extra window/profile |

Protocol v1 hash `434bdd081529016cfd2404bcf810ef0d9d356d581f73c132b4766778fd58cc56` precedes benchmarks. V2 `3f5ef2fa526967e13aa7b5be64af8754f588ea726166fa1da524fbf859c6c1ac` adds one separate functional browser tenant; benchmark thresholds/sample counts/gold unchanged. Frozen copies, source/bundle manifests and protocol locks accompany each run. The constructor's legacy `protocol: p7-local-v1` display field is not a substitute for the actual captured definition/hash.

Initial runtime had 16 Data Sites and 20 logical reservations; two fresh benchmark sites bring deployed Data Sites to 18 during load. Only 1 or 2 P7 tenants are active clients in measured cells; prior sites remain deployed/idle. Pool technical capacity was audited to 22, later 23 for one functional tenant, with physical ceiling 20. These are test-resource limits, not product tiers. Two manual sites use new `shd-test.p7-manual-*` names on Main Bench, outside the CP allocator. Fresh full regression uses a third distinct `shd-test.p7-final-*` site. No existing site/database was reset or deleted.

P7 alpha/beta fixtures: same profile/Company bootstrap, two synthetic Customer/Site/Equipment scopes, nine role accounts per tenant, twelve Customer A requests and native stock 3 PART + 1 SPARE; scoped private canary files. Native fixture creation uses existing acceptance commands and commits, not direct SQL business mutations. Passwords differ across sites and stay in runtime `operator/p7-fixtures.json`. Final browser tenant is separate from benchmark samples. Fixture dates are relative to setup time; exact IDs and source hashes are in raw runs.

AI dataset is unchanged `p6_ai_gold.json`, SHA256 `1cee355ba2eaa94c4ba2633d0d9140694fd87f6a8489ca76217fa82853be8ebb`: four case labels, two tenants/two customer scopes with colliding identifiers, three repeats. Repeats do not create twelve independent topics. Provider is explicitly authenticated local HTTP stub; no model credential or paid invocation.

## Reproduction without destroying data

Read [protocol](protocol.md) and the scripts before executing. Root is required only for the owned synthetic runtime broker/test contexts. Preconditions are verified ownership, live services, private local CA, available RAM ≥256 MiB, disk ≥2 GiB, and unused output directory. Never reuse a completed run ID or rerun a site-recreating runner on an existing site.

```text
# WSL, repo scripts/tests/saas on PYTHONPATH; paths are arguments, not credentials
env/bin/python <repo>/scripts/tests/saas/p7_fixtures.py onboarding --runtime <owned-runtime> --evidence <new-output>
env/bin/python <repo>/scripts/tests/saas/p7_fixtures.py seed --runtime <owned-runtime> --evidence <new-output>
env/bin/python <repo>/scripts/tests/saas/p7_workloads.py security --runtime <owned-runtime> --evidence <new-output>
env/bin/python <repo>/scripts/tests/saas/p7_workloads.py load --runtime <owned-runtime> --evidence <new-output>
env/bin/python <repo>/scripts/tests/saas/p7_workloads.py noisy --runtime <owned-runtime> --evidence <new-output>
env/bin/python <repo>/scripts/tests/saas/p7_ai.py --runtime <owned-runtime> --evidence <new-output>
# Windows Python with matplotlib, on a copied raw root without analysis/ yet
python scripts/tests/saas/p7_analyze.py --root <copied-raw-root>
```

Setup guards intentionally refuse overwriting existing P7/manual samples; independent reproduction requires a separate owned runtime/state/new output, not deleting these resources. `p7_browser.py` is an MCP evidence adapter requiring the private task bridge; it does not autonomously repeat the complete integrated journey. Tool events, snapshots, source IDs and step explanations document the executed actions. Do not claim a one-command browser replay exists.

Native full regression: inspect `scripts/tests/run_bench_checks.py`, choose a verified unused `shd-test.*` site and port, then use `--delivery --output <new-output>/business_validation.json`; the runner builds assets and may drop an existing test name. It was run before the business browser journey. Read DB credentials from `~/.dbpass`; never put them in evidence or CLI snippets. Original private process/debug logs may contain secrets and must not enter a reviewer archive.
