import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {unpackArticle} from './article_model.mjs';
import {chainTrial} from './chain.mjs';
import {morphDimensions,morphFeatures} from './morph_features.mjs';
import {loadNeural} from './neural_model.mjs';
import {baseline,eligible,propose,choose} from './internal.mjs';
import {sha} from './model_io.mjs';

export function frozenCombined(article,wide,internal){
 assert.equal(sha(article),'9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90');
 const old=JSON.parse(readFileSync(new URL('morph-results.json',import.meta.url)));
 const oldInner=JSON.parse(readFileSync(new URL('internal-results.json',import.meta.url)));
 assert.equal(sha(wide),old.models.morph.sha256);
 assert.equal(sha(internal),oldInner.fit.modelSha256);
 const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
 const ending=loadNeural(JSON.parse(wide),{dims:morphDimensions,features:morphFeatures});
 const im=JSON.parse(internal);im.w=Float32Array.from(im.w);
 return (row,i,base)=>{
   const v=prior(row,i,base),before=baseline(v),e=ending.guess(row,i,base,v),prev=before.slice();
   if(e?.probability>=.95)prev[prev.length-1]=e.next;
   for(let j=0;j<v.m.length-1;j++)if(eligible(v,j)){
      const q=choose(oldInner.policy,before[j],propose(im,row,i,base,v,j));if(q)prev[j]=q.next;
   }
   return {v,before,prev};
 };
}
