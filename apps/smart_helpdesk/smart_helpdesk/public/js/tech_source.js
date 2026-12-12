frappe.ready(async () => {
  const host=document.querySelector('#tech-source');
  if(!host)return;
  const ui=SHD;
  try {
    const result=await ui.read('smart_helpdesk.tech_api.source',{doctype:host.dataset.doctype,name:host.dataset.name});
    host.replaceChildren(ui.link('← Công việc của tôi','/tech?view=work'),ui.el('h1',host.dataset.doctype));
    host.append(ui.el('p',result.doc.name,'shd-code'));
    const values=ui.el('dl',null,'shd-work-details');
    for(const field of result.fields){
      const value=result.doc[field.fieldname];
      if(value==null||value==='')continue;
      const item=ui.el('div');item.append(ui.el('dt',field.label));
      const content=ui.el('dd',typeof value==='object'?JSON.stringify(value,null,2):String(value));
      content.style.whiteSpace='pre-wrap';content.style.overflowWrap='anywhere';item.append(content);values.append(item);
    }
    host.append(values);
  }catch(error){host.replaceChildren(ui.link('← Công việc của tôi','/tech?view=work'),ui.el('h1','Không đọc được hồ sơ'),ui.el('p',ui.error(error),'shd-error'));}
});
