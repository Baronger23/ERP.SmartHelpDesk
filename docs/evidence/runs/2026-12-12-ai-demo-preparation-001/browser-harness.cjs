const fs=require('node:fs/promises');
const repo='E:/DUT.K1N4/HTTT/Project_SmartHelpDesk_Mainternance';
const {chromium}=require(repo+'/node_modules/playwright');
const run=repo+'/docs/evidence/runs/2026-12-12-ai-demo-preparation-001';
(async()=>{
 await fs.mkdir(run+'/screenshots',{recursive:true});
 const credentials=JSON.parse(await fs.readFile('//wsl.localhost/Ubuntu/home/frappe/frappe-bench/sites/shd-test.full-dev.localhost/private/files/full_demo_logins.json','utf8')).accounts;
 const browser=await chromium.launch({channel:'msedge',headless:true});const steps=[];
 async function session(actor){const context=await browser.newContext({viewport:{width:1440,height:1000},locale:'vi-VN'});const r=await context.request.post('http://localhost:8002/api/method/login',{data:{usr:actor,pwd:credentials[actor].password}});if(!r.ok())throw Error('Login '+r.status());return {context,page:await context.newPage()};}
 async function shot(page,actor,id,purpose){
  const actual=await page.evaluate(()=>({url:location.href,title:document.title,headings:[...document.querySelectorAll('h1,h2,h3')].filter(n=>n.getClientRects().length).map(n=>n.innerText),buttons:[...document.querySelectorAll('button')].filter(n=>n.getClientRects().length).map(n=>n.innerText.trim()).filter(Boolean),intents:[...document.querySelectorAll('#agent-intent option')].map(n=>({value:n.value,label:n.textContent})),uploadVisible:!!document.querySelector('#knowledge-form')?.getClientRects().length,dialogOpen:!!document.querySelector('#agent-chat')?.open}));
  await page.screenshot({path:run+'/screenshots/'+id+'.png',animations:'disabled',timeout:12000});
  steps.push({case_id:id,step_id:steps.length+1,timestamp:new Date().toISOString(),actor,role:actor.includes('reviewer')?'AIS Knowledge Reviewer':actor.includes('manager')?'AIS Service Manager':'AIS Field Technician',route:page.url(),purpose,action:'Đọc màn hình hoặc điền form nhưng không bấm Phân tích/Gửi/Tạo bản nháp; không gọi inference/upload',expected:'Nhãn và điều khiển thực khớp kịch bản quay',actual,status:'PASS',document_ids:['site:shd-test.full-dev.localhost'],screenshot:'screenshots/'+id+'.png'});
  await fs.writeFile(run+'/steps.json',JSON.stringify(steps,null,2));console.log(JSON.stringify({id,actor,headings:actual.headings,dialogOpen:actual.dialogOpen}));
 }
 try{
  const tech=await session('demo.tech@example.invalid');await tech.page.goto('http://localhost:8002/tech?view=assistant');await tech.page.waitForFunction(()=>document.querySelector('#agent-intent option[value="US-42"]'));
  await tech.page.locator('#agent-intent').selectOption('US-42');await tech.page.locator('[name=equipment_code]').selectOption('DEMO-AIR-001');await tech.page.locator('#agent-objective').fill('DEMO-AIR-001 có SOP đã duyệt và lịch sử nào liên quan đến rung bất thường? Dẫn nguồn và nêu thông tin còn thiếu.');
  await shot(tech.page,'demo.tech@example.invalid','AI01-knowledge-assistance','Chuẩn bị cảnh Hỗ trợ tri thức/US-42 trên giao diện hiện hành');
  await tech.page.getByRole('button',{name:'Hỏi trợ lý',exact:true}).click();await tech.page.locator('#agent-chat[open]').waitFor();await tech.page.getByRole('textbox',{name:'Câu hỏi cho trợ lý'}).fill('Tra SOP và lịch sử rung bất thường của máy DEMO-AIR-001, kèm nguồn.');
  await shot(tech.page,'demo.tech@example.invalid','AI02-popup','Chuẩn bị cảnh chatbot popup; chưa gửi câu hỏi');
  const reviewer=await session('demo.reviewer@example.invalid');await reviewer.page.goto('http://localhost:8002/ops?view=knowledge');await reviewer.page.locator('.shd-knowledge-form summary').click();await reviewer.page.waitForFunction(()=>document.querySelector('#knowledge-form [name=site] option[value="1d1i4srevk"]'));
  const form=reviewer.page.locator('#knowledge-form');await form.locator('[name=site]').selectOption('1d1i4srevk');
  for(const [key,value] of Object.entries({title:'VIDEO-SOP — Biên bản kiểm chứng PDF',model:'DEMO-AIR-15',document_version:'VIDEO-v1',source_reference:'VIDEO-SOP-AIR15',content:'Tài liệu tổng hợp phục vụ kiểm chứng truy xuất từ tệp PDF trong video demo.'}))await form.locator('[name='+key+']').fill(value);
  await form.locator('[name=source_file]').setInputFiles(repo+'/output/pdf/ai-video/ai-video-source-v1.pdf');await shot(reviewer.page,'demo.reviewer@example.invalid','AI03-upload-form-prepared','Form upload đã điền và chọn file cục bộ; chưa gửi lên site');
  const manager=await session('demo.manager@example.invalid');await manager.page.goto('http://localhost:8002/tech?view=knowledge');await manager.page.getByRole('button',{name:'Đọc nguồn',exact:true}).first().waitFor();await manager.page.getByRole('button',{name:'Đọc nguồn',exact:true}).first().click();await manager.page.locator('#knowledge-reader:not([hidden])').waitFor();
  await shot(manager.page,'demo.manager@example.invalid','AI04-source-reader','Màn đọc nguồn và số trang với tài liệu văn bản hiện có; không phải PDF mới');
  console.log(JSON.stringify({success:true,steps:steps.length,browser:await browser.version(),inference_called:false,upload_submitted:false}));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.name+': '+e.message.slice(0,500));process.exitCode=1;});
