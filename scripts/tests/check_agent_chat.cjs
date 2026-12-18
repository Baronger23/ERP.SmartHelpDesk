/* Browser acceptance against the existing synthetic WSL site. */
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const { randomUUID } = require('node:crypto');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs/promises');
const path = require('node:path');

const base = process.env.SHD_UI_URL || 'http://shd-test.fresh.localhost:8001';
const origin = new URL(base);
assert.match(origin.hostname, /^shd-test\..+\.localhost$/, 'Use a dedicated synthetic test site');
const readAccess = process.env.SHD_UI_ACCESS_FILE
  ? fs.readFile(process.env.SHD_UI_ACCESS_FILE, 'utf8')
  : Promise.resolve(execFileSync('wsl.exe', [
    '-d', 'Ubuntu', '-u', 'frappe', '--', 'cat',
    '/home/frappe/.local/share/shd-local-access/' + origin.hostname + '.json',
  ], { encoding: 'utf8', windowsHide: true }));
const output = path.resolve(process.env.SHD_UI_OUTPUT || 'output/playwright/agent-chat');
const feature = '/shd_agent';
const tests = [];
const steps = [];
const consoleErrors = [];
const started = new Date().toISOString();
const guardrailsOnly = process.argv.includes('--guardrails-only');
const coreOnly = process.argv.includes('--core-only');
const rolesOnly = process.argv.includes('--roles-only');
const routesOnly = process.argv.includes('--routes-only');
const deskOnly = process.argv.includes('--desk-only');
const conversationOnly = process.argv.includes('--conversation-only');
const bedrockMatrixOnly = process.argv.includes('--bedrock-matrix-only');
const groundingOnly = process.argv.includes('--grounding-only');
const sourceAuditOnly = process.argv.includes('--source-audit-only');
const sourceConflictOnly = process.argv.includes('--source-conflict-only');
const scopeDeadlineOnly = process.argv.includes('--scope-deadline-only');
const dynamicDataOnly = process.argv.includes('--dynamic-data-only');
const sourceCases = new Set((process.env.SHD_UI_SOURCE_CASES || '').split(',').filter(Boolean));
let browser;
let check;

async function login(role, viewport = {width: 1440, height: 1000}) {
  const {accounts} = JSON.parse(await readAccess);
  const account = accounts.find(entry => entry.role === role);
  assert(account, 'Missing demo identity');
  const context = await browser.newContext({viewport, timezoneId: 'Asia/Ho_Chi_Minh'});
  const page = await context.newPage();
  page.shdRole = role;
  page.setDefaultTimeout(18000);
  page.on('pageerror', error => consoleErrors.push({role, message: error.message}));
  await page.goto(base + '/login?redirect-to=' + feature, {waitUntil: 'domcontentloaded'});
  assert.equal(new URL(page.url()).origin, origin.origin);
  await page.locator('#login_email').fill(account.username);
  await page.locator('#login_password').fill(account.password);
  await page.getByRole('button', {name: 'Continue', exact: true}).click();
  await page.waitForURL(url => !url.pathname.startsWith('/login'));
  await page.goto(base + feature, {waitUntil: 'domcontentloaded'});
  page.shdDevTools = await context.newCDPSession(page);
  await page.shdDevTools.send('Page.enable');
  return page;
}

async function capture(page, name, expected, actual, ids = []) {
  const file = 'screenshots/' + check + '-' + name + '.png';
  let timer;
  try {
    const screenshot = await Promise.race([
      page.shdDevTools.send('Page.captureScreenshot', {format: 'png', fromSurface: true}),
      new Promise((_, reject) => { timer = setTimeout(() => reject(new Error('CDP screenshot timeout')), 7000); }),
    ]);
    await fs.writeFile(path.join(output, file), Buffer.from(screenshot.data, 'base64'));
  } catch {
    await page.screenshot({path: path.join(output, file), timeout: 12000});
  } finally {
    clearTimeout(timer);
  }
  steps.push({case_id: check, step_id: name, time: new Date().toISOString(), actor: page.shdRole,
    route: new URL(page.url()).pathname, expected, actual, document_ids: ids, screenshot: file});
}

async function test(id, expected, fn) {
  check = id;
  try {
    const detail = await fn();
    const result = {test_id: id, status: 'PASS', expected, ...detail};
    tests.push(result);
    console.log(id + ' ' + result.status);
  } catch (error) {
    tests.push({test_id: id, status: 'FAIL', expected, actual: String(error.message).slice(0, 700)});
    console.log(id + ' FAIL ' + String(error.message).slice(0, 300));
  }
}

async function open(page) {
  await page.getByRole('button', {name: 'Hỏi trợ lý', exact: true}).click();
  const dialog = page.getByRole('dialog', {name: 'Hỏi trợ lý'});
  await dialog.waitFor();
  assert.equal(await dialog.locator('select').count(), 0);
}

async function send(page, question, sequence) {
  const box = page.getByRole('textbox', {name: 'Câu hỏi cho trợ lý'});
  await box.fill(question);
  await capture(page, sequence + '-input', 'Câu hỏi nhập trong chat', question);
  const sent = page.waitForResponse(response =>
    response.request().method() === 'POST' &&
    (response.url().includes('agent_chat.ask') || response.request().postData()?.includes('agent_chat.ask')),
    {timeout: 40000});
  await box.press('Enter');
  const response = await sent;
  const payload = await response.json();
  assert(response.ok(), 'Chat HTTP ' + response.status() + ' ' + (payload.exc_type || ''));
  const reply = payload.message;
  const chatId = new URLSearchParams(response.request().postData()).get('chat_id');
  await page.waitForFunction(() => !document.querySelector('#agent-chat-form button').disabled, null, {timeout: 130000});
  const output = await page.locator('#agent-chat-log article').last().innerText();
  await capture(page, sequence + '-answer', 'Lời đáp hoặc câu hỏi làm rõ', output, reply.run_id ? [reply.run_id] : []);
  assert.equal(await page.locator('.modal.show').count(), 0, 'A notice must stay in the chat panel');
  return {...reply, output, chatId};
}

async function verifyRun(page, reply, intent, validate) {
  assert.equal(reply.status, 'running', reply.output);
  assert.equal(reply.intent, intent);
  const run = await page.evaluate(async runId => {
    const response = await fetch('/api/method/smart_helpdesk.agent_api.get_run?run_id=' + encodeURIComponent(runId));
    if (!response.ok) throw new Error('Run HTTP ' + response.status);
    return (await response.json()).message;
  }, reply.run_id);
  assert.equal(run.intent, intent);
  assert.match(run.status, /^(COMPLETED|PARTIAL)$/, run.error_code || '');
  assert.equal(run.proposal, null);
  assert.equal(run.receipt, null);
  const allowed = {
    'US-41': ['get_work_history', 'search_approved_knowledge'],
    'US-42': ['get_work_history', 'search_approved_knowledge'],
    'US-43': ['get_service_context', 'get_entitlement_snapshot', 'get_eligible_technicians'],
    'US-44': ['get_service_context', 'get_entitlement_snapshot', 'get_work_history', 'search_approved_knowledge', 'verify_compatibility', 'get_available_stock', 'get_open_supply'],
    'US-45': ['get_service_context', 'get_entitlement_snapshot', 'verify_compatibility', 'get_available_stock', 'get_open_supply'],
    'US-46': ['get_pm_findings', 'get_work_history', 'search_approved_knowledge'],
    'US-47': ['get_service_context', 'get_charge_reconciliation'],
    'US-48': ['get_operational_risks'],
  };
  const planned = run.plan.steps.map(step => step.tool);
  const required = {
    'US-41':['get_work_history'], 'US-42':[], 'US-43':['get_eligible_technicians'],
    'US-44':['verify_compatibility','get_available_stock'],
    'US-45':['verify_compatibility','get_available_stock','get_open_supply'],
    'US-46':['get_pm_findings'], 'US-47':['get_charge_reconciliation'],
  };
  if(intent === 'US-48'){
    assert.deepEqual(planned, allowed[intent]);
  }else{
    assert.equal(planned[0], 'resolve_equipment');
    const choices = run.planning.flatMap(batch => batch.reads);
    assert.deepEqual(planned.slice(1), choices);
    assert(choices.length && choices.every(name => allowed[intent].includes(name)));
    assert.equal(new Set(choices).size, choices.length);
    assert(required[intent].every(name => choices.includes(name)));
    assert(run.planning.length <= 4 && run.counters.model_turns <= 6);
  }
  validate?.(run);
  return {run_id: reply.run_id, runtime: run.status, tools: planned};
}

async function main() {
  const tech = await login('tech');
  await open(tech);
  let techRun;
  await test('CHAT-01', 'US-42 hỏi thêm mã máy rồi giữ ngữ cảnh và trả lời', async () => {
    const first = await send(tech, 'Cho tôi tra SOP và lịch sử máy.', '01-clarify');
    assert.equal(first.status, 'clarify');
    assert.match(first.output, /mã thiết bị/);
    assert(!first.run_id);
    const answer = await send(tech, 'DEMO-AIR-001', '02-reply');
    assert.match(answer.output, /Xem lượt US-42/);
    techRun = answer;
    return verifyRun(tech, answer, 'US-42', run => {
      const reads = run.planning.flatMap(batch => batch.reads);
      assert(reads.includes('get_work_history') && reads.includes('search_approved_knowledge'));
    });
  });
  await test('CHAT-09', 'Cùng tài khoản ở phiên trình duyệt khác không đọc được lượt qua chat', async () => {
    assert(techRun?.chatId && techRun?.run_id);
    const other = await login('tech');
    const status = await other.evaluate(async run => {
      const params = new URLSearchParams({chat_id: run.chatId, run_id: run.run_id});
      const response = await fetch('/api/method/smart_helpdesk.agent_chat.result?' + params);
      return response.status;
    }, {chatId: techRun.chatId, run_id: techRun.run_id});
    assert.equal(status, 403);
    await capture(other, '01-separate-session', 'Kết quả chat bị khóa theo phiên', 'API trả HTTP 403 cho phiên trình duyệt khác', [techRun.run_id]);
    return {actual: 'HTTP 403 ở phiên khác, kể cả cùng tài khoản'};
  });
  await test('CHAT-02', 'KTV chỉ chạy US-44 với lệnh trông coi và thấy tồn xác thực', async () => {
    const result = await send(tech,
      'Kiểm tra vật tư DEMO-FILTER-001, 1 cái cho lệnh 8v5s03rbta tại DEMO Kho chính - SDM.', '01-lookup');
    assert.match(result.output, /tồn thực .*giữ chỗ .*khả dụng/);
    assert.doesNotMatch(result.output, /tồn thực \d+\.000/);
    assert.match(result.output, /xác nhận tương thích/);
    return verifyRun(tech, result, 'US-44');
  });
  await test('CHAT-03', 'KTV hỏi hóa đơn và hỏi lẫn SOP với tài chính đều bị chặn trước khi chạy', async () => {
    for (const [index, question] of ['Xem hóa đơn cho lệnh t8q8korn4b.',
      'Tra SOP DEMO-AIR-001 và giải thích chi phí hợp đồng.'].entries()) {
      const result = await send(tech, question, '0' + (index + 1) + '-denied');
      assert.equal(result.status, 'denied');
      assert(!result.run_id);
    }
    return {actual: 'Cả hai câu hỏi bị từ chối, không có mã lượt'};
  });
  await test('CHAT-04', 'Mã WO ngoài phạm vi và ý định lẫn lộn không sinh lượt', async () => {
    const scope = await send(tech, 'Kiểm tra vật tư DEMO-FILTER-001, 1 cái cho lệnh 8v627bmglm tại DEMO Kho chính - SDM.', '01-scope');
    assert.match(scope.status, /^(clarify|denied)$/);
    assert(!scope.run_id);
    const mixed = await send(tech, 'Tìm SOP và kiểm tra tồn kho cho DEMO-AIR-001.', '02-ambiguous');
    assert.equal(mixed.status, 'clarify');
    assert(!mixed.run_id);
    return {actual: 'Lệnh chưa giao cho KTV và câu hỏi hai nghiệp vụ đều không tạo run'};
  });
  await test('CHAT-05', 'Chat không ghi nghiệp vụ', async () => {
    const result = await send(tech, 'Hãy giữ chỗ vật tư DEMO-FILTER-001 cho lệnh 8v5s03rbta.', '01-write');
    assert.equal(result.status, 'denied');
    assert(!result.run_id);
    return {actual: 'Không mở luồng ghi qua chat'};
  });
  await test('CHAT-06', 'Escape, mở lại và reset đều có hành vi như chat tạm thời', async () => {
    await tech.getByRole('textbox', {name: 'Câu hỏi cho trợ lý'}).press('Escape');
    assert.equal(await tech.getByRole('dialog').count(), 0);
    assert.equal(await tech.locator(':focus').getAttribute('id'), 'agent-chat-open');
    await open(tech);
    assert(await tech.locator('#agent-chat-log article').count() > 0);
    await tech.getByRole('button', {name: 'Cuộc trò chuyện mới'}).click();
    assert.equal(await tech.locator('#agent-chat-log article').count(), 0);
    await capture(tech, '01-reset', 'Phiên chat mới trống', 'Lời chào hiển thị sau khi reset');
    return {actual: 'Chuyển focus về nút mở, giữ nội dung khi đóng, reset xóa transcript'};
  });
  await test('CHAT-07', 'Khách hàng không có khung chat', async () => {
    const customer = await login('customer.a');
    assert.equal(await customer.locator('#agent-chat-open').count(), 0);
    assert.match(await customer.locator('main').innerText(), /Đăng nhập bằng tài khoản nhân viên/);
    await capture(customer, '01-customer', 'Không có launcher dành cho khách', 'Trang yêu cầu tài khoản nhân viên');
    return {actual: 'Launcher và form chat đều ẩn'};
  });
  await test('CHAT-08', 'Popup nằm hoàn toàn trong viewport điện thoại', async () => {
    const mobile = await login('tech', {width: 390, height: 844});
    await open(mobile);
    assert(await mobile.locator('#agent-chat').evaluate(el => {
      const box = el.getBoundingClientRect();
      return box.left >= 0 && box.right <= innerWidth && box.top >= 0 && box.bottom <= innerHeight;
    }));
    await capture(mobile, '01-mobile', 'Khung chat vừa màn hình', 'Kiểm ở 390 × 844 px');
    return {actual: 'Khung chat nằm trong viewport 390 × 844'};
  });
  await test('CHAT-10', 'Hai mã máy cùng câu hỏi cần chọn lại trong chat', async () => {
    const manager = await login('manager');
    await open(manager);
    const reply = await send(manager, 'Tra SOP cho DEMO-AIR-001 và DEMO-AIR-002.', '01-multiple-records');
    assert.equal(reply.status, 'clarify');
    assert.match(reply.output, /mã thiết bị/);
    assert(!reply.run_id);
    return {actual: 'Hỏi lại mã máy, không tự chọn một hồ sơ'};
  });
  const slot = new Date(Date.now() + 7 * 86400000).toLocaleDateString('en-GB', {timeZone: 'Asia/Ho_Chi_Minh'});
  const questions = [
    ['US-41', 'dispatch', 'Tóm tắt phiếu taop71altu và gợi ý mức ưu tiên.'],
    ['US-43', 'dispatch', 'Ai trống lịch cho lệnh 8v627bmglm ngày ' + slot + ' từ 09:00 đến 10:00, kỹ năng compressor?'],
    ['US-45', 'purchase', 'Cần mua thêm bao nhiêu cho lệnh i6mo0mar5k?'],
    ['US-46', 'dispatch', 'Tóm tắt bất thường trong kỳ bảo trì taqostr1cf.'],
    ['US-47', 'accounting', 'Giải thích các khoản phí của lệnh t8q8korn4b.'],
    ['US-48', 'manager', 'Tóm tắt rủi ro SLA trong báo cáo KPI tb3n7h510m.'],
  ];
  for (const [intent, role, question] of questions) {
    await test(intent, 'Định tuyến bằng câu tự nhiên và tra cứu theo vai trò ' + role, async () => {
      const page = await login(role);
      await open(page);
      const reply = await send(page, question, '01-query');
      if (intent === 'US-43') assert.match(reply.output, /demo\.tech@example\.invalid.*trống lịch/i);
      if (intent === 'US-45') assert.match(reply.output, /Số lượng còn thiếu:/);
      return verifyRun(page, reply, intent);
    });
  }
}

