# FP04 Demo Showcase Dataset

Status: Active | Scope: explicit synthetic AIS and BMS local dataset | Updated: 2026-12-11

[Seed](../../../apps/smart_helpdesk/smart_helpdesk/saas_demo.py),
[operator](../../../scripts/demo/saas.py) và [PowerShell entry](../../../scripts/demo/saas.ps1)
là nguồn thực thi. AIS và BMS phục vụ bảo vệ đồ án; Minh Phát cũ được giữ nguyên,
không đổi domain/identity hoặc reset database. Profile BMS additive theo D23.

| Module | Dữ liệu/nguồn kiểm |
|---|---|
| M01 | Mỗi tenant: 2 Customer, 2 SHD Site, Agreement còn hiệu lực và Contact Authority độc lập |
| M02 | 15 Requests: hàng chờ, đã phân loại, đang làm, chờ duyệt, đã đóng; SLA/entitlement real commands |
| M03 | 12 Work Orders, assigned/in-progress/completed visits, finish/restore/time/accept/close commands |
| M04 | 6 Equipment; PM plan/occurrence/checklist finding→repair và kỳ tiếp theo |
| M05 | 8 Item/service codes, 2 Warehouse (normal/quarantine), reservation/consumption; Stock Entry/native SLE/Bin |
| M06 | 2 Suppliers, demand→native PO/partial PR, accepted/quarantine quantities |
| M07 | Native submitted SI/PE, service invoice không xuất kho; AIS thu đủ, BMS còn công nợ |
| M08 | KPI snapshot sau thanh toán + current scoped projections; observation windows/valuation limits giữ nguyên |
| M09 | 2 reviewed knowledge lessons, maker/reviewer độc lập; AI-off không tạo model evidence |
| M10 | 9 named role accounts/tenant, scoped grants, Contact Authority, command receipts/events/audit |

Mỗi tenant invoice2.575.000VND; AIS paid2.575.000/outstanding0,
BMS paid1.545.000/outstanding1.030.000. Không thuế theo profile demo, không phải
chính sách thuế thực. Seed-time filter stock18, bearings usable4/quarantine1.
Tên người/doanh nghiệp/địa chỉ/giá/email `.example` đều mô phỏng.

Preflight yêu cầu Administrator + exact local tenant/profile/company + synthetic
opt-in; site chưa có manifest phải sạch business data. Chỉ chấp nhận hai grants
owner/service và receipts/events P2 hợp lệ từ bootstrap. MySQL advisory lock chặn
concurrent seed. SHD mutations dùng commands/idempotency; ERP insert/submit native.
Manifest DB commit cùng dữ liệu; private JSON chỉ export. Replay không reset dữ
liệu/password và không nạp cho tenant thường. Failure không đổi thành PASS bằng
sửa Bin/SLE/GL hoặc nới policy.

[Validation runner](../../../scripts/tests/saas/showcase_checks.py) so sánh digest
toàn bộ SHD/native business tables, password và manifest trước/sau seed; đối soát
current Bin với SLE, GL, SI/PE/reference, acceptance/closed Request và named-role
HTTPS. Raw/results/source fingerprints tại [regressions](regression-results.md).
`manifest` trong DB là danh sách IDs chính thức cho demo; export để diễn giải xem
[local demo guide](../final-delivery/local-operation-and-demo.md).
