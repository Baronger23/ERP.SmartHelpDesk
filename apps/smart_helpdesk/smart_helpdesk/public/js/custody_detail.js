/* Read-only custody detail cards. Every lookup uses the current user's permissions. */
(() => {
  if (window.shd_custody_detail) return;
  const types = ['SHD Reservation','SHD Material Use','SHD Material Return'];
  const titles = ['Phiếu giữ chỗ vật tư','Phiếu dùng vật tư','Phiếu trả vật tư'];
  const help = [
    'Giữ chỗ dành vật tư cho công việc. Bàn giao chỉ đổi nơi giữ; xuất dùng mới ghi nhận tiêu hao.',
    'Ghi nhận vật tư đã dùng thực tế trong lượt tác nghiệp. Phiếu xuất kho là nguồn đối chiếu lượng tiêu hao.',
    'Vật tư chưa sử dụng được trả về kho nhận. Đây là chuyển kho, không phải hoàn lại phần đã tiêu hao.'
  ];
  const e = value => frappe.utils.escape_html(String(value ?? ''));
  const qty = value => value == null ? '—' : Number(value).toLocaleString('vi-VN',{maximumFractionDigits:6});
  const link = (type,name,label) => name ? `<a href="/desk/${frappe.router.slug(type)}/${encodeURIComponent(name)}">${e(label || name)}</a>` : '—';
  const cell = (label,value) => `<div class="shd-custody-field"><dt>${e(label)}</dt><dd>${value || '—'}</dd></div>`;
  const get = async (doctype,name) => {
    if (!name) return null;
    try { return (await frappe.call({method:'frappe.client.get',type:'GET',args:{doctype,name}})).message; }
    catch (_) { return null; }
  };
  const linkAccess=async doc=>{
    if(!doc.stock_entry)return null;
    try{return (await frappe.call({method:'smart_helpdesk.supply_queries.get_custody_link_access',type:'POST',args:{doctype:doc.doctype,name:doc.name}})).message?.data||null;}catch(_){return null;}
  };
  const list = async (doctype,work_order,item) => {
    try {
      const rows = (await frappe.call({method:'frappe.client.get_list',type:'GET',args:{doctype,
        filters:{work_order,item},fields:['name','status','quantity','creation','owner','warehouse',...(doctype==='SHD Reservation'?['source_reservation']:['reservation'])],order_by:'creation asc',limit_page_length:51}})).message;
      return {rows:rows || [],unavailable:false};
    } catch (_) { return {rows:[],unavailable:true}; }
  };
  function styles() {
    if (document.getElementById('shd-custody-styles')) return;
    const style=document.createElement('style');style.id='shd-custody-styles';style.textContent=`
      .shd-custody-detail{color:#0f172a;font-family:Inter,sans-serif;margin:0 0 24px;line-height:1.55}
      .shd-custody-hero,.shd-custody-card{background:white;border:1px solid #e2e8f0;border-radius:12px;padding:22px;margin-bottom:16px}
      .shd-custody-hero{background:linear-gradient(120deg,#eff6ff,#fff);border-top:3px solid #1d4ed8}
      .shd-custody-detail h2{font-size:23px;margin:8px 0;color:#0f172a}.shd-custody-detail h3{font-size:16px;margin:0 0 14px}
      .shd-custody-eyebrow,.shd-custody-muted{font-size:12px;color:#64748b}.shd-custody-eyebrow{letter-spacing:.08em;font-weight:700}
      .shd-custody-status{display:inline-block;padding:5px 12px;border-radius:30px;background:#dbeafe;color:#1e40af;font-weight:600}
      .shd-custody-kpis,.shd-custody-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
      .shd-custody-kpi{padding:16px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;margin:12px 0}
      .shd-custody-kpi strong{display:block;font-size:30px;color:#1d4ed8}.shd-custody-field{padding:10px 0;overflow-wrap:anywhere}
      .shd-custody-kpi strong a{font-size:16px;overflow-wrap:anywhere}.shd-custody-field dt{font-size:12px;color:#64748b;font-weight:500}.shd-custody-field dd{margin:3px 0 0}
      .shd-custody-detail a{color:#1d4ed8}.shd-custody-links{display:flex;gap:10px;flex-wrap:wrap;margin:14px 0}
      .shd-custody-links a,.shd-custody-toggle{border:1px solid #cbd5e1;padding:7px 12px;border-radius:8px;background:white;font-size:13px}
      .shd-custody-row{display:grid;grid-template-columns:125px 1fr auto;gap:12px;align-items:center;padding:12px 0;border-top:1px solid #e2e8f0}
      .shd-custody-row small{display:block;color:#64748b}.shd-custody-detail p{margin:8px 0}.shd-custody-error{color:#92400e}
      @media(max-width:700px){.shd-custody-grid,.shd-custody-kpis{grid-template-columns:1fr}.shd-custody-row{grid-template-columns:1fr}.shd-custody-hero,.shd-custody-card{padding:16px}}
    `;document.head.appendChild(style);
  }
  async function render(frm) {
    const index=types.indexOf(frm.doctype);if(index<0)return;
    styles();const doc=frm.doc, token={};frm.shdCustodyToken=token;
    frm.page.main.find('.shd-record-summary,.shd-custody-detail').remove();
    const panel=$('<section class="shd-custody-detail" aria-label="Chi tiết luân chuyển vật tư"></section>').prependTo(frm.page.main);
    panel.removeAttr('role aria-live');
    panel.attr("aria-busy","true").html(`<div class="shd-custody-card" role="status" aria-live="polite">Đang tải ngữ cảnh phiếu…</div>`);
    const [wo,site,item,access,...history]=await Promise.all([
      get('SHD Work Order',doc.work_order),get('SHD Site',doc.site),get('Item',doc.item),linkAccess(doc),
      ...types.map(type=>list(type,doc.work_order,doc.item))
    ]);
    if(frm.shdCustodyToken!==token || frm.doc.name!==doc.name)return;
    const accessMatches=access?.source?.doctype===doc.doctype&&access.source.name===doc.name&&access.source.revision===doc.revision&&access.stock_entry===doc.stock_entry;
    const nativeCanRead=accessMatches&&access.can_read_stock_entry===true;
    const stockReference=nativeCanRead?link('Stock Entry',doc.stock_entry):e(doc.stock_entry||'—');
    const stockHelp=nativeCanRead?'Mở chứng từ kho để đối chiếu theo quyền hiện có.':accessMatches?'Mã đối chiếu; tài khoản này chưa có quyền mở chứng từ kho.':'Mã đối chiếu; chưa xác nhận được quyền mở chứng từ kho trong phiên này.';
    const status=window.shd_operations.statusLabel(doc.status);
    const unit=item?.stock_uom || '';
    const quantityTitle=index===0?'Số lượng ban đầu':index===1?'Đã dùng thực tế':'Trả chưa sử dụng';
    const info=(name,value)=>cell(name,value);
    const historyHtml=history.map((result,i)=>`<div><h3>${e(titles[i])}</h3>${result.unavailable?'<p class="shd-custody-error">Không đọc được danh sách liên quan trong phiên hiện tại. Không kết luận là không có phiếu.</p>':result.rows.length?result.rows.slice(0,50).map(row=>`<div class="shd-custody-row"><span>${e(window.shd_operations.statusLabel(row.status))}</span><div>${link(types[i],row.name)}<small>${e(row.creation)}</small></div><b>${qty(row.quantity)} ${e(unit)}</b></div>`).join(''):'<p class="shd-custody-muted">Không có phiếu hiển thị trong phạm vi quyền hiện tại.</p>'}${result.rows.length>50?'<p>Chỉ hiển thị50 phiếu đầu; xem danh sách gốc để tra cứu tiếp.</p>':''}</div>`).join('');
    const chronological=history.flatMap((result,i)=>result.rows.slice(0,50).map(row=>({...row,type:types[i],kind:i===0?(row.source_reservation?'Nhận bàn giao / giữ tại kho nhận':'Lập phiếu giữ chỗ'):i===1?'Ghi nhận đã dùng':'Trả vật tư chưa dùng'}))).sort((a,b)=>String(a.creation).localeCompare(String(b.creation))||a.name.localeCompare(b.name));
    const journey=`<ol class="shd-c-journey">${chronological.map(row=>`<li><strong>${e(row.kind)} · ${qty(row.quantity)} ${e(unit)}</strong><p>${link(row.type,row.name)} · ${e(row.warehouse || '')}</p><small>${e(window.shd_c_ui.date(row.creation))} · Người lập: ${link('User',row.owner)}</small></li>`).join('')}</ol>`;
    const incomplete=history.some(h=>h.unavailable||h.rows.length>50);
    panel.removeAttr('role aria-live');
    const destination=window.shd_operations.cWorkspaceDestination(frm.doctype,doc.work_order);
    panel.html(`
      <header class="shd-custody-hero"><div class="shd-custody-eyebrow">M05 · KHO VÀ VẬT TƯ / HỒ SƠ CHỈ ĐỌC</div>
      <h2>${e(titles[index])}</h2><span class="shd-custody-status">${e(status || 'Đã ghi nhận')}</span>
      <p>${e(help[index])}</p><div class="shd-custody-muted">Mã đối chiếu: ${e(doc.name)}</div>
      <div class="shd-custody-links"><a class="shd-custody-back" href="${e(destination.url)}">${e(destination.label)}</a><a href="/desk/shd-case?work_order_id=${encodeURIComponent(doc.work_order)}">Tổng quan ca</a></div>
      <div class="shd-custody-kpis"><div class="shd-custody-kpi">${e(quantityTitle)}<strong>${qty(doc.quantity)} <small>${e(unit)}</small></strong></div>
      <div class="shd-custody-kpi">${index===0?'Còn giữ tại phiếu này':'Chứng từ kho đối chiếu'}<strong>${index===0?qty(doc.remaining_qty)+' '+e(unit):stockReference}</strong>${index===0?'Không đồng nghĩa với tổng đã dùng hoặc tồn thực tế của kho.':e(stockHelp)}</div></div></header>
      <div class="shd-custody-grid"><section class="shd-custody-card"><h3>Công việc và vật tư</h3><dl>
      ${info('Gói công việc',link('SHD Work Order',doc.work_order,wo?.scope || doc.work_order))}${info('Lập phiếu lúc',e(window.shd_c_ui.date(doc.creation)))}${info('Người lập phiếu',link('User',doc.owner))}
      ${info('Khách hàng',e(doc.customer))}${info('Địa điểm',link('SHD Site',doc.site,site?.title || doc.site))}
      ${info('Vật tư',link('Item',doc.item,item?.item_name || doc.item))}${info('Dòng kế hoạch',link('SHD Material Plan Line',doc.plan_line))}</dl></section>
      <section class="shd-custody-card"><h3>${index===2?'Hành trình trả vật tư':'Nơi giữ và nguồn liên quan'}</h3><dl>
      ${info(index===2?'Kho xuất trả':'Kho vật tư',link('Warehouse',doc.warehouse))}
      ${index===2?info('Kho nhận trả',link('Warehouse',doc.target_warehouse)):''}
      ${info('Phiếu giữ chỗ nguồn',link('SHD Reservation',doc.reservation || doc.source_reservation))}
      ${doc.visit?info('Lượt tác nghiệp',link('SHD Visit',doc.visit)):''}
      ${doc.expires_at?info('Hạn giữ chỗ (giờ site)',e(doc.expires_at)):''}
      ${doc.received_by?info('Người nhận trả',link('User',doc.received_by,doc.received_by)):''}
      ${doc.reason?info('Lý do trả',e(doc.reason)):''}
      ${doc.stock_entry?info('Phiếu kho ERPNext',stockReference+'<p class="shd-custody-muted">'+e(stockHelp)+'</p>'):''}</dl></section></div>
      <section class="shd-custody-card"><h3>Hành trình lập phiếu cùng công việc và vật tư</h3><p class="shd-custody-muted">Đọc theo thứ tự thời điểm lập phiếu: giữ chỗ → bàn giao → dùng → trả. Đây không phải toàn bộ lịch sử sửa/giải phóng; mở trường gốc để đối chiếu thay đổi. Không cộng lượng trên các phiếu giữ chỗ thành tồn hoặc tiêu hao.</p>${incomplete?'<p class="shd-custody-error">Một phần lịch sử bị giới hạn hoặc không đọc được; chưa thể coi đây là toàn bộ hành trình.</p>':''}${journey || 'Chưa có phiếu hiển thị.'}<details><summary>Xem phiếu theo từng nhóm</summary>${historyHtml}</details></section>
      <button type="button" class="shd-custody-toggle" aria-expanded="false">Xem trường gốc và lịch sử thay đổi</button>
    `);
    // The original read-only form, timeline and permission-sensitive fields remain available.
    panel.find('.shd-custody-back').on('click', function(event) { event.preventDefault(); event.stopPropagation(); window.location.assign(this.href); });
    const body=frm.layout.wrapper;
    body.toggle(Boolean(frm.shdCustodyShowOriginal));
    const toggle=panel.find('.shd-custody-toggle');
    const sync=()=>toggle.attr('aria-expanded',String(Boolean(frm.shdCustodyShowOriginal))).text(frm.shdCustodyShowOriginal?'Ẩn trường gốc':'Xem trường gốc và lịch sử thay đổi');sync();
    toggle.on('click',()=>{frm.shdCustodyShowOriginal=!frm.shdCustodyShowOriginal;body.toggle(frm.shdCustodyShowOriginal);sync();});
    await window.shd_c_ui.enhance(panel);
    frm.page.set_title(titles[index]);
    frm.page.set_indicator(status || 'Đã ghi nhận', 'blue');
  }
  window.shd_custody_detail={render};
})();
