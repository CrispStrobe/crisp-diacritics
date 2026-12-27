import {chainTrial,chainCounts} from "./chain.mjs";
import {trainingNames,auditChains} from "./chain_audit.mjs";
import { readFileSync } from "node:fs";
import { articleRows,unpackArticle } from "./article_model.mjs";
import { prosePredictions } from "./font_model.mjs";
import { readerRows } from "./reader_rows.mjs";
import { rows,parse,holdoutIndex } from "./prepare_model.mjs";
import { download } from "./download.mjs";
import { sample,paired } from "./paired.mjs";
import { dialogueSample } from "./dialogue.mjs";

import { destinations,publish,sha } from "./model_io.mjs";

const [cache,file,output]=process.argv.slice(2);
if(process.argv.length!==5) throw Error("Expected CACHE ARTICLE_MODEL REPORT");
const paths=destinations([output]), blob=readFileSync(file);
const {prior}=unpackArticle(blob);
const {train,test}=await articleRows(cache);
const trial=chainTrial(prior);
const known=trainingNames(train);
const splits=[0,1].map(n=>chainCounts(train.filter((_,i)=>i%2===n)));
const report={model:sha(blob),splits,works:{}};
const read=name=>JSON.parse(readFileSync(new URL(name,import.meta.url)));
const blocked=holdoutIndex([...train,...Object.values(test).flat()]);
const inputs=read("connecting-inputs.json");
if(inputs.role!=="evaluation-only")throw Error("Invalid role");
const samples=[];
for(const [id,p] of Object.entries({...inputs.works,...read("extended-inputs.json")})){
  if(!["thaqalayn","hadith"].includes(p.group))continue;
  const pin=p.group==="thaqalayn"?{...p,pin:inputs.pin,role:inputs.role}:p;
  if(pin.role!=="evaluation-only")throw Error("Invalid role");
  const lines=rows(await download(cache,id,pin),pin);
  const old=pin.group==="hadith"?dialogueSample(lines,pin):{blocked:sample(lines,pin.limit),selected:[]};
  const seen=new Set([...old.blocked,...old.selected]);
  const previous=sample(lines.filter(s=>!seen.has(s)),512);
  for(const s of previous)seen.add(s);
  for(const line of seen)blocked.add([parse(line)]);
  samples.push([id,pin.group,sample(lines.filter(s=>!seen.has(s)),1024)]);
}
for(const [id,group,lines] of samples) {
  const reader=[];
  const {kept,counts}=blocked.screen(lines,line=>reader.push(...readerRows(line)));
  blocked.add(kept);
  if(!reader.length){report.works[id]={group,counts};continue;}
  const base=prosePredictions(reader);
  const metrics=paired(reader,base,prior,trial);
  if(metrics.addedMarks || metrics.removedMarks)throw Error("Mark count changed");
  report.works[id]={group,counts,roles:chainCounts(reader),metrics,...auditChains(reader,base,prior,trial,known)};
  console.log(id,counts.kept,metrics.marked,metrics.changed,metrics.changesOnEmpty,metrics.wins,metrics.losses);
}
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
