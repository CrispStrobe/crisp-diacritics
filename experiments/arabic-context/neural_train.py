"""Small CPU-only, masked final-vowel classifier. No corpus text in output."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import hashlib
import json
import sys
from pathlib import Path
import numpy as np


def train(source, target, num_epochs=12):
    if not 1 <= num_epochs <= 12:
        raise ValueError("epochs must be in [1, 12]")
    raw = Path(source).read_bytes()
    data = json.loads(raw)
    d, rows = data["dimensions"], data["train"]
    A, W, S, E, H, C, K, Z = (d[k] for k in ("A","W","S","E","H","C","K","Z"))
    rng = np.random.default_rng(20261228)
    x = np.array([r["x"] for r in rows], dtype=np.int32).reshape(-1, W, S)
    z = np.array([r["z"] for r in rows], dtype=np.float32)
    y = np.array([r["y"] for r in rows], dtype=np.int32)
    assert x.min() >= 0 and x.max() < A and y.min() >= 0 and y.max() < K
    groups, counts = np.unique([r["author"] for r in rows], return_counts=True)
    by_author = dict(zip(groups, np.minimum(3, np.sqrt(counts.max()/counts))))
    sw = np.array([by_author[r["author"]] for r in rows], dtype=np.float32)
    sw /= sw.mean()
    def init(a,b):
        return (rng.standard_normal((a,b))*np.sqrt(2/a)).astype(np.float32)
    p = {
        "emb": (rng.standard_normal((A,E))*.15).astype(np.float32),
        "wordW": init(S*E,H), "wordB": np.zeros(H,np.float32),
        "contextW": init(W*H+Z,C), "contextB": np.zeros(C,np.float32),
        "outW": init(C,K), "outB": np.zeros(K,np.float32),
    }
    m = {k:np.zeros_like(v) for k,v in p.items()}
    v = {k:np.zeros_like(a) for k,a in p.items()}
    def forward(a,b):
        e = p["emb"][a].reshape(-1,W,S*E)
        h = np.maximum(e @ p["wordW"]+p["wordB"],0)
        cat = np.concatenate((h.reshape(-1,W*H),b),axis=1)
        c = np.maximum(cat @ p["contextW"]+p["contextB"],0)
        logits = c @ p["outW"]+p["outB"]
        return e,h,cat,c,logits
    epochs=[]
    step=0
    for epoch in range(num_epochs):
        loss=correct=0
        order=rng.permutation(len(y))
        for start in range(0,len(y),256):
            j=order[start:start+256]
            a,b,t,weight=x[j],z[j],y[j],sw[j]
            e,h,cat,c,logits=forward(a,b)
            prob=np.exp(logits-logits.max(axis=1,keepdims=True))
            prob/=prob.sum(axis=1,keepdims=True)
            at=np.arange(len(t))
            loss+=float(-np.log(np.maximum(prob[at,t],1e-12)).sum())
            correct+=int((prob.argmax(axis=1)==t).sum())
            prob[at,t]-=1
            g=prob*(weight/weight.sum())[:,None]
            gc=(g @ p["outW"].T)*(c>0)
            gh=((gc @ p["contextW"].T)[:,:W*H]).reshape(-1,W,H)*(h>0)
            ge=(gh @ p["wordW"].T).reshape(-1,W,S,E)
            de=np.zeros_like(p["emb"])
            np.add.at(de,a.reshape(-1),ge.reshape(-1,E))
            grads={"outW":c.T@g,"outB":g.sum(axis=0),
                   "contextW":cat.T@gc,"contextB":gc.sum(axis=0),
                   "wordW":e.reshape(-1,S*E).T@gh.reshape(-1,H),
                   "wordB":gh.sum(axis=(0,1)),"emb":de}
            step+=1
            for k,grad in grads.items():
                m[k]=.9*m[k]+.1*grad
                v[k]=.999*v[k]+.001*grad**2
                p[k]-=.002*(m[k]/(1-.9**step))/(np.sqrt(v[k]/(1-.999**step))+1e-8)
        epochs.append({"epoch":epoch+1,"loss":loss/len(y),"accuracy":correct/len(y)})
        print(epochs[-1],flush=True)
    # Synthetic probes (not text or training records) verify JS inference.
    px=rng.integers(0,A,size=(4,W,S),dtype=np.int32)
    pz=rng.integers(0,2,size=(4,Z)).astype(np.float32)
    logits=forward(px,pz)[-1]
    result={"version":1,"dimensions":d,"trainSha256":hashlib.sha256(raw).hexdigest(),
            "numpy":np.__version__,"examples":len(y),"epochs":epochs,
            "parameters":sum(a.size for a in p.values()),
            "weights":{k:a.ravel().tolist() for k,a in p.items()},
            "probes":[{"x":a.ravel().tolist(),"z":b.tolist(),"logits":c.tolist()}
                      for a,b,c in zip(px,pz,logits)]}
    with open(target,"x",encoding="utf-8") as f:
        json.dump(result,f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit("Expected TRAIN_FEATURES MODEL_JSON [EPOCHS=12]")
    train(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) == 4 else 12)
