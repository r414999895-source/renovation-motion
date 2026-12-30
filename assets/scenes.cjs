'use strict'
// Original artwork, all timelines in seconds. Local stage 440 x 290.
const I='#132F2C', S='#27504A', M='#64A895', D='#397C70', L='#ADCFB7', P='#FFF9E9', W='#FFFDF5', O='#F66824', A='#FFAB46', Y='#FFD883', B='#DBBF8E', C='#90BEB5', G='#707E72';
const clip=x=>Math.min(1,Math.max(0,x)), mix=(a,b,u)=>a+(b-a)*clip(u);
const step=(t,a=0,d=1)=>clip((t-a)/d)
const out=(t,a=0,d=1)=>1-Math.pow(1-step(t,a,d),3)
const smooth=(t,a=0,d=1)=>{const v=step(t,a,d);return v*v*(3-2*v)}
const spring=(t,a=0,d=1)=>{let v=step(t,a,d);return v<1?1-Math.exp(-6*v)*(Math.cos(v*9.5)+.63*Math.sin(v*9.5)):1}
const fixed=x=>Math.round(x*100)/100
const group=(tf,data,op=1,more='')=>op<=0?'':'<g transform="'+tf+'" opacity="'+fixed(clip(op))+'" '+more+'>'+data+'</g>'
const mov=(x,y,data,op=1)=>group('translate('+fixed(x)+' '+fixed(y)+')',data,op)
const scale=(s,x,y,data,op=1)=>group('translate('+x+' '+y+') scale('+fixed(s)+') translate('+(-x)+' '+(-y)+')',data,op)
const turn=(a,x,y,data,op=1)=>group('rotate('+fixed(a)+' '+x+' '+y+')',data,op)
const fill=(color='none',stroke='none',w=0,other='')=>' fill="'+color+'" stroke="'+stroke+'" stroke-width="'+w+'" '+other
function path(d,col='none',stroke=I,w=4,more=''){return '<path d="'+d+'" '+fill(col,stroke,w,more)+'/>'}
const line=(d,stroke=I,w=4,more='')=>path(d,'none',stroke,w,more)
const rect=(x,y,w,h,r=0,col=W,st='none',sw=0,more='')=>'<rect x="'+x+'" y="'+y+'" width="'+Math.max(0,w)+'" height="'+Math.max(0,h)+'" rx="'+r+'" '+fill(col,st,sw,more)+'/>'
const circ=(x,y,r,col=I,st='none',sw=0,more='')=>'<circle cx="'+x+'" cy="'+y+'" r="'+Math.max(0,r)+'" '+fill(col,st,sw,more)+'/>'
const oval=(x,y,w,h,col,op=1)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+w+'" ry="'+h+'" fill="'+col+'" opacity="'+op+'"/>'
const text=(x,y,s,sz=36,col=I,anchor='middle',weight=700,extra='')=>'<text x="'+x+'" y="'+y+'" font-size="'+sz+'" font-weight="'+weight+'" text-anchor="'+anchor+'" fill="'+col+'" '+extra+'>'+s+'</text>'
const num=(x,y,s,sz=36,col=I,anchor='middle',weight=700,extra='')=>text(x,y,s,sz,col,anchor,weight,'font-family="Arial" '+extra)
const faint=(op,data)=>op>0?'<g opacity="'+fixed(clip(op))+'">'+data+'</g>':''
const seq=(n,cb)=>Array.from({length:n},(_,i)=>cb(i)).join('')
const ink=(d,len,t,c=O,w=7)=>line(d,c,w,'stroke-dasharray="'+len+' '+len+'" stroke-dashoffset="'+fixed(len*(1-clip(t)))+'"')
const plus=(x,y,l=8,col=S)=>line('M'+(x-l)+' '+y+'h'+2*l+' M'+x+' '+(y-l)+'v'+2*l,col,2.6)
const tick=(x,y,s=1,col=P)=>group('translate('+x+' '+y+') scale('+s+')',line('M-10 0l7 7 15 -16',col,5))
// Shared illustration materials
const defs='<defs>'+
'<linearGradient id="light" x2=".25" y2="1"><stop stop-color="#fffdf2"/><stop offset="1" stop-color="#f3ebd6"/></linearGradient>'+
'<linearGradient id="sea" x1="0" y1="0" x2=".75" y2="1"><stop stop-color="#a6dcca"/><stop offset="1" stop-color="#5b9d8f"/></linearGradient>'+
'<linearGradient id="teal" x2=".3" y2="1"><stop stop-color="#4c9180"/><stop offset="1" stop-color="#236257"/></linearGradient>'+
'<linearGradient id="amber" x2=".5" y2="1"><stop stop-color="#ffcd72"/><stop offset="1" stop-color="#f78132"/></linearGradient>'+
'<linearGradient id="wall" x1="0" y1="0" x2="1" y2=".2"><stop stop-color="#fcf4d7"/><stop offset="1" stop-color="#d8c8a2"/></linearGradient>'+
'<linearGradient id="aqua" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#f9fff7"/><stop offset=".45" stop-color="#c8e2d7"/><stop offset="1" stop-color="#9bc8b5"/></linearGradient>'+
'<linearGradient id="wood" x1="0" y1="0" x2=".4" y2="1"><stop stop-color="#fee1ab"/><stop offset="1" stop-color="#d29660"/></linearGradient>'+
'<linearGradient id="glow" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#fffed5" stop-opacity=".9"/><stop offset="1" stop-color="#fff9cd" stop-opacity="0"/></linearGradient>'+
'<pattern id="rule" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M0 32V0H32" fill="none" stroke="#699b85" stroke-width="1.2" opacity=".2"/></pattern>'+
'<pattern id="hatch" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M-1 1l2 -2 M0 10L10 0 M9 11l2 -2" stroke="#173e36" stroke-width="1.4" opacity=".27"/></pattern>'+
'<pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.6" fill="#456258" opacity=".35"/><circle cx="10" cy="10" r="1.5" fill="#233732" opacity=".32"/></pattern>'+
'</defs>'
const grad=n=>'url(#'+n+')'
const svg=(w,h,content,zoom=1)=>'<svg xmlns="http://www.w3.org/2000/svg" width="'+w*zoom+'" height="'+h*zoom+'" viewBox="0 0 '+w+' '+h+'" font-family="Microsoft YaHei, sans-serif" stroke-linejoin="round" stroke-linecap="round">'+defs+content+'</svg>'
function plant(x,y,s=1){
 return group('translate('+x+' '+y+') scale('+s+')',
   oval(4,2,30,6,I,.1)+
   line('M-2 -26Q-4 -58 -20 -75 M2 -32Q9 -64 19 -71 M0 -38Q8 -73 -3 -98',I,3.6)+
   path('M-2 -51Q-37 -44 -36 -81Q-5 -83 -2 -51Z',M,I,3.5)+
   path('M4 -48Q5 -80 36 -81Q38 -52 4 -48Z',L,I,3.5)+
   path('M1 -70Q-24 -91 -5 -113Q21 -101 1 -70Z',D,I,3.5)+
   path('M-22 -37H22L16 -6Q14 1 6 1H-7Q-16 1 -17 -7Z',grad('wood'),I,3.5)+rect(-24,-41,48,10,3,Y,I,3.5))
}
function sofa(x,y,s=1,col=O){
 return group('translate('+x+' '+y+') scale('+s+')',
   rect(-62,-15,10,16,2,I)+rect(52,-15,10,16,2,I)+
   rect(-66,-70,132,54,14,col,I,4)+
   rect(-60,-66,59,39,9,grad('amber'),I,3.5)+rect(1,-66,59,39,9,grad('amber'),I,3.5)+
   rect(-59,-36,118,20,7,Y,I,4)+rect(-71,-23,142,13,4,col,I,4)+
   rect(-79,-47,23,37,8,grad('amber'),I,4)+rect(56,-47,23,37,8,grad('amber'),I,4)+
   turn(-13,-35,-50,rect(-48,-62,26,24,5,P,I,3)+line('M-41 -55l10 10 M-41 -45l10 -10',M,2)))
}
function angle(i,t,still){
 // The back edge projects high in an inside corner. The front edge drops toward the viewer on an outside corner.
 const inside=i===1,u=inside?1:-1,a=out(t,-.05,.43),q=out(t,.37,.49),mark=out(t,.72,.5),pulse=step(t,.94,.57)
 let b=oval(227,246,153,17,I,.10)+oval(228,245,127,11,S,.12)
 if(inside){
   b+=path('M67 178L217 120L371 181L218 250Z',grad('wood'),I,4)
     +line('M97 191L250 133M137 208L289 150M175 226L328 167M215 244L366 184M159 169L309 211M123 182L270 229',S,1.6,'opacity=".40"')
     +path('M67 178L218 243L371 181V195L218 261L67 193Z',B,I,4)+line('M218 244V260',I,3)
   b+=mov(-26*(1-a),-34*(1-a),
      path('M69 76L219 21V146L69 203Z',grad('light'),I,4)+path('M56 68L207 12L219 21L69 76Z',W,I,4)+path('M56 68L69 76V203L56 195Z',B,I,4)+path('M70 188L219 132V147L70 203Z',L,I,3.2),a)
   b+=mov(35*(1-a),-34*(1-a),
      path('M219 21L368 77V204L219 147Z',grad('sea'),I,4)+path('M219 21L233 13L382 69L368 77Z',W,I,4)+path('M368 77L382 69V196L368 204Z',D,I,4)+path('M219 132L368 189V204L219 147Z',D,I,3.2),a)
   b+=ink('M219 21V147',127,q,O,9)+ink('M179 162L218 178L259 162',89,mark,O,5)
   b+=faint(mark,path('M181 156l-8 9 12 2M255 156l8 9 -12 2',O,O,2))
   b+=faint(a,group('matrix(1 -.376 0 1 103 99)',rect(0,0,52,45,2,W,I,3.2)+rect(7,7,38,31,1,grad('aqua'),I,2)+path('M7 34L19 22L29 31L35 26L45 37H7Z',M,I,1.6)+circ(34,15,4,O)))
   b+=faint(a,plant(315,203,.72))
 }else{
   b+=path('M60 190L211 124L381 187L226 260Z',grad('wall'),I,4)+path('M60 190L226 253L381 187V201L226 268L60 204Z',B,I,4)
   b+=mov(-22*(1-a),-22*(1-a),path('M91 31L222 87V238L91 182Z',grad('light'),I,4.5)+path('M91 164L222 219V238L91 182Z',L,I,3.5),a)
   b+=mov(22*(1-a),-22*(1-a),path('M222 87L353 31V182L222 238Z',grad('sea'),I,4.5)+path('M222 219L353 164V182L222 238Z',D,I,3.5),a)
   b+=mov(0,-20*(1-a),path('M91 31L108 24L222 72L336 24L353 31L222 87Z',W,I,4),a)
   b+=faint(a,group('matrix(1 .426 0 1 123 76)',rect(0,0,56,55,2,W,I,3.3)+rect(7,7,42,40,1,grad('aqua'),I,2)+path('M7 41L18 25L30 36L39 27L48 44H7Z',D,I,1.8)+circ(35,17,5,O)))
   b+=faint(a,plant(333,212,.77))+ink('M222 87V237',151,q,O,9)
   b+=ink('M195 76L222 67L249 76',60,mark,O,5)
   b+=faint(mark,line('M222 45V21 M201 50L190 31 M244 50L256 31',O,5))
 }
 if(!still)b+=faint(1-pulse,circ(inside?219:222,inside?149:87,4+pulse*36,'none',O,4*(1-pulse)))
 return b
}
function home(i,t,still){
 // One uninterrupted 180 degree flip, followed by the loose items dropping against the inverted interior.
 const loose=i===4
 const inv=still?0:loose?1:smooth(t,.22,1.08)
 const fall=loose&&!still?step(t,.0,.55):0,dy=fall===1?1:fall<.73?(fall/.73)**2:1-.12*Math.sin(Math.PI*(fall-.73)/.27)
 const rt=inv*180
 let b=oval(224,260,150,12,I,.11)
 const wood=path('M93 53H347V235H93Z',grad('light'),I,4)+rect(94,54,252,12,2,grad('wall'),I,3)
 let r=wood+rect(104,201,232,15,1,'#C5AD7F',I,3)
 r+=rect(88,215,264,23,3,loose?B:A,I,5)+seq(6,j=>line('M'+(103+j*43)+' 216v21',I,2))+rect(87,50,16,168,2,grad('sea'),I,4)+rect(336,50,16,168,2,grad('teal'),I,4)
 r+=rect(150,78,127,84,3,P,I,4)+rect(157,85,113,70,2,grad('aqua'),I,3)
 r+=line('M160 140L198 88M189 149L237 87M231 151L266 106',W,6,'opacity=".77"')+line('M213 85V154 M158 118H269',I,4)
 const furniture=still&&!loose?'':mov(0,-68*dy,sofa(210,211,1.04))+mov(0,-51*dy,plant(301,212,.82))
 if(!loose){
    r+=furniture
    r+=ink('M96 204V59 M344 59V205',294,out(t,1.3,.53),O,6)
    r+=ink('M91 228H348',260,out(t,1.6,.53),O,7)
 }else{
    r+=furniture
    if(still)return oval(220,236,168,18,I,.14)+plant(349,228,1.42)+sofa(193,235,1.73)
    if(!still)r+=faint(out(t,.15,.35),line('M129 185V115M118 129L129 115L140 129M248 192V155M237 168L248 155L259 168',O,5))
 }
 b+=turn(rt,220,144,r)
 if(!loose&&!still){
  const k=out(t,.05,.54)*(1-smooth(t,1.4,.27))
  b+=faint(k,line('M54 203Q16 129 74 72M45 75L75 69L77 99 M386 78Q419 157 366 216M365 189L364 217L392 216',O,7))
 }
 if(!still&&loose)b+=faint(1-step(t,.43,.56),line('M175 243l-8 18 M209 244v20M242 243l8 18',O,5))
 return b
}
function materials(i,t,still){
 const tile=i===5,u=tile?out(t,.02,.72):1,spread=tile?u:1+Math.sin(step(t,0,1)*Math.PI)*.12
 let b=oval(220,248,170,15,I,.1)
 function panel(x,y,face,edge,inner,top,opacity=1){
    return group('matrix(1 -.32 0 1 '+x+' '+y+')',path('M0 0L-16 -14H137L153 0Z',top,I,4)+path('M-16 -14L0 0V171L-16 157Z',edge,I,4)+rect(0,0,153,171,0,face,I,4)+inner,opacity)
 }
 b+=panel(65,80,'#A9B8A7','#739080',rect(2,2,149,167,0,grad('dots')),'#D1DCCF')
 const br=tile?B:grad('amber')
 const dx=(1-spread)*62
 b+=panel(150-dx,87,br,tile?'#AD8865':O,seq(12,j=>line('M'+(8+j*12.3)+' 9V161',tile?'#A58B69':'#CA591B',5)+line('M'+(11+j*12.3)+' 9V161',tile?'#E9CBA3':Y,2)),tile?'#F8E6BF':Y)
 const ff=tile?1:1-.72*out(t,.03,.42)
 b+=panel(242-dx*2,94,grad('aqua'),D,seq(4,j=>mov(77*(j%2),86*Math.floor(j/2),rect(1.5,1.5,73,82,3,j===1?'#C8E1D2':j===2?'#C5DED2':W,S,2.2)+line('M9 57L49 8 M19 64L52 24',j===0||j===3?'#DDDFD4':W,3,'opacity=".78"'))),W,ff)
 const bright=tile?242-dx*2:150-dx,h=tile?94:87;
 b+=group('matrix(1 -.32 0 1 '+bright+' '+h+')',ink('M0 170V0H153V171H0',650,out(t,.35,.5),O,6))
 if(!still){
  const xx=tile?332:168,yy=tile?181:132,tx=tile?136:302,ty=tile?219:58;
  const pop=spring(t,.58,.48)
  b+=faint(pop,line('M'+xx+' '+yy+'L'+tx+' '+ty,I,4.3)+circ(xx,yy,8,O,W,3))
  b+=scale(pop,tx,ty,rect(tx-65,ty-26,130,50,10,I)+text(tx,ty+11,tile?'瓷砖':'瓷砖胶',31,P))
 }
 return b
}

