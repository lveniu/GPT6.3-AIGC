import {useEffect,useRef,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {Activity,Bookmark,BookmarkPlus,ChartNoAxesCombined,CheckCircle2,ChevronDown,Database,Download,FileSpreadsheet,FileText,FolderOpen,HardDrive,History,Menu,Plus,Power,RefreshCw,ShoppingBag,Table2,Trash2,UsersRound,X} from 'lucide-react'
import {api,defaultOptions,download,Library,Options,Result} from './model'
import {Modal} from './modal'
import {Importer} from './importer'
import {fromDrop,ReadSelection} from './files'
import {Controls,descriptorLabel} from './controls'
import {Results} from './results'
import './style.css'

function Brand(){
  return <div className="brand"><span><ChartNoAxesCombined/></span><div>趋势透镜<small>TRENDLENS</small></div></div>
}

function Report({result}:{result:Result}){
  const [options,set]=useState(result.options)
  return <main className="offline"><Brand/><div className="heading"><div><small>离线报告 · V{result.version.rev} · {result.version.stamp}</small><h1>{result.title}</h1>{descriptorLabel(result.descriptor)}</div>
    <b>{result.dates[0]} — {result.dates.at(-1)}</b></div>
    <Results result={result} options={options} update={patch=>set({...options,...patch})} offline/>
    <p>来源：{result.version.mapping.source||result.version.file} · 文件指纹：{result.version.hash}</p></main>
}

function App(){
  const [library,setLibrary]=useState<Library>()
  const [result,setResult]=useState<Result>()
  const [modal,show]=useState('')
  const [name,setName]=useState('')
  const [active,setActive]=useState('')
  const [dropped,setDropped]=useState<ReadSelection>()
  const [error,fail]=useState('')
  const [note,notify]=useState('')
  const [sidebar,expand]=useState(false)
  const [busy,setBusy]=useState(false)
  const generation=useRef(0)
  const close=()=>{show('');setDropped(undefined)}
  const message=(reason:unknown)=>fail((reason as Error).message)
  const options=result?.options
  const data=library?.datasets.find(item=>item.id===options?.dataset)
  async function query(next:Options,preset=''){
    const token=++generation.current
    setBusy(true);fail('');expand(false)
    try{
      const reply=await api('query',next)
      if(token===generation.current){setResult(reply);setActive(preset)}
    }catch(reason){message(reason)}finally{if(token===generation.current)setBusy(false)}
  }
  async function load(key?:string,duplicate=false,batch=false){
    const list:Library=await api('library')
    setLibrary(list)
    const entry=list.datasets.find(item=>item.id===(key||'population'))||list.datasets[0]
    const preset=list.presets.find(item=>item.title===active&&item.options.dataset===key)
    if(preset)await query(preset.options,preset.title)
    else await query(defaultOptions(entry))
    if(key&&!batch){notify(duplicate?'已打开已有数据，没有重复写入。':'已保存新的数据快照。');close()}
  }
  useEffect(()=>{
    load().catch(message)
    const timer=setInterval(()=>fetch('/alive').catch(()=>fail('本地服务已停止，请重新打开趋势透镜。')),30000)
    return ()=>clearInterval(timer)
  },[])
  useEffect(()=>{
    if(!note)return
    const timer=setTimeout(()=>notify(''),3200)
    return ()=>clearTimeout(timer)
  },[note])
  if(modal==='quit')return <main className="empty">本地服务已退出，可以关闭此页面。</main>
  if(!library||!data||!result||!options)return <main className="empty">{error||'正在打开本地数据…'}</main>
  const version=result.version
  function update(patch:Partial<Options>){query({...options!,...patch},active)}
  async function save(){
    const config={...options,rev:undefined,descriptor:result!.descriptor}
    if(!config.window){config.start=result!.dates[0];config.end=result!.dates.at(-1)}
    if(library!.presets.some(item=>item.title===name.trim())&&!confirm('替换同名模板？'))return
    setLibrary(await api('save',{name,options:config}));setActive(name.trim());notify('模板已保存，重新打开时使用最新版本。');close()
  }
  async function send(kind:string){
    const original=kind==='original'
    const blob=await api(original?'original':'export',original?{dataset:data!.id,rev:version.rev}:{options:{...options,rev:version.rev},kind},true)
    download(blob,original?version.file:data!.title+'-V'+version.rev+'-'+result!.dates.at(-1)+'.'+kind)
    close()
  }
  const icons:Record<string,typeof Table2>={population:UsersRound,birthrate:Activity,retail:ShoppingBag}
  return <div className={'app'+(sidebar?' expanded':'')} onDragOver={event=>event.preventDefault()} onDrop={event=>{
    event.preventDefault()
    if(!modal&&event.dataTransfer.types.includes('Files')){
      const read=fromDrop(event.dataTransfer)
      setDropped(()=>read);expand(false);show('import')
    }
  }}>
    {sidebar&&<div className="shade" onClick={()=>expand(false)}/>}
    <aside><Brand/><button className="new" onClick={()=>{expand(false);show('import')}}><Plus/>导入数据</button>
      <nav><h3><Database/>数据集 <small>{library.datasets.length}</small></h3>
        {library.datasets.map(item=>{const Icon=icons[item.id]||Table2;return <button key={item.id} title={item.title} className={item.id===data.id?'selected':''} onClick={()=>query(defaultOptions(item))}><Icon/><span>{item.title}</span></button>})}
        <h3><Bookmark/>分析模板 <small>{library.presets.length}</small></h3>
        {library.presets.map(item=><div className="preset" key={item.title}>
          <button className={active===item.title?'selected':''} onClick={()=>query(item.options,item.title)} title={item.title}><span>{item.title}</span></button>
          <button className="icon" title="删除模板" onClick={()=>{if(confirm('删除模板「'+item.title+'」？'))api('remove',{name:item.title}).then(setLibrary).catch(message)}}><Trash2/></button></div>)}
      </nav>
      <div className="asidefoot"><button title={library.path} onClick={()=>show('storage')}><HardDrive/>本地存储 <small>v1.1</small></button>
        <button title="退出本地服务" onClick={()=>{if(confirm('退出趋势透镜？已保存的数据将保留。'))api('quit').then(()=>show('quit')).catch(message)}}><Power/>退出程序</button></div>
    </aside>
    <main aria-busy={busy}>
      <div className="heading"><div><div className="eyebrow"><button className="icon mobile" onClick={()=>expand(true)}><Menu/></button>数据分析 <span>/</span> {result.descriptor[2]||result.descriptor[0]} <span>·</span> {result.descriptor[1]||'无单位'}</div>
        <div className="inline"><h1>{data.title}</h1><button className="version" onClick={()=>show('versions')}><History/>V{version.rev}<ChevronDown/></button></div>
      </div>
      <div className="actions"><button onClick={()=>show('refresh')}><RefreshCw/>刷新数据</button><button onClick={()=>{setName(active||data.title+' · 对比');show('save')}}><BookmarkPlus/>保存模板</button><button className="primary" onClick={()=>show('export')}><Download/>导出报告<ChevronDown/></button></div></div>
      {error&&<div className="warn inline" role="alert">{error}<button className="icon push" onClick={()=>fail('')}><X/></button></div>}
      <Controls {...{data,result,options,update}}/>
      <Results result={result} options={options} update={update} key={JSON.stringify(options)}/>
      <div className="source">{version.mapping.source||version.file}　·　导入于 {version.stamp}</div>
    </main>
    {note&&<div className="toast"><CheckCircle2/>{note}</div>}
    {['refresh','import'].includes(modal)&&<Importer target={modal==='refresh'?data:undefined} initial={dropped} close={close} complete={load}/>}
    {modal==='save'&&<Modal title="保存分析模板" close={close}>
      <label>模板名称<input autoFocus value={name} onChange={event=>setName(event.target.value)}/></label>
      <p className="hint">{data.title} · {options.window?'最近 '+options.window+' 个周期':'固定 '+result.dates[0]+' — '+result.dates.at(-1)}<br/>保存指标、对象范围、筛选条件和图表。打开时根据最新快照重新计算，不固定命中名单。</p>
      <footer><button className="primary" disabled={!name.trim()} onClick={()=>save().catch(message)}>确认保存</button></footer></Modal>}
    {modal==='versions'&&<Modal title="数据版本" close={close}>{data.versions.map(item=><button key={item.rev} className="option" onClick={()=>{query(defaultOptions(data,item));close()}}><History/><span>V{item.rev} · {item.file}<small>{item.stamp} · SHA-256 {item.hash.slice(0,12)}…</small></span>{item.rev===version.rev&&<CheckCircle2/>}</button>)}</Modal>}
    {modal==='storage'&&<Modal title="本地存储" close={close}><p>{library.path}</p><p>原文件、版本和分析模板存放在 trendlens.duckdb 中。请先退出程序，再备份整个目录。</p></Modal>}
    {modal==='export'&&<Modal title="导出报告" close={close}>
      <p>当前筛选 · {result.rows.length} 个对象 · {result.dates.length} 期 · V{version.rev}</p>
      <button className="option" onClick={()=>send('xlsx').catch(message)}><FileSpreadsheet/><span>Excel 工作簿<small>区间对比、逐期明细、来源与口径</small></span></button>
      <button className="option" onClick={()=>send('html').catch(message)}><FileText/><span>离线 HTML 报告<small>可切换图表、排序和查看原始记录</small></span></button>
      <button className="option" onClick={()=>send('original').catch(message)}><FolderOpen/><span>原始文件<small>{version.file} · 完整快照，不受筛选限制</small></span></button>
    </Modal>}
  </div>
}

const report=(window as Window & {REPORT?:Result}).REPORT
createRoot(document.getElementById('root')!).render(report?<Report result={report}/>:<App/>)
