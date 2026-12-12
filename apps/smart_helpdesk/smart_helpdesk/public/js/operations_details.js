/* One readable work record, with explicit entry into each permitted action. */
(() => {
  const esc = value => frappe.utils.escape_html(String(value ?? ''));
  const button = (title, key, primary = false) => `<button type="button" class="btn ${primary ? 'btn-primary' : 'btn-default'}" data-work-action="${key}">${esc(title)}</button>`;
  const terminal = ['Customer accepted', 'Closed', 'Cancelled'];
  class WorkDetail {
    constructor(host, id, options) {
      this.id=id; this.options=options; this.view=shd_operations.createPresentation(); this.tab='work';
      this.root=$('<section class="shd-work-detail" aria-label="Chi tiết công việc"></section>').appendTo($(host).empty());
      this.root.on('click','[data-work-tab]',e=>{
        const tab=e.currentTarget.dataset.workTab;
        this.leave(()=>{this.tab=tab;this.render();this.root.find('[data-work-tab]').filter((_,node)=>node.dataset.workTab===tab)[0]?.focus({preventScroll:true});});
      });
      this.root.on('click','[data-work-action]',e=>this.leave(()=>this.action(e.currentTarget.dataset.workAction)));
      this.root.on('keydown','[data-work-tab]',e=>{
        if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;
        e.preventDefault();const tabs=this.root.find('[data-work-tab]'),at=tabs.index(e.currentTarget);
        tabs.eq(e.key==='Home'?0:e.key==='End'?tabs.length-1:(at+(e.key==='ArrowRight'?1:-1)+tabs.length)%tabs.length).trigger('click').trigger('focus');
      });
      this.ready=this.load();
    }
    leave(fn) { return this.editor?.guard ? this.editor.guard(()=>{this.editor=null;fn();}) : fn(); }
    async load() {
      this.root.html('<p role="status">Đang tải công việc…</p>');
      try {
        const {message}=await frappe.call({method:'smart_helpdesk.work_details.get_work_order_detail',type:'POST',args:{work_order_id:this.id},silent:true});
        if(!this.root[0].isConnected)return;
        this.data=message.data; await this.view.load(this.data); this.render();
      } catch(error) {
        this.root.html(`<div role="alert"><p>Chưa tải được chi tiết công việc. Quyền truy cập hoặc dữ liệu có thể đã thay đổi.</p>${button('Thử lại','reload')}${this.options.onBack?button(this.options.backLabel || 'Quay lại','back'):''}</div>`);
      }
    }
    source(type,id,label) { return id?`<p>${label?esc(label)+': ':''}${this.view.source(type,id)}</p>`:''; }
    person(id) { return this.data.people?.[id] || this.view.person(id); }
    visits() {
      const d=this.data;
      return (d.visits || []).map(v=>`<details class="shd-visit-result"><summary>
        <strong>Lượt ${v.sequence}</strong><span>${esc(this.view.time(v.started_at))} · ${esc(shd_operations.statusLabel(v.status))}</span>
        <span>${esc(v.outcome || (v.status==='Started'?'Lượt đang thực hiện':'Chưa ghi kết quả'))}</span></summary>
        <p>${esc(this.person(v.technician))} · Kết thúc: ${esc(this.view.time(v.ended_at))}</p>
        ${(v.time_logs || []).length?`<h4>Giờ công</h4><ul>${v.time_logs.map(t=>`<li>${esc(shd_operations.statusLabel(t.work_kind))}: ${esc(t.hours)} giờ thực · ${esc(t.billable_hours)} giờ tính phí</li>`).join('')}</ul>`:''}
        ${(v.material_uses || []).length?`<h4>Vật tư đã dùng</h4><ul>${v.material_uses.map(m=>`<li>${esc(m.item_name || m.item)} × ${esc(m.quantity)} · ${esc(m.warehouse)}</li>`).join('')}</ul>`:''}
        ${this.measurements(v.evidence)}${this.files(v.attachments)}
        ${this.source('SHD Visit',v.visit)}
      </details>`).join('') || '<p>Chưa có lượt thực hiện.</p>';
    }
    measurements(evidence) {
      const rows=evidence?.measurements || [];
      return rows.length?`<h4>Kết quả đo</h4><ul>${rows.map(m=>`<li>${esc(m.metric)}: ${esc(m.value)} ${esc(m.unit)}</li>`).join('')}</ul>`:'';
    }
    files(files) {
      return files?.length?`<h4>Bằng chứng</h4><ul>${files.map(f=>`<li><a href="${esc(f.file_url)}" target="_blank" rel="noopener noreferrer">${esc(f.file_name)}</a></li>`).join('')}</ul>`:'';
    }
    render() {
      const d=this.data,w=d.work_order,wf=d.workflow_state,a=d.actions,next=d.next_action,done=terminal.includes(w.status);
      const latest=[...(d.visits || [])].reverse().find(v=>v.ended_at);
      const actions=[
        wf.can_start_visit&&['start','Bắt đầu lượt'], wf.can_finish_visit&&['finish','Tiếp tục lượt'],
        wf.can_upload_evidence&&['evidence','Bằng chứng'], wf.can_consume_material&&['materials','Vật tư'],
        wf.can_log_time&&['time',done?'Bổ sung giờ công':'Giờ công'], wf.can_restore&&['restore','Thử máy'],
        a.can_assign&&['assign',w.status==='Planned'?'Phân công':'Đổi lịch / KTV'], a.can_accept&&['accept','Nghiệm thu']
      ].filter(Boolean);
      const evidence=w.restoration_evidence;
      const note=wf.active_visit_id?'Lượt hiện tại đang thực hiện. Ghi vật tư và bằng chứng trước khi kết thúc lượt.':
        a.acceptance_reason || (done?'Công việc đã kết thúc. Xem kết quả và các lượt bên dưới.':next?'Chọn hành động để tiếp tục công việc.':'Chưa có thao tác phù hợp với quyền và trạng thái hiện tại.');
      this.root.html(`<div class="shd-detail-toolbar">${this.options.onBack?button(this.options.backLabel || 'Quay lại','back'):''}<span>${esc(shd_operations.statusLabel(w.status))}</span></div>
        <header class="shd-detail-heading"><h3>${esc(this.view.title('SHD Work Order',w.work_order,w.subject || w.scope || 'Công việc'))}</h3>
          <p>${esc(w.equipment_code || '')}${w.equipment_model?' · '+esc(w.equipment_model):''} · ${esc(w.site_title || '')}</p>
          <p>${esc(this.view.person(w.technician))}${w.scheduled_start?' · Dự kiến '+esc(this.view.time(w.scheduled_start)):''}</p>
          ${!done && w.restoration_due?`<p>Hạn khôi phục: ${esc(this.view.time(w.restoration_due))}</p>`:''}
        </header>
        <div class="shd-next-step"><div><strong>${done?'Kết quả công việc':'Việc tiếp theo'}</strong><p>${esc(note)}</p></div>
          ${next?button(next.label,next.key,!next.optional):''}</div>
        <nav class="shd-subnav" aria-label="Thông tin công việc">${[['work',done?'Kết quả':'Thực hiện'],['visits',`Các lượt (${d.visits.length})`],['record','Hồ sơ']].map(([key,title])=>
          `<button type="button" data-work-tab="${key}" aria-current="${this.tab===key?'page':'false'}">${esc(title)}</button>`).join('')}</nav>
        <div class="shd-work-content"></div>`);
      const content=this.root.find('.shd-work-content');
      if(this.tab==='visits') content.html(this.visits());
      else if(this.tab==='record') content.html(`<dl class="shd-detail-facts"><dt>Khách hàng</dt><dd>${esc(w.customer)}</dd><dt>Phạm vi</dt><dd>${esc(w.scope)}</dd>
        <dt>Khôi phục</dt><dd>${esc(this.view.time(w.restored_at))}</dd><dt>Nghiệm thu</dt><dd>${esc(this.view.time(w.accepted_at))}</dd></dl>
        ${d.estimate_gate?.has_estimate?`<p>${esc(d.estimate_gate.note || shd_operations.statusLabel(d.estimate_gate.status || 'Có dự toán liên quan'))}</p>`:''}
        ${this.files(d.wo_attachments)}${this.source('SHD Work Order',w.work_order)}${this.source(w.origin_doctype,w.origin_id,'Nguồn công việc')}
        ${w.callback_context?.is_callback?this.source('SHD Incident',w.callback_context.callback_of,'Ca tái phát từ'):''}`);
      else content.html(`<div class="shd-result-summary"><h4>${done?'Kết quả gần nhất':'Nội dung thực hiện'}</h4><p>${esc(latest?.outcome || shd_operations.workScope(w) || 'Chưa ghi kết quả thực hiện.')}</p>
        ${evidence?.criteria?`<p>Tiêu chí thử máy: ${esc(evidence.criteria)}</p>`:''}${this.measurements(evidence)}
        ${(d.acceptances || []).map(x=>`<p>Nghiệm thu: ${esc(this.view.time(x.accepted_at))} · ${esc(this.person(x.accepted_by))}<br>${esc(x.evidence)}</p>`).join('')}
        </div>
        ${actions.length?`<div class="shd-work-actions" aria-label="Hành động khả dụng">${actions.filter(([key])=>key!==next?.key).map(([key,title])=>button(title,key)).join('')}</div>`:''}
        ${wf.can_upload_evidence || wf.can_consume_material?'<p class="shd-compact-note">Vật tư và bằng chứng được ghi cho lượt đang làm.</p>':''}
        <div class="shd-work-editor"></div>`);
    }
    action(key) {
      if(key==='back')return this.options.onBack?.();
      if(key==='reload')return this.load();
      if(key==='assign')return this.options.onAssign?this.options.onAssign(this.id):shd_operations.routeToDispatch(this.id,{edit:true,return_to:this.options.returnTo});
      if(key==='accept')return shd_operations.openCommand({...this.data.work_order,doctype:'SHD Work Order',name:this.id},()=>this.load(),{command:'accept_work',stayOnPage:true});
      this.tab='work'; this.render();
      this.root.find('.shd-next-step>.btn').prop('hidden',true);
      this.root.find('.shd-work-actions [data-work-action]').filter((_,node)=>node.dataset.workAction===key).prop('hidden',true);
      const panel=key==='materials'?'materials':key;
      this.editor=shd_operations.openTechnicianWorkspace(()=>{this.editor=null;this.load();},this.id,this.root.find('.shd-work-editor'),null,{single:true,panel});
    }
    guard(fn) { return this.leave(fn); }
  }
  window.shd_work_details={open:(host,id,options={})=>new WorkDetail(host,id,options)};
})();
