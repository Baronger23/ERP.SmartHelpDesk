/* Chrome UI acceptance on the synthetic SHD Demo company. Creates QA records. */
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const base = 'http://shd.localhost:8000';
const privateDir = '\\\\wsl.localhost\\Ubuntu\\home\\frappe\\frappe-bench\\sites\\shd.localhost\\private\\files';
const load = name => JSON.parse(fs.readFileSync(path.join(privateDir, name), 'utf8'));
const { accounts } = load('demo_access.json');
const demo = load('shd_demo_v1.json');
const output = path.resolve(process.env.SHD_UI_OUTPUT || 'output/playwright/chrome-retest/business');
fs.mkdirSync(output, { recursive: true });
const tag = 'QA Chrome ' + Date.now();
const report = { browser: 'Chrome', scope: 'SHD Demo', tag, flows: [], commands: [], pageErrors: [] };
const pages = {};
const now = Date.now();
const localISO = time => new Date(time + 7 * 3600000).toISOString().slice(0, 16);
const day = delta => new Date(now + delta * 86400000).toISOString().slice(0, 10);
const item = 'DEMO-FILTER-001';
const store = 'DEMO Kho chính - SDM';
const quarantine = 'DEMO Kho cách ly - SDM';
let browser, currentPage;

async function login(role) {
  if (pages[role]) return pages[role];
  const account = accounts.find(row => row.role === role);
  const context = await browser.newContext({ timezoneId: 'Asia/Ho_Chi_Minh' });
  const page = await context.newPage();
  currentPage = page;
  page.on('pageerror', error => report.pageErrors.push({ role, route: page.url(), error: error.stack }));
  await page.goto(base + '/login');
  await page.getByRole('textbox', { name: 'Email', exact: true }).fill(account.username);
  await page.getByRole('textbox', { name: 'Password', exact: true }).fill(account.password);
  await page.getByRole('button', { name: 'Continue', exact: true }).click();
  await page.waitForURL(url => url.pathname !== '/login');
  pages[role] = page;
  return page;
}

function waitCommand(page, name) {
  return page.waitForResponse(response => {
    const request = response.request();
    if (request.method() !== 'POST') return false;
    const args = new URLSearchParams(request.postData() || '');
    return (request.url().endsWith('smart_helpdesk.api.execute') ||
      args.get('cmd') === 'smart_helpdesk.api.execute') && args.get('command') === name;
  }, { timeout: 12000 });
}

async function clickCommand(page, button, name, role) {
  const [response] = await Promise.all([waitCommand(page, name), button.click()]);
  const body = await response.json();
  if (!response.ok() || !body.message) {
    const messages = JSON.parse(body._server_messages || '[]').map(row => JSON.parse(row).message);
    throw new Error([name, response.status(), body.exc_type, ...messages].join(' | '));
  }
  const result = body.message;
  report.commands.push({ name, role, document: result.name, status: result.status });
  console.log(role + ' → ' + name + ' → ' + (result.status || result.name));
  return result;
}

async function request(page, title) {
  currentPage = page;
  await page.goto(base + '/shd_portal');
  await page.locator('#intake select[name=equipment] option').first().waitFor({ state: 'attached' });
  await page.locator('#intake textarea').fill(title);
  const result = await clickCommand(page, page.getByRole('button', { name: 'Gửi yêu cầu', exact: true }),
    'receive_request', 'customer.a');
  await page.locator('#detail').getByRole('heading', { name: title, exact: true }).waitFor();
  return result.name;
}

