"""Source-aware group analysis of a compiled plan. Output has no write-back path."""
from track4 import Tracker
from keyframes4 import recommend
from vision4 import *
from camera import sample_plan

def groups(plan):
    edit=plan['edit']
    if edit['rate']!={'num':30,'den':1}:raise ValueError('仅支持 30/1')
    result=[]
    for s in edit['segments']:
        if not s.get('group'):continue
        if not result or result[-1][-1]['end']!=s['start'] or result[-1][-1]['group']!=s['group']:
            result.append([])
        result[-1].append(s)
    return result

def analyse(plan,config,t):
    old,_=sample_plan(plan) if plan.get('camera',{}).get('moves') else (None,{})
    batches=groups(plan)
    reports=[]
    for i,g in enumerate(batches):
        start,end=g[0]['start'],g[-1]['end']
        job=dict(config.get('options',{}).get(g[0]['id'],{}))
        job['cuts']=[s['start']-start for s in g[1:]]
        job.setdefault('cues',[dict(frame=s['end']-1-start,text=s.get('text','')) for s in g])
        rows=[]
        for s in g:
            src=s['source']
            if abs((src['outUs']-src['inUs'])-s['frames']*1e6/30)>34000 or s.get('proxy'):
                raise ValueError('需先核对变速或代理映射 '+s['id'])
            clip=t.scan(config['sources'][src['id']],src['inUs'],s['frames'],config.get('hz',5))
            for r in clip['rows']:
                r['frame']+=s['start']-start
                r['segment']=s['id']
                rows.append(r)
        track=dict(frames=end-start,rows=rows,handsEnabled=bool(t.hand))
        if any(s.get('locked') for s in g) or (i and batches[i-1][-1]['end']==start) or (i+1<len(batches) and batches[i+1][0]['start']==end):
            job['locked']=True
        if old and not config.get('newSuggestions'):
            prior=[[a-start,b-start,x,y] for a,b,x,y in plan['camera']['moves'] if a>=start and b<=end]
            if prior and sum(b-a for a,b,_,_ in prior)==end-start:job['prior']=prior
            else:job['locked']=True
        r=recommend(track,job)
        if r['moves']:
            for m in r['moves']:m[0]+=start;m[1]+=start
        reports.append(dict(start=start,end=end,segments=[s['id'] for s in g],
            oldPeak=max(old[start:end]) if old else None,advice=r,observations=rows))
    return dict(adviceOnly=True,groups=reports)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for a in ['plan','config','out']:ap.add_argument(a)
    a=ap.parse_args()
    t=Tracker()
    try:save(a.out,analyse(load(a.plan),load(a.config),t))
    finally:t.close()
