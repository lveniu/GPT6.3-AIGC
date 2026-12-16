const minute=60000;
const cityGroups=__CITIES__,atlas=document.querySelector('#atlas');
const cityKey='cloudbud.station.city';
let savedCity='',fixedCity='';
try{savedCity=localStorage.getItem(cityKey)||''}catch{}
const newChannel=()=>({items:[],index:0,error:false,loaded:false});
const station={city:savedCity,place:null,weather:null,air:null,opened:false,expanded:false,
  channel:'national',rotateChannels:true,national:newChannel(),regional:newChannel(),pool:[],
  get stories(){return this[this.channel].items},get index(){return this[this.channel].index},
  set index(value){this[this.channel].index=value},get storyError(){return this[this.channel].error},
  season:0,override:0,online:true,news:true,source:'',notice:'正在定位',nextPlace:0,nextWeather:0,nextNews:0,
  nextStory:0,version:0,busy:false};
function cityRecord(city){
  const parts=city.split('/'),name=parts.pop().replace(/市$/,'');
  for(const [region,towns] of Object.entries(cityGroups)){
    if(parts.length&&parts[0]!==region)continue;
    const record=towns.find(entry=>entry[0]===name||entry[0]===name+'特别行政区');
    if(record)return {name,region,lat:record[1],lon:record[2],zone:'Asia/Shanghai'};
  }
}
function chooseCity(value){
  atlas.hidden=true;savedCity=value;
  try{if(value)localStorage.setItem(cityKey,value);else localStorage.removeItem(cityKey)}catch{}
  islandPreference('city',value,true);paint();
}
function showAtlas(region=''){
  const grid=atlas.querySelector('section'),towns=cityGroups[region];
  atlas.querySelector('strong').textContent=region?`选择城市  ·  ${region}`:'气象台  ·  选择省份或地区';
  atlas.querySelector('span').textContent='当前  '+(station.place?.name||station.notice);
  grid.replaceChildren();grid.classList.toggle('cities',!!region);
  function option(name,action,selected){
    const button=document.createElement('button');button.textContent=name;
    button.classList.toggle('current',!!selected);button.onclick=action;grid.append(button);
  }
  if(region){
    option('‹ 返回省份',()=>showAtlas());
    for(const [name] of towns)option(name,()=>chooseCity(region+'/'+name),station.place?.name===name&&station.place.region===region);
  }else for(const name of Object.keys(cityGroups))option(name,()=>showAtlas(name),station.place?.region===name);
  atlas.hidden=false;atlas.scrollTop=0;
}
atlas.querySelector('#closeAtlas').onclick=()=>atlas.hidden=true;
atlas.querySelector('#autoPlace').onclick=()=>chooseCity('');
addEventListener('keydown',event=>{if(event.key==='Escape')atlas.hidden=true});
const seasons=['春','夏','秋','冬'];
const numberText=(value,suffix='')=>Number.isFinite(value)?round(value)+suffix:'—';
function localTime(stamp,zone,options={hour:'2-digit',minute:'2-digit',hourCycle:'h23'}){
  return new Intl.DateTimeFormat('zh-CN',{...options,timeZone:zone}).format(stamp);
}
function seasonAt(stamp,place){
  const month=Number(new Intl.DateTimeFormat('en-US',{month:'numeric',timeZone:place?.zone}).format(stamp));
  return mod(Math.floor(month/3)-1+(place?.lat<0?2:0),4);
}
function airBand(value){
  if(!Number.isFinite(value))return ['—','#bed2ef'];
  return [['优','#88ffd4'],['中等','#ffe591'],['敏感人群不健康','#ffb478'],['不健康','#ff9585'],['很不健康','#efb3ff'],['危险','#ff94b1']][[50,100,150,200,300,Infinity].findIndex(max=>value<=max)];
}
function weatherText(code){
  if(!Number.isFinite(code))return '';
  if(code<=3)return ['晴','少云','多云','阴'][code];
  if(code<=48)return '雾';
  if(code>=95)return '雷雨';
  if((code>=71&&code<=77)||code===85||code===86)return '雪';
  return code<60?'细雨':'雨';
}
async function requestData(url,asText=false){
  const controller=new AbortController();
  const timer=setTimeout(()=>controller.abort(),9500);
  try{
    const response=await fetch(url,{signal:controller.signal,credentials:'omit',referrerPolicy:'no-referrer',cache:'no-store'});
    if(!response.ok)throw Error('HTTP '+response.status);
    return asText?await response.text():await response.json();
  }finally{clearTimeout(timer)}
}
async function locatePlace(city){
  const local=city&&cityRecord(city);if(local)return local;
  const location=city?(await requestData('https://geocoding-api.open-meteo.com/v1/search?name='+encodeURIComponent(city)+'&count=1&language=zh')).results?.[0]:
    await requestData('https://ipwho.is/?lang=zh-CN&fields=success,city,region,country_code,latitude,longitude,timezone.id');
  const name=city?location?.name:location?.city,zone=city?location?.timezone:location?.timezone?.id;
  if(!name||!zone||!Number.isFinite(location.latitude)||!Number.isFinite(location.longitude))throw Error('Location unavailable');
  localTime(Date.now(),zone);
  const area=location.admin1||location.region||'';
  const region=Object.keys(cityGroups).find(key=>area.startsWith(key))||cityRecord(name)?.region;
  return {name,zone,region,lat:+location.latitude.toFixed(2),lon:+location.longitude.toFixed(2)};
}
function reading(result,fields){
  if(result.status!=='fulfilled')return null;
  const {current,utc_offset_seconds:offset}=result.value;
  if(!current||!Number.isFinite(offset)||!fields.every(key=>Number.isFinite(current[key])))return null;
  const stamp=Date.parse(current.time+'Z')-offset*1000;
  if(!Number.isFinite(stamp)||stamp>Date.now()+5*minute||Date.now()-stamp>120*minute)return null;
  return {...current,stamp};
}
async function updateStation(version){
  const now=Date.now();
  if(now>=station.nextPlace){
    try{
      const place=await locatePlace(station.city);
      if(version!==station.version)return;
      if(station.place?.lat!==place.lat||station.place?.lon!==place.lon)station.weather=station.air=null;
      station.place=place;station.source=station.city?'指定城市':'IP 估算';station.nextPlace=now+180*minute;
      filterRegion();refreshSeason();invalidateSigns();
    }catch{
      if(version!==station.version)return;
      station.notice=station.city?'未找到该城市':'定位暂不可用';station.nextPlace=now+5*minute;
      if(station.place)station.source='上次位置';
    }
  }
  if(!station.place||version!==station.version)return;
  const query=`latitude=${station.place.lat}&longitude=${station.place.lon}&current=`;
  const [weather,air]=await Promise.allSettled([
    requestData('https://api.open-meteo.com/v1/forecast?'+query+'temperature_2m,relative_humidity_2m,weather_code&timezone=auto'),
    requestData('https://air-quality-api.open-meteo.com/v1/air-quality?'+query+'us_aqi,pm2_5&timezone=auto')
  ]);
  if(version!==station.version)return;
  const conditions=reading(weather,['temperature_2m','relative_humidity_2m']);
  const quality=reading(air,['us_aqi']);
  station.weather=conditions||station.weather;station.air=quality||station.air;
  station.nextWeather=now+(conditions&&quality?15:5)*minute;
  station.notice=conditions&&quality?'':'部分数据暂缺';
}
function parseBulletin(xml,now){
  const documentFeed=new DOMParser().parseFromString(xml,'application/xml');
  const stories=[],seen=new Set();
  for(const item of documentFeed.querySelectorAll('item')){
    const field=key=>(item.querySelector(key)?.textContent||'').replace(/<[^>]*>/g,'').replace(/\s+/g,' ').trim();
    const title=field('title'),summary=field('description'),stamp=Date.parse(field('pubDate'));
    if(!title||!summary||!Number.isFinite(stamp)||stamp>now+minute*5||now-stamp>36*60*minute||seen.has(title))continue;
    seen.add(title);stories.push({title,summary:summary.replace(/^中新网.{0,18}?电\s*/,''),stamp});
  }
  return stories.sort((first,second)=>second.stamp-first.stamp);
}
function replaceStories(channel,items){
  const feed=station[channel],previous=feed.items[feed.index]?.title;
  feed.items=items.slice(0,12);feed.loaded=true;
  feed.index=Math.max(0,feed.items.findIndex(item=>item.title===previous));
}
function filterRegion(){
  const place=station.place;
  if(!place||!station.pool.length)return;
  const city=place.name.replace(/(?:市|特别行政区)$/,''),region=place.region;
  const nearby=[],wider=[];
  for(const item of station.pool){
    const content=item.title+' '+item.summary;
    if(city.length>1&&content.includes(city)&&(!city.endsWith('区')||!region||content.includes(region)))nearby.push({...item,area:city});
    else if(region&&content.includes(region))wider.push({...item,area:region});
  }
  replaceStories('regional',nearby.concat(wider));
}
function selectChannel(channel){
  station.channel=channel;station.nextStory=Date.now()+25000;invalidateSigns();
}
function bulletinMessage(){
  if(station.channel==='regional'&&!station.place)return station.notice;
  if(station.storyError)return '速报暂时未更新';
  if(station.channel==='regional'&&station.regional.loaded)return `${station.place.name}周边暂无匹配报道`;
  return '送报员正在取报…';
}
async function updateBulletin(version){
  const feeds=await Promise.all(['china','society','finance','scroll-news','culture'].map(async name=>{
    try{return parseBulletin(await requestData(`https://www.chinanews.com.cn/rss/${name}.xml`,true),Date.now())}
    catch{return []}
  }));
  if(version!==station.version)return;
  const unique=items=>Array.from(new Map(items.map(item=>[item.title,item])).values()).sort((first,second)=>second.stamp-first.stamp);
  const national=unique(feeds.slice(0,2).flat()),regional=feeds.flat();
  station.national.error=!national.length;station.regional.error=!regional.length;
  if(national.length)replaceStories('national',national);
  if(regional.length){
    station.pool=unique(regional.concat(station.pool)).slice(0,1200);filterRegion();
  }
  station.nextNews=Date.now()+(national.length&&regional.length?15:5)*minute;
  station.nextStory=Date.now()+25000;
}
function refreshSeason(){
  const target=station.override?station.override-1:seasonAt(Date.now(),station.place);
  if(target!==station.season||!originalArt){station.season=target;seasonArt(target);invalidateSigns()}
}
async function syncIsland(){
  if(!ready)return;
  const now=Date.now();
  refreshSeason();
  if(paused||document.hidden||!station.online||station.busy)return;
  if(station.weather&&now-station.weather.stamp>120*minute){station.weather=null;invalidateSigns()}
  if(station.air&&now-station.air.stamp>120*minute){station.air=null;invalidateSigns()}
  const fresh=item=>now-item.stamp<=36*60*minute;
  station.pool=station.pool.filter(fresh);
  for(const channel of ['national','regional']){
    const items=station[channel].items.filter(fresh);
    if(items.length!==station[channel].items.length){replaceStories(channel,items);invalidateSigns()}
  }
  if(!station.expanded&&now>=station.nextStory){
    if(station.stories.length)turnPage(1);
    const other=station.channel==='national'?'regional':'national';
    if(station.rotateChannels&&station[other].items.length)selectChannel(other);
  }
  const tasks=[],version=station.version;
  if(now>=station.nextPlace||(station.place&&now>=station.nextWeather))tasks.push(updateStation(version));
  if(station.news&&now>=station.nextNews)tasks.push(updateBulletin(version));
  if(!tasks.length)return;
  station.busy=true;
  try{await Promise.all(tasks.map(task=>task.then(()=>{refreshSeason();invalidateSigns()})))}
  finally{if(version===station.version)station.busy=false}
}
let islandTimer;
function queueIsland(){clearTimeout(islandTimer);islandTimer=setTimeout(syncIsland,450)}
function islandPreference(name,value,fromAtlas=false){
  if(name==='newsChannel'){
    station.rotateChannels=Number(value)===0;
    selectChannel(Number(value)===1?'regional':'national');
  }
  if(name==='season'){station.override=Number(value);if(ready)refreshSeason()}
  if(name==='city'||name==='online'||name==='news'){
    if(name==='city'&&!fromAtlas){
      const previous=fixedCity;fixedCity=String(value??'').trim();
      if(!previous&&!fixedCity)return;
      value=fixedCity;
      if(!value){savedCity='';try{localStorage.removeItem(cityKey)}catch{}}
    }
    if(station[name]===value)return;
    station[name]=value;station.version++;station.busy=false;
    if(name!=='news'){
      station.place=station.air=station.weather=null;station.nextPlace=station.nextWeather=0;
      station.notice=station.online?'正在定位':'离线模式';station.source='';
      station.regional=newChannel();atlas.hidden=true;
    }
    if(name!=='city'){station.national=newChannel();station.regional=newChannel();station.pool=[];station.nextNews=0}
    queueIsland();
  }
  invalidateSigns();
}
function turnPage(amount){
  if(station.stories.length)station.index=mod(station.index+amount,station.stories.length);
  station.nextStory=Date.now()+25000;invalidateSigns();
}
