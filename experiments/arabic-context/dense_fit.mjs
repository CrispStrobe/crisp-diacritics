import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {unpackArticle,articleRows} from './article_model.mjs';
import {chainTrial} from './chain.mjs';
import {holdoutIndex} from './prepare_model.mjs';
import {dims,features,target} from './dense_joint.mjs';
import {registry,inputs,prepare} from './dense_data.mjs';
import {sha,destinations,publish} from './model_io.mjs';
const [cache,af,output,meta,keep]=process.argv.slice(2),paths=destinations([output,meta,keep]);
const article=readFileSync(af);assert.equal(sha(article),'9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90');
const blocked=holdoutIndex((await articleRows(cache)).train);
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
const {hallberg}=inputs(),train=[],counts={},kept=[];
let seed=20261228;
for(const [id,p] of Object.entries(hallberg).filter(([,p])=>p.split==='fit')){
 const d=prepare(cache,p,blocked,{denseOnly:true}),byClass=new Map(),stats={words:d.bases.length,known:0,heuristicBlank:0,unknown:0,counts:d.counts};let k=0;
 for(const row of d.reader)for(let i=0;i<row.length;i++){
  const base=d.bases[k++],v=prior(row,i,base);
  for(let j=0;j<v.m.length;j++){
   const y=target(row[i],j,true);if(y===null){stats.unknown++;continue;}
   stats.known++;stats.heuristicBlank+=Number(y===0);
   const bucket=byClass.get(y)??{n:0,list:[]};byClass.set(y,bucket);bucket.n++;
   const cap=4000; let x=bucket.list.length;
   if(x>=cap){seed=(Math.imul(seed,1664525)+1013904223)>>>0;x=seed%bucket.n;if(x>=cap)continue;}
   bucket.list[x]={...features(row,i,base,j),y,author:p.author};
  }
 }
 assert.equal(k,d.bases.length);counts[id]={...stats,used:[...byClass.values()].reduce((a,b)=>a+b.list.length,0),classCounts:Object.fromEntries([...byClass].map(([y,b])=>[y,{available:b.n,used:b.list.length}]))};
 for(const b of byClass.values())train.push(...b.list);kept.push(...d.kept);console.log(id,counts[id]);global.gc?.();
}
const data=JSON.stringify({dimensions:dims,train})+'\n';
publish(paths,[data,JSON.stringify({registry:sha(registry),article:sha(article),fitSha256:sha(data),examples:train.length,counts},null,2)+'\n',JSON.stringify(kept)+'\n']);
console.log('Prepared',train.length);
