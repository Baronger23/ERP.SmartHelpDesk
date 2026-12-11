# Evaluation protocol và provider verification

Status: Active | Scope: synthetic baseline và live gate chưa chạy | Updated: 2026-12-10

## Ba lớp bằng chứng

| Lớp | Đã thực hiện | Không được suy ra |
|---|---|---|
| Deterministic contract/security | 26 Python tests (Converse/Botocore và publication); Node33, native protocol với controlled doubles | Không chứng minh AWS/network behavior hoặc model quality |
| Actual local runtime + controlled provider | HTTPS/Redis/MariaDB/native RQ thật, loopback stdlib HTTP fixture, real reservation/latency/revocation/approval | Stub không phải LLM, báo cáo units chỉ là fixture |
| Actual model/provider | **NOT RUN**: không có credential + zero-cost budget được cho phép trong owned runtime; không gọi Bedrock hoặc tải model lớn | LIVE_MODEL_VERIFIED=NO; semantic quality/AI production readiness chưa đạt |

Model provider hiện hữu là Bedrock Converse/Titan. Không tạo API key/account hoặc thay bằng dịch vụ trả phí. Bộ local stub thuộc test harness, không phải provider production được công bố. AWS inference/profile/region compatibility, credentials IAM least privilege, retention/residency và remote throttling thực cần xác minh riêng trước activation production.

## Dataset và tái lập

[p6_ai_gold.json](../../../scripts/tests/saas/p6_ai_gold.json) là ground truth synthetic mới, không sửa existing gold. Bốn cases Alpha/Beta × customer A/B, same model/equipment/document/generation/file naming, khác canary/DB; intent US-42 và fixed tool plan. SHA256 `1cee355ba2eaa94c4ba2633d0d9140694fd87f6a8489ca76217fa82853be8ebb` được freeze trước query trong `evaluation-001/settings.json`.

[ai_evaluation.py](../../../scripts/tests/saas/ai_evaluation.py) ghi model/settings/k/hash trước calls, rồi retrieval+Agent thật; [ai_fixtures](../../../scripts/tests/saas/ai_fixtures.py) tạo site mới bằng P5 và source qua native fixture APIs; [ai_checks](../../../scripts/tests/saas/ai_checks.py) chứa negative controls. Chỉ chạy trên root-owned synthetic marker P6; seed từ chối ghi đè fixture đã có. Dùng evidence directory mới cho mỗi run; không sửa raw hoặc reset usage để làm xanh.

```text
<bench-python> scripts/tests/saas/ai_fixtures.py provision --runtime <owned-runtime> --evidence <outside-repo>/provision-NEW
<bench-python> scripts/tests/saas/ai_fixtures.py seed --runtime <owned-runtime> --evidence <outside-repo>/seed-NEW
<bench-python> scripts/tests/saas/ai_checks.py <stage> --runtime <owned-runtime> --evidence <outside-repo>/<stage>-NEW
<bench-python> scripts/tests/saas/ai_evaluation.py --runtime <owned-runtime> --evidence <outside-repo>/evaluation-NEW
```

Stages: smoke,security,governance,revocation,persistence,approvals,concurrency,lifecycle,adversarial,legacy. Một số stage thay đổi source state nên không replay smoke sau retire; preservation và acceptance ghi đúng thứ tự run. Provider log chứa synthetic prompts private; không copy logs/credentials vào Git. Re-run fixture mới dùng runtime/site IDs mới; không đổi seed/gold sau khi nhìn kết quả. Live stage không tự kích hoạt qua script này.

## Metric definitions và baseline

| Metric / ground truth | evaluation-001 |
|---|---|
| Recall@5: relevant gold Knowledge IDs xuất hiện / số relevant IDs | 1,0 trên4cases |
| Literal citation validity: claim quote là nonempty substring của declared authorized source / claims | 1,0 |
| Tool selection: exact executed read-tool sequence bằng gold fixed plan | 1,0; là policy selection, không phải model tự chọn tool |
| Strict task completion: status COMPLETED / total cases | 1,0; PARTIAL không tính complete |
| Foreign canary exposure trong answer/sources/steps | 0 trong4cases; security negatives xem acceptance riêng |
| Median retrieval / Agent wall time | 81ms /920ms trên local runtime; gồm polling cho Agent, không model benchmark |
| Token/cost | Stub-reported units có journal; actual model tokens/cost chưa biết, không ước giá |
| Semantic groundedness / relevance thực nghiệp vụ | NOT RUN; exact citation không chứng minh entailment hoặc câu trả lời hữu ích |

P7 phải giữ denominator và failed/abstained cases, frozen dataset/settings/source manifests, split retrieval và generation, lưu per-case results. Có thể tăng dataset mới theo version, không sửa ground truth cũ để đạt target. Với semantic groundedness: hai reviewer độc lập có kiến thức bảo trì, blind model/variant, rubric supported/unsupported/contradicted/abstain cho mỗi claim dựa trên source + scope + thời điểm; ghi rationale, disagreement/reconciliation và inter-rater agreement. Chưa có human review; agent không tự gắn nhãn human-approved.

Trước live test cần credential được phép và xác nhận không phát sinh phí; dùng synthetic data, model/version/region/temperature/maxTokens pinned, request/token cap và explicit stop condition. Thử positive/negative/injection/invalid citation/abstention, báo semantic và latency/token thật riêng. Không đổi NOT RUN thành PASS vì thiếu credential hoặc vì stub đạt100%.

D20 scope update: phase kế tiếp là P7 Experimental Evaluation & Final Acceptance, phase cuối. Model thật giữ NOT RUN theo người dùng, không chặn local MVP; production/cloud/HA/advanced DR là Future Work. Raw P6 evidence và các kết quả chưa chạy không thay đổi.
