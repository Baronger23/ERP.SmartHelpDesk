const fs=require('node:fs/promises'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('C:/Users/ACER/AppData/Local/npm-cache/_npx/31e32ef8478fbf80/node_modules/playwright');
const base='http://localhost:8002',out=path.resolve('docs/evidence/runs/2026-12-12-role-workspaces-003');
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
 async function session(user,viewport={width:1440,height:1000}){actor=user;role=user;const ctx=await browser.newContext({viewport});assert.equal((await ctx.request.post(base+'/api/method/login',{data:{usr:user,pwd:accounts[user].password}})).status(),200);const p=await ctx.newPage();p.on('pageerror',e=>errors.push({actor:user,message:e.message}));return[ctx,p];}
 try{
 let[ctx,p]=await session('demo.ops.manager@example.invalid',{width:390,height:844});
 await p.goto(base+'/tech');await settle(p);await capture(p,'RW07-mobile-tech-fixed','Quản lý xem lịch trên điện thoại sau sửa giới hạn bảng','Toàn trang không tràn ngang; bảng cuộn trong vùng riêng');
 await p.setViewportSize({width:1440,height:1000});await p.goto(base+'/ops?module=M05');await settle(p);await capture(p,'RW04-materials-timezone-fixed','Thủ kho dùng bộ lọc ngày giờ theo múi giờ site','DateTime dựng được, không lỗi JavaScript');
 await p.goto(base+'/desk/shd-home');await settle(p);await capture(p,'RW11-desk-entry','Kiểm tra liên kết Desk được thay bằng ứng dụng','GET Desk chuyển về /tech',{passed:new URL(p.url()).pathname==='/tech'});
 await p.goto(base+'/ops?module=M10');await settle(p);await capture(p,'RW10-manager-permission','Quản lý SHD xem phạm vi mà không có quyền sửa role hệ thống','Có quản trị phạm vi; không có nút chọn vai trò hệ thống',{passed:await p.getByRole('button',{name:'Tài khoản & vai trò',exact:true}).count()===0});
 await ctx.close();
 [ctx,p]=await session('demo.ops.customer.01@example.invalid');await p.goto(base+'/shd_portal');await settle(p);await capture(p,'RW11-portal-legacy-fixed','Khách mở liên kết Portal đã lưu','Đến /customer với dashboard',{passed:new URL(p.url()).pathname==='/customer'});
 await p.locator('#portal-logout').click();await p.waitForURL('**/login*');await capture(p,'RW11-logout','Khách đăng xuất khỏi ứng dụng','Trở về login chung, phiên khách đã kết thúc',{action:'Bấm Đăng xuất và quan sát kết quả'});await ctx.close();
 [ctx,p]=await session('Administrator');await p.goto(base+'/ops?module=M10');await settle(p);await p.getByRole('button',{name:'Tài khoản & vai trò',exact:true}).click();await settle(p);await capture(p,'RW10-role-list','Quản trị hệ thống xem các tài khoản và điểm đến','Có danh sách và vai trò; không thông tin mật');
 await p.getByRole('searchbox',{name:'Tìm tài khoản'}).fill('shd.workspace.qa.1212');await p.getByRole('button',{name:'Tìm kiếm',exact:true}).click();await settle(p);await p.getByRole('button',{name:'Chọn vai trò',exact:true}).click();await settle(p);
 const dialog=p.locator('.modal:visible');await dialog.locator('[data-fieldname="role_1"] input[type=checkbox]').check();await capture(p,'RW10-role-before-save','Cấp vai trò Điều phối cho tài khoản synthetic mới','Form chọn Điều phối; chưa thay dữ liệu cho đến khi lưu',{action:'Mở tài khoản QA mới và chọn Điều phối'});
 await dialog.getByRole('button',{name:'Lưu vai trò',exact:true}).click();await dialog.waitFor({state:'hidden'});await settle(p);await capture(p,'RW10-role-after-save','Đối chiếu vai trò và landing sau lưu','QA có Điều phối và điểm đến /ops',{passed:(await p.locator('.shd-web-table').innerText()).includes('/ops'),action:'Bấm Lưu vai trò; quan sát danh sách mới'});await ctx.close();
 [ctx,p]=await session('demo.accounting@example.invalid');await p.goto(base+'/ops?doctype=Sales+Invoice&name=ACC-SINV-2026-00235');await settle(p);await capture(p,'RW09-invoice-native-form','Kế toán xem nguồn và nút phát hành hóa đơn trong ứng dụng','Có hóa đơn nháp và quyền phát hành native',{passed:await p.getByRole('button',{name:'Phát hành hóa đơn',exact:true}).count()===1});
 await ctx.close();
 [ctx,p]=await session('demo.ops.dispatch.1@example.invalid');await p.goto(base+'/ops?module=M02');await settle(p);await p.getByRole('button',{name:'Tiếp nhận yêu cầu',exact:true}).first().click();await settle(p);await capture(p,'RW08-intake-form','Điều phối mở form tiếp nhận trong ứng dụng','Form native mở được, địa điểm/thiết bị có chọn theo quyền');
 console.log('INTAKE_INPUTS',JSON.stringify(await p.locator('.modal:visible [data-fieldname]').evaluateAll(ns=>ns.map(n=>({key:n.dataset.fieldname,tag:n.querySelector('input,textarea,select')?.tagName})))));
 await ctx.close();
 }finally{await fs.writeFile(path.join(out,'browser.json'),JSON.stringify({steps:steps.length,errors,success:steps.every(s=>s.status==='PASS')&&!errors.length},null,2));await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});