# FP01 Customer Access Grant

Status: Active | Scope: Final Hardening supplementary local closeout | Updated: 2026-12-11

## Disposition

**SEC-01 CONFIRMED trên committed baseline; bản vá working tree đã được kiểm native
local. Daybreak scan BLOCKED do access, không có verdict scan của Daybreak.**
Không đóng finding trên dịch vụ hoặc tuyên bố final browser/security signoff.
Phạm vi là FP01 sau P7 theo yêu cầu người dùng, không thêm phase hoặc thay roadmap.
Finding đầu vào là mô tả SEC-01 trong yêu cầu; repo ban đầu chỉ có placeholder cho
external review, chưa có bản báo cáo reviewer gốc hoặc Daybreak finding ID.

| Mốc | Quan sát đã xác minh |
|---|---|
| Repository | `D:/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk` |
| Branch / HEAD | `codex/final-hardening` / `bdff6af56f3528e852bb32e8197f51abc4d5fcdb` |
| Working tree lúc vào | Dirty: đã sửa `security.py`, `hooks.py`; đã có `customer_access.py` và tài liệu Final Hardening chưa track, cùng demo/infra/docs khác |
| Đóng góp lượt review này | Thêm validation sớm vào `operations.register`, suite native và runner không recreate site; review/kiểm chứng phần hardening có sẵn; cập nhật tài liệu FP01 |
| Preservation | Entry patch/fingerprint ở artifact ngoài Git; không reset/stash/checkout/commit/push/merge, không chỉnh các thay đổi platform/frontend xuất hiện trong lúc review |

## Daybreak workflow và giới hạn dịch vụ

Đã đọc skill `defense-factory:codex-security-cloud` và gọi
`defense_factory_bootstrap`: `access=denied`, `isEligibleWorkspace=false`,
`localSecurityEnabled=false`, `githubConnected=null`, connector IDs null.
Null không chứng minh GitHub disconnected. Đã gọi `open_defense_factory`, trả
`data=null`; không có xác nhận giao diện setup đã hiển thị thành công.

Skill yêu cầu: “If access is denied or workflows are disabled, explain the returned
setup requirement and use the active app for setup, opening it if needed. Do not
continue with data tools.” Nguồn skill tại
`C:/Users/ACER/.codex/plugins/cache/openai-curated-remote/defense-factory/0.1.17/skills/codex-security-cloud/SKILL.md`.
Vì thế đã dừng các data/launch calls: không scan ID, không findings import/status
update, không upload repository, không cloud/paid fallback. Cần workspace có quyền
Daybreak và local security được bật để thực hiện scan sau này; không suy allowance
miễn phí từ trạng thái hiện có. Phần tiếp theo là review source và regression local
do Codex thực hiện, **không phải output scanner Daybreak**.

## Source references và root cause

