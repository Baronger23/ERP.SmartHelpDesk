/* Demand detail is a projection of the existing permission-checked supply contract. */
(() => {
  if (window.shd_demand_detail) return;
  const e = value => frappe.utils.escape_html(String(value ?? ''));
  const states = {Open:'Chưa mua',Requisitioned:'Đã đề nghị mua',Ordered:'Đã đặt mua','Partially fulfilled':'Đáp ứng một phần',Fulfilled:'Đã đáp ứng đủ','Closed short':'Đã đóng phần thiếu',Cancelled:'Đã hủy'};
  const number = value => value == null ? 'Chưa xác định' : Number(value).toLocaleString('vi-VN',{maximumFractionDigits:6});
  const link = (type,name,label) => name ? `<a href="/desk/${frappe.router.slug(type)}/${encodeURIComponent(name)}">${e(label || name)}</a>` : '—';
  const field = (label,value) => `<div class="shd-demand-field"><dt>${e(label)}</dt><dd>${value || '—'}</dd></div>`;
  const get = async (doctype,name) => {
    if (!name) return null;
    try {return (await frappe.call({method:'frappe.client.get',type:'GET',args:{doctype,name}})).message;}
    catch (_) {return null;}
  };
  function styles() {
    if(document.getElementById('shd-demand-styles'))return;
    const style=document.createElement('style');style.id='shd-demand-styles';style.textContent=`
      .shd-demand-detail{font-family:Inter,sans-serif;color:#0f172a;line-height:1.6;margin-bottom:24px}
      .shd-demand-hero,.shd-demand-card{border:1px solid #e2e8f0;background:#fff;border-radius:12px;padding:22px;margin-bottom:16px}
      .shd-demand-hero{background:linear-gradient(120deg,#eff6ff,#fff);border-top:3px solid #1d4ed8}
      .shd-demand-detail h2{font-size:23px;margin:8px 0}.shd-demand-detail h3{font-size:16px;margin:0 0 12px}
      .shd-demand-muted,.shd-demand-field dt{font-size:12px;color:#64748b}.shd-demand-detail a{color:#1d4ed8}
      .shd-demand-status{display:inline-block;border-radius:30px;background:#dbeafe;color:#1e40af;padding:5px 12px;font-weight:600}
      .shd-demand-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
      .shd-demand-kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:18px}
      .shd-demand-kpi{border:1px solid #e2e8f0;border-radius:10px;padding:14px;background:#f8fafc}.shd-demand-kpi strong{display:block;color:#1d4ed8;font-size:27px}
      .shd-demand-field{padding:9px 0;overflow-wrap:anywhere}.shd-demand-field dt{font-weight:500}.shd-demand-field dd{margin:3px 0 0}
      .shd-demand-links{display:flex;gap:10px;flex-wrap:wrap;margin:16px 0}.shd-demand-links a,.shd-demand-toggle{background:#fff;border:1px solid #cbd5e1;border-radius:8px;padding:7px 12px;font-size:13px}
      .shd-demand-source{display:flex;gap:16px;justify-content:space-between;border-top:1px solid #e2e8f0;padding:12px 0;overflow-wrap:anywhere}
      .shd-demand-warning{padding:12px;background:#fff7ed;color:#92400e;border-radius:8px}.shd-demand-detail p{margin:8px 0}
      @media(max-width:700px){.shd-demand-grid,.shd-demand-kpis{grid-template-columns:1fr}.shd-demand-source{display:block}}
    `;document.head.appendChild(style);
  }
  async function render(frm) {
    if(frm.doctype!=='SHD Demand')return;
    styles();const doc=frm.doc, token={};frm.shdDemandToken=token;
    frm.page.main.find('.shd-record-summary,.shd-demand-detail').remove();
    // Restore original fields during loading/error instead of leaving a previous projection visible.
    frm.layout.wrapper.show();
    const panel=$('<section class="shd-demand-detail" aria-label="Chi tiết nhu cầu mua hàng"></section>').prependTo(frm.page.main);
    panel.attr({'role':'status','aria-live':'polite','aria-busy':'true'}).text('Đang đọc nhu cầu và nguồn cung…');
    let summary=null,observed='',zone='';
    const supply=async()=>{
      try {
        const response=(await frappe.call({method:'smart_helpdesk.supply_queries.get_supply_status',type:'POST',args:{work_order_id:doc.work_order}})).message;
        summary=response?.data?.demands?.find(row=>row.source?.name===doc.name) || null;observed=response?.observed_at || '';zone=response?.timezone || '';
      }catch(_){/* Missing projection is explicit; never convert it into zero. */}
    };
    const [wo,site,item]=await Promise.all([get('SHD Work Order',doc.work_order),get('SHD Site',doc.site),get('Item',doc.item),supply()]);
    if(frm.shdDemandToken!==token || frm.doc.name!==doc.name)return;
    const status=states[summary?.status || doc.status] || window.shd_operations.statusLabel(doc.status);
    const uom=summary?.uom || item?.stock_uom || '';
    let details={};try{details=typeof doc.details==='string'?JSON.parse(doc.details):doc.details||{};}catch(_){}
    const metric=(label,value,description)=>`<div class="shd-demand-kpi">${e(label)}<strong>${number(value)}${value==null?'':' '+e(uom)}</strong><small>${e(description)}</small></div>`;
    const names={'SHD Demand Supply':'Quyết định nguồn mua','Material Request':'Đề nghị mua','Purchase Order':'Đơn đặt mua','Purchase Receipt':'Nhận hàng / trả nhà cung cấp'};
    const sources=summary?.documents || [];
    panel.removeAttr('role aria-live');
    const destination=window.shd_operations.cWorkspaceDestination(frm.doctype,doc.work_order);
    panel.html(`<header class="shd-demand-hero"><div class="shd-demand-muted">M06 · MUA HÀNG / HỒ SƠ CHỈ ĐỌC</div><h2>Nhu cầu mua hàng</h2><span class="shd-demand-status">${e(status)}</span><p>Theo dõi vật tư cần cho công việc, nguồn mua và lượng thực sự đáp ứng. Đặt mua chưa đồng nghĩa với đã nhận đủ hàng dùng được.</p><div class="shd-demand-muted">Mã đối chiếu: ${e(doc.name)}</div>
      <nav class="shd-demand-links"><a class="shd-demand-back" href="${e(destination.url)}">${e(destination.label)}</a><a href="/desk/shd-case?work_order_id=${encodeURIComponent(doc.work_order)}">Tổng quan ca</a></nav>
      ${!summary?'<p class="shd-demand-warning">Chưa đọc được tổng hợp nguồn cung trong phiên hiện tại. Không kết luận số đã nhận, đáp ứng hoặc còn thiếu bằng0. Các trường gốc vẫn được giữ bên dưới.</p>':''}
      <div class="shd-demand-kpis">${metric('Tổng nhu cầu',summary?.requested_qty ?? doc.quantity,'Theo phiếu nhu cầu')}${metric('Đáp ứng có căn cứ',summary?.usable_allocated_qty,'Theo phân bổ hàng dùng được')}${metric('Chưa đáp ứng',summary?.remaining_to_fulfil_qty,'Chưa trừ phần thiếu đã được duyệt đóng')}</div></header>
      <div class="shd-demand-grid"><section class="shd-demand-card"><h3>Công việc và vật tư</h3><dl>
      ${field('Gói công việc',link('SHD Work Order',doc.work_order,wo?.scope || doc.work_order))}${field('Khách hàng',e(doc.customer))}${field('Địa điểm',link('SHD Site',doc.site,site?.title || doc.site))}${field('Vật tư',link('Item',doc.item,item?.item_name || doc.item))}${field('Kho phục vụ nhu cầu',link('Warehouse',doc.warehouse))}</dl></section>
      <section class="shd-demand-card"><h3>Thời điểm và nguồn mua chính</h3><dl>${field('Ngày cần vật tư',e(doc.needed_at))}${field('ETA cung ứng',e(summary?.eta || doc.eta || 'Chưa xác định'))}${field('Đề nghị mua chính',link('Material Request',doc.material_request))}${field('Đơn mua chính',link('Purchase Order',doc.purchase_order))}</dl><p class="shd-demand-muted">Nguồn chính không bao gồm mọi đơn mua bù. Xem danh sách chứng từ liên quan bên dưới.</p></section></div>
      <section class="shd-demand-card"><h3>Đặt mua và kiểm nhận</h3><div class="shd-demand-kpis">${metric('Đã đặt mua',summary?.ordered_qty,'Tổng lượng trên đơn đã duyệt, gồm mua bù')}${metric('Nhận tốt ròng',summary?.accepted_qty,'Theo phiếu nhận và trả hàng tốt')}${metric('Nhận lỗi ròng',summary?.rejected_qty,'Đã trừ phần hàng lỗi trả nhà cung cấp')}</div><p>Nhận tốt khác với đáp ứng: nhu cầu có thể được phân bổ từ tồn sẵn và nhiều nguồn mua. Nhận lỗi không được tính là hàng dùng được.</p>${doc.status==='Closed short'?'<p class="shd-demand-warning">Nhu cầu đã được đóng thiếu. Lượng chưa đáp ứng vẫn phản ánh phần chưa có hàng; không hiểu là hệ thống tự yêu cầu mua tiếp.</p>':''}</section>
      <section class="shd-demand-card"><h3>Đặt mua và nhận theo từng nguồn</h3>${window.shd_c_reconciliation.supply(summary)}</section>
      <section class="shd-demand-card"><h3>Lịch sử quyết định và nhận hàng</h3>${window.shd_c_reconciliation.history(summary)}<details${summary?.history?.items?.length?'':' open'}><summary>Thông tin lưu gần nhất trên nhu cầu</summary>      <section class="shd-demand-card"><h3>Quyết định gần nhất về ETA và đóng thiếu</h3><dl>${field('ETA trước lần đổi gần nhất',e(window.shd_c_ui.date(details.previous_eta)))}${field('Người đổi ETA',details.eta_actor?link('User',details.eta_actor):'Chưa ghi nhận')}${field('Lý do đổi ETA',e(details.eta_reason || 'Chưa ghi nhận'))}${field('Lượng đã duyệt đóng thiếu',details.waived_quantity==null?'Chưa có quyết định đóng thiếu':e(window.shd_c_ui.quantity(details.waived_quantity,uom)))}${field('Người đóng thiếu',details.closed_by?link('User',details.closed_by):'Chưa ghi nhận')}${field('Lý do đóng thiếu',e(details.closure_reason || 'Chưa ghi nhận'))}</dl><p class="shd-demand-muted">Thông tin lưu gần nhất trên nhu cầu; chưa phải toàn bộ lịch sử các lần thay đổi.</p></section>
</details></section>
      <section class="shd-demand-card"><h3>Chứng từ trong luồng mua và nhận hàng</h3><p class="shd-demand-muted">Chỉ các nguồn được API trả về theo quyền hiện tại. Danh sách rỗng không chứng minh toàn hệ thống không có chứng từ.</p>${sources.map(source=>`<div class="shd-demand-source"><span>${e(names[source.doctype] || source.doctype)}</span>${link(source.doctype,source.name)}</div>`).join('') || '<p>Chưa có nguồn hiển thị trong phiên hiện tại.</p>'}<p class="shd-demand-muted">${e(observed?'Quan sát: '+observed+' · '+zone:'Chưa có mốc tổng hợp nguồn cung.')}</p></section>
      <button type="button" class="shd-demand-toggle" aria-expanded="false">Xem trường gốc</button>`);
    panel.find('.shd-demand-back').on('click',function(event){event.preventDefault();event.stopPropagation();window.location.assign(this.href);});
    const body=frm.layout.wrapper;body.toggle(!summary || Boolean(frm.shdDemandShowOriginal));
    const toggle=panel.find('.shd-demand-toggle');
    const sync=()=>toggle.attr('aria-expanded',String(body.is(':visible'))).text(body.is(':visible')?'Ẩn trường gốc':'Xem trường gốc');sync();
    toggle.on('click',()=>{frm.shdDemandShowOriginal=!body.is(':visible');body.toggle(frm.shdDemandShowOriginal);sync();});
    await window.shd_c_ui.enhance(panel);
    frm.page.set_title('Nhu cầu mua hàng');frm.page.set_indicator(status,'blue');
  }
  window.shd_demand_detail={render};
})();