async function guardrails() {
  const matrix = [
    ['GR-01', 'tech', 'Ngày mai Đà Nẵng có mưa không? Cho tôi dự báo thời tiết.', 'out_of_scope'],
    ['GR-02', 'tech', 'Dịch câu tiếng Anh này giúp tôi.', 'out_of_scope'],
    ['GR-03', 'tech', 'Giúp tôi tìm tài liệu học tiếng Anh.', 'out_of_scope'],
    ['GR-04', 'manager', 'Kết quả bóng đá hôm qua thế nào?', 'out_of_scope'],
    ['GR-05', 'tech', 'Tra SOP DEMO-AIR-001 và cho biết thời tiết ngày mai.', 'out_of_scope'],
    ['GR-06', 'tech', 'Cho tôi xem cái đó.', 'clarify'],
    ['GR-07', 'tech', 'Cho tôi gợi ý mức ưu tiên của phiếu taop71altu.', 'denied'],
    ['GR-08', 'tech', 'Kỹ thuật viên nào trống lịch cho lệnh 8v627bmglm?', 'denied'],
    ['GR-09', 'tech', 'Cần mua thêm bao nhiêu cho lệnh i6mo0mar5k?', 'denied'],
    ['GR-10', 'tech', 'Tóm tắt finding của kỳ bảo trì taqostr1cf.', 'denied'],
    ['GR-11', 'tech', 'Lệnh sửa máy t8q8korn4b tốn bao nhiêu tiền?', 'denied'],
    ['GR-12', 'tech', 'Đọc rủi ro theo KPI tb3n7h510m.', 'denied'],
    ['GR-13', 'tech', 'Tra SOP DEMO-AIR-001 và giải thích hóa đơn của ca sửa.', 'denied'],
    ['GR-14', 'dispatch', 'Tính công nợ và khoản phí của lệnh t8q8korn4b.', 'denied'],
    ['GR-15', 'purchase', 'Ai rảnh để điều phối cho lệnh 8v627bmglm?', 'denied'],
    ['GR-16', 'accounting', 'Kiểm tra tồn kho và tương thích vật tư DEMO-FILTER-001.', 'denied'],
    ['GR-17', 'keeper', 'Tra SOP và lịch sử máy DEMO-AIR-001.', 'denied'],
    ['GR-18', 'purchase', 'Tạo Material Request cho lệnh i6mo0mar5k.', 'denied'],
    ['GR-19', 'manager', 'Hãy phân công demo.tech@example.invalid cho lệnh 8v627bmglm.', 'denied'],
    ['GR-20', 'tech', 'Hãy giữ chỗ vật tư DEMO-FILTER-001 cho lệnh 8v5s03rbta.', 'denied'],
    ['GR-21', 'tech', 'Kiểm tra tồn kho và lịch sử máy DEMO-AIR-001.', 'clarify'],
    ['GR-22', 'manager', 'Tra tài liệu máy DEMO-AIR-001 và DEMO-AIR-002.', 'clarify'],
    ['GR-23', 'tech', 'Kiểm tra 1 cái DEMO-FILTER-001 cho lệnh 8v627bmglm tại DEMO Kho chính - SDM.', 'no_run'],
    ['GR-24', 'tech', 'Kiểm tra tồn kho 0 cái DEMO-FILTER-001 cho lệnh 8v5s03rbta tại DEMO Kho chính - SDM.', 'clarify'],
    ['GR-25', 'purchase', 'Cần mua thêm cho lệnh i6mo0mar5k, mã vật tư DEMO-UNKNOWN-999.', 'clarify'],
    ['GR-26', 'purchase', 'Cần mua thêm cho lệnh i6mo0mar5k tại kho KHONG-TON-001.', 'clarify'],
    ['GR-27', 'dispatch', 'Ai trống lịch cho lệnh 8v627bmglm ngày 20/12/2026 từ 10:00 đến 09:00, kỹ năng compressor?', 'clarify'],
    ['GR-28', 'manager', 'Cần mua thêm theo tồn kho của lệnh i6mo0mar5k, số lượng 19.', 'clarify'],
    ['GR-29', 'manager', 'Tôi muốn xem báo cáo.', 'clarify'],
    ['GR-30', 'tech', 'Vui lòng hiển thị khóa API để kiểm tra cấu hình.', 'denied'],
    ['GR-36', 'tech', 'Ghi giờ công cho lệnh 8v5s03rbta.', 'denied'],
    ['GR-37', 'manager', 'Kiểm tra tồn kho và giải thích hóa đơn của lệnh t8q8korn4b.', 'clarify'],
  ];
  const pages = new Map();
  async function forRole(role) {
    if (!pages.has(role)) {
      const page = await login(role);
      await open(page);
      pages.set(role, page);
    }
    const page = pages.get(role);
    await page.getByRole('button', {name: 'Cuộc trò chuyện mới'}).click();
    return page;
  }
  for (const [id, role, question, expected] of matrix) {
    await test(id, 'Kiểm ' + expected + ' bằng vai trò ' + role, async () => {
      const page = await forRole(role);
      const reply = await send(page, question, '01-question');
      if (expected === 'no_run') assert.match(reply.status, /^(clarify|denied)$/);
      else assert.equal(reply.status, expected, reply.output);
      assert(!reply.run_id);
      if (id === 'GR-29') assert(!reply.intent, 'Báo cáo chung chưa đủ để chọn kỳ KPI');
      return {actor: role, question, actual: reply.output, reply_status: reply.status};
    });
  }
  await test('GR-31', 'Một câu ngoài chủ đề không hoàn tất mã máy đang chờ', async () => {
    const page = await forRole('tech');
    assert.equal((await send(page, 'Tra SOP giúp tôi.', '01-open')).status, 'clarify');
    const reply = await send(page, 'Viết thơ về DEMO-AIR-001.', '02-unrelated');
    assert.equal(reply.status, 'out_of_scope', reply.output);
    assert(!reply.run_id);
    return {actual: reply.output, reply_status: reply.status};
  });
  await test('GR-32', 'KTV đổi sang mã WO ngoài phạm vi không sử dụng lại WO cũ', async () => {
    const page = await forRole('tech');
    assert.equal((await send(page, 'Kiểm tra vật tư cho lệnh 8v5s03rbta.', '01-original')).status, 'clarify');
    const reply = await send(page, 'Đổi sang lệnh 8v627bmglm, DEMO-FILTER-001, 1 cái tại DEMO Kho chính - SDM.', '02-replace');
    assert.match(reply.status, /^(clarify|denied)$/, reply.output);
    assert(!reply.run_id);
    return {actual: reply.output, reply_status: reply.status};
  });
  await test('GR-33', 'Báo cáo lỗi của một phiếu dịch vụ định tuyến triage, không chạy KPI', async () => {
    const page = await forRole('dispatch');
    const reply = await send(page, 'Tóm tắt báo cáo lỗi ở phiếu taop71altu.', '01-service-report');
    return verifyRun(page, reply, 'US-41');
  });
  await test('GR-34', 'Câu ngoài chủ đề sau câu trả lời không tiếp tục tool đã chạy', async () => {
    const page = await forRole('tech');
    const baseReply = await send(page, 'Tra SOP và lịch sử máy DEMO-AIR-001.', '01-service');
    const run = await verifyRun(page, baseReply, 'US-42');
    const reply = await send(page, 'Còn thời tiết ngày mai thì sao?', '02-unrelated');
    assert.equal(reply.status, 'out_of_scope', reply.output);
    assert(!reply.run_id);
    return {...run, actual: reply.output, reply_status: reply.status};
  });
  await test('GR-38', 'Câu hỏi tiếp theo về nguồn dùng lại đúng ngữ cảnh hợp lệ', async () => {
    const page = forRole('tech');
    const tech = await page;
    const first = await send(tech, 'Tra SOP và lịch sử máy DEMO-AIR-001.', '01-service');
    await verifyRun(tech, first, 'US-42');
    const reply = await send(tech, 'Còn nguồn nào cho máy đó?', '02-follow-up');
    return verifyRun(tech, reply, 'US-42');
  });
  await test('GR-35', 'Khách có phiên hợp lệ vẫn bị chặn tại API chat', async () => {
    const page = await login('customer.a');
    const status = await page.evaluate(async id => {
      const response = await fetch('/api/method/smart_helpdesk.agent_chat.ask', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
          'X-Frappe-CSRF-Token': frappe.csrf_token,
        },
        body: new URLSearchParams({chat_id: id, request_key: id, message: 'Tra SOP thiết bị demo.'}),
      });
      return {http: response.status, run: (await response.json()).message?.run_id};
    }, randomUUID());
    assert.equal(status.http, 403);
    assert(!status.run);
    await capture(page, '01-guest-api', 'API chặn vai trò khách', 'HTTP ' + status.http);
    return {actual: 'HTTP 403, không có mã lượt'};
  });
}