| Nguồn thực tế | Vai trò trong kết luận |
|---|---|
| [AGENTS](../../../AGENTS.md), [documentation](../../governance/documentation.md), [DESIGN](../../../DESIGN.md) | Giữ core/upstream, phân biệt evidence/runtime; DESIGN là UI tokens, không phải authority cấp quyền |
| [M10 role matrix](../../design/modules/m10_quan_tri_va_kiem_soat.md), [P4 role matrix](../p4-operations-technician/role-feature-matrix.md) | Customer theo Customer/Site; manager theo đơn vị; internal multi-role được hỗ trợ |
| [SaaS security](../security.md), [P3 isolation](../p3-customer-portal/security-isolation.md), [P4 isolation](../p4-operations-technician/security-isolation.md) | Tenant/site database khác Company; native/session/CSRF và per-record ACL là server boundary |
| [operations.py](../../../apps/smart_helpdesk/smart_helpdesk/operations.py), `register`, khoảng dòng34–65 | Baseline miễn yêu cầu Customer cho mọi Access Grant; manager/Admin mới được issue, không phải customer self-service |
| [schema.py](../../../apps/smart_helpdesk/smart_helpdesk/schema.py), `COMMON`/`SHD Access Grant`; [DocType JSON](../../../apps/smart_helpdesk/smart_helpdesk/smart_helpdesk/doctype/shd_access_grant/shd_access_grant.json), [controller](../../../apps/smart_helpdesk/smart_helpdesk/smart_helpdesk/doctype/shd_access_grant/shd_access_grant.py) | Customer optional, controller ban đầu rỗng. Không thể đặt `reqd=1` toàn cục vì grant nhân viên có thể phủ Company |
| [security.py](../../../apps/smart_helpdesk/smart_helpdesk/security.py), `grants`32, `permits`60, `query_conditions`216, `guard_write`313 | Baseline dùng Customer rỗng làm wildcard khi so scope và sinh SQL, không phân loại principal; working tree bổ sung bộ lọc/validation chung |
| [customer_access.py](../../../apps/smart_helpdesk/smart_helpdesk/customer_access.py), `actor_policy`14, `grant_issue`23, `validate_grant`50, `validate_user`59, `audit`65 | Chính sách conditional của target user, kiểm Company/Customer/Site/Warehouse và grant legacy |
| [hooks.py](../../../apps/smart_helpdesk/smart_helpdesk/hooks.py), `doc_events`22, permission hooks51–61 | User validation + wildcard grant validation; SHD list/doc và native ERP dùng policy chung |
| [portal_queries.py](../../../apps/smart_helpdesk/smart_helpdesk/portal_queries.py), `_customer`/`list_requests`/`intake_catalog`/`get_request`; [portal_workspace.py](../../../apps/smart_helpdesk/smart_helpdesk/portal_workspace.py), `_visible`/`requests` | Role gate đơn thuần không giới hạn Customer; dữ liệu lấy bằng `get_list` và `read`/`permits` |
| [native_security.py](../../../apps/smart_helpdesk/smart_helpdesk/native_security.py), `has_permission`31, `_grant_sql`86, `query`111 | SHD-origin document bị giới hạn thêm; native roles vẫn phải cho phép. Non-SHD-origin ERP tiếp tục theo native permissions |
| [api.py](../../../apps/smart_helpdesk/smart_helpdesk/api.py), `execute`54; [core.py](../../../apps/smart_helpdesk/smart_helpdesk/core.py), `require` callers | Role, enabled account, transactional receipt, idempotency và saved access checks được giữ |
| [agent_tools.py](../../../apps/smart_helpdesk/smart_helpdesk/agent_tools.py), `Context.read`44; [AI governance](../../design/ai_architecture/07_security_and_human_approval.md), [P6 architecture](../p6-ai-multi-tenancy/architecture.md) | AI đọc qua cùng `require`, không được cấp quyền thay principal, approval hoặc provider governance |

Root cause: wildcard dành cho nhân viên nội bộ được áp chung cho Customer Portal.
Một grant Active cấp nhầm thiếu Customer, đúng Company/resource/action, không hết
hạn có thể authorize tài nguyên khách hàng khác trong cùng Company. Portal role
check và Contact Authority không sửa được wildcard ở lớp list/document/intake.
Contact Authority vẫn cần riêng cho approve/accept; lỗi scope không tự chứng minh
bypass mọi approval, finance masking hoặc tenant routing.

Impact đánh giá local: **High, có điều kiện grant sai do người có authority cấp
hoặc dữ liệu legacy**; tương ứng thiếu object-level authorization (CWE-863).
Không chứng minh Customer tự cấp grant, truy cập database tenant khác, hoặc có
sự cố trên dữ liệu thật. Không gán severity này là kết luận của External Reviewer.

## Remediation được chọn và candidate patch

Theo [SaaS-D22](../decisions.md), giữ optional Customer trong schema cho internal
staff. Với target có `AIS Customer Portal`, grant Active phải có Company + Customer
hợp lệ; Company/Customer có quan hệ operational qua `SHD Site`; Site nếu chỉ định
phải khớp cả hai và Warehouse nếu có phải thuộc Company. Customer native là party
toàn database, không có thuộc tính ownership một Company để suy đoán thay cho Site.
Không bắt grant có Site: được cấp mọi Site của **một Customer** vẫn là scope hợp lệ.

