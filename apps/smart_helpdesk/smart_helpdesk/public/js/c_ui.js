/* Presentation helpers for C only. Native read permissions and business commands remain authoritative. */
(() => {
  if(window.shd_c_ui)return;
  const escape=v=>frappe.utils.escape_html(String(v??''));
  const number=v=>v==null||v===''||!Number.isFinite(Number(v))?'Chưa xác định':Number(v).toLocaleString('vi-VN',{maximumFractionDigits:6});
  const quantity=(v,uom)=>number(v)+(v!=null&&uom?' '+uom:'');
  const money=(v,currency)=>number(v)+(v!=null?' '+(currency||'(chưa rõ tiền tệ)'):'');
  function date(value) {
    if(!value)return 'Chưa ghi nhận';
    const raw=String(value),match=raw.match(/^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2})(?::\d{2}(?:\.\d+)?)?)?$/);
    if(match)return `${match[3]}/${match[2]}/${match[1]}${match[4]?' '+match[4]+':'+match[5]:''}`;
    if(/^\d{4}-\d{2}-\d{2}T.*(?:Z|[+-]\d{2}:\d{2})$/.test(raw)) {
      const parsed=new Date(raw);if(!Number.isNaN(parsed.getTime())){const parts=Object.fromEntries(new Intl.DateTimeFormat('vi-VN',{timeZone:frappe.boot?.time_zone?.system||'Asia/Ho_Chi_Minh',day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(parsed).map(p=>[p.type,p.value]));return parts.day+'/'+parts.month+'/'+parts.year+' '+parts.hour+':'+parts.minute;}
    }
    return raw;
  }
  const cache=new Map();
  function primeItemReferences(codes, rows) {
    const items=new Map(rows.map(row=>[row.name,{name:row.name,item_name:row.item_name,stock_uom:row.stock_uom}]));
    for(const code of codes)cache.set('Item\n'+code,Promise.resolve(items.get(code)||null));
  }
  async function getDoc(doctype,name) {
    if(!name||doctype==='User')return null;
    const key=doctype+'\n'+name;
    if(!cache.has(key))cache.set(key,frappe.call({method:'frappe.client.get',type:'GET',args:{doctype,name},error:()=>{}}).then(r=>r.message||null).catch(()=>null));
    return cache.get(key);
  }
  const fields={Item:'item_name','SHD Work Order':'scope','SHD Site':'title',User:'full_name',File:'file_name'};
  async function label(doctype,name) {
    if(!fields[doctype]||!name)return name;
    if(doctype==='User')return name===frappe.session?.user?(frappe.session.user_fullname||frappe.boot?.user?.full_name||name):name;
    const doc=await getDoc(doctype,name);return doc?.[fields[doctype]]||name;
  }
  const routeTypes={item:'Item','shd-work-order':'SHD Work Order','shd-site':'SHD Site',user:'User',file:'File'};
  async function enhance(container) {
    const root=container?.jquery?container[0]:container;if(!root)return;
    root.querySelectorAll('.shd-c-table').forEach(el=>{el.setAttribute('tabindex','0');el.setAttribute('role','region');el.setAttribute('aria-label',(el.closest('section')?.querySelector('h3')?.textContent||'Bảng đối chiếu nghiệp vụ')+'; có thể cuộn ngang');});
    root.querySelectorAll('table th').forEach(el=>el.setAttribute('scope','col'));
    root.querySelectorAll('table').forEach(el=>{if(!el.getAttribute('aria-label'))el.setAttribute('aria-label',el.closest('section')?.querySelector('h3')?.textContent||'Bảng đối chiếu nghiệp vụ');});
    // Only format display text in C panels, never form inputs, technical source or SOP content.
    const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);const texts=[];
    while(walker.nextNode())texts.push(walker.currentNode);
    for(const node of texts) {
      if(node.parentElement?.closest('pre,code,input,textarea,.shd-sop-content,.shd-c-content'))continue;
      node.textContent=node.textContent.replace(/\b\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?)?\b/g,date);
    }
    await Promise.all(Array.from(root.querySelectorAll('a[href]')).map(async a=>{
      if(a.dataset.shdNoLabel==='1')return;
      const match=a.getAttribute('href')?.match(/^\/desk\/([^/]+)\/([^/?#]+)$/);if(!match)return;
      const type=routeTypes[match[1]],name=decodeURIComponent(match[2]);if(!type||a.textContent.trim()!==name)return;
      if(type==='User') {
        const actor=document.createElement('span');actor.textContent='Tài khoản: '+await label(type,name);a.replaceWith(actor);return;
      }
      const title=await label(type,name);if(!a.isConnected||title===name)return;
      a.textContent=title;a.title=name;a.setAttribute("aria-label",title+" · mã "+name);
      const small=document.createElement('small');small.className='shd-c-reference';small.textContent=name;if(type==='File'&&(await getDoc(type,name))?.is_private)small.textContent+=' · Tệp riêng tư';a.after(small);
    }));
    root.setAttribute('aria-busy','false');
    let status=root.querySelector('.shd-c-loaded-status');if(!status){status=document.createElement('p');status.className='shd-c-loaded-status sr-only';status.setAttribute('role','status');status.setAttribute('aria-live','polite');root.appendChild(status);}status.textContent='Đã tải thông tin theo quyền hiện tại.';
  }
  function safeContent(value) {
    const source=document.createElement('template'),target=document.createElement('div');source.innerHTML=String(value||'');
    const allowed=new Set(['P','DIV','SPAN','H1','H2','H3','H4','H5','H6','UL','OL','LI','TABLE','THEAD','TBODY','TFOOT','TR','TH','TD','CAPTION','STRONG','B','EM','I','U','S','BR','HR','PRE','CODE','BLOCKQUOTE','SUB','SUP','A']);
    const drop=new Set(['SCRIPT','STYLE','IFRAME','OBJECT','EMBED','FORM','INPUT','BUTTON','TEXTAREA','SELECT','SVG','MATH','LINK','META','BASE']);
    function copy(node,parent,depth=0) {
      if(depth>40)return;
      if(node.nodeType===Node.TEXT_NODE){parent.appendChild(document.createTextNode(node.textContent));return;}
      if(node.nodeType!==Node.ELEMENT_NODE||drop.has(node.tagName))return;
      if(node.tagName==='IMG'){const alt=node.getAttribute('alt');if(alt)parent.appendChild(document.createTextNode('[Hình: '+alt+']'));return;}
      if(!allowed.has(node.tagName)){Array.from(node.childNodes).forEach(n=>copy(n,parent,depth+1));return;}
      const el=document.createElement(node.tagName.toLowerCase());
      if(node.tagName==='A') {
        const href=(node.getAttribute('href')||'').trim();
        let safe=/^https?:\/\//i.test(href);
        if(href.startsWith('/desk/')){try{safe=new URL(href,window.location.origin).pathname.startsWith('/desk/');}catch(_){safe=false;}}
        if(safe){el.setAttribute('href',href);el.setAttribute('rel','noopener noreferrer');}
      }
      if(['TH','TD'].includes(node.tagName))for(const attr of ['colspan','rowspan']){const v=Number(node.getAttribute(attr));if(Number.isInteger(v)&&v>0&&v<=50)el.setAttribute(attr,String(v));}
      if(node.tagName==='TH')el.setAttribute('scope',node.getAttribute('scope')==='row'?'row':'col');
      parent.appendChild(el);Array.from(node.childNodes).forEach(n=>copy(n,el,depth+1));
    }
    Array.from(source.content.childNodes).forEach(n=>copy(n,target));return target.innerHTML;
  }
  function facts(value,depth=0) {
    if(depth>4)return '<span>Xem trường gốc để đọc phần lồng sâu hơn.</span>';
    if(value==null)return 'Chưa ghi nhận';
    if(typeof value!=='object')return escape(value);
    const labels={label:'Thông tin',title:'Tiêu đề',steps:'Các bước',item:'Vật tư',quantity:'Số lượng',unit:'Đơn vị',uom:'Đơn vị',value:'Giá trị',reason:'Lý do',source:'Nguồn',note:'Ghi chú',model:'Model',limits:'Giới hạn',warning:'Chú ý',warnings:'Chú ý'};
    const entries=Array.isArray(value)?value.map((v,i)=>[String(i+1),v]):Object.entries(value);
    return '<dl class="shd-c-facts">'+entries.slice(0,100).map(([k,v])=>'<div><dt>'+escape(labels[k]||k)+'</dt><dd>'+facts(v,depth+1)+'</dd></div>').join('')+'</dl>'+(entries.length>100?'<p>Chỉ hiện100 mục; xem trường gốc.</p>':'');
  }
  function pickWorkOrder(onPick) {
    let version=0,offset=0;
    const dialog=new frappe.ui.Dialog({title:'Chọn công việc theo tên',size:'large',fields:[{fieldname:'query',fieldtype:'Data',label:'Tìm tên công việc, khách hàng hoặc mã',description:'Chỉ tìm các công việc bạn được phép đọc.'},{fieldname:'matches',fieldtype:'HTML'}],primary_action_label:'Tìm công việc',primary_action:()=>{offset=0;load();},secondary_action_label:'Đóng',secondary_action:()=>dialog.hide()});
    async function load() {
      const turn=++version,holder=dialog.get_field('matches').$wrapper[0];holder.replaceChildren();
      const status=document.createElement('p');status.setAttribute('role','status');status.textContent='Đang tìm công việc…';holder.appendChild(status);
      const query=(dialog.get_value('query')||'').trim();
      try {
        const {message:rows}=await frappe.call({method:'frappe.client.get_list',type:'GET',args:{doctype:'SHD Work Order',fields:['name','scope','customer','status'],or_filters:query?[['scope','like','%'+query+'%'],['customer','like','%'+query+'%'],['name','like','%'+query+'%']]:undefined,order_by:'modified desc',limit_start:offset,limit_page_length:11}});
        if(turn!==version)return;status.textContent=rows.length?'Chọn đúng tên công việc và khách hàng.':'Không có công việc phù hợp trong quyền hiện tại.';
        for(const row of rows.slice(0,10)) {
          const b=document.createElement('button');b.type='button';b.className='btn btn-default shd-c-work-order-choice';b.textContent=(row.scope||row.name)+' · '+(row.customer||'Chưa ghi khách')+' · '+window.shd_operations.statusLabel(row.status);b.title=row.name;b.onclick=()=>{dialog.hide();onPick(row);};holder.appendChild(b);
        }
        const paging=document.createElement('div');paging.className='shd-delivery-pagination';holder.appendChild(paging);
        for(const [title,disabled,delta] of [['Trước',offset===0,-10],['Tiếp',rows.length<=10,10]]){const b=document.createElement('button');b.type='button';b.className='btn btn-default';b.textContent=title;b.disabled=disabled;b.onclick=()=>{offset=Math.max(0,offset+delta);load();};paging.appendChild(b);}
      }catch(_){if(turn===version)status.textContent='Không đọc được danh sách. Kiểm quyền rồi thử lại; không kết luận là không có công việc.';}
    }
    dialog.get_field("query").$input?.attr("aria-label","Tìm tên công việc, khách hàng hoặc mã");
    dialog.show();load();return dialog;
  }
  function mountWorklist(parent,domain,onPick) {
    const section=document.createElement('details');section.className='shd-c-worklist shd-delivery-panel';section.open=true;parent.appendChild(section);
    const title=document.createElement('summary');title.textContent=domain==='knowledge'?'Tài liệu cần xem xét và tra cứu':'Công việc cần chú ý và tra cứu';section.appendChild(title);
    const help=document.createElement('p');help.textContent='Danh sách theo quyền hiện tại, 20 hồ sơ mỗi trang. Gợi ý giúp mở đúng nguồn; điều kiện thao tác được kiểm lại trong hồ sơ. Không phải tổng số việc tồn đọng.';section.appendChild(help);
    const bar=document.createElement('div');bar.className='shd-delivery-actions';section.appendChild(bar);
    const search=document.createElement('input');search.type='search';search.className='form-control';search.placeholder=domain==='knowledge'?'Tìm tên tài liệu':'Tìm tên công việc, khách hàng hoặc mã';search.setAttribute('aria-label',search.placeholder);search.maxLength=200;bar.appendChild(search);
    const status=document.createElement('p');status.setAttribute('role','status');status.setAttribute('aria-live','polite');section.appendChild(status);
    const body=document.createElement('div');section.appendChild(body);
    let offset=0,turn=0;
    const button=(label,action,disabled=false)=>{const b=document.createElement('button');b.type='button';b.className='btn btn-default';b.textContent=label;b.disabled=disabled;b.onclick=action;return b;};
    bar.appendChild(button('Tìm / tải lại danh sách',()=>{offset=0;load();}));
    search.addEventListener('keydown',event=>{if(event.key==='Enter'){event.preventDefault();offset=0;load();}});
    async function load() {
      const id=++turn;body.replaceChildren();status.textContent='Đang đọc danh sách trong quyền của bạn…';
      try {
        const response=(await frappe.call({method:'smart_helpdesk.workbench_queries.get_worklist',type:'POST',args:{domain,query:search.value.trim(),offset}})).message;
        if(id!==turn)return;
        if(!response?.data||!Array.isArray(response.data.items)||!response.page)throw Error('Invalid worklist');
        const rows=response.data.items;
        status.textContent=rows.length?'Chọn “Mở ca” hoặc “Mở tài liệu” để xem và xử lý.':'Không có hồ sơ khớp bộ lọc trong trang và quyền hiện tại.';
        const region=document.createElement('div');region.className='shd-c-table';region.tabIndex=0;region.setAttribute('role','region');region.setAttribute('aria-label','Danh sách việc và bước cần xem; có thể cuộn ngang');body.appendChild(region);
        const table=document.createElement('table');table.className='table';region.appendChild(table);
        const head=document.createElement('thead');table.appendChild(head);const tr=document.createElement('tr');head.appendChild(tr);
        for(const label of ['Công việc / tài liệu','Khách hàng','Trạng thái','Cần chú ý','Mở hồ sơ']){const th=document.createElement('th');th.scope='col';th.textContent=label;tr.appendChild(th);}
        const tbody=document.createElement('tbody');table.appendChild(tbody);
        for(const row of rows){const line=document.createElement('tr');tbody.appendChild(line);
          for(const value of [row.title||row.name,row.customer||'Chưa ghi khách',window.shd_operations.statusLabel(row.status),row.task]){const td=document.createElement('td');td.textContent=value;line.appendChild(td);}
          const name=document.createElement('small');name.textContent=row.name;name.className='shd-c-reference';line.firstChild.appendChild(name);
          const td=document.createElement('td');line.appendChild(td);const open=button(domain==='knowledge'?'Mở tài liệu':'Mở ca',()=>onPick(row));open.setAttribute('aria-label',(domain==='knowledge'?'Mở tài liệu: ':'Mở ca: ')+(row.title||row.name));td.appendChild(open);
        }
        const paging=document.createElement('div');paging.className='shd-delivery-pagination';body.appendChild(paging);
        const page=document.createElement('span');page.textContent='Trang '+(Math.floor(offset/20)+1);paging.appendChild(page);
        paging.appendChild(button('Trước',()=>{offset=Math.max(0,offset-20);load();},offset===0));
        paging.appendChild(button('Tiếp',()=>{offset+=20;load();},!response.page.has_more));
      }catch(_){if(id===turn){body.replaceChildren();status.textContent='Không đọc được danh sách theo quyền hiện tại. Bạn vẫn có thể chọn hồ sơ bên dưới; không kết luận là không có việc.';}}
    }
    load();return {refresh:load};
  }
  window.shd_c_ui={escape,number,quantity,money,date,getDoc,label,enhance,safeContent,facts,pickWorkOrder,mountWorklist,primeItemReferences};
})();
