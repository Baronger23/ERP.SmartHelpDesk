frappe.ready(async()=>{
  if(document.querySelector('[data-agent-enabled]')?.dataset.agentEnabled!=='1')return;
  const ui=SHD,form=document.querySelector('#agent-form'),message=document.querySelector('#agent-message'),result=document.querySelector('#agent-result');
  let catalog,runId,timer,mode='queued',request=null,renderedSignature=null,pendingAction=false,readSequence=0;
  const requirements={'US-41':['request_id'],'US-42':['equipment_code'],'US-43':['work_order_id','starts_at','ends_at','required_skill'],'US-44':['work_order_id','item_code','warehouse_id','quantity'],'US-45':['work_order_id','item_code','warehouse_id','quantity'],'US-46':['pm_occurrence_id'],'US-47':['work_order_id'],'US-48':['snapshot_id']};
  const titles={CREATED:'Đã khởi tạo',RUNNING:'Đang xử lý',WAITING_APPROVAL:'Chờ phê duyệt',COMPLETED:'Hoàn thành',PARTIAL:'Có kết quả, còn thông tin cần xác minh',BLOCKED:'Chưa đủ điều kiện tiếp tục',FAILED:'Lượt xử lý gặp lỗi',CANCELLED:'Đã hủy'};
  const tools={resolve_equipment:'Xác định thiết bị',get_service_context:'Đọc công việc',get_entitlement_snapshot:'Kiểm tra quyền lợi',get_work_history:'Đọc lịch sử',search_approved_knowledge:'Tìm tri thức đã duyệt',verify_compatibility:'Kiểm tra tương thích',get_available_stock:'Kiểm tra tồn khả dụng',get_open_supply:'Kiểm tra hàng đang đặt',get_eligible_technicians:'Kiểm tra kỹ năng và lịch',get_pm_findings:'Đọc bất thường PM',get_charge_reconciliation:'Đối chiếu khoản phí',get_operational_risks:'Phân tích kỳ báo cáo',MODEL_FINALIZE:'Tổng hợp và kiểm nguồn',prepare_proposal:'Chuẩn bị đề nghị',commit_approved_proposal:'Lưu nháp đã duyệt',get_command_outcome:'Đối chiếu biên nhận đã ghi'};
  const examples={
    'US-41':'Tóm tắt yêu cầu và gợi ý cách phân loại.',
    'US-42':'Máy từng gặp lỗi gì? Quy trình nào áp dụng?',
    'US-43':'Ai có kỹ năng phù hợp và rảnh trong khung giờ này?',
    'US-44':'Kiểm tra vật tư tương thích và số lượng khả dụng.',
    'US-45':'Cần mua thêm bao nhiêu sau khi trừ tồn và hàng đang đặt?',
    'US-46':'Tóm tắt bất thường trong kỳ và việc cần theo dõi.',
    'US-47':'Giải thích căn cứ của các khoản phí trên công việc này.',
    'US-48':'Tóm tắt rủi ro SLA và bảo trì trong kỳ.'
  };
  function showFields(){
    const selected=form.elements.intent.value;
    for(const label of form.querySelectorAll('[data-field]')){
      const visible=(requirements[selected]||[]).includes(label.dataset.field);
      label.hidden=!visible;
      label.querySelector('input,select').required=visible;
    }
    const proposal=document.querySelector('#proposal-option');
    proposal.hidden=!['US-41','US-43','US-44','US-45','US-46'].includes(selected);
    if(proposal.hidden)form.elements.create_proposal.checked=false;
    form.elements.objective.placeholder=examples[selected] ? 'Ví dụ: '+examples[selected] : '';
    request=null;
  }
  function fillOptions(){ui.select(form.elements.intent,catalog.intents,r=>r.id+' · '+r.label,r=>r.id);ui.select(form.elements.equipment_code,catalog.equipment,r=>r.equipment_code+' · '+r.customer,r=>r.equipment_code);ui.select(form.elements.work_order_id,catalog.work_orders,r=>r.scope+' · '+r.status+' · '+r.name,r=>r.name);ui.select(form.elements.request_id,catalog.requests,r=>r.subject+' · '+r.name,r=>r.name);ui.select(form.elements.pm_occurrence_id,catalog.pm_occurrences,r=>r.name+' · kỳ '+r.period_key+' · '+r.status,r=>r.name);ui.select(form.elements.snapshot_id,catalog.snapshots,r=>r.name+' · '+r.period_start,r=>r.name);ui.select(form.elements.item_code,catalog.items,r=>r,r=>r);ui.select(form.elements.warehouse_id,catalog.warehouses,r=>r.name,r=>r.name);form.elements.starts_at.value=ui.localTime(new Date(Date.now()+86400000));form.elements.ends_at.value=ui.localTime(new Date(Date.now()+90000000));showFields();}
  function history(){
    const node=document.querySelector('#agent-history');
    const items=catalog.runs.map(row=>{
      const article=ui.el('article',null,'shd-list-entry');
      const button=ui.button('',()=>openRun(row.name,true));
      button.className='shd-list-button';
      button.dataset.runId=row.name;
      if(row.name===runId)button.setAttribute('aria-current','true');
      button.append(ui.el('strong',row.intent+' · '+row.objective),ui.badge(row.status,titles[row.status]||row.status));
      article.append(button,ui.el('p',row.actor,'shd-muted'));
      return article;
    });
    node.replaceChildren(...(items.length?items:[ui.el('p','Chưa có lượt xử lý.','shd-empty')]));
    node.removeAttribute('aria-busy');
  }
  async function refresh(){catalog=await ui.call('smart_helpdesk.agent_api.catalog',{},'GET');history();}
  async function start(selectedMode){
    if(!form.reportValidity())return;
    clearTimeout(timer);
    readSequence++;
    runId=null;
    renderedSignature=null;
    result.replaceChildren();
    document.querySelectorAll('#agent-history [aria-current]').forEach(item=>item.removeAttribute('aria-current'));
    const intent=form.elements.intent.value,inputs={};for(const key of requirements[intent]){inputs[key]=form.elements[key].value;if(['starts_at','ends_at'].includes(key))inputs[key]=ui.iso(inputs[key]);}inputs.create_proposal=form.elements.create_proposal.checked;const signature=JSON.stringify({intent,inputs,objective:form.elements.objective.value,mode:selectedMode});if(!request||request.signature!==signature)request={signature,key:crypto.randomUUID()};form.querySelectorAll('button').forEach(b=>b.disabled=true);message.textContent='Đang tạo lượt xử lý…';try{const output=await ui.call('smart_helpdesk.agent_runtime.start_run',{intent,objective:form.elements.objective.value,inputs:JSON.stringify(inputs),request_key:request.key,mode:selectedMode});request=null;mode=selectedMode;await openRun(output.run_id,true);await refresh();message.textContent='Đã tạo lượt xử lý.';}catch(error){message.textContent=ui.error(error);}finally{form.querySelectorAll('button').forEach(b=>b.disabled=false);}}
  async function openRun(id, moveFocus=false){
    if(runId!==id)renderedSignature=null;
    runId=id;
    const sequence=++readSequence;
    clearTimeout(timer);
    try{
      const run=await ui.call('smart_helpdesk.agent_api.get_run',{run_id:id},'GET');
      if(sequence!==readSequence)return;
      mode=run.execution_mode||'queued';
      const signature=JSON.stringify([id,run.state_version,run.status,run.worker_active,
        run.proposal?.approval_status,run.proposal?.can_review,run.source_access_current,run.receipt]);
      if(signature!==renderedSignature){render(run);renderedSignature=signature;}
      for(const item of document.querySelectorAll('#agent-history [data-run-id]')){
        if(item.dataset.runId===id)item.setAttribute('aria-current','true');
        else item.removeAttribute('aria-current');
      }
      if(moveFocus)ui.focus(result.querySelector('h2'));
      if(['CREATED','RUNNING','WAITING_APPROVAL'].includes(run.status))timer=setTimeout(()=>openRun(id),2500);
    }catch(error){if(sequence===readSequence)message.textContent=ui.error(error);}
  }
  async function action(method,args){
    if(pendingAction)return;
    pendingAction=true;
    const currentRun=runId;
    const buttons=Array.from(result.querySelectorAll('button'));
    buttons.forEach(button=>button.disabled=true);
    message.textContent='Đang ghi nhận…';
    try{
      await ui.call(method,args);
      if(currentRun===runId)await openRun(currentRun);
      await refresh();
      message.textContent='Đã cập nhật trạng thái.';
    }catch(error){message.textContent=ui.error(error);}
    finally{pendingAction=false;buttons.forEach(button=>button.disabled=false);}
  }
  function dispatchSlot(value){
    const match=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}:\d{2})/.exec(value);
    return match ? match[4]+' ngày '+match[3]+'/'+match[2]+'/'+match[1] : '';
  }
  function dispatchResult(run){
    if(run.intent!=='US-43'||!run.source_access_current)return null;
    const step=run.steps.find(item=>item.tool==='get_eligible_technicians'&&item.status==='Completed');
    const observation=step?.observation;
    if(observation?.status!=='ok'||!Array.isArray(observation.data?.eligible))return null;

    const section=ui.el('section',null,'shd-dispatch-result');
    section.append(ui.el('h3','Kết quả kiểm tra kỹ năng và lịch'));
    const source=(run.sources||[]).find(item=>item.doctype==='SHD Work Order'&&item.source_id.endsWith(':availability'));
    if(source){
      let slot;
      try{slot=JSON.parse(source.text);}catch{}
      const start=dispatchSlot(slot?.starts_at);
      const end=dispatchSlot(slot?.ends_at);
      if(start&&end)section.append(ui.el('p','Khung giờ đã kiểm tra: '+start+' đến '+end,'shd-muted'));
    }
    const technicians=observation.data.eligible.filter(row=>row.available===true);
    if(technicians.length){
      const list=ui.el('ul',null,'shd-dispatch-list');
      section.append(ui.el('p',technicians.length+' kỹ thuật viên phù hợp tại thời điểm kiểm tra.'));
      for(const tech of technicians){
        const item=ui.el('li');
        item.append(ui.el('strong',tech.user_id),ui.badge('READY','Trống lịch'));
        item.append(ui.el('p','Kỹ năng khớp: '+tech.skill_refs.join(', '),'shd-muted'));
        list.append(item);
      }
      section.append(list);
    }else{
      section.append(ui.el('p','Không tìm thấy kỹ thuật viên có kỹ năng yêu cầu và trống lịch trong khung giờ này.','shd-notice'));
    }
    if(source?.record_name)section.append(ui.link('Mở lệnh công việc '+source.record_name,'/desk/shd-work-order/'+encodeURIComponent(source.record_name)));
    return section;
  }
  function render(run){result.hidden=false;result.replaceChildren();const heading=ui.el('h2',titles[run.status]||run.status);heading.tabIndex=-1;result.append(heading,ui.badge(run.status),ui.el('p',run.objective),ui.el('p',run.actor+' · '+run.name+' · Khởi tạo: '+run.created+' · Dữ liệu phản ánh thời điểm chạy','shd-muted'));
    const reasons={UNTRUSTED_MODEL_INPUT:'Nguồn có chỉ dẫn điều khiển AI. Hãy yêu cầu người kiểm duyệt xem lại.',MODEL_TOOL_NOT_ALLOWED:'Phản hồi của mô hình yêu cầu thao tác ngoài luồng đã chọn.',APPROVAL_REJECTED:'Quản lý đã từ chối đề nghị.',APPROVAL_REVOKED:'Quản lý đã thu hồi phê duyệt.',APPROVAL_EXPIRED:'Đề nghị đã hết hạn phê duyệt.',BUDGET_EXCEEDED:'Lượt xử lý đã đạt giới hạn thời gian hoặc tài nguyên.'};
    if(run.error_code)result.append(ui.el('p',reasons[run.error_code]||('Lý do: '+run.error_code),'shd-error'));
    const controls=ui.el('div',null,'shd-actions');if(['CREATED','RUNNING','WAITING_APPROVAL'].includes(run.status)){if(run.actor===catalog.user){if(!run.worker_active && (run.status!=='WAITING_APPROVAL'||run.proposal?.approval_status!=='Pending'))controls.append(ui.button(run.status==='WAITING_APPROVAL'?'Tiếp tục sau phê duyệt':mode==='manual'?'Chạy bước tiếp':'Tiếp tục xử lý',()=>action('smart_helpdesk.agent_runtime.continue_run',{run_id:run.name,state_version:run.state_version,max_steps:mode==='manual'?1:12})));controls.append(ui.button('Hủy lượt này',()=>action('smart_helpdesk.agent_runtime.cancel_run',{run_id:run.name,state_version:run.state_version}),true));}}controls.append(ui.button('Tải lại tiến độ',()=>openRun(run.name),true));result.append(controls);
    const dispatch=dispatchResult(run);
    if(dispatch)result.append(dispatch);
    const answer=run.answer;
    if(answer){
      const section=ui.el('section');
      if(!dispatch)section.append(ui.el('h3','Kết quả và bằng chứng'));
      for(const claim of answer.claims||[]){
        const evidence=ui.el('div',null,'shd-claim');
        evidence.append(ui.el('p',claim.text),ui.el('blockquote',claim.quote));
        const source=(run.sources||[]).find(item=>item.source_id===claim.source_id);
        if(source){
          const href=source.knowledge
            ? '/shd_knowledge?knowledge='+encodeURIComponent(source.knowledge)+'&page='+source.page
            : '/desk/'+source.doctype.toLowerCase().replaceAll(' ','-')+'/'+encodeURIComponent(source.record_name||source.source_id);
          const version=source.document_version ? 'Phiên bản '+source.document_version+' · trang '+source.page+' · ' : '';
          evidence.append(ui.link(version+'Mở nguồn '+source.source_reference,href));
        }
        section.append(evidence);
      }
      for(const text of answer.missing||[])section.append(ui.el('p','Cần xác minh: '+text,'shd-notice'));
      for(const text of answer.conflicts||[])(dispatch?result:section).append(ui.el('p','Nguồn mâu thuẫn: '+text,'shd-error'));
      if(dispatch){
        const notes=ui.el('details',null,'shd-dispatch-notes');
        notes.append(ui.el('summary','Diễn giải AI và trích dẫn'),section);
        result.append(notes);
      }else result.append(section);
    }
    if(run.proposal){const proposal=run.proposal,section=ui.el('section',null,'shd-panel');section.append(ui.el('h3','Đề nghị cần xem xét'),ui.badge(proposal.approval_status),ui.el('p',proposal.command_type+' · '+proposal.domain),ui.el('p','Hết hạn: '+proposal.expires_at),ui.el('p','Nội dung được duyệt: '+proposal.binding_hash,'shd-code'),ui.payloadTable(proposal.payload));if(!run.receipt)section.append(ui.el('p','Đề nghị đang ở bước xem xét. Việc lưu nháp cần phê duyệt hợp lệ.','shd-notice'));
      if(proposal.can_review&&['Pending','Approved'].includes(proposal.approval_status)){const review=document.createElement('form');const label=ui.el('label',null,'shd-check'),check=document.createElement('input');check.type='checkbox';check.required=true;label.append(check,ui.el('span','Tôi đã kiểm tra đúng nội dung, số lượng, nguồn và phạm vi của đề nghị này.'));const reasonLabel=ui.el('label','Lý do quyết định'),reason=document.createElement('textarea');reason.required=true;reason.maxLength=1000;reasonLabel.append(reason);review.append(label,reasonLabel);for(const [decision,title] of proposal.approval_status==='Pending'?[['Approve','Duyệt đề nghị'],['Reject','Từ chối đề nghị']]:[['Revoke','Thu hồi phê duyệt']])review.append(ui.button(title,()=>{if(review.reportValidity())action('smart_helpdesk.agent_proposals.decide',{proposal_id:proposal.name,binding_hash:proposal.binding_hash,decision,reason:reason.value});},decision!=='Approve'));section.append(review);}result.append(section);}
    if(run.receipt){const receipt=run.receipt;result.append(ui.el('h3','Đã lưu chứng từ nháp'),ui.el('p','Một lần ghi nhận · docstatus = '+receipt.docstatus),ui.link('Mở '+receipt.doctype+' '+receipt.document_id,'/desk/'+receipt.doctype.toLowerCase().replaceAll(' ','-')+'/'+encodeURIComponent(receipt.document_id)));}
    const trace=document.createElement('details');trace.open=true;trace.append(ui.el('summary','Các bước và tiến độ'));const list=ui.el('ol');const recorded=new Map(run.steps.map(step=>[step.step_id,step]));
    for(const decision of run.planning||[]){
      const actor=decision.by==='policy'?'Kiểm tra bắt buộc theo quy định':'AI chọn';
      const choice=decision.reads.length?actor+' '+decision.reads.map(name=>tools[name]||name).join(' → '):'AI kết thúc tra cứu';
      trace.append(ui.el('p','Sau bước '+decision.after_step+' · '+choice,'shd-muted'));
    }
    const ordered=(run.plan?.steps||[]).map(step=>recorded.get(step.step_id)||{...step,status:'Chưa chạy',attempts:0});
    const finalizer=recorded.get('answer-v1');
    if(finalizer){
      const before=ordered.findIndex(step=>step.tool==='prepare_proposal');
      ordered.splice(before===-1?ordered.length:before,0,finalizer);
    }
    const reconciler=recorded.get('reconcile-draft');
    if(reconciler)ordered.splice(Math.max(0,ordered.findIndex(step=>step.tool==='commit_approved_proposal')),0,reconciler);
    for(const step of ordered){const item=ui.el('li');item.append(ui.el('strong',tools[step.tool]||step.tool),ui.el('span',' — '+step.status+' · '+step.attempts+' lượt thử'));if(step.error_code)item.append(ui.el('p',step.error_code,'shd-error'));const detail=document.createElement('details');detail.append(ui.el('summary','Xem dữ liệu của bước'),ui.el('pre',JSON.stringify(step.observation,null,2)));item.append(detail);list.append(item);}trace.append(list,ui.el('p','Đã thực hiện '+run.counters.steps+'/12 bước · '+run.counters.tool_attempts+'/16 lượt công cụ · '+run.counters.model_turns+'/6 lượt gọi mô hình · '+run.counters.tokens+'/12000 token · '+run.resumes+'/3 lần tiếp tục','shd-muted'));result.append(trace);
  }
  form.addEventListener('submit',event=>{event.preventDefault();start('queued');});form.elements.intent.addEventListener('change',showFields);document.querySelector('#plan-only').addEventListener('click',()=>start('manual'));document.querySelector('#refresh-runs').addEventListener('click',()=>refresh().catch(e=>message.textContent=ui.error(e)));
  try{await refresh();fillOptions();form.querySelectorAll('button').forEach(button=>button.disabled=!catalog.intents.length);const id=new URLSearchParams(location.search).get('run');if(id)await openRun(id);}catch(error){message.textContent=ui.error(error);}
});
