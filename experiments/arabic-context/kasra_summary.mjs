import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const report=JSON.parse(readFileSync(process.argv[2],"utf8"));
const sums=new Map();
const details=[];
const line=(id,m)=>"| "+[id,m.kept,m.labeled,m.suppliedKasra,m.predictedKasra,
  m.forDamma+" / "+m.forFatha,m.contextWins+" / "+m.contextLosses,m.wordWins+" / "+m.wordLosses,
  m.agreementWins+" / "+m.agreementLosses,m.contextNet,m.wordNet,m.agreementNet].join(" | ")+" |";
for(const [id,{group,counts,baseline,trials}] of Object.entries(report.works)){
  if (!counts.kept) {
    assert.equal(baseline,undefined);
    details.push("| "+id+" | 0 | — | — | — | — | — | — | — | — | — | — |");
    continue;
  }
  const metrics={kept:counts.kept,...baseline};
  for (const name of ["context","word","agreement"]){
    const {metrics:m,endings:e}=trials[name];
    assert.equal(e.labeled,baseline.labeled);
    assert.equal(e.suppliedKasra,baseline.suppliedKasra);
    assert.equal(baseline.predictedKasra-e.predictedKasra,m.changed-m.changesOnEmpty);
    assert.equal(e.correct-baseline.correct,m.added-m.lost);
    assert.equal(m.after-m.before,m.wins-m.losses);
    assert.equal(m.addedMarks+m.removedMarks,0);
    metrics[name+"Net"]=e.correct-baseline.correct;
    metrics[name+"Wins"]=m.wins;
    metrics[name+"Losses"]=m.losses;
  }
  details.push(line(id,metrics));
  const sum=sums.get(group)??{};
  for(const [key,n] of Object.entries(metrics)){
    assert.ok(Number.isSafeInteger(n));
    sum[key]=(sum[key]??0)+n;
  }
  sums.set(group,sum);
}
console.log("| Sample | Rows | Labeled endings | Supplied kasra | Predicted kasra | For ḍamma / fatḥa | Context W / L | Word W / L | Joint W / L | Context Δ | Word Δ | Joint Δ |");
console.log("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|");
for(const [group,sum] of sums) console.log(line("**"+group+"**",sum));
console.log(details.join("\n"));
