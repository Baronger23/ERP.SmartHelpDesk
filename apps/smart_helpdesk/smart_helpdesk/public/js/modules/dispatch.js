(() => {
  const workOrder = 'SHD Work Order';
  const archived = ['Customer accepted', 'Closed', 'Cancelled'];
  const reviewFields = ['name', 'scope', 'status', 'customer', 'site', 'technician', 'scheduled_start', 'restored_at', 'accepted_at'];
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
    constructor(host, archive, openTab, isTech = false) {
      this.isTech = isTech;
      this.view = shd_operations.createPresentation();
      this.archive = archive;
      this.openTab = openTab;
      this.rows = [];
      this.page = 1;
      this.sequence = 0;
      this.selectionSequence = 0;
      this.search = '';
      this.status = '';
      this.root = $(`<div class="m03-review-grid shd-one-review">
        <section class="m03-review-panel">
          <header><h3>${isTech ? 'Công việc kỹ thuật viên' : archive ? 'Gói đã nghiệm thu, đã đóng hoặc đã hủy' : 'Gói chờ khách nghiệm thu'}</h3></header>
          <div class="m03-review-tools">
            <input type="search" class="form-control m03-review-search" aria-label="Tìm gói công việc" placeholder="Tìm mã gói, nội dung hoặc khách hàng…">
            ${archive || isTech ? `<select class="form-control m03-review-status" aria-label="Trạng thái gói trong lịch sử">
              <option value="">Tất cả trạng thái</option>
              ${(isTech ? ['Planned','Assigned','In progress','Technically complete',...archived] : archived).map(status => `<option value="${status}">${esc(shd_operations.statusLabel(status))}</option>`).join('')}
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
      this.root.on('click', '[data-work]', e => this.guard(()=>this.select(e.currentTarget.dataset.work)));
      this.root.on('click', '[data-action]', e => this.run(e.currentTarget.dataset.action));
      this.canvas=shd_operations.singleCanvas(this.root,{
        queue:'.m03-review-panel:not(.m03-review-detail)',detail:'.m03-review-detail',openOn:'[data-work]',guard:fn=>this.guard(fn)
      });
    }

    async load(name) {
      clearTimeout(this.searchTimer);
      if (name) {
        this.canvas.open();
        this.selected = name;
      }
      const sequence = ++this.sequence;
      const message = this.root.find('.m03-review-message').text('Đang tải gói công việc…');
      try {
        const rows = await shd_operations.listWorkspaceRecords(workOrder, {
          fields: reviewFields,
          filters: {status: this.status || (this.isTech ? ['in',['Planned','Assigned','In progress','Technically complete']] : this.archive ? ['in',archived] : 'Technically complete')},
          search: this.search, searchFields: ['name', 'scope', 'customer'],
          page: this.page, pageLength
        });
        if (sequence !== this.sequence) return;
        if (!rows.length && this.page > 1) {
          this.page--;
          return this.load();
        }
        await this.view.load(rows.map(row=>({doctype:workOrder,...row})));
        if(sequence!==this.sequence)return;
        this.rows = rows.slice(0, pageLength);
        message.text(rows.length ? '' : this.search || this.status ? 'Chưa có gói khớp bộ lọc.' :
          this.archive ? 'Chưa có gói trong lịch sử.' : 'Chưa có gói chờ nghiệm thu.');
        const next = rows.length > pageLength;
        const paging = this.root.find('.m03-review-pages').prop('hidden', !next && this.page === 1);
        paging.find('span').text(`Trang ${this.page}`);
        paging.find('[data-action="prev"]').prop('disabled', this.page === 1);
        paging.find('[data-action="next"]').prop('disabled', !next);
        this.select(name);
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
      if(this.renderedRows!==this.rows)list.html(this.rows.map(row => `<button type="button" class="m03-review-row" data-work="${esc(row.name)}" aria-pressed="${row.name === name}">
        <span><span>Gói công việc</span><small>${esc(shd_operations.statusLabel(row.status))}</small></span>
        <strong>${esc(this.view.title(workOrder,row.name,row.scope || 'Gói công việc'))}</strong>
        <small>${esc(row.customer || '')} · ${esc(this.view.person(row.technician))}${row.accepted_at ? ' · Nghiệm thu ' + esc(shd_operations.ui.time(row.accepted_at)) : row.scheduled_start ? ' · Dự kiến '+esc(shd_operations.ui.time(row.scheduled_start)) : ''}</small>
      </button>`).join(''));
      this.renderedRows=this.rows;
      list.find('[data-work]').each((_,node)=>node.setAttribute('aria-pressed',String(node.dataset.work===name)));
      const detail = this.root.find('.m03-review-detail');
      if (!name) { detail.html('<p>Chọn công việc để xem chi tiết.</p>');return; }
      detail.html('<p role="status">Đang tải công việc…</p>');
      const controller=await shd_operations.openWorkDetail(detail,name,{
        onAssign:id=>this.openTab('schedule',id,{edit:true}),
        returnTo:frappe.route_options?.return_to
      });
      if(sequence!==this.selectionSequence)return;
      this.workDetail=controller;
      const action=frappe.route_options?.work_action;
      if(['start','finish','time','restore','evidence','materials'].includes(action)){
        frappe.route_options.work_action=null;controller.action(action);
      }
    }

    guard(fn) { return this.workDetail?.guard ? this.workDetail.guard(fn) : fn(); }

    run(action) {
      if (action === 'prev' || action === 'next') {
        this.page += action === 'prev' ? -1 : 1;
        return this.load();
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
      const review = {};
      const returnButton=$('<button type="button" class="btn btn-default m03-return" hidden>← Trở về hồ sơ máy / kỳ bảo trì</button>').prependTo(host);
      const openTab = (key, name, options = {}) => {
        returnButton.prop('hidden',!frappe.route_options?.return_to);
        const panel = host.find(`[data-panel="${key}"]`);
        host.find('[data-panel]').each((_, el) => { el.hidden = el.dataset.panel !== key; });
        host.find('[data-view]').each((_, el) => el.setAttribute('aria-pressed', String(el.dataset.view === key)));
        host.find('.m03-heading h2').text(panes[key][0]);
        host.find('.m03-heading p').text(panes[key][1]);
        if (key === 'schedule') {
          if (!schedule) schedule = shd_operations.openDispatchSchedule(null, name, panel, openTab, options);
          else schedule.refresh(name,options.edit);
        } else if (key === 'tech') {
          review[key] ||= new WorkReview(panel,false,openTab,true);
          review[key].load(name);
        } else {
          review[key] ||= new WorkReview(panel, key === 'history', openTab);
          review[key].load(name);
        }
      };
      wrapper.shdDispatch = {openTab, defaultTab: isTechnician ? 'tech' : 'schedule'};
      returnButton.on('click',()=>{
          const returnTo=frappe.route_options?.return_to;if(!returnTo)return;
          const leave=()=>{frappe.route_options={equipment:returnTo.equipment,work_order:returnTo.work_order,section:returnTo.section,occurrence:returnTo.occurrence,finding:returnTo.finding};frappe.set_route('shd-maintenance');};
          const current=host.find('.m03-tabs [aria-pressed=true]').attr('data-view'), controller=current==='schedule'?schedule:review[current];
          if(controller?.guard)controller.guard(leave);else leave();
      });

      host.on('click', '.m03-tabs [data-view]', e => {
        const leave=()=>openTab(e.currentTarget.dataset.view);
        const current=host.find('.m03-tabs [aria-pressed=true]').attr('data-view');
        const controller=current==='schedule'?schedule:review[current];
        if(controller?.guard)controller.guard(leave);else leave();
      });
      openTab(initial ? (frappe.route_options?.view || 'tech') : wrapper.shdDispatch.defaultTab, initial,{edit:frappe.route_options?.action==='assign'});
    });
  };

  frappe.pages['shd-dispatch'].on_page_show = wrapper => {
    const id = routeWorkOrder();
    if(id)wrapper.shdDispatch?.openTab(frappe.route_options?.view || 'tech',id,{edit:frappe.route_options?.action==='assign'});
  };
})();
