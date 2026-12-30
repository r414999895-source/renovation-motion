'use strict'
const test=require('node:test'),assert=require('node:assert/strict')
const path=require('node:path'),fs=require('node:fs'),os=require('node:os'),crypto=require('node:crypto')
const {execFileSync}=require('node:child_process')
const {read,compile,verifyMedia}=require('./project.cjs')
const {check,overlay,srt,mark}=require('./timeline.cjs')
const {verifyDoc}=require('./audit.cjs')
const art=require('../assets/paper.cjs')
const asset=n=>path.join(__dirname,'../assets',n+'.json')
const fresh=()=>read(asset('project'))
const run=(name,...args)=>execFileSync(process.execPath,[path.join(__dirname,name+'.cjs'),...args],{encoding:'utf8',stdio:'pipe',windowsHide:true})
function scratch(t){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'renovation-test-'))
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}))
  return dir
}
for(const [name,digest] of Object.entries({
  example:'f9e032d7b9fdd3cdf4296ec671414f781a5e1eff517f2a5f5591637935868db7',
  quote:'39d92887728244726472e2c8c0421ae4081360f68b76c50b8551c5cf274fa040'
}))test(name+' v4 图解帧、SRT 与字层基准',()=>{
  const p=compile(read(asset(name))),h=crypto.createHash('sha256')
  check(p)
  for(let i=0;i<p.total;i++){
    const svg=art.frame(p,i)
    if(name==='quote'&&i>=222&&i<=224){
      assert.equal((svg.match(/>已含</g)||[]).length,3)
      assert(!svg.includes('另计'))
    }else h.update(svg)
  }
  assert.equal(h.update(srt(p)).update(JSON.stringify(overlay(p))).digest('hex'),digest)
})
test('延迟揭晓不泄露旧值',()=>{
  const p=read(asset('quote'))
  p.cards[2].rows[2].at=10
  assert(art.frame(p,231).includes('待对照'))
  assert(!art.frame(p,232).includes('待对照'))
})
test('分数帧率与累计采样',()=>{
  const p=compile(fresh())
  assert.equal(p.fps,30000/1001)
  assert.equal(overlay(p).exportFps,29.97)
  assert.equal(p.edit.segments.at(-1).sampleEnd,288288)
  assert(srt(p).includes('00:00:06,006'))
  const d=fresh()
  d.segments=Array.from({length:1001},(_,i)=>({id:String(i),frames:1,source:{id:'talk',inUs:0,outUs:33367}}))
  Object.assign(d,{moves:[],captions:[],titles:[],cards:[],captionMode:'none'})
  const rows=compile(d).edit.segments
  assert.equal(rows.at(-1).sampleEnd,Math.round(1001*48000*1001/30000))
  rows.slice(1).forEach((s,i)=>assert.equal(s.sampleStart,rows[i].sampleEnd))
})
test('改首段长度时各轨同步，素材排序无关',()=>{
  const d=fresh(),before=structuredClone(d)
  compile(d);assert.deepEqual(d,before)
  d.segments[0].frames=90;d.segments[0].source.outUs=4003000
  d.media.reverse()
  for(const key of ['guards','gestures'])d[key]=[{start:['b',0],end:['b',10],kind:'glint',x:20,y:20,w:5,h:5}]
  d.segments.push({id:'last',frames:105,tail:true})
  d.recap={title:'核对',tag:'要点',start:['last',0]}
  const p=compile(d);check(p)
  assert.deepEqual([p.captions[1].start,p.cards[0].rows[1].at,p.guards[0].start,p.gestures[0].start,...p.camera.cuts],[90,90,90,90,90])
  assert.deepEqual([p.titles[0].end,p.camera.moves[0][1],p.cards[0].end],[150,150,150])
  assert.deepEqual([p.total,p.edit.speechEnd,p.recap.start],[315,210,210])
  assert.equal(p.edit.segments[2].insert.id,'detail')
})
for(const [label,mutate,pattern] of [
  ['重复 ID',d=>d.media.push(d.media[0]),/重复/],
  ['错源',d=>d.segments[0].source.id='missing',/未知素材/],
  ['错时长',d=>d.segments[0].frames=90,/源时长/],
  ['越界',d=>d.captions[0].end=['a',61],/越界/],
  ['漏组',d=>delete d.segments[0].group,/group/],
  ['空档',d=>d.moves[0].start=['a',1],/缺帧/],
  ['重复控制',d=>d.moves.push(d.moves[0]),/重叠/],
  ['手填总时长',d=>d.total=180,/派生/],
  ['漏插镜依据',d=>delete d.segments[2].insert.evidence,/证据/]
])test('拦截'+label,()=>{const d=fresh();mutate(d);assert.throws(()=>compile(d),pattern)})
test('指纹校验能识别同路径换片',async t=>{
  const dir=scratch(t),d=fresh()
  for(const m of d.media){
    fs.writeFileSync(path.join(dir,m.path),m.id)
    m.sha256=crypto.createHash('sha256').update(m.id).digest('hex')
  }
  await verifyMedia(d,dir)
  fs.writeFileSync(path.join(dir,d.media[0].path),'other')
  await assert.rejects(verifyMedia(d,dir),/指纹不符/)
})
test('命令行构建、回读、覆盖保护与错误工程',t=>{
  const out=path.join(scratch(t),'build'),file=x=>path.join(out,x)
  run('motion','build',asset('project'),out)
  const json=file('overlay.json'),sub=file('subtitles.srt'),plan=file('plan.json')
  for(const src of [asset('project'),plan])run('audit',src,'--os',json,'--srt',sub)
  assert.throws(()=>run('motion','build',asset('project'),out),/已存在/)
  assert(!fs.readFileSync(file('preview.html'),'utf8').includes('主讲.mov'))
  const q=read(json);q.exportFps=30;fs.writeFileSync(json,JSON.stringify(q))
  assert.throws(()=>verifyDoc(read(plan),json),/帧率/)
  q.exportFps=29.97;q.srt[0].text='错字';fs.writeFileSync(json,JSON.stringify(q))
  assert.throws(()=>verifyDoc(read(plan),json),/原文/)
  assert.equal(mark({text:'不含还是不含',key:'不含',occurrence:2}),'不含还是*不含*')
})
