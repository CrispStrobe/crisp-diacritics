import { readFileSync } from "node:fs";
import { articleRows, unpackArticle } from "./article_model.mjs";
import { proseRows } from "./prose_context.mjs";
import { tafsirSample } from "./tafsir_sample.mjs";
import { rows, holdout } from "./prepare_model.mjs";
import { paired, sample } from "./paired.mjs";
import { restore } from "./restore_model.mjs";
import { checkPreservation } from "./check_preservation.mjs";
import { download } from "./download.mjs";
import { kitabPredictions, prosePredictions } from "./font_model.mjs";
import { destinations, publish, sha } from "./model_io.mjs";

const [cache,file,output,mode] = process.argv.slice(2);
const tafsir = mode==="--tafsir";
if (process.argv.length!==(tafsir?6:5)) throw Error("Expected CACHE ARTICLE_MODEL REPORT [--tafsir]");
const paths = destinations([output]);
const bytes = readFileSync(file);
const {prior,narrow} = unpackArticle(bytes);
const report = {model:sha(bytes),works:{}};
const {train,test} = await articleRows(cache);
const blocked = [...train,...Object.values(test).flat()];
const pins = JSON.parse(readFileSync(new URL(tafsir?"tafsir-inputs.json":"prose-inputs.json",import.meta.url)));
for (const [id,pin] of Object.entries(pins)) {
  if (pin.role!=="evaluation-only") throw Error("Invalid role");
  const source = await download(cache,id,pin);
  const lines = tafsir ? tafsirSample(source,pin) : rows(source,pin);

  const selected = tafsir ? lines : sample(lines,pin.limit);
  const reader = [];
  const {kept,counts} = holdout(selected,blocked,line=>reader.push(...proseRows(line)));
  blocked.push(...kept);
  const preservation = checkPreservation(selected.join("\n"));
  const probe = selected.join("\n");
  const restored = restore(probe,prosePredictions,narrow);
  if (restored.replace(/[ً-ْٰ]/gu,"") !== probe.replace(/[ً-ْٰ]/gu,""))
    throw Error("Source drift: "+id);
  if (!/[ً-ْٰ]/u.test(source)) {
    report.works[id] = {group:pin.group,counts,preservation,status:"unpointed"};
    console.log(id,"source check only");
    continue;
  }
  if (!reader.some(row=>row.some(w=>w.marked))) throw Error("Sample lacks labels: "+id);
  const pred = prosePredictions(reader);
  const metrics = {};
  const reference = tafsir ? kitabPredictions(reader) : null;
  const unchanged = (row,i,base)=>{
    const m=base.split(":");
    return {m,alt:m,diff:m.map(()=>0)};
  };
  for (const [key,include] of Object.entries({
    ...(tafsir ? {outside:w=>!w.quoted} : {}),
    all:()=>true, final:w=>w.final, name:w=>w.name, quoted:w=>w.quoted,
    other:w=>!w.final && !w.name && !w.quoted
  })) {
    const subset = reader.map(row=>row.map(w=>({...w,marked:w.marked && include(w)})));
    const m = paired(subset,pred,prior,narrow);
    if (m.addedMarks || m.removedMarks) throw Error("Changed mark count");
    if (reference) {
      const original=paired(subset,reference,unchanged,unchanged);
      m.kitabWords=original.before;
      m.kitabPositions=original.recoveredBefore;
      m.tokens=reader.reduce((n,row)=>n+row.filter(include).length,0);
    }
    metrics[key] = m;
  }
  report.works[id] = {group:pin.group,counts,preservation,metrics};
  console.log(id,counts.kept,metrics.all.marked,metrics.all.wins,metrics.all.losses);
}
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
