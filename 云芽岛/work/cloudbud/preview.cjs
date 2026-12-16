const {chromium}=require('playwright-core');
const path=require('path');
const {pathToFileURL}=require('url');
const url=pathToFileURL(path.resolve('../../outputs/云芽岛/云芽岛.html')).href;
(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
 try{
 const page=await browser.newPage({viewport:{width:1440,height:900}});
 page.on('pageerror',error=>console.error(error));await page.goto(url);await page.waitForSelector('#action1',{timeout:4000});await page.waitForTimeout(400);await page.screenshot({path:'wide.png'});
 await page.setViewportSize({width:390,height:844});await page.waitForTimeout(150);await page.screenshot({path:'phone.png'});
 await page.setViewportSize({width:1280,height:720});await page.click('#time');await page.click('#time');await page.waitForTimeout(150);await page.screenshot({path:'night.png'});
 }finally{await browser.close()}
})();
