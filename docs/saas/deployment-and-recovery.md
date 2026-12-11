# Vận hành local, migration và Future Work

Status: Active | Scope: existing local runtime; production operations deferred | Updated: 2026-12-10

[D20](decisions.md) bỏ Production Deployment & Operations khỏi roadmap hiện tại. P7 là [Experimental Evaluation & Final Acceptance](p7-experimental-evaluation/README.md). Public cloud/Kubernetes, production CI/CD, HA, advanced monitoring và DR chuyên sâu không là prerequisite hoặc acceptance. Không xóa Docker/infrastructure/runtime/backup mechanisms đang có.

## Topology theo môi trường

Profile local thực thi là WSL Ubuntu/Bench, MariaDB, CP/Data Redis riêng, Control web và provisioning worker/executor UID giới hạn, Data web/realtime/native RQ/scheduler, signed registry và TLS ingress. Mỗi tenant có DB principal/config/files riêng. Runtime state/credentials ở `~/.local/share/shd-platform/<run-id>`, ngoài Git; source/app env/upstream được chia sẻ có kiểm. [P2 operations snapshot](p2-control-plane/operations.md), [final local guide](final-delivery/local-operation-and-demo.md).

Existing `deploy/`, `docker/`, `infra/ingress/`, `infra/deploy/` và provisioning executor tiếp tục dùng theo profile đã xác minh. Image/HA/fleet topology là thiết kế tương lai, không được gán implemented chỉ vì có thư mục/template. P7 dùng localhost synthetic resources, không mở public endpoint hoặc thay tenant người dùng.

## CI/CD và phát hành

Source workflows hiện có chạy docs/contracts/native/TypeScript/build/audit tùy pipeline; local execution được ghi riêng với remote CI chưa chạy. Root npm workspace single lockfile, production frontend bundles phục vụ local UI; thuật ngữ production build không có nghĩa cloud deployment. Giữ hashed assets cũ cho compatibility trong local build. [Bench CI](../../.github/workflows/bench-checks.yml), [platform checks](../../.github/workflows/platform-checks.yml).

Không xây production promotion, image signing, Kubernetes hoặc on-call trong P7. Mọi immutable image/fleet canary/HA/automated production rollout chuyển Future Work. Khi source thay trong một experiment/browser journey, giữ run cũ và bắt đầu run mới; không dùng source mismatch để claim frozen journey.

## Migration và cutover

Tồn tại existing install/sync/migrate và controlled site bootstrap/adopt. Giữ native transactions, approval bindings, idempotency, audit, encryption keys và profile tiền tệ. Chỉ apply migration lên synthetic site mới hoặc hạ tầng được owner ủy quyền; không dùng Bench test runner recreate shared/live site. [Runner](../../scripts/tests/run_bench_checks.py), [P6 additive usage table](p6-ai-multi-tenancy/closeout.md), [target architecture](target-architecture.md).

Cutover live ERP, fleet migration và production writer failover là Deferred Scope. Local rollback dùng scoped flags/config/release đang hỗ trợ, giữ DB/files/receipts, không xóa source hoặc dữ liệu để làm sạch tests.

## Backup và restore

Giữ native backup/restore và [drill hiện có](../../scripts/tests/check_restore.py). Synthetic smoke có thể đối chiếu DB/public/private sentinel/checksum; không đòi xây DR mới. Backup tenant cần DB/files/site encryption key và app versions nhất quán. CP cần allocator ownership ledger/procedure, bindings/jobs/audit/registry/signing keys; Redis không thay MariaDB source of truth. Credentials/backup chứa secrets phải ở private operator location, không final reviewer archive.

Nếu restore clone để thử, giữ ownership/tên mới, disabled outbound integrations/scheduler/AI, không overwrite site hiện hữu hoặc mở writer thứ hai. P7 optional smoke không đồng nghĩa PITR/HA/multi-region recovery đã được xác minh.

## Mục tiêu vận hành ban đầu cần đo

Các proposal99,9% availability/RPO/RTO/region failover trước D20 đã deferred, không là SLO local MVP hoặc yêu cầu đạt P7. P7 chỉ công bố measured latency/throughput/errors/resource/correctness dưới workload và số mẫu đã freeze; không cam kết public SLA, capacity hoặc DR vượt môi trường đã đo.

## Future Work — Deferred Scope

Public cloud/DNS/WAF/LB hardening, immutable images/promotions, workload identity/key rotation at scale, production telemetry/alerting, per-tenant resource scheduling, encrypted off-site retention/PITR, HA/multi-region và recovery drills sâu là hướng phát triển sau đồ án khi được yêu cầu mới. Existing safeguards vẫn giữ; không thêm một phase bắt buộc sau P7.
