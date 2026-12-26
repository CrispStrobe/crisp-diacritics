"""Small CPU contextual character MLP, with upstream fallback and dev-only calibration.

The font remains an OpenType rule model. This separate experiment learns predicted
Unicode marks and must not be used to replace explicit user-supplied marks.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import numpy as np
from sklearn.feature_extraction import FeatureHasher
from sklearn.neural_network import MLPClassifier
import train_context as t

HASH = FeatureHasher(n_features=2048, input_type="string", alternate_sign=False, dtype=np.float32)
def samples(corpus, baseline, group):
    f=t.font(baseline)
    for book,ref,text in t.verses(corpus):
        if t.split(book)!=group:continue
        bare,gold=t.words(text)
        if not gold:continue
        pred=t.predict(f,bare,gold)
        words=[w for w,_ in gold]
        for j,((w,marks),prior) in enumerate(zip(gold,pred,strict=True)):
            if not any(marks):continue
            previous=words[j-1] if j else '#'
            following=words[j+1] if j+1<len(words) else '#'
            padded='####'+previous+' '+w+' '+following+'####'
            start=5+len(previous)
            feats=[]
            for i,ch in enumerate(w):
                k=start+i
                window=padded[k-4:k+5]
                features=[f'c{offset}:{value}' for offset,value in enumerate(window)]
                features += [f'm:{prior[i]}',f'mc:{ch}:{prior[i]}',f'pos:{min(i,5)}',f'end:{min(len(w)-1-i,5)}',
                             f'pref:{w[:3]}',f'suff:{w[-3:]}',f'lex:{w}:{i}',f'prev:{previous[-3:]}',f'next:{following[:3]}',
                             f'left:{window[:4]}',f'right:{window[5:]}']
                feats.append(features)
            yield feats,marks,prior

def batches(corpus,base,group,batch_chars=8192):
    rows=[]; gold=[]; prior=[]; lengths=[]
    for f,g,p in samples(corpus,base,group):
        rows.extend(f);gold.extend(g);prior.extend(p);lengths.append(len(g))
        if len(rows)>=batch_chars:
            yield HASH.transform(rows),np.array(gold),np.array(prior),lengths
            rows=[];gold=[];prior=[];lengths=[]
    if rows:yield HASH.transform(rows),np.array(gold),np.array(prior),lengths

def evaluate(corpus,base,model,group,thresholds):
    results={x:Counter() for x in thresholds}
    for X,g,p,lengths in batches(corpus,base,group):
        probabilities=model.predict_proba(X)
        pred=model.classes_[probabilities.argmax(1)]
        confidence=probabilities.max(1)
        for threshold,counts in results.items():
            y=np.where(confidence>=threshold,pred,p)
            at=0
            for n in lengths:
                sl=slice(at,at+n);at+=n
                before=np.array_equal(g[sl],p[sl]);after=np.array_equal(g[sl],y[sl])
                counts.update(words=1,before=int(before),after=int(after),gains=int(after and not before),losses=int(before and not after),
                              letters=n,letter_before=int((g[sl]==p[sl]).sum()),letter_after=int((g[sl]==y[sl]).sum()))
    return results

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('corpus',type=Path);a.add_argument('base',type=Path);a.add_argument('report',type=Path)
    a.add_argument('--train-chars',type=int,default=200000);a.add_argument('--out',type=Path);args=a.parse_args()
    rng=np.random.default_rng(42)
    # Stream all train books; retain uniformly sampled words until budget.
    feats=[]; labels=[]; total=0
    for f,g,p in samples(args.corpus,args.base,'train'):
        # Fixed sampling independent of label; cap RAM, without changing split.
        if rng.random()<.14 and total+len(g)<=args.train_chars:
            feats.extend(f);labels.extend(g);total+=len(g)
    X=HASH.transform(feats); y=np.array(labels)
    model=MLPClassifier(hidden_layer_sizes=(48,),activation='relu',solver='adam',batch_size=256,max_iter=6,random_state=42,learning_rate_init=.003)
    print('training',len(y),'characters',flush=True)
    model.fit(X,y)
    del feats,labels,X,y
    thresholds=[.50,.65,.8,.9,.95,.99,1.01]
    dev=evaluate(args.corpus,args.base,model,'dev',thresholds)
    # Select only using the development books. 1.01 is exact upstream fallback.
    best=max(thresholds,key=lambda x:(dev[x]['after'],x))
    test=evaluate(args.corpus,args.base,model,'test',[best])
    report=dict(corpus_sha256=t.sha(args.corpus),baseline_sha256=t.sha(args.base),train_chars=total,
                train_books_excluded=sorted(t.DEV|t.TEST),parameters=sum(a.size for a in (*model.coefs_,*model.intercepts_)),
                dev=dev,selected_threshold=best,test=test[best])
    args.report.write_text(json.dumps(report,indent=2)+'\n')
    if args.out:
        np.savez_compressed(args.out,weights0=model.coefs_[0],bias0=model.intercepts_[0],weights1=model.coefs_[1],bias1=model.intercepts_[1],classes=model.classes_,threshold=best)
    print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
