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
    reconciliation:'Phiếu kiểm kê', evidence_refs:'Tệp bằng chứng riêng tư', supply:'Nguồn mua bổ sung',
    purchase_order:'Đơn mua cần nhận', purchase_receipt:'Phiếu nhận hàng nguồn',
    requirements: 'Vật tư cần chuẩn bị', invoice: 'Hóa đơn dịch vụ', selling_price_list: 'Bảng giá bán', auto_revision: 'Tự nối với bản báo cáo trước',
    work_order_id: 'Gói công việc', request: 'Yêu cầu', response: 'Nội dung phản hồi', origin_kind: 'Loại nguồn việc', origin: 'Nguồn việc',
    scope_text: 'Phạm vi công việc', required_for_restoration: 'Bắt buộc để khôi phục', package_key: 'Mã gói việc',
    company: 'Công ty', customer: 'Khách hàng', site: 'Địa điểm', equipment: 'Thiết bị', subject: 'Nội dung yêu cầu',
    reported_at: 'Thời điểm khách báo', received_at: 'Thời điểm AIS nhận', occurred_at: 'Thời điểm thực tế',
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
    first_due:'Ngày bảo trì đầu tiên', criticality:'Mức quan trọng', configuration:'Cấu hình thiết bị',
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
    evidence_refs: [{fieldname:'file',fieldtype:'Link',options:'File',label:'Tệp bằng chứng riêng tư',reqd:1,in_list_view:1}],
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
      {fieldname:'result',fieldtype:'Select',options:'\nPassed\nAbnormal\nNot applicable\nNot performed',label:'Kết quả',reqd:1,in_list_view:1},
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
    Released: 'Đã giải phóng', Transferred: 'Đã bàn giao', 'Partially consumed': 'Đã dùng một phần', Returned: 'Đã trả',
    Draft: 'Bản nháp', Provisional: 'Báo cáo tạm', Held: 'Đang giữ chỗ', Consumed: 'Đã xuất dùng',
    Passed: 'Đạt', Abnormal: 'Bất thường', 'Not applicable': 'Không áp dụng', 'Not performed': 'Chưa thực hiện',
    Urgent: 'Khẩn cấp', High: 'Cao', Medium: 'Trung bình', Low: 'Thấp', Critical:'Rất quan trọng',
    Repair:'Sửa chữa', Consultation:'Tư vấn', PM:'Bảo trì định kỳ',
    INCIDENT:'Sự cố', SERVICE_REQUEST:'Yêu cầu dịch vụ', PM_OCCURRENCE:'Kỳ bảo trì',
    Callback:'Tái phát', Related:'Có liên quan', New:'Sự cố mới', Monitor:'Theo dõi', 'No fault':'Không phát hiện lỗi',
    Labor:'Lao động', Travel:'Di chuyển', Waiting:'Chờ', Material:'Vật tư', Time:'Giờ công',
    Warranty:'Bảo hành', Billable:'Tính phí', Goodwill:'Hỗ trợ miễn phí'
  };
  const statusLabel = value => statusLabels[value] || value || '';
  const workScope = wo => wo.origin_kind === 'PM_OCCURRENCE' && /^PM checklist \S+$/.test(wo.scope || '')
    ? 'Kiểm tra và bảo trì theo phiếu công việc' : (wo.scope || '');
  let commandsInFlight = 0;

  function createPresentation() {
    let records = {}, people = {};
    const esc = value => frappe.utils.escape_html(String(value ?? ''));
    const types = {request:'SHD Request', incident:'SHD Incident', work_order:'SHD Work Order',
      equipment:'SHD Equipment', site:'SHD Site', plan:'SHD PM Plan', occurrence:'SHD PM Occurrence',
      finding:'SHD Finding', visit:'SHD Visit', agreement:'SHD Agreement', snapshot:'SHD KPI Snapshot'};
    const refs = data => {
      const found = new Map();
      function walk(value) {
        if (!value || typeof value !== 'object') return;
        if (value.doctype && value.name) found.set(`${value.doctype}:${value.name}`, {doctype:value.doctype,name:value.name});
        for (const [key, child] of Object.entries(value)) {
          if (types[key] && typeof child === 'string' && child) found.set(`${types[key]}:${child}`, {doctype:types[key],name:child});
          else if (child && typeof child === 'object') walk(child);
        }
      }
      walk(data); return [...found.values()];
    };
    const title = (type, id, fallback = 'Hồ sơ nguồn') => records[`${type}:${id}`]?.title || fallback;
    function time(value, dateOnly = false) {
      if (!value) return '—';
      const raw = String(value), match = raw.match(/^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2}))?/);
      if (!match) return raw;
      if (/[Zz]$|[+-]\d\d:\d\d$/.test(raw)) {
        const at = new Date(raw);
        if (Number.isFinite(at.getTime())) return new Intl.DateTimeFormat('vi-VN', {
          timeZone:frappe.boot?.time_zone?.system || 'Asia/Ho_Chi_Minh', day:'2-digit',month:'2-digit',year:'numeric',
          ...(!dateOnly ? {hour:'2-digit',minute:'2-digit',hourCycle:'h23'} : {})}).format(at);
      }
      return `${match[3]}/${match[2]}/${match[1]}${!dateOnly && match[4] ? ' ' + match[4] + ':' + match[5] : ''}`;
    }
    return {
      title, time, refs,
      person: id => people[id] || (id === 'Administrator' ? 'Quản trị viên' : id || 'Chưa phân công'),
      context: (type, id) => records[`${type}:${id}`]?.context || '',
      async load(data) {
        records = {}; people = {};
        const all = refs(data);
        for (let i=0; i<all.length; i+=150) {
          try {
            const {message} = await frappe.call({method:'smart_helpdesk.presentation.labels',type:'POST',args:{records:all.slice(i,i+150)},silent:true});
            Object.assign(records, message?.records || {}); Object.assign(people, message?.people || {});
          } catch { /* Original source links stay available when labels cannot be read. */ }
        }
      },
      source(type, id, extra = '') {
        return `<details class="shd-source" data-shd-source><summary>Thông tin nguồn</summary><a href="${deskRouteUrl(type,id)}">Mở hồ sơ gốc</a><code>${esc(id)}</code>${extra}<button type="button" class="btn btn-default btn-xs shd-copy-id" data-copy="${esc(id)}">Sao chép mã</button></details>`;
      }
    };
  }
  const ui = createPresentation();
  function readableLink(control) {
    const supported = ['SHD Site','SHD Equipment','SHD Request','SHD Incident','SHD Work Order',
      'SHD PM Plan','SHD PM Occurrence','SHD Finding','SHD Visit','SHD Agreement','SHD KPI Snapshot','SHD Event','SHD Wait Interval'];
    if (!control || control.df.fieldtype !== 'Link') return;
    // Hidden/read-only contextual links have no editable input. Their IDs remain
    // in the form model; the context header already supplies a readable title.
    if (!control.$input?.length || !control.awesomplete) return;
    if (control.df.options === 'User') {
      // Keep Frappe's authorized User search/validation; only enable its native title display.
      control.is_title_link = () => true;
      if (control.value) control.set_link_title(control.value);
      return;
    }
    if (!supported.includes(control.df.options)) return;
    const originalQuery = control.get_query;
    control.get_query = () => ({query:'smart_helpdesk.presentation.record_query',
      filters:typeof originalQuery === 'function' ? originalQuery()?.filters || {} : {}});
    control.is_title_link = () => true;
    control.set_link_title = async function(value) {
      const current = value, view = createPresentation();
      await view.load([{doctype:this.df.options,name:value}]);
      if (this.value !== current && this.get_input_value() !== current) return;
      this.title_value_map ||= {};
      this.translate_and_set_input_value(view.title(this.df.options,value,'Hồ sơ nguồn · '+value),value);
    };
    let sequence = 0;
    control.on_input = async function(event) {
      const ticket = ++sequence, args = this.get_search_args(event?.target.value ?? this.$input.val());
      try {
        const {message} = await frappe.call({method:'smart_helpdesk.presentation.search',type:'POST',
          args:{doctype:this.df.options,txt:args.txt,filters:args.filters || {}},silent:true});
        if (ticket !== sequence || !this.$input.is(':focus')) return;
        for (const row of message || []) frappe.utils.add_link_title(this.df.options,row.value,row.label);
        this.awesomplete.list = message || [];
      } catch { this.awesomplete.list = []; this.set_description('Chưa tải được lựa chọn. Nhập lại để thử.'); }
    };
    // Link binds a debounced copy during construction; replace only this control's
    // input search binding. Native change/validation and selection handlers stay intact.
    control.$input.off('input',control._debounced_input_handler).off('input.shd-readable')
      .on('input.shd-readable',frappe.utils.debounce(event=>control.on_input(event),200));
    if (control.value) control.set_link_title(control.value);
  }
  function readableDialog(dialog) {
    Object.values(dialog.fields_dict).forEach(readableLink);
    dialog.$wrapper.addClass('shd-readable-dialog');
  }
  function foldDetails(nodes, label, className = 'shd-form-details') {
    if (!nodes.length) return $();
    const details=$('<details></details>').addClass(className);
    $('<summary></summary>').text(label).appendTo(details);
    details.insertBefore(nodes.first()).append(nodes);
    return details;
  }
  function sectionTabs(host, entries, initial, onChange) {
    const nav = $('<div class="shd-subnav" role="tablist"></div>');
    const active = entries.some(e=>e.key===initial) ? initial : entries[0]?.key;
    function select(key) {
      for (const entry of entries) {
        entry.nodes.prop('hidden',entry.key !== key);
        nav.find(`[data-panel-key="${entry.key}"]`).attr('aria-selected',String(entry.key===key)).attr('tabindex',entry.key===key ? '0' : '-1');
      }
      onChange?.(key);
    }
    for (const entry of entries) $('<button type="button" role="tab"></button>')
      .attr('data-panel-key',entry.key).text(entry.label).on('click',()=>select(entry.key)).appendTo(nav);
    nav.on('keydown','button',event=>{
      if (!['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return;
      event.preventDefault();
      const buttons=nav.find('button'),at=buttons.index(event.currentTarget);
      const next=event.key==='Home'?0:event.key==='End'?buttons.length-1:(at+(event.key==='ArrowRight'?1:-1)+buttons.length)%buttons.length;
      buttons.eq(next).trigger('click').trigger('focus');
    });
    nav.prependTo(host); select(active); return nav;
  }
  function draftGuard(root, selector) {
    const state={dirty:false,clear(){this.dirty=false;},run(action,cancel){
      if(!this.dirty)return action();
      return frappe.confirm('Có nội dung chưa lưu. Bỏ nội dung này để tải công việc khác?',()=>{this.clear();action();},cancel);
    }};
    root.on('input change',selector,event=>{if(event.originalEvent)state.dirty=true;});
    return state;
  }
  function singleCanvas(root,{queue,detail,openOn,initial=false,listTools,guard}) {
    const list=root.find(queue), pane=root.find(detail);
    const back=$('<button type="button" class="btn btn-default shd-back-list">← Danh sách</button>').prependTo(root);
    let isOpen=Boolean(initial), lastFocus;
    function show(open){
      isOpen=open;root.toggleClass('shd-detail-open',open).addClass('shd-single-canvas');
      list.prop('hidden',open);pane.prop('hidden',!open);back.prop('hidden',!open);
      if(listTools)root.find(listTools).prop('hidden',open);
    }
    back.on('click',()=>{
      const leave=()=>{show(false);if(lastFocus?.isConnected)lastFocus.focus({preventScroll:true});};
      if(guard)guard(leave);else leave();
    });
    root.on('click',openOn,event=>{
      // Original row handler validates/discards drafts before replacing the selected record.
      if(root.data('shd-block-open'))return;
      lastFocus=event.currentTarget;show(true);
    });
    show(isOpen);
    return {open:()=>show(true),close:()=>show(false),refresh:()=>show(isOpen)};
  }
  frappe.require('/assets/smart_helpdesk/css/operations_ui.css');
  $(document).on('click', '.shd-copy-id', event => {
    frappe.utils.copy_to_clipboard(event.currentTarget.dataset.copy);
    frappe.show_alert({message:'Đã sao chép mã nguồn',indicator:'green'});
  });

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
    readableDialog(dialog);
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


  // C operations share the existing command boundary; these profiles only organize its fields.
  const operationDomains = {
    materials: {label:'Kho và vật tư', note:'Chọn thao tác phù hợp với vật tư và kho đang phụ trách. Giải phóng giữ chỗ không làm chuyển hàng giữa các kho.', commands:['declare_materials','available_stock','reserve','release_reservation','transfer_reserved','consume','return_unused_material','create_stock_count','prepare_stock_review','review_stock_reconciliation','revise_stock_review']},
    purchasing: {label:'Mua hàng và cung ứng', note:'Nhận hàng, đáp ứng nhu cầu và kết thúc nguồn mua là các bước riêng. Đối chiếu hàng tốt, hàng lỗi và đơn mua trước khi ghi nhận.', commands:['create_demand','requisition','prepare_purchase_order','approve_purchase_order','receive_purchase','allocate_demand_supply','update_demand_eta','prepare_supplementary_purchase','approve_supplementary_purchase','close_remaining_demand','return_rejected_purchase','refresh_purchase_decision','close_purchase_supply']},
    knowledge:{label:'Tri thức kỹ thuật',note:'Tác giả soạn bản nháp có nguồn; reviewer khác tác giả công bố hoặc thu hồi. Chỉ dùng tài liệu đúng model, phạm vi và hiệu lực.',commands:['activate','search_knowledge','revoke']},
    finance: {label:'Kế toán và công nợ', note:'Đối chiếu nguồn phí và nội dung đã duyệt trước khi lập hóa đơn. Hóa đơn nháp chưa phải doanh thu đã ghi sổ.', commands:['propose_estimate','decide_estimate','reconcile_charge','prepare_invoice','abandon_draft_invoice','cancel_service_invoice']}
  };
  const operationNotes = {
    declare_materials:'Lập danh sách vật tư cần chuẩn bị cho công việc. Khai kế hoạch chưa làm thay đổi tồn kho.',
    available_stock:'Xem tồn thực và lượng đang giữ trước khi quyết định cấp vật tư.',
    reserve:'Giữ một phần lượng khả dụng cho công việc. Hàng vẫn nằm ở kho đang chọn.',
    release_reservation:'Bỏ cam kết giữ hàng để lượng đó có thể cấp cho công việc khác. Thao tác này không chuyển hàng vật lý.',
    transfer_reserved:'Bàn giao hàng đang giữ sang kho nhận, ví dụ từ kho tổng sang kho xe. Kiểm tra đúng kho và lượng bàn giao.',
    consume:'Ghi lượng đã thực sự sử dụng trong lượt tác nghiệp. Kiểm tra phiếu giữ chỗ và lượt thực hiện tương ứng.',
    return_unused_material:'Chuyển phần chưa sử dụng về kho nhận. Giữ lại căn cứ vì sao trả và nguồn công việc.',
    create_stock_count:'Lập phiếu kiểm kê nháp từ lượng đếm thực tế. Tồn kho chỉ điều chỉnh sau bước duyệt và ghi sổ hợp lệ.',
    prepare_stock_review:'Gửi đúng phiếu kiểm kê cùng lý do và bằng chứng để quản lý khác người lập xem xét.',
    review_stock_reconciliation:'Đối chiếu lượng đếm và lượng đang giữ trước khi duyệt nội dung kiểm kê.',
    revise_stock_review:'Ghi số đếm lại theo từng dòng nguồn. Nội dung thay đổi cần được kiểm tra lại.',
    create_demand:'Ghi nhận nhu cầu vật tư của công việc. Có nhu cầu chưa có nghĩa đã đặt mua.',
    requisition:'Chuẩn bị đề nghị mua từ nhu cầu đã chọn; đối chiếu lượng còn thiếu trước khi thực hiện.',
    prepare_purchase_order:'Chuẩn bị đơn mua với nhà cung cấp, đơn giá và ngày giao. Đơn cần được người có quyền duyệt đúng nội dung.',
    approve_purchase_order:'Duyệt đúng phiên bản và nội dung đơn mua đang xem; người lập không tự duyệt đơn của mình.',
    receive_purchase:'Tách hàng đạt và không đạt. Hàng lỗi phải vào kho cách ly; tổng nhận không đồng nghĩa nhu cầu đã đủ hàng dùng được.',
    allocate_demand_supply:'Gắn nguồn dùng được cho nhu cầu cụ thể. Không dùng cùng một lượng hàng để đáp ứng hai lần.',
    update_demand_eta:'Cập nhật ngày dự kiến đáp ứng và lý do thay đổi. Ngày cung ứng không tự đổi cam kết SLA.',
    prepare_supplementary_purchase:'Hệ thống tính lượng mua bù từ phần còn thiếu và nguồn đang mở; không nhập lại toàn bộ lượng cần ban đầu.',
    approve_supplementary_purchase:'Người có quyền kiểm tra và duyệt đúng nội dung đơn mua bổ sung.',
    close_remaining_demand:'Kết thúc phần nhu cầu còn thiếu có lý do. Đây là đóng thiếu, không phải xác nhận đã nhận đủ hàng.',
    return_rejected_purchase:'Trả hàng không đạt về nhà cung cấp từ phiếu nhận nguồn. Không trừ lần nữa lượng hàng tốt đã sử dụng được.',
    refresh_purchase_decision:'Nội dung đơn mua đã đổi cần được gửi duyệt lại theo phiên bản hiện tại.',
    close_purchase_supply:'Kết thúc phần cam kết chưa nhận của đơn mua này khi nhà cung cấp không tiếp tục giao. Nhu cầu còn thiếu vẫn được giữ để xử lý tiếp.',
    propose_estimate:'Lập từng dòng số lượng và giá bán cho dự toán. Chỉ nội dung đã được duyệt mới làm căn cứ thu phí.',
    decide_estimate:'Đối chiếu đúng nội dung dự toán và lý do trước khi ghi quyết định.',
    reconcile_charge:'Phân biệt giá bán, giá vốn và chính sách tính phí. Bảo hành hoặc hỗ trợ miễn phí cần có căn cứ phù hợp.',
    prepare_invoice:'Lập hóa đơn nháp từ các khoản phí đã đối soát và nội dung đã duyệt. Lập hóa đơn không xuất kho thêm lần nữa.',
    abandon_draft_invoice:'Bỏ hóa đơn đang ở trạng thái nháp có lý do để xử lý lại khoản phí; giữ lịch sử và chứng từ cũ.',
    cancel_service_invoice:'Chỉ hủy khi các điều kiện và chứng từ thanh toán liên quan đã được xử lý hợp lệ. Không tự gỡ liên kết thanh toán.'
  };
  function operationProfile(command,current,requestedDomain) {
    const knowledge=current?.doctype==='SHD Knowledge'||requestedDomain==='knowledge';
    const domain=Object.keys(operationDomains).find(key=>(key!=='knowledge'||knowledge)&&operationDomains[key].commands.includes(command));
    return domain ? {...operationDomains[domain], domain, label:command==='decide_estimate'?'Quyết định dự toán':operationDomains[domain].label, note:operationNotes[command]||operationDomains[domain].note} : null;
  }
  function cActionAllowed(command,doc) {
    if(!doc)return true;
    const status=doc.status;
    let details={};try{details=typeof doc.details==='string'?JSON.parse(doc.details):doc.details||{};}catch(_){}
    if(doc.doctype==='SHD Demand') {
      if(command==='create_demand')return false;
      if(['Fulfilled','Closed short','Cancelled'].includes(status))return false;
      if(!status)return true;
      if(command==='requisition')return !doc.material_request;
      if(command==='prepare_purchase_order')return Boolean(doc.material_request&&!doc.purchase_order);
      if(command==='approve_purchase_order')return Boolean(doc.purchase_order&&!details.approved_by);
      if(command==='receive_purchase')return Boolean(doc.purchase_order&&['Ordered','Partially fulfilled'].includes(status));
    }
    if(doc.doctype==='SHD Stock Review')return !status||status==='Pending';
    if(doc.doctype==='SHD Demand Supply') {
      if(status&&status!=='Draft')return false;
      if(command==='approve_supplementary_purchase')return doc.link_kind!=='Primary'&&(frappe.session.user==='Administrator'||doc.prepared_by!==frappe.session.user);
    }
    if(doc.doctype==='SHD Estimate') {
      if(command==='propose_estimate')return false;
      return status==='Awaiting approval'&&(!doc.expires_at||String(doc.expires_at).slice(0,19)>frappe.datetime.now_datetime().slice(0,19));
    }
    if(doc.doctype==='SHD Charge') {
      if(command==='reconcile_charge')return false;
      if(command==='prepare_invoice')return status==='Reconciled'&&doc.billing_policy==='Billable'&&!doc.sales_invoice;
      if(command==='cancel_service_invoice')return Boolean(doc.sales_invoice);
    }
    if(doc.doctype==='SHD Knowledge') {
      if(command==='activate')return status==='Draft'&&(frappe.session.user==='Administrator'||doc.owner!==frappe.session.user);
      if(command==='revoke')return status==='Published';
    }
    return true;
  }
  function operationIntro(profile, current, workOrder) {
    const escape=frappe.utils.escape_html;
    const source=current?.name || workOrder;
    const description=current?.scope||current?.subject||current?.title;
    return `<div class="shd-operation-intro"><span class="shd-operation-domain">${escape(profile.label)}</span><p>${escape(profile.note)}</p>${source?`<div class="shd-operation-context"><span>Hồ sơ đang xem</span><strong>${escape(description||source)}</strong>${description?`<span>${escape(source)}</span>`:''}${current?.status?`<span>${escape(({Fulfilled:"Đã đáp ứng",Ordered:"Đã đặt hàng","Partially fulfilled":"Đáp ứng một phần","Closed short":"Đã đóng thiếu","Awaiting approval":"Chờ khách quyết định",Superseded:"Đã được thay bằng bản mới",Pending:"Chờ duyệt kiểm kê",Resolved:"Đã giải quyết"})[current.status]||(current.doctype==='SHD Demand'&&current.status==='Open'?'Chưa mua':statusLabel(current.status)))}</span>`:''}</div>`:''}</div>`;
  }
  function operationFields(fields, profile, current, workOrder) {
    const contextNames=['work_order_id','demand','reservation','visit','invoice','supply','review','reconciliation','purchase_order','purchase_receipt','estimate','source_type','source_name'];
    const auditNames=['expected_revision','expected_modified','binding_hash'];
    const groups=[
      {label:'01 · Hồ sơ và nguồn liên quan',fields:fields.filter(f=>contextNames.includes(f.fieldname))},
      {label:'02 · Nội dung thực hiện',fields:fields.filter(f=>!contextNames.includes(f.fieldname)&&!auditNames.includes(f.fieldname)&&!['reason','evidence','evidence_refs'].includes(f.fieldname))},
      {label:'03 · Lý do và bằng chứng',fields:fields.filter(f=>['reason','evidence','evidence_refs'].includes(f.fieldname))},
      {label:'Thông tin đối chiếu',fields:fields.filter(f=>auditNames.includes(f.fieldname)),audit:true}
    ];
    const output=[{fieldname:'shd_operation_intro',fieldtype:'HTML',options:operationIntro(profile,current,workOrder)}];
    groups.forEach((group,index)=>{
      if(!group.fields.length)return;
      output.push({fieldname:'shd_operation_section_'+index,fieldtype:'Section Break',label:group.label,
        collapsible:0});
      group.fields.forEach((field,i)=>{
        if(group.fields.length>1&&i===Math.ceil(group.fields.length/2)&&!group.fields.some(f=>['Table','Code','Small Text'].includes(f.fieldtype)||['shd_quantity_source','shd_stock_context','shd_material_input','shd_charge_preview','shd_purchase_prepare'].includes(f.fieldname)))output.push({fieldtype:'Column Break'});
        output.push(field);
      });
    });
    return output;
  }
  function ensureOperationStyles() {
    if(document.getElementById('shd-operation-styles'))return;
    const style=document.createElement('style');style.id='shd-operation-styles';
    style.textContent=`
      .shd-c-command .modal-dialog{max-width:980px}
      .shd-c-command .modal-header{padding:18px 24px;border-bottom:1px solid #e2e8f0}
      .shd-c-command .modal-title{font-size:20px;font-weight:700}
      .shd-c-command .modal-body{padding:0 24px 18px;background:#fff}
      .shd-c-command .modal-footer{padding:14px 24px;border-top:1px solid #e2e8f0}
      .shd-c-command .modal-footer .btn{padding:9px 16px;font-weight:600}
      .shd-c-command .shd-operation-intro{background:#eff6ff;border:1px solid #dbeafe;border-radius:10px;margin:16px 0;padding:16px 18px;color:#334155}
      .shd-c-command .shd-operation-domain{color:#1d4ed8;font-size:11px;letter-spacing:.08em;font-weight:700;text-transform:uppercase}
      .shd-c-command .shd-operation-intro p{margin:8px 0 0;line-height:1.65}
      .shd-c-command .shd-operation-context{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;margin-top:12px;padding-top:12px;border-top:1px solid #dbeafe;font-size:12px}
      .shd-c-command .shd-operation-context strong{font-family:monospace;color:#0f172a}
      .shd-c-command .form-section{padding:14px 0;border-bottom:1px solid #e2e8f0}
      .shd-c-command .section-head{font-size:14px;font-weight:700;color:#0f172a;margin-bottom:14px}
      .shd-c-command .control-label{color:#334155;font-size:12px;font-weight:600}
      .shd-c-command .form-control{border-radius:8px;min-height:36px;border:1px solid #e2e8f0}
      .shd-c-command :is(input,select,textarea,button):focus-visible{outline:2px solid #1d4ed8;outline-offset:2px}
      .shd-c-command .help-box{font-size:12px;color:#64748b}
      @media(max-width:767px){.shd-c-command .modal-dialog{margin:10px;max-width:calc(100% - 20px)}.shd-c-command .modal-body{padding:0 16px 16px}.shd-c-command .modal-header,.shd-c-command .modal-footer{padding:14px 16px}.shd-c-command .modal-title{font-size:17px}}
    `;document.head.appendChild(style);
  }

  function commandDialog(options, profile) {
    ensureWorkspaceStyles();
    const dialog = profile ? workspaceDialog(options) : new frappe.ui.Dialog(options);
    if(!profile)readableDialog(dialog);
    if(profile) {
      ensureOperationStyles();dialog.$wrapper.addClass('shd-c-command');
      dialog.$body.on('input change', ':input', event=>{if(event.originalEvent)dialog.shdDirty=true;});
      Object.values(dialog.fields_dict).forEach(field=>field.$input?.attr('aria-label',field.df.label||''));
    }
    dialog.$wrapper.addClass('shd-workspace');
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
    let pendingTime;
    return {
      timestamp(command, payload, clock) {
        const signature = JSON.stringify({command, payload});
        if (pendingTime?.signature !== signature) pendingTime = {signature, value: clock()};
        return pendingTime.value;
      },
      key(command, payload) {
        const signature = JSON.stringify({ command, payload });
        if (pending?.signature !== signature) {
          pending = { signature, key: crypto.randomUUID() };
        }
        return pending.key;
      },
      clear() {
        pending = null;
        pendingTime = null;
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

  function suggestedVisitHours(visit) {
    const elapsed = (Date.parse(visit.ended_at) - Date.parse(visit.started_at)) / 3600000;
    const logged = (visit.time_logs || []).reduce((sum, log) => sum + Number(log.hours || 0), 0);
    if (!Number.isFinite(elapsed) || !Number.isFinite(logged)) return 0;
    // The display DTO rounds to four decimals; floor actual elapsed time so a suggestion never exceeds the server limit.
    const remaining = Math.floor(Math.max(0, elapsed - logged) * 10000) / 10000;
    return Math.min(Number(visit.remaining_loggable_hours ?? remaining), remaining);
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
    else if (name.endsWith('_at') || ['as_of', 'starts_at', 'ends_at', 'period_start', 'period_end', 'eta'].includes(name)) field.fieldtype = 'Datetime';
    else if (['delivery_date', 'new_due'].includes(name)) field.fieldtype = 'Date';
    else if (['hours', 'billable_hours', 'rate', 'labor_cost_rate'].includes(name)) field.fieldtype = 'Float';
    else field.fieldtype = ['reason', 'evidence', 'criteria', 'outcome', 'scope_text', 'response', 'subject'].includes(name) ? 'Small Text' : 'Data';

    if (name === 'needed_at') field.fieldtype = 'Date';
    if (name === 'evidence_refs') field.description='Chọn tệp riêng tư đã đính kèm đúng phiếu kiểm kê và được cấp quyền đọc. Mỗi dòng là một tệp nguồn.';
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
    if (name === 'owner' && current) field.default = current.service_owner || frappe.session?.user || '';

    if (name === 'work_order_id' && current) field.default ||= current.work_order || current.custom_shd_work_order;
    if(name==='expected_modified'&&current?.modified&&!['SHD Stock Review','SHD Demand Supply'].includes(current.doctype))field.default ||= current.modified;
    if (current?.details && (name === 'binding_hash' || name === 'expected_modified')) {
      const details = typeof current.details === 'string' ? JSON.parse(current.details) : current.details;
      if (name === 'binding_hash') field.default ||= details?.purchase_binding_hash;
      if (name === 'expected_modified' && ['SHD Stock Review','SHD Demand Supply'].includes(current.doctype)) {
        field.default = details?.native_modified;
      }
    }
    return field;
  }

  // The server distinguishes active holds from physically unused stock (including
  // released/expired holds). Never infer the return limit from remaining_qty.
  async function reservationContext(name) {
    const response = await frappe.call({method:'smart_helpdesk.supply_queries.get_reservation_actions',
      type:'POST', args:{reservation:name}});
    return response.message;
  }
  const custodyWrites=['consume','transfer_reserved','release_reservation','return_unused_material'];
  function custodyLimit(command,context) {
    return Number(command==='return_unused_material'?context.returnable_qty:command==='consume'?context.consumable_qty:context.remaining_qty);
  }
  const custodyAmount=value=>String(value??'').trim().replace(',','.');
  function custodyQuantityValid(command,context,value) {
    const text=custodyAmount(value),qty=Number(text);
    return Boolean(context&&typeof context.whole_number==='boolean'&&text!==''&&Number.isFinite(qty)&&qty>0&&qty<=custodyLimit(command,context)&&(!context.whole_number||Number.isInteger(qty)));
  }
  // Resolve C form sources through native read permissions. UI snapshots are
  // advisory; original command locks/revision/binding guards remain authoritative.
  // Presentation only. Keep this matrix aligned with the four shipped Page JSON
  // role lists; server Page/API permissions and scope remain authoritative.
  const workspaceRoles={
    materials:['AIS Warehouse Keeper','AIS Dispatcher','AIS Field Technician','AIS Service Manager'],
    purchasing:['AIS Purchasing','AIS Warehouse Keeper','AIS Dispatcher','AIS Service Manager'],
    finance:['AIS Billing Accountant','AIS Service Manager'],
    knowledge:['AIS Knowledge Reviewer','AIS Field Technician','AIS Dispatcher','AIS Service Manager']
  };
  function accessibleWorkspaces(roles=frappe.user_roles||[],user=frappe.session?.user) {
    return Object.keys(workspaceRoles).filter(key=>user==='Administrator'||workspaceRoles[key].some(role=>roles.includes(role)));
  }
  function estimateDestination(workOrderId,roles=frappe.user_roles||[],user=frappe.session.user) {
    if(window.shd_workspace_url)return {url:window.shd_workspace_url('/desk/shd-finance'+(workOrderId?'?work_order_id='+encodeURIComponent(workOrderId):'')),label:'Về chi phí và công nợ'};
    if(user==='Administrator'||roles.some(role=>['AIS Service Manager','AIS Billing Accountant'].includes(role)))return {url:'/desk/shd-finance'+(workOrderId?'?work_order_id='+encodeURIComponent(workOrderId):''),label:'Về chi phí và công nợ'};
    if(roles.includes('AIS Customer Portal'))return {url:'/shd_portal',label:'Về cổng khách hàng'};
    return {url:'/desk/shd-estimate',label:'Về danh sách dự toán'};
  }
  const cWorkspaceTypes={
    'SHD Reservation':'materials','SHD Material Use':'materials','SHD Material Return':'materials','SHD Material Plan Line':'materials','SHD Stock Review':'materials',
    'SHD Demand':'purchasing','SHD Demand Supply':'purchasing','SHD Supply Allocation':'purchasing','SHD Estimate':'finance','SHD Charge':'finance','SHD Knowledge':'knowledge'
  };
  function cWorkspaceDestination(doctype,workOrderId,roles=frappe.user_roles||[],user=frappe.session?.user) {
    if(doctype==='SHD Estimate')return estimateDestination(workOrderId,roles,user);
    const preferred=cWorkspaceTypes[doctype];if(!preferred)return null;
    const available=accessibleWorkspaces(roles,user),key=available.includes(preferred)?preferred:available[0];
    if(!key)return {url:'/desk/'+frappe.router.slug(doctype),label:'Về danh sách hồ sơ'};
    const routes={materials:'shd-materials',purchasing:'shd-purchasing',finance:'shd-finance',knowledge:'shd-knowledge-catalog'};
    const labels={materials:'Về kho và vật tư',purchasing:'Về nhu cầu và mua hàng',finance:'Về chi phí và công nợ',knowledge:'Về catalog tri thức'};
    const path='/desk/'+routes[key]+(workOrderId&&key!=='knowledge'?'?work_order_id='+encodeURIComponent(workOrderId):'');
    return {url:window.shd_workspace_url?.(path)||path,label:labels[key]};
  }
  const cSourceSpecs={
    requisition:['demand','SHD Demand'],prepare_purchase_order:['demand','SHD Demand'],
    approve_purchase_order:['demand','SHD Demand'],receive_purchase:['demand','SHD Demand'],
    update_demand_eta:['demand','SHD Demand'],
    prepare_supplementary_purchase:['demand','SHD Demand'],close_remaining_demand:['demand','SHD Demand'],close_purchase_supply:['demand','SHD Demand'],
    approve_supplementary_purchase:['supply','SHD Demand Supply'],refresh_purchase_decision:['supply','SHD Demand Supply'],
    decide_estimate:['estimate','SHD Estimate'],
    abandon_draft_invoice:['invoice','Sales Invoice'],cancel_service_invoice:['invoice','Sales Invoice']
  };
  function validReceiptQuantities(accepted,rejected,maximum) {
    const decimal=value=>{
      const raw=String(value??0).trim(),match=raw.match(/^\+?(\d+)(?:\.(\d*))?(?:e([+-]?\d+))?$/i);
      if(!match||!Number.isFinite(Number(raw)))return null;
      const exponent=Number(match[3]||0);if(Math.abs(exponent)>100)return null;
      let digits=match[1]+(match[2]||''),scale=(match[2]||'').length-exponent;
      if(scale<0){digits+='0'.repeat(-scale);scale=0;}if(scale>100)return null;
      return {n:BigInt(digits),scale};
    };
    const values=[accepted,rejected,maximum].map(decimal);if(values.some(value=>!value))return false;
    const scale=Math.max(...values.map(value=>value.scale));
    const [a,r,max]=values.map(value=>value.n*10n**BigInt(scale-value.scale));
    return max>0n&&a+r>0n&&a+r<=max;
  }
  function bindCSource(dialog,command,current,options) {
    const spec=cSourceSpecs[command];if(!spec)return null;
    const [key,type]=spec,field=dialog.get_field(key);if(!field)return null;
    const expectedWO=options.work_order_id||current?.work_order||current?.custom_shd_work_order;
    let context=null,turn=0;
    const details=doc=>{try{return typeof doc.details==='string'?JSON.parse(doc.details):doc.details||{};}catch(_){return {};}};
    const audit=['expected_revision','expected_modified','binding_hash'];
    audit.forEach(name=>{const f=dialog.get_field(name);if(f){f.df.read_only=1;f.refresh?.();}});
    const receiptOrder=()=>context?.receipt?.orders.find(row=>row.purchase_order_id===dialog.get_value('purchase_order'));
    const receiptValid=payload=>{
      if(command!=='receive_purchase')return true;
      const order=context?.receipt?.orders.find(row=>row.purchase_order_id===payload.purchase_order);
      return Boolean(order&&validReceiptQuantities(payload.accepted_quantity,payload.rejected_quantity,order.open_qty)&&
        (Number(payload.rejected_quantity||0)===0||(context.receipt.rejected_warehouses.includes(payload.rejected_warehouse)&&payload.rejected_warehouse!==context.receipt.warehouse)));
    };
    const receiptMessage=()=>{
      const row=receiptOrder();if(!context?.receipt)return 'Chưa đọc được nguồn nhận hàng; chưa thể gửi.';
      const {uom,item,warehouse}=context.receipt;
      return row?`Đơn mua: ${row.purchase_order_id} · Vật tư: ${item} · Kho tốt: ${warehouse}. Còn được nhận: ${row.open_qty} ${uom||''}. Nhập số đếm thực tế: tốt + lỗi > 0 và không vượt lượng này. Hàng lỗi phải vào kho cách ly riêng. Server kiểm lại khi ghi.`:'Chọn một đơn mua còn lượng được nhận. Không tự dùng đơn mua chính đã nhận hết hoặc đóng nguồn.';
    };
    const state=dialog.get_field('shd_source_state');
    const display=(message,summary='')=>{
      state?.$wrapper?.html(`<p role="status" aria-live="polite">${frappe.utils.escape_html(message)}</p>${summary}`);
      dialog.get_primary_btn().prop('disabled',['prepare_purchase_order','prepare_supplementary_purchase'].includes(command)||!context||(command==='receive_purchase'&&!receiptValid({purchase_order:dialog.get_value('purchase_order'),accepted_quantity:dialog.get_value('accepted_quantity'),rejected_quantity:dialog.get_value('rejected_quantity'),rejected_warehouse:dialog.get_value('rejected_warehouse')})));
    };
    const values=doc=>({expected_revision:doc.revision,expected_modified:['SHD Stock Review','SHD Demand Supply'].includes(type)?details(doc).native_modified:doc.modified,
      binding_hash:doc.binding_hash||details(doc).purchase_binding_hash});
    const eligible=doc=>{
      const wo=doc.work_order||doc.custom_shd_work_order;
      if(expectedWO&&wo!==expectedWO)return false;
      if(type==='Sales Invoice')return command==='abandon_draft_invoice'?doc.docstatus===0:doc.docstatus===1;
      return cActionAllowed(command,doc);
    };
    const setContext=async (doc,id)=>{
      if(!eligible(doc)){display('Nguồn không thuộc công việc đang xem hoặc trạng thái không còn phù hợp. Chọn lại nguồn; chưa thể gửi.');return;}
      const resolved=values(doc);
      if(command==='refresh_purchase_decision') {
        const native=await frappe.db.get_doc('Purchase Order',doc.purchase_order);
        if(native.company!==doc.company||native.custom_shd_demand!==doc.demand||native.docstatus!==0)throw new Error('Source changed');
        resolved.expected_modified=native.modified;
      }
      let receipt=null;
      if(command==='receive_purchase') {
        const response=await frappe.call({method:'smart_helpdesk.supply_queries.get_supply_status',type:'POST',args:{work_order_id:doc.work_order}});
        if(id!==turn||field.get_value()!==doc.name)return;
        const demand=response.message?.data?.demands?.find(row=>row.source.name===doc.name);
        if(!demand||demand.source.revision!==doc.revision||!demand.supply_breakdown?.complete)throw new Error('Supply snapshot unavailable or changed');
        const orders=demand.supply_breakdown.items.filter(row=>row.receive_supported===true&&row.native_docstatus===1&&!['Closed','Cancelled'].includes(row.native_status)&&Number(row.open_qty)>0);
        receipt={orders,item:demand.item,uom:demand.uom,warehouse:demand.warehouse,company:doc.company,rejected_warehouses:demand.receiving_warehouses||[]};
        const po=dialog.get_field('purchase_order');po.df.options=[{value:'',label:'Chọn đơn mua còn được nhận'},...orders.map(row=>({value:row.purchase_order_id,label:row.purchase_order_id+' · còn '+row.open_qty+' '+(demand.uom||'')}))];po.refresh?.();
        const reject=dialog.get_field('rejected_warehouse');if(reject){reject.df.options=[{value:'',label:'Chọn kho cách ly được phép'},...receipt.rejected_warehouses.map(name=>({value:name,label:name}))];reject.refresh?.();}
        await dialog.set_value('purchase_order',orders.length===1?orders[0].purchase_order_id:'');
        await dialog.set_value('accepted_quantity',0);await dialog.set_value('rejected_quantity',0);
        if(dialog.get_field('rejected_warehouse'))await dialog.set_value('rejected_warehouse','');
      }
      let quoteVersion=null;
      if(type==='SHD Estimate') {
        const response=await frappe.call({method:'smart_helpdesk.finance_queries.get_estimate_versions',type:'POST',args:{estimate:doc.name}});
        if(id!==turn||field.get_value()!==doc.name)return;
        quoteVersion=response.message?.data?.estimates?.find(row=>row.source.name===doc.name);
        if(!quoteVersion||quoteVersion.source.revision!==doc.revision||!quoteVersion.lines_valid)throw new Error('Estimate content unavailable or changed');
        if(!quoteVersion.approval?.is_current||!quoteVersion.approval?.within_time){display('Dự toán không còn là bản hiện hành hoặc đã quá hạn. Đọc lại hồ sơ; chưa thể quyết định bản này.');return;}
      }
      let purchase=null;
      if(['approve_purchase_order','approve_supplementary_purchase'].includes(command)) {
        const response=await frappe.call({method:'smart_helpdesk.purchase_queries.get_purchase_decision',type:'POST',args:{source_type:type,source:doc.name}});
        if(id!==turn||field.get_value()!==doc.name)return;
        purchase=response.message?.data;
        if(!purchase||purchase.source?.name!==doc.name||purchase.source?.doctype!==type||purchase.source?.revision!==doc.revision||purchase.binding_hash!==resolved.binding_hash||purchase.work_order_id!==doc.work_order||!purchase.complete||!purchase.content_matches) {
          display('Nội dung đơn mua chưa đọc đủ hoặc đã thay đổi. Đóng form và làm mới quyết định mua trước khi duyệt.');return;
        }
      }
      if(id!==turn||field.get_value()!==doc.name)return;
      if(audit.some(name=>dialog.get_field(name)&&!resolved[name])){display('Nguồn thiếu phiên bản hoặc nội dung duyệt. Tải lại hồ sơ; chưa thể gửi.');return;}
      for(const name of audit)if(dialog.get_field(name))await dialog.set_value(name,resolved[name]);
      context=purchase&&!purchase.can_approve?null:{name:doc.name,values:resolved,receipt};
      const statuses={Ordered:'Đã đặt hàng','Partially fulfilled':'Đáp ứng một phần','Awaiting approval':'Chờ khách quyết định',Superseded:'Đã được thay bằng bản mới'};
      let summary='';
      if(type==='SHD Estimate') {
        const e=v=>frappe.utils.escape_html(String(v??'')),money=v=>window.shd_c_ui?.money(v,doc.currency)||`${v} ${doc.currency}`;
        const lines=quoteVersion.lines;
        summary=`<p><strong>Tổng dự toán: ${e(money(doc.amount))}</strong> · Hạn (giờ site): ${e(window.shd_c_ui?.date(doc.expires_at)||doc.expires_at)}</p>`;
        if(Array.isArray(lines))summary+=`<div class="shd-cmp-table" tabindex="0" aria-label="Nội dung dự toán trước quyết định; có thể cuộn ngang"><table><caption>Nội dung dự toán đang chọn</caption><thead><tr><th scope="col">Vật tư / dịch vụ</th><th scope="col">Số lượng</th><th scope="col">Đơn giá</th></tr></thead><tbody>${lines.slice(0,50).map(row=>`<tr><td>${e(row.item_name||row.item)}<small>${e(row.item)}</small></td><td>${e(window.shd_c_ui?.quantity(row.quantity,row.uom)||`${row.quantity} ${row.uom||'(chưa rõ đơn vị)'}`)}</td><td>${e(money(row.rate))}</td></tr>`).join('')}</tbody></table></div>${lines.length>50?'<p>Chỉ hiển thị50dòng; mở hồ sơ để xem đủ trước khi quyết định.</p>':''}`;
        summary+=`<p><a href="/desk/shd-estimate/${encodeURIComponent(doc.name)}" target="_blank" rel="noopener">Mở dự toán để đọc đầy đủ nội dung và phiên bản</a>. Chọn đồng ý hoặc để bỏ chọn khi từ chối, luôn ghi lý do. Mở form không tự ghi quyết định.</p>`;
      }
      if(purchase) {
        const e=v=>frappe.utils.escape_html(String(v??'')),money=v=>window.shd_c_ui?.money(v,purchase.currency)||`${v} ${purchase.currency||'(chưa rõ tiền tệ)'}`,qty=r=>window.shd_c_ui?.quantity(r.qty,r.uom)||`${r.qty} ${r.uom||'(chưa rõ đơn vị)'}`;
        const date=v=>window.shd_c_ui?.date(v)||v;
        summary=`<h4>Nội dung đơn mua cần duyệt</h4><p><strong>${e(purchase.purchase_order)}</strong> · ${e(purchase.supplier_name||purchase.supplier)}<br>Công việc: ${e(purchase.work_order_title)}<br>Người chuẩn bị: ${e(purchase.prepared_by)}<br><strong>Tiền tệ đơn mua: ${e(purchase.currency)}</strong>. Đọc đơn giá và tổng tiền bằng tiền tệ này; không tự coi là VND.</p>`;
        summary+=`<div class="shd-cmp-table" tabindex="0" aria-label="Nội dung đơn mua trước duyệt; có thể cuộn ngang"><table><caption>Toàn bộ dòng đơn mua đang duyệt</caption><thead><tr><th scope="col">Vật tư</th><th scope="col">Số lượng</th><th scope="col">Đơn giá</th><th scope="col">Thành tiền dòng</th><th scope="col">Kho nhận / ngày giao</th></tr></thead><tbody>${purchase.items.map(r=>`<tr><td>${e(r.item_name||r.item)}<small>${e(r.item)}</small></td><td>${e(qty(r))}</td><td>${e(money(r.rate))}</td><td>${e(money(r.amount))}</td><td>${e(r.warehouse)}<br>${e(date(r.schedule_date))}</td></tr>`).join('')}</tbody></table></div>`;
        summary+=`<p>Tiền hàng sau chiết khấu: ${e(money(purchase.net_total))}</p>`;
        summary+=purchase.taxes.length?`<ul aria-label="Thuế và phụ phí đơn mua">${purchase.taxes.map(t=>`<li>${e(t.account)}: ${e(money(t.amount))}</li>`).join('')}</ul>`:'<p>Không có dòng thuế/phụ phí trên đơn này.</p>';
        summary+=`<p><strong>Tổng đơn mua: ${e(money(purchase.grand_total))}</strong></p><p>Mã nội dung gắn với đơn đang đọc. Duyệt chỉ xác nhận đơn mua; chưa nhận hàng và chưa thanh toán. Server kiểm lại nội dung, người duyệt và phần còn thiếu khi gửi.</p>`;
        const reasons={REVIEW_ONLY:'Vai trò này chỉ xem; cần quản lý có quyền duyệt.',MAKER_CANNOT_APPROVE:'Người chuẩn bị không tự duyệt đơn của mình.',NOT_DRAFT:'Nguồn không còn ở trạng thái chờ duyệt.',CONTENT_CHANGED:'Nội dung đã đổi; cần làm mới quyết định.',ALLOCATION_UNKNOWN:'Chưa xác định phân bổ để kiểm phần còn thiếu.',DEMAND_CHANGED:'Phần còn thiếu đã thay đổi; cần làm mới quyết định.',INCOMPLETE_CONTENT:'Chưa đọc đủ nội dung để duyệt.'};
        if(!purchase.can_approve){display((purchase.blockers||[]).map(key=>reasons[key]||'Chưa đủ điều kiện duyệt.').join(' '),summary);return;}
      }
      if(command==='receive_purchase'){display(receiptMessage());return;}
      display(`Nguồn: ${doc.name} · Trạng thái: ${statuses[doc.status]||(doc.doctype==='SHD Demand'&&doc.status==='Open'?'Chưa mua':statusLabel(doc.status))}${doc.item?' · Vật tư: '+doc.item:''}${doc.warehouse?' · Kho: '+doc.warehouse:''}. Phiên bản và mã nội dung tự lấy từ nguồn; server kiểm lại khi ghi.`,summary);
    };
    const load=async()=>{
      const id=++turn,name=field.get_value();context=null;
      for(const auditName of audit)if(dialog.get_field(auditName))await dialog.set_value(auditName,'');
      display(name?'Đang đọc hồ sơ nguồn theo quyền hiện tại…':'Chọn hồ sơ nguồn để tự lấy phiên bản và nội dung duyệt.');
      if(!name)return;
      try {
        const doc=await frappe.db.get_doc(type,name);
        if(id!==turn||field.get_value()!==name)return;
        await setContext(doc,id);
      }catch(_){if(id===turn){context=null;display('Không đọc được nguồn theo quyền hiện tại. Chọn lại hoặc tải lại hồ sơ; chưa thể gửi.');}}
    };
    if(command==='receive_purchase') {
      for(const key of ['purchase_order','accepted_quantity','rejected_quantity','rejected_warehouse']) {
        const control=dialog.get_field(key);if(control)control.df.onchange=()=>display(receiptMessage());
      }
      const quarantine=dialog.get_field('rejected_warehouse');
      if(quarantine)quarantine.get_query=()=>({filters:{company:context?.receipt?.company||current?.company||options.context?.company,is_rejected_warehouse:1,is_group:0,disabled:0}});
    }
    field.df.onchange=load;
    field.$input?.on?.('input.shd_c_source',()=>{
      ++turn;context=null;
      for(const name of audit)if(dialog.get_field(name))dialog.set_value(name,'');
      display('Nguồn đang thay đổi. Chọn hồ sơ trong danh sách để đọc lại phiên bản trước khi gửi.');
    });
    if(expectedWO)field.get_query=()=>({filters:{[type==='Sales Invoice'?'custom_shd_work_order':'work_order']:expectedWO}});
    display('Chọn hồ sơ nguồn để tự lấy phiên bản và nội dung duyệt.');
    // Always read again, including detail forms: do not trust a cached form revision.
    if(field.get_value())load();
    return {apply(payload){
      if(!context||payload[key]!==context.name||!receiptValid(payload))return false;
      for(const name of audit)if(dialog.get_field(name))payload[name]=context.values[name];
      return true;
    }};
  }
  const quantitySourceCommands=['allocate_demand_supply','return_rejected_purchase'];
  function bindQuantitySource(dialog,command,current,options) {
    const allocate=command==='allocate_demand_supply',key=allocate?'demand':'purchase_receipt',source=dialog.get_field(key),choice=dialog.get_field(allocate?'reservation':'purchase_receipt'),quantity=dialog.get_field('quantity');
    let snapshot=null,selection=null,turn=0;
    const expectedWO=options.work_order_id||current?.work_order||current?.custom_shd_work_order;
    const e=v=>frappe.utils.escape_html(String(v??''));
    const n=v=>window.shd_c_ui?.number(v)??(v==null||v===''||!Number.isFinite(Number(v))?'Chưa xác định':Number(v).toLocaleString('vi-VN',{maximumFractionDigits:6}));
    const valid=value=>Boolean(selection&&validReceiptQuantities(value,0,selection.max_quantity)&&(!selection.whole_number||Number.isInteger(Number(value))));
    const display=()=>{
      const row=selection;
      const message=row?`${snapshot.work_order_title} · Vật tư: ${snapshot.item_name||row.item_name||snapshot.item||row.item} · Kho nguồn: ${row.warehouse}. Tối đa: ${n(row.max_quantity)} ${row.uom||snapshot.uom||'(chưa rõ đơn vị)'}. ${allocate?'Lượng phân bổ không vượt phần còn thiếu và lượng giữ chỗ chưa gán.':'Chỉ trả phần lỗi của đúng phiếu nhận; không trừ hàng tốt lần nữa.'}${row.whole_number?' Nhập số nguyên theo đơn vị này.':''}`:'Chọn nguồn hợp lệ để đọc giới hạn trước khi nhập. Chưa xác định không được coi là0.';
      let detail='';
      if(row)detail=allocate?`<p>Còn thiếu của nhu cầu: ${e(n(snapshot.remaining_qty))} ${e(snapshot.uom)} · Còn trên phiếu giữ chỗ: ${e(n(row.remaining_qty))} ${e(snapshot.uom)}.</p>`:`<p>Phiếu nhận: ${e(row.purchase_receipt)} · Đơn mua: ${e(row.purchase_order)}<br>Lỗi ban đầu: ${e(n(row.original_rejected_qty))} ${e(row.uom)} · Đã trả: ${e(n(row.returned_qty))} ${e(row.uom)} · Còn trên phiếu: ${e(n(row.remaining_rejected_qty))} ${e(row.uom)}<br>Tồn thực kho cách ly: ${e(n(row.physical_stock_qty))} ${e(row.stock_uom)} · Hệ số đổi: ${e(n(row.conversion_factor))}.</p>`;
      dialog.get_field('shd_quantity_source')?.$wrapper?.html(`<p role="status" aria-live="polite">${e(message)}</p>${detail}`);
      dialog.get_primary_btn().prop('disabled',!valid(dialog.get_value('quantity')));
      quantity?.$input?.attr({min:0,max:row?.max_quantity||0,step:row?.whole_number?1:'any'});
    };
    const select=()=>{
      const name=dialog.get_value(allocate?'reservation':'purchase_receipt');
      selection=snapshot?.complete?snapshot.options.find(row=>(allocate?row.reservation:row.purchase_receipt)===name):null;
      if(selection&&allocate)selection={...selection,uom:snapshot.uom,whole_number:snapshot.whole_number};
      display();
    };
    const load=async()=>{
      const id=++turn;selection=null;snapshot=null;
      if(allocate&&dialog.get_field('expected_revision'))await dialog.set_value('expected_revision','');
      display();
      const name=source.get_value();
      if(allocate&&!name)return;
      try {
        const args=allocate?{demand:name}:expectedWO?{work_order_id:expectedWO}:current?.doctype==='Purchase Receipt'?{purchase_receipt:current.name}:null;
        if(!args)return;
        const response=await frappe.call({method:'smart_helpdesk.quantity_queries.'+(allocate?'get_allocation_options':'get_rejected_purchase_options'),type:'POST',args});
        if(id!==turn||(allocate&&source.get_value()!==name))return;
        const data=response.message?.data;
        if(!data?.complete||(expectedWO&&data.work_order_id!==expectedWO)||(allocate&&(data.source?.name!==name||data.source?.doctype!=='SHD Demand'||!Number.isInteger(data.source.revision)||data.source.revision<1||!data.uom)))throw new Error('Incomplete source');
        snapshot=data;
        const old=choice.get_value();choice.df.options=[{value:'',label:allocate?'Chọn phiếu giữ chỗ chưa gán':'Chọn phiếu nhận có phần lỗi'},...data.options.map(row=>({value:allocate?row.reservation:row.purchase_receipt,label:(allocate?row.reservation:row.purchase_receipt)+' · tối đa '+n(row.max_quantity)+' '+(row.uom||data.uom||'')}))];choice.refresh?.();
        const proposed=data.options.length===1?(allocate?data.options[0].reservation:data.options[0].purchase_receipt):data.options.some(row=>(allocate?row.reservation:row.purchase_receipt)===old)?old:'';
        await dialog.set_value(allocate?'reservation':'purchase_receipt',proposed);
        if(allocate)await dialog.set_value('expected_revision',data.source.revision);
        select();
        if(!data.options.length)dialog.get_field('shd_quantity_source')?.$wrapper?.html('<p role="status">Không có nguồn phù hợp trong quyền hiện tại. Đã gán, hết lượng hoặc khác công việc không được chào để gửi.</p>');
      }catch(_){if(id===turn){selection=null;snapshot=null;display();dialog.get_field('shd_quantity_source')?.$wrapper?.html('<p role="status">Không đọc đủ nguồn theo quyền hiện tại. Tải lại hoặc chọn đúng công việc; chưa thể gửi.</p>');}}
    };
    quantity.df.onchange=display;
    if(allocate){source.df.onchange=load;source.$input?.on?.('input.shd_quantity',()=>{++turn;selection=null;snapshot=null;display();});if(expectedWO)source.get_query=()=>({filters:{work_order:expectedWO}});choice.df.onchange=select;}
    else choice.df.onchange=select;
    load();
    return {apply(payload){if(!selection||!valid(payload.quantity))return false;if(allocate){if(payload.demand!==snapshot.source.name||payload.reservation!==selection.reservation)return false;payload.expected_revision=snapshot.source.revision;}else if(payload.purchase_receipt!==selection.purchase_receipt)return false;return true;}};
  }
  const stockContextCommands=['prepare_stock_review','revise_stock_review','review_stock_reconciliation'];
  function bindStockContext(dialog,command,current,options) {
    const recount=command==='revise_stock_review',approve=command==='review_stock_reconciliation',key=recount?'review':'reconciliation',source=dialog.get_field(key);
    if(!source)return null;
    let snapshot=null,turn=0;
    const expectedWO=options.work_order_id||current?.work_order||current?.custom_shd_work_order;
    const e=v=>frappe.utils.escape_html(String(v??'')),n=v=>window.shd_c_ui?.number(v)??(v==null?'Chưa xác định':Number(v).toLocaleString('vi-VN',{maximumFractionDigits:6}));
    const validCounts=rows=>Array.isArray(rows)&&snapshot&&rows.length===snapshot.lines.length&&new Set(rows.map(r=>r.row)).size===rows.length&&rows.every(row=>{const original=snapshot.lines.find(r=>r.row===row.row),text=String(row.quantity??'').trim(),v=Number(text);return original&&text!==''&&Number.isFinite(v)&&v>=0&&(!original.whole_number||Number.isInteger(v));});
    const validEvidence=rows=>Array.isArray(rows)&&rows.length>0&&rows.every(row=>typeof row.file==='string'&&row.file.trim());
    const usable=()=>Boolean(snapshot&&(approve?snapshot.can_approve:recount?snapshot.can_recount:snapshot.can_prepare)&&(!recount||validCounts(dialog.get_value('quantities'))));
    const lock=()=>dialog.get_primary_btn().prop('disabled',!usable());
    const display=(message,body='')=>{dialog.get_field('shd_stock_context')?.$wrapper?.html(`<p role="status" aria-live="polite">${e(message)}</p>${body}`);lock();};
    const load=async()=>{
      const id=++turn,name=source.get_value();snapshot=null;
      for(const name of ['binding_hash','expected_modified','expected_revision'])if(dialog.get_field(name))await dialog.set_value(name,'');
      display(name?'Đang đọc nội dung kiểm kê theo quyền hiện tại…':'Chọn phiếu kiểm kê hoặc hồ sơ đếm lại để đọc nội dung.');
      if(!name)return;
      try {
        const response=await frappe.call({method:'smart_helpdesk.stock_queries.get_stock_count_context',type:'POST',args:{[key]:name}});
        if(id!==turn||source.get_value()!==name)return;
        const d=response.message?.data;
        if(!d?.complete||(expectedWO&&d.work_order_id!==expectedWO)||(recount?d.review_source?.name!==name:d.reconciliation!==name)||!d.native_modified||!d.binding_hash||((recount||approve)&&(!Number.isInteger(d.review_source?.revision)||d.review_source.revision<1)))throw new Error('Source mismatch');
        snapshot=d;
        for(const [key,value] of Object.entries({binding_hash:d.binding_hash,expected_modified:d.native_modified,expected_revision:d.review_source?.revision,work_order_id:d.work_order_id}))if(dialog.get_field(key)&&value!=null){await dialog.set_value(key,value);if(key==='work_order_id'){dialog.get_field(key).df.read_only=1;dialog.get_field(key).refresh?.();}}
        const evidence=dialog.get_field('evidence_refs');if(evidence){evidence.df.read_only=approve?1:0;evidence.df.data=d.evidence.map(row=>({file:row.name}));evidence.grid?.refresh?.();const file=evidence.grid?.get_field('file');if(file)file.get_query=()=>({filters:{is_private:1,attached_to_doctype:'Stock Reconciliation',attached_to_name:d.reconciliation}});}
        const quantities=dialog.get_field('quantities');if(quantities){quantities.df.data=d.lines.map(row=>({row:row.row,item_label:row.item_name+' · '+row.warehouse+' · '+row.uom,quantity:''}));quantities.grid?.refresh?.();}
        const table=`<div class="shd-cmp-table" tabindex="0" aria-label="Đối chiếu kiểm kê trước quyết định; có thể cuộn ngang"><table><caption>Nội dung kiểm kê đang chọn</caption><thead><tr>${['Vật tư / kho','Đơn vị','Theo sổ tại phiếu','Đếm tại phiếu','Chênh lệch tại phiếu','Đang giữ chỗ'].map(v=>`<th scope="col">${e(v)}</th>`).join('')}</tr></thead><tbody>${d.lines.map(row=>`<tr><td>${e(row.item_name||row.item)}<small>${e(row.item)}</small><br>${e(row.warehouse)}</td><td>${e(row.uom)}</td><td>${e(n(row.quantity_at_count))}</td><td>${e(n(row.counted_qty))}</td><td>${e(n(row.difference_at_count))}</td><td>${e(n(row.held_qty))}</td></tr>`).join('')}</tbody></table></div>`;
        const labels={MANAGER_REQUIRED:'Chỉ quản lý có quyền duyệt.',NOT_PENDING_DRAFT:'Phiếu không còn chờ duyệt ở trạng thái nháp.',MAKER_CANNOT_APPROVE:'Người lập hoặc đếm lại không tự duyệt kiểm kê của mình.',OUTSIDE_OPERATE_SCOPE:'Chưa có quyền thao tác đủ các nguồn.',NATIVE_SUBMIT_DENIED:'Chưa có quyền ghi sổ kiểm kê native.',CONTENT_CHANGED:'Nội dung đã đổi; cần đọc lại/đếm lại theo quy trình.',EVIDENCE_CHANGED:'Bằng chứng đã đổi hoặc chưa đủ; cần cập nhật đúng nguồn.',COUNT_BELOW_HOLDS:'Lượng đếm thấp hơn hàng đang giữ; xử lý giữ chỗ trước khi duyệt.',INCOMPLETE_CONTENT:'Chưa đọc đủ nội dung.'};
        const identity=`<p>Công việc: ${e(d.work_order_title)}<br>Phiếu kiểm kê: ${e(d.reconciliation)} · Người lập: ${e(d.count_maker)}${d.recounted_by?'<br>Người đếm lại: '+e(d.recounted_by):''}</p>`;
        const evidenceNote=`<p>Bằng chứng đang gắn: ${d.evidence.length?d.evidence.map(row=>e(row.file_name)+' · tệp riêng tư').join('; '):'Chưa có trên hồ sơ; chọn tệp riêng tư đã đính kèm đúng phiếu bên dưới.'}</p>`;
        const note='<p>Số theo phiếu khác tồn hiện tại. Duyệt mới ghi chênh lệch vào sổ kho; không nhập chênh lệch thay số thực đếm. Bằng chứng phải đúng phiếu. Server kiểm lại phiên bản, hàng giữ chỗ và người duyệt khi ghi.</p>';
        display(approve&&!d.can_approve?d.approval_blockers.map(code=>labels[code]||'Chưa đủ điều kiện duyệt.').join(' '):recount?'Nhập số đếm lại của mọi dòng, kể cả0 nếu đếm không còn hàng. Để trống là chưa đếm; không sửa ID dòng nguồn.':'Đã đọc nội dung kiểm kê. Kiểm số đếm và bằng chứng trước khi gửi.',identity+table+evidenceNote+note);
      }catch(_){if(id===turn){snapshot=null;display('Không đọc đủ nội dung kiểm kê theo quyền hiện tại. Tải lại hoặc chọn đúng nguồn; chưa thể gửi.');}}
    };
    for(const name of ['binding_hash','expected_modified','expected_revision']){const f=dialog.get_field(name);if(f)f.df.read_only=1;}
    if(expectedWO)source.get_query=()=>({filters:{[recount?'work_order':'custom_shd_work_order']:expectedWO}});
    source.df.onchange=load;source.$input?.on?.('input.shd_stock_source',()=>{++turn;snapshot=null;display('Nguồn đang thay đổi; chọn lại để đọc đủ nội dung.');});
    const q=dialog.get_field('quantities');if(q){q.df.onchange=lock;for(const field of q.df.fields||[])if(field.fieldname==='quantity')field.onchange=lock;dialog.$body?.on?.('change input','[data-fieldname="quantities"] input',()=>lock());}
    load();
    return {apply(payload){if(!snapshot||!usable()||payload[key]!==source.get_value()||payload[key]!==(recount?snapshot.review_source.name:snapshot.reconciliation))return false;if(recount&&!validCounts(payload.quantities))return false;if(!approve&&!validEvidence(payload.evidence_refs))return false;if(approve)payload.evidence_refs=snapshot.evidence.map(row=>({file:row.name}));for(const [key,value] of Object.entries({binding_hash:snapshot.binding_hash,expected_modified:snapshot.native_modified,expected_revision:snapshot.review_source?.revision,work_order_id:snapshot.work_order_id}))if(dialog.get_field(key)&&value!=null)payload[key]=value;return true;}};
  }
  function bindCountInput(dialog) {
    const table=dialog.get_field('counts'),work=dialog.get_field('work_order_id');
    let snapshot=null,turn=0;
    const e=v=>frappe.utils.escape_html(String(v??'')),n=v=>window.shd_c_ui?.number(v)??(v==null?'Chưa xác định':Number(v).toLocaleString('vi-VN',{maximumFractionDigits:6}));
    const normalized=rows=>(Array.isArray(rows)?rows:[]).map(row=>({item:row.item||'',warehouse:row.warehouse||'',quantity:String(row.quantity??'').trim().replace(',','.')}));
    const signature=(wo,rows)=>JSON.stringify({work_order_id:wo,counts:normalized(rows)});
    const show=(message,body='')=>dialog.get_field('shd_count_preview')?.$wrapper?.html(`<button type="button" class="btn btn-default shd-count-preview">Đối chiếu số đếm</button><p role="status" aria-live="polite">${e(message)}</p>${body}`);
    const invalidate=()=>{++turn;snapshot=null;dialog.get_primary_btn().prop('disabled',true);show('Nhập đủ vật tư, kho và số thực đếm; bấm Đối chiếu số đếm trước khi lưu nháp. Để trống khác với đã đếm bằng0.');};
    const preview=async()=>{
      const id=++turn,wo=work.get_value(),rows=normalized(table.get_value()),fingerprint=signature(wo,rows);snapshot=null;dialog.get_primary_btn().prop('disabled',true);
      if(!wo||!rows.length){show('Chọn công việc và thêm ít nhất một dòng kiểm kê.');return;}
      show('Đang đọc tồn và đơn vị theo quyền hiện tại…');
      try {
        const response=await frappe.call({method:'smart_helpdesk.stock_queries.preview_stock_count',type:'POST',args:{work_order_id:wo,counts:rows}});
        if(id!==turn||signature(work.get_value(),table.get_value())!==fingerprint)return;
        const d=response.message?.data;
        if(d?.source?.name!==wo||d.source.doctype!=='SHD Work Order'||!Array.isArray(d.lines)||d.lines.length!==rows.length)throw Error('Source changed');
        const issueLabels={INCOMPLETE_SOURCE:'Chưa chọn đủ vật tư/kho',DUPLICATE_ROW:'Trùng vật tư và kho',UNSUPPORTED_ITEM:'Vật tư ngoài loại hỗ trợ của luồng này',UNCOUNTED:'Chưa nhập số đếm hợp lệ',NEGATIVE_COUNT:'Số đếm không thể âm',WHOLE_NUMBER_REQUIRED:'Đơn vị này yêu cầu số nguyên',REVIEW_PENDING:'Nguồn đang có kiểm kê chờ xử lý'};
        const body=`<p>Công việc: ${e(d.work_order_title)}</p><div class="shd-cmp-table" tabindex="0" aria-label="Đối chiếu số đếm trước lưu nháp; có thể cuộn ngang"><table><caption>Kiểm tra từng dòng số đếm</caption><thead><tr>${['Vật tư / kho','Đơn vị','Tồn lúc đối chiếu','Thực đếm','Chênh lệch','Đang giữ','Kết quả'].map(v=>`<th scope="col">${e(v)}</th>`).join('')}</tr></thead><tbody>${d.lines.map(row=>`<tr><td>${e(row.item_name||row.item)}<br>${e(row.warehouse)}</td><td>${e(row.uom||'Chưa xác định')}</td><td>${e(n(row.actual_qty))}</td><td>${e(n(row.counted_qty))}</td><td>${e(n(row.difference))}</td><td>${e(n(row.held_qty))}</td><td>${e(row.problems.length?row.problems.map(code=>issueLabels[code]||'Chưa hợp lệ').join('; '):row.below_holds?'Số đếm dưới giữ chỗ; xử lý giữ chỗ trước duyệt':'Đủ dữ liệu lưu nháp')}</td></tr>`).join('')}</tbody></table></div><p>Lưu nháp chưa điều chỉnh tồn. Đây là tồn tại lúc đối chiếu, không phải mốc chốt kiểm kê; server kiểm lại khi lưu. Số đếm nhỏ hơn giữ chỗ vẫn là kết quả đếm, nhưng cần xử lý cam kết trước duyệt.</p>`;
        if(d.can_create_draft){snapshot={fingerprint,wo,rows};dialog.get_primary_btn().prop('disabled',false);}
        show(d.can_create_draft?'Đã đối chiếu; kiểm lại số thực đếm và căn cứ trước lưu nháp.':'Chưa đủ dữ liệu để lưu; sửa các dòng được chỉ ra và đối chiếu lại.',body);
      }catch(_){if(id===turn){snapshot=null;dialog.get_primary_btn().prop('disabled',true);show('Không đọc đủ tồn hoặc đơn vị trong quyền hiện tại. Chọn đúng nguồn và đối chiếu lại; chưa thể lưu.');}}
    };
    work.df.onchange=invalidate;table.df.onchange=invalidate;table.df.on_add_row=invalidate;
    for(const f of table.df.fields||[])f.onchange=invalidate;
    dialog.$body?.on?.('input change','[data-fieldname="counts"] input,[data-fieldname="work_order_id"] input',invalidate);
    dialog.$body?.on?.('click','.shd-count-preview',preview);
    invalidate();
    return {apply(payload){if(!snapshot||signature(payload.work_order_id,payload.counts)!==snapshot.fingerprint||signature(work.get_value(),table.get_value())!==snapshot.fingerprint)return false;payload.counts=snapshot.rows.map(row=>({...row}));return true;}};
  }
  function bindMaterialPlanWarehouses(dialog,options) {
    const work=dialog.get_field('work_order_id'),table=dialog.get_field('requirements');
    if(!work||!table)return {apply:()=>false};
    let turn=0,snapshot=null;
    const e=v=>frappe.utils.escape_html(String(v??''));
    const show=text=>dialog.get_field('shd_plan_warehouses')?.$wrapper?.html(`<button type="button" class="btn btn-default shd-plan-warehouses">Đọc lại kho được phép</button><p role="status" aria-live="polite">${e(text)}</p><p>Số lượng là lượng dự kiến dùng thực tế, không phải đơn giá. Vật tư mang dự phòng được ghi ở bước giữ chỗ; khai kế hoạch chưa xuất hàng.</p>`);
    const setChoices=rows=>{
      const choices=[{value:'',label:'Chọn kho được phép'},...rows.map(r=>({value:r.name,label:r.title===r.name?r.name:`${r.title} · ${r.name}`}))];
      const field=table.df.fields.find(f=>f.fieldname==='warehouse');field.options=choices;
      table.grid?.update_docfield_property?.('warehouse','options',choices);
      table.grid?.refresh?.();
    };
    const load=async()=>{
      const name=work.get_value(),id=++turn;snapshot=null;setChoices([]);dialog.get_primary_btn().prop('disabled',true);
      if(!name||(options.work_order_id&&name!==options.work_order_id)){show('Chọn đúng công việc trước khi đọc kho.');return;}
      show('Đang đọc các kho đã có quyền nghiệp vụ…');
      try{
        const d=(await frappe.call({method:'smart_helpdesk.stock_queries.get_material_plan_warehouses',type:'POST',args:{work_order_id:name}})).message?.data;
        if(id!==turn||work.get_value()!==name)return;
        if(d?.source?.doctype!=='SHD Work Order'||d.source.name!==name||!Array.isArray(d.warehouses)||!d.complete||!d.can_declare||!d.warehouses.length)throw Error('Unavailable planning source');
        snapshot={name,warehouses:d.warehouses.map(r=>r.name)};setChoices(d.warehouses);
        show(`Có ${d.warehouses.length} kho phù hợp trong quyền hiện tại. Chọn kho và nhập lượng dự kiến sử dụng; kiểm lại trước khi gửi.`);
        dialog.get_primary_btn().prop('disabled',false);
      }catch(_){if(id===turn){show('Chưa đọc được kho phù hợp hoặc công việc không còn chờ lập kế hoạch. Không thể gửi; đọc lại nguồn hoặc nhờ người phụ trách kiểm quyền kho cụ thể.');}}
    };
    work.df.onchange=load;
    dialog.$body?.on?.('click','.shd-plan-warehouses',load);load();
    return {apply(payload){
      const rows=payload.requirements;
      if(!snapshot||payload.work_order_id!==snapshot.name||work.get_value()!==snapshot.name||!Array.isArray(rows)||!rows.length)return false;
      return rows.every(row=>{
        const quantity=String(row.quantity??'').trim().replace(',','.');
        if(!snapshot.warehouses.includes(row.warehouse)||!row.item||!/^\d+(\.\d+)?$/.test(quantity)||Number(quantity)<=0||!Number.isFinite(Number(quantity)))return false;
        row.quantity=quantity;return true;
      });
    }};
  }
  function bindMaterialInput(dialog,command,options) {
    let snapshot=null,turn=0;
    const keys=['work_order_id','item','warehouse'],values=()=>Object.fromEntries(keys.map(k=>[k,dialog.get_value(k)||''])),signature=v=>JSON.stringify(keys.map(k=>v[k]||''));
    const e=v=>frappe.utils.escape_html(String(v??'')),n=v=>window.shd_c_ui?.number(v)??Number(v).toLocaleString('vi-VN');
    const amount=v=>String(v??'').trim().replace(',','.');
    const valid=v=>Boolean(snapshot&&snapshot.data.eligible&&signature(values())===snapshot.signature&&amount(v)!==''&&Number.isFinite(Number(amount(v)))&&Number(amount(v))>0&&(!snapshot.data.whole_number||Number.isInteger(Number(amount(v))))&&(snapshot.data.max_quantity==null||Number(amount(v))<=Number(snapshot.data.max_quantity)));
    const lock=()=>{
      const value=amount(dialog.get_value('quantity')),d=snapshot?.data;let message='Đọc nguồn trước khi gửi.';
      if(d?.eligible){if(value==='')message='Chưa nhập số lượng.';else if(!Number.isFinite(Number(value))||Number(value)<=0)message='Số lượng phải là số lớn hơn0.';else if(d.whole_number&&!Number.isInteger(Number(value)))message=`Nhập số nguyên theo đơn vị ${d.uom}.`;else if(d.max_quantity!=null&&Number(value)>Number(d.max_quantity))message=`Chỉ còn giữ thêm tối đa ${n(d.max_quantity)} ${d.uom}.`;else message='Số lượng hợp lệ; kiểm thời hạn và nguồn trước khi gửi.';}
      dialog.get_primary_btn().prop('disabled',!valid(dialog.get_value('quantity')));
      dialog.get_field('shd_material_input')?.$wrapper?.find?.('.shd-material-quantity-status').text(message);
    };
    const show=(message,body='')=>dialog.get_field('shd_material_input')?.$wrapper?.html(`<button type="button" class="btn btn-default shd-material-input">Đọc vật tư và lượng hợp lệ</button><p role="status" aria-live="polite">${e(message)}</p>${body}<p class="shd-material-quantity-status" role="status" aria-live="polite"></p>`);
    const invalidate=()=>{++turn;snapshot=null;lock();show('Chọn công việc, vật tư và kho rồi đọc nguồn. Chưa xác định lượng không được coi là0.');};
    const load=async()=>{
      const args=values(),stamp=signature(args),id=++turn;snapshot=null;lock();
      if(keys.some(k=>!args[k])||(options.work_order_id&&args.work_order_id!==options.work_order_id)){show('Chọn đủ nguồn thuộc công việc đang xem.');return;}
      show('Đang đọc vật tư và tồn theo quyền hiện tại…');
      try {
        const response=await frappe.call({method:'smart_helpdesk.stock_queries.get_material_input_context',type:'POST',args:{...args,mode:command}}),d=response.message?.data;
        if(id!==turn||signature(values())!==stamp)return;
        if(d?.source?.name!==args.work_order_id||d.source.doctype!=='SHD Work Order'||d.item!==args.item||d.warehouse!==args.warehouse||d.mode!==command||!Array.isArray(d.problems)||!d.uom)throw Error('Source mismatch');
        snapshot={signature:stamp,data:d};
        const issues={QUARANTINED_WAREHOUSE:'Kho cách ly không cấp cho công việc',UNSUPPORTED_ITEM:'Vật tư ngoài loại hỗ trợ',REVIEW_PENDING:'Đang có kiểm kê chờ xử lý',DEMAND_ALREADY_EXISTS:'Đã có nhu cầu của vật tư/kho trong công việc; mở nhu cầu hiện có',NO_AVAILABLE_STOCK:'Không còn lượng khả dụng để giữ'};
        show(d.eligible?'Đã đọc nguồn; nhập lượng dương theo đơn vị bên dưới.':d.problems.map(v=>issues[v]||'Nguồn chưa hợp lệ').join('; '),`<p><b>${e(d.item_name||d.item)}</b> · ${e(d.uom)} · ${e(d.warehouse)}</p><p>Tồn thực: ${e(n(d.actual_qty))} · Đang giữ: ${e(n(d.held_qty))} · Khả dụng: ${e(n(d.available_qty))} ${e(d.uom)}.</p><p>${command==='reserve'?`Giữ mới tối đa ${e(n(d.max_quantity))} ${e(d.uom)}; hàng vẫn nằm ở kho này.`:'Nhập tổng nhu cầu của công việc, không nhập lượng mua bù. Hệ thống đối chiếu nguồn khi chuẩn bị đề nghị mua; ghi nhu cầu chưa tạo đơn mua.'}${d.whole_number?' Đơn vị này yêu cầu số nguyên.':''}</p><p>Server kiểm lại tồn, tương thích và quyền khi ghi; đây là số quan sát tại lúc đọc.</p>`);lock();
      }catch(_){if(id===turn){snapshot=null;lock();show('Không đọc đủ nguồn hoặc vật tư chưa có tương thích được duyệt. Chọn lại nguồn; chưa thể gửi.');}}
    };
    for(const key of keys){dialog.get_field(key).df.onchange=invalidate;}
    dialog.$body?.on?.('input change',keys.map(k=>`[data-fieldname="${k}"] input`).join(','),invalidate);
    dialog.get_field('quantity').df.onchange=lock;
    dialog.$body?.on?.('input change','[data-fieldname="quantity"] input',lock);
    dialog.$body?.on?.('click','.shd-material-input',load);invalidate();
    return {apply(payload){if(!valid(payload.quantity)||signature(payload)!==snapshot.signature)return false;payload.quantity=amount(payload.quantity);return true;}};
  }
  function bindEstimatePreview(dialog) {
    let snapshot=null,turn=0;
    const e=v=>frappe.utils.escape_html(String(v??'')),n=v=>window.shd_c_ui?.number(v)??(v==null?'Chưa xác định':Number(v).toLocaleString('vi-VN'));
    const rows=value=>(Array.isArray(value)?value:[]).map(r=>({item:r.item||'',quantity:String(r.quantity??'').trim().replace(',','.'),rate:String(r.rate??'').trim().replace(',','.')}));
    const values=()=>({work_order_id:dialog.get_value('work_order_id')||'',lines:rows(dialog.get_value('lines')),currency:dialog.get_value('currency')||'',expires_at:dialog.get_value('expires_at')||''});
    const stamp=v=>JSON.stringify({work_order_id:v.work_order_id||'',lines:rows(v.lines),currency:v.currency||'',expires_at:v.expires_at||''});
    const show=(message,body='')=>dialog.get_field('shd_estimate_preview')?.$wrapper?.html(`<button type="button" class="btn btn-default shd-estimate-preview">Xem lại dự toán trước khi gửi</button><p role="status" aria-live="polite">${e(message)}</p>${body}`);
    const invalidate=()=>{++turn;snapshot=null;dialog.get_primary_btn().prop('disabled',true);show('Nhập đủ các dòng và hạn hiệu lực, rồi xem lại tổng tiền trước khi gửi cho khách.');};
    const preview=async()=>{
      const args=values(),fingerprint=stamp(args),id=++turn;snapshot=null;dialog.get_primary_btn().prop('disabled',true);
      if(!args.work_order_id||!args.lines.length){show('Chọn công việc và thêm ít nhất một dòng dự toán.');return;}
      show('Đang đối chiếu dự toán theo quyền hiện tại…');
      try{
        const d=(await frappe.call({method:'smart_helpdesk.finance_queries.preview_estimate',type:'POST',args})).message?.data;
        if(id!==turn||stamp(values())!==fingerprint)return;
        if(d?.source?.doctype!=='SHD Work Order'||d.source.name!==args.work_order_id||!Number.isInteger(d.source.revision)||!Array.isArray(d.lines)||d.lines.length!==args.lines.length||d.currency!==args.currency)throw Error('Source mismatch');
        const errors={EXPIRY_REQUIRED:'Chưa chọn hạn hiệu lực hợp lệ',EXPIRY_NOT_FUTURE:'Hạn hiệu lực phải sau thời điểm hiện tại',SCOPE_CLOSED:'Công việc đã đóng phạm vi lập dự toán',ITEM_REQUIRED:'Chưa chọn vật tư / dịch vụ',DUPLICATE_ITEM:'Trùng vật tư / dịch vụ',ITEM_UNAVAILABLE:'Không tìm được vật tư / dịch vụ',ITEM_DISABLED:'Vật tư / dịch vụ đã ngừng sử dụng',QUANTITY_POSITIVE_REQUIRED:'Số lượng phải lớn hơn0',RATE_NONNEGATIVE_REQUIRED:'Đơn giá phải là số không âm'};
        const date=window.shd_c_ui?.date(d.expires_at)||d.expires_at||'Chưa xác định';
        const body=`<p><b>${e(d.work_order_title)}</b></p><div class="shd-cmp-table" tabindex="0" aria-label="Dòng dự toán trước khi gửi; có thể cuộn ngang"><table><caption>Dự toán sẽ gửi khách</caption><thead><tr>${['Vật tư / dịch vụ','Đơn vị','Số lượng','Giá bán (VND / đơn vị)','Thành tiền (VND)','Kiểm tra'].map(v=>`<th scope="col">${e(v)}</th>`).join('')}</tr></thead><tbody>${d.lines.map(r=>`<tr><td>${e(r.item_name||r.item)}</td><td>${e(r.uom||'Chưa xác định')}</td><td>${e(n(r.quantity))}</td><td>${e(n(r.rate))}</td><td>${e(n(r.amount))}</td><td>${e(r.problems.length?r.problems.map(x=>errors[x]||'Chưa hợp lệ').join('; '):'Hợp lệ')}</td></tr>`).join('')}</tbody></table></div><p><b>Tổng dự toán: ${e(n(d.total))} VND</b> · Hạn hiệu lực: ${e(date)} (giờ site).</p><p>${e(d.problems.map(x=>errors[x]||'Chưa hợp lệ').join('; '))}</p><p>Giá bán, không phải giá vốn. Bản minh họa VND chưa bao gồm thuế; làm tròn từng dòng theo cấu hình đã kiểm. ${d.current_estimate?'Gửi bản này sẽ thay dự toán hiện tại; khách phải quyết định lại bản mới.':'Gửi sẽ tạo dự toán chờ khách quyết định; chưa tạo khoản phí hoặc hóa đơn.'}</p>`;
        if(dialog.get_field('expected_revision'))await dialog.set_value('expected_revision',d.source.revision);
        if(d.can_propose){snapshot={fingerprint,args,revision:d.source.revision};dialog.get_primary_btn().prop('disabled',false);}
        show(d.can_propose?'Đã đối chiếu; kiểm tổng tiền và hạn trước khi gửi.':'Chưa thể gửi; sửa các mục được chỉ ra và xem lại.',body);
      }catch(_){if(id===turn){snapshot=null;dialog.get_primary_btn().prop('disabled',true);show('Không đọc đủ nguồn hoặc cấu hình tiền tệ chưa sẵn sàng. Đọc lại dự toán trước khi gửi.');}}
    };
    for(const key of ['work_order_id','lines','currency','expires_at'])dialog.get_field(key).df.onchange=invalidate;
    for(const f of dialog.get_field('lines').df.fields||[])f.onchange=invalidate;
    dialog.$body?.on?.('input change','[data-fieldname="lines"] input,[data-fieldname="work_order_id"] input,[data-fieldname="expires_at"] input',invalidate);
    dialog.$body?.on?.('click','.shd-estimate-preview',preview);invalidate();
    bindEstimatePrices(dialog,invalidate);
    return {apply(payload){if(!snapshot||stamp(payload)!==snapshot.fingerprint||stamp(values())!==snapshot.fingerprint)return false;payload.lines=snapshot.args.lines.map(r=>({...r}));payload.expected_revision=snapshot.revision;return true;}};
  }
  function bindEstimatePrices(dialog,invalidate) {
    const list=dialog.get_field('shd_selling_price_list'),note=dialog.get_field('shd_price_status');
    if(!list||!note)return;
    let turn=0,loadingLists=0,applying=false;const filled=new Map();
    const writeRates=rows=>{const field=dialog.get_field('lines'),current=field.get_value()||[];applying=true;try{rows.forEach((row,index)=>{if(current[index])current[index].rate=row.rate;});field.grid?.refresh?.();for(const row of field.grid?.grid_rows||[])row.refresh_field?.('rate');}finally{applying=false;}invalidate();};
    const escape=v=>frappe.utils.escape_html(String(v??''));
    const show=message=>note.$wrapper.html(`<button type="button" class="btn btn-default shd-estimate-prices">Tra giá bán cho dòng còn trống</button><p role="status" aria-live="polite">${escape(message)}</p>`);
    const signature=()=>JSON.stringify([dialog.get_value('work_order_id'),dialog.get_value('shd_selling_price_list'),(dialog.get_value('lines')||[]).map(r=>[r.item,String(r.quantity??''),String(r.rate??'')])]);
    const lookup=async()=>{
      if(applying)return;
      const id=++turn,wo=dialog.get_value('work_order_id'),priceList=dialog.get_value('shd_selling_price_list');
      if(!wo||!priceList){show('Chọn bảng giá bán có quyền đọc để gợi ý giá. Không có bảng giá phù hợp thì nhập giá thỏa thuận; không lấy giá vốn thay giá bán.');return;}
      const original=(dialog.get_value('lines')||[]).map(r=>({...r}));
      // Only discard a previous automatic value when its pricing context changes.
      let cleared=false;
      original.forEach((row,index)=>{const old=filled.get(index),context=JSON.stringify([wo,priceList,row.item,String(row.quantity??'')]);if(old&&String(row.rate??'')===old.rate&&context!==old.context){row.rate='';filled.delete(index);cleared=true;}});
      if(cleared)writeRates(original);
      const stamp=signature(),updates=(dialog.get_value('lines')||[]).map(r=>({...r})),messages=[];let changed=false;
      const eligible=updates.map((row,index)=>({row,index})).filter(({row})=>row.item&&Number(String(row.quantity??'').replace(',','.'))>0&&(row.rate==null||String(row.rate).trim()===''));
      if(!eligible.length){show('Giá đã nhập được giữ nguyên. Giá gợi ý không thay giá thỏa thuận; xem lại tổng trước khi gửi.');return;}
      if(eligible.length>20){show('Tra tối đa 20 dòng mỗi lượt; chưa tự điền. Thu gọn dự toán hoặc nhập giá thỏa thuận.');return;}
      show('Đang tra bảng giá bán theo vật tư, khách hàng, đơn vị, số lượng và hiệu lực…');
      for(const {row,index} of eligible){
        try{
          const quantity=String(row.quantity).replace(',','.');
          const history=priceList==='@approved';
          const d=(await frappe.call({method:history?'smart_helpdesk.finance_queries.suggest_estimate_history':'smart_helpdesk.finance_queries.suggest_estimate_price',type:'POST',args:{work_order_id:wo,...(history?{}:{price_list:priceList}),item:row.item,quantity}})).message?.data;
          if(id!==turn||signature()!==stamp)return;
          if(d?.work_order_id!==wo||d.item!==row.item||d.price_list!==priceList||Number(d.quantity)!==Number(quantity)||d.currency!=='VND')throw Error('Price context mismatch');
          if(d.reason==='FOUND'&&d.rate!==null&&String(d.rate).trim()!==''&&Number.isFinite(Number(d.rate))&&Number(d.rate)>=0&&d.source){row.rate=String(d.rate);changed=true;filled.set(index,{rate:row.rate,context:JSON.stringify([wo,priceList,row.item,String(row.quantity??'')])});messages.push(`${row.item}: ${window.shd_c_ui.money(d.rate,'VND')} / ${d.uom}; ${history?'tham khảo dự toán đã duyệt':'bảng giá'}, nguồn ${d.source}${d.valid_upto?' · hạn '+window.shd_c_ui.date(d.valid_upto):''}`);}
          else {const reasons={NO_APPLICABLE_PRICE:'chưa có giá đúng điều kiện',AMBIGUOUS_PRICE:'nhiều giá cùng phù hợp, cần kiểm bảng giá',PRICE_READ_UNAVAILABLE:'chưa có quyền đọc đầy đủ giá',PRICE_LIST_INCOMPLETE:'danh sách giá vượt giới hạn',PRICE_CONTEXT_UNSUPPORTED:'bảng giá hoặc vật tư không phù hợp'};messages.push(`${row.item}: ${reasons[d.reason]||'chưa xác định được giá'} — giữ trống để bạn quyết định.`);}
        }catch(_){if(id!==turn)return;messages.push(`${row.item}: không đọc được giá, chưa tự điền.`);}
      }
      if(id!==turn||signature()!==stamp)return;
      if(changed)writeRates(updates);
      show(messages.join(' · ')+' Giá gợi ý chưa phải khách đã duyệt; kiểm lại trước khi gửi.');
    };
    const loadLists=async()=>{
      const id=++loadingLists,wo=dialog.get_value('work_order_id');++turn;
      list.df.options=[{value:'',label:'Chọn bảng giá bán'}];list.refresh?.();
      if(!wo)return;
      try{
        const d=(await frappe.call({method:'smart_helpdesk.finance_queries.get_estimate_price_lists',type:'POST',args:{work_order_id:wo}})).message?.data;
        if(id!==loadingLists||dialog.get_value('work_order_id')!==wo)return;
        if(d?.work_order_id!==wo||!Array.isArray(d.lists))throw Error('Incomplete lists');
        const available=d.complete?d.lists:[];
        list.df.options=[{value:'',label:'Không tự lấy giá — nhập giá thỏa thuận'},{value:'@approved',label:'Tham khảo dự toán đã duyệt cùng khách và địa điểm'},...available.map(r=>({value:r.name,label:r.name+' · '+r.currency}))];list.refresh?.();list.$input?.attr('aria-label','Nguồn giá bán tham khảo');
        const selected=(available.some(r=>r.name===d.default)?d.default:null)||(available.length===1?available[0].name:'@approved');await dialog.set_value('shd_selling_price_list',selected);
        show('Tự gợi ý giá cho ô trống từ nguồn đã chọn. Giá từ dự toán cũ chỉ là tham khảo, chưa phải khách duyệt cho ca mới. Giá đã nhập được giữ nguyên.');
        lookup();
      }catch(_){if(id===loadingLists)show('Chưa đọc đủ bảng giá bán. Không tự chọn giá hoặc cấp quyền; nhập giá thỏa thuận nếu đã có căn cứ.');}
    };
    const wrap=(field,after)=>{const before=field.df.onchange;field.df.onchange=function(...args){before?.apply(this,args);if(!applying)Promise.resolve().then(after);};};
    wrap(dialog.get_field('work_order_id'),loadLists);list.df.onchange=lookup;
    for(const field of dialog.get_field('lines').df.fields||[])if(['item','quantity','rate'].includes(field.fieldname))wrap({df:field},lookup);
    dialog.$body?.on?.('click','.shd-estimate-prices',lookup);loadLists();
  }
  function bindChargePreview(dialog,current,options) {
    let snapshot=null,turn=0,sourceTurn=0,observedStamp=null;
    const f=k=>dialog.get_field(k),e=v=>frappe.utils.escape_html(String(v??'')),num=v=>String(v??'').trim().replace(',','.'),n=v=>window.shd_c_ui?.number(v)??(v==null?'Chưa xác định':Number(v).toLocaleString('vi-VN'));
    const canonical=v=>({work_order_id:v.work_order_id||'',source_type:v.source_type||'',source_name:v.source_name||'',item:v.source_type==='Time'?(v.service_item||v.item||''):'',billing_policy:v.billing_policy||'',labor_cost_rate:v.source_type==='Time'?num(v.labor_cost_rate):'',reason:String(v.reason||'')});
    const values=()=>Object.fromEntries(['work_order_id','source_type','source_name','service_item','billing_policy','labor_cost_rate','reason'].map(k=>[k,dialog.get_value(k)]));
    const stamp=v=>JSON.stringify(canonical(v));
    const show=(message,body='')=>f('shd_charge_preview')?.$wrapper?.html(`<button type="button" class="btn btn-default shd-charge-preview">Đối chiếu nguồn và khoản phí</button><p role="status" aria-live="polite">${e(message)}</p>${body}`);
    const invalidate=(force=false)=>{const next=stamp(values());if(force!==true&&next===observedStamp)return;observedStamp=next;++turn;snapshot=null;dialog.get_primary_btn().prop('disabled',true);show('Chọn đúng nguồn, chính sách và căn cứ rồi đối chiếu trước khi ghi phí.');};
    const mode=()=>{
      const time=dialog.get_value('source_type')==='Time';f('service_item').df.hidden=!time;f('service_item').refresh?.();f('labor_cost_rate').df.hidden=!time;f('labor_cost_rate').df.reqd=time;f('labor_cost_rate').refresh?.();f('reason').df.reqd=time||['Warranty','Goodwill'].includes(dialog.get_value('billing_policy'));f('reason').refresh?.();
      for(const k of ['service_item','labor_cost_rate','reason'])f(k).$input?.attr('aria-label',f(k).df.label||'');
    };
    const loadSources=async()=>{
      const wo=dialog.get_value('work_order_id'),type=dialog.get_value('source_type'),id=++sourceTurn;invalidate();mode();await dialog.set_value('source_name','');await dialog.set_value('item','');await dialog.set_value('rate','');
      if(!wo||!type)return;
      try{
        const d=(await frappe.call({method:'smart_helpdesk.finance_queries.get_charge_sources',type:'POST',args:{work_order_id:wo,source_type:type}})).message?.data;
        if(id!==sourceTurn||dialog.get_value('work_order_id')!==wo||dialog.get_value('source_type')!==type)return;
        if(d?.work_order_id!==wo||d.source_type!==type||!d.complete||!Array.isArray(d.sources))throw Error('Incomplete source list');
        f('source_name').df.options=[{value:'',label:'Chọn nguồn chưa đối soát'},...d.sources.map(r=>({value:r.source.name,label:`${r.label} · ${n(r.quantity)} ${r.uom} · ${window.shd_c_ui?.date(r.created_at)||r.created_at} · ${r.source.name}`}))];f('source_name').refresh?.();
        const wanted=current&&((type==='Material'&&current.doctype==='SHD Material Use')||(type==='Time'&&current.doctype==='SHD Time Log'))?current.name:null;
        await dialog.set_value('source_name',d.sources.some(r=>r.source.name===wanted)?wanted:d.sources.length===1?d.sources[0].source.name:'');
        if(!d.sources.length)show('Chưa có nguồn chưa đối soát trong công việc này. Nguồn đã đối soát không được chào để ghi lần hai.');
      }catch(_){if(id===sourceTurn){f('source_name').df.options=[{value:'',label:'Chưa đọc được nguồn'}];f('source_name').refresh?.();show('Không đọc đủ danh sách nguồn trong quyền hiện tại. Chọn đúng công việc hoặc tải lại; chưa thể ghi phí.');}}
    };
    const preview=async()=>{
      const args=canonical(values()),fingerprint=stamp(values()),id=++turn;observedStamp=fingerprint;snapshot=null;dialog.get_primary_btn().prop('disabled',true);
      if(!args.work_order_id||!args.source_name){show('Chọn công việc và nguồn chưa đối soát trước.');return;}
      show('Đang đối chiếu lượng thực tế, giá vốn và căn cứ tính phí…');
      try{
        const d=(await frappe.call({method:'smart_helpdesk.finance_queries.preview_charge',type:'POST',args})).message?.data;
        if(id!==turn||stamp(values())!==fingerprint)return;
        if(d?.work_order?.name!==args.work_order_id||d.source?.name!==args.source_name||d.source_type!==args.source_type||d.source.doctype!==(args.source_type==='Material'?'SHD Material Use':'SHD Time Log')||d.billing_policy!==args.billing_policy)throw Error('Source mismatch');
        await dialog.set_value('item',d.item||'');await dialog.set_value('rate',d.recommended_rate??'');
        const issue={SOURCE_STATUS_INVALID:'Nguồn chưa ở trạng thái hợp lệ',WORK_ORDER_TERMINAL:'Công việc đã đóng',OPERATE_DENIED:'Chỉ có quyền xem, chưa có quyền đối soát nguồn này',SOURCE_ALREADY_RECONCILED:'Nguồn đã được đối soát; không ghi phí lần hai',SERVICE_ITEM_REQUIRED:'Chọn dịch vụ không quản lý tồn kho cho giờ công',ITEM_UNAVAILABLE:'Chưa đọc được vật tư nguồn',BILLABLE_QUANTITY_REQUIRED:'Nguồn chưa có lượng tính phí lớn hơn 0',LABOR_COST_REQUIRED:'Nhập giá vốn giờ công không âm',COST_UNCONFIRMED:'Chưa xác nhận đủ giá vốn',REASON_REQUIRED:'Ghi lý do chính sách hoặc cơ sở phân bổ giá vốn',CURRENT_APPROVAL_REQUIRED:'Cần dự toán hiện hành đã duyệt và còn hợp lệ',ITEM_NOT_APPROVED:'Dịch vụ/vật tư chưa có trong dự toán được duyệt',APPROVED_QUANTITY_EXCEEDED:'Lượng nguồn vượt phần còn được tính phí theo dự toán',NOT_INCLUDED_IN_ENTITLEMENT:'Nguồn này chưa được xác nhận trong quyền lợi bảo hành',MANAGER_REQUIRED:'Hỗ trợ miễn phí cần thẩm quyền quản lý',POLICY_REQUIRED:'Chọn chính sách phí',CURRENCY_UNSUPPORTED:'Bản minh họa hiện chỉ hỗ trợ VND'};
        const money=v=>n(v)+' '+(d.currency||'(chưa rõ tiền tệ)');
        const body=`<p><b>${e(d.work_order_title)}</b> · Nguồn: ${e(d.source.name)}</p><p><b>${e(d.item_name||'Chưa chọn dịch vụ')}</b> · Lượng tính phí: ${e(n(d.quantity))} ${e(d.uom||'')}.</p>${d.source_type==='Time'?`<p>Giờ thực tế: ${e(n(d.actual_hours))}; giờ tính khách: ${e(n(d.quantity))}. Giá vốn dựa trên giờ thực tế, không phải giờ tính khách.</p>`:''}<div class="shd-cmp-table" tabindex="0" aria-label="Đối chiếu giá vốn và giá bán; có thể cuộn ngang"><table><caption>Giá vốn nguồn và tiền tính khách</caption><thead><tr><th scope="col">Giá vốn nguồn</th><th scope="col">Giá bán theo chính sách / đơn vị</th><th scope="col">Tiền tính khách trước làm tròn hóa đơn</th></tr></thead><tbody><tr><td>${e(money(d.cost))}</td><td>${e(money(d.recommended_rate))}</td><td>${e(money(d.fee_value_unrounded))}</td></tr></tbody></table></div><p>Dự toán: ${e(d.estimate?.name||'Chưa có')} · Lượng đã tính phí cho vật tư/dịch vụ này: ${e(n(d.already_billable_quantity))} / ${e(n(d.approved_quantity))} ${e(d.uom||'')}.</p><ul>${d.policies.map(p=>`<li>${e(statusLabel(p.value))}: ${e(p.allowed?'Có căn cứ theo nguồn đang xem':p.problems.map(x=>issue[x]||x).join('; '))}</li>`).join('')}</ul>${d.existing_charge?`<p><a href="/desk/shd-charge/${encodeURIComponent(d.existing_charge.name)}">Mở khoản phí đã có</a></p>`:''}<p>Đối soát ghi nhận nguồn phí và giá vốn; chưa lập hóa đơn hoặc thu tiền. Server kiểm lại nguồn, chính sách và duyệt hiện hành khi ghi.</p>`;
        if(d.can_reconcile){snapshot={fingerprint,args,data:d};dialog.get_primary_btn().prop('disabled',false);}
        show(d.can_reconcile?'Đã đối chiếu; kiểm chính sách, giá vốn và giá bán trước khi ghi.':d.problems.map(x=>issue[x]||'Chưa đủ căn cứ để ghi').join('; '),body);
      }catch(_){if(id===turn){snapshot=null;dialog.get_primary_btn().prop('disabled',true);show('Không đọc đủ nguồn hoặc căn cứ tài chính. Đối chiếu lại trước khi ghi phí.');}}
    };
    f('work_order_id').df.onchange=loadSources;f('source_type').df.onchange=loadSources;
    for(const k of ['source_name','service_item','labor_cost_rate','reason'])f(k).df.onchange=invalidate;
    f('billing_policy').df.onchange=()=>{mode();invalidate();};
    // Input immediately locks submission; delayed Frappe onchange for the same committed values must not erase a fresh preview.
    dialog.$body?.on?.('input','[data-fieldname="labor_cost_rate"] input,[data-fieldname="reason"] textarea,[data-fieldname="service_item"] input',()=>invalidate(true));
    f('service_item').get_query=()=>({filters:{disabled:0,is_stock_item:0}});
    dialog.$body?.on?.('click','.shd-charge-preview',preview);loadSources();
    return {apply(payload){if(!snapshot||stamp(payload)!==snapshot.fingerprint||stamp(values())!==snapshot.fingerprint||payload.item!==snapshot.data.item||num(payload.rate)!==num(snapshot.data.recommended_rate))return false;payload.rate=snapshot.data.recommended_rate;payload.item=snapshot.data.item;if(snapshot.args.source_type==='Time')payload.labor_cost_rate=snapshot.args.labor_cost_rate;else delete payload.labor_cost_rate;delete payload.work_order_id;delete payload.service_item;return true;}};
  }
  function bindPurchasePreparation(dialog,command,current,options) {
    let snapshot=null,turn=0,seen=null;
    const f=k=>dialog.get_field(k),num=v=>String(v??'').trim().replace(',','.'),keys=['demand','supplier','rate','delivery_date','reason'];
    const values=()=>Object.fromEntries(keys.map(k=>[k,dialog.get_value(k)]));
    const canonical=v=>({demand:v.demand||'',supplier:v.supplier||'',rate:num(v.rate),delivery_date:v.delivery_date||'',reason:command==='prepare_supplementary_purchase'?String(v.reason||''):''});
    const stamp=v=>JSON.stringify(canonical(v)),e=v=>frappe.utils.escape_html(String(v??'')),n=v=>window.shd_c_ui?.number(v)??(v==null?'Chưa xác định':Number(v).toLocaleString('vi-VN'));
    const show=(msg,body='')=>f('shd_purchase_prepare')?.$wrapper?.html(`<button type="button" class="btn btn-default shd-purchase-prepare">Xem lại phần cần mua</button><p role="status" aria-live="polite">${e(msg)}</p>${body}`);
    const invalidate=(force=false)=>{const next=stamp(values());if(force!==true&&next===seen)return;seen=next;++turn;snapshot=null;dialog.get_primary_btn().prop('disabled',true);show('Chọn nguồn, nhà cung cấp, đơn giá và ngày giao rồi xem lại trước khi tạo đơn nháp.');};
    const preview=async()=>{
      const args=canonical(values()),fingerprint=stamp(values()),id=++turn;seen=fingerprint;snapshot=null;dialog.get_primary_btn().prop('disabled',true);show('Đang đọc phần còn phải mua theo phân bổ và cam kết đang mở…');
      try {
        const d=(await frappe.call({method:'smart_helpdesk.purchase_queries.preview_purchase_preparation',type:'POST',args:{...args,mode:command==='prepare_purchase_order'?'Primary':'Supplement'}})).message?.data;
        if(id!==turn||stamp(values())!==fingerprint)return;
        if(d?.source?.doctype!=='SHD Demand'||d.source.name!==args.demand||d.source.revision!==Number(dialog.get_value('expected_revision'))||d.mode!==(command==='prepare_purchase_order'?'Primary':'Supplement')||d.work_order_id!==(options.work_order_id||current?.work_order||d.work_order_id)||d.currency_basis!=='native-draft-default-estimate'||d.tax_policy!=='not-included-preview')throw Error('Source mismatch');
        const issue={OPERATE_DENIED:'Chưa có quyền chuẩn bị mua trên nguồn này',DEMAND_TERMINAL:'Nhu cầu đã kết thúc',ALLOCATION_UNKNOWN:'Chưa đối chiếu được phân bổ',PRIMARY_NOT_READY:'Cần đề nghị mua chưa gắn đơn mua',REQUISITION_CHANGED:'Lượng trên đề nghị mua vượt phần còn phải mua; cần kiểm lại nguồn',DRAFT_ALREADY_EXISTS:'Đã có đơn nháp; kiểm quyết định hiện có trước',REASON_REQUIRED:'Ghi lý do mua bù',NOTHING_TO_BUY:'Không còn lượng cần mua thêm',SUPPLIER_UNAVAILABLE:'Nhà cung cấp chưa được phép dùng',SUPPLIER_REQUIRED:'Chọn nhà cung cấp',RATE_REQUIRED:'Nhập đơn giá không âm; ô trống không phải số 0',DELIVERY_DATE_REQUIRED:'Chọn ngày giao từ hôm nay trở đi',CURRENCY_UNKNOWN:'Chưa xác định tiền tệ công ty'};
        const body=`<p><b>${e(d.work_order_title)}</b><br>${e(d.item_name||d.item)} · Kho nhận: ${e(d.warehouse)}</p><p>Tổng nhu cầu: ${e(n(d.demand_quantity))} ${e(d.uom)}; đã phân bổ: ${e(n(d.allocated_quantity))}; cung ứng còn mở: ${e(n(d.open_supply))}. <b>Lượng chuẩn bị mua: ${e(n(d.order_quantity))} ${e(d.uom)}</b>.</p><div class="shd-cmp-table" tabindex="0" aria-label="Phần cần mua và tiền hàng dự kiến; có thể cuộn ngang"><table><caption>Đề nghị tạo đơn mua nháp</caption><thead><tr><th>Nhà cung cấp / ngày giao</th><th>Đơn giá nhập</th><th>Tiền hàng dự kiến trước thuế và làm tròn</th></tr></thead><tbody><tr><td>${e(d.supplier_name||'Chưa chọn')}<br>${e(window.shd_c_ui?.date(d.delivery_date)||d.delivery_date||'Chưa chọn ngày')}</td><td>${e(n(d.rate))} ${e(d.currency||'')}</td><td>${e(n(d.goods_value_unrounded))} ${e(d.currency||'')}</td></tr></tbody></table></div><p><b>Tiền tệ dự kiến từ mặc định đơn mua: ${e(d.currency||'Chưa xác định')}.</b> Đây là ước tính tiền hàng, chưa gồm thuế/phụ phí/tỷ giá hoặc làm tròn. Chứng từ native sẽ xác định tiền tệ và tổng thực tế; phải xem lại nội dung đơn nháp trước khi duyệt. Không tự coi đơn giá là VND.</p>${Number(d.rate)===0&&d.rate!==null?'<p><b>Đơn giá đang bằng 0.</b> Kiểm lại căn cứ miễn tiền trước khi tạo đơn.</p>':''}<p>Tạo nháp chưa đặt hàng, chưa nhận hàng và chưa thanh toán. Người chuẩn bị không tự duyệt; quản lý kiểm đúng nội dung native ở bước sau.</p>`;
        if(d.can_prepare){snapshot={args,fingerprint,revision:d.source.revision};await dialog.set_value('expected_revision',d.source.revision);dialog.get_primary_btn().prop('disabled',false);}
        show(d.can_prepare?'Đã đọc phần cần mua; kiểm lượng, đơn giá và tiền tệ trước khi tạo nháp.':d.problems.map(k=>issue[k]||'Chưa đủ căn cứ mua').join('; '),body);
      }catch(_){if(id===turn){snapshot=null;dialog.get_primary_btn().prop('disabled',true);show('Chưa đọc đủ nguồn mua theo quyền hiện tại. Chọn lại nguồn hoặc tải lại; chưa thể tạo đơn.');}}
    };
    for(const k of keys){const control=f(k);if(!control)continue;const previous=control.df.onchange;control.df.onchange=function(){const result=previous?.apply(this,arguments);invalidate();return result;};}
    dialog.$body?.on?.('input','[data-fieldname="demand"] input,[data-fieldname="supplier"] input,[data-fieldname="rate"] input,[data-fieldname="delivery_date"] input,[data-fieldname="reason"] textarea',()=>invalidate(true));
    dialog.$body?.on?.('click','.shd-purchase-prepare',preview);invalidate();
    return {apply(payload){if(!snapshot||stamp(payload)!==snapshot.fingerprint||stamp(values())!==snapshot.fingerprint)return false;payload.rate=snapshot.args.rate;payload.expected_revision=snapshot.revision;return true;}};
  }
  async function openCommand(current, refresh, options = {}) {
    const catalog = options.catalog || (await frappe.call('smart_helpdesk.api.catalog')).message;
    let relevant = current ? catalog.filter(c=>(actionsByType[current.doctype]||[]).includes(c.command)) : catalog.filter(c=>c.command!=='register');
    if(current)relevant=relevant.filter(c=>cActionAllowed(c.command,current));
    let custodyContext=null;
    if(current?.doctype==='SHD Reservation') {
      try {
        custodyContext=await reservationContext(current.name);
        current={...current,revision:custodyContext.revision,status:custodyContext.status,
          remaining_qty:custodyContext.remaining_qty};
      } catch (_) {
        frappe.msgprint('Chưa đọc được lượng còn giữ và vật tư chưa dùng. Tải lại phiếu trước khi thao tác ghi.');
      }
      relevant=relevant.filter(c=>c.command!=='reserve' && (!custodyWrites.includes(c.command)||custodyContext?.allowed[c.command]));
    }
    const domain=operationDomains[options.domain];
    if(domain)relevant=relevant.filter(c=>domain.commands.includes(c.command));
    if(!relevant.length) {
      frappe.msgprint('Không có thao tác phù hợp với vai trò, loại hồ sơ và trạng thái hiện tại.');
      return;
    }
    async function openFields(selected) {
    const intent = commandIntent();
    const profile=operationProfile(selected.command,current,options.domain);
    const fields = selected.arguments.map(arg=>argumentField(arg,current));
    if(profile?.domain==='knowledge') {
      const type=fields.find(f=>f.fieldname==='record_type');if(type){type.default='SHD Knowledge';type.read_only=1;}
      const name=fields.find(f=>f.fieldname==='name');if(name)Object.assign(name,{fieldtype:'Link',options:'SHD Knowledge',label:'Tài liệu tri thức'});
    }
    if(current?.doctype==='SHD Charge'&&selected.command==='cancel_service_invoice') {
      const invoice=fields.find(f=>f.fieldname==='invoice');if(invoice){invoice.default=current.sales_invoice;invoice.read_only=1;}
    }
    if(selected.command==='receive_purchase') {
      const po=fields.find(f=>f.fieldname==='purchase_order');if(po)Object.assign(po,{fieldtype:'Select',options:[{value:'',label:'Chọn nhu cầu trước'}],default:'',reqd:1});
      const reject=fields.find(f=>f.fieldname==='rejected_warehouse');if(reject)Object.assign(reject,{fieldtype:'Select',options:[{value:'',label:'Chọn nhu cầu trước'}],default:''});
      for(const name of ['accepted_quantity','rejected_quantity']){const f=fields.find(f=>f.fieldname===name);if(f)Object.assign(f,{fieldtype:'Float',default:0,description:'Nhập lượng đếm thực tế; tổng tốt và lỗi không vượt lượng còn được nhận trên đơn đã chọn.'});}
    }
    let formCustody=custodyContext,formSource=null,formQuantity=null,formStock=null,formCount=null,formMaterial=null,formEstimate=null,formCharge=null,formPurchase=null,formPlan=null;
    if(selected.command==='declare_materials'){
      const requirements=fields.find(f=>f.fieldname==='requirements');
      requirements.description='Nhập số lượng dự kiến sử dụng thực tế, không nhập giá bán. Ví dụ thay 1 gioăng thì khai 1; giữ thêm dự phòng ở bước giữ chỗ.';
      requirements.fields=requirements.fields.map(f=>f.fieldname==='warehouse'?{...f,fieldtype:'Select',options:[{value:'',label:'Đang đọc kho được phép'}]}:f.fieldname==='quantity'?{...f,fieldtype:'Data',label:'Dự kiến dùng',default:''}:f);
      fields.push({fieldname:'shd_plan_warehouses',fieldtype:'HTML'});
    }
    if(['prepare_purchase_order','prepare_supplementary_purchase'].includes(selected.command)){
      Object.assign(fields.find(f=>f.fieldname==='rate'),{fieldtype:'Data',default:'',label:'Đơn giá mua (theo tiền tệ đơn)',description:'Nhập số không âm, không dùng dấu phân tách hàng nghìn. Xem lại tiền tệ trước khi tạo nháp.'});
      Object.assign(fields.find(f=>f.fieldname==='delivery_date'),{default:'',description:'Chọn ngày từ hôm nay trở đi; chưa chọn khác ngày hiện tại.'});
      const revision=fields.find(f=>f.fieldname==='expected_revision');if(revision)Object.assign(revision,{fieldtype:'Data',read_only:1,default:''});
      fields.push({fieldname:'shd_purchase_prepare',fieldtype:'HTML'});
    }
    if(selected.command==='reconcile_charge'){
      fields.unshift({fieldname:'work_order_id',fieldtype:'Link',options:'SHD Work Order',label:'Gói công việc',reqd:1,default:options.work_order_id||current?.work_order||''});
      Object.assign(fields.find(f=>f.fieldname==='source_type'),{default:current?.doctype==='SHD Time Log'?'Time':'Material'});
      Object.assign(fields.find(f=>f.fieldname==='source_name'),{fieldtype:'Select',options:[{value:'',label:'Chọn công việc và loại nguồn'}],default:''});
      Object.assign(fields.find(f=>f.fieldname==='item'),{fieldtype:'Data',read_only:1,default:'',description:'Tự lấy từ phiếu dùng; với giờ công, chọn dịch vụ ở ô riêng.'});
      Object.assign(fields.find(f=>f.fieldname==='rate'),{fieldtype:'Data',read_only:1,default:'',label:'Giá bán theo chính sách (VND / đơn vị)',description:'Tự lấy từ dự toán hợp lệ hoặc bằng 0 khi bảo hành/hỗ trợ được phép.'});
      Object.assign(fields.find(f=>f.fieldname==='labor_cost_rate'),{fieldtype:'Data',default:'',label:'Giá vốn một giờ thực tế (VND)',hidden:current?.doctype!=='SHD Time Log',description:'Chỉ cho giờ công. Ví dụ nhập 100000; không dùng dấu phân tách hàng nghìn.'});
      Object.assign(fields.find(f=>f.fieldname==='billing_policy'),{default:'',options:[{value:'',label:'Chọn chính sách phí'},{value:'Billable',label:'Tính phí'},{value:'Warranty',label:'Bảo hành'},...((frappe.session.user==='Administrator'||(frappe.user_roles||[]).includes('AIS Service Manager'))?[{value:'Goodwill',label:'Hỗ trợ miễn phí'}]:[])]});
      fields.push({fieldname:'service_item',fieldtype:'Link',options:'Item',label:'Dịch vụ tính giờ',hidden:current?.doctype!=='SHD Time Log',description:'Chọn dịch vụ không quản lý tồn kho, phù hợp dòng dự toán hoặc chính sách được phép.'},{fieldname:'shd_charge_preview',fieldtype:'HTML'});
    }
    if(selected.command==='propose_estimate'){
      const lines=fields.find(f=>f.fieldname==='lines');lines.fields=lines.fields.map(f=>['quantity','rate'].includes(f.fieldname)?{...f,fieldtype:'Data',default:'',label:f.fieldname==='rate'?'Giá bán (VND / đơn vị)':'Số lượng'}:f);lines.description='Nhập giá150000 để chào150.000VND; không dùng dấu phân tách hàng nghìn. Giá bán khác giá vốn.';
      Object.assign(fields.find(f=>f.fieldname==='currency'),{fieldtype:'Data',read_only:1,default:'VND',description:'Bản minh họa hiện hỗ trợ VND, chưa bao gồm thuế.'});
      Object.assign(fields.find(f=>f.fieldname==='expires_at'),{default:'',description:'Chọn hạn sau hiện tại để khách còn thời gian xem và quyết định (giờ site).'});
      const revision=fields.find(f=>f.fieldname==='expected_revision');if(revision)Object.assign(revision,{fieldtype:'Data',read_only:1,default:''});
      fields.push({fieldname:'shd_selling_price_list',fieldtype:'Select',label:'Nguồn giá bán tham khảo',options:[{value:'',label:'Đang đọc nguồn giá'}],description:'Bảng giá có quyền đọc hoặc dự toán đã duyệt cùng khách, địa điểm, vật tư và số lượng. Không lấy giá vốn; không ghi đè giá bạn nhập.'},{fieldname:'shd_price_status',fieldtype:'HTML'},{fieldname:'shd_estimate_preview',fieldtype:'HTML'});
    }
    const materialInput=['reserve','create_demand'].includes(selected.command)&&['work_order_id','item','warehouse','quantity'].every(k=>fields.some(f=>f.fieldname===k));
    if(materialInput){fields.push({fieldname:'shd_material_input',fieldtype:'HTML'});Object.assign(fields.find(f=>f.fieldname==='quantity'),{fieldtype:'Data',default:'',description:'Nhập lượng dương; đọc vật tư và đơn vị trước khi gửi. Không dùng dấu phân tách hàng nghìn.'});}
    if(materialInput&&selected.command==='reserve'){const expiry=fields.find(f=>f.fieldname==='expires_at');if(expiry)Object.assign(expiry,{default:'',description:'Chọn thời điểm sau hiện tại và đủ bao phủ lúc công việc cần vật tư (giờ site). Không tự gia hạn giữ chỗ đã có.'});}
    if(selected.command==='create_stock_count') {
      const index=fields.findIndex(f=>f.fieldname==='counts');fields.splice(index+1,0,{fieldname:'shd_count_preview',fieldtype:'HTML',options:'<p role="status">Đối chiếu số đếm trước khi lưu nháp.</p>'});
      const counts=fields.find(f=>f.fieldname==='counts');counts.description='Nhập số thực đếm, không nhập chênh lệch. Số0 là đã đếm không còn hàng; để trống là chưa đếm. Không dùng dấu phân tách hàng nghìn.';
      counts.fields=counts.fields.map(f=>f.fieldname==='quantity'?{...f,fieldtype:'Data',default:'',columns:2}:{...f,columns:4});
    }
    if(stockContextCommands.includes(selected.command)) {
      fields.unshift({fieldname:'shd_stock_context',fieldtype:'HTML',options:'<p role="status">Đang đọc nội dung kiểm kê…</p>'});
      for(const field of fields)if(['binding_hash','expected_modified','expected_revision'].includes(field.fieldname))Object.assign(field,{fieldtype:'Data',read_only:1});
      const reason=fields.find(f=>f.fieldname==='reason');if(reason)reason.default='';
      if(selected.command==='review_stock_reconciliation'){const evidence=fields.find(f=>f.fieldname==='evidence_refs');if(evidence){Object.assign(evidence,{read_only:1,cannot_add_rows:1,cannot_delete_rows:1});evidence.fields=evidence.fields.map(field=>({...field,read_only:1}));}}
      const quantities=fields.find(f=>f.fieldname==='quantities');if(quantities){quantities.cannot_add_rows=1;quantities.cannot_delete_rows=1;quantities.fields=quantities.fields.map(f=>f.fieldname==='row'?{...f,hidden:1,read_only:1}:f.fieldname==='quantity'?{...f,fieldtype:'Data',default:''}:f);quantities.fields.unshift({fieldname:'item_label',fieldtype:'Data',label:'Vật tư / kho / đơn vị',read_only:1,in_list_view:1});}
    }
    if(quantitySourceCommands.includes(selected.command)) {
      fields.unshift({fieldname:'shd_quantity_source',fieldtype:'HTML',options:'<p role="status">Đang đọc nguồn và lượng hợp lệ…</p>'});
      const quantity=fields.find(f=>f.fieldname==='quantity');if(quantity)Object.assign(quantity,{fieldtype:'Float',default:0,description:'Nhập lượng thực tế lớn hơn0 trong giới hạn nguồn đang chọn.'});
      const choice=fields.find(f=>f.fieldname===(selected.command==='allocate_demand_supply'?'reservation':'purchase_receipt'));if(choice)Object.assign(choice,{fieldtype:'Select',options:[{value:'',label:'Đang đọc nguồn phù hợp'}],default:''});
      const revision=fields.find(f=>f.fieldname==='expected_revision');if(revision)Object.assign(revision,{fieldtype:'Data',read_only:1,default:''});
    }
    if(cSourceSpecs[selected.command]){
      fields.unshift({fieldname:'shd_source_state',fieldtype:'HTML',options:'<p role="status">Chọn nguồn để tự lấy phiên bản và nội dung duyệt.</p>'});
      const revision=fields.find(f=>f.fieldname==='expected_revision');if(revision)revision.fieldtype='Data';
    }
    if(custodyWrites.includes(selected.command)) {
      fields.unshift({fieldname:'shd_custody_balance',fieldtype:'HTML',options:'<p role="status">Chọn phiếu giữ chỗ để đọc lượng hợp lệ trước khi gửi.</p>'});
      const quantity=fields.find(f=>f.fieldname==='quantity');
      if(quantity) {
        quantity.fieldtype='Data';quantity.default='';
        quantity.description='Nhập lượng thực tế cần ghi, không tự lấy toàn bộ còn giữ. Đọc đơn vị và giới hạn phía trên; không dùng dấu phân tách hàng nghìn.';
      }
      const revision=fields.find(f=>f.fieldname==='expected_revision');
      if(revision){revision.read_only=1;revision.description='Phiên bản tự lấy từ nguồn; tải lại phiếu nếu nguồn đã thay đổi.';}
      if(selected.command==='consume'){const visit=fields.find(f=>f.fieldname==='visit');if(visit)Object.assign(visit,{fieldtype:'Select',options:[{value:'',label:'Đọc phiếu giữ chỗ trước'}],default:''});}
    }
    const workOrder=fields.find(f=>f.fieldname==='work_order_id');
    if(workOrder&&!workOrder.default&&options.work_order_id)workOrder.default=options.work_order_id;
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
      for (const name of ['origin_kind', 'origin']) {
        const field = fields.find(f => f.fieldname === name);
        if (field?.default) Object.assign(field, {hidden: 1, read_only: 1});
      }
      const packageIndex = fields.findIndex(f => f.fieldname === 'package_key');
      if (packageIndex >= 0) fields.splice(packageIndex, 0,
        {fieldtype: 'Section Break', label: 'Tùy chọn gói công việc', collapsible: 1, collapsible_depends_on: 'eval:0'});
    }

    if (current?.doctype === 'SHD Request' && selected.command === 'triage') {
      try {
        const {message: suggestions} = await frappe.call({method: 'smart_helpdesk.workflow_assist.triage_suggestions', args: {request: current.name}});
        for (const [name, rows, preferred] of [['agreement', suggestions.agreements, suggestions.suggested_agreement],
          ['owner', suggestions.owners, suggestions.suggested_owner]]) {
          const field = fields.find(f => f.fieldname === name);
          Object.assign(field, {fieldtype: 'Select', options: [{value: '', label: 'Chọn…'}, ...rows.map(r => ({value:r.name, label:r.label}))],
            default: preferred || '', description: name === 'agreement'
              ? suggestions.agreements.length === 1 ? 'Hợp đồng duy nhất phù hợp với loại dịch vụ, máy và thời điểm báo.' : 'Chọn hợp đồng sau khi kiểm tra phạm vi; các trường hợp trùng quyền lợi vẫn cần xử lý.'
              : 'Chỉ gợi ý người có quyền điều phối trong phạm vi yêu cầu.'});
        }
        Object.assign(fields.find(f => f.fieldname === 'request'), {hidden: 1, read_only: 1});
        const incidentIndex = fields.findIndex(f => f.fieldname === 'incident');
        if (incidentIndex >= 0) fields.splice(incidentIndex, 0, {fieldtype: 'Section Break', label:'Liên kết sự cố đã có (nếu cần)', collapsible:1});
      } catch (error) {
        frappe.msgprint({title:'Chưa tải được gợi ý phân loại',message:frappe.utils.escape_html(extractServerError(error))});
        return;
      }
    }

    // Auto prefill generic record_type and name for commands operating on current doc
    if (current && fields.some(f=>f.fieldname==='record_type')) {
      fields.find(f=>f.fieldname==='record_type').default = current.doctype;
      fields.find(f=>f.fieldname==='name').default = current.name;
    }
    const activatingPlan=current?.doctype==='SHD PM Plan' && selected.command==='activate' && options.command;
    if(activatingPlan)fields.filter(field=>['record_type','name','expected_revision'].includes(field.fieldname))
      .forEach(field=>Object.assign(field,{hidden:1,read_only:1}));

    if(current) {
      const context=createPresentation(); await context.load([current]);
      for (const field of fields) {
        if (field.fieldtype === 'Link' && field.options === 'User' && field.default) {
          const name=context.person(field.default);
          if (name !== field.default) frappe.utils.add_link_title('User',field.default,name);
        }
      }
      fields.unshift({fieldtype:'HTML',fieldname:'shd_record_context',options:
        `<div class="shd-context"><strong>${frappe.utils.escape_html(context.title(current.doctype,current.name,current.subject || current.scope || 'Hồ sơ đang chọn'))}</strong><div>${frappe.utils.escape_html(context.context(current.doctype,current.name))}</div>${context.source(current.doctype,current.name)}</div>`});
      for(const field of fields)if(field.fieldtype==='Link' && field.options===current.doctype && field.default===current.name)
        Object.assign(field,{hidden:1,read_only:1});
    }
    const dialog = commandDialog({
      title: labels[selected.command] || selected.command,
      fields:profile?operationFields(fields,profile,current||options.context,options.work_order_id):fields,
      size: 'large',
      primary_action_label: activatingPlan?'Kích hoạt kế hoạch':confirmation?.action || (profile?labels[selected.command]:'Ghi nhận'),
      async primary_action(payload){
        if(selected.command==='declare_materials'&&(!formPlan||!formPlan.apply(payload))){frappe.msgprint('Chọn kho đã được phép và nhập lượng dự kiến dùng lớn hơn 0, không dùng dấu phân tách hàng nghìn.');return;}
        if(selected.command==='propose_estimate'){delete payload.shd_selling_price_list;delete payload.shd_price_status;}
        if(['prepare_purchase_order','prepare_supplementary_purchase'].includes(selected.command)&&(!formPurchase||!formPurchase.apply(payload))){frappe.msgprint('Nguồn hoặc nội dung mua đã đổi. Xem lại phần cần mua trước khi tạo nháp.');return;}
        if(selected.command==='reconcile_charge'&&(!formCharge||!formCharge.apply(payload))){frappe.msgprint('Nguồn, chính sách hoặc căn cứ đã đổi. Đối chiếu lại khoản phí trước khi ghi.');return;}
        if(selected.command==='propose_estimate'&&(!formEstimate||!formEstimate.apply(payload))){frappe.msgprint('Dự toán đã đổi hoặc chưa được đối chiếu. Xem lại tổng tiền và hạn hiệu lực trước khi gửi.');return;}
        if(materialInput&&(!formMaterial||!formMaterial.apply(payload))){frappe.msgprint('Nguồn hoặc số lượng chưa hợp lệ. Đọc lại nguồn và nhập lượng dương theo đúng đơn vị.');return;}
        if(selected.command==='create_stock_count'&&(!formCount||!formCount.apply(payload))){frappe.msgprint('Số đếm hoặc nguồn đã thay đổi. Đối chiếu số đếm lại trước khi lưu nháp.');return;}
        if(stockContextCommands.includes(selected.command)&&(!formStock||!formStock.apply(payload))){frappe.msgprint('Nội dung kiểm kê, số đếm lại hoặc bằng chứng chưa hợp lệ. Đọc lại nguồn trước khi gửi.');return;}
        if(quantitySourceCommands.includes(selected.command)&&(!formQuantity||!formQuantity.apply(payload))){frappe.msgprint('Nguồn hoặc số lượng chưa hợp lệ. Chọn lại nguồn và nhập trong giới hạn.');return;}
        if(cSourceSpecs[selected.command]&&(!formSource||!formSource.apply(payload))){frappe.msgprint('Hồ sơ nguồn chưa được đọc hợp lệ. Chọn lại nguồn trước khi ghi.');return;}
        if(custodyWrites.includes(selected.command)) {
          if(!formCustody || formCustody.reservation!==payload.reservation || !formCustody.allowed[selected.command]) {
            frappe.msgprint('Phiếu chưa có lượng hợp lệ cho thao tác này. Chọn lại nguồn hoặc tải lại phiếu.');return;
          }
          if('quantity' in payload) {
            if(!custodyQuantityValid(selected.command,formCustody,payload.quantity)) {
              frappe.msgprint('Nhập lượng dương trong giới hạn và đúng đơn vị của nguồn.');return;
            }
            payload.quantity=custodyAmount(payload.quantity);
          }
          if(selected.command==='consume'&&(!formCustody.visits_complete||!formCustody.active_visits?.some(v=>v.name===payload.visit))){frappe.msgprint('Chọn lượt đang tác nghiệp của đúng công việc và trong quyền hiện tại.');return;}
          if('expected_revision' in payload)payload.expected_revision=formCustody.revision;
        }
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
            payload.evidence_refs = Array.isArray(payload.evidence_refs) ? payload.evidence_refs.map(row=>row.file) : JSON.parse(payload.evidence_refs);
          } catch {
            frappe.msgprint('Chọn các tệp bằng chứng hợp lệ trong bảng.');
            return;
          }
        }
        await submit(selected.command, payload, intent, dialog, refresh, options);
      }
    },profile);

    if(cSourceSpecs[selected.command])formSource=bindCSource(dialog,selected.command,current,options);
    if(quantitySourceCommands.includes(selected.command))formQuantity=bindQuantitySource(dialog,selected.command,current,options);
    if(stockContextCommands.includes(selected.command))formStock=bindStockContext(dialog,selected.command,current,options);
    if(selected.command==='create_stock_count')formCount=bindCountInput(dialog);
    if(selected.command==='declare_materials')formPlan=bindMaterialPlanWarehouses(dialog,options);
    if(materialInput)formMaterial=bindMaterialInput(dialog,selected.command,options);
    if(selected.command==='propose_estimate')formEstimate=bindEstimatePreview(dialog);
    if(selected.command==='reconcile_charge')formCharge=bindChargePreview(dialog,current,options);
    if(['prepare_purchase_order','prepare_supplementary_purchase'].includes(selected.command))formPurchase=bindPurchasePreparation(dialog,selected.command,current,options);

    if(custodyWrites.includes(selected.command)) {
      const balance=dialog.get_field('shd_custody_balance'),source=dialog.get_field('reservation'),visit=dialog.get_field('visit'),quantity=dialog.get_field('quantity');
      const sourceWorkOrder=options.work_order_id||current?.work_order;let custodyTurn=0;
      const visitValid=()=>selected.command!=='consume'||Boolean(formCustody?.visits_complete&&formCustody?.active_visits?.some(v=>v.name===dialog.get_value('visit')));
      const display=()=>{
        const e=v=>frappe.utils.escape_html(String(v??'')),limit=formCustody?custodyLimit(selected.command,formCustody):null;
        const message=formCustody?`Vật tư: ${e(formCustody.item_name||formCustody.item)} · Kho nguồn: ${e(formCustody.warehouse)}<br>Còn giữ: ${e(window.shd_c_ui?.number(formCustody.remaining_qty)||formCustody.remaining_qty)} ${e(formCustody.uom)} · Chưa dùng có thể trả: ${e(window.shd_c_ui?.number(formCustody.returnable_qty)||formCustody.returnable_qty)} ${e(formCustody.uom)}${selected.command==='consume'?' · Còn được dùng theo kế hoạch: '+e(window.shd_c_ui?.number(formCustody.consumable_qty)||formCustody.consumable_qty)+' '+e(formCustody.uom):''}${formCustody.expired?' · Giữ chỗ đã hết hạn':''}`:'Chưa xác định lượng hợp lệ. Chọn lại nguồn để đọc trước khi gửi.';
        let validation='';
        if(quantity&&formCustody){const v=custodyAmount(quantity.get_value());validation=v===''?'Chưa nhập lượng thực tế.':!Number.isFinite(Number(v))||Number(v)<=0?'Lượng phải lớn hơn0.':formCustody.whole_number&&!Number.isInteger(Number(v))?`Nhập số nguyên theo đơn vị ${formCustody.uom}.`:Number(v)>limit?`Tối đa ${limit.toLocaleString('vi-VN')} ${formCustody.uom} cho thao tác này.`:'Lượng hợp lệ trong giới hạn nguồn.';}
        if(selected.command==='consume'&&!visitValid())validation+=' Chọn lượt đang tác nghiệp của đúng công việc; chưa đọc được lượt phù hợp thì chưa thể gửi.';
        balance?.$wrapper?.html(`<p role="status" aria-live="polite">${message}</p><p role="status" aria-live="polite">${e(validation)}</p>`);
        dialog.get_primary_btn().prop('disabled',!Boolean(formCustody?.allowed[selected.command]&&(!quantity||custodyQuantityValid(selected.command,formCustody,quantity.get_value()))&&visitValid()));
      };
      const setVisits=async()=>{
        if(selected.command!=='consume'||!visit)return;
        const rows=formCustody?.visits_complete?formCustody.active_visits||[]:[];
        visit.df.options=[{value:'',label:'Chọn lượt đang tác nghiệp'},...rows.map(v=>({value:v.name,label:`${v.name} · ${v.technician} · bắt đầu ${window.shd_c_ui?.date(v.started_at)||v.started_at}`}))];visit.refresh?.();
        await dialog.set_value('visit',rows.length===1?rows[0].name:'');
      };
      if(source&&sourceWorkOrder)source.get_query=()=>({filters:{work_order:sourceWorkOrder}});
      if(source)source.df.onchange=async()=>{
        const name=dialog.get_value('reservation'),id=++custodyTurn;formCustody=null;await setVisits();display();
        if(!name)return;
        try {
          const context=await reservationContext(name);
          if(id!==custodyTurn||dialog.get_value('reservation')!==name)return;
          if(sourceWorkOrder&&context.work_order_id!==sourceWorkOrder){frappe.msgprint('Phiếu giữ chỗ thuộc công việc khác. Chọn đúng công việc đang xem.');return;}
          formCustody=context;
          if(dialog.get_field('expected_revision'))await dialog.set_value('expected_revision',context.revision);
          await setVisits();
        }catch(_){if(id!==custodyTurn)return;formCustody=null;}
        display();
      };
      source?.$input?.on?.('input.shd_custody',()=>{++custodyTurn;formCustody=null;display();});
      if(quantity)quantity.df.onchange=display;if(visit)visit.df.onchange=display;
      dialog.$body?.on?.('input change','[data-fieldname="quantity"] input',display);
      setVisits().then(display);display();
    }

    if(selected.command==='prepare_stock_review') {
      const evidenceLink=dialog.get_field('evidence_refs')?.grid?.get_field('file');
      if(evidenceLink)evidenceLink.get_query=()=>({filters:{is_private:1,attached_to_doctype:'Stock Reconciliation',attached_to_name:dialog.get_value('reconciliation')||'__select_stock_count__'}});
    }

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
                result: '',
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
      if (!selected) throw new Error('Thao tác này chưa khả dụng với quyền hoặc hồ sơ đang xem. Hãy làm mới yêu cầu.');
      return await openFields(selected);
    }
    const choiceProfile=domain||(cWorkspaceTypes[current?.doctype]?operationProfile(relevant[0].command,current):null);
    const choose = commandDialog({
      title: choiceProfile ? 'Thao tác · '+choiceProfile.label : 'Thao tác nghiệp vụ',
      fields: [...(choiceProfile?[{fieldname:'shd_operation_intro',fieldtype:'HTML',options:operationIntro(choiceProfile,current||options.context,options.work_order_id)}]:[]),{
        fieldname: 'command', label: 'Thao tác', fieldtype: 'Select',
        options: relevant.map(c=>({value:c.command,label:labels[c.command]||c.command})), default:relevant.length===1&&(domain||operationProfile(relevant[0].command,current))?relevant[0].command:undefined, reqd: 1
      }],
      primary_action_label: 'Tiếp tục',
      primary_action(values) {
        choose.shdDirty=false;choose.hide();
        return openFields(relevant.find(c => c.command === values.command));
      }
    },choiceProfile);
    choose.show();
  }

  function openIntake(config, onSaved) {
    const fields = Object.fromEntries(config.arguments.map(arg => [arg.name, argumentField(arg)]));
    const intent = commandIntent();
    let scope;
    let selectedEquipmentScope;
    fields.site.label = 'Địa điểm của khách hàng';
    fields.site.onchange = async () => {
      const site = dialog.get_field('site').value;
      dialog.get_field('site').set_description('');
      const summary = dialog.get_field('scope_summary').$wrapper;
      scope = null;
      const selectedEquipment = dialog.get_field('equipment').value;
      if (selectedEquipment && (selectedEquipmentScope?.site !== site ||
          selectedEquipmentScope?.equipment !== selectedEquipment)) {
        await dialog.set_value('equipment', '');
      }
      if (!site) {
        summary.empty();
        return;
      }
      summary.text('Đang tra khách hàng của địa điểm…');
      try {
        const doc = await frappe.db.get_doc('SHD Site', site);
        if (dialog.get_field('site').value !== site) return;
        scope = doc;
        summary.text(`${doc.title || doc.name} · Khách hàng ${doc.customer} · ${doc.company}`);
      } catch {
        if (dialog.get_value('site') === site) summary.text('Không đọc được địa điểm. Chọn lại địa điểm để tiếp tục.');
      }
    };
    fields.equipment.label = 'Thiết bị / Số sê-ri (nếu đã biết)';
    fields.equipment.description = 'Chọn máy để tự lấy địa điểm và khách hàng; chưa rõ máy vẫn có thể tiếp nhận.';
    fields.equipment.onchange = async () => {
      const equipment = dialog.get_field('equipment').value;
      if (!equipment) { selectedEquipmentScope = null; return; }
      try {
        const doc = await frappe.db.get_doc('SHD Equipment', equipment);
        if (dialog.get_field('equipment').value !== equipment) return;
        selectedEquipmentScope = {equipment, site:doc.site};
        await dialog.set_value('site', doc.site);
      } catch (error) {
        dialog.get_field('equipment').set_description('Chưa đọc được hồ sơ máy. Chọn lại thiết bị hoặc chọn địa điểm để tiếp nhận.');
      }
    };
    fields.subject.label = 'Nội dung khách báo';
    const dialog = workspaceDialog({
      title: 'Tiếp nhận yêu cầu',
      size: 'large',
      fields: [
        {fieldtype: 'Section Break', label: 'Khách báo gì?'},
        fields.subject, fields.service_type, fields.equipment, fields.site, {fieldtype: 'HTML', fieldname: 'scope_summary'},
        {fieldtype: 'Section Break', label: 'AIS nhận khi nào?'},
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
            : 'Giờ AIS nhận phải bằng hoặc sau giờ khách báo.';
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
    dialog.set_query('equipment', () => ({query:'smart_helpdesk.workflow_assist.equipment_query',
      filters: dialog.get_value('site') ? {site:dialog.get_value('site')} : {}}));
    dialog.$body.on('input change awesomplete-selectcomplete', '[data-fieldname] :input', event => {
      if (event.originalEvent) dialog.shdDirty = true;
    });
    readableDialog(dialog);
    dialog.get_field('subject').$input.css({minHeight:'80px',height:'80px'}).attr('rows',3);
    dialog.set_secondary_action_label('Hủy');
    dialog.show();
  }

  function operationalMasterFields(recordType, fields) {
    if (!['SHD Equipment', 'SHD PM Plan'].includes(recordType)) return fields;
    const pm = recordType === 'SHD PM Plan', source = pm ? 'equipment' : 'site';
    for (const key of pm ? ['company', 'customer', 'site'] : ['company', 'customer']) {
      Object.assign(fields.find(f => f.fieldname === key), {
        fieldtype:'Data', options:undefined, read_only:1, reqd:1, default:'',
        description:pm ? 'Tự lấy từ thiết bị đã chọn.' : 'Tự lấy từ địa điểm đã chọn.'
      });
    }
    Object.assign(fields.find(f => f.fieldname === source), {
      reqd:1, default:'', description:pm ? 'Chọn thiết bị để lấy đúng địa điểm và khách hàng.' : 'Chọn địa điểm của khách hàng để xác định phạm vi thiết bị.'
    });
    if (pm) Object.assign(fields.find(f => f.fieldname === 'service_owner'), {
      fieldtype:'Select', options:[{value:'',label:'Chọn thiết bị trước'}], default:'',
      description:'Người phụ trách có quyền thao tác trong cùng phạm vi thiết bị.'
    });
    return [fields.find(f => f.fieldname === source), ...fields.filter(f => f.fieldname !== source),
      {fieldname:'master_scope_status', fieldtype:'HTML'}];
  }

  function bindOperationalMaster(dialog, recordType) {
    const pm = recordType === 'SHD PM Plan', key = pm ? 'equipment' : 'site';
    const source = dialog.get_field(key), owner = pm ? dialog.get_field('service_owner') : null;
    const inherited = pm ? ['company','customer','site'] : ['company','customer'];
    let turn = 0, snapshot = null;
    const message = text => dialog.get_field('master_scope_status').$wrapper.text(text);
    const ready = () => snapshot && source.get_value() === snapshot.source.name &&
      (!pm || snapshot.owners.some(row => row.name === owner.get_value()));
    const updateButton = () => dialog.get_primary_btn().prop('disabled', !ready());
    const load = async () => {
      const id = ++turn, name = source.get_value();
      snapshot = null; updateButton();
      for (const field of inherited) dialog.set_value(field, '');
      if (owner) {
        owner.df.options = [{value:'',label:name ? 'Đang đọc người phụ trách…' : 'Chọn thiết bị trước'}];
        owner.refresh(); dialog.set_value('service_owner', '');
      }
      message(name ? 'Đang đối chiếu nguồn và quyền thao tác…' : 'Chọn nguồn để tự lấy Công ty, Khách hàng và Địa điểm.');
      if (!name) return;
      try {
        const {message:context} = await frappe.call({method:'smart_helpdesk.workflow_assist.master_context',
          type:'POST', args:{record_type:recordType, source:name}, silent:true});
        if (id !== turn || source.get_value() !== name) return;
        if (context?.source?.doctype !== (pm ? 'SHD Equipment' : 'SHD Site') || context.source.name !== name ||
            !['company','customer','site'].every(field => typeof context.scope?.[field] === 'string' && context.scope[field]) ||
            (!pm && context.scope.site !== name) || !Array.isArray(context.owners)) throw Error('Invalid source context');
        for (const field of inherited) {
          if (id !== turn) return;
          await dialog.set_value(field, context.scope[field]);
        }
        if (id !== turn) return;
        if (owner) {
          owner.df.options = [{value:'',label:'Chọn người phụ trách'}, ...context.owners.map(row => ({value:row.name,label:row.label}))];
          owner.refresh();
          await dialog.set_value('service_owner', context.suggested_owner || '');
        }
        if (id !== turn) return;
        snapshot = context; updateButton();
        message('Phạm vi: ' + [context.scope.company, context.scope.customer, context.site_title].join(' · '));
      } catch (_) {
        if (id === turn) { snapshot = null; updateButton(); message('Chưa đọc được nguồn có quyền thao tác. Chọn lại địa điểm hoặc thiết bị được phép.'); }
      }
    };
    source.df.onchange = load;
    if (owner) owner.df.onchange = updateButton;
    updateButton();
    message('Chọn nguồn để tự lấy Công ty, Khách hàng và Địa điểm.');
    return {apply(payload) {
      if (!ready() || payload[key] !== snapshot.source.name ||
          !['company','customer','site'].every(field => payload[field] === snapshot.scope[field]) ||
          (pm && !snapshot.owners.some(row => row.name === payload.service_owner))) return false;
      return true;
    }};
  }

  async function openMaster(refresh, requestedType) {
    const {message:catalog} = await frappe.call('smart_helpdesk.api.master_catalog');
    function openFields(recordType) {
      if(!catalog[recordType]){frappe.msgprint('Bạn chưa có quyền tạo loại hồ sơ này.');return;}
      const knowledge=recordType==='SHD Knowledge',operational=['SHD Equipment','SHD PM Plan'].includes(recordType),intent=commandIntent();let knowledgeScopes=null,masterScope=null;
      const titles={company:'Công ty',customer:'Khách hàng',site:'Địa điểm',title:'Tiêu đề tài liệu',model:'Model máy',document_version:'Phiên bản tài liệu',effective_from:'Có hiệu lực từ',effective_until:'Hết hiệu lực lúc',content:'Nội dung hướng dẫn',source_reference:'Nguồn và căn cứ',lesson_work_order:'Công việc nguồn bài học',facts:'Thông tin kỹ thuật có cấu trúc'};
      let fields=catalog[recordType].filter(f=>!knowledge||!['version_key','reviewed_by'].includes(f.fieldname)).map(f=>({
        ...f,label:knowledge?(titles[f.fieldname]||f.label):(fieldLabels[f.fieldname]||f.label),
        fieldtype:f.fieldtype==='JSON'?'Code':f.fieldtype,options:f.fieldtype==='JSON'?'JSON':f.options
      }));
      fields=operationalMasterFields(recordType,fields);
      if(recordType==='SHD PM Plan') {
        const checklist=fields.find(f=>f.fieldname==='checklist');
        Object.assign(checklist,{fieldtype:'Table',options:undefined,in_place_edit:true,data:[],
          fields:[{fieldname:'label',label:'Bước kiểm tra',fieldtype:'Data',reqd:1,in_list_view:1},
            {fieldname:'unit',label:'Đơn vị đo',fieldtype:'Data',in_list_view:1},
            {fieldname:'min',label:'Tối thiểu',fieldtype:'Data',in_list_view:1},
            {fieldname:'max',label:'Tối đa',fieldtype:'Data',in_list_view:1},
            {fieldname:'key',label:'Mã bước (tự tạo nếu trống)',fieldtype:'Data'}]});
      }
      if(knowledge) {
        for(const k of ['company','customer','site'])Object.assign(fields.find(f=>f.fieldname===k),{fieldtype:'Data',read_only:1,default:''});
        fields.unshift({fieldname:'knowledge_scope',fieldtype:'Select',label:'Phạm vi soạn tri thức',reqd:1,options:[{value:'',label:'Đang đọc phạm vi được phép'}],default:'',description:'Chỉ phạm vi bạn được phép soạn. Không cần quyền đọc danh mục Công ty native.'});
        const facts=fields.find(f=>f.fieldname==='facts');
        if(facts)Object.assign(facts,{fieldtype:'Table',options:undefined,in_place_edit:true,data:[],description:'Mỗi dòng là một thông tin hoặc giới hạn có nguồn. Có thể để trống; không cần nhập JSON.',fields:[{fieldname:'label',fieldtype:'Data',label:'Thông tin',in_list_view:1,reqd:1},{fieldname:'value',fieldtype:'Data',label:'Giá trị',in_list_view:1,reqd:1},{fieldname:'unit',fieldtype:'Data',label:'Đơn vị',in_list_view:1},{fieldname:'source',fieldtype:'Data',label:'Căn cứ',in_list_view:1}]});
        const source=fields.find(f=>f.fieldname==='lesson_work_order');
        if(source)source.description='Chỉ chọn công việc đã được khách nghiệm thu. Hệ thống kiểm model và phạm vi nguồn khi lưu/công bố; bỏ trống nếu là SOP độc lập.';
        const version=fields.find(f=>f.fieldname==='document_version');if(version)version.description='Mã phiên bản nghiệp vụ, ví dụ 1.0 hoặc 2.0. Mã chống trùng được hệ thống tạo tự động.';
        const until=fields.find(f=>f.fieldname==='effective_until');if(until)until.description='Phải sau thời điểm bắt đầu. Bản nháp chưa được dùng như hướng dẫn đã công bố.';
      }
      const profile=knowledge?{...operationDomains.knowledge,note:'Tạo bản nháp SOP hoặc bài học có nguồn. Người review khác tác giả sẽ quyết định công bố; lưu nháp không đồng nghĩa đã duyệt.'}:null;
      const dialog=commandDialog({title:knowledge?'Soạn bản nháp tri thức':'Tạo '+(recordTitles[recordType.replace('SHD ','')]||recordType),
        fields:knowledge?[{fieldname:'shd_operation_intro',fieldtype:'HTML',options:operationIntro(profile)},...fields]:fields,
        size:'large',primary_action_label:knowledge?'Lưu bản nháp':'Lưu hồ sơ',
        async primary_action(input) {
          const payload={...input};
          if(operational&&!masterScope?.apply(payload)){frappe.msgprint('Chọn nguồn được phép và chờ đọc đủ phạm vi trước khi lưu.');return;}
          if(operational)delete payload.master_scope_status;
          if(knowledge){const scope=knowledgeScopes?.find(row=>row.id===payload.knowledge_scope);if(!scope||['company','customer','site'].some(k=>(payload[k]||null)!==(scope[k]||null))){frappe.msgprint('Chọn phạm vi tri thức được phép trước khi lưu.');return;}delete payload.knowledge_scope;}
          for(const f of catalog[recordType]) {
            if(recordType==='SHD PM Plan'&&f.fieldname==='checklist') {
              if((payload.checklist||[]).some(row=>['min','max'].some(bound=>row[bound]!==''&&row[bound]!=null&&!Number.isFinite(Number(row[bound]))))){frappe.msgprint('Ngưỡng đo phải là số; để trống nếu không giới hạn.');return;}
              payload.checklist=(payload.checklist||[]).map((row,index)=>{
                const step={key:row.key||'step-'+(index+1),label:row.label};
                if(row.unit)step.unit=row.unit;
                for(const bound of ['min','max'])if(row[bound]!==''&&row[bound]!=null)step[bound]=Number(row[bound]);
                return step;
              });
            } else if(f.fieldtype==='JSON'&&payload[f.fieldname]) {
              if(knowledge&&f.fieldname==='facts')payload.facts=payload.facts.map(row=>Object.fromEntries(['label','value','unit','source'].filter(key=>row[key]!=null&&row[key]!=='').map(key=>[key,row[key]])));
              else payload[f.fieldname]=JSON.parse(payload[f.fieldname]);
            }
          }
          if(knowledge) {
            delete payload.version_key;delete payload.reviewed_by;
            if(payload.effective_from&&payload.effective_until&&payload.effective_until<=payload.effective_from){frappe.msgprint('Hạn hiệu lực phải sau thời điểm bắt đầu.');return;}
          }
          await submit('register',{record_type:recordType,values:payload},intent,dialog,refresh);
        }
      },profile);
      if(operational)masterScope=bindOperationalMaster(dialog,recordType);
      if(knowledge) {
        const select=dialog.get_field('knowledge_scope');dialog.get_primary_btn().prop('disabled',true);
        select.df.onchange=async()=>{const scope=knowledgeScopes?.find(row=>row.id===dialog.get_value('knowledge_scope'));dialog.get_primary_btn().prop('disabled',!scope);for(const k of ['company','customer','site'])await dialog.set_value(k,scope?.[k]||'');};
        frappe.call({method:'smart_helpdesk.knowledge_queries.get_authoring_scopes',type:'POST',args:{}}).then(async response=>{const d=response.message?.data;if(!d?.complete||!Array.isArray(d.scopes))throw Error('Incomplete scopes');knowledgeScopes=d.scopes;select.df.options=[{value:'',label:knowledgeScopes.length?'Chọn phạm vi được phép':'Chưa có phạm vi được phép soạn'},...knowledgeScopes.map(row=>({value:row.id,label:[row.company,row.customer,row.site_title||'Toàn khách hàng theo quyền'].join(' · ')}))];select.refresh?.();select.$input?.attr('aria-label',select.df.label);if(knowledgeScopes.length===1)await dialog.set_value('knowledge_scope',knowledgeScopes[0].id);}).catch(()=>{knowledgeScopes=null;dialog.get_primary_btn().prop('disabled',true);select.df.options=[{value:'',label:'Chưa đọc được phạm vi; đóng và mở lại'}];select.refresh?.();select.$input?.attr('aria-label',select.df.label);});
        dialog.get_field('content')?.$wrapper?.find?.('.ql-editor').attr?.({'role':'textbox','aria-label':'Nội dung hướng dẫn','aria-multiline':'true','aria-required':'true'});
        dialog.get_field('content')?.quill?.on('text-change',(_delta,_old,source)=>{if(source==='user')dialog.shdDirty=true;});
        const clipboard=dialog.get_field('content')?.quill?.clipboard;
        if(clipboard&&!clipboard.shdHeaderPaste){
          const convert=clipboard.convert.bind(clipboard);clipboard.shdHeaderPaste=true;
          clipboard.convert=(input,...args)=>{
            // Native Quill supports TD, but combines TH text. Normalize only this C editor's paste input before native sanitization.
            if(typeof input?.html==='string'&&/<th(?:\s|>)/i.test(input.html)){
              const template=document.createElement('template');template.innerHTML=input.html;
              template.content.querySelectorAll('th').forEach(header=>{const cell=document.createElement('td'),strong=document.createElement('strong');while(header.firstChild)strong.appendChild(header.firstChild);cell.appendChild(strong);for(const k of ['colspan','rowspan']){const n=Number(header.getAttribute(k));if(Number.isInteger(n)&&n>0&&n<=50)cell.setAttribute(k,String(n));}header.replaceWith(cell);});
              input={...input,html:template.innerHTML};
            }
            return convert(input,...args);
          };
        }

        const source=dialog.get_field('lesson_work_order');if(source) {
          source.get_query=()=>({filters:{status:'Customer accepted'}});
          source.df.onchange=async()=>{
            const name=dialog.get_value('lesson_work_order');if(!name)return;
            const wo=(await frappe.call({method:'frappe.client.get',type:'GET',args:{doctype:'SHD Work Order',name},error:()=>{}})).message;
            if(dialog.get_value('lesson_work_order')!==name)return;
            if(wo?.status!=='Customer accepted'){frappe.msgprint('Công việc nguồn phải được khách nghiệm thu trước khi tạo bài học.');return;}
            const scoped=knowledgeScopes?.find(row=>['company','customer','site'].every(k=>(row[k]||null)===(wo[k]||null)));
            if(!scoped){dialog.get_primary_btn().prop('disabled',true);frappe.msgprint('Chưa có phạm vi soạn phù hợp công việc nguồn. Chọn lại phạm vi hoặc công việc.');return;}
            await dialog.set_value('knowledge_scope',scoped.id);
            const ws=await window.shd_c_ui?.getDoc('SHD Work Source',wo.source);
            const kind=ws?.incident?'SHD Incident':ws?.request?'SHD Request':ws?.pm_occurrence?'SHD PM Occurrence':null;
            const origin=kind?await window.shd_c_ui.getDoc(kind,ws.incident||ws.request||ws.pm_occurrence):null;
            const equipment=origin?.equipment?await window.shd_c_ui.getDoc('SHD Equipment',origin.equipment):null;
            if(dialog.get_value('lesson_work_order')===name&&equipment?.model)await dialog.set_value('model',equipment.model);
          };
        }
      }
      dialog.show();return dialog;
    }
    if(requestedType)return openFields(requestedType);
    const choose=commandDialog({title:'Tạo hồ sơ nghiệp vụ',fields:[{fieldname:'type',fieldtype:'Select',label:'Loại hồ sơ',options:Object.keys(catalog).map(value=>({value,label:recordTitles[value.replace('SHD ','')]||value})),reqd:1}],primary_action_label:'Tiếp tục',primary_action(values){choose.hide();openFields(values.type);}});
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

  function routeToDispatch(workOrder, options = {}) {
    frappe.route_options = workOrder ? {work_order: workOrder, view:options.edit?'schedule':'tech', action:options.edit?'assign':undefined, return_to:options.return_to} : null;
    return frappe.set_route('shd-dispatch');
  }

  async function openWorkDetail(host, id, options = {}) {
    await frappe.require('/assets/smart_helpdesk/js/operations_details.js');
    const detail=shd_work_details.open(host,id,options);
    await detail.ready;
    return detail;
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

  function openDispatchSchedule(refreshParent, initialWorkOrder, $pageHost, openWorkTab, options = {}) {
    let editAssignment=Boolean(options.edit);
    const view = createPresentation();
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

    const extra=$('<details class="shd-form-details disp-extra"><summary>Bộ lọc thêm: kỹ năng, gói, khách hàng</summary></details>');
    const fields=$wrapper.find('.disp-skill,.disp-wo,.disp-customer,.disp-tech').parent().detach();extra.append(fields).appendTo($wrapper.children().first());
    const hiddenWo=$wrapper.find('.disp-wo').prop('hidden',true);
    const woPicker=frappe.ui.form.make_control({parent:hiddenWo.parent(),render_input:true,df:{fieldtype:'Link',fieldname:'work_order',options:'SHD Work Order',label:'Tìm công việc',default:filters.work_order,onchange(){hiddenWo.val(woPicker.get_value() || '').trigger('input');}}});
    readableLink(woPicker);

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
              <div class="disp-wo-pick" tabindex="0" aria-label="Chọn gói ${frappe.utils.escape_html(view.title('SHD Work Order',b.work_order,b.scope || 'Gói công việc'))}" data-wo="${frappe.utils.escape_html(b.work_order)}" style="cursor: pointer; padding: 6px 8px; border-radius: 6px; border: 1px solid ${isSel ? '#1D4ED8' : '#E2E8F0'}; background: ${isSel ? '#EFF6FF' : '#F8FAFC'}; margin-top: 4px; display: flex; justify-content: space-between; gap: 8px; align-items: center;">
                <div style="font-size: 11px;">
                  <div style="font-weight: 600; color: #0F172A;">
                    <span style="font-family: 'JetBrains Mono', monospace; color: #1D4ED8;">${frappe.utils.escape_html(slotStart)} → ${frappe.utils.escape_html(slotEnd)}</span>
                    · <a href="${deskRouteUrl('SHD Work Order', b.work_order)}" onclick="event.stopPropagation();">${frappe.utils.escape_html(view.title('SHD Work Order',b.work_order,b.scope || 'Gói công việc'))}</a>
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
          ? `${frappe.utils.escape_html(view.person(wo.technician))} (${frappe.utils.escape_html((wo.scheduled_start_local || '').slice(5, 16))})`
          : '<span style="color: #B45309;">Chưa gán</span>';
        return `
          <tr class="disp-wo-pick" data-wo="${frappe.utils.escape_html(wo.work_order)}" style="cursor: pointer; background: ${isSel ? '#EFF6FF' : '#FFFFFF'};">
            <td><button type="button" class="btn btn-xs btn-default m03-select-work" aria-pressed="${isSel}">${frappe.utils.escape_html(view.title('SHD Work Order',wo.work_order,wo.subject || wo.scope || 'Gói công việc'))}</button></td>
            <td>${woStatusBadge(wo.status)}</td>
            <td style="font-size: 11px;">${frappe.utils.escape_html(wo.customer || '')} / ${frappe.utils.escape_html(wo.site_title || wo.site || '')}</td>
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
              <th>Khách hàng / Địa điểm</th>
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
        : (defaultTech ? `<option value="${frappe.utils.escape_html(defaultTech)}" selected>${frappe.utils.escape_html(defaultTech)}</option>` : '<option value="">Chưa có KTV để chọn; kiểm tra quyền hồ sơ và lịch khả dụng</option>');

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
      const generatedPmScope = wo.origin_kind === 'PM_OCCURRENCE' && /^PM checklist \S+$/.test(wo.scope || '');
      const scopeLabel = workScope(wo);

      let disabledNotice = '';
      if (!canAssignRole) {
        disabledNotice = '<div style="padding: 8px 10px; background: #FFFBEB; border: 1px solid #FDE68A; border-radius: 6px; font-size: 11px; color: #B45309;">Vai trò hiện tại chỉ có quyền xem lịch; chỉ Điều phối viên hoặc Quản lý dịch vụ mới được gán/đổi lịch.</div>';
      } else if (!wo.can_reassign) {
        disabledNotice = `<div style="padding: 8px 10px; background: #FFFBEB; border: 1px solid #FDE68A; border-radius: 6px; font-size: 11px; color: #B45309;">Gói công việc đang ở trạng thái <b>${frappe.utils.escape_html(statusLabel(wo.status))}</b>. Chỉ đổi kỹ thuật viên hoặc khung giờ khi gói việc đang chờ phân công hoặc đã phân công.</div>`;
      }

      $panel.html(`
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #E2E8F0; padding-bottom: 8px;">
          <div>
            <a href="${deskRouteUrl('SHD Work Order', wo.work_order)}" style="font-size: 14px; font-weight: 700; color: #1D4ED8;">${frappe.utils.escape_html(view.title('SHD Work Order',wo.work_order,wo.subject || wo.scope || 'Gói công việc'))}</a>

          </div>
          ${woStatusBadge(wo.status)}
        </div>

        <div style="font-size: 12px; display: flex; flex-direction: column; gap: 4px; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px 10px;">
          <div><b>Khách hàng / Địa điểm:</b> ${frappe.utils.escape_html(wo.customer || '')} — ${frappe.utils.escape_html(wo.site_title || wo.site || '')}</div>
          <div>${view.source('SHD Work Order',wo.work_order,originLink+'<span>Phiên bản '+wo.revision+'</span>'+(generatedPmScope?'<p>Phạm vi gốc: '+frappe.utils.escape_html(wo.scope)+'</p>':''))}</div>
          <div><b>Thiết bị:</b> ${frappe.utils.escape_html(wo.equipment_code || wo.equipment || '-')} ${wo.equipment_model ? `(${frappe.utils.escape_html(wo.equipment_model)})` : ''}</div>
          <div><b>Phạm vi:</b> ${frappe.utils.escape_html(scopeLabel)}</div>
          <div><b>Lịch hiện tại:</b> ${wo.technician ? `${frappe.utils.escape_html(view.person(wo.technician))} (${frappe.utils.escape_html((wo.scheduled_start_local || '').slice(0, 16))} → ${frappe.utils.escape_html((wo.scheduled_end_local || '').slice(0, 16))})` : 'Chưa gán'}</div>
          <div><b>Vật tư:</b> ${materialBadge(wo.material_readiness)}</div>
          ${matItemsHtml}
        </div>

        ${disabledNotice}
        ${openWorkTab ? `<div class="m03-inspector-actions">
          <button type="button" class="btn btn-default btn-sm disp-open-tech">Xem công việc</button>
        </div>` : ''}

        ${editable ? `<button type="button" class="btn btn-default disp-edit-assignment">${editAssignment?'Ẩn form phân công':wo.technician?'Đổi lịch / kỹ thuật viên':'Phân công'}</button>` : ''}
        ${editable && editAssignment ? `        <fieldset style="display: flex; flex-direction: column; gap: 8px; min-width: 0;">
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
            <button class="btn btn-default btn-sm btn-suggest-slots" type="button">Gợi ý người & giờ trống</button>
            <button class="btn btn-default btn-sm btn-precheck-candidates" style="flex: 1;">Kiểm tra điều kiện</button>
            <button class="btn btn-primary btn-sm btn-submit-assign" style="flex: 1.4; background: #1D4ED8; border: none; color: #FFFFFF;">${wo.status === 'Assigned' ? 'Cập nhật lịch / Đổi KTV' : 'Xác nhận phân công'}</button>
          </div>
        </fieldset>

        <div class="disp-action-feedback" style="display: none; font-size: 12px; padding: 8px 10px; border-radius: 6px;"></div>
        <div class="disp-precheck-results" style="font-size: 11px;"></div>` : ''}
      `);
    }

    const assignmentDrafts=draftGuard($wrapper,'.disp-inspector input,.disp-inspector select');
    $wrapper.on('click','.disp-edit-assignment',()=>assignmentDrafts.run(()=>{editAssignment=!editAssignment;renderInspector();}));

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
        await view.load(scheduleData);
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

    $wrapper.on('click', '.btn-suggest-slots', async function() {
      const wo = findSelectedWo();
      if (!wo) return;
      const box = $wrapper.find('.disp-precheck-results').text('Đang tìm kỹ thuật viên và khung giờ phù hợp…');
      const start = fromDatetimeLocalValue($wrapper.find('.form-assign-start').val());
      const end = fromDatetimeLocalValue($wrapper.find('.form-assign-end').val());
      const duration = Math.round((new Date(end.replace(' ', 'T')) - new Date(start.replace(' ', 'T'))) / 60000);
      try {
        const {message} = await frappe.call({method:'smart_helpdesk.workflow_assist.dispatch_suggestions',
          args:{work_order_id:wo.work_order,required_skill:$wrapper.find('.form-assign-skill').val().trim(),
            starts_at:start,duration_minutes:Number.isFinite(duration) && duration > 0 ? duration : 120}});
        if (findSelectedWo()?.work_order !== wo.work_order) return;
        box.empty();
        if (!message.suggestions.length) return box.text('Chưa tìm được khung giờ phù hợp trong 7 ngày. Kiểm tra kỹ năng, lịch khả dụng và vật tư.');
        $('<p></p>').text('Chọn một gợi ý rồi xác nhận phân công. Hệ thống sẽ kiểm tra lại lịch và vật tư khi lưu.').appendTo(box);
        for (const suggestion of message.suggestions) {
          $('<button type="button" class="btn btn-default btn-sm" style="margin:4px;"></button>')
            .text(`${suggestion.label} · ${suggestion.starts_at.slice(0,16)} → ${suggestion.ends_at.slice(0,16)}`)
            .on('click', () => {
              if (findSelectedWo()?.work_order !== wo.work_order) return;
              $wrapper.find('.form-assign-tech').val(suggestion.technician);
              $wrapper.find('.form-assign-start').val(toDatetimeLocalValue(suggestion.starts_at));
              $wrapper.find('.form-assign-end').val(toDatetimeLocalValue(suggestion.ends_at));
              $wrapper.find('.form-assign-skill').val(suggestion.required_skill);
              box.text('Đã điền gợi ý. Kiểm tra và bấm Xác nhận phân công để lưu.');
            }).appendTo(box);
        }
      } catch (error) { box.text(extractServerError(error)); }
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
          assignmentDrafts.clear();editAssignment=false;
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

    $wrapper.children().first().addClass('disp-list-tools');
    const canvas=singleCanvas($wrapper,{queue:'.disp-queue',detail:'.disp-inspector',openOn:'.disp-wo-pick',
      initial:Boolean(initialWorkOrder),listTools:'.disp-list-tools'});
    const timeline=$wrapper.find('.disp-timeline-body').parent(), backlog=$wrapper.find('.disp-backlog-body').parent();
    sectionTabs($wrapper.find('.disp-queue'),[
      {key:'backlog',label:'Công việc cần điều phối',nodes:backlog},
      {key:'calendar',label:'Lịch kỹ thuật viên',nodes:timeline}
    ],'backlog');
    if (dialog) dialog.show();
    loadSchedule();
    return {
      guard:fn=>assignmentDrafts.run(fn),
      refresh(workOrder = '', edit = false) {
        editAssignment=Boolean(edit);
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

  function openTechnicianWorkspace(refreshParent, initialWorkOrder, $pageHost, openWorkTab, options = {}) {
    const view = createPresentation();
    let techPanel=options.panel || null;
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

    const drafts=draftGuard($wrapper, '.tech-detail-pane input,.tech-detail-pane select,.tech-detail-pane textarea');
    async function runTechCommand(command, payload, freezeMsg) {
      if (isSubmitting) return null;
      isSubmitting = true;
      $wrapper.prop('inert',true).attr('aria-busy','true');
      const clockField = command === 'start_visit' ? '.tech-start-at' : command === 'finish_visit' ? '.tech-finish-at' : command === 'restore' ? '.tech-restore-at' : null;
      if (clockField && !$wrapper.find(`.tech-custom-time[data-time-target="${clockField}"]`).is(':checked')) {
        const {occurred_at, ...input} = payload;
        payload.occurred_at = intent.timestamp(command, input, currentServerDatetime);
      }
      const key = intent.key(command, payload);
      try {
        const res = await executeCommand(command, payload, key, freezeMsg || 'Đang thực hiện thao tác...');
        intent.clear();
        drafts.clear();
        if (dialog) dialog.shdDirty = false;
        frappe.show_alert({
          message: `Đã ghi nhận: ${labels[command] || command}`,
          indicator: 'green'
        });
        techPanel=null;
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
        $wrapper.prop('inert',false).attr('aria-busy','false');
      }
    }

    function renderWoList() {
      const rows=wsData?.work_orders || [];
      $wrapper.find('.tech-wo-count').text(`${rows.length} công việc`);
      $wrapper.find('.tech-scope-badge').text(wsData?.is_pure_technician?'Công việc của tôi':'Theo phạm vi được giao');
      $wrapper.find('.tech-wo-list').html(rows.length?rows.map(w=>`
        <button type="button" class="shd-tech-wo-item" data-wo="${frappe.utils.escape_html(w.work_order)}">
          <span class="shd-list-title"><strong>${frappe.utils.escape_html(view.title('SHD Work Order',w.work_order,w.subject || w.scope || 'Công việc'))}</strong>
            <small>${frappe.utils.escape_html([w.equipment_code,w.site_title].filter(Boolean).join(' · '))}</small></span>
          <span class="shd-list-tail">${statusBadgeHtml(w.status)}
            ${w.callback_context?.is_callback?'<span class="badge">Tái phát</span>':''}
            ${Number(w.callback_context?.visit_count || 0)>1?'<span class="badge">'+Number(w.callback_context.visit_count)+' lượt</span>':''}
            <small>${ui.time(w.scheduled_start_local)}</small> ›</span>
        </button>`).join(''):'<p class="shd-ui-empty">Chưa có công việc phù hợp bộ lọc.</p>');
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
      const loggableVisits = visits.filter(v => ['Completed', 'Incomplete'].includes(v.status) && suggestedVisitHours(v) > 0);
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

      const cbInfo = `${Number(cb.visit_count || 0)} lượt tác nghiệp${cb.is_callback
        ? ' · <strong style="color:#B91C1C;">Ca tái phát</strong>' : ''}${cb.visit_count > 1
        ? ' · <span style="color:#B45309;">Nhiều lượt xử lý (ảnh hưởng FTFR)</span>' : ''}`;

      let startCardHtml = '';
      if (wf.can_start_visit) {
        startCardHtml = `
          <div class="shd-tech-card" data-section="start-visit">
            <div style="font-weight: 600; font-size: 13px; margin-bottom: 8px;">Bắt đầu chuyến đi</div>
            <div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end;">
              <div style="flex: 1; min-width: 0;">
                <p style="font-size:12px;">Thời điểm bắt đầu được ghi khi bấm nút.</p>
                <label><input type="checkbox" class="tech-custom-time" data-time-target=".tech-start-at"> Ghi nhận vào thời điểm khác</label>
                <input type="datetime-local" class="form-control input-sm tech-start-at" value="${toDatetimeLocalValue(nowStr)}" hidden>
              </div>
              <button type="button" class="btn btn-primary btn-sm tech-btn-start-visit">Bắt đầu chuyến</button>
            </div>
          </div>
        `;
      }

      let evidenceCardHtml = '';
      const targetOpts = [];
      if (activeVisit) {
        targetOpts.push(`<option value="SHD Visit::${frappe.utils.escape_html(activeVisit.visit)}">Lượt ${activeVisit.sequence || visits.length} · Đang thực hiện</option>`);
      }
      targetOpts.push(`<option value="SHD Work Order::${frappe.utils.escape_html(wo.work_order)}">Gói công việc đang chọn</option>`);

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
            <span style="font-weight: 600; font-size: 13px;">Bằng chứng hiện trường riêng tư</span>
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
            <div style="font-weight: 600; font-size: 13px; margin-bottom: 4px;">Vật tư giữ chỗ & Xuất dùng</div>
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
            <div style="font-weight: 600; font-size: 13px; margin-bottom: 4px;">Vật tư giữ chỗ & Xuất dùng</div>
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
            <div style="font-weight: 600; font-size: 13px; margin-bottom: 8px;">Kết thúc chuyến đi hiện tại (lượt hiện tại)</div>
            <div class="shd-tech-row-2">
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Kết quả thực hiện</label>
                <input type="text" class="form-control input-sm tech-finish-outcome" placeholder="vd: Đã thay van áp suất, chạy thử ổn">
              </div>
              <div>
                <p style="font-size:12px;">Thời điểm kết thúc được ghi khi bấm nút.</p>
                <label><input type="checkbox" class="tech-custom-time" data-time-target=".tech-finish-at"> Ghi nhận vào thời điểm khác</label>
                <input type="datetime-local" class="form-control input-sm tech-finish-at" value="${toDatetimeLocalValue(nowStr)}" hidden>
              </div>
            </div>
            <div style="margin-top: 8px;">
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Ghi chú bằng chứng hiện trường</label>
              <textarea rows="2" class="form-control input-sm tech-finish-notes" placeholder="Mô tả tình trạng thiết bị, kiểm tra an toàn..."></textarea>
            </div>
            <div style="margin-top: 8px;">
              <label style="font-size: 12px; display: flex; align-items: center; gap: 6px; cursor: pointer;">
                <span>Kết quả lượt thực hiện</span>
                <select class="form-control tech-finish-completed" aria-label="Kết quả lượt thực hiện"><option value="">Chọn kết quả…</option><option value="1">Đã hoàn thành lượt</option><option value="0">Cần quay lại / Chưa hoàn thành</option></select>
              </label>
            </div>
            <button type="button" class="btn btn-primary btn-sm tech-btn-finish-visit" data-visit="${frappe.utils.escape_html(activeVisit.visit)}" style="margin-top: 8px;">Kết thúc chuyến</button>
          </div>
        `;
      }

      let logTimeCardHtml = '';
      if (wf.can_log_time && loggableVisits.length) {
        const vOpts = loggableVisits.map(v => {
          const rem = suggestedVisitHours(v);
          return `<option value="${frappe.utils.escape_html(v.visit)}" data-rem="${rem}">Lượt ${v.sequence || ''} · ${ui.time(v.ended_at_local || v.ended_at)} (${frappe.utils.escape_html(statusLabel(v.status))}, tối đa còn ${rem === '' ? '?' : rem} giờ)</option>`;
        }).join('');
        const firstRem = suggestedVisitHours(loggableVisits[0]);
        const defaultHrs = Number(firstRem);
        logTimeCardHtml = `
          <div class="shd-tech-card" data-section="log-time">
            <div style="font-weight: 600; font-size: 13px; margin-bottom: 8px;">Ghi nhận giờ công</div>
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
                <input type="number" step="any" min="0" class="form-control input-sm tech-log-billable" value="0">
              </div>
            </div>
            <p style="font-size:12px;color:#475569;">Giờ thực tế gợi ý từ thời lượng lượt chưa ghi công. Kiểm tra phần thi công/di chuyển/chờ và xác nhận giờ tính phí theo hợp đồng trước khi lưu.</p>
            <button type="button" class="btn btn-default btn-sm tech-btn-log-time" style="margin-top: 8px;">Xác nhận giờ công</button>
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
            <div style="font-weight: 600; font-size: 13px; color: #065F46; margin-bottom: 4px;">Xác nhận hoàn tất kỹ thuật / Khôi phục vận hành</div>
            <div style="font-size: 11px; color: #047857; margin-bottom: 8px;">
              Thao tác này xác nhận <strong>hoàn tất kỹ thuật</strong>. Khách hàng nghiệm thu và đóng yêu cầu là các bước tiếp theo.
            </div>
            <div class="shd-tech-row-2">
              <div>
                <label style="font-size: 11px; color: #065F46; display: block; margin-bottom: 2px;">Tiêu chí khôi phục</label>
                <input type="text" class="form-control input-sm tech-restore-criteria" placeholder="Tiêu chí kiểm tra theo máy và phạm vi công việc">
              </div>
              <div>
                <label style="font-size: 11px; color: #065F46; display: block; margin-bottom: 2px;">Thời điểm khôi phục</label>
                <label><input type="checkbox" class="tech-custom-time" data-time-target=".tech-restore-at"> Ghi nhận vào thời điểm khác</label>
                <input type="datetime-local" class="form-control input-sm tech-restore-at" value="${toDatetimeLocalValue(nowStr)}" hidden>
              </div>
            </div>
            <div class="shd-tech-row-3">
              <div>
                <label style="font-size: 11px; color: #065F46; display: block; margin-bottom: 2px;">Chỉ tiêu đo</label>
                <input type="text" class="form-control input-sm tech-restore-metric" placeholder="Tên chỉ tiêu đo">
              </div>
              <div>
                <label style="font-size: 11px; color: #065F46; display: block; margin-bottom: 2px;">Giá trị</label>
                <input type="number" step="any" class="form-control input-sm tech-restore-value" placeholder="Kết quả đo thực tế">
              </div>
              <div>
                <label style="font-size: 11px; color: #065F46; display: block; margin-bottom: 2px;">Đơn vị</label>
                <input type="text" class="form-control input-sm tech-restore-unit" placeholder="Đơn vị đo">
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
              Khôi phục lúc: ${frappe.utils.escape_html(ui.time(wo.restored_at))} · Nghiệm thu lúc: ${frappe.utils.escape_html(ui.time(wo.accepted_at))}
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
                  <strong>Lượt ${v.sequence}</strong>
                  ${statusBadgeHtml(v.status)}
                </div>
                <div style="font-size: 11px; color: #475569; margin-top: 3px;">
                  Bắt đầu: ${frappe.utils.escape_html(ui.time(v.started_at_local))} · Kết thúc: ${frappe.utils.escape_html(v.ended_at_local || 'Đang mở')}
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
              <div style="font-size: 15px; font-weight: 700;">${frappe.utils.escape_html(view.title('SHD Work Order',wo.work_order,wo.subject || wo.scope || 'Gói công việc'))}</div>
              <div style="font-size: 12px; color: #475569; margin-top: 2px;">
                Khách hàng: <strong>${frappe.utils.escape_html(wo.customer || '')}</strong> · Địa điểm: ${frappe.utils.escape_html(wo.site_title || wo.site || '')}
                ${wo.equipment_code ? ` · Thiết bị: ${frappe.utils.escape_html(wo.equipment_code)} (${frappe.utils.escape_html(wo.equipment_model || '')})` : ''}
              </div>
              <div style="font-size: 11px; color: #64748B; margin-top: 2px;">
                KTV: ${frappe.utils.escape_html(view.person(wo.technician))} · Hạn phản hồi: ${ui.time(wo.response_due)} · Hạn khôi phục: ${ui.time(wo.restoration_due)}
              </div>
            </div>
            <div>${statusBadgeHtml(wo.status)}</div>
          </div>

          <div style="margin-top: 8px; font-size: 12px; padding: 6px 8px; border-radius: 6px; background: #F8FAFC; border: 1px solid #E2E8F0;">
            ${cbInfo}
            ${cb.incident ? view.source('SHD Incident',cb.incident) : ''}
            ${cb.is_callback && cb.callback_of ? view.source('SHD Incident',cb.callback_of) : ''}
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
        await view.load(wsData);
        if (wsData.server_now_local) {
          const srvMs = new Date(String(wsData.server_now_local).replace(' ', 'T')).getTime();
          if (Number.isFinite(srvMs)) {
            serverClockDeltaMs = srvMs - Date.now();
          }
        }
        selectedWoName = wsData.selected_work_order || ((wsData.work_orders || [])[0] && wsData.work_orders[0].work_order) || null;
        renderWoList();
        renderDetail();
        arrangeTech();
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

    function arrangeTech() {
      const pane=$wrapper.find('.tech-detail-pane'), wf=wsData?.detail?.workflow_state || {};
      if(options.single){
        pane.children().first().remove();
        const measure=pane.find('.tech-restore-metric').closest('.shd-tech-row-3');
        if(measure.length){
          measure.addClass('tech-measure-row');
          $('<button type="button" class="btn btn-default btn-sm tech-add-measure">Thêm chỉ tiêu đo</button>').insertAfter(measure);
        }
        const key=options.panel || 'history';
        const selector={start:'start-visit',finish:'finish-visit',time:'log-time',restore:'restore',evidence:'evidence',materials:'materials'}[key] || 'visit-history';
        pane.children().prop('hidden',true);pane.find(`[data-section="${selector}"]`).prop('hidden',false);
        if(!pane.find(`[data-section="${selector}"]`).length)pane.append('<p>Thao tác không còn khả dụng. Quay lại để tải trạng thái mới.</p>');
        return;
      }
      pane.find('.shd-tech-steps').remove();
      const entries=[
        {key:'start',label:'Bắt đầu lượt',nodes:pane.find('[data-section="start-visit"]')},
        {key:'evidence',label:'Bằng chứng & vật tư',nodes:pane.find('[data-section="evidence"],[data-section="materials"]')},
        {key:'finish',label:'Kết thúc lượt',nodes:pane.find('[data-section="finish-visit"]')},
        {key:'time',label:'Giờ công',nodes:pane.find('[data-section="log-time"]')},
        {key:'restore',label:'Thử máy & hoàn tất kỹ thuật',nodes:pane.find('[data-section="restore"]')},
        {key:'history',label:'Lịch sử lượt',nodes:pane.find('[data-section="visit-history"]')}
      ].filter(e=>e.nodes.length);
      const preferred=techPanel || (pane.find('.tech-log-hours').length?'time':wf.can_restore?'restore':wf.can_finish_visit?'evidence':wf.can_start_visit?'start':'history');
      const holder=$('<div class="tech-action-nav"></div>').insertAfter(pane.children().first());
      sectionTabs(holder,entries,preferred,key=>{techPanel=key;});
      const wo=wsData?.detail?.work_order;
      if(wo)pane.children().first().append(view.source('SHD Work Order',wo.work_order));
      const measure=pane.find('.tech-restore-metric').closest('.shd-tech-row-3');
      if(measure.length){
        measure.addClass('tech-measure-row');
        $('<button type="button" class="btn btn-default btn-sm tech-add-measure">Thêm chỉ tiêu đo</button>').insertAfter(measure);
      }
    }
    $wrapper.on('click','.tech-add-measure',function(){
      const row=$wrapper.find('.tech-measure-row').first().clone();row.find('input').val('');
      $('<button type="button" class="btn btn-default btn-xs tech-remove-measure">Xóa chỉ tiêu</button>').appendTo(row);
      row.insertBefore(this);
    });
    $wrapper.on('click','.tech-remove-measure',function(){$(this).closest('.tech-measure-row').remove();});
    $wrapper.on('change', '.tech-filter-status', function() {
      filterStatus = $(this).val();
      loadWorkspace(null);
    });

    $wrapper.on('change', '.tech-include-completed', function() {
      includeCompleted = $(this).is(':checked');
      loadWorkspace(null);
    });

    $wrapper.on('click', '.tech-btn-refresh', () => drafts.run(()=>loadWorkspace(selectedWoName)));

    $wrapper.on('click', '.shd-tech-wo-item', function() {
      const woId = $(this).attr('data-wo');
      if (woId && !isSubmitting) {
        if(drafts.dirty){const row=this;drafts.run(()=>$(row).trigger('click'));return;}
        techPanel=null;
        selectedWoName = woId;
        $wrapper.find('.tech-detail-pane').html('<div class="shd-tech-card" role="status">Đang tải gói công việc…</div>');
        loadWorkspace(woId);
      }
    });

    $wrapper.on('change', '.tech-custom-time', function() {
      $wrapper.find(this.dataset.timeTarget).prop('hidden', !this.checked);
    });
    const visitTimestamp = selector => $wrapper.find(`.tech-custom-time[data-time-target="${selector}"]`).is(':checked')
      ? fromDatetimeLocalValue($wrapper.find(selector).val()) : currentServerDatetime();

    $wrapper.on('click', '.tech-btn-start-visit', async function() {
      if (!selectedWoName) return;
      const occurredAt = visitTimestamp('.tech-start-at');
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
      const occurredAt = visitTimestamp('.tech-finish-at');
      const completion=$wrapper.find('.tech-finish-completed').val();
      if(completion===''){frappe.msgprint('Chọn kết quả hoàn thành lượt hoặc cần quay lại.');return;}
      const completed = completion==='1';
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
        const val = rem;
        $wrapper.find('.tech-log-hours').val(val);
        $wrapper.find('.tech-log-billable').val(0);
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
      const occurredAt = fromDatetimeLocalValue($wrapper.find('.tech-restore-at').val()) || currentServerDatetime();
      const measurements=$wrapper.find('.tech-measure-row').map(function(){return {
        metric:$(this).find('.tech-restore-metric').val().trim(),value:$(this).find('.tech-restore-value').val().trim(),unit:$(this).find('.tech-restore-unit').val().trim()};}).get();
      if (!criteria || !measurements.length || measurements.some(m=>!m.metric || m.value==='' || !m.unit)) {
        frappe.msgprint('Vui lòng nhập đầy đủ tiêu chí và thông số đo kiểm trước khi xác nhận hoàn tất kỹ thuật.');
        return;
      }
      await runTechCommand('restore', {
        work_order_id: selectedWoName,
        criteria,
        measurements,
        occurred_at: occurredAt
      }, 'Đang ghi nhận hoàn tất kỹ thuật...');
    });

    $wrapper.on('click', '.tech-open-acceptance', () => openWorkTab?.('acceptance', selectedWoName));
    const canvas=singleCanvas($wrapper,{queue:'.shd-tech-grid > .shd-tech-card',detail:'.tech-detail-pane',
      openOn:'.tech-wo-list [data-wo]',initial:Boolean(initialWorkOrder),listTools:'.tech-list-tools',guard:leave=>drafts.run(leave)});
    $wrapper.children('.shd-tech-card').first().addClass('tech-list-tools');canvas.refresh();
    if(options.single){$wrapper.children('.shd-back-list,.tech-list-tools').remove();$wrapper.find('.shd-tech-grid > .shd-tech-card').remove();}
    if (dialog) dialog.show();
    loadWorkspace(selectedWoName);
    return {refresh(id){if(id)canvas.open();return loadWorkspace(id);},guard:fn=>{
      if(isSubmitting)return frappe.show_alert({message:'Đang ghi nhận, vui lòng đợi kết quả.',indicator:'orange'});
      return drafts.run(fn);
    }};
  }

  function deskRouteUrl(doctype, name) {
    if (!doctype || !name) return '#';
    const slug = (frappe.router && frappe.router.slug)
      ? frappe.router.slug(doctype)
      : String(doctype).toLowerCase().replace(/\s+/g, '-');
    const path=`/desk/${slug}/${encodeURIComponent(name)}`;
    return window.shd_workspace_url?.(path)||path;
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
    const view = createPresentation();
    ensureTechWorkspaceStyles();

    let selectedEqId = initialEquipment || null;
    let activeTab = 'wo';
    let dirFilters = { search: '', status: '', criticality: '', offset: 0, limit: 15 };
    let histState = {
      wo_offset: 0, wo_limit: 8, wo_status: '', wo_group:'active', wo_search:'',
      pm_offset: 0, pm_limit: 8, pm_status: '',
      finding_offset: 0, finding_limit: 8, finding_status: ''
    };
    let dirData = null;
    let profileData = null;
    let profileSequence = 0;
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
                <option value="Critical">Rất quan trọng</option>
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
      const rows=dirData?.items || [];
      $wrapper.find('.eq-dir-meta').text(`${rows.length} thiết bị`);
      $wrapper.find('.eq-dir-list').html(rows.length?rows.map(eq=>`
        <button type="button" class="shd-tech-wo-item eq-item-row" data-eq="${frappe.utils.escape_html(eq.equipment)}">
          <span class="shd-list-title"><strong>${frappe.utils.escape_html(eq.model || 'Thiết bị')} · ${frappe.utils.escape_html(eq.equipment_code)}</strong>
            <small>${frappe.utils.escape_html(eq.site_title || '')} · S/N ${frappe.utils.escape_html(eq.serial_number || '')}</small></span>
          <span class="shd-list-tail">${Number(eq.open_findings_count || eq.open_findings || 0)>0?'<span class="badge">'+Number(eq.open_findings_count || eq.open_findings)+' bất thường</span>':''}
            ${frappe.utils.escape_html(eq.status==='Active'?'Đang hoạt động':statusLabel(eq.status))} ›</span>
        </button>`).join(''):'<p class="shd-ui-empty">Chưa có thiết bị khớp bộ lọc.</p>');
      $wrapper.find('.eq-dir-prev').prop('disabled',!dirFilters.offset);
      $wrapper.find('.eq-dir-next').prop('disabled',!dirData?.page?.has_more);
    }

    function renderProfile() {
      const pane=$wrapper.find('.eq-profile-pane'), d=profileData;
      if(selectedEquipmentWork && pane.find('.shd-work-detail').length)return;
      $wrapper.children('.shd-back-list').prop('hidden',false);
      if(!d?.equipment){pane.html('<p>Chọn thiết bị để xem hồ sơ.</p>');return;}
      const eq=d.equipment, sum=d.summary, esc=value=>frappe.utils.escape_html(String(value ?? ''));
      const source=(type,id)=>view.source(type,id);
      const pages=(kind,page)=>`<div class="shd-inline-pages"><button type="button" class="btn btn-default eq-${kind}-prev" ${!page.offset?'disabled':''}>Trang trước</button><span>Trang ${Math.floor(page.offset/(page.limit || 8))+1}</span><button type="button" class="btn btn-default eq-${kind}-next" ${!page.has_more?'disabled':''}>Trang sau</button></div>`;
      let body='';
      if(activeTab==='wo'){
        const groups=[['active','Đang xử lý',sum.active_work_orders],['acceptance','Chờ nghiệm thu',sum.awaiting_acceptance],['history','Lịch sử',sum.historical_work_orders]];
        body=`<div class="shd-history-tools"><div class="shd-subnav">${groups.map(([key,title,count])=>`<button type="button" data-work-group="${key}" aria-pressed="${histState.wo_group===key}">${title} (${count || 0})</button>`).join('')}</div>
          <label>Tìm công việc<input type="search" class="form-control eq-wo-search" value="${esc(histState.wo_search)}" placeholder="Nội dung công việc…"></label>
          <label>Trạng thái<select class="form-control eq-wo-status"><option value="">Tất cả trong nhóm</option>${({active:['Planned','Assigned','In progress'],acceptance:['Technically complete'],history:['Customer accepted','Closed','Cancelled']}[histState.wo_group]).map(st=>`<option value="${st}" ${histState.wo_status===st?'selected':''}>${esc(statusLabel(st))}</option>`).join('')}</select></label></div>
          ${(d.work_orders.items || []).map(w=>`<button type="button" class="eq-work-row shd-record-row" data-wo="${esc(w.work_order)}">
            <span class="shd-row-date">${esc(w.business_date_label)}<small>${w.business_date?esc(ui.time(w.business_date)):'—'}</small></span>
            <span class="shd-list-title"><strong>${esc(view.title('SHD Work Order',w.work_order,w.scope || 'Công việc'))}</strong><small>${esc(statusLabel(w.origin_kind))} · ${esc(view.person(w.technician))} · ${w.visit_count || 0} lượt</small>${w.latest_outcome?`<span class="shd-outcome-preview">${esc(w.latest_outcome)}</span>`:''}</span>
            <span>${esc(statusLabel(w.status))} ›</span></button>`).join('') || '<p class="shd-ui-empty">Chưa có công việc khớp bộ lọc.</p>'}${pages('wo',d.work_orders.page)}`;
      }else if(activeTab==='pm'){
        const plans=(d.active_plans || []);
        body=`<details class="shd-plan-summary"><summary>Kế hoạch bảo trì (${plans.length})</summary>${plans.map(plan=>`<div><strong>${esc(view.title('SHD PM Plan',plan.plan,'Bảo trì định kỳ'))}</strong> · ${esc(statusLabel(plan.status))}<p>${plan.interval_days} ngày/lần · ${esc(view.person(plan.service_owner))} · ${(plan.checklist || []).length} bước</p>${plan.status==='Draft' && (frappe.session.user==='Administrator' || (frappe.user_roles || []).includes('AIS Service Manager'))?`<button type="button" class="btn btn-default eq-activate-plan" data-plan="${esc(plan.plan)}">Kích hoạt kế hoạch</button>`:''}${source('SHD PM Plan',plan.plan)}</div>`).join('') || '<p>Chưa có kế hoạch bảo trì.</p>'}</details>
          <label>Trạng thái kỳ<select class="form-control eq-pm-status"><option value="">Tất cả</option>${['Scheduled','Completed','Cancelled'].map(st=>`<option value="${st}" ${histState.pm_status===st?'selected':''}>${esc(statusLabel(st))}</option>`).join('')}</select></label>
          ${(d.pm_occurrences.items || []).map(pm=>`<button type="button" class="shd-record-row eq-open-pm-occ" data-occ="${esc(pm.occurrence)}"><span class="shd-list-title"><strong>Bảo trì · Hạn gốc ${esc(ui.time(pm.due_original,true))}</strong><small>${pm.due_adjusted?'Hoãn đến '+esc(ui.time(pm.due_adjusted,true)):''}${pm.completed_at?' · Hoàn thành '+esc(ui.time(pm.completed_at)):''}${pm.open_findings_count?' · '+pm.open_findings_count+' bất thường còn mở':''}</small></span><span>${['OVERDUE','DUE_SOON'].includes(pm.pm_due_state)?pmDueBadgeHtml(pm.pm_due_state):''} ${esc(statusLabel(pm.status))} ›</span></button>`).join('') || '<p>Chưa có kỳ bảo trì khớp bộ lọc.</p>'}${pages('pm',d.pm_occurrences.page)}`;
      }else if(activeTab==='finding'){
        body=`<label>Trạng thái bất thường<select class="form-control eq-find-status"><option value="">Tất cả</option>${['Open','Monitoring','Repair pending','Reviewed'].map(st=>`<option value="${st}" ${histState.finding_status===st?'selected':''}>${esc(statusLabel(st))}</option>`).join('')}</select></label>
          ${(d.findings.items || []).map(f=>`<button type="button" class="shd-record-row eq-open-finding" data-finding="${esc(f.finding)}"><span class="shd-list-title"><strong>${esc(f.description || 'Bất thường')}</strong><small>${esc(statusLabel(f.severity))} · ${esc(view.person(f.service_owner))} · Hạn ${esc(ui.time(f.due_at_local))}</small></span><span>${esc(statusLabel(f.status))} ›</span></button>`).join('') || '<p>Chưa có bất thường khớp bộ lọc.</p>'}${pages('find',d.findings.page)}`;
      }else{
        const configuration=Object.entries(eq.configuration || {});
        const labels={asset_name:'Tên thiết bị',line:'Dây chuyền',commissioned_year:'Năm đưa vào sử dụng',shift_pattern:'Ca vận hành',document_note:'Ghi chú',synthetic:'Dữ liệu mô phỏng'};
        body=`<dl class="shd-detail-facts"><dt>Khách hàng</dt><dd>${esc(eq.customer)}</dd><dt>Công ty dịch vụ</dt><dd>${esc(eq.company)}</dd><dt>Mức quan trọng</dt><dd>${esc(statusLabel(eq.criticality))}</dd></dl>
          <h4>Cấu hình</h4><dl class="shd-detail-facts">${configuration.filter(([k])=>k!=='synthetic').map(([key,value])=>`<dt>${esc(labels[key] || key)}</dt><dd>${esc(typeof value==='object'?JSON.stringify(value):value)}</dd>`).join('')}</dl>
          <h4>Phụ tùng tương thích</h4>${d.compatibility_restricted?'<p>Cần quyền xem kho để đọc phụ tùng.</p>':`<ul>${(d.compatible_items || []).map(c=>`<li>${esc(c.item_name || c.item)}</li>`).join('')}</ul>`}${source('SHD Equipment',eq.equipment)}`;
      }
      pane.html(`<header class="shd-detail-heading"><h3>${esc(eq.model)} · ${esc(eq.equipment_code)}</h3><p>Serial ${esc(eq.serial_number)} · ${esc(eq.site_title)} · ${esc(eq.status==='Active'?'Đang hoạt động':statusLabel(eq.status))}</p></header>
        <nav class="eq-context-metrics" aria-label="Việc cần chú ý của máy"><button type="button" data-eq-metric="active">${sum.active_work_orders || 0} việc đang xử lý</button><button type="button" data-eq-metric="acceptance">${sum.awaiting_acceptance || 0} chờ nghiệm thu</button><button type="button" data-eq-metric="pm">${sum.open_pm_occurrences || 0} kỳ PM chưa hoàn thành</button><button type="button" data-eq-metric="finding">${sum.open_findings || 0} bất thường còn mở</button></nav>
        <nav class="shd-subnav" aria-label="Hồ sơ máy">${[['wo','Công việc'],['pm','Bảo trì'],['finding','Bất thường'],['record','Hồ sơ']].map(([key,title])=>`<button type="button" class="eq-tab-btn" data-tab="${key}" aria-selected="${activeTab===key}">${title}</button>`).join('')}</nav><section class="eq-profile-content">${body}</section>`);
    }

    let workDetail, selectedEquipmentWork;
    async function openEquipmentWork(id){
      const show=async()=>{
        selectedEquipmentWork=id;
        $wrapper.children('.shd-back-list').prop('hidden',true);
        workDetail=await openWorkDetail($wrapper.find('.eq-profile-pane'),id,{backLabel:'← Hồ sơ máy',
          onBack:async()=>{workDetail=null;selectedEquipmentWork=null;await loadProfile(selectedEqId);$wrapper.find('.eq-work-row').filter((_,node)=>node.dataset.wo===id)[0]?.focus({preventScroll:true});},
          returnTo:{page:'shd-maintenance',equipment:selectedEqId,work_order:id}});
      };
      return workDetail?workDetail.guard(show):show();
    }
    $wrapper.on('click','.eq-work-row',function(){openEquipmentWork(this.dataset.wo);});
    $wrapper.on('click','.eq-activate-plan',async function(){try{const doc=await frappe.db.get_doc('SHD PM Plan',this.dataset.plan);await openCommand(doc,()=>loadProfile(selectedEqId),{command:'activate',stayOnPage:true});}catch(error){frappe.msgprint('Không mở được kế hoạch. Tải lại hồ sơ để kiểm tra quyền và trạng thái mới.');}});
    $wrapper.on('click','[data-work-group]',function(){histState.wo_group=this.dataset.workGroup;histState.wo_status='';histState.wo_offset=0;loadProfile(selectedEqId);});
    $wrapper.on('click','[data-eq-metric]',function(){
      const key=this.dataset.eqMetric;activeTab=['active','acceptance'].includes(key)?'wo':key;
      if(activeTab==='wo'){histState.wo_group=key;histState.wo_status='';histState.wo_offset=0;}
      loadProfile(selectedEqId);
    });
    let historySearchTimer;
    $wrapper.on('input','.eq-wo-search',function(){histState.wo_search=this.value;histState.wo_offset=0;clearTimeout(historySearchTimer);historySearchTimer=setTimeout(()=>loadProfile(selectedEqId),300);});
    $wrapper.on('click','.eq-open-finding',function(){
      const finding=profileData.findings.items.find(f=>f.finding===this.dataset.finding);
      if(!finding)return;
      const canMaintain=frappe.session.user==='Administrator' || (frappe.user_roles || []).some(role=>['AIS Dispatcher','AIS Service Manager','AIS Field Technician'].includes(role));
      if(!canMaintain){
        $wrapper.children('.shd-back-list').prop('hidden',true);
        $wrapper.find('.eq-profile-pane').html(`<button type="button" class="btn btn-default eq-back-finding">← Hồ sơ máy</button><h3>${frappe.utils.escape_html(finding.description)}</h3><p>${frappe.utils.escape_html(statusLabel(finding.status))} · ${frappe.utils.escape_html(view.person(finding.service_owner))} · ${ui.time(finding.due_at)}</p>${view.source('SHD Finding',finding.finding)}`);
        return;
      }
      if(pageContext?.openFinding)return pageContext.openFinding(finding,selectedEqId);
      if(finding.pm_occurrence)return openPmWorkspace(()=>loadProfile(selectedEqId),finding.pm_occurrence.occurrence,selectedEqId,{finding:finding.finding});
    });
    $wrapper.on('click','.eq-back-finding',()=>loadProfile(selectedEqId));

    async function loadProfile(eqId) {
      const sequence=++profileSequence;
      const search=$wrapper.find('.eq-wo-search'),restoreSearch=search.is(':focus'),cursor=search[0]?.selectionStart;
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
        if(sequence!==profileSequence)return;
        profileData = (res && res.message && res.message.data) || null;
        await view.load(profileData);
        if(sequence!==profileSequence)return;
        renderProfile();
        if(restoreSearch){const input=$wrapper.find('.eq-wo-search')[0];if(input){input.focus({preventScroll:true});input.setSelectionRange(cursor,cursor);}}
      } catch (err) {
        $wrapper.find('.eq-profile-pane').html(`<div class="shd-tech-card" style="background: #FEF2F2; color: #991B1B; font-size: 12px;">${frappe.utils.escape_html(extractServerError(err))}</div>`);
      }
    }

    const mayCreate=frappe.session.user==='Administrator' || (frappe.user_roles || []).some(r=>['AIS Dispatcher','AIS Service Manager'].includes(r));
    if(mayCreate){
      $('<button type="button" class="btn btn-default btn-sm">Tạo hồ sơ thiết bị</button>').insertBefore($wrapper.find('.eq-btn-refresh')).on('click',()=>openMaster(()=>loadAll(), 'SHD Equipment'));
      $('<button type="button" class="btn btn-default btn-sm">Tạo kế hoạch bảo trì</button>').insertBefore($wrapper.find('.eq-btn-refresh')).on('click',()=>openMaster(()=>loadAll(), 'SHD PM Plan'));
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
        histState = { wo_offset: 0, wo_limit: 8, wo_status: '', wo_group: 'active', wo_search: '', pm_offset: 0, pm_limit: 8, pm_status: '', finding_offset: 0, finding_limit: 8, finding_status: '' };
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

    const canvas=singleCanvas($wrapper,{queue:'.shd-tech-grid > .shd-tech-card',detail:'.eq-profile-pane',
      openOn:'.eq-item-row',initial:Boolean(initialEquipment),listTools:'.eq-list-tools'});
    $wrapper.children('.shd-tech-card').first().addClass('eq-list-tools');
    canvas.refresh();
    if (dialog) dialog.show();
    const ready=loadAll(initialEquipment);
    return {ready,openWork:openEquipmentWork,refresh(id,keepWork=false){if(!keepWork)selectedEquipmentWork=null;if(id)canvas.open();return loadAll(id);}};
  }

  function openPmWorkspace(refreshParent, initialOccurrence, initialEquipment, pageContext) {
    const view = createPresentation();
    let pmMode='periods', pmPanel=pageContext?.finding?'findings':'checklist';
    let selectedFinding=pageContext?.finding || null;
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

    const dialog = !pageContext?.host && workspaceDialog({
      title: 'Bảo trì định kỳ & Bất thường',
      size: 'extra-large'
    });

    const $wrapper = $(`
      <div class="shd-tech-ws">
        <div class="shd-tech-card" style="background: #F8FAFC; display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end; justify-content: space-between;">
          <div class="shd-tech-row-3" style="flex: 1; margin-top: 0;">
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Mã thiết bị</label>
              <div class="pm-equipment-link"></div>
            </div>
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Trạng thái kỳ PM</label>
              <select class="form-control input-sm pm-filter-status">
                <option value="">Tất cả trạng thái</option>
                <option value="Scheduled">Đang mở</option>
                <option value="Completed">Đã hoàn thành</option>
              </select>
            </div>
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Lọc bất thường cần xử lý</label>
              <select class="form-control input-sm pm-filter-finding">
                <option value="">Đang mở / Theo dõi / Chờ sửa</option>
                <option value="Open">Mới phát hiện</option>
                <option value="Monitoring">Đang theo dõi</option>
                <option value="Repair pending">Cần sửa chữa</option>
                <option value="Reviewed">Đã xử lý</option>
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

    const drafts=draftGuard($wrapper, '.pm-detail-pane input,.pm-detail-pane select,.pm-detail-pane textarea,.pm-findings-queue-card input,.pm-findings-queue-card select');
    function checklistDraft(){
      syncDraftFindingsFromDom();
      const steps=$wrapper.find('.pm-step-row').map((_,row)=>({key:row.dataset.key,
        values:['result','value','reason','notes'].map(field=>$(row).find('.pm-step-'+field).val())})).get();
      return steps.some(step=>step.values.some(Boolean)) || draftFindings.length
        ? {occurrence:selectedOccId,steps,findings:[...draftFindings],customTime:$wrapper.find('.pm-custom-time').is(':checked'),at:$wrapper.find('.pm-complete-at').val()} : null;
    }
    function restoreChecklist(draft){
      if(!draft || draft.occurrence!==selectedOccId || wsData?.selected_occurrence?.status!=='Scheduled')return;
      draft.steps.forEach(step=>{
        const row=$wrapper.find('.pm-step-row').filter((_,node)=>node.dataset.key===step.key);
        ['result','value','reason','notes'].forEach((field,i)=>row.find('.pm-step-'+field).val(step.values[i]));
        row.find('.pm-step-reason').parent().prop('hidden',!['Not applicable','Not performed'].includes(step.values[0]));
      });
      $wrapper.find('.pm-custom-time').prop('checked',draft.customTime);
      $wrapper.find('.pm-complete-at').val(draft.at).prop('hidden',!draft.customTime);
      drafts.dirty=true;updateProgress();
    }
    async function runPmCommand(command, payload, freezeMsg) {
      if (isSubmitting) return null;
      isSubmitting = true;
      $wrapper.prop('inert',true).attr('aria-busy','true');
      const key = intent.key(command, payload);
      const draft=command==='complete_pm'?null:checklistDraft();
      try {
        const res = await executeCommand(command, payload, key, freezeMsg || 'Đang xử lý nghiệp vụ PM...');
        intent.clear();
        drafts.clear();
        if (dialog) dialog.shdDirty = false;
        frappe.show_alert({ message: `Đã ghi nhận: ${labels[command] || command}`, indicator: 'green' });
        const nextOcc = (command === 'generate_pm' && res && res.message && res.message.name)
          ? res.message.name
          : selectedOccId;
        if (command === 'complete_pm') draftFindings = [];
        await loadPmWorkspace(nextOcc);
        restoreChecklist(draft);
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
        $wrapper.prop('inert',false).attr('aria-busy','false');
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
      const automation = wsData.automation || {};
      const opts = plans.length
        ? plans.map(p => `<option value="${frappe.utils.escape_html(p.plan)}">${frappe.utils.escape_html(p.equipment_label || p.equipment)} · ${frappe.utils.escape_html(p.equipment_model || '')} · ${p.interval_days} ngày/lần · Hạn tiếp ${frappe.utils.escape_html(p.next_due || '')}</option>`).join('')
        : '<option value="">Không có kế hoạch bảo trì hiệu lực trong phạm vi được giao</option>';
      $bar.html(`
        <div class="shd-tech-card" style="background: #EFF6FF; border-color: #BFDBFE;">
          <div style="font-weight: 600; font-size: 12px; color: #1E40AF; margin-bottom: 6px;">Chuẩn bị kỳ bảo trì kế tiếp</div>
          <p class="pm-automation-note" style="font-size:12px;color:#334155;">${automation.pm_configured
            ? `Đã cấu hình lịch tự động${automation.pm_starts_on ? ' từ ' + frappe.utils.escape_html(automation.pm_starts_on) : ''}. Chuẩn bị trước ${automation.pm_horizon_days || 0} ngày; nút dưới dùng khi cần chủ động chuẩn bị.`
            : 'Chưa bật lịch tự động. Chọn kế hoạch để chuẩn bị kỳ kế tiếp; ngày và công việc được lấy từ kế hoạch.'}</p>
          <div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end;">
            <div style="flex: 2; min-width: 0;">
              <label style="font-size: 11px; color: #1E3A8A; display: block; margin-bottom: 2px;">Kế hoạch bảo trì đang hiệu lực</label>
              <select class="form-control input-sm pm-gen-plan">${opts}</select>
            </div>
            <button type="button" class="btn btn-primary btn-sm pm-btn-generate shd-tech-inline-btn" ${!plans.length ? 'disabled' : ''}>Chuẩn bị kỳ kế tiếp</button>
          </div>
        </div>
      `);
    }

    function renderOccurrenceList() {
      const rows=wsData?.occurrences || [];
      $wrapper.find('.pm-occ-count').text(`${rows.length} kỳ`);
      $wrapper.find('.pm-occ-list').html(rows.length?rows.map(o=>`
        <button type="button" class="shd-tech-wo-item pm-occ-row" data-occ="${frappe.utils.escape_html(o.occurrence)}">
          <span class="shd-list-title"><strong>${frappe.utils.escape_html(view.title('SHD PM Occurrence',o.occurrence,'Bảo trì '+(o.equipment_code || 'thiết bị')))}</strong>
            <small>${o.due_adjusted?'Hoãn đến '+ui.time(o.due_adjusted,true):frappe.utils.escape_html(o.equipment_model || 'Bảo trì định kỳ')}</small></span>
          <span class="shd-list-tail">${pmDueBadgeHtml(o.pm_due_state)}
            ${Number(o.open_findings_count)>0?'<span class="badge">'+Number(o.open_findings_count)+' bất thường</span>':''}
            <small>${frappe.utils.escape_html(statusLabel(o.status))}</small> ›</span>
        </button>`).join(''):'<p class="shd-ui-empty">Chưa có kỳ bảo trì phù hợp.</p>');
    }

    function renderDraftFindingsHtml() {
      if (!draftFindings.length) {
        return '<div style="font-size: 11px; color: #64748B;">Chưa có bất thường. Cần ghi nhận ít nhất một bất thường khi có kết quả Bất thường.</div>';
      }
      const owners = (wsData && wsData.owner_options) || [];
      return draftFindings.map((df, idx) => {
        const ownerOpts = owners.map(u => `<option value="${frappe.utils.escape_html(u.user)}" ${df.service_owner === u.user ? 'selected' : ''}>${frappe.utils.escape_html(u.full_name)}</option>`).join('');
        return `
          <div class="pm-draft-finding-row" data-idx="${idx}" style="border: 1px solid #FECACA; background: #FEF2F2; border-radius: 6px; padding: 8px; margin-top: 6px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
              <strong style="font-size: 12px; color: #991B1B;">Bất thường ${idx + 1}</strong>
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
                <select class="form-control input-sm pm-df-owner">${ownerOpts || `<option value="${frappe.utils.escape_html(view.person(df.service_owner))}">${frappe.utils.escape_html(view.person(df.service_owner))}</option>`}</select>
              </div>
              <div>
                <label style="font-size: 11px; color: #7F1D1D; display: block; margin-bottom: 2px;">Hạn xử lý</label>
                <input type="datetime-local" class="form-control input-sm pm-df-due" value="${toDatetimeLocalValue(df.due_at || currentServerDatetime())}">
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
            due_at: fromDatetimeLocalValue($(this).find('.pm-df-due').val())
          };
        }
      });
    }

    function renderFindingCardHtml(f, caps) {
      const repairWosHtml = (f.repair_work_orders || []).length
        ? f.repair_work_orders.map(w => `
            <p><button type="button" class="btn btn-default pm-btn-open-wo-tech" data-wo="${frappe.utils.escape_html(w.work_order)}">Xem ca sửa · ${frappe.utils.escape_html(statusLabel(w.status))}</button></p>
          `).join('')
        : (f.status==='Repair pending' && f.incident && caps.can_create_repair_wo
          ? `<button type="button" class="btn btn-primary btn-xs pm-btn-create-repair-wo shd-tech-inline-btn" data-inc="${frappe.utils.escape_html(f.incident.incident)}" data-scope="${frappe.utils.escape_html(f.description || '')}">Tạo gói sửa chữa</button>`
          : '<span style="color: #64748B;">Không có gói sửa chữa hiển thị trong phạm vi quyền của bạn</span>');

      const classifyHtml = (f.status === 'Open' && caps.can_classify_finding)
        ? `
          <div class="shd-tech-row-2" style="margin-top: 6px;">
            <select class="form-control input-sm pm-find-disp" data-finding="${frappe.utils.escape_html(f.finding)}">
              <option value="">Chọn hướng xử lý</option><option value="Repair">Chuyển thành ca sửa</option>
              <option value="Monitor">Theo dõi tiếp</option>
              <option value="No fault">Đã rà soát, không lỗi</option>
            </select>
            <input type="text" class="form-control input-sm pm-find-reason" data-finding="${frappe.utils.escape_html(f.finding)}" placeholder="Lý do phân loại...">
          </div>
          <button type="button" class="btn btn-default btn-xs pm-btn-classify-finding" data-finding="${frappe.utils.escape_html(f.finding)}" style="margin-top: 6px;">Xác nhận phân loại bất thường</button>
        ` : '';

      return `
        <details class="shd-finding-detail" data-finding="${frappe.utils.escape_html(f.finding)}">
          <summary><strong>${frappe.utils.escape_html(f.description || 'Bất thường')}</strong><span>${frappe.utils.escape_html(statusLabel(f.status))} · ${frappe.utils.escape_html(statusLabel(f.severity))}</span></summary>
          <div class="shd-finding-content">
          <div style="font-size: 11px; color: #475569; margin-top: 2px;">
            Máy: <a href="${deskRouteUrl('SHD Equipment', f.equipment)}">${frappe.utils.escape_html(f.equipment_code || f.equipment)}</a>
            ${f.pm_occurrence ? ` · Kỳ PM: <a href="${deskRouteUrl('SHD PM Occurrence', f.pm_occurrence.occurrence)}">${frappe.utils.escape_html(view.title('SHD PM Occurrence',f.pm_occurrence.occurrence,'Kỳ bảo trì nguồn'))}</a>` : ''}
            · Người phụ trách: ${frappe.utils.escape_html(view.person(f.service_owner))} · Hạn: ${frappe.utils.escape_html(ui.time(f.due_at_local))}
          </div>
          <div style="font-size: 11px; color: #475569; margin-top: 3px;">
            Sự cố: ${f.incident ? `<a href="${deskRouteUrl('SHD Incident', f.incident.incident)}">${frappe.utils.escape_html(view.title('SHD Incident',f.incident.incident,'Sự cố liên quan'))}</a> (${frappe.utils.escape_html(statusLabel(f.incident.status))})` : 'Chưa phát sinh'}
            ${f.classification_reason ? ` · Ghi chú: ${frappe.utils.escape_html(f.classification_reason)}` : ''}
          </div>
          <div style="font-size: 11px; margin-top: 4px;">${repairWosHtml}</div>
          ${classifyHtml}
          ${view.source('SHD Finding',f.finding)}
          </div>
        </details>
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

      let woWarningHtml='';
      if(occ.status==='Scheduled' && !canExec){
        const planned=wo && ['Planned','Assigned'].includes(wo.status);
        const canAssign=planned && caps.can_generate_pm;
        const canStart=wo?.status==='Assigned' && caps.can_complete_pm && (frappe.session.user==='Administrator' || (frappe.user_roles || []).includes('AIS Service Manager') || wo.technician===frappe.session.user);
        const message=!wo?'Chưa có gói bảo trì. Cần điều phối kiểm tra nguồn công việc.':wo.status==='Planned'?'Cần phân công kỹ thuật viên trước khi kiểm tra.':wo.status==='Assigned'?'Cần bắt đầu lượt tác nghiệp trước khi ghi checklist.':'Hiện chưa có quyền hoặc điều kiện ghi kết quả kỳ này.';
        woWarningHtml=`<div class="shd-next-step"><p>${frappe.utils.escape_html(message)}</p>
          ${canStart?`<button type="button" class="btn btn-primary pm-btn-open-wo-tech" data-panel="start" data-wo="${frappe.utils.escape_html(wo.work_order)}">Bắt đầu lượt ở M03</button>`:canAssign?`<button type="button" class="btn btn-primary pm-btn-open-wo-disp" data-wo="${frappe.utils.escape_html(wo.work_order)}">${wo.technician?'Đổi lịch / KTV':'Phân công'}</button>`:''}</div>`;
      }

      const postponeCardHtml = (occ.status === 'Scheduled' && caps.can_postpone_pm) ? `
        <div class="shd-tech-card" data-section="pm-postpone">
          <div style="font-weight: 600; font-size: 13px; margin-bottom: 4px;">Hoãn lịch kỳ PM — Giữ nguyên hạn gốc</div>
          <div style="font-size: 11px; color: #475569; margin-bottom: 6px;">Hạn gốc: <strong>${frappe.utils.escape_html(occ.due_original || '')}</strong>. Ngày điều chỉnh mới phải >= hạn gốc.</div>
          <div class="shd-tech-row-2">
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Ngày bảo trì mới</label>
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
        <div class="pm-post-history" style="margin-top: 8px; padding: 6px 8px; border-radius: 6px; background: #FFFBEB; border: 1px solid #FDE68A; font-size: 11px; color: #92400E;">
          <strong>Lịch sử điều chỉnh hạn (${postHist.length} lần):</strong>
          ${postHist.map(h => `<div>• v${h.version}: Hạn gốc ${frappe.utils.escape_html(h.due_original)} → Hạn mới <strong>${frappe.utils.escape_html(h.due_adjusted)}</strong> (${frappe.utils.escape_html(h.reason)} · Duyệt: ${frappe.utils.escape_html(view.person(h.approved_by))})</div>`).join('')}
        </div>
      ` : '';

      const checklistRowsHtml = (occ.checklist || []).map((step, i) => {
        const obs = obsByKey[step.key] || {};
        const stepUnit = step.unit || '';
        const rangeInfo = (step.min != null || step.max != null)
          ? ` (Ngưỡng: ${step.min != null ? step.min : '-'} .. ${step.max != null ? step.max : '-'})`
          : '';
        if (occ.status === 'Completed' || !canExec) {
          const valDisplay = (obs.value !== null && obs.value !== undefined) ? `${obs.value} ${obs.unit || stepUnit}` : 'Không đo';
          return `
            <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
              <div style="display: flex; justify-content: space-between; gap: 6px; flex-wrap: wrap;">
                <strong>#${i + 1}: ${frappe.utils.escape_html(step.label || step.key)}</strong>
                <span class="badge" style="background: ${!obs.result?'#F1F5F9':obs.result === 'Abnormal' ? '#FEE2E2' : '#ECFDF5'}; color: ${obs.result === 'Abnormal' ? '#B91C1C' : '#047857'};">${frappe.utils.escape_html(statusLabel(obs.result || 'Chưa kiểm tra'))}</span>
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
          <div class="pm-step-row" data-key="${frappe.utils.escape_html(step.key)}" data-unit="${frappe.utils.escape_html(stepUnit)}" data-min="${frappe.utils.escape_html(String(step.min ?? ''))}" data-max="${frappe.utils.escape_html(String(step.max ?? ''))}" style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
            <div style="font-weight: 600; margin-bottom: 6px;">
              #${i + 1}: ${frappe.utils.escape_html(step.label || step.key)}
              ${stepUnit ? `<span class="badge" style="background: #EFF6FF; color: #1D4ED8;">Bắt buộc đo (${frappe.utils.escape_html(stepUnit)})</span>` : '<span class="badge" style="background: #F1F5F9; color: #475569;">Kiểm tra định tính</span>'}
              <span style="font-size: 11px; font-weight: 400; color: #64748B;">${frappe.utils.escape_html(rangeInfo)}</span>
            </div>
            <div class="shd-tech-row-3" style="margin-top: 0;">
              <div>
                <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Kết quả</label>
                <select class="form-control input-sm pm-step-result">
                  <option value="" selected>Chưa đánh giá</option>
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
                <input type="text" class="form-control input-sm pm-step-unit" value="${frappe.utils.escape_html(stepUnit)}" readonly aria-label="Đơn vị theo kế hoạch">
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
        <header class="shd-detail-heading">
          <div class="shd-detail-toolbar"><h3>${frappe.utils.escape_html(view.title('SHD PM Occurrence',occ.occurrence,'Bảo trì · '+ui.time(occ.due_original,true)))}</h3><span>${pmDueBadgeHtml(occ.pm_due_state)} ${frappe.utils.escape_html(statusLabel(occ.status))}</span></div>
          <p>${frappe.utils.escape_html(occ.equipment_code || '')} · ${frappe.utils.escape_html(occ.equipment_model || '')} · ${frappe.utils.escape_html(occ.site_title || '')}${wo?.technician?' · '+frappe.utils.escape_html(view.person(wo.technician)):''}</p>
          <p>Hạn gốc <strong>${ui.time(occ.due_original,true)}</strong>${occ.due_adjusted?' · Hoãn đến <strong>'+ui.time(occ.due_adjusted,true)+'</strong>':''}${occ.completed_at?' · Hoàn thành '+ui.time(occ.completed_at):''}</p>
          ${wo?`<button type="button" class="btn btn-default pm-btn-open-wo-tech" data-wo="${frappe.utils.escape_html(wo.work_order)}">Xem công việc bảo trì</button>`:''}
          ${woWarningHtml}
        </header>
        <section class="pm-context-source"><p>Phiên bản kế hoạch ${occ.plan_version} · Serial ${frappe.utils.escape_html(occ.serial_number || '')}</p>${view.source('SHD PM Occurrence',occ.occurrence)}${wo?view.source('SHD Work Order',wo.work_order):''}</section>
        ${postHistHtml}

        ${postponeCardHtml}

        <div class="shd-tech-card" data-section="pm-checklist">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap;">
            <span style="font-weight: 600; font-size: 13px;">Checklist bảo trì (Kế hoạch phiên bản ${occ.plan_version}, ${(occ.checklist || []).length} bước)</span>
            ${occ.status === 'Completed' ? '<span class="badge" style="background: #ECFDF5; color: #047857;">Đã hoàn thành — chỉ xem</span>' : ''}
          </div>
          ${checklistRowsHtml}

          ${canExec ? `
            <div style="margin-top: 12px; border-top: 1px solid #E2E8F0; padding-top: 10px;">
              <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap;">
                <span style="font-weight: 600; font-size: 13px;">Bất thường phát hiện khi kiểm tra</span>
                <button type="button" class="btn btn-default btn-xs pm-btn-add-finding shd-tech-inline-btn">+ Thêm bất thường</button>
              </div>
              <div class="pm-draft-findings-box">${renderDraftFindingsHtml()}</div>
              <div style="margin-top: 10px;" class="shd-tech-row-2">
                <div>
                  <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Thời điểm hoàn thành PM</label>
                  <label><input type="checkbox" class="pm-custom-time"> Ghi nhận vào thời điểm khác</label>
                  <input type="datetime-local" class="form-control input-sm pm-complete-at" value="${toDatetimeLocalValue(nowStr)}" hidden>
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
        await view.load(wsData);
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
        arrangePm();
      } catch (err) {
        $wrapper.find('.pm-detail-pane').html(`<div class="shd-tech-card" style="background: #FEF2F2; color: #991B1B; font-size: 12px;">${frappe.utils.escape_html(extractServerError(err))}</div>`);
      } finally {
        isLoading = false;
        const reload = pendingPm;
        pendingPm = null;
        if (reload) reload();
      }
    }

    function arrangePm() {
      const bar=$wrapper.find('.pm-generate-bar');
      if (bar.children().length && !bar.children('details').length) {
        const contents=bar.children().detach();
        $('<details class="shd-form-details"><summary>Chuẩn bị kỳ kế tiếp</summary></details>').append(contents).appendTo(bar);
      }
      $wrapper.children('.pm-mode-nav').remove();
      sectionTabs($wrapper,[
        {key:'periods',label:'Kỳ bảo trì',nodes:$wrapper.find('.shd-tech-grid').add(bar)},
        {key:'findings',label:`Bất thường cần xử lý (${wsData?.findings_queue?.length || 0})`,nodes:$wrapper.find('.pm-findings-queue-card')}
      ],pmMode,key=>{
        pmMode=key;if(key==='findings')canvas.close();
        $wrapper.find('.pm-filter-finding').parent().prop('hidden',key!=='findings');
        $wrapper.find('.pm-filter-status').parent().prop('hidden',key==='findings');
      }).addClass('pm-mode-nav');
      const pane=$wrapper.find('.pm-detail-pane');
      if (pane.find('[data-section="pm-checklist"]').length) {
        const history=$('<section class="pm-history-panel"></section>').appendTo(pane);
        const postpone=pane.find('[data-section="pm-postpone"]').detach();
        if (postpone.length) $('<details class="shd-form-details"><summary>Hoãn lịch bảo trì</summary></details>').append(postpone).appendTo(history);
        const past=pane.find('.pm-post-history').detach();
        history.append(past.length?past:'<p class="shd-compact-note">Chưa có lần điều chỉnh hạn.</p>');
        history.append(pane.find('.pm-context-source').detach());
        const navHost=$('<div></div>').insertAfter(pane.children().first());
        sectionTabs(navHost,[
          {key:'checklist',label:wsData?.selected_occurrence?.status==='Completed'?'Kết quả kiểm tra':'Kiểm tra',nodes:pane.find('[data-section="pm-checklist"]')},
          {key:'findings',label:`Bất thường kỳ này (${wsData?.selected_occurrence?.findings?.length || 0})`,nodes:pane.find('[data-section="pm-occ-findings"]')},
          {key:'history',label:'Hồ sơ & lịch sử',nodes:history}
        ],pmPanel,key=>{pmPanel=key;});
      }
      pane.find('.pm-step-row').each(function(){
        const row=$(this), unit=row.attr('data-unit');
        row.find('.pm-step-unit').parent().prop('hidden',true);
        row.find('.pm-step-value').wrap('<div class="shd-measure"></div>').after($('<span></span>').text(unit));
        const note=row.find('.pm-step-notes').parent().detach();
        $('<details class="shd-check-extras"><summary>Ghi chú bước kiểm tra</summary></details>').append(note).appendTo(row);
        row.find('.pm-step-reason').parent().prop('hidden',!['Not applicable','Not performed'].includes(row.find('.pm-step-result').val()));
      });
      $wrapper.find('.pm-find-disp').each(function(){
        const select=$(this), card=select.closest('.shd-tech-row-2'), action=card.next('button');
        if (!card.parent('details').length) foldDetails(card.add(action),'Phân loại hướng xử lý');
      });
      if(selectedFinding){
        pane.find('.shd-finding-detail').each(function(){this.open=this.dataset.finding===selectedFinding;});
      }
      const progress=pane.find('.pm-check-progress');progress.remove();
      if(pane.find('.pm-step-result').length){
        $('<p class="pm-check-progress" role="status"></p>').insertBefore(pane.find('.pm-btn-complete').closest('.shd-tech-row-2'));
        updateProgress();
      }
      canvas.refresh();
    }
    function updateProgress(){
      const fields=$wrapper.find('.pm-step-result');
      $wrapper.find('.pm-check-progress').text(`${fields.filter((_,node)=>Boolean(node.value)).length}/${fields.length} bước đã đánh giá`);
    }
    $wrapper[0].addEventListener('toggle',event=>{
      if(event.target.matches('.shd-finding-detail') && event.target.open){
        $wrapper.find('.shd-finding-detail').each(function(){if(this!==event.target)this.open=false;});
      }
    },true);
    $wrapper.on('change input','.pm-step-result,.pm-step-value',updateProgress);
    $wrapper.on('change','.pm-step-result',function(){
      $(this).closest('.pm-step-row').find('.pm-step-reason').parent().prop('hidden',!['Not applicable','Not performed'].includes(this.value));
    });
    const equipmentControl=frappe.ui.form.make_control({parent:$wrapper.find('.pm-equipment-link'),render_input:true,
      df:{fieldtype:'Link',fieldname:'equipment',options:'SHD Equipment',label:'Thiết bị',default:filters.equipment,
        onchange(){const value=equipmentControl.get_value() || '';if(value!==filters.equipment){filters.equipment=value;loadPmWorkspace(null);}}}});
    $wrapper.find('.pm-equipment-link').prev('label').remove();
    readableLink(equipmentControl);
    $wrapper.on('change', '.pm-filter-status, .pm-filter-finding', function() {
      filters.status = $wrapper.find('.pm-filter-status').val();
      filters.finding_status = $wrapper.find('.pm-filter-finding').val();
      loadPmWorkspace(null);
    });
    $wrapper.on('click', '.pm-btn-refresh', () => drafts.run(()=>loadPmWorkspace(selectedOccId)));
    $wrapper.on('click', '.pm-occ-row', function() {
      const id = $(this).attr('data-occ');
      if (id && !isSubmitting) {
        if(id===selectedOccId){canvas.open();return;}
        if(drafts.dirty){const row=this;drafts.run(()=>$(row).trigger('click'));return;}
        draftFindings = [];
        selectedOccId = id;
        $wrapper.find('.pm-detail-pane').html('<div class="shd-tech-card" role="status">Đang tải kỳ bảo trì…</div>');
        loadPmWorkspace(id);
      }
    });

    $wrapper.on('change', '.pm-custom-time', function() {
      $wrapper.find('.pm-complete-at').prop('hidden', !this.checked);
    });

    $wrapper.on('input', '.pm-step-value', function() {
      const row = $(this).closest('.pm-step-row');
      const raw = $(this).val();
      const min = row.attr('data-min'), max = row.attr('data-max');
      if (raw === '' || !Number.isFinite(Number(raw))) {
        row.find('.pm-step-result').val('');
        return;
      }
      const abnormal = (min !== '' && Number(raw) < Number(min)) || (max !== '' && Number(raw) > Number(max));
      if (abnormal) row.find('.pm-step-result').val('Abnormal');
      row.find('.pm-step-hint').remove();
      if (min !== '' || max !== '') row.append($('<p class="pm-step-hint" role="status"></p>').text(
        abnormal ? 'Số đo vượt ngưỡng: đã gợi ý Bất thường. Kiểm tra và ghi phát hiện cần theo tiếp.'
          : 'Số đo trong ngưỡng. Xác nhận kết quả sau khi kiểm tra thực tế.'));
    });

    $wrapper.on('click', '.pm-btn-generate', async function() {
      const plan = $wrapper.find('.pm-gen-plan').val();
      const selectedPlan = wsData?.plans?.find(p => p.plan === plan);
      const periodKey = selectedPlan ? String(selectedPlan.suggested_next_period) : '';
      if (!plan || periodKey === '') {
        frappe.msgprint('Vui lòng chọn kế hoạch đang hiệu lực.');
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
        const unit = $r.attr('data-unit') || '';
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
      if (observations.some(o => !o.result)) {
        frappe.msgprint('Hãy đánh giá từng bước kiểm tra trước khi hoàn thành bảo trì.');
        return;
      }
      const occurredAt = $wrapper.find('.pm-custom-time').is(':checked')
        ? fromDatetimeLocalValue($wrapper.find('.pm-complete-at').val()) : currentServerDatetime();
      const stableTime = $wrapper.find('.pm-custom-time').is(':checked') ? occurredAt
        : intent.timestamp('complete_pm', {occurrence:selectedOccId,observations,findings:draftFindings}, currentServerDatetime);
      await runPmCommand('complete_pm', {
        occurrence: selectedOccId,
        observations,
        findings: draftFindings,
        occurred_at: stableTime
      }, 'Đang lưu kết quả checklist PM...');
    });

    $wrapper.on('click', '.pm-btn-classify-finding', async function() {
      const findingId = $(this).attr('data-finding');
      const card=$(this).closest('.shd-finding-detail');
      const disposition = card.find('.pm-find-disp').val();
      const reason = (card.find('.pm-find-reason').val() || '').trim();
      if (!findingId || !disposition || !reason) {
        frappe.msgprint('Chọn hướng xử lý và nhập lý do phân loại bất thường.');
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
      const run=()=>pageContext?.openEquipment? pageContext.openEquipment(this.dataset.eq):routeToMaintenance({equipment:this.dataset.eq});
      drafts.run(run);
    });
    function returnContext(){return {page:'shd-maintenance',section:'pm',equipment:filters.equipment || wsData?.selected_occurrence?.equipment,occurrence:selectedOccId,finding:selectedFinding};}
    $wrapper.on('click','.pm-btn-open-wo-disp',function(){drafts.run(()=>routeToDispatch(this.dataset.wo,{edit:true,return_to:returnContext()}));});
    $wrapper.on('click','.pm-btn-open-wo-tech',function(){
      const id=this.dataset.wo;
      drafts.run(()=>{
        frappe.route_options={work_order:id,view:'tech',work_action:this.dataset.panel,return_to:returnContext()};
        frappe.set_route('shd-dispatch');
      });
    });

    const canvas=singleCanvas($wrapper,{queue:'.shd-tech-grid > .shd-tech-card',detail:'.pm-detail-pane',
      openOn:'.pm-occ-row',initial:Boolean(initialOccurrence),listTools:'.pm-list-tools,.pm-generate-bar',guard:leave=>drafts.run(leave)});
    $wrapper.children('.shd-tech-card').first().addClass('pm-list-tools');canvas.refresh();
    if (dialog) dialog.show();
    loadPmWorkspace(selectedOccId);
    return {
      guard:fn=>drafts.run(fn),
      refresh(occurrence, equipment, options = {}) {
        selectedFinding=options.finding || null;
        pmPanel=selectedFinding?'findings':'checklist';
        if(occurrence)canvas.open();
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
    const view = createPresentation();
    let kpiTab='overview';
    const intent = commandIntent();
    ensureTechWorkspaceStyles();

    const periodWindow = period => {
      const today = new Date(frappe.datetime.now_datetime().replace(' ', 'T'));
      const start = new Date(today.getFullYear(), today.getMonth(), today.getDate());
      const end = new Date(start);
      if (period === 'week') { start.setDate(start.getDate() - (start.getDay() + 6) % 7); end.setTime(start.getTime()); end.setDate(end.getDate() + 7); }
      else if (period === 'month') { start.setDate(1); end.setMonth(end.getMonth() + 1, 1); }
      else end.setDate(end.getDate() + 1);
      return {period_start: formatLocalDatetime(start), period_end: formatLocalDatetime(end)};
    };
    let filters = {
      snapshot_id: initialSnapshotId || '',
      live_only: initialSnapshotId ? 0 : 1,
      company: '',
      customer: '',
      site: '',
      period_start: '',
      period_end: '',
      as_of: ''
    };
    if (!initialSnapshotId) Object.assign(filters, periodWindow('month'));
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
              <input type="datetime-local" step="1" class="form-control input-sm kpi-filter-start" aria-label="Bắt đầu kỳ báo cáo">
            </div>
            <div>
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Đến trước ngày</label>
              <input type="datetime-local" step="1" class="form-control input-sm kpi-filter-end" aria-label="Kết thúc kỳ báo cáo (không gồm mốc này)">
            </div>
            <div class="kpi-snapshot-field">
              <label style="font-size: 11px; color: #475569; display: block; margin-bottom: 2px;">Bản báo cáo / Phiên bản</label>
              <select class="form-control input-sm kpi-select-snapshot"><option value="">Tự động theo kỳ / Live</option></select>
            </div>
          </div>
          <div class="kpi-presets" style="display:flex;gap:8px;margin-top:8px;flex-wrap:wrap;" aria-label="Chọn nhanh kỳ báo cáo">
            <button type="button" class="btn btn-default btn-sm" data-period="today">Hôm nay</button>
            <button type="button" class="btn btn-default btn-sm" data-period="week">Tuần này</button>
            <button type="button" class="btn btn-default btn-sm" data-period="month">Tháng này</button>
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
        <p class="kpi-automation-note" style="font-size:12px;color:#475569;"></p>
        <div class="kpi-cards-area"></div>
        <div class="kpi-finance-area"></div>
        <div class="kpi-revisions-area"></div>
        <div class="kpi-drilldown-area"></div>
      </div>
    `);

    ($pageHost || dialog.$body).html($wrapper);

    function pctStr(metric) {
      if (!metric || !metric.denominator || metric.rate === null || metric.rate === undefined) return 'Chưa đủ dữ liệu';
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
          $wrapper.find('.kpi-filter-start').val(String(win.period_start_local).replace(' ', 'T').slice(0, 19));
        }
        if (win.period_end_local) {
          $wrapper.find('.kpi-filter-end').val(String(win.period_end_local).replace(' ', 'T').slice(0, 19));
        }
      }

      const snaps = (dashData && dashData.snapshots) || [];
      const caps = (dashData && dashData.capabilities) || {};
      const selSnap = (dashData && dashData.selected_snapshot && dashData.selected_snapshot.snapshot) || '';
      $wrapper.find('.kpi-snapshot-field').toggle(Boolean(caps.can_view_snapshots));
      const $snapSel = $wrapper.find('.kpi-select-snapshot');
      $snapSel.html(['<option value="">Bản mới nhất theo kỳ</option>', '<option value="__live">Tác nghiệp hiện tại</option>'].concat(
        snaps.map(s => `<option value="${frappe.utils.escape_html(s.snapshot)}">${frappe.utils.escape_html(view.title('SHD KPI Snapshot',s.snapshot,'Báo cáo đã lưu'))} · Bản ${s.revision_index}${s.is_latest ? ' (Mới nhất)' : ' (Đã thay thế)'} · Dữ liệu đến ${frappe.utils.escape_html(ui.time(s.as_of))}</option>`)
      ).join('')).val(filters.live_only ? '__live' : filters.snapshot_id || selSnap || '');
    }

    function renderMetaBanner() {
      const caps = (dashData && dashData.capabilities) || {};
      const snap = dashData && dashData.selected_snapshot;
      const win = (dashData && dashData.window) || {};
      const delta = dashData && dashData.delta_vs_previous;
      const automation = dashData?.automation || {};
      $wrapper.find('.kpi-automation-note').text(automation.reports_configured
        ? `Đã cấu hình báo cáo hằng ngày${automation.reports_starts_on ? ' cho dữ liệu từ ' + automation.reports_starts_on : ''}. Bản đã chốt được giữ nguyên.`
        : 'Báo cáo hằng ngày chưa được bật. Số liệu tác nghiệp hiện tại được tính từ hồ sơ nguồn.');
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
              <div><strong>Kỳ:</strong> ${frappe.utils.escape_html(ui.time(win.period_start))} → ${frappe.utils.escape_html(ui.time(win.period_end))} · <strong>Dữ liệu đến:</strong> ${frappe.utils.escape_html(ui.time(win.as_of))}</div>
            </div>
          </div>
        `);
        return;
      }

      $wrapper.find('.kpi-mode-note').text(`Đang xem ${view.title('SHD KPI Snapshot',snap.snapshot,'báo cáo đã lưu')} · Bản ${snap.revision_index}`);
      const revBadge = snap.is_latest
        ? '<span class="badge" style="background: #DCFCE7; color: #166534;">Bản mới nhất</span>'
        : '<span class="badge" style="background: #FEF3C7; color: #92400E;">Đã có phiên bản mới</span>';

      const deltaHtml = delta ? `
        <div style="margin-top: 6px; padding-top: 6px; border-top: 1px dashed #CBD5E1; font-size: 11px; color: #334155;">
          <strong>Thay đổi so với bản trước:</strong>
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
              <strong>Bản báo cáo:</strong> <a href="${deskRouteUrl('SHD KPI Snapshot', snap.snapshot)}" style="font-family: 'JetBrains Mono', monospace; font-weight: 700;">${frappe.utils.escape_html(view.title('SHD KPI Snapshot',snap.snapshot,'Báo cáo đã lưu'))}</a>
              · Phiên bản <strong>${snap.revision_index}</strong> ${revBadge}
              <span class="badge" style="background: #E0E7FF; color: #3730A3;">${frappe.utils.escape_html(statusLabel(snap.status))}</span>
            </div>
            <details class="shd-technical"><summary>Chi tiết nguồn số liệu</summary>
              Công thức: <strong>${frappe.utils.escape_html(snap.formula_version)}</strong> · Số sự kiện: <strong>${snap.source_events_count}</strong>
              · Mốc sự kiện: ${frappe.utils.escape_html(snap.watermark || '-')}
            </details>
          </div>
          <div style="font-size: 11px; color: #475569; margin-top: 4px;">
            Kỳ: <strong>${frappe.utils.escape_html(ui.time(snap.period_start))}</strong> → <strong>${frappe.utils.escape_html(ui.time(snap.period_end))}</strong>
            · Dữ liệu đến: <strong>${frappe.utils.escape_html(ui.time(snap.as_of))}</strong>
            ${snap.supersedes ? ` · <a href="#" class="kpi-jump-snap" data-snap="${frappe.utils.escape_html(snap.supersedes)}">Xem bản trước</a>` : ''}
          </div>
          ${deltaHtml}
        </div>
      `);
    }

    const sourceGroups={
      SLA_RESPONSE:{label:'SLA phản hồi',buckets:{ALL:'Tất cả',MISSED:'Trễ hạn',MISSING:'Thiếu mốc'}},
      SLA_RESTORATION:{label:'SLA khôi phục',buckets:{ALL:'Tất cả',MISSED:'Trễ hạn',WAITING:'Đang chờ'}},
      FTFR:{label:'Sửa thành công lượt đầu',buckets:{ALL:'Tất cả',PENDING_OBSERVATION:'Chờ quan sát',NOT_FIXED:'Không đạt / tái phát'}},
      PM:{label:'Bảo trì',buckets:{ALL:'Tất cả kỳ',POSTPONED:'Đã hoãn',OPEN_FINDINGS:'Bất thường chưa xử lý'}},
      FINANCE:{label:'Tài chính',buckets:{ALL:'Tất cả',SUBMITTED_INVOICE:'Hóa đơn đã ghi sổ',DRAFT_OR_CANCELLED:'Nháp / đã hủy',MISSING_COST:'Thiếu giá vốn'}}
    };
    function renderKpiCards() {
      const kpis=dashData?.kpis;
      if(!kpis){$wrapper.find('.kpi-cards-area').empty();return;}
      const ctx=kpis.operational_context || {};
      const rows=[
        ['SLA_RESPONSE','SLA phản hồi',kpis.response_sla || {},'Thiếu mốc',kpis.response_sla?.missing || 0],
        ['SLA_RESTORATION','SLA khôi phục',kpis.restoration_sla || {},'Đang chờ',ctx.waiting_count || 0],
        ['FTFR','Sửa thành công lượt đầu',kpis.first_time_fix || {},'Chờ quan sát',kpis.first_time_fix?.pending_observation || 0],
        ['PM','Bảo trì đúng hạn gốc',kpis.pm_original || {},'Bất thường mở',ctx.open_findings_count || 0]
      ];
      $wrapper.find('.kpi-cards-area').html(`<div class="kpi-compact-grid">${rows.map(([group,label,metric,note,count])=>`
        <button type="button" class="kpi-compact-card kpi-btn-drill" data-group="${group}" data-bucket="ALL">
          <span>${label}</span><strong>${pctStr(metric)}</strong>
          <small>${metric.numerator || 0} / ${metric.denominator || 0} đạt</small>
          ${count?`<span class="kpi-exception">${note}: ${count}</span>`:'<small class="kpi-card-link">Xem nguồn ›</small>'}
        </button>`).join('')}</div>
        <details class="kpi-definitions"><summary>Cách tính & chất lượng dữ liệu</summary>
          <p>SLA phản hồi và khôi phục theo dõi riêng. Thời gian chờ vẫn tính trong SLA theo chính sách hiện hành.</p>
          <p>FTFR chỉ tính ca đã đủ thời gian quan sát: thiếu cửa sổ ${Number(kpis.first_time_fix?.missing || 0)}, tái phát ${Number(ctx.callback_count || 0)}, nhiều lượt ${Number(ctx.multi_visit_count || 0)}.</p>
          <p>PM chính thức theo hạn gốc; theo hạn điều chỉnh: ${pctStr(ctx.pm_adjusted_parallel)}. Đã hoãn ${Number(ctx.postponed_count || 0)}, quá hạn gốc ${Number(ctx.overdue_original_count || 0)}.</p>
          <p>Thiếu mốc phản hồi ${Number(kpis.response_sla?.missing || 0)}, thiếu mốc khôi phục ${Number(kpis.restoration_sla?.missing || 0)}. Chưa đủ dữ liệu không được coi là 0%.</p>
        </details>`);
    }

    function renderFinanceArea() {
      const caps = (dashData && dashData.capabilities) || {};
      const finWrap = dashData && dashData.finance;
      const $area = $wrapper.find('.kpi-finance-area');
      if (!caps.can_view_finance || !finWrap) {
        $area.html(`
          <div class="shd-tech-card" style="background: #F8FAFC; font-size: 12px; color: #475569;">
            <strong>Tài chính dịch vụ:</strong> ${!caps.can_view_finance
              ? 'Bạn chưa có quyền xem tài chính trong phạm vi này.'
              : 'Tài chính được đối chiếu trong bản báo cáo đã lưu. Chọn một bản đã lưu để xem; số liệu vận hành hiện tại vẫn ở Tổng quan.'}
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
            <a href="#" class="kpi-jump-snap" data-snap="${frappe.utils.escape_html(s.snapshot)}" style="font-family: 'JetBrains Mono', monospace; font-weight: 700;">${frappe.utils.escape_html(view.title('SHD KPI Snapshot',s.snapshot,'Báo cáo đã lưu'))} · Bản ${s.revision_index}</a>
            · Phiên bản <strong>${s.revision_index}</strong>
            ${s.is_latest ? '<span class="badge" style="background: #DCFCE7; color: #166534;">Hiện hành</span>' : '<span class="badge" style="background: #F1F5F9; color: #475569;">Bản cũ (được giữ nguyên)</span>'}
            <span style="color: #475569; font-size: 11px;">Dữ liệu đến: ${frappe.utils.escape_html(ui.time(s.as_of))} · ${s.supersedes ? `Kế thừa bản trước` : 'Bản gốc'}</span>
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
      const groups=Object.keys(sourceGroups).filter(g=>g!=='FINANCE' || dashData?.capabilities?.can_view_finance);
      const filtersHtml=`<div class="shd-source-filters"><label>Chỉ số <select class="form-control kpi-source-group">${groups.map(g=>`<option value="${g}" ${g===drillState.kpi_group?'selected':''}>${sourceGroups[g].label}</option>`).join('')}</select></label>
        <label>Nhóm nguồn <select class="form-control kpi-source-bucket">${Object.entries(sourceGroups[drillState.kpi_group]?.buckets || {ALL:'Tất cả'}).map(([value,label])=>`<option value="${value}" ${value===drillState.bucket?'selected':''}>${label}</option>`).join('')}</select></label></div>`;


      const rowsHtml = items.length ? items.map(it => {
        if (d.kpi_group === 'FINANCE') {
          const invTxt = (it.invoices || []).map(i =>
            `<a href="${deskRouteUrl('Sales Invoice', i.invoice)}">${frappe.utils.escape_html(i.invoice)}</a> (${frappe.utils.escape_html(i.status_label)}: ${frappe.utils.escape_html(i.net_total)} ${frappe.utils.escape_html(i.currency || '')})`
          ).join('; ') || 'Chưa lập hóa đơn';
          return `
            <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
              <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px;">
                <a href="${deskRouteUrl('SHD Work Order', it.work_order)}" style="font-weight: 700;">${frappe.utils.escape_html(view.title('SHD Work Order',it.work_order,it.scope || 'Gói công việc'))}</a>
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
                <a href="${deskRouteUrl('SHD Finding', it.finding)}" style="font-weight: 700;">${frappe.utils.escape_html(view.title('SHD Finding',it.finding,it.description || 'Bất thường'))}</a>
                ${findingStatusBadgeHtml(it.status)}
              </div>
              <div style="margin-top: 2px;">${frappe.utils.escape_html(it.description || '')}</div>
              <div style="font-size: 11px; color: #475569; margin-top: 2px;">Máy: ${frappe.utils.escape_html(it.equipment_code || it.equipment)} · Người phụ trách: ${frappe.utils.escape_html(view.person(it.service_owner))} · Hạn: ${ui.time(it.due_at_local)}</div>
            </div>
          `;
        }
        if (d.kpi_group === 'PM') {
          return `
            <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
              <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px;">
                <a href="${deskRouteUrl('SHD PM Occurrence', it.occurrence)}" style="font-weight: 700;">${frappe.utils.escape_html(view.title('SHD PM Occurrence',it.occurrence,'Bảo trì · '+ui.time(it.due_original,true)))}</a>
                ${pmDueBadgeHtml(it.pm_due_state)}
              </div>
              <div style="font-size: 11px; color: #475569; margin-top: 2px;">
                Máy: ${frappe.utils.escape_html(it.equipment_code || it.equipment)} · Kỳ bảo trì
                · Hạn gốc: <strong>${ui.time(it.due_original)}</strong>
                ${it.due_adjusted ? ` · Hạn điều chỉnh: <strong>${ui.time(it.due_adjusted)}</strong>` : ''}
                · Bất thường chưa xử lý: ${it.open_findings_count}
              </div>
            </div>
          `;
        }
        if (d.kpi_group === 'FTFR') {
          return `
            <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
              <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px;">
                <a href="${deskRouteUrl('SHD Incident', it.name)}" style="font-weight: 700;">${frappe.utils.escape_html(view.title('SHD Incident',it.name,it.subject || 'Sự cố'))}</a>
                <span class="badge" style="background: #EFF6FF; color: #1D4ED8;">${frappe.utils.escape_html({MET:'Đạt',MISSED:'Trễ hạn',MISSING:'Thiếu mốc',PENDING_OBSERVATION:'Chờ quan sát',NOT_FIXED:'Không đạt / tái phát',FIXED_FIRST_TIME:'Thành công lượt đầu'}[it.classification] || statusLabel(it.classification))}</span>
              </div>

              <div style="font-size: 11px; color: #475569; margin-top: 2px;">
                Khôi phục: ${ui.time(it.restored_at)} · Kết thúc quan sát: ${ui.time(it.observation_ends_at)}
                · Số lượt: ${it.visit_count} · Ca tái phát: ${(it.callback_incidents || []).length}
              </div>
            </div>
          `;
        }
        return `
          <div style="border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; margin-top: 6px; font-size: 12px;">
            <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px;">
              <a href="${deskRouteUrl('SHD Request', it.name)}" style="font-weight: 700;">${frappe.utils.escape_html(view.title('SHD Request',it.name,it.subject || 'Yêu cầu dịch vụ'))}</a>
              <span class="badge" style="background: ${it.classification === 'MET' ? '#DCFCE7' : (it.classification === 'MISSED' ? '#FEE2E2' : '#F1F5F9')}; color: #0F172A;">${frappe.utils.escape_html({MET:'Đạt',MISSED:'Trễ hạn',MISSING:'Thiếu mốc',PENDING_OBSERVATION:'Chờ quan sát',NOT_FIXED:'Không đạt / tái phát',FIXED_FIRST_TIME:'Thành công lượt đầu'}[it.classification] || statusLabel(it.classification))}</span>
            </div>

            <div style="font-size: 11px; color: #475569; margin-top: 2px;">
              Khách: ${frappe.utils.escape_html(it.customer)} · Trạng thái: ${frappe.utils.escape_html(statusLabel(it.status))}
              · Hạn: ${ui.time(it.due_at)} · Hoàn thành: ${ui.time(it.completed_at)}
            </div>
          </div>
        `;
      }).join('') : '<div style="padding: 12px; text-align: center; color: #64748B; font-size: 12px;">Không có chứng từ nào trong nhóm này.</div>';

      $area.html(`
        <div class="shd-tech-card">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;">
            <span style="font-weight: 700; font-size: 13px;">Nguồn chỉ số: ${frappe.utils.escape_html({SLA_RESPONSE:'SLA phản hồi',SLA_RESTORATION:'SLA khôi phục',FTFR:'Sửa thành công lượt đầu',PM:'Bảo trì',FINANCE:'Tài chính'}[d.kpi_group] || 'Nguồn')} · ${frappe.utils.escape_html({ALL:'Tất cả',MET:'Đạt',MISSED:'Trễ hạn',MISSING:'Thiếu mốc',POSTPONED:'Đã hoãn',OPEN_FINDINGS:'Bất thường đang mở',WAITING:'Đang chờ',PENDING_OBSERVATION:'Chờ quan sát',NOT_FIXED:'Không đạt / tái phát',SUBMITTED_INVOICE:'Đã ghi sổ',DRAFT_OR_CANCELLED:'Nháp / đã hủy',MISSING_COST:'Thiếu giá vốn'}[d.bucket] || 'Chi tiết')} (${d.total_in_bucket || 0} bản ghi)</span>
            <div style="display: flex; gap: 6px;">
              <button type="button" class="btn btn-default btn-xs kpi-drill-prev shd-tech-inline-btn" ${!page.offset || page.offset <= 0 ? 'disabled' : ''}>← Trước</button>
              <button type="button" class="btn btn-default btn-xs kpi-drill-next shd-tech-inline-btn" ${!page.has_more ? 'disabled' : ''}>Sau →</button>
            </div>
          </div>
          ${filtersHtml}${rowsHtml}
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
        await view.load({dashboard:dashData,drill:drillData});
        renderDrilldownArea();
        arrangeKpi();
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
        await view.load(dashData);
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

    function arrangeKpi() {
      $wrapper.children('.kpi-nav').remove();
      const metadata=$wrapper.find('.kpi-meta-banner');
      const nav=sectionTabs($wrapper,[
        {key:'overview',label:'Tổng quan',nodes:$wrapper.find('.kpi-cards-area')},
        {key:'finance',label:'Tài chính',nodes:$wrapper.find('.kpi-finance-area')},
        {key:'history',label:'Bản đã lưu',nodes:$wrapper.find('.kpi-revisions-area')},
        {key:'source',label:'Chi tiết nguồn',nodes:$wrapper.find('.kpi-drilldown-area')}
      ],kpiTab,key=>{kpiTab=key;}).addClass('kpi-nav');
      nav.insertAfter(metadata);
      $wrapper.find('.kpi-cards-area .shd-tech-card').each(function(){
        const card=$(this), explanations=card.children('div').filter(function(){
          return this.style.fontSize==='11px' && !$(this).text().includes('Chính sách hiện hành');
        });
        if(explanations.length)foldDetails(explanations,'Định nghĩa & phạm vi dữ liệu','shd-compact-note');
      });
      const automation=$wrapper.find('.kpi-automation-note');
      automation.prop('hidden',kpiTab!=='history');
      const sourceName=dashData?.selected_snapshot;
      if(sourceName && !metadata.find('.shd-source').length)metadata.append(view.source('SHD KPI Snapshot',sourceName.snapshot));
    }
    const filterCard=$wrapper.children('.shd-tech-card').first();
    foldDetails(filterCard.children('.shd-tech-row-3').first(),'Phạm vi: công ty, khách hàng, địa điểm');
    foldDetails(filterCard.children('.shd-tech-row-3').first(),'Tùy chỉnh kỳ / chọn bản lưu');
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
      kpiTab='overview';
      filters.live_only = 0;
      filters.snapshot_id = $(this).attr('data-snap') || '';
      loadDashboard();
    });

    $wrapper.on('click', '.kpi-btn-refresh', () => {
      filters.period_start = fromDatetimeLocalValue($wrapper.find('.kpi-filter-start').val());
      filters.period_end = fromDatetimeLocalValue($wrapper.find('.kpi-filter-end').val());
      if (filters.period_start !== dashData?.window?.period_start_local ||
          filters.period_end !== dashData?.window?.period_end_local) {
        filters.snapshot_id = '';
        filters.live_only = 1;
      }
      filters.as_of = '';
      loadDashboard();
    });

    $wrapper.on('click', '[data-period]', function() {
      Object.assign(filters, periodWindow(this.dataset.period), {snapshot_id:'', live_only:1, as_of:''});
      loadDashboard();
    });

    $wrapper.on('click', '.kpi-btn-snapshot', async function() {
      if (isSubmitting) return;
      const win = (dashData && dashData.window) || {};
      const co = $wrapper.find('.kpi-filter-company').val() || win.company;
      const cu = $wrapper.find('.kpi-filter-customer').val() || null;
      const si = $wrapper.find('.kpi-filter-site').val() || null;
      const ps = fromDatetimeLocalValue($wrapper.find('.kpi-filter-start').val()) || win.period_start_local || '';
      const pe = fromDatetimeLocalValue($wrapper.find('.kpi-filter-end').val()) || win.period_end_local || '';
      if (!co || !ps || !pe) {
        frappe.msgprint('Vui lòng chọn công ty và nhập thời gian bắt đầu, kết thúc kỳ báo cáo.');
        return;
      }
      isSubmitting = true;
      const customerLabel=cu ? $wrapper.find('.kpi-filter-customer option:selected').text() : 'Tất cả khách hàng trong quyền';
      const siteLabel=si ? $wrapper.find('.kpi-filter-site option:selected').text() : 'Tất cả địa điểm trong quyền';
      const confirmed=await new Promise(resolve=>frappe.confirm(
        `<strong>Lưu bản báo cáo</strong><p>${frappe.utils.escape_html(co)} · ${frappe.utils.escape_html(customerLabel)}<br>${frappe.utils.escape_html(siteLabel)}</p><p>Kỳ: ${ui.time(ps)} đến trước ${ui.time(pe)}.</p><p>Dữ liệu được chốt khi máy chủ ghi nhận. Hệ thống tự nối phiên bản cùng kỳ/phạm vi; các bản cũ được giữ nguyên.</p>`,
        ()=>resolve(true),()=>resolve(false)));
      if(!confirmed){isSubmitting=false;return;}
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

    $wrapper.on('change','.kpi-source-group,.kpi-source-bucket',function(){
      if(this.classList.contains('kpi-source-group')){drillState.kpi_group=this.value;drillState.bucket='ALL';}
      else drillState.bucket=this.value;
      drillState.offset=0;loadDrilldown();
    });
    $wrapper.on('click', '.kpi-btn-drill', function() {
      kpiTab='source';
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
    estimateDestination,
    accessibleWorkspaces,
    cWorkspaceDestination,
    validReceiptQuantities,
    hasRecordActions:(doctype,doc,catalog)=>Boolean((actionsByType[doctype]||[]).some(command=>(!catalog||catalog.some(c=>c.command===command))&&cActionAllowed(command,{...doc,doctype}))),
    createPresentation,
    ui,
    readableLink,
    openCommand,
    singleCanvas,
    openIntake,
    statusLabel,
    workScope,
    listWorkspaceRecords,
    openMaster,
    openSlaQueue,
    openDispatchSchedule,
    routeToDispatch,
    openTechnicianWorkspace,
    openWorkDetail,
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
    const cRoutes={'SHD Reservation':'shd-materials','SHD Material Use':'shd-materials','SHD Material Return':'shd-materials','SHD Material Plan Line':'shd-materials','SHD Stock Review':'shd-materials','SHD Demand':'shd-purchasing','SHD Demand Supply':'shd-purchasing','SHD Supply Allocation':'shd-purchasing','SHD Estimate':'shd-finance','SHD Charge':'shd-finance','SHD Knowledge':'shd-knowledge-catalog'};
    const actions = !cRoutes[doctype]||(actionsByType[doctype]||[]).some(command=>cActionAllowed(command,{...doc,doctype}))?[{label:'Thao tác nghiệp vụ',run:()=>openCommand(doc,refresh)}]:[];
    if(cRoutes[doctype]){const destination=cWorkspaceDestination(doctype,doc.work_order);actions.push({label:destination?.label||'Về màn làm việc',run:()=>window.location.assign(destination?.url||'/desk/'+cRoutes[doctype]+(doc.work_order?'?work_order_id='+encodeURIComponent(doc.work_order):''))});}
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
    if(cWorkspaceTypes[doctype])return actions.find(action=>action.label===cWorkspaceDestination(doctype).label)||actions[0];
    const roles = frappe.user_roles || [];
    const canDispatch = frappe.session.user === 'Administrator' ||
      roles.some(role => ['AIS Dispatcher', 'AIS Service Manager'].includes(role));
    const technicianView = roles.includes('AIS Field Technician') && !canDispatch;
    const preferred = ['SHD Reservation','SHD Material Use','SHD Material Return','SHD Material Plan Line','SHD Stock Review','SHD Demand','SHD Demand Supply','SHD Supply Allocation','SHD Estimate','SHD Charge','SHD Knowledge'].includes(doctype)?'Về màn làm việc':{
      'SHD Request':'Hàng đợi SLA/ETA', 'SHD Incident':'Hàng đợi SLA/ETA',
      'SHD Work Order':technicianView ? 'Tác nghiệp KTV' : 'Lịch điều phối',
      'SHD Visit':'Tác nghiệp KTV', 'SHD Time Log':'Tác nghiệp KTV', 'SHD Technician':'Lịch điều phối',
      'SHD Equipment':'Hồ sơ thiết bị', 'SHD PM Plan':'Bảo trì & Bất thường',
      'SHD PM Occurrence':'Bảo trì & Bất thường', 'SHD Finding':'Bảo trì & Bất thường',
      'SHD KPI Snapshot':'Báo cáo KPI', 'SHD Charge':'Báo cáo KPI'
    }[doctype];
    return actions.find(action => action.label === preferred) || actions[0];
  }
  function prepareCustodyDetail(frm) {
    if (!['SHD Reservation','SHD Material Use','SHD Material Return'].includes(frm.doctype)) return;
    frappe.require(['/assets/smart_helpdesk/js/c_reconciliation.js?v=c-ux-ede362f75f14.js','/assets/smart_helpdesk/css/delivery.css?v=c-ux-dc85d99b43b6.css','/assets/smart_helpdesk/js/c_ui.js?v=c-ux-75d9478761ce.js','/assets/smart_helpdesk/js/custody_detail.js?v=c-ux-1443a9d109cb.js'], () => {
      window.shd_custody_detail.render(frm).catch(error => {
        console.error('C custody render failed:',error.name,error.message);
        frm.layout.wrapper.show();
        frm.page.main.find('.shd-custody-detail').text('Chưa tải được giao diện chi tiết. Các trường gốc bên dưới vẫn dùng để đối chiếu.');
      });
    });
  }
  function prepareDemandDetail(frm) {
    if (frm.doctype !== 'SHD Demand') return;
    frappe.require(['/assets/smart_helpdesk/js/c_reconciliation.js?v=c-ux-ede362f75f14.js','/assets/smart_helpdesk/css/delivery.css?v=c-ux-dc85d99b43b6.css','/assets/smart_helpdesk/js/c_ui.js?v=c-ux-75d9478761ce.js','/assets/smart_helpdesk/js/demand_detail.js?v=c-ux-3f048016d68d.js'], () => {
      window.shd_demand_detail.render(frm).catch(() => {
        frm.layout.wrapper.show();
        frm.page.main.find('.shd-demand-detail').text('Chưa tải được tổng hợp nhu cầu. Xem các trường gốc để đối chiếu; chưa kết luận số nhận hoặc còn thiếu.');
      });
    });
  }
  function prepareFinanceDetail(frm) {
    if (!['SHD Estimate','SHD Charge'].includes(frm.doctype)) return;
    frappe.require(['/assets/smart_helpdesk/js/c_reconciliation.js?v=c-ux-ede362f75f14.js','/assets/smart_helpdesk/css/delivery.css?v=c-ux-dc85d99b43b6.css','/assets/smart_helpdesk/js/c_ui.js?v=c-ux-75d9478761ce.js','/assets/smart_helpdesk/js/finance_detail.js?v=c-ux-aebb21b0fbb5.js'], () => {
      window.shd_finance_detail.render(frm).catch(() => {
        frm.layout.wrapper.show();
        frm.page.main.find('.shd-fin-detail').text('Chưa tải được trang tài chính. Xem trường gốc để đối chiếu; chưa kết luận giá trị hoặc công nợ.');
      });
    });
  }
  function prepareRemainingCRecord(frm) {
    if (!['SHD Stock Review','SHD Demand Supply','SHD Knowledge','SHD Material Plan Line','SHD Supply Allocation'].includes(frm.doctype)) return;
    frappe.require(['/assets/smart_helpdesk/js/c_reconciliation.js?v=c-ux-ede362f75f14.js','/assets/smart_helpdesk/css/delivery.css?v=c-ux-dc85d99b43b6.css','/assets/smart_helpdesk/js/c_ui.js?v=c-ux-75d9478761ce.js','/assets/smart_helpdesk/js/c_records.js?v=c-ux-e1316dc7962e.js'], () => {
      window.shd_c_records.render(frm).catch(() => {
        frm.layout.wrapper.show();
        frm.page.main.find('.shd-c-record').text('Chưa đọc được trang chi tiết. Các trường gốc vẫn dùng để đối chiếu; không kết luận số liệu bằng0.');
      });
    });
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
        prepareCustodyDetail(frm);
        prepareDemandDetail(frm);
        prepareFinanceDetail(frm);
        prepareRemainingCRecord(frm);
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
