import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { articleRows,unpackArticle } from "./article_model.mjs";
import { download } from "./download.mjs";
import { holdout } from "./prepare_model.mjs";
import { restore } from "./restore_model.mjs";
import { kitabPredictions,prosePredictions } from "./font_model.mjs";
import { sha,destinations,publish } from "./model_io.mjs";
import { recordEndings } from "./boundary_metrics.mjs";
import { prompts,consensus,scoreSpeech } from "./speech_metrics.mjs";

const [cache,file,output]=process.argv.slice(2);
if (process.argv.length!==5) throw Error("Expected CACHE ARTICLE_MODEL REPORT");
const paths=destinations([output]);
const bytes=readFileSync(file);
const {prior,narrow}=unpackArticle(bytes);
const {train,test}=await articleRows(cache);
const pin=JSON.parse(readFileSync(new URL("speech-input.json",import.meta.url)));
assert.equal(pin.role,"evaluation-only");
const raw=await download(cache,"nahw",pin);
const records=raw.trimEnd().split("\n").map(line=>JSON.parse(line));
const groups=prompts(records), selected=[];
const {counts}=holdout([...groups.keys()],[...train,...Object.values(test).flat()],s=>selected.push(s));
const report={model:sha(bytes),records:records.length,speakers:new Set(records.map(r=>r.speaker_id)).size,
  counts,sets:{},tolerant:{}};
const unchanged=(row,i,base)=>{
  const m=base.split(":");
  return {m,alt:m,diff:m.map(()=>0)};
};
const modes={
  kitab:[kitabPredictions,unchanged],retained:[prosePredictions,prior],
  retainedOnAlif:[prosePredictions,prior,undefined,"all",true],
  article:[prosePredictions,narrow],bracketed:[prosePredictions,narrow,kitabPredictions,"verse"],
  quoted:[prosePredictions,narrow,kitabPredictions,"all"]
};
const rendered={};
const source=selected.join("\n");
for (const [mode,args] of Object.entries(modes)) {
  const result=restore(source,...args);
  assert.equal(result.replace(/[ً-ْٰ]/gu,""),source);
  const lines=rendered[mode]=result.split("\n");
  for (const [i,sentence] of selected.entries()) {
    const speakers=groups.get(sentence);
    const gold=consensus(speakers);
    const set=speakers.size>=2?"multiple":"single";
    for (const [key,tolerant] of [["sets",false],["tolerant",true]]) {
      const scores=scoreSpeech(gold,lines[i],tolerant);
      const bucket=report[key][set]??={};
      const totals=bucket[mode]??={prompts:0};
      totals.prompts++;
      for (const [k,v] of Object.entries(scores)) totals[k]=(totals[k]??0)+v;
    }
  }
}
report.endings={};
for (const [i,sentence] of selected.entries()) {
  const speakers=groups.get(sentence);
  const set=speakers.size>=2?"multiple":"single";
  const outputs=Object.fromEntries(Object.keys(modes).map(mode=>[mode,rendered[mode][i]]));
  recordEndings(report.endings[set]??={},sentence,consensus(speakers),outputs);
}
for (const [set,bins] of Object.entries(report.endings)) {
  for (const [mode,score] of Object.entries(report.sets[set])) {
    const rows=Object.values(bins);
    assert.equal(rows.reduce((n,b)=>n+b.labeled,0),score.final);
    assert.equal(rows.reduce((n,b)=>n+b.modes[mode].hits,0),score.finalHits);
    for(const bin of rows) assert.equal(bin.words,bin.blank+bin.labeled+bin.disputed);
  }
}
// Generated wrappers check routing, not the speaker's intended punctuation.
const breaks=["\v","\f","\u0085","\u2028","\u2029"];
const cases=[];
for (const [i,s] of selected.entries()) {
  const a=rendered.article[i], k=rendered.kitab[i];
  const br=breaks[i%breaks.length];
  cases.push(
    ["«{"+s+"}»","«{"+k+"}»","«{"+a+"}»"],
    ["{«"+s+"»}","{«"+k+"»}","{«"+k+"»}"],
    ["«"+s+" {"+s+"}","«"+a+" {"+a+"}","«"+a+" {"+a+"}"],
    ["«"+s+br+"{"+s+"}","«"+a+br+"{"+k+"}","«"+a+br+"{"+k+"}"]
  );
}
for (const [column,mode] of [[1,"quoted"],[2,"bracketed"]]) {
  const out=restore(cases.map(c=>c[0]).join("\n"),...modes[mode]).split("\n");
  assert.equal(out.length,cases.length);
  cases.forEach((c,i)=>assert.equal(out[i],c[column],"Routing case "+i+" "+mode));
}
report.routingChecks=cases.length*2;
console.log(JSON.stringify(report));
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
