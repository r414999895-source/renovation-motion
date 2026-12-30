"""Rank project-local video candidates only, never edit a plan."""
from vision4 import *
from render_cache import key_for
import re,subprocess as sp

from collections import Counter
SHA='a2c2849329eafb24100acec5a9421a39f8cb445296444c5c98855b69e5e7a751'
TOKEN='7dfbf1966ebf99d471c3796e9b457329d2b2182b817e144f1e904b957745c839'
PRE='61a78fdd2c7ac17b54b6190c0f4cb23423192c535003d52528d01e318a47608b'
def norm(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-8)

def lexical(q,title):
    def terms(x):
        x=re.sub(r'[的了啊儿，、。？！\s]','',x.replace('回形','回型').replace('墙刚','墙钢'))
        return Counter([x[i:i+k] for k in (1,2) for i in range(len(x)-k+1)])
    a,b=terms(q),terms(title)
    return sum((a&b).values())/max(1,(sum(a.values())*sum(b.values()))**.5)

def samples(path):
    duration=float(next(x for x in probe(path) if x['codec_type']=='video')['duration'])
    if not np.isfinite(duration) or duration<=0:raise ValueError(path)
    frames=[]
    for at in (.12,.5,.88):
        sec=duration*at
        cmd=[binary('ffmpeg'),'-nostdin','-v','error','-ss',str(sec),'-i',str(path),'-frames:v','1','-vf','scale=224:224:flags=bicubic','-pix_fmt','rgb24','-f','rawvideo','-']
        b=sp.check_output(cmd,creationflags=HIDE)
        if len(b)==224*224*3:frames.append((round(sec,4),np.frombuffer(b,np.uint8).reshape(224,224,3)))
    if not frames:raise ValueError('无样帧 '+str(path))
    return duration,frames

class Clip:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        opt=ort.SessionOptions()
        opt.intra_op_num_threads=4
        opt.inter_op_num_threads=1
        self.net=ort.InferenceSession(checked('model_quantized.onnx',SHA),sess_options=opt,providers=['CPUExecutionProvider'])
        self.tok=Tokenizer.from_file(checked('tokenizer.json',TOKEN))
        self.tok.enable_truncation(max_length=52)
        self.tok.enable_padding()
        self.pre=load(checked('preprocessor_config.json',PRE))
    def encode(self,texts=None,images=None):
        tokens=self.tok.encode_batch(texts or ['照片'])
        imgs=np.asarray(images if images is not None else np.zeros((1,224,224,3)),dtype=np.float32)
        imgs=(imgs/255-self.pre['image_mean'])/self.pre['image_std']
        data=dict(input_ids=np.array([t.ids for t in tokens],np.int64),
                  attention_mask=np.array([t.attention_mask for t in tokens],np.int64),
                  token_type_ids=np.array([t.type_ids for t in tokens],np.int64),
                  pixel_values=imgs.transpose(0,3,1,2).astype('f'))
        output='text_embeds' if texts else 'image_embeds'
        return norm(self.net.run([output],{x.name:data[x.name] for x in self.net.get_inputs()})[0])

def library(folder,cache,net):
    cache.mkdir(exist_ok=True,parents=True)
    seen=set()
    ff=digest(binary('ffmpeg'))
    items=[]
    for f in sorted(folder.iterdir()):
        if not f.is_file() or f.suffix.lower() not in ('.mp4','.mov','.m4v','.mkv'):continue
        h=digest(f)
        if h in seen:continue
        seen.add(h)
        key=key_for([SHA,PRE,ff,digest(__file__),h])
        p=cache/(key+'.json')
        if p.exists():
            record=load(p)
            if key_for(record['data'])!=record['checksum']:raise ValueError('索引损坏 '+str(p))
            data=record['data']
        else:
            duration,frames=samples(f.resolve())
            data=dict(duration=duration,seconds=[s for s,_ in frames],features=net.encode(images=[im for _,im in frames]).tolist())
            save(p,dict(data=data,checksum=key_for(data)))
        items.append(dict(name=f.name,sha=h,**data))
    if not items:raise ValueError('项目候选目录为空')
    return items

def rank(q,vec,items,seconds=0,mode='hybrid'):
    result=[]
    for it in items:
        sims=np.array(it['features'])@vec
        sim=float(.65*sims.max()+.35*sims.mean())
        lex=lexical(q,Path(it['name']).stem)
        score={'visual':sim,'name':lex,'hybrid':sim+.15*lex}[mode]
        best=it['seconds'][int(sims.argmax())]
        result.append(dict(file=it['name'],score=score,cosine=sim,lexical=lex,
            sampleSec=best,short=it['duration']<seconds,sha=it['sha']))
    return sorted(result,key=lambda x:-x['score'])

def match(plan,net,items):
    e=plan['edit']
    rate=e['rate']['num']/e['rate']['den']
    rows=[]
    history=[]
    for seg in e['segments']:
        q=seg.get('text','').strip()
        if not q:continue
        vec=net.encode(texts=[q])[0]
        ranked=rank(q,vec,items,seg['frames']/rate)
        fallback=None
        if history and (ranked[0]['lexical']<.16 or (len(ranked)>1 and ranked[0]['score']-ranked[1]['score']<.012)):
            # Use the strongest neighbouring subject only as an extra option.
            prior=max(history[-2:],key=lambda row:row['lexical'])
            if prior['lexical']>=.2 and prior['sha'] not in [r['sha'] for r in ranked[:3]]:
                alt=next(x for x in ranked if x['sha']==prior['sha'])
                ranked.remove(alt)
                ranked.insert(2,alt)
                fallback=alt['file']
        history.append(ranked[0])
        warnings=['抽样候选，需确认工地、动作及有效区间']
        if re.search('不|无|没|错|反例|千万|断层|至少|米|毫米',q):warnings.append('核对正反例和读数')
        if ranked[0]['lexical']<.12 or (len(ranked)>1 and ranked[0]['score']-ranked[1]['score']<.012):
            warnings.append('证据弱或近似，保留真人')
        rows.append(dict(id=seg['id'],start=seg['start'],end=seg['end'],text=q,review=warnings,
            contextCandidate=fallback,existing=bool(seg.get('insert')),top3=ranked[:3]))
    return rows

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for a in ['plan','folder','cache','out']:ap.add_argument(a,type=Path)
    a=ap.parse_args()
    net=Clip()
    save(a.out,dict(adviceOnly=True,project=str(a.folder.resolve()),model=SHA,rows=match(load(a.plan),net,library(a.folder,a.cache,net))))
