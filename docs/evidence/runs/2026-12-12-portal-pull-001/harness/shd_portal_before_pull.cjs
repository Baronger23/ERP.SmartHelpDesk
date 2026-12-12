const fs=require('node:fs/promises');
const {chromium}=require('C:/Users/ACER/AppData/Local/npm-cache/_npx/31e32ef8478fbf80/node_modules/playwright');
const access=String.raw`\\wsl.localhost\Ubuntu\home\frappe\frappe-bench\sites\shd-test.full-dev.localhost\private\files\full_demo_logins.json`;
const out='C:/Users/ACER/AppData/Local/Temp/output/playwright/shd-portal-pull/';
(async()=>{
 await fs.mkdir(out,{recursive:true});const accounts=JSON.parse(await fs.readFile(access,'utf8')).accounts;
 const actor='demo.customer.a@example.invalid';const browser=await chromium.launch({channel:'msedge',headless:true});
 try{
  const context=await browser.newContext({viewport:{width:1440,height:1000}});await context.request.post('http://localhost:8002/api/method/login',{data:{usr:actor,pwd:accounts[actor].password}});
  const page=await context.newPage();await page.goto('http://localhost:8002/shd_portal');await page.locator('#requests').waitFor();await page.waitForTimeout(700);
  await page.screenshot({path:out+'01-portal-before.png',animations:'disabled',timeout:10000});
  await fs.writeFile(out+'before.json',JSON.stringify({actor,url:page.url(),at:new Date().toISOString(),oldLayout:await page.locator('main.shd-app').count()>0,newShell:await page.locator('.portal-shell').count()>0,title:await page.title()},null,2));console.log('Old portal baseline captured');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.name+': '+e.message);process.exitCode=1;});