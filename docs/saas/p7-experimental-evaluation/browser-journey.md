# Integrated browser journey and source review

Status: Active | Scope: real Edge journey and evidence interpretation | Updated: 2026-12-10

Run `browser-final-001` uses the existing Edge window, a single background task tab and sequential accounts. **121 captured steps: raw113PASS/8FAIL**. Every row has actual screenshot/snapshot, timestamp, business purpose, expected/actual and tool source UID events. Before/after manifests are exactly equal for source and all four frontend bundles. No application refactor or rebuild occurred during this journey.

This is agent-executed synthetic acceptance, not independent human approval. Raw status remains FAIL; `adjudication.json` separately documents seven text-oracle corrections against the same original snapshots and one capture made before asynchronous resume completed. `browser-recovery-001` subsequently performs two fresh post-completion probes, both PASS with unchanged source/bundles. The documentation does not convert113 raw PASS into121 raw PASS or replay completed cases to obtain missing images.

## Executed flow and actual IDs

| Steps | Actor / business action | Actual result |
|---|---|---|
| 01–07 | Applicant submits `P7 Integrated Demo Synthetic`; Platform Admin reviews and approves | Tenant `54d046a4-d3f0-43e0-9d3e-3302ec7150f8`, host `p7-demo-155763.p2-dec09a.localhost:8445`; automatic Active after worker/health; no checkout/manual activation |
| 08–10 | Native account setup, Tenant Admin Desk/Operations | One-time synthetic private mailbox link, site-local password/session; no secret-field screenshot |
| 11–15 | Customer intake; Dispatcher sees the same request | Request `d9djqmfeb1`, subject `P7 integrated compressor pressure failure` |
| 16–23 | Tenant Admin creates/publishes Agreement; Dispatcher triages | Agreement `g3t381504g`, incident `gmk5lin0f0`, entitlement `gmk7217jbm`; version/scope/SLA bound on server |
| 24–32 | Response, Work Order, estimate and customer cost decision | Work Order `h3tl9cf5m8`, estimate `hkgjjs8o5s`,120VND approved by authorized Customer Contact |
| 33–49 | Declare materials, warehouse reserve, assign, Tech visit/consume/finish/restore/time | Reservation `ita29gvtuc`, visit `jici7kd0rr`, material use `jphp6625ir`, time `kl39d38rt0`;1PART,0.001 actual hours/0billable hours, pressure8bar |
| 50–69 | Customer accepts, Dispatcher closes, Accountant reconciles/submits SI and PE | Charge `lk4f7r46ml`, SI `ACC-SINV-2026-00001`, PE `ACC-PAY-2026-00001`; native paid120/outstanding0 |
| 70–79 | Manager KPI/snapshot, maintenance/knowledge/AI-off; Purchasing workspace | Snapshot `oh97d5jq87`; explicit missing valuation and observation windows; PM/procurement branch execution remains native regression coverage |
| 80–90 | Other-customer negative; supplementary native User/role/Customer/Site/Equipment setup | Customer C, site `r44l0bu0dh`, equipment `P7-UI-EQ-C`; `p7.ui.contact@example.invalid` created without welcome email; no implicit business grants |
| 91–98 | Suspend/resume, rejection and foreign-tenant request URL | Suspended ingress403; Rejected no site; Beta cannot read Demo request. Correct post-resume old-SID/fresh-login probes are in recovery run |
| 99–102 | Technician on separate P6 Alpha AI-enabled fixture | Explicit stub notice; actual fixed tools, source/citation and usage UI. New Demo remains AI off; no model quality claim |

The synthetic initial users/Customer A/B/site/equipment/stock were set up through native acceptance commands before intake (`demo-adopt-002`), after proving no unexpected demo data. They were not all typed through GUI. Agreement and supplementary User/Customer C/Site C/Equipment C were genuinely created in GUI; supplementary master setup occurs after the core journey, not retroactively before it. Company configuration comes from the verified native provisioning profile. This distinction limits a strict claim of an entirely manual, unseeded onboarding-to-ERP setup.

Native Customer creation needs ERPNext `Sales Master Manager`. Tenant Admin has System Manager and configures that standard role in User → Roles & Permissions (steps83–84); System Manager alone had read-only Customer permission. This is actual initial tenant configuration, not a bypass or an invented default permission. Staff/customer fixture accounts keep their original roles. The one-time admin role configuration is included in the local demo instructions.

## Failed assertions and corrections

| Original row | Original mismatch / disposition |
|---|---|
| 07 | Harness expected license text “Đang có hiệu lực”; actual is “Đang hoạt động”. No-expiry behavior has independent HTTP/native proof. |
| 11 | Dashboard greets `customer`, not Customer organization name. Owned canary requests are visible; peer canaries absent. |
| 14 | Section is “Lịch sử tiến độ”, not “Tiến trình”. Request ID/subject were successfully created. |
| 21 | Generic Active label is “Đang xử lý”; record offers revoke and subsequently supplies valid entitlement. This wording is a minor usability issue. |
| 39 | Tech-specific button is “Bắt đầu lượt thực hiện”; generic catalog says “Bắt đầu lượt tác nghiệp”. |
| 55 | Finance source list shows source IDs, not `ACC-PART`; source dialog shows item before reconciliation. |
| 80 | Case-sensitive expected “Không có quyền” differed from actual “Bạn không có quyền truy cập…”. Protected subject absent. |
| 96 | Capture occurred before resume admission publication completed and showed nginx403; that row does not prove old-SID revocation. Recovery run verifies login required, then preserved closed request after fresh login. |

Other retained failures: first native Agreement save was client-blocked due date input format (ISO correction recorded before successful save); first invoice attempt used wrong fixture price list and returned417/“Select an enabled selling price list in the approved currency”. Correcting to `ACC Selling VND` succeeded. Neither error was hidden or resolved by weakening validation. Independent native ledger reconciliation is [mapped here](../final-delivery/module-coverage.md).
