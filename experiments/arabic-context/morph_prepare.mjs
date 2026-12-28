import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { articleRows,unpackArticle } from "./article_model.mjs";
import { chainTrial } from "./chain.mjs";
import { holdoutIndex } from "./prepare_model.mjs";
import { label,candidate,caseFeatures,fitCase } from "./case_model.mjs";
import { neuralFeatures,dimensions } from "./neural_features.mjs";
import { morphFeatures,morphDimensions } from "./morph_features.mjs";
import { morphInputs,morphManifest,prepareMorph } from "./morph_data.mjs";
import { sample } from "./paired.mjs";
import { sha,destinations,publish } from "./model_io.mjs";
if(process.argv.length!==9)throw Error("CACHE ARTICLE NARROW_FEATURES MORPH_FEATURES DEV LINEAR METADATA");
const [cache,file,nf,mf,df,lf,jf]=process.argv.slice(2);
const paths=destinations([nf,mf,df,lf,jf]),article=readFileSync(file);
assert.equal(sha(article),"9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90");
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
const all=morphInputs(),old=await articleRows(cache);
// Fit first, with no calibration or validation reference labels loaded.
const trainBlock=holdoutIndex([]),groups={},fit={},fitRows=[];
for(const [id,p] of all.filter(([,p])=>p.split==="train")){
  const {reader,bases,counts,kept}=await prepareMorph(cache,id,p,trainBlock);
  fitRows.push(...kept);
  const stats={counts,words:0,eligible:0,unknown:0,incomparable:0,labels:0},g=groups[p.author]??=[];
  let index=0;
  for(const row of reader)for(let i=0;i<row.length;i++){
    const base=bases[index++],c=candidate(row,i,base,prior);stats.words++;
    if(!c)continue;
    stats.eligible++;
    const mark=row[i].m.at(-1),gold=label(mark);
    if(!mark){stats.unknown++;continue;}
    if(!gold||gold.sh!==c.sh){stats.incomparable++;continue;}
    stats.labels++;
    g.push({n:neuralFeatures(row,i,base),m:morphFeatures(row,i,base),l:caseFeatures(row,i,base,"affix"),y:gold.id});
  }
  assert.equal(index,bases.length);fit[id]=stats;
  console.log("fit",id,stats.words,stats.labels);global.gc?.();
}
const capped={},linear=[],narrow=[],morph=[];
for(const [author,g] of Object.entries(groups)){
  const chosen=sample(g,15000);capped[author]={available:g.length,used:chosen.length};
  for(const {n,m,l,y} of chosen){
    narrow.push({...n,y,author});morph.push({...m,y,author});linear.push({x:l,y});
  }
}
const w=fitCase(linear),raw=Buffer.alloc(w.byteLength);w.forEach((v,i)=>raw.writeFloatLE(v,4*i));
const meta={article:sha(article),manifest:sha(readFileSync(morphManifest)),fit,capped,linearSha256:sha(raw),dimensions,morphDimensions};
const devBlock=holdoutIndex(old.train);devBlock.add(fitRows);
const dev=[];
for(const split of ["calibrate","validate"]){
  for(const [id,p] of all.filter(([,p])=>p.split===split)){
    const {reader,bases,counts,kept}=await prepareMorph(cache,id,p,devBlock);
    dev.push({id,author:p.author,family:p.family,split,reader,bases,counts,kept});
    console.log(split,id,bases.length);global.gc?.();
  }
}
// The prepared labels and rows are local artifacts, never committed.
publish(paths,[JSON.stringify({dimensions,train:narrow})+"\n",JSON.stringify({dimensions:morphDimensions,train:morph})+"\n",
  JSON.stringify({dev,fitRows})+"\n",raw,JSON.stringify(meta)+"\n"]);
console.log("Prepared",morph.length,capped);
