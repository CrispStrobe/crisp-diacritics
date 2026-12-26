"""Train residual context rules against a pinned Arabic font, by complete book."""
import argparse, csv, hashlib, json, re
from collections import Counter, defaultdict
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2] / "third_party" / "tashkeel-kitab" / "scripts"))
import uharfbuzz as hb
from fontTools.ttLib import TTFont
import eval_font as e
import build_font as b

# Fixed before learning. Different genres in each split. No random verse splits.
DEV = {'EXO','2SA','PRO','MAT','1CO'}
TEST = {'RUT','JON','MAR','JOB','ISA','ROM'}
def split(book):
    return 'test' if book in TEST else 'dev' if book in DEV else 'train'

def verses(p):
    for line in p.read_text(encoding='utf-8-sig').splitlines():
        book, ref, text = line.split(' ', 2)
        yield book, ref, text

def words(text):
    # This edition uses hamzat al-wasl; the upstream alphabet does not.
    return e.parse_segment(text.replace('ٱ','ا'))

def contexts(token, i):
    w=token[i]
    left=token[i-1] if i else ''
    right=token[i+1] if i+1<len(token) else ''
    if left and right:yield left,w,right
    if left:yield left,w,''
    if right:yield '',w,right

def font(p):
    t=TTFont(p,lazy=True)
    return hb.Font(hb.Face(hb.Blob(p.read_bytes()))),t.getGlyphOrder()

def predict(f, bare, gold):
    p=e.parse_segment(e.shape_to_diacritized(*f,bare))[1]
    if [u for u,_ in gold]!=[u for u,_ in p]:raise ValueError('word alignment')
    return [d for _,d in p]

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def score(p,base,candidate,groups):
    fs=font(base),font(candidate)
    counts=defaultdict(Counter)
    for book,ref,text in verses(p):
        if split(book) not in groups:continue
        bare,gold=words(text)
        if not gold:continue
        a, c=[predict(f,bare,gold) for f in fs]
        for (_,g),x,y in zip(gold,a,c,strict=True):
            if not any(g):continue
            for key in (book,split(book)):
                row=counts[key]
                row.update(words=1,before=int(x==g),after=int(y==g),gains=int(x!=g and y==g),losses=int(x==g and y!=g),internal_before=int(x[:-1]==g[:-1]),internal_after=int(y[:-1]==g[:-1]))
    return dict(counts)

def train(p,base,min_support,min_precision):
    f=font(base)
    pool=defaultdict(Counter)
    for book,ref,text in verses(p):
        if split(book)!='train':continue
        bare,gold=words(text)
        if not gold:continue
        pred=predict(f,bare,gold)
        tokens=[u for u,_ in gold]
        for i,((u,g),predicted) in enumerate(zip(gold,pred,strict=True)):
            if not any(g) or len(u)<2 or any(d not in b.DIAC_SET for d in g):continue
            for key in contexts(tokens,i):
                pool[key][(g,predicted==g)]+=1
    rules=[]
    for (left,w,right),values in pool.items():
        total=sum(values.values())
        if total<min_support:continue
        gold=Counter()
        correct=0
        for (marks,ok),n in values.items():
            gold[marks]+=n
            correct+=n*ok
        marks,n=gold.most_common(1)[0]
        if n/total>=min_precision and n-correct>=3:
            rules.append(dict(left=left,word=w,right=right,marks=marks,support=total,correct=n,baseline=correct))
    rules.sort(key=lambda r:(-(bool(r['left'])+bool(r['right'])),r['word'],r['left'],r['right']))
    return rules

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('corpus',type=Path);a.add_argument('base',type=Path);a.add_argument('output',type=Path)
    a.add_argument('--candidate',type=Path);a.add_argument('--groups',nargs='+',default=['dev','test'])
    a.add_argument('--min-support',type=int,default=5);a.add_argument('--min-precision',type=float,default=.95)
    args=a.parse_args()
    if args.candidate:
        result=dict(source_sha256=sha(args.corpus),baseline_sha256=sha(args.base),font_sha256=sha(args.candidate),counts=score(args.corpus,args.base,args.candidate,args.groups))
    else:
        result=dict(source_sha256=sha(args.corpus),baseline_sha256=sha(args.base),test_books=sorted(TEST),dev_books=sorted(DEV),rules=train(args.corpus,args.base,args.min_support,args.min_precision))
        print(len(result['rules']),'rules',flush=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
