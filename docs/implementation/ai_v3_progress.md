# Bàn giao baseline AI v3 và nghiệm thu giao diện

Ngày 01/12/2026. Phạm vi: `docs/design/ai_architecture/01` đến `09`, tám story US-41–48, R0/R1/R2. Single orchestrator có workflow cố định; không cấp R3 cho model. Nghiệm thu baseline local với dữ liệu tổng hợp, chưa phải chứng nhận chất lượng tư vấn bảo trì production.

Hướng dẫn: [Chạy Bench và demo AI bằng UI](huong_dan_chay_va_demo_ai_v3.md).

## Nghiệm thu bổ sung 07/12/2026

Nghiệm thu lại trên nhánh local đang dùng, với Bench trên site trắng và Google Chrome trên site demo. Giữ lần nghiệm thu 01/12 bên dưới để đối chiếu.

- **Công cụ:** 12 công cụ đọc gồm máy, công việc, quyền lợi, lịch sử, tri thức, tương thích, tồn, nguồn cung, lịch KTV, finding, đối chiếu phí và rủi ro vận hành. Ba công cụ kiểm soát chuẩn bị đề nghị, lưu nháp đã duyệt và đối chiếu biên nhận đã ghi. Suite protocol xác minh cả 15 công cụ đã thực thi. Chuẩn bị đề nghị ghi hồ sơ kiểm soát, bước lưu nháp đòi phê duyệt hợp lệ, bước đối chiếu dùng khi phục hồi sau commit.
- **Ranh giới Converse:** backend chọn công cụ từ luồng nghiệp vụ và kiểm schema/quyền. Nova nhận nội dung nguồn để tổng hợp. Nếu Converse trả khối `toolUse`, backend chặn phản hồi, kể cả khi khối này đi kèm một câu trả lời có vẻ hợp lệ.
- **Đầu vào và nguồn:** kiểm trường đúng từng nghiệp vụ, số lượng, thứ tự giờ và giới hạn lượt. Kiểm thử chỉ dẫn vượt quyền trong câu hỏi và tài liệu, cách ly tệp thử trước embedding, từ chối citation giả, đối chiếu khác biệt lịch sử với mâu thuẫn của nguồn đang áp dụng.
- **Phê duyệt và quyền:** kiểm từ chối, thu hồi trước khi ghi, sai quyền, hash khác, hết hạn, cập nhật hồ sơ và người dùng bị thu hồi quyền trước khi worker chạy. Lượt tự động tiếp tục sau khi quyết định đã ghi. Lượt chạy từng bước vẫn chờ người khởi tạo.
- **Giới hạn:** bộ nhận diện chỉ dẫn rõ ràng và các kiểm tra của app là lớp bảo vệ bổ sung. Áp dụng quyền và điều kiện ghi ở backend cho cả câu hỏi được chấp nhận. Kiểm thử adapter có giả lập trạng thái Bedrock chặn nội dung. Site này dùng các kiểm soát của app, chưa gắn một tài nguyên Bedrock Guardrails riêng.

Xem [kết quả Bench](../../data/business_validation.json) và [kết quả kiểm thử Chrome bổ sung](../../data/ai_guardrail_ui_validation.json). Các ca có chứng từ dùng dữ liệu SHD Demo.

## 1. Thành phần đã triển khai

| Hạng mục | Hiện thực | Kiểm chứng |
| --- | --- | --- |
| Bedrock | Nova Lite qua Converse, JSON/code fence, output schema, server gắn nguyên văn nguồn; số tồn render từ ERP | SDK Stubber và Nova thật trên Edge |
| M09 RAG | PDF layout/OCR vie+eng; chunk theo trang/dòng; Titan v2 512 chiều; BM25 + cosine + RRF; private file; generation Staging/Ready/Active/Quarantined | PDF 2 trang có chữ và PDF scan 1 trang, embedding thật, preview/công bố/thu hồi qua UI |
| Tool gateway | 12 read adapters + prepare/commit/outcome, JSON Schema đóng gói trong app; scope/role từ session | Tám story trên ERP thật; sai customer/role Finance/tool ngoài allowlist bị chặn |
| Orchestrator | Plan/dependencies, steps/attempts/budget, typed errors, Completed/Partial/Blocked/Failed | Tám workflow; timeout tồn không thành 0; xung đột chặn đề nghị |
| Durability | Run/Step/Checkpoint, lease token, state CAS, counters giữ qua resume, scheduler recovery, manual từng bước, cancel terminal | Stale checkpoint/lease mất, retry và cancel |
| Approval | Proposal/hash/actor/scope/version/evidence/expiry; quản lý có tên, không tự duyệt, revalidate trước ghi | Hết hạn/đổi phiên bản bị chặn; duyệt/resume giữ nguyên phiên đăng nhập |
| Nháp | MR native docstatus=0 cho US-45; SHD Agent Draft cho triage/dispatch/allocation/PM; receipt/idempotency | Crash sau commit vẫn một receipt/draft; Bin không đổi; Demand có MR chặn mua trùng |
| UI | `/shd_agent`, `/shd_work`, `/shd_knowledge`; trace, nguồn/trang, duyệt, mở nháp | Edge nhiều phiên thật, không lỗi JavaScript; 390px không tràn ngang |
| Quyền | Runtime bodies/lease ở permlevel 2; API kiểm lại quyền nguồn, ẩn nội dung khi thu hồi | Standard Desk API không lộ context/answer/lease; KTV không đọc run Finance |

