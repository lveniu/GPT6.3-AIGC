const {chromium}=require('playwright-core');
const path=require('path');
const fs=require('fs');
const assert=require('assert/strict');
const {pathToFileURL}=require('url');
const url=pathToFileURL(path.resolve('../../outputs/云芽岛/云芽岛.html')).href;
(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
 try{
 const page=await browser.newPage({viewport:{width:1440,height:900},acceptDownloads:true});
 const failures=[];page.on('pageerror',error=>failures.push(error.message));page.on('request',req=>{if(req.url().startsWith('http'))failures.push(req.url())});
 const old={day:6,time:540,stock:8,bridge:true,plots:[0,1,2,1,0],affection:13,harvest:18,flowers:3,weather:0};
 await page.goto(url);await page.waitForSelector('#action1');await page.waitForTimeout(450);
 assert.equal(await page.textContent('#hour'),'星鲸夜');await page.screenshot({path:'arrival.png'});
 const summon=async()=>{const target=await page.evaluate(()=>[(boat.col+boat.span*.32)*innerWidth/width,(boat.row+boat.span*.24)*innerHeight/height]);await page.mouse.click(...target);await page.mouse.move(1,1);assert(await page.evaluate(()=>clock-wishStart<.6))};
 await summon();await page.waitForTimeout(2800);await page.screenshot({path:'wish.png'});
 const capture=page.waitForEvent('download');await page.click('#photo');const file=await capture;await file.saveAs('moment.png');
 assert(fs.statSync('moment.png').size>30000);await page.waitForTimeout(2700);await page.mouse.move(2,2);await page.click('#festival');await page.mouse.move(1,1);await page.waitForTimeout(130);await page.screenshot({path:'return.png'});
 assert.equal(await page.getAttribute('#festival','aria-pressed'),'false');await page.reload();await page.waitForSelector('#action4');assert.equal(await page.getAttribute('#festival','aria-pressed'),'false');
 await page.addInitScript(data=>localStorage.setItem('cloud-bud-isle-1',JSON.stringify(data)),old);await page.reload();await page.waitForSelector('#action4');await page.click('#action3');await page.click('#festival');await page.click('#festival');
 const restored=await page.evaluate(()=>JSON.parse(localStorage.getItem('cloud-bud-isle-1')));
 for(const key of ['plots','bridge','flowers','day','stock','harvest','weather'])assert.deepEqual(restored[key],old[key]);assert.equal(restored.affection,14);
 await page.setViewportSize({width:390,height:844});await page.waitForTimeout(450);await summon();await page.waitForTimeout(2700);await page.screenshot({path:'mobile-stars.png'});
 assert.deepEqual(failures,[]);console.log('PASS desktop & mobile whale wish, screenshot, saved switch, existing farm state, pet, no external requests or page errors');
 }finally{await browser.close()}
})();
