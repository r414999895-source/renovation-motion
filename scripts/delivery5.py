"""Check a local track package and write a new portable cue sheet. Does not edit a draft."""
from roll5 import intervals,local,verify
from handoff5 import clock,inspect,layout,us
from render_cache import digest,probe,binary,HIDE
from camera import zoom_track
from pathlib import Path
import argparse,subprocess as sp,json,csv

def schema(data):
    n=data['frames']
    spans=intervals(data)
    cursor=0
    inserts=[]
    for r in data['cuts']:
        a,b=r['start'],r['end']
        if cursor!=a or b-a!=r['frames'] or b<=a:raise ValueError('切点错位')
        for k in ('source','insert'):
            if k not in r:continue
            s=r[k]
            if s['inUs']<0 or abs(s['outUs']-s['inUs']-us(b-a))>33334:raise ValueError('源区间需核对')
        if r.get('insert'):inserts.append((a,b))
        cursor=b
    if cursor!=n or inserts!=[(a,b) for a,b,f in spans if f]:raise ValueError('插镜和主表不符')
    caps=[dict(start=a,end=b,text=s) for a,b,s in data['subs']]
    layout(dict(fps=30,frames=n,main=[dict(start=0,end=n,file='main')],voice=[dict(start=0,end=n,file='voice')],captions=caps))
    moves=data.get('moves',[[0,n,100,100]])
    cuts=[c['start'] for i,c in enumerate(data['cuts']) if i and c.get('group') and data['cuts'][i-1].get('group')]
    if sum(b-a for a,b,*_ in moves)!=n:raise ValueError('曲线覆盖不全')
    z,flags=zoom_track(n,moves,cuts)
    if max(z)>120 or flags:raise ValueError('运镜超限')
    return moves

def audit(plan,out):
    if out.exists():raise FileExistsError(out)
    data=json.loads(plan.read_text('utf-8-sig'))
    moves=schema(data)
    n=data['frames']
    root=plan.resolve().parent
    specs=data['tracks']
    info=dict(fps=30,frames=n)
    for k in ['main','voice','alpha']:
        f=local(root,specs[k])
        info[k]=[dict(start=0,end=n,file=f.name)]
    inspect(root,info)
    for item in data['insert']:
        f=local(root,item['file'])
        count=item['end']-item['start']
        v=probe(f)
        if len(v)!=1 or (v[0]['width'],v[0]['height'],v[0]['avg_frame_rate'],int(v[0]['nb_frames']))!=(1080,1920,'30/1',count):
            raise ValueError(item['file'])
        sp.run([binary('ffmpeg'),'-nostdin','-v','error','-xerror','-i',str(f),'-f','null','-'],check=True,creationflags=HIDE)
    roll=local(root,specs['roll'])
    v=probe(roll)
    if len(v)!=1 or (v[0]['width'],v[0]['height'],v[0]['avg_frame_rate'],int(v[0]['nb_frames']))!=(1080,1920,'30/1',n):raise ValueError('全长插镜轨规格异常')
    verify(roll,data)
    cue={r['start']:r['file'] for r in data['insert']}
    out.mkdir()
    with (out/'时间线.csv').open('x',encoding='utf-8-sig',newline='') as file:
        w=csv.writer(file)
        w.writerow(['段ID','入帧','出帧不含','成片入','成片出','主片','主片入秒','主片出秒','选用插镜','插镜源入秒','插镜源出秒','口播'])
        for c in data['cuts']:
            s=c['source'];b=c.get('insert')
            row=[c['id'],c['start'],c['end'],clock(c['start']),clock(c['end']),s['id'],s['inUs']/1e6,s['outUs']/1e6,cue.get(c['start'],''),b['inUs']/1e6 if b else '',b['outUs']/1e6 if b else '',c.get('text','')]
            w.writerow(["'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v for v in row])
    with (out/'缩放参数.csv').open('x',encoding='utf-8-sig',newline='') as file:
        w=csv.writer(file);w.writerow(['起帧','末帧含','开始%','结束%','状态'])
        for a,b,x,y in moves:w.writerow([a,b-1,x,y,'计划参数'])
    srt=''.join(f'{i}\n{clock(a)} --> {clock(b)}\n{s}\n\n' for i,(a,b,s) in enumerate(data['subs'],1))
    (out/'字幕.srt').write_text(srt,'utf-8-sig')
    hashes={f.relative_to(root).as_posix():digest(f) for f in root.rglob('*') if f.is_file() and not f.is_symlink()}
    (out/'SHA256.json').write_text(json.dumps(hashes,ensure_ascii=False,indent=2),'utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    audit(a.plan,a.out)
