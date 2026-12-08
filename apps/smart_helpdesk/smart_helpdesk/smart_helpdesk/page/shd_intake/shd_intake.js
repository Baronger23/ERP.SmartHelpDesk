(() => {
  const requestType = 'SHD Request';
  const slaLabels = {
    '': 'Tất cả ca đang mở',
    overdue_response: 'Trễ phản hồi',
    overdue_restoration: 'Trễ khôi phục',
    on_wait: 'Đang chờ theo SLA',
    due_soon: 'Sắp đến hạn',
    missing_deadline: 'Chưa có hạn SLA',
    on_track: 'Trong hạn'
  };
  const featured = ['', 'overdue_response', 'overdue_restoration', 'on_wait'];
  const historyStatuses = {Closed: 'Đã đóng', Cancelled: 'Đã hủy', Rejected: 'Đã từ chối', Duplicate: 'Trùng yêu cầu'};
  const historyFields = ['name', 'subject', 'status', 'customer', 'site', 'equipment', 'priority',
    'service_owner', 'closed_at', 'response_due', 'restoration_due'];
  const pageLength = 12;
  const esc = value => frappe.utils.escape_html(String(value ?? ''));
  const display = value => esc(value || '—');
  const badge = (label, tone = '') => `<span class="m02-badge ${tone}">${esc(label)}</span>`;
  const tone = key => key.startsWith('overdue') ? 'overdue' : ['on_wait', 'due_soon'].includes(key) ? 'attention' : '';
  const button = (label, action, style = 'btn-default') =>
    `<button class="btn btn-sm ${style}" type="button" data-action="${action}">${label}</button>`;

  class IntakeQueue {
    constructor(page) {
      this.catalog = [];
      this.items = [];
      this.locations = new Map();
      this.equipment = new Map();
      this.page = 1;
      this.mode = 'open';
      this.modeSearch = {open: '', history: ''};
      this.historyStatus = '';
      this.sla = '';
      this.search = '';
      this.loadRevision = 0;
      this.detailRevision = 0;
      this.root = $(`
        <div class="shd-m02">
          <div class="m02-heading">
            <div><h2>Hàng đợi dịch vụ</h2><p>Xem yêu cầu đang mở, hạn phản hồi và hạn khôi phục.</p></div>
            <div class="m02-heading-actions">
              ${button('Làm mới', 'refresh')}
              <button class="btn btn-sm btn-primary m02-intake" type="button" data-action="intake" hidden>＋ Tiếp nhận yêu cầu</button>
            </div>
          </div>
          <div class="m02-modes" aria-label="Chế độ xem yêu cầu">
            <button type="button" class="btn btn-sm" data-view="open" aria-pressed="true">Đang mở</button>
            <button type="button" class="btn btn-sm" data-view="history" aria-pressed="false">Lịch sử</button>
          </div>
          <div class="m02-cards" aria-label="Tình trạng SLA">${featured.map(key =>
            `<button type="button" data-sla="${key}" aria-pressed="false">
              <span>${slaLabels[key]}</span><strong>—</strong>
            </button>`).join('')}</div>
          <div class="m02-layout">
            <section class="m02-panel">
              <header class="m02-panel-heading"><h3>Yêu cầu dịch vụ</h3></header>
              <div class="m02-filters">
                <input class="form-control m02-search" type="search" placeholder="Tìm mã ca, nội dung, khách hàng…" aria-label="Tìm yêu cầu">
                <select class="form-control m02-sla" aria-label="Lọc theo SLA">${Object.entries(slaLabels).map(([key, label]) =>
                  `<option value="${key}">${label}</option>`).join('')}</select>
                <select class="form-control m02-history-status" aria-label="Trạng thái trong lịch sử" hidden>
                  <option value="">Tất cả trạng thái</option>
                  ${Object.entries(historyStatuses).map(([value, label]) => `<option value="${value}">${label}</option>`).join('')}
                </select>
              </div>
              <p class="m02-feedback" role="status"></p>
              <div class="m02-items"></div>
              <div class="m02-pagination" hidden>
                ${button('Trang trước', 'prev')}<span></span>${button('Trang sau', 'next')}
              </div>
            </section>
            <section class="m02-panel m02-detail" aria-label="Chi tiết yêu cầu"></section>
          </div>
        </div>`).appendTo(page.main);

      this.root.on('click', '[data-sla]', e => this.filter(e.currentTarget.dataset.sla));
      this.root.on('click', '[data-view]', e => this.showMode(e.currentTarget.dataset.view));
      this.root.on('change', '.m02-sla', e => this.filter(e.target.value));
      this.root.on('change', '.m02-history-status', e => {
        this.historyStatus = e.target.value;
        this.page = 1;
        this.load();
      });
      this.root.on('input', '.m02-search', e => {
        this.search = e.target.value.trim();
        this.page = 1;
        // Invalidate any response from the previous search while waiting for the new input.
        this.loadRevision++;
        clearTimeout(this.searchTimer);
        this.searchTimer = setTimeout(() => this.load(), 250);
      });
      this.root.on('click', '.m02-record', e => {
        this.select(e.currentTarget.dataset.request);
        if (matchMedia('(max-width: 800px)').matches) {
          this.root.find('.m02-detail')[0].scrollIntoView({block:'start'});
        }
      });
      this.root.on('click', '[data-action]', e => this.run(e.currentTarget.dataset));
      this.loadCatalog();
      this.load();
    }

    async loadCatalog() {
      try {
        this.catalog = (await frappe.call('smart_helpdesk.api.catalog')).message || [];
        this.root.find('.m02-intake').prop('hidden', !this.intakeCommand());
        this.renderDetail();
      } catch {
        this.root.find('.m02-heading p').text('Không tải được quyền thao tác. Tải lại trang để thử lại.');
      }
    }

    intakeCommand() {
      return this.catalog.find(item => item.command === 'receive_request');
    }

    filter(key) {
      this.sla = key;
      this.page = 1;
      this.root.find('.m02-sla').val(key);
      this.load();
    }

    showMode(mode, name) {
      if (mode === this.mode && !name) return;
      this.modeSearch[this.mode] = this.search;
      this.mode = mode;
      this.page = 1;
      this.items = [];
      this.select(undefined);
      this.search = name || this.modeSearch[mode];
      this.root.find('.m02-search').val(this.search);
      if (name) {
        this.selected = name;
        this.historyStatus = '';
        this.root.find('.m02-history-status').val('');
      }
      this.load();
    }

    async fetchRows() {
      if (this.mode === 'open') {
        const {message} = await frappe.call({
          method: 'smart_helpdesk.api.sla_queue',
          args: {sla_status: this.sla, search: this.search, page: this.page, page_length: pageLength},
          silent: true
        });
        return message;
      }
      const rows = await shd_operations.listWorkspaceRecords(requestType, {
        fields: historyFields,
        filters: {status: this.historyStatus || ['in', Object.keys(historyStatuses)]},
        search: this.search, searchFields: ['name', 'subject', 'customer', 'equipment'],
        page: this.page, pageLength
      });
      return {
        items: rows.slice(0, pageLength).map(row => ({...row, request: row.name, owner: row.service_owner})),
        hasMore: rows.length > pageLength,
        timezone: frappe.boot.time_zone?.system
      };
    }

    async load() {
      clearTimeout(this.searchTimer);
      const revision = ++this.loadRevision;
      const history = this.mode === 'history';
      const feedback = this.root.find('.m02-feedback');
      feedback.text('Đang tải yêu cầu…');
      this.root.find('.m02-cards, .m02-sla').prop('hidden', history);
      this.root.find('.m02-history-status').prop('hidden', !history);
      this.root.find('.m02-panel-heading h3').text(history ? 'Lịch sử yêu cầu' : 'Yêu cầu dịch vụ');
      this.root.find('[data-view]').each((_, el) => el.setAttribute('aria-pressed', String(el.dataset.view === this.mode)));
      this.root.find('[data-sla]').each((_, el) => el.setAttribute('aria-pressed', String(el.dataset.sla === this.sla)));
      try {
        const data = await this.fetchRows();
        if (revision !== this.loadRevision) return;
        const pages = history ? null : Math.max(1, Math.ceil(data.total_count / data.page_length));
        if (this.page > 1 && !data.items.length) {
          this.page = pages || this.page - 1;
          return this.load();
        }
        const [locations, equipment] = await Promise.all([
          this.readLabels(data.items, 'site', 'SHD Site', 'title'),
          this.readLabels(data.items, 'equipment', 'SHD Equipment', 'equipment_code')
        ]);
        if (revision !== this.loadRevision) return;
        this.locations = locations;
        this.equipment = equipment;
        this.items = data.items;
        this.timezone = data.timezone;
        this.root.find('[data-sla]').each((_, el) => {
          $(el).find('strong').text(data.summary?.[el.dataset.sla || 'total'] ?? 0);
        });
        const emptyMessage = this.search || (history ? this.historyStatus : this.sla) ? 'Chưa có yêu cầu khớp bộ lọc.' :
          history ? 'Chưa có yêu cầu trong lịch sử.' : 'Chưa có yêu cầu đang mở.';
        feedback.text(data.items.length ? (history ? '' : `${data.total_count} yêu cầu`) : emptyMessage);
        const hasNext = history ? data.hasMore : this.page < pages;
        const pagination = this.root.find('.m02-pagination').prop('hidden', this.page <= 1 && !hasNext);
        pagination.find('span').text(pages ? `Trang ${this.page} / ${pages}` : `Trang ${this.page}`);
        pagination.find('[data-action="prev"]').prop('disabled', this.page <= 1);
        pagination.find('[data-action="next"]').prop('disabled', !hasNext);
        this.select(this.items.some(item => item.request === this.selected) ? this.selected : this.items[0]?.request);
      } catch {
        if (revision !== this.loadRevision) return;
        this.items = [];
        this.root.find('.m02-pagination').prop('hidden', true);
        feedback.text('Không tải được hàng đợi. Bấm Làm mới để thử lại.');
        this.select(undefined);
      }
    }

    async readLabels(rows, key, doctype, field) {
      const names = [...new Set(rows.map(row => row[key]).filter(Boolean))];
      if (!names.length) return new Map();
      try {
        const links = await frappe.db.get_list(doctype, {
          filters: {name: ['in', names]}, fields: ['name', field], limit: names.length
        });
        return new Map(links.map(row => [row.name, row[field]]));
      } catch {
        return new Map();
      }
    }

    async select(name) {
      const activeElement = document.activeElement;
      const restoreFocus = activeElement?.matches('.m02-record') && this.root[0].contains(activeElement);
      this.selected = name;
      this.doc = null;
      this.detailError = false;
      const revision = ++this.detailRevision;
      const items = this.root.find('.m02-items').html(this.items.map(item => this.renderRow(item)).join(''));
      if (restoreFocus && name) items.children('[aria-pressed="true"]').trigger('focus');
      this.renderDetail();
      if (!name) return;
      try {
        const doc = await frappe.db.get_doc(requestType, name);
        if (revision !== this.detailRevision) return;
        this.doc = doc;
      } catch {
        if (revision !== this.detailRevision) return;
        this.detailError = true;
      }
      this.renderDetail();
    }

    renderRow(item) {
      const due = item.time_remaining_response_min != null ? ['Hạn phản hồi', item.response_due] :
        item.time_remaining_restoration_min != null ? ['Hạn khôi phục', item.restoration_due] : [];
      return `<button type="button" class="m02-record" data-request="${esc(item.request)}" aria-pressed="${item.request === this.selected}">
        <span class="m02-record-top"><code>${esc(item.request)}</code>${item.sla_status
          ? badge(slaLabels[item.sla_status] || item.sla_label, tone(item.sla_status))
          : badge(historyStatuses[item.status] || item.status)}</span>
        <strong>${esc(item.subject || 'Yêu cầu dịch vụ')}</strong>
        <small>${[this.equipment.get(item.equipment) || item.equipment, this.locations.get(item.site) || item.site, item.customer].filter(Boolean).map(esc).join(' · ')}</small>
        <small>${esc(item.owner || 'Chưa phân công')}${due.length ? ' · ' + esc(due.join(' ')) : ''}</small>
        ${item.closed_at ? `<small>Đóng lúc ${esc(item.closed_at)}</small>` : ''}
        ${item.is_waiting ? `<small>Đang chờ: ${display(item.wait_reason)} · ETA ${display(item.current_eta)}</small>` : ''}
      </button>`;
    }

    renderDetail() {
      const item = this.items.find(row => row.request === this.selected);
      const detail = this.root.find('.m02-detail');
      if (!item) {
        detail.html('<p class="m02-feedback">Chọn yêu cầu để xem chi tiết.</p>');
        return;
      }
      const fields = [
        ['Khách hàng', item.customer], ['Địa điểm', this.locations.get(item.site) || item.site],
        ['Thiết bị', this.equipment.get(item.equipment) || item.equipment],
        ['Ưu tiên', item.status === 'Received' ? 'Chưa phân loại' : shd_operations.statusLabel(item.priority)],
        ['Người phụ trách', item.owner], ['Hạn phản hồi', item.response_due],
        ['Hạn khôi phục', item.restoration_due]
      ];
      if (item.is_waiting) fields.push(['Lý do chờ', item.wait_reason], ['Dự kiến tiếp tục', item.current_eta]);
      const doc = this.doc;
      const timeline = doc ? [
        ['Khách báo', doc.reported_at], ['AIS nhận yêu cầu', doc.received_at],
        ['Đã phản hồi khách', doc.acknowledged_at], ['Đã khôi phục', doc.restored_at],
        ['Khách đã nghiệm thu', doc.accepted_at], ['Đã đóng yêu cầu', doc.closed_at]
      ].filter(([, at]) => at) : [];
      const allowed = key => this.catalog.some(c => c.command === key);
      const history = Boolean(historyStatuses[item.status]);
      if (doc?.status === 'Closed' && doc.details) {
        const details = typeof doc.details === 'string' ? JSON.parse(doc.details) : doc.details;
        if (details?.closure_reason) fields.push(['Lý do đóng', details.closure_reason]);
        if (details?.closed_by) fields.push(['Người đóng', details.closed_by]);
      }
      const waits = item.waits || [];
      const waitDetails = waits.map(wait => `
        <li>${display(wait.reason)}<small>${display(wait.owner)} · ETA ${display(wait.eta_display)}</small>
          ${doc && allowed('end_wait') ?
            `<button class="btn btn-sm btn-default" type="button" data-action="end_wait" data-interval="${esc(wait.source.name)}">Kết thúc chờ</button>` : ''}
        </li>`).join('');
      const actions = [
        doc && ['Received', 'Triage'].includes(doc.status) && allowed('triage') && button('Phân loại', 'triage', 'btn-primary'),
        doc && !history && !doc.acknowledged_at && allowed('acknowledge') && button('Phản hồi khách', 'acknowledge'),
        doc && !history && !item.is_waiting && allowed('wait') && button('Ghi nhận chờ', 'wait'),
        doc && (doc.status === 'Ready' || doc.incident && doc.status === 'Active') && allowed('create_work_order') &&
          button('Tạo gói công việc', 'create_work_order'),
        doc?.status === 'Accepted' && !waits.length && allowed('close_request') &&
          button('Đóng yêu cầu', 'close_request', 'btn-primary'),
        button('Mở hồ sơ', 'record')
      ].filter(Boolean).join('');
      detail.html(`
        <div class="m02-record-top"><code>${esc(item.request)}</code>${badge(historyStatuses[item.status] || shd_operations.statusLabel(item.status))}</div>
        <h3>${esc(item.subject || 'Yêu cầu dịch vụ')}</h3>
        <dl>${fields.map(([label, value]) => `<dt>${label}</dt><dd>${display(value)}</dd>`).join('')}</dl>
        ${waitDetails ? `<h4>Các lượt đang chờ</h4><ul class="m02-waits">${waitDetails}</ul>` : ''}
        <h4>Tiến trình yêu cầu</h4>
        <small class="m02-timezone">${esc(this.timezone)}</small>
        ${doc ? `<ol class="m02-timeline">${timeline.map(([label, at]) =>
          `<li>${label}<time>${esc(at)}</time></li>`).join('')}</ol>` :
          `<p class="m02-feedback">${this.detailError ? 'Không tải được tiến trình. Thử mở hồ sơ.' : 'Đang tải tiến trình…'}</p>`}
        <div class="m02-actions">${actions}</div>`);
    }

    run({action, interval}) {
      if (action === 'record') return frappe.set_route('Form', requestType, this.selected);
      if (action === 'intake') return shd_operations.openIntake(this.intakeCommand(), record => {
        this.selected = record.name;
        this.search = record.name;
        this.root.find('.m02-search').val(record.name);
        this.filter('');
      });
      if (['prev', 'next', 'refresh'].includes(action)) {
        if (action !== 'refresh') this.page += action === 'prev' ? -1 : 1;
        return this.load();
      }
      if (action === 'end_wait') {
        const wait = this.items.find(item => item.request === this.selected)?.waits?.find(entry => entry.source.name === interval);
        if (wait) shd_operations.openCommand({doctype: wait.source.doctype, name: wait.source.name}, () => this.load(), {
          command: action, catalog: this.catalog, stayOnPage: true
        });
        return;
      }
      if (this.doc) shd_operations.openCommand(this.doc, record => {
        if (action === 'create_work_order') return shd_operations.routeToDispatch(record.name);
        if (action === 'close_request') return this.showMode('history', record.name);
        this.load();
      }, {command: action, catalog: this.catalog, stayOnPage: true});
    }
  }

  frappe.pages['shd-intake'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({parent: wrapper, title: 'Tiếp nhận & SLA', single_column: true});
    page.add_menu_item('Về Smart Helpdesk', () => frappe.set_route('Workspaces', 'Smart Helpdesk'));
    page.add_menu_item('Danh sách đầy đủ (gồm ca đã đóng)', () => frappe.set_route('List', requestType));
    frappe.require('/assets/smart_helpdesk/js/operations.js', () => {
      wrapper.shdM02 = new IntakeQueue(page);
    });
  };
  frappe.pages['shd-intake'].on_page_show = wrapper => wrapper.shdM02?.load();
})();
