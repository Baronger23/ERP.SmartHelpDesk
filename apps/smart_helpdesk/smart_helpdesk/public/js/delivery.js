/* Desk delivery views. All values are rendered as text; server remains authoritative. */
(() => {
  if (window.shd_delivery) return;
  const configurations = {
    materials: {title:'Vật tư và giữ chỗ', method:'smart_helpdesk.supply_queries.get_material_readiness_v2'},
    purchasing: {title:'Nhu cầu và mua hàng', method:'smart_helpdesk.supply_queries.get_supply_status'},
    finance: {title:'Đối soát và công nợ', method:'smart_helpdesk.finance_queries.get_work_order_finance'},
    knowledge: {title:'Catalog tri thức', method:'smart_helpdesk.knowledge_queries.get_catalog'}
  };
  const text = (tag, value, parent, className='') => {
    const node=document.createElement(tag); node.textContent=value??'—'; node.className=className;
    if(parent) parent.appendChild(node); return node;
  };
  function sourceButton(parent, source, label) {
    if(!source?.doctype || !source?.name) return text('span','—',parent);
    const button=text('button',label||source.name,parent,'btn btn-link btn-xs');
    button.type='button'; button.onclick=()=>frappe.set_route('Form',source.doctype,source.name);
  }
  function table(parent, title, rows, columns, refresh) {
    text('h3',title,parent);
    if(!rows.length) { text('p','Không có mục phù hợp trong phạm vi được cấp.',parent,'text-muted'); return; }
    const scroll=document.createElement('div'); scroll.className='table-responsive';parent.appendChild(scroll);
    const view=document.createElement('table');view.className='table table-bordered';scroll.appendChild(view);
    view.style.minWidth=Math.max(640,columns.length*104)+'px';
    const head=document.createElement('thead');view.appendChild(head);const header=document.createElement('tr');head.appendChild(header);
    columns.forEach(([label])=>{text('th',label,header).style.whiteSpace='nowrap';});text('th','Thao tác',header);
    const body=document.createElement('tbody');view.appendChild(body);
    rows.forEach(row=>{
      const line=document.createElement('tr');body.appendChild(line);
      columns.forEach(([,key])=>{
        const cell=document.createElement('td');line.appendChild(cell);
        const value=row[key];
        if(value && typeof value==='object' && value.doctype) sourceButton(cell,value);
        else if(Array.isArray(value)) value.forEach(ref=>sourceButton(cell,ref));
        else cell.textContent=value==null?'Chưa xác định':String(value);
      });
      const cell=document.createElement('td');line.appendChild(cell);
      if(row.source) {
        sourceButton(cell,row.source,'Mở');
        const button=text('button','Thao tác',cell,'btn btn-default btn-xs');button.type='button';
        button.onclick=async()=>{
          button.disabled=true;
          try {
            const {message:current}=await frappe.call('frappe.client.get',
              {doctype:row.source.doctype,name:row.source.name});
            await window.shd_operations.openCommand(current,refresh);
          } catch(error) {
            if(refresh) await refresh();
          } finally {button.disabled=false;}
        };
      }
    });
  }
  function neededTimestamp(value) {
    const values=String(value||'').replace('T',' ').match(/^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2}):(\d{2})$/);
    if(!values) throw new Error('Chọn đầy đủ thời điểm cần vật tư.');
    const wanted=values.slice(1).map(Number);
    const wall=Date.UTC(wanted[0],wanted[1]-1,wanted[2],wanted[3],wanted[4],wanted[5]);
    const zone=frappe.boot?.time_zone?.system;
    if(!zone) throw new Error('Không xác định được múi giờ site.');
    const formatter=new Intl.DateTimeFormat('en-GB',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit',
      hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
    let instant=wall;
    for(let i=0;i<2;i++) {
      const p=Object.fromEntries(formatter.formatToParts(new Date(instant)).map(p=>[p.type,p.value]));
      const observed=Date.UTC(+p.year,+p.month-1,+p.day,+p.hour,+p.minute,+p.second);
      instant+=wall-observed;
    }
    const p=Object.fromEntries(formatter.formatToParts(new Date(instant)).map(p=>[p.type,p.value]));
    if([+p.year,+p.month,+p.day,+p.hour,+p.minute,+p.second].some((v,i)=>v!==wanted[i]))
      throw new Error('Thời điểm không hợp lệ trong múi giờ site.');
    return new Date(instant).toISOString();
  }
  function mount(wrapper, kind) {
    const config=configurations[kind];
    const page=frappe.ui.make_app_page({parent:wrapper,title:config.title,single_column:true});
    const root=document.createElement('section');root.className='shd-delivery';page.main.append(root);
    root.style.cssText='background:#FFFFFF;color:#0F172A;padding:24px;border:1px solid #E2E8F0;border-radius:12px;font-family:Inter,sans-serif;';
    const notice=text('p','Chọn bộ lọc rồi tải dữ liệu.',root,'text-muted');
    const content=document.createElement('div');root.appendChild(content);
    let offset=0, limit=20, version=0, ready=false;
    const controls={};
    const field=definition=>{controls[definition.fieldname]=page.add_field({...definition,change:()=>{if(ready){offset=0;load();}}});};
    if(kind==='knowledge') {
      field({fieldname:'model',label:'Model',fieldtype:'Data'});
      field({fieldname:'query',label:'Tìm tiêu đề',fieldtype:'Data'});
      if(frappe.user_roles.some(r=>['AIS Service Manager','AIS Knowledge Reviewer','Administrator'].includes(r))) {
        field({fieldname:'status',label:'Trạng thái',fieldtype:'Select',options:['Published','Draft','Revoked'],default:'Published'});
        field({fieldname:'effective',label:'Hiệu lực',fieldtype:'Select',options:['current','expired','future','all'],default:'current'});
      }
    } else {
      field({fieldname:'work_order_id',label:'Gói công việc',fieldtype:'Link',options:'SHD Work Order',reqd:1});
      if(kind==='materials') field({fieldname:'needed_at',label:'Cần giữ đến (giờ site)',fieldtype:'Datetime',default:frappe.datetime.now_datetime()});
    }
    page.set_primary_action('Tải lại',()=>load());
    page.add_inner_button('Thao tác nghiệp vụ',()=>window.shd_operations.openCommand(null,load));
    if(kind==='knowledge') page.add_inner_button('Tạo bản nháp',()=>window.shd_operations.openMaster(load,'SHD Knowledge'));
    if(kind==='materials' && frappe.user_roles.some(r=>['AIS Warehouse Keeper','AIS Dispatcher','AIS Service Manager','Administrator'].includes(r)))
      page.add_inner_button('Giữ chỗ quá hạn',()=>expired());
    async function expired() {
      const turn=++version;content.replaceChildren();notice.textContent='Đang đọc giữ chỗ quá hạn…';
      try {
        const {message}=await frappe.call({method:'smart_helpdesk.supply_queries.get_expired_reservations',type:'POST',args:{offset,limit}});
        if(turn!==version)return;
        notice.textContent='Quá hạn vẫn đang giữ hàng cho tới khi có quyết định release.';
        table(content,'Giữ chỗ quá hạn',message.data.items,[['WO','work_order'],['Vật tư','item'],['Kho','warehouse'],
          ['Còn giữ','remaining_qty'],['Hết hạn','expires_at']],expired);
        paginate(message.page,expired);
      } catch(error){if(turn===version)unavailable(error);}
    }
    function unavailable(error) {
      content.replaceChildren(); notice.textContent='Không tải được dữ liệu. Kiểm quyền/kết nối rồi tải lại; kết quả cũ đã được bỏ.';
      notice.style.color='#B45309';
      if(error?.message && !error?.status) frappe.msgprint(error.message);
    }
    function paginate(paging,reload) {
      if(!paging)return;
      const bar=document.createElement('div');content.appendChild(bar);
      text('span',`Trang ${Math.floor(offset/limit)+1} `,bar);
      const previous=text('button','Trước',bar,'btn btn-default btn-sm');previous.disabled=offset===0;
      previous.onclick=()=>{offset=Math.max(0,offset-limit);reload();};
      const next=text('button','Tiếp',bar,'btn btn-default btn-sm');next.disabled=!paging.has_more;
      next.onclick=()=>{offset+=limit;reload();};
    }
    async function load() {
      const turn=++version;
      const args=Object.fromEntries(Object.entries(controls).map(([k,c])=>[k,c.get_value()]).filter(([,v])=>v!==null&&v!==undefined&&v!==''));
      if(kind!=='knowledge'&&!args.work_order_id){notice.textContent='Chọn gói công việc trong phạm vi của bạn.';content.replaceChildren();return;}
      content.replaceChildren();notice.textContent='Đang đọc dữ liệu…';notice.style.color='';
      try {
        if(kind==='materials') args.needed_at=neededTimestamp(args.needed_at);
        if(kind==='knowledge')Object.assign(args,{offset,limit});
        const {message}=await frappe.call({method:config.method,type:'POST',args});
        if(turn!==version)return;
        notice.textContent=`Quan sát lúc ${message.observed_at} · ${message.timezone}`;
        const data=message.data;
        if(kind==='materials') {
          text('h2',data.ready?'Đủ vật tư theo kế hoạch còn lại':'Còn thiếu vật tư',content).style.color=data.ready?'#047857':'#B45309';
          table(content,'Tồn thực, giữ chỗ và khả dụng',data.locations,[['Vật tư','item'],['Kho','warehouse'],['Đơn vị','uom'],
            ['Tồn thực','actual_qty'],['Đang giữ','held_qty'],['Khả dụng','available_qty']],load);
          table(content,'Kế hoạch và lượng còn cần',data.items,[['Vật tư','item'],['Đơn vị','uom'],['Kế hoạch','planned_qty'],
            ['Đã dùng','consumed_qty'],['Còn cần','remaining_required_qty'],['Đang giữ dùng được','usable_reserved_qty'],['Thiếu','shortage_qty']],load);
          table(content,'Nơi giữ và reservation',data.items.flatMap(i=>i.reservations.map(r=>({...r,item:i.item}))),
            [['Vật tư','item'],['Kho','warehouse'],['Trạng thái','status'],['Còn giữ','remaining_qty'],['Hết hạn','expires_at']],load);
        } else if(kind==='purchasing') {
          table(content,'Nhu cầu và nguồn mua',data.demands,[['Vật tư','item'],['Trạng thái','status'],['Kho','warehouse'],['Cần','requested_qty'],
            ['Đã đặt','ordered_qty'],['Nhận tốt','accepted_qty'],['Nhận lỗi ròng','rejected_qty'],['Đáp ứng có căn cứ','usable_allocated_qty'],
            ['Còn thiếu','remaining_to_fulfil_qty'],['ETA mua','eta'],['Chứng từ','documents']],load);
        } else if(kind==='finance') {
          table(content,'Khoản phí đã đối soát',data.charges,[['Chính sách','billing_policy'],['Lượng','quantity'],['Đơn giá','rate'],['Giá vốn','cost'],['Trạng thái','status'],['Hóa đơn','invoice']],load);
          const invoices=data.invoices.map(row=>({...row,document_status:['Nháp','Đã ghi sổ','Đã hủy'][row.docstatus],
            abandoned_label:row.abandoned?'Có':'Không'}));
          table(content,'Hóa đơn và công nợ',invoices,[['Trạng thái','document_status'],['Đã bỏ nháp','abandoned_label'],['Tiền tệ','currency'],['Trước thuế','net_total'],['Tổng','grand_total'],['Còn phải thu','outstanding_amount'],['Thu tiền','payment_sources']],load);
        } else {
          table(content,'Tài liệu',data.items,[['Tiêu đề','title'],['Model','model'],['Phiên bản','document_version'],['Trạng thái','status'],
            ['Hiệu lực từ','effective_from'],['Hiệu lực đến','effective_until'],['Reviewer','reviewed_by'],['Nguồn','source_reference']],load);
          paginate(message.page,load);
        }
      } catch(error){if(turn===version)unavailable(error);}
    }
    ready=true;
    load();
  }
  window.shd_delivery={mount,neededTimestamp};
})();
