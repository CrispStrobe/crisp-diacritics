import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const report = JSON.parse(readFileSync(process.argv[2],"utf8"));
const {works} = JSON.parse(readFileSync(new URL("connecting-inputs.json",import.meta.url)));
assert.deepEqual(Object.keys(report.works),Object.keys(works));
const groups = new Map();
const fields = ["marked","positions","before","recoveredBefore","changed","changesOnEmpty","wins","losses","added","lost"];
function describe(m) {
  const sign = n => n>0 ? "+"+n : String(n);
  return sign(m.wins-m.losses)+" / "+sign(m.added-m.lost);
}
function table(entries) {
  console.log("| Input | Marked words | Supplied positions | Selective | Broad | Before ال |");
  console.log("|---|---:|---:|---:|---:|---:|");
  for (const [id,{selective,broad,narrow}] of entries) {
    console.log("| "+[id,selective.marked,selective.positions,...[selective,broad,narrow].map(describe)].join(" | ")+" |");
  }
}
const details = [];
for (const [id,{group,metrics}] of Object.entries(report.works)) {
  assert.equal(works[id].group,group);
  if (!groups.has(group)) groups.set(group,{});
  const totals = groups.get(group);
  for (const name of ["selective","broad","narrow"]) {
    const m = metrics[name], acc = totals[name] ??= {};
    assert.equal(m.addedMarks+m.removedMarks,0);
    assert.equal(m.wins-m.losses,m.after-m.before);
    assert.equal(m.added-m.lost,m.recoveredAfter-m.recoveredBefore);
    for (const k of fields) {
      assert.ok(Number.isSafeInteger(m[k]) && m[k]>=0);
      acc[k] = (acc[k] ?? 0)+m[k];
    }
    for (const k of ["marked","positions","before","recoveredBefore"])
      assert.equal(m[k],metrics.selective[k]);
  }
  details.push([id,metrics]);
}
table(groups);
console.log("\n## Per input\n");
table(details);
