export type Source = {path:string;file?:File;error?:string;title?:string}
export type Selection = {folder?:string;files:Source[]}
const extensions=['.xlsx','.xls','.csv','.tsv','.json']
export const accept=extensions.join(',')
const manifest='批量导入.json'

export function checkFile(file:File){
  if(!file.size)throw Error('文件为空。')
  if(file.size>16*1024*1024)throw Error('单文件不能超过 16 MB。')
}

export async function uploadFile(file:File){
  checkFile(file)
  const data=await new Promise<string>((resolve,reject)=>{
    const reader=new FileReader()
    reader.onload=()=>resolve(String(reader.result).split(',')[1])
    reader.onerror=()=>reject(reader.error||Error('无法读取文件。'))
    reader.readAsDataURL(file)
  })
  return {filename:file.name,data}
}

export function fromPicker(files:FileList,folder=false):Selection{
  const root=folder?files[0]?.webkitRelativePath.split('/')[0]:undefined
  if(folder&&!root)throw Error('未读到目录，请选择非空文件夹，或改用拖放。')
  return {folder:root,files:Array.from(files,file=>({file,path:root?file.webkitRelativePath.slice(root.length+1):file.name}))}
}

async function walk(entry:FileSystemEntry,path:string,files:Source[],signal:AbortSignal){
  try{
    if(entry.isFile){
      const file=await new Promise<File>((resolve,reject)=>(entry as FileSystemFileEntry).file(resolve,reject))
      files.push({path,file})
      return
    }
    const reader=(entry as FileSystemDirectoryEntry).createReader()
    while(!signal.aborted){
      const children=await new Promise<FileSystemEntry[]>((resolve,reject)=>reader.readEntries(resolve,reject))
      if(!children.length)break
      for(const child of children){
        if(signal.aborted)return
        await walk(child,path?path+'/'+child.name:child.name,files,signal)
      }
    }
  }catch(reason){files.push({path:path||entry.name,error:'读取失败：'+(reason as Error).message})}
}

export type ReadSelection=(signal:AbortSignal)=>Promise<Selection>
export function fromDrop(transfer:DataTransfer):ReadSelection{
  const items=Array.from(transfer.items).filter(item=>item.kind==='file')
  const entries=items.map(item=>({entry:item.webkitGetAsEntry?.(),file:item.getAsFile()}))
  const fallback=fromPicker(transfer.files)
  return async signal=>{
    if(!entries.some(item=>item.entry?.isDirectory))return fallback
    const folder=entries.length===1?entries[0].entry?.name:undefined
    const files:Source[]=[]
    for(const {entry,file} of entries){
      if(signal.aborted)break
      if(entry)await walk(entry,folder?'':entry.name,files,signal)
      else if(file)files.push({path:file.name,file})
    }
    return {folder,files}
  }
}

export function scan(selection:Selection){
  const index=selection.folder?selection.files.find(item=>item.path===manifest):undefined
  const files=selection.files.filter(item=>{
    if(item===index)return false
    if(!item.file)return true
    const name=item.file.name
    return !name.startsWith('~$')&&name!==manifest&&extensions.some(ext=>name.toLowerCase().endsWith(ext))
  }).sort((first,second)=>first.path.localeCompare(second.path,'zh-CN',{numeric:true}))
  return {index,files}
}

export async function readIndex(index:Source,files:Source[]):Promise<Source[]>{
  if(!index.file)throw Error(index.error||'无法读取清单。')
  checkFile(index.file)
  const jobs:unknown=JSON.parse(await index.file.text())
  if(!Array.isArray(jobs))throw Error('清单应为 JSON 数组。')
  const available=new Map(files.map(item=>[item.path,item]))
  const selected:Source[]=[]
  for(const job of jobs){
    if(typeof job?.file!=='string')continue
    const path=job.file.replaceAll('\\','/').replace(/^(\.\/)+/,'')
    const item=available.get(path)
    if(!item){
      selected.push({path:path||'空路径',error:'清单文件不在所选目录中，或格式不支持。'})
    }else{
      selected.push({...item,title:typeof job.title==='string'?job.title.trim():undefined})
    }
  }
  if(!selected.length)throw Error('清单中没有文件任务。')
  return selected
}
