"""Recover candidate source windows for an approved 30fps reference, never write edits."""
from window4 import *

def decode(f):
    v=next(s for s in probe(f) if s['codec_type']=='video')
    if not 0<float(v['duration'])<=180:raise ValueError('需先分段')
    cmd=[binary('ffmpeg'),'-nostdin','-v','error','-xerror','-i',str(f),'-an','-vf',
        'fps=30,scale=36:64:force_original_aspect_ratio=increase:flags=area,crop=36:64',
        '-pix_fmt','gray','-f','rawvideo','-']
    p=sp.run(cmd,capture_output=True,creationflags=HIDE)
    if p.returncode or p.stderr or not p.stdout:raise ValueError('解码异常')
    return np.frombuffer(p.stdout,np.uint8).reshape(-1,64,36)

def score(src,ref):
    n=len(ref)
    if n<8 or len(src)<n:return None
    idx=np.linspace(2,n-3,7,dtype=int)
    best=None
    # Ignore top title and bottom subtitle band. Test common source crops.
    for scale,offset in [(1,0),(.85,.075),(.75,0),(.75,.125),(.7,.15)]:
        h,w=round(64*scale),round(36*scale)
        y,x=round(offset*64),(36-w)//2
        b=src[:,y+round(h*.2):y+round(h*.68),x:x+w]
        target=np.array([cv2.resize(q[13:44],(w,b.shape[1]),interpolation=cv2.INTER_AREA) for q in ref[idx]])
        dist=np.zeros(len(src)-n+1)
        for i,t in zip(idx,target):
            dist+=np.abs(b[i:i+len(dist)].astype('f')-t).mean((1,2))/len(idx)
        j=int(dist.argmin())
        if best is None or dist[j]<best[0]:best=(float(dist[j]),j,scale,offset)
    return best

def recover(master,folder,allow,spans):
    m=decode(master)
    results=[]
    for a,b in spans:
        if not 0<=a<b<=len(m):raise ValueError('参考片区间越界')
        results.append(dict(start=a,end=b,candidates=[]))
    skipped=[]
    for name in allow:
        f=(folder/name).resolve()
        if f.parent!=folder.resolve() or f.name!=name:raise ValueError('非授权文件')
        try:s=decode(f)
        except ValueError:skipped.append(name);continue
        for r in results:
            a,b=r['start'],r['end']
            match=score(s,m[a:b])
            if match:
                err,j,scale,offset=match
                r['candidates'].append(dict(file=name,inFrame=j,outFrame=j+b-a,mae=err,scale=scale,y=offset))
    for r in results:
        r['candidates']=sorted(r['candidates'],key=lambda x:x['mae'])[:3]
    return dict(adviceOnly=True,excluded=skipped,rows=results)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for a in ['master','folder','allow','spans','out']:ap.add_argument(a,type=Path)
    a=ap.parse_args()
    save(a.out,recover(a.master,a.folder,load(a.allow),load(a.spans)))
