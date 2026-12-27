import { readFileSync } from "node:fs";
import { articleRows, unpackArticle } from "./article_model.mjs";
import { readerRows } from "./reader_rows.mjs";
import { quotationPins, dialogueSample } from "./dialogue.mjs";
import { parse, holdout, rows } from "./prepare_model.mjs";
import { correction } from "./context_model.mjs";
import { tafsirSample } from "./tafsir_sample.mjs";
import { quoteRanges,quotationKind,chooseReading } from "./quotation.mjs";
import { download } from "./download.mjs";
import { kitabPredictions,prosePredictions } from "./font_model.mjs";
import { destinations,publish,sha } from "./model_io.mjs";

const [cache,file,output]=process.argv.slice(2);
const dialogue=process.argv[5]==="--dialogue";
if (process.argv.length!==(dialogue?6:5)) throw Error("Expected CACHE ARTICLE_MODEL REPORT [--dialogue]");
const paths=destinations([output]);
const bytes=readFileSync(file);
const {narrow}=unpackArticle(bytes);
const report={model:sha(bytes),works:{}};
const {train,test}=await articleRows(cache);
const blocked=[...train,...Object.values(test).flat()];
const pins=quotationPins(dialogue);
if (dialogue) report.dialogue=true;
const samples=[];
for(const [id,pin] of Object.entries(pins)) {
  if(pin.role!=="evaluation-only") throw Error("Invalid role");
  const raw=await download(cache,id,pin);
  if (dialogue) {
    const {blocked:previous,selected}=dialogueSample(rows(raw,pin),pin);
    blocked.push(...previous.map(parse));
    samples.push([id,selected]);
    continue;
  }
  blocked.push(...tafsirSample(raw,pin).map(parse));
  samples.push([id,tafsirSample(raw,pin,256)]);
}
const clean=s=>s.replaceAll("ٰ","");
for (const [id,lines] of samples) {
  const groups=[];
  const {kept,counts}=holdout(lines,blocked,line=>{
    const ranges=quoteRanges(line.replace(/[ً-ْٰ]/gu,""));
    const prefix=dialogue && !ranges ? quoteRanges(line.replace(/[ً-ْٰ]/gu,""),true) : [];
    groups.push(...readerRows(line,(word,bare,start)=>{
      word.kind=quotationKind(ranges,start);
      if (!ranges && quotationKind(prefix,start)!=="outside") word.kind="prefix";
    }));
  });
  blocked.push(...kept);
  const a=groups.length?prosePredictions(groups):[];
  const k=groups.length?kitabPredictions(groups):[];
  const metrics={};
  let index=0;
  for (const row of groups) for(let i=0;i<row.length;i++,index++){
    const {m,kind,marked}=row[i];
    if(!marked) continue;
    const article=correction(narrow,row,i,a[index]),kitab=k[index];
    const predictions={article,kitab,verse:chooseReading(kind,article,kitab,"verse"),
      all:chooseReading(kind,article,kitab,"all")};
    const gold=clean(m.join(":"));
    const t=metrics[kind]??={words:0,positions:0,wins:0,losses:0};
    t.words++;
    t.positions+=m.filter(Boolean).length;
    t.wins+=clean(article)!==gold && clean(kitab)===gold;
    t.losses+=clean(article)===gold && clean(kitab)!==gold;
    for(const [name,value] of Object.entries(predictions)){
      const marks=value.split(":");
      if(marks.length!==m.length) throw Error("Alignment");
      const score=t[name]??={words:0,positions:0};
      score.words+=clean(value)===gold;
      score.positions+=m.filter((v,j)=>v && [...v].every(c=>marks[j].includes(c))).length;
    }
  }
  if(index!==a.length || index!==k.length) throw Error("Prediction count");
  report.works[id]={group:pins[id].group,counts,metrics};
  console.log(id,counts.kept);
}
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
