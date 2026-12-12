(() => {
function mountChat(launch, dialog, useModal = () => false) {
  const ui = SHD;
  const close = dialog.querySelector('#agent-chat-close');
  const reset = dialog.querySelector('#agent-chat-reset');
  const log = dialog.querySelector('#agent-chat-log');
  const form = dialog.querySelector('#agent-chat-form');
  const input = form.elements.message;
  const send = form.querySelector('[type="submit"]');
  const welcome = log.firstElementChild.cloneNode(true);
  let chat = crypto.randomUUID();
  let lastMessage;

  function revealLatest() {
    log.scrollTop = log.scrollHeight;
  }

  launch.addEventListener('click', () => {
    if (dialog.open) return;
    if (useModal()) dialog.showModal();
    else dialog.show();
    launch.setAttribute('aria-expanded', 'true');
    revealLatest();
    input.focus();
  });
  close.addEventListener('click', () => dialog.close());
  dialog.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !event.isComposing) {
      event.preventDefault();
      dialog.close();
    }
  });
  dialog.addEventListener('close', () => {
    launch.setAttribute('aria-expanded', 'false');
    if (launch.getClientRects().length) launch.focus();
  });
  reset.addEventListener('click', () => {
    chat = crypto.randomUUID();
    lastMessage = undefined;
    log.replaceChildren(welcome.cloneNode(true));
    input.value = '';
    input.focus();
  });
  input.addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      if (!send.disabled && input.value.trim()) form.requestSubmit();
    }
  });

  function reference(claim) {
    if (claim.knowledge) {
      const fields = new URLSearchParams({knowledge: claim.knowledge, page: claim.page ?? ''});
      return '/shd_knowledge?' + fields;
    }
    if (claim.doctype && claim.record) {
      const section = claim.doctype.toLowerCase().replaceAll(' ', '-');
      return '/desk/' + encodeURIComponent(section) + '/' + encodeURIComponent(claim.record);
    }
    return null;
  }

  function externalLink(label, url) {
    const link = ui.link(label, url);
    link.target = '_blank';
    link.rel = 'noopener';
    return link;
  }

  function display(reply, target) {
    target.replaceChildren(ui.el('p', reply.message));
    for (const fact of reply.facts || []) target.append(ui.el('p', fact, 'shd-chat-fact'));
    const detail = ui.el('details');
    detail.open = !reply.facts?.length;
    detail.append(ui.el('summary', 'Diễn giải và nguồn'));
    for (const claim of reply.claims || []) {
      const row = ui.el('div', null, 'shd-chat-claim');
      row.append(ui.el('p', claim.text), ui.el('blockquote', claim.quote));
      const url = reference(claim);
      if (url) row.append(externalLink('Mở nguồn ' + (claim.reference || ''), url));
      detail.append(row);
    }
    for (const text of reply.missing || []) detail.append(ui.el('p', 'Cần xác minh: ' + text));
    if (detail.children.length > 1) target.append(detail);
    for (const text of reply.conflicts || []) target.append(ui.el('p', 'Nguồn mâu thuẫn: ' + text, 'shd-error'));
    if (reply.run_id) target.append(externalLink('Xem lượt ' + reply.intent, '/shd_agent?run=' + encodeURIComponent(reply.run_id)));
  }

  async function completed(runId) {
    for (let attempt = 0; attempt < 50; attempt += 1) {
      await new Promise(resolve => setTimeout(resolve, 2500));
      const reply = await ui.call('smart_helpdesk.agent_chat.result', {chat_id: chat, run_id: runId}, 'GET');
      if (reply.status !== 'running') return reply;
    }
    return {message: 'Hồ sơ vẫn đang được xử lý. Bạn có thể mở lượt để theo dõi.', run_id: runId, intent: 'tra cứu'};
  }

  form.addEventListener('submit', async event => {
    event.preventDefault();
    const message = input.value.trim();
    if (!message || send.disabled) return;
    const retry = lastMessage?.text === message;
    const key = retry ? lastMessage.key : crypto.randomUUID();
    lastMessage = {text: message, key};
    if (!retry) log.append(ui.el('p', message, 'shd-chat-bubble shd-chat-user'));
    const reply = ui.el('article', 'Đang kiểm tra…', 'shd-chat-bubble');
    log.append(reply);
    input.value = '';
    send.disabled = reset.disabled = true;
    revealLatest();
    try {
      const answer = await ui.call('smart_helpdesk.agent_chat.ask', {chat_id: chat, message, request_key: key});
      display(answer.status === 'running' ? await completed(answer.run_id) : answer, reply);
      if (answer.status === 'busy') {
        if (!input.value) input.value = message;
      } else {
        lastMessage = undefined;
      }
    } catch (error) {
      display({message: ui.error(error)}, reply);
      if (!input.value) input.value = message;
    } finally {
      send.disabled = reset.disabled = false;
      if (dialog.open) revealLatest();
    }
  });
}

function mountDeskChat(markup) {
  const body = document.querySelector('.main-section > #body');
  if (!body) return;
  const toolbar = document.createElement('div');
  toolbar.className = 'shd-desk-chat-toolbar';
  toolbar.hidden = true;
  toolbar.lang = 'vi';
  toolbar.innerHTML = markup;
  const launch = toolbar.querySelector('#agent-chat-open');
  const dialog = toolbar.querySelector('#agent-chat');
  dialog.lang = 'vi';
  dialog.classList.add('shd-desk-chat');
  body.before(toolbar);
  document.body.append(dialog);

  const wide = matchMedia('(min-width: 1280px)');
  mountChat(launch, dialog, () => !wide.matches);
  wide.addEventListener('change', () => {
    if (dialog.open) dialog.close();
  });
  function updateRoute() {
    toolbar.hidden = !/^\/desk\/(?:smart-helpdesk|shd-[\w-]+)(?:\/|$)/.test(location.pathname);
    if (toolbar.hidden && dialog.open) dialog.close();
  }
  frappe.router.on('change', updateRoute);
  updateRoute();
}

if (frappe.boot?.shd_agent_chat) {
  $(document).one('app_ready', () => mountDeskChat(frappe.boot.shd_agent_chat));
} else {
  frappe.ready?.(() => {
    const dialog = document.querySelector('.shd-workspace #agent-chat');
    if (dialog) mountChat(document.querySelector('#agent-chat-open'), dialog);
  });
}
})();
