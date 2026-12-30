"""Create source-time notes in a NEW folder. Never emits a cut list or media."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import sys
import time
sys.dont_write_bytecode=True
from review import review

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def locked_ranges(plan,media_id,source):
    if plan is None and media_id is None:return []
    if not (plan and media_id):raise ValueError('同时指定 --plan 和 --media-id')
    p=json.loads(plan.read_text('utf-8-sig'))
    if 'edit' not in p:raise ValueError('使用已校验的 v4.1 派生 plan.json')
    media=[m for m in p['edit']['media'] if m['id']==media_id]
    if len(media)!=1 or media[0].get('sha256','').lower()!=sha(source):
        raise ValueError('缺少素材指纹或文件不符，停止')
    rows=[s['source'] for s in p['edit']['segments'] if (s.get('source') or {}).get('id')==media_id]
    if not rows or not all(0<=r['inUs']<r['outUs'] for r in rows):raise ValueError('无有效锁定区间')
    return [(r['inUs']/1e6,r['outUs']/1e6) for r in rows]

def gaps(rows,duration):
    last=0
    for r in rows+[{'start':duration,'end':duration}]:
        if r['start']-last>=.65:
            yield dict(start=round(last,4),end=round(r['start'],4),note='未检出人声，回听轻声和句尾后决定停顿')
        last=r['end']

def safe(text):
    return "'"+text if text.lstrip().startswith(('=','+','-','@')) else text

def save(out,source,asr,locked=(),scope='full'):
    rows=review(asr['segments'],locked)
    notes=dict(mode='review-only',scope=scope,source=source.name,sourceSeconds=asr['seconds'],
               engine=asr['kind'],vadMs=asr.get('vad'),analysisSeconds=asr['analyzeSeconds'],lockedRanges=locked,
               timeOrigin='first decoded audio sample',segments=rows,
               gaps=list(gaps(rows,asr['seconds'])) if scope=='full' else [])
    out.mkdir(parents=True,exist_ok=False)
    (out/'review.json').write_text(json.dumps(notes,ensure_ascii=False,indent=2,allow_nan=False),'utf8')
    with (out/'建议.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['序号','原声入秒','原声出秒','识别原文','建议','注意','对照序号','对照起秒','对照原文','字幕断句建议','强调候选','字幕时间依据'])
        for r in rows:
            q=r['alternative'] or {}
            w.writerow([r['id'],r['start'],r['end'],safe(r['text']),r['action'],' / '.join(r['notes']),
                        q.get('id',''),q.get('start',''),safe(q.get('text','')),
                        safe(' / '.join(c['text'] for c in r['captions'])),
                        safe(' / '.join(c['key'] for c in r['captions'] if c['key'])),
                        ' / '.join(c['timing'] for c in r['captions'])])
    return notes

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--engine',choices=['para','fw'],default='para')
    ap.add_argument('--threads',type=int,choices=range(1,7),default=4)
    ap.add_argument('--vad',choices=['fine','standard','long'],default='fine')
    ap.add_argument('--plan',type=Path)
    ap.add_argument('--media-id')
    scope=ap.add_mutually_exclusive_group()
    scope.add_argument('--locked-only',action='store_true')
    scope.add_argument('--window',type=float,nargs=2,metavar=('START','END'))
    args=ap.parse_args()
    if not args.source.is_file() or args.out.exists():ap.error('需本地原片和不存在的新目录')
    locks=locked_ranges(args.plan,args.media_id,args.source)
    root=Path(os.environ.get('RENOVATION_ASR_HOME',Path.home()/'.codex'/'renovation-asr-v42'))
    if not (root/'packages').is_dir():ap.error('本地识别运行时未配置，仍可使用原有剪辑工具')
    sys.path.insert(0,str(root/'packages'))
    from speech import engine,decode,transcribe,SR
    os.environ.setdefault('HF_HUB_OFFLINE','1')
    t=time.perf_counter()
    rec=engine(args.engine,root/args.engine,args.threads)
    started=time.perf_counter()
    audio=decode(args.source)
    scope='full'
    spans=None
    if args.locked_only:
        if not locks:ap.error('--locked-only 需要带素材指纹的派生计划')
        scope='locked'
        spans=sorted((round(x*SR),round(y*SR)) for x,y in locks)
    if args.window:
        scope='window'
        spans=[tuple(round(x*SR) for x in args.window)]
    if spans and any(b-a>28*SR or not 0<=a<b<=len(audio) for a,b in spans):
        ap.error('选段须在音轨内，单段最长 28 秒')
    silence,pad={'fine':(160,110),'standard':(240,80),'long':(300,80)}[args.vad]
    data=transcribe(audio,rec,spans,silence,pad)
    data['vad']=[silence,pad] if scope=='full' else None
    data['kind']=args.engine
    result=save(args.out,args.source,data,locks,scope)
    print(json.dumps(dict(source=args.source.name,segments=len(result['segments']),
         duration=result['sourceSeconds'],init=started-t,analysis=data['analyzeSeconds'],
         total=time.perf_counter()-t,mode=result['mode']),ensure_ascii=False))

if __name__=='__main__':
    main()