async function desk(role, route, command, values) {
  const page = await login(role);
  currentPage = page;
  await page.goto(base + '/desk/' + route);
  const operation = page.getByRole('button', { name: 'Thao tác nghiệp vụ', exact: true }).last();
  await operation.click({ timeout: 15000 });
  await page.locator('.modal:visible select[data-fieldname=command]').selectOption(command);
  await page.getByRole('button', { name: 'Tiếp tục', exact: true }).click();
  const submit = page.getByRole('button', { name: 'Ghi nhận', exact: true }).last();
  await submit.waitFor();
  await page.waitForFunction(() => window.cur_dialog?.get_primary_btn()?.text().trim() === 'Ghi nhận');
  // Populate the visible Frappe controls, including nested grid rows. Submit
  // by clicking the same dialog button a Desk user uses.
  await page.evaluate(async fields => {
    const dialog = window.cur_dialog;
    for (const [key, value] of Object.entries(fields)) {
      const control = dialog.get_field(key);
      if (!control) throw Error('Missing dialog control ' + key);
      if (Array.isArray(value)) {
        control.df.data = value;
        control.grid.refresh();
      } else {
        let timeout;
        try {
          await Promise.race([
            dialog.set_value(key, value),
            new Promise((_, reject) => {
              timeout = setTimeout(() => reject(Error('Dialog field did not finish validation: ' + key)), 6000);
            })
          ]);
        } finally {
          clearTimeout(timeout);
        }
      }
    }
  }, values);
  const result = await clickCommand(page, submit, command, role);
  await submit.waitFor({ state: 'hidden' });
  if (result.doctype && result.name) {
    await page.waitForFunction(({ doctype, name, revision }) => {
      const route = window.frappe?.get_route?.();
      const rendered = window.cur_frm?.doc;
      return route?.[0] === 'Form' && rendered?.doctype === doctype && rendered.name === name &&
        (revision === undefined || rendered.revision === revision);
    }, result, { timeout: 15000 });
  }
  return result;
}

async function doc(page, route, name) {
  await page.goto(base + '/desk/' + route + '/' + name);
  await page.waitForFunction(id => window.cur_frm?.doc?.name === id, name, { timeout: 15000 });
  return page.evaluate(() => window.cur_frm.doc);
}

async function triage(requestId, label) {
  const route = 'shd-request/' + requestId;
  await desk('dispatch', route, 'triage', {
    request: requestId, priority: 'Medium', reason: tag, owner: 'demo.dispatch@example.invalid',
    agreement: demo.agreements[0]
  });
  const req = await doc(pages.dispatch, 'shd-request', requestId);
  assert(req.incident && req.response_due && req.restoration_due);
  const wo = await desk('dispatch', route, 'create_work_order', {
    origin_kind: 'INCIDENT', origin: req.incident, scope_text: label, package_key: 'MAIN',
    required_for_restoration: 1
  });
  return wo.name;
}

async function assign(wo, offset) {
  const technician = 'demo.tech@example.invalid';
  const otherOrders = await list(pages.dispatch, 'SHD Work Order', {
    technician,
    status: ['not in', ['Closed', 'Cancelled']],
    scheduled_end: ['>', day(0) + ' 00:00:00']
  }, ['name', 'scheduled_start', 'scheduled_end']);
  let starts_at, ends_at;
  for (let delta = offset; delta < offset + 20; delta++) {
    const start = day(delta) + ' 10:00:00';
    const end = day(delta) + ' 11:00:00';
    if (otherOrders.some(row => row.name !== wo && row.scheduled_start < end && row.scheduled_end > start)) continue;
    starts_at = start;
    ends_at = end;
    break;
  }
  assert(starts_at, 'No free demo technician slot in the next 20 candidate days');
  return desk('dispatch', 'shd-work-order/' + wo, 'assign', {
    work_order_id: wo, technician, required_skill: 'compressor', starts_at, ends_at
  });
}

