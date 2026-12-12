/* Estimate/charge views read existing documents and IC-04; never create accounting facts. */
(() => {
  if(window.shd_finance_detail)return;
  const e=value=>frappe.utils.escape_html(String(value ?? ''));
  const number=value=>value==null?'Chưa xác định':Number(value).toLocaleString('vi-VN',{maximumFractionDigits:6});
  const money=(value,currency)=>value==null?'Chưa xác định':number(value)+' '+(currency || '(chưa xác định tiền tệ)');
  const link=(type,name,label)=>name?`<a data-shd-no-label="1" href="/desk/${frappe.router.slug(type)}/${encodeURIComponent(name)}">${e(label || name)}</a>`:'—';
  const field=(label,value)=>`<div class="shd-fin-field"><dt>${e(label)}</dt><dd>${value || '—'}</dd></div>`;
  const parse=value=>{try{return typeof value==='string'?JSON.parse(value):value;}catch(_){return null;}};
  const statuses={'Awaiting approval':'Chờ khách quyết định',Approved:'Đã duyệt',Rejected:'Đã từ chối',Superseded:'Đã có bản thay thế',Reconciled:'Đã đối soát',Allocated:'Đã gắn hóa đơn'};
  async function get(doctype,name){if(!name)return null;try{return(await frappe.call({method:'frappe.client.get',type:'GET',args:{doctype,name}})).message;}catch(_){return null;}}
  function styles(){
    if(document.getElementById('shd-fin-detail-styles'))return;
    const style=document.createElement('style');style.id='shd-fin-detail-styles';style.textContent=`
      .shd-fin-detail{font-family:Inter,sans-serif;color:#0f172a;line-height:1.6;margin-bottom:24px}
      .shd-fin-hero,.shd-fin-card{padding:22px;border:1px solid #e2e8f0;border-radius:12px;background:#fff;margin-bottom:16px}
      .shd-fin-hero{background:linear-gradient(120deg,#eff6ff,#fff);border-top:3px solid #1d4ed8}.shd-fin-detail h2{font-size:23px;margin:8px 0}.shd-fin-detail h3{font-size:16px;margin:0 0 12px}
      .shd-fin-detail a{color:#1d4ed8}.shd-fin-muted,.shd-fin-field dt{font-size:12px;color:#64748b}.shd-fin-field dt{font-weight:500}.shd-fin-field{padding:9px 0;overflow-wrap:anywhere}.shd-fin-field dd{margin:3px 0 0}
      .shd-fin-status{display:inline-block;padding:5px 12px;border-radius:30px;background:#dbeafe;color:#1e40af;font-weight:600}
      .shd-fin-grid,.shd-fin-kpis{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.shd-fin-kpis{margin:18px 0 0}.shd-fin-kpi{background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:15px}.shd-fin-kpi strong{display:block;font-size:27px;color:#1d4ed8;overflow-wrap:anywhere}
      .shd-fin-links{display:flex;gap:10px;flex-wrap:wrap;margin:15px 0}.shd-fin-links a,.shd-fin-toggle{padding:7px 12px;background:white;border:1px solid #cbd5e1;border-radius:8px;font-size:13px}.shd-fin-note{padding:12px;background:#fff7ed;color:#92400e;border-radius:8px}
      .shd-fin-table{overflow:auto}.shd-fin-table table{width:100%;border-collapse:collapse}.shd-fin-table th,.shd-fin-table td{padding:12px;border-bottom:1px solid #e2e8f0;text-align:left}.shd-fin-table th{background:#f8fafc}.shd-fin-detail p{margin:8px 0}
      @media(max-width:700px){.shd-fin-grid,.shd-fin-kpis{grid-template-columns:1fr}.shd-fin-hero,.shd-fin-card{padding:16px}}
    `;document.head.appendChild(style);
  }
  async function render(frm){
    if(!['SHD Estimate','SHD Charge'].includes(frm.doctype))return;
    styles();const doc=frm.doc,isEstimate=frm.doctype==='SHD Estimate',token={};frm.shdFinanceToken=token;
    frm.page.main.find('.shd-record-summary,.shd-fin-detail').remove();frm.layout.wrapper.show();
    const panel=$('<section class="shd-fin-detail" aria-label="Chi tiết dự toán và khoản phí"></section>').prependTo(frm.page.main);panel.attr({'role':'status','aria-live':'polite','aria-busy':'true'}).text('Đang đọc hồ sơ tài chính…');
    const financeReader=frappe.session.user==='Administrator'||(frappe.user_roles||[]).some(role=>['AIS Service Manager','AIS Billing Accountant'].includes(role));
    const projection=async()=>{if(!financeReader)return null;try{return(await frappe.call({method:'smart_helpdesk.finance_queries.get_work_order_finance',type:'POST',args:{work_order_id:doc.work_order}})).message;}catch(_){return null;}};
    const versionProjection=async()=>{if(!isEstimate)return null;try{return(await frappe.call({method:'smart_helpdesk.finance_queries.get_estimate_versions',type:'POST',args:{estimate:doc.name}})).message;}catch(_){return null;}};
    const [wo,site,finance,versionResponse]=await Promise.all([get('SHD Work Order',doc.work_order),get('SHD Site',doc.site),projection(),versionProjection()]);
    if(frm.shdFinanceToken!==token || frm.doc.name!==doc.name)return;
    const versionsData=versionResponse?.data;
    const viewVersion=versionsData?.estimates?.find(row=>row.source.name===doc.name);
    const currency=isEstimate?doc.currency:(finance?.data?.currency || '');
    const chargeProjection=finance?.data?.charges?.find(row=>row.source?.name===doc.name);
    const item=chargeProjection?{item_name:chargeProjection.item_name,stock_uom:chargeProjection.uom}:null;
    const unit=doc.source_type==='Time'?'giờ':chargeProjection?.uom||item?.stock_uom||'(chưa rõ đơn vị)';
    // Runtime display only: never alter the stored money or global currency defaults.
    for (const name of (isEstimate ? ['amount'] : ['cost','rate'])) {
      const control=frm.get_field(name);
      if(control){control.df.formatter=value=>e(money(value,currency));control.refresh();}
    }
    const destination=isEstimate?window.shd_operations.estimateDestination(doc.work_order):{url:'/desk/shd-finance?work_order_id='+encodeURIComponent(doc.work_order),label:'Về chi phí và công nợ'};
    const title=isEstimate?'Dự toán dịch vụ':'Khoản phí dịch vụ',status=statuses[doc.status] || window.shd_operations.statusLabel(doc.status);
    const details=parse(doc.details) || {};
    const metric=(label,value,description)=>`<div class="shd-fin-kpi">${e(label)}<strong>${e(value)}</strong><small>${e(description)}</small></div>`;
    const context=`<section class="shd-fin-card"><h3>Công việc và khách hàng</h3><dl>${field('Gói công việc',link('SHD Work Order',doc.work_order,wo?.scope || doc.work_order))}${field('Khách hàng',e(doc.customer))}${field('Địa điểm',link('SHD Site',doc.site,site?.title || doc.site))}</dl></section>`;
    let content='';
    if(isEstimate){
      const lines=parse(doc.lines);
      const unitRows=new Map((viewVersion?.lines||[]).map(row=>[row.item,row]));
      const units=new Map((viewVersion?.lines||[]).map(row=>[row.item,row.uom||'(chưa rõ đơn vị)']));
      const rows=Array.isArray(lines)?lines.map((row,i)=>`<tr><td>${i+1}</td><td>${unitRows.get(row.item)?.item_source?link('Item',row.item,unitRows.get(row.item)?.item_name||row.item):e(unitRows.get(row.item)?.item_name||row.item)}</td><td>${e(window.shd_c_ui.quantity(row.quantity,units.get(row.item)))}</td><td>${e(money(row.rate,currency))}</td></tr>`).join(''):'';
      content=`<div class="shd-fin-grid">${context}<section class="shd-fin-card"><h3>Quyết định và thời hạn</h3><dl>${field('Trạng thái ghi nhận',e(status))}${field('Người quyết định',e(doc.approved_by || 'Chưa ghi nhận'))}${field('Thời điểm quyết định (giờ site)',e(doc.approved_at || 'Chưa ghi nhận'))}${field('Hạn hiệu lực (giờ site)',e(doc.expires_at))}${field('Quan hệ với công việc',e(wo?wo.estimate===doc.name?'Đang được công việc tham chiếu':'Bản lịch sử, không phải dự toán đang được công việc tham chiếu':'Chưa đọc được đối chiếu công việc'))}</dl><p class="shd-fin-note">Trạng thái duyệt là lịch sử quyết định. Hạn thời gian, nội dung được duyệt và thẩm quyền vẫn được server kiểm lại khi thực hiện nghiệp vụ.</p></section></div>
      <section class="shd-fin-card"><h3>Nội dung đề nghị khách duyệt</h3>${rows?`<div class="shd-fin-table"><table><thead><tr><th>Dòng</th><th>Vật tư / dịch vụ</th><th>Số lượng</th><th>Đơn giá</th></tr></thead><tbody>${rows}</tbody></table></div>`:'<p class="shd-fin-note">Chưa đọc được danh sách dòng hợp lệ; xem trường gốc để đối chiếu.</p>'}<p>Tổng dự toán: <b>${e(money(doc.amount,currency))}</b>. Đây là tổng đã lưu trên dự toán; không phải số tiền đã thu.</p>${details.money_profile?.tax_policy==='untaxed-demo'?'<p class="shd-fin-muted">Hồ sơ dùng profile minh họa không tính thuế. Không dùng làm kết luận cấu hình thuế thực tế.</p>':''}</section>`;
      content+=`<section class="shd-fin-card"><h3>Hiệu lực tại thời điểm quan sát</h3>${window.shd_c_reconciliation.approval(viewVersion)}</section><section class="shd-fin-card"><h3>Lịch sử và so sánh dự toán</h3>${window.shd_c_reconciliation.versions(versionsData,doc.name)}</section>`;
    }else{
      const sourceType=doc.source_type==='Material'?'SHD Material Use':doc.source_type==='Time'?'SHD Time Log':null;
      const invoice=finance?.data?.invoices?.find(row=>row.source?.name===doc.sales_invoice);
      const policy={Billable:'Tính phí khách',Warranty:'Bảo hành',Goodwill:'Hỗ trợ không thu phí'}[doc.billing_policy] || doc.billing_policy;
      content=`<div class="shd-fin-grid">${context}<section class="shd-fin-card"><h3>Nguồn và chính sách tính phí</h3><dl>${field('Loại nguồn',e(doc.source_type==='Material'?'Vật tư đã dùng':doc.source_type==='Time'?'Giờ công':doc.source_type))}${field('Hồ sơ nguồn',sourceType?link(sourceType,doc.source_name):e(doc.source_name))}${field('Vật tư / dịch vụ',link('Item',doc.item,item?.item_name || doc.item))}${field('Chính sách',e(policy))}${field('Lý do chính sách',e(details.policy_reason))}${field('Dự toán đối chiếu',link('SHD Estimate',doc.estimate))}</dl></section></div>
      <section class="shd-fin-card"><h3>Giá trị đã đối soát</h3><div class="shd-fin-kpis">${metric('Đơn giá ghi nhận',money(doc.rate,currency),'Đơn giá tính phí, không phải tổng giá vốn')}${metric('Tổng giá vốn nguồn',money(doc.cost,currency),'Giá vốn đã lưu cho toàn nguồn vật tư hoặc công')}</div><p class="shd-fin-muted">Số lượng: ${e(window.shd_c_ui.quantity(doc.quantity,unit))}. Không suy số tiền đã thanh toán từ trạng thái khoản phí.</p></section>
      <section class="shd-fin-card"><h3>Hóa đơn và thu tiền</h3>${field('Hóa đơn gắn khoản phí',link('Sales Invoice',doc.sales_invoice))}${!doc.sales_invoice?'<p>Khoản phí chưa có hóa đơn gắn trên hồ sơ. Đây chưa phải ghi nhận doanh thu hay thu tiền.</p>':!invoice?'<p class="shd-fin-note">Chưa đọc được tổng hợp hóa đơn trong phiên hiện tại; chưa kết luận đã thu hoặc còn nợ bằng0.</p>':`<dl>${field('Trạng thái chứng từ',e(['Nháp','Đã ghi sổ','Đã hủy'][invoice.docstatus] || 'Chưa xác định'))}${field('Tổng hóa đơn',e(money(invoice.grand_total,invoice.currency)))}${field('Còn phải thu',e(money(invoice.outstanding_amount,invoice.currency)))}${field('Phân bổ thu tiền đã ghi sổ',e(money(invoice.paid_amount,invoice.currency)))}</dl><p class="shd-fin-note">Các số tiền này thuộc toàn hóa đơn, không phải phần thu riêng của khoản phí.</p><h3>Phiếu thanh toán nguồn</h3><div class="shd-fin-links">${(invoice.payment_sources || []).map(source=>link(source.doctype,source.name)).join('') || 'Chưa có nguồn thu hiển thị.'}</div>`}<p class="shd-fin-muted">${e(finance?'Quan sát: '+finance.observed_at+' · '+finance.timezone:'Chưa có mốc tổng hợp tài chính.')}</p></section>`;
    }
    if(finance?.data?.comparison)content+=`<section class="shd-fin-card">${window.shd_c_reconciliation.finance(finance.data.comparison)}</section>`;
    panel.removeAttr('role aria-live');
    panel.html(`<header class="shd-fin-hero"><div class="shd-fin-muted">M07 · TÀI CHÍNH DỊCH VỤ / HỒ SƠ CHỈ ĐỌC</div><h2>${e(title)}</h2><span class="shd-fin-status">${e(status)}</span><p>${isEstimate?'Dự toán ghi nội dung và mức tiền đề nghị khách duyệt trước khi tính phí. Dự toán không thay hóa đơn hay phiếu thu.':'Khoản phí ghi nguồn vật tư hoặc công đã đối soát. Hóa đơn và phiếu thanh toán là căn cứ riêng cho công nợ và thu tiền.'}</p><div class="shd-fin-muted">Mã đối chiếu: ${e(doc.name)}</div><nav class="shd-fin-links"><a class="shd-fin-back" href="${e(destination.url)}">${e(destination.label)}</a><a href="/desk/shd-case?work_order_id=${encodeURIComponent(doc.work_order)}">Tổng quan ca</a></nav><div class="shd-fin-kpis">${isEstimate?metric('Tổng dự toán',money(doc.amount,currency),'Theo nội dung đã lưu'):metric('Lượng đã đối soát',window.shd_c_ui.quantity(doc.quantity,unit),doc.source_type==='Time'?'Giờ công tính phí':'Theo nguồn vật tư đã dùng')}${metric(isEstimate?'Hiệu lực đến (giờ site)':'Tình trạng hóa đơn',isEstimate?(doc.expires_at || 'Chưa xác định'):(doc.sales_invoice || 'Chưa gắn hóa đơn'),isEstimate?'Không tự gia hạn khi xem hồ sơ':'Không đồng nghĩa đã thanh toán')}</div></header>${content}<button class="shd-fin-toggle" type="button" aria-expanded="false">Xem trường gốc</button>`);
    panel.find('.shd-fin-back').on('click',function(event){event.preventDefault();event.stopPropagation();window.location.assign(this.href);});
    const body=frm.layout.wrapper;body.toggle(Boolean(frm.shdFinanceShowOriginal));const toggle=panel.find('.shd-fin-toggle');
    const sync=()=>toggle.attr('aria-expanded',String(body.is(':visible'))).text(body.is(':visible')?'Ẩn trường gốc':'Xem trường gốc');sync();toggle.on('click',()=>{frm.shdFinanceShowOriginal=!body.is(':visible');body.toggle(frm.shdFinanceShowOriginal);sync();});
    await window.shd_c_reconciliation.bindVersions(panel);
    if(frm.shdFinanceToken!==token||frm.doc.name!==doc.name)return;
    await window.shd_c_ui.enhance(panel);
    if(frm.shdFinanceToken!==token||frm.doc.name!==doc.name)return;
    frm.page.set_title(title);frm.page.set_indicator(status,'blue');
  }
  window.shd_finance_detail={render};
})();