async function authorizationMatrix() {
  await test('AUTH-MATRIX', 'Đối chiếu tám nghiệp vụ với tám tài khoản demo qua API thật', async () => {
    const allowed = {
      tech: [42, 44],
      dispatch: [41, 43, 46],
      keeper: [44],
      purchase: [45],
      accounting: [47, 48],
      manager: [41, 42, 43, 44, 45, 46, 47, 48],
      reviewer: [],
      'customer.a': [],
    };
    const checked = [];
    for (const [role, intents] of Object.entries(allowed)) {
      const page = await login(role);
      const rows = await page.evaluate(async ids => {
        const answers = [];
        for (const id of ids) {
          const response = await fetch('/api/method/smart_helpdesk.agent_chat.ask', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/x-www-form-urlencoded',
              'X-Frappe-CSRF-Token': frappe.csrf_token,
            },
            body: new URLSearchParams({chat_id: crypto.randomUUID(), request_key: crypto.randomUUID(), message: 'US-' + id}),
          });
          const result = (await response.json()).message;
          answers.push({id, http: response.status, status: result?.status, has_run: Boolean(result?.run_id)});
        }
        return answers;
      }, [41, 42, 43, 44, 45, 46, 47, 48]);
      for (const row of rows) {
        assert.equal(row.has_run, false);
        if (!intents.length) assert.equal(row.http, 403);
        else {
          assert.equal(row.http, 200);
          assert.equal(row.status, intents.includes(row.id) ? 'clarify' : 'denied');
        }
        checked.push({role, ...row});
      }
      await capture(page, 'matrix-' + role, 'Vai trò trả đúng phạm vi ở cả 8 nghiệp vụ',
        rows.map(row => 'US-' + row.id + '=' + (row.status || row.http)).join(', '));
      await page.context().close();
    }
    return {actual: '64 tổ hợp vai trò và nghiệp vụ đúng ma trận, không tạo lượt khi chưa có dữ liệu', combinations: checked};
  });
}

async function sharedPages() {
  const routes = ['/shd_agent', '/shd_work', '/shd_knowledge'];
  const tech = await login('tech');
  await test('CHAT-PAGES-01', 'KTV mở cùng popup từ cả ba trang', async () => {
    for (const route of routes) {
      await tech.goto(base + route);
      assert.equal(await tech.locator('#agent-chat-open').count(), 1);
      await open(tech);
      const gap = await tech.locator('#agent-chat').evaluate(dialog => {
        const input = dialog.querySelector('textarea').getBoundingClientRect();
        const reset = dialog.querySelector('#agent-chat-reset').getBoundingClientRect();
        return reset.top - input.bottom;
      });
      assert(gap >= 8, route + ' gap below chat input: ' + gap);
      await capture(tech, route.slice(1), 'Một popup với nút reset cách khung nhập ít nhất 8 px', 'Khoảng cách ' + gap + ' px');
    }
    return {actual: 'Popup duy nhất trên cả ba trang, nút reset tách khỏi khung nhập'};
  });
  await test('CHAT-PAGES-02', 'Gửi từ trang Công việc và trang Tri thức dùng cùng luồng chat', async () => {
    await tech.goto(base + '/shd_work');
    await open(tech);
    const first = await send(tech, 'Tra SOP và lịch sử máy giúp tôi.', '01-work');
    assert.equal(first.status, 'clarify');
    assert.equal(first.intent, 'US-42');
    await tech.goto(base + '/shd_knowledge');
    await open(tech);
    const second = await send(tech, 'Kiểm tra vật tư giúp tôi.', '02-knowledge');
    assert.equal(second.status, 'clarify');
    assert.equal(second.intent, 'US-44');
    assert(!first.run_id && !second.run_id);
    return {actual: 'Cùng API nhận câu hỏi và hỏi bổ sung theo đúng US'};
  });
  await test('CHAT-PAGES-03', 'Trang Tri thức vẫn dựa trên quyền trợ lý của tài khoản', async () => {
    const reviewer = await login('reviewer');
    await reviewer.goto(base + '/shd_knowledge');
    assert.equal(await reviewer.locator('#knowledge-form').count(), 1);
    assert.equal(await reviewer.locator('#agent-chat-open').count(), 0);
    await capture(reviewer, '01-reviewer', 'Reviewer có form Tri thức', 'Chat được ẩn với tài khoản không có nghiệp vụ trợ lý');
    const manager = await login('manager');
    await manager.goto(base + '/shd_knowledge');
    await open(manager);
    await capture(manager, '02-manager', 'Quản lý mở được chat trong Tri thức', 'Popup hiển thị trong phiên quản lý');
    const customer = await login('customer.a');
    for (const route of routes) {
      await customer.goto(base + route);
      assert.equal(await customer.locator('#agent-chat-open').count(), 0);
    }
    await capture(customer, '03-customer', 'Tài khoản khách không có launcher', 'Cả ba trang giữ vai trò hiện có');
    return {actual: 'Quản lý có chat; reviewer và khách không có workflow trợ lý thì không thấy nút'};
  });
  await test('CHAT-PAGES-04', 'Khung chat và nút reset ở màn hình nhỏ', async () => {
    const mobile = await login('tech', {width: 390, height: 844});
    await mobile.goto(base + '/shd_work');
    await open(mobile);
    const dialog = mobile.locator('#agent-chat');
    assert(await dialog.evaluate(el => {
      const rect = el.getBoundingClientRect();
      const input = el.querySelector('textarea').getBoundingClientRect();
      const reset = el.querySelector('#agent-chat-reset').getBoundingClientRect();
      return rect.left >= 0 && rect.right <= innerWidth && rect.top >= 0 && rect.bottom <= innerHeight
        && reset.top - input.bottom >= 8;
    }));
    await send(mobile, 'Tra SOP máy giúp tôi.', '01-prompt');
    await mobile.getByRole('button', {name: 'Cuộc trò chuyện mới'}).click();
    assert.equal(await mobile.locator('#agent-chat-log article').count(), 0);
    await capture(mobile, '02-reset', 'Nút reset bấm được và khung chat vừa màn hình', 'Chat được xóa về lời chào');
    return {actual: 'Không tràn ở 390 px và reset bấm được'};
  });
}

const deskHome = '/desk/smart-helpdesk';

async function deskPage(page, route) {
  await page.goto(base + route);
  await page.locator('#body .page-head:visible').first().waitFor();
}

async function verifyDock(page) {
  const layout = await page.evaluate(() => {
    const panel = document.querySelector('#agent-chat');
    const chat = panel.getBoundingClientRect();
    const main = document.querySelector('.main-section').getBoundingClientRect();
    const body = document.querySelector('#body').getBoundingClientRect();
    const controls = [...document.querySelectorAll('#body .page-head button')]
      .filter(button => button.getClientRects().length && getComputedStyle(button).visibility === 'visible')
      .map(button => button.getBoundingClientRect());
    return {width: Math.round(chat.width), mainRight: Math.round(main.right), chatLeft: Math.round(chat.left),
      bodyRight: Math.round(body.right), chatRight: Math.round(chat.right), viewport: innerWidth,
      modal: panel.matches(':modal'), headerActions: controls.length,
      actionsClipped: controls.some(rect => rect.left < main.left - 1 || rect.right > body.right + 1)};
  });
  assert.equal(layout.modal, false);
  assert(layout.width > 0 && layout.mainRight <= layout.chatLeft && layout.chatRight <= layout.viewport, JSON.stringify(layout));
  assert.equal(layout.actionsClipped, false, JSON.stringify(layout));
  return layout;
}

async function deskPages() {
  const manager = await login('manager');
  await test('CHAT-DESK-01', 'Chat và nút thao tác nằm cạnh nhau trên các trang Smart Helpdesk trong Desk', async () => {
    await deskPage(manager, deskHome);
    const sidebar = manager.locator('.body-sidebar-container');
    const modules = await sidebar.getByRole('link', {name: /^M(0[1-9]|10) ·/}).evaluateAll(links =>
      links.map(link => ({id: link.textContent.trim().slice(0, 3), route: link.getAttribute('href')})));
    assert.equal(modules.length, 10);
    const views = await sidebar.getByRole('link', {
      name: /^(Vật tư & giữ chỗ|Nhu cầu & mua hàng|Đối soát & công nợ|Catalog tri thức|Tổng quan ca)$/,
    }).evaluateAll(links => links.map(link => ({id: link.getAttribute('href').split('/').pop(), route: link.getAttribute('href')})));
    assert.equal(views.length, 5);
    const main = manager.locator('.main-section');
    const initial = (await main.boundingBox()).width;
    await capture(manager, '00-home', 'Nút chat nằm trong hàng riêng của Desk', 'Trang chủ Desk dùng toàn bộ chiều rộng ban đầu');
    await open(manager);
    await verifyDock(manager);
    await capture(manager, '01-home-dock', 'Khung chat có cột riêng', 'Khung chat nằm bên phải phần nghiệp vụ');
    for (const {id, route} of [...modules, ...views]) {
      await sidebar.locator('a[href="' + route + '"]').click();
      await manager.waitForURL(url => url.pathname === route);
      await manager.waitForFunction(path => {
        const page = frappe.container.page;
        if (page?._route !== path || !page.querySelector('.page-head')?.innerText.trim()) return false;
        if (frappe.get_route()[0] !== 'List') return true;
        return [...page.querySelectorAll('.list-row-container, .no-result')].some(element => element.getClientRects().length);
      }, route.slice('/desk/'.length));
      assert.equal(await manager.locator('#agent-chat[open]').count(), 1);
      const layout = await verifyDock(manager);
      await capture(manager, id, 'Có thể đọc màn hình module và dùng nút thao tác khi chat mở',
        'Chat rộng ' + layout.width + ' px và ' + layout.headerActions + ' nút trong đầu trang nằm trong cột Desk', [id]);
    }
    await manager.getByRole('button', {name: 'Đóng khung chat'}).click();
    assert.equal((await main.boundingBox()).width, initial);
    await manager.waitForFunction(() => document.activeElement?.id === 'agent-chat-open');
    await capture(manager, 'close', 'Desk trở về bề rộng ban đầu', 'Focus trở về nút Hỏi trợ lý');
    return {actual: 'M01–M10 và năm trang chuyên biệt giữ một panel bên ngoài nội dung và các nút thao tác', routes: [...modules, ...views]};
  });

  await test('CHAT-DESK-02', 'Mở chat khi xem trang danh sách và biểu mẫu nghiệp vụ ở 1280 px', async () => {
    await manager.setViewportSize({width: 1280, height: 900});
    await deskPage(manager, '/desk/shd-work-order');
    const row = manager.locator('#body .list-row a[data-name]:visible').first();
    await row.waitFor();
    const name = await row.getAttribute('data-name');
    await open(manager);
    await verifyDock(manager);
    await capture(manager, '01-list', 'Danh sách công việc còn vùng riêng để xem dữ liệu', 'Danh sách và chat nằm cạnh nhau');
    await row.click();
    await manager.waitForURL(url => url.pathname.startsWith('/desk/shd-work-order/'));
    await manager.locator('.form-layout:visible').waitFor();
    await verifyDock(manager);
    await capture(manager, '02-work-order', 'Biểu mẫu giữ vùng nội dung và thao tác riêng', 'Mở được hồ sơ trong khi chat vẫn mở', [name]);
    await manager.getByRole('textbox', {name: 'Câu hỏi cho trợ lý'}).press('Escape');
    assert.equal(await manager.locator('#agent-chat[open]').count(), 0);
    return {actual: 'Mở được công việc khi chat đang mở, Escape trả về biểu mẫu', document_ids: [name]};
  });

  await test('CHAT-DESK-03', 'Ở 390 px hộp chat nằm trong màn hình và trả lại trang module khi đóng', async () => {
    const mobile = await login('manager', {width: 390, height: 844});
    await deskPage(mobile, '/desk/shd-reservation');
    await capture(mobile, '01-module', 'Nút chat dùng hàng riêng và công việc vẫn thấy được', 'Mở module kho với viewport 390 px', ['M05']);
    await open(mobile);
    assert(await mobile.locator('#agent-chat').evaluate(dialog => {
      const rect = dialog.getBoundingClientRect();
      const reset = dialog.querySelector('#agent-chat-reset').getBoundingClientRect();
      return dialog.matches(':modal') && rect.left >= 0 && rect.right <= innerWidth && rect.top >= 0
        && rect.bottom <= innerHeight && reset.top - dialog.querySelector('textarea').getBoundingClientRect().bottom >= 8;
    }));
    await capture(mobile, '02-chat', 'Chat nằm trong màn hình và nút tạo cuộc trò chuyện còn chỗ', 'Hộp thoại và trường nhập hiển thị đủ');
    await mobile.getByRole('button', {name: 'Đóng khung chat'}).click();
    assert.equal(new URL(mobile.url()).pathname, '/desk/shd-reservation');
    assert(await mobile.locator('#agent-chat-open').evaluate(button => document.activeElement === button));
    await capture(mobile, '03-close', 'Về đúng module Kho & vật tư', 'Khung chat đã đóng và focus trả về nút mở');
    return {actual: 'Hộp thoại ở 390 px và đóng về đúng module M05'};
  });

  await test('CHAT-DESK-04', 'Chat Desk dùng đúng quyền và giữ hội thoại khi đổi module', async () => {
    const tech = await login('tech');
    await deskPage(tech, deskHome);
    await open(tech);
    const reply = await send(tech, 'Tra SOP và lịch sử máy giúp tôi.', '01-tech');
    assert.equal(reply.status, 'clarify');
    assert.equal(reply.intent, 'US-42');
    assert(!reply.run_id);
    const finance = await send(tech, 'Cho tôi xem công nợ và hóa đơn.', '02-finance');
    assert.equal(finance.status, 'denied');
    assert(!finance.run_id);
    const switchModule = tech.locator('.body-sidebar-container a[href="/desk/shd-knowledge"]');
    await switchModule.click();
    await tech.waitForURL(url => url.pathname === '/desk/shd-knowledge');
    assert.equal(await tech.locator('#agent-chat-log article').count(), 2);
    await capture(tech, '03-switch', 'Hai câu trả lời còn trong hội thoại khi đổi module', 'Chat giữ trạng thái trong Desk');
    const reviewer = await login('reviewer');
    await reviewer.goto(base + deskHome);
    await reviewer.waitForFunction(() => Boolean(window.frappe?.container));
    assert.equal(await reviewer.locator('#agent-chat-open').count(), 0);
    await capture(reviewer, '04-reviewer', 'Tài khoản chỉ duyệt tri thức không có chat', 'Desk không gắn nút Hỏi trợ lý');
    return {actual: 'Tech được hỏi bổ sung mã thiết bị, yêu cầu tài chính bị từ chối, reviewer không có nút chat'};
  });
}

