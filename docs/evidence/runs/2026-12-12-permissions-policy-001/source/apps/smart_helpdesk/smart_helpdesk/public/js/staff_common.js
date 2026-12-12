window.SHD={
  el(tag,text,className){const node=document.createElement(tag);if(text!=null)node.textContent=text;if(className)node.className=className;return node;},
  async call(method,args={},type='POST'){const result=await frappe.call({method,args,type});return result.message;},
  async read(method,args={}){const response=await fetch('/api/method/'+method,{method:'POST',headers:{'Content-Type':'application/json','X-Frappe-CSRF-Token':frappe.csrf_token},body:JSON.stringify(args)});if(!response.ok)throw new Error(response.status===403?'Không có quyền đọc hồ sơ này hoặc quyền đã thay đổi.':'Không đọc được dữ liệu. Vui lòng thử lại.');const result=await response.json();return result.message;},
  error(error){try{const messages=JSON.parse(error?._server_messages||error?.responseJSON?._server_messages||'[]');if(messages.length){const parsed=JSON.parse(messages[0]);const div=document.createElement('div');div.innerHTML=parsed.message;return div.textContent;}}catch{}return error?.message||'Không thực hiện được. Kiểm tra quyền, dữ liệu và trạng thái hồ sơ.';},
  link(text,href){const a=this.el('a',text);a.href=window.shd_workspace_url?.(href)||href;return a;},
  button(text,callback,secondary=false){const b=this.el('button',text,secondary?'shd-secondary':'');b.type='button';b.addEventListener('click',callback);return b;},
  select(select,rows,label,value){select.replaceChildren();for(const row of rows){const option=document.createElement('option');option.value=value(row);option.textContent=label(row);select.append(option);}},
  localTime(value=new Date()){const date=new Date(value);return new Date(date.getTime()-date.getTimezoneOffset()*60000).toISOString().slice(0,16);},
  iso(value){return value?new Date(value).toISOString():'';},
  badge(status,label=status){
    const tones = {
      ok: ['COMPLETED','ACTIVE','APPROVED','APPLIED','ACCEPTED','CUSTOMER ACCEPTED','TECHNICALLY COMPLETE','PUBLISHED','RESTORED','READY','CLOSED'],
      error: ['FAILED','BLOCKED','QUARANTINED','REJECTED','REVOKED','CANCELLED','EXPIRED'],
      wait: ['PARTIAL','WAITING_APPROVAL','AWAITING APPROVAL','PENDING','STAGING','WAITING','IN PROGRESS','RUNNING']
    };
    const tone = Object.keys(tones).find(key=>tones[key].includes(String(status).toUpperCase())) || '';
    return this.el('span',label,'shd-badge '+tone);
  },
  focus(target){target.focus({preventScroll:true});target.scrollIntoView({block:'nearest'});},
  payloadTable(values){const table=this.el('table');for(const [key,value] of Object.entries(values||{})){const tr=this.el('tr'),heading=this.el('th',key);heading.scope='row';tr.append(heading,this.el('td',typeof value==='object'?JSON.stringify(value):String(value)));table.append(tr);}return table;}
};
frappe.ready?.(()=>{
  document.querySelectorAll('.shd-workspace [data-logout]').forEach(button=>button.addEventListener('click',async()=>{
    button.disabled=true;
    try {
      await SHD.call('logout');
      location.href='/login?redirect-to='+encodeURIComponent(location.pathname);
    } catch {
      button.textContent='Thử đăng xuất lại';
      button.disabled=false;
    }
  }));
});
