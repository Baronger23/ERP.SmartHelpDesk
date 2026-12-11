# Rollback P4

Status: Reference | Scope: cutover; independent flags verified locally | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Flags `shd_react_operations`, `shd_react_technician` độc lập với Portal. Operator sửa sealed config rồi graceful reload owned web. Landing trở về legacy/Desk hoặc /shd_work khi flag off.

Tra `staff_workspace.command_outcome` trước retry: flag-independent reader vẫn kiểm role và saved scope. Không tạo key mới khi intent chưa rõ, xóa receipt hoặc dữ liệu đã commit. Opaque metadata giữ qua account switch cho đúng actor khôi phục. Upload phải đối chiếu files.

Rollback assets theo compatible manifest và retention window. Không xóa ledger Stock Entry/PR/SI/PE; native return/cancel/adjustment theo workflow.

Security004 kiểm flag-off từng surface: disabled shell403, surface kia/Portal/Desk/legacy200, receipt vẫn dùng current authority. Surfaces001 kiểm deep links và old hashed chunks giữ nguyên bytes sau rebuild. Browser tự phản ánh capability qua focus/poll; reload khi bật lại flag. [Evidence](../../evidence/runs/2026-12-10-p4-security-004/result.json).


Cả bốn Vite builds đặt `emptyOutDir:false`: publish manifest/entry mới, giữ content-addressed assets cũ. Không có garbage collector tự động trong P4; vận hành phải giới hạn retention bằng release policy P7 sau khi không còn tab/rollback manifest dùng hash cũ. Cần backup thư mục artifact/manifest trước promotion; không gọi retention là atomic fleet deployment.
