import {useEffect,useRef,useState} from 'react'
import * as echarts from 'echarts/core'
import {LineChart} from 'echarts/charts'
import {TooltipComponent,GridComponent,DataZoomComponent} from 'echarts/components'
import {CanvasRenderer} from 'echarts/renderers'
import {ChartLine,Grid2X2,ImageDown,ArrowDownWideNarrow,ArrowUpNarrowWide} from 'lucide-react'
import {color,format,Mode,modes,ordered,Point,Result,Series,short,signed,unitFor} from './model'

echarts.use([CanvasRenderer,LineChart,GridComponent,TooltipComponent,DataZoomComponent])
const palette=['#008978','#3569cf','#9c6ac8','#da8632','#d1533a','#557781']
type ChartProps={result:Result;mode:Mode;point:Point;heat:boolean;switchHeat:(heat:boolean)=>void;switchMode:(key:Mode)=>void}

function Lines({rows,result,mode,point}:{rows:Series[];result:Result;mode:Mode;point:Point}){
  const ref=useRef<HTMLDivElement>(null)
  const graph=useRef<echarts.EChartsType|null>(null)
  const handler=useRef(point)
  handler.current=point
  const selected=rows.length>6?[...rows.slice(0,3),...rows.slice(-2)]:rows
  const {dates}=result
  const unit=unitFor(result.descriptor[1],mode)
  const signature=JSON.stringify(selected.map(item=>item.name))
  useEffect(()=>{
    const chart=echarts.init(ref.current!)
    graph.current=chart
    const zoom=dates.length>35
    chart.setOption({
      animation:false, textStyle:{fontFamily:'Microsoft YaHei UI, sans-serif'},
      grid:{top:14,bottom:zoom?58:32,left:54,right:24},
      tooltip:{trigger:'axis',renderMode:'richText',confine:true,backgroundColor:'#fff',borderWidth:0,
        axisPointer:{type:'line',lineStyle:{color:'#9aafbf',type:'dashed'}},textStyle:{fontSize:12}},
      dataZoom:zoom?[{type:'slider',height:16,bottom:5,showDetail:false}]:[],
      xAxis:{type:'category',boundaryGap:dates.length===1,data:dates,axisTick:{show:false},
        axisLine:{onZero:false,lineStyle:{color:'#d7e2e8'}},axisLabel:{color:'#62758a',hideOverlap:true,margin:13,fontSize:11}},
      yAxis:{type:'value',inverse:mode==='rank',scale:!signed(mode),splitNumber:5,axisLine:{show:false},
        splitLine:{lineStyle:{color:'#e3eaee',type:'dashed'}},axisLabel:{color:'#617489',fontSize:11,formatter:(num:number)=>Math.abs(num)>=100000?format(num/10000)+'万':format(num)}},
      series:selected.map((row,index)=>({name:row.name,type:'line',data:row[mode],symbol:'circle',
        symbolSize:dates.length>60?4:7,showAllSymbol:true,connectNulls:false,itemStyle:{color:palette[index],borderColor:'#fff',borderWidth:1.4},
        lineStyle:{color:palette[index],width:2.6},emphasis:{focus:'series',scale:1.6}}))
    })
    chart.on('click',parameters=>{if(parameters.seriesIndex!=null)handler.current(selected[parameters.seriesIndex],parameters.dataIndex)})
    const observer=new ResizeObserver(()=>chart.resize())
    observer.observe(ref.current!)
    return ()=>{observer.disconnect();chart.dispose()}
  },[result,mode,signature])
  function png(){
    const link=document.createElement('a')
    link.download=result.title+'-'+modes[mode]+'.png'
    const canvas=graph.current!.renderToCanvas({pixelRatio:2,backgroundColor:'#fff'})
    const target=document.createElement('canvas')
    target.width=canvas.width;target.height=canvas.height+150
    const context=target.getContext('2d')!
    context.fillStyle='#fff';context.fillRect(0,0,target.width,target.height)
    context.fillStyle='#16344b';context.font='bold 30px Microsoft YaHei'
    context.fillText([result.title,result.descriptor[2],modes[mode],unit].filter(Boolean).join('  ·  '),36,48)
    context.font='24px Microsoft YaHei'
    let offset=36
    selected.forEach((row,index)=>{context.fillStyle=palette[index];context.fillText(row.name,offset,103);offset+=context.measureText(row.name).width+32})
    context.drawImage(canvas,0,128)
    link.href=target.toDataURL();link.click()
  }
  return <><div className="legend">{selected.map((row,index)=><button key={row.name} onClick={()=>point(row,dates.length-1)} title={row.name}>
      <i style={{background:palette[index]}}/>{short(row.name)}</button>)}
      <button className="icon push" title="保存趋势图 PNG" onClick={png}><ImageDown/></button></div>
    <div className="canvas" ref={ref}/>
    <div className="foot">{rows.length>6?'展示期末排序前 3 与末 2 个对象':'展示全部可比对象'} · 点击数据点查看原值及来源</div></>
}

