'use strict'
const art=require('../assets/paper.cjs')
const pass=(ok,why)=>{if(!ok)throw Error(why)}
function string(s,k,max=120){
  pass(typeof s==='string' && s.trim().length && !/[\u0000-\u001f]/.test(s) && Array.from(s).length<=max,k+' 需要非空单行文字，当前模板最多 '+max+' 字')
}
function exportRate(fps){
  if(Math.abs(fps-30000/1001)<1e-9)return 29.97
  return [29.97,30,50,60].includes(fps)?fps:undefined
}
const finite=Number.isFinite
const between=(n,min,max)=>finite(n)&&min<=n&&n<=max
const mark=(c)=> {
  if(!c.key)return c.text
  let at=-1
  for(let i=0;i<(c.occurrence??1);i++)at=c.text.indexOf(c.key,i===0?0:at+c.key.length)
  return c.text.slice(0,at)+'*'+c.key+'*'+c.text.slice(at+c.key.length)
}
function check(p){
  const warnings=[],warn=w=>warnings.push(w)
  string(p.name,'name')
  pass(between(p.fps,1,120),'fps 必须是 1 至 120 之间的数字')
  pass(Number.isSafeInteger(p.total)&&p.total>0,'total 应为正整数总帧数')
  pass(Array.isArray(p.cards),'cards 应为数组，可用 [] 仅输出字层')
  pass(['overlay','srt','burned','none'].includes(p.captionMode),'captionMode 可选 overlay / srt / burned / none')
  const os=p.captionMode==='overlay'
  pass(!os||p.captions?.length,'overlay 模式需要至少一句字幕，请检查 captions')
  for(const field of ['captions','titles','gestures','guards'])pass(p[field]===undefined||Array.isArray(p[field]),field+' 应为数组')
  if(p.captionMode==='srt')pass(p.captions?.length,'srt 模式需要 captions')
  if(!exportRate(p.fps)&& (os||p.titles?.length))warn('本机 Overlay Studio v1 工程未验证该帧率。JSON 将省略 exportFps，需另核对时间基或逐帧输出。')
  const last=p.recap?.start??p.total
  if(p.recap){
    pass(p.cards.length>=1&&p.cards.length<=15,'此单页速查模板容纳 1 至 15 组。可去掉 recap，分成多页另做。')
    pass(Number.isSafeInteger(last)&&last>0&&last<p.total,'recap.start 必须早于总帧数，且在正文之后')
    string(p.recap.title,'速查标题',6);string(p.recap.tag,'速查标签',4)
    if(p.recap.note)string(p.recap.note,'速查注记',26)
    const rows=p.cards.length<=4?p.cards.length:Math.ceil(p.cards.length/(p.cards.length<=8?2:3))
    if((p.total-last)/p.fps-.47-.055*(rows-1)<2)warn('速查页完全展开后不足 2 秒。检查是否来得及截图。')
  }
  function interval(s,q,previous=0){
    pass(s && Number.isSafeInteger(s.start)&&Number.isSafeInteger(s.end)&&s.start>=0&&s.end>s.start&&s.end<=last,q+' 时间越界、逆序或长度为零。用 [start,end) 整数帧，正文需在速查页前结束。')
    pass(s.start>=previous,q+' 与同轨前一项相交或顺序错误')
  }
  const inspect=(list,key,fn)=>{
    let end=0
    ;(list||[]).forEach((s,i)=>{
      const q=key+'['+i+']'
      interval(s,q,end);fn(s,q,i);end=s.end
    })
  }
  for(const [i,g] of (p.guards||[]).entries()){
    interval(g,'guards['+i+']')
    pass([g.x,g.y,g.w,g.h].every(finite)&&g.w>0&&g.h>0,'避让区需 x,y,w,h')
  }
  const placement=p.layout??{}
  for(const k of ['captionX','captionY','captionScale'])if(placement[k]!==undefined)pass(finite(placement[k])&&(k!=='captionScale'||placement[k]>0),'错误的字幕参数 '+k)
  inspect(p.cards,'cards',(c,q,i)=>{
    string(c.term,q+'.term',6);string(c.note,q+'.note',10);if(c.short)string(c.short,q+'.short',9)
    const b={x:62,y:1067,scale:1,...placement,...c.layout},x=b.x,y=b.y,s=b.scale
    const right=x+892*s,bottom=y+347*s+23
    pass([x,y,s].every(finite)&&s>0&&x>=3*s&&y>=3*s&&right<=1080&&bottom<=1920,q+' 会越出画布，请调整 layout')
    if(right>975||bottom>1450||x<45||s<.8)warn(q+' 偏离主样片卡片安全区，查看真机界面、手势与字幕。')
    for(const g of p.guards||[])if(g.start<c.end&&g.end>c.start&&x<g.x+g.w&&right>g.x&&y<g.y+g.h&&bottom>g.y) warn(q+' 与指定避让区相交 '+(g.label||'')+' @'+Math.max(c.start,g.start)+'f')
    const index=art.names.indexOf(c.art),frames=c.end-c.start
    let hold
    if(index>=0){
      pass(!c.rows,q+' 固定图解不读取 rows。可改用「分工表」或「步骤」。')
      if(c.anchors!==undefined){
        pass(Array.isArray(c.anchors),q+' anchors 需为二元组数组')
        let x=0,y=0
        for(const pair of c.anchors){
          pass(Array.isArray(pair)&&pair.length===2&&Number.isInteger(pair[0])&&between(pair[0],x+1,frames-1)&&finite(pair[1])&&pair[1]>y,q+' anchors 的局部帧和素材秒必须递增且大于零')
          ;[x,y]=pair
        }
      }
      const duration=art.completes[index]
      if(art.clock(c,frames-1,p.fps)<duration)warn(q+' '+c.art+' 可能截断动作，请改 anchors 或减少动作。')
      let lo=0,hi=frames
      while(lo<hi){const mid=Math.floor((lo+hi)/2);if(art.clock(c,mid,p.fps)>=duration)hi=mid;else lo=mid+1}
      hold=(frames-lo)/p.fps
      if(['软装','辅材','全包'].includes(c.art)&&!art.continuation(p,i))warn(q+' 为配对图后半段，确认已交代原状态。')
    }else{
      pass(['分工表','步骤'].includes(c.art),q+' 未知画法 '+c.art+'，需新画或选择现有 art')
      pass(c.anchors===undefined,q+' 数据图使用 rows.at，无需 anchors')
      pass(Array.isArray(c.rows)&&[2,3].includes(c.rows.length),q+' 需要 2 或 3 行')
      let t=-1
      c.rows.forEach((r,j)=>{
        const label=q+'.rows['+j+']'
        pass(Number.isInteger(r.at)&&between(r.at,0,frames-1),label+' 的 at 是本卡局部整数帧')
        string(r.label,label+'.label',c.art==='步骤'?8:4)
        if(c.art==='步骤'){
          pass(r.at>t,label+' 步骤出现帧应递增')
          if(t>=0 && (r.at-t)/p.fps<.4)warn(label+' 出现过密，核对语速。')
        }else{
          string(r.value,label+'.value',6)
          if(r.pending!==undefined)string(r.pending,label+'.pending',6)
          pass(r.accent===undefined||typeof r.accent==='boolean',label+' accent 需为布尔值')
        }
        t=Math.max(t,r.at)
      })
      hold=(frames-t)/p.fps-.46
    }
    if(hold<.35)warn(q+' 答案完整出现后的停留短于 0.35 秒，建议检查结果是否看清。')
    const before=p.cards[i-1]
    if(art.continuation(p,i)&&['x','y','scale'].some(k=>before.layout?.[k]!==c.layout?.[k]))warn(q+' 对比图位置改变。核对基准线。')
  })
  inspect(p.captions,'captions',(c,q)=>{
    string(c.text,q+'.text')
    if(os)pass(!/[|*]/.test(c.text),q+' 竖线和星号是 Overlay 的保留符，改用全角符号或 SRT')
    if(c.key){
      string(c.key,q+'.key')
      const n=c.occurrence??1
      pass(Number.isInteger(n)&&n>0&&n<c.text.split(c.key).length,q+' 关键词或指定出现次数不在原句中')
    }
    if(Array.from(c.text).length>12||(c.end-c.start)/p.fps<.55)warn(q+' 请复查断句、字体宽度和停留。')
  })
  inspect(p.titles,'titles',(c,q)=>{
    string(c.text,q+'.text',36)
    pass(['punch-pill','pin-board'].includes(c.kind),q+' 需指定 punch-pill 或 pin-board')
    pass(c.scale===undefined||between(c.scale,.25,4),q+' scale 不合理')
    for(const k of ['offsetX','offsetY'])if(c[k]!==undefined)pass(finite(c[k]),q+' '+k+' 必须是数字')
    if((c.end-c.start)/p.fps<1.35||Array.from(c.text).length>13)warn(q+' 标题较长或显示较短，检查展开时间和换行。')
  })
  for(const [i,h] of (p.gestures||[]).entries()){
    interval(h,'gestures['+i+']')
    pass(['rays','glint'].includes(h.kind)&&between(h.x,0,1080)&&between(h.y,0,1920)&&(h.size===undefined||between(h.size,1,100)),'手势需要 kind、x、y，size 可省略')
  }
  return warnings
}
function overlay(p){
  const sec=f=>Number((f/p.fps).toFixed(6))
  // 字幕内层用 >= 检查，避免 29/30 秒四舍五入后迟一帧。
  const cueTime=f=>String(Math.max(0,Number((f/p.fps-.000002).toFixed(6))))
  const make=(kind,start,end,params)=>cards.push({id:'card-'+(cards.length+1),kind,start:sec(start),end:sec(end),params:{accent:'orange',sfx:'none',...params}})
  const cards=[],layout=p.layout||{},active=p.captionMode==='overlay'
  const srt=active?p.captions.map(c=>({start:sec(c.start),end:sec(c.end),text:c.text})):[]
  if(active){
    const lines=p.captions.map(c=>[cueTime(c.start),cueTime(c.end),mark(c),''].join('|')).join('\n')
    make('caption-track',0,p.captions.at(-1).end,{lines,showEn:false,strokeOn:true,strokeW:4,strokeColor:'#19221f',offsetX:layout.captionX??-24,offsetY:layout.captionY??-327,scale:layout.captionScale??1.6,font:'Microsoft YaHei'})
  }
  for(const h of p.titles||[]){
    const plate=h.kind==='punch-pill'
    make(h.kind,h.start,h.end,{
      ...(plate?{text:h.text}:{theme:'light',title:h.text,subtitle:'',items:'',stepMs:Math.round(900*(h.end-h.start)/p.fps)}),
      position:'top-left',offsetX:h.offsetX??(plate?-49:-48),offsetY:h.offsetY??(plate?34:33),scale:h.scale??(plate?1.21:1.57),speed:plate?1.42:1.55
    })
  }
  return {version:1,projectName:p.name+' · 动效字层',ratio:'v',theme:'dark',exportFps:exportRate(p.fps),breath:false,glow:false,font:'Microsoft YaHei',srt,cards}
}
const pad=n=>String(n).padStart(2,'0')
function stamp(f,fps){
  const ms=Math.round(f*1000/fps),s=Math.floor(ms/1000)
  return [Math.floor(s/3600),Math.floor(s/60)%60,s%60].map(pad).join(':')+','+String(ms%1000).padStart(3,'0')
}
function srt(p){
  return (p.captions||[]).map((c,i)=>(i+1)+'\n'+stamp(c.start,p.fps)+' --> '+stamp(c.end,p.fps)+'\n'+c.text+'\n').join('\n')
}
module.exports={check,overlay,srt,mark,stamp,exportRate}
