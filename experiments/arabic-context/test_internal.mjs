import test from 'node:test';
import assert from 'node:assert/strict';
import {features,eligible,baseline,lexicalKey,fitInternal,propose,observe,calibrate,choose,partial,K,bins} from './internal.mjs';
import {label} from './case_model.mjs';
const row=[{w:'كتب',m:['َ','َ','َ'],marked:true},{w:'الرجل',m:['','ّ','ُ','','ُ'],marked:true}];
const base='ُ:ِ:َ',vote={m:base.split(':'),diff:[0,0,0],alt:['َ','ُ','ِ']};
test('internal features mask all reference marks and are position dependent',()=>{
 const bare=row.map(x=>({w:x.w,m:[],marked:false}));
 assert.deepEqual(features(row,0,base,0),features(bare,0,base,0));
 assert.notDeepEqual(features(row,0,base,0),features(row,0,base,1));
 assert.equal(lexicalKey(row,0,base,0),lexicalKey(bare,0,base,0));
});
test('never edits last, bare, unsupported or accepted positions',()=>{
 assert.equal(eligible(vote,2),null);assert.equal(eligible(vote,-1),null);
 assert.equal(eligible({...vote,diff:[41,0,0]},0),null);
 assert.equal(eligible({...vote,m:['','ِ','َ']},0),null);
 assert.equal(eligible({...vote,m:['ّ','ِ','َ']},0),null);
 assert.deepEqual(baseline({...vote,diff:[41,0,21]}),['َ','ِ','ِ']);
});
test('deterministic fit and shadda preserved; one-author lexicon rejected',()=>{
 const x=features(row,0,base,0),key=lexicalKey(row,0,base,0),y=label('َ').id;
 const data=Array.from({length:32},(_,i)=>({x,key,y,author:i%2?'a':'b'}));
 const a=fitInternal(data,{epochs:2}),b=fitInternal(data,{epochs:2});
 assert.deepEqual(a.w,b.w);assert.equal(a.w.length,bins*K);assert.equal(a.lex[key].authors,2);
 assert.equal(Object.keys(fitInternal(data.map(d=>({...d,author:'a'})),{epochs:1}).lex).length,0);
 const q=propose(a,row,0,base,vote,0);assert.equal(q.lex.next,'َ');
 const v={m:['ُّ','ِ','َ'],alt:vote.alt,diff:vote.diff},special='ُّ:ِ:َ',model={w:a.w,lex:{[lexicalKey(row,0,special,0)]:{id:y,probability:1}}};
 assert.equal(propose(model,row,0,special,v,0).lex.next,'َّ');
 assert.deepEqual(propose(a,row,0,base,vote,2),{});
});
test('calibration requires multiple authors and counts missing marks as unknown',()=>{
 const t={};for(const author of ['a','b'])for(let i=0;i<15;i++)observe(t,author,'ُ','َ',{linear:{next:'َ',probability:.99}});
 for(let i=0;i<20;i++)observe(t,'a','ُ','',{linear:{next:'َ',probability:.99}});
 const p=calibrate(t);assert.equal(p.mode,'linear');assert.equal(p.counts.known,30);assert.equal(p.counts.edits,50);
 assert.equal(choose(p,'ُ',{linear:{next:'َ',probability:.99}}).next,'َ');
 assert.equal(choose(p,'ُ',{linear:{next:'َ',probability:.80}}),null);
 const single={};for(let i=0;i<50;i++)observe(single,'a','ُ','َ',{linear:{next:'َ',probability:1}});
 assert.deepEqual(calibrate(single).rules,{});
 const q=partial([{w:'كتب',m:['َ','','َ'],marked:true}],['َ:ِ:َ']);
 assert.equal(q.inner,1);assert.equal(q.innerErrors,0);assert.equal(q.exact,0);
});
