$(() => {
  const updateScope = () => {
    const [view, target] = frappe.get_route() || [];
    const workspace = view === 'Workspaces' && target === 'Smart Helpdesk';
    const documentView = typeof target === 'string' && target.startsWith('SHD ');
    if (workspace || documentView) document.body.dataset.shdDesk = workspace ? 'workspace' : 'records';
    else delete document.body.dataset.shdDesk;

    if (!workspace) return;
    const container = document.querySelector('.editor-js-container');
    if (!container || container.querySelector('.shd-desk-intro')) return;

    const intro = document.createElement('section');
    intro.className = 'shd-desk-intro';
    intro.lang = 'vi';
    intro.innerHTML = '<div class="shd-desk-brand"><span aria-hidden="true">AIS</span><div><h2>Vận hành dịch vụ</h2><p>Từ tiếp nhận yêu cầu đến bảo trì, vật tư và nghiệm thu.</p></div></div>';
    const nav = document.createElement('nav');
    nav.setAttribute('aria-label', 'Màn hình nghiệp vụ Smart Helpdesk');
    const roles = frappe.user_roles || frappe.boot.user.roles || [];
    const namedStaff = frappe.session.user !== 'Administrator';
    const links = [['/shd_knowledge', 'Tri thức kỹ thuật', true],
      ['/shd_agent', 'Trợ lý nghiệp vụ', namedStaff && ['AIS Field Technician', 'AIS Dispatcher', 'AIS Warehouse Keeper',
        'AIS Purchasing', 'AIS Billing Accountant', 'AIS Service Manager'].some(role => roles.includes(role))],
      ['/shd_work', 'Công việc của tôi', namedStaff && roles.includes('AIS Field Technician')]];
    for (const [href, text, visible] of links) {
      if (!visible) continue;
      const link = document.createElement('a');
      link.href = href;
      link.textContent = text;
      nav.append(link);
    }
    intro.append(nav);
    container.prepend(intro);
  };
  frappe.router.on('change', updateScope);
  $(document).on('page-change', updateScope);
  updateScope();
});
