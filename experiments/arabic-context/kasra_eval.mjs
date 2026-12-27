import { auditContexts } from "./kasra_context.mjs";
import { correction } from "./context_model.mjs";
import { readFileSync } from "node:fs";
import { articleRows,unpackArticle } from "./article_model.mjs";
import { prosePredictions } from "./font_model.mjs";
import { readerRows } from "./reader_rows.mjs";
import { rows,parse,holdoutIndex } from "./prepare_model.mjs";
import { download } from "./download.mjs";
import { sample,paired } from "./paired.mjs";
import { dialogueSample } from "./dialogue.mjs";
import { fitKasra,kasraTrial,agreementTrial,countEndings } from "./kasra.mjs";
import { destinations,publish,sha } from "./model_io.mjs";

const [cache,file,output]=process.argv.slice(2);
if(process.argv.length!==5) throw Error("Expected CACHE ARTICLE_MODEL REPORT");
const paths=destinations([output]), blob=readFileSync(file);
const {prior,observed}=unpackArticle(blob);
const {train,test}=await articleRows(cache);
const rules=fitKasra(train);
const policies={agreement:agreementTrial(prior,observed),context:kasraTrial(prior,rules),word:kasraTrial(prior,rules,true)};
const report={model:sha(blob),ruleCount:rules.size,works:{}};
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
  // Exact prior records excluded. Use the original samples for the longer
  // quotation screen. Screening all dialogue text would bias the sample.
  blocked.add(old.blocked.map(parse));
  samples.push([id,pin.group,sample(lines.filter(s=>!seen.has(s)),512)]);
}
for(const [id,group,lines] of samples) {
  const reader=[];
  const {kept,counts}=blocked.screen(lines,line=>reader.push(...readerRows(line)));
  blocked.add(kept);
  if(!reader.length){report.works[id]={group,counts};continue;}
  const base=prosePredictions(reader);
  const audit=auditContexts();
  const baseline=countEndings(reader,base,prior,(row,i,input,result)=>{
    const joint=correction(policies.agreement,row,i,input);
    audit.record(row,i,result,joint);
  });
  const trials={};
  for (const [name,policy] of Object.entries(policies)) {
    const metrics=paired(reader,base,prior,policy);
    if(metrics.addedMarks || metrics.removedMarks)throw Error("Mark count changed");
    trials[name]={metrics,endings:countEndings(reader,base,policy)};
  }
  report.works[id]={group,counts,baseline,trials,contexts:audit.finish()};
  console.log(id,counts.kept,baseline.labeled,baseline.predictedKasra-baseline.suppliedKasra,
    ...Object.values(trials).map(t=>[t.metrics.changed,t.metrics.wins,t.metrics.losses]));
}
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
