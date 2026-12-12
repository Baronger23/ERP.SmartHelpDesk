const fs=require('node:fs/promises'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('C:/Users/ACER/AppData/Local/npm-cache/_npx/31e32ef8478fbf80/node_modules/playwright');
const base='http://localhost:8002',out=path.resolve('docs/evidence/runs/2026-12-12-role-workspaces-007');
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
 const ctx=await browser.newContext({viewport:{width:1440,height:1000}});actor='demo.ops.dispatch.1@example.invalid';role='AIS Dispatcher';
 try{
 assert.equal((await ctx.request.post(base+'/api/method/login',{data:{usr:actor,pwd:accounts[actor].password}})).status(),200);
 const p=await ctx.newPage();p.on('pageerror',e=>errors.push({actor,message:e.message}));await p.goto(base+'/ops?module=M02');await settle(p);
 await p.locator('.m02-intake').click();await settle(p);await capture(p,'RW08-intake-form','Điều phối mở form tiếp nhận trong ứng dụng','Form native mở được; địa điểm/thiết bị chọn theo quyền');
 const dialog=p.locator('.modal:visible');await dialog.locator('[data-fieldname="subject"] textarea').fill('[QA WORKSPACE 1212] Kiểm tra đường tiếp nhận qua ứng dụng mới');
 const site=dialog.locator('[data-fieldname="site"] input.input-with-feedback');await site.fill('An Phúc');await p.waitForTimeout(700);
 console.log('SITE_CHOICES',await p.locator('.awesomplete ul:visible').innerText());
 await site.press('ArrowDown');await site.press('Enter');await p.waitForTimeout(700);
 console.log('FORM_VALUES',JSON.stringify(await dialog.locator('input.input-with-feedback,textarea,select').evaluateAll(ns=>ns.map(n=>({name:n.dataset.fieldname||n.name,value:n.value})))));
 assert.ok((await dialog.innerText()).includes('Khách hàng Bao bì An Phúc'));await capture(p,'RW08-intake-before-submit','Xem lại yêu cầu và địa điểm trước khi lưu','Nội dung và phạm vi đúng khách synthetic; giờ lấy theo site',{action:'Nhập nội dung QA mới, chọn địa điểm An Phúc'});
 await dialog.getByRole('button',{name:'Lưu yêu cầu',exact:true}).click();await dialog.waitFor({state:'hidden',timeout:20000});await settle(p);await capture(p,'RW08-intake-after-submit','Đối chiếu kết quả tiếp nhận trên ứng dụng','Yêu cầu mới hiển thị cùng mã hồ sơ, không mở Desk',{action:'Bấm Lưu yêu cầu và đọc hồ sơ vừa tạo',passed:(await p.locator('.m02-detail').innerText()).includes('QA WORKSPACE 1212')});
 await p.locator('[data-logout]').click();await p.waitForURL('**/login*');await capture(p,'RW11-staff-logout','Điều phối kết thúc phiên làm việc','Trở lại login chung');
 }catch(error){const page=ctx.pages()[0];if(page)await capture(page,'RW08-failure','Lưu trạng thái lỗi thực tế','Ghi nhận lỗi để xử lý',{passed:false,message:error.message});throw error;}finally{await fs.writeFile(path.join(out,'browser.json'),JSON.stringify({steps:steps.length,errors,success:steps.every(s=>s.status==='PASS')&&!errors.length},null,2));await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});