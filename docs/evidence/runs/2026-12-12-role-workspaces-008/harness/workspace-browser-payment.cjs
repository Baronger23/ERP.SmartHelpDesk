const fs=require('node:fs/promises'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('C:/Users/ACER/AppData/Local/npm-cache/_npx/31e32ef8478fbf80/node_modules/playwright');
const base='http://localhost:8002',out=path.resolve('docs/evidence/runs/2026-12-12-role-workspaces-008');
const access=String.raw`\\wsl.localhost\Ubuntu\home\frappe\frappe-bench\sites\shd-test.full-dev.localhost\private\files\full_demo_logins.json`;
const steps=[],errors=[],responses=[];let actor='Guest',role='Guest';
async function capture(page,id,purpose,expected,extra={}){
 const actual=await page.evaluate(()=>({headings:[...document.querySelectorAll('h1,h2,h3')].filter(n=>n.getClientRects().length).map(n=>n.textContent.trim()).slice(0,20),overflow:document.documentElement.scrollWidth>innerWidth+1,desk_links:[...document.querySelectorAll('a[href^="/desk"]')].map(n=>n.href),error:document.querySelector('.shd-web-error,.portal-error')?.textContent||'',ids:[...document.querySelectorAll('[data-name],[data-work],[data-request]')].slice(0,15).map(n=>n.dataset.name||n.dataset.work||n.dataset.request)}));
 const screenshot='screenshots/'+id+'.png';await page.screenshot({path:path.join(out,screenshot),animations:'disabled',fullPage:false});
 const ok=!actual.overflow&&!actual.error&&!actual.desk_links.length&&extra.passed!==false;
 steps.push({case_id:id,step_id:steps.length+1,timestamp:new Date().toISOString(),actor,role,route:page.url(),purpose,action:extra.action||'Mở và đọc giao diện với dữ liệu tổng hợp',expected,actual:{...actual,...extra},status:ok?'PASS':'FAIL',document_ids:['site:shd-test.full-dev.localhost',...actual.ids],screenshot});
 await fs.writeFile(path.join(out,'steps.json'),JSON.stringify(steps,null,2));console.log(id,ok?'PASS':'FAIL');
}
async function settle(page){await page.waitForTimeout(1500);}
(async()=>{
 await fs.mkdir(path.join(out,'screenshots'),{recursive:true});const accounts=JSON.parse(await fs.readFile(access,'utf8')).accounts;const browser=await chromium.launch({channel:'msedge',headless:true});
 const ctx=await browser.newContext({viewport:{width:1440,height:1000}});actor='demo.ops.accounting@example.invalid';role='AIS Billing Accountant';
 try{assert.equal((await ctx.request.post(base+'/api/method/login',{data:{usr:actor,pwd:accounts[actor].password}})).status(),200);
 const p=await ctx.newPage();p.on('pageerror',e=>errors.push({actor,message:e.message}));
 await p.goto(base+'/ops?doctype=Sales+Invoice&name=ACC-SINV-2026-00210');await settle(p);await capture(p,'RW09-submitted-invoice','Kế toán xem công nợ native trước khi ghi nhận thu tiền','Hóa đơn đã phát hành, có outstanding và nút thu tiền');
 await p.getByRole('button',{name:'Ghi nhận thu tiền',exact:true}).click();await settle(p);await capture(p,'RW09-payment-form','Kế toán mở form thu tiền ngay trong ứng dụng','Có số tiền, Cash/Bank theo công ty, ngày/tham chiếu giao dịch; chưa ghi sổ',{action:'Bấm Ghi nhận thu tiền; chỉ kiểm form, không submit ca lịch sử'});
 await p.locator('.modal:visible .btn-modal-close').click();
 }finally{await fs.writeFile(path.join(out,'browser.json'),JSON.stringify({steps:steps.length,errors,success:steps.every(s=>s.status==='PASS')&&!errors.length},null,2));await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});