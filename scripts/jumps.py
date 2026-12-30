"""Audit known direct joins on an upright portrait master, without modifying edits."""
import hashlib,argparse,json,sys,subprocess as sp
from pathlib import Path
from fractions import Fraction
from camera import sample_plan
from render_cache import probe,binary,HIDE
try:
    import cv2
except ModuleNotFoundError:
    sys.path.append(str(Path.home()/'.codex/renovation-cv-v43'))
    import cv2
import numpy as np
cv2.setNumThreads(1)

def pair(a,b):
    if a.shape!=b.shape or a.shape!=(640,360):raise ValueError('需要 360×640 灰度图')
    mask=np.zeros_like(a)
    mask[96:320,14:346]=255
    mask[132:,91:259]=0
    x=cv2.goodFeaturesToTrack(a,240,.005,5,mask=mask)
    if x is None or len(x)<8:return None
    y,ok,err=cv2.calcOpticalFlowPyrLK(a,b,x,None)
    back,rev,_=cv2.calcOpticalFlowPyrLK(b,a,y,None)
    keep=(ok*rev).ravel().astype(bool)&(np.linalg.norm((back-x)[:,0],axis=1)<1.1)&(err.ravel()<25)
    x,y=x[keep,0],y[keep,0]
    if len(x)<8:return None
    m,inliers=cv2.estimateAffinePartial2D(x,y,method=cv2.RANSAC,ransacReprojThreshold=1.25)
    if m is None:return None
    k=inliers.ravel()>0
    if k.sum()<8 or k.mean()<.45 or np.ptp(x[k,0])<125:return None
    return dict(points=int(k.sum()),scalePct=float((np.linalg.norm(m[:,0])-1)*100),
                px360=float(np.median(np.linalg.norm(y[k]-x[k],axis=1))))

def assess(a,b,c,d):
    mid=pair(b,c)
    sides=[u for u in (pair(a,b),pair(c,d)) if u]
    if not mid or not sides:return {'state':'review'}
    px=max(u['px360'] for u in sides)
    zoom=max(abs(u['scalePct']) for u in sides)
    alert=mid['px360']>max(1.8,px*3) or abs(mid['scalePct'])>max(1.2,zoom*3)
    return dict(**mid,localPx=px,localScale=zoom,state='jump' if alert else 'stable')

def audio_hash(video):
    # Compare encoded AAC payload with the locked reference, independent of MP4 metadata.
    cmd=[binary('ffmpeg'),'-nostdin','-v','error','-xerror','-i',str(Path(video).resolve()),
         '-map','0:a:0','-c:a','copy','-f','adts','-']
    with sp.Popen(cmd,stdout=sp.PIPE,creationflags=HIDE) as p:
        h=hashlib.sha256()
        for b in iter(lambda:p.stdout.read(262144),b''):h.update(b)
        if p.wait() or h.digest()==hashlib.sha256().digest():raise ValueError('需有效的 AAC 原声')
    return h.hexdigest()

def context(frames,f):
    nearby=[]
    for i in range(f-14,f+16):
        if i-1 not in frames or i not in frames:continue
        a,b=frames[i-1],frames[i]
        diff=float(cv2.absdiff(a[152:380,98:262],b[152:380,98:262]).mean())
        bg=pair(a,b)
        nearby.append((i,diff,bg['px360'] if bg else None))
    return dict(centerMAD=next(v for i,v,_ in nearby if i==f),
        centerTypical=float(np.median([v for i,v,_ in nearby if i!=f])),
        maxBackgroundPx1080=max((3*v for _,_,v in nearby if v!=None),default=None))

def audit(plan,video):
    _,flags=sample_plan(plan)
    cuts=plan['camera']['cuts']
    v=next(x for x in probe(video) if x['codec_type']=='video')
    rate=plan.get('edit',{}).get('rate')
    fps=Fraction(rate['num'],rate['den']) if rate else Fraction(str(plan['fps']))
    if fps!=30:raise ValueError('当前成片光流仅支持 30 fps，其他帧率沿用原检查')
    if (v['width'],v['height'])!=(1080,1920) or int(v['nb_frames'])!=plan['total'] or any(Fraction(v[r])!=fps for r in ('r_frame_rate','avg_frame_rate')):
        raise ValueError('需与计划帧数和帧率一致的正立 1080×1920 恒帧率成片')
    total=plan['total']
    due={}
    for f in cuts:due.setdefault(min(f+15,total-1),[]).append(f)
    rows=[]
    frames={}
    cmd=[binary('ffmpeg'),'-nostdin','-v','error','-xerror','-i',str(Path(video).resolve()),'-map','0:v:0','-vf','scale=360:640:flags=area','-pix_fmt','gray','-fps_mode','passthrough','-f','rawvideo','-']
    with sp.Popen(cmd,stdout=sp.PIPE,creationflags=HIDE) as proc:
        for f in range(plan['total']):
            buf=proc.stdout.read(360*640)
            if len(buf)!=360*640:raise ValueError('成片截断')
            frames[f]=np.frombuffer(buf,np.uint8).reshape(640,360)
            frames.pop(f-31,None)
            for cut in due.get(f,[]):
                r={'state':'review'}
                if 2<=cut<=total-2:
                    r=assess(*(frames[i] for i in range(cut-2,cut+2)))
                    r.update(context(frames,cut))
                rows.append(dict(frame=cut,seconds=cut/plan['fps'],plannedDelta=flags.get(cut),**r))
        if proc.stdout.read() or proc.wait():raise ValueError('解码异常')
    return rows

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for item in ['plan','video','out']:ap.add_argument(item,type=Path)
    ap.add_argument('--locked-aac',type=Path)
    a=ap.parse_args()
    rows=audit(json.loads(a.plan.read_text('utf-8-sig')),a.video)
    audio=None
    if a.locked_aac:
        audio={'master':audio_hash(a.video),'locked':audio_hash(a.locked_aac)}
    with a.out.open('x',encoding='utf8') as fp:json.dump(dict(cuts=rows,audio=audio),fp,indent=2)
    if (audio and audio["master"]!=audio["locked"]) or any(r['state']!='stable' or r['plannedDelta'] for r in rows):sys.exit(2)