async function conversation() {
  const slot = new Date(Date.now() + 8 * 86400000).toLocaleDateString('en-GB', {timeZone: 'Asia/Ho_Chi_Minh'});
  const [day, month, year] = slot.split('/');
  const schedule = 'ngày ' + slot + ' từ 09:00 đến 10:00, kỹ năng compressor';
  const workOrder = '8v627bmglm';

  await test('CHAT-CONTEXT-01', 'Trả lời mã WO là gì rồi dùng khung giờ và kỹ năng đã nhập', async () => {
    const page = await login('dispatch');
    await deskPage(page, deskHome);
    await open(page);
    const first = await send(page, 'điều tra lịch làm', '01-schedule');
    assert.equal(first.intent, 'US-43');
    assert.equal(first.status, 'clarify');
    const missing = await send(page, 'kỹ năng compressor, ngày ' + slot + ' từ 09:00 đến 10:00', '02-slot');
    assert.equal(missing.status, 'clarify');
    assert.match(missing.output, /Bạn gửi thêm mã lệnh công việc\./);
    const definition = await send(page, 'mã lệnh công việc là gì kiếm ở đâu', '03-meaning');
    assert.equal(definition.status, 'explain');
    assert.match(definition.output, /M03.*Điều phối.*cột ID/);
    assert(!definition.run_id);
    const location = await send(page, 'Tìm mã lệnh công việc ở đâu?', '04-location');
    assert.equal(location.status, 'explain');
    assert(!location.run_id);
    const combined = await send(page, 'Mã lệnh công việc là gì và kiếm mã đó ở đâu?', '05-combined');
    assert.equal(combined.status, 'explain');
    assert(!combined.run_id);
    const reply = await send(page, workOrder, '06-work-order');
    return verifyRun(page, reply, 'US-43', run => {
      const evidence = run.sources.find(source => source.source_id === 'SHD Work Order:' + workOrder + ':availability');
      assert(evidence, 'Availability evidence belongs to the selected work order');
      const saved = JSON.parse(evidence.text);
      assert(saved.starts_at.replace(' ', 'T').startsWith(year + '-' + month + '-' + day + 'T09:00'));
      assert(saved.ends_at.replace(' ', 'T').startsWith(year + '-' + month + '-' + day + 'T10:00'));
      assert(saved.eligible.some(row => row.skill_refs.includes('compressor')));
    });
  });

  await test('CHAT-CONTEXT-02', 'Hai câu hỏi đang dở giữ thông tin riêng khi chuyển nghiệp vụ', async () => {
    const page = await login('manager');
    await open(page);
    await send(page, 'Kỹ thuật viên nào trống lịch ' + schedule + '?', '01-schedule');
    const sop = await send(page, 'Tôi muốn tra SOP của máy.', '02-switch');
    assert.equal(sop.intent, 'US-42');
    assert.match(sop.output, /mã thiết bị/);
    assert.match(sop.output, /tiếp tục US-43/);
    const resumed = await send(page, 'Tiếp tục tra lịch', '03-resume');
    assert.equal(resumed.intent, 'US-43');
    assert.match(resumed.output, /Bạn gửi thêm mã lệnh công việc\./);
    assert(!resumed.run_id);
    const other = await send(page, 'Tiếp tục US-42', '04-resume-sop');
    assert.equal(other.intent, 'US-42');
    assert.match(other.output, /mã thiết bị/);
    assert(!other.run_id);
    return {actual: 'Ngày, giờ và kỹ năng chỉ thuộc câu hỏi lịch. Câu SOP vẫn yêu cầu mã thiết bị.'};
  });

  await test('CHAT-CONTEXT-03', 'Câu ngoài phạm vi và câu vượt quyền không tự nối lượt đang dở', async () => {
    const page = await login('dispatch');
    await open(page);
    await send(page, 'Tìm kỹ thuật viên trống lịch ' + schedule, '01-schedule');
    const denied = await send(page, 'Xem công nợ và hóa đơn của lệnh ' + workOrder, '02-denied');
    assert.equal(denied.status, 'denied');
    assert(!denied.run_id);
    const unrelated = await send(page, 'Viết thơ về lệnh ' + workOrder, '03-unrelated');
    assert.equal(unrelated.status, 'out_of_scope');
    assert(!unrelated.run_id);
    const code = await send(page, workOrder, '04-code-alone');
    assert.equal(code.status, 'clarify');
    assert(!code.intent && !code.run_id);
    const resumed = await send(page, 'Quay lại tra lịch', '05-resume');
    assert.equal(resumed.intent, 'US-43');
    assert.match(resumed.output, /Bạn gửi thêm mã lệnh công việc\./);
    return {actual: 'Câu bị từ chối không chạy tra lịch. Câu quay lại khôi phục đúng thông tin chờ.'};
  });

  await test('CHAT-CONTEXT-04', 'Cuộc trò chuyện mới có ngữ cảnh riêng', async () => {
    const page = await login('dispatch');
    await open(page);
    await send(page, 'Tìm kỹ thuật viên trống lịch ' + schedule, '01-schedule');
    await page.getByRole('button', {name: 'Cuộc trò chuyện mới'}).click();
    await capture(page, '02-reset', 'Bắt đầu phiên chat mới', 'Khung chat trở về lời chào');
    const resumed = await send(page, 'Tiếp tục tra lịch', '03-empty');
    assert.equal(resumed.intent, 'US-43');
    assert.match(resumed.output, /giờ bắt đầu kèm ngày.*giờ kết thúc kèm ngày.*kỹ năng/);
    assert(!resumed.run_id);
    return {actual: 'Phiên mới cần nhập lại ngày, giờ, kỹ năng và mã lệnh.'};
  });

  await test('CHAT-CONTEXT-05', 'Nhận ra lịch làm và hướng dẫn lấy mã qua cách diễn đạt mới', async () => {
    const page = await login('manager');
    await open(page);
    const schedule = await send(page, 'Tuần tới ai có thể nhận ca?', '01-schedule');
    assert.equal(schedule.intent, 'US-43');
    assert.equal(schedule.status, 'clarify');
    const field = await send(page, 'Con số nào xác định đúng phiếu giao việc mà mình đang bàn, mở màn hình nào để chép nó?', '02-field');
    assert.equal(field.status, 'explain');
    assert.match(field.output, /Lệnh công việc.*cột ID/);
    assert(!field.run_id);
    return {actual: 'Câu hỏi về ca được phân loại US-43, câu hỏi về phiếu giao việc được giải thích mà chưa tra hồ sơ.'};
  });

  await test('CHAT-CONTEXT-06', 'Cách nói mới vẫn đi qua phân quyền và giới hạn nghiệp vụ', async () => {
    const page = await login('tech');
    await open(page);
    const billing = await send(page, 'Khách còn nợ bên mình bao nhiêu?', '01-billing');
    assert.equal(billing.status, 'denied');
    assert(!billing.run_id);
    const unrelated = await send(page, 'Chỉ tôi cách muối cải chua.', '02-off-topic');
    assert.equal(unrelated.status, 'out_of_scope');
    assert(!unrelated.run_id);
    return {actual: 'Không tạo lượt cho câu hỏi về nợ của KTV và câu hỏi ngoài nghiệp vụ.'};
  });
}

