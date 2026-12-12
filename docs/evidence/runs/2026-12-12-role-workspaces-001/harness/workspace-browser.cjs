const fs=require('node:fs/promises'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('C:/Users/ACER/AppData/Local/npm-cache/_npx/31e32ef8478fbf80/node_modules/playwright');
const base='http://localhost:8002',out=path.resolve('docs/evidence/runs/2026-12-12-role-workspaces-001');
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
 await fs.mkdir(path.join(out,'screenshots'),{recursive:true});const accounts=JSON.parse(await fs.readFile(access,'utf8')).accounts;
 const browser=await chromium.launch({channel:'msedge',headless:true});
 const context=async(user)=>{actor=user;role=user;const ctx=await browser.newContext({viewport:{width:1440,height:1000}});if(user!=='Guest'){assert.equal((await ctx.request.post(base+'/api/method/login',{data:{usr:user,pwd:accounts[user].password}})).status(),200);}const p=await ctx.newPage();p.on('pageerror',e=>errors.push({actor:user,message:e.message}));p.on('response',r=>{if(r.url().includes('/api/method')&&r.status()>=400)responses.push({actor:user,url:r.url().split('?')[0],status:r.status()});});return [ctx,p];};
 try{
 let [ctx,p]=await context('Guest');
 await p.goto(base+'/login');await settle(p);await capture(p,'RW01-login','Kiểm tra một điểm đăng nhập chung cho ba nhóm người dùng','Hiển thị form đăng nhập native và mô tả ba khu vực');
 actor='demo.ops.manager@example.invalid';role='AIS Service Manager';
 await p.locator('#login_email').fill(actor);await p.locator('#login_password').fill(accounts[actor].password);
 await p.locator('.form-login .btn-login').click();await p.waitForURL('**/tech');await settle(p);
 await capture(p,'RW02-manager-login','Quản lý đăng nhập và được điều hướng tự động','Đến /tech với màn công việc, không ghé Desk',{passed:new URL(p.url()).pathname==='/tech',action:'Nhập tài khoản demo quản lý và đăng nhập; không chụp ô mật khẩu'});
 for(const view of ['assistant','knowledge']){await p.goto(base+'/tech?view='+view);await settle(p);await capture(p,'RW03-tech-'+view,'Quản lý mở '+(view==='assistant'?'trợ lý':'tri thức')+' trong không gian kỹ thuật','Màn hình tải được và giữ điều hướng /tech');}
 for(let n=1;n<=10;n++){const id='M'+String(n).padStart(2,'0');await p.goto(base+'/ops?module='+id);await settle(p);await capture(p,'RW04-'+id,'Quản lý mở module '+id+' để xử lý nghiệp vụ theo quyền','Module hiển thị trong ứng dụng, không có liên kết Desk');}
 await p.goto(base+'/ops?doctype=SHD%20Request');await settle(p);await capture(p,'RW05-source-list','Đọc danh sách hồ sơ nguồn trong ứng dụng','Có danh sách có phân trang và liên kết nội bộ');
 const source=p.locator('.shd-web-table a').first();const href=await source.getAttribute('href');await source.click();await settle(p);await capture(p,'RW06-source-detail','Mở hồ sơ nguồn không cần Desk','Hiển thị chi tiết nguồn cùng thao tác nghiệp vụ',{source_href:href});
 for(const route of ['/tech','/ops','/ops?module=M02','/ops?module=M05']){await p.setViewportSize({width:390,height:844});await p.goto(base+route);await settle(p);await capture(p,'RW07-mobile-'+steps.length,'Kiểm tra thao tác trên điện thoại','Không tràn ngang, có nút Menu');}
 await p.locator('#workspace-toggle').click();await capture(p,'RW08-mobile-menu','Mở điều hướng trên điện thoại','Menu hiển thị các module theo quyền');
 await ctx.close();
 for(const [user,defaultRoute] of [['demo.tech@example.invalid','/tech'],['demo.ops.dispatch.1@example.invalid','/ops'],['demo.ops.keeper@example.invalid','/ops'],['demo.ops.purchase@example.invalid','/ops'],['demo.ops.accounting@example.invalid','/ops'],['demo.ops.customer.01@example.invalid','/customer']]){
  [ctx,p]=await context(user);await p.goto(base+'/app-entry');await settle(p);await capture(p,'RW09-'+user.split('@')[0],'Kiểm tra điểm đến theo vai trò '+user.split('@')[0],'Đến '+defaultRoute+' với menu theo quyền',{passed:new URL(p.url()).pathname===defaultRoute});
  if(defaultRoute==='/customer'){const response=await p.goto(base+'/ops');await settle(p);await capture(p,'RW10-customer-denied-ops','Khách không được vào khu vực vận hành','Server từ chối 403',{passed:response.status()===403,http_status:response.status()});await p.goto(base+'/shd_portal');await settle(p);await capture(p,'RW11-legacy-customer','Giữ tương thích đường dẫn Portal cũ','Chuyển sang /customer',{passed:new URL(p.url()).pathname==='/customer'});}
  if(user.includes('dispatch')){const response=await p.goto(base+'/ops?module=M07');await settle(p);await capture(p,'RW12-dispatch-denied-finance','Điều phối thử mở tài chính bằng URL trực tiếp','Server từ chối 403',{passed:response.status()===403,http_status:response.status()});}
  await ctx.close();
 }
 }finally{await fs.writeFile(path.join(out,'browser.json'),JSON.stringify({steps:steps.length,errors,responses,success:steps.every(s=>s.status==='PASS')&&!errors.length},null,2));await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});
