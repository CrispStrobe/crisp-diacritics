import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {articleRows,unpackArticle} from './article_model.mjs';
import {chainTrial} from './chain.mjs';
import {holdoutIndex} from './prepare_model.mjs';
import {morphInputs,prepareMorph} from './morph_data.mjs';
import {label} from './case_model.mjs';
import {sample} from './paired.mjs';
import {eligible,features,lexicalKey,fitInternal} from './internal.mjs';
import {destinations,publish,sha} from './model_io.mjs';
const [cache,articleFile,out,metadata]=process.argv.slice(2);
const paths=destinations([out,metadata]),article=readFileSync(articleFile);
assert.equal(sha(article),'9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90');
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
const blocked=holdoutIndex([]),groups={},works={};
for(const [id,p] of morphInputs().filter(([,p])=>p.split==='train')){
 const d=await prepareMorph(cache,id,p,blocked),g=groups[p.author]??=[],q=works[id]={words:d.bases.length,eligible:0,unknown:0,incomparable:0,labels:0,counts:d.counts};let k=0;
 for(const row of d.reader)for(let i=0;i<row.length;i++){const base=d.bases[k++],vote=prior(row,i,base);
   for(let j=0;j<vote.m.length-1;j++){const old=eligible(vote,j);if(!old)continue;q.eligible++;const gold=label(row[i].m[j]);if(!row[i].m[j]){q.unknown++;continue;}if(!gold||old.sh!==gold.sh){q.incomparable++;continue;}q.labels++;g.push({x:features(row,i,base,j),key:lexicalKey(row,i,base,j),y:gold.id,author:p.author});}
 }
 assert.equal(k,d.bases.length);console.log(id,q.labels);global.gc?.();
}
const examples=[],capped={};for(const [a,g] of Object.entries(groups)){const chosen=sample(g,15000);examples.push(...chosen);capped[a]={available:g.length,used:chosen.length};delete groups[a];}global.gc?.();
const model=fitInternal(examples),weights=Buffer.alloc(model.w.byteLength);model.w.forEach((v,i)=>weights.writeFloatLE(v,i*4));
const info={article:sha(article),manifest:sha(readFileSync(new URL('morph-inputs.json',import.meta.url))),works,capped,examples:examples.length,parameters:model.w.length,weightsSha256:sha(weights),history:model.history,lexicalEntries:Object.keys(model.lex).length};
const content=JSON.stringify({version:1,w:Array.from(model.w),lex:model.lex})+'\n';
publish(paths,[content,JSON.stringify({...info,modelSha256:sha(content)},null,2)+'\n']);console.log(info);
