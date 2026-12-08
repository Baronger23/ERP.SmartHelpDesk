frappe.ready(async () => {
  const status = document.querySelector('#shd-status');
  const form = document.querySelector('#intake');
  const requests = document.querySelector('#requests');
  const detail = document.querySelector('#detail');
  const more = document.querySelector('#more');
  let catalog, page = 0, intakeIntent = null;
  const call = async (method,args={}) => (await frappe.call({method:'smart_helpdesk.portal_queries.'+method,type:'POST',args})).message;
  const label = text => {const p=document.createElement('p');p.textContent=text;return p;};
  const dateLabel = value => value ? new Date(value).toLocaleString('vi-VN') : 'Chưa xác định';
  const states = {Received:'Đã tiếp nhận',Active:'Đang xử lý',Closed:'Đã đóng',Restored:'Đã khôi phục',Accepted:'Đã nghiệm thu',
    Planned:'Đã lập kế hoạch',Assigned:'Đã phân công','In progress':'Đang thực hiện','Technically complete':'Hoàn tất kỹ thuật',
    'Customer accepted':'Khách đã nghiệm thu','Awaiting approval':'Chờ duyệt',Approved:'Đã duyệt',Rejected:'Đã từ chối',Superseded:'Đã có bản thay thế'};
  const stateLabel = value => states[value] || value;
  const option = (value,text) => {const item=document.createElement('option');item.value=value;item.textContent=text;return item;};
  function equipmentOptions() {
    form.elements.equipment.replaceChildren();
    for(const item of catalog.equipment.filter(item=>item.site===form.elements.site.value))
      form.elements.equipment.append(option(item.name,item.equipment_code+' · '+item.model));
  }
  function action(text, command, payload, onSuccess) {
    const button=document.createElement('button');button.textContent=text;
    const key=crypto.randomUUID();
    button.addEventListener('click',async()=>{
      button.disabled=true;
      try {
        await frappe.call({method:'smart_helpdesk.api.execute',type:'POST',args:{command,payload:JSON.stringify(payload),idempotency_key:key}});
        status.textContent='Đã ghi nhận quyết định.';await onSuccess();
      } catch(error) {status.textContent='Chưa ghi nhận được quyết định. Kiểm tra nội dung, thời hạn và quyền.';button.disabled=false;}
    });
    return button;
  }
  async function showRequest(name) {
    detail.hidden=true;detail.replaceChildren();
    const {data}=await call('get_request',{request:name});
    const heading=document.createElement('h2');heading.textContent=data.request.subject;detail.append(heading);
    detail.append(label('Trạng thái — '+stateLabel(data.request.status)));
    for(const [field,text] of [['response_due','Hạn phản hồi'],['restoration_due','Hạn khôi phục']])
      detail.append(label(text+' — '+(data.request[field] ? dateLabel(data.request[field]) : 'Đang xác nhận cam kết')));
    for(const wait of data.active_waits) detail.append(label('Đang chờ — '+wait.reason+' · ETA '+dateLabel(wait.eta)));
    for(const estimate of data.estimates) {
      detail.append(label('Dự toán '+estimate.source.name+' · '+estimate.amount+' '+estimate.currency+' · '+stateLabel(estimate.status)));
      for(const line of estimate.lines) detail.append(label(line.item+' × '+line.quantity+' · '+line.rate+' '+estimate.currency));
      detail.append(label('Hạn quyết định — '+dateLabel(estimate.expires_at)));
      if(estimate.can_decide) {
        detail.append(action('Duyệt chi phí','decide_estimate',{estimate:estimate.source.name,binding_hash:estimate.binding_hash,
          approve:true,reason:'Khách duyệt nội dung dự toán hiển thị'},async()=>{await loadRequests(true);await showRequest(name);}));
        const reject=document.createElement('button');reject.textContent='Từ chối';
        reject.onclick=()=>{const reason=window.prompt('Lý do từ chối');if(reason?.trim()) {
          reject.replaceWith(action('Xác nhận từ chối','decide_estimate',{estimate:estimate.source.name,binding_hash:estimate.binding_hash,
            approve:false,reason:reason.trim()},async()=>{await loadRequests(true);await showRequest(name);}));}};
        detail.append(reject);
      }
    }
    for(const order of data.work_orders) {
      detail.append(label('Công việc — '+order.scope+' · '+stateLabel(order.status)));
      if(order.can_accept) {
        const accept=document.createElement('button');accept.textContent='Nghiệm thu';
        accept.onclick=()=>{const evidence=window.prompt('Ghi nhận nghiệm thu');if(evidence?.trim()) {
          accept.replaceWith(action('Xác nhận nghiệm thu','accept_work',{work_order_id:order.source.name,evidence:evidence.trim(),
            occurred_at:new Date().toISOString()},async()=>{await loadRequests(true);await showRequest(name);}));}};
        detail.append(accept);
      }
    }
    detail.hidden=false;
  }
  async function loadRequests(reset=false) {
    if(reset) {page=0;requests.replaceChildren();}
    const response=await call('list_requests',{offset:page,limit:20});
    if(!page && !response.data.items.length) requests.append(label('Chưa có yêu cầu.'));
    for(const item of response.data.items) {
      const button=document.createElement('button');button.textContent=item.subject+' · '+stateLabel(item.status);
      button.onclick=()=>showRequest(item.name).catch(()=>{detail.hidden=true;status.textContent='Không truy cập được yêu cầu.';});requests.append(button);
    }
    page+=response.data.items.length;more.hidden=!response.page.has_more;
  }
  form.addEventListener('submit',async event=>{
    event.preventDefault();const button=form.querySelector('button');button.disabled=true;
    try {
      const site=catalog.sites.find(item=>item.name===form.elements.site.value);
      const values={site:site.name,company:site.company,customer:site.customer,
        equipment:form.elements.equipment.value,subject:form.elements.subject.value};
      const fingerprint=JSON.stringify(values);
      if(!intakeIntent || intakeIntent.fingerprint!==fingerprint) {
        const now=new Date().toISOString();intakeIntent={fingerprint,key:crypto.randomUUID(),payload:{...values,reported_at:now,received_at:now}};
      }
      const {message}=await frappe.call({method:'smart_helpdesk.api.execute',type:'POST',args:{command:'receive_request',
        payload:JSON.stringify(intakeIntent.payload),idempotency_key:intakeIntent.key}});
      intakeIntent=null;form.elements.subject.value='';status.textContent='Đã tiếp nhận yêu cầu '+message.name;
      await loadRequests(true);await showRequest(message.name);
    } catch(error) {status.textContent='Chưa xác nhận được kết quả. Giữ nguyên nội dung và gửi lại để kiểm tra cùng lượt yêu cầu.';}
    finally {button.disabled=false;}
  });
  more.onclick=()=>loadRequests().catch(()=>status.textContent='Không tải được danh sách.');
  form.elements.site.addEventListener('change',equipmentOptions);
  try {
    ({data:catalog}=await call('intake_catalog'));
    for(const site of catalog.sites) form.elements.site.append(option(site.name,site.title));
    equipmentOptions();form.querySelector('button').disabled=!catalog.sites.length;
    await loadRequests();
  } catch(error) {status.textContent='Không tải được dữ liệu. Kiểm tra tài khoản và quyền truy cập.';}
});
