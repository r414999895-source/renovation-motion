"""Compare a full review.json to independent source-time references. Text only."""
from pathlib import Path
import argparse
import json
from difflib import SequenceMatcher
from review import clean

def norm(text):
    return clean(text).replace('90°','九十度')

def distance(a,b):
    d=list(range(len(b)+1))
    for i,c in enumerate(a):
        n=[i+1]
        for j,y in enumerate(b):
            n.append(min(d[j]+int(c!=y),n[j]+1,d[j+1]+1))
        d=n
    return d[-1]

def baseline(rows):
    for r,q in zip(rows,rows[1:]):
        s,t=clean(r['text']),clean(q['text'])
        if q['start']-r['end']<=8 and min(len(s),len(t))>=3 and SequenceMatcher(None,s,t,autojunk=False).ratio()>=.72:
            yield r

def score(raw,ref):
    if raw.get('scope')!='full' or raw.get('lockedRanges'):
        raise ValueError('误删建议盲测须用未传入锁定信息的整片结果')
    if raw['source']!=ref['source']:raise ValueError('原片名不一致')
    rows=raw['segments']
    refs=ref['kept']
    if not refs or not all(0<=a<b<=raw['sourceSeconds'] and norm(t) for a,b,t in refs):
        raise ValueError('参考片段缺失或越界')
    if any(b>c for (_,b,_),(c,_,_) in zip(refs,refs[1:])):
        raise ValueError('参考区间应按原声排序且不重叠')
    def match(r,x,y):
        return min(r['end'],y)-max(r['start'],x)>=min(.2,(y-x)/2)-1e-9
    def risk(candidates):
        return dict(candidates=len(candidates),
            overlapping=sum(any(match(r,x,y) for x,y,_ in refs) for r in candidates),
            keptTouched=sum(any(match(r,x,y) for r in candidates) for x,y,_ in refs))
    details=[]
    for x,y,t in refs:
        sel=[r for r in rows if match(r,x,y)]
        raw_text=''.join(r['text'] for r in sel)
        a,b=norm(t),norm(raw_text)
        details.append(dict(start=x,end=y,reference=t,recognized=raw_text,
             chars=len(a),errors=distance(a,b),ids=[r['id'] for r in sel]))
    errors=sum(h['errors'] for h in details)
    chars=sum(h['chars'] for h in details)
    return dict(source=raw['source'],segments=len(refs),chars=chars,errors=errors,
        CER=errors/chars,exact=sum(h['errors']==0 for h in details),
        simple=risk(list(baseline(rows))),
        conservative=risk([r for r in rows if r['action'].startswith('建议复听前遍')]),
        details=details)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for key in ['review','reference','output']:ap.add_argument(key,type=Path)
    args=ap.parse_args()
    def read(p):return json.loads(p.read_text('utf-8-sig'))
    result=score(read(args.review),read(args.reference))
    with args.output.open('x',encoding='utf8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
    print({k:v for k,v in result.items() if k!='details'})
