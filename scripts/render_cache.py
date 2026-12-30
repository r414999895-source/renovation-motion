"""Opt-in verified cache. Straight source previews and v4 transparent art only."""
import argparse,hashlib,json,os,shutil,subprocess as sp,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
HIDE=getattr(sp,'CREATE_NO_WINDOW',0)
def digest(file):
    with Path(file).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def key_for(spec):
    return hashlib.sha256(json.dumps(spec,sort_keys=True,allow_nan=False).encode()).hexdigest()
def publish(src,dest):
    with Path(src).open('rb') as inp,Path(dest).open('xb') as out:
        try:shutil.copyfileobj(inp,out,1024*1024)
        except BaseException:
            out.close()
            Path(dest).unlink(missing_ok=True)
            raise
def cached(spec,root,out,produce,verify):
    out=Path(out)
    if out.exists():raise FileExistsError(out)
    key=key_for(spec)
    root=Path(root).resolve()
    root.mkdir(parents=True,exist_ok=True)
    media=root/(key+out.suffix)
    checksum=root/(key+'.sha256')
    if out.resolve() in (media,checksum):raise ValueError('输出不能作为缓存条目')
    if media.is_file() and checksum.is_file() and digest(media)==checksum.read_bytes().decode('ascii','ignore').strip():
        verify(media)
        publish(media,out)
        return 'hit'
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        file=Path(tmp)/media.name
        produce(file)
        verify(file)
        stamp=Path(tmp)/checksum.name
        stamp.write_text(digest(file),'ascii')
        publish(file,out)
        os.replace(file,media)
        os.replace(stamp,checksum)
    return 'miss'
def binary(name):
    p=shutil.which(os.environ.get('RENOVATION_'+name.upper(),name))
    if not p:raise FileNotFoundError(name)
    return str(Path(p).resolve())
def probe(file):
    return json.loads(sp.check_output([binary('ffprobe'),'-v','error','-show_streams','-of','json',str(Path(file).resolve())],creationflags=HIDE))['streams']
def check_media(file,frames,alpha=False):
    streams=probe(file)
    v=next(s for s in streams if s['codec_type']=='video')
    audio=[s for s in streams if s['codec_type']=='audio']
    if int(v.get('nb_frames',-1))!=frames or (v['width'],v['height'])!=(1080,1920):
        raise ValueError('帧数或尺寸不匹配')
    if alpha:
        if audio or v['codec_name']!='prores' or not v['pix_fmt'].startswith('yuva'):raise ValueError('透明层不匹配')
    elif v['codec_name']!='h264' or v['avg_frame_rate']!='30/1' or len(audio)!=1 or audio[0]['sample_rate']!='48000' or abs(float(audio[0]['duration'])-frames/30)>.034:
        raise ValueError('预览帧率、音轨或时长不匹配')
FILTER='fps=30,scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1,format=yuv420p'
CODECS={'cpu':['libx264','-preset','veryfast','-crf','16','-threads','4'],
        'gpu':['h264_nvenc','-preset','p4','-rc','vbr','-cq','18','-b:v','0']}
def preview_cmd(ff,source,start,frames,mode,target):
    return [ff,'-nostdin','-v','error','-n','-ss',f'{start/1e6:.6f}','-i',str(source),
        '-map','0:v:0','-map','0:a:0','-t',f'{frames/30:.9f}','-vf',FILTER,
        '-c:v',*CODECS[mode],'-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
        '-c:a','aac','-ar','48000','-ac','2','-b:a','224k','-movflags','+faststart',str(target)]
def preview(source,start,frames,mode,root,out):
    source=Path(source).resolve()
    if not source.is_file() or Path(out).suffix.lower()!='.mp4' or start<0 or frames<1:
        raise ValueError('需要本地有声素材和新 MP4，源入点为非负微秒')
    ff=binary('nvenc') if mode=='gpu' and os.environ.get('RENOVATION_NVENC') else binary('ffmpeg')
    spec=dict(type='source',source=digest(source),ffmpeg=digest(ff),
              args=preview_cmd('ff','src',start,frames,mode,'dst'))
    def produce(target):
        sp.run(preview_cmd(ff,source,start,frames,mode,target),check=True,creationflags=HIDE)
    return cached(spec,root,out,produce,lambda p:check_media(p,frames))
def art(plan,root,out,font):
    plan=Path(plan).resolve()
    if Path(out).suffix.lower()!='.mov' or not font:raise ValueError('需新 MOV 及实际字体文件')
    node,ff=binary('node'),binary('ffmpeg')
    sharp=Path(os.environ['RENOVATION_SHARP']).resolve()
    env={**os.environ,'RENOVATION_FFMPEG':ff,'RENOVATION_SHARP':str(sharp)}
    js="""const [base,plan]=process.argv.slice(1)
    const {compile,read}=require(base+'/project.cjs'),p=compile(read(plan))
    for(const x of require(base+'/timeline.cjs').check(p))console.error(x)
    const {fps,total,cards,gestures,recap,layout}=p
    console.log(JSON.stringify({fps,total,cards,gestures,recap,layout,rate:p.edit?.rate,
        sharp:require(process.env.RENOVATION_SHARP).versions,node:process.version}))"""
    params=json.loads(sp.check_output([node,'-e',js,str(HERE),str(plan)],env=env,creationflags=HIDE))
    scripts=[HERE/x for x in ['motion.cjs','timeline.cjs','project.cjs']]+[HERE.parent/'assets'/x for x in ['paper.cjs','scenes.cjs']]
    spec=dict(type='art',params=params,ffmpeg=digest(ff),fonts=[digest(f) for f in font],
              scripts=[digest(p) for p in scripts])
    def produce(target):
        sp.run([node,HERE/'motion.cjs','mov',plan,target],env=env,check=True,creationflags=HIDE)
    return cached(spec,root,out,produce,lambda p:check_media(p,params['total'],True))
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['cpu','gpu','art'])
    ap.add_argument('input',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--cache',required=True,type=Path)
    ap.add_argument('--start-us',type=int,default=0)
    ap.add_argument('--frames',type=int)
    ap.add_argument('--font',action='append',type=Path)
    a=ap.parse_args()
    if a.mode=='art':
        if a.start_us or a.frames is not None:ap.error('图解只缓存完整轨')
        status=art(a.input,a.cache,a.output,a.font)
    else:
        if not a.frames:ap.error('指定 --frames')
        status=preview(a.input,a.start_us,a.frames,a.mode,a.cache,a.output)
    print(status)
