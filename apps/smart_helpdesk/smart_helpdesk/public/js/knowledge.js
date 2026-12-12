frappe.ready(async()=>{
  const ui=SHD,message=document.querySelector('#knowledge-message'),list=document.querySelector('#knowledge-list'),reader=document.querySelector('#knowledge-reader'),form=document.querySelector('#knowledge-form');
  let catalog,timer,currentDocument,currentGeneration,readSequence=0,submitting=false;
  async function openDocument(id,generation){
    const sequence=++readSequence;
    try{
      const output=await ui.call('smart_helpdesk.agent_api.document',{knowledge:id,...(generation?{generation}:{})},'GET');
      if(sequence!==readSequence)return;
      currentDocument=id;
      currentGeneration=generation;
      const title=ui.el('h2',output.title);
      title.tabIndex=-1;
      const version='Phiên bản '+output.version+' · '+output.status+' · '+output.source_reference;
      const content=[title,ui.el('p',version,'shd-muted')];
      const pages=new Map();
      for(const chunk of output.chunks){
        const article=ui.el('article');
        const pageNumber=String(chunk.page);
        const firstOnPage=!pages.has(pageNumber);
        const heading=ui.el('h3',(firstOnPage&&chunk.page?'Trang '+chunk.page+' · ':'')+chunk.section);
        heading.tabIndex=-1;
        if(firstOnPage){
          article.id='source-page-'+chunk.page;
          pages.set(pageNumber,heading);
        }
        article.append(heading,ui.el('p',chunk.text,'shd-page-text'),
          ui.el('p',chunk.name+' · '+chunk.text_hash,'shd-code shd-muted'));
        content.push(article);
      }
      if(!output.chunks.length)content.push(ui.el('p','Nguồn chưa có đoạn trích đã được xử lý.','shd-empty'));
      reader.replaceChildren(...content);
      reader.hidden=false;
      const page=new URLSearchParams(location.search).get('page');
      ui.focus(pages.get(page)||title);
    }catch(error){
      if(sequence===readSequence){
        reader.hidden=true;
        reader.replaceChildren();
        message.textContent=ui.error(error);
      }
    }
  }
  async function mutate(method,args){message.textContent='Đang ghi nhận…';try{const output=await ui.call(method,args);message.textContent='Đã cập nhật: '+(output.status||'thành công');await refresh();if(currentDocument)await openDocument(currentDocument,currentGeneration);}catch(error){message.textContent=ui.error(error);}}
  async function refresh(){clearTimeout(timer);catalog=await ui.call('smart_helpdesk.agent_api.knowledge_catalog',{},'GET');
    if(form){
      const site=form.elements.site;
      const selected=site.value;
      ui.select(site,catalog.sites,row=>row.title+' · '+row.customer,row=>row.name);
      if(catalog.sites.some(row=>row.name===selected))site.value=selected;
      if(!catalog.sites.length)site.add(new Option('Chưa có địa điểm khả dụng',''));
      form.querySelector('button[type=submit]').disabled=submitting||!catalog.sites.length;
    }
    list.replaceChildren();let pending=false;for(const doc of catalog.documents){const article=ui.el('article',null,'shd-list-entry');article.append(ui.el('h3',doc.title),ui.badge(doc.status),ui.el('p',doc.model+' · '+doc.document_version+' · '+doc.name,'shd-muted'),ui.button('Đọc nguồn',()=>openDocument(doc.name),true));for(const generation of doc.generations){const row=ui.el('div',null,'shd-doc-version');row.append(ui.badge(generation.status),ui.el('p',generation.chunk_count+' đoạn · '+generation.embedding_model));if(generation.error_code)row.append(ui.el('p',generation.error_code,'shd-error'));if(catalog.can_index){row.append(ui.button('Kiểm tra đoạn và số trang',()=>openDocument(doc.name,generation.name),true));if(generation.status==='Ready')row.append(ui.button('Công bố phiên bản đã kiểm tra',()=>mutate('smart_helpdesk.rag.publish',{generation:generation.name})));if(['Quarantined','Staging'].includes(generation.status))row.append(ui.button('Thử xử lý lại',()=>mutate('smart_helpdesk.rag.ingest',{knowledge:doc.name,...(generation.source_file?{file_id:generation.source_file}:{})}),true));}article.append(row);pending||=generation.status==='Staging';}if(catalog.can_index&&!doc.generations.length&&['Draft','Published'].includes(doc.status))article.append(ui.button('Xử lý nguồn và tạo chỉ mục',()=>mutate('smart_helpdesk.rag.ingest',{knowledge:doc.name})));if(catalog.can_index&&doc.status==='Published')article.append(ui.button('Thu hồi tài liệu',async()=>{const reason=prompt('Lý do thu hồi tài liệu');if(reason?.trim())mutate('smart_helpdesk.api.execute',{command:'revoke',payload:JSON.stringify({record_type:'SHD Knowledge',name:doc.name,reason}),idempotency_key:crypto.randomUUID()});},true));list.append(article);}if(!catalog.documents.length)list.append(ui.el('p','Chưa có tài liệu trong phạm vi được phép đọc.','shd-empty'));list.removeAttribute('aria-busy');if(pending)timer=setTimeout(()=>refresh().catch(e=>message.textContent=ui.error(e)),2500);}
  if(form){form.elements.effective_from.value=ui.localTime(new Date(Date.now()-3600000));form.elements.effective_until.value=ui.localTime(new Date(Date.now()+365*86400000));form.addEventListener('submit',async event=>{event.preventDefault();if(submitting||!form.reportValidity())return;submitting=true;const button=form.querySelector('button[type=submit]');button.disabled=true;try{const selected=catalog.sites.find(row=>row.name===form.elements.site.value);const values={company:selected.company,customer:selected.customer,site:selected.name};for(const name of ['title','model','document_version','source_reference','content'])values[name]=form.elements[name].value;values.effective_from=ui.iso(form.elements.effective_from.value);values.effective_until=ui.iso(form.elements.effective_until.value);const created=await ui.call('smart_helpdesk.agent_api.create_knowledge',{values:JSON.stringify(values)});let fileId;const file=form.elements.source_file.files[0];if(file){const body=new FormData();body.append('file',file);body.append('knowledge',created.name);const response=await fetch('/api/method/smart_helpdesk.agent_api.upload_source',{method:'POST',headers:{'X-Frappe-CSRF-Token':frappe.csrf_token},body});const output=await response.json();if(!response.ok||!output.message?.name)throw new Error('Không tải được tệp; bản nháp '+created.name+' vẫn được giữ để xử lý tiếp.');fileId=output.message.name;}await ui.call('smart_helpdesk.rag.ingest',{knowledge:created.name,...(fileId?{file_id:fileId}:{})});message.textContent='Đã tạo bản nháp '+created.name+'. Đang trích xuất và lập chỉ mục; kiểm tra đoạn/trang trước khi công bố.';form.elements.title.value='';form.elements.content.value='';form.elements.source_file.value='';await refresh();}catch(error){message.textContent=ui.error(error);}finally{submitting=false;button.disabled=!catalog?.sites.length;}});}
  document.querySelector('#knowledge-refresh').addEventListener('click',()=>refresh().catch(e=>message.textContent=ui.error(e)));
  try{await refresh();const knowledge=new URLSearchParams(location.search).get('knowledge');if(knowledge)await openDocument(knowledge);}catch(error){list.removeAttribute('aria-busy');list.replaceChildren();message.textContent=ui.error(error);}
});
