let festival=state.voyage??true;
let wishStart=-100,affectionStart=-100;
const boat={col:0,row:0,span:0};
function selectView(active,remember=true){
 festival=active;
 if(remember){state.voyage=active;save()}
 document.body.classList.toggle('festive',active);
 find('festival').setAttribute('aria-pressed',String(active));
 find('festivalLabel').textContent=active?'返回日常':'星鲸巡游';
 find('festival').title=active?'退出星鲸巡游，回到原来的时辰':'和小橘一起去看星鲸';
 find('time').title=active?'星鲸巡游 · 点击切换时段':'切换早晨、黄昏和夜晚';
 if(!active)wishStart=-100;
 resize();update();draw();
}
function setupFestival(){
 find('emblem').src=sources.whale;
 find('festival').onclick=()=>{selectView(!festival);if(festival){ding(392);ding(587,.18);ding(784,.31)}};
 for(const control of ['time','weather'])find(control).addEventListener('click',()=>{if(festival)selectView(false)},true);
 selectView(festival,false);
}
function wish(){
 wishStart=clock;[392,587,659,784,988,1175,1568].forEach((pitch,index)=>ding(pitch,index*.15,1.5));
}
function starfall(){
 const elapsed=clock-wishStart;
 if(elapsed>9)return;
 for(let item=0;item<54;item++){
  const progress=(elapsed-item*.112)/(1.15+item%9*.14);
  if(progress<0||progress>1)continue;
  const col=mod(item*81.3+width*.33,width*1.34)-progress*width*.32;
  const row=(progress*.45-.05)*height+sin(item*17)*height*.12;
  const tone=['#fff8bf','#ffd2d5','#bdfff8'][item%3];
  const length=18+item%11*2;
  for(let segment=0;segment<length;segment++){
   ctx.globalAlpha=(1-segment/length)*sin(progress*Math.PI);
   fine(col+segment*.9,row-segment*.9*height*.45/(width*.32),3,2,tone)
  }
  ctx.globalAlpha=sin(progress*Math.PI);twinkle(col,row,3,tone);halo(col,row,7,'#fff8a788');
 }ctx.globalAlpha=1;
}
function whale(){
 const span=Math.min(200,width*.41,height*.49),factor=span/330;
 const col=width*.5-span/2-sin(clock*.15)*Math.min(width*.14,62);
 const row=(topEdge+51)*.49-span*.21+sin(clock*1.25)*3;
 boat.col=col;boat.row=row;boat.span=span;
 const pulse=clock-wishStart;
 function lift(offset){return (offset<145?0:Math.pow((offset-145)/185,1.6)*(sin(clock*1.6-offset*.013)*13+cos(clock*.7)*4))*factor}
 for(let index=0;index<78;index++){
   const age=mod(clock*.24+index*.483,1);const place=col+span*.86+age*106,depth=row+span*.17+sin(age*5+index*31)*age*24+sin(index*11)*6;
   ctx.globalAlpha=1-age;twinkle(place,depth,index%6?1:3,index%3?'#8affff':'#fff4ba');
 }ctx.globalAlpha=1;
 const light=col+110*factor,beacon=row+11*factor;
 ctx.save();ctx.translate(light,beacon);ctx.rotate(-.12+sin(clock*.8)*.12);
 const beam=ctx.createLinearGradient(-115,0,0,0);beam.addColorStop(0,'#fff0ae00');beam.addColorStop(1,'#ffe09780');ctx.fillStyle=beam;ctx.beginPath();ctx.moveTo(-2,-1);ctx.lineTo(-116,-17);ctx.lineTo(-116,8);ctx.lineTo(-2,1);ctx.fill();ctx.restore();
 ctx.save();ctx.translate(round(col*2)/2,round(row*2)/2);ctx.scale(factor,factor);
 for(let offset=0;offset<330;offset+=3)ctx.drawImage(assets.whale,offset,0,3,148,offset,round(lift(offset)/factor),3,148);
 ctx.restore();halo(light,beacon,16+sin(clock*2)*3,'#ffdf6bca');
 if(pulse<5){for(let item=0;item<9;item++){
   const phase=mod(pulse*.55+item*.1,1);ctx.globalAlpha=1-phase;twinkle(col+span*(.18+phase*.19)+7*sin(item*3),row+span*.21-phase*39,4,'#fff6ab');ctx.globalAlpha=1;
 }}
}
function paperLight(col,row,scale){
 ctx.save();ctx.translate(round(col*2)/2,round(row*2)/2);ctx.scale(scale,scale);
 halo(0,0,13,'#ffa13094');box(-3,-4,7,9,'#aa3b37');box(-4,-3,9,7,'#ed6033');box(-3,-3,7,6,'#ff9b38');box(-2,-2,5,5,'#ffe480');box(-1,-2,3,4,'#fff9ae');box(-2,-5,5,1,'#f1a447');box(-2,4,5,1,'#692d42');box(0,5,1,3,'#ffb938');ctx.restore();
}
function nightSky(){
 blit('nebula',0,0,width,height);
 const moonCol=width*.79,moonRow=height*(innerWidth<650?.31:.222);
 halo(moonCol,moonRow,63,'#ffffa88a');oval(moonCol,moonRow,20,20,'#fff6c0');oval(moonCol,moonRow,19,19,'#fffada');
 for(let item=0;item<24;item++){
  const angle=item*19.2,span=Math.sqrt(mod(item*.583,1))*16;
  oval(moonCol+cos(angle)*span,moonRow+sin(angle)*span,1+item%4,1+item%3,'#f3cf9e49')
 }
 for(let item=0;item<150;item++){
  const col=mod(item*48.31,width),row=mod(item*53.1,height*.46);
  const spark=sin(clock*1.68+item*15.76);ctx.globalAlpha=.52+spark*.46;
  if(spark>.6)twinkle(col,row,2+item%3,'#fffad0');else fine(col,row,2,2,'#c4ffff');
 }ctx.globalAlpha=1;
 for(let layer=0;layer<3;layer++){
  const span=132+layer*85;const total=Math.ceil(width/span)+3;
  for(let item=0;item<total;item++){
   const col=mod(item*span+clock*(1.7+layer*.34)+layer*33,span*total)-span*1.6;
   const row=height*(.38+layer*.22)+sin(item*1.23+layer)*29;
   ctx.globalAlpha=[.26,.46,.5][layer];blit('bluecloud'+item%3,col,row,span*1.5,span*.61);
  }
 }ctx.globalAlpha=1;
 for(const [col,row,scale,variant] of [[.08,.45,.84,0],[.904,.38,.55,1],[.865,.60,1,0],[.176,.276,.45,1]]){
  const center=width*col,depth=height*row+sin(clock*.4+col*11)*2;ctx.globalAlpha=.86;blit('blueisle'+variant,center-scale*52,depth-scale*62,104*scale,112*scale);ctx.globalAlpha=1;
  for(let item=0;item<6;item++){const place=center+(item-3)*scale*8;fine(place,depth,3,2,'#ffe28d');halo(place,depth,5,'#ffbb506b')}
 }
 for(let index=0;index<17;index++){
  const col=(index%2?width*.77:0)+width*.21*mod(index*.413,1)+sin(clock*.38+index*3.1)*7;
  const row=height*(.92-mod(index*.177+clock*(.009+index%5*.001),.77));
  paperLight(col,row,.35+index%4*.13)
 }
 starfall();whale();
}
function sparklers(){
 for(const [start,depth,end,finish,sag,count] of [[58,134,125,123,11,9],[193,131,250,114,13,8],[294,115,350,149,6,7],[91,167,134,167,3,6]]){
  const at=progress=>depth+(finish-depth)*progress+sin(progress*Math.PI)*sag;
  for(let place=start;place<=end;place+=.5)fine(place,at((place-start)/(end-start)),1,2,'#603652');
  for(let index=0;index<=count;index++){
   const col=start+(end-start)*index/count,row=at(index/count);const shade=['#ffca5c','#ff8b92','#65ffdc','#fff4a7'][index%4];
   fine(col,row,1,5,'#64364a');halo(col,row+2.5,7+sin(clock*2+col)*1.3,shade+'87');fine(col-1,row+2,5,5,shade);fine(col-.5,row+2.5,3,2,'#ffffdb');
  }
 }
 for(const [col,row] of [[94,159],[134,159],[239,154],[311,148],[207,129],[58,146],[337,149]]){fine(col,row-7,1,13,'#48293f');paperLight(col,row,.79)}
 for(let index=0;index<36;index++){
  const col=113+mod(index*37.23+clock*2,24),row=199+mod(index*12.21+clock*14,77);ctx.globalAlpha=.85-(row-199)/100;
  if(sin(index*8+clock*3)>.46)twinkle(col,row,2,'#ecffff');
 }ctx.globalAlpha=1;
}
function blossoms(){
 const span=Math.min(width*(innerWidth<650?.41:.245),157),rise=span*.7;
 for(const side of [-1,1]){
  ctx.save();ctx.translate(side<0?0:width,height);ctx.rotate(sin(clock*.65+side)*.012);
  ctx.globalAlpha=festival?.98:.92;blit(side<0?'leftBloom':'rightBloom',side<0?-span*.18:-span*.85,-rise*.90,span,rise);ctx.restore();
 }
 for(let index=0;index<40;index++){
   const place=mod(index*53.73+clock*(3+index%6),width),depth=mod(index*64.39+clock*(4+index%7)+cos(clock*1.4+index)*3,height);
   const size=1.6+sin(clock*3+index*41)*1.2;
   fine(place,depth,round(size*2),2,'#ff96af');fine(place+.5,depth-.5,round(size),2,'#ffdfc8');
 }
}
function actorFrame(actor,walking){
 const isHero=actor===hero,petting=clock-affectionStart<2.4&&!isHero;
 const size=isHero?28:26,frame=isHero&&!walking?0:Math.floor(clock*(walking?9:3.4))%8;
 const bob=petting?Math.max(0,sin((clock-affectionStart)*7))*3:walking?Math.abs(sin(clock*11))*1.4:sin(clock*2.8)>.76?.5:0;
 const place=round(actor.col*2)/2,depth=round((actor.row-(isHero?11:6)-bob)*2)/2;
 oval(place,actor.row,isHero?8:7,2,'#37244765');ctx.save();ctx.translate(place,depth);if(isHero?actor.flip:!actor.flip)ctx.scale(-1,1);
 ctx.drawImage(assets.stride,frame*48,isHero?0:48,48,48,-size/2,-size/2,size,size);ctx.restore();
}
