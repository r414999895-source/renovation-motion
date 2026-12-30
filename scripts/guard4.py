"""Audit only, fixed anchor and screen-space protected overlays. Frames are group-local."""
from keyframes4 import *
from camera import affine

def audit(track,job):
    rows=track['rows']
    n=track['frames']
    if not n or [r['frame'] for r in rows]!=list(range(n)):raise ValueError('请逐帧跟踪，需 --hz 30')
    expected=job.get('hands',2)
    if expected not in [0,1,2]:raise ValueError('手数错误')
    safe=job.get('safe',[0,0,1080,1920])
    errors=[]
    if not track.get('handsEnabled') and expected:errors.append('未启用手部')
    if job.get('locked'):errors.append('锁定')
    anchor=job.get('anchor')
    if anchor is None:
        good=[r['eyes'] for r in rows if r['count']==1]
        anchor=np.median(good,axis=0).tolist() if good else [540,960]
    moves=job['moves']
    if not moves or moves[0][0]!=0 or moves[-1][1]!=n or any(a[1]!=b[0] for a,b in zip(moves,moves[1:])):raise ValueError('曲线未覆盖整组')
    z,flags=zoom_track(n,moves,job.get('cuts',[]))
    if flags:errors.append('切点超限')
    if max(z)>120:errors.append('超出默认峰值')
    events=[]
    for r,k in zip(rows,z):
        f=r['frame']
        boxes=[]
        if r['count']!=1:events.append([f,'人物不确定'])
        else:
            x,y,X,Y=r['box']
            boxes.append(('头部估计',[x,y-.65*(Y-y),X,Y]))
        if len(r['hands'])<expected:events.append([f,'手部待确认'])
        for h in r['hands']:boxes.append(('手',h['box']))
        for b in job.get('tools',[]):
            if b['start']<=f<b['end']:boxes.append(('工具',b['box']))
        for name,b in boxes:
            limit=cap_for(b,anchor,safe)
            if k>limit+1e-6:events.append([f,name+'越界'])
            l,t,R,B=[a+(x-a)*k/100 for x,a in zip(b,anchor*2)]
            for o in job.get('overlays',[]):
                if o['start']<=f<o['end']:
                    x,y,X,Y=o['box']
                    if min(R,X)>max(l,x) and min(B,Y)>max(t,y):events.append([f,name+'与图文框相交'])
    return dict(adviceOnly=True,anchor=anchor,errors=errors,events=events,
        action='keep-existing' if errors or events else 'review-candidate')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for a in ['track','job','out']:p.add_argument(a)
    a=p.parse_args()
    save(a.out,audit(load(a.track),load(a.job)))
