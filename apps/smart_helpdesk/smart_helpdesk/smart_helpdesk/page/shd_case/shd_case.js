/* Read-only case workspace. Native read/list permissions remain authoritative. */
frappe.pages['shd-case'].on_page_load = function(wrapper) {
  const page = frappe.ui.make_app_page({parent:wrapper,title:'Tổng quan ca',single_column:true});
  const root = document.createElement('section');
  root.className='shd-case'; page.main.append(root);
  const style=document.createElement('style');
  style.textContent=`.shd-case{color:var(--text-color);padding:20px 0;max-width:1400px;margin:auto}
    .shd-case .case-hero{background:var(--card-bg);border:1px solid var(--border-color);border-radius:16px;padding:26px;margin-bottom:20px}
    .shd-case .case-eyebrow{color:var(--text-muted);font-size:12px;letter-spacing:.08em;text-transform:uppercase}
    .shd-case h2{font-size:25px;line-height:1.4;margin:10px 0}.shd-case h3{font-size:17px;margin:0}
    .shd-case .case-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:18px;margin:22px 0}
    .shd-case .case-key{font-size:12px;color:var(--text-muted);margin-bottom:5px}
    .shd-case .case-value{font-weight:600;overflow-wrap:anywhere}.shd-case .case-status{display:inline-block;padding:5px 12px;background:var(--control-bg);border-radius:20px;font-weight:600}
    .shd-case .case-panel{padding:22px;background:var(--card-bg);border:1px solid var(--border-color);border-radius:16px;margin:16px 0}
    .shd-case .case-panel-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:16px}
    .shd-case .case-table{overflow-x:auto}.shd-case table{width:100%;min-width:650px;margin:0}
    .shd-case th{font-size:12px;color:var(--text-muted);font-weight:500;background:var(--control-bg)}
    .shd-case th,.shd-case td{padding:12px;border-bottom:1px solid var(--border-color);vertical-align:top}
    .shd-case .case-empty{padding:20px;background:var(--control-bg);border-radius:12px;color:var(--text-muted)}
    .shd-case .case-note{font-size:13px;color:var(--text-muted)}
    @media(max-width:600px){.shd-case{padding:10px 0}.shd-case .case-hero,.shd-case .case-panel{padding:16px}.shd-case h2{font-size:21px}}
  `;
  root.append(style);
  const content=document.createElement('div');root.append(content);
  let version=0;
  const text=(parent,tag,value,className='')=>{
    const node=document.createElement(tag);node.textContent=value??'Chưa có';node.className=className;parent.append(node);return node;
  };
  const statusLabels={'Customer accepted':'Khách đã nghiệm thu','Technically complete':'Đã hoàn tất kỹ thuật',
    'In progress':'Đang thực hiện','Scheduled':'Đã lên lịch','Open':'Đang mở','Completed':'Đã hoàn tất',
    'Incomplete':'Chưa hoàn tất','Held':'Đang giữ','Partially consumed':'Đã dùng một phần','Consumed':'Đã dùng hết',
    'Released':'Đã giải phóng','Fulfilled':'Đã cung ứng đủ','Partially fulfilled':'Đã cung ứng một phần',
    'Closed short':'Đã đóng phần thiếu','Ordered':'Đã đặt mua','Draft':'Nháp','Cancelled':'Đã hủy','Planned':'Đã lập kế hoạch'};
  const status=value=>statusLabels[value]||value||'Chưa có';
  const button=(parent,label,action)=>{const b=text(parent,'button',label,'btn btn-default btn-sm');b.type='button';b.onclick=action;return b;};
  const source=(parent,type,name,label)=>button(parent,label||'Mở hồ sơ',()=>frappe.set_route('Form',type,name));
  const list=(type,workOrder,fields)=>frappe.call('frappe.client.get_list',{
    doctype:type,filters:{work_order:workOrder},fields:['name','status',...fields],
    order_by:'modified desc',limit_page_length:21
  });
  const selected=page.add_field({fieldname:'work_order_id',label:'Chọn gói công việc',fieldtype:'Link',options:'SHD Work Order',change:()=>load()});
  page.set_primary_action('Cập nhật',()=>load());
  async function load() {
    const turn=++version;
    const name=selected.get_value();content.replaceChildren();
    if(!name){text(content,'div','Chọn gói công việc để xem tiến độ, vật tư và các hồ sơ liên quan.','case-empty');return;}
    text(content,'p','Đang đọc ca trong phạm vi được giao…','case-note');
    let doc;
    try {const response=await frappe.call('frappe.client.get',{doctype:'SHD Work Order',name});doc=response.message;}
    catch(error){if(turn===version){content.replaceChildren();text(content,'div','Không mở được ca này. Kiểm tra mã ca và quyền được giao rồi thử lại.','case-empty');}return;}
    if(turn!==version)return;
    content.replaceChildren();
    const hero=text(content,'div','','case-hero');
    text(hero,'div','Hồ sơ dịch vụ · '+doc.name,'case-eyebrow');
    text(hero,'h2',doc.scope||'Gói công việc');
    text(hero,'span',status(doc.status),'case-status');
    const grid=text(hero,'div','','case-grid');
    for(const [label,value] of [['Khách hàng',doc.customer],['Địa điểm',doc.site],['Kỹ thuật viên',doc.technician],['Lịch bắt đầu',doc.scheduled_start?frappe.datetime.str_to_user(doc.scheduled_start):null]]){
      const cell=text(grid,'div','');text(cell,'div',label,'case-key');text(cell,'div',value||'Chưa có','case-value');
    }
    source(hero,'SHD Work Order',doc.name,'Mở gói công việc gốc');
    text(hero,'p','Chọn hồ sơ bên dưới để xem chi tiết và thực hiện nghiệp vụ theo quyền được giao.','case-note');
    const sections=[
      {title:'Lượt tác nghiệp',type:'SHD Visit',help:'Theo dõi các lần tới hiện trường và kết quả từng lượt.',fields:['started_at','ended_at','outcome'],columns:[['Trạng thái',r=>status(r.status)],['Bắt đầu',r=>r.started_at?frappe.datetime.str_to_user(r.started_at):'Chưa bắt đầu'],['Kết quả',r=>r.outcome]]},
      {title:'Vật tư giữ chỗ',type:'SHD Reservation',help:'Lượng còn giữ trên từng phiếu, không đồng nghĩa với tổng tồn khả dụng.',fields:['item','warehouse','remaining_qty','expires_at'],columns:[['Vật tư',r=>r.item],['Kho giữ',r=>r.warehouse],['Còn giữ',r=>r.remaining_qty],['Trạng thái',r=>status(r.status)]]},
      {title:'Nhu cầu mua hàng',type:'SHD Demand',help:'Mở nhu cầu để xem đơn mua, nhận hàng và các quyết định cung ứng.',fields:['item','quantity','eta'],columns:[['Vật tư',r=>r.item],['Lượng yêu cầu',r=>r.quantity],['Trạng thái',r=>status(r.status)],['Dự kiến có hàng',r=>r.eta]]}
    ];
    const panels=sections.map(section=>{const panel=text(content,'section','','case-panel');text(panel,'h3',section.title);text(panel,'p',section.help,'case-note');const body=text(panel,'div','Đang đọc hồ sơ liên quan…','case-empty');return body;});
    const responses=await Promise.allSettled(sections.map(s=>list(s.type,doc.name,s.fields)));
    if(turn!==version)return;
    responses.forEach((result,index)=>{
      const area=panels[index],s=sections[index];area.replaceChildren();area.className='';
      if(result.status!=='fulfilled'){text(area,'p','Chưa đọc được nhóm hồ sơ này với quyền hiện tại.','case-empty');return;}
      const rows=result.value.message||[];
      if(!rows.length){text(area,'p','Không có hồ sơ hiển thị trong phạm vi được cấp.','case-empty');return;}
      const scroll=text(area,'div','','case-table'),table=text(scroll,'table',''),head=text(table,'thead',''),hr=text(head,'tr','');
      [...s.columns.map(c=>c[0]),'Hồ sơ nguồn'].forEach(label=>text(hr,'th',label));
      const body=text(table,'tbody','');
      rows.slice(0,20).forEach(row=>{const tr=text(body,'tr','');s.columns.forEach(([,read])=>text(tr,'td',read(row)??'Chưa có'));const td=text(tr,'td','');source(td,s.type,row.name,'Mở '+row.name);});
      if(rows.length>20){text(area,'p','Đang hiển thị 20 hồ sơ mới cập nhật; mở danh sách để xem tiếp.','case-note');button(area,'Xem danh sách',()=>frappe.set_route('List',s.type,{work_order:doc.name}));}
    });
    text(content,'p','Lần đọc gần nhất: '+frappe.datetime.now_datetime()+'. Bấm Cập nhật để lấy trạng thái mới.','case-note');
  }
  wrapper.shdCaseShow=()=>{
    const requested=new URLSearchParams(window.location.search).get('work_order_id');
    if(requested && requested!==selected.get_value())selected.set_value(requested);
    else load();
  };
  wrapper.shdCaseShow();
};
frappe.pages['shd-case'].on_page_show=function(wrapper){if(wrapper.shdCaseShow)wrapper.shdCaseShow();};
