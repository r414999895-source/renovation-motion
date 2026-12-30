import json
from pathlib import Path
import tempfile
import unittest
from review import captions,review,signature,split_caption,simplified
from suggest import save,locked_ranges,sha

def row(i,text):
    return {'id':i,'start':(i-1)*4,'end':(i-1)*4+3,'text':text,'words':[]}

class ReviewTests(unittest.TestCase):
    def test_exact_repeat_is_advisory(self):
        a=row(1,'这里的瓷砖留缝')
        b=row(2,a['text'])
        self.assertTrue(review([a,b])[0]['action'].startswith('建议'))
        self.assertEqual(review([a,b],[(0,1)])[0]['action'],'保留待听')
        self.assertNotIn('action',a)

    def test_number_negation_roles(self):
        for t in ['不能超过五毫米','装完以后不要动','再来一遍说清楚','第二其他人都告诉你','合同保证不加价','窗帘是啥材质','先看墙面再看地漏']:
            self.assertEqual(review([row(1,t),row(2,t)])[0]['action'],'保留待听')
        self.assertNotEqual(signature('至少五毫米'),signature('不能超过五毫米'))
        self.assertNotEqual(signature('第三窗帘是啥材质'),signature('第三纱帘是啥材质'))

    def test_retake(self):
        a,b=row(1,'墙面做垂直'),row(2,'墙面做垂直阴阳角做成九十度')
        self.assertTrue(review([a,b])[0]['alternative']['prefix'])
        b['start']=20;b['end']=23
        self.assertIsNone(review([a,b])[0]['alternative'])
        self.assertIn('自我纠正',''.join(review([row(1,'就是硬就是软装')])[0]['notes']))

    def test_critical_span(self):
        for q in ['不能超过五毫米','至少两公分','四十八小时','内丝弯头','阴阳角','0.25支','一米八']:
            text='工地验收这里必须注意'+q+'需要提前核实'
            chunks=[c for _,_,c in split_caption(text)]
            self.assertEqual(''.join(chunks),simplified(text))
            self.assertTrue(any(q in c for c in chunks),chunks)

    def test_no_semantic_rewrite(self):
        r=review([row(1,'头撞上去一个包就是羊角')])[0]
        self.assertIn('羊角',r['captions'][0]['text'])
        self.assertIn('阳角',''.join(r['notes']))
        self.assertEqual(review([row(1,'')])[0]['captions'],[])

    def test_alignment(self):
        r=row(1,'这段话要认真听就是这个位置很重要')
        est=list(captions(r))
        self.assertTrue(any(c['timing']=='估时' for c in est))
        r['words']=[[i/10,(i+1)/10,c,1] for i,c in enumerate(r['text'])]
        aligned=list(captions(r))
        self.assertTrue(any(c['timing']=='词界' for c in aligned))
        for a,b in zip(aligned,aligned[1:]):
            self.assertEqual(a['end'],b['start'])
        self.assertEqual(aligned[-1]['end'],r['end'])

    def test_lock_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'plan.json'
            f=Path(tmp)/'original';f.write_bytes(b'abc')
            p.write_text(json.dumps({'edit':{'media':[dict(id='a',sha256=sha(f))],
              'segments':[{'source':dict(id='a',inUs=0,outUs=1000000)}]}}),'utf8')
            self.assertEqual(locked_ranges(p,'a',f),[(0,1)])
            f.write_bytes(b'def')
            with self.assertRaises(ValueError):locked_ranges(p,'a',f)

    def test_write_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'new'
            raw=Path(tmp)/'raw';raw.write_bytes(b'original')
            data=dict(segments=[row(1,'=TEST')],seconds=6,kind='test',analyzeSeconds=0)
            save(p,raw,data)
            self.assertEqual({x.name for x in p.iterdir()},{'review.json','建议.csv'})
            self.assertIn("'=TEST",(p/'建议.csv').read_text('utf-8-sig'))
            self.assertEqual(raw.read_bytes(),b'original')
            with self.assertRaises(FileExistsError):save(p,raw,data)

    def test_blind_benchmark(self):
        from score_review import score
        r=review([row(1,'这边不能超过五毫米'),row(2,'这边不能超过五毫米')])
        raw=dict(source='x',sourceSeconds=7,scope='full',segments=r)
        ref=dict(source='x',kept=[[0,3,'这边不能超过五毫米']])
        result=score(raw,ref)
        self.assertEqual(result['simple']['keptTouched'],1)
        self.assertEqual(result['conservative']['keptTouched'],0)
        self.assertEqual(result['CER'],0)
        with self.assertRaises(ValueError):
            score({**raw,'lockedRanges':[(0,3)]},ref)

if __name__=='__main__':unittest.main()
