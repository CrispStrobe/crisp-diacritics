import test from 'node:test';
import assert from 'node:assert/strict';
import {sequenceFeatures,sequenceDimensions,eligiblePosition,guessSequence,observeSequence,calibrateSequence,chooseSequence} from './sequence.mjs';

const r=[{w:'كتب',m:['َ','َ','َ'],marked:true},{w:'الرجل',m:['','ّ','ُ','','ُ'],marked:true}];
const base='ُ:ِ:َ',vote={m:base.split(':'),diff:[0,0,0],alt:['َ','ُ','ِ']};
test('shared encoder uses bare context, target coordinate and predicted marks only',()=>{
 const bare=r.map(x=>({w:x.w}));
 assert.deepEqual(sequenceFeatures(r,0,base,0),sequenceFeatures(bare,0,base,0));
 const a=sequenceFeatures(r,0,base,0),b=sequenceFeatures(r,0,base,2);
 assert.equal(a.x.length,sequenceDimensions.W*sequenceDimensions.S);
 assert.equal(a.z.length,sequenceDimensions.Z);
 assert.notDeepEqual(a.z,b.z);
 assert.notDeepEqual(a.z,sequenceFeatures(r,0,'َ:ِ:َ',0).z);
});
test('guarded internal and final eligibility and shadda preservation',()=>{
 assert.ok(eligiblePosition(vote,0));assert.ok(eligiblePosition(vote,2));
 assert.equal(eligiblePosition({...vote,diff:[41,0,21]},0),null);
 assert.equal(eligiblePosition({...vote,diff:[41,0,21]},2),null);
 assert.equal(eligiblePosition({...vote,m:['','ِ','َ']},0),null);
 assert.equal(eligiblePosition({...vote,m:['ّ','ِ','َ']},0),null);
 const model={logits:()=>[0,0,0,10,0,0,0]};
 assert.equal(guessSequence(model,r,0,'ُّ:ِ:َ',{...vote,m:['ُّ','ِ','َ']},0).next,'َّ');
 assert.equal(guessSequence(model,r,0,base,{...vote,diff:[41,0,21]},0),null);
});
test('independent transition thresholds for inner/final require multiple authors',()=>{
 const t={};for(const author of ['a','b'])for(let i=0;i<15;i++)observeSequence(t,author,'ُ','َ',{next:'َ',probability:.99},false);
 for(let i=0;i<50;i++)observeSequence(t,'a','ُ','َ',{next:'َ',probability:.99},true);
 for(let i=0;i<3;i++)observeSequence(t,'a','ُ','',{next:'َ',probability:.99},false);
 const p=calibrateSequence(t);assert.equal(p.counts.known,30);assert.equal(p.counts.edits,33);
 assert.ok(chooseSequence(p,'ُ',{next:'َ',probability:.99},false));
 assert.equal(chooseSequence(p,'ُ',{next:'َ',probability:.99},true),null);
});
