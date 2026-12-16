const mod=(value,total)=>(value%total+total)%total;
function fine(col,row,wide,tall,colour){ctx.fillStyle=colour;ctx.fillRect(round(col*2)/2,round(row*2)/2,wide/2,tall/2)}
function halo(col,row,radius,colour){const light=ctx.createRadialGradient(col,row,0,col,row,radius);light.addColorStop(0,colour);light.addColorStop(1,'#ffca5900');ctx.fillStyle=light;ctx.fillRect(col-radius,row-radius,radius*2,radius*2)}
function twinkle(col,row,span,colour){fine(col-span/2,row,2*span+1,1,colour);fine(col,row-span/2,1,2*span+1,colour)}
function sky(night,dusk){
 const gradient=ctx.createLinearGradient(0,0,0,height);
 const colors=night?['#141f52','#373c80','#986498','#dc929b']:dusk?['#7f65a2','#ef8690','#ffc280','#fff1b9']:state.weather?['#6289a9','#92b5c7','#c0d7e4','#e7edee']:['#3c91db','#78d1f4','#b9ecf7','#fff8db'];
 colors.forEach((color,index)=>gradient.addColorStop([0,.37,.63,1][index],color));ctx.fillStyle=gradient;ctx.fillRect(0,0,width,height);
 if(night)for(let item=0;item<105;item++){
   const col=mod(item*139.8,width),row=mod(item*41.57,height*.69);box(col,row,1,1,'#fdfcd9');if(sin(item*27+clock*1.8)>.91){box(col-1,row,3,1,'#fff5c3');box(col,row-1,1,3,'#fff5c3')}
 }
 const sunCol=round(width*.74),sunRow=round(height*(dusk?.27:.18));
 if(!state.weather){halo(sunCol,sunRow,76,night?'#c9bfff72':'#ffef94a8');for(let radius=34;radius>=17;radius-=6)oval(sunCol,sunRow,radius,radius,'#fffdd11c');oval(sunCol,sunRow,15,15,night?'#ffefbb':'#fffad2');if(night)oval(sunCol+6,sunRow-5,13,13,'#293973')}
 if(!night&&!state.weather){ctx.save();ctx.globalAlpha=.09;ctx.fillStyle='#fff9bc';for(const distance of [-55,-32,6,34]){const side=sunCol+distance;ctx.beginPath();ctx.moveTo(side,0);ctx.lineTo(side+12,0);ctx.lineTo(side-60,height*.57);ctx.lineTo(side-88,height*.57);ctx.fill()}ctx.restore()}
 function clouds(base,speed,scale,opacity){
  ctx.globalAlpha=opacity;
  const spread=round(141*scale),num=Math.ceil(width/spread)+3;
  for(let index=0;index<num;index++){
    const col=mod(index*spread+clock*speed+base*377,num*spread)-spread*1.6;
    const row=height*base-50*scale+sin(index*9.7+base*23)*18*scale;
    blit('cloud'+index%3,col,row,190*scale,86*scale);
  }ctx.globalAlpha=1;
 }
 clouds(.48,1.1,.63,.47);clouds(.62,1.7,1.04,.67);clouds(.82,2.2,1.47,.83);
 for(let index=0;index<5;index++){
    const col=mod(width*(index*.34+.06)+clock*1.25,width+188)-103;
    const scale=[.78,.41,.56,.45,.49][index];
    ctx.globalAlpha=.75;blit('cloud'+index%3,col,height*[.23,.25,.33,.15,.11][index]-22,190*scale,86*scale);ctx.globalAlpha=1
 }
 for(const [col,row,scale,num] of [[.066,.46,.77,0],[.912,.37,.65,1],[.81,.56,.38,0],[.24,.32,.4,1],[.956,.67,.82,0]]){
    ctx.globalAlpha=.46;blit('isle'+num,col*width-52*scale,row*height-61*scale+sin(clock*.45+col*65)*2,104*scale,112*scale);ctx.globalAlpha=1
 }
 blit('balloon',width*.144+sin(clock*.09)*17-14,height*.245+cos(clock*.5)*3,28,38);
 if(!night)for(let index=0;index<6;index++){
   const col=mod(width*.30+index*10+clock*6,width+80)-30,row=height*.17+sin(index*1.9)*5+sin(clock+index)*2;
   fine(col-.5,row,4,2,'#27567b');const flap=sin(clock*4+index);for(const side of [-1,1])for(let step=1;step<=6;step++){const rise=step*.32*flap+sin(step*.6)*.7;fine(col+side*step*.5,row-rise,2,step>4?1:2,'#2a5177');if(step>2)fine(col+side*step*.5,row-rise-.5,2,1,'#fffddc')}
 }
 if(night)box(0,0,width,height,'#10184551');else if(dusk)box(0,0,width,height,'#fb7d612b');
}
function cascade(){
 const length=Math.min(136,height-topEdge-195);
 for(let offset=0;offset<length;offset++){
   ctx.globalAlpha=clamp(1-(offset-30)/(length-30),0,1);const row=195+offset;const span=offset>9?11:8+Math.floor(offset/3);const col=124+Math.floor(sin(offset*.33+clock*2)*.75);
   box(col-span,row,2*span+1,1,'#d1fff4');box(col-span+1,row,span*2-1,1,'#52e7e0');box(col-3,row,10,1,'#29c8da');box(col+6,row,2,1,'#20b1ce');box(col-8,row,2,1,'#95f6e7');
 }ctx.globalAlpha=1;
 for(let index=0;index<92;index++){
   const phase=mod(index*.367+clock*(.32+index%5*.045),1),dist=(phase*.34+phase*phase*.66)*length;
   ctx.globalAlpha=(1-dist/length)*.9;const col=113+index*17%45*.5+sin(phase*7+index)*.5;
   fine(col,196+dist,1+index%2,round((4+index%8)*(1+phase)),index%4===0?'#0db9d0':'#edfffb');
   if(index%6===0)fine(col+.5,194+dist,1,2,'#ffffff');
 }ctx.globalAlpha=1;
 for(let index=0;index<26;index++){const col=113+index*.87;fine(col,196+sin(clock*4+index)*1.6,5,3+index%3,'#d1fff6');const phase=mod(clock*.82+index*.39,1);ctx.globalAlpha=1-phase;fine(col+phase*(index%2?4:-4),196-12*phase+17*phase*phase,2,2,'#faffef')}ctx.globalAlpha=1;
 for(let count=0;count<13;count++){
    const depth=mod(clock*6+count*3,11);fine(103+count*1.38,156+depth,4+count%6,1,'#b6ffed');
    const col=109+count*1.48+depth*.5,row=182+depth;
    fine(col,row,5+count%3,1,'#9affef');if(sin(clock*3+count*4)>.72)twinkle(col,row,2,'#fffde9');
 }
 for(let index=0;index<5;index++){const col=81+index*5,row=143+index*2+sin(clock*3+index);fine(col,row,7,1,'#d6ffff');if(sin(clock*2+index)>.76)twinkle(col,row,3,'#ffffed')}
}
function garden(){
 blit(festival?'blueisle2':'isle2',-96,102);
 for(let index=0;index<21;index++){
   const col=-16+index*3,row=157+round(5*sin(index/20*Math.PI));box(col,row,3,12,'#723e32');box(col,row,2,10,'#dc8741');box(col,row,2,2,'#ffda84');box(col,row-6,3,1,'#8b5938');if(index%5===0){box(col,row-10,3,11,'#7b4b31');box(col,row-10,2,2,'#ffce67')}
 }
 for(let index=0;index<Math.min(state.flowers,30)*3;index++){
   const col=-76+mod(index*17,60),row=162+index%9;box(col,row-3,1,5,'#367f39');box(col-1,row-4,3,3,['#ff7e86','#ffd849','#fff5f2'][index%3]);box(col,row-3,1,1,'#ff954b')
 }
 for(let index=0;index<20;index++)box(-78+mod(index*9+clock*3,76),115+mod(index*7+clock*7,54),2,1,'#ffd0ce');
}
function plant(){
 for(const [index,stage] of state.plots.entries()){
   const [col,row]=places[index];
   if(stage>2){box(col-11,row-5,22,9,'#61362796');const percent=clamp((stage-Date.now())/12000,0,1);box(col-8,row+4,17,2,'#53382b');box(col-8,row+4,round(17*(1-percent)),1,'#fff59c')}
   if(stage)for(const offset of [-7,0,7])sprite(stage===2?11:10,col+offset,row+(offset===0?0:-3)-(stage===2?3:1),false,stage===2?20:stage>2?18:14);
   if(stage===2&&sin(clock*3+index)>.25)sprite(13,col+7,row-13+sin(clock*4),false,12);
 }
}
function atmosphere(night,dusk){
 if(night||dusk){
   if(!festival)box(-left,-topEdge,width,height,night?'#1420577d':'#f0803b31');
   if(!festival&&night&&!state.weather){const col=round(width*.74)-left,row=round(height*.18)-topEdge;oval(col,row,15,15,'#fff4be');oval(col+7,row-6,13,13,'#22305a')}
   for(const [col,row,wide,tall] of [[150,97,9,9],[135,123,7,10],[184,123,7,10],[155,122,5,4],[267,113,3,4],[287,113,3,4]]){
     halo(col,row,night?21:14,'#ffb842ac');if(col===150)oval(col,row,5,5,'#ffb242');else fine(col-wide/2,row-tall/2,wide*2,tall*2,'#ffb347');
     fine(col-wide/2+.5,row-tall/2+.5,wide*2-2,tall-1,'#fff396');fine(col-.5,row-tall/2,2,tall*2,'#864126');fine(col-wide/2,row,wide*2,2,'#864126');
   }
   for(const [col,row] of [[143,120],[169,120],[285,125]]){halo(col,row,14+sin(clock*3)*1.4,'#ff9327b8');fine(col-1,row,5,7,'#ffe58a');fine(col-.5,row,3,4,'#fff7bf')}
   if(night){
      for(let index=0;index<70;index++){const col=mod(index*27.56,width)-left,row=mod(index*34.14,height*.24)-topEdge;const spark=sin(clock*1.4+index*6.07);if(spark>.85)twinkle(col,row,2,'#ffeec1');else fine(col,row,1,1,'#fffbd0bf')}
      const cross=mod(clock,14);if(cross<1.8){for(let index=0;index<36;index++){ctx.globalAlpha=Math.max(0,(1-index/36)*sin(cross/1.8*Math.PI));fine(width*.58-left-cross*48+index,height*.06-topEdge+cross*17-index*.35,3,1,'#fffee9')}ctx.globalAlpha=1}
   }
   for(let index=0;index<39;index++){
     const col=48+mod(index*77.8,310)+sin(clock+index)*5,row=118+mod(index*11.8,91)+cos(clock*.66+index)*4;
     if(sin(clock*2+index)>.08){box(col-1,row-1,3,3,'#e8ff683e');box(col,row,1,1,'#ffff94')}
   }
 }
 if(state.weather){
  box(-left,-topEdge,width,height,'#45608a32');const rain=state.weather===1;
  for(let index=0;index<Math.floor(width*height/420);index++){
    const col=mod(index*73.7-clock*(rain?31:5)+sin(index*91+clock)*3,width),row=mod(index*47.32+clock*((rain?115:13)+index%14)+sin(index)*81,height);
    box(col-left,row-topEdge,1,rain?5:index%3?1:2,rain?'#dcf7ff95':'#fffefade');if(rain)box(col-left-1,row-topEdge+4,1,3,'#d6f8ff79');
  }
  if(!rain)for(let index=0;index<28;index++){const level=2+index%8*4;box(150+level*.81-3,68+level,6,2,'#fffdf0');box(150-level*.81-3,68+level,6,2,'#fffdf0');box(185+index%7*3,74,4,2,'#fffdf0')}
 }
}
let lastCondition='';
function condition(night,dusk){
 const key=String(state.weather)+night+dusk;if(key===lastCondition)return;lastCondition=key;
 const weather=find('weather').querySelector('canvas'),period=find('time').querySelectorAll('canvas')[1];
 function iconGrid(canvas,rows,colors){const brush=canvas.getContext('2d');brush.clearRect(0,0,24,24);rows.forEach((row,depth)=>[...row].forEach((symbol,index)=>{if(colors[symbol]){brush.fillStyle=colors[symbol];brush.fillRect(index+3,depth+3,1,1)}}))}
 if(night)iconGrid(period,['       xxxx','     xxwwx','    xwwyx','   xwwyx','  xwwyyx','  xwyyyx','  xwyyyx','  xwyyyyx','  xwyyyyyxx','  xyyyyyyyyxxx  x','   xyyyyyyyyyxxx','    xyyyyyyooox','     xxoooooxx','       xxxxx'],{x:'#422f46',w:'#fffdeb',y:'#ffc54e',o:'#f68d40'});else drawIcon(period,6);
 if(!state.weather)drawIcon(weather,6);else{
 const drops=state.weather===1?['    b   b    b','   b   b    b','   d   d    d','  d   d    d']:['   b   b    b','  bwb bwb  bwb','   b   b    b'];
 iconGrid(weather,['','      xxxxx','    xxwwwwwx','   xwwwwwwwwx','   xwwccwwwwxx',' xxxwccccccccwx','xwwcccccccccccwx','xwcccccccccccccx','xccccccccccccccx',' xddddddddddddx','  xxxxxxxxxxxx','',...drops],{x:'#443442',w:'#fffefa',c:'#aae7f4',d:'#3c78af',b:'#369ec6'})}
}
function draw(){
 const night=festival||state.time<360||state.time>=1140,dusk=!festival&&state.time>=1020&&state.time<1140;
 condition(night,dusk);
 if(festival)nightSky();else sky(night,dusk);ctx.save();ctx.translate(left,topEdge);
 if(state.bridge)garden();
 for(let index=0;index<6;index++){
   const age=mod(clock*.23+index/6,1),col=177+age*22+sin(age*12)*1.7,row=58-age*35;ctx.globalAlpha=(1-age)*.64;oval(col,row,round(2+age*5),round(2+age*3),'#fff9e6');oval(col-2,row+1,round(2+age*3),round(1+age*3),'#fff9e6');
 }ctx.globalAlpha=1;blit(festival?'fair':'land',0,0);cascade();
 ctx.save();ctx.translate(277,90);ctx.rotate(clock*Math.PI/6+wind);blit(festival?'bluerotor':'rotor',-42,-42,84,84);ctx.restore();plant();
 if(festival)sparklers();
 for(const actor of [hero,cat].sort((first,second)=>first.row-second.row)){
   const isHero=actor===hero,walking=isHero?route.length||keys.size:Math.hypot(goal[0]-cat.col,goal[1]-cat.row)>1;
   actorFrame(actor,walking);
 }
 if(route.length){const [col,row]=route.at(-1);box(col-3,row,7,1,'#fff5b4');box(col,row-2,1,5,'#fff5b4')}
 for(const particle of particles){ctx.globalAlpha=Math.min(1,(1.35-particle.age)*2);sprite(particle.index,particle.col+particle.dx*particle.age,particle.row-particle.vy*particle.age,false,16)}ctx.globalAlpha=1;
 for(let index=0;index<8;index++){
   const col=60+index*39+sin(index*19+clock*.65)*12,row=148+cos(clock*.64+index*7)*32;box(col,row,1,3,'#78424b');for(const sign of [-1,1])box(col+sign*(sin(clock*13)>.2?2:1)-1,row-1,2,2,index%2?'#ffe595':'#fffde1');
 }
 atmosphere(night,dusk);ctx.restore();
 ctx.globalAlpha=festival?.42:night?.24:.84;
 for(let index=-1;index<=Math.ceil(width/220);index++){
  const col=index*220+sin(clock*.05)*32-75;blit((festival?'bluecloud':'cloud')+mod(index,3),col,height-51+sin(index*9)*10,280,119)
 }ctx.globalAlpha=1;
 blossoms();
}
function hit(col,row){
 if(festival&&col+left>boat.col&&col+left<boat.col+boat.span&&row+topEdge>boat.row&&row+topEdge<boat.row+boat.span*.44)return ['向星鲸许愿',wish];
 if(Math.hypot(col-cat.col,row-cat.row+6)<12)return ['摸摸小橘',pet];
 for(const [index,[field,depth]] of places.entries())if(Math.abs(col-field)<=14&&row>=depth-10&&row<=depth+6){const stage=state.plots[index];return [stage>2?'生长中 · '+Math.ceil((stage-Date.now())/1000)+' 秒':chose[stage],()=>stage>2?note('小苗正在长大，再等几秒吧'):tend(stage,index)]}
 if(col>=169&&col<191&&row>=137&&row<=158)return ['读信',()=>show('一封来自云端的信','<p>欢迎回家，岛主！</p><p>风车会把风磨成云，雨水会替你浇灌菜地。等攒够五根胡萝卜，就可以搭桥去看樱花了。</p><p>小橘说，它会一直陪你。</p>')];
 if(Math.hypot(col-277,row-91)<41||col>254&&col<298&&row>=98&&row<139)return ['让风车转快些',()=>{gust=5;ding(698);sprinkle(277,90);note('一阵风吹过，风车加速啦')}];
 if(col>119&&col<196&&row>=76&&row<=145)return ['回家睡到明早',()=>{state.day++;state.time=480;if(festival)selectView(false);travel(155,151);note('早安，云芽岛！');save();update()}];
 for(const [treeCol,treeRow] of [[65,116],[219,96],[350,137]])if(Math.hypot(col-treeCol,row-treeRow)<22)return ['摇摇苹果树',()=>{sprinkle(treeCol,treeRow,12,6);ding(784);note('叶子沙沙响，惊起了一群蝴蝶')}];
 if(state.bridge&&col<40&&col>-86&&row>112&&row<180)return ['去樱花岛',()=>travel(clamp(col,-69,-28),163)];
 if(col>=39&&col<=360&&row>=122&&row<=214&&((col-200)/169)**2+((row-153)/62)**2<=1.02)return ['',()=>{const point=walkable(col,row);travel(...point)}];
 return null;
}
function walkable(col,row){if(state.bridge&&col<46)return [clamp(col,-72,45),162];col=clamp(col,43,354);const arc=Math.sqrt(1-((col-200)/169)**2);const low=col>94&&col<135?173:col>115&&col<197?150:col>250&&col<302?141:139;return [col,clamp(row,low,col>94&&col<135?178:151+arc*54)]}
function pointer(event){const col=event.clientX/innerWidth*width-left,row=event.clientY/innerHeight*height-topEdge;return hit(col,row)}
game.onpointermove=event=>{if(event.pointerType==='touch')return;const item=pointer(event);game.style.cursor=item?'pointer':'default';const bubble=find('bubble');bubble.style.display=item?.[0]?'block':'none';bubble.textContent=item?.[0]||'';bubble.style.left=clamp(event.clientX,76,innerWidth-76)+'px';bubble.style.top=Math.max(48,event.clientY-12)+'px'};
game.onpointerleave=()=>find('bubble').style.display='none';
game.onclick=event=>{find('bubble').style.display='none';pointer(event)?.[1]()};
const keys=new Set();let gust=0,nextSong=0,beat=0;
addEventListener('keydown',event=>{if(find('book').open)return;if(event.key.startsWith('Arrow')){event.preventDefault();route.length=0;keys.add(event.key)}if(!event.repeat&&/^[1-5]$/.test(event.key))action(+event.key-1)});
addEventListener('keyup',event=>keys.delete(event.key));addEventListener('resize',resize);addEventListener('blur',()=>{keys.clear();save()});addEventListener('pagehide',save);
function frame(stamp){
 requestAnimationFrame(frame);if(stamp-prev<1000/32)return;const elapsed=Math.min(.1,(stamp-prev)/1000);prev=stamp;clock+=elapsed;wind+=elapsed*gust;gust=Math.max(0,gust-elapsed*1.55);
 if(sound&&clock>nextSong){const pitch=[392,493.88,587,0,659,587,493.88,440,392,0,330,392,440,493.88,0,293.66][beat++%16];if(pitch)ding(pitch,0,1.4);nextSong=clock+.65}
 const was=Math.floor(state.time);state.time+=elapsed*1.5;if(state.time>=1440){state.time=0;state.day++}let changed=was!==Math.floor(state.time);
 state.plots.forEach((stage,index)=>{if(stage>2&&Date.now()>=stage){state.plots[index]=2;sprinkle(...places[index]);changed=true;save()}});if(changed)update();if(clock-lastSave>5){save();lastSave=clock}
 if(keys.size){const dx=Number(keys.has('ArrowRight'))-Number(keys.has('ArrowLeft')),dy=Number(keys.has('ArrowDown'))-Number(keys.has('ArrowUp'));if(dx)hero.flip=dx<0;[hero.col,hero.row]=walkable(hero.col+dx*elapsed*48,hero.row+dy*elapsed*37)}else if(route.length&&move(hero,route[0],elapsed*62))route.shift();
 if(clock>nextCat){goal=[[145,165],[177,183],[213,187],[226,151],[206,164],[169,159]][Math.floor(Math.random()*6)];nextCat=clock+5+Math.random()*3}move(cat,goal,elapsed*16);
 for(let index=particles.length-1;index>=0;index--){particles[index].age+=elapsed;if(particles[index].age>=1.35)particles.splice(index,1)}draw();
}
Promise.all(Object.entries(sources).map(async([key,url])=>{const bitmap=new Image();bitmap.src=url;await bitmap.decode();assets[key]=bitmap})).then(()=>{install();setupFestival();requestAnimationFrame(frame)});
