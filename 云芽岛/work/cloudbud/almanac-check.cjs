const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
(async()=>{
  const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
  try{
    const page=await browser.newPage({viewport:{width:1680,height:1050}});
    const failures=[];
    page.on('pageerror',error=>{failures.push(error.message);console.error(error.message)});
    await page.goto(pathToFileURL(path.resolve('../../outputs/云芽岛动态壁纸/星鲸巡游.html')).href);
    await page.waitForFunction(()=>station.air&&station.weather&&station.stories.length>1&&!station.busy,null,{timeout:32000});
    await page.waitForTimeout(240);
    console.log('PASS live',await page.evaluate(()=>[station.source,station.weather.temperature_2m,station.weather.relative_humidity_2m,station.air.us_aqi,station.stories.length]));
    const click=async(index,across,down)=>{
      const point=await page.evaluate(([index,across,down])=>{
        const sign=signs[index];return [sign.col+across*sign.scale,sign.row+down*sign.scale];
      },[index,across,down]);
      await page.mouse.click(...point);
    };
    await page.screenshot({path:'weather-live.png'});
    await page.mouse.move(330,850);await page.mouse.up();
    assert(await page.isVisible('#atlas'));
    await page.locator('#closeAtlas').click();
    await page.evaluate(()=>livelyPropertyListener('dwell',true));
    await page.mouse.move(340,850);
    await page.waitForSelector('#atlas',{timeout:4000});
    await page.evaluate(()=>livelyPropertyListener('dwell',false));
    await page.locator('#closeAtlas').click();
    console.log('PASS dwell and close');
    await click(1,382,39);assert.equal(await page.evaluate(()=>station.index),1);
    await click(1,315,40);assert.equal(await page.evaluate(()=>station.index),0);
    await click(1,442,76);await click(0,68,72);
    assert(await page.evaluate(()=>station.expanded&&station.opened));
    await page.screenshot({path:'weather-open.png'});
    await click(1,260,174);await click(0,130,168);
    assert(await page.evaluate(()=>!station.expanded&&!station.opened));
    const visited=[];
    for(let index=0;index<4;index++){
      await click(0,366,41);visited.push(await page.evaluate(()=>station.season));
      await page.screenshot({path:`season-${visited[index]}.png`});
    }
    assert.equal(new Set(visited).size,4);
    assert(await page.evaluate(()=>station.override===0&&seasonAt(Date.UTC(2026,11,10),{lat:-33,zone:'Australia/Sydney'})===1));
    await page.setViewportSize({width:1920,height:1080});
    await click(0,273,41);
    const choose=async name=>page.getByRole('button',{name,exact:true}).click({timeout:3000});
    await choose('广东');await choose('深圳');
    await page.waitForFunction(()=>station.place?.name==='深圳'&&station.weather&&station.air&&!station.busy,null,{timeout:26000});
    await click(1,62,38);
    assert(await page.evaluate(()=>station.channel==='regional'&&station.regional.loaded&&station.stories.every(item=>['广东','深圳'].includes(item.area)&&(item.title+item.summary).includes(item.area))));
    console.log('PASS regional matches',await page.evaluate(()=>station.stories.map(item=>item.area)));
    await page.evaluate(async()=>{livelyPropertyListener('newsChannel',1);station.nextStory=0;await syncIsland()});
    assert(await page.evaluate(()=>station.channel==='regional'&&!station.rotateChannels));
    await page.evaluate(()=>livelyPropertyListener('newsChannel',0));
    await click(1,124,38);assert(await page.evaluate(()=>station.channel==='national'&&station.stories.length>1));
    await page.reload();await page.waitForFunction(()=>station.place?.name==='深圳'&&!station.busy,null,{timeout:27000});
    assert(await page.evaluate(()=>localStorage.getItem(cityKey)==='广东/深圳'));
    await click(0,275,41);await choose('自动定位 · IP');
    assert(await page.evaluate(()=>!station.city&&!station.regional.items.length&&!localStorage.getItem(cityKey)));
    await page.waitForFunction(()=>station.source==='IP 估算'&&!station.busy,null,{timeout:26000});
    console.log('PASS release-only mouse input, province/city, both channels, reload, automatic location');
    await page.evaluate(()=>livelyPropertyListener('city','上海'));
    await page.waitForFunction(()=>station.place?.name==='上海'&&station.weather&&station.air&&!station.busy,null,{timeout:26000});
    await page.waitForTimeout(200);await page.screenshot({path:'weather-manual.png'});
    console.log('PASS city override, four seasons, southern hemisphere, news pagination, panel interactions');
    await page.context().setOffline(true);
    await page.evaluate(async()=>{
      station.weather.stamp=station.air.stamp=Date.now()-3*60*minute;station.nextWeather=station.nextNews=0;
      await syncIsland();
    });
    assert(await page.evaluate(()=>!station.air&&!station.weather&&station.storyError&&station.stories.length>0));
    await page.evaluate(()=>livelyPropertyListener('online',false));
    assert(await page.evaluate(()=>!signs.length&&localStorage.length===0));
    assert.deepEqual(failures,[]);console.log('PASS stale values removed, cached bulletin marked, offline toggle, 0 page errors');
  }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
