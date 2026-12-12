/* Remaining C record views. All reads go through current-user permissions. */
(() => {
  if(window.shd_c_records)return;
  const specs={
    'SHD Stock Review':{title:'Hồ sơ duyệt kiểm kê',module:'M05',route:'shd-materials',note:'Kiểm kê đối chiếu lượng đếm với sổ kho. Chỉ chứng từ kho đã ghi sổ mới điều chỉnh tồn; hồ sơ duyệt lưu người quyết định và bằng chứng.'},
    'SHD Demand Supply':{title:'Quyết định nguồn mua',module:'M06',route:'shd-purchasing',note:'Nguồn chính, mua bù và thay thế cùng phục vụ một nhu cầu. Đơn đã duyệt chưa có nghĩa nhu cầu đã nhận đủ hàng tốt.'},
    'SHD Knowledge':{title:'Tri thức kỹ thuật',module:'M09',route:'shd-knowledge-catalog',note:'Đọc đúng model, phiên bản, phạm vi và thời hạn. Bản nháp hoặc đã thu hồi được giữ để người có quyền truy vết, không dùng như hướng dẫn đang được công bố.'},
    'SHD Material Plan Line':{title:'Kế hoạch vật tư',module:'M05',route:'shd-materials',note:'Kế hoạch xác định lượng cần dùng cho công việc. Giữ chỗ, xuất dùng và trả phần thừa là các bước riêng có nguồn đối chiếu.'},
    'SHD Supply Allocation':{title:'Phân bổ nguồn vật tư',module:'M06',route:'shd-purchasing',note:'Phân bổ gắn một lượng nguồn cụ thể với nhu cầu. Đây không phải phiếu chuyển kho hoặc bằng chứng toàn nhu cầu đã đủ hàng.'}
  };
  const states={Resolved:'Đã giải quyết',Pending:'Chờ duyệt kiểm kê',Ordered:'Đã đặt mua',Closed:'Đã đóng nguồn',Draft:'Bản nháp',Published:'Đã công bố',Revoked:'Đã thu hồi',Active:'Đang áp dụng',Allocated:'Đã phân bổ',Prepared:'Đã chuẩn bị'};
  const e=v=>frappe.utils.escape_html(String(v ?? ''));
  const n=v=>v==null?'Chưa xác định':Number(v).toLocaleString('vi-VN',{maximumFractionDigits:6});
  const parse=v=>{try{return typeof v==='string'?JSON.parse(v):v;}catch(_){return null;}};
  const link=(dt,name,label)=>name?`<a href="/desk/${frappe.router.slug(dt)}/${encodeURIComponent(name)}">${e(label || name)}</a>`:'—';
  const field=(label,value)=>`<div class="shd-c-field"><dt>${e(label)}</dt><dd>${value || '—'}</dd></div>`;
  const card=(title,html)=>`<section class="shd-c-card"><h3>${e(title)}</h3>${html}</section>`;
  const metric=(label,value)=>`<div class="shd-c-metric">${e(label)}<strong>${e(value)}</strong></div>`;
  const table=(headers,rows)=>`<div class="shd-c-table"><table><thead><tr>${headers.map(h=>`<th>${e(h)}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`;
  const warning=text=>`<p class="shd-c-note">${e(text)}</p>`;
  function knowledgeFamilyFilters(doc) {
    if(!doc.company||!doc.model||!String(doc.source_reference||'').trim())return null;
    return {company:doc.company,customer:doc.customer||['is','not set'],site:doc.site||['is','not set'],model:doc.model,source_reference:doc.source_reference};
  }
  async function get(doctype,name){if(!name)return null;try{return(await frappe.call({method:'frappe.client.get',type:'GET',args:{doctype,name}})).message;}catch(_){return null;}}
  async function list(doctype,filters,fields,order_by='creation desc'){
    try{return {rows:(await frappe.call({method:'frappe.client.get_list',type:'GET',args:{doctype,filters,fields,order_by,limit_page_length:51}})).message || [],ok:true};}
    catch(_){return {rows:[],ok:false};}
  }
  const bounded=(result,render)=>!result.ok?warning('Chưa đọc được danh sách trong phiên hiện tại; không kết luận là không có dữ liệu.'):result.rows.length?render(result.rows.slice(0,50))+(result.rows.length>50?warning('Chỉ hiển thị50 bản ghi đầu; xem danh sách gốc để tra cứu tiếp.'):''):'<p>Không có bản ghi hiển thị trong phạm vi và bộ lọc hiện tại.</p>';
  function styles(){
    if(document.getElementById('shd-c-record-styles'))return;
    const style=document.createElement('style');style.id='shd-c-record-styles';style.textContent=`
      .shd-c-record{font-family:Inter,sans-serif;color:#0f172a;line-height:1.65;margin-bottom:24px}
      .shd-c-hero,.shd-c-card{padding:22px;border:1px solid #e2e8f0;border-radius:12px;background:#fff;margin-bottom:16px}.shd-c-hero{background:linear-gradient(120deg,#eff6ff,#fff);border-top:3px solid #1d4ed8}
      .shd-c-record h2{font-size:23px;margin:8px 0}.shd-c-record h3{font-size:16px;margin:0 0 12px}.shd-c-record a{color:#1d4ed8}.shd-c-muted,.shd-c-field dt{font-size:12px;color:#64748b}
      .shd-c-field{padding:9px 0;overflow-wrap:anywhere}.shd-c-field dt{font-weight:500}.shd-c-field dd{margin:3px 0 0}.shd-c-status{display:inline-block;border-radius:30px;background:#dbeafe;color:#1e40af;padding:5px 12px;font-weight:600}
      .shd-c-grid,.shd-c-metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.shd-c-metrics{margin-top:16px}.shd-c-metric{padding:15px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px}.shd-c-metric strong{display:block;font-size:27px;color:#1d4ed8;overflow-wrap:anywhere}
      .shd-c-links{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0}.shd-c-links a,.shd-c-toggle{padding:7px 12px;border:1px solid #cbd5e1;border-radius:8px;background:white;font-size:13px}.shd-c-note{background:#fff7ed;color:#92400e;padding:12px;border-radius:8px}
      .shd-c-table{overflow:auto}.shd-c-table table{width:100%;border-collapse:collapse}.shd-c-table th,.shd-c-table td{padding:12px;border-bottom:1px solid #e2e8f0;text-align:left;vertical-align:top}.shd-c-table th{background:#f8fafc}.shd-c-content{white-space:pre-wrap;overflow-wrap:anywhere}.shd-c-record p{margin:8px 0}
      @media(max-width:700px){.shd-c-grid,.shd-c-metrics{grid-template-columns:1fr}.shd-c-hero,.shd-c-card{padding:16px}}
    `;document.head.appendChild(style);
  }
  async function render(frm){
    const spec=specs[frm.doctype];if(!spec)return;
    styles();const d=frm.doc,token={};frm.shdCRecordToken=token;
    frm.page.main.find('.shd-record-summary,.shd-c-record').remove();frm.layout.wrapper.show();
    const panel=$('<section class="shd-c-record" aria-label="Chi tiết hồ sơ phần C"></section>').prependTo(frm.page.main);panel.attr({'role':'status','aria-live':'polite','aria-busy':'true'}).text('Đang đọc hồ sơ và nguồn liên quan…');
    const [wo,site,item]=await Promise.all([get('SHD Work Order',d.work_order || d.lesson_work_order),get('SHD Site',d.site),get('Item',d.item)]);
    const details=parse(d.details) || {};let content='',metrics='';
    const q=value=>window.shd_c_ui.quantity(value,item?.stock_uom);
    const context=card('Ngữ cảnh và phạm vi',`<dl>${field('Công ty',e(d.company))}${field('Khách hàng',e(d.customer))}${field('Địa điểm',link('SHD Site',d.site,site?.title || d.site))}${d.work_order?field('Gói công việc',link('SHD Work Order',d.work_order,wo?.scope || d.work_order)):''}${d.item?field('Vật tư',link('Item',d.item,item?.item_name || d.item)):''}${d.warehouse?field('Kho',link('Warehouse',d.warehouse)):''}</dl>`);
    if(frm.doctype==='SHD Stock Review'){
      const count=await get('Stock Reconciliation',d.reconciliation),refs=parse(d.evidence_refs);
      let audit=null;try{const dto=(await frappe.call({method:'smart_helpdesk.stock_queries.get_stock_count_context',type:'POST',args:{review:d.name}})).message?.data;if(dto?.review_source?.name===d.name&&dto.review_source.revision===d.revision&&dto.reconciliation===d.reconciliation)audit=dto;}catch(_){}
      metrics=metric('Trạng thái hồ sơ',states[d.status] || d.status)+metric('Phiếu kiểm kê',d.reconciliation || 'Chưa có');
      content=`<div class="shd-c-grid">${context}${card('Đối chiếu và quyết định',`<dl>${field('Phiếu kiểm kê native',link('Stock Reconciliation',d.reconciliation))}${field('Trạng thái chứng từ kho',e(count?['Nháp','Đã ghi sổ','Đã hủy'][count.docstatus]:'Chưa đọc được'))}${field('Mốc chốt đếm (giờ site)',e(d.cut_off))}${field('Lý do hiện tại (gửi / đếm lại)',e(d.reason))}${field('Người duyệt',e(d.reviewed_by || 'Chưa ghi nhận'))}${field('Lý do quyết định',e(details.approval_reason))}${field('Ghi nhận đếm lại',e(audit?(audit.recounted_by||'Chưa ghi nhận đếm lại'):(details.recounted_by||'Chưa đọc được nhật ký đếm lại')))}</dl>`)}</div>`;
      content+=card('Số theo phiếu và lượng đếm',count?table(['Vật tư','Kho','Đơn vị','Theo sổ tại phiếu','Đếm thực tế','Chênh lệch tại phiếu'],(count.items || []).map(r=>`<tr><td>${link('Item',r.item_code)}</td><td>${link('Warehouse',r.warehouse)}</td><td>${e(r.stock_uom||'Chưa xác định')}</td><td>${e(n(r.current_qty))}</td><td>${e(n(r.qty))}</td><td>${e(n(r.quantity_difference))}</td></tr>`))+`<p class="shd-c-muted">Đây là số lưu tại chứng từ kiểm kê, không phải tồn kho hiện tại. Chênh lệch chỉ được ghi nhận theo chứng từ native đã duyệt.</p>`:warning('Chưa đọc được phiếu kiểm kê theo quyền hiện tại; không hiển thị số đếm giả.'));
      content+=card('Bằng chứng đã đính kèm',Array.isArray(refs)?`<div class="shd-c-links">${refs.map(name=>link('File',name)).join('') || 'Chưa có tệp hiển thị.'}</div><p class="shd-c-muted">Mở hồ sơ tệp theo quyền hiện tại; không tự tải hoặc công khai tệp riêng tư.</p>`:warning('Chưa đọc được danh sách bằng chứng.'));
      const eventLabels={Created:'Gửi kiểm kê để duyệt',StockCountRecounted:'Ghi kết quả đếm lại',StockCountApproved:'Duyệt kiểm kê và ghi sổ'};
      content+=card('Nhật ký quyết định kiểm kê',audit?`<ol>${audit.history.items.map(ev=>`<li><strong>${e(eventLabels[ev.event_type]||ev.event_type)}</strong><p>${e(window.shd_c_ui.date(ev.occurred_at))} · Tài khoản: ${e(ev.actor)}</p><p>${e(ev.reason||'Chưa ghi nhận lý do')}</p></li>`).join('')}</ol>${audit.history.has_more?warning('Nhật ký có phần chưa hiển thị; không suy đây là toàn bộ lịch sử.'):''}<p class="shd-c-muted">Nhật ký của đúng hồ sơ và phiếu kiểm kê; không suy số đếm từng lần từ mã nội dung.</p>`:warning('Chưa đọc được nhật ký theo quyền hiện tại; không kết luận chưa từng đếm lại.'));
      if(d.status==='Pending')content+=warning('Kiểm kê đang chờ xử lý. Hệ thống kiểm server việc cấp/giữ vật tư và các cam kết hiện có; không chỉnh tồn trực tiếp từ trang này.');
    }else if(frm.doctype==='SHD Demand Supply'){
      const kind={Primary:'Nguồn mua chính',Supplement:'Mua bù',Replacement:'Thay thế'}[d.link_kind] || d.link_kind;
      metrics=metric('Loại nguồn',kind)+metric('Lượng đặt theo hồ sơ nguồn',q(d.ordered_qty));
      content=`<div class="shd-c-grid">${context}${card('Chuỗi đề nghị và duyệt mua',`<dl>${field('Nhu cầu gốc',link('SHD Demand',d.demand))}${field('Đề nghị mua',link('Material Request',d.material_request))}${field('Đơn mua',link('Purchase Order',d.purchase_order))}${field('Người chuẩn bị',e(d.prepared_by))}${field('Người duyệt',e(d.approved_by || 'Chưa ghi nhận'))}${field('Lý do chuẩn bị',e(details.reason))}${field('Lý do duyệt',e(details.approval_reason))}${field('Người đóng nguồn',e(details.closed_by))}${field('Lý do đóng nguồn',e(details.closure_reason))}</dl>`)}</div>${card('Ý nghĩa lượng và trạng thái','<p>Lượng trên hồ sơ nguồn không thay số nhận tốt, nhận lỗi hoặc phần còn thiếu của nhu cầu. Xem nhu cầu gốc để đối chiếu tổng các nguồn.</p>'+warning('Duyệt mua gắn với nội dung cụ thể. Server vẫn kiểm phiên bản, nội dung và người duyệt khi thực hiện; trang chỉ đọc không cho tự duyệt.'))}`;
      let demandSummary=null;
      try{const response=(await frappe.call({method:'smart_helpdesk.supply_queries.get_supply_status',type:'POST',args:{work_order_id:d.work_order}})).message;demandSummary=response?.data?.demands?.find(row=>row.source.name===d.demand);}catch(_){}
      content+=card('Nhận hàng và cam kết của đơn mua này',window.shd_c_reconciliation.supply(demandSummary,d.purchase_order));
    }else if(frm.doctype==='SHD Knowledge'){
      metrics=metric('Model',d.model || 'Chưa ghi nhận')+metric('Phiên bản tài liệu',d.document_version || 'Chưa ghi nhận');
      const familyFilters=knowledgeFamilyFilters(d);
      const family=familyFilters?await list('SHD Knowledge',familyFilters,['name','title','document_version','status','effective_from','effective_until','owner','reviewed_by']):null;
      const safe=window.shd_c_ui.safeContent(d.content || '');
      const facts=parse(d.facts);
      content=`<div class="shd-c-grid">${context}${card('Người soạn, người duyệt và nguồn',`<dl>${field('Tiêu đề',e(d.title))}${field('Từ (giờ site)',e(d.effective_from))}${field('Đến (giờ site)',e(d.effective_until))}${field('Người soạn · tài khoản',e(d.owner || 'Chưa ghi nhận'))}${field('Người duyệt · tài khoản',e(d.reviewed_by || 'Chưa ghi nhận'))}${field('Nguồn tài liệu',e(d.source_reference))}${field('Ca nguồn bài học',link('SHD Work Order',d.lesson_work_order,wo?.scope || d.lesson_work_order))}</dl>`)}</div>`;
      content+=card('Nội dung tài liệu',warning('Trạng thái công bố và thời hạn là hai điều kiện riêng. Kiểm quyền/hiệu lực vẫn do server thực hiện; không dùng bản nháp, thu hồi hoặc quá hạn như bản hướng dẫn hiện hành.')+`<div class="shd-sop-content">${safe || 'Chưa có nội dung hiển thị.'}</div>`);
      if(facts)content+=card('Thông tin có cấu trúc',`${window.shd_c_ui.facts(facts)}`);
      const maker=d.owner===frappe.session.user;
      content+=card('Bước tiếp theo của tài liệu',d.status==='Draft'?`<p>${maker?'Bạn là người soạn bản nháp này. Một người có quyền duyệt khác tác giả cần kiểm nội dung, nguồn, model và thời hạn trước khi công bố.':'Đây là bản nháp. Người có quyền duyệt và khác tác giả có thể xem xét công bố bằng Thao tác nghiệp vụ.'}</p><p>Lưu bản nháp chưa đưa hướng dẫn vào tra cứu sử dụng. Không tự công bố tài liệu do mình soạn; server kiểm lại người duyệt.</p>`:d.status==='Published'?'<p>Đã ghi nhận công bố. Chỉ dùng khi đúng model, phạm vi và còn trong hạn hiệu lực; công bố không tự gia hạn hoặc thu hồi bản khác.</p>':'<p>Tài liệu đã thu hồi được giữ để truy vết theo quyền. Không dùng như hướng dẫn hiện hành; cần soạn và duyệt một bản mới nếu muốn áp dụng lại.</p>');
      content+=card('Các phiên bản cùng nguồn tài liệu',family?bounded(family,rows=>table(['Hồ sơ','Tiêu đề','Phiên bản','Trạng thái','Người soạn','Người duyệt','Từ','Đến'],rows.map(r=>`<tr><td>${link('SHD Knowledge',r.name)}${r.name===d.name?'<small>Đang xem</small>':''}</td><td>${e(r.title)}</td><td>${e(r.document_version)}</td><td>${e(states[r.status] || r.status)}</td><td>${e(r.owner)}</td><td>${e(r.reviewed_by||'Chưa ghi nhận')}</td><td>${e(r.effective_from)}</td><td>${e(r.effective_until)}</td></tr>`)))+'<p class="shd-c-muted">Cùng nguồn tài liệu, model, công ty, khách hàng và địa điểm; tiêu đề có thể khác. Danh sách theo quyền hiện tại, tối đa50bản. Đây là các bản cùng nguồn, không suy thứ tự thay thế, tự thu hồi bản cũ hoặc toàn bộ lịch sử nguồn đã đổi.</p>':warning('Chưa đủ nguồn tài liệu/model/phạm vi để nối các phiên bản. Không ghép theo tiêu đề hoặc đoán quan hệ thay thế.'));

    }else if(frm.doctype==='SHD Material Plan Line'){
      let projection=null,observed='';try{const r=(await frappe.call({method:'smart_helpdesk.supply_queries.get_material_readiness_v2',type:'POST',args:{work_order_id:d.work_order,needed_at:new Date().toISOString()}})).message;projection=r?.data?.items?.find(row=>row.plan_line?.name===d.name);observed=r?.observed_at || '';}catch(_){}
      metrics=metric('Lượng kế hoạch',q(d.planned_qty))+metric('Còn cần theo tổng hợp',q(projection?.remaining_required_qty));
      content=context+card('Đối chiếu sử dụng và giữ chỗ',`<div class="shd-c-metrics">${metric('Đã dùng',q(projection?.consumed_qty))}${metric('Đang giữ dùng được',q(projection?.usable_reserved_qty))}${metric('Còn thiếu',q(projection?.shortage_qty))}${metric('Đơn vị',projection?.uom || item?.stock_uom || 'Chưa xác định')}</div>${!projection?warning('Chưa đọc được tổng hợp cho đúng dòng kế hoạch; không kết luận lượng còn cần bằng0.'):''}<p class="shd-c-muted">${e(observed?'Quan sát: '+observed:'Chưa có mốc tổng hợp.')} · Tính tại thời điểm mở trang; server kiểm lại khi thao tác.</p>`);
      content+=card('Phiếu giữ chỗ liên quan',projection?table(['Phiếu','Kho','Trạng thái','Còn giữ'],(projection.reservations || []).map(r=>`<tr><td>${link(r.source.doctype,r.source.name)}</td><td>${e(r.warehouse)}</td><td>${e(window.shd_operations.statusLabel(r.status))}</td><td>${e(n(r.remaining_qty))}</td></tr>`)):warning('Chưa đọc được danh sách giữ chỗ.'));
    }else{
      metrics=metric('Lượng đã phân bổ trên hồ sơ',q(d.allocated_qty))+metric('Loại nguồn',d.purchase_receipt?'Hàng nhận từ nhà cung cấp':'Nguồn giữ chỗ / tồn sẵn');
      content=`<div class="shd-c-grid">${context}${card('Nguồn đáp ứng nhu cầu',`<dl>${field('Nhu cầu gốc',link('SHD Demand',d.demand))}${field('Phiếu giữ chỗ',link('SHD Reservation',d.reservation))}${field('Phiếu nhận hàng',link('Purchase Receipt',d.purchase_receipt))}${field('Dòng nguồn',e(d.source_row))}</dl>`)}</div>${card('Cách đọc phân bổ','<p>Lượng ghi trên hồ sơ là căn cứ truy nguồn. Lượng còn dùng được hiện hành còn phụ thuộc giữ chỗ, xuất dùng và trả hàng. Mở nhu cầu gốc để xem tổng đáp ứng, không cộng mù mọi bản ghi phân bổ.</p>')}`;
    }
    if(frm.shdCRecordToken!==token || frm.doc.name!==d.name)return;
    panel.removeAttr('role aria-live');
    const destination=window.shd_operations.cWorkspaceDestination(frm.doctype,d.work_order);
    panel.html(`<header class="shd-c-hero"><div class="shd-c-muted">${e(spec.module)} · SMART HELPDESK / HỒ SƠ CHỈ ĐỌC</div><h2>${e(spec.title)}</h2><span class="shd-c-status">${e(states[d.status] || d.status)}</span><p>${e(spec.note)}</p><div class="shd-c-muted">Mã đối chiếu: ${e(d.name)}</div><nav class="shd-c-links"><a class="shd-c-back" href="${e(destination.url)}">${e(destination.label)}</a>${d.work_order?`<a href="/desk/shd-case?work_order_id=${encodeURIComponent(d.work_order)}">Tổng quan ca</a>`:''}</nav><div class="shd-c-metrics">${metrics}</div></header>${content}<button type="button" class="shd-c-toggle" aria-expanded="false">Xem trường gốc</button>`);
    panel.find('.shd-c-back').on('click',function(event){event.preventDefault();event.stopPropagation();window.location.assign(this.href);});
    const body=frm.layout.wrapper;body.toggle(Boolean(frm.shdCShowOriginal));const toggle=panel.find('.shd-c-toggle');const sync=()=>toggle.attr('aria-expanded',String(body.is(':visible'))).text(body.is(':visible')?'Ẩn trường gốc':'Xem trường gốc');sync();toggle.on('click',()=>{frm.shdCShowOriginal=!body.is(':visible');body.toggle(frm.shdCShowOriginal);sync();});
    await window.shd_c_ui.enhance(panel);
    frm.page.set_title(spec.title);frm.page.set_indicator(states[d.status] || d.status,'blue');
  }
  window.shd_c_records={render,knowledgeFamilyFilters};
})();
