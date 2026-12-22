import {useState} from 'react'
import {ArrowDown,ArrowUp,ArrowUpDown,CalendarDays,CornerRightDown,Search,TrendingUp,UsersRound} from 'lucide-react'
import {Charts} from './chart'
import {Modal} from './modal'
import {color,format,Mode,modes,Options,ordered,Point,Result,rules,Series,unitFor} from './model'

function Details({row,index,result,close}:{row:Series;index:number;result:Result;close:()=>void}){
  const [pos,choose]=useState(index)
  const {version,dates,descriptor,previous,yearly,options}=result
  const [metric,unit,scope]=descriptor
  const source=row.details[pos]
  const link=source?.[4]||version.mapping.source
  const difference=unitFor(unit,'delta')
  const comparison=options.compare==='year'?yearly[pos]:previous[pos]
  return <Modal title={row.name+' · 数据溯源'} close={close}>
    <div className="inline"><select value={pos} onChange={event=>choose(+event.target.value)}>{dates.map((stamp,num)=><option key={stamp} value={num}>{stamp}</option>)}</select><b>{metric}</b>{scope}</div>
    <div className="big">{format(row.raw[pos])} <small>{unit}</small></div>
    <dl>{[
      ['原始内容',source?.[3]||'—'],['期初 · '+dates[0],format(row.raw[0])],
      ['上期 · '+(previous[pos]||'—'),format(row.prior[pos])],['上年同期 · '+(yearly[pos]||'—'),format(row.annual[pos])],
      ['区间增减 · 本期 − 期初',format(row.delta[pos],true)+' '+difference],
      ['近期增减 · 本期 − '+(comparison||'—'),format(row.recent[pos],true)+' '+difference],
      ['增幅 · 区间增减 ÷ 期初',format(row.growth[pos],true)+' %'],['基期指数 · 本期 ÷ 期初 × 100',format(row.index[pos])],
      ['同比 / 环比增幅',format(row.yoy[pos],true)+' % / '+format(row.mom[pos],true)+' %'],['原值排名',format(row.rank[pos])]
    ].map(([name,value])=><div key={name}><dt>{name}</dt><dd>{value}</dd></div>)}</dl>
    <small>相对增幅 =（本期 ÷ 对照期 − 1）× 100%。缺期、不可比或零分母显示为 —。排名按规则筛选前的原值降序并列。</small>
    <p className="hint">{version.file} · {version.mapping.sheet} {source&&' · 第 '+source[1]+' 行 / '+source[2]}<br/>V{version.rev} · {version.stamp} · 公式 v{result.formula}<br/>{/^https?:\/\//i.test(link)?<a href={link} target="_blank" rel="noreferrer">{link}</a>:link}</p>
    <details><summary>文件指纹 SHA-256</summary><p>{version.hash}</p></details>
  </Modal>
}

function Table({result,point}:{result:Result;point:Point}){
  const {dates,rows,descriptor}=result
  const [search,setSearch]=useState('')
  const [sort,setSort]=useState(2)
  const [asc,ascending]=useState(false)
  const [page,setPage]=useState(0)
  const headers:[Mode,string,number][]=[['raw',dates[0],0],['raw',dates.at(-1)!,-1],['delta','区间增减',-1],['growth','区间增幅 %',-1],['recent','近期增减',-1],['yoy','同比 %',-1],['mom','环比 %',-1],['index','基期指数',-1],['rank','排名',-1]]
  const list=ordered(rows.filter(row=>row.name.toLowerCase().includes(search.toLowerCase())),headers[sort][0],asc,headers[sort][2])
  return <section className="panel table"><div className="panelhead"><h2>对比明细</h2><small>{list.length} 个对象 · {descriptor[1]||'无单位'}{['%','‰'].includes(descriptor[1])?'，增减按'+unitFor(descriptor[1],'delta'):''}</small>
    <label className="search push"><Search/><input placeholder="查找对象" value={search} onChange={event=>{setSearch(event.target.value);setPage(0)}}/></label></div>
    <div className="scroll"><table><thead><tr><th>对象</th>{headers.map(([,label],index)=><th key={index}><button className={sort===index?'sorted':''} onClick={()=>{ascending(sort===index?!asc:false);setSort(index);setPage(0)}}>{label}{sort!==index?<ArrowUpDown/>:asc?<ArrowUp/>:<ArrowDown/>}</button></th>)}</tr></thead>
    <tbody>{list.slice(page*100,page*100+100).map(row=><tr key={row.name} onClick={()=>point(row,dates.length-1)}><td><button>{row.name}</button></td>{headers.map(([key,,index],pos)=>{
      const num=row[key].at(index)??null
      const sign=['growth','delta','recent','mom','yoy'].includes(key)
      return <td key={pos} className={sign?color(num):''}>{format(num,sign)}</td>
    })}</tr>)}</tbody></table></div>
    {list.length>100&&<footer><button disabled={!page} onClick={()=>setPage(page-1)}>上一页</button>{page+1} / {Math.ceil(list.length/100)}<button disabled={(page+1)*100>=list.length} onClick={()=>setPage(page+1)}>下一页</button></footer>}
    <div className="foot">点击行查看原始记录与计算依据。— 表示缺失或不可比；零分母不计算相对增幅。共 {result.counts.missing} 个缺口（规则筛选前）。</div>
  </section>
}

export function Results({result,options,update,offline=false}:{result:Result;options:Options;update:(value:Partial<Options>)=>void;offline?:boolean}){
  const [focus,setFocus]=useState<{row:Series;index:number}>()
  const {counts,dates,descriptor}=result
  const point:Point=(row,index)=>setFocus({row,index})
  const rule=options.rule
  const interval=descriptor[3]==='期间'
  const equivalent=options.compare==='year'||descriptor[3]==='年'
  const comparable=result.rows.some(row=>row.recent.at(-1)!=null)
  const independent=interval||dates.length===1
  return <>
    <section className="panel metrics">
      <div><span><UsersRound/>对比对象</span><strong>{counts.total}</strong><small> 个</small></div>
      <div><span><TrendingUp/>{independent?'观测期数':'区间净增'}</span><strong>{independent?dates.length:counts.intervalValid?counts.rising:'—'}</strong><small> {independent?'期':'个'}</small></div>
      <div><span><CalendarDays/>{independent?'缺失记录':equivalent?'末期同比增加':'末期环比增加'}</span><strong>{independent?counts.missing:counts.recentValid?counts.latest:'—'}</strong><small> {independent?'条':'个'}</small></div>
      <button className={rule==='reverse'?'highlight':''} disabled={offline||independent} onClick={()=>update({rule:rule==='reverse'?'':'reverse'})}>
        <span><CornerRightDown/>{independent?'有效原值':'长期增、最近降'}</span><strong>{independent?counts.total*dates.length-counts.missing:counts.bothValid?counts.reverse:'—'}</strong><small> {independent?'条':'个'}</small>
        {!offline&&!independent&&<em>{rule==='reverse'?'取消筛选':'查看名单'} →</em>}
      </button>
    </section>
    {rule&&<div className="hint inline">{rules[rule]}{rule==='custom'?'：'+modes[options.field||'delta']+' '+(options.op||'>')+' '+(options.threshold||0):rule==='fall'?' ≥ '+(options.streak||3)+' 期':''} · 筛出 {result.rows.length} 个对象，上方统计为筛选前。{!offline&&<button className="push" onClick={()=>update({rule:''})}>清除条件</button>}</div>}
    {result.changeNote&&<details><summary>查看版本间名单变化</summary><p>{result.changeNote}</p></details>}
    {interval&&<div className="hint">合并期、累计值与单月分别保留。期间长度不一时不做区间差，不拆月、不求和。</div>}
    {!independent&&!rule&&!comparable&&<div className="hint">末期没有有效的对照值，无法判断近期增减。</div>}
    <Charts result={result} mode={options.mode||'delta'} point={point} heat={options.chart==='heat'} switchHeat={heat=>update({chart:heat?'heat':'line'})} switchMode={mode=>update({mode})}/>
    <Table result={result} point={point}/>
    {focus&&<Details {...focus} result={result} close={()=>setFocus(undefined)}/>}
  </>
}
