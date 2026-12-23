importScripts('route.js');
let busy=false;
const state=(text,busy)=>chrome.storage.session.set({state:{text,busy}});
async function readPost(expected){
  try {
  if(location.href!==expected) throw Error('页面已切换，请重新点击。');
  const id=location.pathname.match(/\/comments\/([a-z0-9]+)/i)?.[1];
  const resp=await fetch('/comments/'+id+'.json?raw_json=1',{credentials:'same-origin',redirect:'error',signal:AbortSignal.timeout(15000)});
  if(!resp.ok) throw Error('Reddit 返回 '+resp.status+'，未取得帖子信息。');
  const post=(await resp.json())?.[0]?.data?.children?.[0]?.data;
  if(!post || post.id!==id) throw Error('没有取得当前帖子的信息。');
  const original=post.crosspost_parent_list?.[0];
  const video=[post,original].flatMap(p=>[p?.secure_media?.reddit_video,p?.media?.reddit_video]).find(v=>v?.dash_url);
  if(!video) throw Error('帖子没有提供 Reddit 托管视频的 DASH 地址；可能是外链、图片或嵌入内容。');
  return {dash:video.dash_url,id};}catch(e){return {error:e.message}}
}
async function run(m){
  const current=await chrome.tabs.get(m.tab);
  if(current.url!==m.url) throw Error('页面已切换，请重新点击。');
  const route=mediaRoute(current.url);
  if(!route) throw Error('当前页面不是支持的 X 视频帖子、Reddit 帖子或 MP4。');
  if(route.type==='mp4'){
    await state('正在交给 Chrome 下载…',true);
    try {
      await chrome.downloads.download({url:current.url,filename:route.filename,conflictAction:'uniquify'});
    } catch {
      throw Error('Chrome 未能开始下载。请刷新播放页后重试。');
    }
    await state('已交给 Chrome 下载：'+route.filename+'。按 Ctrl+J 查看进度和实际保存位置。',false);
    return;
  }
  if(route.type==='x-post'){
    await state('正在下载 X 视频；可以关闭此弹窗。',true);
    return downloadNative({kind:'x-post',post:route.post,index:route.index});
  }
  await state('正在读取当前帖子…',true);
  const [frame]=await chrome.scripting.executeScript({target:{tabId:m.tab},func:readPost,args:[m.url]});
  if(!frame?.result) throw Error(frame?.error?.message||'读取帖子失败。请确认能在此页面播放视频，然后重试。');
  if(frame.result.error) throw Error(frame.result.error);
  await state('正在本机下载；可以关闭此弹窗。',true);
  return downloadNative(frame.result);
}
async function downloadNative(payload){
  const result=await new Promise((resolve,reject)=>{
    const port=chrome.runtime.connectNative('local.media_downloader.reddit');
    port.onMessage.addListener(reply=>{resolve(reply);port.disconnect()});
    port.onDisconnect.addListener(()=>reject(Error(chrome.runtime.lastError?.message||'本机组件连接已关闭。')));
    port.postMessage(payload);
  });
  if(!result.ok) throw Error(result.error);
  await state('已保存：'+result.path,false);
}
chrome.runtime.onMessage.addListener((m,s,reply)=>{
  if(s.url!==chrome.runtime.getURL('popup.html') || m.action!=='start') return;
  if(busy){reply({error:'已有下载正在进行。'});return;}
  busy=true;reply({ok:true});
  run(m).catch(e=>state('下载失败：'+e.message,false)).finally(()=>{busy=false});
});
chrome.storage.session.get('state').then(x=>{if(!busy && x.state?.busy) state('上次下载状态未确认，请检查下载目录。',false)});

