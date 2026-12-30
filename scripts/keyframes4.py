"""Advisory only. Input is an upright 30 fps group, frames relative to group start."""
from vision4 import *
from camera import zoom_track
import re

def cap_for(rect,anchor,safe):
    x,y=anchor
    if not (0<=safe[0]<x<safe[2]<=1080 and 0<=safe[1]<y<safe[3]<=1920):raise ValueError('安全区不含锚点')
    if len(rect)!=4 or not all(np.isfinite(rect)) or rect[2]<rect[0] or rect[3]<rect[1]:raise ValueError('保护框无效')
    cap=120.
    for edge,origin,limit in zip(rect,(x,y,x,y),safe):
        if (edge-origin)*(limit-origin)>0:cap=min(cap,100*(limit-origin)/(edge-origin))
    return cap

def recommend(track,job):
    rows=track['rows']
    n=track['frames']
    cuts=job.get('cuts',[])
    if any(not 0<f<n for f in cuts) or n<=0:raise ValueError('检查组内帧号')
    good=[r for r in rows if r['count']==1]
    reason=[]
    if len(good)!=len(rows) or not good:reason.append('多人或掉检')
    if any(r['hands'] for r in rows) and any(not r['hands'] for r in rows):reason.append('手部间歇缺失，核查遮挡')
    if not any(r['hands'] for r in rows) and not job.get('handsOutside'):reason.append('未确认手部位置')
    if not track.get('handsEnabled'):reason.append('未检查手势')
    eyes=np.asarray([r['eyes'] for r in good])
    anchor=np.median(eyes,axis=0).tolist() if good else [540,960]
    if good and np.max(np.abs(eyes-anchor)/[1080,1920])>.08:reason.append('位置偏移需确认机位和人物')
    if job.get('locked'):reason.append('已锁定')
    if job.get('motion'):reason.append('原片已有运镜')
    safe=job.get('safe',[0,0,1080,1920])
    bounds=[]
    for r in good:
        x,y,X,Y=r['box']
        bounds.append(([x,y-(Y-y)*.65,X,Y],'头部估计',r['frame']))
    for r in rows:
        for h in r['hands']:bounds.append((h['box'],'手',r['frame']))
    for b in job.get('protect',[]):bounds.append((b,'工具或读数',None))
    limits=[(cap_for(rect,anchor,safe),tag,f) for rect,tag,f in bounds]
    cap,why,where=min(limits,key=lambda z:z[0],default=(100,'未知',None))
    if cap<100:reason.append('原构图已越界')
    cues=[]
    for q in job.get('cues',[]):
        f=q['frame']
        if not 0<=f<n:raise ValueError('重音帧越界')
        if re.search(r'但是|千万|注意|一定|不能|别|[0-9一二两三四五六七八九十]+[米元万倍公]|最后|所以|[？?]',q['text']):
            cues.append(f)
    # Preserve the approved C ceiling and 20% ease. Keep a single group anchor.
    end=min(n,max([f+1 for f in cues if f>=max(44,n*.5)] or [n]))
    high=float(np.floor(min(120,cap,100+3.5*(end-1)/30)*1000)/1000)
    if n<45 or high<103:reason.append('可用行程不足')
    if job.get('prior') and not reason:
        prior=job['prior']
        old,_=zoom_track(n,prior,cuts)
        if max(old)>cap:
            factor=max(0,(cap-100)/(max(old)-100))
            moves=[[i,j,100+(a-100)*factor,100+(b-100)*factor] for i,j,a,b in prior]
        else:moves=prior
        z,flags=zoom_track(n,moves,cuts)
        if not flags:
            return dict(adviceOnly=True,status='retain-curve' if moves==prior else 'limit-curve',
                reasons=[],anchor=anchor,moves=moves,peak=max(z),cueFrames=cues,safeCap=cap,
                limit=[why,where],cutDelta={str(f):abs(z[f]-z[f-1]) for f in cuts})
        reason.append('既有曲线切口超限')
    direction=job.get('direction','push')
    if direction not in ('push','pull'):raise ValueError(direction)
    def hold():return [[0,n,100,100]]
    moves=hold()
    if not reason:
        a,b=(100,high) if direction=='push' else (high,100)
        moves=[[0,end,a,b]]
        if end<n:moves.append([end,n,b,b])
    z,flags=zoom_track(n,moves,cuts)
    if flags:reason.append('切口超限');moves=hold();z,_=zoom_track(n,moves,cuts)
    return dict(adviceOnly=True,status='keep-existing' if reason else 'candidate',reasons=reason,
        anchor=None if reason else anchor,moves=None if reason else moves,peak=max(z) if not reason else None,
        cueFrames=cues,safeCap=cap,limit=[why,where],cutDelta={str(f):abs(z[f]-z[f-1]) for f in cuts} if not reason else {})
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for a in ['track','job','out']:ap.add_argument(a)
    a=ap.parse_args()
    save(a.out,recommend(load(a.track),load(a.job)))