async function fieldWork(wo, command, values) {
  const role = 'tech';
  const page = await login(role);
  currentPage = page;
  await page.goto(base + '/shd_work');
  const card = page.locator('#work-list article').filter({ has: page.getByRole('link', { name: 'Xem hồ sơ ' + wo, exact: true }) });
  await card.getByRole('button', { name: 'Ghi nhận thực hiện' }).click();
  const form = page.locator('#work-form');
  await form.locator('[name=command]').selectOption(command);
  for (const [key, value] of Object.entries(values)) {
    const locator = form.locator('[name=' + key + ']');
    if (await locator.evaluate(el => el.tagName === 'SELECT')) await locator.selectOption(value);
    else await locator.fill(value);
  }
  return clickCommand(page, form.getByRole('button', { name: 'Ghi nhận', exact: true }), command, role);
}

async function portalDetail(page, title) {
  await page.goto(base + '/shd_portal');
  await page.locator('#requests').getByRole('button', { name: new RegExp(title) }).click();
  await page.locator('#detail').getByRole('heading', { name: title, exact: true }).waitFor();
}

async function repair() {
  const customer = await login('customer.a');
  if (process.env.SHD_UI_RESUME_REPAIR) {
    const requestId = process.env.SHD_UI_RESUME_REPAIR;
    const dispatch = await login('dispatch');
    const req = await doc(dispatch, 'shd-request', requestId);
    assert(req.subject.startsWith('QA Chrome ') && req.status === 'Accepted');
    const [source] = await list(dispatch, 'SHD Work Source', { incident: req.incident }, ['name']);
    const [work] = await list(dispatch, 'SHD Work Order', { source: source.name }, ['name', 'estimate']);
    return finishRepair(customer, req.subject, requestId, work.name, work.estimate);
  }
  const title = tag + ' sửa chữa';
  const requestId = await request(customer, title);
  const other = await login('customer.b');
  await other.goto(base + '/shd_portal');
  await other.locator('#requests button').first().waitFor();
  assert(!(await other.locator('#requests').innerText()).includes(title));
  const wo = await triage(requestId, title);
  const estimate = await desk('accounting', 'shd-work-order/' + wo, 'propose_estimate', {
    work_order_id: wo, lines: [{ item, quantity: 1, rate: 150000 }], currency: 'VND',
    expires_at: day(10) + ' 12:00:00'
  });
  await portalDetail(customer, title);
  await clickCommand(customer, customer.getByRole('button', { name: 'Duyệt chi phí', exact: true }), 'decide_estimate', 'customer.a');
  await desk('dispatch', 'shd-work-order/' + wo, 'declare_materials', {
    work_order_id: wo, requirements: [{ item, warehouse: store, quantity: 1 }]
  });
  const hold = await desk('keeper', 'shd-work-order/' + wo, 'reserve', {
    work_order_id: wo, item, warehouse: store, quantity: '1', expires_at: day(20) + ' 12:00:00'
  });
  await assign(wo, 4);
  const visit = await fieldWork(wo, 'start_visit', { occurred_at: localISO(now - 3600000) });
  const used = await fieldWork(wo, 'consume', { visit: visit.name, reservation: hold.name, quantity: '1' });
  await fieldWork(wo, 'finish_visit', {
    visit: visit.name, outcome: 'QA Chrome kiểm tra lọc', evidence: 'QA áp suất ổn định',
    occurred_at: localISO(now - 600000)
  });
  await fieldWork(wo, 'log_time', { visit: visit.name, hours: '0.25', billable_hours: '0' });
  await fieldWork(wo, 'restore', { outcome: 'QA áp suất ổn định', metric: 'pressure_bar', value: '8',
    occurred_at: localISO(now - 300000) });
  await portalDetail(customer, title);
  customer.once('dialog', dialog => dialog.accept(tag + ' đã kiểm tra'));
  await customer.getByRole('button', { name: 'Nghiệm thu', exact: true }).click();
  await clickCommand(customer, customer.getByRole('button', { name: 'Xác nhận nghiệm thu', exact: true }), 'accept_work', 'customer.a');
  await desk('accounting', 'shd-material-use/' + used.name, 'reconcile_charge', {
    source_type: 'Material', source_name: used.name, item, rate: 150000, billing_policy: 'Billable'
  });
  return finishRepair(customer, title, requestId, wo, estimate.name);
}

