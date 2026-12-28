import { correction } from "./context_model.mjs";
import { caseGuess } from "./case_model.mjs";
const clean=s=>s.replaceAll("ٰ","");
export function blank(){return {words:0,marked:0,supplied:0,priorExact:0,exact:0,priorFinal:0,final:0,
  edits:0,unlabeled:0,fixed:0,spoiled:0,other:0,wins:0,losses:0};}
export function add(a,b){for(const [k,v] of Object.entries(b))a[k]=(a[k]??0)+v;return a;}
export function scoreCases(rows,bases,prior,w,mode,thresholds){
  const result=Object.fromEntries(thresholds.map(t=>[t,blank()]));
  let index=0;
  for(const row of rows)for(let i=0;i<row.length;i++){
    const base=bases[index++],word=row[i],gold=word.m.at(-1);
    const old=correction(prior,row,i,base).split(":"),last=old.at(-1);
    if(old.length!==word.m.length)throw Error("Prediction alignment");
    const reference=clean(word.m.join(":")),before=clean(old.join(":"))===reference;
    // Whole-word agreement is reported only for marked words, including
    // partial words. Known final positions are scored independently.
    const guess=caseGuess(w,row,i,base,prior,mode);
    for(const t of thresholds){
      const q=result[t],next=guess&&guess.margin>t?guess.next:last;
      const changed=next!==last;
      if(changed&&next.length!==last.length)throw Error("Mark count changed");
      const after=clean([...old.slice(0,-1),next].join(":"))===reference;
      q.words++;q.marked+=Number(word.marked);
      q.priorExact+=Number(word.marked&&before);q.exact+=Number(word.marked&&after);
      q.supplied+=Number(!!gold);
      q.priorFinal+=Number(!!gold&&last===gold);q.final+=Number(!!gold&&next===gold);
      q.edits+=Number(changed);q.unlabeled+=Number(changed&&!gold);
      q.fixed+=Number(changed&&!!gold&&last!==gold&&next===gold);
      q.spoiled+=Number(changed&&!!gold&&last===gold&&next!==gold);
      q.other+=Number(changed&&!!gold&&last!==gold&&next!==gold);
      q.wins+=Number(word.marked&&!before&&after);q.losses+=Number(word.marked&&before&&!after);
    }
  }
  if(index!==bases.length)throw Error("Prediction count");
  for(const q of Object.values(result)){
    if(q.edits!==q.unlabeled+q.fixed+q.spoiled+q.other||
      q.exact-q.priorExact!==q.wins-q.losses||q.final-q.priorFinal!==q.fixed-q.spoiled)throw Error("Case totals mismatch");
  }
  return result;
}
// Only calibration authors can select the policy. Require improvements
// on every calibration author, plus precision and a minimum evidence count.
export function choose(dev,thresholds,modes){
  const allowed=[];
  for(const mode of modes)for(const threshold of thresholds){
    const authors=dev[mode][threshold];
    const aggregate=Object.values(authors).reduce(add,blank());
    const known=aggregate.edits-aggregate.unlabeled;
    if(known<25||aggregate.fixed/known<.65||
      Object.values(authors).some(q=>q.exact<q.priorExact||q.final<q.priorFinal))continue;
    if(aggregate.exact<=aggregate.priorExact)continue;
    allowed.push({mode,threshold,dev:aggregate});
  }
  return allowed.sort((a,b)=>(b.dev.exact-b.dev.priorExact)-(a.dev.exact-a.dev.priorExact)||
    (b.dev.final-b.dev.priorFinal)-(a.dev.final-a.dev.priorFinal)||b.threshold-a.threshold||modes.indexOf(a.mode)-modes.indexOf(b.mode))[0]??null;
}
