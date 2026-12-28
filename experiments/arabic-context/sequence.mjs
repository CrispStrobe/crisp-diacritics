import assert from 'node:assert/strict';
import {alphabet,dimensions as narrow} from './neural_features.mjs';
import {morphWord,morphCues} from './morph_features.mjs';
import {label,vowels} from './case_model.mjs';
import {addStats,wilson} from './transition_calibration.mjs';
const {A,E,K}=narrow, W=3,S=16,H=32,C=64;
const onehot=(n,i)=>Array.from({length:n},(_,k)=>Number(k===i));
const code=c=>{const i=alphabet.indexOf(c??'');return c?(i<0?1:i+2):0};
const Z=2*S+A+7*(K+3)+W*17+2;
export const sequenceDimensions={A,W,S,E,H,C,K,Z};
// Independently masked shared character/word encoder, called at each eligible
// position. All inputs are bare neighboring words and the font's predictions.
// No reference word marks (including neighbor marks) enter the feature vector.
export function sequenceFeatures(row,i,base,j){
  const words=[row[i-1]?.w??'',row[i].w,row[i+1]?.w??''],w=words[1],m=base.split(':');
  assert.equal(w.length,m.length);assert.ok(j>=0&&j<w.length);
  const x=words.flatMap(morphWord), z=[
    ...onehot(S,Math.min(j,S-1)),...onehot(S,Math.min(w.length-j-1,S-1)),...onehot(A,code(w[j])),
    ...Array.from({length:7},(_,k)=>{const a=m[j+k-3],q=label(a);
      return [...onehot(K+2,q?.id??(a===undefined?K+1:K)),Number(a?.includes('ّ')??false)];}).flat(),
    ...words.flatMap(morphCues),Number(j===w.length-1),Math.min(w.length,16)/16
  ];
  assert.equal(x.length,W*S);assert.equal(z.length,Z);return {x,z};
}
export function eligiblePosition(v,j){
  return j>=0&&j<v.m.length&&v.diff[j]<=(j===v.m.length-1?20:40)?label(v.m[j]):null;
}
export function guessSequence(model,row,i,base,vote,j){
 const old=eligiblePosition(vote,j);if(!old)return null;
 const s=model.logits(sequenceFeatures(row,i,base,j)),best=s.indexOf(Math.max(...s));
 if(best===old.id)return null;
 return {next:old.sh+vowels[best],probability:1/s.reduce((a,b)=>a+Math.exp(b-s[best]),0)};
}
export const cutoffs=[.70,.80,.85,.90,.93,.95,.97,.99];
const key=(old,next,final)=>(final?'final:':'inner:')+label(old).id+':'+label(next).id;
export function observeSequence(table,author,old,gold,g,final){
 if(!g)return;
 const grid=table[key(old,g.next,final)]??={};
 for(const p of cutoffs)if(g.probability>=p){
   const q=(grid[p]??={})[author]??={edits:0,known:0,fixed:0,spoiled:0,other:0};
   q.edits++;if(gold){q.known++;if(gold===g.next)q.fixed++;else if(gold===old)q.spoiled++;else q.other++;}
 }
}
// Transition thresholds fit solely on old development populations; ignore
// absent reference marks and disallow known-position losses on any author.
export function calibrateSequence(table){
 const rules={},tot={edits:0,known:0,fixed:0,spoiled:0,other:0};
 for(const [k,grid] of Object.entries(table)){
  const allowed=[];
  for(const [cut,authors] of Object.entries(grid)){const list=Object.values(authors),q=list.reduce((a,b)=>addStats(a,b),{});
   if(q.known<20||list.filter(a=>a.known>=3).length<2||q.fixed/q.known<.85||wilson(q.fixed,q.known)<.70||list.some(a=>a.fixed<a.spoiled))continue;
   allowed.push({cut:Number(cut),counts:q,authors});}
  allowed.sort((a,b)=>(b.counts.fixed-b.counts.spoiled)-(a.counts.fixed-a.counts.spoiled)||b.cut-a.cut);
  if(allowed.length){rules[k]=allowed[0];addStats(tot,allowed[0].counts);}
 }return {rules,counts:tot};
}
export function chooseSequence(policy,old,g,final){
 if(!g)return null;const p=policy.rules[key(old,g.next,final)];return p&&g.probability>=p.cut?g:null;
}
