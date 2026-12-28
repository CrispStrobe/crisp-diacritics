import assert from "node:assert/strict";
import { caseGuess } from "./case_model.mjs";
import { blank,add } from "./case_metrics.mjs";
// All thresholds fixed before opening the test reserve. No test tuning.
export const policies=[
  ...[.60,.70,.80,.85,.90,.93,.95,.97,.99].map(p=>({id:"neural-"+p,p})),
  ...[12,24,40,64,96].map(m=>({id:"linear-"+m,m})),
  ...[.80,.90,.95,.97,.99].flatMap(p=>[12,24,40].map(m=>({id:"agree-"+p+"-"+m,p,m}))),
];
export const diagnostics=["neural-0.95","linear-40","agree-0.9-24"];
export function nextMark(policy,n,l,last){
  if(policy.p!==undefined&&(!n||n.probability<policy.p))return last;
  if(policy.m!==undefined&&(!l||l.margin<=policy.m))return last;
  if(policy.p!==undefined&&policy.m!==undefined&&n.next!==l.next)return last;
  return (policy.p!==undefined?n:l).next;
}
const clean=s=>s.replaceAll("ٰ","");
export function scoreNeural(rows,bases,prior,model,linear,ps,oldCase){
  const accum=()=>({...blank(),positions:0,recoveredPrior:0,recovered:0});
  const result=Object.fromEntries(ps.map(p=>[p.id,accum()]));
  if(oldCase)result["previous-case"]=accum();
  let index=0;
  for(const row of rows)for(let i=0;i<row.length;i++){
    const base=bases[index++],word=row[i],gold=word.m.at(-1),vote=prior(row,i,base);
    const old=vote.m.map((x,j)=>vote.diff[j]>(j===vote.m.length-1?20:40)?vote.alt[j]:x),last=old.at(-1);
    assert.equal(old.length,word.m.length);
    const reference=clean(word.m.join(":")),prefix=old.slice(0,-1).join(":")+(old.length>1?":":"");
    const before=clean(old.join(":"))===reference;
    const n=model.guess(row,i,base,vote),l=caseGuess(linear,row,i,base,prior,"affix",vote);
    const marks=word.m.filter(Boolean).length;
    const rec=(g,v)=>!!g&&[...g].every(c=>v.includes(c));
    const priorRecovered=word.m.reduce((s,g,j)=>s+Number(rec(g,old[j])),0);
    const oldGuess=oldCase?caseGuess(oldCase.w,row,i,base,prior,oldCase.policy.mode,vote):null;
    function record(q,next){
      const changed=next!==last;
      if(changed)assert.ok(next.length===last.length&&next.includes("ّ")===last.includes("ّ"),"Mark invariant");
      const after=clean(prefix+next)===reference;
      q.words++;q.marked+=Number(word.marked);q.supplied+=Number(!!gold);
      q.priorExact+=Number(word.marked&&before);q.exact+=Number(word.marked&&after);
      q.priorFinal+=Number(!!gold&&last===gold);q.final+=Number(!!gold&&next===gold);
      q.edits+=Number(changed);q.unlabeled+=Number(changed&&!gold);
      q.fixed+=Number(changed&&!!gold&&last!==gold&&next===gold);
      q.spoiled+=Number(changed&&!!gold&&last===gold&&next!==gold);
      q.other+=Number(changed&&!!gold&&last!==gold&&next!==gold);
      q.wins+=Number(word.marked&&!before&&after);q.losses+=Number(word.marked&&before&&!after);
      q.positions+=marks;q.recoveredPrior+=priorRecovered;
      q.recovered+=priorRecovered-Number(rec(gold,last))+Number(rec(gold,next));
    }
    for(const p of ps)record(result[p.id],nextMark(p,n,l,last));
    if(oldCase)record(result["previous-case"],oldGuess&&oldGuess.margin>oldCase.policy.threshold?oldGuess.next:last);
  }
  assert.equal(index,bases.length);
  for(const q of Object.values(result)){
    assert.equal(q.edits,q.unlabeled+q.fixed+q.spoiled+q.other);
    assert.equal(q.exact-q.priorExact,q.wins-q.losses);
    assert.equal(q.final-q.priorFinal,q.fixed-q.spoiled);
  }
  return result;
}
export function chooseNeural(byAuthor,ps=policies){
  const allowed=[];
  for(const policy of ps){
    const authors=Object.values(byAuthor).map(a=>a[policy.id]).filter(q=>q?.words);
    if(!authors.length)continue;
    const all=authors.reduce((s,q)=>add(s,q),{}),known=all.edits-all.unlabeled;
    if(known<25||all.fixed/known<.80||all.exact<=all.priorExact||
      authors.some(q=>q.exact<q.priorExact||q.final<q.priorFinal))continue;
    allowed.push({policy,metrics:all});
  }
  return allowed.sort((a,b)=>(b.metrics.exact-b.metrics.priorExact)-(a.metrics.exact-a.metrics.priorExact)||
    (b.metrics.final-b.metrics.priorFinal)-(a.metrics.final-a.metrics.priorFinal)||
    a.metrics.edits-b.metrics.edits||a.policy.id.localeCompare(b.policy.id))[0]??null;
}
