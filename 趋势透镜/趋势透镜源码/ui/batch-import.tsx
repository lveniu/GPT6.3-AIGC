import {useEffect,useMemo,useState} from 'react'
import {CheckCircle2,FolderOpen} from 'lucide-react'
import {api,format,Mapping} from './model'
import {Modal} from './modal'
import {FileEditor,Preview} from './file-editor'
import {readIndex,scan,Selection,Source,uploadFile} from './files'

type Row=Source&{title:string;mapping?:Mapping;diff?:Preview;selected:boolean;issue?:'同批重复'|'同批重名';saved?:boolean}
type BatchProps={selection:Selection;back:()=>void;close:()=>void;refresh:(key:string)=>Promise<void>}
type Progress={current:number;total:number;path:string}
const ready=(row:Row)=>!!row.diff&&!row.diff.duplicate&&!row.error&&!row.issue&&!row.saved
const duplicate=(row:Row)=>row.diff?.duplicate||row.issue==='同批重复'
const failed=(row:Row)=>row.error||row.issue==='同批重名'

function reconcile(rows:Row[]){
  const fingerprints=new Set<string>(),titles=new Set<string>()
  const next=rows.map(row=>({...row}))
  for(const row of [...next.filter(item=>item.selected),...next.filter(item=>!item.selected)]){
    delete row.issue
    if(!ready(row))continue
    const fingerprint=row.diff!.hash+JSON.stringify(row.mapping)
    if(fingerprints.has(fingerprint))row.issue='同批重复'
    else if(titles.has(row.title))row.issue='同批重名'
    if(row.issue)row.selected=false
    if(row.selected){fingerprints.add(fingerprint);titles.add(row.title)}
  }
  return next
}

async function preview(item:Source,signal:AbortSignal):Promise<Row>{
  const row:Row={...item,title:item.title||item.path.split('/').at(-1)!.replace(/\.[^.]+$/,''),selected:false}
  if(!item.file)return row
  try{
    const payload=await uploadFile(item.file)
    if(signal.aborted)return row
    const {mapping}=await api('describe',payload)
    row.mapping=mapping
    if(signal.aborted)return row
    const diff:Preview=await api('preview',{...payload,title:row.title,mapping})
    row.diff=diff;row.selected=!diff.duplicate
  }catch(reason){row.error=(reason as Error).message}
  return row
}

function status(row:Row,done:boolean){
  if(row.saved)return '已导入'
  if(row.error)return row.error
  if(row.issue==='同批重名')return '同批重名，请调整名称'
  if(row.issue)return row.issue
  if(row.diff?.duplicate)return '库中已有'
  return row.selected?'待导入':done?'已跳过':'未选择'
}

