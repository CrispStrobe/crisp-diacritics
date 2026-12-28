import {test} from 'node:test';
import assert from 'node:assert/strict';
import {parse} from './prepare_model.mjs';
import {target,structuralBlank,denseRow,marks,proposal,observe,calibrate,deploymentPreflight,selected,dims,features} from './dense_joint.mjs';
import {inputs,storyBody,referencedBody} from './dense_data.mjs';

test('only supported structural long vowel blanks are weak labels',()=>{
 const [w]=parse('قَالَتْ');assert.equal(structuralBlank(w.w,w.m,1),true);
 assert.equal(target(w,1,true),0);assert.equal(target(w,1,false),null);
 const [x]=parse('قالت');assert.equal(target(x,1,true),null);
 const [y]=parse('فِي');assert.equal(target(y,y.w.length-1,true),null);
 const [z]=parse('مُحَمّد');assert.equal(target(z,2,true),null);
});
test('joint feature shape and no reference labels',()=>{
 const a=parse('قَالَ الرَّجُلُ'),b=parse('قال الرجل');
 const p='َ::َ';assert.deepEqual(features(a,0,p,1),features(b,0,p,1));
 const q=features(a,0,p,1);assert.equal(q.z.length,dims.Z);assert.equal(q.x.length,dims.W*dims.S);
});
test('proposal may not undo earlier corrections or remove non-long-vowel mark',()=>{
 const row=parse('قَالَ'),old=['َ','ْ','َ'],v={m:old.slice(),diff:[0,0,0]};
 const fake={logits:()=>Float64Array.from(marks.map((_,i)=>i===0?10:0))};
 assert.equal(proposal(fake,row,0,'َ:ْ:َ',v,old,0),null);
 assert.equal(proposal(fake,row,0,'َ:ْ:َ',v,old,1).next,'');
 v.m[1]='ُ';assert.equal(proposal(fake,row,0,'َ:ْ:َ',v,old,1),null);
});
test('calibration refuses one-family evidence and unknowns',()=>{
 const t={};for(let n=0;n<40;n++)observe(t,'first','َ',{next:'ُ',probability:.99},marks.indexOf('ُ'),false);
 assert.deepEqual(calibrate(t),{});
 for(let n=0;n<10;n++)observe(t,'second','َ',{next:'ُ',probability:.99},null,false);
 assert.deepEqual(calibrate(t),{});
 for(let n=0;n<10;n++)observe(t,'second','َ',{next:'ُ',probability:.99},marks.indexOf('ُ'),false);
 const p=calibrate(t);assert.equal(selected(p,'َ',{next:'ُ',probability:.99},false),true);
});
test('partition editorial groups and verify story attribution',()=>{
 const {hallberg,storybooks}=inputs();assert.equal(Object.keys(hallberg).length,9);assert.equal(Object.keys(storybooks).length,15);
 const p={credit:{License:'[CC-BY]',Text:'A',Language:'ar'}};
 const s='# العنوان\n\nقَالَ.\n\n##\n* License: [CC-BY]\n* Text: A\n* Language: ar';
 assert.deepEqual(storyBody(s,p),['قَالَ.']);assert.throws(()=>storyBody(s.replace('CC-BY]','CC-BY-NC]'),p));
});

test('source references are removed without inventing missing verses',()=>{
 assert.deepEqual(referencedBody('1:5\tقَالَ\n1:5\tأَجَابَ\n1:7\tذَهَبَ\n'),['قَالَ','أَجَابَ','ذَهَبَ']);
 assert.throws(()=>referencedBody('unreferenced text'));
 assert.throws(()=>referencedBody('1\ttext\tbad'));
});

test('deployment preflight blocks selection-biased sparse blank insertions',()=>{
 const t={};
 for(const group of ['a','b'])for(let n=0;n<40;n++)observe(t,group,'',{next:'َ',probability:.99},marks.indexOf('َ'),true);
 assert.ok(Object.keys(calibrate(t)).length>0);
 assert.deepEqual(deploymentPreflight(t),{});
 const nonblank={};
 for(const g of ['a','b']){
  for(let n=0;n<30;n++)observe(nonblank,g,'ِ',{next:'ُ',probability:.99},marks.indexOf('ُ'),true);
  for(let n=0;n<60;n++)observe(nonblank,g,'ِ',{next:'ُ',probability:.99},null,true);
 }
 assert.ok(Object.keys(calibrate(nonblank)).length>0);
 assert.deepEqual(deploymentPreflight(nonblank),{});
});
