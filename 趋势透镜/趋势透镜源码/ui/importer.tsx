import {useEffect,useRef,useState} from 'react'
import {ChevronRight,FileUp,FolderOpen} from 'lucide-react'
import {Dataset} from './model'
import {Modal} from './modal'
import {FileEditor} from './file-editor'
import {BatchImport} from './batch-import'
import {accept,fromDrop,fromPicker,ReadSelection,Selection} from './files'

type ImportProps={target?:Dataset;initial?:ReadSelection;close:()=>void;complete:(key:string,duplicate:boolean,batch?:boolean)=>Promise<void>}

export function Importer({target,initial,close,complete}:ImportProps){
  const folderInput=useRef<HTMLInputElement>(null)
  const controller=useRef(new AbortController())
  const [selection,setSelection]=useState<Selection>()
  const [error,fail]=useState('')
  const [busy,setBusy]=useState(false)
  async function choose(read:ReadSelection){
    setBusy(true);fail('')
    try{
      const result=await read(controller.current.signal)
      if(target&&(result.folder||result.files.length>1))throw Error('刷新数据仅支持一个完整快照。要导入多个文件，请使用「导入数据」。')
      if(!result.files.length)throw Error('没有找到文件，请重新选择。')
      setSelection(result)
    }catch(reason){fail((reason as Error).message)}finally{setBusy(false)}
  }
  useEffect(()=>{
    if(initial)choose(initial)
    return ()=>controller.current.abort()
  },[])
  function pick(input:HTMLInputElement,folder=false){
    if(input.files?.length)choose(async()=>fromPicker(input.files!,folder))
    input.value=''
  }
  const back=()=>setSelection(undefined)
  if(selection){
    if(selection.folder||selection.files.length>1){
      return <BatchImport selection={selection} back={back} close={close} refresh={key=>complete(key,false,true)}/>
    }
    const item=selection.files[0]
    if(item.file)return <FileEditor file={item.file} target={target} back={back} close={close} complete={complete}/>
  }
  return <Modal title={target?'刷新数据 · '+target.title:'导入数据'} close={close}>
    <div onDragOver={event=>event.preventDefault()} onDrop={event=>{
      event.preventDefault();event.stopPropagation()
      if(!busy)choose(fromDrop(event.dataTransfer))
    }}>
      <label className="drop"><FileUp/><b>{busy?'正在读取文件…':target?'选择一份完整快照':'拖入文件或文件夹'}</b>
        <small>Excel · CSV · TSV · JSON　每个文件不超过 16 MB</small>
        <span>{target?'点击选择文件':'点击选择文件，支持多选'}</span>
        <input hidden type="file" multiple={!target} accept={accept} disabled={busy} onChange={event=>pick(event.currentTarget)}/>
      </label>
      {!target&&<>
        <input hidden type="file" ref={folderInput} {...{webkitdirectory:''}} onChange={event=>pick(event.currentTarget,true)}/>
        <button className="option folder-pick" disabled={busy} onClick={()=>folderInput.current?.click()}>
          <FolderOpen/><span>导入文件夹<small>包含子目录，先预览再勾选，不覆盖已有数据</small></span><ChevronRight className="push"/>
        </button>
      </>}
    </div>
    {error&&<p className="warn" role="alert">{error}</p>}
    <footer><button onClick={close}>取消</button></footer>
  </Modal>
}
