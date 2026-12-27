import { readFileSync } from "node:fs";
import { articleRows, unpackArticle } from "./article_model.mjs";
import { readerRows } from "./reader_rows.mjs";
import { rows, parse, holdout } from "./prepare_model.mjs";
import { paired, sample } from "./paired.mjs";
import { download } from "./download.mjs";
import { prosePredictions } from "./font_model.mjs";
import { destinations, publish, sha } from "./model_io.mjs";

const [cache,file,output] = process.argv.slice(2);
if (process.argv.length!==5) throw Error("Expected CACHE ARTICLE_MODEL REPORT");
const paths = destinations([output]);
const bytes = readFileSync(file);
const {prior,selective,narrow} = unpackArticle(bytes);
const report = {model:sha(bytes),original:{},reserve:{}};
const {train,test} = await articleRows(cache);
const blocked = [...train];
for (const [id,r] of Object.entries(test)) {
  if (id!=="test.csv" && id!=="Risālat al-malāʾika") blocked.push(...r);
}

function evaluate(lines,exclude) {
  const reader = [];
  const {kept,counts} = holdout(lines,exclude,(line,row)=>{
    if (row.some(w=>w.marked)) reader.push(...readerRows(line));
  });
  const marked = kept.filter(row=>row.some(w=>w.marked));
  if (!marked.length || !reader.length) throw Error("Empty sample");
  function score(groups) {
    const pred = prosePredictions(groups);
    const metrics = {};
    for (const [name,policy] of Object.entries({selective,narrow})) {
      const m = paired(groups,pred,prior,policy);
      if (m.addedMarks || m.removedMarks) throw Error("Changed mark count");
      metrics[name] = m;
    }
    if (metrics.narrow.changed>metrics.selective.changed) throw Error("Unexpected edits");
    return metrics;
  }
  const metrics = {counts,normalized:score(marked),reader:score(reader)};
  return {marked,metrics};
}

const collections = [];
const pins = JSON.parse(readFileSync(new URL("extended-inputs.json",import.meta.url)));
for (const [id,pin] of Object.entries(pins)) {
  if (pin.group!=="hadith") continue;
  if (pin.role!=="evaluation-only") throw Error("Invalid role");
  const lines = rows(await download(cache,id,pin),pin);
  if (lines.length!==pin.rows) throw Error("Unexpected source size");
  const selected = sample(lines,pin.limit);
  const seen = new Set(selected);
  collections.push([id,sample(lines.filter(s=>!seen.has(s)),512)]);
  blocked.push(...selected.map(parse));
  report.original[id] = evaluate(selected,train).metrics;
  console.log("original",id);
}
if (collections.length!==6) throw Error("Expected six collections");
for (const [id,lines] of collections) {
  const {marked,metrics} = evaluate(lines,blocked);
  blocked.push(...marked);
  report.reserve[id] = metrics;
  console.log("reserve",id);
}
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
