import { readFileSync } from "node:fs";
import { articleRows,unpackArticle } from "./article_model.mjs";
import { unpackCase } from "./case_io.mjs";
import { chainTrial } from "./chain.mjs";
import { caseTrial } from "./case_model.mjs";
import { scoreCases } from "./case_metrics.mjs";
import { parse,rows,holdoutIndex } from "./prepare_model.mjs";
import { download } from "./download.mjs";
import { readerRows } from "./reader_rows.mjs";
import { prosePredictions,kitabPredictions } from "./font_model.mjs";
import { paired } from "./paired.mjs";
import { sha,destinations,publish } from "./model_io.mjs";
import assert from "node:assert/strict";

if(process.argv.length!==6)throw Error("Expected CACHE ARTICLE_MODEL CASE_MODEL REPORT");
const [cache,articleFile,caseFile,output]=process.argv.slice(2),paths=destinations([output]);
const article=readFileSync(articleFile),model=readFileSync(caseFile),{w,policy}=unpackCase(model,article);
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
const trial=caseTrial(prior,w,policy.mode,policy.threshold);
const old=await articleRows(cache);
const blocked=holdoutIndex(old.train);
// Conservative independent check: exclude all added fit and calibration source
// rows (not just fitted samples). No extra references influence the model.
for(const [id,p] of Object.entries(JSON.parse(readFileSync(new URL("case-inputs.json",import.meta.url))))){
  if(!["train","dev"].includes(p.split))continue;
  const source=await download(cache,id,p);blocked.add(rows(source,p).map(parse));
  global.gc?.();
}
const manifest=JSON.parse(readFileSync(new URL("case-extra-inputs.json",import.meta.url)));
const identity=(row,i,base)=>{const m=base.split(":");return {m,alt:m,diff:m.map(()=>0)}};
const result={article:sha(article),case:sha(model),works:{}};
for(const [id,p] of Object.entries(manifest)){
  if(p.role!=="evaluation-only"||p.licence!=="CC-BY-SA-4.0")throw Error("Unexpected evaluation role");
  const source=await download(cache,id,p),reader=[];
  const {kept,counts}=blocked.screen(rows(source,p),line=>reader.push(...readerRows(line)));
  blocked.add(kept);
  const bases=prosePredictions(reader),kitab=kitabPredictions(reader);
  const metrics=scoreCases(reader,bases,prior,w,policy.mode,[policy.threshold])[policy.threshold];
  const whole=paired(reader,bases,prior,trial);
  assert.equal(whole.before,metrics.priorExact);assert.equal(whole.after,metrics.exact);
  result.works[id]={counts,metrics,kitab:paired(reader,kitab,identity,identity),prose:paired(reader,bases,identity,identity),whole};
}
publish(paths,[JSON.stringify(result,null,2)+"\n"]);
