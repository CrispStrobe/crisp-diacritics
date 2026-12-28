import { readFileSync } from "node:fs";
import { articleRows,unpackArticle } from "./article_model.mjs";
import { chainTrial } from "./chain.mjs";
import { download } from "./download.mjs";
import { rows,parse,holdoutIndex } from "./prepare_model.mjs";
import { readerRows } from "./reader_rows.mjs";
import { sample } from "./paired.mjs";
import { prosePredictions } from "./font_model.mjs";
import { trainingExamples,fitCase,variants } from "./case_model.mjs";
import { scoreCases,choose,add,blank } from "./case_metrics.mjs";
import { sha } from "./model_io.mjs";
import assert from "node:assert/strict";

export async function buildCase(cache,blob){
  assert.equal(sha(blob),"9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90");
  const prior=chainTrial(unpackArticle(blob).prior,{reportingOnly:true});
  const manifest=JSON.parse(readFileSync(new URL("case-inputs.json",import.meta.url)));
  const all=Object.entries(manifest);
  const by=split=>all.filter(([,p])=>p.split===split);
  const authors=split=>new Set(by(split).map(([,p])=>p.author));
  const sourceFamilies=new Set([...by("train"),...by("dev")].map(([,p])=>p.family));
  for(const [id,p] of all){
    assert.match(p.pin,/^[0-9a-f]{40}$/u,id);assert.match(p.hash,/^[0-9a-f]{64}$/u,id);
    assert.ok(p.author&&p.family&&Number.isInteger(p.limit)&&p.limit>0,id);
    assert.equal(p.role,{train:"case-fit",dev:"case-calibration",test:"evaluation-only"}[p.split],id);
    if(p.split!=="test")assert.equal(p.licence,"CC-BY-4.0",id);
    for(const other of ["train","dev","test"].filter(s=>s!==p.split))assert.ok(!authors(other).has(p.author),id);
    if(p.split==="test"){
      assert.ok(!sourceFamilies.has(p.family),id);
      assert.ok(!["al-kulayni","al-mawardi"].includes(p.author),id);
    }
  }
  async function load(id,p){
    const text=await download(cache,id,p);
    if(p.format==="vpl")return text.split(/\r?\n/u).filter(Boolean).map(s=>{
      const m=/^[A-Z0-9]{3} \d+:\d+ (.+)$/u.exec(s);if(!m)throw Error("Verse layout: "+id);return m[1];
    });
    if(p.format==="tanzil"){
      const selected=text.split(/\r?\n/u).filter(s=>/^\d+\|\d+\|/u.test(s));
      assert.equal(selected.length,6236);return selected.map(s=>s.replace(/^\d+\|\d+\|/u,""));
    }
    return rows(text,p);
  }
  const old=await articleRows(cache);
  // Screen the added fit against the original model training and all calibration
  // records. No test corpus is loaded before the learned policy is selected.
  const blocked=holdoutIndex(old.train);
  const report={article:sha(blob),manifest:sha(readFileSync(new URL("case-inputs.json",import.meta.url))),fit:{},development:{},selection:null,test:{}};
  async function prepare(id,p){
    const lines=await load(id,p),reader=[];
    const selected=sample(lines,p.limit);
    const {kept,counts}=blocked.screen(selected,line=>reader.push(...readerRows(line)));
    blocked.add(kept);
    console.log(p.split,id,counts.kept,reader.reduce((n,r)=>n+r.length,0));
    return {reader,counts,lines};
  }
  const devData=[];
  for(const [id,p] of by("dev")){
    const {reader,counts,lines}=await prepare(id,p);
    blocked.add(lines.map(parse));
    const bases=prosePredictions(reader);
    devData.push({id,p,reader,counts,bases});
  }
  const trainData=[];
  for(const [id,p] of by("train")){
    const {reader,counts}=await prepare(id,p);
    const bases=prosePredictions(reader);
    trainData.push({id,p,reader,counts,bases});
  }
  const thresholds=[0,2,4,6,8,10,14,18,24,32,48,64];
  const weights={},dev={};
  for(const mode of variants){
    const examples=[],stats={};
    for(const {id,reader,bases,counts} of trainData){
      const t=trainingExamples(reader,bases,prior,mode);
      examples.push(...t.examples);
      stats[id]={counts,...t.stats};
    }
    const fitted=fitCase(examples);
    weights[mode]=fitted;
    report.fit[mode]={stats,bytes:fitted.byteLength,examples:examples.length,weights:sha(Buffer.from(fitted.buffer))};
    dev[mode]=Object.fromEntries(thresholds.map(t=>[t,{}]));
    const details={};
    for(const {id,p,reader,bases,counts} of devData){
      const scores=scoreCases(reader,bases,prior,fitted,mode,thresholds);
      details[id]={counts,scores};
      for(const t of thresholds)add(dev[mode][t][p.author]??=blank(),scores[t]);
    }
    report.development[mode]={authors:dev[mode],works:details};
    console.log("fit",mode,examples.length,"best",choose(dev,[...thresholds],[mode]));
    global.gc?.();
  }
  const selected=choose(dev,thresholds,variants);
  report.selection=selected;
  console.log("Selected from calibration only",selected);
  return {report,selected,weights,prior,prepare,test:by("test")};
}
