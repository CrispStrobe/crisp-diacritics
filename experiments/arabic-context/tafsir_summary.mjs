import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const report = JSON.parse(readFileSync(process.argv[2],"utf8"));
const pins = JSON.parse(readFileSync(new URL("tafsir-inputs.json",import.meta.url)));
assert.deepEqual(Object.keys(report.works),Object.keys(pins));
for (const [id,{metrics,group}] of Object.entries(report.works)) {
  assert.equal(group,pins[id].group);
  for (const [k,v] of Object.entries(metrics.all)) {
    assert.equal(metrics.quoted[k]+metrics.outside[k],v,id+" "+k);
  }
  for (const m of Object.values(metrics)) {
    for (const n of Object.values(m)) assert.ok(Number.isSafeInteger(n) && n>=0);
    assert.equal(m.addedMarks+m.removedMarks,0);
    assert.equal(m.after-m.before,m.wins-m.losses);
    assert.equal(m.recoveredAfter-m.recoveredBefore,m.added-m.lost);
    assert.ok(m.tokens>=m.marked && m.marked>=Math.max(m.kitabWords,m.before,m.after));
    assert.ok(m.positions>=Math.max(m.kitabPositions,m.recoveredBefore,m.recoveredAfter));
  }
}
function show(id,m) {
  console.log("| "+[id,m.marked+" / "+m.tokens,
    [m.kitabWords,m.before,m.after].join(" → "),m.wins+" / "+m.losses,
    m.positions,[m.kitabPositions,m.recoveredBefore,m.recoveredAfter].join(" → "),
    m.changesOnEmpty].join(" | ")+" |");
}
for (const [key,label] of [["outside","Outside explicit quotations"],["quoted","Inside explicit quotations"],["all","Full sample"]]) {
  console.log("\n## "+label+"\n");
  console.log("| Witness | Marked / tokens | Word matches | Trial wins / losses | Positions | Recovered | Blank edits |");
  console.log("|---|---:|---:|---:|---:|---:|---:|");
  for (const group of ["classical","other"]) {
    const total={};
    for (const [id,w] of Object.entries(report.works)) {
      if (w.group!==group) continue;
      const m=w.metrics[key];
      show(id,m);
      for (const [k,n] of Object.entries(m)) total[k]=(total[k]??0)+n;
    }
    show("**"+group+"**",total);
  }
}
