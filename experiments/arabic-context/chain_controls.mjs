import { readFileSync } from "node:fs";
import { articleRows,unpackArticle } from "./article_model.mjs";
import { prosePredictions } from "./font_model.mjs";
import { readerRows } from "./reader_rows.mjs";
import { rows,parse,holdoutIndex } from "./prepare_model.mjs";
import { download } from "./download.mjs";
import { sample,paired } from "./paired.mjs";
import { chainTrial } from "./chain.mjs";
import { trainingNames,hasChain,auditChains } from "./chain_audit.mjs";
import { destinations,publish,sha } from "./model_io.mjs";

const [cache,file,output,mode,flag]=process.argv.slice(2);
const reserve=flag==="--reserve";
if(process.argv.length!==(reserve?7:6) || !["--tafsir","--other"].includes(mode))throw Error("Expected CACHE ARTICLE_MODEL REPORT --tafsir|--other [--reserve]");
const paths=destinations([output]),blob=readFileSync(file);
const {prior}=unpackArticle(blob), trial=chainTrial(prior,{reportingOnly:reserve});
const {train,test}=await articleRows(cache);
const known=trainingNames(train), blocked=holdoutIndex([...train,...Object.values(test).flat()]);
const read=f=>JSON.parse(readFileSync(new URL(f,import.meta.url)));
const report={model:sha(blob),trainingPairs:known.size,reportingOnly:reserve,works:{}};
const connecting=read("connecting-inputs.json");
if(connecting.role!=="evaluation-only")throw Error("Invalid role");

const entries=[
  ...Object.entries(read("extended-inputs.json")).filter(([,p])=>p.group==="publisher"),
  ...Object.entries(read("dialogue-inputs.json")),
  ...Object.entries(read("holdouts.json")).map(([id,p])=>[id,{...p,group:id==="malik-ibn-anas"?"muwatta":"maqamat"}]),
  ...Object.entries(connecting.works).filter(([,p])=>p.group!=="thaqalayn").map(([id,p])=>[id,{
    ...(p.group==="van-dyck"?connecting.bible:{}),...p,pin:connecting.pin,role:connecting.role
  }]),
  ...Object.entries(read("tafsir-inputs.json")).map(([id,p])=>[id,{...p,group:"tafsir-"+p.group}])
];
// Filter before shaping. Any valid direct or compound cue contains a spaced
// بن or ابن. The reader tokenizer, not this cheap filter, decides eligibility.
// A separator next to the marker can only break the chain.
const samples=[];
for(const [id,p] of entries.filter(([,p])=>p.group.startsWith("tafsir-")===(mode==="--tafsir"))){
  if(p.role!=="evaluation-only")throw Error("Unexpected role");
  const raw=await download(cache,id,p);
  let source,candidate,sourceCount;
  const markerLine=line=>/\s(?:ابن|بن)\s/u.test(line.replace(/[ً-ْٰ]/gu,""));
  if(mode==="--tafsir"){
    // These exports have one quoted CSV record per physical line. Avoid
    // building a character-by-character copy of the complete large CSV.
    const physical=raw.split(/\r?\n/u);
    if(physical.at(-1)==="")physical.pop();
    if(physical.length!==p.rows || physical.some(s=>!/^"[^"]+","/u.test(s) || !s.endsWith('"')))
      throw Error("Unexpected tafsir record layout");
    sourceCount=physical.length;
    const picked=sample(physical.filter(markerLine),512);
    candidate=picked.length?rows(picked.join("\n")+"\n",p):[];
    if(candidate.length!==picked.length)throw Error("Unexpected sample length");
  }else{
    source=rows(raw,p);
    sourceCount=source.length;
    candidate=source.filter(markerLine);
  }
  const eligible=candidate.filter(line=>readerRows(line).some(hasChain));
  const previous=sample(eligible,160);
  const old=new Set(previous);
  const selected=reserve?sample(eligible.filter(line=>!old.has(line)),160):previous;
  if(reserve)for(const line of previous)blocked.add([parse(line)]);
  const info={group:p.group,licence:p.licence,source:sourceCount,scanned:candidate.length,eligible:eligible.length};
  // Copy selected strings so the parent corpus buffer can be collected.
  samples.push([id,info,selected.map(line=>Buffer.from(line,"utf8").toString("utf8"))]);
  global.gc?.();
}
for(const [id,info,selected] of samples){
  const reader=[];
  const {kept,counts}=blocked.screen(selected,line=>reader.push(...readerRows(line).filter(hasChain)));
  blocked.add(kept);
  info.counts=counts;
  if(!reader.length){report.works[id]=info;continue;}
  const base=prosePredictions(reader);
  const metrics=paired(reader,base,prior,trial);
  if(metrics.addedMarks||metrics.removedMarks)throw Error("Mark count changed");
  const {bins,compounds}=auditChains(reader,base,prior,trial,known);
  // paired only counts edits on marked words. The audit includes unmarked
  // targets, which must be reported separately from reference agreement.
  report.works[id]={...info,metrics,bins,compounds};
  console.log(id,info.eligible,counts.kept,metrics.marked,metrics.changed,metrics.wins,metrics.losses,bins.all?.raw);
  global.gc?.();
}
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
