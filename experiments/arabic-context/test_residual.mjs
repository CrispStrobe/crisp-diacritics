import {test} from 'node:test';
import assert from 'node:assert/strict';
import {parse} from './prepare_model.mjs';
import {marks} from './dense_joint.mjs';
import {eligibleResidual,residualTarget,residualDims,residualFeatures,residualProposal} from './residual.mjs';
test('observed correct mark is KEEP, incorrect mark is replacement, blank is unknown',()=>{
 const [gold]=parse('قَالَ');const old=['َ','ْ','ُ'];
 assert.equal(residualTarget(gold,old,0),0);
 assert.equal(residualTarget(gold,old,1),null);
 assert.equal(residualTarget(gold,old,2),marks.indexOf('َ'));
 assert.equal(residualTarget(gold,['','',''],0),null);
 assert.equal(residualTarget(gold,['ّ','',''],0),null);
});
test('residual feature shape and independence from supplied vocalization',()=>{
 const a=parse('قَالَ الرَّجُلُ'),b=parse('قال الرجل'),old=['َ','ْ','ُ'],v={m:old.slice(),diff:[2,0,10]},base=old.join(':');
 const q=residualFeatures(a,0,base,v,old,2);
 assert.deepEqual(q,residualFeatures(b,0,base,v,old,2));
 assert.equal(q.z.length,residualDims.Z);assert.equal(q.x.length,residualDims.W*residualDims.S);
});
test('class zero keeps old marks; no insertion, deletion, or undo of prior changes',()=>{
 const row=parse('قَالَ'),old=['َ','','ُ'],v={m:old.slice(),diff:[0,0,0]},base=old.join(':');
 const fake=k=>({logits:()=>Float64Array.from(marks.map((_,i)=>i===k?10:0))});
 assert.equal(residualProposal(fake(0),row,0,base,v,old,0),null);
 assert.equal(residualProposal(fake(marks.indexOf('َ')),row,0,base,v,old,1),null);
 assert.equal(residualProposal(fake(marks.indexOf('َ')),row,0,base,v,old,2).next,'َ');
 v.m[2]='ِ';assert.equal(eligibleResidual(v,old,2),false);
 assert.equal(residualProposal(fake(marks.indexOf('َ')),row,0,base,v,old,2),null);
 v.m[2]='ُ';v.diff[2]=21;assert.equal(eligibleResidual(v,old,2),false);
});
