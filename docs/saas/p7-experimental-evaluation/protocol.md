# Problem statement, research questions và protocol

Status: Active | Scope: preregistered local evaluation | Updated: 2026-12-10

Vấn đề: chuyển ERP bảo trì đơn doanh nghiệp thành SaaS có site/database riêng cần kiểm tra isolation, automated provisioning, nghiệp vụ native và giao diện, thay vì suy khả năng từ thiết kế hoặc mock. Mục tiêu là bằng chứng tái lập cho local MVP; không khẳng định scientific novelty hoặc thuật toán AI mới.

Authority tham số là [p7_protocol.json](../../../scripts/tests/saas/p7_protocol.json); SHA256 và source/bundle/environment freeze được ghi trước calls trong từng run ngoài Git. Không sửa protocol/gold để thuận kết quả. Nếu phát hiện lỗi runner/source, giữ rawFAIL, giải thích amendment và dùng run ID/hash mới; không gộp samples hai cấu hình như cùng treatment.

| RQ / hypothesis cần kiểm | Baseline và treatment | Metrics / oracle |
|---|---|---|
| RQ1: observed tenant/customer isolation | Named authorized actor versus foreign SID/scope/role/identifier | Successful positives, blocked negatives, unexpected disclosures, incorrect scope; zero leakage trong workload, không proof tuyệt đối |
| RQ2: automation giảm thao tác operator | Native manual new-site/install/bootstrap/health versus applicant→review→worker→health/activation | Technical wall time, measured approval delay riêng, procedure action count, retries/failures; same hardware/source/profile, Bench/allocator/ingress confounds được công khai |
| RQ3: thêm tenants/concurrency tạo contention | 1/2tenant × total concurrency1/2/4, warm reads, random cell order seed20261210 | Offered/completed/success throughput, latency distributions, errors/timeouts, CPU/RAM/connections/queue; không suy scale ngoài mức đo |
| RQ4: noisy Alpha làm tăng Beta latency | Steady Beta1client versus Alpha3clients + Beta1; random order,3repeats | Beta p50/p95/throughput/error deltas, global resource samples; không tắt security/admission hoặc giả per-tenant OS metrics |
| RQ5: React/native task performance | Equivalent task, same role/site/data/browser/viewport/cache | Timing/API bytes/steps/errors và completion; desktop/tablet/mobile, themes, keyboard/expiry/offline nếu browser hoạt động; không human preference claim |
| RQ6: retrieval/tool/approval đúng scope | Frozen P6gold, retrieval-only versus existing Agent + explicit HTTP stub | Recall@5/MRR, literal citations, fixed tool sequence, completion, unauthorized actions, latency/Stub usage; semantic model quality NOT RUN |
| RQ7: state invariants giữ khi lỗi/race | Sequential/duplicate/concurrent/native fault cases | Same receipt/one effect, stock bounds, current revision/assignment, ledger/audit, recovery và session revocation |

Preflight: WSL2CPU/2,35GiBRAM, shared owned runtime có16DataSites, pool20/20logical reservations; không load-test tenant người dùng. Local evaluation được phép tăng technical reservation cap tối thiểu22 để tạo tối đa2tenant P7 mới, physical Data sites vẫn≤20; không sửa schema/business/admission. Manual sites độc lập trên cùng Main Bench/WSL/MariaDB/source, tên mới `shd-test.p7-manual-*`, tối đa2; đây là confound so với pool executor và không được quảng bá causal time-saving.

Provision tuần tự, tối đa2samples/condition, timeout1200s; mỗi bước preflight available RAM≥256MiB và free disk≥2GiB. Nếu chạm ngưỡng hoặc xuất hiện disclosure/invariant failure, stop affected experiment, giữ data và tiếp tục nhánh độc lập. Không xóa resource để cưỡng đạt số mẫu. Existing pool cap thay đổi là setup metadata có audit rõ; không commercial tier.

Load cells:3repeats×12s,8warm-up requests/site; mix dashboard3/list2/detail2/equipment2/staff-record1; no-store HTTP và warm DB, không flush shared caches. Client timeouts12s, tổng concurrency≤4. Noisy-neighbor3repeats×2conditions×12s. Closed-loop offered throughput được báo cùng latency và errors; không gọi là open-loop arrival-rate capacity. p99 chỉ khi≥1000successful samples/cell; failure latency không bị loại khỏi error denominator.

AI dùng nguyên P6gold hash `1cee355ba2eaa94c4ba2633d0d9140694fd87f6a8489ca76217fa82853be8ebb`,4cases×3repeats; incomplete relevance labels không đủ Precision/nDCG nên không bịa scores. Agent comparison đo thêm fixed tools/stub transport, không đo suy luận LLM. Model thật giữ NOT RUN, không cần credential để tiếp tục phần khác.

Browser dùng đúng Edge hiện có/MCP, background, một task tab và sequential accounts; cần source/bundle start=end và screenshot mỗi bước theo governance. Transport fail thì browser metrics/journey BLOCKED, native/HTTP không thay UI. Không có survey participants; chỉ automated task/heuristic conclusions.

Phân tích descriptive mean/median/linear percentiles/standard deviation và per-repeat spread; n nhỏ và temporal correlation không đủ inferential CI/causal significance. Giữ kết quả âm/không tốt hơn baseline. Full local signoff đòi final integrated browser journey và relevant native gates; live AI/production cloud được báo riêng ngoài blocking scope.

## Preregistered amendment v2 trước integrated browser run

Sau workload v1, một fresh background P7 tab thao tác được, trong khi old P5 targets vẫn timeout. V2 bổ sung đúng một tenant functional-acceptance ngoài hai benchmark tenants (pool logical cap23, physical≤20); không thêm sample vào RQ2 và không đổi load cells, metric thresholds, gold hay model NOT RUN. V1 raw/protocol lock được giữ; v2 hash lưu trước UI mutation trong `protocol-v2.json`. Đây là mở khả năng thực thi journey, không thay oracle sau kết quả.
