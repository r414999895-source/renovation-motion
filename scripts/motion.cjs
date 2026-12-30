'use strict'
// 起草只依赖 Node。仅在写 MOV 时加载 sharp 并启动 FFmpeg。
const fs=require('node:fs'),path=require('node:path'),{spawn}=require('node:child_process'),{once}=require('node:events')
const {check,srt,overlay}=require('./timeline.cjs')
const art=require('../assets/paper.cjs')
const asset=file=>fs.readFileSync(path.join(__dirname,'../assets',file),'utf8')
const {read,compile,verifyMedia}=require('./project.cjs')
const put=(file,data)=>fs.writeFileSync(file,data,{flag:'wx',encoding:'utf8'})
const json=o=>JSON.stringify(o,null,2)+'\n'
function html(plans){
  // Do not embed source paths, transcripts or review metadata in the HTML.
  plans=plans.map(({edit,camera,...visual})=>visual)
  const tokens={SCENES:asset('scenes.cjs'),PAPER:asset('paper.cjs'),DATA:JSON.stringify(plans).replaceAll('<','\\u003c').replaceAll('\u2028','\\u2028').replaceAll('\u2029','\\u2029')}
  return asset('viewer.html').replace(/\/\*@(SCENES|PAPER|DATA)@\*\//g,(_,n)=>tokens[n])
}
function build(p,folder){
  if(fs.existsSync(folder))throw Error('输出目录已存在，请使用新版本目录，避免替换既有素材。')
  fs.mkdirSync(folder,{recursive:true})
  const write=(n,s)=>put(path.join(folder,n),s)
  write('plan.json',json(p));write('preview.html',html([p]))
  const doc=overlay(p)
  if(doc.cards.length)write('overlay.json',json(doc))
  if(p.captions?.length&&p.captionMode!=='none')write('subtitles.srt','\uFEFF'+srt(p))
  if(p.cards.length){
    fs.mkdirSync(path.join(folder,'cards'));fs.mkdirSync(path.join(folder,'icons'))
    p.cards.forEach((c,j)=>{
      const file=String(j+1).padStart(2,'0')+'.svg'
      write('cards/'+file,art.card(p,j));write('icons/'+file,art.icon(p,j))
    })
  }
  if(p.recap)write('recap.svg',art.frame(p,p.total-1))
  console.log('已写入 '+path.resolve(folder)+'，标题和字幕工程 '+doc.cards.length+' 张卡。总长 '+(p.total/p.fps).toFixed(6)+' 秒。')
}
async function render(p,dest,from=0,until=p.total){
  if(![from,until].every(Number.isSafeInteger)||from<0||until>p.total||until<=from)throw Error('片段范围应为 [入帧,出帧)，不能超过总帧数')
  if(path.extname(dest).toLowerCase()!=='.mov')throw Error('透明视频输出应为 .mov')
  if(fs.existsSync(dest))throw Error('请用尚不存在的 MOV 文件名')
  const sharp=process.env.RENOVATION_SHARP?require(path.resolve(process.env.RENOVATION_SHARP)):require('sharp')
  sharp.concurrency(2);sharp.cache({files:0,memory:32,items:32})
  const proc=spawn(process.env.RENOVATION_FFMPEG||'ffmpeg',['-nostdin','-hide_banner','-loglevel','error','-n','-f','image2pipe','-framerate',p.edit?.rate?p.edit.rate.num+'/'+p.edit.rate.den:String(p.fps),'-c:v','png','-i','pipe:0','-an','-vf','scale=1080:1920:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuva444p10le,premultiply=inplace=1','-c:v','prores_ks','-profile:v','4444','-pix_fmt','yuva444p10le','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',path.resolve(dest)],{stdio:['pipe','ignore','inherit'],windowsHide:true})
  let failure,prev,buf
  const done=new Promise(resolve=>{proc.once('error',e=>{failure=e;resolve(-1)});proc.once('close',resolve)})
  proc.stdin.on('error',e=>{if(!failure)failure=e})
  try{
    for(let f=from;f<until;f++){
      if(failure)throw failure
      const svg=art.frame(p,f)
      if(prev!==svg){buf=await sharp(Buffer.from(svg)).ensureAlpha().png({compressionLevel:2}).toBuffer();prev=svg}
      if(failure)throw failure
      if(!proc.stdin.write(buf))await once(proc.stdin,'drain')
    }
  }finally{proc.stdin.end()}
  const code=await done
  if(failure)throw failure
  if(code!==0)throw Error('FFmpeg 失败，检查编码器 prores_ks 及输出目录')
  console.log('已生成 '+dest+'，'+(until-from)+' 帧，起始帧 '+from+'，预乘 Alpha，仅图解层。')
}
async function main(){
  const [cmd,input,out,a,b,...more]=process.argv.slice(2)
  const usage='用法\n  node motion.cjs check 计划.json\n  node motion.cjs media 主表.json\n  node motion.cjs build 计划.json 新目录\n  node motion.cjs frame 计划.json 新.svg 帧号\n  node motion.cjs mov 计划.json 新.mov [入帧 出帧]\n  node motion.cjs view 计划.json 新.html [计划2.json ...]'
  if(!input||!['check','media','build','frame','mov','view'].includes(cmd)||(!['check','media'].includes(cmd)&&!out))throw Error(usage)
  function verified(file){
    const p=compile(read(file)),alerts=check(p)
    console.log(p.name+' · '+p.fps+' fps · '+p.total+' 帧 · '+p.cards.length+' 组图解 · '+(p.captions?.length||0)+' 句 · '+(p.titles?.length||0)+' 个标题')
    for(const note of alerts)console.warn('复核 '+note)
    return p
  }
  const p=verified(input)
  if(cmd==='check')return
  if(cmd==='media'){
    await verifyMedia(read(input),path.dirname(path.resolve(input)))
    console.log('全部素材指纹一致')
    return
  }
  if(cmd==='build')return build(p,out)
  if(cmd==='frame')return put(out,art.frame(p,Number(a)))
  if(cmd==='view')return put(out,html([p,...[a,b,...more].filter(Boolean).map(verified)]))
  if((a!==undefined&&b===undefined)||more.length)throw Error(usage)
  await render(p,out,a===undefined?0:Number(a),b===undefined?p.total:Number(b))
}
module.exports={build,render,html,read}
if(require.main===module)main().catch(e=>{console.error(e.message);process.exitCode=1})
