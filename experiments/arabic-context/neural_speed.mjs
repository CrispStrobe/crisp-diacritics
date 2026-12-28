import { readFileSync } from "node:fs";
import { performance } from "node:perf_hooks";
import { unpackArticle } from "./article_model.mjs";
import { chainTrial } from "./chain.mjs";
import { caseGuess } from "./case_model.mjs";
import { loadNeural } from "./neural_model.mjs";
import { sha } from "./model_io.mjs";
import assert from "node:assert/strict";
if(process.argv.length!==6)throw Error("Expected ARTICLE NEURAL DEV_PREPARED LINEAR");
const [article,neural,dev,linear]=process.argv.slice(2).map(p=>readFileSync(p));
const prepared=JSON.parse(dev),spec=JSON.parse(neural);
assert.equal(sha(article),prepared.meta.article);
assert.equal(sha(linear),prepared.meta.linearSha256);
const w=Float32Array.from({length:linear.length/4},(_,i)=>linear.readFloatLE(i*4));
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true}),model=loadNeural(spec);
const items=[];
for(const d of prepared.dev){
  let index=0;
  for(const row of d.reader)for(let i=0;i<row.length;i++){
    const base=d.bases[index++];
    items.push({row,i,base,vote:prior(row,i,base)});
  }
}
function time(fn){
  let edits=0;
  for(const {row,i,base,vote} of items)fn(row,i,base,vote);
  const runs=[];
  for(let n=0;n<3;n++){
    const start=performance.now();
    edits=0;
    for(const {row,i,base,vote} of items)edits+=Number(!!fn(row,i,base,vote));
    runs.push(performance.now()-start);
  }
  runs.sort((a,b)=>a-b);
  return {ms:runs[1],wordsPerSecond:items.length*1000/runs[1],guesses:edits};
}
console.log(JSON.stringify({words:items.length,node:process.version,platform:process.platform,arch:process.arch,
  neural:time((r,i,b,v)=>model.guess(r,i,b,v)),
  linear:time((r,i,b,v)=>caseGuess(w,r,i,b,prior,"affix",v))},null,2));