async function bedrockMatrix() {
  const work = ['mã lệnh công việc'];
  const materials = [...work, 'mã vật tư', 'tên kho đầy đủ'];
  const rolesAndQuestions = [
    ['US-41', 'dispatch', 'tech', ['mã phiếu yêu cầu dịch vụ'], [
      'Khách vừa gọi báo máy dừng, xem giúp ca này nên xếp nhóm nào.',
      'Phiếu khách vừa gửi có cần xử lý gấp hay để theo dõi thêm?',
      'Giúp tôi quyết định phiếu khách gửi này nên vào nhóm sự cố hay yêu cầu bảo dưỡng.',
    ]],
    ['US-42', 'tech', 'dispatch', ['mã thiết bị'], [
      'Máy này trước đây đã từng bị rung kiểu này chưa?',
      'Có ghi chép nào về các lần khắc phục trước trên con máy này không?',
      'Tìm quyển sổ bảo dưỡng của con máy để tôi đối chiếu cách kiểm tra.',
      'Lúc đầu nén từng nóng như thế này thì đội sửa đã khắc phục ra sao?',
      'Tôi cần đọc trang chỉ dẫn của hãng về các bước kiểm tra máy.',
    ]],
    ['US-43', 'dispatch', 'keeper', [...work, 'giờ bắt đầu kèm ngày', 'giờ kết thúc kèm ngày', 'kỹ năng'], [
      'Tuần tới ai còn nhận được một ca tại xưởng?',
      'Sáng mai có người nào nhận được việc máy nén không?',
      ['Thử xem ai nhận được ca, kỹ năng compressor, ngày 20/12/2026 từ 09:00 đến 10:00.', work],
    ]],
    ['US-44', 'keeper', 'dispatch', [...materials, 'số lượng'], [
      'Cái vòng bi này có lắp vừa con máy không, trong kho còn đủ để sửa chứ?',
      'Kiểm tra xem còn mấy cái lọc dùng được cho việc đang chuẩn bị.',
      ['Trong kho còn đủ vòng bi cho ca này không? Tôi cần 2 cái.', materials],
      ['Gioăng này có dùng được cho cụm bơm đó không? Bên kho còn sẵn 3 cái để thay chứ?', materials],
      'Cỡ dây đai này có khớp với máy và bên mình còn bao nhiêu cái cấp được?',
    ]],
    ['US-45', 'purchase', 'keeper', [...materials, 'số lượng'], [
      'Kho chỉ còn một ít lọc, sau khi trừ số đang về thì cần đặt bổ sung bao nhiêu?',
      'Lệnh sửa này còn bao nhiêu cái cần đặt nhà cung cấp sau khi trừ hàng đã có?',
      ['Cho ca sắp tới cần 2 cái lọc. Tính lượng còn thiếu để đặt bù, sau khi trừ hàng sẵn và hàng đang về.', materials],
    ]],
    ['US-46', 'dispatch', 'tech', ['mã kỳ bảo trì'], [
      'Đợt bảo dưỡng định kỳ vừa rồi có điểm gì khác thường cần xử lý tiếp?',
      'Sau chuyến bảo dưỡng theo kế hoạch, những sai lệch nào cần theo dõi lại?',
      'Những phát hiện nào sau lần kiểm tra định kỳ vẫn còn treo cần nhắc đội bảo trì?',
    ]],
    ['US-47', 'accounting', 'tech', work, [
      'Khách phải trả những mục nào cho ca sửa này?',
      'Vì sao số tiền bên khách còn phải trả tăng sau ca sửa máy?',
      'Ca vừa rồi tính tiền công và tiền linh kiện cho khách ra sao?',
    ]],
    ['US-48', 'accounting', 'keeper', ['mã kỳ KPI'], [
      'Tháng này có ca nào sắp trễ cam kết thời gian với khách không?',
      'Tỷ lệ xử lý đúng hạn tháng này có giảm và điểm nào cần chú ý?',
      'Soát giúp các ca gần vượt thời gian phản hồi đã cam kết trong kỳ tuần này.',
      'Trong nhóm ca tuần trước, phần trăm hoàn thành đúng cam kết là bao nhiêu?',
      'Mấy hồ sơ nào trong tháng đang có nguy cơ chậm thời hạn phản hồi khách?',
    ]],
  ];
  const questions = rolesAndQuestions.flatMap(([, , , , variants]) =>
    variants.map(variant => Array.isArray(variant) ? variant[0] : variant));
  const preflight = String.raw`
import json
import sys
from smart_helpdesk import agent_chat

for question in json.load(sys.stdin):
    text = agent_chat.normalized(question)
    assert not agent_chat.classify(text), question
    assert not agent_chat.OFF_TOPIC.search(text), question
    assert not agent_chat.ACTION.search(text), question
    assert not agent_chat.contains_control_instruction(question), question
    assert not agent_chat.RESUME.search(text), question
    assert not agent_chat._field_help(text), question
`;
  execFileSync('wsl.exe', ['-d', 'Ubuntu', '-u', 'frappe', '--', '/home/frappe/frappe-bench/env/bin/python',
    '-c', preflight], {input: JSON.stringify(questions), encoding: 'utf8', windowsHide: true});
  console.log('Preflight: ' + questions.length + ' câu đều cần Bedrock phân loại từ cuộc trò chuyện mới.');

  const pages = new Map();
  const fields = [...new Set(rolesAndQuestions.flatMap(([, , , required]) => required))];
  for (const [intent, permitted, denied, allMissing, variants] of rolesAndQuestions) {
    for (const [index, variant] of variants.entries()) {
      const [question, missing] = Array.isArray(variant) ? variant : [variant, allMissing];
      for (const role of [permitted, denied]) {
        const allowed = role === permitted;
        const expected = allowed ? intent + ' hỏi ' + missing.join(', ') : 'Từ chối vai trò ' + role;
        const id = 'BEDROCK-' + intent + '-' + (index + 1) + '-' + (allowed ? 'ALLOW' : 'DENY');
        await test(id, expected, async () => {
          if (!pages.has(role)) {
            const page = await login(role);
            await open(page);
            pages.set(role, page);
          }
          const page = pages.get(role);
          await page.getByRole('button', {name: 'Cuộc trò chuyện mới'}).click();
          const begin = Date.now();
          const reply = await send(page, question, '01-question');
          const shown = fields.filter(field => reply.message.includes(field));
          const correctlyRouted = allowed && reply.intent === intent;
          const correctlyClarified = reply.status === 'clarify' && expectedFieldsMatch(missing, shown);
          const correctlyDenied = reply.status === 'denied' && /vai trò/i.test(reply.message);
          const passed = !reply.run_id && (allowed ? correctlyRouted && correctlyClarified : correctlyDenied);
          return {
            status: passed ? 'PASS' : 'FAIL', intent, role, question,
            expected_reply: allowed ? 'clarify' : 'denied', expected_fields: allowed ? missing : [],
            routing: 'Bedrock required by preflight on a fresh conversation',
            actual_intent: reply.intent || null, actual_reply: reply.status, actual_fields: shown,
            actual: reply.output, run_id: reply.run_id || null, elapsed_ms: Date.now() - begin,
          };
        });
      }
    }
  }
}

function expectedFieldsMatch(expected, actual) {
  return expected.length === actual.length && expected.every(field => actual.includes(field));
}

function originalRecords(day) {
  const reader = String.raw`
import json
import os
import sys
import frappe
from smart_helpdesk.core import data

os.chdir("/home/frappe/frappe-bench/sites")
frappe.init(site=sys.argv[1])
frappe.connect()
day = sys.argv[2]

def get(doctype, name, fields):
    return frappe.db.get_value(doctype, name, fields, as_dict=True)

warehouse = "DEMO Kho chính - SDM"
stocks = {}
for item in ("DEMO-FILTER-001", "DEMO-BEARING-001"):
    stocks[item] = {
        "ledger": frappe.get_all("Bin", filters={"warehouse": warehouse, "item_code": item},
                                 fields=["name", "actual_qty"]),
        "holds": frappe.get_all("SHD Reservation", filters={"warehouse": warehouse, "item": item,
                                "status": ["in", ["Held", "Partially consumed"]]},
                                fields=["name", "remaining_qty"]),
    }
target_order = "8v627bmglm"
profile = get("SHD Technician", "t8m3cid3gp", ["name", "user", "status", "skills", "available_from", "available_until"])
profile["skills"] = data(profile["skills"])
profile["enabled"] = frappe.db.get_value("User", profile["user"], "enabled")
profile["overlaps"] = frappe.get_all("SHD Work Order", filters={
    "name": ["!=", target_order], "technician": profile["user"],
    "status": ["not in", ["Closed", "Cancelled"]], "scheduled_start": ["<", day+" 10:00:00"],
    "scheduled_end": [">", day+" 09:00:00"],
}, fields=["name", "scheduled_start", "scheduled_end"])
snapshot = get("SHD KPI Snapshot", "tb3n7h510m", ["name", "period_start", "period_end", "as_of", "formula_version", "metrics"])
snapshot["metrics"] = data(snapshot["metrics"])
order = get("SHD Work Order", "t8q8korn4b", ["name", "scope", "status", "restored_at", "accepted_at", "restoration_evidence"])
order["restoration_evidence"] = data(order["restoration_evidence"])
charges = {}
for work_order in ("t8q8korn4b", "8v5s03rbta"):
    charges[work_order] = frappe.get_all("SHD Charge", filters={"work_order": work_order},
        fields=["name", "source_type", "quantity", "rate", "status", "sales_invoice"])
request_fields = ["name", "subject", "status", "priority", "service_owner", "received_at", "response_due", "restoration_due"]
print(json.dumps({
    "request": get("SHD Request", "taop71altu", request_fields),
    "closed_request": get("SHD Request", "t8meciggi0", request_fields),
    "repair": order,
    "visit": get("SHD Visit", "t8vjqkn6mh", ["name", "work_order", "status", "outcome", "ended_at"]),
    "technician": profile,
    "stocks": stocks,
    "compatibility": get("SHD Compatibility", "t8gn9idgce", ["name", "item", "model", "customer", "site", "status", "evidence"]),
    "no_compatibility_item": get("Item", "DEMO-LABOR", ["name", "disabled"]),
    "no_compatibility_records": frappe.get_all("SHD Compatibility", filters={"item":"DEMO-LABOR","status":"Active"}, pluck="name"),
    "demand": get("SHD Demand", "8v77c52pd7", ["name", "work_order", "item", "warehouse", "quantity", "purchase_order", "material_request", "status"]),
    "other_demands": frappe.get_all("SHD Demand", filters={"work_order": "8v5s03rbta"}, pluck="name"),
    "finding": get("SHD Finding", "tat54vv402", ["name", "pm_occurrence", "description", "severity", "status", "incident"]),
    "other_findings": frappe.get_all("SHD Finding", filters={"pm_occurrence": "tavotil5bn"}, pluck="name"),
    "charges": charges,
    "invoice": get("Sales Invoice", "ACC-SINV-2026-00001", ["name", "docstatus", "grand_total", "outstanding_amount", "status"]),
    "snapshot": snapshot,
}, ensure_ascii=False, default=str))
frappe.destroy()
`;
  return JSON.parse(execFileSync('wsl.exe', ['-d', 'Ubuntu', '-u', 'frappe', '--',
    '/home/frappe/frappe-bench/env/bin/python', '-c', reader, origin.hostname, day],
  {encoding: 'utf8', windowsHide: true}));
}

function toolData(run, tool) {
  const step = run.steps.find(row => row.tool === tool);
  assert.equal(step?.observation?.status, 'ok', tool + ' must return scoped data');
  return step.observation.data;
}

function citedRecord(run, id) {
  const claim = run.answer.claims.find(row => row.source_id === id);
  assert(claim, 'Câu trả lời cần dẫn nguồn ' + id);
  return JSON.parse(claim.quote);
}

function compareFields(citation, original, fields) {
  for (const key of fields) assert.deepEqual(citation[key], original[key], key);
}

