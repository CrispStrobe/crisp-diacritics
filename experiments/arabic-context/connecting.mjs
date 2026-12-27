// Explicit, offline-capable comparison. No evaluation edition is read until
// the two models and all three prediction policies have been fixed.
import { readFileSync, mkdirSync } from "node:fs";
import { download } from "./download.mjs";
import { rows, prepare, holdout } from "./prepare_model.mjs";
import { trainModel, retainEnding, selectiveEnding } from "./context_model.mjs";
import { protectKasra, protectBeforeArticle } from "./calibration.mjs";
import { paired, sample } from "./paired.mjs";
import { kitabPredictions, prosePredictions } from "./font_model.mjs";
import { settings, pack, unpack, sha, destinations, publish } from "./model_io.mjs";

const [cache,output] = process.argv.slice(2);
if (process.argv.length!==4) throw Error("Expected CACHE REPORT");
const paths = destinations([output]);
mkdirSync(cache,{recursive:true});
const manifest = name=>JSON.parse(readFileSync(new URL(name,import.meta.url),"utf8"));
const data = {};
for (const [id,pin] of Object.entries(manifest("model-inputs.json"))) {
  if (["train.csv","al-kafi.csv"].includes(id)!==(pin.role==="train") ||
      pin.licence!=="CC-BY-4.0") throw Error("Fit manifest");
  data[id] = rows(await download(cache,id,pin),pin);
}
const {train,test} = prepare(data);
const base = kitabPredictions(train);
const weights = pack(trainModel(train,base,settings));
const model = unpack(weights);
const prior = retainEnding(model);
const selective = selectiveEnding(model,trainModel(train,base,{...settings,target:"final"}));
const arms = {selective,broad:protectKasra(prior,selective),narrow:protectBeforeArticle(prior,selective)};
const report = {modelSha256:sha(weights),trainWords:base.length,works:{}};
const blocked = [...train,...Object.values(test).flat()];
const inputs = manifest("connecting-inputs.json");
if (inputs.role!=="evaluation-only") throw Error("Invalid evaluation manifest");
for (const [id,work] of Object.entries(inputs.works)) {
  const pin = {...(work.group==="van-dyck"?inputs.bible:{}),...work,pin:inputs.pin};
  const source = rows(await download(cache,id,pin),pin);
  const {kept,counts} = holdout(sample(source,pin.limit),blocked);
  const marked = kept.filter(row=>row.some(word=>word.marked));
  if (!marked.length) throw Error("No supplied labels in "+id);
  const pred = prosePredictions(marked);
  const metrics = {};
  for (const [name,fn] of Object.entries(arms)) {
    const m = paired(marked,pred,prior,fn);
    if (m.addedMarks || m.removedMarks) throw Error("Changed mark count");
    metrics[name] = m;
  }
  if (metrics.broad.changed>metrics.narrow.changed || metrics.narrow.changed>metrics.selective.changed)
    throw Error("Veto increased changes");
  report.works[id] = {group:pin.group,counts:{...counts,source:source.length,scored:marked.length},metrics};
  blocked.push(...marked);
  console.log(id,marked.length,...Object.values(metrics).map(m=>m.wins-m.losses));
}
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
