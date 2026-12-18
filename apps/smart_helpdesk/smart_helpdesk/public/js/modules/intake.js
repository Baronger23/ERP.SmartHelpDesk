(() => {
  const requestType = 'SHD Request';
  const slaLabels = {
    '': 'Tất cả ca đang mở',
    overdue_response: 'Trễ phản hồi',
    overdue_restoration: 'Trễ khôi phục',
    due_soon: 'Sắp đến hạn',
    missing_deadline: 'Chưa có hạn SLA',
    on_wait: 'Đang chờ theo SLA',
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
      this.view = shd_operations.createPresentation();
      this.catalog = [];
      this.items = [];
      this.locations = new Map();
      this.equipment = new Map();
      this.page = 1;
      this.mode = 'open';
      this.modeSearch = {open: '', history: ''};
      this.historyStatus = '';
      this.sla = '';
      this.openStatus = '';
      this.sortOrder = 'sla';
      this.search = '';
      this.loadRevision = 0;
      this.detailRevision = 0;
      this.detailOpen = false;
      this.actionBusy = false;
      this.root = $(`
        <div class="shd-m02">
          <div class="m02-heading">
            <div><h2>Yêu cầu dịch vụ</h2></div>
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
            <section class="m02-panel m02-queue">
              <div class="m02-filters">
                <input class="form-control m02-search" type="search" placeholder="Tìm mã ca, nội dung, khách hàng…" aria-label="Tìm yêu cầu">
                <label class="m02-filter m02-open-filter"><span>Tiếp nhận</span>
                  <select class="form-control m02-open-status" aria-label="Lọc theo tiếp nhận">
                    <option value="">Tất cả trạng thái tiếp nhận</option>
                    <option value="Received">Mới tiếp nhận — chưa phân loại</option>
                  </select>
                </label>
                <label class="m02-filter m02-open-filter"><span>Tình trạng SLA</span>
                  <select class="form-control m02-sla" aria-label="Lọc theo SLA">${Object.entries(slaLabels).map(([key, label]) =>
                    `<option value="${key}">${label}</option>`).join('')}</select>
                </label>
                <label class="m02-filter m02-open-filter"><span>Sắp xếp</span>
                  <select class="form-control m02-sort" aria-label="Sắp xếp yêu cầu">
                    <option value="sla">Ưu tiên SLA</option>
                    <option value="newest">Mới tạo nhất</option>
                  </select>
                </label>
                <select class="form-control m02-history-status" aria-label="Trạng thái trong lịch sử" hidden>
                  <option value="">Tất cả trạng thái</option>
                  ${Object.entries(historyStatuses).map(([value, label]) => `<option value="${value}">${label}</option>`).join('')}
                </select>
              </div>
              <p class="m02-filter-help"></p>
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
      this.root.on('change', '.m02-open-status, .m02-sort', e => {
        if (e.target.matches('.m02-open-status')) this.openStatus = e.target.value;
        else this.sortOrder = e.target.value;
        this.page = 1;
        this.load();
      });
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
        this.detailOpen = true;
        this.select(e.currentTarget.dataset.request);
        this.showCanvas();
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

    showCanvas() {
      this.root.toggleClass('m02-show-detail',this.detailOpen);
      this.root.find('.m02-queue').prop('hidden',this.detailOpen);
      this.root.find('.m02-detail').prop('hidden',!this.detailOpen);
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
      this.detailOpen = Boolean(name);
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
          args: {status: this.openStatus, sort_order: this.sortOrder,
            sla_status: this.sla, search: this.search, page: this.page, page_length: pageLength},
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
      this.root.find('.m02-cards, .m02-open-filter, .m02-filter-help').prop('hidden', history);
      this.root.find('.m02-filter-help').text(this.sortOrder === 'newest'
        ? 'Mới tạo nhất lên đầu. Bộ lọc tiếp nhận và SLA được kết hợp; chưa có hạn không có nghĩa là trong hạn.'
        : 'Ưu tiên SLA: trễ phản hồi → trễ khôi phục → sắp đến hạn → chưa có hạn → đang chờ → trong hạn. Chờ vẫn có thể quá hạn.');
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
        await this.view.load(data);
        if (revision !== this.loadRevision) return;
        this.items = data.items;
        this.timezone = data.timezone;
        this.root.find('[data-sla]').each((_, el) => {
          $(el).find('strong').text(data.summary?.[el.dataset.sla || 'total'] ?? 0);
        });
        const emptyMessage = this.search || (history ? this.historyStatus : this.sla || this.openStatus) ? 'Chưa có yêu cầu khớp bộ lọc.' :
          history ? 'Chưa có yêu cầu trong lịch sử.' : 'Chưa có yêu cầu đang mở.';
        feedback.text(data.items.length ? (history ? '' : `${data.total_count} yêu cầu`) : emptyMessage);
        const hasNext = history ? data.hasMore : this.page < pages;
        const pagination = this.root.find('.m02-pagination').prop('hidden', this.page <= 1 && !hasNext);
        pagination.find('span').text(pages ? `Trang ${this.page} / ${pages}` : `Trang ${this.page}`);
        pagination.find('[data-action="prev"]').prop('disabled', this.page <= 1);
        pagination.find('[data-action="next"]').prop('disabled', !hasNext);
        const selected=this.items.find(item=>item.request===this.selected);
        if(this.detailOpen && !selected)this.detailOpen=false;
        await this.select(this.detailOpen && selected ? this.selected : undefined);
        this.showCanvas();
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
      this.showCanvas();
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
      const due = item.time_remaining_response_min != null ? ['Hạn phản hồi', shd_operations.ui.time(item.response_due)] :
        item.time_remaining_restoration_min != null ? ['Hạn khôi phục', shd_operations.ui.time(item.restoration_due)] : [];
      return `<button type="button" class="m02-record" data-request="${esc(item.request)}" aria-pressed="${item.request === this.selected}">
        <span class="m02-row-title"><strong>${esc(item.subject || 'Yêu cầu dịch vụ')}</strong>
          <small>${[this.equipment.get(item.equipment),this.locations.get(item.site)].filter(Boolean).map(esc).join(' · ') || esc(item.customer || '')}</small>
          <small><code>${esc(item.request)}</code>${item.created_at ? ` · Tạo lúc ${esc(shd_operations.ui.time(item.created_at))}` : ''}</small></span>
        <span class="m02-row-status">${item.sla_status
          ? badge(slaLabels[item.sla_status] || item.sla_label,tone(item.sla_status))
          : badge(historyStatuses[item.status] || shd_operations.statusLabel(item.status))}</span>
        <span class="m02-row-due">${esc(item.closed_at ? shd_operations.ui.time(item.closed_at) : due.length ? due[1] : 'Chưa có hạn')}<span aria-hidden="true"> ›</span></span>
      </button>`;
    }

    renderDetail() {
      const item = this.items.find(row => row.request === this.selected);
      const detail = this.root.find('.m02-detail');
      if (!item) {
        detail.empty();
        return;
      }
      const fields = [
        ['Ưu tiên', item.status === 'Received' ? 'Chưa phân loại' : shd_operations.statusLabel(item.priority)],
        ['Người phụ trách', this.view.person(item.owner)], ['Hạn phản hồi', shd_operations.ui.time(item.response_due)],
        ['Hạn khôi phục', shd_operations.ui.time(item.restoration_due)]
      ];
      if (item.is_waiting) fields.push(['Lý do chờ', item.wait_reason], ['Dự kiến tiếp tục', shd_operations.ui.time(item.current_eta)]);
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
        if (details?.closed_by) fields.push(['Người đóng', this.view.person(details.closed_by)]);
      }
      const waits = item.waits || [];
      const waitDetails = waits.map(wait => `
        <li>${display(wait.reason)}<small>${display(this.view.person(wait.owner))} · Dự kiến ${display(shd_operations.ui.time(wait.eta_display))}</small>
          ${doc && allowed('end_wait') ?
            `<button class="btn btn-sm btn-default" type="button" data-action="end_wait" data-interval="${esc(wait.source.name)}">Kết thúc chờ</button>` : ''}
        </li>`).join('');
      const actions = [
        doc && ['Received', 'Triage'].includes(doc.status) && allowed('triage') && button('Phân loại', 'triage', 'btn-primary'),
        doc && !history && !doc.acknowledged_at && allowed('acknowledge') && button('Phản hồi khách', 'acknowledge'),
        doc && (doc.status === 'Ready' || doc.incident && doc.status === 'Active') && allowed('create_work_order') &&
          button('Tạo gói công việc', 'create_work_order'),
        doc?.status === 'Accepted' && !waits.length && allowed('close_request') &&
          button('Đóng yêu cầu', 'close_request', 'btn-primary'),
        doc && !history && !item.is_waiting && allowed('wait') && button('Ghi nhận chờ', 'wait'),
        button('Mở hồ sơ gốc', 'record')
      ].filter(Boolean);
      const primary=actions.shift() || '';
      const secondary=actions.length ? `<details class="m02-more"><summary>Thao tác khác</summary><div class="m02-other-actions">${actions.join('')}</div></details>` : '';
      detail.html(`
        <div class="m02-detail-toolbar">${button('← Danh sách yêu cầu','back')}<div class="m02-actions">${primary}${secondary}</div></div>
        <div class="m02-record-top"><h3>${esc(item.subject || 'Yêu cầu dịch vụ')}</h3>${badge(historyStatuses[item.status] || shd_operations.statusLabel(item.status))}</div>
        <p class="m02-context">${[this.equipment.get(item.equipment),this.locations.get(item.site),item.customer].filter(Boolean).map(esc).join(' · ')}</p>
        ${!doc ? `<p role="status">${this.detailError ? 'Chưa tải được yêu cầu. Bấm Làm mới để thử lại.' : 'Đang tải thao tác…'}</p>` : ''}
        <dl>${fields.map(([label, value]) => `<dt>${label}</dt><dd>${display(value)}</dd>`).join('')}</dl>
        ${waitDetails ? `<h4>Các lượt đang chờ</h4><ul class="m02-waits">${waitDetails}</ul>` : ''}
        <details class="m02-progress"><summary>Tiến trình yêu cầu</summary>
        <small class="m02-timezone">${esc(this.timezone)}</small>
        ${doc ? `<ol class="m02-timeline">${timeline.map(([label, at]) =>
          `<li>${label}<time>${esc(shd_operations.ui.time(at))}</time></li>`).join('')}</ol>` :
          `<p class="m02-feedback">${this.detailError ? 'Không tải được tiến trình. Thử mở hồ sơ.' : 'Đang tải tiến trình…'}</p>`}
        </details>${this.view.source(requestType,item.request)}`);
      if(this.actionBusy)detail.find('[data-action]:not([data-action="back"])').prop('disabled',true);
    }

    async run({action, interval}) {
      if(action==='back'){this.detailOpen=false;this.showCanvas();return;}
      if(this.actionBusy)return;
      if (action === 'record') return frappe.set_route('Form', requestType, this.selected);
      if (action === 'intake') return shd_operations.openIntake(this.intakeCommand(), record => {
        this.selected = record.name;
        this.detailOpen = true;
        this.search = record.name;
        this.openStatus = '';
        this.root.find('.m02-open-status').val('');
        this.root.find('.m02-search').val(record.name);
        this.filter('');
      });
      if (['prev', 'next', 'refresh'].includes(action)) {
        if(action==='refresh')await this.loadCatalog();
        if (action !== 'refresh') this.page += action === 'prev' ? -1 : 1;
        return this.load();
      }
      if (action === 'end_wait') {
        const wait = this.items.find(item => item.request === this.selected)?.waits?.find(entry => entry.source.name === interval);
        if (wait) return this.openAction({doctype: wait.source.doctype, name: wait.source.name},action,()=>this.load());
        frappe.msgprint('Khoảng chờ này không còn mở. Làm mới yêu cầu để xem trạng thái hiện tại.');
        return;
      }
      if(!this.doc){frappe.msgprint('Yêu cầu chưa tải xong. Bấm Làm mới để thử lại.');return;}
      return this.openAction(this.doc,action,record=>{
        if(action==='create_work_order')return shd_operations.routeToDispatch(record.name);
        if(action==='close_request')return this.showMode('history',record.name);
        return this.load();
      });
    }

    async openAction(doc,action,refresh){
      this.actionBusy=true;
      this.renderDetail();
      try {
        return await shd_operations.openCommand(doc,refresh,{
          command: action, catalog: this.catalog, stayOnPage: true
        });
      } catch(error){
        frappe.msgprint({title:'Chưa mở được thao tác',indicator:'red',message:esc(error.message || 'Không tải được biểu mẫu. Làm mới và thử lại.')});
      } finally {
        this.actionBusy=false;
        this.renderDetail();
      }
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
