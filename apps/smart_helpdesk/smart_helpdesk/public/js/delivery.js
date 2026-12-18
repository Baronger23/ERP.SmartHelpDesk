/* Desk delivery views. All values are rendered as text; server remains authoritative. */
(() => {
  if (window.shd_delivery) return;
  const configurations = {
    materials: {title:'Kho và vật tư', module:'M05', description:'Kiểm tra lượng còn cần, tồn khả dụng và vật tư đang được giữ cho công việc.', tabs:['Tồn và khả dụng','Kế hoạch vật tư','Giữ chỗ và bàn giao','Kiểm kê','Xuất dùng','Trả vật tư'], method:'smart_helpdesk.supply_queries.get_material_readiness_v2'},
    purchasing: {title:'Nhu cầu và mua hàng', module:'M06', description:'Theo dõi nguồn cung, hàng tốt thực nhận và phần còn thiếu trước khi quyết định mua thêm.', tabs:['Nhu cầu và nguồn mua','Quyết định nguồn mua','Phân bổ nguồn'], method:'smart_helpdesk.supply_queries.get_supply_status'},
    finance: {title:'Chi phí và công nợ', module:'M07', description:'Đối chiếu khoản phí với hóa đơn và số tiền còn phải thu của từng công việc.', tabs:['Khoản phí','Hóa đơn và công nợ','Dự toán','Đối chiếu duyệt và phí'], method:'smart_helpdesk.finance_queries.get_work_order_finance'},
    knowledge: {title:'Tri thức kỹ thuật', module:'M09', description:'Tìm hướng dẫn đúng model, phiên bản và hiệu lực; kiểm tra người duyệt và nguồn trước khi sử dụng.', tabs:['Danh mục tài liệu'], method:'smart_helpdesk.knowledge_queries.get_catalog'}
  };
  const accessibleWorkspaces=(...args)=>window.shd_operations?.accessibleWorkspaces(...args)||[];
  const text = (tag, value, parent, className='') => {
    const node=document.createElement(tag); node.textContent=value??'—'; node.className=className;
    if(parent) parent.appendChild(node); return node;
  };
  function sourceButton(parent, source, label) {
    if(!source?.doctype || !source?.name) return text('span','—',parent);
    const button=text('a',label||source.name,parent,'btn btn-link btn-xs');
    button.href='/desk/'+frappe.router.slug(source.doctype)+'/'+encodeURIComponent(source.name);
    button.setAttribute('aria-label',(label||source.name)+' · '+source.doctype+' · '+source.name);
  }
  function table(parent, title, rows, columns, refresh) {
    const panel=document.createElement('section'); panel.className='shd-delivery-panel';parent.appendChild(panel);parent=panel;
    text('h3',title,parent);
    if(!rows.length) { text('p','Không có mục khớp bộ lọc trong quyền hiện tại.',parent,'shd-delivery-empty'); return; }
    const scroll=document.createElement('div'); scroll.className='table-responsive';parent.appendChild(scroll);
    const view=document.createElement('table');view.className='table shd-delivery-table';scroll.appendChild(view);
    view.style.minWidth=Math.max(640,columns.length*104)+'px';
    const head=document.createElement('thead');view.appendChild(head);const header=document.createElement('tr');head.appendChild(header);
    columns.forEach(([label])=>{const th=text('th',label,header);th.style.whiteSpace='nowrap';th.scope='col';});text('th','Mở hồ sơ',header).scope='col';
    view.setAttribute('aria-label',title);scroll.setAttribute('tabindex','0');scroll.setAttribute('aria-label','Bảng '+title+'; có thể cuộn ngang khi cần');
    const body=document.createElement('tbody');view.appendChild(body);
    rows.forEach(row=>{
      const line=document.createElement('tr');body.appendChild(line);
      columns.forEach(([,key])=>{
        const cell=document.createElement('td');line.appendChild(cell);
        const value=row[key];
        const types={item:'Item',stock_entry:'Stock Entry',reservation:'SHD Reservation',demand:'SHD Demand',purchase_order:'Purchase Order',purchase_receipt:'Purchase Receipt',reconciliation:'Stock Reconciliation',owner:'User',received_by:'User',reviewed_by:'User'};
        if(key==='stock_entry'&&value&&row.can_read_stock_entry!==true){text('span',value,cell);cell.title=row.stock_access_known?'Tài khoản này chưa có quyền mở chứng từ kho.':'Chưa xác nhận được quyền mở chứng từ kho.';}
        else if(key==='item'&&value){text('span',row.item_name||value,cell);if(row.item_name&&row.item_name!==value)text('small',value,cell,'shd-c-reference');}
        else if(types[key]&&value&&typeof value==='string')sourceButton(cell,{doctype:types[key],name:value});
        else if(value && typeof value==='object' && value.doctype) sourceButton(cell,value);
        else if(Array.isArray(value)) value.forEach(ref=>sourceButton(cell,ref));
        else if(['status','document_status','billing_policy','abandoned_label','link_kind'].includes(key)) {
          const labels={Primary:'Nguồn chính',Supplement:'Mua bù',Replacement:'Thay thế',Closed:'Đã đóng nguồn',Resolved:'Đã giải quyết',Pending:'Chờ duyệt',Approved:'Đã duyệt','Awaiting approval':'Chờ quyết định',Superseded:'Đã có bản thay thế',Rejected:'Đã từ chối',Transferred:'Đã bàn giao',Fulfilled:'Đã đáp ứng',Ordered:'Đã đặt hàng','Partially fulfilled':'Đáp ứng một phần','Closed short':'Đã đóng thiếu',Open:'Đang mở',Held:'Đang giữ','Partially consumed':'Đã dùng một phần',Consumed:'Đã dùng hết',Released:'Đã giải phóng',Expired:'Đã quá hạn',Draft:'Bản nháp',Published:'Đã công bố',Revoked:'Đã thu hồi',Billable:'Tính phí',Warranty:'Bảo hành',Goodwill:'Hỗ trợ thiện chí',Reconciled:'Đã đối soát',Allocated:'Đã phân bổ',Invoiced:'Đã lập hóa đơn',Cancelled:'Đã hủy'};
          const badge=text('span',labels[value]||value||'Chưa xác định',cell,'shd-delivery-badge');
          if(['Fulfilled','Published','Reconciled','Đã ghi sổ'].includes(value))badge.classList.add('is-good');
          if(['Revoked','Cancelled','Đã hủy'].includes(value))badge.classList.add('is-muted');
        } else if(key==='reviewed_by'&&(value===null||value===''))cell.textContent='Chưa ghi nhận';
        else if(key==='invoice'&&value===null)cell.textContent='Chưa gắn hóa đơn';
        else if(['creation','expires_at','eta','effective_from','effective_until'].includes(key))cell.textContent=window.shd_c_ui.date(value);
        else if(['rate','cost','amount','net_total','grand_total','outstanding_amount'].includes(key)) {cell.textContent=window.shd_c_ui.money(value,row.currency);cell.classList.add('shd-delivery-number');}
        else if(['quantity','actual_qty','held_qty','available_qty','planned_qty','consumed_qty','remaining_required_qty','usable_reserved_qty','shortage_qty','remaining_qty','requested_qty','ordered_qty','accepted_qty','rejected_qty','usable_allocated_qty','remaining_to_fulfil_qty','allocated_qty','open_qty'].includes(key)) {cell.textContent=window.shd_c_ui.quantity(value,row.uom);cell.classList.add('shd-delivery-number');}
        else {cell.textContent=value==null?'Chưa xác định':String(value);if(typeof value==='number')cell.classList.add('shd-delivery-number');}
      });
      const cell=document.createElement('td');line.appendChild(cell);
      if(row.source) {
        sourceButton(cell,row.source,'Xem');
        if(row.requested_qty!=null) {
          const details=text('details','',cell);text('summary','Nguồn mua và mốc',details);
          text('p','Kho: '+(row.warehouse||'Chưa ghi nhận'),details);
          text('p','Đã đặt: '+window.shd_c_ui.quantity(row.ordered_qty,row.uom),details);
          text('p','ETA: '+window.shd_c_ui.date(row.eta),details);
          text('p','Cam kết còn mở: '+window.shd_c_ui.quantity(row.supply_breakdown?.open_qty,row.uom),details);
          for(const source of row.documents||[])sourceButton(details,source);
        }
        if(!window.shd_operations.hasRecordActions(row.source.doctype,row,parent.closest(".shd-delivery")?.shdCommands||[]))return;
        const button=text('button','Thao tác',cell,'btn btn-default btn-xs');button.type='button';button.setAttribute('aria-label','Thao tác '+row.source.doctype+' '+row.source.name);
        button.onclick=async()=>{
          button.disabled=true;
          try {
            const {message:current}=await frappe.call('frappe.client.get',
              {doctype:row.source.doctype,name:row.source.name});
            await window.shd_operations.openCommand(current,refresh,{domain:parent.closest('.shd-delivery')?.dataset.kind});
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
    if(kind==='knowledge'&&(frappe.session.user==='Administrator'||(frappe.user_roles||[]).some(role=>['AIS Service Manager','AIS Knowledge Reviewer'].includes(role)))) {
      page.add_inner_button('Upload PDF và nguồn AI',()=>window.location.assign('/ops?view=knowledge'));
    }
    const root=document.createElement('section');root.className='shd-module-page shd-delivery';root.dataset.kind=kind;page.main.append(root);
    const heading=text('header','',root,'shd-module-heading');
    text('p',config.module+' · SMART HELPDESK',heading,'shd-delivery-eyebrow');
    text('h2',config.title,heading);text('p',config.description,heading);
    const navigation=text('nav','',root,'shd-module-switch shd-delivery-navigation');navigation.setAttribute('aria-label','Các màn kho, mua hàng, tài chính và tri thức');
    const accessible=new Set(accessibleWorkspaces());
    for(const [key,route] of Object.entries({materials:'shd-materials',purchasing:'shd-purchasing',finance:'shd-finance',knowledge:'shd-knowledge-catalog'})) {
      if(key!==kind&&!accessible.has(key))continue;
      const link=text('a',configurations[key].title,navigation,'btn '+(key===kind?'btn-primary':'btn-default'));
      link.href='/desk/'+route;link.dataset.workspace=key;link.dataset.baseRoute='/desk/'+route;if(key===kind)link.setAttribute('aria-current','page');
      link.addEventListener('click',event=>{if(event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;const wo=controls.work_order_id?.get_value();if(!wo||key==='knowledge')return;event.preventDefault();event.stopPropagation();frappe.route_options={work_order_id:wo};frappe.set_route(route);});
    }
    const worklist=text('div','',root,'shd-delivery-worklist');
    const filters=text('div','',root,'shd-delivery-filters');filters.setAttribute('aria-label','Bộ lọc dữ liệu');
    const actions=text('div','',root,'shd-delivery-actions');
    const notice=text('p','Chọn bộ lọc rồi tải dữ liệu.',root,'shd-delivery-notice');notice.setAttribute('role','status');notice.setAttribute('aria-live','polite');
    const summary=text('div','',root,'shd-delivery-summary');
    const tabs=text('nav','',root,'shd-module-switch shd-delivery-tabs');tabs.setAttribute('aria-label','Nhóm thông tin');
    const caseContext=text('p','',root,'shd-delivery-case-context');caseContext.setAttribute('aria-live','polite');
    let selectedWorkOrder=null;
    const content=text('div','',root,'shd-delivery-content');
    let selectedTab=0;
    function selectTab(index) {
      selectedTab=index;
      Array.from(content.children).filter(node=>node.classList.contains('shd-delivery-panel')).forEach((panel,i)=>{panel.hidden=i!==index;});
      Array.from(tabs.children).forEach((button,i)=>{button.classList.toggle('btn-primary',i===index);button.classList.toggle('btn-default',i!==index);button.setAttribute('aria-pressed',String(i===index));});
    }
    function showTabs(labels) {
      tabs.replaceChildren(); tabs.hidden=labels.length<2;
      labels.forEach((label,i)=>{const button=text('button',label,tabs,'btn btn-default');button.type='button';button.onclick=()=>selectTab(i);});
      selectTab(Math.min(selectedTab,labels.length-1));
    }
    function metric(label,value,description) {
      const card=text('section','',summary,'shd-delivery-metric');text('p',label,card);text('strong',value,card);if(description)text('small',description,card);
    }
    function localAction(label,handler,primary=false) {
      const button=text('button',label,actions,'btn '+(primary?'btn-primary':'btn-default'));button.type='button';button.onclick=handler;
    }
    function clearResults() {content.replaceChildren();summary.replaceChildren();tabs.replaceChildren();caseContext.textContent='';selectedWorkOrder=null;}
    function renderSummary(data) {
      summary.replaceChildren();
      if(kind==='materials') {
        const items=data.items||[];
        metric('Mức sẵn sàng',!items.length?'Chưa có kế hoạch':data.ready?'Đủ vật tư':'Còn thiếu','Theo thời điểm và kế hoạch còn lại');
        metric('Loại vật tư',items.length,'Trong kế hoạch của công việc');
        metric('Còn thiếu',items.filter(row=>row.shortage_qty>0).length+' loại','Xem lượng và đơn vị trong từng dòng');
      } else if(kind==='purchasing') {
        const rows=data.demands||[];
        metric('Nhu cầu',rows.length,'Các nhu cầu của công việc đang chọn');
        metric('Đã đáp ứng',rows.filter(row=>row.status==='Fulfilled').length,'Có căn cứ phân bổ hàng dùng được');
        metric('Còn thiếu',rows.filter(row=>row.remaining_to_fulfil_qty>0).length+' nhu cầu','Không cộng gộp số lượng khác đơn vị');
        metric('Chưa xác định',rows.filter(row=>row.remaining_to_fulfil_qty==null).length,'Cần đối chiếu nguồn trước khi kết luận');
      } else if(kind==='finance') {
        const rows=data.invoices||[];
        metric('Khoản phí',(data.charges||[]).length,'Hiển thị theo quyền xem tài chính');
        metric('Hóa đơn đã ghi sổ',rows.filter(row=>row.docstatus===1).length,'Hóa đơn nháp chưa tính là doanh thu');
        metric('Còn phải thu',rows.filter(row=>row.docstatus===1 && row.outstanding_amount!=null && Number(row.outstanding_amount)>0).length+' hóa đơn','Số tiền và tiền tệ nằm trong từng dòng');
      } else {
        metric('Tài liệu trên trang',(data.items||[]).length,'Không phải tổng số tài liệu toàn hệ thống');
        metric('Phạm vi',({Published:'Đã công bố',Draft:'Bản nháp',Revoked:'Đã thu hồi'})[controls.status?.get_value()||'Published'],'Kết quả còn phụ thuộc quyền và hiệu lực');
      }
    }
    let offset=0, limit=20, version=0, ready=false;
    const controls={};
    const field=definition=>{const holder=text('div','',filters,'shd-delivery-filter');const control=frappe.ui.form.make_control({parent:holder,df:{...definition,change:()=>{if(ready){offset=0;load();}}},render_input:true});controls[definition.fieldname]=control;control.refresh();control.$input?.attr('aria-label',definition.label);if(definition.default)control.set_value(definition.default);};
    if(kind==='knowledge') {
      field({fieldname:'model',label:'Model',fieldtype:'Data'});
      field({fieldname:'query',label:'Tìm tiêu đề',fieldtype:'Data'});
      field({fieldname:'document_version',label:'Phiên bản tài liệu',fieldtype:'Data',description:'Nhập đúng phiên bản, ví dụ1.0; để trống để xem mọi phiên bản phù hợp.'});
      if(frappe.user_roles.some(r=>['AIS Service Manager','AIS Knowledge Reviewer','Administrator'].includes(r))) {
        field({fieldname:'status',label:'Trạng thái',fieldtype:'Select',options:[{value:'Published',label:'Đã công bố'},{value:'Draft',label:'Bản nháp'},{value:'Revoked',label:'Đã thu hồi'}],default:'Published'});
        field({fieldname:'effective',label:'Hiệu lực',fieldtype:'Select',options:[{value:'current',label:'Hiện hành'},{value:'expired',label:'Đã hết hạn'},{value:'future',label:'Chưa đến hạn'},{value:'all',label:'Mọi thời điểm'}],default:'current'});
      }
    } else {
      field({fieldname:'work_order_id',label:'Gói công việc',fieldtype:'Link',options:'SHD Work Order',reqd:1,default:frappe.route_options?.work_order_id || new URLSearchParams(window.location.search).get('work_order_id') || undefined});
      if(['materials','purchasing'].includes(kind))field({fieldname:'item_filter',label:'Lọc tên hoặc mã vật tư',fieldtype:'Data',description:'Lọc bảng trong công việc đã chọn.'});
      if(kind==='materials')field({fieldname:'warehouse_filter',label:'Lọc kho',fieldtype:'Data',description:'Nhập một phần tên kho trong công việc này.'});
      if(kind==='materials') field({fieldname:'needed_at',label:'Cần giữ đến (giờ site)',fieldtype:'Datetime',default:frappe.datetime.now_datetime()});
    }
    page.set_primary_action('Tải lại',()=>load());
    if(kind!=='knowledge')localAction('Chọn công việc theo tên',()=>window.shd_c_ui.pickWorkOrder(row=>controls.work_order_id.set_value(row.name)));
    localAction('Thao tác nghiệp vụ',()=>window.shd_operations.openCommand(null,load,{domain:kind,work_order_id:controls.work_order_id?.get_value(),context:selectedWorkOrder}),true);
    if(kind==='knowledge') localAction('Tạo bản nháp',()=>window.shd_operations.openMaster(load,'SHD Knowledge'));
    if(kind==='materials' && frappe.user_roles.some(r=>['AIS Warehouse Keeper','AIS Dispatcher','AIS Service Manager','Administrator'].includes(r)))
      localAction('Giữ chỗ quá hạn',()=>expired());
    async function expired() {
      const turn=++version;clearResults();notice.textContent='Đang đọc giữ chỗ quá hạn…';notice.style.color='';
      try {
        const {message}=await frappe.call({method:'smart_helpdesk.supply_queries.get_expired_reservations',type:'POST',args:{offset,limit}});
        if(turn!==version)return;
        notice.textContent='Quá hạn vẫn đang giữ hàng cho tới khi có quyết định release.';
        table(content,'Giữ chỗ quá hạn',message.data.items,[['WO','work_order'],['Vật tư','item'],['Kho','warehouse'],
          ['Còn giữ','remaining_qty'],['Hết hạn','expires_at']],expired);
        showTabs(['Giữ chỗ quá hạn']);metric('Giữ chỗ trên trang',message.data.items.length,'Quá hạn không tự tăng lượng khả dụng');paginate(message.page,expired);
      } catch(error){if(turn===version)unavailable(error);}
    }
    function unavailable(error) {
      clearResults(); notice.textContent='Không tải được dữ liệu. Kiểm quyền/kết nối rồi tải lại; kết quả cũ đã được bỏ.';
      notice.style.color='#B45309';
      if(error?.message && !error?.status) frappe.msgprint(error.message);
    }
    function paginate(paging,reload) {
      if(!paging)return;
      const bar=document.createElement('div');content.appendChild(bar);
      bar.className='shd-delivery-pagination';text('span',`Trang ${Math.floor(offset/limit)+1} `,bar);
      const previous=text('button','Trước',bar,'btn btn-default btn-sm');previous.disabled=offset===0;
      previous.onclick=()=>{offset=Math.max(0,offset-limit);reload();};
      const next=text('button','Tiếp',bar,'btn btn-default btn-sm');next.disabled=!paging.has_more;
      next.onclick=()=>{offset+=limit;reload();};
    }
    async function relatedRecords(workOrder) {
      const definitions={
        materials:[['SHD Stock Review',['name','status','reconciliation','warehouse','reviewed_by']],['SHD Material Use',['name','revision','status','item','warehouse','quantity','creation','owner','stock_entry']],['SHD Material Return',['name','revision','status','item','warehouse','target_warehouse','quantity','creation','received_by','stock_entry']]],
        purchasing:[['SHD Demand Supply',['name','status','link_kind','ordered_qty','demand','purchase_order']],['SHD Supply Allocation',['name','status','allocated_qty','demand','reservation','purchase_receipt']]],
        finance:[['SHD Estimate',['name','status','amount','currency','expires_at']]]
      }[kind] || [];
      return Promise.all(definitions.map(async([doctype,fields])=>{
        try {const response=await frappe.call({method:'frappe.client.get_list',type:'GET',args:{doctype,filters:{work_order:workOrder},fields,order_by:'creation desc',limit_page_length:51}});
          return {doctype,rows:(response.message || []).slice(0,50).map(row=>({...row,source:{doctype,name:row.name}})),more:(response.message || []).length>50};
        } catch(_){return {doctype,unavailable:true};}
      }));
    }
    async function load() {
      const turn=++version;
      const args=Object.fromEntries(Object.entries(controls).filter(([key])=>!['item_filter','warehouse_filter'].includes(key)).map(([k,c])=>[k,c.get_value()]).filter(([,v])=>v!==null&&v!==undefined&&v!==''));
      for(const link of navigation.querySelectorAll('a[data-base-route]'))link.href=link.dataset.baseRoute+(args.work_order_id&&link.dataset.workspace!=='knowledge'?'?work_order_id='+encodeURIComponent(args.work_order_id):'');
      if(kind!=='knowledge'&&!args.work_order_id){notice.textContent='Chọn gói công việc trong phạm vi của bạn.';clearResults();text('div','Chọn một gói công việc ở trên để xem dữ liệu và chứng từ liên quan.',content,'shd-delivery-empty');return;}
      clearResults();notice.textContent='Đang đọc dữ liệu…';notice.style.color='';
      try {
        if(kind==='materials') args.needed_at=neededTimestamp(args.needed_at);
        if(kind==='knowledge')Object.assign(args,{offset,limit});
        const [response,orderResponse,related,catalogResponse]=await Promise.all([
          frappe.call({method:config.method,type:'POST',args}),
          args.work_order_id?frappe.call({method:'frappe.client.get',type:'GET',args:{doctype:'SHD Work Order',name:args.work_order_id}}):Promise.resolve(null),
          args.work_order_id?relatedRecords(args.work_order_id):Promise.resolve([]),
          frappe.call('smart_helpdesk.api.catalog').catch(()=>({message:[]}))
        ]);
        if(turn!==version)return;
        root.shdCommands=catalogResponse?.message||[];
        const {message}=response;
        selectedWorkOrder=orderResponse?.message||null;
        if(selectedWorkOrder)caseContext.textContent=[selectedWorkOrder.scope,selectedWorkOrder.customer].filter(Boolean).join(' · ');
        notice.textContent=`Quan sát lúc ${window.shd_c_ui.date(message.observed_at)} · ${message.timezone}`;
        const raw=message.data;renderSummary(raw);
        for(const section of related)for(const row of section.rows||[])if(row.demand) {
          const demand=(raw.demands||[]).find(d=>d.source.name===row.demand);
          if(demand){row.item=demand.item;row.uom=demand.uom;row.warehouse=demand.warehouse;
            const po=demand.supply_breakdown?.items?.find(x=>x.purchase_order_id===row.purchase_order);
            if(po)Object.assign(row,{planned_qty:po.planned_qty,ordered_qty:po.ordered_qty,accepted_qty:po.accepted_qty,rejected_qty:po.rejected_qty,open_qty:po.open_qty});
          }
        }
        const itemQuery=(controls.item_filter?.get_value()||'').trim().toLocaleLowerCase('vi');
        const warehouseQuery=(controls.warehouse_filter?.get_value()||'').trim().toLocaleLowerCase('vi');
        const itemCodes=[...new Set([...(raw.items||[]).map(x=>x.item),...(raw.locations||[]).map(x=>x.item),...(raw.demands||[]).map(x=>x.item),...related.flatMap(x=>(x.rows||[]).map(y=>y.item))].filter(Boolean))];
        if(itemCodes.length&&['materials','purchasing'].includes(kind)) {
          const info=(await frappe.call({method:'smart_helpdesk.supply_queries.get_material_item_info',type:'POST',args:{work_order_id:args.work_order_id,items:itemCodes}})).message;
          window.shd_c_ui.primeItemReferences(itemCodes,info.items);
        }
        const itemNames=new Map(await Promise.all(itemCodes.map(async code=>[code,await window.shd_c_ui.label('Item',code)])));
        if(turn!==version)return;
        const matches=row=>(!itemQuery||!row.item||((row.item+' '+(itemNames.get(row.item)||'')).toLocaleLowerCase('vi').includes(itemQuery)))&&(!warehouseQuery||!row.warehouse||(row.warehouse+' '+(row.target_warehouse||'')).toLocaleLowerCase('vi').includes(warehouseQuery));
        const data={...raw};
        for(const row of [...(raw.items||[]),...(raw.locations||[]),...(raw.demands||[]),...related.flatMap(section=>section.rows||[])])if(row.item)row.item_name=itemNames.get(row.item)||row.item;
        if(kind==='materials'){data.items=(raw.items||[]).filter(row=>!itemQuery||matches({...row,warehouse:null}));data.locations=(raw.locations||[]).filter(matches);}
        if(kind==='purchasing')data.demands=(raw.demands||[]).filter(matches);
        if(itemQuery||warehouseQuery)notice.textContent+=' · Bảng đã lọc trong ca; tổng quan và kế hoạch vẫn tính toàn công việc. Lọc kho áp dụng vị trí và phiếu kho.';
        for(const section of related)if(section.rows){section.rows=section.rows.filter(matches);await Promise.all(section.rows.filter(row=>row.item).map(async row=>{row.uom=(await window.shd_c_ui.getDoc('Item',row.item))?.stock_uom;}));}
        const custodyRows=related.filter(s=>['SHD Material Use','SHD Material Return'].includes(s.doctype)).flatMap(s=>(s.rows||[]).filter(row=>row.stock_entry).map(row=>({row,doctype:s.doctype})));
        if(custodyRows.length){
          try{
            const access=(await frappe.call({method:'smart_helpdesk.supply_queries.get_custody_link_access_batch',type:'POST',args:{links:custodyRows.map(x=>({doctype:x.doctype,name:x.row.name}))}})).message?.data?.links||[];
            for(const {row,doctype} of custodyRows){const found=access.find(x=>x.source?.doctype===doctype&&x.source.name===row.name&&x.source.revision===row.revision&&x.stock_entry===row.stock_entry);row.stock_access_known=Boolean(found);row.can_read_stock_entry=found?.can_read_stock_entry===true;}
          }catch(_){for(const {row} of custodyRows){row.stock_access_known=false;row.can_read_stock_entry=false;}}
        }
        if(turn!==version)return;
        for(const row of data.charges||[])Object.assign(row,{currency:raw.currency});
        if(kind==='materials') {
          text('h2',!data.items.length?(itemQuery?'Không có vật tư khớp bộ lọc':'Chưa có dòng kế hoạch vật tư'):data.ready?'Đủ vật tư theo kế hoạch còn lại':'Còn thiếu vật tư',content).style.color=data.ready?'#047857':'#B45309';
          table(content,'Tồn thực, giữ chỗ và khả dụng',data.locations,[['Vật tư','item'],['Kho','warehouse'],['Đơn vị','uom'],
            ['Tồn thực','actual_qty'],['Đang giữ','held_qty'],['Khả dụng','available_qty']],load);
          table(content,'Kế hoạch và lượng còn cần',data.items.map(row=>({...row,source:row.plan_line})),[['Vật tư','item'],['Đơn vị','uom'],['Kế hoạch','planned_qty'],
            ['Đã dùng','consumed_qty'],['Còn cần','remaining_required_qty'],['Đang giữ dùng được','usable_reserved_qty'],['Thiếu','shortage_qty']],load);
          table(content,'Giữ chỗ và nơi bàn giao',data.items.flatMap(i=>i.reservations.map(r=>({...r,item:i.item,uom:i.uom}))).filter(matches),
            [['Vật tư','item'],['Kho','warehouse'],['Trạng thái','status'],['Còn giữ','remaining_qty'],['Hết hạn','expires_at']],load);
        } else if(kind==='purchasing') {
          table(content,'Nhu cầu và nguồn mua',data.demands,[['Vật tư','item'],['Trạng thái','status'],['Cần','requested_qty'],['Nhận tốt ròng','accepted_qty'],['Nhận lỗi ròng','rejected_qty'],['Đã đáp ứng','usable_allocated_qty'],['Còn thiếu','remaining_to_fulfil_qty']],load);
        } else if(kind==='finance') {
          table(content,'Khoản phí đã đối soát',data.charges,[['Chính sách','billing_policy'],['Lượng','quantity'],['Đơn giá','rate'],['Giá vốn nguồn','cost'],['Trạng thái','status'],['Hóa đơn','invoice']],load);
          const invoices=data.invoices.map(row=>({...row,document_status:['Nháp','Đã ghi sổ','Đã hủy'][row.docstatus],
            abandoned_label:row.abandoned?'Có':'Không'}));
          table(content,'Hóa đơn và công nợ',invoices,[['Trạng thái','document_status'],['Đã bỏ nháp','abandoned_label'],['Tiền tệ','currency'],['Trước thuế','net_total'],['Tổng','grand_total'],['Còn phải thu','outstanding_amount'],['Thu tiền','payment_sources']],load);
        } else {
          table(content,'Tài liệu',data.items,[['Tiêu đề','title'],['Model','model'],['Phiên bản','document_version'],['Trạng thái','status'],
            ['Hiệu lực từ','effective_from'],['Hiệu lực đến','effective_until'],['Người soạn','author'],['Người duyệt','reviewed_by'],['Nguồn','source_reference']],load);
          paginate(message.page,load);
        }
        const relatedTitles={'SHD Stock Review':'Hồ sơ duyệt kiểm kê','SHD Demand Supply':'Quyết định nguồn mua','SHD Supply Allocation':'Phân bổ nguồn','SHD Estimate':'Dự toán của công việc','SHD Material Use':'Vật tư đã xuất dùng','SHD Material Return':'Vật tư đã trả kho'};
        const relatedColumns={
          'SHD Stock Review':[['Trạng thái','status'],['Phiếu kiểm kê','reconciliation'],['Kho','warehouse'],['Người duyệt','reviewed_by']],
          'SHD Demand Supply':[['Trạng thái nguồn','status'],['Loại nguồn','link_kind'],['Dự kiến','planned_qty'],['Đã đặt','ordered_qty'],['Tốt ròng','accepted_qty'],['Lỗi ròng','rejected_qty'],['Còn cam kết','open_qty'],['Đơn mua','purchase_order']],
          'SHD Supply Allocation':[['Trạng thái','status'],['Lượng phân bổ','allocated_qty'],['Nhu cầu','demand'],['Giữ chỗ','reservation'],['Phiếu nhận','purchase_receipt']],
          'SHD Material Use':[['Vật tư','item'],['Kho xuất dùng','warehouse'],['Đã dùng','quantity'],['Lập phiếu','creation'],['Người lập','owner'],['Phiếu kho','stock_entry']],
          'SHD Material Return':[['Vật tư','item'],['Kho xuất trả','warehouse'],['Kho nhận','target_warehouse'],['Đã trả','quantity'],['Lập phiếu','creation'],['Người nhận','received_by'],['Phiếu kho','stock_entry']],
          'SHD Estimate':[['Trạng thái','status'],['Tổng dự toán','amount'],['Tiền tệ','currency'],['Hạn hiệu lực','expires_at']]
        };
        for(const section of related) {
          if(section.unavailable){const panel=text('section','',content,'shd-delivery-panel');text('h3',relatedTitles[section.doctype],panel);text('p','Chưa đọc được nhóm hồ sơ theo quyền hiện tại; không kết luận là không có dữ liệu.',panel,'shd-delivery-empty');}
          else {table(content,relatedTitles[section.doctype],section.rows,relatedColumns[section.doctype],load);if(section.more)text('p','Nhóm hồ sơ chỉ hiển thị50 bản ghi mới nhất; xem danh sách gốc để tra cứu tiếp.',content);}
        }
        if(kind==='finance'){const panel=text('section','',content,'shd-delivery-panel');panel.innerHTML=window.shd_c_reconciliation.finance(raw.comparison);}
        showTabs(config.tabs);
        await window.shd_c_ui.enhance(root);
      } catch(error){if(turn===version)unavailable(error);}
    }
    ready=true;
    wrapper.shdDeliveryShow=()=>{const wo=frappe.route_options?.work_order_id||new URLSearchParams(window.location.search).get('work_order_id');if(frappe.route_options?.work_order_id)delete frappe.route_options.work_order_id;if(kind!=='knowledge'&&wo){if(controls.work_order_id.get_value()!==wo)controls.work_order_id.set_value(wo);else load();}};
    window.shd_c_ui.mountWorklist(worklist,kind,row=>{
      if(kind==='knowledge')frappe.set_route('Form','SHD Knowledge',row.name);
      else {controls.work_order_id.set_value(row.name);const panel=worklist.querySelector('details');if(panel)panel.open=false;}
    });
    if(controls.work_order_id?.get_value()){const panel=worklist.querySelector('details');if(panel)panel.open=false;}
    load();
    wrapper.shdDeliveryShow();
  }
  window.shd_delivery={mount,neededTimestamp,accessibleWorkspaces};
})();
