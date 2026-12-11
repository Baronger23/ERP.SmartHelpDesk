# IC-02 — Material readiness v1.0

Status: Active | Scope: IC-02 v1 | Updated: 2026-11-30

Current implementation status: [delivery tracker](../../../delivery/README.md).
v1 keeps its existing semantics; planned custody/remaining semantics use
[the selected v2 decision](../../../decisions/c01-c06.md), not an unversioned change here.

Provider: Thành viên 3, C01. Consumers: Thành viên 2, B03/B04.

`POST /api/method/smart_helpdesk.supply_queries.get_material_readiness`
uses the signed-in Frappe session or API token. Send the object in
`request.schema.json`; the HTTP success response follows `response.schema.json`.
`examples.json` is synthetic consumer data, not evidence from a running ERP site.

The caller needs an AIS Dispatcher, Field Technician, Warehouse Keeper or
Service Manager role, Service **read** on the WO, and Inventory **read** for
every required warehouse. Administrator retains the existing bootstrap bypass.
Technician assignment restrictions come from the existing `security.permits`.
Stock totals include all WOs, but individual reservation sources belong only to
the requested WO. Unknown WO, denied WO or denied warehouse all return HTTP 403
with `RESOURCE_UNAVAILABLE`, without a success `message`.

All quantities are decimal strings. `held_qty` includes elapsed open holds.
Only Held/Partially consumed reservations expiring **strictly after** `needed_at`
count toward this WO. An elapsed timestamp never releases stock. Source refs
carry SHD revision and nullable, offset-aware modified time. Native timestamps
are interpreted in the site timezone. No material requirements means ready=true.
An absent native Bin reads as zero; the query never creates one.

This endpoint observes the request transaction's snapshot and does not lock or
change stock. `ready` describes readiness at the supplied instant; it is not a
promise of future stock or permission to consume. Commands must recheck their
own expiry, scope, availability and transaction locks.

## Consumer error handling

| Scenario | Result | Consumer behavior |
|---|---|---|
| No requirements | 200, items=[], ready=true | Show no declared material requirements. |
| Elapsed hold | 200, hold remains held, usable=false | Show expiry and shortage; do not imply release. |
| Warehouse/WO inaccessible or missing | 403, RESOURCE_UNAVAILABLE | Clear the previous result; do not show a partial ready state. |
| Guest | 401/403 from Frappe | Request sign-in. |
| Bad/missing timestamp, naive timestamp or unexpected field | 417 | Correct the request; do not retry unchanged. |
| GET | 403/405 from Frappe | Use POST. |
| Stale observation after another write | New POST gives current snapshot | Refresh after reserve/transfer/consume/release. |
| Network timeout | Transport error, no usable observation | Show unavailable and allow retry; never substitute items=[]. |

There is no read revision precondition or invented HTTP stale/timeout success
payload. Consumers can simulate a rejected fetch for timeout and replace a stored
observation for stale UI testing. Native Frappe error envelopes remain unchanged.

Khi đóng yêu cầu dịch vụ đã nghiệm thu, hold tại kho cấp được giải phóng trong
giao dịch đóng. Hold có hàng đã chuyển kho tác nghiệp phải được đối soát qua
lượng chuyển, dùng và trả. Lỗi `MATERIAL_RETURN_REQUIRED` yêu cầu ghi phiếu trả
trước khi đóng. `MATERIAL_PLAN_CUSTODY` phân biệt việc sửa kế hoạch sau khi có
lịch sử giữ vật tư. Đây là lỗi của các lệnh ghi; DTO đọc IC-02 v1/v2 giữ nguyên.

## Verification

Offline provider and JSON Schema checks (Python with tzdata on Windows;
`jsonschema` is required for the schema check):

```sh
python -m unittest discover -s scripts/tests -p test_material_readiness.py -v
python scripts/tests/check_ic02_contracts.py
```

On a dedicated `shd-test.*` Bench site, first run the existing baseline runner
and leave/start the web server for that site. Then execute:

```sh
bench --site shd-test.localhost execute smart_helpdesk.tests.supply_queries.run
```

HTTP defaults to port 8000; set `SHD_TEST_HTTP_PORT` for another port. The suite
creates synthetic warehouses/users/stock, uses read-only scoped grants, and
checks missing scope, empty requirements, elapsed holds, shortage and transfer
to the actual target reservation ID. It fails non-zero on any failed check.
The shared runner includes this suite with `--delivery`, after role acceptance.
It also runs the native inventory/finance/review/concurrency and scope probes.
V2 custody/remaining, IC-03, IC-04 and catalog DTOs have a shared executable
[schema](../c-delivery.schema.json); their runtime examples are checked by
`scripts/tests/check_delivery_contracts.py`. V1 itself keeps its original arithmetic.
Implementation and verification status of the wider C tasks is maintained only
in the delivery tracker; this contract does not mark the group Done.
