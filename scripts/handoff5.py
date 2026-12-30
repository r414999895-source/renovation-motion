"""Prepare checked, offline 30fps handoff data. Never opens or writes a native draft."""
from pathlib import Path
import argparse,json,subprocess as sp,wave
from fractions import Fraction
from render_cache import digest,probe,binary,HIDE

def us(f):
    if type(f)!=int or f<0:raise ValueError('需要非负整数帧')
    return (f*1000000+15)//30

def clock(f):
    ms=(us(f)+500)//1000
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'

def layout(data):
    n=data['frames']
    if data['fps']!=30 or us(n)<=0:raise ValueError('仅支持 30 fps')
    seen=set()
    for lane in ('main','insert','alpha','voice','captions'):
        end=0
        for item in data.get(lane,[]):
            a,b=item['start'],item['end']
            if not end<=a<b<=n or (lane in ('main','voice') and a!=end):raise ValueError(lane+' 空档、重叠或越界')
            if lane=='captions':
                if not item['text'].strip():raise ValueError('空字幕')
            else:
                f=item['file']
                if not f or Path(f).name!=f or f in seen:raise ValueError('仅接受独立同目录素材')
                seen.add(f)
                prev=-1
                for at,k in item.get('zoom',[]):
                    if lane!='main' or not prev<at<b-a or not 100<=k<=120:raise ValueError('关键帧越界')
                    us(at);prev=at
            item.update(startUs=us(a),durationUs=us(b)-us(a))
            end=b
        if lane in ('main','voice') and end!=n:raise ValueError('主轨或原声未铺满')
    return data

def inspect(root,data):
    layout(data)
    for lane in ('main','insert','alpha','voice'):
        for r in data.get(lane,[]):
            path=(root/r['file']).resolve(strict=True)
            if path.parent!=root.resolve():raise ValueError('非本项目素材')
            streams=probe(path)
            s=streams[0]
            n=r['end']-r['start']
            if len(streams)!=1:raise ValueError('必须为单流，避免重复原声')
            if lane=='voice':
                with wave.open(str(path),'rb') as w:
                    if (w.getframerate(),w.getnchannels(),w.getnframes())!=(48000,2,n*1600):raise ValueError('PCM 时长或格式不符')
            else:
                if (s['width'],s['height'],int(s['nb_frames']),Fraction(s['avg_frame_rate']))!=(1080,1920,n,30):raise ValueError('尺寸、帧率或帧数错误')
                if lane=='alpha':
                    buf=sp.check_output([binary('ffmpeg'),'-v','error','-xerror','-i',str(path),'-vf','alphaextract,scale=72:128','-pix_fmt','gray','-f','rawvideo','-'],creationflags=HIDE)
                    if len(buf)!=n*9216:raise ValueError('透明层截断')
                    for j in (0,n//2,n-1):
                        part=buf[9216*j:9216*(j+1)]
                        if min(part)>20 or max(part)<200:raise ValueError('检查透明通道')
            sp.run([binary('ffmpeg'),'-nostdin','-v','error','-xerror','-i',str(path),'-f','null','-'],check=True,creationflags=HIDE)
            r['sha256']=digest(path)
    return data

def build(plan,out):
    if out.exists():raise FileExistsError(out)
    data=inspect(plan.resolve().parent,json.loads(plan.read_text('utf-8-sig')))
    srt=''.join(f"{i}\n{clock(c['start'])} --> {clock(c['end'])}\n{c['text']}\n\n" for i,c in enumerate(data.get('captions',[]),1))
    out.mkdir()
    (out/'timeline.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    (out/'captions.srt').write_text(srt,'utf-8-sig')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('plan',type=Path)
    ap.add_argument('out',type=Path)
    a=ap.parse_args()
    build(a.plan,a.out)