function contracts(i,t,still){
 const all=i===8
 // Keep the row order and baseline constant through the cut. Only the buyer of the main materials changes.
 let q=rect(19,17,408,256,18,'#E2EBDE',I,4)
 for(let j=0;j<3;j++){
    let at=all?(j*.57):[0,2.52,1.53][j],k=still?1:out(t,at,.33)
    let pulse=still?0:Math.sin(Math.PI*step(t,at,.54))
    let change=all&&j===0?(still?1:smooth(t,.07,.48)):0
    const y=63+82*j
    const responsibility=(isOwner,a)=>mov(0,0,rect(174,y-32,235,64,10,isOwner?'#F9AA4F':'#236255')+
        text(275,y+13,isOwner?'业主':'装修公司',36,isOwner?I:W)+
        circ(376,y,15,isOwner?I:'#D0F0D2')+tick(376,y,.82,isOwner?Y:I),a)
    if(j>0)q+=line('M40 '+(y-41)+'H405',I,1.8,'opacity=".24"')
    q+=text(84,y+14,['主材','辅材','人工'][j],40,I)
    q+=line('M136 '+y+'h24 M152 '+(y-8)+'l9 8 -9 8',I,4)
    // Keep only one label legible at a time while the main-material buyer changes.
    const cell=j===0?(all?responsibility(change<.5,1-.45*Math.sin(change*Math.PI)):responsibility(true,1)):responsibility(false,1)
    q+=mov(-14*(1-k),0,scale(1+.04*pulse,280,y,cell),all?1:k)
    if(!still&&all)q+=faint(pulse,rect(174,y-32,235,64,10,'none',A,6.5))
 }
 return q
}
function layout(x=0,y=0,s=1){
 let a=rect(38,50,350,196,3,'#F7E8C9',I,5)
 a+=rect(38,50,350,196,3,grad('rule'))
 a+=rect(49,61,89,99,0,'#C3DAD0')+rect(154,60,99,61,0,'#DCEAD9')
 a+=line('M39 246V50H388V246H154M89 246H39 M144 51V162H101 M67 162H39M144 119H168M204 119H258V52',I,12,'stroke-linecap="square"')
 a+=line('M90 247V185 M91 185A61 61 0 0 1 152 246 M169 119V84 M169 85A35 35 0 0 1 204 119',S,2.6)
 a+=rect(60,72,55,73,5,W,S,3)+rect(63,76,49,17,6,'#D6E7DB',S,2)+rect(62,97,51,46,2,M,S,2)
 a+=line('M75 100V141M98 100V141',P,2.5)
 a+=rect(166,63,79,26,4,P,S,3)+rect(173,69,27,14,3,C,S,2)+circ(222,75,6,S)
 a+=rect(293,75,75,146,14,L,S,3)+rect(313,78,43,68,10,M,S,3)+rect(313,148,43,69,10,M,S,3)+rect(350,72,23,152,10,D,I,3)+rect(294,72,60,16,5,L,I,3)+rect(294,207,60,16,5,L,I,3)
 a+=rect(243,154,43,51,17,B,S,3)+circ(264,169,9,W,I,2)
 a+=circ(190,177,15,D,I,3)+seq(6,j=>turn(j*60,190,177,oval(190,164,6,13,M,.95)))+circ(190,177,5,L)
 return group('translate('+x+' '+y+') scale('+s+')',a)
}
function briefing(i,t,still){
 let b=turn(-6,216,147,rect(78,52,278,197,8,B,I,4)+rect(88,40,280,196,8,P,I,4))
 b+=turn(4,218,148,rect(72,40,286,210,8,'#F9FCF3',I,4)+layout(84,46,.626)+
    line('M112 218H203M112 229H171M256 217H326',S,3))
 const pin=(x,y,label,ax,ay,delay,c)=>{
    const q=still?1:spring(t,delay,.54)
    let h=faint(out(t,delay,.3),line('M'+ax+' '+ay+'L'+x+' '+y,I,3.7)+circ(ax,ay,7,O,P,2.5))
    const ww=label.length===3?133:102
    h+=scale(q,x,y,rect(x-ww/2,y-24,ww,53,10,c,I,3.6)+text(x,y+14,label,32,c===I?P:I))
    return h
 }
 b+=pin(92,44,'设计师',150,94,0,A)+pin(359,91,'师傅',287,133,1.1,L)+pin(100,231,'业主',170,186,2.31,W)
 const q=still?1:spring(t,3.85,.51)
 b+=scale(q,327,219,circ(327,219,41,D,I,4)+tick(327,219,1.85,P))
 return b
}
function route(i,t,still){
 const points=[[120,274],[120,221],[221,221],[221,137],[281,137],[281,114],[314,114]]
 let b=rect(47,58,354,202,4,'#C1C9AF',I,3.8)+layout()
 b+=line('M40 25H386 M40 16V34 M386 16V34 M410 51V245M402 51H418 M402 245H418',S,2.8)
 const pathThrough=(pts,len)=>{
    let [x,y]=pts[0],d='M'+x+' '+y
    for(let k=1;k<pts.length;k++){
        const [xx,yy]=pts[k],l=Math.hypot(xx-x,yy-y);
        if(len<l){x=mix(x,xx,len/l);y=mix(y,yy,len/l);d+='L'+x+' '+y;break}
        len-=l;x=xx;y=yy;d+='L'+x+' '+y
    }
    return [d,x,y]
 }
 const k=still?1:smooth(t,.18,1.95)
 const [d,x,y]=pathThrough(points,354*k)
 b+=line(d,P,16)+line(d,O,9,'stroke-dasharray="15 9"')+circ(120,274,10,P,O,5)+circ(x,y,13,O,W,4)
 if(!still)b+=faint(.8*(1-step(t,2.07,.62)),circ(x,y,13+30*step(t,2.07,.62),'none',O,4))
 return b
}
function ceiling(i,t,still){
 const q=out(t,.10,.63), lit=still?1:smooth(t,.84,.32)
 let b=path('M65 52H373V238L332 224H111L65 238Z',grad('wall'),I,4)+path('M65 52L112 82V224L65 238Z',grad('aqua'),I,3)+path('M373 52L330 82V224L373 238Z',grad('sea'),I,3)
 b+=path('M65 238L112 223H330L373 238V251H65Z',grad('wood'),I,4)+rect(112,115,95,78,1,W,I,3.5)+rect(120,122,79,64,2,grad('aqua'),I,3)+line('M159 124V184 M121 148H198',I,3.5)+line('M131 164L150 144M131 177L150 157M170 150L187 130',W,3)
 b+=sofa(222,229,.86)+plant(314,229,.74)
 b+=path('M65 45H373L330 82H112Z','#608F82',I,4)+line('M99 43V20 M339 43V20 M87 20H351',I,4)
 b+=mov(0,-42*(1-q),path('M46 39H391V64H46Z',grad('aqua'),I,4)+path('M46 64H392L334 107H104Z',W,I,4)+
  path('M93 70H345L319 91H119Z',D,I,3.4)+path('M113 70H325L309 81H129Z',L,I,2.5)+
  line('M110 70L130 86H307L326 70',lit>.5?A:Y,6)+
  seq(3,j=>oval(143+j*76,99,9,4,lit>.5?O:S)),q)
 b+=faint(lit,seq(3,j=>path('M'+(134+j*76)+' 101h18l37 87h-92Z',grad('glow'),I,0)))
 return b
}
function swatch(i,t,still){
 let b=rect(57,26,320,238,9,grad('light'),I,4)+rect(59,29,315,208,5,grad('rule'))+rect(57,235,320,28,3,'#D5B486',I,3.6)
 b+=plant(328,235,1.15)
 let u=out(t,.15,.59)
 b+=faint(u,line('M31 128H403M202 10V275',D,3,'stroke-dasharray="8 8"')+rect(119,45,166,166,11,'none',O,4,'stroke-dasharray="8 9"'))
 b+=scale(.92+.08*u,202,128,circ(202,128,27,'none',O,6)+line('M161 128H243 M202 87V169',O,4),1-out(t,.81,.23))
 let pp=still?1:spring(t,.75,.53)
 b+=scale(pp,202,128,rect(145,74,123,125,12,D,I,4)+rect(139,66,123,125,12,W,I,4)+rect(151,79,48,97,6,grad('aqua'),I,3.5)+rect(202,79,48,97,6,grad('light'),I,3.5)+
 line('M159 89H191M210 165H242',L,5)+rect(167,144,15,6,3,O)+rect(218,144,15,6,3,S))
 if(!still)b+=faint(1-step(t,1.62,.6),circ(173,144,7+step(t,1.62,.6)*41,'none',O,4))
 return b
}
function square(i,t,still){
 let k=still?1:smooth(t,.35,1.06)
 let b=rect(60,29,322,210,5,grad('rule'))+line('M97 22V255 M65 206H382',S,3,'stroke-dasharray="7 8"')
 b+=turn(-10+10*k,97,206,rect(73,21,34,201,3,grad('sea'),I,4)+rect(74,24,30,198,2,grad('hatch')))
 b+=path('M73 206H381V235H73Z',grad('wood'),I,4)+rect(75,209,303,22,0,grad('hatch'))
 let m=still?1:out(t,.8,.67)
 b+=mov(29*(1-m),-24*(1-m),path('M107 49H150V164H352V206H107Z',grad('amber'),I,4)+seq(14,j=>line('M'+(127+j*16)+' 202v-'+(j%3===0?21:10),I,2.7))+seq(6,j=>line('M110 '+(62+j*17)+'h'+(j%3?10:20),I,2.6))+circ(129,179,7,P,I,2.7),m)
 b+=ink('M150 120H192V163',87,out(t,1.46,.46),O,6)
 b+=scale(spring(t,1.8,.62),271,95,num(273,127,'90°',84,I,'middle',700))
 b+=ink('M369 23V149',128,out(t,.15,1.13),S,3)+mov(369,mix(27,142,out(t,.15,1.13)),path('M-9 -10H9L14 0L0 24L-14 0Z',D,I,3))
 return b
}
function roughen(i,t,still){
 let u=still?1:smooth(t,.2,1.68)
 let b=rect(55,43,312,191,2,'#A2AAA1',I,4.5)+rect(55,43,312,191,2,grad('dots'))+
  path('M367 43L389 27V218L367 234Z','#687A73',I,4)+path('M55 43L77 27H389L367 43Z','#D2D1BE',I,4)
 // Dimples and highlights grow behind a passing textured roller.
 for(let j=0;j<12;j++){
   let x=68+26*j
   for(let k=0;k<7;k++){
     const a=Math.sin(17*j+39*k),y=58+26*k+5*a
     let g=out(12*u,j-.3,.76)
     b+=mov(x+2.7*Math.sin(k*79+j),y,
      scale(g,0,0,turn(a*21,0,0,path('M-9 1Q-4 -9 4 -6L11 -2L7 8L-3 10Z','#627168',I,1.75)+path('M-9 1Q-7 -10 2 -10L8 -5L1 2L-7 5Z','#E7E3C8',I,1.7))),g)
   }
 }
 let x=52+u*309
 const r=rect(-22,-81,39,162,13,grad('amber'),I,4.4)+rect(-21,-79,37,158,11,grad('dots'))+line('M-6 81V94H45V64',I,6)+rect(34,-10,23,83,10,D,I,4)
 if(!still)b+=mov(x,132,r,1-smooth(t,1.84,.27))
 let grow=out(t,1.73,.48)
 const roughLine='M56 255'+seq(15,j=>'l7 -'+(7+(j%3)*3)+' 6 '+(7+(j%3)*3)+' 8 0')
 b+=ink(roughLine,530,grow,O,5)
 return b
}
function arch(i,t,still){
 let b=oval(225,264,168,13,I,.09)+rect(59,23,313,230,2,grad('aqua'),I,4)
 b+=rect(62,27,306,222,0,grad('rule'))
 const opening='M151 253V135A77 77 0 0 1 305 135V253Z'
 b+=path(opening,grad('light'),I,4)+path('M151 216H305V251H151Z',grad('wood'),I,3)+line('M175 219L161 249 M201 219L200 249M232 219L240 249M266 219L285 249',S,1.7,'opacity=".38"')
 b+=path('M154 249V137A74 74 0 0 1 302 137V248H283V139A55 55 0 0 0 172 139V249Z',grad('teal'),I,3.6)
 b+=path('M172 251V139A55 55 0 0 1 283 139V251', 'none',S,3.2)
 b+=line('M219 87V119',I,3.5)+circ(219,135,10,A,I,2.6)+path('M194 131Q218 96 244 131Z',grad('amber'),I,3.2)
 b+=plant(251,217,.62)+rect(60,229,90,24,2,W,I,3)+rect(305,229,67,24,2,W,I,3)+plant(108,254,1.14)
 b+=ink('M151 249V135A77 77 0 0 1 305 135V249',477,out(t,.04,1.21),O,7.5)
 const a=out(t,1.14,.5)
 b+=faint(a,line('M195 239H254M204 232L194 239L204 246M245 232L255 239L245 246',I,4))
 return b
}
function draw(i,t,still=false){
 t=still?6:t
 return [null,angle,angle,home,home,materials,materials,contracts,contracts,briefing,route,ceiling,swatch,square,roughen,arch][i](i,t,still)
}
module.exports={I,S,M,D,L,P,W,O,A,Y,B,C,G,clip,mix,step,out,smooth,spring,fixed,group,mov,scale,turn,path,line,rect,circ,oval,text,num,faint,seq,ink,plus,tick,grad,svg,draw,layout,sofa,plant}


