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
      {fieldname:'result',fieldtype:'Select',options:'Passed\nAbnormal\nNot applicable\nNot performed',label:'Kết quả',reqd:1,in_list_view:1},
      {fieldname:'value',fieldtype:'Float',label:'Giá trị',in_list_view:1}, {fieldname:'unit',fieldtype:'Data',label:'Đơn vị',in_list_view:1},
      {fieldname:'reason',fieldtype:'Data',label:'Lý do'}],
    findings: [{fieldname:'description',fieldtype:'Data',label:'Bất thường',reqd:1,in_list_view:1},
      {fieldname:'severity',fieldtype:'Data',label:'Mức ảnh hưởng',reqd:1,in_list_view:1},
      {fieldname:'service_owner',fieldtype:'Link',options:'User',label:'Người theo tiếp',reqd:1,in_list_view:1},
      {fieldname:'due_at',fieldtype:'Datetime',label:'Hạn xử lý',reqd:1}]
  };
  const cleanRows = (rows, fields) => (rows || []).map(row => Object.fromEntries(fields.map(f => [f.fieldname, row[f.fieldname] ?? null])));
  async function submit(command, payload, key, dialog, refresh) {
    const response = await frappe.call({method:'smart_helpdesk.api.execute',type:'POST',
      args:{command,payload:JSON.stringify(payload),idempotency_key:key},freeze:true,freeze_message:'Đang ghi nhận nghiệp vụ…'});
    dialog.hide();
    const record = response.message;
    if (record.doctype && record.name) {
      frappe.show_alert({message:'Đã ghi nhận: ' + (record.status || record.name),indicator:'green'});
      const [view, doctype, name] = frappe.get_route();
      if (view === 'Form' && doctype === record.doctype && name === record.name) {
        // Refresh without briefly removing the active document from Desk's cache.
        await frappe.call({
          method:'frappe.desk.form.load.getdoc',type:'GET',
          args:{doctype,name}
        });
        cur_frm.refresh();
      } else {
        // A new page boots with breadcrumbs for the destination DocType.
        window.location.assign('/desk/' + frappe.router.slug(record.doctype) + '/' + encodeURIComponent(record.name));
      }
    } else {
      if (refresh) await refresh();
      // Structured read results are reviewable, with escaped values.
      frappe.msgprint({title:'Kết quả',message:'<pre style="white-space:pre-wrap">'+frappe.utils.escape_html(JSON.stringify(record,null,2))+'</pre>'});
    }
  }
  function argumentField(arg, current) {
    const name=arg.name;
    let field={fieldname:name,label:fieldLabels[name] || name,reqd:arg.required,default:arg.default};
    if (links[name]) Object.assign(field,{fieldtype:'Link',options:links[name]});
    else if (selects[name]) Object.assign(field,{fieldtype:'Select',options:selects[name]});
    else if (tables[name]) Object.assign(field,{fieldtype:'Table',fields:tables[name],in_place_edit:true,data:[]});
    else if (['approve','completed','required_for_restoration','auto_revision'].includes(name)) Object.assign(field,{fieldtype:'Check',reqd:0});
    else if (name==='expected_revision') field.fieldtype='Int';
    else if (name==='evidence_refs') Object.assign(field,{fieldtype:'Code',options:'JSON'});
    else if (name.endsWith('_at') || ['as_of','starts_at','ends_at','period_start','period_end'].includes(name)) field.fieldtype='Datetime';
    else if (['delivery_date','new_due'].includes(name)) field.fieldtype='Date';
    else if (['hours','billable_hours','rate','labor_cost_rate'].includes(name)) field.fieldtype='Float';
    else field.fieldtype=['reason','evidence','criteria','outcome','scope_text','response','subject'].includes(name)?'Small Text':'Data';
    if (name==='needed_at') field.fieldtype='Date';
    // Accounts User can bill through this command. The server validates the
    // entered list against the invoice currency and enabled selling lists.
    if (name==='selling_price_list') {
      field.description='Nhập tên bảng giá bán hoặc để trống để dùng bảng giá mặc định.';
    }
    if (current && (links[name]===current.doctype)) field.default=current.name;
    else if (current && current[name] != null && typeof current[name] !== 'object') field.default=current[name];
    if(current && name==='expected_revision') field.default=current.revision;
    if(current && name==='expected_modified') field.default=current.modified;
    if(current && name==='work_order_id' && current.work_order) field.default=current.work_order;
    if(current && name==='work_order_id' && current.custom_shd_work_order) field.default=current.custom_shd_work_order;
    if(['SHD Stock Review','SHD Demand Supply'].includes(current?.doctype) && name==='expected_modified') {
      const details=typeof current.details==='string'?JSON.parse(current.details):current.details;
      field.default=details?.native_modified;
    }
    if(current && name==='binding_hash' && !field.default && current.details) {
      const details=typeof current.details==='string'?JSON.parse(current.details):current.details;
      field.default=details.purchase_binding_hash;
    }
    return field;
  }
  async function openCommand(current, refresh) {
    const {message:catalog}=await frappe.call('smart_helpdesk.api.catalog');
    const relevant=current ? catalog.filter(c=>(actionsByType[current.doctype]||[]).includes(c.command)) : catalog.filter(c=>c.command!=='register');
    if(!relevant.length) {frappe.msgprint('Không có thao tác phù hợp với vai trò và loại hồ sơ này.');return;}
    const choose = new frappe.ui.Dialog({title:'Thao tác nghiệp vụ',fields:[{fieldname:'command',label:'Thao tác',fieldtype:'Select',
      options:relevant.map(c=>({value:c.command,label:labels[c.command]||c.command})),reqd:1}],
      primary_action_label:'Tiếp tục',primary_action(values){
        choose.hide(); const selected=catalog.find(c=>c.command===values.command);
        let key=crypto.randomUUID(), submittedBinding=null, sending=false;
        const fields=selected.arguments.map(arg=>argumentField(arg,current));
        if(selected.command==='close_purchase_supply') {
          // Service authority does not grant native PO Link lookup permissions.
          // Default from the authorized SHD record; server checks the exact PO.
          const source=fields.find(f=>f.fieldname==='purchase_order');
          Object.assign(source,{fieldtype:'Data',options:undefined,label:'Đơn mua cần kết thúc',
            description:'Mã đơn mua của nhu cầu; hệ thống kiểm tra lại trước khi kết thúc.'});
        }
        if(current && selected.command==='create_work_order') {
          const kinds={'SHD Incident':'INCIDENT','SHD Request':'SERVICE_REQUEST','SHD PM Occurrence':'PM_OCCURRENCE'};
          if(kinds[current.doctype]) {
            fields.find(f=>f.fieldname==='origin_kind').default=current.incident?'INCIDENT':kinds[current.doctype];
            fields.find(f=>f.fieldname==='origin').default=current.incident || current.name;
          }
        }
        if (current && fields.some(f=>f.fieldname==='record_type')) {
          fields.find(f=>f.fieldname==='record_type').default=current.doctype;
          fields.find(f=>f.fieldname==='name').default=current.name;
        }
        const dialog=new frappe.ui.Dialog({title:labels[selected.command]||selected.command,fields,size:'large',
          primary_action_label:'Ghi nhận',async primary_action(payload){
            if(sending) return;
            for(const name of Object.keys(tables)) if(payload[name]) payload[name]=cleanRows(payload[name],tables[name]);
            for(const name of ['approve','completed','required_for_restoration','auto_revision']) if(name in payload) payload[name]=Boolean(payload[name]);
            if(selected.command==='finish_visit') payload.evidence={note:payload.evidence};
            if(payload.evidence_refs) payload.evidence_refs=JSON.parse(payload.evidence_refs);
            const binding=JSON.stringify(payload);
            if(submittedBinding!==null && submittedBinding!==binding) {
              frappe.msgprint('Nội dung đã đổi sau lần gửi. Hãy đối soát kết quả cũ trước khi tạo ý định mới.'); return;
            }
            submittedBinding=binding; sending=true;
            try { await submit(selected.command,payload,key,dialog,refresh); }
            catch(error) {
              if(error?.status===417 && !JSON.stringify(error.responseJSON||{}).includes('IDEMPOTENCY_CONFLICT')) {
                // A confirmed validation rollback permits a corrected new intent.
                // An uncertain transport failure keeps the original key/binding.
                submittedBinding=null; key=crypto.randomUUID();
              }
              throw error;
            }
            finally { sending=false; }
          }});dialog.show();
      }});choose.show();
  }
  async function openMaster(refresh, onlyType) {
    const {message:catalog}=await frappe.call('smart_helpdesk.api.master_catalog');
    const choose=new frappe.ui.Dialog({title:'Tạo hồ sơ nghiệp vụ',fields:[{fieldname:'type',fieldtype:'Select',label:'Loại hồ sơ',
      options:Object.keys(catalog).filter(type=>!onlyType || type===onlyType),default:onlyType,reqd:1}],primary_action_label:'Tiếp tục',primary_action(values){
      choose.hide(); const recordType=values.type; const key=crypto.randomUUID();
      const fields=catalog[recordType].map(f=>({...f,fieldtype:f.fieldtype==='JSON'?'Code':f.fieldtype,
        options:f.fieldtype==='JSON'?'JSON':f.options}));
      const dialog=new frappe.ui.Dialog({title:'Tạo '+recordType,fields,size:'large',primary_action_label:'Lưu hồ sơ',
        async primary_action(input){
          const payload={...input};
          for(const f of catalog[recordType]) if(f.fieldtype==='JSON' && payload[f.fieldname]) payload[f.fieldname]=JSON.parse(payload[f.fieldname]);
          await submit('register',{record_type:recordType,values:payload},key,dialog,refresh);
        }});dialog.show();
    }});choose.show();
  }
  window.shd_operations={openCommand,openMaster};
  for(const doctype of ['Stock Reconciliation','Purchase Receipt','Sales Invoice']) {
    frappe.ui.form.on(doctype,{refresh(frm){
      if(!frm.is_new() && (frm.doc.custom_shd_work_order || frm.doc.custom_shd_demand))
        frm.add_custom_button('Thao tác dịch vụ',()=>openCommand(frm.doc,()=>frm.reload_doc()));
    }});
  }
  const names=['Site','Access Grant','Contact Authority','Equipment','Agreement','Entitlement','Request','Incident','Work Source',
    'Work Order','Technician','Visit','Time Log','Acceptance','Wait Interval','PM Plan','PM Occurrence','Finding','Reservation',
    'Material Use','Compatibility','Demand','Estimate','Charge','Knowledge','KPI Snapshot','Event','Command',
    'Material Plan Line','Material Return','Stock Review','Supply Allocation','Demand Supply'];
  for(const shortName of names){
    const doctype='SHD '+shortName;
    frappe.ui.form.on(doctype,{refresh(frm){
      frm.disable_save();
      if(frm.is_new()) {frappe.set_route('List',doctype); return;}
      frm.add_custom_button('Thao tác nghiệp vụ',()=>openCommand(frm.doc,()=>frm.reload_doc()));
      if(doctype==='SHD Work Order')
        frm.add_custom_button('Tổng quan ca',()=>window.location.assign('/desk/shd-case?work_order_id='+encodeURIComponent(frm.doc.name)));
    }});
    frappe.listview_settings[doctype]={onload(list){
      const current={doctype};
      list.set_primary_action=()=>list.page.set_primary_action('Thao tác nghiệp vụ',()=>openCommand(current,()=>list.refresh()));
      list.make_new_doc=()=>openCommand(current,()=>list.refresh());
      list.set_primary_action();
      list.page.add_inner_button('Tạo hồ sơ',()=>openMaster(()=>list.refresh()));
    }};
  }
})();