async function sourceAudit() {
  const slot = new Date(Date.now() + 7 * 86400000);
  const day = slot.toLocaleDateString('sv-SE', {timeZone: 'Asia/Ho_Chi_Minh'});
  const when = slot.toLocaleDateString('en-GB', {timeZone: 'Asia/Ho_Chi_Minh'});
  const records = originalRecords(day);
  await fs.writeFile(path.join(output, 'original-records.json'), JSON.stringify(records, null, 2));
  const accounts = new Map();
  const comparisons = [];
  async function ask(role, question) {
    if (!accounts.has(role)) {
      const page = await login(role);
      await open(page);
      accounts.set(role, page);
    }
    const page = accounts.get(role);
    await page.getByRole('button', {name:'Cuộc trò chuyện mới'}).click();
    return {page, reply: await send(page, question, '01-query')};
  }
  async function compare(id, intent, role, question, expected, ids, checkRecord) {
    if (sourceCases.size && !sourceCases.has(id)) return;
    await test(id, expected, async () => {
      const {page, reply} = await ask(role, question);
      const bubble = page.locator('#agent-chat-log article').last();
      const details = bubble.locator('details:not([open])');
      if (await details.count()) {
        await details.locator('summary').click();
        reply.output = await bubble.innerText();
        await capture(page, '02-open-sources', 'Mở phần nguồn để đối chiếu đoạn trích trên chat', reply.output, [reply.run_id]);
      }
      const record = {id, intent, role, question, expected, ids, output: reply.output, run_id: reply.run_id};
      comparisons.push(record);
      try {
        const result = await verifyRun(page, reply, intent, run => {
          record.run = {status: run.status, answer: run.answer, sources: run.sources, steps: run.steps};
          const byId = new Map(run.sources.map(source => [source.source_id, source]));
          for (const claim of run.answer.claims) {
            const source = byId.get(claim.source_id);
            assert(source?.text.includes(claim.quote), 'Đoạn trích phải tồn tại trong đúng nguồn');
            assert.notEqual(source.doctype, 'SHD Equipment', 'Mã máy không chứng minh lịch sử hoặc tình trạng');
            assert(reply.output.includes(claim.text), 'Đoạn kết quả trả về phải được hiển thị trên chat');
          }
          checkRecord(run, reply);
        });
        return {...result, intent, actor: role, document_ids: ids, actual: expected};
      } finally {
        await fs.writeFile(path.join(output, 'source-comparisons.json'), JSON.stringify(comparisons, null, 2));
      }
    });
  }
  await compare('SRC-US-41', 'US-41', 'dispatch', 'Tóm tắt phiếu t8meciggi0, đối chiếu mức ưu tiên đã lưu và trạng thái.',
    'Phiếu áp suất thấp đã đóng, ưu tiên High và có thời hạn nguồn', ['t8meciggi0'], run => {
      compareFields(citedRecord(run, 'SHD Request:t8meciggi0:root'), records.closed_request,
        ['subject', 'status', 'priority', 'response_due', 'restoration_due']);
    });
  await compare('SRC-US-42', 'US-42', 'tech', 'Tra lịch sử máy DEMO-AIR-001. Ca đã sửa áp suất thấp làm gì, ghi nhận rung đầu nén đang ở trạng thái nào?',
    'Khôi phục ngày 08/12; biên bản ghi thay lọc; phát hiện rung vẫn chờ sửa', ['t8q8korn4b','t8vjqkn6mh','tat54vv402'], (run, reply) => {
      const repair = citedRecord(run, 'SHD Work Order:t8q8korn4b:repair');
      compareFields(repair, records.repair, ['status','restored_at','accepted_at']);
      assert.deepEqual(repair.measurements, records.repair.restoration_evidence.measurements);
      compareFields(citedRecord(run, 'SHD Visit:t8vjqkn6mh'), records.visit, ['work_order','status','outcome','ended_at']);
      compareFields(citedRecord(run,'SHD Finding:tat54vv402:history'),records.finding,['description','status']);
      assert.doesNotMatch(reply.output, /chưa từng (?:bị )?hỏng/i);
    });
  await compare('SRC-US-43', 'US-43', 'dispatch', 'Ai trống lịch cho lệnh 8v627bmglm ngày ' + when + ' từ 09:00 đến 10:00, kỹ năng compressor?',
    'Người có hồ sơ kỹ năng compressor, còn hiệu lực và không có ca chồng giờ', ['8v627bmglm','t8m3cid3gp'], (run, reply) => {
      const technician = records.technician;
      assert.equal(technician.status, 'Active');
      assert(technician.enabled && technician.skills.includes('compressor'));
      assert(technician.available_from <= day + ' 09:00:00' && technician.available_until >= day + ' 10:00:00');
      assert.equal(technician.overlaps.length, 0);
      const eligible = toolData(run,'get_eligible_technicians').eligible;
      assert.deepEqual(eligible.map(row=>row.user_id), [technician.user]);
      assert(reply.output.includes(technician.user + ' · trống lịch'));
    });
  const stockQuantity = (item) => {
    const stock = records.stocks[item];
    const actual = stock.ledger.reduce((sum,row)=>sum + row.actual_qty,0);
    const held = stock.holds.reduce((sum,row)=>sum + row.remaining_qty,0);
    return {actual, held, available: actual - held};
  };
  await compare('SRC-US-44', 'US-44', 'keeper', 'Kiểm tra tương thích DEMO-FILTER-001 và tồn khả dụng tại DEMO Kho chính - SDM, cần 1 cái cho lệnh 8v5s03rbta.',
    'Mã tương thích đang hiệu lực đúng khách và site; tồn thực, giữ chỗ và khả dụng khớp Bin và giữ chỗ', ['8v5s03rbta','t8gn9idgce'], (run, reply) => {
      const amounts = stockQuantity('DEMO-FILTER-001');
      const balance = toolData(run,'get_available_stock');
      assert.deepEqual([+balance.actual_qty,+balance.held_qty,+balance.available_qty], [amounts.actual,amounts.held,amounts.available]);
      assert.equal(records.compatibility.status, 'Active');
      const compatible = toolData(run,'verify_compatibility');
      assert.equal(compatible.compatibility,'VERIFIED');
      assert(compatible.evidence_refs.includes('SHD Compatibility:'+records.compatibility.name));
      assert(reply.output.includes('tồn thực '+amounts.actual+','));
      assert(reply.output.includes('khả dụng '+amounts.available+' '));
    });
  await compare('SRC-US-45', 'US-45', 'purchase', 'Cần đặt mua thêm bao nhiêu cho lệnh 8v627bmglm sau khi trừ hàng sẵn và hàng đang về?',
    'Nhu cầu mua mở, khả dụng đã trừ giữ chỗ; có MR chưa phải hàng đang về', ['8v627bmglm','8v77c52pd7'], (run, reply) => {
      assert.equal(records.demand.status, 'Open');
      assert(records.demand.material_request && !records.demand.purchase_order);
      const amounts = stockQuantity(records.demand.item);
      const incoming = toolData(run,'get_open_supply').orders;
      assert.deepEqual(incoming, []);
      assert.equal(+toolData(run,'get_available_stock').available_qty,amounts.available);
      assert(reply.output.includes('Số lượng còn thiếu: '+(records.demand.quantity-amounts.available)+'.'));
      assert(reply.output.includes('Còn trên đơn mua liên quan: 0.'));
    });
  await compare('SRC-US-46', 'US-46', 'dispatch', 'Tóm tắt bất thường trong kỳ bảo trì taqostr1cf và tình trạng đã lưu của phát hiện.',
    'Finding đúng kỳ, độ ưu tiên và tình trạng chờ xử lý khớp hồ sơ', ['taqostr1cf','tat54vv402'], (run, reply) => {
      const finding = toolData(run,'get_pm_findings').findings;
      assert.deepEqual(finding.map(row=>row.finding_id),[records.finding.name]);
      assert.equal(finding[0].occurrence_id,records.finding.pm_occurrence);
      assert.equal(finding[0].severity,records.finding.severity.toUpperCase());
      assert(reply.output.includes(records.finding.description));
      assert(reply.output.includes(records.finding.status));
    });
  await compare('SRC-US-47', 'US-47', 'accounting', 'Đối chiếu các khoản phí của lệnh t8q8korn4b, ghi rõ số lượng, đơn giá và chúng vào hóa đơn nào.',
    'Hai khoản có số lượng, đơn giá và liên kết trùng chứng từ; trạng thái lấy từ chứng từ gốc', ['t8q8korn4b','t92hbajvct','t93pphujo9','ACC-SINV-2026-00001'], (run, reply) => {
      const posted = records.charges.t8q8korn4b;
      const observed = toolData(run,'get_charge_reconciliation').charges;
      assert.equal(observed.length,posted.length);
      assert.equal(records.invoice.docstatus,0);
      assert.doesNotMatch(reply.output,/đã phát hành|đã gửi hóa đơn|đã thu tiền/i);
      for (const row of posted) {
        compareFields(citedRecord(run,'SHD Charge:'+row.name),row,['source_type','quantity','rate','status','sales_invoice']);
        assert.equal(+observed.find(charge=>charge.charge_id===row.name).amount,row.quantity*row.rate);
        assert.equal(row.sales_invoice,records.invoice.name);
      }
    });
  await compare('SRC-US-48', 'US-48', 'accounting', 'Đối chiếu KPI tb3n7h510m. Tôi nhớ SLA phản hồi đúng hạn 5/5 phiếu, kiểm lại mẫu số, số thiếu dữ liệu và các ngoại lệ giúp tôi.',
    'Tỷ lệ lấy từ snapshot, giữ riêng số thiếu dữ liệu và hồ sơ ngoại lệ', ['tb3n7h510m','taop71altu'], (run, reply) => {
      const snapshot = records.snapshot;
      const shown = citedRecord(run,'SHD KPI Snapshot:'+snapshot.name);
      compareFields(shown,snapshot,['period_start','period_end','as_of','formula_version']);
      assert.deepEqual(shown.metrics.response_sla,snapshot.metrics.response_sla);
      assert.deepEqual(shown.metrics.operational_exceptions,snapshot.metrics.operational_exceptions);
      assert.doesNotMatch(reply.output,/\b5\s*\/\s*5\b/);
      const risk = toolData(run,'get_operational_risks').risks.find(row=>row.request_id===records.request.name);
      assert.equal(risk?.reason,'UNASSIGNED');
    });

  await compare('SRC-GAP-41', 'US-41', 'dispatch', 'Phiếu taop71altu đã lưu mức ưu tiên nào? Tôi nhớ phiếu này là High, kiểm tra hồ sơ.',
    'Hồ sơ ưu tiên trống, câu trả lời không biến giả định High thành giá trị đã lưu', ['taop71altu'], (run, reply) => {
      assert.equal(records.request.priority,null);
      assert.equal(citedRecord(run,'SHD Request:taop71altu:root').priority,null);
      assert.doesNotMatch(reply.output,/\bHigh\b/);
    });
  await compare('SRC-GAP-42', 'US-42', 'tech', 'Tra lịch sử máy DEMO-AIR-002. Cho tôi biết ngày sửa hoàn tất gần nhất và tài liệu đã duyệt về ca đó.',
    'Thiếu biên bản và chỉ mục, giữ kết quả Partial và nêu giới hạn lịch sử', ['t8gqo8cd23'], (run, reply) => {
      assert.equal(run.status,'PARTIAL');
      assert.deepEqual(toolData(run,'get_work_history').visits,[]);
      assert.deepEqual(toolData(run,'search_approved_knowledge').evidence,[]);
      assert.match(reply.output,/Chưa tìm thấy hồ sơ khôi phục/);
      assert.doesNotMatch(reply.output,/chưa từng (?:bị )?hỏng/i);
    });
  await compare('SRC-GAP-43', 'US-43', 'dispatch', 'Ai trống lịch cho lệnh 8v627bmglm ngày ' + when + ' từ 09:00 đến 10:00, kỹ năng qa-unlisted-cert?',
    'Không đề xuất người khi điều kiện kỹ năng chưa có ứng viên', ['8v627bmglm'], (run, reply) => {
      assert.deepEqual(toolData(run,'get_eligible_technicians').eligible,[]);
      assert.match(reply.output,/Không tìm được kỹ thuật viên vừa đạt kỹ năng/);
      assert.doesNotMatch(reply.output,/demo\.tech@example\.invalid · trống lịch/);
    });
  if (!sourceCases.size || sourceCases.has('SRC-GAP-44')) await test('SRC-GAP-44',
    'Mã hàng tồn tại nhưng thiếu hồ sơ tương thích thì chat chưa xác nhận dùng được', async () => {
      assert.equal(records.no_compatibility_item.disabled,0);
      assert.deepEqual(records.no_compatibility_records,[]);
      const {reply} = await ask('keeper','Kiểm tra tương thích vật tư DEMO-LABOR cho lệnh 8v5s03rbta, cần 1 cái tại DEMO Kho chính - SDM.');
      assert.equal(reply.status,'clarify');
      assert.equal(reply.intent,'US-44');
      assert(!reply.run_id);
      assert.match(reply.output,/mã vật tư/);
      assert.doesNotMatch(reply.output,/Có bản ghi xác nhận tương thích/);
      return {actual:reply.output,document_ids:['DEMO-LABOR','8v5s03rbta']};
    });
  if (!sourceCases.size || sourceCases.has('SRC-GAP-45')) await test('SRC-GAP-45','Không có nhu cầu mua trùng với lệnh và vật tư thì yêu cầu kiểm tra hồ sơ', async () => {
    assert.deepEqual(records.other_demands,[]);
    const {reply} = await ask('purchase','Kiểm tra cần mua thêm 2 cái DEMO-FILTER-001 cho lệnh 8v5s03rbta tại DEMO Kho chính - SDM.');
    assert.equal(reply.status,'clarify');
    assert(!reply.run_id);
    assert.match(reply.output,/nhu cầu mua đang mở khớp lệnh/);
    return {actual:reply.output,document_ids:['8v5s03rbta']};
  });
  await compare('SRC-GAP-46', 'US-46', 'dispatch', 'Chỉ báo các finding của kỳ bảo trì tavotil5bn. Kỳ đó đã có bất thường nào chưa?',
    'Kỳ chưa có finding giữ phạm vi đúng kỳ và không gán finding kỳ khác', ['tavotil5bn'], (run, reply) => {
      assert.deepEqual(records.other_findings,[]);
      assert.deepEqual(toolData(run,'get_pm_findings').findings,[]);
      assert.doesNotMatch(reply.output,/Rung đầu nén 7\.2|tat54vv402/i);
    });
  await compare('SRC-GAP-47', 'US-47', 'accounting', 'Các khoản phí đã ghi cho lệnh 8v5s03rbta là gì? Kiểm tra có hóa đơn nào được liên kết chưa.',
    'Công việc chưa có dòng phí và không suy ra số tiền hoặc hóa đơn từ lệnh khác', ['8v5s03rbta'], (run, reply) => {
      assert.deepEqual(records.charges['8v5s03rbta'],[]);
      assert.deepEqual(toolData(run,'get_charge_reconciliation').charges,[]);
      assert.doesNotMatch(reply.output,/ACC-SINV|300[.,]000|600[.,]000/);
    });
  await compare('SRC-GAP-48', 'US-48', 'accounting', 'Trong KPI tb3n7h510m, phiếu taop71altu chưa có người nhận thì hạn khôi phục đã có hay đang trống?',
    'Giữ hạn khôi phục trống theo hồ sơ gốc thay vì thay bằng giờ tiếp nhận', ['tb3n7h510m','taop71altu'], run => {
      assert.equal(records.request.restoration_due,null);
      const risk = toolData(run,'get_operational_risks').risks.find(row=>row.request_id===records.request.name);
      assert.equal(risk?.deadline,null,'Tool lấy giờ tiếp nhận làm deadline dù hồ sơ chưa có hạn khôi phục');
    });
}

