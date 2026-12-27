import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const report = JSON.parse(readFileSync(process.argv[2],"utf8"));
const pins = JSON.parse(readFileSync(new URL("prose-inputs.json",import.meta.url)));
assert.deepEqual(Object.keys(report.works),Object.keys(pins));
const totals = new Map();
const details = [], unpointed = [];
const show = (name,m)=>"| "+[name,m.marked,m.positions,m.wins,m.losses,m.added,m.lost,m.changesOnEmpty].join(" | ")+" |";
for (const [id,{group,metrics}] of Object.entries(report.works)) {
  assert.equal(pins[id].group,group);
  if (report.works[id].status==="unpointed") {
    assert.equal(metrics,undefined);
    unpointed.push("- "+id);
    continue;
  }
  details.push(show(id,metrics.all));
  for (const key of ["all","final","name","quoted","other"]) {
    const m=metrics[key];
    assert.equal(m.addedMarks+m.removedMarks,0);
    assert.equal(m.after-m.before,m.wins-m.losses);
    assert.equal(m.recoveredAfter-m.recoveredBefore,m.added-m.lost);
    assert.ok(m.marked<=metrics.all.marked);
    const label=group+" · "+key;
    if (!totals.has(label)) totals.set(label,{});
    const sum=totals.get(label);
    for (const [k,v] of Object.entries(m)) {
      assert.ok(Number.isSafeInteger(v) && v>=0);
      sum[k]=(sum[k]??0)+v;
    }
  }
}
function table(title,lines) {
  console.log("\n## "+title+"\n");
  console.log("| Input | Marked words | Positions | Word wins | Word losses | Positions gained | Positions lost | Edits at blank endings |");
  console.log("|---|---:|---:|---:|---:|---:|---:|---:|");
  console.log(lines.join("\n"));
}
table("By source and context",Array.from(totals,([label,m])=>show(label,m)));
table("By input",details);
if (unpointed.length) console.log("\n## No supplied vowels · accuracy unavailable\n\n"+unpointed.join("\n"));
