const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const code=name=>fs.readFileSync(path.join(__dirname,'../chrome',name),'utf8');
let calls=[],saved=[],injected=0,tabUrl='';
const api={tabs:{get:async()=>({url:tabUrl})},downloads:{download:async o=>{calls.push(o);return 1}},
   storage:{session:{get:async()=>({}),set:async o=>saved.push(o.state)}},
   scripting:{executeScript:async()=>{injected++;return [{result:{error:'fixture'}}]}},
   runtime:{onMessage:{addListener(){}}}};
const ctx=vm.createContext({URL,chrome:api,importScripts(){}});vm.runInContext(code('route.js')+code('worker.js'),ctx);
(async()=>{
for(const url of ['https://packaged-media.redd.it/sample/pb/m2-res_440p.mp4?m=DASHPlaylist.mpd&x=fixture','https://v.redd.it/sample/DASH_720.mp4']){
  tabUrl=url;await ctx.run({tab:1,url});assert.equal(calls.at(-1).url,url);assert.equal(calls.at(-1).filename,'Reddit-sample.mp4');assert.equal(saved.at(-1).busy,false);
}
for(const url of ['https://v.redd.it/sample/index.mpd','https://v.redd.it.example.org/a.mp4','https://www.reddit.com/r/threejs/','https://u:p@v.redd.it/a/b.mp4']) assert.equal(ctx.mediaRoute(url),null);
const jobs=[];api.runtime.connectNative=()=>{let callback;return {onMessage:{addListener(fn){callback=fn}},onDisconnect:{addListener(){}},postMessage(payload){jobs.push(payload);callback({ok:true,path:'sample.mp4'})},disconnect(){}}};
for(const [url,index] of [['https://x.com/harddeluxe/status/2135181755590357290/video/1','1'],['https://twitter.com/user/status/2135181755590357290/video/2?foo=1','2'],['https://x.com/i/web/status/2135181755590357290',null]]){
  tabUrl=url;await ctx.run({tab:1,url});assert.deepEqual(JSON.parse(JSON.stringify(jobs.at(-1))),{kind:'x-post',post:'2135181755590357290',index});
}
assert.equal(ctx.mediaRoute('https://x.com.example.org/u/status/123'),null);
assert.equal(injected,0);tabUrl='https://www.reddit.com/r/threejs/comments/abc/';await assert.rejects(ctx.run({tab:1,url:tabUrl}),/fixture/);assert.equal(injected,1);
await assert.rejects(ctx.run({tab:1,url:'https://v.redd.it/sample/old.mp4'}),/页面已切换/);
assert.equal(calls.length,2);assert(!JSON.stringify(saved).includes('x=fixture'));console.log('OK: direct MP4, original post route, query retention, status privacy, unsupported URLs, tab change.');
})().catch(e=>{console.error(e);process.exitCode=1});
