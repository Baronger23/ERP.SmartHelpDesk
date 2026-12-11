# Discussion, validity and experimental limits

Status: Active | Scope: interpretation of local P7 measurements | Updated: 2026-12-10

The experiments support site/database isolation and preservation of native ERP invariants under the executed synthetic workflows. They also demonstrate shared-compute contention: adding three Alpha read clients noticeably slows Beta while disclosing no canaries. That result motivates future scheduling/resource isolation; it does not invalidate the observed data boundary or establish production capacity.

Automation reduces the defined operator procedure from three CLI actions to applicant/review actions, but technical elapsed time is longer in this small comparison. Automatic ownership/binding/install/health/account-setup/admission adds work that the manual comparator does not perform identically. The one failed manual site recovered successfully; treating its recovery time as another clean-create sample would bias the comparison. The report explicitly keeps n=1 fresh manual and n=1 recovery.

React completes the measured list task and integrated workflow, with a modestly lower FCP but longer observed task readiness than legacy in three repeats. Different bootstraps, pages and feature composition prevent attributing the difference solely to the framework. Orbit/theme/responsive checks establish the tested layout behavior, not human preference or complete accessibility compliance.

Frozen retrieval cases show correct source rank, literal citations and tool sequence through actual DB/RQ/HTTP-stub orchestration. Four synthetic labels, repeated three times, do not demonstrate broad semantic retrieval/model quality. Production model tokens, price and answer utility remain unknown. Real-model NOT RUN is an explicit accepted scope constraint; the stub is never substituted for live inference evidence.

## Threats to validity

| Threat | Observed control / remaining limitation |
|---|---|
| Internal | Protocol/seed/data/source/bundle hashes captured; randomized cell order and warm-ups. Same WSL CPU, MariaDB/Redis and ambient processes remain shared; no hardware isolation. Manual/automated workflows and legacy/React pages differ. |
| Construct | Canary/ACL tests cover selected routes/roles/identifiers, not every possible disclosure. MCP ready includes observation delay. Literal citation validity is not semantic groundedness. Procedure count is not a timed human study. |
| Statistical | Three temporal repeats and small fixtures are correlated; descriptive means, medians, sample SD and percentiles only. p99 requires≥1,000 requests/cell; no p99 for3/12 samples, inferential CI or significance claims. |
| External | Local synthetic hosts, single guest, small datasets, warm reads,≤4clients/2active benchmark tenants. No WAN/cold-cache/mobile-device CPU/write-heavy capacity/public cloud/HA extrapolation. |
| Researcher | Agent selected protocol, wrote tests, implemented earlier phases and reviewed results. Same-snapshot oracle review is disclosed; no independent human/external approval, novelty or unbiased survey claim. |
| Evidence | Old P5 targets had Network/Page attachment timeout; fresh background P7 target works. First manual failure lacks detailed stderr; initial frontend API counter missed root RPC; offline test sequencing failed. Initial derived noisy-neighbor figure used a wrong condition label; it remains in `analysis-initial`, final figure uses corrected mapping and validates both groups. Original failures and instrument amendments remain. |

## Failure interpretation and completion

Research completion does not require every proposed treatment to outperform its comparator, or every exploratory harness assertion to pass. Product signoff separately requires implemented workflow boundaries, representative native regression, frozen integrated browser journey, no unresolved observed data/ledger breach, and candid remaining QA limits. [Acceptance](acceptance.md) separates these from live-model/public-production states. Native stock/accounting workflow was not rewritten to improve a benchmark, and production schema was not altered.

![Bounded local scaling, noisy-neighbor, provisioning and retrieval observations](evaluation.png)

Both scientific figures state units/sample conditions/data sources. Standalone PNG/SVG and raw JSON/CSV are in the filtered review package. Detailed product/operational limits and deferred work have one maintained home: [final limitations and Future Work](../final-delivery/limitations-and-future-work.md).