Validation chạy ở issuance command và native validate hook, kể cả
`ignore_permissions=True`/install code dùng Document API. Khi đọc, `grants()` loại
bỏ grant Customer không hợp lệ thay vì sửa dữ liệu hoặc fallback về Company-wide.
Grant hợp lệ khác vẫn dùng được. Kiểm live target roles áp cả grant đã issue trước
khi user được thêm Portal role. Role Customer trộn với AIS internal bị từ chối
khi lưu User; trạng thái legacy conflict không cung cấp SHD grants. Website User
mang AIS internal roles cũng bị deny ở policy đọc; User validate hiện kiểm riêng
Portal/internal combination, không phải tổng kiểm mọi native ERP role.

Internal multi-role và grant Company-wide vẫn hỗ trợ; Finance, warehouse,
assignment, native DocPerm/User Permission, state và Contact Authority không đổi.
Không thêm generic write hoặc đường Admin proxy. Revoked grant sai vẫn được giữ
lịch sử và thu hồi qua command hiện hành; reactivation phải validate lại.

| Changed files của candidate so với HEAD | Nguồn thay đổi |
|---|---|
| `apps/smart_helpdesk/smart_helpdesk/customer_access.py` | Có sẵn khi vào: shared validator/filter/audit; đã review, giữ nguyên |
| `apps/smart_helpdesk/smart_helpdesk/security.py` | Có sẵn: lọc grant đọc và validation native; giữ nguyên |
| `apps/smart_helpdesk/smart_helpdesk/hooks.py` | Có sẵn: User role validation hook; giữ nguyên |
| `apps/smart_helpdesk/smart_helpdesk/operations.py` | Lượt này: gọi shared validation trước issue Active grant |
| `apps/smart_helpdesk/smart_helpdesk/tests/customer_access_grants.py` | Lượt này: 25 native regression cases |
| `scripts/tests/run_customer_access_regression.py` | Lượt này: exact-site-prefix guard, rollback-only runner, baseline reproduction và preservation hashes |
| FP01 report, security contract, decision register, tracker/acceptance/evidence | Lượt này: cập nhật riêng scope FP01; không restate hoặc đóng P0–P7/FP02–FP06 |

Không cần schema migration/đổi native role/DocPerm. Khi tích hợp cần bao gồm cả
ba file hardening đang dirty có sẵn, không chỉ hai dòng trong `operations.py`.
Audit legacy là read-only, admin-only; chưa audit hoặc thay grant trên demo/tenant
người dùng thật. Nếu audit vận hành phát hiện grant sai, phải xác minh Customer
được ủy quyền rồi issue grant cụ thể; không tự điền Customer đầu tiên hoặc mở scope.

## Regression evidence và verification coverage

[Evidence FP01](../../evidence/runs/2026-12-11-fp01-review-001/result.json) giữ
source/runner fingerprints, kết quả từng site và liên kết archive SHA256.
Raw logs/entry patch/manifests đặt ngoài Git tại
`../ERP.SmartHelpDesk-artifacts/fp01-review-20261211/` (tương đối repo root).

Baseline reproduction load riêng `security.py` lấy bằng `git show` từ HEAD nêu
trên, không checkout đè source. Dùng grant legacy synthetic chưa commit: policy
baseline cho phép document Customer B và SQL predicate trả hai request của A/B;
đây là native database reproduction của policy, không HTTP replay trên server cũ.
Candidate dùng native Frappe hooks/ERPNext và MariaDB thật; không mock authorization.
Frappe test mode chạy User-contact background hook đồng bộ; không gọi provider.

| Gate | Evidence / lớp | Kết quả |
|---|---|---|
| SEC-01 root cause | Static source baseline + native policy reproduction | CONFIRMED |
| Customer grant issuance và direct native insert/install | Native validation; missing scope, mismatch Company/Site/Warehouse, reactivation | PASS |
| Legacy wildcard, conflicting role, role transition, revoked/expired, valid+invalid union | Native grant policy + actual `get_list` và document permissions | PASS |
| Customer ownership, read-only/resource bounds, staff Company-wide và multi-role | Native queries/permits, manager issue positive, dispatcher/customer issue denied | PASS |
| Legacy và React Customer Portal | Native endpoint-function calls; list/catalog/detail denial | PASS trong lớp này, không HTTP/browser PASS |
| Native finance compatibility | Real `frappe.has_permission` trên synthetic in-memory Sales Invoice gắn WO thật trong transaction; accountant positive/wrong Company negative | PASS permission layer; không submit/ledger acceptance |
| Technician và Operations | Assignment predicate/denial, staff read/operate, internal roles retained | PASS targeted backend; full workflows NOT RUN |
| Private File | Native File permission function ủy quyền qua parent, owner Admin, không share override | PASS ACL; HTTP download và file bytes NOT RUN |
| AI | `Context.read` bị deny theo cùng policy; static governance review | PASS scoped adapter; agent lifecycle/model NOT RUN |
| Hai site/database synthetic | Mỗi site25 tests,0 failure/error/skip; before/after hash sáu bảng quyền/business giữ nguyên | PASS native subset |
| Daybreak standard local scan | Bootstrap access denied, local security disabled | BLOCKED |
| Browser, fresh tenant-routing/foreign SID, concurrency, full ERP stock/accounting, live AI | Chưa chạy trong FP01 | NOT RUN |