function Heat({rows,result,mode,point}:{rows:Series[];result:Result;mode:Mode;point:Point}){
  const largest=rows.reduce((peak,row)=>row[mode].reduce<number>((acc,value)=>Math.max(acc,Math.abs(value||0)),peak),0)||1
  return <div className="matrix"><table><thead><tr><th>对象</th>{result.dates.map(stamp=><th key={stamp}>{stamp}</th>)}</tr></thead>
    <tbody>{rows.map(row=><tr key={row.name}><th>{row.name}</th>{row[mode].map((num,index)=>{
      const weight=Math.sqrt(Math.abs(num||0)/largest)
      const rgb=num!=null&&num<0?'205,70,37':signed(mode)?'0,126,109':'36,93,178'
      return <td key={index}><button onClick={()=>point(row,index)} style={{color:weight>.69?'white':'#1d3544',background:num==null?'#f3f5f6':'rgba('+rgb+','+(.04+.90*weight)+')'}}>{format(num,signed(mode))}</button></td>
    })}</tr>)}</tbody></table></div>
}

export function Charts({result,mode,point,heat,switchHeat,switchMode}:ChartProps){
  const [reverse,setReverse]=useState(false)
  const [showAll,setShowAll]=useState(false)
  const rows=ordered(result.rows,mode,mode==='rank')
  const comparable=rows.filter(row=>row[mode].some(value=>value!=null))
  const ranks=rows.filter(row=>row[mode].at(-1)!=null)
  const ranked=reverse?[...ranks].reverse():ranks
  const folded=!showAll&&ranked.length>9
  const max=ranks.reduce((peak,row)=>Math.max(peak,Math.abs(row[mode].at(-1)!)),0)||1
  const unit=unitFor(result.descriptor[1],mode)
  const empty=result.rows.length?'当前口径或区间没有可比值，请切换原始值或调整时间。':'没有符合条件的对象，请调整筛选。'
  const bipolar=signed(mode)||ranks.some(row=>row[mode].at(-1)!<0)
  return <div className="visuals">
    <section className="panel graph">
      <div className="panelhead"><h2>变化趋势</h2>
        <select value={mode} aria-label="计算方式" onChange={event=>switchMode(event.target.value as Mode)}>{Object.entries(modes).map(([key,label])=><option value={key} key={key}>{label}</option>)}</select>
        <small>{unit}</small>
        <div className="switch push"><button aria-pressed={!heat} onClick={()=>switchHeat(false)}><ChartLine/>折线</button><button aria-pressed={heat} onClick={()=>switchHeat(true)}><Grid2X2/>热力</button></div>
      </div>
      {heat&&rows.length?<Heat {...{rows,result,mode,point}}/>:comparable.length?<Lines rows={comparable} {...{result,mode,point}}/>:<div className="empty">{empty}</div>}
    </section>
    <section className="panel ranking"><div className="panelhead"><h2>{modes[mode]}排序</h2><small>{unit}</small><div className="inline push">
        {ranks.length>9&&<button className="bare" onClick={()=>setShowAll(!showAll)}>{folded?'全部':'首尾'}</button>}
        <button className="icon" title="反转排序" onClick={()=>setReverse(!reverse)}>{reverse?<ArrowUpNarrowWide/>:<ArrowDownWideNarrow/>}</button></div></div>
      <div className="ranklist" key={String(reverse)+mode+String(folded)}>{ranked.map((row,index)=>{
        if(folded&&index===4)return <button key="expand-ranks" className="expand-ranks" onClick={()=>setShowAll(true)}>展开中间 {ranks.length-8} 个对象</button>
        if(folded&&index>4&&index<ranks.length-4)return null
        const num=row[mode].at(-1)!
        const width=Math.abs(num)/max*(bipolar?50:100)
        return <button key={row.name} title={row.name} onClick={()=>point(row,result.dates.length-1)}>
          <small>{String(reverse?ranks.length-index:index+1).padStart(2,'0')}</small><span>{short(row.name)}</span>
          <div className={bipolar?'bar both':'bar'}><i style={{width:width+'%',left:(bipolar?50:0)-(num<0?width:0)+'%',background:num<0?'#e37751':bipolar?'#0c9a87':'#4775cc'}}/></div>
          <b className={bipolar?color(num):''}>{format(num,signed(mode))}</b></button>
      })}{!ranks.length&&<div className="empty">期末无可比值</div>}</div>
      <div className="foot">{result.dates.at(-1)} · {ranks.length} 个有效值 / 共 {rows.length} 个对象</div>
    </section>
  </div>
}
