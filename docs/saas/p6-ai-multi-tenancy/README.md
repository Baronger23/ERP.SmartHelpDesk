# P6 — AI Multi-tenancy & Resource Governance

Status: Active | Scope: implementation và kiểm chứng local synthetic | Updated: 2026-12-10

Nâng cấp Agent/RAG hiện có theo [D19](../decisions.md), giữ một sản phẩm đầy đủ M01–M10 và approval-based onboarding P5. Đã triển khai boundary provider/usage, native isolation và React AI dùng Orbit. Tại handover P6, browser BLOCKED bởi MCP; raw gates đó được giữ. P7 đã thực hiện [fresh AI/native/browser verification](../p7-experimental-evaluation/acceptance.md), gồm AI UI nguồn/usage trên provider stub. Model thật vẫn NOT RUN; không claim AI production/model quality.

| Nguồn chuẩn của P6 | Nội dung |
|---|---|
| [Architecture](architecture.md) | Hiện trạng, data-flow, threat model, namespace inventory, thay đổi source |
| [Retrieval](retrieval.md) | Ingest/build/publication/rebuild/rollback/retirement và thu hồi quyền |
| [Governance](governance.md) | Tools, approval binding, admission, resource reservation/metering |
| [Evaluation](evaluation.md) | Dataset/metrics/reviewer protocol, ba lớp kiểm thử, provider verification |
| [UI integration](ui-integration.md) | Native auth/API, Orbit Assistant/Knowledge/Usage, historical browser blocker và P7 follow-up |
| [Acceptance và regression](acceptance.md) | Bằng chứng theo gate, lỗi lịch sử và test còn thiếu |
| [Closeout](closeout.md) | Verdict, giới hạn, migration, vận hành và rollback |
| [Evidence index](evidence.json) | Run IDs, counts/hashes và vị trí raw ngoài Git |

Baseline trước P6: branch `saas`, HEAD `ba8bc7cad93471320565b645a9b10977f0b38d79`, working tree đã có P3–P5. Không commit/push/merge. Hash 2.821 file trước P6 lưu tại `../ERP.SmartHelpDesk-artifacts/p6/baseline.json`; [quy ước evidence](../../evidence/README.md#giữ-repo-gọn) tiếp tục áp dụng. Không chuyển raw screenshots/logs/manifests lớn vào source.

D20 scope update: phase kế tiếp là P7 Experimental Evaluation & Final Acceptance, phase cuối. Model thật giữ NOT RUN theo người dùng, không chặn local MVP; production/cloud/HA/advanced DR là Future Work. Raw P6 evidence và các kết quả chưa chạy không thay đổi.
