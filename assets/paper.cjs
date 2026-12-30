'use strict'
const {I,S,M,D,L,P,W,O,A,Y,B,C,G,clip,mix,step,out,smooth,spring,fixed,group,mov,scale,turn,path,line,rect,circ,oval,text,num,faint,seq,ink,plus,tick,grad,svg,draw,layout,sofa,plant}=require('./scenes.cjs')
const pad=i=>String(i).padStart(2,'0')
const red='#D95719'
const label=(s,x,y,size,color=I,space=0,bold=700,edge=0)=>text(x,y,escapeText(s),size,color,'start',bold,'letter-spacing="'+space+'"'+(edge?' stroke="'+color+'" stroke-width="'+edge+'" paint-order="stroke"':''))
function agency(x,y,s=1){
 return group('translate('+x+' '+y+') scale('+s+')',path('M0 16L26 2L52 16V45L26 59L0 45Z',D,I,3.5)+path('M26 30L52 16V45L26 59Z',O,I,3.5)+path('M0 16L26 2L52 16L26 30Z',P,I,3.5)+line('M12 24V37L26 45',Y,3.5))
}
function paperShape(){
 const base='M18 0H846L889 43V302Q889 321 869 321H18Q0 321 0 302V19Q0 0 18 0Z'
 return seq(4,j=>mov(0,6+4*j,faint(.10-(j*.016),path(base,'#0B1411','none',0))))+
    mov(0,6,path(base,I,I,4))+
    path(base,grad('light'),I,4)+
    rect(399,9,442,298,4,grad('rule'))+
    line('M395 36V282','#BBBFA9',2.7,'stroke-dasharray="6 9"')+line('M396 41V281',W,1.2,'stroke-dasharray="6 9"')+
    path('M846 0V36Q846 44 854 44H889Z',A,I,3.5)+
    rect(3,54,12,100,1,O)+rect(3,154,12,108,1,I)
}
const basePlate=paperShape()
const names = ['阴角','阳角','硬装','软装','主材','辅材','半包','全包','交底','动线','吊顶','点位','规方','拉毛','垭口']
// 答案完整可读的局部时刻（秒）。不把末尾的装饰性淡出、波纹计入动作。
const completes = [1.22,1.22,2.13,.55,1.06,1.06,2.85,.55,4.36,2.13,1.16,1.28,2.42,2.21,1.64]
function escapeText(s) {
  return String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
}
const chars=s=>Array.from(s).length
const compact=(s,max,size)=>Math.min(size,Math.floor(max/Math.max(1,chars(s))))
function anchor(c, i) {return c.art==='分工表' || c.art==='步骤' ? c.rows[i].at : 0}
function continuation(plan,index) {
  const c=plan.cards[index],prev=plan.cards[index-1]
  if(!prev || prev.end!==c.start) return false
  if(c.art==='分工表' && prev.art===c.art) return prev.rows.length===c.rows.length && prev.rows.every((r,j)=>r.label===c.rows[j].label)
  return [['硬装','软装'],['主材','辅材'],['半包','全包']].some(([a,b])=>prev.art===a && c.art===b)
}
function rowScene(c,prev,frame,fps,still) {
  const steps=c.art==='步骤', h=252/c.rows.length
  let b=rect(14,15,413,256,17,'#E3EDE0',I,3.6)
  const last = c.rows.reduce((n,r,j)=>r.at<=frame ? j:n,-1)
  c.rows.forEach((r,j)=>{
    const y=17+h*(j+.5), t=(frame-anchor(c,j))/fps
    const reveal=still?1:out(t,0,.29), pulse=still?0:Math.sin(Math.PI*step(t,0,.46))
    if(j) b+=line('M33 '+(y-h/2)+'H408',I,1.8,'opacity=".20"')
    if(steps) {
      const on=last===j && !still
      const paint=on?O:(reveal>0?D:C)
      b+=circ(61,y,23,paint)+num(61,y+11,pad(j+1),27,W)
      if(reveal>0){
        const word=label(r.label,105,y+13,compact(r.label,272,39),on?I:S)
        b+=mov(12*(1-reveal),0,word,reveal*(on||still?1:.75))
        if(on)b+=ink('M104 '+(y+23)+'h'+Math.min(271,chars(r.label)*39),280,out(t,.10,.31),O,4)
        if(still||last>j)b+=tick(388,y,1.04,D)
      }
    }else{
      b+=text(91,y+13,escapeText(r.label),compact(r.label,134,37),I)
      b+=line('M165 '+y+'h19 M177 '+(y-7)+'l8 7 -8 7',I,3.4)
      const old=prev?.rows[j],change=old && (r.value!==old.value || !!r.accent!==!!old.accent)
      const cell=(row,a)=>{
        const fg=row.accent?I:W, bg=row.accent?A:'#236255'
        return faint(a,rect(202,y-31,207,62,10,bg)+text(305,y+12,escapeText(row.value),compact(row.value,188,36),fg))
      }
      // 后一个方案延迟揭晓时，不能将前一个方案的价格或归属当作当前值。
      const pending=()=>rect(202,y-31,207,62,10,'#F6F6EC',S,2.4,'stroke-dasharray="7 5"')+
          text(305,y+12,escapeText(r.pending||'待对照'),compact(r.pending||'待对照',188,34),S)
      let cellSVG=cell(r,old?1:reveal)
      if(change&&!still){
        if(r.at>0)cellSVG=t<0?pending():cell(r,.42+.58*reveal)
        else if(t<.25)cellSVG=t<.10?cell(r,1-.60*smooth(t,0,.10)):cell(r,.40+.60*out(t,.10,.15))
      }
      if(pulse>.001 && (change||!old))cellSVG+=faint(pulse,rect(201,y-32,209,64,10,'none',A,5))
      b+=mov(old?0:-14*(1-reveal),0,cellSVG)
    }
  })
  return b
}
// anchors 是 [本卡局部帧, 素材内部秒]。只改变需要对齐的动作段，其余区间正常推进。
function clock(c,f,fps) {
  if(!c.anchors?.length)return f/fps
  let a=0,b=0
  for(const [next,value] of c.anchors){
    if(f<=next)return mix(b,value,(f-a)/(next-a))
    a=next;b=value
  }
  return b+(f-a)/fps
}
function picture(p,j,f,still=false) {
  const c=p.cards[j], index=names.indexOf(c.art)
  if(index>-1) return draw(index+1,clock(c,f,p.fps),still)
  if(c.art==='步骤'||c.art==='分工表')return rowScene(c,continuation(p,j)?p.cards[j-1]:null,f,p.fps,still)
  throw new Error('未绘制的图解 '+c.art)
}
function hints(p,f){
  let result=''
  for(const h of p.gestures||[]){
    if(f<h.start||f>=h.end)continue
    const u=(f-h.start)/(h.end-h.start)
    if(h.kind==='rays'){
      const d=30+out(u,0,.72)*32,v=out(u,0,.31)*(1-smooth(u,.55,.45))
      result+=mov(h.x,h.y,seq(3,n=>turn((n-1)*43,0,0,line('M0 '+(-d)+'v'+(-v*(n===1?45:30)),I,12*v)+line('M0 '+(-d)+'v'+(-v*(n===1?45:30)),A,6*v))),v)
    }else{
      const radius=(h.size||26)*spring(u,0,.47)
      result+=mov(h.x+13*u,h.y-24*u,group('scale('+radius+')',path('M0 -1Q.17 -.15 .88 0Q.17 .14 0 1Q-.15 .16 -.88 0Q-.19 -.15 0 -1Z',A,I,.068)),1-smooth(u,.58,.42))
    }
  }
  return result
}
function plate(p,j,f,still=false){
  const c=p.cards[j],index=j+1,count=p.cards.length,local=f-c.start,t=still?9:local/p.fps
  const first=index===1||p.cards[j-1].end!==c.start
  const e=spring(t,.02,.36),stage=out(t,-.033,.23),reveal=out(t,.14,.28)
  let a=basePlate
  const n=Math.min(count,24), bar=180/n
  a+=num(44,64,pad(index),42,red,'start',800)+line('M101 65l12 -32',I,3.8)+num(123,63,pad(count),31,I,'start',700)
  const current=Math.floor(j*n/count)
  a+=seq(n,k=>rect(178+bar*k,44,Math.min(12,bar*.6),k===current?24:15,1.7,k<current?D:k===current?O:'#C1C9B9'))
  const glyphs=Array.from(c.term),len=glyphs.length,sz=compact(c.term,287,125)
  const baseline=208-Math.round((125-sz)*.41)
  a+=seq(len,k=>{
    const progress=out(t,-.034+k*Math.min(.063,.15/Math.max(1,len-1)),.215)
    return mov(0,(1-progress)*24,label(glyphs[k],43+k*(sz+Math.min(8,(308-len*sz)/len)),baseline,sz,I,0,800,sz*.03),first?.86+.14*progress:.08+.92*progress)
  })
  a+=mov(9*(1-reveal),5*(1-reveal),label(c.note,47,276,compact(c.note,318,40),S,1,700,.4),reveal)
  const model=mov(416,17,picture(p,j,local,still))
  a+=continuation(p,j)?model:mov(0,(1-e)*11,scale(first?.96+e*.04:.89+e*.11,638,161,model),first?.88+.12*stage:.20+.80*stage)
  return a
}
function panel(p,f){
  const j=p.cards.findIndex(c=>c.start<=f && f<c.end)
  if(j<0)return hints(p,f)
  const c=p.cards[j],s={...p.layout,...c.layout}
  const stage=out((f-c.start)/p.fps,-.033,.23)
  const first=!j||p.cards[j-1].end!==c.start
  return mov(s.x??62,(s.y??1067)+(first?(1-stage)*23:0),group('scale('+(s.scale??1)+')',plate(p,j,f)),first?.88+.12*stage:1)+hints(p,f)
}
function endPage(p,t=4){
  const r=p.recap,count=p.cards.length
  let b=rect(0,0,1080,1920,0,'#FBF6E7')+faint(.46,rect(0,0,1080,1920,0,grad('rule')))
  b+=rect(0,0,1080,45,0,I)+rect(0,0,257,45,0,O)+rect(257,0,124,45,0,A)
  b+=agency(75,96,.71)+label('装修图鉴',133,131,32,I,4,700,.55)+line('M351 120H833',S,2.5)+num(932,132,pad(count)+' / '+pad(count),34,I)
  b+=label(r.title,70,280,compact(r.title,522,124),I,2,800,3.4)+label(r.tag,630,277,compact(r.tag,374,108),red,0,800,2.6)
  b+=line('M74 329H1006',I,4.5)+line('M74 320V339 M1006 320V339',I,4)+seq(30,j=>line('M'+(90+31*j)+' 331v'+(j%5===0?13:6),S,2))
  if(count<=4){
    const dy=Math.min(400,1324/count)
    p.cards.forEach((c,j)=>{
      const k=out(t,.12+.055*j,.35)
      b+=mov(95,1010-count*dy/2+dy*j+(dy-321)/2+30*(1-k),plate(p,j,c.end-1,true),k)
    })
  }else{
    const columns=count<=8?2:3,rows=Math.ceil(count/columns)
    const start=362,dy=1335/rows,dw=933/columns
    for(let row=0;row<rows;row++){
      const k=out(t,.12+.055*row,.35)
      const cnt=Math.min(columns,count-row*columns)
      const cells=seq(cnt,col=>{
        const j=row*columns+col,c=p.cards[j],note=c.short||c.note
        const sc=Math.min(.63,(dy-132)/290,(dw-33)/440)*((c.art==='半包'||c.art==='全包')?.88:1)
        const mid=dw/2
        return mov(col*dw,0,num(13,42,pad(j+1),29,red,'start',700)+
          group('translate('+(mid-sc*220)+' '+((dy-126-290*sc)/2)+') scale('+sc+')',picture(p,j,c.end-c.start-1,true))+
          text(mid,dy-77,escapeText(c.term),compact(c.term,dw-32,63),I,'middle',800,'stroke="'+I+'" stroke-width="1.3"')+
          text(mid,dy-27,escapeText(note),compact(note,dw-26,35),S))
      })
      b+=mov(73+dw*(columns-cnt)/2,start+row*dy+(1-k)*30,cells,k)
      if(row<rows-1)b+=line('M74 '+(start+dy*(row+1)-4)+'H1006','#B9BCAB',2)
      for(let col=1;col<cnt;col++){
        const x=73+dw*((columns-cnt)/2+col)
        b+=line('M'+x+' '+(start+row*dy+9)+'v'+(dy-21),'#B9BCAB',2)
      }
    }
  }
  b+=line('M74 1702H1006',I,4)
  if(r.note)b+=circ(94,1762,18,O)+tick(94,1762,.86,W)+label(r.note,134,1775,compact(r.note,862,39),I,0,700,.25)
  b+=rect(0,1852,1080,68,0,I)+rect(833,1852,247,68,0,O)+rect(730,1852,103,68,0,A)
  return b
}
function frame(p,f){
  if(!Number.isInteger(f)||f<0||f>=p.total)throw new Error('帧号超出时间线')
  if(!p.recap||f<p.recap.start)return svg(1080,1920,panel(p,f))
  const t=(f-p.recap.start)/p.fps,k=out(t,0,.26)
  let b=''
  if(k<1)b=panel(p,p.recap.start-1)+mov(0,(1-k)*1920-32,rect(0,0,1080,1920,0,A))
  return svg(1080,1920,b+mov(0,Math.round((1-k)*1920),endPage(p,t)))
}
function card(p,j){return svg(920,362,mov(14,10,plate(p,j,p.cards[j].end-1,true)))}
function icon(p,j){return svg(440,290,picture(p,j,p.cards[j].end-p.cards[j].start-1,true))}
module.exports={frame,card,icon,plate,names,completes,continuation,clock,escapeText}

