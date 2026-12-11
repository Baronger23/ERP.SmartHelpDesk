# Agent instructions — Smart HelpDesk

## Start here

- Read [docs/README.md](docs/README.md), then the
  [documentation rules](docs/governance/documentation.md).
- Use [product baseline](docs/product/baseline.md) for scope and
  [delivery tracker](docs/delivery/README.md) for current work. Load only the
  module, contract, decision and acceptance documents relevant to the task.
- For C01–C06, read [plan](docs/delivery/c01-c06/plan.md),
  [selected decisions](docs/decisions/c01-c06.md) and
  [acceptance](docs/delivery/c01-c06/acceptance.md). Do not ask the user to select
  these decisions again: the user delegated their selection to the agent.

## Work and maintain the baseline

- Inspect the actual Git diff and runtime before editing; preserve existing
  user work. Implement in `apps/smart_helpdesk`, not the ERPNext/Frappe core.
- Make routine decisions within the authorized scope, record reasons and
  alternatives in the decision register, and continue. Ask only when information
  essential to correctness is unavailable or the action exceeds authorization.
  Team ownership identifies integration/review responsibility, not an automatic
  requirement to stop local work and ask permission.
- Selected design, implemented code and verified runtime are separate facts.
  A decision does not mark a feature implemented; mocks do not prove native
  permissions, MariaDB concurrency, ledger correctness or browser acceptance.
- Keep one maintained source per topic. Update the canonical document in place;
  do not create another dated plan/report to restate current state. Old reports
  and redirect pages are historical references, not implementation instructions.
- Keep changes small: reuse existing code and docs, remove unused scaffolding,
  and publish only evidence needed by acceptance. Store intermediate screenshots,
  logs and repeated manifests outside Git; retain a verified archive reference.
- For browser regression, follow [browser testing](docs/governance/testing.md).
  Codex directly executes browser tests by default; use Muse only when the user
  requests it. Verify the actual browser/site connection before writing. Capture
  every test step with a screenshot and a plain-language business explanation,
  expected/actual results and source IDs for a later illustrated flow report.
  Preserve historical reports; do not replay completed cases to obtain missing images.
- When behavior changes, update its decision/contract, plan, acceptance mapping
  and delivery status in the same change as applicable. Record actual runs using
  the [evidence convention](docs/evidence/README.md). Never invent PASS evidence.
- Keep native stock/accounting documents, scope checks, approval bindings,
  transactions, idempotency and audit intact. Use synthetic data for acceptance;
  no credentials, tokens, DB passwords or real private data in Git.
- Use `codex/` task branches. Coordinate shared schema/hooks/security/migrations/
  runner changes through reviewable patches and compatibility notes. Do not
  claim another team member reviewed, accepted or merged changes without evidence.

## Required documentation check

Run `python scripts/docs/check_docs.py` after documentation changes. For product
changes, also run the task's appropriate checks and report limitations honestly.
Do not run site-recreating Bench checks against a live or shared development site.
