# P4 security và isolation

Status: Reference | Scope: source boundaries and tested subset | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Tenant chọn bởi trusted ingress/native site, không bằng browser selector. Native session/CSRF same-origin; Console realm riêng. Read/mutation cần enabled User, role, current grants, warehouse/assignment/native permission; route guard chỉ UX.

Không generic write. Read types loại Command/Event/Agent/AI internals; timeline expose metadata sau parent check. Mask cost và finance links khỏi pure technician. PM/Finding nối WorkSource→assigned WO. Native related documents có permission riêng, không admin proxy.

Lookup kho theo current company/customer/site/resource/action/expiry và native permission. Receipt actor-bound, fresh role và saved checks; khác actor chỉ Unknown.

HTTP003: 70 checks gồm role/scope/type/input/native Customer/read-only/foreign warehouse/replay/receipt/concurrency/stale booking trên hai site. Security004 bổ sung thu hồi role/grant/session, authority epoch, private file cùng tên nhưng nội dung khác giữa site, foreign SID/realm, flags độc lập, suspend/resume. Cả hai site PASS; xem [raw run](../../evidence/runs/2026-12-10-p4-security-004/result.json).

**Ranh giới native ERP**: chứng từ không gắn SHD origin vẫn dùng native Roles/User Permissions. SHD grants không tự thay mọi ERPNext User Permission cho chứng từ không có SHD origin.

Knowledge chỉ catalog/publication, không provider/RAG migration. Private credentials ở runtime operator; không lưu raw Error Log/traceback locals trong Git.


`authority_epoch` chỉ là hash roles/grants hiện hành; focus/visibility/60s refresh đổi route epoch và hủy scoped views khi quyền thay đổi. Backend luôn kiểm lại từng request; không tuyên bố thu hồi tức thời dữ liệu đã nhìn thấy/ảnh đã tải. Native `User.save` có thể hủy session khi đổi roles; test đăng nhập lại account không có role để phân biệt thiếu role và Guest.

Origin khác kèm CSRF token hợp lệ trả200 là native Frappe semantics, không có CORS allow-origin. Trường hợp thiếu token bị chặn. Client chỉ gọi relative same-origin; websocket Origin guard là contract riêng ở ingress. Security001 giữ assertion sai, Security002 giữ kỳ vọng sai về session sau restore role; follow-up003/004 kiểm đúng cơ chế.

Distinct-actor races/custody: [concurrency001](../../evidence/runs/2026-12-10-p4-concurrency-001/result.json). PM/Finding same-customer unassigned technician bị chặn cả detail/list/lookup: [PM checks](../../evidence/runs/2026-12-10-p4-pm-checks-001/result.json). Không mở rộng grants để làm test đạt.

Grant expiry cũng đổi authority epoch sau khi bỏ expired grants khỏi hash. [Expiry001](../../evidence/runs/2026-12-10-p4-expiry-001/result.json): đọc trước hạn200, đợi wall clock thật21s, epoch đổi khi role không đổi, direct403/list rỗng. Không chỉnh clock hệ thống, không khôi phục grant đã hết hạn bằng DB edit.
