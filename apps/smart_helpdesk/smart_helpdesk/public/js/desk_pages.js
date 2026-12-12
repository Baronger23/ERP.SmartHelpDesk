(() => {
  if (window.shd_desk_pages) return;

  function element(tag, text, parent, className = '') {
    const node = document.createElement(tag);
    node.className = className;
    if (text !== undefined) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  }

  function control(parent, definition, changed) {
    const holder = element('div', undefined, parent, 'shd-desk-filter');
    return frappe.ui.form.make_control({
      parent: holder,
      df: {...definition, change: changed},
      render_input: true
    });
  }

  function companyOptions(companies) {
    return [{value: '', label: 'Toàn bộ phạm vi'}, ...companies.map(value => ({value, label: value}))];
  }

  function button(parent, label, action, className = 'btn-default') {
    const node = element('button', label, parent, 'btn ' + className);
    node.type = 'button';
    node.addEventListener('click', action);
    return node;
  }

  const statusLabels = {
    Active: 'Đã kích hoạt', Draft: 'Bản nháp', Revoked: 'Đã thu hồi',
    Applied: 'Đã ghi nhận', Failed: 'Thất bại', Pending: 'Chờ xử lý'
  };
  const valueLabels = {
    service_type: {Repair: 'Sửa chữa', Consultation: 'Tư vấn', PM: 'Bảo trì định kỳ'},
    authority: {Accept: 'Nghiệm thu', 'Approve Cost': 'Duyệt chi phí'},
    resource_type: {All: 'Toàn bộ', Service: 'Dịch vụ', Inventory: 'Kho', Finance: 'Tài chính', Knowledge: 'Tri thức', Administration: 'Quản trị'},
    actions: {'read,operate': 'Xem, thao tác', read: 'Xem'}
  };

  function mountHome(wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: 'Trang chủ', single_column: true});
    const root = element('section', undefined, page.main[0], 'shd-module-page shd-desk-home');
    const heading = element('header', undefined, root, 'shd-desk-heading');
    const title = element('div', undefined, heading);
    element('h1', 'Vận hành dịch vụ', title);
    element('p', 'Công việc và hồ sơ trong phạm vi truy cập của bạn.', title);
    const scope = element('div', undefined, heading, 'shd-desk-scope');
    const notice = element('p', '', root, 'shd-desk-notice');
    notice.setAttribute('role', 'status');
    const metrics = element('div', undefined, root, 'shd-desk-metrics');
    const grid = element('nav', undefined, root, 'shd-desk-module-grid');
    grid.setAttribute('aria-label', 'Các module nghiệp vụ');
    let company, version = 0;

    async function refresh() {
      const turn = ++version;
      notice.textContent = 'Đang tải tổng quan…';
      try {
        const {message: data} = await frappe.call({
          method: 'smart_helpdesk.desk_queries.overview',
          args: {company: company?.get_value() || undefined}
        });
        if (turn !== version) return;
        if (!company) {
          company = control(scope, {
            fieldname: 'company', label: 'Công ty', fieldtype: 'Select',
            options: companyOptions(data.companies)
          }, refresh);
        }
        metrics.replaceChildren();
        for (const metric of data.metrics) {
          const card = element('section', undefined, metrics, 'shd-desk-metric');
          element('span', metric.label, card);
          element('strong', Number(metric.value).toLocaleString('vi-VN'), card);
        }
        grid.replaceChildren();
        for (const module of data.modules) {
          const card = element('a', undefined, grid, 'shd-desk-module');
          card.href = '/desk/' + module.route;
          const line = element('div', undefined, card, 'shd-desk-module-top');
          element('span', module.id, line, 'shd-desk-module-code');
          if (module.count !== null) {
            element('span', Number(module.count).toLocaleString('vi-VN') + ' ' + module.count_label.toLowerCase(), line, 'shd-desk-module-count');
          }
          element('h2', module.title, card);
          element('p', module.description, card);
          card.addEventListener('click', event => {
            if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
            event.preventDefault();
            frappe.set_route(module.route);
          });
        }
        notice.textContent = data.modules.length ? '' : 'Chưa có module được cấp quyền cho tài khoản này.';
      } catch (_) {
        if (turn === version) notice.textContent = 'Không tải được tổng quan. Kiểm tra kết nối rồi thử lại.';
      }
    }
    page.set_primary_action('Làm mới', refresh, 'refresh-cw');
    wrapper.shdDeskController = {refresh};
    refresh();
  }

  function mountRegister(wrapper, module) {
    const customers = module === 'customers';
    const page = frappe.ui.make_app_page({
      parent: wrapper, title: customers ? 'Khách hàng & hợp đồng' : 'Quản trị & kiểm soát', single_column: true
    });
    const root = element('section', undefined, page.main[0], 'shd-module-page shd-desk-register');
    const heading = element('header', undefined, root, 'shd-desk-heading');
    const title = element('div', undefined, heading);
    element('h1', customers ? 'Khách hàng & hợp đồng' : 'Quản trị & kiểm soát', title);
    element('p', customers ? 'Theo dõi địa điểm, hợp đồng và thẩm quyền khách hàng.' : 'Kiểm tra quyền truy cập và truy vết thao tác nghiệp vụ.', title);
    const tabs = element('nav', undefined, root, 'shd-desk-tabs');
    tabs.setAttribute('aria-label', 'Nhóm hồ sơ');
    const filters = element('div', undefined, root, 'shd-desk-filters');
    const notice = element('p', '', root, 'shd-desk-notice');
    notice.setAttribute('role', 'status');
    const content = element('div', undefined, root, 'shd-desk-register-content');
    const paging = element('div', undefined, root, 'shd-desk-pagination');
    let tab, offset = 0, version = 0, ready = false, metadata, masters = {};
    const company = control(filters, {fieldname: 'company', label: 'Công ty', fieldtype: 'Select', options: companyOptions([])}, changed);
    const search = control(filters, {fieldname: 'query', label: 'Tìm hồ sơ', fieldtype: 'Data'}, changed);
    const status = control(filters, {
      fieldname: 'status', label: 'Trạng thái', fieldtype: 'Select',
      options: [{value: '', label: 'Tất cả trạng thái'}, ...Object.entries(statusLabels).map(([value, label]) => ({value, label}))]
    }, changed);

    function changed() {
      if (!ready) return;
      offset = 0;
      refresh();
    }

    function renderTable(data) {
      content.replaceChildren();
      if (!data.items.length) {
        element('div', 'Không có hồ sơ phù hợp.', content, 'shd-desk-empty');
        return;
      }
      const region = element('div', undefined, content, 'shd-desk-table-region');
      region.tabIndex = 0;
      region.setAttribute('role', 'region');
      region.setAttribute('aria-label', data.label + ', có thể cuộn ngang');
      const table = element('table', undefined, region, 'shd-desk-table');
      const header = element('tr', undefined, element('thead', undefined, table));
      for (const column of data.columns) element('th', column.label, header).scope = 'col';
      element('th', 'Hồ sơ', header).scope = 'col';
      const body = element('tbody', undefined, table);
      for (const row of data.items) {
        const line = element('tr', undefined, body);
        for (const [index, column] of data.columns.entries()) {
          const cell = element('td', undefined, line);
          let value = row[column.field];
          if (column.field === 'status') {
            const badge = element('span', statusLabels[value] || value || '—', cell, 'shd-desk-status');
            badge.dataset.status = value || '';
          } else {
            if (['valid_from', 'valid_until', 'creation', 'occurred_at'].includes(column.field) && value) {
              value = shd_operations.ui.time(value);
            }
            value = valueLabels[column.field]?.[value] || value;
            element(index === 0 ? 'strong' : 'span', value || '—', cell);
          }
          if (index === 0) element('small', row.name, cell, 'shd-desk-record-id');
        }
        button(element('td', undefined, line), 'Mở hồ sơ', () => frappe.set_route('Form', data.doctype, row.name));
      }
    }

    async function refresh() {
      const turn = ++version;
      notice.textContent = 'Đang tải hồ sơ…';
      try {
        const {message: data} = await frappe.call({
          method: 'smart_helpdesk.desk_queries.register',
          args: {module, tab, company: company.get_value() || undefined,
            query: search.get_value() || '', status: status.get_value() || undefined, offset}
        });
        if (turn !== version) return;
        tab = data.tab;
        metadata = data;
        if (!ready) {
          company.df.options = companyOptions(data.companies);
          company.refresh();
          ready = true;
        }
        tabs.replaceChildren();
        for (const item of data.tabs) {
          const node = button(tabs, item.label, () => {tab = item.key; offset = 0; status.set_value(''); refresh();});
          node.setAttribute('aria-current', item.key === tab ? 'page' : 'false');
        }
        renderTable(data);
        paging.replaceChildren();
        element('span', 'Trang ' + (Math.floor(offset / 20) + 1), paging);
        button(paging, 'Trước', () => {offset = Math.max(0, offset - 20); refresh();}).disabled = offset === 0;
        button(paging, 'Tiếp', () => {offset += 20; refresh();}).disabled = !data.has_more;
        notice.textContent = '';
        page.clear_primary_action();
        if (masters[data.doctype]) {
          const labels = {'SHD Agreement': 'Tạo hợp đồng', 'SHD Site': 'Tạo địa điểm', 'SHD Access Grant': 'Cấp quyền truy cập', 'SHD Contact Authority': 'Thêm thẩm quyền'};
          page.set_primary_action(labels[data.doctype], () => shd_operations.openMaster(refresh, data.doctype), 'plus');
        }
      } catch (_) {
        if (turn === version) notice.textContent = 'Không tải được hồ sơ. Kiểm tra quyền và kết nối rồi thử lại.';
      }
    }
    page.add_inner_button('Làm mới', refresh);
    page.add_menu_item('Mở danh sách nguồn', () => metadata && frappe.set_route('List', metadata.doctype));
    wrapper.shdDeskController = {refresh};
    frappe.call('smart_helpdesk.api.master_catalog')
      .then(response => {masters = response.message || {}; refresh();})
      .catch(() => refresh());
  }

  window.shd_desk_pages = {mountHome, mountRegister};
})();
