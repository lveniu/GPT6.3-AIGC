export type Num = number | null
export const modes = {delta:'区间增减',raw:'原始值',growth:'区间增幅',recent:'近期增减',yoy:'同比增幅',mom:'环比增幅',index:'基期指数',rank:'排名'}
export type Mode = keyof typeof modes
export const rules = {reverse:'长期增、最近降',fall:'连续下降',turn:'首次反转',custom:'自定义条件'}
export type Rule = keyof typeof rules | ''
export type Options = {
  dataset:string; rev?:number; descriptor?:string[]; start?:string; end?:string; window?:number;
  entities?:string[]; chart?:'line'|'heat'; mode?:Mode; rule?:Rule; compare?:'prev'|'year';
  field?:Mode; op?:'>'|'<'; threshold?:number; streak?:number
}
export type Mapping = {header:number;times:string[];[key:string]:any}
export type Version = {rev:number;file:string;hash:string;stamp:string;mapping:Mapping;descriptors:string[][]}
export type Dataset = {title:string;id:string;versions:Version[]}
export type Library = {datasets:Dataset[];presets:{title:string;options:Options}[];path:string}
export type Series = Record<Mode|'prior'|'annual',Num[]> & {
  name:string;flags:Rule[];streak:number;details:([Num,number,string,string,string]|null)[]
}
export type Result = {
  title:string;version:Version;descriptor:string[];periods:string[];dates:string[];entities:string[];
  previous:string[];yearly:string[];options:Options;rows:Series[];counts:Record<string,number>;formula:string;changeNote?:string
}
export type Point = (row:Series,index:number)=>void
export const format = (num:Num,sign=false) => num == null ? '—' : (sign && num>0 ? '+' : '') + num.toLocaleString('zh-CN',{maximumFractionDigits:4})
export const color = (num:Num) => !num ? '' : num>0 ? 'positive' : 'negative'
export const signed = (key:Mode) => !['raw','rank','index'].includes(key)
export const unitFor = (unit:string,key:Mode) => {
  if (key==='raw') return unit
  if (key==='index') return '期初 = 100'
  if (key==='rank') return '名次'
  if (['growth','yoy','mom'].includes(key)) return '%'
  return unit==='‰'?'千分点':unit==='%'?'百分点':unit
}
export const ordered = (rows:Series[],key:Mode,asc=false,index=-1) => [...rows].sort((left,right)=>{
  const first=left[key].at(index),last=right[key].at(index)
  if (first==null || last==null) return Number(first==null)-Number(last==null)
  return (asc?1:-1)*(first-last)
})
export function defaultOptions(dataset:Dataset,version=dataset.versions[0]):Options {
  const descriptor=version.descriptors.find(item=>item[3]!=='期间')||version.descriptors[0]
  return {dataset:dataset.id,rev:version.rev,descriptor,mode:descriptor[3]==='期间'?'raw':'delta',chart:'line',compare:'prev'}
}
export function short(name:string) {
  return name.replace(/(壮族自治区|回族自治区|维吾尔自治区|自治区|省|市)$/,'') || name
}
export async function api(route:string,body:unknown={},binary=false){
  const response=await fetch('/'+route,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
  if (!response.ok) throw Error((await response.json()).error || response.statusText)
  return binary ? response.blob() : response.json()
}
export function download(blob:Blob,name:string){
  const url=URL.createObjectURL(blob)
  const link=document.createElement('a')
  link.href=url
  link.download=name.replace(/[\\/:*?"<>|]/g,'_')
  link.click()
  setTimeout(()=>URL.revokeObjectURL(url),3000)
}
