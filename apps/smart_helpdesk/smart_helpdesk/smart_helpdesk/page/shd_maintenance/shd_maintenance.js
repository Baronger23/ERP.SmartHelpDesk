(() => {
  function showFromRoute(controller, options = frappe.route_options || {}) {
    const {section, equipment, occurrence, work_order, finding} = options;
    if (section === 'pm') controller.openPm(occurrence || null, equipment || '', {finding});
    else if (equipment) controller.openEquipment(equipment, work_order);
    else controller.select('equipment');
  }

  frappe.pages['shd-maintenance'].on_page_load = wrapper => {
    const canOpenPm = frappe.session.user === 'Administrator' ||
      (frappe.user_roles || []).some(role => ['AIS Service Manager', 'AIS Dispatcher', 'AIS Field Technician'].includes(role));
    const page = frappe.ui.make_app_page({parent: wrapper, title: 'Thiết bị & bảo trì', single_column: true});
    const host = $(`<div class="shd-module-page">
      <header class="shd-module-heading">
        <h2>Thiết bị & bảo trì</h2>
        <p>Tìm thiết bị, xem lịch sử và xử lý các kỳ bảo trì cùng bất thường phát sinh.</p>
      </header>
      <nav class="shd-module-switch" aria-label="Màn làm việc bảo trì">
        <button type="button" class="btn" data-section="equipment">Hồ sơ thiết bị</button>
        <button type="button" class="btn" data-section="pm">Kỳ bảo trì & bất thường</button>
      </nav>
      <section data-pane="equipment" aria-label="Hồ sơ thiết bị"></section>
      <section data-pane="pm" aria-label="Kỳ bảo trì và bất thường" hidden></section>
    </div>`).appendTo(page.main);
    host.toggleClass('shd-module-equipment-only', !canOpenPm);
    if (!canOpenPm) host.find('.shd-module-switch').prop('hidden', true);
    const initialRoute = frappe.route_options || {};
    page.add_menu_item('Về Smart Helpdesk', () => frappe.set_route('Workspaces', 'Smart Helpdesk'));
    page.add_menu_item('Danh sách kỳ bảo trì', () => frappe.set_route('List', 'SHD PM Occurrence'));
    page.add_menu_item('Danh sách thiết bị', () => frappe.set_route('List', 'SHD Equipment'));

    frappe.require(['/assets/smart_helpdesk/css/shd_module.css', '/assets/smart_helpdesk/js/operations.js'], () => {
      let equipmentView;
      let pmView;
      const selectPane = section => {
        host.find('[data-pane]').each((_, pane) => { pane.hidden = pane.dataset.pane !== section; });
        host.find('.shd-module-switch [data-section]').each((_, tab) => {
          const selected = tab.dataset.section === section;
          $(tab).toggleClass('btn-primary', selected).toggleClass('btn-default', !selected);
          tab.setAttribute('aria-pressed', String(selected));
        });
      };
      const controller = {
        openEquipment(id, workOrder) {
          selectPane('equipment');
          if (!equipmentView) {
            equipmentView = shd_operations.openEquipmentProfile(null, id, {
              host: host.find('[data-pane="equipment"]'), openPm: controller.openPm,
              openFinding(finding,equipment){controller.openPm(finding.pm_occurrence?.occurrence,equipment,{finding:finding.finding});}
            });
            if(workOrder)equipmentView.ready.then(()=>equipmentView.openWork(workOrder));
          } else {
            equipmentView.refresh(id,Boolean(workOrder)).then(()=>workOrder && equipmentView.openWork(workOrder));
          }
        },
        openPm(occurrence, equipment, options = {}) {
          if (!canOpenPm) return controller.openEquipment(equipment);
          selectPane('pm');
          if (!pmView) {
            pmView = shd_operations.openPmWorkspace(null, occurrence, equipment, {
              host: host.find('[data-pane="pm"]'), openEquipment: controller.openEquipment, finding:options.finding
            });
          } else if (occurrence !== undefined || equipment !== undefined) {
            pmView.refresh(occurrence, equipment, options);
          }
        },
        select(section) {
          if (section === 'pm') controller.openPm();
          else controller.openEquipment();
        }
      };
      wrapper.shdMaintenance = controller;
      host.on('click', '.shd-module-switch [data-section]', event => {
        const leave=()=>controller.select(event.currentTarget.dataset.section);
        if(!host.find('[data-pane="pm"]').prop('hidden') && pmView?.guard)pmView.guard(leave);else leave();
      });
      showFromRoute(controller, initialRoute);
    });
  };
  frappe.pages['shd-maintenance'].on_page_show = wrapper => {
    if (wrapper.shdMaintenance) showFromRoute(wrapper.shdMaintenance);
  };
})();
