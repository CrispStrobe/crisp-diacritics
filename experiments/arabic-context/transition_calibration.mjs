import assert from "node:assert/strict";
import { label } from "./case_model.mjs";

export const cutoffs=[.70,.80,.85,.90,.93,.95,.97,.99];
export const transitionArms=["narrow","morph","consensus"];
export function transition(old,next){
  const a=label(old),b=label(next);
  assert.ok(a&&b&&a.id!==b.id&&a.sh===b.sh,"Invalid final-vowel transition");
  return a.id+":"+b.id;
}
export function consensus(a,b){
  return a&&b&&a.next===b.next?{next:a.next,probability:Math.min(a.probability,b.probability)}:null;
}
export function editStats(){return {edits:0,unlabeled:0,fixed:0,spoiled:0,other:0,wins:0,losses:0,recoveredDelta:0};}
export function addStats(target,source){for(const [k,v] of Object.entries(source))target[k]=(target[k]??0)+v;return target;}
const clean=s=>s.replaceAll("ٰ","");
const rec=(g,v)=>!!g&&[...g].every(c=>v.includes(c));
export function observed(word,old){
  assert.equal(word.m.length,old.length);
  const gold=word.m.at(-1),last=old.at(-1),reference=clean(word.m.join(":"));
  const prefix=old.length>1?old.slice(0,-1).join(":")+":":"";
  const before=word.marked&&clean(old.join(":"))===reference;
  return {marked:word.marked,gold,last,before,reference,prefix,positions:word.m.filter(Boolean).length,
    recovered:word.m.reduce((s,g,j)=>s+Number(rec(g,old[j])),0)};
}
export function edit(obs,next){
  const {gold,last,before,marked,reference,prefix}=obs;
  if(next===last)return editStats();
  transition(last,next);
  const after=marked&&clean(prefix+next)===reference;
  return {edits:1,unlabeled:Number(!gold),fixed:Number(!!gold&&last!==gold&&next===gold),
    spoiled:Number(!!gold&&last===gold&&next!==gold),other:Number(!!gold&&last!==gold&&next!==gold),
    wins:Number(!before&&after),losses:Number(before&&!after),
    recoveredDelta:Number(rec(gold,next))-Number(rec(gold,last))};
}
export function baseStats(){return {words:0,marked:0,supplied:0,exact:0,final:0,positions:0,recovered:0};}
export function observeBase(b,obs){
  b.words++;b.marked+=Number(obs.marked);b.supplied+=Number(!!obs.gold);
  b.exact+=Number(obs.before);b.final+=Number(!!obs.gold&&obs.gold===obs.last);
  b.positions+=obs.positions;b.recovered+=obs.recovered;
}
export function finish(base,edits){
  assert.equal(edits.edits,edits.unlabeled+edits.fixed+edits.spoiled+edits.other);
  return {...base,...edits,priorExact:base.exact,exact:base.exact+edits.wins-edits.losses,
    priorFinal:base.final,final:base.final+edits.fixed-edits.spoiled,
    priorRecovered:base.recovered,recovered:base.recovered+edits.recoveredDelta};
}
export function addProposal(table,arm,author,obs,guess){
  if(!guess)return;
  const key=transition(obs.last,guess.next),row=((table[arm]??={})[key]??={}),d=edit(obs,guess.next);
  for(const p of cutoffs)if(guess.probability>=p){
    const authors=row[p]??={};
    addStats(authors[author]??=editStats(),d);
  }
}
export function precision(q){
  const known=q.edits-q.unlabeled;return {known,value:known?q.fixed/known:0};
}
// One-sided nominal 90% Wilson score bound, a support heuristic rather
// than a confidence guarantee (observations are correlated within editions).
export function wilson(k,n,z=1.281551565545){
  if(!n)return 0;
  const p=k/n,a=z*z/n;
  return (p+a/2-z*Math.sqrt(p*(1-p)/n+a/(4*n)))/(1+a);
}
const net=q=>q.wins-q.losses,finalNet=q=>q.fixed-q.spoiled;
// Fit thresholds solely on the transition-calibration authors. Select the
// largest exact gain satisfying support and conservative precision criteria.
export function fitTransitions(table){
  const candidates=[];
  for(const arm of transitionArms){
    const rules={},tot=editStats();
    for(const [key,grid] of Object.entries(table[arm]??{})){
      const allowed=[];
      for(const [cut,authors] of Object.entries(grid)){
        const counts=Object.values(authors),q=counts.reduce((s,v)=>addStats(s,v),editStats());
        const {known,value}=precision(q);
        const supported=counts.filter(a=>precision(a).known>=3).length;
        if(known<20||supported<2||value<.85||wilson(q.fixed,known)<.70||net(q)<=0||
          counts.some(a=>net(a)<0||finalNet(a)<0))continue;
        allowed.push({cut:Number(cut),counts:q,authors,supported,lower:wilson(q.fixed,known)});
      }
      allowed.sort((a,b)=>net(b.counts)-net(a.counts)||finalNet(b.counts)-finalNet(a.counts)||
        b.lower-a.lower||b.cut-a.cut);
      if(allowed.length){
        rules[key]=allowed[0];addStats(tot,allowed[0].counts);
      }
    }
    candidates.push({arm,rules,counts:tot});
  }
  candidates.sort((a,b)=>net(b.counts)-net(a.counts)||finalNet(b.counts)-finalNet(a.counts)||
    precision(b.counts).value-precision(a.counts).value||transitionArms.indexOf(a.arm)-transitionArms.indexOf(b.arm));
  return {candidate:Object.keys(candidates[0].rules).length?candidates[0]:null,candidates};
}
export function transitionGuess(policy,obs,proposals){
  if(!policy)return null;
  const g=proposals[policy.arm];
  if(!g)return null;
  const rule=policy.rules[transition(obs.last,g.next)];
  return rule&&g.probability>=rule.cut?g:null;
}
// One untouched policy-validation split; no retuning or fallback on failure.
export function passesValidation(byAuthor){
  const observed=Object.values(byAuthor).filter(q=>q.words),sum=observed.reduce((s,v)=>addStats(s,v),{});
  if(!observed.length)return {passed:false,reason:"no validation words",sum};
  const {known,value}=precision(sum);
  return {passed:known>=25&&value>=.80&&net(sum)>0&&observed.every(q=>net(q)>=0&&finalNet(q)>=0),
    known,precision:value,sum,regressingAuthors:Object.entries(byAuthor).filter(([,q])=>net(q)<0||finalNet(q)<0).map(([a])=>a)};
}
