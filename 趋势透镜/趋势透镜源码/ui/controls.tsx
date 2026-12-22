import {useState} from 'react'
import {CalendarRange,ListFilter,UsersRound} from 'lucide-react'
import {Dataset,defaultOptions,Mode,modes,Options,Result,Rule,rules} from './model'
import {Modal} from './modal'

type Props={data:Dataset;result:Result;options:Options;update:(patch:Partial<Options>)=>void}

function Entities({options,result,apply,close}:{options:Options;result:Result;apply:(items:string[])=>void;close:()=>void}){
  const [items,setItems]=useState(()=>new Set(options.entities?.length?options.entities:result.entities))
  const [term,setTerm]=useState('')
  const filtered=result.entities.filter(name=>name.toLowerCase().includes(term.toLowerCase()))
  return <Modal title="选择对比对象" close={close}>
    <div className="inline"><input placeholder="搜索名称" value={term} onChange={event=>setTerm(event.target.value)}/><button onClick={()=>setItems(new Set(filtered))}>全选结果</button><button onClick={()=>setItems(new Set())}>清空</button></div>
    <div className="checks">{filtered.map(name=><label key={name}><input type="checkbox" checked={items.has(name)} onChange={()=>{const next=new Set(items);if(next.has(name))next.delete(name);else next.add(name);setItems(next)}}/>{name}</label>)}</div>
    <footer>已选 {items.size} 个<button className="primary" disabled={!items.size} onClick={()=>apply(items.size===result.entities.length?[]:[...items])}>应用</button></footer>
  </Modal>
}

export function descriptorLabel(desc:string[]){
  return [desc[2]||desc[0],desc[2]&&desc[2]!==desc[0]?desc[0]:'',desc[1],desc[3]].filter(Boolean).join(' · ')
}

export function Controls({data,result,options,update}:Props){
  const [dialog,show]=useState('')
  const [draft,setDraft]=useState(options)
  const close=()=>show('')
  function open(key:string){setDraft(options);show(key)}
  const {version,periods,dates}=result
  const choose=(descriptor:string[])=>update({descriptor,mode:descriptor[3]==='期间'?'raw':'delta',rule:'',entities:[],window:0,start:'',end:''})
  return <div className="controls">
    {version.descriptors.length>1&&<select aria-label="统计口径" value={JSON.stringify(result.descriptor)} onChange={event=>choose(JSON.parse(event.target.value))}>{version.descriptors.map(desc=><option key={JSON.stringify(desc)} value={JSON.stringify(desc)}>{descriptorLabel(desc)}</option>)}</select>}
    <button onClick={()=>open('time')}><CalendarRange/>{options.window?'近 '+options.window+' 期 · ':''}{dates[0]} — {dates.at(-1)}</button>
    <button onClick={()=>open('entities')}><UsersRound/>{options.entities?.length?'已选':'全部'}对象 · {result.counts.total}</button>
    <button className={options.rule?'chosen':''} onClick={()=>open('rule')}><ListFilter/>{options.rule?rules[options.rule]:'趋势筛选'}</button>
    <button className="bare" onClick={()=>update({...defaultOptions(data,version),rule:'',entities:[],window:0,start:'',end:'',streak:3})}>重置</button>
    <small className="push">{dates.length} 期 · {result.descriptor[3]==='期间'?'合并期间':'按'+result.descriptor[3]+'统计'}</small>
    {dialog==='entities'&&<Entities result={result} options={options} apply={entities=>{update({entities});close()}} close={close}/>}
    {dialog==='time'&&<Modal title="时间范围" close={close}>
      <div className="switch"><button aria-pressed={!draft.window} onClick={()=>setDraft({...draft,window:0})}>固定区间</button><button aria-pressed={!!draft.window} onClick={()=>setDraft({...draft,window:dates.length})}>滚动窗口</button></div>
      {draft.window?<><p>截至所有所选对象都有值的最新一期，往前保留：</p><label>期数<input type="number" min={1} value={draft.window} onChange={event=>setDraft({...draft,window:Math.max(1,Math.floor(+event.target.value))})}/></label></>:
        <div className="fields two">{(['start','end'] as const).map(key=><label key={key}>{key==='start'?'从':'至'}<select value={draft[key]||dates[key==='start'?0:dates.length-1]} onChange={event=>setDraft({...draft,[key]:event.target.value})}>{periods.map(stamp=><option key={stamp}>{stamp}</option>)}</select></label>)}</div>}
      <footer><button className="primary" disabled={!draft.window&&(draft.start||dates[0])>(draft.end||dates.at(-1)!)} onClick={()=>{update({window:draft.window,start:draft.start||dates[0],end:draft.end||dates.at(-1)!});close()}}>应用区间</button></footer>
    </Modal>}
    {dialog==='rule'&&<Modal title="趋势筛选" close={close}>
      <div className="fields two"><label>近期比较方式<select value={draft.compare||'prev'} onChange={event=>setDraft({...draft,compare:event.target.value as Options['compare']})}><option value="prev">与上期比</option><option value="year">与上年同期比</option></select></label>
        <label>筛选规则<select value={draft.rule||''} onChange={event=>setDraft({...draft,rule:event.target.value as Rule})}><option value="">不限制</option>{Object.entries(rules).map(([key,name])=><option key={key} value={key}>{name}</option>)}</select></label></div>
      {draft.rule==='fall'&&<label>至少连续多少期下降<input type="number" min={1} value={draft.streak||3} onChange={event=>setDraft({...draft,streak:Math.max(1,Math.floor(+event.target.value))})}/></label>}
      {draft.rule==='custom'&&<div className="inline"><select value={draft.field||'delta'} onChange={event=>setDraft({...draft,field:event.target.value as Mode})}>{Object.entries(modes).map(([key,name])=><option value={key} key={key}>{name}</option>)}</select><select value={draft.op||'>'} onChange={event=>setDraft({...draft,op:event.target.value as Options['op']})}><option value=">">大于</option><option value="<">小于</option></select><input aria-label="阈值" type="number" step="any" defaultValue={draft.threshold||0} onChange={event=>setDraft({...draft,threshold:+event.target.value})}/></div>}
      <p className="hint">{draft.rule==='reverse'?'期末高于期初，同时最后一期低于所选对照期。':draft.rule==='turn'?'所选区间的近期增减第一次在最后一期直接由正转负，或由负转正。':draft.rule==='fall'?'从期末倒数，逐期与所选对照比较，遇到空值或持平即停止。':'按期末数值筛选。百分比请输入百分数值，例如 5 代表 5%。'}</p>
      <footer><button className="primary" onClick={()=>{update(draft);close()}}>应用筛选</button></footer>
    </Modal>}
  </div>
}
