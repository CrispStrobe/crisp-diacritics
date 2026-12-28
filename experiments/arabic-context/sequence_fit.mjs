import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {unpackArticle} from './article_model.mjs';
import {chainTrial} from './chain.mjs';
import {holdoutIndex} from './prepare_model.mjs';
import {morphInputs,prepareMorph,tierA} from './morph_data.mjs';
import {label} from './case_model.mjs';
import {eligiblePosition,sequenceFeatures,sequenceDimensions} from './sequence.mjs';
import {destinations,publish,sha} from './model_io.mjs';
const [cache,articleFile,out,metadata,keptFile]=process.argv.slice(2);
const paths=destinations([out,metadata,keptFile]),article=readFileSync(articleFile);
assert.equal(sha(article),'9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90');
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true}),registry=readFileSync(new URL('sequence-inputs.json',import.meta.url));
const all=Object.entries(JSON.parse(registry));
const oldAuthors=new Set(['case','neural','morph','hierarchical','internal'].flatMap(x=>Object.values(JSON.parse(readFileSync(new URL(x+'-inputs.json',import.meta.url)))).map(p=>p.author)));
for(const [id,p] of all){assert.ok(!oldAuthors.has(p.author),id);assert.ok(tierA.has(p.licence),id);}
const blocked=holdoutIndex([]),groups={},works={},fitRows=[];
let seed=20261228;
function reservoir(author,head,x,y){
 const g=(groups[author]??={})[head]??={available:0,examples:[]};
 const cap=head==='inner'?12000:8000;g.available++;
 // Uniform reservoir per author and head; deterministic seed.
 let index=g.examples.length;
 if(index>=cap){seed=(Math.imul(seed,1664525)+1013904223)>>>0;index=seed%g.available;if(index>=cap)return;}
 g.examples[index]={...x(),y,author};
}
for(const [id,p] of [...morphInputs().filter(([,p])=>p.split==='train'),...all.filter(([,p])=>p.split==='train')]){
 const d=await prepareMorph(cache,id,p,blocked),q=works[id]={words:d.bases.length,inner:0,final:0,unknown:0,incomparable:0,counts:d.counts};fitRows.push(...d.kept);let k=0;
 for(const row of d.reader)for(let i=0;i<row.length;i++){
  const base=d.bases[k++],v=prior(row,i,base);
  for(let j=0;j<v.m.length;j++){const old=eligiblePosition(v,j);if(!old)continue;
   const gold=label(row[i].m[j]);if(!row[i].m[j]){q.unknown++;continue;}
   if(!gold||old.sh!==gold.sh){q.incomparable++;continue;}
   const head=j===v.m.length-1?'final':'inner';q[head]++;
   reservoir(p.author,head,()=>sequenceFeatures(row,i,base,j),gold.id);
  }
 }
 assert.equal(k,d.bases.length);console.log(id,q.inner,q.final);global.gc?.();
}
const train=[],capped={};for(const [a,heads] of Object.entries(groups)){capped[a]={};for(const [head,g] of Object.entries(heads)){train.push(...g.examples);capped[a][head]={available:g.available,used:g.examples.length};}}
const data=JSON.stringify({dimensions:sequenceDimensions,train})+'\n';
const meta={article:sha(article),manifest:sha(registry),morphManifest:sha(readFileSync(new URL('morph-inputs.json',import.meta.url))),works,capped,examples:train.length,fitSha256:sha(data),dimensions:sequenceDimensions};
publish(paths,[data,JSON.stringify(meta,null,2)+'\n',JSON.stringify(fitRows)+'\n']);console.log('Prepared',train.length);
