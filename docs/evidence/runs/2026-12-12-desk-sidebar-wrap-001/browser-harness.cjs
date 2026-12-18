const fs=require('node:fs/promises');
const path=require('node:path');
const repo='E:/DUT.K1N4/HTTT/Project_SmartHelpDesk_Mainternance';
const {chromium}=require(repo+'/node_modules/playwright');
const run=repo+'/docs/evidence/runs/2026-12-12-desk-sidebar-wrap-001';
const output='C:/Users/ACER/AppData/Local/Temp/output/playwright/shd-sidebar-wrap';
const actor='demo.manager@example.invalid';
const read=()=>{
 const box=e=>{const r=e.getBoundingClientRect();return {top:r.top,bottom:r.bottom,left:r.left,right:r.right,width:r.width,height:r.height}};
 const rows=[...document.querySelectorAll('.body-sidebar .standard-sidebar-item')].filter(n=>/^M\d{2}/.test(n.innerText.trim())).map(n=>{
  const a=n.querySelector('.item-anchor'),l=n.querySelector('.sidebar-item-label');const row=box(n),anchor=box(a),label=box(l);
  return {text:n.innerText.trim(),row,anchor,label,contained:label.top>=anchor.top-1&&label.bottom<=anchor.bottom+1&&label.right<=anchor.right+1&&anchor.top>=row.top-1&&anchor.bottom<=row.bottom+1};
 });
 return {url:location.href,actor:frappe.session.user,viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio},fontStatus:document.fonts.status,styles:[...document.styleSheets].map(s=>s.href).filter(h=>h&&h.includes('/smart_helpdesk/css/desk.css')),rows,allContained:rows.length===10&&rows.every(r=>r.contained),overlaps:rows.slice(1).filter((r,i)=>r.label.top<rows[i].label.bottom-1).map(r=>r.text),wholePageOverflow:document.documentElement.scrollWidth>innerWidth+1};
};
(async()=>{
 await fs.mkdir(output,{recursive:true});await fs.mkdir(run+'/screenshots',{recursive:true});
 const startedAt=new Date().toISOString(),steps=[];
 const credentials=JSON.parse(await fs.readFile('//wsl.localhost/Ubuntu/home/frappe/frappe-bench/sites/shd-test.full-dev.localhost/private/files/full_demo_logins.json','utf8')).accounts;
 const browser=await chromium.launch({channel:'msedge',headless:true});
 const context=await browser.newContext({viewport:{width:1440,height:1000},locale:'vi-VN'});
 const auth=await context.request.post('http://localhost:8002/api/method/login',{data:{usr:actor,pwd:credentials[actor].password}});
 if(!auth.ok())throw Error('Synthetic login failed: '+auth.status());
 const page=await context.newPage();let errors=[];page.on('pageerror',e=>errors.push(e.message.slice(0,250)));
 async function capture(id,purpose){
  await page.locator('.body-sidebar .standard-sidebar-item .sidebar-item-label').filter({hasText:'M01'}).waitFor({timeout:20000});
  await page.waitForTimeout(700);
  const state=await page.evaluate(read);
  await fs.writeFile(path.join(output,id+'.aria.txt'),await page.locator('.body-sidebar-container').ariaSnapshot());
  const image=path.join(output,id+'.png');await page.screenshot({path:image,animations:'disabled',timeout:12000});
  await fs.copyFile(image,run+'/screenshots/'+id+'.png');
  const step={case_id:id,step_id:steps.length+1,timestamp:new Date().toISOString(),actor,role:'AIS Service Manager',route:page.url(),purpose,action:'Mở trang Desk, đo vị trí từng nhãn và chụp browser thật bằng Playwright sau khi Chrome DevTools bị treo',expected:'Mười nhãn module nằm trong khung liên kết/hàng, không chồng nhau; CSS desk-3 tải',actual:{...state,errors:[...errors]},status:state.allContained&&!state.overlaps.length&&state.styles.some(h=>h.includes('desk-3.css'))&&!errors.length?'PASS':'FAIL',document_ids:['site:shd-test.full-dev.localhost'],screenshot:'screenshots/'+id+'.png'};
  steps.push(step);await fs.writeFile(run+'/steps.json',JSON.stringify(steps,null,2));
  console.log(JSON.stringify({id,status:step.status,rows:state.rows.length,uncontained:state.rows.filter(r=>!r.contained).map(r=>r.text),fontStatus:state.fontStatus,errors}));
 }
 try{
  await page.goto('http://localhost:8002/desk/shd-customers',{waitUntil:'domcontentloaded'});await capture('S02-m01-desktop','Đọc M01 và các nhãn module dài ở sidebar desktop1440px');
  errors=[];await page.goto('http://localhost:8002/desk/shd-dispatch',{waitUntil:'domcontentloaded'});await page.getByRole('link',{name:'M02 · Tiếp nhận & SLA',exact:true}).hover();await capture('S03-m03-hover-m02','M03 đang chọn và trỏ chuột M02 như ảnh người dùng, nhãn M01/M03 không đè chữ');
  errors=[];await page.setViewportSize({width:1024,height:768});await capture('S04-narrow-desktop','Đọc sidebar desktop hẹp1024px, hàng tự tăng theo nhãn dài');
  const scaled=await browser.newContext({viewport:{width:1280,height:800},deviceScaleFactor:1.25,storageState:await context.storageState(),locale:'vi-VN'});
  const scaledPage=await scaled.newPage();await scaledPage.goto('http://localhost:8002/desk/shd-customers',{waitUntil:'domcontentloaded'});await scaledPage.locator('.sidebar-item-label').filter({hasText:'M01'}).waitFor();await scaledPage.waitForTimeout(700);
  const scaledState=await scaledPage.evaluate(read);await scaledPage.screenshot({path:output+'/S05-scale125.png',animations:'disabled',timeout:12000});await fs.copyFile(output+'/S05-scale125.png',run+'/screenshots/S05-scale125.png');
  steps.push({case_id:'S05-scale125',step_id:steps.length+1,timestamp:new Date().toISOString(),actor,role:'AIS Service Manager',route:scaledPage.url(),purpose:'Đối chiếu ở mật độ hiển thị125%, cùng hình học sidebar264 CSSpx',action:'Emulate deviceScaleFactor1.25 trên Edge headless; không mô phỏng browser zoom',expected:'Nhãn M01/M03 và mười module nằm gọn trong hàng',actual:scaledState,status:scaledState.allContained&&!scaledState.overlaps.length?'PASS':'FAIL',document_ids:['site:shd-test.full-dev.localhost'],screenshot:'screenshots/S05-scale125.png'});
  await fs.writeFile(run+'/steps.json',JSON.stringify(steps,null,2));
  const result={started_at:startedAt,finished_at:new Date().toISOString(),browser:await browser.version(),engine:'Playwright / Microsoft Edge headless',steps:steps.length,success:steps.every(s=>s.status==='PASS')};
  await fs.writeFile(run+'/browser.json',JSON.stringify(result,null,2));console.log(JSON.stringify(result));
  process.exitCode=result.success?0:1;
 }finally{await browser.close();}
})().catch(e=>{console.error(e.name+': '+e.message.slice(0,500));process.exitCode=1;});
