import { readFileSync } from "node:fs";
import { articleRows, unpackArticle } from "./article_model.mjs";
import { proseRows } from "./prose_context.mjs";
import { rows, holdout } from "./prepare_model.mjs";
import { paired, sample } from "./paired.mjs";
import { restore } from "./restore_model.mjs";
import { checkPreservation } from "./check_preservation.mjs";
import { download } from "./download.mjs";
import { prosePredictions } from "./font_model.mjs";
import { destinations, publish, sha } from "./model_io.mjs";

const [cache,file,output] = process.argv.slice(2);
if (process.argv.length!==5) throw Error("Expected CACHE ARTICLE_MODEL REPORT");
const paths = destinations([output]);
const bytes = readFileSync(file);
const {prior,narrow} = unpackArticle(bytes);
const report = {model:sha(bytes),works:{}};
const {train,test} = await articleRows(cache);
const blocked = [...train,...Object.values(test).flat()];
const pins = JSON.parse(readFileSync(new URL("prose-inputs.json",import.meta.url)));
for (const [id,pin] of Object.entries(pins)) {
  if (pin.role!=="evaluation-only") throw Error("Invalid role");
  const lines = rows(await download(cache,id,pin),pin);
  const selected = sample(lines,pin.limit);
  const reader = [];
  const {kept,counts} = holdout(selected,blocked,line=>reader.push(...proseRows(line)));
  blocked.push(...kept);
  const preservation = checkPreservation(selected.join("\n"));
  const probe = selected.join("\n");
  const restored = restore(probe,prosePredictions,narrow);
  if (restored.replace(/[ً-ْٰ]/gu,"") !== probe.replace(/[ً-ْٰ]/gu,""))
    throw Error("Source drift: "+id);
  if (!lines.some(line=>/[ً-ْٰ]/u.test(line))) {
    report.works[id] = {group:pin.group,counts,preservation,status:"unpointed"};
    console.log(id,"source check only");
    continue;
  }
  if (!reader.some(row=>row.some(w=>w.marked))) throw Error("Sample lacks labels: "+id);
  const pred = prosePredictions(reader);
  const metrics = {};
  for (const [key,include] of Object.entries({
    all:()=>true, final:w=>w.final, name:w=>w.name, quoted:w=>w.quoted,
    other:w=>!w.final && !w.name && !w.quoted
  })) {
    const subset = reader.map(row=>row.map(w=>({...w,marked:w.marked && include(w)})));
    const m = paired(subset,pred,prior,narrow);
    if (m.addedMarks || m.removedMarks) throw Error("Changed mark count");
    metrics[key] = m;
  }
  report.works[id] = {group:pin.group,counts,preservation,metrics};
  console.log(id,counts.kept,metrics.all.marked,metrics.all.wins,metrics.all.losses);
}
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
