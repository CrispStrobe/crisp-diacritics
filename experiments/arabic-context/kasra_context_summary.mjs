import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const report=JSON.parse(readFileSync(process.argv[2],"utf8"));
const sums=new Map(), details=[];
const pct=(x,y)=>y?(100*x/y).toFixed(1):"—";
const pr=({tp,fp,fn})=>pct(tp,tp+fp)+" / "+pct(tp,tp+fn);
function line(label,{tokens,contexts,raw:r,weighted:w}){
  return "| "+[label,tokens,contexts,r.fp,pr(r),pr(w),r.delta,r.words,w.words.toFixed(2)].join(" | ")+" |";
}
const cues=["after preposition","name marker","reporting verb","other"];
const frequencies=["single","repeated"];
for(const [id,{group,counts,baseline:b,trials,contexts:bins}] of Object.entries(report.works)){
  if(!counts.kept) continue;
  const {metrics:m,endings:e}=trials.agreement;
  assert.equal(m.changesOnEmpty,0);
  assert.equal(bins.all.tokens,b.labeled);
  assert.deepEqual(bins.all.raw,{tp:b.correctKasra,fp:b.predictedKasra-b.correctKasra,
    fn:b.suppliedKasra-b.correctKasra,delta:e.correct-b.correct,words:m.wins-m.losses});
  for(const keys of [cues,frequencies]){
    for(const field of ["tokens","contexts"]){
      assert.equal(keys.reduce((n,k)=>n+(bins[k]?.[field]??0),0),bins.all[field]);
    }
    for(const mode of ["raw","weighted"])for(const [field,total] of Object.entries(bins.all[mode])){
      const sum=keys.reduce((n,k)=>n+(bins[k]?.[mode][field]??0),0);
      assert.ok(Math.abs(sum-total)<1e-8);
    }
  }
  details.push(line(id,bins.all));
  for(const [category,bin] of Object.entries(bins)){
    const key=group+" / "+category;
    const t=sums.get(key)??{tokens:0,contexts:0,raw:{},weighted:{}};
    t.tokens+=bin.tokens;
    t.contexts+=bin.contexts;
    for(const mode of ["raw","weighted"])for(const [field,value] of Object.entries(bin[mode])){
      t[mode][field]=(t[mode][field]??0)+value;
    }
    sums.set(key,t);
  }
}
console.log("| Source / subset | Tokens | Triples | False positives | P / R % | Weighted P / R % | Δ ends | Δ words | Weighted Δ words |");
console.log("|---|---:|---:|---:|---:|---:|---:|---:|---:|");
for(const group of new Set(Object.values(report.works).map(w=>w.group))){
  for(const key of ["all",...cues,...frequencies]){
    const label=group+" / "+key;
    if(sums.has(label)) console.log(line(label,sums.get(label)));
  }
}
console.log(details.join("\n"));
