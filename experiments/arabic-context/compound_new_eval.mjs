import { readFileSync } from "node:fs";
import { articleRows,unpackArticle } from "./article_model.mjs";
import { prosePredictions,kitabPredictions } from "./font_model.mjs";
import { readerRows } from "./reader_rows.mjs";
import { rows,parse,holdoutIndex } from "./prepare_model.mjs";
import { download } from "./download.mjs";
import { sample,paired } from "./paired.mjs";
import { chainTrial } from "./chain.mjs";
import { abdMarker,compoundTrial } from "./compound.mjs";
import { compoundNames,auditCompound } from "./compound_audit.mjs";
import { destinations,publish,sha } from "./model_io.mjs";

const [cache,file,output]=process.argv.slice(2);
if(process.argv.length!==5)throw Error("Expected CACHE ARTICLE_MODEL REPORT");
const paths=destinations([output]),blob=readFileSync(file);
const {prior}=unpackArticle(blob), reporting=chainTrial(prior,{reportingOnly:true}),trial=compoundTrial(reporting);
const {train,test}=await articleRows(cache);
const blocked=holdoutIndex([...train,...Object.values(test).flat()]),known=compoundNames(train);
const manifest=JSON.parse(readFileSync(new URL("compound-tier-b-inputs.json",import.meta.url)));
const report={model:sha(blob),trainingPairs:known.size,works:{}};
const identity=(row,i,base)=>{const m=base.split(":");return {m,alt:m,diff:m.map(()=>0)};};
const selections=[];
for(const [id,p] of Object.entries(manifest)){
  if(p.role!=="evaluation-only" || p.licence!=="GPL-2.0-only")throw Error("Unexpected role");
  if(!/^[a-f0-9]{40}$/u.test(p.pin))throw Error("Missing immutable source pin");
  const source=await download(cache,id,p);
  const lines=rows(source,p);
  if(lines.length!==p.rows)throw Error("Source row count mismatch");
  const broad=sample(lines,p.limit),old=new Set(broad);
  const target=lines.filter(line=>!old.has(line)&&/[وف]?(?:حدثنا|حدثني|أخبرنا|أخبرني)\s+عبد\s+ال[^\s]+\s+(?:ابن|بن)\s/u.test(line.replace(/[ً-ْٰ]/gu,"")))
    .filter(line=>readerRows(line).some(r=>r.some((_,i)=>abdMarker(r,i))));
  selections.push([id,broad,sample(target,192),target.length]);
}
for(const [id,broad,target,eligible] of selections){
  const reader=[];
  const {kept,counts}=blocked.screen(broad,line=>reader.push(...readerRows(line)));
  blocked.add(kept);
  const info={broad:{counts},target:{eligible}};
  if(reader.length){
    const base=prosePredictions(reader),kitab=kitabPredictions(reader);
    info.broad.kitab=paired(reader,kitab,identity,identity);
    info.broad.prose=paired(reader,base,identity,identity);
    info.broad.retained=paired(reader,base,prior,prior);
    info.broad.reporting=paired(reader,base,prior,reporting);
    info.broad.compound=paired(reader,base,reporting,trial);
  }
  report.works[id]=info;
}
// Prevent target records overlapping any of the representative selections,
// including rows already rejected by the overlap screen.
for(const [,broad] of selections)for(const line of broad)blocked.add([parse(line)]);
for(const [id,,target] of selections){
  const reader=[];
  const {kept,counts}=blocked.screen(target,line=>reader.push(...readerRows(line).filter(r=>r.some((_,i)=>abdMarker(r,i)))));
  blocked.add(kept);
  const info=report.works[id].target;
  info.counts=counts;
  if(reader.length){
    const base=prosePredictions(reader);
    info.metrics=paired(reader,base,reporting,trial);
    info.bins=auditCompound(reader,base,reporting,trial,known);
    if(info.metrics.addedMarks||info.metrics.removedMarks)throw Error("Mark count changed");
  }
  console.log(id,report.works[id].broad.counts.kept,counts.kept,info.bins?.all?.raw);
  global.gc?.();
}
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
