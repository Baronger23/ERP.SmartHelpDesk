frappe.ready(async()=>{
  if(document.querySelector('[data-work-enabled]')?.dataset.workEnabled!=='1')return;
  const ui=SHD,list=document.querySelector('#work-list'),message=document.querySelector('#work-message'),form=document.querySelector('#work-form');let current,request,selectedAction;
  const fields={start_visit:['occurred_at'],finish_visit:['visit','occurred_at','outcome','evidence','completed'],log_time:['visit','hours','billable_hours'],consume:['visit','reservation','quantity'],restore:['occurred_at','outcome','metric','value']};
  function changed(){for(const label of form.querySelectorAll('[data-work-field]')){const show=fields[form.elements.command.value].includes(label.dataset.workField);label.hidden=!show;label.querySelector('input,select,textarea').required=show;}request=null;}
  function choose(row, trigger) {
    current = row;
    selectedAction = trigger;
    form.reset();
    document.querySelector('#work-action').hidden = false;
    form.elements.work_order_id.value = row.name;
    ui.select(form.elements.visit, row.visits, visit => visit.name + ' · ' + visit.status, visit => visit.name);
    ui.select(form.elements.reservation, row.reservations || [],
      reservation => reservation.item + ' · còn ' + reservation.remaining_qty + ' · ' + reservation.name,
      reservation => reservation.name);
    const active = row.visits.find(visit => visit.status === 'Started');
    if (active) form.elements.visit.value = active.name;
    form.elements.occurred_at.value = ui.localTime();
    form.elements.completed.value = 'true';
    form.elements.command.value = active ? 'finish_visit' : 'start_visit';
    changed();
    ui.focus(document.querySelector('#work-action h2'));
  }
  function formatSchedule(startsAt, endsAt){
    if(!startsAt)return 'Chưa có lịch';
    const start = new Date(startsAt.replace(' ','T'));
    const end = new Date(endsAt?.replace(' ','T'));
    if(Number.isNaN(start.getTime()))return startsAt;
    const day = value => value.toLocaleDateString('vi-VN',{day:'2-digit',month:'2-digit',year:'numeric'});
    const time = value => value.toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'});
    const label = day(start)+' · '+time(start);
    if(Number.isNaN(end.getTime()))return label;
    return label+' đến '+(day(start)===day(end)?time(end):day(end)+' · '+time(end));
  }
  async function refresh(){
    const {work_orders: orders}=await ui.call('smart_helpdesk.agent_api.my_work',{},'GET');
    const labels={Planned:'Đã lập kế hoạch',Assigned:'Đã phân công','In progress':'Đang thực hiện',
      'Technically complete':'Hoàn tất kỹ thuật','Customer accepted':'Khách đã nghiệm thu',Closed:'Đã đóng',Cancelled:'Đã hủy'};
    const cards=orders.map(row=>{
      const article=ui.el('article',null,'shd-panel shd-work-card');
      const header=ui.el('div',null,'shd-panel-head');
      header.append(ui.el('h3',row.scope),ui.badge(row.status,labels[row.status]||row.status));
      const facts=ui.el('dl',null,'shd-work-details');
      const schedule=formatSchedule(row.scheduled_start,row.scheduled_end);
      for(const [title,value] of [['Khách hàng',row.customer],['Lịch hẹn',schedule]]){
        const fact=ui.el('div');
        fact.append(ui.el('dt',title),ui.el('dd',value));
        facts.append(fact);
      }
      const actions=ui.el('div',null,'shd-actions');
      if(['Assigned','In progress'].includes(row.status))actions.append(ui.button('Ghi nhận thực hiện',event=>choose(row,event.currentTarget)));
      actions.append(ui.link('Xem hồ sơ '+row.name,'/desk/shd-work-order/'+encodeURIComponent(row.name)));
      article.append(header,facts,actions);
      return article;
    });
    list.replaceChildren(...(cards.length?cards:[ui.el('p','Chưa có công việc được phân công.','shd-empty')]));
    list.removeAttribute('aria-busy');
    document.querySelector('#work-count').textContent=cards.length+' công việc';
  }
  document.querySelector('#work-cancel').addEventListener('click',()=>{
    document.querySelector('#work-action').hidden=true;
    if(selectedAction?.isConnected)ui.focus(selectedAction);
  });
  form.elements.command.addEventListener('change',changed);form.addEventListener('submit',async event=>{event.preventDefault();if(!form.reportValidity())return;const command=form.elements.command.value,payload={};if(['start_visit','restore'].includes(command))payload.work_order_id=current.name;else payload.visit=form.elements.visit.value;if(fields[command].includes('occurred_at'))payload.occurred_at=ui.iso(form.elements.occurred_at.value);if(command==='finish_visit')Object.assign(payload,{outcome:form.elements.outcome.value,evidence:{note:form.elements.evidence.value},completed:form.elements.completed.value==='true'});if(command==='log_time')Object.assign(payload,{hours:form.elements.hours.value,billable_hours:form.elements.billable_hours.value,work_kind:'Labor'});if(command==='consume')Object.assign(payload,{reservation:form.elements.reservation.value,quantity:form.elements.quantity.value});if(command==='restore')Object.assign(payload,{criteria:form.elements.outcome.value,measurements:{[form.elements.metric.value]:Number(form.elements.value.value)}});const binding=JSON.stringify({command,payload});if(!request||request.binding!==binding)request={binding,key:crypto.randomUUID()};const button=form.querySelector('button[type=submit]');button.disabled=true;message.textContent='Đang ghi nhận…';try{const output=await ui.call('smart_helpdesk.api.execute',{command,payload:JSON.stringify(payload),idempotency_key:request.key});request=null;message.textContent='Đã ghi nhận: '+(output.status||output.name);document.querySelector('#work-action').hidden=true;ui.focus(message);await refresh();}catch(error){message.textContent=ui.error(error);}finally{button.disabled=false;}});
  try{await refresh();}catch(error){list.removeAttribute('aria-busy');list.replaceChildren();message.textContent=ui.error(error);}
});
