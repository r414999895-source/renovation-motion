"""Project-local advisory windows, fixed 30/1 output grid. No edit writes."""
from broll4 import *
import math

def dense(folder,cache,net,allow):
    cache.mkdir(exist_ok=True,parents=True)
    items=[];bad=[];seen=set()
    ff=binary('ffmpeg')
    version=[digest(ff),digest(Path(__file__).with_name('broll4.py')),SHA,PRE,'rgb1-v1']
    for name in allow:
        if Path(name).name!=name:raise ValueError('需要同目录文件名')
        f=(folder/name).resolve()
        if f.parent!=folder.resolve() or not f.is_file():raise ValueError(name)
        h=digest(f)
        if h in seen:continue
        seen.add(h)
        out=cache/(key_for([version,h])+'.json')
        if out.exists():
            rec=load(out)
            if key_for(rec['data'])!=rec['hash']:raise ValueError('索引损坏')
            data=rec['data']
        else:
            dur=float(next(s for s in probe(f) if s['codec_type']=='video')['duration'])
            if not 0<dur<=180:
                bad.append([name,'长片需先按镜头拆分']);continue
            cmd=[ff,'-nostdin','-v','error','-xerror','-i',str(f),'-map','0:v:0','-an','-vf','fps=1,scale=224:224:flags=bicubic','-pix_fmt','rgb24','-f','rawvideo','-']
            p=sp.run(cmd,capture_output=True,creationflags=HIDE)
            if p.returncode or p.stderr.strip() or not p.stdout:
                bad.append([name,'解码异常或无有效采样']);continue
            frames=np.frombuffer(p.stdout,np.uint8).reshape(-1,224,224,3)
            features=np.concatenate([net.encode(images=frames[j:j+4]) for j in range(0,len(frames),4)])
            data=dict(duration=dur,features=features.tolist(),seconds=[min(i+.5,dur) for i in range(len(frames))])
            save(out,dict(data=data,hash=key_for(data)))
        items.append(dict(name=name,sha=h,**data))
    return items,bad

def locate(sims,seconds,duration,n):
    last=math.floor(duration*30+1e-6)-n
    if last<0 or n<=0:return None
    # Integrate evidence across the full interval. Ties prefer an earlier source.
    at=np.arange(last+1)[:,None]+np.linspace(.1,.9,7)*n
    grid=np.interp(at/30,seconds,sims)
    quality=.75*grid.mean(1)+.25*grid.min(1)
    f=int(quality.argmax())
    return f,float(quality[f])

def search(plan,items,net,tags=None):
    if plan['edit']['rate']!={'num':30,'den':1}:raise ValueError('需要 30/1')
    rows=[]
    for s in plan['edit']['segments']:
        q=s.get('text','').strip()
        if not q:continue
        n=s['frames']
        if not isinstance(n,int) or n<=0 or s['end']-s['start']!=n:raise ValueError('段长不一致')
        vec=net.encode(texts=[q])[0]
        candidates=[]
        for it in items:
            found=locate(np.array(it['features'])@vec,it['seconds'],it['duration'],n)
            if found is None:continue
            f,sim=found
            tag=(tags or {}).get(it['sha'],'')
            word=max(lexical(q,Path(it['name']).stem),lexical(q,tag))
            candidates.append(dict(file=it['name'],sha=it['sha'],tag=tag,score=sim+.15*word,
                visual=sim,word=word,inFrame=f,outFrame=f+n,inUs=round(f*1e6/30),outUs=round((f+n)*1e6/30)))
        candidates.sort(key=lambda r:-r['score'])
        top=candidates[:3]
        warn=['仅候选，复核动作、工地、画内文字和切口']
        if not top or top[0]['word']<.12 or len(top)>1 and top[0]['score']-top[1]['score']<.012:warn.append('弱匹配，保留真人')
        if re.search('不|没|防|渗|断层|米|厘米|至少|别',q):warn.append('核实正反例和数字')
        rows.append(dict(id=s['id'],text=q,start=s['start'],end=s['end'],review=warn,top3=top))
    return rows

def validate(folder,rows):
    verified={}
    for row in rows:
        for r in row['top3']:
            f=(folder/r['file']).resolve()
            if f.parent!=folder.resolve():raise ValueError('跨项目')
            if f not in verified:verified[f]=digest(f)
            if verified[f]!=r['sha']:raise ValueError('素材变更')
            n=r['outFrame']-r['inFrame']
            cmd=[binary('ffmpeg'),'-nostdin','-v','error','-xerror','-ss',str(r['inUs']/1e6),'-i',str(f),'-an','-vf','fps=30,scale=64:96','-frames:v',str(n),'-pix_fmt','gray','-f','rawvideo','-']
            p=sp.run(cmd,capture_output=True,creationflags=HIDE)
            r['decoded']=not p.returncode and not p.stderr and len(p.stdout)==n*6144
            if not r['decoded']:row['review'].append('废弃无法完整解码的候选')
            elif n>1:
                a=np.frombuffer(p.stdout,np.uint8).reshape(n,-1).astype('f')
                delta=np.abs(np.diff(a,axis=0)).mean(1)
                r['peakChange']=float(delta.max())
                if delta.max()>35:row['review'].append('片内疑似切换，需回看 '+r['file'])

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for a in ['plan','folder','allow','cache','out']:ap.add_argument(a,type=Path)
    ap.add_argument('--tags',type=Path)
    a=ap.parse_args()
    net=Clip()
    items,bad=dense(a.folder,a.cache,net,load(a.allow))
    rows=search(load(a.plan),items,net,load(a.tags) if a.tags else None)
    validate(a.folder,rows)
    save(a.out,dict(adviceOnly=True,excluded=bad,rows=rows))

