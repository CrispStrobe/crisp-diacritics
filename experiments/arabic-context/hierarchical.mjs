import { addStats,editStats,edit,transition,precision,wilson,cutoffs } from './transition_calibration.mjs';
import assert from 'node:assert/strict';

// Mutually exclusive evidence paths: agreement, a lone proposal, or abstain.
// A conflict between two non-null guesses cannot fall back to either arm.
export function evidence(proposals){
  const {narrow,morph}=proposals;
  if(narrow&&morph)return narrow.next===morph.next?{arm:'agreement',next:narrow.next,probability:Math.min(narrow.probability,morph.probability)}:null;
  return narrow?{...narrow,arm:'narrow-only'}:morph?{...morph,arm:'wide-only'}:null;
}
const net=q=>q.wins-q.losses,finalNet=q=>q.fixed-q.spoiled;
const total=rows=>rows.reduce((s,v)=>addStats(s,v),editStats());
export function collect(table,author,family,obs,proposal){
  if(!proposal)return;
  const key=proposal.arm+'/'+transition(obs.last,proposal.next),q=edit(obs,proposal.next);
  for(const cut of cutoffs)if(proposal.probability>=cut){
    const group=(table[key]??={})[cut]??={authors:{},families:{}};
    addStats(group.authors[author]??=editStats(),q);addStats(group.families[family]??=editStats(),q);
  }
}
// Freeze this gate before reading new validation or external benchmark scores.
// Every retained rule needs both multi-author and multi-family evidence. Author
// and family are only used during fit, never supplied to prediction.
export function fitHierarchy(table){
  const rules={};
  for(const [key,grid] of Object.entries(table)){
    const candidates=[];
    for(const [cut,group] of Object.entries(grid)){
      const a=Object.values(group.authors),f=Object.values(group.families),q=total(a),p=precision(q);
      assert.deepEqual(q,total(f));
      const supportedAuthors=a.filter(x=>precision(x).known>=3).length;
      const supportedFamilies=f.filter(x=>precision(x).known>=5).length;
      if(p.known<25||p.value<.85||wilson(q.fixed,p.known)<.70||supportedAuthors<3||supportedFamilies<2||net(q)<=0)continue;
      if([...a,...f].some(x=>net(x)<0||finalNet(x)<0))continue;
      if(f.some(x=>precision(x).known>=5&&precision(x).value<.80))continue;
      // Fail a pooled rule that depends on a single dominant author.
      if(a.some(x=>{const n=p.known-precision(x).known,k=q.fixed-x.fixed;return n<15||k/n<.80;}))continue;
      candidates.push({cut:Number(cut),counts:q,supportedAuthors,supportedFamilies,lower:wilson(q.fixed,p.known)});
    }
    candidates.sort((a,b)=>net(b.counts)-net(a.counts)||finalNet(b.counts)-finalNet(a.counts)||b.lower-a.lower||b.cut-a.cut);
    if(candidates.length)rules[key]=candidates[0];
  }
  return {rules,counts:total(Object.values(rules).map(r=>r.counts))};
}
export function hierarchicalGuess(policy,obs,proposal){
  if(!proposal)return null;
  const rule=policy.rules[proposal.arm+'/'+transition(obs.last,proposal.next)];
  return rule&&proposal.probability>=rule.cut?proposal:null;
}
