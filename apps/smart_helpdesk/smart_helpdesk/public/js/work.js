frappe.ready(async()=>{
  if(document.querySelector('[data-work-enabled]')?.dataset.workEnabled!=='1')return;
  const ui=SHD,list=document.querySelector('#work-list'),message=document.querySelector('#work-message'),form=document.querySelector('#work-form');let catalog,current,request;
  const fields={start_visit:['occurred_at'],finish_visit:['visit','occurred_at','outcome','evidence','completed'],log_time:['visit','hours','billable_hours'],consume:['visit','reservation','quantity'],restore:['occurred_at','outcome','metric','value']};
  function changed(){for(const label of form.querySelectorAll('[data-work-field]')){const show=fields[form.elements.command.value].includes(label.dataset.workField);label.hidden=!show;label.querySelector('input,select,textarea').required=show;}request=null;}
  function choose(row) {
    current = row;
    form.reset();
    document.querySelector('#work-action').hidden = false;
    form.elements.work_order_id.value = row.name;
    ui.select(form.elements.visit, row.visits, r => r.name + ' · ' + r.status, r => r.name);
    ui.select(form.elements.reservation, row.reservations || [],
      r => r.item + ' · còn ' + r.remaining_qty + ' · ' + r.name, r => r.name);
    const active = row.visits.find(visit => visit.status === 'Started');
    if (active) form.elements.visit.value = active.name;
    form.elements.occurred_at.value = ui.localTime();
    form.elements.completed.value = 'true';
    form.elements.command.value = active ? 'finish_visit' : 'start_visit';
    changed();
    document.querySelector('#work-action').scrollIntoView({behavior: 'smooth'});
  }
  async function refresh(){catalog=await ui.call('smart_helpdesk.agent_api.my_work',{},'GET');list.replaceChildren();for(const row of catalog.work_orders){const article=ui.el('article',null,'shd-panel');article.append(ui.badge(row.status),ui.el('h2',row.scope),ui.el('p',row.customer),ui.el('p',(row.scheduled_start||'Chưa có lịch')+' → '+(row.scheduled_end||''),'shd-muted'),ui.link('Xem hồ sơ '+row.name,'/desk/shd-work-order/'+row.name));if(['Assigned','In progress'].includes(row.status))article.append(ui.button('Ghi nhận thực hiện',()=>choose(row)));article.append(ui.link('Mở trợ lý nghiệp vụ','/shd_agent'));list.append(article);}if(!catalog.work_orders.length)list.append(ui.el('p','Chưa có công việc được phân công.'));}
  form.elements.command.addEventListener('change',changed);form.addEventListener('submit',async event=>{event.preventDefault();if(!form.reportValidity())return;const command=form.elements.command.value,payload={};if(['start_visit','restore'].includes(command))payload.work_order_id=current.name;else payload.visit=form.elements.visit.value;if(fields[command].includes('occurred_at'))payload.occurred_at=ui.iso(form.elements.occurred_at.value);if(command==='finish_visit')Object.assign(payload,{outcome:form.elements.outcome.value,evidence:{note:form.elements.evidence.value},completed:form.elements.completed.value==='true'});if(command==='log_time')Object.assign(payload,{hours:form.elements.hours.value,billable_hours:form.elements.billable_hours.value,work_kind:'Labor'});if(command==='consume')Object.assign(payload,{reservation:form.elements.reservation.value,quantity:form.elements.quantity.value});if(command==='restore')Object.assign(payload,{criteria:form.elements.outcome.value,measurements:{[form.elements.metric.value]:Number(form.elements.value.value)}});const binding=JSON.stringify({command,payload});if(!request||request.binding!==binding)request={binding,key:crypto.randomUUID()};const button=form.querySelector('button[type=submit]');button.disabled=true;try{const output=await ui.call('smart_helpdesk.api.execute',{command,payload:JSON.stringify(payload),idempotency_key:request.key});request=null;message.textContent='Đã ghi nhận: '+(output.status||output.name);document.querySelector('#work-action').hidden=true;await refresh();}catch(error){message.textContent=ui.error(error);}finally{button.disabled=false;}});
  try{await refresh();}catch(error){message.textContent=ui.error(error);}
});
