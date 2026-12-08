(() => {
  const workOrder = 'SHD Work Order';
  const archived = ['Customer accepted', 'Closed', 'Cancelled'];
  const reviewFields = ['name', 'scope', 'status', 'customer', 'site', 'technician', 'restored_at', 'accepted_at'];
  const pageLength = 12;
  const esc = value => frappe.utils.escape_html(String(value ?? ''));
  const panes = {
    schedule: ['Lịch điều phối', 'Kiểm tra lịch trống và kỹ năng trước khi phân công.'],
    tech: ['Tác nghiệp KTV', 'Ghi nhận lượt đến, bằng chứng, giờ công và kết quả thử máy.'],
    acceptance: ['Nghiệm thu', 'Ghi xác nhận của khách trên gói đã hoàn tất kỹ thuật.'],
    history: ['Lịch sử gói', 'Tra cứu gói đã nghiệm thu, đã đóng hoặc đã hủy.']
  };
  const button = (label, action, style = 'btn-default') =>
    `<button type="button" class="btn btn-sm ${style}" data-action="${action}">${label}</button>`;

  class WorkReview {
    constructor(host, archive, openTab) {
      this.archive = archive;
      this.openTab = openTab;
      this.rows = [];
      this.page = 1;
      this.sequence = 0;
      this.selectionSequence = 0;
      this.search = '';
      this.status = '';
      this.root = $(`<div class="m03-review-grid">
        <section class="m03-review-panel">
          <header><h3>${archive ? 'Gói đã nghiệm thu, đã đóng hoặc đã hủy' : 'Gói chờ khách nghiệm thu'}</h3></header>
          <div class="m03-review-tools">
            <input type="search" class="form-control m03-review-search" aria-label="Tìm gói công việc" placeholder="Tìm mã gói, nội dung hoặc khách hàng…">
            ${archive ? `<select class="form-control m03-review-status" aria-label="Trạng thái gói trong lịch sử">
              <option value="">Tất cả trạng thái</option>
              ${archived.map(status => `<option value="${status}">${esc(shd_operations.statusLabel(status))}</option>`).join('')}
            </select>` : ''}
          </div>
          <p class="m03-review-message" role="status"></p>
          <div class="m03-review-rows"></div>
          <footer class="m03-review-pages" hidden>
            ${button('Trang trước', 'prev')}<span></span>${button('Trang sau', 'next')}
          </footer>
        </section>
        <section class="m03-review-panel m03-review-detail" aria-label="Chi tiết gói công việc"></section>
      </div>`).appendTo(host);
      this.root.on('input', '.m03-review-search', e => {
        this.search = e.target.value.trim();
        this.page = 1;
        this.sequence++;
        clearTimeout(this.searchTimer);
        this.searchTimer = setTimeout(() => this.load(), 250);
      });
      this.root.on('change', '.m03-review-status', e => {
        this.status = e.target.value;
        this.page = 1;
        this.load();
      });
      this.root.on('click', '[data-work]', e => this.select(e.currentTarget.dataset.work));
      this.root.on('click', '[data-action]', e => this.run(e.currentTarget.dataset.action));
    }

    async load(name) {
      clearTimeout(this.searchTimer);
      if (name) {
        this.selected = name;
        this.search = name;
        this.page = 1;
        this.status = '';
        this.root.find('.m03-review-search').val(name);
        this.root.find('.m03-review-status').val('');
      }
      const sequence = ++this.sequence;
      const message = this.root.find('.m03-review-message').text('Đang tải gói công việc…');
      try {
        const rows = await shd_operations.listWorkspaceRecords(workOrder, {
          fields: reviewFields,
          filters: {status: this.archive ? this.status || ['in', archived] : 'Technically complete'},
          search: this.search, searchFields: ['name', 'scope', 'customer'],
          page: this.page, pageLength
        });
        if (sequence !== this.sequence) return;
        if (!rows.length && this.page > 1) {
          this.page--;
          return this.load();
        }
        this.rows = rows.slice(0, pageLength);
        message.text(rows.length ? '' : this.search || this.status ? 'Chưa có gói khớp bộ lọc.' :
          this.archive ? 'Chưa có gói trong lịch sử.' : 'Chưa có gói chờ nghiệm thu.');
        const next = rows.length > pageLength;
        const paging = this.root.find('.m03-review-pages').prop('hidden', !next && this.page === 1);
        paging.find('span').text(`Trang ${this.page}`);
        paging.find('[data-action="prev"]').prop('disabled', this.page === 1);
        paging.find('[data-action="next"]').prop('disabled', !next);
        this.select(this.rows.some(row => row.name === this.selected) ? this.selected : this.rows[0]?.name);
      } catch {
        if (sequence !== this.sequence) return;
        this.rows = [];
        this.root.find('.m03-review-pages').prop('hidden', true);
        message.text('Không tải được danh sách. Mở lại tab để thử lại.');
        this.select();
      }
    }

    async select(name) {
      this.selected = name;
      const sequence = ++this.selectionSequence;
      const list = this.root.find('.m03-review-rows');
      list.html(this.rows.map(row => `<button type="button" class="m03-review-row" data-work="${esc(row.name)}" aria-pressed="${row.name === name}">
        <span><code>${esc(row.name)}</code><small>${esc(shd_operations.statusLabel(row.status))}</small></span>
        <strong>${esc(row.scope || row.name)}</strong>
        <small>${esc(row.customer || '')}${row.accepted_at ? ' · Nghiệm thu ' + esc(row.accepted_at) : ''}</small>
      </button>`).join(''));
      const detail = this.root.find('.m03-review-detail');
      this.doc = null;
      this.canAccept = false;
      if (!name) {
        detail.html('<p>Chọn gói công việc để xem chi tiết.</p>');
        return;
      }
      detail.html('<p role="status">Đang tải chi tiết gói…</p>');
      try {
        const doc = await frappe.db.get_doc(workOrder, name);
        const permission = this.archive ? null : (await frappe.call({
          method: 'smart_helpdesk.api.work_acceptance_availability',
          args: {work_order_id: name},
          silent: true
        })).message;
        if (sequence !== this.selectionSequence) return;
        this.doc = doc;
        this.canAccept = Boolean(permission?.allowed);
        const evidence = typeof doc.restoration_evidence === 'string' ? JSON.parse(doc.restoration_evidence) : doc.restoration_evidence;
        const rows = [
          ['Khách hàng', doc.customer], ['Kỹ thuật viên', doc.technician],
          ['Khôi phục lúc', doc.restored_at], ['Khách nghiệm thu lúc', doc.accepted_at],
          ['Tiêu chí thử máy', evidence?.criteria]
        ].filter(([, value]) => value);
        detail.html(`<div class="m03-review-code"><code>${esc(doc.name)}</code> · ${esc(shd_operations.statusLabel(doc.status))}</div>
          <h3>${esc(doc.scope || doc.name)}</h3>
          <dl>${rows.map(([label, value]) => `<dt>${label}</dt><dd>${esc(value)}</dd>`).join('')}</dl>
          ${Array.isArray(evidence?.measurements) && evidence.measurements.length ? `<h4>Kết quả đo</h4><ul>${evidence.measurements.map(m =>
            `<li>${esc(m.metric)} · ${esc(m.value)} ${esc(m.unit)}</li>`).join('')}</ul>` : ''}
          ${permission?.reason ? `<p class="m03-permission-note">${esc(permission.reason)}</p>` : ''}
          <div class="m03-inspector-actions">
            ${this.canAccept ? button('Khách nghiệm thu', 'accept', 'btn-primary') : ''}
            ${button('Lịch sử tác nghiệp', 'tech')}
            ${button('Mở hồ sơ', 'record')}
          </div>`);
      } catch {
        if (sequence === this.selectionSequence) detail.html('<p>Không tải được chi tiết gói công việc.</p>');
      }
    }

    run(action) {
      if (action === 'prev' || action === 'next') {
        this.page += action === 'prev' ? -1 : 1;
        return this.load();
      }
      if (action === 'record') return frappe.set_route('Form', workOrder, this.selected);
      if (action === 'tech') return this.openTab('tech', this.selected);
      if (action === 'accept' && this.canAccept) {
        return shd_operations.openCommand(this.doc, record => this.openTab('history', record.name),
          {command: 'accept_work', stayOnPage: true});
      }
    }
  }

  function routeWorkOrder() {
    return typeof frappe.route_options?.work_order === 'string' ? frappe.route_options.work_order : '';
  }

  frappe.pages['shd-dispatch'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({parent: wrapper, title: 'Điều phối & tác nghiệp', single_column: true});
    const roles = frappe.user_roles || [];
    const isTechnician = roles.includes('AIS Field Technician') &&
      !roles.some(role => ['AIS Dispatcher', 'AIS Service Manager'].includes(role));
    const initial = routeWorkOrder();
    const host = $(`<div class="shd-m03">
      <header class="m03-heading">
        <h2></h2><p></p>
      </header>
      <nav class="m03-tabs" aria-label="Chế độ làm việc M03">
        ${Object.entries(panes).map(([key, [title]]) =>
          `<button type="button" class="btn btn-sm" data-view="${key}" aria-pressed="false">${title}</button>`).join('')}
      </nav>
      ${Object.entries(panes).map(([key, [title]]) => `<section data-panel="${key}" aria-label="${title}" hidden></section>`).join('')}
    </div>`).appendTo(page.main);
    page.add_menu_item('Về Smart Helpdesk', () => frappe.set_route('Workspaces', 'Smart Helpdesk'));
    page.add_menu_item('Danh sách gói công việc', () => frappe.set_route('List', 'SHD Work Order'));
    frappe.require('/assets/smart_helpdesk/js/operations.js', () => {
      let schedule;
      let technician;
      const review = {};
      const openTab = (key, name) => {
        const panel = host.find(`[data-panel="${key}"]`);
        host.find('[data-panel]').each((_, el) => { el.hidden = el.dataset.panel !== key; });
        host.find('[data-view]').each((_, el) => el.setAttribute('aria-pressed', String(el.dataset.view === key)));
        host.find('.m03-heading h2').text(panes[key][0]);
        host.find('.m03-heading p').text(panes[key][1]);
        if (key === 'schedule') {
          if (!schedule) schedule = shd_operations.openDispatchSchedule(null, name, panel, openTab);
          else schedule.refresh(name);
        } else if (key === 'tech') {
          if (!technician) technician = shd_operations.openTechnicianWorkspace(null, name, panel, openTab);
          else if (name) technician.refresh(name);
        } else {
          review[key] ||= new WorkReview(panel, key === 'history', openTab);
          review[key].load(name);
        }
      };
      wrapper.shdDispatch = {openTab, defaultTab: isTechnician ? 'tech' : 'schedule'};
      host.on('click', '.m03-tabs [data-view]', e => openTab(e.currentTarget.dataset.view));
      openTab(initial ? 'schedule' : wrapper.shdDispatch.defaultTab, initial);
    });
  };

  frappe.pages['shd-dispatch'].on_page_show = wrapper => {
    const id = routeWorkOrder();
    wrapper.shdDispatch?.openTab(id ? 'schedule' : wrapper.shdDispatch.defaultTab, id);
  };
})();
