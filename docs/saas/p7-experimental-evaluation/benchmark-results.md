# Isolation, provisioning, scaling, contention and retrieval

Status: Active | Scope: measured P7 RQ1–RQ4 and RQ6 | Updated: 2026-12-10

Raw source root and versions: [environment/reproduction](environment-and-reproducibility.md). Each named run contains results and source manifests; `analysis/summary.json` hashes all measurement inputs, `load.csv` and `noisy.csv` expose per-cell statistics. Results below are descriptive local observations, not production guarantees or a new algorithm claim.

## Isolation and security — RQ1

`security-002`: **27/27 PASS**. Positive controls precede negatives: Customer A reads own request/file; Customer B reads its own file. Other-customer request/file access, staff API by customer, foreign tenant SID, Host/SNI mismatch, forged site header, missing CSRF and cross-database SQL are checked against actual HTTPS/MariaDB. Missing CSRF returns HTTP400/CSRFTokenError on the pinned Frappe build; the initial harness expected403, so `security-001` FAIL remains and was corrected against `frappe/auth.py` before the successful run. No security check was disabled.

Same logical Redis cache key/lock and same RQ job identity are independently usable in the two native site namespaces. Actual RQ execution preserves site context. Native SQL user succeeds on its own DB and fails reading the peer DB (1044/1142). This is concrete boundary coverage, not exhaustive penetration testing or proof of absence of every leak. Private file same-name canaries and customer-scope checks supplement site/database isolation.

## Provisioning — RQ2

| Sample / condition | Technical time, s | Registration, ms | Measured review wait, s | Total, s |
|---|---:|---:|---:|---:|
| Alpha automated | 109.025 | 47 | 2.000 | 111.072 |
| Beta automated | 103.879 | 28 | 2.005 | 105.912 |
| Fresh manual native CLI | 73.237 | — | — | — |
| Recovery of partially created manual site | 35.418 | — | — | — |

Auto n=2 mean106.452s; full manual n=1, recovery n=1 is **not** a second full manual sample. Two earlier manual attempts failed: the first created Frappe/ERPNext but stopped installing SHD, and a recovery attempt identified Main Bench Redis unavailability. Initial detailed stderr was not retained; its precise historical cause is not proven. `manual-002` diagnostics establish Redis was unavailable in that attempt. The harness then started only missing configured Main Bench Redis endpoints and resumed the owned partial site, without dropping it. Failures remain in `manual-001`, `manual-002`; `manual-003` records recovery and the separate fresh success.

The scripted procedure has two CP actions (submit/review) versus three native CLI procedure actions (create/install, bootstrap, health). This is a modeled procedure count, not an observed human usability/error-rate study. Automated elapsed time is longer in these observations. The procedures differ in allocator, OS identity, ingress, activation and account-setup work; n is too small and conditions too different for a causal speed comparison. Approval wait is explicit simulated 2s, not real organizational review time.

`onboarding-001` also verifies rejected request has no binding/site, duplicate registration returns the same tenant, duplicate approval returns the same operation, and automatic Active has no `valid_until` cutoff or manual activation/payment. The separate browser demo is not a third latency sample.

## Scaling and noisy neighbor — RQ3/RQ4

`load-001`: 18cells, 3×12s per condition, **21,427 requests, zero HTTP errors and zero foreign canary disclosures**. All read-load postconditions preserve Request/WO counts and exact Bin values. Warm reads use total 1/2/4 closed-loop clients against 1/2 active test tenants in the existing shared pool. Requests are correlated across connections/repeats; averaging the three cell p95s is not the pooled p95.

| Active tenants | Total clients | Mean completed-in-window successes/s | Mean per-cell p95, ms |
|---:|---:|---:|---:|
| 1 | 1 | 96.92 | 19.08 |
| 1 | 2 | 101.64 | 31.59 |
| 1 | 4 | 103.33 | 56.25 |
| 2 | 1 | 94.53 | 19.54 |
| 2 | 2 | 95.86 | 34.04 |
| 2 | 4 | 101.75 | 57.92 |

Throughput flattens while latency rises, consistent with contention in this bounded configuration. All cells have at least1,000 successful samples, so raw per-cell p99 is reported; this does not make temporal observations independent. Decoded response bytes are not network wire bytes. Raw records include start/end/latency/status and monitor samples. `analysis` separates offered starts/window, completed successes/window and successful drain-throughput, preventing tail requests from artificially increasing the in-window completion rate.

`noisy-001`: six cells, **6,844 total requests**, zero HTTP errors/disclosures, unchanged business invariants. Victim Beta has one client in both conditions; treatment adds three Alpha clients. Beta baseline p95s are19.14–20.25ms and throughput89.75–94.42/s. With Alpha load, Beta p95 is56.32–59.56ms and throughput24.42–24.67/s. Isolation of data does not imply isolation of shared compute. No dedicated per-tenant CPU/IO quota was introduced for this experiment; that remains future work.

Global guest CPU/RAM/DB connections/Redis queue depth are sampled about once/second. Minimum observed available RAM during load was593.35MiB. These samples are not per-tenant usage attribution, billing metering, a sustained capacity/SLO test or a write-heavy ERP benchmark. Initial deployed count is18 Data Sites, while the table's1/2 count refers to active test tenants only.

## Retrieval and Agent controls — RQ6

`ai-001`: original four P6gold cases × three repeats, both counterbalanced conditions, **12/12 completed**, Recall@5=1.0, MRR=1.0, literal citation validity12/12, zero foreign/customer canaries. All recorded tool sequences match the fixed allowlist. Aggregate and fresh negative controls: **22/22 checks PASS** (3aggregate +19security). Actual tenant DB, scoped retrieval, native RQ and authenticated HTTP stub are exercised.

Retrieval-only latency mean63.72ms, median61.41ms, sample SD9.85ms, p95=78.80ms. Full fixed-tool/stub path mean1,002.48ms, median670.92ms, sample SD745.54ms, p95=2,442.67ms. Twelve cases are insufficient for a meaningful p99. The paths perform different work; elapsed difference measures tool/queue/transport overhead, not model reasoning or retrieval superiority.

Gold is tiny, synthetic and incomplete for exhaustive relevance labeling. Precision/nDCG are not assessed. Citation exactness does not prove semantic truth, answer usefulness or resistance to every injection. Stub usage units are synthetic, real model tokens/cost are unknown. **LIVE_AI_VERIFIED=NOT RUN** because no actual-model credential was provided, as explicitly instructed by the user. This is separate from local isolation/governance acceptance and is not replaced by mocked evidence.
