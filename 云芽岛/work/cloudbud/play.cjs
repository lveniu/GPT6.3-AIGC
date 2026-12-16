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
 const state=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('cloud-bud-isle-1')));
 await page.goto(url);await page.waitForSelector('#action1',{timeout:4000});
 const click=async id=>{await page.click('#'+id,{timeout:2000})};
 await click('guide');assert(await page.locator('#book').isVisible());await page.keyboard.press('Escape');
 await click('action4');assert.match(await page.textContent('#notice'),/还差/);
 await click('action2');assert.equal((await state()).stock,2);
 await click('action0');assert.deepEqual((await state()).plots,[1,1,1,1,1]);
 await click('action1');assert((await state()).plots.every(value=>value>2));
 await click('action3');assert.equal((await state()).affection,1);
 await click('sound');assert.equal(await page.getAttribute('#sound','aria-label'),'关闭声音');
 await click('sound');await click('weather');assert.equal((await state()).weather,1);
 await click('weather');assert.equal((await state()).weather,2);await click('weather');await click('time');await click('time');assert((await state()).time>=1260);
 await page.waitForTimeout(300);await page.screenshot({path:'evening.png'});
 await click('time');assert.equal((await state()).day,2);
 await page.reload();await page.waitForSelector('#action4');assert.equal(await page.textContent('#count'),'2');
 console.log('PASS actions, weather, day cycle, music toggle, reload during growth');
 await page.waitForFunction(()=>document.querySelector('#action2').classList.contains('ready'),null,{timeout:16000});
 await click('action2');assert.equal((await state()).stock,7);await click('action4');assert((await state()).bridge);assert.equal((await state()).stock,2);await page.waitForTimeout(4400);
 await page.screenshot({path:'expanded.png'});
 const photoEvent=page.waitForEvent('download',{timeout:4000});await click('photo');const photo=await photoEvent;assert(photo.suggestedFilename().endsWith('.png'));assert(fs.statSync(await photo.path()).size>5000);
 await page.reload();await page.waitForSelector('#action4');assert.match(await page.textContent('#action4'),/栽花/);
 await click('weather');await click('action0');assert((await state()).plots.every(value=>value>2));
 await page.setViewportSize({width:375,height:812});await page.waitForTimeout(150);await page.screenshot({path:'phone-expanded.png'});
 await page.waitForFunction(()=>document.querySelector('#action2').classList.contains('ready'),null,{timeout:16000});await click('action2');await click('action4');assert.equal((await state()).flowers,1);assert.equal((await state()).stock,4);
 assert.deepEqual(failures,[]);console.log('PASS 12s maturation, 2 harvests, bridge, flowers, rain irrigation, phone layout, photo, local-only, 0 page errors');
 }finally{await browser.close()}
})();
