const msg=document.querySelector('#msg'), go=document.querySelector('#go');
function render(s) { msg.textContent=s?.text || ''; go.disabled=!!s?.busy; }
chrome.storage.session.get('state').then(x=>render(x.state));
chrome.storage.onChanged.addListener(c=>{if(c.state) render(c.state.newValue)});
go.onclick=async()=>{
  go.disabled=true;
  try {
    const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
    if(!tab?.id || !mediaRoute(tab.url)) throw Error('请打开 X 视频帖子、Reddit 帖子或 Reddit MP4 播放页。');
    const r=await chrome.runtime.sendMessage({action:'start',tab:tab.id,url:tab.url});
    if(r?.error) throw Error(r.error);
  } catch(e) { render({text:e.message}); }
};