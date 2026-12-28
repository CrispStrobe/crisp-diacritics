import assert from "node:assert/strict";
import { caseGuess } from "./case_model.mjs";
import { observed,edit,editStats,baseStats,observeBase,finish,addStats,consensus,addProposal,transitionGuess } from "./transition_calibration.mjs";

export const diagnosticIds=["prior-neural","same-fit-narrow","morph","linear","consensus","transition","previous-case"];
export function proposalsFor(models,row,i,base,vote){
  const narrow=models.narrow.guess(row,i,base,vote),morph=models.morph.guess(row,i,base,vote);
  return {narrow,morph,consensus:consensus(narrow,morph)};
}
function prediction(vote){
  return vote.m.map((m,j)=>vote.diff[j]>(j===vote.m.length-1?20:40)?vote.alt[j]:m);
}
export function calibrateWork(reader,bases,models,prior,author,table){
  let index=0;
  for(const row of reader)for(let i=0;i<row.length;i++){
    const base=bases[index++],vote=prior(row,i,base),obs=observed(row[i],prediction(vote));
    for(const [arm,g] of Object.entries(proposalsFor(models,row,i,base,vote)))addProposal(table,arm,author,obs,g);
  }
  assert.equal(index,bases.length);
}
export function scoreMorph(reader,bases,models,prior,policy){
  const stats=baseStats(),edits=Object.fromEntries(diagnosticIds.map(a=>[a,editStats()]));let index=0;
  for(const row of reader)for(let i=0;i<row.length;i++){
    const base=bases[index++],vote=prior(row,i,base),obs=observed(row[i],prediction(vote));
    observeBase(stats,obs);
    const p=proposalsFor(models,row,i,base,vote);
    const older=models.oldNeural.guess(row,i,base,vote);
    const lin=caseGuess(models.linear,row,i,base,prior,"affix",vote);
    const prev=caseGuess(models.oldCase.w,row,i,base,prior,models.oldCase.policy.mode,vote);
    const actions={
      "prior-neural":older&&older.probability>=.95?older:null,
      "same-fit-narrow":p.narrow&&p.narrow.probability>=.95?p.narrow:null,
      morph:p.morph&&p.morph.probability>=.95?p.morph:null,
      linear:lin&&lin.margin>40?lin:null,
      consensus:p.consensus&&p.consensus.probability>=.90?p.consensus:null,
      transition:transitionGuess(policy,obs,p),
      "previous-case":prev&&prev.margin>models.oldCase.policy.threshold?prev:null
    };
    for(const [k,g] of Object.entries(actions))if(g)addStats(edits[k],edit(obs,g.next));
  }
  assert.equal(index,bases.length);
  return Object.fromEntries(Object.entries(edits).map(([k,v])=>[k,finish(stats,v)]));
}
