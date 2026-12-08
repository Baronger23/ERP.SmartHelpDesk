window.SHD={
  el(tag,text,className){const node=document.createElement(tag);if(text!=null)node.textContent=text;if(className)node.className=className;return node;},
  async call(method,args={},type='POST'){const result=await frappe.call({method,args,type});return result.message;},
  error(error){try{const messages=JSON.parse(error?._server_messages||error?.responseJSON?._server_messages||'[]');if(messages.length){const parsed=JSON.parse(messages[0]);const div=document.createElement('div');div.innerHTML=parsed.message;return div.textContent;}}catch{}return error?.message||'Không thực hiện được. Kiểm tra quyền, dữ liệu và trạng thái hồ sơ.';},
  link(text,href){const a=this.el('a',text);a.href=href;return a;},
  button(text,callback,secondary=false){const b=this.el('button',text,secondary?'shd-secondary':'');b.type='button';b.addEventListener('click',callback);return b;},
  select(select,rows,label,value){select.replaceChildren();for(const row of rows){const option=document.createElement('option');option.value=value(row);option.textContent=label(row);select.append(option);}},
  localTime(value=new Date()){const date=new Date(value);return new Date(date.getTime()-date.getTimezoneOffset()*60000).toISOString().slice(0,16);},
  iso(value){return value?new Date(value).toISOString():'';},
  badge(status){return this.el('span',status,'shd-badge '+(['Completed','COMPLETED','Active','Approved','Applied'].includes(status)?'ok':['Failed','FAILED','BLOCKED','Quarantined'].includes(status)?'error':'wait'));},
  payloadTable(values){const table=this.el('table');for(const [key,value] of Object.entries(values||{})){const tr=this.el('tr');tr.append(this.el('th',key),this.el('td',typeof value==='object'?JSON.stringify(value):String(value)));table.append(tr);}return table;}
};
frappe.ready(()=>{document.querySelectorAll('[data-logout]').forEach(button=>button.addEventListener('click',async()=>{await SHD.call('logout');location.href='/login?redirect-to='+encodeURIComponent(location.pathname);}));});
