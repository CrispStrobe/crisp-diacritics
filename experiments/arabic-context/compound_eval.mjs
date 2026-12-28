import { readFileSync } from "node:fs";
import { articleRows,unpackArticle } from "./article_model.mjs";
import { prosePredictions } from "./font_model.mjs";
import { readerRows } from "./reader_rows.mjs";
import { rows,parse,holdoutIndex } from "./prepare_model.mjs";
import { download } from "./download.mjs";
import { sample,paired } from "./paired.mjs";
import { chainTrial } from "./chain.mjs";
import { hasChain } from "./chain_audit.mjs";
import { abdMarker,compoundTrial } from "./compound.mjs";
import { compoundNames,auditCompound } from "./compound_audit.mjs";
import { dialogueSample } from "./dialogue.mjs";
import { destinations,publish,sha } from "./model_io.mjs";

const [cache,file,output,mode,flag]=process.argv.slice(2);
const replay=flag==="--replay";
if(process.argv.length!==(replay?7:6) || !["--tafsir","--other","--reports"].includes(mode))
  throw Error("Expected CACHE ARTICLE_MODEL REPORT --tafsir|--other|--reports [--replay]");
const paths=destinations([output]),blob=readFileSync(file);
const prior=chainTrial(unpackArticle(blob).prior,{reportingOnly:true}),trial=compoundTrial(prior);
const {train,test}=await articleRows(cache);
const blocked=holdoutIndex([...train,...Object.values(test).flat()]),known=compoundNames(train);
const read=f=>JSON.parse(readFileSync(new URL(f,import.meta.url)));
const report={model:sha(blob),trainingPairs:known.size,replay,works:{}};
const connecting=read("connecting-inputs.json");
if(connecting.role!=="evaluation-only")throw Error("Invalid role");
const entries=[
  ...Object.entries(read("extended-inputs.json")),
  ...Object.entries(read("dialogue-inputs.json")),
  ...Object.entries(read("holdouts.json")).map(([id,p])=>[id,{...p,group:id==="malik-ibn-anas"?"muwatta":"maqamat"}]),
  ...Object.entries(connecting.works).filter(([,p])=>p.group!=="van-dyck").map(([id,p])=>[id,{...p,pin:connecting.pin,role:connecting.role}]),
  ...Object.entries(read("tafsir-inputs.json")).map(([id,p])=>[id,{...p,group:"tafsir-"+p.group}]),
  ...Object.entries(read("prose-inputs.json")).filter(([,p])=>p.group!=="tafsir"),
  ...Object.entries(read("compound-inputs.json"))
];
const reports=new Set(["hadith","thaqalayn","training-author","development-author","new-author","familiar-author-new-book"]);
const markStrip=s=>s.replace(/[ً-ْٰ]/gu,"");
const markerLine=line=>/\s(?:ابن|بن)\s/u.test(markStrip(line));
const compoundLine=line=>/[وف]?(?:حدثنا|حدثني|أخبرنا|أخبرني)\s+عبد\s+ال[^\s]+\s+(?:ابن|بن)\s/u.test(markStrip(line));
const eligible=line=>readerRows(line).some(row=>row.some((_,i)=>abdMarker(row,i)));
const controls=lines=>{
  const all=lines.filter(markerLine).filter(line=>readerRows(line).some(hasChain));
  const a=sample(all,160),old=new Set(a);
  return [...a,...sample(all.filter(line=>!old.has(line)),160)];
};
const samples=[];
for(const [id,p] of entries.filter(([,p])=>mode==="--tafsir"?p.group.startsWith("tafsir-"):
    mode==="--reports"?reports.has(p.group):!p.group.startsWith("tafsir-")&&!reports.has(p.group))){
  if(p.role!=="evaluation-only")throw Error("Invalid role");
  const raw=await download(cache,id,p);
  let lines,previous=[];
  if(mode==="--tafsir"){
    const physical=raw.split(/\r?\n/u);
    if(physical.at(-1)==="")physical.pop();
    if(physical.length!==p.rows || physical.some(s=>!/^"[^"]+","/u.test(s) || !s.endsWith('"')))
      throw Error("Unexpected tafsir record layout");
    const decode=selected=>selected.length?rows(selected.join("\n")+"\n",p):[];
    const coarse=sample(physical.filter(markerLine),512);
    previous=controls(decode(coarse));
    previous.push(...decode(sample(physical,p.limit)));
    lines=decode(sample(physical.filter(compoundLine),512));
  }else{
    lines=rows(raw,p);
    if(p.group==="hadith" || p.group==="thaqalayn"){
      const initial=p.group==="hadith"?dialogueSample(lines,p):{blocked:sample(lines,p.limit),selected:[]};
      const seen=new Set([...initial.blocked,...initial.selected]);
      for(const line of sample(lines.filter(s=>!seen.has(s)),512))seen.add(line);
      previous=[...seen,...sample(lines.filter(s=>!seen.has(s)),1024)];
    }else if(p.group==="familiar-author-new-book"){
      previous=[];
    }else if(reports.has(p.group)){
      previous=sample(lines,p.limit);
    }else{
      previous=controls(lines);
      if(p.limit)previous.push(...sample(lines,p.limit));
      // Muwaṭṭaʾ and Maqāmāt holdouts were scored before the chain work.
      // Those results remain regression controls; this screen excludes
      // earlier chain selections, not every record used by earlier studies.
    }
  }
  const old=new Set(previous);
  const target=(replay?previous:lines.filter(line=>!old.has(line))).filter(compoundLine).filter(eligible);
  const selected=sample([...new Set(target)],192);
  if(!replay)for(const line of old)blocked.add([parse(line)]);
  samples.push([id,p.group,selected.map(line=>Buffer.from(line,"utf8").toString("utf8")),target.length]);
  global.gc?.();
}
for(const [id,group,selected,targetCount] of samples){
  const reader=[];
  const {kept,counts}=blocked.screen(selected,line=>reader.push(...readerRows(line).filter(row=>row.some((_,i)=>abdMarker(row,i)))));
  blocked.add(kept);
  const info={group,eligible:targetCount,counts};
  if(!reader.length){report.works[id]=info;continue;}
  const base=prosePredictions(reader);
  const metrics=paired(reader,base,prior,trial);
  if(metrics.addedMarks||metrics.removedMarks)throw Error("Mark count changed");
  const bins=auditCompound(reader,base,prior,trial,known);
  report.works[id]={...info,metrics,bins};
  console.log(id,counts.kept,metrics.marked,bins.all?.raw);
  global.gc?.();
}
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
