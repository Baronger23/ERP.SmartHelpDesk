(() => {
  const snapshotFromRoute = () => typeof frappe.route_options?.snapshot === 'string' ? frappe.route_options.snapshot : '';

  frappe.pages['shd-kpi'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({parent: wrapper, title: 'Báo cáo & KPI', single_column: true});
    const host = $(`<div class="shd-module-page">
      <header class="shd-module-heading">
        <h2>Báo cáo dịch vụ</h2>
        <p>Xem chỉ số theo kỳ, đối chiếu phiên bản và mở hồ sơ nguồn.</p>
      </header>
      <section class="shd-kpi-content" aria-label="Chỉ số và hồ sơ nguồn"></section>
    </div>`).appendTo(page.main);
    const snapshot = snapshotFromRoute();
    page.add_menu_item('Về Smart Helpdesk', () => frappe.set_route('Workspaces', 'Smart Helpdesk'));
    page.add_menu_item('Danh sách bản báo cáo', () => frappe.set_route('List', 'SHD KPI Snapshot'));
    frappe.require(['/assets/smart_helpdesk/css/shd_module.css', '/assets/smart_helpdesk/js/operations.js'], () => {
      wrapper.shdKpi = shd_operations.openKpiDashboard(null, snapshot, host.find('.shd-kpi-content'));
    });
  };
  frappe.pages['shd-kpi'].on_page_show = wrapper => wrapper.shdKpi?.refresh(snapshotFromRoute());
})();
