/* Shared Desk actions. Server permissions and command preconditions remain authoritative. */
(() => {
  if (window.shd_operations) return;
  const labels = {
    register: 'Tạo hồ sơ', activate: 'Duyệt và công bố phiên bản', revoke: 'Thu hồi hiệu lực',
    declare_materials: 'Khai báo vật tư cần chuẩn bị', cancel_service_invoice: 'Duyệt hủy hóa đơn dịch vụ',
    receive_request: 'Tiếp nhận yêu cầu', triage: 'Phân loại và xác nhận quyền lợi', acknowledge: 'Ghi phản hồi khách',
    create_work_order: 'Tạo gói công việc', assign: 'Phân công kỹ thuật viên', start_visit: 'Bắt đầu lượt tác nghiệp',
    finish_visit: 'Kết thúc lượt tác nghiệp', log_time: 'Ghi giờ công', restore: 'Xác nhận khôi phục',
    accept_work: 'Khách nghiệm thu', close_request: 'Đóng yêu cầu', wait: 'Ghi nhận chờ', end_wait: 'Kết thúc chờ',
    classify_callback: 'Phân loại tái phát', correct_restoration: 'Đính chính kết quả khôi phục',
    generate_pm: 'Sinh kỳ bảo trì', postpone_pm: 'Duyệt hoãn bảo trì', complete_pm: 'Ghi kết quả bảo trì',
    classify_finding: 'Phân loại bất thường', search_knowledge: 'Tra cứu tri thức đã duyệt',
    available_stock: 'Kiểm tra tồn khả dụng', reserve: 'Giữ chỗ vật tư', release_reservation: 'Giải phóng vật tư',
    consume: 'Ghi tiêu hao vật tư', transfer_reserved: 'Bàn giao vật tư sang kho khác',
    return_unused_material: 'Trả vật tư chưa dùng', prepare_stock_review: 'Gửi kiểm kê để duyệt',
    review_stock_reconciliation: 'Duyệt nội dung kiểm kê', abandon_draft_invoice: 'Bỏ hóa đơn nháp',
    revise_stock_review: 'Ghi kết quả đếm lại', refresh_purchase_decision: 'Gửi lại nội dung đơn mua để duyệt',
    close_purchase_supply: 'Kết thúc phần đơn mua còn mở',
    create_stock_count: 'Lập nháp kiểm kê vật tư',
    allocate_demand_supply: 'Phân bổ nguồn cho nhu cầu', update_demand_eta: 'Cập nhật ETA cung ứng',
    prepare_supplementary_purchase: 'Chuẩn bị mua bù', approve_supplementary_purchase: 'Duyệt đơn mua bù',
    close_remaining_demand: 'Kết thúc phần nhu cầu còn thiếu', return_rejected_purchase: 'Trả hàng lỗi cho nhà cung cấp',
    create_demand: 'Ghi nhu cầu vật tư', requisition: 'Chuẩn bị đề nghị mua', prepare_purchase_order: 'Chuẩn bị đơn mua',
    approve_purchase_order: 'Duyệt đơn mua đúng nội dung', receive_purchase: 'Nhận và kiểm tra hàng mua',
    propose_estimate: 'Lập dự toán phát sinh', decide_estimate: 'Khách quyết định dự toán',
    reconcile_charge: 'Đối soát khoản phí', prepare_invoice: 'Lập hóa đơn từ nguồn đã đối soát', snapshot_kpis: 'Lập báo cáo theo kỳ'
  };
  const fieldLabels = {
    expected_revision:'Phiên bản đang xem', expected_modified:'Thời điểm sửa đang xem',
    review:'Hồ sơ duyệt kiểm kê', quantities:'Số lượng đếm lại theo dòng',
    counts:'Số lượng kiểm kê thực tế',
    reconciliation:'Phiếu kiểm kê', evidence_refs:'ID các file bằng chứng riêng tư', supply:'Nguồn mua bổ sung',
    purchase_order:'Đơn mua cần nhận', purchase_receipt:'Phiếu nhận hàng nguồn',
    requirements: 'Vật tư cần chuẩn bị', invoice: 'Hóa đơn dịch vụ', selling_price_list: 'Bảng giá bán', auto_revision: 'Tự nối với bản báo cáo trước',
    work_order_id: 'Gói công việc', request: 'Yêu cầu', response: 'Nội dung phản hồi', origin_kind: 'Loại nguồn việc', origin: 'Nguồn việc',
    scope_text: 'Phạm vi công việc', required_for_restoration: 'Bắt buộc để khôi phục', package_key: 'Mã gói việc',
    company: 'Công ty', customer: 'Khách hàng', site: 'Địa điểm', equipment: 'Thiết bị', subject: 'Nội dung yêu cầu',
    reported_at: 'Thời điểm khách báo', received_at: 'Thời điểm đơn vị dịch vụ nhận', occurred_at: 'Thời điểm thực tế',
    service_type: 'Loại dịch vụ', reason: 'Lý do / căn cứ', owner: 'Người chịu trách nhiệm', priority: 'Mức ưu tiên',
    agreement: 'Phiên bản hợp đồng', incident: 'Sự cố', technician: 'Kỹ thuật viên', starts_at: 'Bắt đầu lịch',
    ends_at: 'Kết thúc lịch', required_skill: 'Kỹ năng yêu cầu', visit: 'Lượt tác nghiệp', outcome: 'Kết quả',
    evidence: 'Bằng chứng / ghi nhận', completed: 'Lượt đã hoàn thành công việc', hours: 'Giờ thực tế',
    billable_hours: 'Giờ tính phí', work_kind: 'Loại công', criteria: 'Tiêu chí thử máy', measurements: 'Thông số đo',
    interval: 'Khoảng chờ', eta: 'Dự kiến đáp ứng', original_incident: 'Sự cố gốc', classification: 'Phân loại',
    source_event: 'Sự kiện cần đính chính', plan: 'Kế hoạch PM', period_key: 'Số kỳ (bắt đầu từ 0)',
    occurrence: 'Kỳ bảo trì', new_due: 'Hạn mới', findings: 'Các bất thường',
    finding: 'Bất thường', disposition: 'Hướng xử lý', model: 'Model máy', query: 'Nội dung cần tìm',
    item: 'Vật tư / dịch vụ', warehouse: 'Kho', quantity: 'Số lượng', expires_at: 'Hết hiệu lực lúc',
    reservation: 'Phiếu giữ chỗ', target_warehouse: 'Kho nhận', needed_at: 'Ngày cần hàng', demand: 'Nhu cầu mua',
    supplier: 'Nhà cung cấp', rate: 'Đơn giá', delivery_date: 'Ngày giao dự kiến', binding_hash: 'Mã nội dung được duyệt',
    accepted_quantity: 'Số lượng đạt', rejected_quantity: 'Số lượng không đạt', rejected_warehouse: 'Kho cách ly',
    lines: 'Dòng dự toán', currency: 'Tiền tệ', estimate: 'Dự toán', approve: 'Đồng ý nội dung này',
    source_type: 'Loại nguồn phí', source_name: 'Chứng từ nguồn', billing_policy: 'Chính sách phí', labor_cost_rate: 'Giá vốn giờ công',
    period_start: 'Từ thời điểm', period_end: 'Đến trước thời điểm', as_of: 'Dữ liệu ghi nhận đến', supersedes: 'Bản báo cáo trước',
    record_type: 'Loại hồ sơ', name: 'Mã hồ sơ', status: 'Trạng thái', revision: 'Phiên bản',
    details: 'Chi tiết kỹ thuật', recorded_at: 'Thời điểm ghi nhận', acknowledged_at: 'Đã phản hồi lúc',
    response_due: 'Hạn phản hồi', restoration_due: 'Hạn khôi phục', restored_at: 'Đã khôi phục lúc',
    accepted_at: 'Đã nghiệm thu lúc', closed_at: 'Đã đóng lúc', projection_events: 'Sự kiện hệ thống',
    service_owner: 'Người phụ trách', serial_number: 'Số sê-ri', equipment_code: 'Mã thiết bị',
    title: 'Tiêu đề', description: 'Mô tả', plan_version: 'Phiên bản kế hoạch',
    due_original: 'Hạn bảo trì gốc', due_adjusted: 'Hạn đã điều chỉnh', completed_at: 'Hoàn thành lúc',
    checklist: 'Danh mục kiểm tra', observations: 'Kết quả kiểm tra', interval_days: 'Chu kỳ (ngày)',
    started_at: 'Bắt đầu lúc', ended_at: 'Kết thúc lúc', valid_from: 'Hiệu lực từ', valid_until: 'Hiệu lực đến',
    policy: 'Chính sách', source: 'Nguồn công việc', scope: 'Phạm vi công việc', work_order: 'Gói công việc',
    planned_start: 'Bắt đầu dự kiến', planned_end: 'Kết thúc dự kiến', consumed_quantity: 'Số lượng đã dùng',
    entitlement: 'Quyền lợi dịch vụ', scheduled_start:'Lịch bắt đầu', scheduled_end:'Lịch kết thúc',
    formula_version:'Phiên bản công thức', watermark:'Mốc sự kiện', metrics:'Chỉ số báo cáo',
    source_events:'Các sự kiện nguồn', generation_version:'Phiên bản sinh việc',
    restoration_evidence:'Bằng chứng khôi phục', material_requirements:'Vật tư cần chuẩn bị'
  };
  const links = { company:'Company', customer:'Customer', site:'SHD Site', equipment:'SHD Equipment', request:'SHD Request',
    incident:'SHD Incident', original_incident:'SHD Incident', agreement:'SHD Agreement', owner:'User', technician:'User',
    work_order_id:'SHD Work Order', visit:'SHD Visit', interval:'SHD Wait Interval', source_event:'SHD Event', plan:'SHD PM Plan',
    occurrence:'SHD PM Occurrence', finding:'SHD Finding', item:'Item', warehouse:'Warehouse', target_warehouse:'Warehouse',
    reservation:'SHD Reservation', demand:'SHD Demand', supplier:'Supplier', rejected_warehouse:'Warehouse',
    currency:'Currency', estimate:'SHD Estimate', supersedes:'SHD KPI Snapshot', invoice:'Sales Invoice',
    supply:'SHD Demand Supply', review:'SHD Stock Review', reconciliation:'Stock Reconciliation', purchase_order:'Purchase Order', purchase_receipt:'Purchase Receipt' };
  const actionsByType = {
    'SHD Request':['receive_request','triage','acknowledge','create_work_order','wait','close_request'],
    'SHD Incident':['create_work_order','classify_callback'], 'SHD Work Source':['create_work_order'],
    'SHD Work Order':['declare_materials','reserve','assign','start_visit','propose_estimate','restore','accept_work','create_demand','prepare_invoice','correct_restoration','create_stock_count'],
    'SHD Visit':['start_visit','finish_visit','log_time','consume'], 'SHD Time Log':['reconcile_charge'],
    'SHD Material Use':['reconcile_charge'], 'SHD Wait Interval':['end_wait'],
    'SHD Agreement':['activate','revoke'], 'SHD PM Plan':['activate','generate_pm','revoke'],
    'SHD PM Occurrence':['generate_pm','complete_pm','postpone_pm'], 'SHD Finding':['classify_finding'],
    'SHD Reservation':['available_stock','reserve','transfer_reserved','consume','release_reservation','return_unused_material'],
    'SHD Demand':['create_demand','requisition','prepare_purchase_order','approve_purchase_order','receive_purchase',
      'allocate_demand_supply','update_demand_eta','prepare_supplementary_purchase','close_remaining_demand','close_purchase_supply'],
    'SHD Demand Supply':['approve_supplementary_purchase','refresh_purchase_decision'],
    'SHD Stock Review':['review_stock_reconciliation','revise_stock_review'],
    'Sales Invoice':['abandon_draft_invoice','cancel_service_invoice'],
    'Purchase Receipt':['return_rejected_purchase'], 'Stock Reconciliation':['prepare_stock_review'],
    'SHD Estimate':['propose_estimate','decide_estimate'], 'SHD Charge':['reconcile_charge','prepare_invoice','cancel_service_invoice'],
    'SHD Knowledge':['activate','search_knowledge','revoke'], 'SHD KPI Snapshot':['snapshot_kpis'],
    'SHD Access Grant':['revoke'], 'SHD Contact Authority':['revoke'], 'SHD Technician':['revoke'],
    'SHD Equipment':['revoke'], 'SHD Compatibility':['revoke']
  };
  const selects = { origin_kind:['INCIDENT','SERVICE_REQUEST','PM_OCCURRENCE'], service_type:['Repair','Consultation','PM'],
    priority:['Low','Medium','High','Urgent'], classification:['Callback','Related','New'], disposition:['Monitor','Repair','No fault'],
    work_kind:['Labor','Travel','Waiting'], source_type:['Material','Time'], billing_policy:['Warranty','Billable','Goodwill'] };
  const tables = {
    counts: [{fieldname:'item',fieldtype:'Link',options:'Item',label:'Vật tư',reqd:1,in_list_view:1},
      {fieldname:'warehouse',fieldtype:'Link',options:'Warehouse',label:'Kho kiểm kê',reqd:1,in_list_view:1},
      {fieldname:'quantity',fieldtype:'Float',label:'Lượng thực tế',reqd:1,in_list_view:1}],
    quantities: [{fieldname:'row',fieldtype:'Data',label:'ID dòng kiểm kê',reqd:1,in_list_view:1},
      {fieldname:'quantity',fieldtype:'Float',label:'Lượng đếm thật',reqd:1,in_list_view:1}],
    requirements: [{fieldname:'item',fieldtype:'Link',options:'Item',label:'Vật tư',reqd:1,in_list_view:1},
      {fieldname:'warehouse',fieldtype:'Link',options:'Warehouse',label:'Kho',reqd:1,in_list_view:1},
      {fieldname:'quantity',fieldtype:'Float',label:'Số lượng',reqd:1,in_list_view:1}],
    lines: [{fieldname:'item',fieldtype:'Link',options:'Item',label:'Vật tư / dịch vụ',reqd:1,in_list_view:1},
      {fieldname:'quantity',fieldtype:'Float',label:'Số lượng',reqd:1,in_list_view:1}, {fieldname:'rate',fieldtype:'Currency',label:'Đơn giá',reqd:1,in_list_view:1}],
    measurements: [{fieldname:'metric',fieldtype:'Data',label:'Chỉ tiêu',reqd:1,in_list_view:1},
      {fieldname:'value',fieldtype:'Float',label:'Giá trị',in_list_view:1}, {fieldname:'unit',fieldtype:'Data',label:'Đơn vị',reqd:1,in_list_view:1}],
    observations: [{fieldname:'key',fieldtype:'Data',label:'Mã checklist',reqd:1,in_list_view:1},
      {fieldname:'result',fieldtype:'Select',options:'Passed\nAbnormal\nNot applicable\nNot performed',label:'Kết quả',reqd:1,in_list_view:1,default:'Passed'},
      {fieldname:'value',fieldtype:'Float',label:'Giá trị',in_list_view:1}, {fieldname:'unit',fieldtype:'Data',label:'Đơn vị',in_list_view:1},
      {fieldname:'reason',fieldtype:'Data',label:'Lý do'}],
    findings: [{fieldname:'description',fieldtype:'Data',label:'Bất thường',reqd:1,in_list_view:1},
      {fieldname:'severity',fieldtype:'Select',options:'Low\nMedium\nHigh\nUrgent',label:'Mức ảnh hưởng',reqd:1,in_list_view:1,default:'Medium'},
      {fieldname:'service_owner',fieldtype:'Link',options:'User',label:'Người theo tiếp',reqd:1,in_list_view:1},
      {fieldname:'due_at',fieldtype:'Datetime',label:'Hạn xử lý',reqd:1}]
  };
  const cleanRows = (rows, fields) => (rows || []).map(row => Object.fromEntries(fields.map(f => [f.fieldname, row[f.fieldname] ?? null])));

  const statusLabels = {
    Received: 'Mới tiếp nhận', Triage: 'Đang phân loại', Ready: 'Đã phân loại', Active: 'Đang xử lý',
    Planned: 'Chờ phân công', Assigned: 'Đã phân công', 'In progress': 'Đang thực hiện',
    Restored: 'Đã khôi phục', Accepted: 'Đã nghiệm thu', 'Technically complete': 'Hoàn tất kỹ thuật',
    'Customer accepted': 'Khách đã nghiệm thu', Closed: 'Đã đóng', Cancelled: 'Đã hủy', Rejected: 'Đã từ chối',
    Started: 'Đang tác nghiệp', Completed: 'Đã hoàn thành', Incomplete: 'Chưa hoàn thành',
    Scheduled: 'Đã lên lịch', Open: 'Mới phát hiện', Monitoring: 'Đang theo dõi',
    'Repair pending': 'Chờ sửa chữa', Reviewed: 'Đã xử lý', Revoked: 'Đã thu hồi',
    Draft: 'Bản nháp', Provisional: 'Báo cáo tạm', Held: 'Đang giữ chỗ', Consumed: 'Đã xuất dùng',
    Passed: 'Đạt', Abnormal: 'Bất thường', 'Not applicable': 'Không áp dụng', 'Not performed': 'Chưa thực hiện',
    Urgent: 'Khẩn cấp', High: 'Cao', Medium: 'Trung bình', Low: 'Thấp',
    Repair:'Sửa chữa', Consultation:'Tư vấn', PM:'Bảo trì định kỳ',
    INCIDENT:'Sự cố', SERVICE_REQUEST:'Yêu cầu dịch vụ', PM_OCCURRENCE:'Kỳ bảo trì',
    Callback:'Tái phát', Related:'Có liên quan', New:'Sự cố mới', Monitor:'Theo dõi', 'No fault':'Không phát hiện lỗi',
    Labor:'Lao động', Travel:'Di chuyển', Waiting:'Chờ', Material:'Vật tư', Time:'Giờ công',
    Warranty:'Bảo hành', Billable:'Tính phí', Goodwill:'Hỗ trợ miễn phí'
  };
  const statusLabel = value => statusLabels[value] || value || '';
  let commandsInFlight = 0;

  function ensureWorkspaceStyles() {
    if (document.getElementById('shd-workspace-styles')) return;
    const style = document.createElement('style');
    style.id = 'shd-workspace-styles';
    style.textContent = `
      .shd-workspace .modal-content { color:#0F172A; font-family:Inter,sans-serif; border:1px solid #E2E8F0; border-radius:12px; }
      .shd-workspace .modal-header,.shd-workspace .modal-footer { background:#F8FAFC; gap:8px; }
      .shd-workspace .modal-header { position:sticky; top:0; z-index:3; }
      .shd-workspace .modal-title { font-size:16px; font-weight:600; }
      .shd-workspace .modal-footer { position:sticky; bottom:0; z-index:3; }
      .shd-workspace .btn-primary { background:#1D4ED8 !important; border-color:#1D4ED8 !important; color:#fff !important; }
      .shd-workspace .btn-primary:hover { background:#1E40AF !important; }
      .shd-record-page .primary-action { background:#1D4ED8 !important; border-color:#1D4ED8 !important; color:#fff !important; }
      .shd-workspace .btn,.shd-record-summary { border-radius:8px; }
      .shd-workspace .shd-tech-card { border-color:#E2E8F0; border-radius:12px; }
      .shd-workspace code,.shd-workspace .shd-record-id { font-family:'JetBrains Mono',monospace; }
      .shd-workspace .shd-sla-table-wrap th:last-child,.shd-workspace .shd-sla-table-wrap td:last-child { position:sticky; right:0; background:#fff; min-width:156px; box-shadow:-1px 0 #E2E8F0; z-index:1; }
      .shd-workspace .shd-sla-table-wrap th:last-child { background:#F1F5F9; z-index:2; }
      .shd-workspace .shd-case-subject { margin-top:4px; min-width:180px; max-width:260px; white-space:normal; color:#0F172A; }
      .shd-workspace .shd-technical { margin:8px 0; color:#475569; font-size:12px; }
      .shd-workspace .shd-technical summary { cursor:pointer; font-weight:500; }
      .shd-record-summary { padding:12px 16px; margin:12px 16px; background:#F8FAFC; border:1px solid #E2E8F0; color:#0F172A; }
      .shd-record-summary strong { display:block; font-size:16px; margin-bottom:4px; }
      .shd-tech-step { cursor:pointer; background:transparent; text-align:left; }
      .shd-tech-step:focus-visible { outline:2px solid #1D4ED8; outline-offset:2px; }
      .shd-workspace [data-section] { scroll-margin-top:88px; }
      @media(max-width:767px) {
        .shd-workspace .modal-footer .btn { min-height:40px; }
        .shd-workspace .shd-sla-table-wrap { overflow-x:hidden !important; }
        .shd-workspace .shd-sla-table-wrap table,.shd-workspace .sla-table-body { display:block; width:100%; }
        .shd-workspace .shd-sla-table-wrap thead { display:none; }
        .shd-workspace .sla-table-body tr { display:grid; grid-template-columns:1fr 1fr; gap:8px; padding:12px; border-bottom:1px solid #E2E8F0; }
        .shd-workspace .sla-table-body td { min-width:0; padding:0 !important; border:0; white-space:normal; overflow-wrap:anywhere; }
        .shd-workspace .sla-table-body td::before { content:attr(data-label); display:block; color:#475569; font-size:11px; }
        .shd-workspace .sla-table-body td:first-child,.shd-workspace .sla-table-body td:last-child { grid-column:1/-1; }
        .shd-workspace .sla-table-body td:last-child { position:static; box-shadow:none; min-width:0; text-align:left !important; grid-row:2; }
        .shd-workspace .sla-table-body td:last-child .btn { min-height:36px; padding:6px 8px; }
        .shd-workspace .sla-table-body td:nth-child(2),.shd-workspace .sla-table-body td:nth-child(4),.shd-workspace .sla-table-body td:nth-child(7) { display:none; }
        .shd-workspace .shd-sla-pagination { flex-wrap:wrap; gap:8px; }
        .shd-workspace .shd-sla-pagination > div { flex-wrap:wrap; gap:8px !important; }
      }
    `;
    document.head.appendChild(style);
  }

  // Keep the parent workspace intact when opening a child, and guard unsubmitted work.
  function workspaceDialog(options) {
    ensureWorkspaceStyles();
    const parent = [...frappe.ui.open_dialogs].reverse().find(d => d.shdWorkspace && d.display);
    const route = frappe.get_route_str();
    const dialog = new frappe.ui.Dialog({
      ...options, static:false, secondary_action_label:parent ? 'Quay lại' : 'Đóng',
      secondary_action:() => dialog.hide()
    });
    dialog.shdWorkspace = true;
    dialog.shdParent = parent;
    dialog.$wrapper.addClass('shd-workspace');
    // A backdrop click must not silently discard a checklist or an assignment draft.
    dialog.$wrapper.modal({backdrop:'static', keyboard:false, show:false});
    const show = dialog.show.bind(dialog);
    const hide = dialog.hide.bind(dialog);
    dialog.shdRawShow = show;
    dialog.shdRawHide = hide;
    dialog.show = () => {
      if (parent && parent.display) {
        parent.shdSuspended = true;
        parent.$wrapper.one('hidden.bs.modal.shd-child', show);
        parent.shdRawHide();
      } else show();
    };
    dialog.hide = () => {
      if (commandsInFlight) return;
      if (dialog.shdDirty) {
        const confirmation = frappe.confirm('Có nội dung chưa gửi. Đóng màn hình sẽ bỏ nội dung này. Bạn muốn đóng?', () => {
          dialog.shdDirty = false;
          // Let the confirmation leave Frappe's dialog stack before closing its parent.
          confirmation.$wrapper.one('hidden.bs.modal.shd-discard', hide);
        }, null, 'Đóng và bỏ nội dung', 'Tiếp tục nhập');
        confirmation.set_title('Có nội dung chưa gửi');
        confirmation.$wrapper.addClass('shd-workspace');
      } else hide();
    };
    dialog.on_hide = () => {
      if (!dialog.shdSuspended && !dialog.shdNavigating && parent) {
        dialog.$wrapper.one('hidden.bs.modal.shd-parent', () => {
          if (frappe.get_route_str() === route) {
            parent.shdSuspended = false;
            parent.shdRawShow();
          }
        });
      }
    };
    dialog.$wrapper[0].addEventListener('keydown', event => {
      if (event.key !== 'Escape' || frappe.ui.open_dialogs.at(-1) !== dialog || event.target.getAttribute?.('aria-expanded') === 'true') return;
      event.preventDefault();
      event.stopPropagation();
      dialog.hide();
    }, true);
    dialog.$body.on('input change', '[data-section] input,[data-section] textarea,[data-section] select,[class*="form-assign-"]', event => {
      if (event.originalEvent) dialog.shdDirty = true;
    });
    return dialog;
  }

  function leaveWorkspace(dialog) {
    for (let d = dialog; d; d = d.shdParent) {
      d.shdNavigating = true;
      d.shdRawHide();
    }
  }

  function updateNotificationBadge(count) {
    const views = [frappe.app?.sidebar?.notifications, frappe.app?.body_sidebar?.notifications,
      frappe.ui?.toolbar?.notifications, window.cur_page?.page?.sidebar?.notifications];
    for (const notifications of views) notifications?.tabs?.notifications?.update_count_badge?.(count);
    // Frappe can have more than one sidebar instance after switching applications.
    $('.sidebar-notification-count').text(count > 99 ? '99+' : count)
      .attr('aria-label', `${count} thông báo chưa đọc`).toggleClass('hidden', count === 0);
    frappe.boot.shd_unread_count = count;
  }

  frappe.realtime?.on('shd_notification_read', event => {
    if (Number.isFinite(event?.unread_count)) updateNotificationBadge(event.unread_count);
  });

  function commandDialog(options) {
    ensureWorkspaceStyles();
    const dialog = new frappe.ui.Dialog(options);
    dialog.$wrapper.addClass('shd-workspace shd-command-dialog');
    const getValues = dialog.get_values.bind(dialog);
    dialog.get_values = (ignoreErrors, checkInvalid) => {
      const values = getValues(true, checkInvalid);
      if (ignoreErrors || !values) return values;
      const missing = Object.values(dialog.fields_dict).filter(field => {
        if (!field.df.reqd || !field.get_value) return false;
        const value = field.get_value();
        return is_null(typeof value === 'string' ? strip_html(value) : value);
      });
      if (missing.length) {
        frappe.msgprint({title:'Thiếu thông tin bắt buộc', indicator:'orange',
          message:'Vui lòng nhập: ' + missing.map(field => frappe.utils.escape_html(field.df.label)).join(', ')});
        return null;
      }
      return values;
    };
    return dialog;
  }

  function extractServerError(err) {
    const src = (err && err.responseJSON) ? err.responseJSON : err;
    if (src && src._server_messages) {
      try {
        const msgs = JSON.parse(src._server_messages);
        const first = JSON.parse(msgs[0]);
        if (first && first.message) return first.message;
      } catch (e) { /* ignore parse failure */ }
    }
    if (src && src.message) return src.message;
    if (src && src.exception) return String(src.exception).split('\n')[0];
    if (err && err.message) return err.message;
    if (src && src.exc_type) return `${src.exc_type}`;
    return 'Không có quyền truy cập hoặc lỗi xử lý trên máy chủ';
  }

  async function executeCommand(command, payload, idempotencyKey, freezeMessage) {
    commandsInFlight++;
    if (frappe.dom && frappe.dom.freeze) frappe.dom.freeze(freezeMessage || 'Đang ghi nhận nghiệp vụ…');
    try {
      const resp = await fetch('/api/method/smart_helpdesk.api.execute', {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
          'X-Frappe-CSRF-Token': frappe.csrf_token || ''
        },
        body: JSON.stringify({ command, payload, idempotency_key: idempotencyKey })
      });
      const body = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        const msg = extractServerError(body);
        const err = new Error(msg);
        err._server_messages = body._server_messages;
        err.exc_type = body.exc_type;
        throw err;
      }
      const receipt = body.message;
      if (!receipt || typeof receipt.doctype !== 'string' || !receipt.doctype ||
          typeof receipt.name !== 'string' || !receipt.name) {
        throw new Error('Chưa nhận được xác nhận từ máy chủ. Hãy thử lại với cùng dữ liệu.');
      }
      return body;
    } finally {
      commandsInFlight--;
      if (frappe.dom && frappe.dom.unfreeze) frappe.dom.unfreeze();
    }
  }

  function commandIntent() {
    let pending;
    return {
      key(command, payload) {
        const signature = JSON.stringify({ command, payload });
        if (pending?.signature !== signature) {
          pending = { signature, key: crypto.randomUUID() };
        }
        return pending.key;
      },
      clear() {
        pending = null;
      }
    };
  }

  async function submit(command, payload, intent, dialog, refresh, {stayOnPage = false} = {}) {
    if (dialog.shdSubmitting) return;
    dialog.shdSubmitting = true;
    const button = dialog.get_primary_btn();
    button.prop('disabled', true);
    try {
      const response = await executeCommand(command, payload, intent.key(command, payload), 'Đang ghi nhận nghiệp vụ…');
      intent.clear();
      dialog.shdDirty = false;
      dialog.hide();
      const record = response.message;
      if (record && record.doctype && record.name) {
        frappe.show_alert({
          message: 'Đã ghi nhận: ' + (labels[command] || command) + ' (' + frappe.utils.escape_html(stayOnPage ? record.name : (record.status || record.name)) + ')',
          indicator: 'green'
        });
        if (!stayOnPage && window.cur_frm && cur_frm.doc && cur_frm.doc.doctype === record.doctype && cur_frm.doc.name === record.name) {
          cur_frm.reload_doc();
        } else if (!stayOnPage) {
          frappe.set_route('Form', record.doctype, record.name);
        }
      } else {
        frappe.msgprint({
          title: 'Kết quả',
          message: '<pre style="white-space:pre-wrap">' + frappe.utils.escape_html(JSON.stringify(record, null, 2)) + '</pre>'
        });
      }
      if (refresh) refresh(record);
    } catch (err) {
      let errDetail = 'Thao tác không thành công';
      if (err && err.message) {
        errDetail = err.message;
      } else if (err && err._server_messages) {
        try {
          const msgs = JSON.parse(err._server_messages);
          errDetail = JSON.parse(msgs[0]).message || msgs[0];
        } catch(e) {
          errDetail = err._server_messages;
        }
      }
      frappe.msgprint({
        title: 'Lỗi ghi nhận nghiệp vụ',
        indicator: 'red',
        message: frappe.utils.escape_html(errDetail)
      });
    } finally {
      dialog.shdSubmitting = false;
      button.prop('disabled', false);
    }
  }

  function addHoursStr(baseStr, hours) {
    const dt = new Date(String(baseStr).replace(' ', 'T'));
    if (Number.isNaN(dt.getTime())) return baseStr;
    dt.setHours(dt.getHours() + hours);
    const pad = n => String(n).padStart(2, '0');
    return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())} ${pad(dt.getHours())}:${pad(dt.getMinutes())}:${pad(dt.getSeconds())}`;
  }

  function argumentField(arg, current) {
    const name = arg.name;
    const now = frappe.datetime ? frappe.datetime.now_datetime() : new Date().toISOString().slice(0, 19).replace('T', ' ');
    let field = { fieldname: name, label: fieldLabels[name] || name, reqd: arg.required, default: arg.default };

    if (links[name]) Object.assign(field, { fieldtype: 'Link', options: links[name] });
    else if (selects[name]) Object.assign(field, { fieldtype: 'Select', options: selects[name].map(value => ({value, label:statusLabel(value)})) });
    else if (tables[name]) Object.assign(field, { fieldtype: 'Table', fields: tables[name].map(df => df.fieldtype === 'Select'
      ? {...df, options:df.options.split('\n').map(value => ({value, label:statusLabel(value)}))} : df), in_place_edit: true, data: [] });
    else if (['approve', 'completed', 'required_for_restoration', 'auto_revision'].includes(name)) Object.assign(field, { fieldtype: 'Check', reqd: 0 });
    else if (name.endsWith('_at') || ['as_of', 'starts_at', 'ends_at', 'period_start', 'period_end'].includes(name)) field.fieldtype = 'Datetime';
    else if (['delivery_date', 'new_due'].includes(name)) field.fieldtype = 'Date';
    else if (['hours', 'billable_hours', 'rate', 'labor_cost_rate'].includes(name)) field.fieldtype = 'Float';
    else field.fieldtype = ['reason', 'evidence', 'criteria', 'outcome', 'scope_text', 'response', 'subject'].includes(name) ? 'Small Text' : 'Data';

    if (name === 'needed_at') field.fieldtype = 'Date';
    if (name === 'evidence_refs') Object.assign(field, {fieldtype:'Code', options:'JSON'});
    if (name === 'selling_price_list') field.description = 'Nhập tên bảng giá bán hoặc để trống để dùng bảng giá mặc định.';
    if (name === 'expected_revision') {
      field.fieldtype = 'Int';
      if (current?.revision != null) field.default = current.revision;
    }

    // Sensible defaults for timestamps and operational fields
    if (name.endsWith('_at') && !field.default) field.default = now;
    if (name === 'starts_at' && !field.default) field.default = now;
    if (name === 'ends_at' && !field.default) {
      field.default = addHoursStr(now, 2);
    }
    if (name === 'owner' && !field.default) field.default = frappe.session ? frappe.session.user : '';
    if (name === 'package_key' && !field.default) field.default = 'MAIN';
    if (name === 'required_for_restoration') field.default = 1;
    if (name === 'completed') field.default = 1;
    if (name === 'auto_revision') field.default = 1;
    if (name === 'service_type' && !field.default) field.default = 'Repair';
    if (name === 'priority' && !field.default) field.default = 'Medium';
    if (name === 'work_kind' && !field.default) field.default = 'Labor';
    if (name === 'disposition' && !field.default) field.default = 'Repair';
    if (name === 'currency' && !field.default) field.default = 'VND';

    if (current && (links[name] === current.doctype)) field.default = current.name;
    else if (current && current[name] != null && typeof current[name] !== 'object') field.default = current[name];

    if (name === 'work_order_id' && current) field.default ||= current.work_order || current.custom_shd_work_order;
    if (current?.details && (name === 'binding_hash' || name === 'expected_modified')) {
      const details = typeof current.details === 'string' ? JSON.parse(current.details) : current.details;
      if (name === 'binding_hash') field.default ||= details?.purchase_binding_hash;
      if (name === 'expected_modified' && ['SHD Stock Review','SHD Demand Supply'].includes(current.doctype)) {
        field.default = details?.native_modified;
      }
    }
    // Frappe's Datetime control validates second precision for dialog defaults.
    if (field.fieldtype === 'Datetime' && typeof field.default === 'string') {
      field.default = field.default.replace(/^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\.\d{1,6}$/, '$1');
    }
    return field;
  }

  async function openCommand(current, refresh, options = {}) {
    const catalog = options.catalog || (await frappe.call('smart_helpdesk.api.catalog')).message;
    const relevant = current ? catalog.filter(c=>(actionsByType[current.doctype]||[]).includes(c.command)) : catalog.filter(c=>c.command!=='register');
    if(!relevant.length) {
      frappe.msgprint('Không có thao tác phù hợp với vai trò và loại hồ sơ này.');
      return;
    }
    function openFields(selected) {
    const intent = commandIntent();
    const fields = selected.arguments.map(arg=>argumentField(arg,current));
    if (selected.command === 'close_purchase_supply') {
      const order = fields.find(field => field.fieldname === 'purchase_order');
      Object.assign(order, {fieldtype:'Data', options:undefined, label:'Đơn mua cần kết thúc'});
    }
    const confirmation = options.command && {
      close_request: {key: 'request', note: 'reason', label: 'Lý do đóng yêu cầu', action: 'Đóng yêu cầu'},
      accept_work: {key: 'work_order_id', note: 'evidence', label: 'Xác nhận hoặc bằng chứng của khách', action: 'Ghi nhận nghiệm thu'}
    }[selected.command];
    if (confirmation) {
      fields.find(field => field.fieldname === confirmation.key).read_only = 1;
      fields.find(field => field.fieldname === confirmation.note).label = confirmation.label;
    }

    // Intelligent prefill for create_work_order
    if (current && selected.command === 'create_work_order') {
      const kinds = {'SHD Incident':'INCIDENT','SHD Request':'SERVICE_REQUEST','SHD PM Occurrence':'PM_OCCURRENCE'};
      if (kinds[current.doctype]) {
        const kindField = fields.find(f=>f.fieldname==='origin_kind');
        const originField = fields.find(f=>f.fieldname==='origin');
        if (kindField) kindField.default = current.incident ? 'INCIDENT' : kinds[current.doctype];
        if (originField) originField.default = current.incident || current.name;
      }
      if (current.subject) {
        const scopeField = fields.find(f=>f.fieldname==='scope_text');
        if (scopeField && !scopeField.default) scopeField.default = current.subject;
      }
    }

    // Auto prefill generic record_type and name for commands operating on current doc
    if (current && fields.some(f=>f.fieldname==='record_type')) {
      fields.find(f=>f.fieldname==='record_type').default = current.doctype;
      fields.find(f=>f.fieldname==='name').default = current.name;
    }

    const dialog = commandDialog({
      title: labels[selected.command] || selected.command,
      fields,
      size: 'large',
      primary_action_label: confirmation?.action || 'Ghi nhận',
      async primary_action(payload){
        for(const name of Object.keys(tables)) {
          if(payload[name]) payload[name] = cleanRows(payload[name], tables[name]);
        }
        for(const name of ['approve','completed','required_for_restoration','auto_revision']) {
          if(name in payload) payload[name] = Boolean(payload[name]);
        }
        if(selected.command==='finish_visit') {
          payload.evidence = { note: payload.evidence };
        }
        if (payload.evidence_refs) {
          try {
            payload.evidence_refs = JSON.parse(payload.evidence_refs);
          } catch {
            frappe.msgprint('Nhập bằng chứng theo định dạng JSON.');
            return;
          }
        }
        await submit(selected.command, payload, intent, dialog, refresh, options);
      }
    });

    // Preload PM checklist template observations when completing a PM occurrence
    if (current && selected.command === 'complete_pm' && current.plan) {
      frappe.db.get_value('SHD PM Plan', current.plan, 'checklist').then(r => {
        if (r && r.message && r.message.checklist) {
          let cl = r.message.checklist;
          if (typeof cl === 'string') {
            try { cl = JSON.parse(cl); } catch(e) {}
          }
          if (Array.isArray(cl)) {
            const obsField = dialog.get_field('observations');
            if (obsField && (!obsField.df.data || obsField.df.data.length === 0)) {
              obsField.df.data = cl.map(item => ({
                key: item.key,
                unit: item.unit || '',
                result: 'Passed',
                value: null,
                reason: ''
              }));
              obsField.refresh();
            }
          }
        }
      });
    }

    dialog.show();
    }
    if (options.command) {
      const selected = relevant.find(c => c.command === options.command);
      if (selected) openFields(selected);
      return;
    }
    const choose = commandDialog({
      title: 'Thao tác nghiệp vụ',
      fields: [{
        fieldname: 'command', label: 'Thao tác', fieldtype: 'Select',
        options: relevant.map(c=>({value:c.command,label:labels[c.command]||c.command})), reqd: 1
      }],
      primary_action_label: 'Tiếp tục',
      primary_action(values) {
        choose.hide();
        openFields(relevant.find(c => c.command === values.command));
      }
    });
    choose.show();
  }

  function openIntake(config, onSaved) {
    const fields = Object.fromEntries(config.arguments.map(arg => [arg.name, argumentField(arg)]));
    const intent = commandIntent();
    let scope;
    fields.site.label = 'Địa điểm của khách hàng';
    fields.site.onchange = async () => {
      const site = dialog.get_value('site');
      dialog.get_field('site').set_description('');
      const summary = dialog.get_field('scope_summary').$wrapper;
      scope = null;
      if (dialog.get_value('equipment')) await dialog.set_value('equipment', '');
      if (!site) {
        summary.empty();
        return;
      }
      summary.text('Đang tra khách hàng của địa điểm…');
      try {
        const doc = await frappe.db.get_doc('SHD Site', site);
        if (dialog.get_value('site') !== site) return;
        scope = doc;
        summary.text(`${doc.title || doc.name} · Khách hàng ${doc.customer} · ${doc.company}`);
      } catch {
        if (dialog.get_value('site') === site) summary.text('Không đọc được địa điểm. Chọn lại địa điểm để tiếp tục.');
      }
    };
    fields.equipment.depends_on = 'site';
    fields.subject.label = 'Nội dung khách báo';
    const dialog = workspaceDialog({
      title: 'Tiếp nhận yêu cầu',
      size: 'large',
      fields: [
        {fieldtype: 'Section Break', label: 'Khách báo gì?'},
        fields.subject, fields.service_type, fields.site, {fieldtype: 'HTML', fieldname: 'scope_summary'}, fields.equipment,
        {fieldtype: 'Section Break', label: 'Đơn vị dịch vụ nhận khi nào?'},
        fields.reported_at, fields.received_at
      ],
      secondary_action_label: 'Hủy',
      primary_action_label: 'Lưu yêu cầu',
      async primary_action(payload) {
        if (scope?.name !== payload.site) {
          dialog.get_field('site').set_description('Chọn địa điểm và chờ hiện tên khách hàng.');
          return;
        }
        payload.subject = payload.subject.trim();
        const invalidSubject = !payload.subject;
        if (invalidSubject || payload.received_at < payload.reported_at) {
          const field = dialog.get_field(invalidSubject ? 'subject' : 'received_at');
          field.df.description = invalidSubject
            ? 'Nhập nội dung khách báo.'
            : 'Giờ đơn vị dịch vụ nhận phải bằng hoặc sau giờ khách báo.';
          field.set_description();
          field.$input.trigger('focus');
          return;
        }
        dialog.get_field('subject').set_description('');
        const receiptField = dialog.get_field('received_at');
        receiptField.df.description = '';
        receiptField.set_description();
        await submit('receive_request', {...payload, customer: scope.customer, company: scope.company},
          intent, dialog, onSaved, {stayOnPage: true});
      }
    });
    dialog.set_query('equipment', () => ({filters: {site: dialog.get_value('site') || ''}}));
    dialog.$body.on('input change awesomplete-selectcomplete', '[data-fieldname] :input', event => {
      if (event.originalEvent) dialog.shdDirty = true;
    });
    dialog.set_secondary_action_label('Hủy');
    dialog.show();
  }

  async function openMaster(refresh) {
    const {message:catalog} = await frappe.call('smart_helpdesk.api.master_catalog');
    const choose = commandDialog({
      title: 'Tạo hồ sơ nghiệp vụ',
      fields: [{
        fieldname: 'type', fieldtype: 'Select', label: 'Loại hồ sơ',
        options: Object.keys(catalog), reqd: 1
      }],
      primary_action_label: 'Tiếp tục',
      primary_action(values){
        choose.hide();
        const recordType = values.type;
        const intent = commandIntent();
        const fields = catalog[recordType].map(f=>({
          ...f,
          fieldtype: f.fieldtype === 'JSON' ? 'Code' : f.fieldtype,
          options: f.fieldtype === 'JSON' ? 'JSON' : f.options
        }));
        const dialog = commandDialog({
          title: 'Tạo ' + recordType,
          fields,
          size: 'large',
          primary_action_label: 'Lưu hồ sơ',
          async primary_action(input){
            const payload = { ...input };
            for(const f of catalog[recordType]) {
              if(f.fieldtype==='JSON' && payload[f.fieldname]) {
                payload[f.fieldname] = JSON.parse(payload[f.fieldname]);
              }
            }
            await submit('register', { record_type: recordType, values: payload }, intent, dialog, refresh);
          }
        });
        dialog.show();
      }
    });
    choose.show();
  }

  async function openSlaQueue(refreshParent) {
    let currentPage = 1;
    let pageLength = 15;
    let activeSlaStatus = '';
    let currentFilters = {
      status: '',
      priority: '',
      customer: '',
      site: '',
      owner: '',
      search: ''
    };

    const dialog = workspaceDialog({
      title: 'Hàng đợi SLA & ETA — Tiếp nhận & Điều phối',
      size: 'extra-large'
    });

    const $wrapper = $(`
      <div class="shd-sla-queue-container" style="font-family: Inter, sans-serif; color: #0F172A; display: flex; flex-direction: column; gap: 14px;">
        <!-- KPI Cards Row -->
        <div class="shd-sla-kpis" style="display: flex; gap: 8px; flex-wrap: wrap;">
          <div class="shd-kpi-card" data-sla="" style="flex: 1; min-width: 95px; padding: 10px 12px; background: #FFFFFF; border: 2px solid #E2E8F0; border-radius: 8px; cursor: pointer; text-align: center; transition: all 0.15s ease;">
            <div style="font-size: 11px; text-transform: uppercase; font-weight: 600; color: #64748B; font-family: 'JetBrains Mono', monospace;">Tất cả ca</div>
            <div class="kpi-count kpi-total" style="font-size: 20px; font-weight: 700; color: #0F172A; margin-top: 2px;">-</div>
          </div>
          <div class="shd-kpi-card" data-sla="overdue_response" style="flex: 1; min-width: 115px; padding: 10px 12px; background: #FEF2F2; border: 1px solid #FECACA; border-radius: 8px; cursor: pointer; text-align: center; transition: all 0.15s ease;">
            <div style="font-size: 11px; text-transform: uppercase; font-weight: 600; color: #DC2626; font-family: 'JetBrains Mono', monospace;">Trễ phản hồi</div>
            <div class="kpi-count kpi-overdue_response" style="font-size: 20px; font-weight: 700; color: #DC2626; margin-top: 2px;">-</div>
          </div>
          <div class="shd-kpi-card" data-sla="overdue_restoration" style="flex: 1; min-width: 115px; padding: 10px 12px; background: #FEF2F2; border: 1px solid #FECACA; border-radius: 8px; cursor: pointer; text-align: center; transition: all 0.15s ease;">
            <div style="font-size: 11px; text-transform: uppercase; font-weight: 600; color: #DC2626; font-family: 'JetBrains Mono', monospace;">Trễ khôi phục</div>
            <div class="kpi-count kpi-overdue_restoration" style="font-size: 20px; font-weight: 700; color: #DC2626; margin-top: 2px;">-</div>
          </div>
          <div class="shd-kpi-card" data-sla="due_soon" style="flex: 1; min-width: 105px; padding: 10px 12px; background: #FFFBEB; border: 1px solid #FDE68A; border-radius: 8px; cursor: pointer; text-align: center; transition: all 0.15s ease;">
            <div style="font-size: 11px; text-transform: uppercase; font-weight: 600; color: #B45309; font-family: 'JetBrains Mono', monospace;">Sắp đến hạn</div>
            <div class="kpi-count kpi-due_soon" style="font-size: 20px; font-weight: 700; color: #B45309; margin-top: 2px;">-</div>
          </div>
          <div class="shd-kpi-card" data-sla="on_wait" style="flex: 1; min-width: 95px; padding: 10px 12px; background: #FEF9C3; border: 1px solid #FEF08A; border-radius: 8px; cursor: pointer; text-align: center; transition: all 0.15s ease;">
            <div style="font-size: 11px; text-transform: uppercase; font-weight: 600; color: #A16207; font-family: 'JetBrains Mono', monospace;">Đang chờ</div>
            <div class="kpi-count kpi-on_wait" style="font-size: 20px; font-weight: 700; color: #A16207; margin-top: 2px;">-</div>
          </div>
          <div class="shd-kpi-card" data-sla="on_track" style="flex: 1; min-width: 105px; padding: 10px 12px; background: #ECFDF5; border: 1px solid #A7F3D0; border-radius: 8px; cursor: pointer; text-align: center; transition: all 0.15s ease;">
            <div style="font-size: 11px; text-transform: uppercase; font-weight: 600; color: #047857; font-family: 'JetBrains Mono', monospace;">Trong hạn</div>
            <div class="kpi-count kpi-on_track" style="font-size: 20px; font-weight: 700; color: #047857; margin-top: 2px;">-</div>
          </div>
          <div class="shd-kpi-card" data-sla="missing_deadline" style="flex: 1; min-width: 105px; padding: 10px 12px; background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; cursor: pointer; text-align: center; transition: all 0.15s ease;">
            <div style="font-size: 11px; text-transform: uppercase; font-weight: 600; color: #64748B; font-family: 'JetBrains Mono', monospace;">Chưa có hạn xử lý</div>
            <div class="kpi-count kpi-missing_deadline" style="font-size: 20px; font-weight: 700; color: #64748B; margin-top: 2px;">-</div>
          </div>
        </div>

        <!-- Filter Bar -->
        <div class="shd-sla-filters" style="display: flex; gap: 8px; flex-wrap: wrap; background: #F8FAFC; padding: 10px; border-radius: 8px; border: 1px solid #E2E8F0; align-items: center;">
          <div style="flex: 2; min-width: 160px;">
            <input type="text" class="form-control input-sm filter-search" placeholder="🔍 Tìm mã, nội dung, thiết bị..." style="height: 30px; font-size: 12px;">
          </div>
          <div style="flex: 1; min-width: 110px;">
            <select class="form-control input-sm filter-status" style="height: 30px; font-size: 12px;">
              <option value="">Trạng thái (Tất cả)</option>
              <option value="Received">Mới tiếp nhận</option>
              <option value="Ready">Đã phân loại</option>
              <option value="Active">Đang xử lý</option>
              <option value="Restored">Đã khôi phục</option>
              <option value="Accepted">Đã nghiệm thu</option>
            </select>
          </div>
          <div style="flex: 1; min-width: 100px;">
            <select class="form-control input-sm filter-priority" style="height: 30px; font-size: 12px;">
              <option value="">Ưu tiên</option>
              <option value="Urgent">Khẩn cấp</option>
              <option value="High">Cao</option>
              <option value="Medium">Trung bình</option>
              <option value="Low">Thấp</option>
            </select>
          </div>
          <div style="flex: 1; min-width: 120px;">
            <select class="form-control input-sm filter-sla-status" style="height: 30px; font-size: 12px;">
              <option value="">Tình trạng SLA</option>
              <option value="overdue_response">Quá hạn phản hồi</option>
              <option value="overdue_restoration">Quá hạn khôi phục</option>
              <option value="due_soon">Sắp đến hạn</option>
              <option value="on_wait">Đang chờ</option>
              <option value="on_track">Đang trong hạn</option>
              <option value="missing_deadline">Chưa có hạn xử lý</option>
            </select>
          </div>
          <div style="flex: 1; min-width: 110px;">
            <input type="text" class="form-control input-sm filter-customer" placeholder="Khách hàng" style="height: 30px; font-size: 12px;">
          </div>
          <div style="flex: 1; min-width: 90px;">
            <input type="text" class="form-control input-sm filter-site" placeholder="Địa điểm" style="height: 30px; font-size: 12px;">
          </div>
          <div style="display: flex; gap: 4px;">
            <button class="btn btn-default btn-xs btn-refresh" style="height: 30px; padding: 0 10px; font-size: 12px;">Làm mới</button>
            <button class="btn btn-default btn-xs btn-reset" style="height: 30px; padding: 0 8px; font-size: 12px; color: #64748B;">Xóa lọc</button>
          </div>
        </div>

        <!-- Table Container -->
        <div class="shd-sla-table-wrap" style="overflow-x: auto; min-height: 260px; max-height: 460px; border: 1px solid #E2E8F0; border-radius: 8px;">
          <table class="table table-bordered table-hover" style="margin-bottom: 0; font-size: 12px; white-space: nowrap; width: 100%;">
            <thead style="background: #F1F5F9; position: sticky; top: 0; z-index: 10;">
              <tr>
                <th style="padding: 8px 10px; color: #334155;">Yêu cầu</th>
                <th style="padding: 8px 10px; color: #334155;">Sự cố</th>
                <th style="padding: 8px 10px; color: #334155;">Khách hàng</th>
                <th style="padding: 8px 10px; color: #334155;">Địa điểm</th>
                <th style="padding: 8px 10px; color: #334155;">Thiết bị</th>
                <th style="padding: 8px 10px; color: #334155;">Ưu tiên</th>
                <th style="padding: 8px 10px; color: #334155;">Người phụ trách</th>
                <th style="padding: 8px 10px; color: #334155;">Hạn phản hồi</th>
                <th style="padding: 8px 10px; color: #334155;">Hạn khôi phục</th>
                <th style="padding: 8px 10px; color: #334155;">Lý do chờ</th>
                <th style="padding: 8px 10px; color: #334155;">ETA hiện hành</th>
                <th style="padding: 8px 10px; color: #334155;">Trạng thái & SLA</th>
                <th style="padding: 8px 10px; color: #334155; text-align: center;">Thao tác</th>
              </tr>
            </thead>
            <tbody class="sla-table-body">
              <tr><td colspan="13" style="text-align: center; padding: 30px; color: #64748B;">Đang tải dữ liệu...</td></tr>
            </tbody>
          </table>
        </div>

        <!-- Pagination Controls -->
        <div class="shd-sla-pagination" style="display: flex; justify-content: space-between; align-items: center; padding: 4px 6px; font-size: 12px; color: #475569;">
          <div class="pagination-info">Hiển thị 0 - 0 trên 0 ca</div>
          <div style="display: flex; gap: 12px; align-items: center;">
            <div style="display: flex; align-items: center; gap: 4px;">
              <span>Số dòng:</span>
              <select class="form-control input-sm select-page-length" style="height: 28px; font-size: 12px; width: 65px; display: inline-block;">
                <option value="10">10</option>
                <option value="15" selected>15</option>
                <option value="25">25</option>
                <option value="50">50</option>
              </select>
            </div>
            <div style="display: flex; gap: 6px; align-items: center;">
              <button class="btn btn-default btn-xs btn-page-prev" style="height: 28px; padding: 0 10px;">◀ Trước</button>
              <span class="pagination-page-label" style="font-weight: 600;">Trang 1 / 1</span>
              <button class="btn btn-default btn-xs btn-page-next" style="height: 28px; padding: 0 10px;">Sau ▶</button>
            </div>
          </div>
        </div>
      </div>
    `);

    dialog.$body.html($wrapper);

    function renderKPIs(summary) {
      $wrapper.find('.kpi-total').text(summary.total ?? 0);
      $wrapper.find('.kpi-overdue_response').text(summary.overdue_response ?? 0);
      $wrapper.find('.kpi-overdue_restoration').text(summary.overdue_restoration ?? 0);
      $wrapper.find('.kpi-due_soon').text(summary.due_soon ?? 0);
      $wrapper.find('.kpi-on_wait').text(summary.on_wait ?? 0);
      $wrapper.find('.kpi-on_track').text(summary.on_track ?? 0);
      $wrapper.find('.kpi-missing_deadline').text(summary.missing_deadline ?? 0);
    }

    function renderTable(items) {
      if (!items || items.length === 0) {
        $wrapper.find('.sla-table-body').html(`
          <tr>
            <td colspan="13" style="text-align: center; padding: 40px; color: #64748B;">
              <div style="font-size: 14px; font-weight: 500;">Không có ca nào phù hợp với bộ lọc</div>
              <div style="font-size: 12px; color: #94A3B8; margin-top: 4px;">Thử đổi tiêu chí tìm kiếm hoặc xóa bộ lọc</div>
            </td>
          </tr>
        `);
        return;
      }

      const priorityBadges = {
        Urgent: '<span class="badge" style="background: #FEE2E2; color: #DC2626; border: 1px solid #FECACA; font-weight: 600;">Khẩn cấp</span>',
        High: '<span class="badge" style="background: #FFEDD5; color: #EA580C; border: 1px solid #FED7AA; font-weight: 600;">Cao</span>',
        Medium: '<span class="badge" style="background: #E0E7FF; color: #3730A3; border: 1px solid #C7D2FE; font-weight: 600;">Trung bình</span>',
        Low: '<span class="badge" style="background: #F1F5F9; color: #475569; border: 1px solid #E2E8F0; font-weight: 600;">Thấp</span>'
      };

      const slaBadges = {
        overdue_response: '<span class="badge" style="background: #DC2626; color: #FFFFFF; font-weight: 600;">Quá hạn phản hồi</span>',
        overdue_restoration: '<span class="badge" style="background: #DC2626; color: #FFFFFF; font-weight: 600;">Quá hạn khôi phục</span>',
        due_soon: '<span class="badge" style="background: #F59E0B; color: #FFFFFF; font-weight: 600;">Sắp đến hạn</span>',
        on_wait: '<span class="badge" style="background: #EAB308; color: #FFFFFF; font-weight: 600;">Đang chờ</span>',
        on_track: '<span class="badge" style="background: #10B981; color: #FFFFFF; font-weight: 600;">Đang trong hạn</span>',
        missing_deadline: '<span class="badge" style="background: #94A3B8; color: #FFFFFF; font-weight: 600;">Chưa có hạn xử lý</span>'
      };

      const rowsHtml = items.map(item => {
        const reqEsc = frappe.utils.escape_html(item.request || '');
        const incEsc = frappe.utils.escape_html(item.incident || '');
        const custEsc = frappe.utils.escape_html(item.customer || '');
        const siteEsc = frappe.utils.escape_html(item.site || '');
        const eqEsc = frappe.utils.escape_html(item.equipment || '');
        const ownerEsc = frappe.utils.escape_html(item.owner || '');
        const respDue = frappe.utils.escape_html(item.response_due || '-');
        const restDue = frappe.utils.escape_html(item.restoration_due || '-');
        const waits = Array.isArray(item.waits) ? item.waits : [];
        const waitReasonHtml = waits.length > 1
          ? waits.map(w => `<div>• ${frappe.utils.escape_html(w.reason || '-')}</div>`).join('')
          : frappe.utils.escape_html(item.wait_reason || '-');
        const currentEtaHtml = waits.length > 1
          ? waits.map(w => `<div>• ${frappe.utils.escape_html(w.eta_display || w.eta || '-')}</div>`).join('')
          : frappe.utils.escape_html(item.current_eta || '-');
        const waitReasonTitle = frappe.utils.escape_html(item.wait_reason || '-');
        const statusEsc = frappe.utils.escape_html(statusLabel(item.status || ''));
        const pBadge = priorityBadges[item.priority] || `<span class="badge">${frappe.utils.escape_html(statusLabel(item.priority))}</span>`;
        const sBadge = slaBadges[item.sla_status] || `<span class="badge">${frappe.utils.escape_html(item.sla_label || '')}</span>`;

        const incLink = incEsc ? `<a href="${deskRouteUrl('SHD Incident', item.incident)}" style="color: #0284C7;">${incEsc}</a>` : '<span style="color: #94A3B8;">-</span>';

        return `
          <tr>
            <td><a href="${deskRouteUrl('SHD Request', item.request)}" style="font-weight: 600; color: #1D4ED8;">${reqEsc}</a><div class="shd-case-subject">${frappe.utils.escape_html(item.subject || "Yêu cầu dịch vụ")}</div></td>
            <td>${incLink}</td>
            <td>${custEsc}</td>
            <td>${siteEsc}</td>
            <td>${eqEsc || '<span style="color: #94A3B8;">-</span>'}</td>
            <td>${pBadge}</td>
            <td>${ownerEsc || '<span style="color: #94A3B8;">-</span>'}</td>
            <td style="font-family: 'JetBrains Mono', monospace; font-size: 11px;">${respDue}</td>
            <td style="font-family: 'JetBrains Mono', monospace; font-size: 11px;">${restDue}</td>
            <td style="max-width: 180px; overflow: hidden; text-overflow: ellipsis;" title="${waitReasonTitle}">${waitReasonHtml}</td>
            <td style="font-family: 'JetBrains Mono', monospace; font-size: 11px;">${currentEtaHtml}</td>
            <td>
              <span class="label label-default" style="margin-right: 4px;">${statusEsc}</span>
              ${sBadge}
            </td>
            <td style="text-align: center;">
              <a href="${deskRouteUrl('SHD Request', item.request)}" class="btn btn-default btn-xs" style="margin-right: 4px;" title="Mở form chi tiết">Mở form</a>
              <button class="btn btn-primary btn-xs btn-row-op" data-request="${reqEsc}" style="background: #1D4ED8; color: #fff; border: none;" title="Thực hiện thao tác nghiệp vụ">Thao tác</button>
            </td>
          </tr>
        `;
      }).join('');

      $wrapper.find('.sla-table-body').html(rowsHtml);
      const columnLabels = ['Yêu cầu', 'Sự cố', 'Khách hàng', 'Địa điểm', 'Thiết bị', 'Ưu tiên', 'Người phụ trách', 'Hạn phản hồi', 'Hạn khôi phục', 'Lý do chờ', 'Dự kiến đáp ứng', 'Trạng thái & SLA', 'Thao tác'];
      $wrapper.find('.sla-table-body tr').each((_, row) => {
        $(row).children('td').each((index, cell) => $(cell).attr('data-label', columnLabels[index]));
      });
    }

    function renderPagination(totalCount, page, pLength) {
      const totalPages = Math.max(1, Math.ceil(totalCount / pLength));
      const start = totalCount === 0 ? 0 : (page - 1) * pLength + 1;
      const end = Math.min(page * pLength, totalCount);
      $wrapper.find('.pagination-info').text(`Hiển thị ${start} - ${end} trên ${totalCount} ca`);
      $wrapper.find('.pagination-page-label').text(`Trang ${page} / ${totalPages}`);
      $wrapper.find('.btn-page-prev').prop('disabled', page <= 1);
      $wrapper.find('.btn-page-next').prop('disabled', page >= totalPages);
    }

    async function loadData() {
      $wrapper.find('.sla-table-body').html('<tr><td colspan="13" style="text-align: center; padding: 30px; color: #64748B;"><i class="fa fa-spinner fa-spin"></i> Đang tải dữ liệu...</td></tr>');

      try {
        const res = await frappe.call({
          method: 'smart_helpdesk.api.sla_queue',
          type: 'POST',
          args: {
            status: currentFilters.status || undefined,
            customer: currentFilters.customer || undefined,
            site: currentFilters.site || undefined,
            owner: currentFilters.owner || undefined,
            priority: currentFilters.priority || undefined,
            sla_status: activeSlaStatus || undefined,
            search: currentFilters.search || undefined,
            page: currentPage,
            page_length: pageLength
          }
        });

        const data = res.message || { items: [], total_count: 0, summary: {} };
        renderKPIs(data.summary || {});
        renderTable(data.items || []);
        renderPagination(data.total_count || 0, data.page || currentPage, data.page_length || pageLength);
      } catch (err) {
        $wrapper.find('.sla-table-body').html(`<tr><td colspan="13" style="text-align: center; padding: 30px; color: #DC2626;">Lỗi tải dữ liệu: ${frappe.utils.escape_html(err.message || 'Không có quyền truy cập hoặc lỗi kết nối')}</td></tr>`);
      }
    }

    // Event bindings
    $wrapper.on('click', '.shd-kpi-card', function() {
      const sla = $(this).data('sla') || '';
      activeSlaStatus = (activeSlaStatus === sla) ? '' : sla;
      $wrapper.find('.filter-sla-status').val(activeSlaStatus);
      $wrapper.find('.shd-kpi-card').css('box-shadow', 'none').css('border-color', '#E2E8F0');
      if (activeSlaStatus) {
        $wrapper.find(`.shd-kpi-card[data-sla="${activeSlaStatus}"]`).css('box-shadow', '0 0 0 2px #1D4ED8').css('border-color', '#1D4ED8');
      }
      currentPage = 1;
      loadData();
    });

    let debounceTimer;
    $wrapper.find('.filter-search').on('input', function() {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(() => {
        currentFilters.search = $(this).val().trim();
        currentPage = 1;
        loadData();
      }, 300);
    });

    $wrapper.find('.filter-status').on('change', function() {
      currentFilters.status = $(this).val();
      currentPage = 1;
      loadData();
    });

    $wrapper.find('.filter-priority').on('change', function() {
      currentFilters.priority = $(this).val();
      currentPage = 1;
      loadData();
    });

    $wrapper.find('.filter-sla-status').on('change', function() {
      activeSlaStatus = $(this).val();
      $wrapper.find('.shd-kpi-card').css('box-shadow', 'none').css('border-color', '#E2E8F0');
      if (activeSlaStatus) {
        $wrapper.find(`.shd-kpi-card[data-sla="${activeSlaStatus}"]`).css('box-shadow', '0 0 0 2px #1D4ED8').css('border-color', '#1D4ED8');
      }
      currentPage = 1;
      loadData();
    });

    $wrapper.find('.filter-customer').on('input', function() {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(() => {
        currentFilters.customer = $(this).val().trim();
        currentPage = 1;
        loadData();
      }, 300);
    });

    $wrapper.find('.filter-site').on('input', function() {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(() => {
        currentFilters.site = $(this).val().trim();
        currentPage = 1;
        loadData();
      }, 300);
    });

    $wrapper.find('.btn-refresh').on('click', () => loadData());

    $wrapper.find('.btn-reset').on('click', () => {
      activeSlaStatus = '';
      currentFilters = { status: '', priority: '', customer: '', site: '', owner: '', search: '' };
      $wrapper.find('.filter-search').val('');
      $wrapper.find('.filter-status').val('');
      $wrapper.find('.filter-priority').val('');
      $wrapper.find('.filter-sla-status').val('');
      $wrapper.find('.filter-customer').val('');
      $wrapper.find('.filter-site').val('');
      $wrapper.find('.shd-kpi-card').css('box-shadow', 'none').css('border-color', '#E2E8F0');
      currentPage = 1;
      loadData();
    });

    $wrapper.find('.select-page-length').on('change', function() {
      pageLength = parseInt($(this).val()) || 15;
      currentPage = 1;
      loadData();
    });

    $wrapper.find('.btn-page-prev').on('click', function() {
      if (currentPage > 1) {
        currentPage--;
        loadData();
      }
    });

    $wrapper.find('.btn-page-next').on('click', function() {
      currentPage++;
      loadData();
    });

    $wrapper.on('click', '.btn-row-op', function() {
      const reqName = $(this).data('request');
      if (reqName) {
        openCommand({ doctype: 'SHD Request', name: reqName }, () => {
          loadData();
          if (typeof refreshParent === 'function') refreshParent();
        });
      }
    });

    dialog.show();
    loadData();
  }

  function formatDateInput(dateObj) {
    const y = dateObj.getFullYear();
    const m = String(dateObj.getMonth() + 1).padStart(2, '0');
    const d = String(dateObj.getDate()).padStart(2, '0');
    return `${y}-${m}-${d}`;
  }

  function toDatetimeLocalValue(strVal) {
    if (!strVal) return '';
    return String(strVal).trim().replace(' ', 'T').slice(0, 16);
  }

  function routeToDispatch(workOrder) {
    frappe.route_options = workOrder ? {work_order: workOrder} : null;
    return frappe.set_route('shd-dispatch');
  }

  function fromDatetimeLocalValue(localVal) {
    if (!localVal) return '';
    const norm = String(localVal).trim().replace('T', ' ');
    return norm.length === 16 ? `${norm}:00` : norm;
  }

  function routeToMaintenance(options) {
    frappe.route_options = options;
    return frappe.set_route('shd-maintenance');
  }

  function routeToKpi(snapshot) {
    frappe.route_options = snapshot ? {snapshot} : null;
    return frappe.set_route('shd-kpi');
  }

  async function listWorkspaceRecords(doctype, {fields, filters, search, searchFields, page, pageLength}) {
    const result = await frappe.call({
      method: 'frappe.client.get_list',
      type: 'GET',
      silent: true,
      args: {
        doctype, fields, filters,
        or_filters: search ? searchFields.map(field => [field, 'like', '%' + search + '%']) : [],
        order_by: 'modified desc, name asc',
        limit_start: (page - 1) * pageLength,
        limit_page_length: pageLength + 1
      }
    });
    return result.message || [];
  }

  function openDispatchSchedule(refreshParent, initialWorkOrder, $pageHost, openWorkTab) {
    const siteToday = () => new Date(frappe.datetime.now_datetime().replace(' ', 'T'));
    const today = siteToday();
    const plus2 = new Date(today);
    plus2.setDate(today.getDate() + 2);

    let filters = {
      start_date: formatDateInput(today),
      end_date: formatDateInput(plus2),
      technician: '',
      status: '',
      skill: '',
      work_order: initialWorkOrder || '',
      customer: '',
      site: ''
    };
    let scheduleData = null;
    let selectedWoName = initialWorkOrder || null;
    let isLoading = false;
    let reloadWhenDone = false;
    let isSubmitting = false;
    const intent = commandIntent();

    const dialog = !$pageHost && workspaceDialog({
      title: 'Lịch điều phối',
      size: 'extra-large'
    });

    const $wrapper = $(`
      <div class="shd-dispatch-console" style="font-family: Inter, sans-serif; color: #0F172A; display: flex; flex-direction: column; gap: 12px;">
        <!-- Top Filter Bar -->
        <div style="display: flex; gap: 8px; flex-wrap: wrap; background: #F8FAFC; padding: 10px 12px; border-radius: 8px; border: 1px solid #E2E8F0; align-items: flex-end;">
          <div style="min-width: 125px;">
            <label style="font-size: 11px; color: #475569; margin-bottom: 2px; display: block;">Từ ngày</label>
            <input type="date" class="form-control input-sm disp-start-date" value="${filters.start_date}" style="height: 30px; font-size: 12px;">
          </div>
          <div style="min-width: 125px;">
            <label style="font-size: 11px; color: #475569; margin-bottom: 2px; display: block;">Đến ngày</label>
            <input type="date" class="form-control input-sm disp-end-date" value="${filters.end_date}" style="height: 30px; font-size: 12px;">
          </div>
          <div style="display: flex; gap: 4px; padding-bottom: 1px;">
            <button class="btn btn-default btn-xs disp-preset" data-days="0" style="height: 30px;">Hôm nay</button>
            <button class="btn btn-default btn-xs disp-preset" data-days="2" style="height: 30px;">+3 ngày</button>
            <button class="btn btn-default btn-xs disp-preset" data-days="6" style="height: 30px;">+7 ngày</button>
          </div>
          <div style="flex: 1; min-width: 140px;">
            <label style="font-size: 11px; color: #475569; margin-bottom: 2px; display: block;">Kỹ thuật viên</label>
            <select class="form-control input-sm disp-tech" style="height: 30px; font-size: 12px;">
              <option value="">Tất cả kỹ thuật viên</option>
            </select>
          </div>
          <div style="min-width: 120px;">
            <label style="font-size: 11px; color: #475569; margin-bottom: 2px; display: block;">Trạng thái WO</label>
            <select class="form-control input-sm disp-status" style="height: 30px; font-size: 12px;">
              <option value="">Tất cả trạng thái</option>
              <option value="Planned">Chờ phân công</option>
              <option value="Assigned">Đã phân công</option>
              <option value="In progress">Đang thực hiện</option>
              <option value="Technically complete">Hoàn tất kỹ thuật</option>
              <option value="Customer accepted">Khách đã nghiệm thu</option>
            </select>
          </div>
          <div style="min-width: 100px; flex: 1;">
            <label style="font-size: 11px; color: #475569; margin-bottom: 2px; display: block;">Kỹ năng</label>
            <input type="text" class="form-control input-sm disp-skill" placeholder="vd: compressor" style="height: 30px; font-size: 12px;">
          </div>
          <div style="min-width: 110px; flex: 1;">
            <label style="font-size: 11px; color: #475569; margin-bottom: 2px; display: block;">Gói công việc</label>
            <input type="text" class="form-control input-sm disp-wo" placeholder="Mã WO" value="${frappe.utils.escape_html(filters.work_order)}" style="height: 30px; font-size: 12px;">
          </div>
          <div style="min-width: 105px; flex: 1;">
            <label style="font-size: 11px; color: #475569; margin-bottom: 2px; display: block;">Khách hàng</label>
            <input type="text" class="form-control input-sm disp-customer" placeholder="Customer" style="height: 30px; font-size: 12px;">
          </div>
          <div style="display: flex; gap: 4px; padding-bottom: 1px;">
            <button class="btn btn-default btn-xs disp-refresh" style="height: 30px; padding: 0 10px;">Làm mới</button>
            <button class="btn btn-default btn-xs disp-reset" style="height: 30px; color: #64748B;">Xóa lọc</button>
          </div>
        </div>

        <!-- Alert / Status Banner -->
        <div class="disp-global-error" style="display: none; padding: 10px 12px; border-radius: 6px; background: #FEF2F2; border: 1px solid #FECACA; color: #DC2626; font-size: 12px;"></div>

        <!-- Split Workspace -->
        <div class="disp-board" style="display: flex; gap: 12px; flex-wrap: wrap; align-items: stretch;">
          <!-- Left Column: Timeline by Technician & Day + Assignable Backlog -->
          <div class="disp-queue" style="flex: 1.55; min-width: 420px; display: flex; flex-direction: column; gap: 12px;">
            <div style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; padding: 10px 12px;">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <span style="font-weight: 600; font-size: 13px;">Lịch tác nghiệp theo kỹ thuật viên</span>
                <span class="disp-window-meta" style="font-size: 11px; color: #64748B; font-family: 'JetBrains Mono', monospace;"></span>
              </div>
              <div class="disp-timeline-body" style="max-height: 290px; overflow-y: auto; display: flex; flex-direction: column; gap: 8px;">
                <div style="padding: 24px; text-align: center; color: #64748B;">Đang tải dữ liệu...</div>
              </div>
            </div>

            <div style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; padding: 10px 12px;">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <span style="font-weight: 600; font-size: 13px;">Danh sách gói công việc cần điều phối / đang mở</span>
                <span class="disp-backlog-count" style="font-size: 11px; color: #64748B;"></span>
              </div>
              <div class="disp-backlog-body" style="max-height: 210px; overflow-y: auto;"></div>
            </div>
          </div>

          <!-- Right Column: Selected WO Detail & Assignment / Reschedule Panel -->
          <div class="disp-inspector" style="flex: 1; min-width: 310px; background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 12px; display: flex; flex-direction: column; gap: 10px;">
            <div style="padding: 36px 12px; text-align: center; color: #64748B; font-size: 13px;">
              Chọn một gói công việc từ lịch hoặc danh sách chờ để xem chi tiết, kiểm tra điều kiện và phân công.
            </div>
          </div>
        </div>
      </div>
    `);

    ($pageHost || dialog.$body).html($wrapper);

    function materialBadge(readiness) {
      if (!readiness || readiness.status === 'NOT_REQUIRED') {
        return '<span class="badge" style="background: #F1F5F9; color: #475569; border: 1px solid #E2E8F0;">Không cần vật tư</span>';
      }
      if (readiness.status === 'READY') {
        return '<span class="badge" style="background: #ECFDF5; color: #047857; border: 1px solid #A7F3D0;">Vật tư sẵn sàng</span>';
      }
      if (readiness.status === 'SHORTAGE') {
        return '<span class="badge" style="background: #FEF2F2; color: #DC2626; border: 1px solid #FECACA;">Thiếu giữ chỗ vật tư</span>';
      }
      return '<span class="badge" style="background: #FFFBEB; color: #B45309; border: 1px solid #FDE68A;">Chưa xác minh quyền kho</span>';
    }

    function woStatusBadge(status) {
      const palette = {
        Planned: 'background: #E0E7FF; color: #3730A3;',
        Assigned: 'background: #DBEAFE; color: #1D4ED8;',
        'In progress': 'background: #FEF3C7; color: #B45309;',
        'Technically complete': 'background: #D1FAE5; color: #047857;',
        'Customer accepted': 'background: #ECFDF5; color: #047857;'
      };
      return `<span class="badge" style="${palette[status] || 'background: #F1F5F9; color: #334155;'} font-weight: 600;">${frappe.utils.escape_html(statusLabel(status || ''))}</span>`;
    }

    function findSelectedWo() {
      if (!scheduleData || !selectedWoName) return null;
      return (scheduleData.bookings || []).find(w => w.work_order === selectedWoName)
        || (scheduleData.unassigned_work_orders || []).find(w => w.work_order === selectedWoName)
        || null;
    }

    function populateTechFilter(techs) {
      const $sel = $wrapper.find('.disp-tech');
      const prev = filters.technician;
      const opts = ['<option value="">Tất cả kỹ thuật viên</option>'].concat(
        (techs || []).map(t => `<option value="${frappe.utils.escape_html(t.user)}">${frappe.utils.escape_html(t.full_name || t.user)} (${frappe.utils.escape_html((t.skills || []).join(', '))})</option>`)
      );
      $sel.html(opts.join(''));
      if (prev) $sel.val(prev);
    }

    function renderTimeline(data) {
      const techs = data.technicians || [];
      const bookings = data.bookings || [];
      const bookingsByTech = {};
      bookings.forEach(b => {
        if (!b.technician) return;
        if (!bookingsByTech[b.technician]) bookingsByTech[b.technician] = [];
        bookingsByTech[b.technician].push(b);
      });

      const $body = $wrapper.find('.disp-timeline-body');
      if (techs.length === 0 && bookings.length === 0) {
        $body.html('<div style="padding: 24px; text-align: center; color: #64748B; font-size: 12px;">Không có kỹ thuật viên hoặc booking nào trong khoảng thời gian và phạm vi quyền hiện tại.</div>');
        return;
      }

      // If technician list is restricted (e.g. AIS Field Technician view), group bookings by assigned tech
      const rows = techs.length > 0 ? techs : Object.keys(bookingsByTech).map(u => ({
        user: u, full_name: u, skills: [], available_from_local: '', available_until_local: '', enabled: true
      }));

      const html = rows.map(t => {
        const list = bookingsByTech[t.user] || [];
        const skillsHtml = (t.skills || []).map(s => `<span class="badge" style="background: #F1F5F9; color: #334155; font-size: 10px; margin-right: 3px;">${frappe.utils.escape_html(s)}</span>`).join('');
        const availText = t.available_from_local
          ? `Khả dụng: ${frappe.utils.escape_html(t.available_from_local.slice(0, 16))} → ${frappe.utils.escape_html((t.available_until_local || '').slice(0, 16))}`
          : '';
        const slotsHtml = list.length === 0
          ? '<div style="font-size: 11px; color: #94A3B8; padding: 4px 0;">Chưa có booking trong khoảng ngày đã chọn</div>'
          : list.map(b => {
            const isSel = b.work_order === selectedWoName;
            const slotStart = (b.scheduled_start_local || '').slice(5, 16);
            const slotEnd = (b.scheduled_end_local || '').slice(5, 16);
            return `
              <div class="disp-wo-pick" tabindex="0" aria-label="Chọn gói ${frappe.utils.escape_html(b.work_order)}" data-wo="${frappe.utils.escape_html(b.work_order)}" style="cursor: pointer; padding: 6px 8px; border-radius: 6px; border: 1px solid ${isSel ? '#1D4ED8' : '#E2E8F0'}; background: ${isSel ? '#EFF6FF' : '#F8FAFC'}; margin-top: 4px; display: flex; justify-content: space-between; gap: 8px; align-items: center;">
                <div style="font-size: 11px;">
                  <div style="font-weight: 600; color: #0F172A;">
                    <span style="font-family: 'JetBrains Mono', monospace; color: #1D4ED8;">${frappe.utils.escape_html(slotStart)} → ${frappe.utils.escape_html(slotEnd)}</span>
                    · <a href="${deskRouteUrl('SHD Work Order', b.work_order)}" onclick="event.stopPropagation();">${frappe.utils.escape_html(b.work_order)}</a>
                  </div>
                  <div style="color: #475569; margin-top: 2px;">
                    ${frappe.utils.escape_html(b.customer || '')} / ${frappe.utils.escape_html(b.site_title || b.site || '')} · Kỹ năng: <b>${frappe.utils.escape_html(b.required_skill || '-')}</b>
                  </div>
                </div>
                <div style="display: flex; flex-direction: column; align-items: flex-end; gap: 3px;">
                  ${woStatusBadge(b.status)}
                  ${materialBadge(b.material_readiness)}
                </div>
              </div>
            `;
          }).join('');

        return `
          <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px 10px; background: #FFFFFF;">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 4px;">
              <div>
                <span style="font-weight: 600; font-size: 12px;">${frappe.utils.escape_html(t.full_name || t.user)}</span>
                <span style="font-size: 11px; color: #64748B;"> (${frappe.utils.escape_html(t.user)})</span>
                ${t.enabled === false ? '<span class="badge" style="background: #FEE2E2; color: #DC2626;">Khóa</span>' : ''}
                <span style="margin-left: 4px;">${skillsHtml}</span>
              </div>
              <div style="font-size: 10px; color: #64748B; font-family: 'JetBrains Mono', monospace;">${availText}</div>
            </div>
            <div>${slotsHtml}</div>
          </div>
        `;
      }).join('');

      $body.html(html);
    }

    function renderBacklog(data) {
      const list = data.unassigned_work_orders || [];
      $wrapper.find('.disp-backlog-count').text(`${list.length} gói việc`);
      const $body = $wrapper.find('.disp-backlog-body');
      if (list.length === 0) {
        $body.html('<div style="padding: 18px; text-align: center; color: #64748B; font-size: 12px;">Không có gói công việc phù hợp điều kiện lọc.</div>');
        return;
      }

      const rows = list.map(wo => {
        const isSel = wo.work_order === selectedWoName;
        const slotInfo = wo.technician
          ? `${frappe.utils.escape_html(wo.technician)} (${frappe.utils.escape_html((wo.scheduled_start_local || '').slice(5, 16))})`
          : '<span style="color: #B45309;">Chưa gán</span>';
        return `
          <tr class="disp-wo-pick" data-wo="${frappe.utils.escape_html(wo.work_order)}" style="cursor: pointer; background: ${isSel ? '#EFF6FF' : '#FFFFFF'};">
            <td><button type="button" class="btn btn-xs btn-default m03-select-work" aria-pressed="${isSel}">${frappe.utils.escape_html(wo.work_order)}</button></td>
            <td>${woStatusBadge(wo.status)}</td>
            <td style="font-size: 11px;">${frappe.utils.escape_html(wo.customer || '')} / ${frappe.utils.escape_html(wo.site_title || wo.site || '')}</td>
            <td style="font-size: 11px; max-width: 170px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${frappe.utils.escape_html(wo.scope || '')}">${frappe.utils.escape_html(wo.scope || '')}</td>
            <td style="font-size: 11px;">${slotInfo}</td>
            <td>${materialBadge(wo.material_readiness)}</td>
          </tr>
        `;
      }).join('');

      $body.html(`
        <table class="table table-bordered table-hover" style="margin-bottom: 0; font-size: 12px;">
          <thead style="background: #F1F5F9;">
            <tr>
              <th>Gói công việc</th>
              <th>Trạng thái</th>
              <th>Khách hàng / Site</th>
              <th>Phạm vi</th>
              <th>KTV / Lịch hiện tại</th>
              <th>Vật tư</th>
            </tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      `);
    }

    function renderInspector() {
      const wo = findSelectedWo();
      const $panel = $wrapper.find('.disp-inspector');
      if (!wo) {
        $panel.html('<div style="padding: 36px 12px; text-align: center; color: #64748B; font-size: 13px;">Chọn một gói công việc từ lịch hoặc danh sách chờ để xem chi tiết, kiểm tra điều kiện và phân công.</div>');
        return;
      }

      const canAssignRole = scheduleData && scheduleData.capabilities && scheduleData.capabilities.can_assign;
      const editable = Boolean(canAssignRole && wo.can_reassign);
      const techs = (scheduleData && scheduleData.technicians) || [];
      const nowLocal = frappe.datetime ? frappe.datetime.now_datetime() : formatDateInput(new Date()) + ' 08:00:00';
      const defaultStart = wo.scheduled_start_local ? toDatetimeLocalValue(wo.scheduled_start_local) : toDatetimeLocalValue(nowLocal);
      const defaultEnd = wo.scheduled_end_local
        ? toDatetimeLocalValue(wo.scheduled_end_local)
        : toDatetimeLocalValue(addHoursStr(nowLocal, 2));
      const defaultTech = wo.technician || (techs[0] ? techs[0].user : '');
      const defaultSkill = wo.required_skill || (techs[0] && techs[0].skills && techs[0].skills[0] ? techs[0].skills[0] : '');

      const techOpts = techs.length > 0
        ? techs.map(t => `<option value="${frappe.utils.escape_html(t.user)}" ${t.user === defaultTech ? 'selected' : ''}>${frappe.utils.escape_html(t.full_name || t.user)} [${frappe.utils.escape_html((t.skills || []).join(', '))}]</option>`).join('')
        : (defaultTech ? `<option value="${frappe.utils.escape_html(defaultTech)}" selected>${frappe.utils.escape_html(defaultTech)}</option>` : '<option value="">Không có KTV khả dụng trong phạm vi</option>');

      const matItemsHtml = (wo.material_readiness && wo.material_readiness.items && wo.material_readiness.items.length > 0)
        ? wo.material_readiness.items.map(it => {
          const expNote = Number(it.expired_before_needed_at_qty || 0) > 0
            ? ` <span style="color: #DC2626;">(Hết hạn trước kết thúc ca: ${frappe.utils.escape_html(it.expired_before_needed_at_qty)})</span>`
            : '';
          return `<div style="font-size: 11px; color: #334155;">• ${frappe.utils.escape_html(it.item)} @ ${frappe.utils.escape_html(it.warehouse)}: cần <b>${frappe.utils.escape_html(it.required_qty)}</b>, đã giữ hợp lệ <b>${frappe.utils.escape_html(it.reserved_for_work_order_qty)}</b>, thiếu <b>${frappe.utils.escape_html(it.shortage_qty)}</b>${expNote}</div>`;
        }).join('')
        : '';

      const originLink = wo.origin_doctype && wo.origin_id
        ? `<a href="${deskRouteUrl(wo.origin_doctype, wo.origin_id)}">${frappe.utils.escape_html(wo.origin_id)}</a> (${frappe.utils.escape_html(wo.origin_kind || '')})`
        : '-';

      let disabledNotice = '';
      if (!canAssignRole) {
        disabledNotice = '<div style="padding: 8px 10px; background: #FFFBEB; border: 1px solid #FDE68A; border-radius: 6px; font-size: 11px; color: #B45309;">Vai trò hiện tại chỉ có quyền xem lịch; chỉ Điều phối viên hoặc Quản lý dịch vụ mới được gán/đổi lịch.</div>';
      } else if (!wo.can_reassign) {
        disabledNotice = `<div style="padding: 8px 10px; background: #FFFBEB; border: 1px solid #FDE68A; border-radius: 6px; font-size: 11px; color: #B45309;">Gói công việc đang ở trạng thái <b>${frappe.utils.escape_html(statusLabel(wo.status))}</b>. Chỉ đổi kỹ thuật viên hoặc khung giờ khi gói việc đang chờ phân công hoặc đã phân công.</div>`;
      }

      $panel.html(`
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #E2E8F0; padding-bottom: 8px;">
          <div>
            <a href="${deskRouteUrl('SHD Work Order', wo.work_order)}" style="font-size: 14px; font-weight: 700; color: #1D4ED8;">${frappe.utils.escape_html(wo.work_order)}</a>
            <span style="font-size: 11px; color: #64748B; font-family: 'JetBrains Mono', monospace;"> (rev ${wo.revision})</span>
          </div>
          ${woStatusBadge(wo.status)}
        </div>

        <div style="font-size: 12px; display: flex; flex-direction: column; gap: 4px; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px 10px;">
          <div><b>Khách hàng / Site:</b> ${frappe.utils.escape_html(wo.customer || '')} — ${frappe.utils.escape_html(wo.site_title || wo.site || '')}</div>
          <div><b>Nguồn việc:</b> ${originLink}</div>
          <div><b>Thiết bị:</b> ${frappe.utils.escape_html(wo.equipment_code || wo.equipment || '-')} ${wo.equipment_model ? `(${frappe.utils.escape_html(wo.equipment_model)})` : ''}</div>
          <div><b>Phạm vi:</b> ${frappe.utils.escape_html(wo.scope || '')}</div>
          <div><b>Lịch hiện tại:</b> ${wo.technician ? `${frappe.utils.escape_html(wo.technician)} (${frappe.utils.escape_html((wo.scheduled_start_local || '').slice(0, 16))} → ${frappe.utils.escape_html((wo.scheduled_end_local || '').slice(0, 16))})` : 'Chưa gán'}</div>
          <div><b>Vật tư:</b> ${materialBadge(wo.material_readiness)}</div>
          ${matItemsHtml}
        </div>

        ${disabledNotice}
        ${openWorkTab ? `<div class="m03-inspector-actions">
          <button type="button" class="btn btn-default btn-sm disp-open-tech">Tác nghiệp KTV</button>
          ${wo.status === 'Technically complete' ? '<button type="button" class="btn btn-primary btn-sm disp-open-acceptance">Khách nghiệm thu</button>' : ''}
        </div>` : ''}

        <fieldset ${editable ? '' : 'disabled'} style="display: flex; flex-direction: column; gap: 8px; min-width: 0;">
          <div>
            <label style="font-size: 11px; font-weight: 600; color: #334155;">Kỹ thuật viên</label>
            <select class="form-control input-sm form-assign-tech" style="height: 30px; font-size: 12px;">${techOpts}</select>
          </div>
          <div>
            <label style="font-size: 11px; font-weight: 600; color: #334155;">Kỹ năng yêu cầu</label>
            <input type="text" class="form-control input-sm form-assign-skill" value="${frappe.utils.escape_html(defaultSkill)}" placeholder="vd: compressor" style="height: 30px; font-size: 12px;">
          </div>
          <div style="display: flex; gap: 8px;">
            <div style="flex: 1;">
              <label style="font-size: 11px; font-weight: 600; color: #334155;">Bắt đầu</label>
              <input type="datetime-local" class="form-control input-sm form-assign-start" value="${defaultStart}" style="height: 30px; font-size: 12px;">
            </div>
            <div style="flex: 1;">
              <label style="font-size: 11px; font-weight: 600; color: #334155;">Kết thúc</label>
              <input type="datetime-local" class="form-control input-sm form-assign-end" value="${defaultEnd}" style="height: 30px; font-size: 12px;">
            </div>
          </div>
          <div style="display: flex; gap: 6px; margin-top: 2px;">
            <button class="btn btn-default btn-sm btn-precheck-candidates" style="flex: 1;">Kiểm tra điều kiện</button>
            <button class="btn btn-primary btn-sm btn-submit-assign" style="flex: 1.4; background: #1D4ED8; border: none; color: #FFFFFF;">${wo.status === 'Assigned' ? 'Cập nhật lịch / Đổi KTV' : 'Xác nhận phân công'}</button>
          </div>
        </fieldset>

        <div class="disp-action-feedback" style="display: none; font-size: 12px; padding: 8px 10px; border-radius: 6px;"></div>
        <div class="disp-precheck-results" style="font-size: 11px;"></div>
      `);
    }

    async function loadSchedule() {
      if (isLoading) {
        reloadWhenDone = true;
        return;
      }
      isLoading = true;
      $wrapper.find('.disp-global-error').hide();
      $wrapper.find('.disp-timeline-body').html('<div style="padding: 24px; text-align: center; color: #64748B;"><i class="fa fa-spinner fa-spin"></i> Đang tải lịch điều phối...</div>');
      try {
        const res = await frappe.call({
          method: 'smart_helpdesk.service_queries.get_dispatch_schedule',
          type: 'POST',
          args: {
            start_date: filters.start_date || undefined,
            end_date: filters.end_date || undefined,
            technician: filters.technician || undefined,
            status: filters.status || undefined,
            skill: filters.skill || undefined,
            work_order: filters.work_order || undefined,
            customer: filters.customer || undefined,
            site: filters.site || undefined
          }
        });
        if (reloadWhenDone) return;
        scheduleData = (res.message && res.message.data) || { technicians: [], bookings: [], unassigned_work_orders: [] };
        const win = scheduleData.window || {};
        $wrapper.find('.disp-window-meta').text(`${win.start_date || ''} → ${win.end_date || ''} (${(res.message && res.message.timezone) || ''})`);
        populateTechFilter(scheduleData.technicians || []);
        renderTimeline(scheduleData);
        renderBacklog(scheduleData);
        renderInspector();
      } catch (err) {
        const msg = extractServerError(err);
        $wrapper.find('.disp-global-error').html(`<b>Lỗi tải lịch:</b> ${frappe.utils.escape_html(msg)}`).show();
        $wrapper.find('.disp-timeline-body').html('<div style="padding: 24px; text-align: center; color: #DC2626;">Không tải được dữ liệu lịch.</div>');
        $wrapper.find('.disp-backlog-body').html('');
      } finally {
        isLoading = false;
        if (reloadWhenDone) {
          reloadWhenDone = false;
          loadSchedule();
        }
      }
    }

    $wrapper.on('click', '.disp-wo-pick', function() {
      if (isSubmitting) return;
      const restoreFocus = this.contains(document.activeElement);
      selectedWoName = $(this).data('wo');
      if (scheduleData) {
        renderTimeline(scheduleData);
        renderBacklog(scheduleData);
        renderInspector();
        if (restoreFocus) {
          $wrapper.find('.disp-wo-pick').filter((_, row) => $(row).data('wo') === selectedWoName)
            .first().find('button').addBack('[tabindex]').first().trigger('focus');
        }
      }
    });
    $wrapper.on('keydown', '.disp-wo-pick[tabindex]', function(event) {
      if (event.target !== this || !['Enter', ' '].includes(event.key)) return;
      event.preventDefault();
      $(this).trigger('click');
    });
    $wrapper.on('input change', '.disp-inspector :input', () => $wrapper.find('.disp-precheck-results').empty());

    $wrapper.on('click', '.disp-preset', function() {
      const span = Number($(this).data('days') || 0);
      const s = siteToday();
      const e = new Date(s);
      e.setDate(s.getDate() + span);
      filters.start_date = formatDateInput(s);
      filters.end_date = formatDateInput(e);
      $wrapper.find('.disp-start-date').val(filters.start_date);
      $wrapper.find('.disp-end-date').val(filters.end_date);
      loadSchedule();
    });

    let dispDebounce;
    const triggerReload = (immediate = false) => {
      clearTimeout(dispDebounce);
      if (immediate) loadSchedule();
      else dispDebounce = setTimeout(loadSchedule, 300);
    };

    $wrapper.find('.disp-start-date, .disp-end-date, .disp-tech, .disp-status').on('change', function() {
      filters.start_date = $wrapper.find('.disp-start-date').val();
      filters.end_date = $wrapper.find('.disp-end-date').val();
      filters.technician = $wrapper.find('.disp-tech').val();
      filters.status = $wrapper.find('.disp-status').val();
      triggerReload(true);
    });

    $wrapper.find('.disp-skill, .disp-wo, .disp-customer').on('input', function() {
      filters.skill = $wrapper.find('.disp-skill').val().trim();
      filters.work_order = $wrapper.find('.disp-wo').val().trim();
      filters.customer = $wrapper.find('.disp-customer').val().trim();
      triggerReload(false);
    });

    $wrapper.find('.disp-refresh').on('click', () => loadSchedule());
    $wrapper.find('.disp-reset').on('click', () => {
      const s = siteToday();
      const e = new Date(s);
      e.setDate(s.getDate() + 2);
      filters = { start_date: formatDateInput(s), end_date: formatDateInput(e), technician: '', status: '', skill: '', work_order: '', customer: '', site: '' };
      $wrapper.find('.disp-start-date').val(filters.start_date);
      $wrapper.find('.disp-end-date').val(filters.end_date);
      $wrapper.find('.disp-tech').val('');
      $wrapper.find('.disp-status').val('');
      $wrapper.find('.disp-skill, .disp-wo, .disp-customer').val('');
      loadSchedule();
    });

    $wrapper.on('click', '.btn-precheck-candidates', async function() {
      const wo = findSelectedWo();
      if (!wo) return;
      const startsAt = fromDatetimeLocalValue($wrapper.find('.form-assign-start').val());
      const endsAt = fromDatetimeLocalValue($wrapper.find('.form-assign-end').val());
      const reqSkill = $wrapper.find('.form-assign-skill').val().trim();
      const $resBox = $wrapper.find('.disp-precheck-results');
      $resBox.html('<div style="color: #64748B;">Đang kiểm tra ứng viên trên server...</div>');
      try {
        const res = await frappe.call({
          method: 'smart_helpdesk.service_queries.check_dispatch_candidates',
          type: 'POST',
          args: { work_order_id: wo.work_order, starts_at: startsAt, ends_at: endsAt, required_skill: reqSkill }
        });
        const info = (res.message && res.message.data) || {};
        const cands = info.candidates || [];
        if (cands.length === 0) {
          $resBox.html('<div style="color: #64748B;">Không có kỹ thuật viên nào trong phạm vi.</div>');
          return;
        }
        const rows = cands.map(c => {
          const badge = c.eligible
            ? '<span class="badge" style="background: #ECFDF5; color: #047857;">Đủ điều kiện</span>'
            : `<span class="badge" style="background: #FEF2F2; color: #DC2626;">Không đạt</span> <span style="color: #DC2626;">${frappe.utils.escape_html((c.reasons || []).join('; '))}</span>`;
          return `<div style="padding: 4px 6px; border-bottom: 1px solid #E2E8F0; background: #FFFFFF;"><b>${frappe.utils.escape_html(c.full_name || c.technician)}</b>: ${badge}</div>`;
        }).join('');
        $resBox.html(`<div style="border: 1px solid #E2E8F0; border-radius: 6px; overflow: hidden;">${rows}</div>`);
      } catch (err) {
        $resBox.html(`<div style="color: #DC2626;">${frappe.utils.escape_html(extractServerError(err))}</div>`);
      }
    });

    $wrapper.on('click', '.btn-submit-assign', async function() {
      const wo = findSelectedWo();
      if (!wo || isSubmitting) return;
      const technician = $wrapper.find('.form-assign-tech').val();
      const required_skill = $wrapper.find('.form-assign-skill').val().trim();
      const starts_at = fromDatetimeLocalValue($wrapper.find('.form-assign-start').val());
      const ends_at = fromDatetimeLocalValue($wrapper.find('.form-assign-end').val());

      const $fb = $wrapper.find('.disp-action-feedback');
      if (!technician || !required_skill || !starts_at || !ends_at) {
        $fb.css({ display: 'block', background: '#FEF2F2', border: '1px solid #FECACA', color: '#DC2626' })
          .text('Vui lòng nhập đầy đủ kỹ thuật viên, kỹ năng và khung giờ hợp lệ.');
        return;
      }

      const payload = {
        work_order_id: wo.work_order,
        technician,
        starts_at,
        ends_at,
        required_skill,
        expected_revision: wo.revision
      };
      isSubmitting = true;
      const $btn = $(this);
      $btn.prop('disabled', true).text('Đang ghi nhận...');
      $fb.hide();

      try {
        const response = await executeCommand('assign', payload, intent.key('assign', payload), 'Đang khóa lịch và xác nhận phân công...');
        const receipt = response.message;
        if (receipt && receipt.doctype && receipt.name) {
          intent.clear();
          if (dialog) dialog.shdDirty = false;
          frappe.show_alert({ message: `Đã phân công ${receipt.name} (rev ${receipt.revision})`, indicator: 'green' });
          await loadSchedule();
          if (typeof refreshParent === 'function') refreshParent();
        }
      } catch (err) {
        const msg = extractServerError(err);
        const staleBtn = msg.includes('STALE_VERSION')
          ? ' <button class="btn btn-default btn-xs disp-reload-stale" style="margin-left: 6px;">Tải lại lịch mới nhất</button>'
          : '';
        $fb.css({ display: 'block', background: '#FEF2F2', border: '1px solid #FECACA', color: '#DC2626' })
          .html(`<b>Từ chối phân công:</b> ${frappe.utils.escape_html(msg)}${staleBtn}`);
      } finally {
        isSubmitting = false;
        $btn.prop('disabled', false).text(wo.status === 'Assigned' ? 'Cập nhật lịch / Đổi KTV' : 'Xác nhận phân công');
      }
    });

    $wrapper.on('click', '.disp-reload-stale', () => loadSchedule());
    $wrapper.on('click', '.disp-open-tech', () => openWorkTab?.('tech', selectedWoName));
    $wrapper.on('click', '.disp-open-acceptance', () => openWorkTab?.('acceptance', selectedWoName));

    if (dialog) dialog.show();
    loadSchedule();
    return {
      refresh(workOrder = '') {
        if (workOrder || initialWorkOrder) {
          selectedWoName = workOrder || null;
          filters.work_order = workOrder;
          $wrapper.find('.disp-wo').val(workOrder);
          initialWorkOrder = workOrder;
        }
        return loadSchedule();
      }
    };
  }

  function formatLocalDatetime(dateObj) {
    const y = dateObj.getFullYear();
    const m = String(dateObj.getMonth() + 1).padStart(2, '0');
    const d = String(dateObj.getDate()).padStart(2, '0');
    const hh = String(dateObj.getHours()).padStart(2, '0');
    const mm = String(dateObj.getMinutes()).padStart(2, '0');
    const ss = String(dateObj.getSeconds()).padStart(2, '0');
    return `${y}-${m}-${d} ${hh}:${mm}:${ss}`;
  }

  function ensureTechWorkspaceStyles() {
    if (document.getElementById('shd-tech-ws-styles')) return;
    const style = document.createElement('style');
    style.id = 'shd-tech-ws-styles';
    style.textContent = `
      .shd-tech-ws, .shd-tech-ws * { box-sizing: border-box; }
      .shd-tech-ws {
        font-family: Inter, -apple-system, BlinkMacSystemFont, sans-serif;
        color: #0F172A;
        display: flex;
        flex-direction: column;
        gap: 10px;
        width: 100%;
        max-width: 100%;
        overflow-x: hidden;
      }
      .shd-tech-grid {
        display: grid;
        grid-template-columns: 310px minmax(0, 1fr);
        gap: 12px;
        align-items: start;
        width: 100%;
      }
      .shd-tech-grid > *, .shd-tech-row-2 > *, .shd-tech-row-3 > * {
        min-width: 0;
        max-width: 100%;
      }
      .shd-tech-ws input, .shd-tech-ws select, .shd-tech-ws textarea {
        max-width: 100%;
        min-width: 0;
      }
      .shd-tech-ws input[type="text"], .shd-tech-ws input[type="file"], .shd-tech-ws select, .shd-tech-ws textarea {
        width: 100%;
      }
      .shd-tech-ws input[type="checkbox"] {
        width: auto;
        flex-shrink: 0;
      }
      .shd-tech-ws code {
        word-break: break-word;
      }
      .shd-tech-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 12px;
        width: 100%;
        max-width: 100%;
        min-width: 0;
        overflow-x: hidden;
        overflow-wrap: anywhere;
      }
      .shd-tech-wo-item {
        padding: 8px 10px;
        border: 1px solid #E2E8F0;
        border-radius: 6px;
        cursor: pointer;
        background: #FFFFFF;
        margin-bottom: 6px;
      }
      .shd-tech-wo-item.is-selected {
        border-color: #2563EB;
        background: #EFF6FF;
      }
      .shd-tech-steps {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
      }
      .shd-tech-step {
        font-size: 11px;
        padding: 4px 8px;
        border-radius: 999px;
        border: 1px solid #CBD5E1;
        background: #F8FAFC;
        color: #475569;
        font-weight: 600;
      }
      .shd-tech-step.is-done {
        background: #ECFDF5;
        border-color: #A7F3D0;
        color: #047857;
      }
      .shd-tech-step.is-active {
        background: #DBEAFE;
        border-color: #93C5FD;
        color: #1D4ED8;
      }
      .shd-tech-row-2 {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 8px;
      }
      .shd-tech-row-3 {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 6px;
        margin-top: 8px;
      }
      @media (max-width: 767px) {
        .shd-tech-grid {
          grid-template-columns: minmax(0, 1fr);
        }
        .shd-tech-row-2, .shd-tech-row-3 {
          grid-template-columns: minmax(0, 1fr);
        }
        .shd-tech-ws .btn {
          width: 100%;
          min-height: 36px;
        }
        .shd-tech-ws .shd-tech-inline-btn {
          width: auto;
        }
      }
    `;
    document.head.appendChild(style);
  }

  function openTechnicianWorkspace(refreshParent, initialWorkOrder, $pageHost, openWorkTab) {
    ensureTechWorkspaceStyles();

    let wsData = null;
    let selectedWoName = initialWorkOrder || null;
    let filterStatus = '';
    let includeCompleted = false;
    let isLoading = false;
    let pendingLoad;
    let isSubmitting = false;
    const intent = commandIntent();
    let serverClockDeltaMs = 0;

    function currentServerDatetime() {
      return formatLocalDatetime(new Date(Date.now() + serverClockDeltaMs));
    }

    const dialog = !$pageHost && workspaceDialog({
      title: 'Tác nghiệp kỹ thuật viên',
      size: 'extra-large'
    });

    const $wrapper = $(`
      <div class="shd-tech-ws">
        <div class="shd-tech-card" style="background: #F8FAFC; display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end; justify-content: space-between;">
          <div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end; flex: 1; min-width: 0;">
            <div style="min-width: 0; flex: 1;">
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Trạng thái công việc</label>
              <select class="form-control input-sm tech-filter-status" style="height: 34px; font-size: 12px;">
                <option value="">Tất cả trạng thái</option>
                <option value="Assigned">Đã phân công</option>
                <option value="In progress">Đang thực hiện</option>
                <option value="Technically complete">Hoàn tất kỹ thuật</option>
                <option value="Customer accepted">Khách đã nghiệm thu</option>
              </select>
            </div>
            <label style="display: flex; align-items: center; gap: 6px; font-size: 12px; margin: 0 4px 6px 0; cursor: pointer;">
              <input type="checkbox" class="tech-include-completed">
              <span>Hiện cả công việc đã đóng / hủy</span>
            </label>
          </div>
          <div style="display: flex; gap: 6px; align-items: center; flex-wrap: wrap;">
            <span class="tech-scope-badge" style="font-size: 11px; color: #475569;"></span>
            <button type="button" class="btn btn-default btn-sm tech-btn-refresh shd-tech-inline-btn">Làm mới</button>
          </div>
        </div>

        <div class="shd-tech-grid">
          <div class="shd-tech-card">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
              <span style="font-weight: 600; font-size: 13px;">Công việc được giao</span>
              <span class="tech-wo-count" style="font-size: 11px; color: #64748B;">0 WO</span>
            </div>
            <div class="tech-wo-list" style="max-height: 520px; overflow-y: auto;">
              <div style="padding: 16px; text-align: center; color: #64748B; font-size: 12px;">Đang tải danh sách công việc...</div>
            </div>
          </div>

          <div class="tech-detail-pane" style="display: flex; flex-direction: column; gap: 10px; min-width: 0;">
            <div class="shd-tech-card" style="text-align: center; color: #64748B; font-size: 13px; padding: 28px 12px;">
              Chọn một gói công việc để bắt đầu hoặc tiếp tục tác nghiệp hiện trường.
            </div>
          </div>
        </div>
      </div>
    `);

    ($pageHost || dialog.$body).html($wrapper);
    $wrapper.on('click', '.shd-tech-step', function() {
      const target = $wrapper.find(`[data-section="${$(this).attr('data-target')}"]`)[0]
        || $wrapper.find('[data-section="visit-history"]')[0];
      target?.scrollIntoView({behavior:'smooth', block:'start'});
    });

    function statusBadgeHtml(status) {
      const palette = {
        Planned: 'background: #E0E7FF; color: #3730A3;',
        Assigned: 'background: #DBEAFE; color: #1D4ED8;',
        'In progress': 'background: #FEF3C7; color: #B45309;',
        'Technically complete': 'background: #D1FAE5; color: #047857;',
        'Customer accepted': 'background: #DCFCE7; color: #166534;',
        Closed: 'background: #F1F5F9; color: #334155;',
        Started: 'background: #FEF3C7; color: #B45309;',
        Completed: 'background: #D1FAE5; color: #047857;',
        Incomplete: 'background: #FEE2E2; color: #B91C1C;'
      };
      return `<span class="badge" style="${palette[status] || 'background: #F1F5F9; color: #334155;'} font-weight: 600;">${frappe.utils.escape_html(statusLabel(status || ''))}</span>`;
    }

    async function runTechCommand(command, payload, freezeMsg) {
      if (isSubmitting) return null;
      isSubmitting = true;
      const key = intent.key(command, payload);
      try {
        const res = await executeCommand(command, payload, key, freezeMsg || 'Đang thực hiện thao tác...');
        intent.clear();
        if (dialog) dialog.shdDirty = false;
        frappe.show_alert({
          message: `Đã ghi nhận: ${labels[command] || command}`,
          indicator: 'green'
        });
        await loadWorkspace(selectedWoName);
        if (typeof refreshParent === 'function') refreshParent();
        return res;
      } catch (err) {
        frappe.msgprint({
          title: 'Không thể thực hiện thao tác',
          indicator: 'red',
          message: frappe.utils.escape_html(extractServerError(err))
        });
        return null;
      } finally {
        isSubmitting = false;
      }
    }

    function renderWoList() {
      const wos = (wsData && wsData.work_orders) || [];
      $wrapper.find('.tech-wo-count').text(`${wos.length} WO`);
      const scopeText = wsData && wsData.is_pure_technician
        ? `KTV: ${wsData.actor} (chỉ WO được phân công)`
        : `Tài khoản: ${(wsData && wsData.actor) || ''}`;
      $wrapper.find('.tech-scope-badge').text(scopeText);

      const $list = $wrapper.find('.tech-wo-list');
      if (!wos.length) {
        $list.html('<div style="padding: 18px 8px; text-align: center; color: #64748B; font-size: 12px;">Không có gói công việc phù hợp bộ lọc.</div>');
        return;
      }

      const html = wos.map(w => {
        const selected = w.work_order === selectedWoName ? 'is-selected' : '';
        const cb = w.callback_context || {};
        const cbBadge = cb.is_callback
          ? '<span class="badge" style="background: #FEE2E2; color: #B91C1C;">Callback</span>'
          : '';
        const mvBadge = cb.visit_count > 1
          ? `<span class="badge" style="background: #FEF3C7; color: #92400E;">${cb.visit_count} lượt</span>`
          : '';
        return `
          <div class="shd-tech-wo-item ${selected}" data-wo="${frappe.utils.escape_html(w.work_order)}">
            <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap;">
              <strong style="font-size: 12px; font-family: 'JetBrains Mono', monospace;">${frappe.utils.escape_html(w.work_order)}</strong>
              <div>${statusBadgeHtml(w.status)} ${cbBadge} ${mvBadge}</div>
            </div>
            <div style="font-size: 12px; font-weight: 500; margin-top: 4px;">${frappe.utils.escape_html(w.subject || w.scope || '')}</div>
            <div style="font-size: 11px; color: #475569; margin-top: 2px;">
              ${frappe.utils.escape_html(w.customer || '')}${w.site_title ? ' · ' + frappe.utils.escape_html(w.site_title) : ''}
              ${w.equipment_code ? ' · TB: ' + frappe.utils.escape_html(w.equipment_code) : ''}
            </div>
            <div style="font-size: 11px; color: #64748B; margin-top: 2px;">
              Lịch: ${frappe.utils.escape_html(w.scheduled_start_local || 'Chưa xếp lịch')}${w.scheduled_end_local ? ' → ' + frappe.utils.escape_html(w.scheduled_end_local) : ''}
            </div>
          </div>
        `;
      }).join('');
      $list.html(html);
    }

    function renderDetail() {
      const $pane = $wrapper.find('.tech-detail-pane');
      const detail = wsData && wsData.detail;
      if (!detail || !detail.work_order) {
        $pane.html('<div class="shd-tech-card" style="text-align: center; color: #64748B; font-size: 13px; padding: 28px 12px;">Chọn một gói công việc để xem chi tiết và thao tác.</div>');
        return;
      }

      const wo = detail.work_order;
      const wf = detail.workflow_state || {};
      const visits = detail.visits || [];
      const reservations = detail.reservations || [];
      const woAttachments = detail.wo_attachments || [];
      const allAttachments = [
        ...woAttachments,
        ...visits.flatMap(v => v.attachments || [])
      ];
      const cb = wo.callback_context || {};
      const est = detail.estimate_gate || {};
      const activeVisit = visits.find(v => v.status === 'Started') || null;
      const loggableVisits = visits.filter(v => ['Completed', 'Incomplete'].includes(v.status) && Number(v.remaining_loggable_hours) > 0);
      const nowStr = currentServerDatetime();

      const step1Class = activeVisit || visits.length ? 'is-done' : (wf.can_start_visit ? 'is-active' : '');
      const step2Class = activeVisit ? 'is-active' : (visits.some(v => v.status === 'Completed') ? 'is-done' : '');
      const step3Class = visits.some(v => v.status === 'Completed') ? 'is-done' : (activeVisit ? 'is-active' : '');
      const step4Class = visits.some(v => (v.time_logs || []).length > 0) ? 'is-done' : (wf.can_log_time ? 'is-active' : '');
      const step5Class = wf.is_technically_complete ? 'is-done' : (wf.can_restore ? 'is-active' : '');

      let estHtml = '';
      if (est.has_estimate) {
        const estStatus = est.gate_visible
          ? `Dự toán ${frappe.utils.escape_html(est.estimate_id || '')}: <strong>${frappe.utils.escape_html(est.status || '')}</strong>${est.is_expired ? ' (Đã hết hạn)' : ''}`
          : frappe.utils.escape_html(est.note || 'Gói công việc có dự toán đính kèm.');
        estHtml = `<div style="font-size: 12px; padding: 6px 8px; border-radius: 6px; background: #FFFBEB; border: 1px solid #FDE68A; color: #92400E;">${estStatus}</div>`;
      }

      const cbInfo = cb.incident
        ? `Sự cố: <strong>${frappe.utils.escape_html(cb.incident)}</strong> · Số lượt tác nghiệp: <strong>${cb.visit_count || 0}</strong>${cb.is_callback ? ` · <span style="color:#B91C1C;font-weight:600;">Tái phát từ ${frappe.utils.escape_html(cb.callback_of || '')}</span>` : ' · Không phải ca tái phát'}${cb.visit_count > 1 ? ' · <span style="color:#B45309;">Nhiều lượt xử lý (ảnh hưởng FTFR)</span>' : ''}`
        : `Nguồn: ${frappe.utils.escape_html(wo.origin_doctype || '')} ${frappe.utils.escape_html(wo.origin_id || '')} · Số lượt tác nghiệp: <strong>${cb.visit_count || 0}</strong>`;

      let startCardHtml = '';
      if (wf.can_start_visit) {
        startCardHtml = `
          <div class="shd-tech-card" data-section="start-visit">
            <div style="font-weight: 600; font-size: 13px; margin-bottom: 8px;">1. Bắt đầu chuyến đi</div>
            <div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end;">
              <div style="flex: 1; min-width: 0;">
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Thời điểm bắt đầu (YYYY-MM-DD HH:MM:SS)</label>
                <input type="text" class="form-control input-sm tech-start-at" value="${nowStr}">
              </div>
              <button type="button" class="btn btn-primary btn-sm tech-btn-start-visit">Bắt đầu chuyến</button>
            </div>
          </div>
        `;
      }

      let evidenceCardHtml = '';
      const targetOpts = [];
      if (activeVisit) {
        targetOpts.push(`<option value="SHD Visit::${frappe.utils.escape_html(activeVisit.visit)}">SHD Visit (${frappe.utils.escape_html(activeVisit.visit)} — Đang Started)</option>`);
      }
      targetOpts.push(`<option value="SHD Work Order::${frappe.utils.escape_html(wo.work_order)}">Gói công việc (${frappe.utils.escape_html(wo.work_order)})</option>`);

      const filesHtml = allAttachments.length
        ? allAttachments.map(f => `
            <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; padding: 6px 8px; border: 1px solid #E2E8F0; border-radius: 6px; margin-top: 6px; font-size: 12px; flex-wrap: wrap;">
              <div style="min-width: 0;">
                <a href="${frappe.utils.escape_html(f.file_url || '#')}" target="_blank" rel="noopener noreferrer" style="font-weight: 600; color: #1D4ED8; word-break: break-all;">${frappe.utils.escape_html(f.file_name || f.name)}</a>
                <div style="font-size: 11px; color: #64748B;">${frappe.utils.escape_html(f.attached_to_doctype)}: ${frappe.utils.escape_html(f.attached_to_name)} · ${Number(f.file_size || 0)} bytes · Riêng tư (Private)</div>
              </div>
            </div>
          `).join('')
        : '<div style="font-size: 12px; color: #64748B; margin-top: 6px;">Chưa có tệp bằng chứng riêng tư nào.</div>';

      evidenceCardHtml = `
        <div class="shd-tech-card" data-section="evidence">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap; margin-bottom: 6px;">
            <span style="font-weight: 600; font-size: 13px;">2. Bằng chứng hiện trường riêng tư</span>
            <span class="badge" style="background: #F1F5F9; color: #334155;">Chỉ người có quyền được xem</span>
          </div>
          ${wf.can_upload_evidence ? `
            <div class="shd-tech-row-2" style="margin-bottom: 8px;">
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Đính kèm vào</label>
                <select class="form-control input-sm tech-file-target">${targetOpts.join('')}</select>
              </div>
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Chọn tệp (jpg, png, webp, pdf, txt, csv ≤ 10MB)</label>
                <input type="file" class="form-control input-sm tech-file-input" accept=".jpg,.jpeg,.png,.gif,.webp,.pdf,.txt,.csv" style="padding-top: 4px;">
              </div>
            </div>
            <button type="button" class="btn btn-default btn-sm tech-btn-upload-file">Tải tệp bằng chứng riêng tư</button>
          ` : '<div style="font-size: 12px; color: #64748B;">Có thể tải bằng chứng khi gói việc đã phân công hoặc đang thực hiện.</div>'}
          <div class="tech-file-list" style="margin-top: 6px;">${filesHtml}</div>
        </div>
      `;

      let materialCardHtml = '';
      if (detail.inventory_scope_restricted) {
        materialCardHtml = `
          <div class="shd-tech-card" data-section="materials">
            <div style="font-weight: 600; font-size: 13px; margin-bottom: 4px;">3. Vật tư giữ chỗ & Xuất dùng</div>
            <div style="font-size: 12px; color: #B45309;">Tài khoản chưa có quyền kho trên công ty/kho của gói việc này.</div>
          </div>
        `;
      } else {
        const resRows = reservations.length
          ? reservations.map(r => `
              <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
                <div style="display: flex; justify-content: space-between; gap: 6px; flex-wrap: wrap;">
                  <strong>${frappe.utils.escape_html(r.item_name || r.item)} (${frappe.utils.escape_html(r.item)})</strong>
                  ${statusBadgeHtml(r.status)}
                </div>
                <div style="font-size: 11px; color: #475569; margin-top: 3px;">
                  Giữ chỗ: <code>${frappe.utils.escape_html(r.reservation)}</code> · Kho: ${frappe.utils.escape_html(r.warehouse)} · Còn lại: <strong>${frappe.utils.escape_html(r.remaining_qty)}</strong> / ${frappe.utils.escape_html(r.quantity)} ${frappe.utils.escape_html(r.uom || '')}
                  ${r.expires_at_local ? ' · Hết hạn: ' + frappe.utils.escape_html(r.expires_at_local) : ''}
                  ${r.is_expired ? ' <span style="color:#DC2626;font-weight:600;">(Đã hết hạn)</span>' : ''}
                </div>
                ${r.can_consume ? `
                  <div style="display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; align-items: center;">
                    <input type="number" step="0.01" min="0.01" max="${frappe.utils.escape_html(r.remaining_qty)}" class="form-control input-sm tech-consume-qty" data-res="${frappe.utils.escape_html(r.reservation)}" value="${frappe.utils.escape_html(r.remaining_qty)}" style="width: 110px;">
                    <button type="button" class="btn btn-primary btn-xs tech-btn-consume" data-res="${frappe.utils.escape_html(r.reservation)}">Xuất dùng vật tư</button>
                  </div>
                ` : ''}
              </div>
            `).join('')
          : '<div style="font-size: 12px; color: #64748B;">Gói việc này chưa có dòng giữ chỗ vật tư.</div>';

        materialCardHtml = `
          <div class="shd-tech-card" data-section="materials">
            <div style="font-weight: 600; font-size: 13px; margin-bottom: 4px;">3. Vật tư giữ chỗ & Xuất dùng</div>
            <div style="font-size: 11px; color: #475569; margin-bottom: 6px;">
              Lưu ý: Chỉ KTV đang có Visit <strong>Started</strong> mới gọi được xuất dùng vật tư (tạo Stock Entry Material Issue). Để nhả giữ chỗ (giải phóng giữ chỗ) hoặc chuyển kho, liên hệ Thủ kho / Điều phối.
            </div>
            ${resRows}
          </div>
        `;
      }

      let finishCardHtml = '';
      if (wf.can_finish_visit && activeVisit) {
        finishCardHtml = `
          <div class="shd-tech-card" data-section="finish-visit">
            <div style="font-weight: 600; font-size: 13px; margin-bottom: 8px;">4. Kết thúc chuyến đi hiện tại (${frappe.utils.escape_html(activeVisit.visit)})</div>
            <div class="shd-tech-row-2">
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Kết quả thực hiện</label>
                <input type="text" class="form-control input-sm tech-finish-outcome" placeholder="vd: Đã thay van áp suất, chạy thử ổn">
              </div>
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Thời điểm kết thúc</label>
                <input type="text" class="form-control input-sm tech-finish-at" value="${nowStr}">
              </div>
            </div>
            <div style="margin-top: 8px;">
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Ghi chú bằng chứng hiện trường</label>
              <textarea rows="2" class="form-control input-sm tech-finish-notes" placeholder="Mô tả tình trạng thiết bị, kiểm tra an toàn..."></textarea>
            </div>
            <div style="margin-top: 8px;">
              <label style="font-size: 12px; display: flex; align-items: center; gap: 6px; cursor: pointer;">
                <input type="checkbox" class="tech-finish-completed" checked>
                <span>Đã hoàn thành công việc trong lượt này. Bỏ chọn nếu cần lượt tác nghiệp tiếp theo.</span>
              </label>
            </div>
            <button type="button" class="btn btn-primary btn-sm tech-btn-finish-visit" data-visit="${frappe.utils.escape_html(activeVisit.visit)}" style="margin-top: 8px;">Kết thúc chuyến</button>
          </div>
        `;
      }

      let logTimeCardHtml = '';
      if (wf.can_log_time && loggableVisits.length) {
        const vOpts = loggableVisits.map(v => {
          const rem = v.remaining_loggable_hours !== null && v.remaining_loggable_hours !== undefined ? v.remaining_loggable_hours : '';
          return `<option value="${frappe.utils.escape_html(v.visit)}" data-rem="${rem}">${frappe.utils.escape_html(v.visit)} (${frappe.utils.escape_html(statusLabel(v.status))}, tối đa còn ${rem === '' ? '?' : rem} giờ)</option>`;
        }).join('');
        const firstRem = loggableVisits[0].remaining_loggable_hours;
        const defaultHrs = Math.min(1, Number(firstRem));
        logTimeCardHtml = `
          <div class="shd-tech-card" data-section="log-time">
            <div style="font-weight: 600; font-size: 13px; margin-bottom: 8px;">5. Ghi nhận giờ công</div>
            <div class="shd-tech-row-2">
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Chuyến đi</label>
                <select class="form-control input-sm tech-log-visit">${vOpts}</select>
              </div>
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Loại công việc</label>
                <select class="form-control input-sm tech-log-kind">
                  <option value="Labor">Thi công / Sửa chữa</option>
                  <option value="Travel">Di chuyển</option>
                  <option value="Waiting">Chờ hiện trường</option>
                </select>
              </div>
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Số giờ thực tế</label>
                <input type="number" step="any" min="0.0001" class="form-control input-sm tech-log-hours" value="${defaultHrs}">
              </div>
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Số giờ tính phí</label>
                <input type="number" step="any" min="0" class="form-control input-sm tech-log-billable" value="${defaultHrs}">
              </div>
            </div>
            <button type="button" class="btn btn-default btn-sm tech-btn-log-time" style="margin-top: 8px;">Ghi nhận giờ công</button>
          </div>
        `;
      }

      if (!loggableVisits.length && visits.some(v => ['Completed', 'Incomplete'].includes(v.status))) {
        logTimeCardHtml = '<div class="shd-tech-card" data-section="log-time"><strong>Giờ công đã ghi đủ</strong><p class="text-muted" style="margin:4px 0 0;">Không còn thời lượng có thể ghi thêm cho các lượt đã kết thúc.</p></div>';
      }

      let restoreCardHtml = '';
      if (wf.can_restore) {
        restoreCardHtml = `
          <div class="shd-tech-card" data-section="restore" style="border-color: #A7F3D0; background: #F0FDF4;">
            <div style="font-weight: 600; font-size: 13px; color: #065F46; margin-bottom: 4px;">6. Xác nhận hoàn tất kỹ thuật / Khôi phục vận hành</div>
            <div style="font-size: 11px; color: #047857; margin-bottom: 8px;">
              Thao tác này xác nhận <strong>hoàn tất kỹ thuật</strong>. Khách hàng nghiệm thu và đóng yêu cầu là các bước tiếp theo.
            </div>
            <div class="shd-tech-row-2">
              <div>
                <label style="font-size: 11px; color: #065F46; display: block; margin-bottom: 2px;">Tiêu chí khôi phục</label>
                <input type="text" class="form-control input-sm tech-restore-criteria" value="Thiết bị hoạt động bình thường sau sửa chữa">
              </div>
              <div>
                <label style="font-size: 11px; color: #065F46; display: block; margin-bottom: 2px;">Thời điểm khôi phục</label>
                <input type="text" class="form-control input-sm tech-restore-at" value="${nowStr}">
              </div>
            </div>
            <div class="shd-tech-row-3">
              <div>
                <label style="font-size: 11px; color: #065F46; display: block; margin-bottom: 2px;">Chỉ tiêu đo</label>
                <input type="text" class="form-control input-sm tech-restore-metric" value="operating_pressure">
              </div>
              <div>
                <label style="font-size: 11px; color: #065F46; display: block; margin-bottom: 2px;">Giá trị</label>
                <input type="text" class="form-control input-sm tech-restore-value" value="8.0">
              </div>
              <div>
                <label style="font-size: 11px; color: #065F46; display: block; margin-bottom: 2px;">Đơn vị</label>
                <input type="text" class="form-control input-sm tech-restore-unit" value="bar">
              </div>
            </div>
            <button type="button" class="btn btn-success btn-sm tech-btn-restore" style="margin-top: 8px;">Xác nhận hoàn tất kỹ thuật</button>
          </div>
        `;
      } else if (wf.awaiting_customer_acceptance) {
        restoreCardHtml = `
          <div class="shd-tech-card" data-section="restore" style="border-color: #93C5FD; background: #EFF6FF;">
            <div style="font-weight: 600; font-size: 13px; color: #1E40AF;">Đã hoàn tất kỹ thuật</div>
            <div style="font-size: 12px; color: #1D4ED8; margin-top: 4px;">
              Đang chờ khách hàng hoặc điều phối viên có thẩm quyền xác nhận nghiệm thu. Kỹ thuật viên không tự nghiệm thu thay khách hàng.
            </div>
          </div>
        `;
      } else if (wf.is_customer_accepted) {
        restoreCardHtml = `
          <div class="shd-tech-card" data-section="restore" style="border-color: #A7F3D0; background: #ECFDF5;">
            <div style="font-weight: 600; font-size: 13px; color: #065F46;">Khách hàng đã nghiệm thu (${frappe.utils.escape_html(statusLabel(wo.status))})</div>
            <div style="font-size: 12px; color: #047857; margin-top: 4px;">
              Khôi phục lúc: ${frappe.utils.escape_html(wo.restored_at || '-')} · Nghiệm thu lúc: ${frappe.utils.escape_html(wo.accepted_at || '-')}
            </div>
          </div>
        `;
      }

      const visitsHtml = visits.length
        ? visits.map(v => {
            const logsTxt = (v.time_logs || []).map(l => `${statusLabel(l.work_kind)}: ${l.hours} giờ (tính phí ${l.billable_hours} giờ)`).join('; ');
            const matTxt = (v.material_uses || []).map(m => `${m.item} × ${m.quantity} (${m.warehouse})`).join('; ');
            return `
              <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px;">
                  <strong>Lượt #${v.sequence}: ${frappe.utils.escape_html(v.visit)}</strong>
                  ${statusBadgeHtml(v.status)}
                </div>
                <div style="font-size: 11px; color: #475569; margin-top: 3px;">
                  Bắt đầu: ${frappe.utils.escape_html(v.started_at_local || '-')} · Kết thúc: ${frappe.utils.escape_html(v.ended_at_local || 'Đang mở')}
                  ${v.duration_hours !== null && v.duration_hours !== undefined ? ` · Thời lượng: ${v.duration_hours}h` : ''}
                </div>
                ${v.outcome ? `<div style="font-size: 12px; margin-top: 4px;">Kết quả: ${frappe.utils.escape_html(v.outcome)}</div>` : ''}
                ${logsTxt ? `<div style="font-size: 11px; color: #0369A1; margin-top: 3px;">Giờ công: ${frappe.utils.escape_html(logsTxt)}</div>` : ''}
                ${matTxt ? `<div style="font-size: 11px; color: #047857; margin-top: 3px;">Vật tư đã dùng: ${frappe.utils.escape_html(matTxt)}</div>` : ''}
              </div>
            `;
          }).join('')
        : '<div style="font-size: 12px; color: #64748B;">Chưa có lượt tác nghiệp nào cho gói việc này.</div>';

      $pane.html(`
        <div class="shd-tech-card">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; flex-wrap: wrap;">
            <div>
              <div style="font-size: 15px; font-weight: 700;">${frappe.utils.escape_html(wo.work_order)} · ${frappe.utils.escape_html(wo.subject || wo.scope || '')}</div>
              <div style="font-size: 12px; color: #475569; margin-top: 2px;">
                Khách hàng: <strong>${frappe.utils.escape_html(wo.customer || '')}</strong> · Địa điểm: ${frappe.utils.escape_html(wo.site_title || wo.site || '')}
                ${wo.equipment_code ? ` · Thiết bị: ${frappe.utils.escape_html(wo.equipment_code)} (${frappe.utils.escape_html(wo.equipment_model || '')})` : ''}
              </div>
              <div style="font-size: 11px; color: #64748B; margin-top: 2px;">
                KTV: ${frappe.utils.escape_html(wo.technician || 'Chưa gán')} · Hạn phản hồi: ${frappe.utils.escape_html(wo.response_due || '-')} · Hạn khôi phục: ${frappe.utils.escape_html(wo.restoration_due || '-')}
              </div>
            </div>
            <div>${statusBadgeHtml(wo.status)}</div>
          </div>

          <div style="margin-top: 8px; font-size: 12px; padding: 6px 8px; border-radius: 6px; background: #F8FAFC; border: 1px solid #E2E8F0;">
            ${cbInfo}
          </div>
          ${estHtml ? `<div style="margin-top: 6px;">${estHtml}</div>` : ''}

          <div class="shd-tech-steps" style="margin-top: 10px;">
            <button type="button" class="shd-tech-step ${step1Class}" data-target="start-visit">1. Bắt đầu chuyến</button>
            <button type="button" class="shd-tech-step ${step2Class}" data-target="evidence">2. Vật tư & Bằng chứng</button>
            <button type="button" class="shd-tech-step ${step3Class}" data-target="finish-visit">3. Kết thúc chuyến</button>
            <button type="button" class="shd-tech-step ${step4Class}" data-target="log-time">4. Ghi giờ công</button>
            <button type="button" class="shd-tech-step ${step5Class}" data-target="restore">5. Hoàn tất kỹ thuật</button>
          </div>
        </div>

        ${startCardHtml}
        ${evidenceCardHtml}
        ${materialCardHtml}
        ${finishCardHtml}
        ${logTimeCardHtml}
        ${restoreCardHtml}
        ${openWorkTab && wf.awaiting_customer_acceptance ? `<div class="shd-tech-card">
          <button type="button" class="btn btn-primary btn-sm tech-open-acceptance">Mở nghiệm thu</button>
        </div>` : ''}

        <div class="shd-tech-card" data-section="visit-history">
          <div style="font-weight: 600; font-size: 13px; margin-bottom: 4px;">Lịch sử lượt tác nghiệp</div>
          ${visitsHtml}
        </div>
      `);
    }

    async function loadWorkspace(preferredWo) {
      if (isLoading) { pendingLoad = () => loadWorkspace(preferredWo); return; }
      isLoading = true;
      try {
        const res = await frappe.call({
          method: 'smart_helpdesk.service_queries.get_technician_workspace',
          type: 'POST',
          args: {
            work_order_id: preferredWo || '',
            status: filterStatus || '',
            include_completed: includeCompleted ? 1 : 0
          }
        });
        if (pendingLoad) return;
        wsData = (res && res.message && res.message.data) || {};
        if (wsData.server_now_local) {
          const srvMs = new Date(String(wsData.server_now_local).replace(' ', 'T')).getTime();
          if (Number.isFinite(srvMs)) {
            serverClockDeltaMs = srvMs - Date.now();
          }
        }
        selectedWoName = wsData.selected_work_order || ((wsData.work_orders || [])[0] && wsData.work_orders[0].work_order) || null;
        renderWoList();
        renderDetail();
      } catch (err) {
        $wrapper.find('.tech-detail-pane').html(`
          <div class="shd-tech-card" style="border-color: #FECACA; background: #FEF2F2; color: #991B1B; font-size: 12px;">
            Không thể tải không gian tác nghiệp KTV: ${frappe.utils.escape_html(extractServerError(err))}
          </div>
        `);
      } finally {
        isLoading = false;
        const reload = pendingLoad;
        pendingLoad = null;
        if (reload) reload();
      }
    }

    $wrapper.on('change', '.tech-filter-status', function() {
      filterStatus = $(this).val();
      loadWorkspace(null);
    });

    $wrapper.on('change', '.tech-include-completed', function() {
      includeCompleted = $(this).is(':checked');
      loadWorkspace(null);
    });

    $wrapper.on('click', '.tech-btn-refresh', () => loadWorkspace(selectedWoName));

    $wrapper.on('click', '.shd-tech-wo-item', function() {
      const woId = $(this).attr('data-wo');
      if (woId && !isSubmitting) {
        selectedWoName = woId;
        $wrapper.find('.tech-detail-pane').html('<div class="shd-tech-card" role="status">Đang tải gói công việc…</div>');
        loadWorkspace(woId);
      }
    });

    $wrapper.on('click', '.tech-btn-start-visit', async function() {
      if (!selectedWoName) return;
      const occurredAt = ($wrapper.find('.tech-start-at').val() || '').trim() || currentServerDatetime();
      await runTechCommand('start_visit', {
        work_order_id: selectedWoName,
        occurred_at: occurredAt
      }, 'Đang mở chuyến đi...');
    });

    $wrapper.on('click', '.tech-btn-upload-file', async function() {
      if (isSubmitting) return;
      const targetVal = ($wrapper.find('.tech-file-target').val() || '').split('::');
      const doctype = targetVal[0];
      const docname = targetVal[1];
      const inputEl = $wrapper.find('.tech-file-input').get(0);
      const fileObj = inputEl && inputEl.files && inputEl.files[0];
      if (!doctype || !docname) {
        frappe.msgprint('Chưa xác định hồ sơ đính kèm.');
        return;
      }
      if (!fileObj) {
        frappe.msgprint('Vui lòng chọn tệp bằng chứng để tải lên.');
        return;
      }

      isSubmitting = true;
      const $btn = $(this);
      $btn.prop('disabled', true).text('Đang tải tệp...');
      try {
        const fd = new FormData();
        fd.append('attached_to_doctype', doctype);
        fd.append('attached_to_name', docname);
        fd.append('is_private', '1');
        fd.append('file', fileObj);

        const resp = await fetch('/api/method/smart_helpdesk.service_queries.upload_evidence', {
          method: 'POST',
          headers: {
            Accept: 'application/json',
            'X-Frappe-CSRF-Token': frappe.csrf_token || ''
          },
          body: fd
        });
        const body = await resp.json().catch(() => ({}));
        if (!resp.ok || body.exc) {
          throw new Error(extractServerError(body));
        }
        frappe.show_alert({ message: 'Đã tải lên tệp bằng chứng riêng tư', indicator: 'green' });
        await loadWorkspace(selectedWoName);
      } catch (err) {
        frappe.msgprint({
          title: 'Lỗi tải bằng chứng',
          indicator: 'red',
          message: frappe.utils.escape_html(extractServerError(err))
        });
      } finally {
        isSubmitting = false;
        $btn.prop('disabled', false).text('Tải tệp bằng chứng riêng tư');
      }
    });

    $wrapper.on('click', '.tech-btn-consume', async function() {
      const resId = $(this).attr('data-res');
      const activeVisitId = wsData && wsData.detail && wsData.detail.workflow_state && wsData.detail.workflow_state.active_visit_id;
      if (!resId || !activeVisitId) return;
      const qtyStr = ($wrapper.find(`.tech-consume-qty[data-res="${resId}"]`).val() || '').trim();
      const qty = Number(qtyStr);
      if (!qty || qty <= 0) {
        frappe.msgprint('Số lượng xuất dùng phải lớn hơn 0.');
        return;
      }
      await runTechCommand('consume', {
        reservation: resId,
        visit: activeVisitId,
        quantity: qty
      }, 'Đang xuất dùng vật tư...');
    });

    $wrapper.on('click', '.tech-btn-finish-visit', async function() {
      const visitId = $(this).attr('data-visit');
      if (!visitId) return;
      const outcome = ($wrapper.find('.tech-finish-outcome').val() || '').trim();
      const notes = ($wrapper.find('.tech-finish-notes').val() || '').trim();
      const occurredAt = ($wrapper.find('.tech-finish-at').val() || '').trim() || currentServerDatetime();
      const completed = $wrapper.find('.tech-finish-completed').is(':checked');
      if (!outcome) {
        frappe.msgprint('Vui lòng nhập kết quả thực hiện.');
        return;
      }
      const evidencePayload = {
        notes: notes || outcome,
        checklist_completed: completed,
        uploaded_files: ((wsData && wsData.detail && wsData.detail.wo_attachments) || []).length
          + (((wsData && wsData.detail && wsData.detail.visits) || []).find(v => v.visit === visitId)?.attachments || []).length
      };
      await runTechCommand('finish_visit', {
        visit: visitId,
        outcome,
        evidence: evidencePayload,
        occurred_at: occurredAt,
        completed
      }, 'Đang kết thúc chuyến đi...');
    });

    $wrapper.on('change', '.tech-log-visit', function() {
      const rem = Number($(this).find(':selected').attr('data-rem'));
      if (rem > 0) {
        const val = Math.min(1, rem);
        $wrapper.find('.tech-log-hours').val(val);
        $wrapper.find('.tech-log-billable').val(val);
      }
    });

    $wrapper.on('click', '.tech-btn-log-time', async function() {
      const visitId = $wrapper.find('.tech-log-visit').val();
      const workKind = $wrapper.find('.tech-log-kind').val();
      const hours = Number($wrapper.find('.tech-log-hours').val());
      const billableHours = Number($wrapper.find('.tech-log-billable').val());
      const remaining = Number($wrapper.find('.tech-log-visit :selected').attr('data-rem'));
      if (!visitId || !Number.isFinite(hours) || hours <= 0 || hours > remaining || !Number.isFinite(billableHours) || billableHours < 0 || billableHours > hours) {
        frappe.msgprint('Giờ công phải lớn hơn 0 và không vượt thời lượng còn lại; giờ tính phí không vượt giờ thực tế.');
        return;
      }
      await runTechCommand('log_time', {
        visit: visitId,
        hours,
        billable_hours: Number.isFinite(billableHours) ? billableHours : 0,
        work_kind: workKind
      }, 'Đang ghi nhận giờ công...');
    });

    $wrapper.on('click', '.tech-btn-restore', async function() {
      if (!selectedWoName) return;
      const criteria = ($wrapper.find('.tech-restore-criteria').val() || '').trim();
      const occurredAt = ($wrapper.find('.tech-restore-at').val() || '').trim() || currentServerDatetime();
      const metric = ($wrapper.find('.tech-restore-metric').val() || '').trim();
      const value = ($wrapper.find('.tech-restore-value').val() || '').trim();
      const unit = ($wrapper.find('.tech-restore-unit').val() || '').trim();
      if (!criteria || !metric || !value) {
        frappe.msgprint('Vui lòng nhập đầy đủ tiêu chí và thông số đo kiểm trước khi xác nhận hoàn tất kỹ thuật.');
        return;
      }
      await runTechCommand('restore', {
        work_order_id: selectedWoName,
        criteria,
        measurements: [{ metric, value, unit }],
        occurred_at: occurredAt
      }, 'Đang ghi nhận hoàn tất kỹ thuật...');
    });

    $wrapper.on('click', '.tech-open-acceptance', () => openWorkTab?.('acceptance', selectedWoName));
    if (dialog) dialog.show();
    loadWorkspace(selectedWoName);
    return {refresh: loadWorkspace};
  }

  function deskRouteUrl(doctype, name) {
    if (!doctype || !name) return '#';
    const slug = (frappe.router && frappe.router.slug)
      ? frappe.router.slug(doctype)
      : String(doctype).toLowerCase().replace(/\s+/g, '-');
    return `/desk/${slug}/${encodeURIComponent(name)}`;
  }

  function pmDueBadgeHtml(dueState) {
    const map = {
      OVERDUE: 'background: #FEE2E2; color: #B91C1C;',
      DUE_SOON: 'background: #FEF3C7; color: #B45309;',
      ON_SCHEDULE: 'background: #ECFDF5; color: #047857;',
      COMPLETED_ON_TIME: 'background: #D1FAE5; color: #065F46;',
      COMPLETED_LATE: 'background: #FFEDD5; color: #9A3412;',
      CANCELLED: 'background: #F1F5F9; color: #475569;',
      MISSING_DATA: 'background: #F1F5F9; color: #64748B;'
    };
    const labelMap = {
      OVERDUE: 'Quá hạn PM',
      DUE_SOON: 'Đến hạn PM',
      ON_SCHEDULE: 'Trong hạn',
      COMPLETED_ON_TIME: 'Hoàn tất đúng hạn',
      COMPLETED_LATE: 'Hoàn tất trễ hạn',
      CANCELLED: 'Đã hủy',
      MISSING_DATA: 'Thiếu hạn gốc'
    };
    return `<span class="badge" style="${map[dueState] || 'background: #F1F5F9; color: #334155;'} font-weight: 600;">${frappe.utils.escape_html(labelMap[dueState] || dueState || '')}</span>`;
  }

  function findingStatusBadgeHtml(status) {
    const map = {
      Open: 'background: #FEE2E2; color: #B91C1C;',
      Monitoring: 'background: #FEF3C7; color: #92400E;',
      'Repair pending': 'background: #DBEAFE; color: #1D4ED8;',
      Reviewed: 'background: #ECFDF5; color: #047857;'
    };
    return `<span class="badge" style="${map[status] || 'background: #F1F5F9; color: #334155;'} font-weight: 600;">${frappe.utils.escape_html(statusLabel(status || ''))}</span>`;
  }

  function openEquipmentProfile(refreshParent, initialEquipment, pageContext) {
    ensureTechWorkspaceStyles();

    let selectedEqId = initialEquipment || null;
    let activeTab = 'wo';
    let dirFilters = { search: '', status: '', criticality: '', offset: 0, limit: 15 };
    let histState = {
      wo_offset: 0, wo_limit: 8, wo_status: '',
      pm_offset: 0, pm_limit: 8, pm_status: '',
      finding_offset: 0, finding_limit: 8, finding_status: ''
    };
    let dirData = null;
    let profileData = null;
    let isLoading = false;
    let pendingDirectory;

    const dialog = !pageContext && workspaceDialog({
      title: 'Hồ sơ thiết bị',
      size: 'extra-large'
    });

    const $wrapper = $(`
      <div class="shd-tech-ws">
        <div class="shd-tech-card" style="background: #F8FAFC; display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end; justify-content: space-between;">
          <div class="shd-tech-row-3" style="flex: 1; margin-top: 0;">
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Tìm mã máy / model / serial</label>
              <input type="text" class="form-control input-sm eq-dir-search" placeholder="vd: ACC-EQ-001, ACC-R1">
            </div>
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Mức độ quan trọng</label>
              <select class="form-control input-sm eq-dir-crit">
                <option value="">Tất cả</option>
                <option value="Critical">Critical</option>
                <option value="High">Cao</option>
                <option value="Medium">Trung bình</option>
                <option value="Low">Thấp</option>
              </select>
            </div>
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Trạng thái máy</label>
              <select class="form-control input-sm eq-dir-status">
                <option value="">Tất cả</option>
                <option value="Active">Đang hoạt động</option>
                <option value="Revoked">Đã thu hồi</option>
              </select>
            </div>
          </div>
          <div style="display: flex; gap: 6px; align-items: center;">
            <button type="button" class="btn btn-default btn-sm eq-btn-refresh shd-tech-inline-btn">Làm mới</button>
          </div>
        </div>

        <div class="shd-tech-grid">
          <div class="shd-tech-card">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
              <span style="font-weight: 600; font-size: 13px;">Danh sách thiết bị</span>
              <span class="eq-dir-meta" style="font-size: 11px; color: #64748B;">0 máy</span>
            </div>
            <div class="eq-dir-list" style="max-height: 460px; overflow-y: auto;"></div>
            <div style="display: flex; justify-content: space-between; gap: 6px; margin-top: 8px;">
              <button type="button" class="btn btn-default btn-xs eq-dir-prev shd-tech-inline-btn">← Trước</button>
              <button type="button" class="btn btn-default btn-xs eq-dir-next shd-tech-inline-btn">Sau →</button>
            </div>
          </div>

          <div class="eq-profile-pane" style="display: flex; flex-direction: column; gap: 10px; min-width: 0;">
            <div class="shd-tech-card" style="text-align: center; color: #64748B; font-size: 13px; padding: 28px 12px;">
              Chọn một thiết bị để xem hồ sơ nhận diện, lịch sử sửa chữa, bảo trì và bất thường.
            </div>
          </div>
        </div>
      </div>
    `);

    (pageContext?.host || dialog.$body).html($wrapper);

    function renderDirectory() {
      const items = (dirData && dirData.items) || [];
      const page = (dirData && dirData.page) || {};
      $wrapper.find('.eq-dir-meta').text(`${items.length} thiết bị${page.has_more ? '+' : ''}`);
      $wrapper.find('.eq-dir-prev').prop('disabled', !page.offset || page.offset <= 0);
      $wrapper.find('.eq-dir-next').prop('disabled', !page.has_more);

      const $list = $wrapper.find('.eq-dir-list');
      if (!items.length) {
        $list.html('<div style="padding: 16px; text-align: center; color: #64748B; font-size: 12px;">Không có thiết bị nào trong phạm vi quyền.</div>');
        return;
      }
      $list.html(items.map(eq => {
        const sel = eq.equipment === selectedEqId ? 'is-selected' : '';
        return `
          <div class="shd-tech-wo-item eq-item-row ${sel}" data-eq="${frappe.utils.escape_html(eq.equipment)}">
            <div style="display: flex; justify-content: space-between; gap: 6px; align-items: center; flex-wrap: wrap;">
              <strong style="font-size: 12px; font-family: 'JetBrains Mono', monospace;">${frappe.utils.escape_html(eq.equipment_code || eq.equipment)}</strong>
              <span class="badge" style="background: #F1F5F9; color: #334155;">${frappe.utils.escape_html(eq.status || '')}</span>
            </div>
            <div style="font-size: 12px; font-weight: 500; margin-top: 3px;">Model: ${frappe.utils.escape_html(eq.model || '')} · Serial: ${frappe.utils.escape_html(eq.serial_number || '')}</div>
            <div style="font-size: 11px; color: #475569; margin-top: 2px;">${frappe.utils.escape_html(eq.customer || '')} · ${frappe.utils.escape_html(eq.site_title || eq.site || '')}</div>
            <div style="font-size: 11px; color: #64748B; margin-top: 3px;">
              Kế hoạch bảo trì: <strong>${eq.active_pm_plans}</strong> · PM mở: <strong>${eq.open_pm_occurrences}</strong> · Bất thường chưa xử lý: <strong style="color: ${eq.open_findings > 0 ? '#DC2626' : '#0F172A'};">${eq.open_findings}</strong>
            </div>
          </div>
        `;
      }).join(''));
    }

    function renderProfile() {
      const $pane = $wrapper.find('.eq-profile-pane');
      if (!profileData || !profileData.equipment) {
        $pane.html('<div class="shd-tech-card" style="text-align: center; color: #64748B; font-size: 13px; padding: 24px 12px;">Chọn thiết bị để xem hồ sơ chi tiết.</div>');
        return;
      }

      const eq = profileData.equipment;
      const sum = profileData.summary || {};
      const plans = profileData.active_plans || [];
      const compat = profileData.compatible_items || [];
      const wos = (profileData.work_orders && profileData.work_orders.items) || [];
      const woPage = (profileData.work_orders && profileData.work_orders.page) || {};
      const pms = (profileData.pm_occurrences && profileData.pm_occurrences.items) || [];
      const pmPage = (profileData.pm_occurrences && profileData.pm_occurrences.page) || {};
      const findings = (profileData.findings && profileData.findings.items) || [];
      const findPage = (profileData.findings && profileData.findings.page) || {};

      const cfgPairs = Object.entries(eq.configuration || {}).map(([k, v]) =>
        `<span class="badge" style="background: #F1F5F9; color: #334155; font-weight: 500;">${frappe.utils.escape_html(k)}: ${frappe.utils.escape_html(typeof v === 'object' ? JSON.stringify(v) : String(v))}</span>`
      ).join(' ');

      const compatHtml = profileData.compatibility_restricted
        ? '<div style="font-size: 11px; color: #92400E;">Phụ tùng tương thích: cần quyền Inventory để xem.</div>'
        : (compat.length
          ? compat.map(c => `<span class="badge" style="background: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0;">${frappe.utils.escape_html(c.item_name)} (${frappe.utils.escape_html(c.item)})</span>`).join(' ')
          : '<span style="font-size: 11px; color: #64748B;">Chưa khai báo SHD Compatibility cho model này.</span>');

      let tabBodyHtml = '';
      if (activeTab === 'wo') {
        const rowsHtml = wos.length ? wos.map(w => `
          <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
            <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap;">
              <div>
                <a href="${deskRouteUrl('SHD Work Order', w.work_order)}" style="font-weight: 700; font-family: 'JetBrains Mono', monospace;">${frappe.utils.escape_html(w.work_order)}</a>
                <span class="badge" style="background: #F1F5F9; color: #334155;">${frappe.utils.escape_html(w.origin_kind || '')} · ${frappe.utils.escape_html(w.package_key || '')}</span>
              </div>
              <span class="badge" style="background: #DBEAFE; color: #1D4ED8;">${frappe.utils.escape_html(statusLabel(w.status))}</span>
            </div>
            <div style="margin-top: 4px; font-weight: 500;">${frappe.utils.escape_html(w.scope || '')}</div>
            <div style="font-size: 11px; color: #475569; margin-top: 3px;">
              Nguồn: <a href="${deskRouteUrl(w.origin_doctype, w.origin_id)}">${frappe.utils.escape_html(w.origin_doctype || '')}: ${frappe.utils.escape_html(w.origin_id || '')}</a>
              · KTV: ${frappe.utils.escape_html(w.technician || 'Chưa gán')}
              ${w.restored_at ? ' · Khôi phục: ' + frappe.utils.escape_html(w.restored_at) : ''}
            </div>
            <div style="display: flex; gap: 6px; flex-wrap: wrap; margin-top: 6px;">
              <button type="button" class="btn btn-default btn-xs eq-open-wo-tech shd-tech-inline-btn" data-wo="${frappe.utils.escape_html(w.work_order)}">Tác nghiệp KTV</button>
              <button type="button" class="btn btn-default btn-xs eq-open-wo-disp shd-tech-inline-btn" data-wo="${frappe.utils.escape_html(w.work_order)}">Điều phối</button>
            </div>
          </div>
        `).join('') : '<div style="padding: 16px; text-align: center; color: #64748B; font-size: 12px;">Không có gói công việc phù hợp.</div>';

        tabBodyHtml = `
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;">
            <select class="form-control input-sm eq-wo-status" style="width: 190px; max-width: 100%;">
              <option value="">Tất cả trạng thái WO</option>
              <option value="Planned" ${histState.wo_status === 'Planned' ? 'selected' : ''}>Chờ phân công</option>
              <option value="Assigned" ${histState.wo_status === 'Assigned' ? 'selected' : ''}>Đã phân công</option>
              <option value="In progress" ${histState.wo_status === 'In progress' ? 'selected' : ''}>Đang thực hiện</option>
              <option value="Technically complete" ${histState.wo_status === 'Technically complete' ? 'selected' : ''}>Hoàn tất kỹ thuật</option>
              <option value="Customer accepted" ${histState.wo_status === 'Customer accepted' ? 'selected' : ''}>Khách đã nghiệm thu</option>
              <option value="Closed" ${histState.wo_status === 'Closed' ? 'selected' : ''}>Đã đóng</option>
            </select>
            <div style="display: flex; gap: 6px;">
              <button type="button" class="btn btn-default btn-xs eq-wo-prev shd-tech-inline-btn" ${woPage.offset <= 0 ? 'disabled' : ''}>← Trước</button>
              <button type="button" class="btn btn-default btn-xs eq-wo-next shd-tech-inline-btn" ${!woPage.has_more ? 'disabled' : ''}>Sau →</button>
            </div>
          </div>
          ${rowsHtml}
        `;
      } else if (activeTab === 'pm') {
        const plansHtml = plans.length ? plans.map(p => `
          <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-bottom: 6px; background: #F8FAFC; font-size: 12px;">
            <div style="display: flex; justify-content: space-between; gap: 6px; flex-wrap: wrap;">
              <a href="${deskRouteUrl('SHD PM Plan', p.plan)}" style="font-weight: 700;">Plan ${frappe.utils.escape_html(p.plan)} (v${p.plan_version})</a>
              <span class="badge" style="background: ${p.status === 'Active' ? '#DCFCE7' : '#F1F5F9'}; color: #0F172A;">${frappe.utils.escape_html(p.status === 'Active' ? 'Có hiệu lực' : statusLabel(p.status))}</span>
            </div>
            <div style="font-size: 11px; color: #475569; margin-top: 2px;">
              Chu kỳ: ${p.interval_days} ngày · Bắt đầu: ${frappe.utils.escape_html(p.first_due || '')} · Owner: ${frappe.utils.escape_html(p.service_owner || '')} · Số bước checklist: ${(p.checklist || []).length}
            </div>
          </div>
        `).join('') : '<div style="font-size: 12px; color: #64748B; margin-bottom: 8px;">Chưa có kế hoạch PM nào.</div>';

        const pmsHtml = pms.length ? pms.map(pm => `
          <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
            <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap;">
              <div>
                <a href="${deskRouteUrl('SHD PM Occurrence', pm.occurrence)}" style="font-weight: 700; font-family: 'JetBrains Mono', monospace;">${frappe.utils.escape_html(pm.occurrence)}</a>
                <span class="badge" style="background: #F1F5F9; color: #334155;">Kỳ #${frappe.utils.escape_html(pm.period_key)} (Kế hoạch phiên bản ${pm.plan_version})</span>
              </div>
              <div>${pmDueBadgeHtml(pm.pm_due_state)} <span class="badge" style="background: #E0E7FF; color: #3730A3;">${frappe.utils.escape_html(statusLabel(pm.status))}</span></div>
            </div>
            <div style="font-size: 11px; color: #475569; margin-top: 4px;">
              Hạn gốc: <strong>${frappe.utils.escape_html(pm.due_original || '-')}</strong>
              ${pm.due_adjusted ? ` · Hạn điều chỉnh: <strong style="color: #B45309;">${frappe.utils.escape_html(pm.due_adjusted)}</strong>` : ''}
              ${pm.completed_at ? ` · Hoàn thành: ${frappe.utils.escape_html(pm.completed_at)}` : ''}
            </div>
            ${pm.pm_work_order ? `
              <div style="font-size: 11px; color: #475569; margin-top: 2px;">
                Gói bảo trì: <a href="${deskRouteUrl('SHD Work Order', pm.pm_work_order.work_order)}">${frappe.utils.escape_html(pm.pm_work_order.work_order)}</a> (${frappe.utils.escape_html(statusLabel(pm.pm_work_order.status))})
              </div>
            ` : ''}
            <div style="font-size: 11px; color: #64748B; margin-top: 2px;">
              Bất thường: <strong>${pm.findings_total}</strong> (Còn mở: <strong style="color: ${pm.open_findings_count > 0 ? '#DC2626' : '#0F172A'};">${pm.open_findings_count}</strong>)
            </div>
            <div style="margin-top: 6px;">
              <button type="button" class="btn btn-primary btn-xs eq-open-pm-occ shd-tech-inline-btn" data-occ="${frappe.utils.escape_html(pm.occurrence)}">Mở kỳ PM & Checklist</button>
            </div>
          </div>
        `).join('') : '<div style="padding: 16px; text-align: center; color: #64748B; font-size: 12px;">Chưa có kỳ PM nào.</div>';

        tabBodyHtml = `
          <div style="font-weight: 600; font-size: 12px; margin-bottom: 4px;">Kế hoạch PM (${plans.length})</div>
          ${plansHtml}
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; margin-top: 8px;">
            <select class="form-control input-sm eq-pm-status" style="width: 190px; max-width: 100%;">
              <option value="">Tất cả trạng thái PM</option>
              <option value="Scheduled" ${histState.pm_status === 'Scheduled' ? 'selected' : ''}>Đã lên lịch</option>
              <option value="Completed" ${histState.pm_status === 'Completed' ? 'selected' : ''}>Đã hoàn thành</option>
            </select>
            <div style="display: flex; gap: 6px;">
              <button type="button" class="btn btn-default btn-xs eq-pm-prev shd-tech-inline-btn" ${pmPage.offset <= 0 ? 'disabled' : ''}>← Trước</button>
              <button type="button" class="btn btn-default btn-xs eq-pm-next shd-tech-inline-btn" ${!pmPage.has_more ? 'disabled' : ''}>Sau →</button>
            </div>
          </div>
          ${pmsHtml}
        `;
      } else {
        const findHtml = findings.length ? findings.map(f => {
          const repairHtml = (f.repair_work_orders || []).length
            ? f.repair_work_orders.map(w => `<a href="${deskRouteUrl('SHD Work Order', w.work_order)}">${frappe.utils.escape_html(w.work_order)}</a> (${frappe.utils.escape_html(statusLabel(w.status))})`).join(', ')
            : 'Không có gói sửa chữa hiển thị trong phạm vi quyền của bạn';
          return `
            <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
              <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap;">
                <a href="${deskRouteUrl('SHD Finding', f.finding)}" style="font-weight: 700; font-family: 'JetBrains Mono', monospace;">${frappe.utils.escape_html(f.finding)}</a>
                <div>${findingStatusBadgeHtml(f.status)} <span class="badge" style="background: #F1F5F9; color: #334155;">${frappe.utils.escape_html(f.severity || '')}</span></div>
              </div>
              <div style="margin-top: 4px; font-weight: 500;">${frappe.utils.escape_html(f.description || '')}</div>
              <div style="font-size: 11px; color: #475569; margin-top: 3px;">
                Kỳ PM: ${f.pm_occurrence ? `<a href="${deskRouteUrl('SHD PM Occurrence', f.pm_occurrence.occurrence)}">${frappe.utils.escape_html(f.pm_occurrence.occurrence)}</a> (Kỳ #${frappe.utils.escape_html(f.pm_occurrence.period_key)})` : '-'}
                · Owner: ${frappe.utils.escape_html(f.service_owner || '')} · Hạn: ${frappe.utils.escape_html(f.due_at_local || '-')}
              </div>
              <div style="font-size: 11px; color: #475569; margin-top: 2px;">
                Sự cố: ${f.incident ? `<a href="${deskRouteUrl('SHD Incident', f.incident.incident)}">${frappe.utils.escape_html(f.incident.incident)}</a> (${frappe.utils.escape_html(statusLabel(f.incident.status))})` : 'Chưa phát sinh'}
                · Ca sửa (WO): ${repairHtml}
              </div>
              ${f.pm_occurrence ? `
                <div style="margin-top: 6px;">
                  <button type="button" class="btn btn-default btn-xs eq-open-pm-occ shd-tech-inline-btn" data-occ="${frappe.utils.escape_html(f.pm_occurrence.occurrence)}">Xử lý bảo trì và bất thường</button>
                </div>
              ` : ''}
            </div>
          `;
        }).join('') : '<div style="padding: 16px; text-align: center; color: #64748B; font-size: 12px;">Không có bất thường nào phù hợp bộ lọc.</div>';

        tabBodyHtml = `
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;">
            <select class="form-control input-sm eq-find-status" style="width: 190px; max-width: 100%;">
              <option value="">Tất cả trạng thái bất thường</option>
              <option value="Open" ${histState.finding_status === 'Open' ? 'selected' : ''}>Mới phát hiện</option>
              <option value="Monitoring" ${histState.finding_status === 'Monitoring' ? 'selected' : ''}>Đang theo dõi</option>
              <option value="Repair pending" ${histState.finding_status === 'Repair pending' ? 'selected' : ''}>Chờ sửa chữa</option>
              <option value="Reviewed" ${histState.finding_status === 'Reviewed' ? 'selected' : ''}>Đã xử lý</option>
            </select>
            <div style="display: flex; gap: 6px;">
              <button type="button" class="btn btn-default btn-xs eq-find-prev shd-tech-inline-btn" ${findPage.offset <= 0 ? 'disabled' : ''}>← Trước</button>
              <button type="button" class="btn btn-default btn-xs eq-find-next shd-tech-inline-btn" ${!findPage.has_more ? 'disabled' : ''}>Sau →</button>
            </div>
          </div>
          ${findHtml}
        `;
      }

      $pane.html(`
        <div class="shd-tech-card">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; flex-wrap: wrap;">
            <div>
              <div style="font-size: 16px; font-weight: 700;">
                <a href="${deskRouteUrl('SHD Equipment', eq.equipment)}">${frappe.utils.escape_html(eq.equipment_code || eq.equipment)}</a>
                · ${frappe.utils.escape_html(eq.model || '')}
              </div>
              <div style="font-size: 12px; color: #475569; margin-top: 2px;">
                Serial: <strong>${frappe.utils.escape_html(eq.serial_number || '')}</strong>
                · Criticality: <strong>${frappe.utils.escape_html(eq.criticality || 'Chưa phân loại')}</strong>
                · Trạng thái: <strong>${frappe.utils.escape_html(eq.status || '')}</strong>
              </div>
              <div style="font-size: 12px; color: #475569; margin-top: 2px;">
                Khách hàng: <strong>${frappe.utils.escape_html(eq.customer || '')}</strong> · Site: ${frappe.utils.escape_html(eq.site_title || eq.site || '')} (${frappe.utils.escape_html(eq.company || '')})
              </div>
            </div>
            <div>
              <button type="button" class="btn btn-primary btn-sm eq-btn-open-pm-ws shd-tech-inline-btn">Mở bảo trì và bất thường</button>
            </div>
          </div>
          ${cfgPairs ? `<div style="margin-top: 8px; display: flex; flex-wrap: wrap; gap: 4px;">${cfgPairs}</div>` : ''}
          <div style="margin-top: 8px;">
            <div style="font-size: 11px; font-weight: 600; color: #475569; margin-bottom: 3px;">Phụ tùng tương thích (${frappe.utils.escape_html(eq.model || '')}):</div>
            <div style="display: flex; flex-wrap: wrap; gap: 4px;">${compatHtml}</div>
          </div>
          <div class="shd-tech-row-3" style="margin-top: 10px;">
            <div style="padding: 8px; border: 1px solid #E2E8F0; border-radius: 6px; background: #F8FAFC; font-size: 12px;">WO đang mở: <strong>${sum.open_work_orders || 0}</strong></div>
            <div style="padding: 8px; border: 1px solid #E2E8F0; border-radius: 6px; background: #F8FAFC; font-size: 12px;">Kỳ PM đang mở: <strong>${sum.open_pm_occurrences || 0}</strong> (Plan Active: ${sum.active_pm_plans || 0})</div>
            <div style="padding: 8px; border: 1px solid #E2E8F0; border-radius: 6px; background: #FEF2F2; font-size: 12px;">Bất thường chưa xử lý: <strong style="color: #B91C1C;">${sum.open_findings || 0}</strong></div>
          </div>
        </div>

        <div class="shd-tech-card">
          <div style="display: flex; gap: 6px; flex-wrap: wrap; border-bottom: 1px solid #E2E8F0; padding-bottom: 8px; margin-bottom: 8px;">
            <button type="button" class="btn btn-xs eq-tab-btn shd-tech-inline-btn ${activeTab === 'wo' ? 'btn-primary' : 'btn-default'}" data-tab="wo">Lịch sử công việc</button>
            <button type="button" class="btn btn-xs eq-tab-btn shd-tech-inline-btn ${activeTab === 'pm' ? 'btn-primary' : 'btn-default'}" data-tab="pm">Kế hoạch & Lịch sử PM</button>
            <button type="button" class="btn btn-xs eq-tab-btn shd-tech-inline-btn ${activeTab === 'finding' ? 'btn-primary' : 'btn-default'}" data-tab="finding">Bất thường & Ca sửa (${sum.open_findings || 0} mở)</button>
          </div>
          ${tabBodyHtml}
        </div>
      `);
    }

    async function loadProfile(eqId) {
      if (!eqId) {
        profileData = null;
        renderProfile();
        return;
      }
      try {
        const res = await frappe.call({
          method: 'smart_helpdesk.service_queries.get_equipment_profile',
          type: 'POST',
          args: { equipment_id: eqId, ...histState }
        });
        profileData = (res && res.message && res.message.data) || null;
        renderProfile();
      } catch (err) {
        $wrapper.find('.eq-profile-pane').html(`<div class="shd-tech-card" style="background: #FEF2F2; color: #991B1B; font-size: 12px;">${frappe.utils.escape_html(extractServerError(err))}</div>`);
      }
    }

    async function loadAll(preferredEq) {
      if (isLoading) { pendingDirectory = () => loadAll(preferredEq); return; }
      isLoading = true;
      try {
        const res = await frappe.call({
          method: 'smart_helpdesk.service_queries.get_equipment_directory',
          type: 'POST',
          args: dirFilters
        });
        const payload = (res && res.message) || {};
        dirData = { items: (payload.data && payload.data.items) || [], page: payload.page || {} };
        if (preferredEq) selectedEqId = preferredEq;
        if (!selectedEqId && dirData.items.length) selectedEqId = dirData.items[0].equipment;
        renderDirectory();
        if (selectedEqId) await loadProfile(selectedEqId);
        else renderProfile();
      } catch (err) {
        $wrapper.find('.eq-dir-list').html(`<div style="color: #B91C1C; font-size: 12px;">${frappe.utils.escape_html(extractServerError(err))}</div>`);
      } finally {
        isLoading = false;
        const reload = pendingDirectory;
        pendingDirectory = null;
        if (reload) reload();
      }
    }

    let searchTimer;
    $wrapper.on('input', '.eq-dir-search', function() {
      dirFilters.search = $(this).val().trim();
      dirFilters.offset = 0;
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => loadAll(), 250);
    });
    $wrapper.on('change', '.eq-dir-crit, .eq-dir-status', function() {
      dirFilters.criticality = $wrapper.find('.eq-dir-crit').val();
      dirFilters.status = $wrapper.find('.eq-dir-status').val();
      dirFilters.offset = 0;
      loadAll();
    });
    $wrapper.on('click', '.eq-btn-refresh', () => loadAll(selectedEqId));
    $wrapper.on('click', '.eq-dir-prev', () => { dirFilters.offset = Math.max(0, dirFilters.offset - dirFilters.limit); loadAll(selectedEqId); });
    $wrapper.on('click', '.eq-dir-next', () => { dirFilters.offset += dirFilters.limit; loadAll(selectedEqId); });

    $wrapper.on('click', '.eq-item-row', function() {
      const id = $(this).attr('data-eq');
      if (id) {
        selectedEqId = id;
        histState = { wo_offset: 0, wo_limit: 8, wo_status: '', pm_offset: 0, pm_limit: 8, pm_status: '', finding_offset: 0, finding_limit: 8, finding_status: '' };
        renderDirectory();
        loadProfile(id);
      }
    });

    $wrapper.on('click', '.eq-tab-btn', function() {
      activeTab = $(this).attr('data-tab');
      renderProfile();
    });
    $wrapper.on('change', '.eq-wo-status', function() { histState.wo_status = $(this).val(); histState.wo_offset = 0; loadProfile(selectedEqId); });
    $wrapper.on('click', '.eq-wo-prev', () => { histState.wo_offset = Math.max(0, histState.wo_offset - histState.wo_limit); loadProfile(selectedEqId); });
    $wrapper.on('click', '.eq-wo-next', () => { histState.wo_offset += histState.wo_limit; loadProfile(selectedEqId); });

    $wrapper.on('change', '.eq-pm-status', function() { histState.pm_status = $(this).val(); histState.pm_offset = 0; loadProfile(selectedEqId); });
    $wrapper.on('click', '.eq-pm-prev', () => { histState.pm_offset = Math.max(0, histState.pm_offset - histState.pm_limit); loadProfile(selectedEqId); });
    $wrapper.on('click', '.eq-pm-next', () => { histState.pm_offset += histState.pm_limit; loadProfile(selectedEqId); });

    $wrapper.on('change', '.eq-find-status', function() { histState.finding_status = $(this).val(); histState.finding_offset = 0; loadProfile(selectedEqId); });
    $wrapper.on('click', '.eq-find-prev', () => { histState.finding_offset = Math.max(0, histState.finding_offset - histState.finding_limit); loadProfile(selectedEqId); });
    $wrapper.on('click', '.eq-find-next', () => { histState.finding_offset += histState.finding_limit; loadProfile(selectedEqId); });

    $wrapper.on('click', '.eq-open-wo-tech', function() {
      openTechnicianWorkspace(() => { loadProfile(selectedEqId); if (typeof refreshParent === 'function') refreshParent(); }, $(this).attr('data-wo'));
    });
    $wrapper.on('click', '.eq-open-wo-disp', function() {
      if (pageContext) return routeToDispatch($(this).attr('data-wo'));
      openDispatchSchedule(() => { loadProfile(selectedEqId); if (typeof refreshParent === 'function') refreshParent(); }, $(this).attr('data-wo'));
    });
    $wrapper.on('click', '.eq-open-pm-occ', function() {
      if (pageContext) return pageContext.openPm($(this).attr('data-occ'), selectedEqId);
      openPmWorkspace(() => { loadProfile(selectedEqId); if (typeof refreshParent === 'function') refreshParent(); }, $(this).attr('data-occ'), selectedEqId);
    });
    $wrapper.on('click', '.eq-btn-open-pm-ws', () => {
      if (pageContext) return pageContext.openPm(null, selectedEqId);
      openPmWorkspace(() => { loadProfile(selectedEqId); if (typeof refreshParent === 'function') refreshParent(); }, null, selectedEqId);
    });

    if (dialog) dialog.show();
    loadAll(initialEquipment);
    return {refresh: loadAll};
  }

  function openPmWorkspace(refreshParent, initialOccurrence, initialEquipment, pageContext) {
    ensureTechWorkspaceStyles();

    let wsData = null;
    let selectedOccId = initialOccurrence || null;
    let filters = { equipment: initialEquipment || '', status: '', finding_status: '', offset: 0, limit: 20 };
    let isLoading = false;
    let pendingPm;
    let isSubmitting = false;
    const intent = commandIntent();
    let serverClockDeltaMs = 0;
    let draftFindings = [];

    function currentServerDatetime() {
      return formatLocalDatetime(new Date(Date.now() + serverClockDeltaMs));
    }

    const dialog = !pageContext && workspaceDialog({
      title: 'Bảo trì định kỳ & Bất thường',
      size: 'extra-large'
    });

    const $wrapper = $(`
      <div class="shd-tech-ws">
        <div class="shd-tech-card" style="background: #F8FAFC; display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end; justify-content: space-between;">
          <div class="shd-tech-row-3" style="flex: 1; margin-top: 0;">
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Mã thiết bị</label>
              <input type="text" class="form-control input-sm pm-filter-eq" placeholder="Tất cả thiết bị" value="${frappe.utils.escape_html(filters.equipment)}">
            </div>
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Trạng thái kỳ PM</label>
              <select class="form-control input-sm pm-filter-status">
                <option value="">Tất cả trạng thái</option>
                <option value="Scheduled">Scheduled (Đang mở)</option>
                <option value="Completed">Completed (Đã xong)</option>
              </select>
            </div>
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Lọc bất thường cần xử lý</label>
              <select class="form-control input-sm pm-filter-finding">
                <option value="">Đang mở / Theo dõi / Chờ sửa</option>
                <option value="Open">Open (Mới phát hiện)</option>
                <option value="Monitoring">Monitoring (Đang theo dõi)</option>
                <option value="Repair pending">Repair pending (Cần sửa chữa)</option>
                <option value="Reviewed">Reviewed (Đã xử lý xong)</option>
              </select>
            </div>
          </div>
          <div style="display: flex; gap: 6px; align-items: center;">
            <button type="button" class="btn btn-default btn-sm pm-btn-refresh shd-tech-inline-btn">Làm mới</button>
          </div>
        </div>

        <div class="pm-generate-bar"></div>

        <div class="shd-tech-grid">
          <div class="shd-tech-card">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
              <span style="font-weight: 600; font-size: 13px;">Các kỳ bảo trì</span>
              <span class="pm-occ-count" style="font-size: 11px; color: #64748B;">0 kỳ</span>
            </div>
            <div class="pm-occ-list" style="max-height: 500px; overflow-y: auto;"></div>
          </div>

          <div class="pm-detail-pane" style="display: flex; flex-direction: column; gap: 10px; min-width: 0;">
            <div class="shd-tech-card" style="text-align: center; color: #64748B; font-size: 13px; padding: 28px 12px;">
              Chọn một kỳ PM để kiểm tra checklist, ghi nhận bất thường (Finding) hoặc hoãn lịch.
            </div>
          </div>
        </div>

        <div class="shd-tech-card pm-findings-queue-card"></div>
      </div>
    `);

    (pageContext?.host || dialog.$body).html($wrapper);

    async function runPmCommand(command, payload, freezeMsg) {
      if (isSubmitting) return null;
      isSubmitting = true;
      const key = intent.key(command, payload);
      try {
        const res = await executeCommand(command, payload, key, freezeMsg || 'Đang xử lý nghiệp vụ PM...');
        intent.clear();
        if (dialog) dialog.shdDirty = false;
        frappe.show_alert({ message: `Đã ghi nhận: ${labels[command] || command}`, indicator: 'green' });
        const nextOcc = (command === 'generate_pm' && res && res.message && res.message.name)
          ? res.message.name
          : selectedOccId;
        if (command === 'complete_pm') draftFindings = [];
        await loadPmWorkspace(nextOcc);
        if (typeof refreshParent === 'function') refreshParent();
        return res;
      } catch (err) {
        frappe.msgprint({
          title: 'Không thể thực hiện thao tác PM',
          indicator: 'red',
          message: frappe.utils.escape_html(extractServerError(err))
        });
        return null;
      } finally {
        isSubmitting = false;
      }
    }

    function renderGenerateBar() {
      const caps = (wsData && wsData.capabilities) || {};
      const plans = (wsData && wsData.plans) || [];
      const $bar = $wrapper.find('.pm-generate-bar');
      if (!caps.can_generate_pm) {
        $bar.empty();
        return;
      }
      const opts = plans.length
        ? plans.map(p => `<option value="${frappe.utils.escape_html(p.plan)}" data-next="${p.suggested_next_period}">${frappe.utils.escape_html(p.plan)} · ${frappe.utils.escape_html(p.equipment)} (Chu kỳ ${p.interval_days} ngày, kỳ gợi ý #${p.suggested_next_period})</option>`).join('')
        : '<option value="">Không có kế hoạch bảo trì hiệu lực trong phạm vi được giao</option>';
      const firstNext = plans.length ? plans[0].suggested_next_period : 0;
      $bar.html(`
        <div class="shd-tech-card" style="background: #EFF6FF; border-color: #BFDBFE;">
          <div style="font-weight: 600; font-size: 12px; color: #1E40AF; margin-bottom: 6px;">Sinh kỳ PM thủ công</div>
          <div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end;">
            <div style="flex: 2; min-width: 0;">
              <label style="font-size: 11px; color: #1E3A8A; display: block; margin-bottom: 2px;">Kế hoạch bảo trì đang hiệu lực</label>
              <select class="form-control input-sm pm-gen-plan">${opts}</select>
            </div>
            <div style="width: 120px; max-width: 100%;">
              <label style="font-size: 11px; color: #1E3A8A; display: block; margin-bottom: 2px;">Số kỳ</label>
              <input type="number" min="0" step="1" class="form-control input-sm pm-gen-period" value="${firstNext}">
            </div>
            <button type="button" class="btn btn-primary btn-sm pm-btn-generate shd-tech-inline-btn" ${!plans.length ? 'disabled' : ''}>Sinh kỳ PM</button>
          </div>
        </div>
      `);
    }

    function renderOccurrenceList() {
      const occs = (wsData && wsData.occurrences) || [];
      $wrapper.find('.pm-occ-count').text(`${occs.length} kỳ`);
      const $list = $wrapper.find('.pm-occ-list');
      if (!occs.length) {
        $list.html('<div style="padding: 16px; text-align: center; color: #64748B; font-size: 12px;">Không có kỳ PM nào.</div>');
        return;
      }
      $list.html(occs.map(o => {
        const sel = o.occurrence === selectedOccId ? 'is-selected' : '';
        return `
          <div class="shd-tech-wo-item pm-occ-row ${sel}" data-occ="${frappe.utils.escape_html(o.occurrence)}">
            <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap;">
              <strong style="font-size: 12px; font-family: 'JetBrains Mono', monospace;">${frappe.utils.escape_html(o.occurrence)}</strong>
              <div>${pmDueBadgeHtml(o.pm_due_state)} <span class="badge" style="background: #F1F5F9; color: #334155;">${frappe.utils.escape_html(statusLabel(o.status))}</span></div>
            </div>
            <div style="font-size: 12px; font-weight: 500; margin-top: 3px;">
              ${frappe.utils.escape_html(o.equipment_code || o.equipment)} · Kỳ #${frappe.utils.escape_html(o.period_key)} (Kế hoạch phiên bản ${o.plan_version})
            </div>
            <div style="font-size: 11px; color: #475569; margin-top: 2px;">
              Hạn gốc: <strong>${frappe.utils.escape_html(o.due_original || '-')}</strong>
              ${o.due_adjusted ? ` · Điều chỉnh: <strong style="color: #B45309;">${frappe.utils.escape_html(o.due_adjusted)}</strong>` : ''}
            </div>
            <div style="font-size: 11px; color: #64748B; margin-top: 2px;">
              WO: ${o.pm_work_order ? `${frappe.utils.escape_html(o.pm_work_order.work_order)} (${frappe.utils.escape_html(statusLabel(o.pm_work_order.status))})` : 'Chưa có'}
              · Bất thường chưa xử lý: <strong>${o.open_findings_count}</strong>
            </div>
          </div>
        `;
      }).join(''));
    }

    function renderDraftFindingsHtml() {
      if (!draftFindings.length) {
        return '<div style="font-size: 11px; color: #64748B;">Chưa thêm dòng Finding nào (bắt buộc ít nhất 1 Finding nếu có bước kiểm tra Abnormal).</div>';
      }
      const owners = (wsData && wsData.owner_options) || [];
      return draftFindings.map((df, idx) => {
        const ownerOpts = owners.map(u => `<option value="${frappe.utils.escape_html(u.user)}" ${df.service_owner === u.user ? 'selected' : ''}>${frappe.utils.escape_html(u.full_name)} (${frappe.utils.escape_html(u.user)})</option>`).join('');
        return `
          <div class="pm-draft-finding-row" data-idx="${idx}" style="border: 1px solid #FECACA; background: #FEF2F2; border-radius: 6px; padding: 8px; margin-top: 6px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
              <strong style="font-size: 12px; color: #991B1B;">Finding #${idx + 1}</strong>
              <button type="button" class="btn btn-default btn-xs pm-btn-remove-finding shd-tech-inline-btn" data-idx="${idx}">Xóa</button>
            </div>
            <div class="shd-tech-row-2">
              <div>
                <label style="font-size: 11px; color: #7F1D1D; display: block; margin-bottom: 2px;">Mô tả bất thường</label>
                <input type="text" class="form-control input-sm pm-df-desc" value="${frappe.utils.escape_html(df.description || '')}" placeholder="vd: Độ rung vòng bi vượt mức">
              </div>
              <div>
                <label style="font-size: 11px; color: #7F1D1D; display: block; margin-bottom: 2px;">Mức độ</label>
                <select class="form-control input-sm pm-df-sev">
                  <option value="Low" ${df.severity === 'Low' ? 'selected' : ''}>Thấp</option>
                  <option value="Medium" ${df.severity === 'Medium' ? 'selected' : ''}>Trung bình</option>
                  <option value="High" ${df.severity === 'High' ? 'selected' : ''}>Cao</option>
                  <option value="Urgent" ${df.severity === 'Urgent' ? 'selected' : ''}>Khẩn cấp</option>
                </select>
              </div>
              <div>
                <label style="font-size: 11px; color: #7F1D1D; display: block; margin-bottom: 2px;">Người phụ trách</label>
                <select class="form-control input-sm pm-df-owner">${ownerOpts || `<option value="${frappe.utils.escape_html(df.service_owner || '')}">${frappe.utils.escape_html(df.service_owner || '')}</option>`}</select>
              </div>
              <div>
                <label style="font-size: 11px; color: #7F1D1D; display: block; margin-bottom: 2px;">Hạn xử lý</label>
                <input type="text" class="form-control input-sm pm-df-due" value="${frappe.utils.escape_html(df.due_at || currentServerDatetime())}">
              </div>
            </div>
          </div>
        `;
      }).join('');
    }

    function syncDraftFindingsFromDom() {
      $wrapper.find('.pm-draft-finding-row').each(function() {
        const idx = Number($(this).attr('data-idx'));
        if (draftFindings[idx]) {
          draftFindings[idx] = {
            description: $(this).find('.pm-df-desc').val(),
            severity: $(this).find('.pm-df-sev').val(),
            service_owner: $(this).find('.pm-df-owner').val(),
            due_at: $(this).find('.pm-df-due').val()
          };
        }
      });
    }

    function renderFindingCardHtml(f, caps) {
      const repairWosHtml = (f.repair_work_orders || []).length
        ? f.repair_work_orders.map(w => `
            <div style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin-top: 4px;">
              <span>WO sửa: <a href="${deskRouteUrl('SHD Work Order', w.work_order)}" style="font-weight: 600;">${frappe.utils.escape_html(w.work_order)}</a> (${frappe.utils.escape_html(statusLabel(w.status))})</span>
              <button type="button" class="btn btn-default btn-xs pm-btn-open-wo-disp shd-tech-inline-btn" data-wo="${frappe.utils.escape_html(w.work_order)}">Điều phối WO</button>
            </div>
          `).join('')
        : (f.incident && caps.can_create_repair_wo
          ? `<button type="button" class="btn btn-primary btn-xs pm-btn-create-repair-wo shd-tech-inline-btn" data-inc="${frappe.utils.escape_html(f.incident.incident)}" data-scope="${frappe.utils.escape_html(f.description || '')}">Tạo gói sửa chữa</button>`
          : '<span style="color: #64748B;">Không có gói sửa chữa hiển thị trong phạm vi quyền của bạn</span>');

      const classifyHtml = (f.status === 'Open' && caps.can_classify_finding)
        ? `
          <div class="shd-tech-row-2" style="margin-top: 6px;">
            <select class="form-control input-sm pm-find-disp" data-finding="${frappe.utils.escape_html(f.finding)}">
              <option value="Repair">Chuyển thành ca sửa</option>
              <option value="Monitor">Theo dõi tiếp</option>
              <option value="No fault">Đã rà soát, không lỗi</option>
            </select>
            <input type="text" class="form-control input-sm pm-find-reason" data-finding="${frappe.utils.escape_html(f.finding)}" placeholder="Lý do phân loại...">
          </div>
          <button type="button" class="btn btn-default btn-xs pm-btn-classify-finding" data-finding="${frappe.utils.escape_html(f.finding)}" style="margin-top: 6px;">Xác nhận phân loại bất thường</button>
        ` : '';

      return `
        <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap;">
            <a href="${deskRouteUrl('SHD Finding', f.finding)}" style="font-weight: 700; font-family: 'JetBrains Mono', monospace;">${frappe.utils.escape_html(f.finding)}</a>
            <div>${findingStatusBadgeHtml(f.status)} <span class="badge" style="background: #F1F5F9; color: #334155;">${frappe.utils.escape_html(f.severity || '')}</span></div>
          </div>
          <div style="margin-top: 4px; font-weight: 500;">${frappe.utils.escape_html(f.description || '')}</div>
          <div style="font-size: 11px; color: #475569; margin-top: 2px;">
            Máy: <a href="${deskRouteUrl('SHD Equipment', f.equipment)}">${frappe.utils.escape_html(f.equipment_code || f.equipment)}</a>
            ${f.pm_occurrence ? ` · Kỳ PM: <a href="${deskRouteUrl('SHD PM Occurrence', f.pm_occurrence.occurrence)}">${frappe.utils.escape_html(f.pm_occurrence.occurrence)}</a> (#${frappe.utils.escape_html(f.pm_occurrence.period_key)})` : ''}
            · Owner: ${frappe.utils.escape_html(f.service_owner || '')} · Hạn: ${frappe.utils.escape_html(f.due_at_local || '-')}
          </div>
          <div style="font-size: 11px; color: #475569; margin-top: 3px;">
            Sự cố: ${f.incident ? `<a href="${deskRouteUrl('SHD Incident', f.incident.incident)}">${frappe.utils.escape_html(f.incident.incident)}</a> (${frappe.utils.escape_html(statusLabel(f.incident.status))})` : 'Chưa phát sinh'}
            ${f.classification_reason ? ` · Ghi chú: ${frappe.utils.escape_html(f.classification_reason)}` : ''}
          </div>
          <div style="font-size: 11px; margin-top: 4px;">${repairWosHtml}</div>
          ${classifyHtml}
        </div>
      `;
    }

    function renderDetail() {
      const $pane = $wrapper.find('.pm-detail-pane');
      const occ = wsData && wsData.selected_occurrence;
      const caps = (wsData && wsData.capabilities) || {};
      if (!occ) {
        $pane.html('<div class="shd-tech-card" style="text-align: center; color: #64748B; font-size: 13px; padding: 28px 12px;">Chọn một kỳ PM để xem chi tiết hoặc thực hiện checklist.</div>');
        return;
      }

      const wo = occ.pm_work_order;
      const postHist = occ.postpone_history || [];
      const obsByKey = {};
      (occ.observations || []).forEach(o => { obsByKey[o.key] = o; });
      const nowStr = currentServerDatetime();
      const canExec = occ.status === 'Scheduled' && caps.can_complete_pm && wo && wo.can_complete_pm_now;

      let woWarningHtml = '';
      if (occ.status === 'Scheduled' && (!wo || !wo.can_complete_pm_now)) {
        woWarningHtml = `
          <div style="margin-top: 8px; padding: 8px; border-radius: 6px; background: #FFFBEB; border: 1px solid #FDE68A; color: #92400E; font-size: 12px;">
            <div>Gói bảo trì (<code>${frappe.utils.escape_html(wo ? wo.work_order : 'Chưa tạo')}</code>) đang ở trạng thái <strong>${frappe.utils.escape_html(wo ? statusLabel(wo.status) : 'Chưa tạo')}</strong>. Để ghi kết quả kiểm tra, kỹ thuật viên cần bắt đầu lượt tác nghiệp trước.</div>
            ${wo ? `
              <div style="display: flex; gap: 6px; flex-wrap: wrap; margin-top: 6px;">
                <button type="button" class="btn btn-default btn-xs pm-btn-open-wo-disp shd-tech-inline-btn" data-wo="${frappe.utils.escape_html(wo.work_order)}">Điều phối WO</button>
                <button type="button" class="btn btn-primary btn-xs pm-btn-open-wo-tech shd-tech-inline-btn" data-wo="${frappe.utils.escape_html(wo.work_order)}">Tác nghiệp KTV</button>
              </div>
            ` : ''}
          </div>
        `;
      }

      const postponeCardHtml = (occ.status === 'Scheduled' && caps.can_postpone_pm) ? `
        <div class="shd-tech-card" data-section="pm-postpone">
          <div style="font-weight: 600; font-size: 13px; margin-bottom: 4px;">Hoãn lịch kỳ PM — Giữ nguyên hạn gốc</div>
          <div style="font-size: 11px; color: #475569; margin-bottom: 6px;">Hạn gốc: <strong>${frappe.utils.escape_html(occ.due_original || '')}</strong>. Ngày điều chỉnh mới phải >= hạn gốc.</div>
          <div class="shd-tech-row-2">
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Hạn PM điều chỉnh (new_due)</label>
              <input type="date" class="form-control input-sm pm-postpone-date" value="${frappe.utils.escape_html(occ.due_adjusted || occ.due_original || '')}">
            </div>
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Lý do hoãn lịch</label>
              <input type="text" class="form-control input-sm pm-postpone-reason" placeholder="vd: Khách hàng đề nghị dời sang cuối tuần">
            </div>
          </div>
          <button type="button" class="btn btn-default btn-sm pm-btn-postpone" style="margin-top: 8px;">Xác nhận hoãn kỳ PM</button>
        </div>
      ` : '';

      const postHistHtml = postHist.length ? `
        <div style="margin-top: 8px; padding: 6px 8px; border-radius: 6px; background: #FFFBEB; border: 1px solid #FDE68A; font-size: 11px; color: #92400E;">
          <strong>Lịch sử điều chỉnh hạn (${postHist.length} lần):</strong>
          ${postHist.map(h => `<div>• v${h.version}: Hạn gốc ${frappe.utils.escape_html(h.due_original)} → Hạn mới <strong>${frappe.utils.escape_html(h.due_adjusted)}</strong> (${frappe.utils.escape_html(h.reason)} · Duyệt: ${frappe.utils.escape_html(h.approved_by)})</div>`).join('')}
        </div>
      ` : '';

      const checklistRowsHtml = (occ.checklist || []).map((step, i) => {
        const obs = obsByKey[step.key] || {};
        const stepUnit = step.unit || '';
        const rangeInfo = (step.min != null || step.max != null)
          ? ` (Ngưỡng template: ${step.min != null ? step.min : '-'} .. ${step.max != null ? step.max : '-'})`
          : '';
        if (occ.status === 'Completed') {
          const valDisplay = (obs.value !== null && obs.value !== undefined) ? `${obs.value} ${obs.unit || stepUnit}` : 'Không đo';
          return `
            <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
              <div style="display: flex; justify-content: space-between; gap: 6px; flex-wrap: wrap;">
                <strong>#${i + 1}: ${frappe.utils.escape_html(step.key)}</strong>
                <span class="badge" style="background: ${obs.result === 'Abnormal' ? '#FEE2E2' : '#ECFDF5'}; color: ${obs.result === 'Abnormal' ? '#B91C1C' : '#047857'};">${frappe.utils.escape_html(obs.result || '')}</span>
              </div>
              <div style="font-size: 11px; color: #475569; margin-top: 3px;">
                Giá trị: <strong>${frappe.utils.escape_html(valDisplay)}</strong>
                ${obs.reason ? ` · Lý do/Ghi chú: ${frappe.utils.escape_html(obs.reason)}` : ''}
                ${obs.notes ? ` · Notes: ${frappe.utils.escape_html(obs.notes)}` : ''}
              </div>
            </div>
          `;
        }
        const initVal = (obs.value !== null && obs.value !== undefined) ? String(obs.value) : '';
        return `
          <div class="pm-step-row" data-key="${frappe.utils.escape_html(step.key)}" data-unit="${frappe.utils.escape_html(stepUnit)}" style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
            <div style="font-weight: 600; margin-bottom: 6px;">
              #${i + 1}: ${frappe.utils.escape_html(step.key)}
              ${stepUnit ? `<span class="badge" style="background: #EFF6FF; color: #1D4ED8;">Bắt buộc đo (${frappe.utils.escape_html(stepUnit)})</span>` : '<span class="badge" style="background: #F1F5F9; color: #475569;">Kiểm tra định tính</span>'}
              <span style="font-size: 11px; font-weight: 400; color: #64748B;">${frappe.utils.escape_html(rangeInfo)}</span>
            </div>
            <div class="shd-tech-row-3" style="margin-top: 0;">
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Kết quả</label>
                <select class="form-control input-sm pm-step-result">
                  <option value="Passed">Đạt</option>
                  <option value="Abnormal">Bất thường</option>
                  <option value="Not applicable">Không áp dụng</option>
                  <option value="Not performed">Chưa thực hiện</option>
                </select>
              </div>
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Số đo (0 hợp lệ; trống = không đo)</label>
                <input type="number" step="any" class="form-control input-sm pm-step-value" value="${frappe.utils.escape_html(initVal)}" placeholder="${stepUnit ? 'Nhập số đo' : 'Tùy chọn'}">
              </div>
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Đơn vị</label>
                <input type="text" class="form-control input-sm pm-step-unit" value="${frappe.utils.escape_html(stepUnit)}" placeholder="vd: mm/s">
              </div>
            </div>
            <div class="shd-tech-row-2" style="margin-top: 6px;">
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Lý do bỏ qua (bắt buộc nếu Not applicable/Not performed)</label>
                <input type="text" class="form-control input-sm pm-step-reason" placeholder="Ghi rõ lý do nếu không thực hiện">
              </div>
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Ghi chú bước kiểm tra</label>
                <input type="text" class="form-control input-sm pm-step-notes" placeholder="Ghi chú hiện trường...">
              </div>
            </div>
          </div>
        `;
      }).join('');

      const occFindings = occ.findings || [];
      const occFindingsHtml = occFindings.length
        ? occFindings.map(f => renderFindingCardHtml(f, caps)).join('')
        : '<div style="font-size: 12px; color: #64748B; margin-top: 4px;">Chưa có Finding nào được ghi nhận trong kỳ PM này.</div>';

      $pane.html(`
        <div class="shd-tech-card">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; flex-wrap: wrap;">
            <div>
              <div style="font-size: 15px; font-weight: 700;">
                <a href="${deskRouteUrl('SHD PM Occurrence', occ.occurrence)}">${frappe.utils.escape_html(occ.occurrence)}</a>
                · Kỳ #${frappe.utils.escape_html(occ.period_key)} (Plan ${frappe.utils.escape_html(occ.plan)} v${occ.plan_version})
              </div>
              <div style="font-size: 12px; color: #475569; margin-top: 2px;">
                Thiết bị: <strong>${frappe.utils.escape_html(occ.equipment_code || occ.equipment)}</strong> (${frappe.utils.escape_html(occ.equipment_model || '')} · S/N: ${frappe.utils.escape_html(occ.serial_number || '')})
                · Khách hàng: ${frappe.utils.escape_html(occ.customer || '')} · ${frappe.utils.escape_html(occ.site_title || occ.site || '')}
              </div>
              <div style="font-size: 12px; color: #0F172A; margin-top: 4px;">
                Hạn PM gốc: <strong>${frappe.utils.escape_html(occ.due_original || '-')}</strong>
                · Hạn điều chỉnh: <strong>${frappe.utils.escape_html(occ.due_adjusted || 'Không hoãn')}</strong>
                ${occ.completed_at ? ` · Hoàn thành lúc: <strong>${frappe.utils.escape_html(occ.completed_at)}</strong>` : ''}
              </div>
              <div style="font-size: 11px; color: #475569; margin-top: 2px;">
                Gói bảo trì: ${wo ? `<a href="${deskRouteUrl('SHD Work Order', wo.work_order)}">${frappe.utils.escape_html(wo.work_order)}</a> (${frappe.utils.escape_html(statusLabel(wo.status))}, KTV: ${frappe.utils.escape_html(wo.technician || 'Chưa gán')})` : 'Chưa có'}
              </div>
            </div>
            <div style="display: flex; gap: 6px; flex-wrap: wrap; align-items: center;">
              ${pmDueBadgeHtml(occ.pm_due_state)}
              <span class="badge" style="background: #E0E7FF; color: #3730A3;">${frappe.utils.escape_html(statusLabel(occ.status))}</span>
              <button type="button" class="btn btn-default btn-xs pm-btn-view-eq shd-tech-inline-btn" data-eq="${frappe.utils.escape_html(occ.equipment)}">Xem hồ sơ máy</button>
            </div>
          </div>
          ${postHistHtml}
          ${woWarningHtml}
        </div>

        ${postponeCardHtml}

        <div class="shd-tech-card" data-section="pm-checklist">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap;">
            <span style="font-weight: 600; font-size: 13px;">Checklist bảo trì (Kế hoạch phiên bản ${occ.plan_version}, ${(occ.checklist || []).length} bước)</span>
            ${occ.status === 'Completed' ? '<span class="badge" style="background: #ECFDF5; color: #047857;">Đã hoàn thành — chỉ xem</span>' : ''}
          </div>
          ${checklistRowsHtml}

          ${occ.status === 'Scheduled' ? `
            <div style="margin-top: 12px; border-top: 1px solid #E2E8F0; padding-top: 10px;">
              <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap;">
                <span style="font-weight: 600; font-size: 13px;">Ghi nhận bất thường — giữ mở độc lập sau khi hoàn PM</span>
                <button type="button" class="btn btn-default btn-xs pm-btn-add-finding shd-tech-inline-btn">+ Thêm bất thường</button>
              </div>
              <div class="pm-draft-findings-box">${renderDraftFindingsHtml()}</div>
              <div style="margin-top: 10px;" class="shd-tech-row-2">
                <div>
                  <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Thời điểm hoàn thành PM</label>
                  <input type="text" class="form-control input-sm pm-complete-at" value="${nowStr}">
                </div>
                <div style="display: flex; align-items: flex-end;">
                  <button type="button" class="btn btn-success btn-sm pm-btn-complete" ${!canExec ? 'disabled' : ''}>Hoàn thành checklist PM</button>
                </div>
              </div>
            </div>
          ` : ''}
        </div>

        <div class="shd-tech-card" data-section="pm-occ-findings">
          <div style="font-weight: 600; font-size: 13px; margin-bottom: 4px;">Bất thường của kỳ này (${occFindings.length})</div>
          ${occFindingsHtml}
        </div>
      `);
    }

    function renderFindingsQueue() {
      const caps = (wsData && wsData.capabilities) || {};
      const fq = (wsData && wsData.findings_queue) || [];
      const $box = $wrapper.find('.pm-findings-queue-card');
      const rowsHtml = fq.length
        ? fq.map(f => renderFindingCardHtml(f, caps)).join('')
        : '<div style="font-size: 12px; color: #64748B;">Không có bất thường nào trong hàng đợi theo bộ lọc hiện tại.</div>';
      $box.html(`
        <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap; margin-bottom: 6px;">
          <span style="font-weight: 600; font-size: 13px;">Bất thường cần theo dõi xuyên kỳ (${fq.length})</span>
          <span style="font-size: 11px; color: #475569;">Hoàn thành bảo trì không tự đóng bất thường. Điều phối viên phân loại sửa chữa, theo dõi hoặc không phát hiện lỗi tại đây.</span>
        </div>
        ${rowsHtml}
      `);
    }

    async function loadPmWorkspace(preferredOcc) {
      if (isLoading) { pendingPm = () => loadPmWorkspace(preferredOcc); return; }
      isLoading = true;
      try {
        const res = await frappe.call({
          method: 'smart_helpdesk.service_queries.get_pm_workspace',
          type: 'POST',
          args: {
            occurrence_id: preferredOcc || '',
            equipment: filters.equipment || '',
            status: filters.status || '',
            finding_status: filters.finding_status || '',
            offset: filters.offset,
            limit: filters.limit
          }
        });
        if (pendingPm) return;
        wsData = (res && res.message && res.message.data) || {};
        if (wsData.server_now_local) {
          const srvMs = new Date(String(wsData.server_now_local).replace(' ', 'T')).getTime();
          if (Number.isFinite(srvMs)) serverClockDeltaMs = srvMs - Date.now();
        }
        selectedOccId = (wsData.selected_occurrence && wsData.selected_occurrence.occurrence)
          || ((wsData.occurrences || [])[0] && wsData.occurrences[0].occurrence)
          || null;
        renderGenerateBar();
        renderOccurrenceList();
        renderDetail();
        renderFindingsQueue();
      } catch (err) {
        $wrapper.find('.pm-detail-pane').html(`<div class="shd-tech-card" style="background: #FEF2F2; color: #991B1B; font-size: 12px;">${frappe.utils.escape_html(extractServerError(err))}</div>`);
      } finally {
        isLoading = false;
        const reload = pendingPm;
        pendingPm = null;
        if (reload) reload();
      }
    }

    $wrapper.on('input', '.pm-filter-eq', function() { filters.equipment = $(this).val().trim(); loadPmWorkspace(null); });
    $wrapper.on('change', '.pm-filter-status, .pm-filter-finding', function() {
      filters.status = $wrapper.find('.pm-filter-status').val();
      filters.finding_status = $wrapper.find('.pm-filter-finding').val();
      loadPmWorkspace(null);
    });
    $wrapper.on('click', '.pm-btn-refresh', () => loadPmWorkspace(selectedOccId));
    $wrapper.on('click', '.pm-occ-row', function() {
      const id = $(this).attr('data-occ');
      if (id && !isSubmitting) {
        draftFindings = [];
        selectedOccId = id;
        $wrapper.find('.pm-detail-pane').html('<div class="shd-tech-card" role="status">Đang tải kỳ bảo trì…</div>');
        loadPmWorkspace(id);
      }
    });

    $wrapper.on('change', '.pm-gen-plan', function() {
      const nextVal = $(this).find(':selected').attr('data-next');
      if (nextVal !== undefined) $wrapper.find('.pm-gen-period').val(nextVal);
    });

    $wrapper.on('click', '.pm-btn-generate', async function() {
      const plan = $wrapper.find('.pm-gen-plan').val();
      const periodKey = String($wrapper.find('.pm-gen-period').val() || '').trim();
      if (!plan || periodKey === '') {
        frappe.msgprint('Vui lòng chọn kế hoạch và số kỳ hợp lệ.');
        return;
      }
      await runPmCommand('generate_pm', { plan, period_key: periodKey }, 'Đang sinh kỳ bảo trì...');
    });

    $wrapper.on('click', '.pm-btn-postpone', async function() {
      if (!selectedOccId) return;
      const newDue = ($wrapper.find('.pm-postpone-date').val() || '').trim();
      const reason = ($wrapper.find('.pm-postpone-reason').val() || '').trim();
      if (!newDue || !reason) {
        frappe.msgprint('Vui lòng chọn ngày hạn mới và nhập lý do hoãn lịch.');
        return;
      }
      await runPmCommand('postpone_pm', { occurrence: selectedOccId, new_due: newDue, reason }, 'Đang hoãn kỳ PM...');
    });

    $wrapper.on('click', '.pm-btn-add-finding', function() {
      syncDraftFindingsFromDom();
      const owners = (wsData && wsData.owner_options) || [];
      const defaultOwner = (wsData && wsData.selected_occurrence && wsData.selected_occurrence.service_owner)
        || (owners[0] && owners[0].user) || frappe.session.user;
      const defaultDue = formatLocalDatetime(new Date(Date.now() + serverClockDeltaMs + 24 * 3600 * 1000));
      draftFindings.push({ description: '', severity: 'Medium', service_owner: defaultOwner, due_at: defaultDue });
      $wrapper.find('.pm-draft-findings-box').html(renderDraftFindingsHtml());
    });

    $wrapper.on('click', '.pm-btn-remove-finding', function() {
      syncDraftFindingsFromDom();
      const idx = Number($(this).attr('data-idx'));
      draftFindings.splice(idx, 1);
      $wrapper.find('.pm-draft-findings-box').html(renderDraftFindingsHtml());
    });

    $wrapper.on('click', '.pm-btn-complete', async function() {
      if (!selectedOccId) return;
      syncDraftFindingsFromDom();
      const observations = [];
      $wrapper.find('.pm-step-row').each(function() {
        const $r = $(this);
        const key = $r.attr('data-key');
        const result = $r.find('.pm-step-result').val();
        const rawVal = $r.find('.pm-step-value').val();
        const unit = ($r.find('.pm-step-unit').val() || '').trim();
        const reason = ($r.find('.pm-step-reason').val() || '').trim();
        const notes = ($r.find('.pm-step-notes').val() || '').trim();
        const obs = { key, result };
        if (rawVal !== '' && rawVal !== null && rawVal !== undefined) {
          obs.value = Number(rawVal);
        }
        if (unit) obs.unit = unit;
        if (reason) obs.reason = reason;
        if (notes) obs.notes = notes;
        observations.push(obs);
      });
      const occurredAt = ($wrapper.find('.pm-complete-at').val() || '').trim() || currentServerDatetime();
      await runPmCommand('complete_pm', {
        occurrence: selectedOccId,
        observations,
        findings: draftFindings,
        occurred_at: occurredAt
      }, 'Đang lưu kết quả checklist PM...');
    });

    $wrapper.on('click', '.pm-btn-classify-finding', async function() {
      const findingId = $(this).attr('data-finding');
      const disposition = $wrapper.find(`.pm-find-disp[data-finding="${findingId}"]`).val();
      const reason = ($wrapper.find(`.pm-find-reason[data-finding="${findingId}"]`).val() || '').trim();
      if (!findingId || !reason) {
        frappe.msgprint('Vui lòng nhập lý do phân loại bất thường.');
        return;
      }
      await runPmCommand('classify_finding', { finding: findingId, disposition, reason }, 'Đang phân loại bất thường...');
    });

    $wrapper.on('click', '.pm-btn-create-repair-wo', async function() {
      const incId = $(this).attr('data-inc');
      const scopeText = ($(this).attr('data-scope') || '').trim() || `Sửa chữa phát sinh từ ${incId}`;
      if (!incId) return;
      await runPmCommand('create_work_order', {
        origin_kind: 'INCIDENT',
        origin: incId,
        scope_text: scopeText,
        package_key: 'MAIN',
        required_for_restoration: true
      }, 'Đang tạo Work Order sửa chữa...');
    });

    $wrapper.on('click', '.pm-btn-view-eq', function() {
      if (pageContext) return pageContext.openEquipment($(this).attr('data-eq'));
      openEquipmentProfile(() => { loadPmWorkspace(selectedOccId); if (typeof refreshParent === 'function') refreshParent(); }, $(this).attr('data-eq'));
    });
    $wrapper.on('click', '.pm-btn-open-wo-disp', function() {
      if (pageContext) return routeToDispatch($(this).attr('data-wo'));
      openDispatchSchedule(() => { loadPmWorkspace(selectedOccId); if (typeof refreshParent === 'function') refreshParent(); }, $(this).attr('data-wo'));
    });
    $wrapper.on('click', '.pm-btn-open-wo-tech', function() {
      openTechnicianWorkspace(() => { loadPmWorkspace(selectedOccId); if (typeof refreshParent === 'function') refreshParent(); }, $(this).attr('data-wo'));
    });

    if (dialog) dialog.show();
    loadPmWorkspace(selectedOccId);
    return {
      refresh(occurrence, equipment) {
        if (equipment !== undefined) {
          filters.equipment = equipment || '';
          filters.offset = 0;
          $wrapper.find('.pm-filter-eq').val(filters.equipment);
        }
        return loadPmWorkspace(occurrence === undefined ? selectedOccId : occurrence);
      }
    };
  }

  function openKpiDashboard(refreshParent, initialSnapshotId, $pageHost) {
    const intent = commandIntent();
    ensureTechWorkspaceStyles();

    let filters = {
      snapshot_id: initialSnapshotId || '',
      live_only: 0,
      company: '',
      customer: '',
      site: '',
      period_start: '',
      period_end: '',
      as_of: ''
    };
    let dashData = null;
    let drillState = {
      kpi_group: 'SLA_RESPONSE',
      bucket: 'ALL',
      offset: 0,
      limit: 10
    };
    let drillData = null;
    let isLoading = false;
    let reloadRequested = false;
    let isSubmitting = false;

    const dialog = !$pageHost && workspaceDialog({
      title: 'Báo cáo dịch vụ & KPI',
      size: 'extra-large'
    });

    const $wrapper = $(`
      <div class="shd-tech-ws">
        <div class="shd-tech-card" style="background: #F8FAFC;">
          <div class="shd-tech-row-3" style="margin-top: 0;">
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Công ty</label>
              <select class="form-control input-sm kpi-filter-company"><option value="">Tất cả theo quyền</option></select>
            </div>
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Khách hàng</label>
              <select class="form-control input-sm kpi-filter-customer"><option value="">Tất cả khách hàng</option></select>
            </div>
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Địa điểm</label>
              <select class="form-control input-sm kpi-filter-site"><option value="">Tất cả địa điểm</option></select>
            </div>
          </div>
          <div class="shd-tech-row-3" style="margin-top: 8px;">
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Từ ngày</label>
              <input type="text" class="form-control input-sm kpi-filter-start" placeholder="YYYY-MM-DD HH:MM:SS">
            </div>
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Đến trước ngày</label>
              <input type="text" class="form-control input-sm kpi-filter-end" placeholder="YYYY-MM-DD HH:MM:SS">
            </div>
            <div class="kpi-snapshot-field">
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Bản báo cáo / Phiên bản</label>
              <select class="form-control input-sm kpi-select-snapshot"><option value="">Tự động theo kỳ / Live</option></select>
            </div>
          </div>
          <div style="display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; align-items: center; justify-content: space-between;">
            <span class="kpi-mode-note" style="font-size: 11px; color: #475569;"></span>
            <div style="display: flex; gap: 6px; flex-wrap: wrap;">
              <button type="button" class="btn btn-default btn-sm kpi-btn-refresh shd-tech-inline-btn">Làm mới</button>
              <button type="button" class="btn btn-primary btn-sm kpi-btn-snapshot shd-tech-inline-btn" style="display: none;">Tạo bản báo cáo mới</button>
            </div>
          </div>
        </div>

        <div class="kpi-meta-banner"></div>
        <div class="kpi-cards-area"></div>
        <div class="kpi-finance-area"></div>
        <div class="kpi-revisions-area"></div>
        <div class="kpi-drilldown-area"></div>
      </div>
    `);

    ($pageHost || dialog.$body).html($wrapper);

    function pctStr(metric) {
      if (!metric || !metric.denominator || metric.rate === null || metric.rate === undefined) return 'N/A';
      return `${(Number(metric.rate) * 100).toFixed(1)}%`;
    }

    function pctWidth(metric) {
      if (!metric || !metric.denominator || metric.rate === null || metric.rate === undefined) return 0;
      return Math.max(0, Math.min(100, Math.round(Number(metric.rate) * 100)));
    }

    function populateFilterSelects(opts, win) {
      const companies = (opts && opts.companies) || [];
      const customers = (opts && opts.customers) || [];
      const sites = (opts && opts.sites) || [];
      const $co = $wrapper.find('.kpi-filter-company');
      const $cu = $wrapper.find('.kpi-filter-customer');
      const $si = $wrapper.find('.kpi-filter-site');

      $co.html(['<option value="">Tất cả theo quyền</option>'].concat(
        companies.map(c => `<option value="${frappe.utils.escape_html(c)}">${frappe.utils.escape_html(c)}</option>`)
      ).join('')).val(win?.company || filters.company || '');

      $cu.html(['<option value="">Tất cả khách hàng</option>'].concat(
        customers.map(c => `<option value="${frappe.utils.escape_html(c)}">${frappe.utils.escape_html(c)}</option>`)
      ).join('')).val(win?.customer || filters.customer || '');

      $si.html(['<option value="">Tất cả địa điểm</option>'].concat(
        sites.map(s => `<option value="${frappe.utils.escape_html(s.site)}">${frappe.utils.escape_html(s.title)} (${frappe.utils.escape_html(s.customer)})</option>`)
      ).join('')).val(win?.site || filters.site || '');

      if (win) {
        if (win.period_start_local) {
          $wrapper.find('.kpi-filter-start').val(win.period_start_local);
        }
        if (win.period_end_local) {
          $wrapper.find('.kpi-filter-end').val(win.period_end_local);
        }
      }

      const snaps = (dashData && dashData.snapshots) || [];
      const caps = (dashData && dashData.capabilities) || {};
      const selSnap = (dashData && dashData.selected_snapshot && dashData.selected_snapshot.snapshot) || '';
      $wrapper.find('.kpi-snapshot-field').toggle(Boolean(caps.can_view_snapshots));
      const $snapSel = $wrapper.find('.kpi-select-snapshot');
      $snapSel.html(['<option value="">Bản mới nhất theo kỳ</option>', '<option value="__live">Tác nghiệp hiện tại</option>'].concat(
        snaps.map(s => `<option value="${frappe.utils.escape_html(s.snapshot)}">${frappe.utils.escape_html(s.snapshot)} · Phiên bản ${s.revision_index}${s.is_latest ? ' (Mới nhất)' : ' (Đã thay thế)'} · ${frappe.utils.escape_html(s.as_of || '')}</option>`)
      ).join('')).val(filters.live_only ? '__live' : filters.snapshot_id || selSnap || '');
    }

    function renderMetaBanner() {
      const caps = (dashData && dashData.capabilities) || {};
      const snap = dashData && dashData.selected_snapshot;
      const win = (dashData && dashData.window) || {};
      const delta = dashData && dashData.delta_vs_previous;
      $wrapper.find('.kpi-btn-snapshot').toggle(Boolean(caps.can_generate_snapshot));

      if (!snap) {
        $wrapper.find('.kpi-mode-note').text(filters.live_only
          ? 'Đang hiển thị số liệu tác nghiệp hiện tại.'
          : caps.can_view_snapshots
          ? 'Chưa có bản báo cáo khớp bộ lọc. Đang hiển thị số liệu tác nghiệp hiện tại.'
          : 'Số liệu tác nghiệp hiện tại theo phạm vi được cấp quyền. Tài khoản chưa có quyền xem bản báo cáo và tài chính.');
        $wrapper.find('.kpi-meta-banner').html(`
          <div class="shd-tech-card" style="background: #EFF6FF; border-color: #BFDBFE; font-size: 12px;">
            <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px;">
              <div><strong>Nguồn dữ liệu:</strong> Tác nghiệp hiện tại</div>
              <div><strong>Kỳ:</strong> ${frappe.utils.escape_html(win.period_start || '-')} → ${frappe.utils.escape_html(win.period_end || '-')} · <strong>Dữ liệu đến:</strong> ${frappe.utils.escape_html(win.as_of || '-')}</div>
            </div>
          </div>
        `);
        return;
      }

      $wrapper.find('.kpi-mode-note').text(`Đang xem bản báo cáo ${snap.snapshot} (phiên bản ${snap.revision_index})`);
      const revBadge = snap.is_latest
        ? '<span class="badge" style="background: #DCFCE7; color: #166534;">Bản mới nhất</span>'
        : `<span class="badge" style="background: #FEF3C7; color: #92400E;">Đã thay thế bởi ${frappe.utils.escape_html((snap.superseded_by || []).join(', '))}</span>`;

      const deltaHtml = delta ? `
        <div style="margin-top: 6px; padding-top: 6px; border-top: 1px dashed #CBD5E1; font-size: 11px; color: #334155;">
          <strong>Thay đổi so với bản trước (<code>${frappe.utils.escape_html(snap.supersedes || '')}</code>):</strong>
          SLA Phản hồi (${delta.response_sla.numerator_delta >= 0 ? '+' : ''}${delta.response_sla.numerator_delta}/${delta.response_sla.denominator_delta >= 0 ? '+' : ''}${delta.response_sla.denominator_delta}) ·
          SLA Khôi phục (${delta.restoration_sla.numerator_delta >= 0 ? '+' : ''}${delta.restoration_sla.numerator_delta}/${delta.restoration_sla.denominator_delta >= 0 ? '+' : ''}${delta.restoration_sla.denominator_delta}) ·
          FTFR (${delta.first_time_fix.numerator_delta >= 0 ? '+' : ''}${delta.first_time_fix.numerator_delta}/${delta.first_time_fix.denominator_delta >= 0 ? '+' : ''}${delta.first_time_fix.denominator_delta}) ·
          PM (${delta.pm_original.numerator_delta >= 0 ? '+' : ''}${delta.pm_original.numerator_delta}/${delta.pm_original.denominator_delta >= 0 ? '+' : ''}${delta.pm_original.denominator_delta}) ·
          Doanh thu thuần: ${frappe.utils.escape_html(delta.submitted_net_revenue_delta)}
        </div>
      ` : '';

      $wrapper.find('.kpi-meta-banner').html(`
        <div class="shd-tech-card" style="background: #F8FAFC; border-color: #CBD5E1; font-size: 12px;">
          <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px;">
            <div>
              <strong>Bản báo cáo:</strong> <a href="${deskRouteUrl('SHD KPI Snapshot', snap.snapshot)}" style="font-family: 'JetBrains Mono', monospace; font-weight: 700;">${frappe.utils.escape_html(snap.snapshot)}</a>
              · Phiên bản <strong>${snap.revision_index}</strong> ${revBadge}
              <span class="badge" style="background: #E0E7FF; color: #3730A3;">${frappe.utils.escape_html(statusLabel(snap.status))}</span>
            </div>
            <details class="shd-technical"><summary>Chi tiết nguồn số liệu</summary>
              Công thức: <strong>${frappe.utils.escape_html(snap.formula_version)}</strong> · Số sự kiện: <strong>${snap.source_events_count}</strong>
              · Mốc sự kiện: ${frappe.utils.escape_html(snap.watermark || '-')}
            </details>
          </div>
          <div style="font-size: 11px; color: #475569; margin-top: 4px;">
            Kỳ: <strong>${frappe.utils.escape_html(snap.period_start || '-')}</strong> → <strong>${frappe.utils.escape_html(snap.period_end || '-')}</strong>
            · Dữ liệu đến: <strong>${frappe.utils.escape_html(snap.as_of || '-')}</strong>
            ${snap.supersedes ? ` · Kế thừa từ: <a href="#" class="kpi-jump-snap" data-snap="${frappe.utils.escape_html(snap.supersedes)}">${frappe.utils.escape_html(snap.supersedes)}</a>` : ''}
          </div>
          ${deltaHtml}
        </div>
      `);
    }

    function renderKpiCards() {
      const kpis = dashData && dashData.kpis;
      if (!kpis) {
        $wrapper.find('.kpi-cards-area').empty();
        return;
      }
      const rSla = kpis.response_sla || {};
      const cSla = kpis.restoration_sla || {};
      const ftfr = kpis.first_time_fix || {};
      const pm = kpis.pm_original || {};
      const ctx = kpis.operational_context || {};
      const pmAdj = ctx.pm_adjusted_parallel || {};

      function bar(metric, color) {
        const w = pctWidth(metric);
        return `<div style="height: 6px; background: #E2E8F0; border-radius: 999px; overflow: hidden; margin: 6px 0;"><div style="width: ${w}%; height: 100%; background: ${color};"></div></div>`;
      }

      $wrapper.find('.kpi-cards-area').html(`
        <div class="shd-tech-row-2">
          <div class="shd-tech-card">
            <div style="display: flex; justify-content: space-between; align-items: baseline; gap: 6px;">
              <span style="font-weight: 700; font-size: 13px;">1. SLA Phản hồi</span>
              <span style="font-size: 20px; font-weight: 700; color: #1D4ED8; font-family: 'JetBrains Mono', monospace;">${pctStr(rSla)}</span>
            </div>
            ${bar(rSla, '#1D4ED8')}
            <div style="font-size: 12px; color: #334155;">Đạt: <strong>${rSla.numerator || 0} / ${rSla.denominator || 0}</strong> · Chưa có hạn xử lý: <strong>${rSla.missing || 0}</strong></div>
            <div style="font-size: 11px; color: #64748B; margin-top: 3px;">Yêu cầu nhận trong kỳ đã phản hồi hoặc đã đến hạn phản hồi tại mốc dữ liệu báo cáo. Theo dõi riêng với hạn khôi phục.</div>
            <div style="display: flex; gap: 4px; flex-wrap: wrap; margin-top: 8px;">
              <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="SLA_RESPONSE" data-bucket="ALL">Xem tất cả</button>
              <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="SLA_RESPONSE" data-bucket="MISSED">Trễ hạn</button>
              <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="SLA_RESPONSE" data-bucket="MISSING">Thiếu mốc (${rSla.missing || 0})</button>
            </div>
          </div>

          <div class="shd-tech-card">
            <div style="display: flex; justify-content: space-between; align-items: baseline; gap: 6px;">
              <span style="font-weight: 700; font-size: 13px;">2. SLA Khôi phục</span>
              <span style="font-size: 20px; font-weight: 700; color: #0284C7; font-family: 'JetBrains Mono', monospace;">${pctStr(cSla)}</span>
            </div>
            ${bar(cSla, '#0284C7')}
            <div style="font-size: 12px; color: #334155;">Đạt: <strong>${cSla.numerator || 0} / ${cSla.denominator || 0}</strong> · Chưa có hạn xử lý: <strong>${cSla.missing || 0}</strong> · Đang chờ: <strong>${ctx.waiting_count || 0}</strong></div>
            <div style="font-size: 11px; color: #64748B; margin-top: 3px;">Chính sách hiện hành: thời gian chờ vẫn được tính vào hạn SLA.</div>
            <div style="display: flex; gap: 4px; flex-wrap: wrap; margin-top: 8px;">
              <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="SLA_RESTORATION" data-bucket="ALL">Xem tất cả</button>
              <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="SLA_RESTORATION" data-bucket="MISSED">Trễ khôi phục</button>
              <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="SLA_RESTORATION" data-bucket="WAITING">Đang chờ (${ctx.waiting_count || 0})</button>
            </div>
          </div>

          <div class="shd-tech-card">
            <div style="display: flex; justify-content: space-between; align-items: baseline; gap: 6px;">
              <span style="font-weight: 700; font-size: 13px;">3. Sửa thành công ngay lượt đầu (FTFR)</span>
              <span style="font-size: 20px; font-weight: 700; color: #047857; font-family: 'JetBrains Mono', monospace;">${pctStr(ftfr)}</span>
            </div>
            ${bar(ftfr, '#047857')}
            <div style="font-size: 12px; color: #334155;">
              Đạt FTFR: <strong>${ftfr.numerator || 0} / ${ftfr.denominator || 0}</strong>
              · Chờ đủ cửa sổ: <strong style="color: #B45309;">${ftfr.pending_observation || 0}</strong>
              · Thiếu cửa sổ: <strong>${ftfr.missing || 0}</strong>
            </div>
            <div style="font-size: 11px; color: #64748B; margin-top: 3px;">
              Một lượt tác nghiệp hoàn thành và không tái phát trong thời gian theo dõi (Tái phát: ${ctx.callback_count || 0}, Nhiều lượt: ${ctx.multi_visit_count || 0}). Ca chưa đủ thời gian theo dõi không tính vào mẫu số.
            </div>
            <div style="display: flex; gap: 4px; flex-wrap: wrap; margin-top: 8px;">
              <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="FTFR" data-bucket="ALL">Xem tất cả</button>
              <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="FTFR" data-bucket="PENDING_OBSERVATION">Chờ quan sát (${ftfr.pending_observation || 0})</button>
              <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="FTFR" data-bucket="NOT_FIXED">Không đạt / Tái phát</button>
            </div>
          </div>

          <div class="shd-tech-card">
            <div style="display: flex; justify-content: space-between; align-items: baseline; gap: 6px;">
              <span style="font-weight: 700; font-size: 13px;">4. PM đúng hạn gốc</span>
              <span style="font-size: 20px; font-weight: 700; color: #B45309; font-family: 'JetBrains Mono', monospace;">${pctStr(pm)}</span>
            </div>
            ${bar(pm, '#B45309')}
            <div style="font-size: 12px; color: #334155;">
              Đúng hạn gốc: <strong>${pm.numerator || 0} / ${pm.denominator || 0}</strong>
              · Song song theo hạn điều chỉnh: <strong>${pctStr(pmAdj)}</strong> (${pmAdj.numerator || 0}/${pmAdj.denominator || 0})
            </div>
            <div style="font-size: 11px; color: #64748B; margin-top: 3px;">
              KPI chính thức luôn bám hạn bảo trì gốc (Hoãn: ${ctx.postponed_count || 0}, Quá hạn gốc: ${ctx.overdue_original_count || 0}, Bất thường chưa xử lý: ${ctx.open_findings_count || 0}).
            </div>
            <div style="display: flex; gap: 4px; flex-wrap: wrap; margin-top: 8px;">
              <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="PM" data-bucket="ALL">Kỳ PM trong hạn</button>
              <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="PM" data-bucket="POSTPONED">Đã hoãn (${ctx.postponed_count || 0})</button>
              <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="PM" data-bucket="OPEN_FINDINGS">Bất thường chưa xử lý (${ctx.open_findings_count || 0})</button>
            </div>
          </div>
        </div>
      `);
    }

    function renderFinanceArea() {
      const caps = (dashData && dashData.capabilities) || {};
      const finWrap = dashData && dashData.finance;
      const $area = $wrapper.find('.kpi-finance-area');
      if (!caps.can_view_finance || !finWrap) {
        $area.html(`
          <div class="shd-tech-card" style="background: #F8FAFC; font-size: 12px; color: #475569;">
            <strong>5. Nhóm KPI Tài chính (Finance Cohort):</strong> Dữ liệu doanh thu, giá vốn, hóa đơn được ẩn theo phân quyền <code>Finance</code> / <code>SENSITIVE</code>.
          </div>
        `);
        return;
      }

      const f = finWrap.cohort_finance || {};
      const ccy = f.currency || '';
      const inv = finWrap.invoice_breakdown || {};
      const est = finWrap.estimate_summary || {};
      const snapObj = dashData && dashData.selected_snapshot;
      const liveHint = (snapObj && !snapObj.is_latest) ? ' (hiện hành live)' : '';
      const ch = finWrap.charge_summary || {};
      const payments = finWrap.payment_summary;
      const paymentText = !payments || payments.native_payment_restricted
        ? 'Chi tiết thanh toán chưa khả dụng với quyền hiện tại'
        : `Đã phân bổ thanh toán: ${frappe.utils.escape_html(payments.allocated_amount)} ${frappe.utils.escape_html(ccy)} · ${payments.count} phiếu thu`;
      const contribText = (f.provisional_contribution !== null && f.provisional_contribution !== undefined)
        ? `${f.provisional_contribution} ${ccy}`
        : `Chưa đủ căn cứ (thiếu đơn giá vốn cho ${f.missing_labor_valuations || 0} bản ghi giờ công)`;

      $area.html(`
        <div class="shd-tech-card" style="border-color: #CBD5E1;">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 8px;">
            <span style="font-weight: 700; font-size: 13px;">5. Tài chính dịch vụ theo kỳ</span>
            ${finWrap.integration_note ? `<span class="badge" style="background: #FFFBEB; color: #92400E;">Chưa kết nối đối soát kế toán</span>` : '<span class="badge" style="background: #ECFDF5; color: #047857;">Đã kết nối đối soát kế toán</span>'}
          </div>
          ${finWrap.integration_note ? `<div style="font-size: 12px; color: #92400E; margin-bottom: 8px;">Số liệu hiện lấy từ chứng từ dịch vụ trong hệ thống. Kết nối đối soát kế toán chưa sẵn sàng.</div><details class="shd-technical"><summary>Chi tiết kết nối</summary>${frappe.utils.escape_html(finWrap.integration_note)}</details>` : ''}
          <div class="shd-tech-row-3" style="margin-top: 0;">
            <div style="padding: 8px; border: 1px solid #A7F3D0; background: #ECFDF5; border-radius: 6px; font-size: 12px;">
              <div style="font-size: 11px; color: #065F46;">Doanh thu đã ghi sổ đến mốc báo cáo</div>
              <div style="font-size: 16px; font-weight: 700; color: #047857; font-family: 'JetBrains Mono', monospace;">${frappe.utils.escape_html(String(f.submitted_net_revenue || '0'))} ${frappe.utils.escape_html(ccy)}</div>
              <div style="font-size: 11px; color: #047857;">${(inv.submitted && inv.submitted.count) || 0} hóa đơn đã ghi sổ${liveHint} · Còn nợ: ${frappe.utils.escape_html((inv.submitted && inv.submitted.outstanding_amount) || '0')} ${frappe.utils.escape_html(ccy)}</div>
              <div class="shd-kpi-payment" style="font-size: 11px; color: #047857;">${paymentText}</div>
            </div>
            <div style="padding: 8px; border: 1px solid #E2E8F0; background: #F8FAFC; border-radius: 6px; font-size: 12px;">
              <div style="font-size: 11px; color: #475569;">Chi phí trực tiếp đã ghi nhận</div>
              <div>Vật tư: <strong>${frappe.utils.escape_html(String(f.known_material_cost || '0'))} ${frappe.utils.escape_html(ccy)}</strong></div>
              <div>Nhân công: <strong>${frappe.utils.escape_html(String(f.known_labor_cost || '0'))} ${frappe.utils.escape_html(ccy)}</strong> (Thiếu căn cứ: ${f.missing_labor_valuations || 0})</div>
              <div style="font-size: 11px; color: #334155; margin-top: 2px;">Đóng góp tạm: <strong>${frappe.utils.escape_html(contribText)}</strong></div>
            </div>
            <div style="padding: 8px; border: 1px solid #FDE68A; background: #FFFBEB; border-radius: 6px; font-size: 12px;">
              <div style="font-size: 11px; color: #92400E;">Chứng từ tách riêng khỏi Doanh thu</div>
              <div>Hóa đơn nháp: <strong>${(inv.draft && inv.draft.count) || 0}</strong> (${frappe.utils.escape_html((inv.draft && inv.draft.net_total) || '0')} ${frappe.utils.escape_html(ccy)})</div>
              <div>Hóa đơn đã hủy: <strong>${(inv.cancelled && inv.cancelled.count) || 0}</strong> (${frappe.utils.escape_html((inv.cancelled && inv.cancelled.net_total) || '0')} ${frappe.utils.escape_html(ccy)})</div>
              <div>Dự toán đã duyệt: ${est.approved_count || 0} (${frappe.utils.escape_html(est.approved_amount || '0')}) · Khoản phí đã đối soát: ${ch.reconciled_count || 0}</div>
            </div>
          </div>
          <div style="display: flex; gap: 6px; flex-wrap: wrap; margin-top: 8px;">
            <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="FINANCE" data-bucket="ALL">Xem chi tiết tài chính</button>
            <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="FINANCE" data-bucket="SUBMITTED_INVOICE">Hóa đơn đã ghi sổ</button>
            <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="FINANCE" data-bucket="DRAFT_OR_CANCELLED">Hóa đơn nháp / đã hủy</button>
            <button type="button" class="btn btn-default btn-xs kpi-btn-drill shd-tech-inline-btn" data-group="FINANCE" data-bucket="MISSING_COST">Giờ công thiếu giá vốn</button>
          </div>
        </div>
      `);
    }

    function renderRevisionsArea() {
      const snaps = (dashData && dashData.snapshots) || [];
      const caps = (dashData && dashData.capabilities) || {};
      const $area = $wrapper.find('.kpi-revisions-area');
      if (!caps.can_view_snapshots || !snaps.length) {
        $area.empty();
        return;
      }
      const selId = (dashData.selected_snapshot && dashData.selected_snapshot.snapshot) || '';
      const rows = snaps.map(s => `
        <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; padding: 6px 8px; border: 1px solid ${s.snapshot === selId ? '#2563EB' : '#E2E8F0'}; background: ${s.snapshot === selId ? '#EFF6FF' : '#FFFFFF'}; border-radius: 6px; margin-top: 4px; font-size: 12px;">
          <div>
            <a href="#" class="kpi-jump-snap" data-snap="${frappe.utils.escape_html(s.snapshot)}" style="font-family: 'JetBrains Mono', monospace; font-weight: 700;">${frappe.utils.escape_html(s.snapshot)}</a>
            · Phiên bản <strong>${s.revision_index}</strong>
            ${s.is_latest ? '<span class="badge" style="background: #DCFCE7; color: #166534;">Hiện hành</span>' : '<span class="badge" style="background: #F1F5F9; color: #475569;">Bản cũ (được giữ nguyên)</span>'}
            <span style="color: #475569; font-size: 11px;">Dữ liệu đến: ${frappe.utils.escape_html(s.as_of || '-')} · ${s.supersedes ? `Kế thừa ${frappe.utils.escape_html(s.supersedes)}` : 'Bản gốc'}</span>
          </div>
          <div style="font-size: 11px; color: #334155;">
            SLA Resp ${pctStr(s.metrics_summary.response_sla)} · Rest ${pctStr(s.metrics_summary.restoration_sla)} · FTFR ${pctStr(s.metrics_summary.first_time_fix)} · PM ${pctStr(s.metrics_summary.pm_original)}
          </div>
        </div>
      `).join('');

      $area.html(`
        <div class="shd-tech-card">
          <div style="font-weight: 600; font-size: 13px; margin-bottom: 4px;">Lịch sử các phiên bản báo cáo</div>
          ${rows}
        </div>
      `);
    }

    function renderDrilldownArea() {
      const $area = $wrapper.find('.kpi-drilldown-area');
      if (!drillData) {
        $area.html('<div class="shd-tech-card" style="text-align: center; color: #64748B; font-size: 12px;">Nhấn nút xem chi tiết trên từng nhóm KPI để drill-down danh sách chứng từ nguồn.</div>');
        return;
      }
      const d = drillData.data || {};
      const page = drillData.page || {};
      const items = d.items || [];

      const rowsHtml = items.length ? items.map(it => {
        if (d.kpi_group === 'FINANCE') {
          const invTxt = (it.invoices || []).map(i =>
            `<a href="${deskRouteUrl('Sales Invoice', i.invoice)}">${frappe.utils.escape_html(i.invoice)}</a> (${frappe.utils.escape_html(i.status_label)}: ${frappe.utils.escape_html(i.net_total)} ${frappe.utils.escape_html(i.currency || '')})`
          ).join('; ') || 'Chưa lập hóa đơn';
          return `
            <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
              <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px;">
                <a href="${deskRouteUrl('SHD Work Order', it.work_order)}" style="font-weight: 700;">${frappe.utils.escape_html(it.work_order)}</a>
                <span class="badge" style="background: #F1F5F9; color: #334155;">${frappe.utils.escape_html(statusLabel(it.status))}</span>
              </div>
              <div style="font-size: 11px; color: #475569; margin-top: 2px;">${frappe.utils.escape_html(it.scope || '')} · Khách: ${frappe.utils.escape_html(it.customer)}</div>
              <div style="font-size: 11px; color: #334155; margin-top: 2px;">Vật tư: ${frappe.utils.escape_html(it.material_cost)} · Nhân công: ${frappe.utils.escape_html(it.labor_cost)} (Thiếu giá vốn: ${it.missing_labor_valuations})</div>
              <div style="font-size: 11px; color: #1D4ED8; margin-top: 2px;">Hóa đơn: ${invTxt}</div>
            </div>
          `;
        }
        if (d.kpi_group === 'PM' && d.bucket === 'OPEN_FINDINGS') {
          return `
            <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
              <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px;">
                <a href="${deskRouteUrl('SHD Finding', it.finding)}" style="font-weight: 700;">${frappe.utils.escape_html(it.finding)}</a>
                ${findingStatusBadgeHtml(it.status)}
              </div>
              <div style="margin-top: 2px;">${frappe.utils.escape_html(it.description || '')}</div>
              <div style="font-size: 11px; color: #475569; margin-top: 2px;">Máy: ${frappe.utils.escape_html(it.equipment_code || it.equipment)} · Owner: ${frappe.utils.escape_html(it.service_owner)} · Hạn: ${frappe.utils.escape_html(it.due_at_local || '-')}</div>
            </div>
          `;
        }
        if (d.kpi_group === 'PM') {
          return `
            <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
              <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px;">
                <a href="${deskRouteUrl('SHD PM Occurrence', it.occurrence)}" style="font-weight: 700;">${frappe.utils.escape_html(it.occurrence)}</a>
                ${pmDueBadgeHtml(it.pm_due_state)}
              </div>
              <div style="font-size: 11px; color: #475569; margin-top: 2px;">
                Máy: ${frappe.utils.escape_html(it.equipment_code || it.equipment)} · Kỳ #${frappe.utils.escape_html(it.period_key)}
                · Hạn gốc: <strong>${frappe.utils.escape_html(it.due_original || '-')}</strong>
                ${it.due_adjusted ? ` · Hạn điều chỉnh: <strong>${frappe.utils.escape_html(it.due_adjusted)}</strong>` : ''}
                · Bất thường chưa xử lý: ${it.open_findings_count}
              </div>
            </div>
          `;
        }
        if (d.kpi_group === 'FTFR') {
          return `
            <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
              <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px;">
                <a href="${deskRouteUrl('SHD Incident', it.name)}" style="font-weight: 700;">${frappe.utils.escape_html(it.name)}</a>
                <span class="badge" style="background: #EFF6FF; color: #1D4ED8;">${frappe.utils.escape_html(it.classification)}</span>
              </div>
              <div style="margin-top: 2px;">${frappe.utils.escape_html(it.subject || '')}</div>
              <div style="font-size: 11px; color: #475569; margin-top: 2px;">
                Khôi phục: ${frappe.utils.escape_html(it.restored_at || '-')} · Kết thúc quan sát: ${frappe.utils.escape_html(it.observation_ends_at || 'Thiếu cửa sổ')}
                · Lượt Visit: ${it.visit_count} · Callbacks: ${(it.callback_incidents || []).length}
              </div>
            </div>
          `;
        }
        return `
          <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
            <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px;">
              <a href="${deskRouteUrl('SHD Request', it.name)}" style="font-weight: 700;">${frappe.utils.escape_html(it.name)}</a>
              <span class="badge" style="background: ${it.classification === 'MET' ? '#DCFCE7' : (it.classification === 'MISSED' ? '#FEE2E2' : '#F1F5F9')}; color: #0F172A;">${frappe.utils.escape_html(it.classification)}</span>
            </div>
            <div style="margin-top: 2px;">${frappe.utils.escape_html(it.subject || '')}</div>
            <div style="font-size: 11px; color: #475569; margin-top: 2px;">
              Khách: ${frappe.utils.escape_html(it.customer)} · Trạng thái: ${frappe.utils.escape_html(statusLabel(it.status))}
              · Hạn: ${frappe.utils.escape_html(it.due_at || 'Chưa có hạn xử lý')} · Hoàn thành: ${frappe.utils.escape_html(it.completed_at || 'Chưa xong')}
            </div>
          </div>
        `;
      }).join('') : '<div style="padding: 12px; text-align: center; color: #64748B; font-size: 12px;">Không có chứng từ nào trong nhóm này.</div>';

      $area.html(`
        <div class="shd-tech-card">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;">
            <span style="font-weight: 700; font-size: 13px;">Drill-down nguồn: ${frappe.utils.escape_html(d.kpi_group || '')} / ${frappe.utils.escape_html(d.bucket || 'ALL')} (${d.total_in_bucket || 0} bản ghi)</span>
            <div style="display: flex; gap: 6px;">
              <button type="button" class="btn btn-default btn-xs kpi-drill-prev shd-tech-inline-btn" ${!page.offset || page.offset <= 0 ? 'disabled' : ''}>← Trước</button>
              <button type="button" class="btn btn-default btn-xs kpi-drill-next shd-tech-inline-btn" ${!page.has_more ? 'disabled' : ''}>Sau →</button>
            </div>
          </div>
          ${rowsHtml}
        </div>
      `);
    }

    async function loadDrilldown() {
      const win = (dashData && dashData.window) || {};
      const selSnap = (dashData && dashData.selected_snapshot && dashData.selected_snapshot.snapshot) || '';
      try {
        const res = await frappe.call({
          method: 'smart_helpdesk.service_queries.get_kpi_drilldown',
          type: 'POST',
          args: {
            kpi_group: drillState.kpi_group,
            bucket: drillState.bucket,
            snapshot_id: selSnap || '',
            company: filters.company || win.company || '',
            customer: filters.customer !== '' ? filters.customer : (win.customer || ''),
            site: filters.site !== '' ? filters.site : (win.site || ''),
            period_start: filters.period_start || win.period_start_local || '',
            period_end: filters.period_end || win.period_end_local || '',
            as_of: filters.as_of || win.as_of_local || '',
            offset: drillState.offset,
            limit: drillState.limit
          }
        });
        drillData = res && res.message;
        renderDrilldownArea();
      } catch (err) {
        $wrapper.find('.kpi-drilldown-area').html(`<div class="shd-tech-card" style="background: #FEF2F2; color: #991B1B; font-size: 12px;">${frappe.utils.escape_html(extractServerError(err))}</div>`);
      }
    }

    async function loadDashboard() {
      if (isLoading) { reloadRequested = true; return; }
      isLoading = true;
      try {
        const res = await frappe.call({
          method: 'smart_helpdesk.service_queries.get_kpi_dashboard',
          type: 'POST',
          args: filters
        });
        dashData = (res && res.message && res.message.data) || {};
        populateFilterSelects(dashData.filter_options, dashData.window);
        renderMetaBanner();
        renderKpiCards();
        renderFinanceArea();
        renderRevisionsArea();
        await loadDrilldown();
      } catch (err) {
        $wrapper.find('.kpi-cards-area').html(`<div class="shd-tech-card" style="background: #FEF2F2; color: #991B1B; font-size: 12px;">${frappe.utils.escape_html(extractServerError(err))}</div>`);
      } finally {
        isLoading = false;
        if (reloadRequested) { reloadRequested = false; loadDashboard(); }
      }
    }

    $wrapper.on('change', '.kpi-filter-company, .kpi-filter-customer, .kpi-filter-site', function() {
      filters.snapshot_id = '';
      filters.company = $wrapper.find('.kpi-filter-company').val();
      filters.customer = $wrapper.find('.kpi-filter-customer').val();
      filters.site = $wrapper.find('.kpi-filter-site').val();
      loadDashboard();
    });

    $wrapper.on('change', '.kpi-select-snapshot', function() {
      const selection = $(this).val();
      if (selection === '__live') {
        const win = dashData?.window || {};
        filters.company = win.company || '';
        filters.customer = win.customer || '';
        filters.site = win.site || '';
        filters.period_start = win.period_start_local || '';
        filters.period_end = win.period_end_local || '';
      }
      filters.live_only = Number(selection === '__live');
      filters.snapshot_id = filters.live_only ? '' : selection;
      loadDashboard();
    });

    $wrapper.on('click', '.kpi-jump-snap', function(e) {
      e.preventDefault();
      filters.live_only = 0;
      filters.snapshot_id = $(this).attr('data-snap') || '';
      loadDashboard();
    });

    $wrapper.on('click', '.kpi-btn-refresh', () => {
      filters.period_start = $wrapper.find('.kpi-filter-start').val().trim();
      filters.period_end = $wrapper.find('.kpi-filter-end').val().trim();
      if (filters.period_start !== dashData?.window?.period_start_local ||
          filters.period_end !== dashData?.window?.period_end_local) filters.snapshot_id = '';
      loadDashboard();
    });

    $wrapper.on('click', '.kpi-btn-snapshot', async function() {
      if (isSubmitting) return;
      const win = (dashData && dashData.window) || {};
      const co = $wrapper.find('.kpi-filter-company').val() || win.company;
      const cu = $wrapper.find('.kpi-filter-customer').val() || null;
      const si = $wrapper.find('.kpi-filter-site').val() || null;
      const ps = ($wrapper.find('.kpi-filter-start').val() || win.period_start_local || '').trim();
      const pe = ($wrapper.find('.kpi-filter-end').val() || win.period_end_local || '').trim();
      if (!co || !ps || !pe) {
        frappe.msgprint('Vui lòng chọn công ty và nhập thời gian bắt đầu, kết thúc kỳ báo cáo.');
        return;
      }
      isSubmitting = true;
      const $btn = $(this);
      $btn.prop('disabled', true).text('Đang lập báo cáo...');
      try {
        const payload = {
          company: co,
          customer: cu,
          site: si,
          period_start: ps,
          period_end: pe,
          auto_revision: true
        };
        const res = await executeCommand('snapshot_kpis', payload, intent.key('snapshot_kpis', payload), 'Đang lập báo cáo KPI...');
        intent.clear();
        const created = res && res.message;
        frappe.show_alert({ message: `Đã tạo báo cáo ${created && created.name ? created.name : ''}`, indicator: 'green' });
        filters.snapshot_id = (created && created.name) || '';
        filters.live_only = 0;
        await loadDashboard();
        if (typeof refreshParent === 'function') refreshParent();
      } catch (err) {
        frappe.msgprint({ title: 'Không thể lập báo cáo', indicator: 'red', message: frappe.utils.escape_html(extractServerError(err)) });
      } finally {
        isSubmitting = false;
        $btn.prop('disabled', false).text('Tạo bản báo cáo mới');
      }
    });

    $wrapper.on('click', '.kpi-btn-drill', function() {
      drillState.kpi_group = $(this).attr('data-group');
      drillState.bucket = $(this).attr('data-bucket') || 'ALL';
      drillState.offset = 0;
      loadDrilldown();
    });
    $wrapper.on('click', '.kpi-drill-prev', () => { drillState.offset = Math.max(0, drillState.offset - drillState.limit); loadDrilldown(); });
    $wrapper.on('click', '.kpi-drill-next', () => { drillState.offset += drillState.limit; loadDrilldown(); });

    if (dialog) dialog.show();
    loadDashboard();
    return {
      refresh(snapshot) {
        if (snapshot) {
          filters.snapshot_id = snapshot;
          filters.live_only = 0;
        }
        return loadDashboard();
      }
    };
  }

  async function openNotificationsCenter(refreshParent) {
    ensureTechWorkspaceStyles();

    const RULE_LABELS = {
      SLA_RESPONSE: 'SLA Phản hồi',
      SLA_RESTORATION: 'SLA Khôi phục',
      SUPPLY_ETA: 'ETA Vật tư',
      PM_DUE: 'PM Định kỳ',
      FINDING_DUE: 'Bất thường quá hạn',
      AGREEMENT_EXPIRY: 'Hợp đồng sắp hết hiệu lực',
      SYSTEM: 'Hệ thống'
    };

    const LEVEL_BADGE = {
      OVERDUE: { label: 'Quá hạn', bg: '#FEE2E2', color: '#991B1B' },
      ETA_EXCEEDED: { label: 'Vượt ETA hẹn', bg: '#FEF3C7', color: '#92400E' },
      DUE_SOON: { label: 'Sắp đến hạn', bg: '#FEF3C7', color: '#B45309' },
      EXPIRING_SOON: { label: 'Sắp hết hiệu lực', bg: '#E0E7FF', color: '#3730A3' },
      ALERT: { label: 'Cảnh báo', bg: '#E2E8F0', color: '#334155' },
      INFO: { label: 'Thông tin', bg: '#E2E8F0', color: '#334155' }
    };

    let state = {
      filter_read: 'ALL',
      rule: '',
      search: '',
      offset: 0,
      limit: 10
    };
    let listData = null;
    let isLoading = false;
    let isMutating = false;

    const dialog = workspaceDialog({
      title: 'Cảnh báo & Thông báo',
      size: 'extra-large'
    });

    const $wrapper = $(`
      <div class="shd-tech-ws">
        <div class="shd-tech-card" style="background: #F8FAFC;">
          <div class="shd-tech-row-3" style="margin-top: 0;">
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Trạng thái đọc</label>
              <select class="form-control input-sm notif-filter-read">
                <option value="ALL">Tất cả thông báo</option>
                <option value="UNREAD">Chưa đọc</option>
                <option value="READ">Đã đọc</option>
              </select>
            </div>
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Loại cảnh báo</label>
              <select class="form-control input-sm notif-filter-rule">
                <option value="">Tất cả loại cảnh báo</option>
                <option value="SLA_RESPONSE">SLA Phản hồi</option>
                <option value="SLA_RESTORATION">SLA Khôi phục</option>
                <option value="SUPPLY_ETA">ETA Vật tư (IC-03)</option>
                <option value="PM_DUE">PM Định kỳ</option>
                <option value="FINDING_DUE">Bất thường quá hạn</option>
                <option value="AGREEMENT_EXPIRY">Hợp đồng sắp hết hiệu lực</option>
              </select>
            </div>
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Tìm theo mã / nội dung</label>
              <input type="text" class="form-control input-sm notif-filter-search" placeholder="Mã hồ sơ, từ khóa...">
            </div>
          </div>
          <div style="display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; align-items: center; justify-content: space-between;">
            <span class="notif-summary-note" style="font-size: 12px; color: #334155;">Đang tải...</span>
            <div style="display: flex; gap: 6px; flex-wrap: wrap;">
              <button type="button" class="btn btn-default btn-sm notif-btn-refresh shd-tech-inline-btn">Làm mới</button>
              <button type="button" class="btn btn-default btn-sm notif-btn-read-all shd-tech-inline-btn">Đánh dấu tất cả đã đọc</button>
              <button type="button" class="btn btn-primary btn-sm notif-btn-trigger shd-tech-inline-btn" style="display: none;">Chạy kiểm tra cảnh báo ngay</button>
            </div>
          </div>
        </div>

        <div class="notif-list-area"></div>
        <div class="notif-monitor-area"></div>
      </div>
    `);

    dialog.$body.html($wrapper);

    function renderLoading() {
      $wrapper.find('.notif-list-area').html(`
        <div class="shd-tech-card" style="text-align: center; padding: 20px; color: #475569; font-size: 12px;">
          Đang tải danh sách thông báo & kiểm tra quyền truy cập chứng từ nguồn...
        </div>
      `);
    }

    function renderError(msg) {
      $wrapper.find('.notif-list-area').html(`
        <div class="shd-tech-card" style="background: #FEF2F2; border-color: #FECACA; color: #991B1B; font-size: 12px;">
          <strong>Không tải được danh sách thông báo:</strong> ${frappe.utils.escape_html(msg)}
        </div>
      `);
    }

    function renderList() {
      const data = listData && listData.data;
      const page = (listData && listData.page) || {};
      if (!data) return;

      const items = data.items || [];
      const caps = data.capabilities || {};
      $wrapper.find('.notif-btn-trigger').toggle(Boolean(caps.can_trigger_alert_cycle));
      $wrapper.find('.notif-summary-note').html(
        `Chưa đọc: <strong>${data.unread_count || 0}</strong> · Khớp bộ lọc: <strong>${data.total_filtered || 0}</strong>`
      );

      if (!items.length) {
        $wrapper.find('.notif-list-area').html(`
          <div class="shd-tech-card" style="text-align: center; padding: 22px; color: #64748B; font-size: 12px;">
            Không có thông báo nào phù hợp bộ lọc hiện tại.
          </div>
        `);
      } else {
        const rowsHtml = items.map(item => {
          const badge = LEVEL_BADGE[item.level] || LEVEL_BADGE.ALERT;
          const ruleLabel = RULE_LABELS[item.rule] || item.rule;
          const unreadStyle = item.read
            ? 'background: #FFFFFF; border-color: #E2E8F0;'
            : 'background: #F8FAFC; border-left: 4px solid #1D4ED8; border-color: #BFDBFE;';
          const readBadge = item.read
            ? '<span class="badge" style="background: #F1F5F9; color: #475569;">Đã đọc</span>'
            : '<span class="badge" style="background: #DBEAFE; color: #1D4ED8;">Chưa đọc</span>';
          const openBtn = (item.accessible && item.source)
            ? `<a href="${deskRouteUrl(item.source.doctype, item.source.name)}" class="btn btn-xs btn-default shd-tech-inline-btn notif-open-doc" data-doctype="${frappe.utils.escape_html(item.source.doctype)}" data-name="${frappe.utils.escape_html(item.source.name)}">Mở ${frappe.utils.escape_html(item.source.name)}</a>`
            : `<span class="badge" style="background: #F1F5F9; color: #64748B;">Không thể mở (ngoài scope hiện tại)</span>`;
          const markBtn = !item.read
            ? `<button type="button" class="btn btn-xs btn-default shd-tech-inline-btn notif-btn-read-one" data-id="${frappe.utils.escape_html(item.notification_id)}">Đánh dấu đã đọc</button>`
            : '';

          return `
            <div class="shd-tech-card" style="${unreadStyle} margin-bottom: 8px;">
              <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; flex-wrap: wrap;">
                <div style="min-width: 0; flex: 1 1 240px;">
                  <div style="display: flex; flex-wrap: wrap; gap: 4px; align-items: center; margin-bottom: 4px;">
                    ${readBadge}
                    <span class="badge" style="background: ${badge.bg}; color: ${badge.color};">${frappe.utils.escape_html(badge.label)}</span>
                    <span class="badge" style="background: #E2E8F0; color: #0F172A;">${frappe.utils.escape_html(ruleLabel)}</span>
                    ${item.bucket ? `<span style="font-size: 10px; color: #64748B; font-family: 'JetBrains Mono', monospace;">${frappe.utils.escape_html(item.bucket)}</span>` : ''}
                  </div>
                  <div style="font-weight: 700; font-size: 13px; color: #0F172A; word-break: break-word;">${frappe.utils.escape_html(item.title || '')}</div>
                  <div style="font-size: 12px; color: #334155; margin-top: 3px; word-break: break-word;">${frappe.utils.escape_html(item.description || '')}</div>
                  <div style="font-size: 11px; color: #64748B; margin-top: 4px;">
                    Gửi lúc: <strong>${frappe.utils.escape_html(item.created_at || '-')}</strong>
                    ${item.due_at ? ` · Hạn gốc: <strong>${frappe.utils.escape_html(item.due_at)}</strong>` : ''}
                    ${item.customer ? ` · Khách: <strong>${frappe.utils.escape_html(item.customer)}</strong>` : ''}
                  </div>
                </div>
                <div style="display: flex; gap: 6px; flex-wrap: wrap; align-items: center; flex-shrink: 0;">
                  ${openBtn}
                  ${markBtn}
                </div>
              </div>
            </div>
          `;
        }).join('');

        $wrapper.find('.notif-list-area').html(`
          ${rowsHtml}
          <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 8px;">
            <span style="font-size: 11px; color: #64748B;">Đang hiển thị ${page.offset + 1}–${page.offset + items.length} / ${data.total_filtered || items.length}</span>
            <div style="display: flex; gap: 6px;">
              <button type="button" class="btn btn-xs btn-default notif-btn-prev" ${page.offset > 0 ? '' : 'disabled'}>← Trước</button>
              <button type="button" class="btn btn-xs btn-default notif-btn-next" ${page.has_more ? '' : 'disabled'}>Sau →</button>
            </div>
          </div>
        `);
      }

      const mon = data.monitor;
      if (!mon) {
        $wrapper.find('.notif-monitor-area').empty();
        return;
      }
      const runs = mon.recent_runs || [];
      const runsHtml = !data.capabilities?.can_view_alert_run_history
        ? ''
        : runs.length
        ? runs.map(r => `
            <div style="padding: 6px 8px; border: 1px solid #E2E8F0; border-radius: 6px; margin-bottom: 4px; font-size: 11px; background: #FFFFFF;">
              <strong>Run ${frappe.utils.escape_html(r.run_id)}</strong>
              · <span class="badge" style="background: ${r.status === 'SUCCESS' ? '#DCFCE7' : '#FEF3C7'}; color: ${r.status === 'SUCCESS' ? '#166534' : '#92400E'};">${frappe.utils.escape_html(statusLabel(r.status))}</span>
              · User: <code>${frappe.utils.escape_html(r.service_user || '-')}</code>
              · Sent: <strong>${r.sent || 0}</strong>, Dedup: <strong>${r.deduplicated || 0}</strong>, Skipped(scope/stale): <strong>${(r.skipped_scope || 0) + (r.skipped_stale || 0)}</strong>, Lỗi: <strong>${r.errors_count || 0}</strong>
              · C03 ETA: <code>${frappe.utils.escape_html(r.c03_eta_status || 'PENDING_INTEGRATION')}</code>
            </div>
          `).join('')
        : '<div style="font-size: 11px; color: #64748B;">Chưa có lịch sử lượt chạy job cảnh báo trong phiên này.</div>';

      $wrapper.find('.notif-monitor-area').html(`
        <details class="shd-tech-card shd-technical" style="background: #F8FAFC; margin-top: 10px;">
          <summary>Cấu hình vận hành cảnh báo</summary>
          <div style="font-size: 11px; color: #475569; margin-bottom: 6px;">
            Service Identity (<code>shd_notification_user</code>): <strong>${mon.service_user_configured ? 'Đã cấu hình' : 'Chưa cấu hình (chờ A06)'}</strong>
            · Nguồn ngưỡng: <code>${frappe.utils.escape_html(mon.config_source || 'fallback_pending_a01_d04')}</code>
          </div>
          ${runsHtml}
        </details>
      `);
    }

    async function loadNotifications() {
      if (isLoading) return;
      isLoading = true;
      renderLoading();
      try {
        const res = await frappe.call({
          method: 'smart_helpdesk.service_queries.get_user_notifications',
          type: 'POST',
          args: state
        });
        listData = (res && res.message) || null;
        renderList();
      } catch (err) {
        renderError(extractServerError(err));
      } finally {
        isLoading = false;
      }
    }

    $wrapper.on('change', '.notif-filter-read, .notif-filter-rule', () => {
      state.filter_read = $wrapper.find('.notif-filter-read').val() || 'ALL';
      state.rule = $wrapper.find('.notif-filter-rule').val() || '';
      state.offset = 0;
      loadNotifications();
    });
    $wrapper.on('input', '.notif-filter-search', () => {
      state.search = ($wrapper.find('.notif-filter-search').val() || '').trim();
      state.offset = 0;
      loadNotifications();
    });
    $wrapper.on('click', '.notif-btn-refresh', () => loadNotifications());
    $wrapper.on('click', '.notif-btn-prev', () => {
      state.offset = Math.max(0, state.offset - state.limit);
      loadNotifications();
    });
    $wrapper.on('click', '.notif-btn-next', () => {
      state.offset += state.limit;
      loadNotifications();
    });

    $wrapper.on('click', '.notif-btn-read-one', async function() {
      if (isMutating) return;
      const nid = $(this).attr('data-id');
      if (!nid) return;
      isMutating = true;
      try {
        const marked = await frappe.call({
          method: 'smart_helpdesk.service_queries.mark_user_notification_read',
          type: 'POST',
          args: { notification_id: nid }
        });
        if (Number.isFinite(marked.message?.data?.unread_count)) updateNotificationBadge(marked.message.data.unread_count);
        await loadNotifications();
        if (typeof refreshParent === 'function') refreshParent();
      } catch (err) {
        frappe.msgprint(extractServerError(err));
      } finally {
        isMutating = false;
      }
    });

    $wrapper.on('click', '.notif-btn-read-all', async function() {
      if (isMutating) return;
      isMutating = true;
      try {
        const marked = await frappe.call({
          method: 'smart_helpdesk.service_queries.mark_user_notification_read',
          type: 'POST',
          args: { mark_all: 1 }
        });
        if (Number.isFinite(marked.message?.data?.unread_count)) updateNotificationBadge(marked.message.data.unread_count);
        await loadNotifications();
        if (typeof refreshParent === 'function') refreshParent();
      } catch (err) {
        frappe.msgprint(extractServerError(err));
      } finally {
        isMutating = false;
      }
    });

    $wrapper.on('click', '.notif-btn-trigger', async function() {
      if (isMutating) return;
      isMutating = true;
      try {
        const res = await frappe.call({
          method: 'smart_helpdesk.service_queries.run_alert_monitor',
          type: 'POST',
          args: { run_now: 1 }
        });
        const rr = res && res.message && res.message.data && res.message.data.run_result;
        if (rr && rr.enabled) {
          frappe.show_alert({ message: `Đã chạy kiểm tra cảnh báo: gửi mới ${rr.sent}, bỏ qua trùng ${rr.deduplicated}`, indicator: 'green' });
        } else {
          frappe.show_alert({ message: 'Chưa cấu hình shd_notification_user (chờ A06)', indicator: 'orange' });
        }
        await loadNotifications();
      } catch (err) {
        frappe.msgprint(extractServerError(err));
      } finally {
        isMutating = false;
      }
    });

    $wrapper.on('click', '.notif-open-doc', function(e) {
      e.preventDefault();
      const dt = $(this).attr('data-doctype');
      const dn = $(this).attr('data-name');
      leaveWorkspace(dialog);
      if (dt && dn) {
        frappe.set_route('Form', dt, dn);
      }
    });

    dialog.show();
    loadNotifications();
  }

  window.shd_operations = {
    openCommand,
    openIntake,
    statusLabel,
    listWorkspaceRecords,
    openMaster,
    openSlaQueue,
    openDispatchSchedule,
    routeToDispatch,
    openTechnicianWorkspace,
    openEquipmentProfile,
    openPmWorkspace,
    openKpiDashboard,
    openNotificationsCenter
  };

  for (const doctype of ['Stock Reconciliation','Purchase Receipt','Sales Invoice']) {
    frappe.ui.form.on(doctype, {refresh(frm) {
      if (!frm.is_new() && (frm.doc.custom_shd_work_order || frm.doc.custom_shd_demand)) {
        frm.add_custom_button('Thao tác dịch vụ', () => openCommand(frm.doc));
      }
    }});
  }

  const names = ['Site','Access Grant','Contact Authority','Equipment','Agreement','Entitlement','Request','Incident','Work Source',
    'Work Order','Technician','Visit','Time Log','Acceptance','Wait Interval','PM Plan','PM Occurrence','Finding','Reservation',
    'Material Use','Compatibility','Demand','Estimate','Charge','Knowledge','KPI Snapshot','Event','Command',
    'Material Plan Line','Material Return','Stock Review','Supply Allocation','Demand Supply'];

  const recordTitles = {
    Site:'Địa điểm', Equipment:'Thiết bị', Agreement:'Hợp đồng', Request:'Yêu cầu dịch vụ', Incident:'Sự cố',
    'Work Order':'Gói công việc', Visit:'Lượt tác nghiệp', 'Time Log':'Giờ công', 'PM Plan':'Kế hoạch bảo trì',
    'PM Occurrence':'Kỳ bảo trì', Finding:'Bất thường', 'KPI Snapshot':'Báo cáo theo kỳ',
    'Access Grant':'Phạm vi quyền', 'Contact Authority':'Thẩm quyền liên hệ', Technician:'Kỹ thuật viên',
    Reservation:'Giữ chỗ vật tư', 'Material Use':'Xuất dùng vật tư', Demand:'Nhu cầu vật tư',
    Estimate:'Dự toán', Charge:'Khoản phí', Knowledge:'Tri thức', Event:'Sự kiện', Command:'Lịch sử thao tác'
  };
  function workspaceActions(doctype, doc, refresh, listView) {
    const actions = [{label:'Thao tác nghiệp vụ', run:() => openCommand(doc, refresh)}];
    const add = (types, label, run) => { if (types.includes(doctype)) actions.push({label, run}); };
    if (listView) actions.push({label:'Tạo hồ sơ', run:() => openMaster(refresh)});
    add(['SHD Request'], 'Hàng đợi SLA/ETA', () => frappe.set_route('shd-intake'));
    add(['SHD Incident'], 'Hàng đợi SLA/ETA', () => openSlaQueue(refresh));
    add(['SHD Work Order','SHD Technician', ...(listView ? ['SHD Request'] : [])], 'Lịch điều phối', () => routeToDispatch(doctype === 'SHD Work Order' ? doc.name : null));
    add(['SHD Work Order','SHD Visit','SHD Time Log'], 'Tác nghiệp KTV', () => openTechnicianWorkspace(refresh, doctype === 'SHD Work Order' ? doc.name : doc.work_order || null));
    add(['SHD Equipment','SHD PM Plan','SHD PM Occurrence','SHD Finding','SHD Incident', ...(!listView ? ['SHD Work Order'] : [])], 'Hồ sơ thiết bị', () => routeToMaintenance({equipment: (doctype === 'SHD Equipment' ? doc.name : doc.equipment) || ''}));
    add(['SHD PM Occurrence','SHD PM Plan','SHD Finding','SHD Equipment', ...(!listView ? ['SHD Work Order'] : [])], 'Bảo trì & Bất thường', () => routeToMaintenance({section: 'pm', occurrence: (doctype === 'SHD PM Occurrence' ? doc.name : doc.pm_occurrence) || '', equipment: (doctype === 'SHD Equipment' ? doc.name : doc.equipment) || ''}));
    add(['SHD KPI Snapshot','SHD Request','SHD PM Occurrence','SHD Charge', ...(!listView ? ['SHD Work Order'] : [])], 'Báo cáo KPI', () => routeToKpi(doctype === 'SHD KPI Snapshot' ? doc.name : null));
    add(['SHD Request','SHD Work Order','SHD PM Occurrence','SHD Finding','SHD Agreement','SHD Demand'], 'Cảnh báo & Thông báo', () => openNotificationsCenter(refresh));
    if (!listView) add(['SHD Work Order'], 'Tổng quan ca',
      () => location.assign('/desk/shd-case?work_order_id=' + encodeURIComponent(doc.name)));
    return actions;
  }
  function primaryWorkspace(doctype, actions) {
    const roles = frappe.user_roles || [];
    const canDispatch = frappe.session.user === 'Administrator' ||
      roles.some(role => ['AIS Dispatcher', 'AIS Service Manager'].includes(role));
    const technicianView = roles.includes('AIS Field Technician') && !canDispatch;
    const preferred = {
      'SHD Request':'Hàng đợi SLA/ETA', 'SHD Incident':'Hàng đợi SLA/ETA',
      'SHD Work Order':technicianView ? 'Tác nghiệp KTV' : 'Lịch điều phối',
      'SHD Visit':'Tác nghiệp KTV', 'SHD Time Log':'Tác nghiệp KTV', 'SHD Technician':'Lịch điều phối',
      'SHD Equipment':'Hồ sơ thiết bị', 'SHD PM Plan':'Bảo trì & Bất thường',
      'SHD PM Occurrence':'Bảo trì & Bất thường', 'SHD Finding':'Bảo trì & Bất thường',
      'SHD KPI Snapshot':'Báo cáo KPI', 'SHD Charge':'Báo cáo KPI'
    }[doctype];
    return actions.find(action => action.label === preferred) || actions[0];
  }
  function prepareRecordForm(frm) {
    ensureWorkspaceStyles();
    $(frm.page.wrapper).addClass('shd-record-page');
    for (const [name, field] of Object.entries(frm.fields_dict)) {
      if (fieldLabels[name] && field.df.label) frm.set_df_property(name, 'label', fieldLabels[name]);
    }
    for (const name of ['status','priority','service_type']) {
      const field = frm.get_field(name);
      if (!field) continue;
      field.df.formatter = value => frappe.utils.escape_html(statusLabel(value));
      field.refresh();
    }
    const technical = Object.entries(frm.fields_dict).filter(([name, field]) =>
      ['revision','projection_events','generation_version','formula_version','watermark'].includes(name)
      || field.df.fieldtype === 'JSON' || (field.df.fieldtype === 'Code' && field.df.options === 'JSON')
    ).map(([name]) => name);
    frm.toggle_display(technical, Boolean(frm.shdShowTechnical));
    if (technical.length) frm.page.add_menu_item('Hiện / ẩn chi tiết kỹ thuật', () => {
      frm.shdShowTechnical = !frm.shdShowTechnical;
      frm.toggle_display(technical, frm.shdShowTechnical);
    });
    frm.page.main.find('.shd-record-summary').remove();
    const title = frm.doc.subject || frm.doc.title || frm.doc.equipment_code || frm.doc.scope || recordTitles[frm.doctype.slice(4)] || frm.doctype;
    $('<div class="shd-record-summary"></div>').append($('<strong></strong>').text(title))
      .append($('<span></span>').text(`${statusLabel(frm.doc.status)} · Hồ sơ chỉ xem. Chọn chức năng phía trên để thực hiện bước tiếp theo.`))
      .prependTo(frm.page.main);
  }
  for (const shortName of names) {
    const doctype = 'SHD ' + shortName;
    frappe.ui.form.on(doctype, {
      refresh(frm) {
        frm.disable_save();
        if (frm.is_new()) {
          frappe.set_route('List', doctype);
          return;
        }
        prepareRecordForm(frm);
        const actions = workspaceActions(doctype, frm.doc, undefined, false);
        actions.forEach(action => frm.add_custom_button(action.label, action.run, 'Chức năng'));
        const primary = primaryWorkspace(doctype, actions);
        frm.page.set_primary_action(primary.label, primary.run);
      }
    });
    frappe.listview_settings[doctype] = {
      onload(list) {
        ensureWorkspaceStyles();
        $(list.page.wrapper).addClass('shd-record-page');
        const current = {doctype};
        const actions = workspaceActions(doctype, current, () => list.refresh(), true);
        const primary = primaryWorkspace(doctype, actions);
        list.set_primary_action = () => list.page.set_primary_action(primary.label, primary.run);
        list.make_new_doc = () => openCommand(current, () => list.refresh());
        list.set_primary_action();
        actions.forEach(action => list.page.add_inner_button(action.label, action.run, 'Chức năng'));
      }
    };
  }

  frappe.listview_settings['Notification Log'] = frappe.listview_settings['Notification Log'] || {};
  const _origNotifOnload = frappe.listview_settings['Notification Log'].onload;
  frappe.listview_settings['Notification Log'].onload = function(list) {
    if (typeof _origNotifOnload === 'function') {
      _origNotifOnload(list);
    }
    list.page.add_inner_button('Trung tâm Cảnh báo SHD', () => openNotificationsCenter(() => list.refresh()));
  };

  // Enhanced SLA indicators for SHD Request list view
  frappe.listview_settings['SHD Request'].add_fields = [
    'incident', 'customer', 'site', 'equipment', 'priority', 'service_owner',
    'response_due', 'restoration_due', 'acknowledged_at', 'restored_at', 'status'
  ];
  frappe.listview_settings['SHD Request'].get_indicator = function(doc) {
    if (doc.status === 'Closed' || doc.status === 'Cancelled' || doc.status === 'Rejected') {
      return [statusLabel(doc.status), 'gray', `status,=,${doc.status}`];
    }
    if (doc.restored_at) return [statusLabel(doc.status), 'green', `status,=,${doc.status}`];
    const now = new Date();
    const respDue = doc.response_due ? new Date(doc.response_due) : null;
    const restDue = doc.restoration_due ? new Date(doc.restoration_due) : null;
    if (!doc.acknowledged_at && respDue && now > respDue) {
      return ['Quá hạn phản hồi', 'red', ''];
    }
    if (!doc.restored_at && restDue && now > restDue) {
      return ['Quá hạn khôi phục', 'red', ''];
    }
    const rawThreshold = (frappe.boot && frappe.boot.shd_due_soon_minutes) || 60;
    const respMin = typeof rawThreshold === 'object' ? (rawThreshold.RESPONSE || rawThreshold.default || 60) : Number(rawThreshold);
    const restMin = typeof rawThreshold === 'object' ? (rawThreshold.RESTORATION || rawThreshold.default || 60) : Number(rawThreshold);
    if ((!doc.acknowledged_at && respDue && (respDue - now) <= respMin * 60 * 1000) ||
        (!doc.restored_at && restDue && (restDue - now) <= restMin * 60 * 1000)) {
      return ['Sắp đến hạn', 'orange', ''];
    }
    if ((!doc.acknowledged_at && !respDue) || (!doc.restored_at && !restDue)) {
      return ['Chưa có hạn xử lý', 'gray', ''];
    }
    if (doc.status === 'Waiting') {
      return ['Đang chờ', 'orange', 'status,=,Waiting'];
    }
    return ['Đang trong hạn', 'green', ''];
  };
})();
