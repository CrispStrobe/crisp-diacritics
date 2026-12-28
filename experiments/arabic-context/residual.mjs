import assert from 'node:assert/strict';
import {dims as jointDims,marks,features as jointFeatures,target} from './dense_joint.mjs';

// Class zero is KEEP, never absence. Train only on observed, nonblank gold
// and eligible nonblank frozen predictions. Unknown blanks provide neither
// correction nor KEEP labels. This also excludes uncertain shadda-only marks.
export const residualDims={...jointDims,Z:jointDims.Z+marks.length+2};
export function eligibleResidual(v,old,j){
 const x=old[j];
 return j>=0&&j<old.length&&v.m[j]===x&&v.diff[j]<=(j===old.length-1?20:40)&&marks.indexOf(x)>0&&x!=='ّ';
}
export function residualTarget(word,old,j){
 if(j<0||j>=old.length||marks.indexOf(old[j])<=0||old[j]==='ّ')return null;
 const k=target(word,j,false);
 return k===null?null:marks[k]===old[j]?0:k;
}
export function residualFeatures(row,i,base,v,old,j){
 assert.ok(eligibleResidual(v,old,j));
 const {x,z}=jointFeatures(row,i,base,j);
 return {x,z:[...z,...marks.map(m=>Number(m===old[j])),Math.min(v.diff[j],40)/40,Number(j===old.length-1)]};
}
// The model predicts KEEP or an explicit replacement, not insertion/removal.
export function residualProposal(model,row,i,base,v,old,j){
 if(!eligibleResidual(v,old,j))return null;
 const logits=model.logits(residualFeatures(row,i,base,v,old,j));
 const k=logits.indexOf(Math.max(...logits));
 if(k===0||marks[k]===old[j]||marks[k]==='ّ')return null;
 return {next:marks[k],probability:1/logits.reduce((a,b)=>a+Math.exp(b-logits[k]),0)};
}
