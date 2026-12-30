"""Offline 30fps B-roll track. Preserve separate cuts for replacement."""
from pathlib import Path
import argparse,json,subprocess as sp,os,tempfile
from render_cache import probe,binary,HIDE,digest
from handoff5 import us

def intervals(data):
    n=data['frames']
    if data['fps']!=30 or us(n)==0:raise ValueError('仅支持 30 fps')
    result=[]
    cursor=0
    for r in data['insert']:
        a,b=r['start'],r['end']
        if not cursor<=a<b<=n or not r['file']:raise ValueError('插镜区间错误')
        us(a);us(b)
        if cursor<a:result.append((cursor,a,None))
        result.append((a,b,r['file']))
        cursor=b
    if cursor<n:result.append((cursor,n,None))
    return result

def local(root,name):
    path=(root/name).resolve(strict=True)
    if Path(name).is_absolute() or not path.is_relative_to(root.resolve()) or not path.is_file():raise ValueError('非项目素材')
    return path

def render(plan,dest):
    if dest.exists() or dest.suffix.lower()!='.mov':raise ValueError('指定新 MOV')
    root=plan.resolve().parent
    data=json.loads(plan.read_text('utf-8-sig'))
    args=[];parts=[];i=0
    for start,end,name in intervals(data):
        n=end-start
        if name:
            f=local(root,name)
            streams=probe(f)
            v=streams[0]
            if len(streams)!=1 or (v['width'],v['height'],int(v['nb_frames']),v['avg_frame_rate'])!=(1080,1920,n,'30/1'):
                raise ValueError('需已精切无声竖屏片段 '+name)
            args.extend(['-threads','1','-i',str(f)])
            label=f'[{i}:v]format=yuva444p10le'
            i+=1
        else:
            label='color=black@0.0:s=1080x1920:r=30,format=yuva444p10le'
        parts.append(f'{label},trim=end_frame={n},settb=1/30,setpts=N,setsar=1[v{len(parts)}]')
    graph=';'.join(parts)+';'+''.join('[v%d]'%j for j in range(len(parts)))+f'concat=n={len(parts)}:v=1:a=0,settb=1/30,setpts=N[out]'
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        f=Path(tmp)/'overlay.mov'
        sp.run([binary('ffmpeg'),'-nostdin','-xerror','-v','error','-n',*args,'-filter_complex_threads','2','-filter_complex',graph,'-map','[out]','-an','-r','30','-c:v','prores_ks','-profile:v','4444','-threads','3','-pix_fmt','yuva444p10le',str(f)],check=True,creationflags=HIDE)
        verify(f,data)
        if dest.exists():raise FileExistsError(dest)
        os.link(f,dest)

def verify(f,data):
    cmd=[binary('ffmpeg'),'-nostdin','-v','error','-xerror','-threads','3','-i',str(f),'-vf','alphaextract,scale=8:8','-pix_fmt','gray','-fps_mode','passthrough','-f','rawvideo','-']
    buf=sp.check_output(cmd,creationflags=HIDE)
    if len(buf)!=data['frames']*64:raise ValueError('帧数不符')
    for a,b,name in intervals(data):
        part=buf[a*64:b*64]
        if (name and min(part)<240) or (not name and max(part)>15):raise ValueError(f'透明区间错误 {a}-{b}')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('plan',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    render(args.plan,args.out)