Tổng 38 DocType SHD: bổ sung 7 Agent records và 2 Knowledge index records ngoài 29 DocType trước đó.

## 2. Bằng chứng

- [business_validation.json](../../data/business_validation.json): dựng site trắng, **11/11 nhóm PASS**: ERP/MariaDB, tranh chấp tồn, HTTP, ba luồng vai trò, AI context, portal/quyền, AI protocol, SLA và SDK. Protocol có 21 kiểm tra. Model/vector trong protocol là test double để tiêm lỗi; `live_model_included=false` đúng phạm vi.
- [ai_ui_validation.json](../../data/ai_ui_validation.json): Edge trên main site với nhân viên local, **14/14 kiểm tra PASS**, Nova/Titan thật. Chạy US-41–48; US-45 lặp bị Blocked vì đã có MR, đúng mong đợi. Lần trước đã tạo MR nháp qua UI quản lý duyệt; `US-45-draft.png` và receipt trong site lưu bằng chứng.
- `output/playwright/agent-v3/`: ảnh các story, US-44 trước/sau duyệt, US-45 draft, việc KTV, PDF/OCR, mobile. QA bị Git ignore; báo cáo JSON công khai không chứa mật khẩu/cookie/khóa AWS.
- Conformance offline: 10 schemas, 15 tools, 11 positive + 6 negative examples, 26 protocol vectors PASS; không thay kiểm runtime.
- Design lint: 0 lỗi, 0 cảnh báo; Python AST/JavaScript syntax kiểm riêng.

Script browser: `scripts/tests/check_agent_ui.cjs`; fixture: `scripts/tests/create_agent_pdf_fixtures.py`; protocol: `smart_helpdesk.tests.agent_protocol`; SDK: `smart_helpdesk.tests.test_bedrock`.

## 3. Luồng runtime

1. Nhân viên chọn story/nguồn nghiệp vụ. Server suy ra scope, kiểm grant/role, resolve máy/phiên bản.
2. Plan nhỏ nhất cố định theo story; lưu Run/checkpoint. Queued chạy worker; manual chờ bấm từng bước.
3. Mỗi read kiểm schema/quyền; ghi attempt/observation/thời điểm/nguồn. Retry có giới hạn; lỗi không thành dữ liệu rỗng.
4. Retrieval lấy nguồn Published hiệu lực, generation Active đúng revision/model/scope. Titan query vector kết hợp lexical/vector, Nova tổng hợp. Model chọn citation ID trong tập cho phép; server gắn trích dẫn và kiểm lại nguồn sau SDK.
5. Chỉ đọc kết thúc Completed/Partial; thiếu nêu rõ, mâu thuẫn chặn đề nghị.
6. Có yêu cầu nháp thì tạo Proposal/Approval ở control plane, chờ quản lý; không giữ worker/model lúc chờ.
7. Actor ban đầu tiếp tục, kiểm approval/nguồn/phiên bản/quyền, tạo một nháp và receipt trong transaction. Mất checkpoint sau commit thì tra outcome/replay receipt, không lặp effect.

Reserve/consume/assign/submit/close/issue invoice vẫn do người có quyền qua `smart_helpdesk.api.execute`. SHD Agent Draft chưa phải giao dịch kho/điều phối/WO đã thực hiện.

## 4. Còn cần làm trước production

Baseline kỹ thuật đã có để dùng và demo. Các việc sau cần dữ liệu/chính sách vận hành thực:

1. **Corpus vàng/chuyên gia:** manual có quyền sử dụng, metadata/version/model, số đo/đơn vị/bảng và câu hỏi có đáp án. Citation đúng chưa chứng minh mọi diễn giải model đúng nghĩa. Số tồn được render xác định; nhận định tài chính/kỹ thuật vẫn cần người kiểm tra trước quyết định.
2. **Facts xung đột:** reviewer nhập `facts` key/value/unit qua API; chưa tự trích/chuyển đổi mọi đơn vị từ PDF. OCR phải được kiểm trước công bố.
3. **Tải/chi phí:** vector MariaDB, 40 trang, 64 chunk/generation, 500 chunk ứng viên, 200 nguồn. Chưa ANN/reranker học máy/benchmark corpus lớn; nâng index theo số đo.
4. **Hạ tầng:** process manager, HTTPS, IAM/secret management, giám sát queue, backup/restore/alert. SDK/OCR có timeout riêng; elapsed time read adapter kiểm sau khi trả về, chưa hard deadline cho mọi SQL. Cấu hình DB timeout và kiểm tải trên hạ tầng thật.
5. **UI nghiệp vụ:** lịch điều phối, hàng đợi SLA, thông báo và các nâng cấp của thành viên 2/3 vẫn cần nghiệm thu. Hoàn thành AI không đồng nghĩa xong mọi nâng cấp M01–M10.

## 5. Local và dữ liệu

Site `shd.localhost`, Bench WSL `/home/frappe/frappe-bench`, http://shd.localhost:8000. AWS region/model cấu hình ở site chính; không dùng Gemini. Không đổi mật khẩu Administrator hoặc doanh nghiệp người dùng đã tạo.

Mật khẩu demo: `sites/shd.localhost/private/files/demo_logins.md`; JSON cho browser cùng thư mục, không Git. Nguồn QA thu hồi sau kiểm thử. Giữ hồ sơ/receipt làm bằng chứng, không xóa chứng từ để demo mua lại. Site thử được dùng riêng và dọn sau nghiệm thu.
