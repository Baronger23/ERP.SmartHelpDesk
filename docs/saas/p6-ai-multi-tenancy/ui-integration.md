# React AI integration và browser gate

Status: Active | Scope: implemented/build verified; browser BLOCKED | Updated: 2026-12-10

[AI.tsx](../../../packages/erp-workspace/src/AI.tsx) lazy-load trong shared [Workspace](../../../packages/erp-workspace/src/Workspace.tsx), dùng Orbit/shared UI hiện có, không thêm package/UI framework. `/ops/ai` và `/tech/ai` trên tenant origin, Desk `/shd_agent`/`shd_knowledge` giữ native flows. Customer Portal và SaaS Console không được thêm tenant-wide AI quyền. Named AI staff được capability `ai`; Administrator không có capability này; backend kiểm độc lập với navigation.

| Màn hình | Dữ liệu/hành động thật |
|---|---|
| Trợ lý/lượt chạy | Role-derived intents/fields từ registry, scoped catalogs, stable request key/body, run history/checkpoint/cancel/recovery, current source access |
| Evidence | Actual source IDs/quotes/version/page, typed tool steps/error, không fake confidence/citation/tool success; React text rendering không inject model HTML |
| Confirmation | Captured exact proposal payload/hash/expiry + reason; khác named manager approve/reject/revoke; kết quả chỉ hiện khi receipt thực có document ID/docstatus |
| Knowledge | Draft create bằng register command, private source upload, actual indexing state/chunks, publish/rollback/retire; author phải nhờ reviewer khác cho source publication |
| Usage | Scope actor hoặc tenant của Manager, actual technical limits/window, journal basis Provider/Stub/Unknown, NULL cost; fixture notice luôn rõ |

API dùng [typed AI client](../../../packages/frappe-client/src/ai.ts) qua native [tenant transport](../../../packages/frappe-client/src/tenant.ts): same-origin cookie, CSRF, no-store, auth epoch/reset, abort pending requests. Compiled method allowlist; không có tenant selector/storage token/new JWT/BFF. Mutations giữ existing endpoint contracts; additive catalog metadata và optional request_key/JSON upload giữ multipart cũ.

Endpoints tái sử dụng: `agent_api.catalog/get_run/knowledge_catalog/document/create_knowledge/upload_source`, `agent_runtime.start_run/continue_run/cancel_run`, `agent_proposals.decide`, `rag.ingest/publish`; P6 thêm reviewer-only `rag.retire_index` và staff GET `ai_governance.usage`. Source files chỉ upload Draft với native parent permission; UI5MiB bound, backend10MiB bound. Không auto-retry ambiguous file upload hoặc tự đổi key sau uncertain mutation.

Node validator kiểm bounded arrays, unique source IDs và literal quote membership; reject arbitrary AI method, invalid limits và Stub masquerading Provider/cost. `npm run build` gồm TypeScript cho cả bốn frontends; raw build nằm ngoài Git. Frozen P3/P4 synthetic DTO fixtures bị archive trong lần dọn repo trước đã chuyển nguyên giá trị vào hai test fixture JSON nhỏ để `npm test` chạy độc lập với raw archive.

## Browser journey bắt buộc còn mở

MCP `list_pages` kết nối Edge thật và thấy task tab28. `select_page(bringToFront:false)` và `navigate_page` đến P6 Alpha trả `Network.enable timed out` trong lần thử lại có giới hạn. Không foreground/maximize/restart Edge, không mở thêm profile/window để né lỗi. Không có ảnh P6 hoặc click acceptance thành công; HTTP/native tests không thay thế browser.

Sau khi sửa transport, tái sử dụng một tab task trong cửa sổ hiện có, background; account credentials lấy private P6 fixture, không tài liệu/Git. Mỗi bước lưu screenshot + mục đích/expected/actual/IDs theo [testing rule](../../governance/testing.md):

1. Technician đăng nhập → AI, chọn đúng equipment, nhập câu hỏi; chụp form trước submit.
2. Submit → completed/partial thật, mở citation/quote và tool states; kiểm không canary scope khác.
3. Dispatcher tạo US-41 có đề nghị; chụp exact payload và WAITING_APPROVAL, không receipt trước duyệt.
4. Đăng xuất/đăng nhập tuần tự Manager; modal xác nhận đúng payload/hash/expiry/reason; approve → native draft/receipt; mở Desk record để đối chiếu.
5. Manager soạn Draft/upload nguồn; reviewer độc lập xem actual chunks và publish; kiểm current evidence/revoke. Không tự approve source do chính mình authored.
6. Usage hiển thị Stub/Unknown đúng basis, limits thật; Customer không có navigation và direct API vẫn denied; logout không giữ nội dung actor trước.

Browser gate vẫn BLOCKED, không gắn screenshot P5 hoặc screenshot giả vào P6. Hai layout responsive/mobile và accessibility thực cũng chưa được kiểm browser.

D20 scope update: phase kế tiếp là P7 Experimental Evaluation & Final Acceptance, phase cuối. Model thật giữ NOT RUN theo người dùng, không chặn local MVP; production/cloud/HA/advanced DR là Future Work. Raw P6 evidence và các kết quả chưa chạy không thay đổi.
