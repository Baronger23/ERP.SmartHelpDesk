# P4 performance observations

Status: Reference | Scope: local descriptive measurements | Updated: 2026-12-10

Historical phase handover: giữ nguyên outcome/evidence tại mốc phase. Các kế hoạch/dependency tương lai trong snapshot đã superseded bởi [D20](../decisions.md) và [roadmap P0–P7 hiện hành](../implementation-roadmap.md); không là production prerequisite.

Operations/Technician dùng entry riêng, lazy Overview/Dispatch/Records/Modules/Technician. Command form đi trong chunk dùng chung, không tuyên bố một lazy boundary riêng cho form. Recharts cùng pin Console; dữ liệu biểu đồ lấy count được phép đọc thực tế, không hardcode.

Build005 quan sát static closure (entry + CSS + static imports): Operations363788 bytes / gzip112112; Technician363790 / gzip112111. Tám asset hiện hành mỗi manifest, toàn bộ closure gồm lazy chunks khoảng817KB/surface. Portal340509 / gzip102559, Console449513 / gzip137740. Đây là kích thước artifact tính bằng gzip local, không phải network transfer hoặc mobile latency. [Raw sizes](../../evidence/runs/2026-12-10-p4-build-005/asset-observations.json). Build006 là artifact chốt sau date/epoch fixes; manifest/hash cuối được ghi riêng.

[Slow-network observation](../../evidence/runs/2026-12-10-p4-ux-003/slow-network.json): cùng một scoped record response, transfer2103 bytes; sample bình thường416.9ms, Slow3G2097.5ms. Hai quan sát đơn lẻ trên local Edge, cache không ép xóa, không suy p50/p95 hoặc lợi thế tốc độ. UI đã hiển thị loading, offline error và recovery; [QA](../../evidence/runs/2026-12-10-p4-ux-003/result.json).

Boundaries: records page20, max50/offset100000; dispatch≤31 ngày; one-WO execution children/files≤200, related≤100/type, JSON/detail≤512KiB. Vượt giới hạn báo lỗi rõ và dẫn native Desk, không trả một phần như đã đầy đủ. Ảnh chỉ tải khi người dùng chọn preview.

Chưa đo SQL query counts/N+1, fleet load, contention distributions, noisy-neighbor, production RTT hoặc offline write. Không gọi các kích thước/gzip trên là benchmark production. Old hashed chunks được giữ để tab cũ tiếp tục lazy-load; retention làm dung lượng thư mục lớn hơn manifest hiện hành, cần release policy P7 để dọn an toàn.
