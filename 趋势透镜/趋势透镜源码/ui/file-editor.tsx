import {useEffect,useState} from 'react'
import {ArrowRight} from 'lucide-react'
import {api,Dataset,Mapping} from './model'
import {Modal} from './modal'
import {uploadFile} from './files'

type Description={columns:string[];sheets:string[];size:number;preview:string[][];mapping:Mapping}
export type Preview={dataset:string;hash?:string;duplicate?:boolean;valid:number;blanks:number;duplicates:number}
type EditorProps={file:File;back:()=>void;close:()=>void}&(
  {target?:Dataset;complete:(key:string,duplicate:boolean)=>Promise<void>;review?:never}|
  {target?:never;complete?:never;review:{title:string;mapping?:Mapping;apply:(title:string,mapping:Mapping,diff:Preview)=>void}}
)
const labels:Record<string,string>={time:'时间',entity:'对象',value:'数值',metricCol:'指标列',unitCol:'单位列',scopeCol:'口径列',sourceCol:'来源列',denominator:'分母列',metric:'指标',unit:'单位',scope:'统计口径',source:'来源',times:'时间列',layout:'结构',header:'表头行',sheet:'工作表'}
const diffNames:Record<string,string>={added:'新增',revised:'修订',removed:'缺失'}

export function FileEditor({file,target,close,back,complete,review}:EditorProps){
  const last=target?.versions[0]
  const [upload,setUpload]=useState({filename:'',data:''})
  const [info,describe]=useState<Description>()
  const [map,setMap]=useState<Mapping>({header:1,times:[]})
  const [title,setTitle]=useState(target?.title||review?.title||file.name.replace(/\.[^.]+$/,''))
  const [diff,setDiff]=useState<any>()
  const [error,fail]=useState('')
  const [busy,setBusy]=useState(false)
  const [header,setHeader]=useState(1)
  const [notice,notify]=useState('')
  const patch=(key:string,value:any)=>setMap(old=>({...old,[key]:value}))
  const payload={...upload,mapping:map,title,dataset:target?.id,expected:last?.rev}
  async function task(action:()=>Promise<unknown>){
    setBusy(true);fail('')
    try{await action()}catch(reason){fail((reason as Error).message)}finally{setBusy(false)}
  }
  async function inspect(file=upload,sheet='',line=1){
    const data:Description=await api('describe',{...file,sheet,header:line})
    const fresh=data.mapping
    const old=last?.mapping
    const next={...fresh}
    notify('')
    if(old){
      for(const key of ['metric','unit','scope','source'])next[key]=old[key]
      const mismatch=[]
      for(const key of ['entity','value','time','metricCol','scopeCol','unitCol','sourceCol','denominator']){
        if(old[key]&&data.columns.includes(old[key]))next[key]=old[key]
        else if(old[key])mismatch.push(old[key])
      }
      if(mismatch.length)notify('原列未找到：'+mismatch.join('、')+'。请核对新映射后再预览。')
    }
    describe(data);setHeader(line);setMap(next);setUpload(file)
    return data
  }
  useEffect(()=>{
    task(async()=>{
      const payload=await uploadFile(file)
      if(review?.mapping){
        await inspect(payload,review.mapping.sheet,review.mapping.header)
        setMap(review.mapping)
        return
      }
      const source=await inspect(payload)
      if(last){
        if(source.sheets.includes(last.mapping.sheet)&&(last.mapping.sheet!==source.sheets[0]||last.mapping.header!==1)){
          await inspect(payload,last.mapping.sheet,last.mapping.header)
        }
      }
    })
  },[])
  function dropdown(key:string,hint:string){
    return <label>{labels[key]}<select value={map[key]||''} onChange={event=>patch(key,event.target.value)}><option value="">{hint}</option>{info!.columns.map(col=><option key={col}>{col}</option>)}</select></label>
  }
  function submit(){
    task(async()=>{
      if(!diff){setDiff(await api('preview',payload));return}
      if(review){review.apply(title.trim(),map,diff);return}
      const result=diff.duplicate?diff:await api('commit',payload)
      await complete(result.dataset,!!result.duplicate)
    })
  }
  return <Modal title={review?'调整文件':target?'刷新数据 · '+target.title:'导入数据'} close={close} wide={!!info} locked={busy&&!!diff}>
    {!info?<p>{busy?'正在读取：': '文件：'}{file.name}</p>
    :diff?<>
      <p><b>{title}</b>　{upload.filename}　·　{diff.valid} 个有效值，{diff.blanks} 个空值，{diff.duplicates} 条重复</p>
      {diff.duplicate?<p className="hint">文件和映射均已存在，不会重复导入。</p>:<>
        <p className="hint">{review?'应用后返回批量预览，确认整批导入时才保存。':target?'按完整快照替换，不会拼接。缺失项不会带入新版本，旧版可回看。':'确认后将原始文件和数据保存到本机。'}</p>
        {diff.changed.length>0&&<p className="warn">映射变更：{diff.changed.map((key:string)=>labels[key]||key).join('、')}</p>}
        {Object.entries(diffNames).map(([key,name])=><details key={key} open={key!=='added'&&!!diff[key]}><summary>{name} {diff[key]} 条</summary>
          {diff[key]>0&&<><small>最多展示前 10 条</small>{diff.examples[key].map((row:any[],index:number)=><p key={index}>{[row[4],row[5],row[0],row[2],row[1]].filter(Boolean).join(' · ')} ： {row[6]??'—'} → {row[7]??'—'}</p>)}</>}
        </details>)}
      </>}
    </>:<fieldset disabled={busy}>
      <div className="fields"><label>数据集名称<input value={title} disabled={!!target} onChange={event=>setTitle(event.target.value)}/></label>
        <label>工作表<select value={map.sheet} onChange={event=>task(()=>inspect(upload,event.target.value,1))}>{info.sheets.map(sheet=><option key={sheet}>{sheet}</option>)}</select></label>
        <label>表头行<div className="inline"><input type="number" min="1" value={header} onChange={event=>setHeader(+event.target.value)}/><button onClick={()=>task(()=>inspect(upload,map.sheet,header))}>应用</button></div></label>
        <label>表格结构<select value={map.layout} onChange={event=>setMap({...map,layout:event.target.value,denominator:''})}><option value="long">长表 · 时间逐行</option><option value="wide">宽表 · 时间横排</option></select></label></div>
      <p>{upload.filename} · {info.size} 行 · 仅预览前 6 行</p>
      <div className="scroll preview"><table><thead><tr>{info.columns.map(col=><th key={col}>{col}</th>)}</tr></thead><tbody>{info.preview.map((row,index)=><tr key={index}>{row.map((value,pos)=><td key={pos}>{value}</td>)}</tr>)}</tbody></table></div>
      {notice&&<p className="warn">{notice}</p>}
      <div className="fields">{dropdown('entity','单一对象 · 整体')}
        {map.layout==='long'&&<>{dropdown('time','请选择时间列')}{dropdown('value','请选择数值列')}{dropdown('denominator','不计算比率')}</>}
        {['metric','unit','scope','source'].map(key=><label key={key}>{labels[key]}<input placeholder={key==='unit'?'如：人、万元、‰':'可手动指定'} value={map[key]} disabled={!!map[key+'Col']||!!map.denominator&&key==='unit'} onChange={event=>patch(key,event.target.value)}/></label>)}
      </div>
      {map.denominator&&<p className="hint">按数值 ÷ 分母 × 100 计算百分比；空值和零分母留空。</p>}
      {map.layout==='wide'&&<details open><summary>时间列 · 已选 {map.times.length} 列</summary><div className="checks">{info.columns.filter(col=>col!==map.entity).map(col=><label key={col}><input type="checkbox" checked={map.times.includes(col)} onChange={event=>patch('times',event.target.checked?[...map.times,col]:map.times.filter(item=>item!==col))}/>{col}</label>)}</div></details>}
      <details open={!!(map.metricCol||map.unitCol||map.scopeCol||map.sourceCol)}><summary>按表中字段区分指标、单位和口径</summary><div className="fields">{['metricCol','unitCol','scopeCol','sourceCol'].map(key=><div key={key}>{dropdown(key,'使用手动指定')}</div>)}</div></details>
    </fieldset>}
    {error&&<p className="warn" role="alert">{error}</p>}
    <footer><button disabled={busy} onClick={()=>{fail('');diff?setDiff(undefined):back()}}>{diff?'返回映射':review?'返回列表':'重选文件'}</button>
      {info&&<button className="primary" disabled={busy||header!==map.header} onClick={submit}>{busy?'处理中…':!diff?'预览变更':review?'应用到列表':diff.duplicate?'打开已有数据':'确认保存 V'+diff.rev}<ArrowRight/></button>}</footer>
  </Modal>
}
