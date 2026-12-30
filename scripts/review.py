"""Source-time review notes only. No edit decision list or timeline mutations."""
from difflib import SequenceMatcher
import re
import os
import unicodedata

def simplified(text):
    text=unicodedata.normalize('NFKC',text)
    if os.name=='nt' and text:
        import ctypes
        buf=ctypes.create_unicode_buffer(2*len(text)+2)
        if ctypes.windll.kernel32.LCMapStringW(0x804,0x02000000,text,-1,buf,len(buf)):
            text=buf.value
    return text

def clean(text):
    return ''.join(c for c in simplified(text).lower() if c.isalnum() or c in '°%')

NUM=r'(?:至少|至多|不低于|不超过|不能超过|约|超过)?(?:\d+(?:[.．]\d+)?|[零一二两三四五六七八九十百千万点半]+)(?:米[零一二两三四五六七八九\d]+|平方米|平米|公分|厘米|毫米|小时|分钟|公斤|平方|元|天|米|倍|支|度|°|%|万)'
TERMS='水泥砂浆 过门石 防水 挡水坝 地漏 断层 坡度 墙刚地柔 墙地对缝 通铺 齐平 内丝弯头 花洒 排版图 阴角 阳角 阴阳角 硬装 软装 主材 辅材 半包 全包 交底 动线 吊顶 点位 规方 拉毛 垭口 窗帘 纱帘 褶皱 天丝绒 幻影纱 轨道 铝合金 PVC'.split()
TERM='|'.join(sorted(TERMS,key=len,reverse=True))
CRITICAL=r'不|没|无|别|非|除外|禁止|必须|至少|最多|只有|包含|另计|价格|承诺|保证|第[一二三四五六七八九十\d]|[零一二两三四五六七八九十百千万\d]|pvc'
CUE=r'重来|重新来|再来一遍|说错了|再说一遍|等一下|重新说|再录一遍'
# Suggestions only; each alternative is context-dependent.
CHECK={'羊角':'阳角','牙口':'垭口','崖口':'垭口','主裁':'主材','硅方':'规方','地楼':'地漏','过美市':'过门石','墙高地漏':'墙刚地柔','规范招聘':'归方找平','严实合缝':'严丝合缝','规房':'规方','拉锚':'拉毛',
       '内饰弯头':'内丝弯头','铜铺':'通铺','幻影杀':'幻影纱','强刚地柔':'墙刚地柔'}
def signature(text):
    return re.findall(NUM+'|'+TERM+'|'+CRITICAL,clean(text),re.I)

def split_caption(text):
    text=simplified(text).strip()
    protected=set()
    for m in re.finditer(NUM+'|'+TERM+r'|不能超过|不要|千万别|不可以|没有|不含|不低于|不超过|不会|不能|至少',text,re.I):
        protected.update(range(m.start()+1,m.end()))
    for m in re.finditer(r'不|无|没|别|第',text):
        protected.add(m.end())
    start=0
    while start<len(text):
        if len(text)-start<=12:end=len(text)
        else:
            choices=[i for i in range(start+4,min(start+12,len(text)-2)+1) if i not in protected]
            def score(i):
                if text[i-1] in '，。！？、,;；!?':return 30
                return (12 if text.startswith(('但是','就是','一定','千万','这个','让','如果','要','才能','这样','咱','就'),i) else 0)-abs(i-start-9)
            end=max(choices,key=score) if choices else next(i for i in range(start+1,len(text)+1) if i not in protected)
        yield start,end,text[start:end]
        start=end

def captions(row):
    text=simplified(row['text']).strip()
    words=row.get('words',[])
    spans=[]
    if ''.join(simplified(w[2]) for w in words)==text:
        for a,b,t,_ in words:spans.extend([(a,b)]*len(simplified(t)))
    chunks=list(split_caption(text))
    prev=row['start']
    for i,(a,b,chunk) in enumerate(chunks):
        last=i+1==len(chunks)
        stop=row['end'] if last else row['start']+(row['end']-row['start'])*b/len(text)
        mode='段界' if last else '估时'
        if not last and spans and spans[b-1][1]<=spans[b][0]:
            t=spans[b][0]
            if prev<t<row['end']:stop=t;mode='词界'
        if stop<=prev or stop>=row['end'] and not last:
            stop=prev+(row['end']-prev)/(len(chunks)-i)
            mode='估时'
        key=re.search(NUM,chunk) or re.search(TERM,chunk,re.I) or re.search(r'千万别|不要|不能|必须|至少|没有|别信',chunk)
        yield dict(text=chunk,start=round(prev,4),end=round(stop,4),key=key[0] if key else '',
                   timing=mode,check=stop-prev<.55 or len(chunk)>12 or mode=='估时')
        prev=stop

def review(rows,locked=()):
    result=[]
    for i,r in enumerate(rows):
        s=clean(r['text'])
        notes=[]
        if not s:notes.append('检测到人声但未识别，回听')
        if (r['end']-r['start']<.55 or len(s)<3) and s:notes.append('短词或残句，核对上下文')
        if re.search(CUE,s):notes.append('可能是提词或重录指令，核对角色')
        if re.search(r'(.{3,})\1|就是.{1,4}就是|呃|嗯嗯',s):
            notes.append('句内重复或自我纠正，勿整段舍弃')
        if re.search(r'([零一二两三四五六七八九十百千万\d]+)(倍|毫米|公分|米|元|天|小时)|窗帘|纱帘|轨道|材质',s):
            notes.append('回听对象、单位与问题序号，勿按近义句合并')
        if re.search(CRITICAL,s):notes.append('核数字、否定、范围或承诺')
        for term,alt in CHECK.items():
            if term in s:notes.append('核听“'+term+'”是否为“'+alt+'”')
        if any(w[3]<.5 for w in r.get('words',[])):notes.append('有低置信词')
        protected=any(min(y,r['end'])>max(x,r['start']) for x,y in locked)
        if protected:notes.append('命中已锁定原声')
        uncertain=bool(notes)
        pair=None
        for j in range(i+1,min(len(rows),i+4)):
            q=rows[j]
            if q['start']-r['end']>8:break
            t=clean(q['text'])
            if min(len(s),len(t))<3:continue
            ratio=SequenceMatcher(None,s,t,autojunk=False).ratio()
            prefix=t.startswith(s) and len(t)>=len(s)+2
            if ratio<.72 and not prefix:continue
            if pair is None or ratio>pair['similarity']:
                pair=dict(id=q['id'],start=q['start'],text=q['text'],similarity=round(ratio,4),
                          risk=signature(s)!=signature(t),prefix=prefix,adjacent=j==i+1)
        action='保留待听'
        if pair:
            notes.append('疑似残句后重说' if pair['prefix'] else '近邻重复或不同角色复述')
            if pair['risk']:notes.append('对象或条件存在差异，两遍均保留')
            # A cue cannot establish the speaker. Only shortlist an earlier take for listening.
            if (not uncertain and not protected and pair['adjacent'] and not pair['risk'] and len(s)>=5
                and not re.search(CRITICAL+'|'+CUE,s) and not signature(s)
                and s==clean(pair['text']) and not re.search(r'(.{3,})\1',s)):
                action='建议复听前遍后考虑舍弃'
        if action.startswith('建议') and any(w[3]<.5 for w in rows[i+1].get('words',[])):
            action='保留待听'
        if pair and not action.startswith('建议'):
            action='两遍保留核对差异' if pair['risk'] else ('先听后遍是否完整' if pair['prefix'] else '保留待听')
        result.append({**r,'action':action,'notes':notes,'alternative':pair,
                       'captions':list(captions(r))})
    return result
