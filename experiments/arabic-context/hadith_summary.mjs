import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const read = path=>JSON.parse(readFileSync(path,"utf8"));
const current = read(process.argv[2]);
const previous = process.argv[3] && read(process.argv[3]);
const sign = n=>n>0?"+"+n:String(n);
const delta = x=>sign(x.wins-x.losses)+" / "+sign(x.added-x.lost);
const row = (id,a,b)=>console.log("| "+[id,a.marked,a.positions,delta(a),delta(b),
  b.wins+" / "+b.losses,b.changesOnEmpty].join(" | ")+" |");
const ids = Object.entries(read(new URL("extended-inputs.json",import.meta.url)))
  .filter(([,pin])=>pin.group==="hadith").map(([id])=>id);
for (const section of ["original","reserve"]) {
  const works = current[section];
  assert.deepEqual(Object.keys(works),ids);
  for (const mode of ["reader","normalized"]) {
    console.log("\n### "+section+" · "+mode+"\n");
    console.log("| Collection | Marked words | Positions | Selective | Narrow | Narrow wins / losses | Unlabeled edits |");
    console.log("|---|---:|---:|---:|---:|---:|---:|");
    const totals = {selective:{},narrow:{}};
    for (const [id,work] of Object.entries(works)) {
      const {selective:a,narrow:b} = work[mode];
      if (previous && mode==="normalized"){
        const old = section==="original"?previous.holdouts:previous.reserve;
        assert.deepEqual(a,old[id].metrics.paired);
      }
      for (const k of ["before","marked","positions","recoveredBefore"]) assert.equal(a[k],b[k]);
      assert.ok(b.changed<=a.changed);
      for (const [name,m] of Object.entries(work[mode])) {
        assert.equal(m.addedMarks+m.removedMarks,0);
        assert.equal(m.after-m.before,m.wins-m.losses);
        assert.equal(m.recoveredAfter-m.recoveredBefore,m.added-m.lost);
        for (const [k,v] of Object.entries(m)) {
          assert.ok(Number.isSafeInteger(v) && v>=0);
          totals[name][k]=(totals[name][k]??0)+v;
        }
      }
      row(id,a,b);
    }
    row("Total",totals.selective,totals.narrow);
  }
}
