$(() => {
  function updateScope() {
    const route = frappe.get_route() || [];
    const workspace = route[0] === 'Workspaces' && route[1] === 'Smart Helpdesk';
    const record = ['List', 'Form', 'Tree', 'Report'].includes(route[0]) && String(route[1] || '').startsWith('SHD ');
    const module = String(route[0] || '').startsWith('shd-');
    document.body.toggleAttribute('data-shd-desk', workspace || record || module);
    if (workspace && frappe.boot?.page_info?.['shd-home']) frappe.set_route('shd-home');
  }
  frappe.router.on('change', updateScope);
  $(document).on('page-change', updateScope);
  updateScope();
});