async function finishRepair(customer, title, requestId, wo, estimate) {
  const invoice = await desk('accounting', 'shd-work-order/' + wo, 'prepare_invoice', {
    work_order_id: wo, selling_price_list: 'DEMO Selling VND'
  });
  const finalInvoice = await doc(pages.accounting, 'sales-invoice', invoice.name);
  assert.equal(finalInvoice.docstatus, 0);
  assert.equal(finalInvoice.update_stock, 0);
  assert.equal(finalInvoice.grand_total, 150000);
  await desk('dispatch', 'shd-request/' + requestId, 'close_request', { request: requestId, reason: tag });
  const closed = await doc(pages.dispatch, 'shd-request', requestId);
  assert.equal(closed.status, 'Closed');
  await portalDetail(customer, title);
  await customer.locator('#detail').screenshot({ path: path.join(output, 'portal-closed.png') });
  return { request: requestId, workOrder: wo, estimate, invoice: invoice.name, invoiceTotal: 150000 };
}

async function purchase() {
  const customer = await login('customer.a');
  const title = tag + ' mua vật tư';
  const requestId = await request(customer, title);
  const wo = await triage(requestId, title);
  const spare = 'DEMO-BEARING-001';
  const demand = await desk('purchase', 'shd-work-order/' + wo, 'create_demand', {
    work_order_id: wo, item: spare, warehouse: store, quantity: '20', needed_at: day(5)
  });
  const route = 'shd-demand/' + demand.name;
  const mr = await desk('purchase', route, 'requisition', { demand: demand.name });
  assert(mr.material_request && mr.docstatus === 0);
  const po = await desk('purchase', route, 'prepare_purchase_order', {
    demand: demand.name, supplier: 'DEMO - Phụ tùng Việt', rate: 350000, delivery_date: day(5)
  });
  await desk('manager', route, 'approve_purchase_order', {
    demand: demand.name, binding_hash: po.binding_hash, reason: tag
  });
  const result = await desk('keeper', route, 'receive_purchase', {
    demand: demand.name, accepted_quantity: '1', rejected_quantity: '1', rejected_warehouse: quarantine
  });
  assert(result.purchase_receipt);
  const receipt = await doc(pages.keeper, 'purchase-receipt', result.purchase_receipt);
  assert.equal(receipt.docstatus, 1);
  assert(receipt.items.some(row => row.qty === 1 && row.warehouse === store && row.rejected_qty === 1 &&
    row.rejected_warehouse === quarantine));
  await pages.keeper.screenshot({ path: path.join(output, 'purchase-receipt.png') });
  return { workOrder: wo, demand: demand.name, mr: mr.material_request, po: po.purchase_order, receipt: receipt.name };
}

