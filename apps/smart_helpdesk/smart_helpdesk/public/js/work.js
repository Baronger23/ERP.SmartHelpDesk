frappe.ready(async () => {
  if(document.querySelector('[data-work-enabled]')?.dataset.workEnabled!=='1')return;
  const ui=SHD, list=document.querySelector('#work-list'), message=document.querySelector('#work-message');
  const form=document.querySelector('#work-form'), detail=document.querySelector('#work-detail');
  const listSection=document.querySelector('#assigned-work-section'), actionSection=document.querySelector('#work-action');
  const sortControl=document.querySelector('#work-sort');
  const initialSort=new URLSearchParams(location.search).get('sort');
  sortControl.value=initialSort==='newest'?'newest':'schedule';
  const labels={start_visit:'Bắt đầu lượt tác nghiệp',finish_visit:'Kết thúc lượt tác nghiệp',log_time:'Ghi giờ công',consume:'Ghi tiêu hao vật tư',restore:'Xác nhận khôi phục',complete_pm:'Ghi nhận checklist bảo trì'};
  const fields={start_visit:['occurred_at'],finish_visit:['visit','occurred_at','outcome','evidence','completed'],log_time:['visit','hours','billable_hours'],consume:['visit','reservation','quantity'],restore:['occurred_at','outcome','metric','value'],complete_pm:['occurred_at']};
  let current, request, revision=0, selectedAction, listRevision=0;
  const listParams=()=>new URLSearchParams({view:'work',...(sortControl.value==='newest'?{sort:'newest'}:{})});
  const states={Planned:'Đã lập kế hoạch',Assigned:'Đã phân công','In progress':'Đang thực hiện','Technically complete':'Hoàn tất kỹ thuật','Customer accepted':'Khách đã nghiệm thu',Closed:'Đã đóng',Cancelled:'Đã hủy',Held:'Đang giữ','Partially consumed':'Đã dùng một phần',Consumed:'Đã dùng hết',Transferred:'Đã bàn giao',Released:'Đã giải phóng'};
  const time=value=>{const m=String(value||'').match(/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}:\d{2})/);return m?m[3]+'/'+m[2]+'/'+m[1]+' · '+m[4]:'Chưa có lịch';};
  const nowInput=()=>{const d=new Date();return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,23);};
  form.elements.occurred_at.step='0.001';

  function changed() {
    const command=form.elements.command.value;
    for(const label of form.querySelectorAll('[data-work-field]')){
      const show=(fields[command]||[]).includes(label.dataset.workField);
      label.hidden=!show;label.querySelector('input,select,textarea').required=show;
    }
    const visits=(current?.visits||[]).filter(v=>v.technician===frappe.session.user&&(command==='log_time'?['Completed','Incomplete'].includes(v.status):v.status==='Started'));
    ui.select(form.elements.visit,visits,v=>v.name+' · '+v.status,v=>v.name);
    ui.select(form.elements.reservation,(current?.reservations||[]).filter(r=>r.can_consume),
      r=>r.item_name+' · còn '+r.remaining_qty+' '+(r.uom||'')+' · '+r.warehouse,r=>r.name);
    const pmPanel=document.querySelector('#work-pm-checklist');pmPanel.hidden=command!=='complete_pm';
    pmPanel.querySelectorAll('input,select,textarea').forEach(input=>{input.disabled=pmPanel.hidden;});
    if(command==='complete_pm')renderPM();
    request=null;
  }
  function renderPM() {
    const host=document.querySelector('#work-pm-steps');host.replaceChildren();
    for(const step of current.pm?.checklist||[]){
      const block=ui.el('fieldset');block.dataset.key=step.key;block.append(ui.el('legend',step.label||step.title||step.key));
      const label=ui.el('label','Kết quả'),select=ui.el('select');select.name='pm-result';select.required=true;
      ui.select(select,[['','Chọn kết quả'],['Passed','Đạt'],['Abnormal','Bất thường'],['Not applicable','Không áp dụng'],['Not performed','Chưa thực hiện']],r=>r[1],r=>r[0]);label.append(select);block.append(label);
      if(step.unit){const measured=ui.el('label','Giá trị đo ('+step.unit+')'),input=ui.el('input');input.type='number';input.step='any';input.name='pm-value';measured.append(input);block.append(measured);}
      const reasonLabel=ui.el('label','Ghi chú / lý do'),reason=ui.el('textarea');reason.name='pm-reason';reasonLabel.append(reason);block.append(reasonLabel);
      select.onchange=()=>{const value=block.querySelector('[name=pm-value]');if(value)value.required=['Passed','Abnormal'].includes(select.value);reason.required=['Not applicable','Not performed'].includes(select.value);updateFinding();};
      host.append(block);
    }
    form.elements.finding_owner.value=current.pm?.service_owner||'';
    form.elements.finding_due.value=ui.localTime(new Date(Date.now()+86400000));updateFinding();
  }
  function updateFinding(){const abnormal=[...document.querySelectorAll('[name=pm-result]')].some(input=>input.value==='Abnormal');document.querySelector('#work-pm-finding').hidden=!abnormal;for(const key of ['finding_description','finding_owner','finding_due'])form.elements[key].required=abnormal;}
  function table(host,title,rows,columns) {
    host.append(ui.el('h4',title));
    if(!rows.length){host.append(ui.el('p','Chưa có ghi nhận trong phạm vi được phép.','shd-empty'));return;}
    const scroll=ui.el('div',null,'shd-web-record-scroll');scroll.tabIndex=0;scroll.setAttribute('role','region');scroll.setAttribute('aria-label',title);
    const view=ui.el('table',null,'shd-web-table'), head=ui.el('tr');
    for(const [label] of columns){const th=ui.el('th',label);th.scope='col';head.append(th);}
    const thead=ui.el('thead');thead.append(head);view.append(thead);
    const body=ui.el('tbody');
    for(const row of rows){const line=ui.el('tr');for(const [,key] of columns)line.append(ui.el('td',row[key]??'—'));body.append(line);}
    view.append(body);scroll.append(view);host.append(scroll);
  }
  function showForm() {
    if(!current?.allowed_actions.length)return;
    form.reset();request=null;
    ui.select(form.elements.command,current.allowed_actions,name=>labels[name],name=>name);
    const preferred=current.allowed_actions.includes('finish_visit')?'finish_visit':current.allowed_actions[0];
    form.elements.command.value=preferred;form.elements.work_order_id.value=current.order.name;
    form.elements.occurred_at.value=nowInput();form.elements.completed.value='true';
    changed();actionSection.hidden=false;ui.focus(actionSection.querySelector('h2'));
  }
  async function openWork(name,trigger) {
    const turn=++revision;message.textContent='Đang đọc công việc…';selectedAction=trigger;
    try {
      const data=await ui.read('smart_helpdesk.tech_api.work_detail',{work_order_id:name});
      if(turn!==revision)return;
      current=data;request=null;actionSection.hidden=true;listSection.hidden=true;detail.hidden=false;
      document.querySelector('#work-detail-title').textContent=data.order.scope;
      document.querySelector('#work-detail-context').textContent=data.order.customer+' · '+(states[data.order.status]||data.order.status);
      document.querySelector('#work-detail-facts').replaceChildren(ui.payloadTable({
        'Mã công việc':data.order.name,'Địa điểm':data.order.site,'Bắt đầu dự kiến':time(data.order.scheduled_start),'Kết thúc dự kiến':time(data.order.scheduled_end)
      }));
      const materials=document.querySelector('#work-materials');materials.replaceChildren();
      table(materials,'Vật tư được cấp',data.reservations.map(r=>({...r,remaining:r.remaining_qty+' '+(r.uom||''),state:r.expired?'Đã quá hạn':states[r.status]||r.status})),
        [['Vật tư','item_name'],['Kho cấp / vị trí','warehouse'],['Còn trên phiếu','remaining'],['Trạng thái','state']]);
      table(materials,'Tiêu hao đã ghi nhận',data.uses.map(r=>({...r,used:r.quantity+' '+(r.uom||'')})),[['Vật tư','item_name'],['Đã dùng','used'],['Lượt làm việc','visit']]);
      if(data.pm){
        const results={Passed:'Đạt',Abnormal:'Bất thường','Not applicable':'Không áp dụng','Not performed':'Chưa thực hiện'};
        const rows=data.pm.checklist.map(step=>{const observed=data.pm.observations.find(row=>row.key===step.key);return {label:step.label||step.title||step.key,result:observed?results[observed.result]||observed.result:'Chưa ghi nhận',value:observed?.value!=null?observed.value+' '+(observed.unit||''):'—',reason:observed?.reason||'—'};});
        table(materials,'Checklist bảo trì',rows,[['Nội dung','label'],['Kết quả','result'],['Giá trị đo','value'],['Ghi chú','reason']]);
      }
      if(data.has_more)materials.append(ui.el('p','Hồ sơ dài đang hiển thị 100 dòng mỗi nhóm. Liên hệ điều phối để đối chiếu phần lịch sử còn lại.'));
      document.querySelector('#work-record').hidden=!data.allowed_actions.length;
      const params=listParams();params.set('work_order_id',name);
      history.replaceState(null,'','/tech?'+params);
      message.textContent='';ui.focus(document.querySelector('#work-detail-title'));
    } catch(error){message.textContent=ui.error(error);ui.focus(message);}
  }
  async function refresh() {
    const turn=++listRevision,sort=sortControl.value;
    list.setAttribute('aria-busy','true');
    let orders;
    try {
      ({work_orders:orders}=await ui.call('smart_helpdesk.agent_api.my_work',{sort},'GET'));
    } catch(error) {
      if(turn===listRevision){list.removeAttribute('aria-busy');list.replaceChildren(ui.el('p','Chưa tải được danh sách. Chọn lại cách sắp xếp để thử.','shd-empty'));document.querySelector('#work-count').textContent='';}
      throw error;
    }
    if(turn!==listRevision)return;
    const stateLabels={Assigned:'Đã phân công','In progress':'Đang thực hiện','Technically complete':'Hoàn tất kỹ thuật','Customer accepted':'Khách đã nghiệm thu',Closed:'Đã đóng',Cancelled:'Đã hủy'};
    const cards=orders.map(row=>{
      const article=ui.el('article',null,'shd-panel shd-work-card'),header=ui.el('div',null,'shd-panel-head');
      header.append(ui.el('h3',row.scope),ui.badge(row.status,stateLabels[row.status]||row.status));
      const facts=ui.el('p',row.customer+' · '+time(row.scheduled_start)+(row.scheduled_end?' đến '+time(row.scheduled_end):''));
      const actions=ui.el('div',null,'shd-actions');
      actions.append(ui.button('Chi tiết công việc',event=>openWork(row.name,event.currentTarget)));
      article.dataset.workOrder=row.name;
      article.append(header,facts);
      if(sort==='newest')article.append(ui.el('p','Tạo lúc '+time(row.creation),'shd-work-created'));
      article.append(actions);return article;
    });
    list.replaceChildren(...(cards.length?cards:[ui.el('p','Chưa có công việc được phân công.','shd-empty')]));
    list.removeAttribute('aria-busy');document.querySelector('#work-count').textContent='Hiển thị '+cards.length+' công việc'+(cards.length===50?' (tối đa 50)':'');
  }
  sortControl.onchange=async()=>{
    const turn=listRevision+1;
    history.replaceState(null,'','/tech?'+listParams());message.textContent='Đang sắp xếp công việc…';
    try{await refresh();if(turn===listRevision)message.textContent='';}catch(error){if(turn===listRevision)message.textContent=ui.error(error);}
  };
  document.querySelector('#work-back').onclick=()=>{
    ++revision;detail.hidden=true;actionSection.hidden=true;listSection.hidden=false;current=null;request=null;
    history.replaceState(null,'','/tech?'+listParams());
    if(selectedAction?.isConnected)ui.focus(selectedAction);else ui.focus(document.querySelector('.shd-page-head h1'));
  };
  document.querySelector('#work-record').onclick=showForm;
  document.querySelector('#work-cancel').onclick=()=>{actionSection.hidden=true;ui.focus(document.querySelector('#work-detail-title'));};
  form.elements.command.addEventListener('change',changed);
  form.addEventListener('submit',async event=>{
    event.preventDefault();if(!form.reportValidity()||!current)return;
    const command=form.elements.command.value,payload={};
    if(['start_visit','restore'].includes(command))payload.work_order_id=current.order.name;else payload.visit=form.elements.visit.value;
    if(fields[command].includes('occurred_at'))payload.occurred_at=ui.iso(form.elements.occurred_at.value);
    if(command==='finish_visit')Object.assign(payload,{outcome:form.elements.outcome.value,evidence:{note:form.elements.evidence.value},completed:form.elements.completed.value==='true'});
    if(command==='log_time')Object.assign(payload,{hours:form.elements.hours.value,billable_hours:form.elements.billable_hours.value,work_kind:'Labor'});
    if(command==='consume')Object.assign(payload,{reservation:form.elements.reservation.value,quantity:form.elements.quantity.value});
    if(command==='restore')Object.assign(payload,{criteria:form.elements.outcome.value,measurements:{[form.elements.metric.value]:Number(form.elements.value.value)}});
    if(command==='complete_pm'){
      delete payload.visit;payload.occurrence=current.pm.name;
      payload.observations=[...document.querySelectorAll('#work-pm-steps fieldset')].map((block,index)=>{const step=current.pm.checklist[index],result=block.querySelector('[name=pm-result]').value;return {key:step.key,result,reason:block.querySelector('[name=pm-reason]').value,...(step.unit&&['Passed','Abnormal'].includes(result)?{value:block.querySelector('[name=pm-value]').value,unit:step.unit}:{})};});
      payload.findings=payload.observations.some(row=>row.result==='Abnormal')?[{description:form.elements.finding_description.value,severity:form.elements.finding_severity.value,service_owner:form.elements.finding_owner.value,due_at:ui.iso(form.elements.finding_due.value)}]:[];
    }
    const binding=JSON.stringify({command,payload});
    if(!request||request.binding!==binding)request={binding,key:crypto.randomUUID()};
    const button=form.querySelector('button[type=submit]');button.disabled=true;message.textContent='Đang ghi nhận…';
    try {
      const output=await ui.call('smart_helpdesk.api.execute',{command,payload:JSON.stringify(payload),idempotency_key:request.key});
      request=null;const id=current.order.name;
      await refresh();await openWork(id);message.textContent='Đã ghi nhận: '+(output.status||output.name);ui.focus(message);
    } catch(error){message.textContent=ui.error(error);ui.focus(message);}
    finally{button.disabled=false;}
  });
  try {
    await refresh();
    const requested=new URLSearchParams(location.search).get('work_order_id');
    if(requested)await openWork(requested);
  } catch(error){list.removeAttribute('aria-busy');message.textContent=ui.error(error);}
});
