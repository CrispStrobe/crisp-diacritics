import assert from "node:assert/strict";
import { dimensions,neuralFeatures } from "./neural_features.mjs";
import { label,vowels } from "./case_model.mjs";

export function loadNeural(spec,{dims=dimensions,features=neuralFeatures}={}){
  const {A,W,S,E,H,C,K,Z}=dims;
  assert.equal(spec.version,1);assert.deepEqual(spec.dimensions,dims);
  const sizes={emb:A*E,wordW:S*E*H,wordB:H,contextW:(W*H+Z)*C,contextB:C,outW:C*K,outB:K};
  const p={};
  for(const [k,n] of Object.entries(sizes)){
    assert.equal(spec.weights[k].length,n);
    assert.ok(spec.weights[k].every(Number.isFinite));
    p[k]=Float32Array.from(spec.weights[k]);
    assert.ok(p[k].every(Number.isFinite));
  }
  assert.equal(spec.parameters,Object.values(sizes).reduce((a,b)=>a+b,0));
  const cache=new Map();
  function dense(x,w,b,rectify){
    const y=Float64Array.from(b),n=y.length;
    for(let i=0;i<x.length;i++){
      const v=x[i];if(!v)continue;
      for(let j=0;j<n;j++)y[j]+=v*w[i*n+j];
    }
    if(rectify)for(let j=0;j<n;j++)y[j]=Math.max(0,y[j]);
    return y;
  }
  function logits({x,z}){
    assert.equal(x.length,W*S);assert.equal(z.length,Z);
    const cat=new Float64Array(W*H+Z);
    for(let j=0;j<W;j++){
      const ids=x.slice(j*S,(j+1)*S),key=ids.join(",");
      let hidden=cache.get(key);
      if(!hidden){
        const e=new Float64Array(S*E);
        for(let i=0;i<S;i++){
          assert.ok(Number.isInteger(ids[i])&&ids[i]>=0&&ids[i]<A);
          e.set(p.emb.subarray(ids[i]*E,(ids[i]+1)*E),i*E);
        }
        hidden=dense(e,p.wordW,p.wordB,true);
        if(cache.size>=4096)cache.clear();
        cache.set(key,hidden);
      }
      cat.set(hidden,j*H);
    }
    assert.ok(z.every(Number.isFinite));
    cat.set(z,W*H);
    return dense(dense(cat,p.contextW,p.contextB,true),p.outW,p.outB,false);
  }
  assert.ok(spec.probes.length>=4);
  for(const probe of spec.probes){
    const actual=logits(probe);assert.equal(probe.logits.length,K);
    for(let k=0;k<K;k++)assert.ok(Math.abs(actual[k]-probe.logits[k])<1e-4,"Python/JS inference parity");
  }
  return {logits,guess(row,i,base,vote){
    const j=vote.m.length-1,old=vote.diff[j]<=20?label(vote.m[j]):null;
    if(!old)return null;
    const scores=logits(features(row,i,base));
    let best=0;for(let k=1;k<K;k++)if(scores[k]>scores[best])best=k;
    if(best===old.id)return null;
    const probability=1/scores.reduce((sum,v)=>sum+Math.exp(v-scores[best]),0);
    return {next:old.sh+vowels[best],probability};
  }};
}