async function pm() {
  const manager = await login('manager');
  const existing = await doc(manager, 'shd-pm-occurrence', demo.cases.pm_finding_to_repair.occurrence);
  const next = await list(manager, 'SHD PM Occurrence', { plan: existing.plan }, ['period_key']);
  const ordinal = String(Math.max(...next.map(row => Number(row.period_key))) + 1);
  const generated = await desk('dispatch', 'shd-pm-plan/' + existing.plan, 'generate_pm', {
    plan: existing.plan, period_key: ordinal
  });
  const occurrence = generated.name;
  const [source] = await list(manager, 'SHD Work Source', { pm_occurrence: occurrence }, ['name']);
  const [work] = await list(manager, 'SHD Work Order', { source: source.name, package_key: 'PM_MAIN' }, ['name']);
  await assign(work.name, 6);
  const visit = await fieldWork(work.name, 'start_visit', { occurred_at: localISO(now - 3600000) });
  await fieldWork(work.name, 'finish_visit', { visit: visit.name, outcome: 'QA PM checklist', evidence: 'QA đọc số rung',
    occurred_at: localISO(now - 600000) });
  const done = await desk('tech', 'shd-pm-occurrence/' + occurrence, 'complete_pm', {
    occurrence, occurred_at: day(0) + ' 00:01:00',
    observations: [
      { key: 'pressure', result: 'Passed', unit: 'bar', value: 8 },
      { key: 'vibration', result: 'Abnormal', unit: 'mm/s', value: 7.2 },
      { key: 'visual', result: 'Passed' }
    ],
    findings: [{ description: tag + ' PM rung bất thường', severity: 'High',
      service_owner: 'demo.dispatch@example.invalid', due_at: day(5) + ' 12:00:00' }]
  });
  assert.equal(done.status, 'Completed');
  const finding = done.findings[0];
  assert(finding);
  await desk('dispatch', 'shd-finding/' + finding, 'classify_finding', { finding, disposition: 'Repair', reason: tag });
  const classified = await doc(pages.dispatch, 'shd-finding', finding);
  assert.equal(classified.status, 'Repair pending');
  assert(classified.incident);
  const repair = await desk('dispatch', 'shd-incident/' + classified.incident, 'create_work_order', {
    origin_kind: 'INCIDENT', origin: classified.incident, package_key: 'MAIN', scope_text: tag + ' xử lý rung'
  });
  assert.equal(repair.status, 'Planned');
  return { occurrence, workOrder: work.name, finding, repairIncident: classified.incident, repair: repair.name };
}

// Read existing records for assertion/link discovery. All mutations use UI.
async function list(page, doctype, filters, fields) {
  const response = await page.request.get(base + '/api/method/frappe.client.get_list', { params: {
    doctype, filters: JSON.stringify(filters), fields: JSON.stringify(fields), limit_page_length: 100
  }});
  assert(response.ok(), 'Unable to verify ' + doctype);
  return (await response.json()).message;
}

async function kpi() {
  const result = await desk('manager', 'shd-kpi-snapshot', 'snapshot_kpis', {
    company: 'SHD Demo', period_start: day(-10) + ' 00:00:00', period_end: day(1) + ' 00:00:00'
  });
  const manager = pages.manager;
  const snapshot = await doc(manager, 'shd-kpi-snapshot', result.name);
  assert(snapshot.formula_version && snapshot.metrics);
  const receipts = await list(manager, 'SHD Command', { company: 'SHD Demo', status: 'Applied' }, ['name']);
  assert(receipts.length);
  return { snapshot: result.name, formulaVersion: snapshot.formula_version, visibleAppliedReceipt: receipts[0].name };
}

async function run(label, flow) {
  const selected = process.argv.slice(2);
  if (selected.length && !selected.includes(label)) return;
  try {
    const result = await flow();
    report.flows.push({ label, pass: true, result });
  } catch (error) {
    console.error(label + ': ' + error.message);
    const failure = { label, pass: false, error: error.message, route: currentPage?.url() };
    if (currentPage) {
      failure.dialog = await currentPage.locator('.modal:visible').last().innerText({ timeout: 800 }).catch(() => '');
      await currentPage.screenshot({ path: path.join(output, label + '-failure.png') }).catch(() => {});
    }
    report.flows.push(failure);
  } finally {
    fs.writeFileSync(path.join(output, 'business-ui.json'), JSON.stringify(report, null, 2) + '\n');
  }
}

(async () => {
  browser = await chromium.launch({ channel: 'chrome', headless: true });
  await run('request-to-invoice', repair);
  await run('purchase-to-quarantine', purchase);
  await run('pm-to-repair', pm);
  await run('kpi-and-audit', kpi);
  assert(report.flows.length, 'No matching flow names');
  report.success = report.flows.every(flow => flow.pass) && !report.pageErrors.length;
  fs.writeFileSync(path.join(output, 'business-ui.json'), JSON.stringify(report, null, 2) + '\n');
  process.exitCode = report.success ? 0 : 1;
})().finally(() => browser?.close());
