import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { gzipSync } from "node:zlib";
import { articleRows,unpackArticle } from "./article_model.mjs";
import { chainTrial } from "./chain.mjs";
import { holdoutIndex,parse } from "./prepare_model.mjs";
import { sourceLines } from "./neural_data.mjs";
import { morphInputs,morphManifest,prepareMorph } from "./morph_data.mjs";
import { morphDimensions,morphFeatures } from "./morph_features.mjs";
import { loadNeural } from "./neural_model.mjs";
import { unpackCase } from "./case_io.mjs";
import { sha,destinations,publish } from "./model_io.mjs";
import { calibrateWork,scoreMorph } from "./morph_score.mjs";
import { fitTransitions,passesValidation,addStats } from "./transition_calibration.mjs";
import { paired,sample } from "./paired.mjs";
import { kitabPredictions } from "./font_model.mjs";
import { q8Local,q8Hashes } from "./q8_local.mjs";

if(process.argv.length!==12)throw Error("CACHE ARTICLE NARROW_MODEL MORPH_MODEL OLD_NEURAL OLD_CASE DEV LINEAR META REPORT");
const [cache,file,nf,mf,onf,ocf,df,lf,jf,out]=process.argv.slice(2);
const paths=destinations([out]),article=readFileSync(file),meta=JSON.parse(readFileSync(jf));
assert.equal(sha(article),meta.article);assert.equal(meta.manifest,sha(readFileSync(morphManifest)));
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
const {dev,fitRows}=JSON.parse(readFileSync(df)),raw=readFileSync(lf);
assert.equal(sha(raw),meta.linearSha256);assert.equal(raw.length,4*7*(1<<15));
const linear=Float32Array.from({length:raw.length/4},(_,i)=>raw.readFloatLE(i*4));
assert.ok(linear.every(Number.isFinite));
const specs={},readModel=(key,path,options)=>{
  const bytes=readFileSync(path),spec=JSON.parse(bytes);
  specs[key]={sha256:sha(bytes),params:spec.parameters,rawWeightBytes:spec.parameters*4,
    gzipBytes:gzipSync(bytes).length,trainSha256:spec.trainSha256,examples:spec.examples,numpy:spec.numpy,epochs:spec.epochs};
  return loadNeural(spec,options);
};
const oldCaseBytes=readFileSync(ocf);
assert.equal(sha(oldCaseBytes),"79ee197e503b8e994c4ed4ed9585e332cd3a758871236b948152762a5104df72");
const models={narrow:readModel("narrow",nf),morph:readModel("morph",mf,{dims:morphDimensions,features:morphFeatures}),
  oldNeural:readModel("oldNeural",onf),linear,oldCase:unpackCase(oldCaseBytes,article)};
const oldReport=JSON.parse(readFileSync(new URL("neural-results.json",import.meta.url)));
assert.equal(specs.oldNeural.sha256,oldReport.model.sha256);
assert.equal(specs.narrow.examples,specs.morph.examples);
assert.equal(specs.morph.examples,Object.values(meta.capped).reduce((s,c)=>s+c.used,0));
const report={...meta,models:specs,oldCase:{sha256:sha(oldCaseBytes),policy:models.oldCase.policy},
  calibration:{},validation:{},test:{},families:{},q8:{hashes:q8Hashes,rowsPerWork:32,chunkChars:512}};
const table={};
// The transition support and thresholds are learned before opening the
// validation scores or test files. All cal/val sources are Tier A.
for(const d of dev.filter(d=>d.split==="calibrate"))calibrateWork(d.reader,d.bases,models,prior,d.author,table);
const {candidate,candidates}=fitTransitions(table);
report.calibration={candidate,candidates,grid:table};
console.log("Selected from calibration",JSON.stringify(candidate&&{arm:candidate.arm,rules:Object.fromEntries(Object.entries(candidate.rules).map(([k,v])=>[k,v.cut])),counts:candidate.counts}));
const byAuthor={};
for(const d of dev){
  const scores=scoreMorph(d.reader,d.bases,models,prior,candidate);
  const item={author:d.author,counts:d.counts,scores};
  if(d.split==="calibrate"){(report.calibration.works??={})[d.id]=item;continue;}
  report.validation[d.id]=item;
  addStats(byAuthor[d.author]??={},scores.transition);
}
report.validationGate=passesValidation(byAuthor);
console.log("Independent validation",JSON.stringify(report.validationGate));
const old=await articleRows(cache),blocked=holdoutIndex(old.train);
blocked.add(fitRows);for(const d of dev)blocked.add(d.kept);
// To compare the frozen arms fairly, exclude prior learned models' full
// train/dev source rows too. Current fit/dev exclusion uses actual selected
// rows (the data the new arms could observe), not every passage in a book.
const seen=new Set();
for(const name of ["case-inputs.json","neural-inputs.json"]){
  const r=JSON.parse(readFileSync(new URL(name,import.meta.url)));
  for(const [id,p] of Object.entries(r).filter(([,p])=>p.split!=="test")){
    if(seen.has(p.hash))continue;seen.add(p.hash);
    blocked.add((await sourceLines(cache,id,p)).map(parse));
  }
}
const identity=(r,i,b)=>{const m=b.split(":");return {m,alt:m,diff:m.map(()=>0)}};
const q8=await q8Local();
const all=morphInputs();
for(const [id,p] of all.filter(([,p])=>p.split==="test")){
  const {reader,bases,counts}=await prepareMorph(cache,id,p,blocked,{fresh:true});
  const scores=scoreMorph(reader,bases,models,prior,candidate),kb=kitabPredictions(reader);
  const kitab=paired(reader,kb,identity,identity),prose=paired(reader,bases,identity,identity);
  assert.equal(scores.transition.marked,prose.marked);
  // Fixed paired Q8 subsample (no policy selection on it). Use the same
  // reader groups, reject any Q8 alignment failure from every paired arm.
  let offset=0;
  const indexed=reader.map(r=>{const b=bases.slice(offset,offset+r.length),k=kb.slice(offset,offset+r.length);offset+=r.length;return {r,b,k};});
  const selected=sample(indexed,32),sub=[],sb=[],sk=[],sq=[];
  let failed=0,failedWords=0;
  for(const {r,b,k} of selected){
    const q=q8(r);
    if(!q){failed++;failedWords+=r.length;continue;}
    sub.push(r);sb.push(...b);sk.push(...k);sq.push(...q);
  }
  const q8scores={rows:selected.length,aligned:sub.length,failed,failedWords,
    kitab:paired(sub,sk,identity,identity),prose:paired(sub,sb,identity,identity),
    q8:paired(sub,sq,identity,identity),learned:scoreMorph(sub,sb,models,prior,candidate)};
  report.test[id]={author:p.author,family:p.family,counts,scores,kitab,prose,q8:q8scores};
  const f=report.families[p.family]??={scores:{},kitab:{},prose:{}};
  addStats(f.kitab,kitab);addStats(f.prose,prose);
  for(const [k,q] of Object.entries(scores))addStats(f.scores[k]??={},q);
  console.log("test",id,prose.marked,Object.fromEntries(Object.entries(scores).map(([k,q])=>[k,q.exact-q.priorExact])),"q8",q8scores.q8.marked);global.gc?.();
}
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