export function BatchImport({selection,back,close,refresh}:BatchProps){
  const {files,index}=useMemo(()=>scan(selection),[selection])
  const [indexed,setIndexed]=useState(!!index)
  const [rows,setRows]=useState<Row[]>([])
  const [editing,edit]=useState<Row>()
  const [stage,change]=useState<'preview'|'review'|'saving'|'done'>('preview')
  const [progress,report]=useState<Progress>()
  const [error,fail]=useState('')
  const reviewing=stage==='review',saving=stage==='saving',done=stage==='done'

  useEffect(()=>{
    const controller=new AbortController()
    const {signal}=controller
    async function inspect(){
      const queue=indexed&&index?await readIndex(index,files):files
      if(!queue.length)throw Error('未找到支持的数据文件。已忽略临时文件、清单和其他格式。')
      const results:Row[]=[]
      for(const item of queue){
        if(signal.aborted)return
        report({current:results.length+1,total:queue.length,path:item.path})
        results.push(await preview(item,signal))
      }
      if(!signal.aborted)setRows(reconcile(results))
    }
    inspect().catch(reason=>{if(!signal.aborted)fail((indexed?'清单读取失败：':'')+reason.message)})
      .finally(()=>{if(!signal.aborted){report(undefined);change('review')}})
    return ()=>controller.abort()
  },[files,index,indexed])

  function toggleIndex(){
    change('preview');setRows([]);fail('');setIndexed(!indexed)
  }
  const picked=rows.filter(row=>row.selected&&ready(row))
  const counted=done?rows.filter(row=>row.saved):picked
  const eligible=rows.filter(ready)
  const all=eligible.length>0&&eligible.length===picked.length
  const duplicateCount=rows.filter(duplicate).length
  const failures=rows.filter(failed).length
  function select(checked:boolean,only?:Row){
    setRows(reconcile(rows.map(row=>ready(row)&&(!only||only===row)?{...row,selected:checked}:row)))
  }
  function apply(title:string,mapping:Mapping,diff:Preview){
    setRows(reconcile(rows.map(row=>row===editing?{...row,title,mapping,diff,error:undefined,selected:!diff.duplicate}:row)))
    edit(undefined)
  }
  async function submit(){
    change('saving')
    let first='',existing=''
    const results=rows.slice()
    for(const [position,row] of picked.entries()){
      report({current:position+1,total:picked.length,path:row.path})
      const index=rows.indexOf(row)
      try{
        const payload=await uploadFile(row.file!)
        const diff:Preview=await api('commit',{...payload,mapping:row.mapping,title:row.title})
        results[index]={...row,selected:false,saved:!diff.duplicate,diff}
        if(diff.duplicate)existing||=diff.dataset
        else first||=diff.dataset
      }catch(reason){results[index]={...row,selected:false,error:(reason as Error).message}}
    }
    setRows(results);report(undefined)
    try{if(first||existing)await refresh(first||existing)}
    catch(reason){fail('列表刷新失败，请重新打开页面：'+(reason as Error).message)}
    finally{change('done')}
  }
  if(editing?.file)return <FileEditor file={editing.file} back={()=>edit(undefined)} close={()=>edit(undefined)}
    review={{title:editing.title,mapping:editing.mapping,apply}}/>
  return <Modal title={done?'批量导入结果':'批量导入'} close={close} wide locked={saving}>
    <div className="batch-head">
      <div><b><FolderOpen/>{selection.folder||'多个文件'}</b>
        <small>{indexed?'按「批量导入.json」选择文件和名称，不执行清单任务。':`扫描 ${selection.files.length} 个文件，匹配 ${files.length} 个。包含子目录，不拼接。`}</small>
      </div>
      {index&&reviewing&&<button onClick={toggleIndex}>{indexed?'扫描全部文件':'按清单选择'}</button>}
    </div>
    {(stage==='preview'||saving)?<div className="batch-progress" role="status">
      <b>{saving?'正在保存':'正在预览'} {progress&&`${progress.current} / ${progress.total}`}</b>
      <progress max={progress?.total} value={progress?.current}/><small>{progress?.path||'正在读取列表…'}</small>
    </div>:rows.length>0&&<>
      <div className="batch-count" aria-live="polite"><strong>{done?'已导入':'已选'} {counted.length} / {rows.length}</strong>
        <span>有效值 {format(counted.reduce((sum,row)=>sum+row.diff!.valid,0))}</span>
        <span>空值 {format(counted.reduce((sum,row)=>sum+row.diff!.blanks,0))}</span>
        <span>重复 {duplicateCount}</span><span className={failures?'negative':''}>{done?'失败':'需处理'} {failures}</span>
        {done&&<span>跳过 {rows.length-counted.length-duplicateCount-failures}</span>}
      </div>
      <div className="batch-list">
        <div className="batch-row batch-label">
          <span>{reviewing&&<input aria-label="全选可导入文件" type="checkbox" checked={all} disabled={!eligible.length} onChange={event=>select(event.target.checked)}/>}</span>
          <span>数据集 / 文件路径</span><span>有效值 / 空值</span><span>状态</span><span/>
        </div>
        {rows.map((row,position)=><div className="batch-row" key={position}>
          <span>{done?row.saved&&<CheckCircle2 className="positive"/>:<input type="checkbox" aria-label={row.path} checked={row.selected} disabled={!ready(row)} onChange={event=>select(event.target.checked,row)}/>}</span>
          <div><b>{row.title}</b><small>{row.path}</small></div>
          <span>{row.diff?`${format(row.diff.valid)} / ${format(row.diff.blanks)}`:'—'}</span>
          <span className={failed(row)?'negative':row.saved||row.selected?'positive':'muted'}>{status(row,done)}</span>
          <span>{reviewing&&row.mapping&&<button aria-label={'调整 '+row.path} onClick={()=>edit(row)}>调整</button>}</span>
        </div>)}
      </div>
    </>}
    {error&&<p role="alert" className="warn">{error}</p>}
    <footer className="batch-foot">
      <small>{done?'仅保存成功的文件，未覆盖已有数据。':saving?'请勿关闭页面，已完成的文件将保留。':'每个文件生成一个数据集，确认后才保存。'}</small>
      {!saving&&<button onClick={done?close:back}>{done?'完成':stage==='preview'?'取消预览':'重新选择'}</button>}
      {reviewing&&<button className="primary" disabled={!picked.length} onClick={submit}>确认导入 {picked.length} 个文件</button>}
    </footer>
  </Modal>
}
