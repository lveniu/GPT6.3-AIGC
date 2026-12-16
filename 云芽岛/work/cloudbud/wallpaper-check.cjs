const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const dest=path.resolve('../../outputs/云芽岛动态壁纸');
const file=path.join(dest,'星鲸巡游.html');
(async()=>{
  const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
  try{
    const page=await browser.newPage({viewport:{width:1680,height:1050}});
    const issues=[];
    page.on('pageerror',error=>{console.error(error.message);issues.push(error.message)});
    const requests=[];
    page.on('request',request=>{if(request.url().startsWith('http'))requests.push(new URL(request.url()).hostname)});
    await page.goto(pathToFileURL(file).href);
    await page.evaluate(()=>livelyPropertyListener('online',false));
    await page.waitForFunction(()=>typeof clock==='number'&&clock>.55,null,{timeout:4500});
    assert.equal(await page.locator('canvas').count(),2);
    assert.equal(await page.evaluate(()=>localStorage.length),0);
    const stop=await page.evaluate(()=>{livelyWallpaperPlaybackChanged('{"IsPaused":true}');return clock});
    await page.waitForTimeout(350);assert.equal(await page.evaluate(()=>clock),stop);
    await page.evaluate(()=>livelyWallpaperPlaybackChanged({IsPaused:false}));
    await page.waitForFunction(previous=>clock>previous+.32,stop,{timeout:3000});
    await page.evaluate(()=>{livelyWallpaperPlaybackChanged({IsPaused:true});clock=4.6;advance(.05);paint()});
    assert.deepEqual(requests,[]);
    await page.evaluate(()=>{
      livelyPropertyListener('online',true);
      station.place={name:'云芽岛',zone:'Asia/Shanghai',lat:30,lon:120};station.source='示例';
      station.weather={temperature_2m:12,relative_humidity_2m:68,weather_code:2,stamp:Date.UTC(2026,11,16,1,30)};
      station.air={us_aqi:32,pm2_5:6,stamp:Date.UTC(2026,11,16,1)};
      station.national.items=[{title:'星鲸巡游今晚出发，灯塔点亮云海',summary:'岛屿示例简讯，联网后显示中新网报道。',stamp:Date.UTC(2026,11,16,1,15)}];
      livelyPropertyListener('season',4);
    });
    for(const [width,height] of [[1680,1050],[1920,1080]]){
      await page.setViewportSize({width,height});
      await page.evaluate(()=>sizeScene());
      assert(await page.evaluate(()=>boat.col>0&&boat.col+boat.span<width&&boat.row>0&&left>0&&topEdge+280<height&&clock-wishStart<9));
      await page.screenshot({path:path.join(dest,`星鲸巡游-${width}x${height}.png`)});
      console.log('PASS',width,height,'whale, island, meteors');
    }
    await page.evaluate(()=>{livelyPropertyListener('rate',0);livelyPropertyListener('dim',35);livelyPropertyListener('showers',false);livelyPropertyListener('village',true)});
    assert(await page.evaluate(()=>state.bridge&&rate===15&&dim===35&&wishStart<0));
    await page.evaluate(()=>{livelyPropertyListener('village',false);livelyPropertyListener('dim',8);livelyPropertyListener('showers',true);nextShower=clock});
    fs.mkdirSync('wall-frames',{recursive:true});
    for(let number=0;number<48;number++){
      const encoded=await page.evaluate(()=>{
        advance(.1);paint();const frame=document.createElement('canvas');frame.width=480;frame.height=270;
        const brush=frame.getContext('2d');brush.imageSmoothingQuality='high';brush.drawImage(canvas,0,0,480,270);brush.drawImage(overlay,0,0,480,270);
        return frame.toDataURL().split(',')[1];
      });
      fs.writeFileSync(`wall-frames/${String(number).padStart(3,'0')}.png`,Buffer.from(encoded,'base64'));
    }
    assert(await page.evaluate(()=>hero.col!==201&&cat.row!==180&&clock-wishStart<6));
    await page.evaluate(()=>{livelyPropertyListener('online',false);livelyWallpaperPlaybackChanged({IsPaused:false})});
    const touch=async area=>{
      const target=await page.evaluate(area=>{
        const positions={whale:[boat.col+boat.span*.33,boat.row+boat.span*.21],cat:[left+cat.col,topEdge+cat.row-6],mill:[left+277,topEdge+90],farm:[left+243,topEdge+174]};
        const [col,row]=positions[area];return [col*innerWidth/width,row*innerHeight/height];
      },area);
      await page.mouse.click(...target);
    };
    await touch('whale');assert(await page.evaluate(()=>clock-wishStart<.5));
    await touch('cat');assert(await page.evaluate(()=>sparks.filter(spark=>spark.kind==='heart').length===3));
    await touch('mill');assert(await page.evaluate(()=>gust>5));
    await touch('farm');assert(await page.evaluate(()=>state.plots[0]===1));
    await page.waitForTimeout(200);await page.mouse.move(1100,150);
    assert(await page.evaluate(()=>sparks.some(spark=>spark.kind==='petal')));
    await page.evaluate(()=>livelyPropertyListener('interactive',false));await touch('farm');
    assert(await page.evaluate(()=>state.plots[0]===1&&localStorage.length===0));
    console.log('PASS whale, cat hearts, windmill, farm, pointer petals, interaction toggle');
    assert.deepEqual(issues,[]);
    assert.deepEqual(requests,[]);
    console.log('PASS pause/resume, offline mode, walking, no storage, 0 offline requests, 0 page errors');
  }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
