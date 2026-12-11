frappe.ready(async () => {
  const ui = SHD;
  const status = document.querySelector('#shd-status');
  const form = document.querySelector('#intake');
  const submit = form.querySelector('button');
  const requests = document.querySelector('#requests');
  const detail = document.querySelector('#detail');
  const more = document.querySelector('#more');
  let catalog, page = 0, intakeIntent = null, currentRequest, detailVersion = 0, sendingIntake = false, serverClock;

  async function call(method, args = {}) {
    const reply = await ui.call('smart_helpdesk.portal_queries.' + method, args);
    const observed = Date.parse(reply.observed_at);
    if (Number.isFinite(observed) && (!serverClock || observed > serverClock.observed)) {
      serverClock = {observed, received: performance.now()};
    }
    return reply;
  }

  function eventTime() {
    // Advance the server timestamp with elapsed time to tolerate a skewed device clock.
    const time = serverClock ? serverClock.observed + (performance.now() - serverClock.received) : Date.now();
    return new Date(time).toISOString();
  }

  const dateLabel = value => value ? new Date(value).toLocaleString('vi-VN') : 'Chưa xác định';
  const states = {
    Received: 'Đã tiếp nhận', Active: 'Đang xử lý', Closed: 'Đã đóng', Restored: 'Đã khôi phục',
    Accepted: 'Đã nghiệm thu', Planned: 'Đã lập kế hoạch', Assigned: 'Đã phân công',
    'In progress': 'Đang thực hiện', 'Technically complete': 'Hoàn tất kỹ thuật',
    'Customer accepted': 'Khách đã nghiệm thu', 'Awaiting approval': 'Chờ duyệt',
    Approved: 'Đã duyệt', Rejected: 'Đã từ chối', Superseded: 'Đã có bản thay thế'
  };
  const badge = value => ui.badge(value === 'Active' ? 'In progress' : value, states[value] || value);
  const money = (amount, currency) => Number(amount).toLocaleString('vi-VN') + ' ' + currency;

  function equipmentOptions() {
    const equipment = catalog.equipment.filter(item => item.site === form.elements.site.value);
    ui.select(form.elements.equipment, equipment, item => item.equipment_code + ' · ' + item.model, item => item.name);
    if (!equipment.length) form.elements.equipment.add(new Option('Chưa có thiết bị khả dụng', ''));
    form.elements.equipment.disabled = !equipment.length;
    submit.disabled = sendingIntake || !equipment.length;
  }

  function sendDecision(command, payload, key) {
    return ui.call('smart_helpdesk.api.execute', {command, payload: JSON.stringify(payload), idempotency_key: key});
  }

  function action(text, command, payload, onSuccess) {
    const key = crypto.randomUUID();
    return ui.button(text, async event => {
      const button = event.currentTarget;
      button.disabled = true;
      status.textContent = 'Đang ghi nhận quyết định…';
      try {
        await sendDecision(command, payload, key);
        status.textContent = 'Đã ghi nhận quyết định.';
        await onSuccess();
      } catch {
        status.textContent = 'Chưa ghi nhận được quyết định. Kiểm tra nội dung, thời hạn và quyền.';
        button.disabled = false;
      }
    });
  }

  function explainDecision(triggerText, fieldLabel, confirmText, command, getPayload, onSuccess) {
    const region = ui.el('div');
    const trigger = ui.button(triggerText, () => {
      trigger.hidden = true;
      review.hidden = false;
      ui.focus(input);
    }, true);
    const review = ui.el('form', null, 'shd-decision');
    const label = ui.el('label', fieldLabel);
    const input = ui.el('textarea');
    input.required = true;
    input.maxLength = 1000;
    label.append(input);
    const confirm = ui.el('button', confirmText);
    confirm.type = 'submit';
    const cancel = ui.button('Hủy', () => {
      review.hidden = true;
      trigger.hidden = false;
      ui.focus(trigger);
    }, true);
    const buttons = ui.el('div', null, 'shd-actions');
    buttons.append(confirm, cancel);
    review.hidden = true;
    review.append(label, buttons);
    region.append(trigger, review);
    let intent;
    review.addEventListener('submit', async event => {
      event.preventDefault();
      const value = input.value.trim();
      if (!value) {
        input.value = '';
        input.reportValidity();
        return;
      }
      if (!intent || intent.value !== value) intent = {value, payload: getPayload(value), key: crypto.randomUUID()};
      confirm.disabled = cancel.disabled = true;
      status.textContent = 'Đang ghi nhận quyết định…';
      try {
        await sendDecision(command, intent.payload, intent.key);
        status.textContent = 'Đã ghi nhận quyết định.';
        await onSuccess();
      } catch {
        status.textContent = 'Chưa ghi nhận được quyết định. Kiểm tra nội dung, thời hạn và quyền.';
        confirm.disabled = cancel.disabled = false;
      }
    });
    return region;
  }

  function markSelection() {
    for (const button of requests.querySelectorAll('button[data-request]')) {
      if (button.dataset.request === currentRequest) button.setAttribute('aria-current', 'true');
      else button.removeAttribute('aria-current');
    }
  }

  async function showRequest(name) {
    const version = ++detailVersion;
    let data;
    try {
      ({data} = await call('get_request', {request: name}));
    } catch (error) {
      if (version === detailVersion) throw error;
      return;
    }
    if (version !== detailVersion) return;

    const heading = ui.el('h2', data.request.subject);
    heading.id = 'request-detail-title';
    heading.tabIndex = -1;
    const header = ui.el('div', null, 'shd-panel-head');
    const back = ui.button('Về danh sách', () => {
      const selected = requests.querySelector('[aria-current="true"]');
      ui.focus(selected || requests.closest('section').querySelector('h2'));
    }, true);
    const identity = ui.el('div');
    identity.append(heading, badge(data.request.status));
    header.append(identity, back);
    const facts = ui.el('dl', null, 'shd-detail-facts');
    for (const [field, title] of [['response_due','Hạn phản hồi'],['restoration_due','Hạn khôi phục']]) {
      const item = ui.el('div');
      item.append(ui.el('dt', title), ui.el('dd', data.request[field] ? dateLabel(data.request[field]) : 'Đang xác nhận cam kết'));
      facts.append(item);
    }
    const refresh = async () => {
      await loadRequests(true);
      await showRequest(name);
    };

    const sections = [header, ui.el('p', name, 'shd-code shd-muted'), facts];
    for (const wait of data.active_waits) {
      const section = ui.el('section', null, 'shd-detail-group');
      section.append(ui.el('h3', 'Đang chờ'), ui.el('p', wait.reason),
        ui.el('p', 'Dự kiến: ' + dateLabel(wait.eta), 'shd-muted'));
      sections.push(section);
    }
    for (const estimate of data.estimates) {
      const section = ui.el('section', null, 'shd-detail-group');
      const title = ui.el('div', null, 'shd-panel-head');
      title.append(ui.el('h3', 'Dự toán ' + estimate.source.name), badge(estimate.status));
      const lines = ui.el('ul');
      for (const line of estimate.lines) lines.append(ui.el('li', line.item + ' × ' + line.quantity + ' · ' + money(line.rate, estimate.currency)));
      section.append(title, ui.el('p', 'Tổng chi phí: ' + money(estimate.amount, estimate.currency)), lines,
        ui.el('p', 'Hạn quyết định: ' + dateLabel(estimate.expires_at), 'shd-muted'));
      if (estimate.can_decide) {
        const actions = ui.el('div', null, 'shd-actions');
        const binding = {estimate: estimate.source.name, binding_hash: estimate.binding_hash};
        actions.append(action('Duyệt chi phí', 'decide_estimate',
          {...binding, approve: true, reason: 'Khách duyệt nội dung dự toán hiển thị'}, refresh),
        explainDecision('Từ chối', 'Lý do từ chối', 'Xác nhận từ chối', 'decide_estimate',
          reason => ({...binding, approve: false, reason}), refresh));
        section.append(actions);
      }
      sections.push(section);
    }
    for (const order of data.work_orders) {
      const section = ui.el('section', null, 'shd-detail-group');
      const title = ui.el('div', null, 'shd-panel-head');
      title.append(ui.el('h3', order.scope), badge(order.status));
      section.append(title);
      if (order.can_accept) section.append(explainDecision('Nghiệm thu', 'Ghi nhận nghiệm thu', 'Xác nhận nghiệm thu', 'accept_work',
        evidence => ({work_order_id: order.source.name, evidence, occurred_at: eventTime()}), refresh));
      sections.push(section);
    }
    detail.replaceChildren(...sections);
    detail.hidden = false;
    currentRequest = name;
    markSelection();
    ui.focus(heading);
    detail.scrollIntoView({block: 'start'});
  }

  async function loadRequests(reset = false) {
    const offset = reset ? 0 : page;
    requests.setAttribute('aria-busy', 'true');
    more.disabled = true;
    try {
      const response = await call('list_requests', {offset, limit: 20});
      const entries = response.data.items;
      if (!offset) requests.replaceChildren();
      if (!offset && !entries.length) requests.append(ui.el('p', 'Chưa có yêu cầu. Các yêu cầu đã gửi sẽ hiển thị ở đây.', 'shd-empty'));
      let firstAdded;
      for (const item of entries) {
        const button = ui.button('', () => showRequest(item.name).catch(() => {
          status.textContent = 'Không truy cập được yêu cầu.';
        }));
        button.className = 'shd-list-button';
        button.dataset.request = item.name;
        button.setAttribute('aria-controls', 'detail');
        const summary = ui.el('span', null, 'shd-request-title');
        summary.append(ui.el('strong', item.subject));
        if (item.received_at) {
          const date = ui.el('time', dateLabel(item.received_at), 'shd-muted');
          date.dateTime = item.received_at;
          summary.append(date);
        }
        button.append(summary, badge(item.status));
        requests.append(button);
        firstAdded ??= button;
      }
      page = offset + entries.length;
      more.hidden = !response.page.has_more;
      markSelection();
      if (offset && firstAdded) ui.focus(firstAdded);
    } finally {
      requests.removeAttribute('aria-busy');
      more.disabled = false;
    }
  }

  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (sendingIntake) return;
    sendingIntake = true;
    submit.disabled = true;
    status.textContent = 'Đang gửi yêu cầu…';
    try {
      const site = catalog.sites.find(item => item.name === form.elements.site.value);
      const values = {site: site.name, company: site.company, customer: site.customer,
        equipment: form.elements.equipment.value, subject: form.elements.subject.value};
      const fingerprint = JSON.stringify(values);
      if (!intakeIntent || intakeIntent.fingerprint !== fingerprint) {
        const now = eventTime();
        intakeIntent = {fingerprint, key: crypto.randomUUID(), payload: {...values, reported_at: now, received_at: now}};
      }
      const result = await sendDecision('receive_request', intakeIntent.payload, intakeIntent.key);
      intakeIntent = null;
      form.elements.subject.value = '';
      status.textContent = 'Đã tiếp nhận yêu cầu ' + result.name;
      await loadRequests(true);
      await showRequest(result.name);
    } catch {
      status.textContent = intakeIntent
        ? 'Chưa xác nhận được kết quả. Giữ nguyên nội dung và gửi lại để kiểm tra cùng lượt yêu cầu.'
        : 'Yêu cầu đã được gửi. Tải lại trang để xem chi tiết.';
    } finally {
      sendingIntake = false;
      submit.disabled = !form.elements.equipment.value;
    }
  });

  more.addEventListener('click', () => loadRequests().catch(() => status.textContent = 'Không tải được danh sách.'));
  form.elements.site.addEventListener('change', equipmentOptions);

  const intakeLoad = call('intake_catalog').then(({data}) => {
    catalog = data;
    ui.select(form.elements.site, catalog.sites, site => site.title, site => site.name);
    if (!catalog.sites.length) {
      form.elements.site.add(new Option('Chưa có địa điểm khả dụng', ''));
      form.elements.site.disabled = true;
    }
    equipmentOptions();
  }).catch(() => {
    form.elements.site.replaceChildren(new Option('Không tải được địa điểm', ''));
    form.elements.site.disabled = form.elements.equipment.disabled = true;
    status.textContent = 'Không tải được dữ liệu thiết bị. Kiểm tra quyền truy cập và tải lại trang.';
  });

  await Promise.all([intakeLoad, loadRequests().catch(() => {
    requests.replaceChildren(ui.el('p', 'Không tải được danh sách. Hãy tải lại trang.', 'shd-notice'));
  })]);
});
