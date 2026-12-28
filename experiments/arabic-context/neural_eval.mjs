import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { articleRows,unpackArticle } from "./article_model.mjs";
import { chainTrial } from "./chain.mjs";
import { parse,holdoutIndex } from "./prepare_model.mjs";
import { loadNeural } from "./neural_model.mjs";
import { inputs,sourceLines,makeReader,manifestURL } from "./neural_data.mjs";
import { policies,diagnostics,scoreNeural,chooseNeural } from "./neural_metrics.mjs";
import { add } from "./case_metrics.mjs";
import { kitabPredictions } from "./font_model.mjs";
import { paired } from "./paired.mjs";
import { unpackCase } from "./case_io.mjs";
import { sha,destinations,publish } from "./model_io.mjs";
import { gzipSync } from "node:zlib";

if(process.argv.length!==9)throw Error("Expected CACHE ARTICLE TRAINED_NEURAL DEV_PREPARED LINEAR OLD_CASE REPORT");
const [cache,file,neuralFile,devFile,linearFile,oldFile,output]=process.argv.slice(2);
const paths=destinations([output]),article=readFileSync(file);
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
const {meta,dev}=JSON.parse(readFileSync(devFile)),bytes=readFileSync(neuralFile),spec=JSON.parse(bytes);
assert.equal(meta.article,sha(article));assert.equal(meta.manifest,sha(readFileSync(manifestURL)));
const model=loadNeural(spec),linearRaw=readFileSync(linearFile);
assert.equal(sha(linearRaw),meta.linearSha256);assert.equal(linearRaw.length,4*(1<<15)*7);
const linear=Float32Array.from({length:linearRaw.length/4},(_,i)=>linearRaw.readFloatLE(i*4));
assert.ok(linear.every(Number.isFinite));
const oldBytes=readFileSync(oldFile);
assert.equal(sha(oldBytes),"79ee197e503b8e994c4ed4ed9585e332cd3a758871236b948152762a5104df72");
const oldCase=unpackCase(oldBytes,article);
const report={...meta,model:{sha256:sha(bytes),bytes:bytes.length,gzipBytes:gzipSync(bytes).length,
  parameters:spec.parameters,trainSha256:spec.trainSha256,examples:spec.examples,numpy:spec.numpy,epochs:spec.epochs},
  previousCase:{sha256:sha(oldBytes),policy:oldCase.policy},development:{},selection:null,test:{},families:{}};
const byAuthor={};
for(const d of dev){
  const scores=scoreNeural(d.reader,d.bases,prior,model,linear,policies);
  report.development[d.id]={author:d.author,counts:d.counts,scores};
  const a=byAuthor[d.author]??={};
  for(const [id,q] of Object.entries(scores))add(a[id]??={},q);
}
report.selection=chooseNeural(byAuthor);
console.log("Selected from calibration only:",JSON.stringify(report.selection));
const ps=policies.filter(p=>diagnostics.includes(p.id)||p.id===report.selection?.policy.id);
report.testPolicies=ps;
// The test reserve is not loaded until all policy selection is finished.
const all=inputs(),old=await articleRows(cache),blocked=holdoutIndex(old.train);
const seen=new Set();
for(const [id,p] of [...all.filter(([,p])=>p.split!=="test"),
  ...Object.entries(JSON.parse(readFileSync(new URL("case-inputs.json",import.meta.url)))).filter(([,p])=>p.split!=="test")]){
  if(seen.has(p.hash))continue;
  seen.add(p.hash);
  blocked.add((await sourceLines(cache,id,p)).map(parse));
}
const identity=(row,i,base)=>{const m=base.split(":");return {m,alt:m,diff:m.map(()=>0)}};
for(const [id,p] of all.filter(([,p])=>p.split==="test")){
  const {reader,bases,counts}=makeReader(await sourceLines(cache,id,p),p,blocked);
  const scores=scoreNeural(reader,bases,prior,model,linear,ps,oldCase);
  const kitab=paired(reader,kitabPredictions(reader),identity,identity);
  const prose=paired(reader,bases,identity,identity);
  for(const q of Object.values(scores))assert.equal(q.marked,prose.marked);
  report.test[id]={author:p.author,family:p.family,counts,scores,kitab,prose};
  const f=report.families[p.family]??={scores:{},kitab:{},prose:{}};
  add(f.kitab,kitab);add(f.prose,prose);
  for(const [k,q] of Object.entries(scores))add(f.scores[k]??={},q);
  console.log("test",id,prose.marked,Object.fromEntries(Object.entries(scores).map(([k,q])=>[k,q.exact-q.priorExact])));
  global.gc?.();
}
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
