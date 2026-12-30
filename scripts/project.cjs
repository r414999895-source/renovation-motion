'use strict'
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
const ok=(v,msg)=>{if(!v)throw Error(msg)}
const uint=x=>Number.isSafeInteger(x)&&x>=0
const positive=x=>uint(x)&&x>0
const name=x=>typeof x==='string'&&x.trim().length>0
const read=file=>JSON.parse(fs.readFileSync(file,'utf8').replace(/^\uFEFF/,''))
function index(list,label){
  ok(Array.isArray(list)&&list.length,label+' 应为非空数组')
  const map=new Map()
  for(const x of list){
    ok(name(x?.id)&&!map.has(x.id),label+' 缺少或重复 ID '+x?.id)
    map.set(x.id,x)
  }
  return map
}
// Round the absolute boundary exactly once, even for NTSC rates.
function boundary(f,hz,rate){
  const d=BigInt(rate.num),numerator=BigInt(f)*BigInt(hz)*BigInt(rate.den)
  const value=Number((2n*numerator+d)/(2n*d))
  ok(uint(value),'时间超出安全范围')
  return value
}
function compile(doc){
  if(doc.schemaVersion===undefined){
    ok(doc.segments===undefined&&doc.rate===undefined,'新主表必须注明 schemaVersion')
    return doc
  }
  ok(doc.schemaVersion===1,'不支持的主表版本')
  const {schemaVersion,rate,sampleRate=48000,media,segments,moves=[],...plan}=doc
  ok(positive(rate?.num)&&positive(rate.den)&&positive(sampleRate),'时间基或采样率错误')
  for(const key of ['fps','total','edit','camera'])ok(!(key in plan),'派生字段禁止手填 '+key)
  const sources=index(media,'media'),byId=index(segments,'segments')
  for(const m of media){
    ok(name(m.path)&&(!('sha256' in m)||/^[a-f0-9]{64}$/i.test(m.sha256)),'素材路径或指纹错误 '+m.id)
  }
  function clip(c){
    ok(sources.has(c?.id)&&uint(c.inUs)&&uint(c.outUs)&&c.outUs>c.inUs,'未知素材或源区间错误 '+c?.id)
  }
  const samples=f=>boundary(f,sampleRate,rate)
  let total=0
  const direct=[],cuts=[],ranges=new Map()
  function checkLength(c,s){
    if(c==null)return
    const delta=Math.abs((c.outUs-c.inUs)*rate.num/(1e6*rate.den)-s.frames)
    ok(delta<=1 || name(c.mapping),'源时长与帧数不符，请更新源出点或注明变速/映射依据 '+s.id)
  }
  for(const s of segments){
    ok(positive(s.frames)&&uint(total+s.frames),'片段帧数错误 '+s.id)
    if(s.tail===true){
      ok(s===segments.at(-1)&&!s.group&&!s.insert&&!s.proxy,'尾板须在最后且不含插镜或运镜组')
      if(s.source!=null)clip(s.source)
    }else{
      clip(s.source)
      if(moves.length)ok('group' in s,'有运镜时明确填写 group，完全遮挡填 null '+s.id)
    }
    if(s.proxy!=null)clip(s.proxy)
    if(s.insert!=null){
      clip(s.insert)
      ok(name(s.insert.evidence),'插镜需记录证据等级 '+s.id)
    }
    if(!s.tail)for(const c of [s.source,s.proxy,s.insert])checkLength(c,s)
    const start=total,end=total+s.frames
    total=end
    const row={...s,start,end,sampleStart:samples(start),sampleEnd:samples(end)}
    ranges.set(s.id,row)
    const prev=cuts.at(-1)
    if(s.group!=null)ok(name(s.group),'出镜组为空')
    if(prev?.group&&s.group)direct.push(start)
    cuts.push(row)
  }
  function at(ref){
    ok(Array.isArray(ref)&&ref.length===2&&byId.has(ref[0]),'无效段锚点 '+JSON.stringify(ref))
    const row=ranges.get(ref[0]),offset=ref[1]==='end'?row.frames:ref[1]
    ok(uint(offset)&&offset<=row.frames,'锚点越界 '+ref)
    return row.start+offset
  }
  for(const key of ['cards','titles','captions','guards','gestures']){
    if(plan[key]!=null)plan[key]=plan[key].map(e=>({...e,start:at(e.start),end:at(e.end)}))
  }
  for(const c of plan.cards||[]){
    const local=x=>Array.isArray(x)?at(x)-c.start:x
    if(c.rows)c.rows=c.rows.map(r=>({...r,at:local(r.at)}))
    if(c.anchors)c.anchors=c.anchors.map(([f,t])=>[local(f),t])
  }
  if(plan.recap)plan.recap={...plan.recap,start:at(plan.recap.start)}
  const speechEnd=cuts.at(-1).tail?cuts.at(-1).start:total
  if(cuts.at(-1).tail&&plan.recap)ok(plan.recap.start===speechEnd,'速查与尾板起点不符')
  for(const [i,c] of (plan.captions||[]).entries()){
    ok(c.end<=speechEnd,'字幕延伸到尾板')
    if(c.text==null){
      const row=ranges.get(doc.captions[i].start[0])
      ok(c.start===row.start&&c.end===row.end,'拆句须填写字幕文字')
      c.text=row.text
    }
  }
  const visible=cuts.filter(s=>s.group).map(s=>[s.start,s.end])
  let last=0
  ok(Array.isArray(moves),'moves 应为数组')
  const track=moves.map(m=>{
    const a=at(m.start),b=at(m.end)
    ok(a>=last&&b>a&&[m.from,m.to].every(z=>Number.isFinite(z)&&z>=100)&&(b-a>1||m.from===m.to),'运镜逆序、重叠或参数错误')
    last=b
    return [a,b,m.from,m.to]
  })
  for(const [a,b] of visible){
    let f=a
    for(const [lo,hi] of track)if(lo<=f&&f<hi)f=hi
    ok(f>=b,'真人运镜缺帧 '+f+'，停留请显式填写')
  }
  return {...plan,total,fps:rate.num/rate.den,
    edit:{rate,sampleRate,media,speechEnd,segments:cuts},
    camera:{frames:total,moves:track,cuts:direct,visible}}
}
async function verifyMedia(doc,root){
  ok(doc.schemaVersion===1,'旧计划没有可核对的素材清单')
  compile(doc)
  for(const m of doc.media){
    ok(m.sha256,'素材未登记 SHA-256 '+m.id)
    const hash=crypto.createHash('sha256')
    for await(const buf of fs.createReadStream(path.resolve(root,m.path)))hash.update(buf)
    ok(hash.digest('hex')===m.sha256.toLowerCase(),'素材指纹不符 '+m.id)
  }
}
module.exports={read,compile,verifyMedia,boundary}
