# P7 — Experimental Evaluation & Final Acceptance

Status: Active | Scope: final local SaaS MVP evaluation | Updated: 2026-12-10

[D20](../decisions.md) thay roadmap: tám phase P0–P7; đây là phase cuối. Production deployment, cloud, production CI/CD, HA, advanced monitoring và DR chuyên sâu là Future Work, không là prerequisite hoặc acceptance gate. Infrastructure hiện có được giữ nguyên. Model thật **NOT RUN theo chỉ dẫn người dùng**, không gọi dịch vụ trả phí hoặc thay quality evidence bằng stub.

Protocol phải được freeze trước measurement: [protocol](protocol.md), [machine-readable definition](../../../scripts/tests/saas/p7_protocol.json). Raw/results/manifests nằm tại `../ERP.SmartHelpDesk-artifacts/p7/`; source baseline2.844files được capture trước thay đổi. P0–P6 historical assertions không tự trở thành fresh PASS; evidence audit phân biệt verified-at-the-time, current native/HTTP và browser/live gates chưa đạt.

Fresh native regression23/23 nhóm PASS; security27, AI retrieval/ACL22 và AI governance/recovery44 checks PASS. Load/noisy28.271requests không có HTTP error/foreign canary. Integrated browser121steps giữ raw113PASS/8FAIL cùng review/follow-up, không sửa thành toàn PASS. Model thật vẫn NOT RUN. Không reset/drop site, xóa history hoặc commit/push/merge.

| Tài liệu | Nội dung |
|---|---|
| [Protocol](protocol.md) | Problem statement, RQ/hypotheses, preregistration, comparisons and amendments |
| [Environment/reproduction](environment-and-reproducibility.md) | Actual versions, datasets/workloads, fingerprints, safe execution and raw root |
| [Benchmark results](benchmark-results.md) | Isolation/security, provisioning, scaling/noisy neighbor and retrieval/Agent results |
| [Frontend evaluation](frontend-evaluation.md) | React/native measurements, responsive/theme/offline/keyboard QA and chart |
| [Business regression](../final-delivery/module-coverage.md) | M01–M10 mapping, role/command/screen/test results and RQ7 reliability |
| [Integrated browser journey](browser-journey.md) | Actual tenant/document IDs, snapshots, oracle corrections and recovery |
| [Discussion](discussion.md) | Negative findings, threats to validity, sample limits and interpretation |
| [Acceptance/closeout](acceptance.md) | Required final verdicts, P0–P7 matrix and raw result counts |
| [Evidence index](evidence.json) | Run/hash lookup and final checks; filtered reviewer package reference |
| [Final delivery](../final-delivery/README.md) | Executive overview, implemented system, local operation/demo and known issues |