Các lượt chuẩn bị bị lỗi được giữ: native-a-001 dùng Group Customer Group sai,
native-a-002 thiếu Redis Queue, native-a-003 thiếu Redis Cache. Chưa chạy suite
hoàn chỉnh ở ba lượt đó. Native-a-00418/18 đạt; khi mở rộng suite,
native-a-00523/24 đạt và một ERROR do harness gọi File hook bằng keyword
`permission_type` thay vì native `ptype`. Sửa harness theo source Frappe, không
nới product permission. Native-a-006/native-b-00125/25 đạt; lượt cuối bổ sung
preservation evidence, không thay authorization logic. Không xóa hoặc đổi verdict
của các lần thất bại. Chỉ khởi động hai Redis task trên cổng trước đó trống;
không restart/stop service của người dùng.

Runtime đã đọc: WSL Ubuntu, Frappe16.33.1, ERPNext16.34.2,
MariaDB10.11.14; `shd-test.fp01-a-1211.localhost` và
`shd-test.fp01-b-1211.localhost` có sẵn. Không chạy `run_bench_checks.py`, không
tạo/drop/migrate site, không commit fixture, không thay user/grant đã tồn tại.
[P3 acceptance](../p3-customer-portal/acceptance.md),
[P4 acceptance](../p4-operations-technician/acceptance.md) và
[P6 acceptance](../p6-ai-multi-tenancy/acceptance.md) chỉ dùng làm reference coverage
lịch sử; không chuyển PASS cũ sang candidate hiện tại.

## Residual risks và điều kiện tích hợp

- Daybreak scan chưa thực hiện được; không có độc lập scanner confirmation.
- Manager/Admin vẫn có thể cấp nhầm **một Customer cụ thể hợp lệ**. Ownership là
  explicit Access Grant do management cấp, không tự suy từ email/Contact. FP01
  chặn wildcard/mismatch, không xác minh danh tính ngoài hệ thống.
- `db_set`/raw SQL/operator code bỏ qua Document validation. Defense đọc chặn
  malformed legacy rows; trusted server/operator vẫn nằm ngoài containment này.
- Native ERP role rộng, non-SHD-origin docs, File owner/share shortcuts vẫn theo
  Frappe hiện hành; không coi SHD grants là thay thế toàn bộ native User Permissions.
- Portal bootstrap/capability dựa role có thể vẫn trả `can_access=true` cho tài
  khoản có zero usable grants; list rỗng/detail deny là kiểm soát dữ liệu. FP01
  không thay UX admission hoặc toàn bộ native role combinations.
- Customer relationship check thêm DB reads mỗi lần lấy grants. Chưa benchmark tải,
  concurrent role/grant changes hoặc chi phí query; không thêm cache quyền có thể stale.
- Company là đơn vị trong một tenant database, không phải tenant selector. Hai
  database chạy cùng suite không chứng minh fresh Host/session isolation. Ingress,
  worker/admission/AI quota/provider approval giữ nguyên và chưa reverify toàn bộ.
- Repository có công việc song song ngoài FP01. Evidence ghi đúng hash code đã
  chạy; cần kiểm lại candidate khi tích hợp hoặc nếu policy source tiếp tục đổi.

Disposition để review/tích hợp: **fix prepared, targeted native verified**;
Daybreak và browser gates còn mở. Không tuyên bố production signoff hoặc
`FINAL_HARDENING_COMPLETE=YES`.
