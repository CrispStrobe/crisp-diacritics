import { readFileSync } from "node:fs";
import { performance } from "node:perf_hooks";
import { unpackArticle } from "./article_model.mjs";
import { unpackCase } from "./case_io.mjs";
import { chainTrial } from "./chain.mjs";
import { caseTrial } from "./case_model.mjs";
import { correction } from "./context_model.mjs";
import { download } from "./download.mjs";
import { rows } from "./prepare_model.mjs";
import { readerRows } from "./reader_rows.mjs";
import { sample } from "./paired.mjs";
import { prosePredictions } from "./font_model.mjs";

if(process.argv.length!==5)throw Error("Expected CACHE ARTICLE_MODEL CASE_MODEL");
const [cache,articleFile,caseFile]=process.argv.slice(2);
const article=readFileSync(articleFile),{w,policy}=unpackCase(readFileSync(caseFile),article);
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
const trial=caseTrial(prior,w,policy.mode,policy.threshold);
const input=JSON.parse(readFileSync(new URL("case-inputs.json",import.meta.url))).bukhari;
const raw=await download(cache,"bukhari",input);
const reader=sample(rows(raw,input),192).flatMap(line=>readerRows(line));
const base=prosePredictions(reader);
const time=fn=>{
  let index=0,checksum=0,t=performance.now();
  for(const row of reader)for(let i=0;i<row.length;i++)checksum+=correction(fn,row,i,base[index++]).length;
  return {ms:performance.now()-t,checksum};
};
for(const fn of [prior,trial])time(fn);
const results={reporting:[],case:[]};
for(let i=0;i<5;i++){
  // Alternate order to reduce thermal and warm-up bias.
  const order=i%2?[[trial,"case"],[prior,"reporting"]]:[[prior,"reporting"],[trial,"case"]];
  for(const [fn,key] of order)results[key].push(time(fn).ms);
}
console.log(JSON.stringify({words:base.length,ms:results,median:Object.fromEntries(Object.entries(results).map(([k,v])=>[k,v.sort((a,b)=>a-b)[2]]))},null,2));