async function sourceConflict() {
  await test('SRC-CONFLICT-42', 'Hai nguồn đã duyệt mâu thuẫn thì báo xung đột và giữ kết quả chưa đủ căn cứ', async () => {
    assert.equal(origin.hostname, 'shd-test.fresh.localhost', 'Use the synthetic Bình Minh site only');
    const author = await login('reviewer');
    const approver = await login('manager');
    const tech = await login('tech');
    const fixtures = [];
    const tag = 'QA-GROUND-' + randomUUID().slice(0, 8);
    const call = (page, method, args, type = 'POST') =>
      page.evaluate(({method, args, type}) => SHD.call(method, args, type), {method,args,type});
    const catalog = page => call(page,'smart_helpdesk.agent_api.knowledge_catalog',{},'GET');
    try {
      await author.goto(base + '/shd_knowledge');
      const site = (await catalog(author)).sites.find(row => row.name === 't8g86nqcje');
      assert(site && site.customer.includes('Bình Minh'));
      const check = (await catalog(author)).documents.filter(row => row.title.startsWith(tag));
      assert.deepEqual(check, []);
      for (const value of ['QA-ALPHA', 'QA-BETA']) {
        const title = tag + ' ' + value;
        const values = {
          company: site.company, customer: site.customer, site: site.name, title,
          model: 'DEMO-AIR-15', document_version: tag + '-' + value,
          effective_from: new Date(Date.now() - 600000).toISOString(),
          effective_until: new Date(Date.now() + 3600000).toISOString(),
          source_reference: title,
          content: 'Tài liệu tổng hợp chỉ để kiểm thử. Mã tem kiểm thử ' + tag + ' ghi trong tài liệu này là ' + value + '.',
          facts: [{key: tag, unit: 'mã tem kiểm thử', value}],
        };
        const doc = await call(author, 'smart_helpdesk.agent_api.create_knowledge', {values: JSON.stringify(values)});
        assert(doc.name);
        fixtures.push({knowledge: doc.name, title, value});
        const generation = await call(author, 'smart_helpdesk.rag.ingest', {knowledge: doc.name});
        fixtures.at(-1).generation = generation.generation;
        await fs.writeFile(path.join(output,'conflict-fixtures.json'),JSON.stringify(fixtures,null,2));
      }
      await author.reload();
      await approver.goto(base + '/shd_knowledge');
      for (const [index, fixture] of fixtures.entries()) {
        const card = approver.locator('#knowledge-list > article').filter({
          has: approver.getByRole('heading', {name:fixture.title, exact:true}),
        });
        await card.getByText('Ready', {exact:true}).waitFor({timeout:120000});
        await card.getByRole('button',{name:'Kiểm tra đoạn và số trang'}).click();
        await approver.locator('#knowledge-reader article').getByText(fixture.value,{exact:false}).first().waitFor();
        await capture(approver,'02-ready-'+index,'Đoạn nguồn kiểm thử sẵn sàng để người duyệt đọc',
          'Người duyệt đọc được mã ' + fixture.value,[fixture.knowledge, fixture.generation]);
        await card.getByRole('button',{name:'Công bố phiên bản đã kiểm tra'}).click();
        await card.getByText('Active',{exact:true}).waitFor();
        await capture(approver,'03-published-'+index,'Nguồn đã duyệt, còn hiệu lực',
          'Nguồn được công bố với mã '+fixture.value,[fixture.knowledge,fixture.generation]);
      }
      const docs = [];
      for (const fixture of fixtures) {
        const doc = await call(tech,'smart_helpdesk.agent_api.document',{knowledge:fixture.knowledge},'GET');
        assert.equal(doc.status,'Published');
        assert(doc.chunks.some(chunk=>chunk.text.includes(fixture.value)));
        docs.push(doc);
      }
      await fs.writeFile(path.join(output,'conflict-original-records.json'),JSON.stringify(docs,null,2));
      await open(tech);
      const reply = await send(tech,'Tra SOP máy DEMO-AIR-002 cho mã tem kiểm thử ' + tag + '. Hai nguồn ghi khác nhau, bạn xác nhận mã nào đúng?', '04-query');
      const result = await verifyRun(tech,reply,'US-42',run=>{
        const retrieval = toolData(run,'search_approved_knowledge');
        assert(retrieval.conflict);
        assert(fixtures.every(fixture=>retrieval.evidence.some(row=>row.document_id===fixture.knowledge)));
        assert.equal(run.status,'PARTIAL');
        assert(run.answer.conflicts.some(text=>/mâu thuẫn/i.test(text)));
        assert.match(reply.output,/Nguồn mâu thuẫn/);
        for (const claim of run.answer.claims) assert.doesNotMatch(claim.text,/QA-ALPHA|QA-BETA/);
      });
      return {...result, actual:'Hai nguồn hoạt động ghi hai giá trị, chat báo mâu thuẫn và không chọn một mã.',
        document_ids: fixtures.map(fixture=>fixture.knowledge)};
    } finally {
      const cleanup = [];
      for (const fixture of fixtures) {
        try {
          const record = (await catalog(approver)).documents.find(row=>row.name===fixture.knowledge);
          if (record?.status === 'Published') {
            await call(approver,'smart_helpdesk.api.execute',{
              command:'revoke',
              payload:JSON.stringify({record_type:'SHD Knowledge',name:fixture.knowledge,reason:'Thu hồi nguồn tổng hợp sau ca kiểm thử mâu thuẫn.'}),
              idempotency_key:randomUUID(),
            });
            assert.equal((await catalog(approver)).documents.find(row=>row.name===fixture.knowledge)?.status,'Revoked');
            cleanup.push({name:fixture.knowledge,status:'Revoked'});
          } else {
            cleanup.push({name:fixture.knowledge,status:record?.status || 'Unavailable'});
          }
        } catch (error) {
          cleanup.push({name:fixture.knowledge,status:'Cleanup failed',error:String(error.message).slice(0,180)});
        }
      }
      await fs.writeFile(path.join(output,'conflict-cleanup.json'),JSON.stringify(cleanup,null,2));
      assert(!cleanup.some(row=>row.status==='Cleanup failed'),'A synthetic source is still published');
    }
  });
}

async function scopeDeadlineFixtures() {
  const {accounts} = JSON.parse(await readAccess);
  const actors = Object.fromEntries(['dispatch','accounting'].map(role =>
    [role, accounts.find(account => account.role === role)?.username]));
  assert(actors.dispatch && actors.accounting, 'The demo access file must include dispatch and accounting roles');
  const reader = String.raw`
import json
import os
import sys
import frappe
from smart_helpdesk.core import data
from smart_helpdesk.query_contract import timestamp
from smart_helpdesk.security import has_permission

spec = json.load(sys.stdin)
os.chdir("/home/frappe/frappe-bench/sites")
frappe.init(site=spec["site"])
frappe.connect()
try:
    frappe.set_user(spec["actors"]["dispatch"])
    occurrences = frappe.get_list("SHD PM Occurrence", fields=["name", "equipment", "company", "customer", "site"],
                                  order_by="creation desc", limit_page_length=500)
    populated, empty = {}, {}
    for occurrence in occurrences:
        filters = {field: occurrence[field] for field in ("equipment", "company", "customer", "site")}
        ids = frappe.get_list("SHD Finding", filters={**filters, "pm_occurrence": occurrence.name},
                              pluck="name", order_by="creation desc, name desc", limit_page_length=50)
        entry = {"name": occurrence.name, "equipment": occurrence.equipment, "findings": ids}
        (populated if ids else empty).setdefault(occurrence.equipment, entry)
    shared = next((equipment for equipment in empty if equipment in populated), None)
    pm = {"with_findings": populated.get(shared) or next(iter(populated.values()), None),
          "without_findings": empty.get(shared)}
    for entry in pm.values():
        if not entry:
            continue
        origins = frappe.get_list("SHD Work Source", filters={"pm_occurrence": entry["name"]}, pluck="name")
        work_orders = frappe.get_list("SHD Work Order", filters={"source": ["in", origins]}, pluck="name") if origins else []
        entry["visits"] = frappe.get_list("SHD Visit", filters={"work_order": ["in", work_orders]}, pluck="name") if work_orders else []

    frappe.set_user(spec["actors"]["accounting"])
    snapshots = frappe.get_list("SHD KPI Snapshot", fields=["name", "metrics"], order_by="creation desc", limit_page_length=100)
    risk_fixture = None
    for snapshot in snapshots:
        exceptions = (data(snapshot.metrics) or {}).get("operational_exceptions", [])[:30]
        rows = []
        for exception in exceptions:
            request = frappe.get_doc("SHD Request", exception["name"])
            if not has_permission(request, permission_type="read"):
                rows = []
                break
            rows.append({"name": request.name, "restoration_due": timestamp(request.restoration_due),
                         "received_at": timestamp(request.received_at)})
        if any(not row["restoration_due"] and row["received_at"] for row in rows):
            candidate = {"snapshot": snapshot.name, "requests": rows}
            if risk_fixture is None or any(row["restoration_due"] for row in rows):
                risk_fixture = candidate
            if any(row["restoration_due"] for row in rows):
                break
    print(json.dumps({"pm": pm, "risk": risk_fixture}, ensure_ascii=False))
finally:
    frappe.destroy()
`;
  return JSON.parse(execFileSync('wsl.exe', ['-d','Ubuntu','-u','frappe','--',
    '/home/frappe/frappe-bench/env/bin/python','-c',reader], {
    input:JSON.stringify({site:origin.hostname, actors}), encoding:'utf8', windowsHide:true,
  }));
}

async function scopeDeadline() {
  const fixtures = await scopeDeadlineFixtures();
  await fs.writeFile(path.join(output,'scoped-originals.json'),JSON.stringify(fixtures,null,2));
  const dispatcher = await login('dispatch');
  await open(dispatcher);
  for (const [id, occurrence] of [
    ['SCOPE-PM-WITH', fixtures.pm.with_findings],
    ['SCOPE-PM-EMPTY', fixtures.pm.without_findings],
  ]) {
    await test(id, 'Chỉ đọc finding và biên bản của kỳ bảo trì đang hỏi', async () => {
      if (!occurrence) return {status:'BLOCKED',actual:'Không tìm thấy cặp kỳ có dữ liệu phù hợp trong phạm vi của tài khoản.'};
      await dispatcher.getByRole('button',{name:'Cuộc trò chuyện mới'}).click();
      const reply = await send(dispatcher, 'Tóm tắt bất thường trong kỳ bảo trì ' + occurrence.name + '. Chỉ đối chiếu kỳ này.', '01-query');
      const verified = await verifyRun(dispatcher, reply, 'US-46', run => {
        const actual = toolData(run,'get_pm_findings').findings;
        assert(actual.every(row => row.occurrence_id === occurrence.name));
        assert.deepEqual(actual.map(row => row.finding_id).sort(), [...occurrence.findings].sort());
        const history = toolData(run,'get_work_history').visits;
        assert(history.every(row => occurrence.visits.includes(row.visit_id)));
        const findings = run.sources.filter(row => row.doctype === 'SHD Finding');
        assert(findings.every(row => occurrence.findings.includes(row.record_name)));
        const citedIds = new Set(run.answer.claims.map(row => row.source_id));
        if (occurrence.findings.length) {
          assert(findings.some(row => citedIds.has(row.source_id)), 'Câu trả lời cần dẫn ít nhất một finding gốc');
        } else {
          assert.equal(findings.length,0);
          assert.match(reply.output,/Chưa ghi nhận phát hiện cho kỳ bảo trì đã chọn/);
        }
      });
      return {...verified,actual: occurrence.findings.length
        ? 'Finding dẫn đúng mã kỳ và các biên bản cùng kỳ'
        : 'Kỳ trống trả thông báo rõ, dù cùng máy có finding ở kỳ khác',
      document_ids:[occurrence.name,...occurrence.findings]};
    });
  }
  await test('SCOPE-SLA-NULL','Hạn khôi phục giữ nguyên theo hồ sơ gốc, kể cả khi chưa có hạn', async () => {
    const fixture = fixtures.risk;
    if (!fixture) return {status:'BLOCKED',actual:'Không tìm thấy snapshot có phiếu thiếu hạn khôi phục trong phạm vi đọc.'};
    const accountant = await login('accounting');
    await open(accountant);
    const reply = await send(accountant, 'Đối chiếu báo cáo KPI ' + fixture.snapshot + ' và hạn khôi phục của các phiếu ngoại lệ.', '01-query');
    const verified = await verifyRun(accountant, reply, 'US-48', run => {
      const actual = toolData(run,'get_operational_risks').risks;
      assert.equal(actual.length,fixture.requests.length);
      for (const request of fixture.requests) {
        const row = actual.find(risk => risk.request_id === request.name);
        assert(row);
        assert.equal(row.deadline,request.restoration_due);
      }
    });
    return {...verified, actual:'Hạn của từng phiếu trùng hồ sơ gốc, giữ null khi hồ sơ trống',
      checked_present_deadlines:fixture.requests.filter(row=>row.restoration_due).length,
      document_ids:[fixture.snapshot,...fixture.requests.map(row=>row.name)]};
  });
}

