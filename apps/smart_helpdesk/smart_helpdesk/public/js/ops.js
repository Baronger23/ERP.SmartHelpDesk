/* The application owns its shell and routes. Existing SHD module controllers
 * use the same native controls and business APIs here and in legacy Desk. */
frappe.ready(async () => {
  const host = document.getElementById('ops-controller');
  if (!host) return;
  const el = (tag, text, parent, cls = '') => {
    const node = document.createElement(tag); node.className = cls;
    if (text != null) node.textContent = text;
    parent?.append(node); return node;
  };
  const button = (parent, label, run, primary = false) => {
    const node = el('button', label, parent, 'btn ' + (primary ? 'btn-primary' : 'btn-default'));
    node.type = 'button'; node.addEventListener('click', () => Promise.resolve().then(run).catch(showError)); return node;
  };
  function showError(error) {
    let message = host.querySelector('.shd-web-error');
    if (!message) message = el('div', null, host, 'shd-web-error');
    message.setAttribute('role', 'alert');
    message.replaceChildren(el('p', SHD.error(error)));
    button(message, 'Tải lại', () => location.reload());
  }
  const api = (method, args = {}) => SHD.call('smart_helpdesk.workspace_api.' + method, args);
  function intentKey() {
    let saved;
    return payload => {
      const signature=JSON.stringify(payload);
      if(saved?.signature!==signature)saved={signature,key:crypto.randomUUID()};
      return saved.key;
    };
  }
  function formError(dialog,error) {
    dialog.$body.find('.shd-inline-error').remove();
    $('<p class="shd-inline-error" role="alert"></p>').text(SHD.error(error)).prependTo(dialog.$body);
  }
  try {
    const boot = await api('bootstrap');
    frappe.boot = {...(frappe.boot || {}), ...boot, user: boot.user,
      user_info: boot.user_info, user_permissions: boot.user.user_permissions || {},
      all_users: [], single_types: [], link_title_doctypes: [], doctype_layouts: {},
      allowed_workspaces: [], developer_mode: false, assets_json: frappe.boot?.assets_json || {}};
    frappe.user_roles = boot.roles;
    frappe.user.name = frappe.session.user;
    frappe.sys_defaults = boot.sysdefaults;
    frappe.listview_settings ||= {};
    frappe.pages ||= {};
    frappe.router ||= {slug: value => String(value).toLowerCase().replaceAll(' ', '-')};
    frappe.get_route = () => [activeRoute];
    frappe.get_route_str = () => activeRoute;
    const routes = Object.fromEntries(boot.modules.map(module => [module.route, module.id]));
    const byId = Object.fromEntries(boot.modules.map(module => [module.id, module]));
    let activeRoute = 'shd-home';
    const initial = new URLSearchParams(location.search);
    frappe.route_options = Object.fromEntries([...initial].filter(([key]) => !['module','doctype','name','view'].includes(key)));

    function navigate(moduleId, extras = {}) {
      const values = new URLSearchParams(extras);
      if (moduleId) values.set('module', moduleId);
      location.assign('/ops' + (values.size ? '?' + values : ''));
    }
    frappe.set_route = (...parts) => {
      if (Array.isArray(parts[0])) parts = parts[0];
      const [kind, doctype, name] = parts;
      if (kind === 'Form' || kind === 'List') {
        return navigate('', {doctype, ...(name ? {name} : {})});
      }
      if (kind === 'Workspaces' || kind === 'shd-home' || kind === 'smart-helpdesk') return navigate('');
      if (routes[kind]) return navigate(routes[kind], frappe.route_options || {});
      throw Error('Chưa được cấp quyền mở màn hình này.');
    };
    frappe.ui.make_app_page = ({parent, title}) => {
      const root = $(parent); root.empty();
      const heading = $('<header class="shd-web-page-head"></header>').appendTo(root);
      const h1 = $('<h1></h1>').text(title).appendTo(heading);
      const actions = $('<div class="shd-web-page-actions"></div>').appendTo(heading);
      const primary = $('<div></div>').appendTo(actions);
      const secondary = $('<div class="shd-web-page-actions"></div>').appendTo(actions);
      const menu = $('<details><summary>Thao tác khác</summary><div class="shd-web-menu"></div></details>').appendTo(root);
      const main = $('<section class="shd-web-page-main layout-main-section"></section>').appendTo(root);
      const page = {main, wrapper: root, body: main, title: h1,
        set_title: text => h1.text(text),
        set_primary_action(label, run) { primary.empty(); return $(button(primary[0], label, run, true)); },
        clear_primary_action() { primary.empty(); },
        add_inner_button(label, run) { return $(button(secondary[0], label, run)); },
        add_menu_item(label, run) { return $(button(menu.find('div')[0], label, run)); },
        add_field(df) { return frappe.ui.form.make_control({parent: actions, df, render_input: true}); }
      };
      parent.page = page;
      return page;
    };
    await frappe.require([
      '/assets/smart_helpdesk/js/c_ui.js?v=workspace-4.js', '/assets/smart_helpdesk/js/c_reconciliation.js',
      '/assets/smart_helpdesk/js/operations.js?v=c-ux-b93867070391.js', '/assets/smart_helpdesk/js/delivery.js?v=c-ux-f4fdfb23b1cd.js',
      '/assets/smart_helpdesk/js/desk_pages.js'
    ]);

    // Source lists/details are rendered in the app as well. The backend applies
    // module, native document, field-level and scope permissions on every read.
    async function record(doctype, name) {
      host.replaceChildren();
      button(host, 'Quay lại danh sách', () => navigate('', {doctype}));
      const data = await api('record', {doctype, name});
      const doc = data.doc;
      const panel = el('article', null, host, 'shd-web-record');
      el('h1', doc.subject || doc.title || doc.equipment_code || doc.scope || doc.name, panel);
      el('p', doc.name + (doc.status ? ' · ' + shd_operations.statusLabel(doc.status) : ''), panel);
      const actions = el('div', null, panel, 'shd-web-page-actions');
      const catalog = (await frappe.call('smart_helpdesk.api.catalog')).message;
      const available = command => catalog.some(item => item.command === command);
      if (doctype === 'Sales Invoice' && doc.custom_shd_work_order) {
        if (doc.docstatus === 0 && data.can_submit && available('submit_service_invoice')) {
          button(actions, 'Phát hành hóa đơn', () => frappe.confirm('Phát hành hóa đơn ' + frappe.utils.escape_html(doc.name) + '? Hệ thống sẽ ghi sổ kế toán theo nội dung đang xem.', async () => {
            const key = 'submit-invoice-' + doc.name + '-' + doc.modified;
            await SHD.call('smart_helpdesk.api.execute', {command:'submit_service_invoice',payload:{invoice:doc.name,expected_modified:doc.modified},idempotency_key:key});
            await record(doctype,name);
          }), true);
        }
        if (doc.docstatus === 1 && Number(doc.outstanding_amount) > 0 && available('receive_service_payment')) {
          button(actions, 'Ghi nhận thu tiền', () => {
            const key = intentKey();
            const dialog = new frappe.ui.Dialog({title:'Thu tiền hóa đơn '+doc.name, fields:[
              {fieldtype:'HTML',options:'<p>Còn phải thu: <strong>'+frappe.utils.escape_html(String(doc.outstanding_amount))+' '+frappe.utils.escape_html(doc.currency)+'</strong>. Chỉ ghi nhận tiền đã nhận thực tế.</p>'},
              {fieldname:'amount',fieldtype:'Currency',label:'Số tiền đã thu',reqd:1},
              {fieldname:'paid_to',fieldtype:'Link',options:'Account',label:'Tài khoản nhận tiền',reqd:1,get_query:()=>({filters:{company:doc.company,is_group:0,disabled:0,account_type:['in',['Bank','Cash']],account_currency:doc.currency}})},
              {fieldname:'reference_no',fieldtype:'Data',label:'Tham chiếu giao dịch',reqd:1},
              {fieldname:'reference_date',fieldtype:'Date',label:'Ngày giao dịch',reqd:1,default:frappe.datetime.get_today()}
            ],primary_action_label:'Ghi nhận thu tiền',async primary_action(values){
              const payload = {invoice:doc.name,expected_modified:doc.modified,...values};
              dialog.get_primary_btn().prop('disabled',true);
              try {await SHD.call('smart_helpdesk.api.execute',{command:'receive_service_payment',payload,idempotency_key:key(payload)});dialog.hide();await record(doctype,name);}
              catch(error){formError(dialog,error);}
              finally {dialog.get_primary_btn().prop('disabled',false);}
            }});dialog.show();
          }, true);
        }
      }
      if (shd_operations.hasRecordActions(doctype, doc, catalog)) {
        button(actions, 'Thao tác nghiệp vụ', () => shd_operations.openCommand(doc, () => record(doctype, name), {stayOnPage: true}), true);
      }
      const dl = el('dl', null, panel);
      for (const field of data.fields) {
        const value = doc[field.fieldname];
        if (value == null || value === '' || ['Column Break','Section Break','Tab Break'].includes(field.fieldtype)) continue;
        el('dt', field.label, dl);
        const dd = el('dd', null, dl);
        if (Array.isArray(value) && field.columns?.length) {
          const scroll=el('div',null,dd,'shd-web-record-scroll');scroll.tabIndex=0;scroll.setAttribute('aria-label',field.label+', có thể cuộn ngang');
          const table=el('table',null,scroll,'shd-web-table');
          const head=el('tr',null,el('thead',null,table));
          field.columns.forEach(column=>el('th',column.label,head).scope='col');
          const body=el('tbody',null,table);
          for(const item of value){const row=el('tr',null,body);field.columns.forEach(column=>el('td',String(item[column.fieldname]??'—'),row));}
        } else if (Array.isArray(value) || typeof value === 'object' || field.fieldtype === 'JSON') {
          const detail=el('details',null,dd);el('summary','Xem dữ liệu nguồn',detail);el('pre',typeof value==='string'?value:JSON.stringify(value,null,2),detail);
        } else if (field.fieldtype === 'Link' && field.options?.startsWith('SHD ')) {
          const link = el('a', value, dd); link.href = '/ops?' + new URLSearchParams({doctype: field.options, name: value});
        } else if (field.fieldtype === 'Text Editor') {
          const text = document.createElement('div'); text.innerHTML = frappe.utils.xss_sanitise(String(value)); dd.textContent = text.textContent;
        } else dd.textContent = value;
      }
    }
    async function list(doctype, offset = 0, query = '') {
      const data = await api('records', {doctype, offset, query});
      host.replaceChildren();
      const page = frappe.ui.make_app_page({parent:host, title: doctype.replace(/^SHD /, '')});
      const controls = el('form', null, page.main[0], 'shd-web-page-actions');
      const search = el('input', null, controls, 'form-control'); search.type = 'search'; search.value = query; search.placeholder = 'Tìm hồ sơ…'; search.setAttribute('aria-label','Tìm hồ sơ');
      const submit = el('button', 'Tìm kiếm', controls, 'btn btn-default'); submit.type = 'submit';
      controls.addEventListener('submit', event => {event.preventDefault(); list(doctype, 0, search.value).catch(showError);});
      const masters = (await frappe.call('smart_helpdesk.api.master_catalog')).message;
      if (masters[doctype]) page.set_primary_action('Tạo hồ sơ', () => shd_operations.openMaster(() => list(doctype), doctype));
      const scroll = el('div', null, page.main[0], 'shd-web-record-scroll'); scroll.tabIndex=0; scroll.setAttribute('aria-label','Danh sách hồ sơ, có thể cuộn ngang');
      const table = el('table', null, scroll, 'shd-web-table');
      const head = el('tr', null, el('thead', null, table));
      ['Hồ sơ', 'Trạng thái', 'Khách hàng', 'Chi tiết'].forEach(text => el('th', text, head).scope = 'col');
      const body = el('tbody', null, table);
      for (const row of data.items) {
        const tr = el('tr', null, body);
        el('td', row.subject || row.title || row.equipment_code || row.scope || row.name, tr);
        el('td', shd_operations.statusLabel(row.status || ''), tr); el('td', row.customer || '—', tr);
        const link = el('a', 'Mở hồ sơ', el('td', null, tr)); link.href = '/ops?' + new URLSearchParams({doctype, name:row.name});
      }
      if (!data.items.length) el('p','Không có hồ sơ phù hợp trong phạm vi được cấp.', page.main[0]);
      const paging = el('div', null, page.main[0], 'shd-web-page-actions');
      button(paging, 'Trước', () => list(doctype, offset-20, query)).disabled = offset === 0;
      button(paging, 'Tiếp', () => list(doctype, offset+20, query)).disabled = !data.has_more;
    }
    async function roleUsers(offset=0,query='') {
      const data=await api('users',{offset,query});
      host.replaceChildren();
      const page=frappe.ui.make_app_page({parent:host,title:'Tài khoản & vai trò'});
      page.add_inner_button('Phạm vi và thẩm quyền',()=>navigate('M10'));
      el('p','Vai trò quyết định khu vực và thao tác. Phạm vi dữ liệu được cấp riêng ở Phân quyền truy cập.',page.main[0]);
      const form=el('form',null,page.main[0],'shd-web-page-actions');
      const search=el('input',null,form,'form-control');search.type='search';search.value=query;search.placeholder='Tên hoặc email tài khoản';search.setAttribute('aria-label','Tìm tài khoản');
      el('button','Tìm kiếm',form,'btn btn-default').type='submit';
      form.addEventListener('submit',event=>{event.preventDefault();roleUsers(0,search.value).catch(showError);});
      const labels={'AIS Service Manager':'Quản lý dịch vụ','AIS Dispatcher':'Điều phối','AIS Field Technician':'Kỹ thuật viên','AIS Warehouse Keeper':'Thủ kho','AIS Purchasing':'Mua hàng','AIS Billing Accountant':'Kế toán','AIS Customer Portal':'Khách hàng','AIS Knowledge Reviewer':'Duyệt tri thức'};
      const scroll=el('div',null,page.main[0],'shd-web-record-scroll');scroll.tabIndex=0;
      const table=el('table',null,scroll,'shd-web-table');
      const heading=el('tr',null,el('thead',null,table));
      ['Tài khoản','Vai trò','Sau đăng nhập','Thay đổi'].forEach(text=>el('th',text,heading).scope='col');
      const body=el('tbody',null,table);
      for(const user of data.items){
        const row=el('tr',null,body);const identity=el('td',null,row);el('strong',user.full_name,identity);el('div',user.name,identity);
        el('td',user.workspace_roles.map(role=>labels[role]).join(', ')||'Chưa cấp vai trò',row);
        el('td',user.enabled?'/'+user.landing:'Đã khóa',row);
        button(el('td',null,row),'Chọn vai trò',()=>{
          const key=intentKey();
          const dialog=new frappe.ui.Dialog({title:'Vai trò của '+user.full_name,fields:[
            {fieldtype:'HTML',options:'<p>Cấp phạm vi công ty, khách hàng, địa điểm và kho riêng. Không tự cấp thêm quyền ERP.</p>'},
            ...data.roles.map((role,index)=>({fieldname:'role_'+index,fieldtype:'Check',label:labels[role],default:user.workspace_roles.includes(role)?1:0})),
            {fieldtype:'Small Text',fieldname:'native_roles',label:'Quyền kho, mua hàng, kế toán hiện có',read_only:1,default:(user.managed_native_roles||[]).join(', ')||'Không có'},
            {fieldtype:'Check',fieldname:'remove_conflicting_native_roles',label:'Thu hồi quyền ERP không phù hợp với vai trò mới',default:0}
          ],primary_action_label:'Lưu vai trò',async primary_action(values){
            dialog.get_primary_btn().prop('disabled',true);
            const payload={user:user.name,roles:data.roles.filter((_,index)=>values['role_'+index]),remove_conflicting_native_roles:!!values.remove_conflicting_native_roles};
            try{await SHD.call('smart_helpdesk.api.execute',{command:'set_workspace_roles',payload,idempotency_key:key(payload)});dialog.hide();await roleUsers(offset,query);}
            catch(error){formError(dialog,error);}
            finally{dialog.get_primary_btn().prop('disabled',false);}
          }});dialog.show();
        });
      }
      const paging=el('div',null,page.main[0],'shd-web-page-actions');
      button(paging,'Trước',()=>roleUsers(offset-20,query)).disabled=offset===0;
      button(paging,'Tiếp',()=>roleUsers(offset+20,query)).disabled=!data.has_more;
    }
    if (initial.get('doctype')) {
      if (initial.get('name')) await record(initial.get('doctype'), initial.get('name'));
      else await list(initial.get('doctype'));
      return;
    }
    const moduleId = host.dataset.module;
    if (!moduleId) {
      shd_desk_pages.mountHome(host);
      return;
    }
    const module = byId[moduleId];
    if (!module) throw Error('Module ngoài quyền truy cập.');
    activeRoute = module.route;
    if (['M01','M10'].includes(moduleId)) {
      if(moduleId==='M10'&&boot.can_manage_roles&&!boot.roles.includes('AIS Service Manager')) {
        await roleUsers();
        return;
      }
      shd_desk_pages.mountRegister(host, moduleId === 'M01' ? 'customers' : 'administration');
      if(moduleId==='M10'&&boot.can_manage_roles)host.page.add_inner_button('Tài khoản & vai trò',()=>roleUsers());
    } else if (['M05','M06','M07','M09'].includes(moduleId)) {
      shd_delivery.mount(host, {M05:'materials',M06:'purchasing',M07:'finance',M09:'knowledge'}[moduleId]);
    } else {
      const controller = {M02:'intake',M03:'dispatch',M04:'maintenance',M08:'kpi'}[moduleId];
      frappe.pages[activeRoute] ||= {};
      if (moduleId === 'M02' || moduleId === 'M03') {
        await frappe.require('/assets/smart_helpdesk/css/modules/' + controller + '.css?v=' + (moduleId === 'M02' ? 'm02-queue-views-1.css' : 'm03-row-color-1.css'));
      }
      await frappe.require('/assets/smart_helpdesk/js/modules/' + controller + '.js?v=' + (moduleId === 'M02' ? 'm02-queue-views-1.js' : 'workspace-1.js'));
      frappe.pages[activeRoute].on_page_load(host);
    }
  } catch (error) { showError(error); }
});
