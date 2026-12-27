import { protectedDelta } from "./calibration.mjs";
import { readFileSync } from "node:fs";
const report=JSON.parse(readFileSync(process.argv[2],"utf8"));
for(const [id,work] of Object.entries(report.holdouts)){
  if(work.metrics.paired)console.log("PAIR",JSON.stringify([id,work.metrics.paired]));
  if(!work.metrics.retained)continue;
  console.log("HOLDOUT",JSON.stringify([id,work.counts,work.metrics.retained.all.prose,
    work.metrics.retained.all.model,work.metrics.final.all.model,work.metrics.split.all.model,
    work.metrics.retained.dense.model]));
}
for(const [id,w] of Object.entries(report.works)){
  if(w.paired)console.log("PAIR",JSON.stringify([id,w.paired]));
  console.log("CONTROL",JSON.stringify([id,w.retained.all.model,w.final.all.model,w.split.all.model]));
}
if(report.calibration){
  console.log("CALIBRATION",JSON.stringify(report.calibration));
  for (const section of ["holdouts","reserve"]){
    for (const [id,{metrics}] of Object.entries(report[section])){
      const delta = m => [m.changed,m.wins-m.losses,m.added-m.lost];
      console.log("ENDING",JSON.stringify([section,id,delta(metrics.paired),delta(metrics.gated)]));
      console.log("PROTECTED",JSON.stringify([section,id,protectedDelta(metrics)]));
      console.log("VOWELS",JSON.stringify([section,id,metrics.pairs]));
      console.log("FORMULAS",JSON.stringify([section,id,metrics.repeated]));
    }
  }
}
