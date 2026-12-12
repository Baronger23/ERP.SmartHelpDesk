/* C read-model presentation. Calculations are provided by authorized server DTOs. */
(() => {
  if(window.shd_c_reconciliation)return;
  const e=v=>frappe.utils.escape_html(String(v??''));
  const q=(v,u)=>window.shd_c_ui.quantity(v,u),m=(v,c)=>window.shd_c_ui.money(v,c),date=v=>window.shd_c_ui.date(v);
  const link=(type,name,label)=>name?`<a data-shd-no-label="1" href="/desk/${frappe.router.slug(type)}/${encodeURIComponent(name)}">${e(label||name)}</a>`:'—';
  const source=(s,label)=>s?link(s.doctype,s.name,label):'—';
  const itemLink=row=>row.item_source?source(row.item_source,row.item_name||row.item):`<span>${e(row.item_name||row.item)}</span><small>${e(row.item)}</small>`;
  const warning=value=>`<p class="shd-cmp-note" role="status">${e(value)}</p>`;
  const table=(label,heads,rows)=>`<div class="shd-cmp-table" tabindex="0" aria-label="${e(label)}; có thể cuộn ngang"><table aria-label="${e(label)}"><thead><tr>${heads.map(h=>`<th scope="col">${e(h)}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`;
  function supply(demand,selectedOrder) {
    const breakdown=demand?.supply_breakdown;
    if(!breakdown)return warning('Chưa đọc được số liệu theo từng đơn mua. Không suy phần đang chờ bằng0.');
    const rows=(breakdown.items||[]).filter(row=>!selectedOrder||row.purchase_order_id===selectedOrder);
    const kind={Primary:'Nguồn chính',Supplement:'Mua bù',Replacement:'Thay thế',Legacy:'Nguồn cũ'};
    const status={Draft:'Chưa duyệt',Ordered:'Đã đặt',Closed:'Đã đóng nguồn'};
    const opened=selectedOrder?rows[0]?.open_qty:breakdown.open_qty;
    let html=`<p class="shd-cmp-highlight">${selectedOrder?'Cam kết còn mở của đơn này':'Cam kết còn mở của nhu cầu'}: <strong>${e(q(opened,demand.uom))}</strong></p>`;
    html+=table('Đặt mua và nhận theo từng nguồn',['Nguồn','Đơn mua / căn cứ','Dự kiến','Đã đặt','Nhận tốt ròng','Lỗi ròng','Còn cam kết'],rows.slice(0,50).map(row=>`<tr><td>${e(kind[row.link_kind]||row.link_kind)}<small>${e(status[row.decision_status]||row.decision_status||'Theo nguồn native')}</small></td><td>${row.purchase_order_source?source(row.purchase_order_source):`<span>${e(row.purchase_order_id)}</span><small>Tham chiếu trên nguồn; chưa có quyền mở PO gốc.</small>`}${(row.decisions||[]).map(s=>source(s,'Xem quyết định nguồn')).join('<br>')}${row.closure_reason?`<p>Đóng nguồn: ${e(row.closure_reason)}<br>Tài khoản: ${e(row.closed_by)}</p>`:''}</td><td>${e(q(row.planned_qty,demand.uom))}</td><td>${e(q(row.ordered_qty,demand.uom))}</td><td>${e(q(row.accepted_qty,demand.uom))}</td><td>${e(q(row.rejected_qty,demand.uom))}</td><td>${e(q(row.open_qty,demand.uom))}</td></tr>`));
    if(!rows.length)html+=warning(selectedOrder?'Chưa có đơn này trong dữ liệu được phép đọc.':'Chưa có nguồn đơn mua trong dữ liệu trả về.');
    if(!breakdown.complete||rows.length>50)html+=warning('Chi tiết nguồn bị giới hạn hoặc chưa đủ liên kết. Không coi bảng này là toàn bộ nguồn cung; không biến số chưa xác định thành0.');
    return html+'<p class="shd-cmp-muted">Cam kết còn mở theo lượng PO chưa nhận của ERPNext; đơn đã đóng/hủy không còn cam kết. Nhận tốt/lỗi ròng đã tính phiếu trả đúng nguồn. Hàng tốt nhận từ mua khác lượng đáp ứng vì còn phân bổ từ tồn sẵn.</p>';
  }
  function history(demand) {
    const h=demand?.history;if(!h)return warning('Chưa đọc được lịch sử quyết định. Xem thông tin lưu gần nhất trên nhu cầu.');
    const names={DemandETAUpdated:'Đổi ETA cung ứng',DemandClosedShort:'Đóng phần nhu cầu còn thiếu',RemainingPurchaseClosed:'Đóng cam kết nguồn mua',RequisitionPrepared:'Lập đề nghị mua',PurchaseOrderPrepared:'Chuẩn bị đơn mua',PurchaseOrderApproved:'Duyệt đơn mua',SupplyReceived:'Ghi nhận nhận hàng',SupplementaryPurchasePrepared:'Chuẩn bị mua bù',RejectedPurchaseReturned:'Trả hàng lỗi cho nhà cung cấp',DemandSupplementarySupplyOrdered:'Duyệt nguồn mua bù'};
    const items=(h.items||[]).map(row=>`<li><strong>${e(names[row.event_type]||row.event_type)}</strong><p>${e(date(row.occurred_at))} · Tài khoản: ${e(row.actor)}</p>${row.event_type==='DemandETAUpdated'?`<p>ETA: ${e(date(row.previous_eta))} → ${e(date(row.eta))}</p>`:''}${row.waived_qty!=null?`<p>Lượng duyệt đóng thiếu: ${e(q(row.waived_qty,demand.uom))}</p>`:''}${row.purchase_order_id?`<p>Đơn mua: ${e(row.purchase_order_id)}</p>`:''}${row.reason?`<p>Lý do: ${e(row.reason)}</p>`:''}<details><summary>Mã sự kiện đối chiếu</summary><code>${e(row.event_id)}</code></details></li>`).join('');
    return (items?`<ol class="shd-c-journey">${items}</ol>`:'<p>Chưa có sự kiện phù hợp trong dữ liệu trả về.</p>')+(h.has_more?warning('Chỉ hiển thị200 sự kiện gần nhất; chưa phải toàn bộ lịch sử.'):'' );
  }
  const estimateStatus=v=>({Approved:'Đã duyệt',Superseded:'Đã được thay bằng bản mới','Awaiting approval':'Chờ khách quyết định',Rejected:'Khách từ chối',Draft:'Bản nháp'}[v]||window.shd_operations.statusLabel(v));
  const reasons={INVALID_LINES:'Nội dung dòng chưa hợp lệ để đối chiếu',NOT_CURRENT:'Bản lịch sử, không phải bản đang được công việc tham chiếu',NOT_APPROVED:'Bản này chưa ở trạng thái duyệt hiện hành',EXPIRED:'Đã quá hạn thời gian',SCOPE_MISMATCH:'Phạm vi không còn khớp',BINDING_MISMATCH:'Nội dung hoặc công việc không còn khớp bản đã duyệt',MONEY_PROFILE_CHANGED:'Cấu hình tiền tệ không còn khớp',NO_CURRENT_AUTHORITY:'Không còn thẩm quyền duyệt hợp lệ tại thời điểm quan sát'};
  function approval(version) {
    if(!version)return warning('Chưa đọc được dự toán tham chiếu.');
    const state=version.approval;if(!state)return warning('Chưa xác định điều kiện duyệt.');
    return `<p><strong>${state.is_current?'Bản công việc đang tham chiếu':'Bản lịch sử'}</strong> · ${state.within_time?'Còn trong hạn thời gian':'Đã quá hạn thời gian'}</p><p class="shd-cmp-${state.valid?'good':'note'}">${state.valid?'Các điều kiện duyệt đang khớp tại lúc quan sát.':'Chưa đủ điều kiện duyệt hiện hành.'}</p>${state.reason_codes?.length?`<ul>${state.reason_codes.map(code=>`<li>${e(reasons[code]||code)}</li>`).join('')}</ul>`:''}<p class="shd-cmp-muted">Đây là quan sát chỉ đọc. Server vẫn kiểm lại thẩm quyền, nội dung, phiên bản và các điều kiện nghiệp vụ khi ghi. Không tự gia hạn hoặc sửa quyết định cũ. Hết hạn hiện tại không xóa hóa đơn hay quyết định lịch sử.</p>`;
  }
  function finance(comparison) {
    if(!comparison)return warning('Chưa đọc được đối chiếu duyệt–phí–hóa đơn; không suy các số tiền còn lại bằng0.');
    const current=comparison.current_estimate;
    let html=`<h3>Đối chiếu dự toán, phí và hóa đơn của công việc</h3>`;
    if(current)html+=`<p>Dự toán đang tham chiếu: ${source(current.source)} · Tổng lưu: <strong>${e(m(current.amount,current.currency))}</strong></p>`+approval(current);
    else html+=warning(comparison.current_estimate_id?'Chưa đọc được bản dự toán đang được công việc tham chiếu.':'Công việc chưa có dự toán đang tham chiếu.');
    if(!comparison.complete)html+=warning('Phạm vi hồ sơ hoặc lịch sử chưa đủ để tính đối chiếu. Không lấy bảng phí đọc được một phần làm hạn mức còn lại.');
    if(current&&comparison.complete)html+=table('Lượng dự toán và phí tính khách',['Vật tư / dịch vụ','Lượng trên bản tham chiếu','Đơn giá bản tham chiếu','Phí Billable đã ghi','Phí gắn HĐ nháp','Phí gắn HĐ đã ghi sổ','Còn theo lượng bản này','Đối chiếu'],(comparison.lines||[]).map(row=>`<tr><td>${itemLink(row)}<small>${e(row.uom||'Chưa rõ đơn vị')}</small></td><td>${e(q(row.reference_qty,row.uom))}</td><td>${e(m(row.reference_rate,current.currency))}</td><td>${e(q(row.billable_qty,row.uom))}<small>Giá trị trước làm tròn HĐ: ${e(m(row.fee_value_unrounded,current.currency))}</small></td><td>${e(q(row.draft_linked_qty,row.uom))}</td><td>${e(q(row.submitted_linked_qty,row.uom))}</td><td>${e(q(row.remaining_reference_qty,row.uom))}</td><td>${Number(row.billable_qty)===0?'Chưa ghi phí Billable cho dòng này':!row.currency_consistent?'Không cộng/trừ tiền khác tiền tệ':row.exceeds_quantity?'Vượt lượng hoặc chưa có dòng duyệt':!row.rates_match?'Đơn giá phí khác bản tham chiếu':'Lượng và đơn giá đang khớp'}</td></tr>`));
    html+='<p class="shd-cmp-muted">Còn theo lượng bản tham chiếu không phải số tiền đã thu hoặc quyền lập hóa đơn. Chỉ phí Billable được tính vào đối chiếu này; bảo hành/goodwill vẫn có giá vốn riêng. Giá trị phí là lượng × giá trước làm tròn hóa đơn, không thay số tiền native.</p>';
    const totals=comparison.invoice_totals||[];
    html+='<h3>Tổng hóa đơn theo từng tiền tệ</h3>'+(totals.length?table('Hóa đơn và công nợ theo tiền tệ',['Tiền tệ','Nháp trước thuế','Đã ghi sổ trước thuế','Tổng HĐ đã ghi sổ','Phân bổ thu tiền','Còn phải thu','Đã hủy'],totals.map(row=>`<tr><td>${e(row.currency)}</td><td>${e(m(row.draft_net,row.currency))}</td><td>${e(m(row.submitted_net,row.currency))}</td><td>${e(m(row.submitted_total,row.currency))}</td><td>${e(m(row.paid_amount,row.currency))}</td><td>${e(m(row.outstanding_amount,row.currency))}</td><td>${e(row.cancelled_count)} hóa đơn</td></tr>`)):'<p>Chưa có hóa đơn trong dữ liệu được phép đọc.</p>');
    return html+'<p class="shd-cmp-muted">Giữ riêng từng tiền tệ. Hóa đơn nháp/đã hủy không được cộng vào tổng đang ghi sổ. Số thu thuộc toàn hóa đơn, không tự phân bổ cho từng khoản phí.</p>';
  }
  function diff(value) {
    if(!value?.available)return warning('Chưa đọc được các dòng hợp lệ để so sánh; xem nguồn gốc, không tính chênh lệch giả.');
    let html=`<p>Tổng lưu: <strong>${e(m(value.old_amount,value.old_currency))} → ${e(m(value.new_amount,value.new_currency))}</strong></p>`;
    html+=value.currency_changed?warning('Hai bản khác tiền tệ; không trừ tổng tiền khi chưa có chính sách quy đổi.'):`<p>Chênh tổng lưu: <strong>${e(m(value.amount_delta,value.new_currency))}</strong></p>`;
    html+=`<p>Hạn: ${e(date(value.old_expires_at))} → ${e(date(value.new_expires_at))}${value.expiry_changed?' · Đã thay đổi hạn':''}</p>`;
    if(value.lines?.length)html+=table('Thay đổi dòng dự toán',['Thay đổi','Vật tư / dịch vụ','Lượng bản đối chiếu','Lượng bản đang xem','Đơn giá bản đối chiếu','Đơn giá bản đang xem'],value.lines.map(row=>`<tr><td>${e({added:'Thêm dòng',removed:'Bỏ dòng',changed:'Đổi dòng'}[row.change]||row.change)}</td><td>${itemLink(row)}</td><td>${row.old_quantity==null?'—':e(q(row.old_quantity,row.uom))}</td><td>${row.new_quantity==null?'—':e(q(row.new_quantity,row.uom))}</td><td>${row.old_rate==null?'—':e(m(row.old_rate,value.old_currency))}</td><td>${row.new_rate==null?'—':e(m(row.new_rate,value.new_currency))}</td></tr>`));
    else html+='<p>Không có thay đổi dòng; vẫn kiểm hạn và tổng lưu riêng.</p>';
    return html;
  }
  function versions(data,viewId) {
    if(!data)return warning('Chưa đọc được phiên bản theo quyền hiện tại; không kết luận chỉ có một bản.');
    const rows=data.estimates||[],selected=rows.find(row=>row.source.name===viewId);
    let html=table('Phiên bản dự toán cùng công việc',['Bản','Quyết định ghi nhận','Tổng lưu','Thời hạn','Quan hệ và quyết định'],rows.map(row=>`<tr><td>${source(row.source)}${row.source.name===viewId?'<small>Đang xem</small>':''}</td><td>${e(estimateStatus(row.status))}${row.approved_by?`<small>Quyết định duyệt lịch sử: tài khoản ${e(row.approved_by)} · ${e(date(row.approved_at))}</small>`:''}</td><td>${e(m(row.amount,row.currency))}</td><td>${e(date(row.expires_at))}</td><td>${row.approval?.is_current?'Công việc đang tham chiếu':'Bản lịch sử'} · ${row.approval?.within_time?'Chưa quá hạn':'Đã quá hạn'}</td></tr>`));
    if(data.has_more_estimates)html+=warning('Chỉ hiển thị50 bản gần nhất; không suy là toàn bộ lịch sử.');
    const alternatives=rows.filter(row=>row.source.name!==viewId);
    if(alternatives.length) {
      const defaultId=selected?.previous_source?.name||alternatives[alternatives.length-1].source.name;
      html+=`<label>So với bản nào?<select class="form-control shd-estimate-compare-picker" aria-label="Chọn bản dự toán đối chiếu" data-view-id="${e(viewId)}">${alternatives.map(row=>`<option value="${e(row.source.name)}"${row.source.name===defaultId?' selected':''}>${e(m(row.amount,row.currency))} · ${e(estimateStatus(row.status))} · ${e(row.source.name)}</option>`).join('')}</select></label><p class="shd-cmp-muted">Từ bản được chọn → bản đang xem. Chênh lệch do server tính; không cộng tổng giữa các phiên bản.</p><div class="shd-estimate-diff" role="status" aria-live="polite">Đang đọc so sánh…</div>`;
    }else html+='<p>Chưa có bản khác được phép đọc để so sánh.</p>';
    return html;
  }
  async function bindVersions(panel) {
    const root=panel.jquery?panel[0]:panel,select=root.querySelector('.shd-estimate-compare-picker'),holder=root.querySelector('.shd-estimate-diff');if(!select||!holder)return;
    let request=0;
    const load=async()=>{
      const turn=++request;holder.textContent='Đang đọc so sánh từ server…';holder.setAttribute('aria-busy','true');
      try {
        const {message}=await frappe.call({method:'smart_helpdesk.finance_queries.compare_estimate_versions',type:'POST',args:{left_estimate:select.value,right_estimate:select.dataset.viewId}});
        if(turn!==request||!holder.isConnected)return;holder.innerHTML=diff(message.data.comparison);
        await window.shd_c_ui.enhance(holder);
      }catch(_){if(turn===request)holder.textContent='Chưa đọc được so sánh. Kiểm quyền/nguồn rồi chọn lại; dữ liệu không thay đổi.';}
      finally{if(turn===request)holder.setAttribute('aria-busy','false');}
    };
    select.addEventListener('change',load);await load();
  }
  window.shd_c_reconciliation={supply,history,approval,finance,versions,diff,bindVersions};
})();