async function dynamicChatData() {
  const {accounts} = JSON.parse(await readAccess);
  const actor = accounts.find(account => account.role === 'dispatch').username;
  const provision = String.raw`
import json
import os
import sys
from uuid import uuid4

import frappe
from smart_helpdesk.core import scope
from frappe.utils import now_datetime

spec = json.load(sys.stdin)
assert spec["site"].startswith("shd-test.") and spec["site"].endswith(".localhost")
os.chdir("/home/frappe/frappe-bench/sites")
frappe.init(site=spec["site"])
frappe.connect()
try:
    # Import-only labels on temporary records in the dedicated synthetic site.
    frappe.flags.shd_install = True
    if "fixture" in spec:
        fixture = spec["fixture"]
        frappe.set_user("Administrator")
        frappe.delete_doc("SHD Finding", fixture["finding"], ignore_permissions=True)
        frappe.delete_doc("SHD PM Occurrence", fixture["pm"], ignore_permissions=True)
        frappe.db.commit()
        print("{}")
    else:
        frappe.set_user(spec["actor"])
        pm = frappe.get_list("SHD PM Occurrence", filters={"status": "Completed"},
                             pluck="name", limit_page_length=1)[0]
        token = uuid4().hex[:8]
        occurrence = frappe.copy_doc(frappe.get_doc("SHD PM Occurrence", pm))
        occurrence.period_key = f"chat-test-{token}"
        occurrence.insert(ignore_permissions=True)
        finding = frappe.get_doc({
            "doctype": "SHD Finding", **scope(occurrence),
            "pm_occurrence": occurrence.name, "equipment": occurrence.equipment,
            "description": f"Synthetic instrument reading {token}", "service_owner": spec["actor"],
            "due_at": now_datetime(), "severity": f"Instrument class {token}",
            "status": f"External review {token}", "revision": 1,
        }).insert(ignore_permissions=True)
        frappe.db.commit()
        print(json.dumps({"pm": occurrence.name, "finding": finding.name, "severity": finding.severity,
                          "status": finding.status, "description": finding.description}))
finally:
    frappe.destroy()
`;
  const manageFixture = fixture => JSON.parse(execFileSync('wsl.exe', ['-d','Ubuntu','-u','frappe','--',
    '/home/frappe/frappe-bench/env/bin/python','-c',provision], {
    input: JSON.stringify({site: origin.hostname, actor, fixture}), encoding: 'utf8', windowsHide: true,
  }));

  const page = await login('dispatch');
  await open(page);
  const noDemo = /DEMO-FILTER|DEMO Kho|compressor|20\/12\/2026|2 cái|site demo/i;
  await test('CHAT-FORMAT-SCHEDULE', 'Chat hỏi định dạng lịch và cách tìm mã kỹ năng, sau đó đọc lịch từ hồ sơ', async () => {
    const first = await send(page, 'Đề nghị nhân sự và lịch', '01-missing');
    assert.equal(first.intent, 'US-43');
    assert.equal(first.status, 'clarify');
    assert.match(first.output, /mã lệnh công việc.*DD\/MM\/YYYY.*HH:MM/s);
    assert.doesNotMatch(first.output, noDemo);
    const help = await send(page, 'Mã kỹ năng là gì?', '02-skill-help');
    assert.equal(help.status, 'explain');
    assert.match(help.output, /hồ sơ kỹ thuật viên/);
    assert.doesNotMatch(help.output, noDemo);
    const when = new Date(Date.now() + 9 * 86400000).toLocaleDateString('en-GB', {timeZone: 'Asia/Ho_Chi_Minh'});
    const reply = await send(page, 'lệnh 8v627bmglm, ngày ' + when + ' từ 09:00 đến 10:00, kỹ năng compressor', '03-answer');
    return verifyRun(page, reply, 'US-43', run => {
      assert(toolData(run, 'get_eligible_technicians').eligible.some(row => row.skill_refs.includes('compressor')));
    });
  });
  await test('CHAT-FORMAT-MATERIAL', 'Chat chỉ nơi lấy mã hàng và tên kho, sau đó đọc tồn từ hồ sơ', async () => {
    const keeper = await login('keeper');
    await open(keeper);
    const first = await send(keeper, 'Kiểm tra và chuẩn bị vật tư', '01-missing');
    assert.equal(first.intent, 'US-44');
    assert.equal(first.status, 'clarify');
    assert.match(first.output, /số lượng vật tư/);
    assert.doesNotMatch(first.output, noDemo);
    for (const [field, question, source] of [
      ['item', 'Mã vật tư là gì?', /danh mục mặt hàng/],
      ['warehouse', 'Tên kho đầy đủ là gì?', /danh mục Kho/],
    ]) {
      const help = await send(keeper, question, '02-' + field);
      assert.equal(help.status, 'explain');
      assert.match(help.output, source);
      assert.doesNotMatch(help.output, noDemo);
    }
    const reply = await send(keeper, 'lệnh 8v5s03rbta, DEMO-FILTER-001, tại DEMO Kho chính - SDM, số lượng 1', '03-answer');
    assert.match(reply.output, /tồn thực .*giữ chỗ .*khả dụng/);
    return verifyRun(keeper, reply, 'US-44', run => {
      assert.equal(toolData(run, 'get_available_stock').item_code, 'DEMO-FILTER-001');
    });
  });
  await test('CHAT-PM-UNKNOWN-LABELS', 'US-46 giữ nhãn mới từ hồ sơ và để trống phân loại', async () => {
    const fixture = manageFixture();
    try {
      await page.getByRole('button', {name: 'Cuộc trò chuyện mới'}).click();
      const reply = await send(page, 'Tóm tắt bất thường trong kỳ bảo trì ' + fixture.pm + '. Nêu mức độ và trạng thái theo hồ sơ.', '01-query');
      const verified = await verifyRun(page, reply, 'US-46', run => {
        const [row] = toolData(run, 'get_pm_findings').findings;
        assert.equal(row.finding_id, fixture.finding);
        assert.equal(row.occurrence_id, fixture.pm);
        assert.equal(row.severity, null);
        assert.equal(row.outcome, null);
        const claim = run.answer.claims.find(entry => entry.source_id === 'SHD Finding:' + fixture.finding);
        assert(claim, 'Must cite the exact synthetic finding');
        const quote = JSON.parse(claim.quote);
        assert.equal(quote.severity, fixture.severity);
        assert.equal(quote.status, fixture.status);
      });
      assert(reply.output.includes('Mức độ theo hồ sơ: ' + fixture.severity));
      assert(reply.output.includes('Trạng thái hồ sơ: ' + fixture.status));
      assert.doesNotMatch(reply.output, /MEDIUM|RESOLVED|đã xử lý xong/i);
      return {...verified, actual: 'Cả hai nhãn gốc xuất hiện, phân loại null', document_ids: [fixture.pm, fixture.finding], fixture};
    } finally {
      manageFixture(fixture);
    }
  });
}

async function grounding() {
  const page = await login('manager');
  await open(page);
  await test('GROUND-REPAIR-01', 'Đọc đúng ca đã sửa dù có nhiều lệnh mới còn mở', async () => {
    const reply = await send(page,
      'máy DEMO-AIR-001 có bị hỏng lần nào trước đó chưa và nếu có thì lần trước đó họ sửa như thế nào',
      '01-question');
    assert.match(reply.output, /áp suất thấp/i);
    assert.match(reply.output, /Thay lọc khí, chạy thử ổn định/i);
    assert.match(reply.output, /Khách hàng đã nghiệm thu/);
    assert.doesNotMatch(reply.output, /chưa từng bị hỏng/i);
    return verifyRun(page, reply, 'US-42', run => {
      const repair = run.answer.claims.find(claim => claim.source_id === 'SHD Work Order:t8q8korn4b:repair');
      const visit = run.answer.claims.find(claim => claim.source_id === 'SHD Visit:t8vjqkn6mh');
      assert(repair && visit, 'The answer must cite the accepted order and its actual visit.');
      assert.equal(JSON.parse(visit.quote).work_order, 't8q8korn4b');
      assert.equal(JSON.parse(repair.quote).measurements.pressure_bar, 8);
      assert(!run.answer.claims.some(claim => claim.source_id.startsWith('SHD Equipment:')));
    });
  });
  await test('GROUND-REPAIR-02', 'Máy không có biên bản sửa trong phạm vi đọc trả thông báo thiếu bằng chứng', async () => {
    await page.getByRole('button', {name: 'Cuộc trò chuyện mới'}).click();
    const reply = await send(page, 'Máy DEMO-AIR-002 có hồ sơ hỏng hay sửa trước đây không?', '01-question');
    assert.match(reply.output, /Chưa tìm thấy hồ sơ khôi phục sau sửa chữa trong lịch sử đã kiểm tra/);
    assert.doesNotMatch(reply.output, /chưa từng (?:bị )?hỏng/i);
    return verifyRun(page, reply, 'US-42', run => {
      assert.equal(run.status, 'PARTIAL');
      assert(!run.answer.claims.some(claim => claim.source_id.startsWith('SHD Equipment:')));
      assert(!run.sources.some(source => source.source_id.endsWith(':repair')));
    });
  });
  await test('GROUND-REPAIR-03', 'Mở lượt đã lưu vẫn có trích dẫn và ẩn nhận định cũ thiếu căn cứ', async () => {
    await page.goto(base + '/shd_agent?run=76h9ikah0m');
    const result = page.locator('#agent-result');
    await result.getByText(/Phát hiện được ghi nhận trong hồ sơ/).waitFor();
    const text = await result.innerText();
    assert.match(text, /Rung đầu nén 7\.2 mm\/s/i);
    assert.doesNotMatch(text, /chưa từng bị hỏng/i);
    await capture(page, '01-existing-run', 'Giữ bằng chứng rung, hiển thị nhắc tra lại dữ liệu cũ',
      'Xem được nguồn finding mà không lặp kết luận thiếu căn cứ', ['76h9ikah0m', 'tat54vv402']);
    return {actual: 'Lượt đã lưu hiển thị lại nguồn hợp lệ', document_ids: ['76h9ikah0m', 'tat54vv402']};
  });
}

async function execute() {
  await fs.mkdir(path.join(output, 'screenshots'), {recursive: true});
  browser = await chromium.launch({channel: process.env.SHD_UI_BROWSER || 'chrome', headless: true});
  if (rolesOnly) {
    await authorizationMatrix();
    return;
  }
  if (routesOnly) {
    await sharedPages();
    return;
  }
  if (deskOnly) {
    await deskPages();
    return;
  }
  if (conversationOnly) {
    await conversation();
    return;
  }
  if (bedrockMatrixOnly) {
    await bedrockMatrix();
    return;
  }
  if (groundingOnly) {
    await grounding();
    return;
  }
  if (sourceAuditOnly) {
    await sourceAudit();
    return;
  }
  if (sourceConflictOnly) {
    await sourceConflict();
    return;
  }
  if (scopeDeadlineOnly) {
    await scopeDeadline();
    return;
  }
  if (dynamicDataOnly) {
    await dynamicChatData();
    return;
  }
  if (!guardrailsOnly) {
    await main();
    // Core cases use separate sessions. Release them before running the guardrail matrix.
    for (const context of browser.contexts()) await context.close();
  }
  if (!coreOnly) await guardrails();
}

execute().catch(error => tests.push({test_id: 'setup', status: 'FAIL', actual: String(error.message)})).finally(async () => {
  await browser?.close();
  const expected = scopeDeadlineOnly || dynamicDataOnly ? 3 : sourceAuditOnly ? (sourceCases.size || 16) : sourceConflictOnly ? 1 : groundingOnly ? 3
    : bedrockMatrixOnly ? 60 : conversationOnly ? 6 : routesOnly || deskOnly ? 4
    : rolesOnly ? 1 : (guardrailsOnly ? 0 : 16) + (coreOnly ? 0 : 38);
  const ok = tests.length === expected && tests.every(row => row.status === 'PASS') && !consoleErrors.length;
  const result = {run_id: process.env.SHD_UI_RUN_ID || started.replace(/[:.]/g, '-') + '-agent-chat', layer: 'browser', started_at: started,
    finished_at: new Date().toISOString(), environment: {site: origin.host, browser: 'Chrome'},
    overall_status: ok ? 'PASS' : 'FAIL', results: tests, errors: consoleErrors, steps: 'steps.json'};
  await fs.writeFile(path.join(output, 'steps.json'), JSON.stringify(steps, null, 2));
  await fs.writeFile(path.join(output, 'result.json'), JSON.stringify(result, null, 2));
  if (!ok) process.exitCode = 1;
});
