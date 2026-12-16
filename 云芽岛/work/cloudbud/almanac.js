const overlay=document.querySelector('#boards'),panel=overlay.getContext('2d');
let originalArt,signs=[],dirty=true;
const fallColors=[['#ff96af','#ffdfc8'],['#b4f350','#fffba8'],['#ed7827','#ffda7b'],['#b3eafe','#f4ffff']];
function seasonArt(index){
  const keys=['fair','leftBloom','rightBloom','blueisle0','blueisle1','blueisle2'];
  if(!originalArt)originalArt=Object.fromEntries(keys.map(key=>[key,assets[key]]));
  for(const key of keys){
    const image=originalArt[key],surface=document.createElement('canvas');
    const wide=surface.width=image.width,tall=surface.height=image.height;
    const brush=surface.getContext('2d',{willReadFrequently:true});brush.drawImage(image,0,0);
    const pixels=brush.getImageData(0,0,wide,tall),values=pixels.data;
    const flowers=key.endsWith('Bloom'),main=key==='fair';
    const tones=[[228,115,159],[57,166,84],[232,119,35],[130,184,223]][index];
    for(let offset=0;offset<values.length;offset+=4){
      if(!values[offset+3])continue;
      const red=values[offset],green=values[offset+1],blue=values[offset+2];
      const col=offset/4%wide,row=Math.floor(offset/4/wide);
      const leaf=green>red*1.2&&blue<green*1.6&&green>42&&blue<175;
      const treetop=!main||row<264||((col<170||col>634)&&row<303);
      if(!flowers&&(!leaf||(!treetop&&index!==3)))continue;
      const light=flowers?(red+green+blue)/535:(green*.69+blue*.31)/119;
      const strength=flowers?(index===0?.08:.94):treetop?(index===0?.61:.78):.33;
      for(let channel=0;channel<3;channel++){
        const highlight=Math.max(0,light-.88)*(index===3?142:98);
        values[offset+channel]=values[offset+channel]*(1-strength)+(tones[channel]*light+highlight)*strength;
      }
    }
    brush.putImageData(pixels,0,0);
    if(index===3&&main){
      for(const [start,depth,end,finish] of [[224,214,299,135],[299,135,380,214],[317,145,339,145],[342,120,369,120],[373,145,424,145],[508,172,524,149],[524,149,555,125],[555,125,590,153],[590,153,598,169]]){
        for(let col=start;col<=end;col+=2){
          const row=round(depth+(finish-depth)*(col-start)/(end-start));
          const fall=round(3+2*sin(col*.31)+2*cos(col*.09));
          brush.fillStyle='#94bedb';brush.fillRect(col,row-2,3,5+fall);
          brush.fillStyle='#edfaff';brush.fillRect(col,row-3,3,3+round(fall*.55));
        }
      }
    }
    assets[key]=surface;
  }
}
function seasonalAir(){
  const season=station.season,actual=weatherText(station.weather?.weather_code);
  const snow=actual==='雪',rain=actual.endsWith('雨');
  const count=rain?118:snow?122:[38,42,37,52][season];
  const shades=fallColors[snow?3:season];
  for(let index=0;index<count;index++){
    const speed=1+index%5*.13;
    const col=mod(index*57.37+clock*(rain?-25:3.6)*speed+sin(clock*.76+index)*3,width);
    const row=mod(index*67.18+clock*(rain?118:season===1&&!snow?-2:6.8)*speed+cos(clock*.84+index)*3,height);
    if(rain){fine(col,row,1,7,'#cdeaff73');fine(col-.5,row+3,1,4,'#d0edff94');continue}
    if(season===1&&!snow){
      ctx.globalAlpha=.45+.41*sin(clock*1.8+index);halo(col,row,4,'#cbff73a5');fine(col,row,2,2,'#eeff91');ctx.globalAlpha=1;
    }else if(snow||season===3){
      if(index%9===0)twinkle(col,row,2,'#e5ffff');else fine(col,row,1+index%3,1+index%3,'#ebfbffcd');
    }else{
      fine(col,row,round(3+sin(clock*3+index)*2),season===2?3:2,shades[0]);fine(col+.5,row-.5,2,2,shades[1]);
    }
  }
}
function invalidateSigns(){dirty=true}
function paintMascot(brush,weather){
  const ink='#251b3e',gold='#ffca68',cream='#fff3c7';
  function block(col,row,wide,tall,color){brush.fillStyle=color;brush.fillRect(col,row,wide,tall)}
  function disc(col,row,radius,color){
    for(let rise=-radius;rise<=radius;rise++){
      const span=Math.floor(Math.sqrt(radius*radius-rise*rise));block(col-span,row+rise,span*2+1,1,color);
    }
  }
  if(weather){
    block(7,21,46,15,ink);block(9,23,42,12,'#795073');block(11,24,37,11,'#b96a4b');
    for(let col=13;col<48;col+=8){block(col,25,6,10,ink);block(col+1,26,4,8,'#ffad48');block(col+1,26,3,5,cream);block(col,29,6,1,'#985850')}
    disc(29,20,17,ink);disc(29,20,15,'#295886');disc(27,19,13,'#358ea1');disc(24,16,10,'#54c7c5');
    for(let row=6;row<=20;row++){
      const span=round(Math.sqrt(225-(20-row)**2));
      block(29-round(span*.42),row,1,1,'#bbfff0');block(29+round(span*.38),row,2,1,'#22517a');
    }
    block(6,19,47,5,ink);block(7,20,45,2,gold);block(8,22,42,1,'#b96a4b');
    block(27,1,5,5,ink);block(28,2,3,3,gold);block(29,0,1,2,cream);
    for(let step=0;step<14;step++){
      const depth=14-Math.floor(step/2);block(30+step,depth,2,8,ink);block(30+step,depth+1,2,5,'#b66a4d');block(30+step,depth+1,2,2,gold);
    }
    disc(45,10,5,ink);disc(45,10,4,gold);disc(45,10,3,'#174978');block(44,8,2,3,'#9dffff');
    block(3,10,2,25,ink);block(3,9,11,6,ink);block(4,10,9,4,'#ef565d');block(4,10,2,4,cream);
    block(54,15,2,20,ink);block(51,19,8,2,ink);disc(55,14,4,ink);disc(55,14,3,airBand(station.air?.us_aqi)[1]);
  }else{
    block(3,26,53,9,ink);block(5,27,49,7,'#955047');block(5,27,49,2,gold);
    for(const col of [7,12,41,46,50]){block(col,19+(col%4),7,8,ink);block(col+1,20+(col%4),5,7,'#ffe3aa');block(col+2,22+(col%4),4,1,'#b77655')}
    for(const col of [16,37]){block(col,6,7,12,ink);block(col+2,9,3,6,'#c47245')}
    disc(29,20,15,ink);disc(29,20,13,'#c76d44');disc(29,24,9,'#ffdda3');
    for(const col of [23,35]){
      disc(col,18,7,ink);disc(col,18,6,'#ffe8bb');disc(col,18,4,'#62384a');disc(col,18,3,ink);block(col-1,16,2,2,'white');
      block(col-2,32,5,3,ink);block(col-1,32,3,2,gold);
    }
    block(27,20,5,2,'#e88036');block(28,22,3,2,gold);block(18,25,23,4,ink);block(19,25,21,3,'#ed474b');block(36,26,4,7,'#f5524c');
    block(18,3,22,8,ink);block(21,1,16,4,ink);block(20,4,18,5,'#425681');block(22,3,14,2,'#6d8aba');block(17,9,23,2,ink);block(19,8,20,1,gold);block(27,4,5,4,gold);block(28,5,3,2,cream);
  }
  block(0,34,60,3,ink);block(1,34,58,1,gold);block(3,35,54,1,'#b16846');
}
function noticeBoard(kind,scale){
  const weather=kind==='weather',open=weather?station.opened:station.expanded;
  if(!open)return smallIsland(weather,scale);
  const wide=weather?390:492,tall=weather?220:298;
  const extra=70,screen=document.createElement('canvas');
  screen.width=round((wide+12)*scale);screen.height=round((tall+extra+16)*scale);
  const brush=screen.getContext('2d');brush.scale(scale,scale);brush.translate(6,extra);
  const gold='#ffda8b',white='#fff6db',sub='#c2cee6',teal='#86eddb';
  function rect(col,row,span,rise,color){brush.fillStyle=color;brush.fillRect(col,row,span,rise)}
  function label(text,col,row,size,color,weight=600,align='left',limit=wide-40){
    brush.font=`${weight} ${size}px "Microsoft YaHei UI", "Microsoft YaHei", sans-serif`;
    brush.textAlign=align;brush.fillStyle=color;brush.fillText(text,col,row,limit);
  }
  function paragraph(text,row,size,color,lines,weight){
    brush.font=`${weight} ${size}px "Microsoft YaHei UI", "Microsoft YaHei", sans-serif`;
    let line='',used=0;
    for(const letter of text){
      if(brush.measureText(line+letter).width>wide-50){
        if(++used===lines){label(line.slice(0,-1)+'…',22,row,size,color,weight);return row+size+8}
        label(line,22,row,size,color,weight);row+=size+8;line='';
      }
      line+=letter;
    }
    label(line,22,row,size,color,weight);return row+size+8;
  }
  function frame(inset,dy,color){
    const span=wide-inset*2,rise=tall-inset*2;
    rect(inset+9,inset+dy,span-18,rise,color);rect(inset+4,inset+dy+4,span-8,rise-8,color);rect(inset,inset+dy+9,span,rise-18,color);
  }
  frame(-3,7,'#1517328f');frame(-3,0,'#1f1836');frame(0,0,'#9a584b');frame(2,0,'#ffce82');frame(4,0,'#563759');frame(6,0,weather?'#14283f':'#261e3e');
  rect(11,8,wide-22,2,weather?'#35566a':'#543356');
  for(const col of [9,wide-14])for(const row of [10,tall-15]){rect(col,row,5,5,'#9c5844');rect(col,row,4,3,gold)}
  brush.save();brush.translate(weather?19:wide-139,-69);brush.scale(2,2);paintMascot(brush,weather);brush.restore();
  if(weather){
    const {place,air,weather:current}=station;
    const [airText,color]=airBand(air?.us_aqi);
    const zone=place?.zone;
    const city=place?.name||station.notice;
    label(city,23,34,20,white,700,'left',146);
    label('选城 ▾',177,33,16,teal,700);
    label((station.override?'预览 · ':'')+seasons[station.season]+'季  ◆',wide-23,33,16,gold,700,'right');
    rect(22,44,wide-44,1,'#47637b');
    label(numberText(current?.temperature_2m,'°C'),21,91,42,white,700,'left',119);
    label(weatherText(current?.weather_code),23,117,16,teal);
    if(current)label(localTime(current.stamp,zone),130,117,15,sub,500,'right');
    rect(150,58,1,58,'#46627a');
    label('湿度',170,75,16,sub);label(numberText(current?.relative_humidity_2m,'%'),wide-23,76,22,teal,700,'right');
    label('US AQI',170,109,16,sub);label(`${numberText(air?.us_aqi)}  ${airText}`,wide-23,110,19,color,700,'right',128);
    if(open){
      rect(22,131,wide-44,1,'#47637b');
      label('PM2.5  '+(Number.isFinite(air?.pm2_5)?`${air.pm2_5} μg/m³`:'—'),22,155,16,white);
      label(air?'空气质量 '+localTime(air.stamp,zone):'空气数据暂缺',wide-22,155,14,sub,500,'right');
      label('Open-Meteo  ·  CAMS  /  ENSEMBLE',22,180,14,teal,500);
      label(`${station.source}   ·   点击城市换位置，可切回自动定位`,22,204,14,sub,500);
    }
  }else{
    const item=station.stories[station.index];
    const nearby=station.channel==='regional';
    label('本地',22,34,18,nearby?gold:sub,700);
    label('全国',81,34,18,nearby?sub:gold,700);
    rect(nearby?22:81,40,36,3,gold);
    const zone='Asia/Shanghai';
    const posted=item?localTime(item.stamp,zone,{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}):'';
    label(`${item?.area||''}  中新网  ${posted} 北京${station.storyError?' · 缓存':''}`,133,33,14,sub,500,'left',240);
    label('◀',wide-103,33,14,gold);label(item?`${station.index+1}/${station.stories.length}`:'—',wide-61,33,15,white,600,'center');label('▶',wide-33,33,14,gold);
    rect(22,45,wide-44,1,'#64506e');
    if(item){
      const row=paragraph(item.title,71,19,white,2,700);
      paragraph(item.summary,row+1,16,'#d8d5e8',7,400);
      if(open)label('已暂停轮播 · 点击收起',wide-23,tall-16,14,gold,500,'right');
    }else{
      label(bulletinMessage(),23,86,21,white);
      label(nearby?'可切换全国，或在气象台更换城市':'每 25 秒换一则，点击可展开阅读',23,122,16,sub,400);
    }
  }
  const margin=round(innerWidth*.033),bottom=round(Math.max(innerHeight*.078,52));
  return {kind,screen,col:weather?margin:innerWidth-margin-screen.width,row:innerHeight-bottom-screen.height,scale,wide};
}
function smallIsland(weather,scale){
  const screen=document.createElement('canvas'),wide=weather?453:530;
  screen.width=round(wide*scale);screen.height=round(166*scale);
  const brush=screen.getContext('2d');brush.scale(scale,scale);
  const perch=weather?75:wide-77,base=weather?151:50;
  brush.save();brush.translate(wide/2,80);brush.scale(wide/2,82);
  const haze=brush.createRadialGradient(0,0,.11,0,0,1);
  haze.addColorStop(0,'#080e29d9');haze.addColorStop(.55,'#0b1536b8');haze.addColorStop(1,'#141b4300');
  brush.fillStyle=haze;brush.fillRect(-1,-1,2,2);brush.restore();
  brush.imageSmoothingEnabled=false;
  brush.drawImage(assets.blueisle0,perch-71,21,142,145);
  brush.save();brush.translate(perch-56,19);brush.scale(1.86,1.86);paintMascot(brush,weather);brush.restore();
  const gold='#ffda89',white='#fffcf0',sub='#c7dbfa',cyan='#9ef7ee';
  function word(value,col,row,size,color,weight=600,max=320){
    brush.font=`${weight} ${size}px "Microsoft YaHei UI", "Microsoft YaHei", sans-serif`;
    brush.shadowColor='#08122f';brush.shadowBlur=4*scale;brush.shadowOffsetY=2*scale;
    brush.fillStyle=color;brush.fillText(value,col,row,max);
    brush.shadowBlur=0;brush.shadowOffsetY=0;
  }
  function accent(col,row,length){
    brush.fillStyle='#f7c7819e';brush.fillRect(col,row,length,1);
    brush.fillStyle=gold;brush.fillRect(col-1,row-1,3,3);brush.fillRect(col+length,row-1,3,3);
  }
  if(weather){
    const {place,weather:current,air}=station;
    const [quality,color]=airBand(air?.us_aqi);
    word(place?.name||station.notice,base,46,19,white,700,102);
    word('选城 ▾',base+110,45,16,cyan,700);
    word((station.override?'预览 ':'')+seasons[station.season]+'季  ◇',base+183,46,16,gold);
    accent(base,57,244);
    word(numberText(current?.temperature_2m,'°C'),base-2,101,40,white,750,112);
    word(weatherText(current?.weather_code),base,126,15,cyan);
    if(current)word(localTime(current.stamp,place.zone),base+45,126,15,sub,500);
    word('湿度',base+125,85,15,sub);word(numberText(current?.relative_humidity_2m,'%'),base+192,86,19,cyan,700);
    word('美标 AQI',base+125,114,14,sub);word(`${numberText(air?.us_aqi)} ${quality}`,base+192,115,17,color,700,100);
  }else{
    const item=station.stories[station.index];
    const nearby=station.channel==='regional';
    word('本地',base,45,17,nearby?gold:sub,700);
    word('全国',base+55,45,17,nearby?sub:gold,700);
    brush.fillStyle=gold;brush.fillRect(base+(nearby?0:55),52,34,3);
    const posted=item?localTime(item.stamp,'Asia/Shanghai'):'';
    word(`${item?.area||'中新网'}  ${posted}${station.storyError?' · 缓存':' 北京'}`,base+106,45,14,sub,500,127);
    word('◀',base+251,44,13,gold);word(item?`${station.index+1} / ${station.stories.length}`:'—',base+277,45,14,white,600,46);word('▶',base+333,44,13,gold);
    accent(base,57,343);
    const headline=item?.title||bulletinMessage();
    function fit(value,span,size,weight){
      brush.font=`${weight} ${size}px "Microsoft YaHei UI", "Microsoft YaHei", sans-serif`;
      let part='';for(const letter of value){if(brush.measureText(part+letter).width>span)break;part+=letter}return part;
    }
    const single=fit(headline,366,17,700)===headline;
    let head=single?headline:fit(headline,341,18,700);
    if(!single&&headline.length-head.length<6){
      const halfway=Math.ceil(headline.length*.55);
      const boundary=headline.slice(halfway-4,halfway+3).search(/[，、：！？\s]/);
      head=headline.slice(0,boundary<0?halfway:halfway-3+boundary);
    }
    word(head,base,83,18,white,700,343);
    const rest=headline.slice(head.length);
    if(rest){const part=fit(rest,330,18,700);word(part+(part.length<rest.length?'…':''),base,108,18,white,700,343)}
    if(item){
      const summary=item.summary.replace(/^(?:据[^，。]{1,18}(?:消息|报道)|[^，。]{1,12}讯)[，,]/,'');
      const brief=fit(summary,328,15,500),remaining=summary.slice(brief.length);
      word(brief+(rest&&remaining?'…':''),base,rest?133:109,15,sub,500,350);
      if(!rest&&remaining){
        const tail=fit(remaining,328,15,500);
        word(tail+(tail.length<remaining.length?'…':''),base,132,15,sub,500,350);
      }
    }
  }
  const margin=round(innerWidth*.027),bottom=round(Math.max(innerHeight*.062,48));
  return {kind:weather?'weather':'news',screen,small:true,scale,wide,col:weather?margin:innerWidth-margin-screen.width,row:innerHeight-bottom-screen.height};
}
function drawSigns(){
  if(!dirty)return;
  dirty=false;signs=[];panel.clearRect(0,0,overlay.width,overlay.height);
  if(!station.online)return;
  const scale=Math.min(innerWidth/1590,innerHeight/960,1.85);
  signs=[noticeBoard('weather',scale)];
  if(station.news)signs.push(noticeBoard('news',scale));
  for(const board of signs)panel.drawImage(board.screen,board.col,board.row);
}
function pressSign(event){
  for(const {kind,col,row,scale,wide,screen,small} of signs){
    const across=(event.clientX-col)/scale-(small?0:6),down=(event.clientY-row)/scale-(small?0:70);
    if(across<0||across>wide||down<(small?0:-70)||event.clientY>row+screen.height)continue;
    if(!small&&down<0&&(kind==='weather'?across>140:across<wide-140))continue;
    if(kind==='weather'){
      if(down>=0&&down<(small?60:46)&&across>=(small?140:0)&&across<=wide-140){
        showAtlas();
      }else if(down>=0&&down<(small?60:46)&&across>wide-140){
        const natural=seasonAt(Date.now(),station.place),target=(station.season+1)%4;
        station.override=target===natural?0:target+1;
        refreshSeason();
      }else station.opened=!station.opened;
    }else if(down>=0&&down<(small?60:46)&&across<(small?150:126))selectChannel(across<(small?95:69)?'regional':'national');
    else if(small&&down<60&&across>=287&&across<420)turnPage(across>347?1:-1);
    else if(!small&&down>=0&&down<45&&across>wide-117)turnPage(across>wide-60?1:-1);
    else{station.expanded=!station.expanded;station.nextStory=Date.now()+25000}
    invalidateSigns();paint();return true;
  }
  return false;
}
