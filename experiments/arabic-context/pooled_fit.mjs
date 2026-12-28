import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {unpackArticle,articleRows} from './article_model.mjs';
import {chainTrial} from './chain.mjs';
import {holdoutIndex} from './prepare_model.mjs';
import {morphInputs,prepareMorph,tierA} from './morph_data.mjs';
import {dims,features,target} from './dense_joint.mjs';
import {registry,inputs,prepare} from './dense_data.mjs';
import {sha,destinations,publish} from './model_io.mjs';

// Fixed pre-evaluation design: retain the same joint classes but represent
// classical author groups explicitly, and cap ALL modern translations as
// one connected editorial group. No validation/test text enters fitting.
const [cache,af,out,meta,keep]=process.argv.slice(2),paths=destinations([out,meta,keep]);
const article=readFileSync(af);assert.equal(sha(article),'9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90');
const blocked=holdoutIndex((await articleRows(cache)).train);
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
const morph=readFileSync(new URL('morph-inputs.json',import.meta.url));
const sequence=readFileSync(new URL('sequence-inputs.json',import.meta.url));
const classical=[...morphInputs().filter(([,p])=>p.split==='train'),...Object.entries(JSON.parse(sequence)).filter(([,p])=>p.split==='train')];
const groups=new Map(),counts={},kept=[];
let seed=20261229;
function collect(id,d,group,allowWeak){
 const stats={words:d.bases.length,known:0,weak:0,unknown:0,counts:d.counts};let k=0;
 for(const row of d.reader)for(let i=0;i<row.length;i++){
  const base=d.bases[k++],v=prior(row,i,base);
  for(let j=0;j<v.m.length;j++){
    const y=target(row[i],j,allowWeak);if(y===null){stats.unknown++;continue;}
    stats.known++;stats.weak+=Number(y===0);
    const head=j===v.m.length-1?'final':'inner',key=group+'|'+head+'|'+y;
    const b=groups.get(key)??{group,head,y,n:0,rows:[]};groups.set(key,b);b.n++;
    const cap=group==='hindawi-translation-connected'?1200:1400;
    let x=b.rows.length;
    if(x>=cap){seed=(Math.imul(seed,1664525)+1013904223)>>>0;x=seed%b.n;if(x>=cap)continue;}
    b.rows[x]={...features(row,i,base,j),y,author:group};
  }
 }
 assert.equal(k,d.bases.length);counts[id]={...stats,group};kept.push(...d.kept);console.log(id,stats);global.gc?.();
}
for(const [id,p] of classical){
 assert.ok(tierA.has(p.licence));const d=await prepareMorph(cache,id,p,blocked);
 collect(id,d,p.author,false);
}
for(const [id,p] of Object.entries(inputs().hallberg).filter(([,p])=>p.split==='fit')){
 const d=prepare(cache,p,blocked,{denseOnly:true});
 collect(id,d,'hindawi-translation-connected',true);
}
const train=[...groups.values()].flatMap(b=>b.rows);
const data=JSON.stringify({dimensions:dims,train})+'\n';
publish(paths,[data,JSON.stringify({registry:sha(registry),article:sha(article),morphManifest:sha(morph),sequenceManifest:sha(sequence),fitSha256:sha(data),examples:train.length,counts,groups:Object.fromEntries([...groups].map(([key,b])=>[key,{available:b.n,used:b.rows.length}]))},null,2)+'\n',JSON.stringify(kept)+'\n']);
console.log('Prepared pooled',train.length);
