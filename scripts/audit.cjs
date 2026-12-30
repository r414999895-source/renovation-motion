'use strict'
const fs=require('node:fs'),path=require('node:path'),{execFileSync}=require('node:child_process')
const {compile}=require('./project.cjs')
const {check,srt,overlay,exportRate}=require('./timeline.cjs')
const {read}=require('./motion.cjs')
const media=['base','art','type','music','sfx','preview']
const clean=f=>fs.readFileSync(f,'utf8').replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n').trimEnd()
const assert=(v,msg)=>{if(!v)throw Error(msg)}
function run(cmd,args){
  try{return execFileSync(process.env['RENOVATION_'+cmd.toUpperCase()]||cmd,args,{windowsHide:true,stdio:['ignore','pipe','pipe'],maxBuffer:12800000})}
  catch(e){throw Error(e.stderr?.toString().trim()||e.message)}
}
function verifyDoc(p,file){
  const doc=read(file),ref=overlay(p)
  assert(doc.ratio==='v'&&Array.isArray(doc.cards),'画幅或卡片结构不符')
  if(ref.exportFps!=null)assert(doc.exportFps!=null,"工程缺少预期导出帧率")
  if(doc.exportFps!=null)assert(Math.abs(doc.exportFps-(exportRate(p.fps)??p.fps))<.0001,'导出帧率与计划不一致')
  const eq=(x,y)=>Number.isFinite(x)&&Math.abs(x-y)*p.fps<.02
  const sort=cards=>[...cards].sort((a,b)=>a.start-b.start||a.kind.localeCompare(b.kind))
  const actual=sort(doc.cards),expected=sort(ref.cards)
  assert(actual.length===expected.length,'卡片数量不同，检查漏卡或重复卡')
  assert((doc.srt||[]).length===ref.srt.length,'srt 数量与字幕模式不符')
  for(const [i,e] of ref.srt.entries()){
    const a=doc.srt[i]
    assert(eq(a.start,e.start)&&eq(a.end,e.end)&&a.text===e.text,'第 '+(i+1)+' 句时间或原文不符')
  }
  for(const [i,e] of expected.entries()){
    const a=actual[i]
    assert(a.kind===e.kind&&eq(a.start,e.start)&&eq(a.end,e.end),'Overlay 卡 '+(i+1)+' 类型或起止帧不同')
    if(e.kind==='caption-track'){
      const entries=raw=>raw.trim().split(/\r?\n/).map(s=>s.split('|'))
      const lines=entries(a.params.lines),correct=entries(e.params.lines)
      assert(correct.length===lines.length,'动态字幕行数不一致')
      lines.forEach((line,j)=>{
        const target=correct[j]
        assert(eq(+line[0],+target[0])&&eq(+line[1],+target[1])&&line[2]===target[2],'字幕第 '+(j+1)+' 句时间、文字或高亮不符')
      })
    }else assert((a.params.text??a.params.title)===(e.params.text??e.params.title),'卡片文字不同 '+(i+1))
  }
  return actual.length+' 张卡，'+ref.srt.length+' 句动态字幕'
}
function verifyFile(p,kind,input,warn){
  const file=path.resolve(input),len=p.total/p.fps
  const args=['-v','error','-show_entries','stream=codec_type,codec_name,width,height,nb_frames,avg_frame_rate,start_time,duration,pix_fmt,sample_rate,channels:format=duration','-of','json',file]
  const info=JSON.parse(run('ffprobe',args)),v=info.streams.find(s=>s.codec_type==='video'),audio=info.streams.find(s=>s.codec_type==='audio')
  const alpha=kind==='art'||kind==='type',needsVideo=kind!=='music'&&kind!=='sfx'
  if(needsVideo)assert(v,'缺少视频流')
  if(!alpha)assert(audio,'缺少音频流')
  if(alpha&&audio)warn('透明层含声音，检查是否与外置音效重复')
  if(v){
    assert(v.width===1080&&v.height===1920,'不符合当前竖屏模板 1080×1920')
    const [n,d]=v.avg_frame_rate.split('/').map(Number)
    assert(Math.abs(n/d-p.fps)<.001,'帧率不同 '+n+'/'+d+' vs '+p.fps)
    if(v.nb_frames!=null)assert(+v.nb_frames===p.total,'视频帧数不同 '+v.nb_frames+' vs '+p.total)
    else warn('容器未提供总帧数，需解码计数')
    if(alpha){
      assert(/^(yuva|rgba|gbrap|argb|bgra|abgr|ya|ayuv)/.test(v.pix_fmt),'未检测到 Alpha 通道 '+v.pix_fmt)
      const event=kind==='art'?p.cards[0]:overlay(p).cards.sort((a,b)=>a.start-b.start)[0]
      if(!event)warn('无可抽查的透明事件，内容未验')
      if(event){
        const sec=kind==='art'?(event.start+Math.min(event.end-event.start-1,Math.round(p.fps*.75)))/p.fps:
          Math.min(event.end-1/p.fps,event.start+.85)
        const raw=run('ffmpeg',['-v','error','-nostdin','-ss',String(Math.max(0,sec)),'-i',file,'-map','0:v:0','-an','-vf','alphaextract,format=gray','-frames:v','1','-f','rawvideo','-'])
        assert(raw.length===1080*1920,'Alpha 采样失败')
        if(!raw.some(x=>x<25)||!raw.some(x=>x>180))warn('所抽帧透明度单一，需检查可见内容或空白区')
      }
    }
  }
  for(const s of [v,audio].filter(Boolean)){
    if(s.start_time==null)warn(s.codec_type+' 缺少起点，未验')
    if(s.duration==null)warn(s.codec_type+' 缺少流时长，仅参考容器')

    const tolerance=s===v? .5/p.fps : Math.max(1/p.fps,.024)
    assert(Math.abs(+((s.start_time)??0))<tolerance,'媒体流起点偏移 '+s.start_time+' 秒')
    assert(Math.abs(Number(s.duration??info.format.duration)-len)<tolerance,'时长偏离计划 '+(s.duration??info.format.duration)+' vs '+len)
  }
  if(audio&&(+audio.sample_rate!==48000||audio.channels!==2))warn('音频与主样片 48 kHz 双声道不同，核对项目设置')
  return [v&&v.codec_name+' '+v.pix_fmt+' '+(v.nb_frames??'?')+'f',audio&&audio.sample_rate+' Hz',len.toFixed(3)+'s'].filter(Boolean).join(' / ')
}
function main(){
  const [src,...args]=process.argv.slice(2)
  if(!src||!args.length||args.length%2)throw Error('用法 node audit.cjs 计划.json [--os 工程.json] [--srt 字幕.srt] [--base 口播.mp4] [--art 图解.mov] [--type 字层.mov] [--music 配乐.wav] [--sfx 音效.wav] [--preview 预览.mp4]')
  const p=compile(read(src))
  for(const w of check(p))console.warn('复核 '+w)
  let bad=0
  for(let i=0;i<args.length;i+=2){
    const key=args[i],kind=key.slice(2),file=args[i+1]
    try{
      assert(key.startsWith('--')&&[...media,'srt','os'].includes(kind),'未知轨道 '+key)
      let detail,partial=false
      if(kind==='os')detail=verifyDoc(p,file)
      else if(kind==='srt'){
        assert(clean(file)===srt(p).trimEnd(),'SRT 与计划原文、分句或时间不一致')
        detail=(p.captions||[]).length+' 句字幕'
      }else detail=verifyFile(p,kind,file,w=>{partial=true;console.warn('复核 '+kind+' '+w)})
      console.log((partial?'待复核 ':'通过 ')+kind+' '+detail)
    }catch(e){console.error('失败 '+kind+' '+e.message);bad++}
  }
  if(bad)process.exitCode=1
}
if(require.main===module)try{main()}catch(e){console.error(e.message);process.exitCode=1}
module.exports={verifyDoc,verifyFile}
