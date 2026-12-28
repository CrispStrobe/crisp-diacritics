import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { articleRows,unpackArticle } from "./article_model.mjs";
import { chainTrial } from "./chain.mjs";
import { parse,holdoutIndex } from "./prepare_model.mjs";
import { label,candidate,caseFeatures,fitCase } from "./case_model.mjs";
import { dimensions,neuralFeatures } from "./neural_features.mjs";
import { inputs,sourceLines,makeReader,manifestURL } from "./neural_data.mjs";
import { sample } from "./paired.mjs";
import { sha,destinations,publish } from "./model_io.mjs";

if(process.argv.length!==7)throw Error("Expected CACHE ARTICLE TRAIN_FEATURES DEV_REPORT LINEAR_WEIGHTS");
const [cache,file,featuresFile,devFile,linearFile]=process.argv.slice(2);
const paths=destinations([featuresFile,devFile,linearFile]);
const article=readFileSync(file),articleHash=sha(article);
assert.equal(articleHash,"9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90");
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
const all=inputs(),old=await articleRows(cache);
// Reuse the prior's original training authors only as training, not dev/test.
// No new fit label comes from a calibration source or eight-word quotation.
const devBlock=holdoutIndex(old.train),fitBlock=holdoutIndex([]);
const dev=[];
for(const [id,p] of all.filter(([,p])=>p.split==="dev")){
  const lines=await sourceLines(cache,id,p),d=makeReader(lines,p,devBlock);
  fitBlock.add(lines.map(parse));
  dev.push({id,author:p.author,family:p.family,...d});
  console.log("dev",id,d.counts.kept,d.bases.length);
}
const groups={},fit={};
for(const [id,p] of all.filter(([,p])=>p.split==="train")){
  const lines=await sourceLines(cache,id,p),{reader,bases,counts}=makeReader(lines,p,fitBlock);
  const stats={counts,words:0,eligible:0,unknown:0,incomparable:0,labels:0};
  const g=groups[p.author]??=[];let index=0;
  for(const row of reader)for(let i=0;i<row.length;i++){
    const base=bases[index++],c=candidate(row,i,base,prior);stats.words++;
    if(!c)continue;
    stats.eligible++;
    const mark=row[i].m.at(-1),gold=label(mark);
    if(!mark){stats.unknown++;continue;}
    if(!gold||gold.sh!==c.sh){stats.incomparable++;continue;}
    stats.labels++;
    g.push({...neuralFeatures(row,i,base),y:gold.id,linear:caseFeatures(row,i,base,"affix")});
  }
  assert.equal(index,bases.length);fit[id]=stats;
  console.log("fit",id,stats.words,stats.labels);
  global.gc?.();
}
const capped={},linear=[],train=[];
for(const [author,g] of Object.entries(groups)){
  const selected=sample(g,12000);capped[author]={available:g.length,used:selected.length};
  for(const {linear:x,...features} of selected){linear.push({x,y:features.y});train.push({...features,author});}
}
const weights=fitCase(linear),raw=Buffer.alloc(weights.byteLength);
weights.forEach((v,i)=>raw.writeFloatLE(v,4*i));
const meta={article:articleHash,manifest:sha(readFileSync(manifestURL)),fit,capped,linearSha256:sha(raw),dimensions};
publish(paths,[JSON.stringify({dimensions,train})+"\n",JSON.stringify({meta,dev})+"\n",raw]);
console.log("Prepared",train.length,capped);
