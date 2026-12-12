const fs = require('node:fs/promises');
const path = require('node:path');
const assert = require('node:assert/strict');
const {chromium} = require('C:/Users/ACER/AppData/Local/npm-cache/_npx/31e32ef8478fbf80/node_modules/playwright');
const base = 'http://localhost:8002';
const out = 'C:/Users/ACER/AppData/Local/Temp/output/playwright/shd-portal-pull';
const access = String.raw`\\wsl.localhost\Ubuntu\home\frappe\frappe-bench\sites\shd-test.full-dev.localhost\private\files\full_demo_logins.json`;
const steps = [], errors = [], responses = [];
let actor = 'Guest', role = 'Guest';
async function capture(page, id, purpose, expected, actual = {}) {
  const details = await page.evaluate(() => ({
    title: document.title,
    headings: [...document.querySelectorAll('h1,h2')].filter(n => n.getClientRects().length).map(n => n.textContent.trim()),
    shell: Boolean(document.querySelector('.portal-shell')),
    rows: document.querySelectorAll('#portal-content tbody tr').length,
    overflow: document.documentElement.scrollWidth > innerWidth + 1,
    document_ids: [...document.querySelectorAll('#portal-content a[href*="/"]')].map(a => a.hash).filter(h => /#(request|agreement|equipment|invoice)\//.test(h))
  }));
  const screenshot = 'screenshots/' + id + '.png';
  await page.screenshot({path:path.join(out,screenshot),animations:'disabled',timeout:15000});
  const passed = !(await page.locator('.portal-error:visible').count()) && !details.overflow;
  const entry = {case_id:id,step_id:steps.length+1,timestamp:new Date().toISOString(),actor,role,route:page.url(),purpose,action:'Mở và đọc dữ liệu tổng hợp trên site hiện hành',expected,actual:{...details,...actual},status:passed?'PASS':'FAIL',document_ids:['site:shd-test.full-dev.localhost',...details.document_ids],screenshot};
  steps.push(entry);
  await fs.writeFile(path.join(out,'steps.json'),JSON.stringify(steps,null,2));
  assert.ok(passed, id + ' layout or data error');
  console.log(id + ' PASS');
}
async function ready(page) {
  await page.waitForFunction(() => document.querySelector('#portal-content')?.getAttribute('aria-busy') === 'false');
  await page.locator('#portal-content h1, #portal-content .portal-error').first().waitFor();
}
async function view(page, name) {
  await page.locator('[data-view="'+name+'"]').click();
  await page.waitForTimeout(250);
  await ready(page);
}
async function detail(page, type, id, purpose) {
  const link=page.locator('#portal-content a[href^="#'+type+'/"]').first();
  if (!(await link.count())) throw new Error('Missing '+type+' sample');
  const doc=await link.getAttribute('href');
  await link.click(); await page.waitForTimeout(200); await ready(page);
  await capture(page,id,purpose,'Hiển thị chi tiết hồ sơ được cấp quyền, không có thông báo lỗi',{selected_id:doc});
}
(async()=>{
  await fs.mkdir(path.join(out,'screenshots'),{recursive:true});
  const accounts=JSON.parse(await fs.readFile(access,'utf8')).accounts;
  const browser=await chromium.launch({channel:'msedge',headless:true});
  const started_at=new Date().toISOString();
  try {
    const context=await browser.newContext({viewport:{width:1440,height:1000}});
    const page=await context.newPage();
    page.on('pageerror', e=>errors.push(e.message));
    page.on('response', r=>{if(r.url().includes('/api/method/smart_helpdesk.')) responses.push({method:r.url().split('/api/method/')[1],status:r.status()});});
    await page.goto(base+'/customer');
    await capture(page,'02-customer-entry','Kiểm tra lối vào mới cho khách hàng','Trang giới thiệu và đăng nhập khách hàng tải được');
    actor='demo.customer.a@example.invalid'; role='AIS Customer Portal';
    assert.equal((await context.request.post(base+'/api/method/login',{data:{usr:actor,pwd:accounts[actor].password}})).status(),200);
    await page.goto(base+'/shd_portal'); await ready(page);
    assert.equal(await page.locator('.portal-shell').count(),1);
    await capture(page,'03-customer-a-dashboard','Đối chiếu Portal mới với ảnh trước pull của cùng khách hàng','Hiển thị sidebar, tổng quan và dữ liệu khách A bằng bố cục mới');
    await view(page,'requests');
    await capture(page,'04-customer-a-requests','Khách theo dõi danh sách yêu cầu của mình','Danh sách yêu cầu tải được và chỉ có hồ sơ theo quyền');
    await detail(page,'request','05-customer-a-request-detail','Khách xem tiến độ chi tiết yêu cầu có sẵn');
    await context.close();

    actor='demo.ops.customer.01@example.invalid'; role='AIS Customer Portal';
    const ops=await browser.newContext({viewport:{width:1440,height:1000}});
    assert.equal((await ops.request.post(base+'/api/method/login',{data:{usr:actor,pwd:accounts[actor].password}})).status(),200);
    const p=await ops.newPage();
    p.on('pageerror',e=>errors.push(e.message));
    p.on('response',r=>{if(r.url().includes('/api/method/smart_helpdesk.'))responses.push({method:r.url().split('/api/method/')[1],status:r.status()});});
    await p.goto(base+'/shd_portal'); await ready(p);
    await capture(p,'06-ops-dashboard','Xem tổng quan với bộ dữ liệu lớn GlowUP','Số liệu tổng hợp hiển thị trên dashboard mới');
    for (const [name,type,title] of [['agreements','agreement','hợp đồng'],['equipment','equipment','thiết bị'],['invoices','invoice','hóa đơn']]) {
      await view(p,name);
      await capture(p,'07-'+name+'-list','Khách xem danh sách '+title,'Có dữ liệu tổng hợp và bảng không vỡ bố cục');
      await detail(p,type,'08-'+type+'-detail','Khách đọc chi tiết '+title+' đã có');
    }
    await p.setViewportSize({width:390,height:844});
    await p.goto(base+'/shd_portal#dashboard'); await ready(p);
    await capture(p,'09-mobile-dashboard','Kiểm tra khách xem tổng quan trên điện thoại','Bố cục vừa màn hình 390 px, menu có thể mở');
    await p.locator('#nav-toggle').click();
    assert.equal(await p.locator('#nav-toggle').getAttribute('aria-expanded'),'true');
    await capture(p,'10-mobile-menu','Khách mở điều hướng trên điện thoại','Các mục Portal hiển thị và menu mở');
    await view(p,'invoices');
    await capture(p,'11-mobile-invoices','Khách đọc hóa đơn trên điện thoại','Bảng nằm trong vùng cuộn và trang không tràn ngang');
    await ops.close();

    actor='demo.manager@example.invalid'; role='AIS Service Manager';
    const staff=await browser.newContext({viewport:{width:1440,height:1000}});
    assert.equal((await staff.request.post(base+'/api/method/login',{data:{usr:actor,pwd:accounts[actor].password}})).status(),200);
    const desk=await staff.newPage(); desk.on('pageerror',e=>errors.push(e.message));
    await desk.goto(base+'/desk/shd-home');
    await desk.waitForFunction(()=>Boolean(document.querySelector('.shd-home,.shd-desk-home,.shd-desk')) || document.body.innerText.includes('Toàn cảnh dịch vụ'));
    await desk.waitForTimeout(1000);
    await capture(desk,'12-manager-home','Kiểm tra Home Desk local sau khi ghép Portal','Home tùy chỉnh vẫn tải được cho quản lý',{desk_route:await desk.evaluate(()=>window.frappe?.get_route?.())});
    await staff.close();
    assert.equal(errors.length,0,'Browser pageerror');
    assert.equal(responses.filter(r=>r.status>=400).length,0,'Portal API failure');
    await fs.writeFile(path.join(out,'browser.json'),JSON.stringify({started_at,finished_at:new Date().toISOString(),browser:await browser.version(),steps:steps.length,errors,responses,status:'PASS'},null,2));
    console.log('Browser verification completed '+steps.length+' steps');
  } finally { await browser.close(); }
})().catch(async e=>{await fs.writeFile(path.join(out,'failure.json'),JSON.stringify({name:e.name,message:e.message},null,2));console.error(e.name+': '+e.message);process.exitCode=1;});
