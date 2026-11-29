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
    create_demand: 'Ghi nhu cầu vật tư', requisition: 'Chuẩn bị đề nghị mua', prepare_purchase_order: 'Chuẩn bị đơn mua',
    approve_purchase_order: 'Duyệt đơn mua đúng nội dung', receive_purchase: 'Nhận và kiểm tra hàng mua',
    propose_estimate: 'Lập dự toán phát sinh', decide_estimate: 'Khách quyết định dự toán',
    reconcile_charge: 'Đối soát khoản phí', prepare_invoice: 'Lập hóa đơn từ nguồn đã đối soát', snapshot_kpis: 'Lập báo cáo theo kỳ'
  };
  const fieldLabels = {
    requirements: 'Vật tư cần chuẩn bị', invoice: 'Hóa đơn dịch vụ', selling_price_list: 'Bảng giá bán', auto_revision: 'Tự nối với bản báo cáo trước',
    work_order_id: 'Gói công việc', request: 'Yêu cầu', origin_kind: 'Loại nguồn việc', origin: 'Nguồn việc',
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
    occurrence: 'Kỳ bảo trì', new_due: 'Hạn mới', observations: 'Kết quả checklist', findings: 'Các bất thường',
    finding: 'Bất thường', disposition: 'Hướng xử lý', model: 'Model máy', query: 'Nội dung cần tìm',
    item: 'Vật tư / dịch vụ', warehouse: 'Kho', quantity: 'Số lượng', expires_at: 'Hết hiệu lực lúc',
    reservation: 'Phiếu giữ chỗ', target_warehouse: 'Kho nhận', needed_at: 'Ngày cần hàng', demand: 'Nhu cầu mua',
    supplier: 'Nhà cung cấp', rate: 'Đơn giá', delivery_date: 'Ngày giao dự kiến', binding_hash: 'Mã nội dung được duyệt',
    accepted_quantity: 'Số lượng đạt', rejected_quantity: 'Số lượng không đạt', rejected_warehouse: 'Kho cách ly',
    lines: 'Dòng dự toán', currency: 'Tiền tệ', estimate: 'Dự toán', approve: 'Đồng ý nội dung này',
    source_type: 'Loại nguồn phí', source_name: 'Chứng từ nguồn', billing_policy: 'Chính sách phí', labor_cost_rate: 'Giá vốn giờ công',
    period_start: 'Từ thời điểm', period_end: 'Đến trước thời điểm', as_of: 'Dữ liệu ghi nhận đến', supersedes: 'Bản báo cáo trước',
    record_type: 'Loại hồ sơ', name: 'Hồ sơ'
  };
  const links = { company:'Company', customer:'Customer', site:'SHD Site', equipment:'SHD Equipment', request:'SHD Request',
    incident:'SHD Incident', original_incident:'SHD Incident', agreement:'SHD Agreement', owner:'User', technician:'User',
    work_order_id:'SHD Work Order', visit:'SHD Visit', interval:'SHD Wait Interval', source_event:'SHD Event', plan:'SHD PM Plan',
    occurrence:'SHD PM Occurrence', finding:'SHD Finding', item:'Item', warehouse:'Warehouse', target_warehouse:'Warehouse',
    reservation:'SHD Reservation', demand:'SHD Demand', supplier:'Supplier', rejected_warehouse:'Warehouse',
    currency:'Currency', estimate:'SHD Estimate', supersedes:'SHD KPI Snapshot', selling_price_list:'Price List', invoice:'Sales Invoice' };
  const actionsByType = {
    'SHD Request':['receive_request','triage','acknowledge','create_work_order','wait','close_request'],
    'SHD Incident':['create_work_order','classify_callback'], 'SHD Work Source':['create_work_order'],
    'SHD Work Order':['declare_materials','reserve','assign','start_visit','propose_estimate','restore','accept_work','create_demand','prepare_invoice','correct_restoration'],
    'SHD Visit':['start_visit','finish_visit','log_time','consume'], 'SHD Time Log':['reconcile_charge'],
    'SHD Material Use':['reconcile_charge'], 'SHD Wait Interval':['end_wait'],
    'SHD Agreement':['activate','revoke'], 'SHD PM Plan':['activate','generate_pm','revoke'],
    'SHD PM Occurrence':['generate_pm','complete_pm','postpone_pm'], 'SHD Finding':['classify_finding'],
    'SHD Reservation':['available_stock','reserve','transfer_reserved','consume','release_reservation'],
    'SHD Demand':['create_demand','requisition','prepare_purchase_order','approve_purchase_order','receive_purchase'],
    'SHD Estimate':['propose_estimate','decide_estimate'], 'SHD Charge':['reconcile_charge','prepare_invoice','cancel_service_invoice'],
    'SHD Knowledge':['activate','search_knowledge','revoke'], 'SHD KPI Snapshot':['snapshot_kpis'],
    'SHD Access Grant':['revoke'], 'SHD Contact Authority':['revoke'], 'SHD Technician':['revoke'],
    'SHD Equipment':['revoke'], 'SHD Compatibility':['revoke']
  };
  const selects = { origin_kind:['INCIDENT','SERVICE_REQUEST','PM_OCCURRENCE'], service_type:['Repair','Consultation','PM'],
    priority:['Low','Medium','High','Urgent'], classification:['Callback','Related','New'], disposition:['Monitor','Repair','No fault'],
    work_kind:['Labor','Travel','Waiting'], source_type:['Material','Time'], billing_policy:['Warranty','Billable','Goodwill'] };
  const tables = {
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

  async function submit(command, payload, key, dialog, refresh) {
    try {
      const response = await frappe.call({
        method: 'smart_helpdesk.api.execute',
        type: 'POST',
        args: { command, payload: JSON.stringify(payload), idempotency_key: key },
        freeze: true,
        freeze_message: 'Đang ghi nhận nghiệp vụ…'
      });
      dialog.hide();
      const record = response.message;
      if (record && record.doctype && record.name) {
        frappe.show_alert({
          message: 'Đã ghi nhận: ' + (labels[command] || command) + ' (' + (record.status || record.name) + ')',
          indicator: 'green'
        });
        if (window.cur_frm && cur_frm.doc && cur_frm.doc.doctype === record.doctype && cur_frm.doc.name === record.name) {
          cur_frm.reload_doc();
        } else {
          frappe.set_route('Form', record.doctype, record.name);
        }
      } else {
        frappe.msgprint({
          title: 'Kết quả',
          message: '<pre style="white-space:pre-wrap">' + frappe.utils.escape_html(JSON.stringify(record, null, 2)) + '</pre>'
        });
      }
      if (refresh) refresh();
    } catch (err) {
      // Keep dialog open on failure, regenerate idempotency key for retry without data loss
      dialog.key = crypto.randomUUID();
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
        message: errDetail
      });
    }
  }

  function argumentField(arg, current) {
    const name = arg.name;
    const now = frappe.datetime ? frappe.datetime.now_datetime() : new Date().toISOString().slice(0, 19).replace('T', ' ');
    let field = { fieldname: name, label: fieldLabels[name] || name, reqd: arg.required, default: arg.default };

    if (links[name]) Object.assign(field, { fieldtype: 'Link', options: links[name] });
    else if (selects[name]) Object.assign(field, { fieldtype: 'Select', options: selects[name] });
    else if (tables[name]) Object.assign(field, { fieldtype: 'Table', fields: tables[name], in_place_edit: true, data: [] });
    else if (['approve', 'completed', 'required_for_restoration', 'auto_revision'].includes(name)) Object.assign(field, { fieldtype: 'Check', reqd: 0 });
    else if (name.endsWith('_at') || ['as_of', 'starts_at', 'ends_at', 'period_start', 'period_end'].includes(name)) field.fieldtype = 'Datetime';
    else if (['delivery_date', 'new_due'].includes(name)) field.fieldtype = 'Date';
    else if (['hours', 'billable_hours', 'rate', 'labor_cost_rate'].includes(name)) field.fieldtype = 'Float';
    else field.fieldtype = ['reason', 'evidence', 'criteria', 'outcome', 'scope_text', 'response', 'subject'].includes(name) ? 'Small Text' : 'Data';

    if (name === 'needed_at') field.fieldtype = 'Date';

    // Sensible defaults for timestamps and operational fields
    if (name.endsWith('_at') && !field.default) field.default = now;
    if (name === 'starts_at' && !field.default) field.default = now;
    if (name === 'ends_at' && !field.default && frappe.datetime) {
      field.default = frappe.datetime.add_to_date(now, { hours: 2 });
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

    return field;
  }

  async function openCommand(current, refresh) {
    const {message:catalog} = await frappe.call('smart_helpdesk.api.catalog');
    const relevant = current ? catalog.filter(c=>(actionsByType[current.doctype]||[]).includes(c.command)) : catalog.filter(c=>c.command!=='register');
    if(!relevant.length) {
      frappe.msgprint('Không có thao tác phù hợp với vai trò và loại hồ sơ này.');
      return;
    }
    const choose = new frappe.ui.Dialog({
      title: 'Thao tác nghiệp vụ',
      fields: [{
        fieldname: 'command', label: 'Thao tác', fieldtype: 'Select',
        options: relevant.map(c=>({value:c.command,label:labels[c.command]||c.command})), reqd: 1
      }],
      primary_action_label: 'Tiếp tục',
      primary_action(values){
        choose.hide();
        const selected = catalog.find(c=>c.command===values.command);
        let key = crypto.randomUUID();
        const fields = selected.arguments.map(arg=>argumentField(arg,current));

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

        const dialog = new frappe.ui.Dialog({
          title: labels[selected.command] || selected.command,
          fields,
          size: 'large',
          primary_action_label: 'Ghi nhận',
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
            await submit(selected.command, payload, dialog.key || key, dialog, refresh);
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
    });
    choose.show();
  }

  async function openMaster(refresh) {
    const {message:catalog} = await frappe.call('smart_helpdesk.api.master_catalog');
    const choose = new frappe.ui.Dialog({
      title: 'Tạo hồ sơ nghiệp vụ',
      fields: [{
        fieldname: 'type', fieldtype: 'Select', label: 'Loại hồ sơ',
        options: Object.keys(catalog), reqd: 1
      }],
      primary_action_label: 'Tiếp tục',
      primary_action(values){
        choose.hide();
        const recordType = values.type;
        const key = crypto.randomUUID();
        const fields = catalog[recordType].map(f=>({
          ...f,
          fieldtype: f.fieldtype === 'JSON' ? 'Code' : f.fieldtype,
          options: f.fieldtype === 'JSON' ? 'JSON' : f.options
        }));
        const dialog = new frappe.ui.Dialog({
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
            await submit('register', { record_type: recordType, values: payload }, key, dialog, refresh);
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

    const dialog = new frappe.ui.Dialog({
      title: 'Hàng đợi SLA & ETA — Tiếp nhận & Điều phối',
      size: 'extra-large',
      static: true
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
            <div style="font-size: 11px; text-transform: uppercase; font-weight: 600; color: #64748B; font-family: 'JetBrains Mono', monospace;">Thiếu deadline</div>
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
              <option value="Open">Open</option>
              <option value="Triage">Triage</option>
              <option value="In progress">In progress</option>
              <option value="Waiting">Waiting</option>
              <option value="Restored">Restored</option>
              <option value="Accepted">Accepted</option>
            </select>
          </div>
          <div style="flex: 1; min-width: 100px;">
            <select class="form-control input-sm filter-priority" style="height: 30px; font-size: 12px;">
              <option value="">Ưu tiên</option>
              <option value="Urgent">Urgent</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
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
              <option value="missing_deadline">Thiếu deadline</option>
            </select>
          </div>
          <div style="flex: 1; min-width: 110px;">
            <input type="text" class="form-control input-sm filter-customer" placeholder="Khách hàng" style="height: 30px; font-size: 12px;">
          </div>
          <div style="flex: 1; min-width: 90px;">
            <input type="text" class="form-control input-sm filter-site" placeholder="Site" style="height: 30px; font-size: 12px;">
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
                <th style="padding: 8px 10px; color: #334155;">Request</th>
                <th style="padding: 8px 10px; color: #334155;">Incident</th>
                <th style="padding: 8px 10px; color: #334155;">Khách hàng</th>
                <th style="padding: 8px 10px; color: #334155;">Site</th>
                <th style="padding: 8px 10px; color: #334155;">Thiết bị</th>
                <th style="padding: 8px 10px; color: #334155;">Ưu tiên</th>
                <th style="padding: 8px 10px; color: #334155;">Owner</th>
                <th style="padding: 8px 10px; color: #334155;">Response due</th>
                <th style="padding: 8px 10px; color: #334155;">Restoration due</th>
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
        Urgent: '<span class="badge" style="background: #FEE2E2; color: #DC2626; border: 1px solid #FECACA; font-weight: 600;">Urgent</span>',
        High: '<span class="badge" style="background: #FFEDD5; color: #EA580C; border: 1px solid #FED7AA; font-weight: 600;">High</span>',
        Medium: '<span class="badge" style="background: #E0E7FF; color: #3730A3; border: 1px solid #C7D2FE; font-weight: 600;">Medium</span>',
        Low: '<span class="badge" style="background: #F1F5F9; color: #475569; border: 1px solid #E2E8F0; font-weight: 600;">Low</span>'
      };

      const slaBadges = {
        overdue_response: '<span class="badge" style="background: #DC2626; color: #FFFFFF; font-weight: 600;">Quá hạn phản hồi</span>',
        overdue_restoration: '<span class="badge" style="background: #DC2626; color: #FFFFFF; font-weight: 600;">Quá hạn khôi phục</span>',
        due_soon: '<span class="badge" style="background: #F59E0B; color: #FFFFFF; font-weight: 600;">Sắp đến hạn</span>',
        on_wait: '<span class="badge" style="background: #EAB308; color: #FFFFFF; font-weight: 600;">Đang chờ</span>',
        on_track: '<span class="badge" style="background: #10B981; color: #FFFFFF; font-weight: 600;">Đang trong hạn</span>',
        missing_deadline: '<span class="badge" style="background: #94A3B8; color: #FFFFFF; font-weight: 600;">Thiếu deadline</span>'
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
        const statusEsc = frappe.utils.escape_html(item.status || '');
        const pBadge = priorityBadges[item.priority] || `<span class="badge">${item.priority}</span>`;
        const sBadge = slaBadges[item.sla_status] || `<span class="badge">${item.sla_label}</span>`;

        const incLink = incEsc ? `<a href="/desk#Form/SHD%20Incident/${encodeURIComponent(item.incident)}" style="color: #0284C7;">${incEsc}</a>` : '<span style="color: #94A3B8;">-</span>';

        return `
          <tr>
            <td><a href="/desk#Form/SHD%20Request/${encodeURIComponent(item.request)}" style="font-weight: 600; color: #1D4ED8;">${reqEsc}</a></td>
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
              <a href="/desk#Form/SHD%20Request/${encodeURIComponent(item.request)}" class="btn btn-default btn-xs" style="margin-right: 4px;" title="Mở form chi tiết">Mở form</a>
              <button class="btn btn-primary btn-xs btn-row-op" data-request="${reqEsc}" style="background: #1D4ED8; color: #fff; border: none;" title="Thực hiện thao tác nghiệp vụ">Thao tác</button>
            </td>
          </tr>
        `;
      }).join('');

      $wrapper.find('.sla-table-body').html(rowsHtml);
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

  window.shd_operations = { openCommand, openMaster, openSlaQueue };

  const names = ['Site','Access Grant','Contact Authority','Equipment','Agreement','Entitlement','Request','Incident','Work Source',
    'Work Order','Technician','Visit','Time Log','Acceptance','Wait Interval','PM Plan','PM Occurrence','Finding','Reservation',
    'Material Use','Compatibility','Demand','Estimate','Charge','Knowledge','KPI Snapshot','Event','Command'];

  for(const shortName of names){
    const doctype = 'SHD ' + shortName;
    frappe.ui.form.on(doctype, {
      refresh(frm){
        frm.disable_save();
        if(frm.is_new()) {
          frappe.set_route('List', doctype);
          return;
        }
        frm.add_custom_button('Thao tác nghiệp vụ', () => openCommand(frm.doc, () => frm.reload_doc()));
        if (doctype === 'SHD Request' || doctype === 'SHD Incident') {
          frm.add_custom_button('Hàng đợi SLA/ETA', () => openSlaQueue(() => frm.reload_doc()));
        }
      }
    });
    frappe.listview_settings[doctype] = {
      onload(list){
        const current = { doctype };
        list.set_primary_action = () => list.page.set_primary_action('Thao tác nghiệp vụ', () => openCommand(current, () => list.refresh()));
        list.make_new_doc = () => openCommand(current, () => list.refresh());
        list.set_primary_action();
        list.page.add_inner_button('Tạo hồ sơ', () => openMaster(() => list.refresh()));
        if (doctype === 'SHD Request' || doctype === 'SHD Incident') {
          list.page.add_inner_button('Hàng đợi SLA/ETA', () => openSlaQueue(() => list.refresh()));
        }
      }
    };
  }

  // Enhanced SLA indicators for SHD Request list view
  frappe.listview_settings['SHD Request'].add_fields = [
    'incident', 'customer', 'site', 'equipment', 'priority', 'service_owner',
    'response_due', 'restoration_due', 'acknowledged_at', 'restored_at', 'status'
  ];
  frappe.listview_settings['SHD Request'].get_indicator = function(doc) {
    if (doc.status === 'Closed' || doc.status === 'Cancelled' || doc.status === 'Rejected') {
      return [doc.status, 'gray', `status,=,${doc.status}`];
    }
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
      return ['Thiếu deadline', 'gray', ''];
    }
    if (doc.status === 'Waiting') {
      return ['Đang chờ', 'orange', 'status,=,Waiting'];
    }
    return ['Đang trong hạn', 'green', ''];
  };
})();
