import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const reports=process.argv.slice(2).map(p=>JSON.parse(readFileSync(p,"utf8")));
if(reports.length!==4)throw Error("Expected REPORTS OTHER TAFSIR NEW");
const [reportsOnly,other,tafsir,newWorks]=reports;
assert.ok(reports.every(r=>r.model===reports[0].model&&!r.replay));
const policies=["kitab","prose","retained","reporting","compound"];
const add=(a,b)=>{for(const [k,v] of Object.entries(b??{}))a[k]=(a[k]??0)+v;};
function targets(works){
  const t={rows:0,marked:0,raw:{},unseen:{}};
  for(const [id,w] of works){
    t.rows+=w.counts.kept;t.marked+=w.metrics?.marked??0;
    const all=w.bins?.all?.raw;
    if(!all){assert.equal(w.metrics?.changed??0,0,id);continue;}
    assert.equal(all.changed,all.fixed+all.spoiled+all.other+all.unknown,id);
    assert.equal(all.fixed,w.metrics.added,id);
    assert.equal(all.spoiled,w.metrics.lost,id);
    assert.equal(all.wins,w.metrics.wins,id);
    assert.equal(all.losses,w.metrics.losses,id);
    for(const [key,val] of Object.entries(all))
      assert.equal(val,(w.bins.seen?.raw[key]??0)+(w.bins.unseen?.raw[key]??0),id+" "+key);
    add(t.raw,all);add(t.unseen,w.bins.unseen?.weighted);
  }
  return t;
}
const broad={rows:0,marked:0,positions:0,policies:{}};
console.log("| Work | Rows | Marked words | Kitab | Prose | Article | Reporting | Compound |");
console.log("|---|---:|---:|---:|---:|---:|---:|---:|");
for(const [id,{broad:b}] of Object.entries(newWorks.works)){
  broad.rows+=b.counts.kept;
  broad.marked+=b.kitab.marked;broad.positions+=b.kitab.positions;
  for(const key of policies){
    const p=b[key];
    assert.equal(p.marked,b.kitab.marked,id);assert.equal(p.positions,b.kitab.positions,id);
    assert.equal(p.after-p.before,p.wins-p.losses,id);
    assert.equal(p.recoveredAfter-p.recoveredBefore,p.added-p.lost,id);
    add(broad.policies[key]??={},p);
  }
  assert.equal(b.reporting.before,b.retained.after,id);
  assert.equal(b.compound.before,b.reporting.after,id);
  console.log("| "+[id,b.counts.kept,b.kitab.marked,...policies.map(k=>b[k].after)].join(" | ")+" |");
}
console.log("| Total | "+[broad.rows,broad.marked,...policies.map(k=>broad.policies[k].after)].join(" | ")+" |");
console.log("\nSupplied-mark matches / "+broad.positions, policies.map(k=>[k,broad.policies[k].recoveredAfter]));
console.log("\n| Target set | Rows | Marked words | Changed | Fixed | Spoiled | Unknown | Word wins / losses | Weighted unseen wins / losses |");
console.log("|---|---:|---:|---:|---:|---:|---:|---:|---:|");
for(const [label,entries] of [
  ["Reports",Object.entries(reportsOnly.works)],["Other",Object.entries(other.works)],
  ["Tafsir",Object.entries(tafsir.works)],["New",Object.entries(newWorks.works).map(([id,w])=>[id,w.target])]]){
  const t=targets(entries),r=t.raw;
  console.log("| "+[label,t.rows,t.marked,...["changed","fixed","spoiled","unknown"].map(k=>r[k]??0),
    (r.wins??0)+" / "+(r.losses??0),(t.unseen.wins??0).toFixed(2)+" / "+(t.unseen.losses??0).toFixed(2)].join(" | ")+" |");
}
