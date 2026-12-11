# Vận hành và rollback P5

Status: Reference | Scope: owned local dec09a, production delivery chưa có | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

[Operations P2](../p2-control-plane/operations.md) là nguồn chuẩn topology/UID/allocator/start/stop, [P4 operations](../p4-operations-technician/operations.md) giữ nghiệp vụ/surfaces. Chỉ dùng runtime owned `/home/viettrung1404/.local/share/shd-platform/dec09a`, không setup/reset Bench đang dùng. Console: `https://platform.p2-dec09a.localhost:8444/console/`; URL enterprise lấy từ scoped get_tenant sau Active. Credentials không ở docs/Git, chỉ operator private fixture. Edge reuse task tabs, background, sequential login; không restart/foreground để né lỗi tool.

Đăng ký Approval yêu cầu CP identity SHD Tenant Owner được cấp như P2. Platform Admin xét contact, reason, slug rồi confirm/reject với revision/key. Monitor request review khác tenant lifecycle/job; Queued retry khác terminal Failed. Native child activate phải Succeeded và site Active mới cấp URL. Nếu Failed transient đã hết attempts, Admin retry cùng operation/receipts có audit; ManualReview cần inspect/reviewed adopt đúng existing hash/ownership protocol, không blind retry hoặc chỉnh DB status.

Account setup synthetic nằm executor private `broker/secrets/<binding>-account-setup.json` mode0600. Đọc bằng operator được ủy quyền, mở native URL trong task tab, không paste vào Console/audit/evidence. Không chụp password đã nhập, redacts key trong snapshot; hết hạn thì dùng native recovery policy có audit, không tự cấp API trả reset token. External SMTP chưa được cấu hình; không dùng local transport để public launch. Không in raw traceback/site_config/process args.

Migration P5 chỉ CP metadata, đã có [private pre-migration backup evidence](../../evidence/runs/2026-12-10-p5-migration-001/result.json). Root native migration/fixtures phải trả logs/locks/public/private về đúng runtime UID/group/mode theo policy hiện có trong finally; site_config và broker credentials vẫn sealed. Không chạy whole-runtime harden khi services đang sống.

Rollback reviewable, không purge:

1. Dừng nhận request Approval ở Console/edge được operator quản lý, giữ các tenant đang Active phục vụ; drain/fence provisioning worker và executor đúng P2. Chốt CP backup cùng allocator ledger, job/attempt/receipt/audit, registry và private delivery/keys trước đổi release.
2. Kiểm jobs đang provision/activate; dùng worker tương thích có thể hoàn tất/reconcile cả hai kinds và activation_policy. Không đưa worker cũ chưa hiểu Approval vào queue còn child intents; không sửa status/expiry hoặc xóa job để buộc green.
3. Rollback Console bundle/feature entry tương thích, giữ old hashed assets; legacy payload/manual activation vẫn dùng được. Với lỗi React riêng tenant, disable surface flag và dùng Desk/legacy sau kiểm quyền; không rollback transaction/ledger native.
4. Giữ additive schema, request reason/activation timestamps/history/resources và nullable open-ended policy. Không DROP columns, reset site, truncate history hoặc restore CP backup lên DB đã có dữ liệu mới mà chưa reconcile.
5. Nếu bad provision/manifest, quarantine đúng binding/route, inspect và recovery theo P2; archive chỉ disable/unpublish, retain DB/files. Trước resume, kiểm policy generation, native hooks/deep routes/session/job/scheduler, Company/Admin và file hashes.

Backup restore production/PITR/HA, external mail durability/resend, anonymous identity enrollment, secrets manager và fleet images thuộc P7 gates chưa chạy; [deployment proposal](../deployment-and-recovery.md) không phải lời cam kết đã deploy. AI vẫn disabled tới P6 admission/provider/security tests. Không có SaaS payment reconciliation hoặc commercial renewal dependency.
