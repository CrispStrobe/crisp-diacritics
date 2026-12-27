import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const reports=process.argv.slice(2).map(p=>JSON.parse(readFileSync(p,"utf8")));
if(!reports.length)throw Error("Expected one or more reports");
if(reports.some(r=>!!r.reportingOnly!==!!reports[0].reportingOnly))throw Error("Keep policy reports separate");
const groups=new Map();
const add=(a,b)=>{for(const [k,v] of Object.entries(b??{}))a[k]=(a[k]??0)+v;};
function merge(a,b) {
  a.distinct+=b.distinct;
  add(a.raw,b.raw);add(a.weighted,b.weighted);
}
const blank=()=>({distinct:0,raw:{},weighted:{}});
for(const report of reports){
  for(const [id,w] of Object.entries(report.works)){
    const g=groups.get(w.group)??{works:0,eligible:0,scored:0,rows:0,metrics:{},bins:{},compounds:{}};
    g.works++;g.eligible+=w.eligible??0;g.rows+=w.counts.kept;
    if(w.counts.kept)g.scored++;
    add(g.metrics,w.metrics);
    const all=w.bins?.all?.raw;
    if(all){
      assert.equal(all.changed,all.corrected+all.spoiled+all.other+all.unknown,id);
      assert.equal(all.corrected,w.metrics.added,id);assert.equal(all.spoiled,w.metrics.lost,id);
      if(report.reportingOnly)assert.equal(w.bins["prep marker"]?.raw.changed??0,0,id);
      assert.equal(all.wins,w.metrics.wins,id);assert.equal(all.losses,w.metrics.losses,id);
      assert.ok(all.changed>=w.metrics.changed,id);
      for(const keys of [["seen","unseen"],["min","other governor"],
        ["report head","report marker","report dependent","prep head","prep marker","prep dependent"]]){
        for(const [k,v] of Object.entries(all))
          assert.equal(keys.reduce((n,x)=>n+(w.bins[x]?.raw[k]??0),0),v,id+" "+k);
      }
    }else if(w.metrics)assert.equal(w.metrics.changed,0,id);
    for(const [k,b] of Object.entries(w.bins??{}))merge(g.bins[k]??=blank(),b);
    for(const [k,b] of Object.entries(w.compounds??{}))add(g.compounds[k]??={},b);
    groups.set(w.group,g);
  }
}
console.log("| Group | Works with retained rows / total | Rows | Marked words | Changed endings | Fixed | Spoiled | Other known | Unknown | Word wins / losses |");
console.log("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|");
for(const [name,g] of groups){
  const r=g.bins.all?.raw??{};
  console.log("| "+[name,g.scored+" / "+g.works,g.rows,g.metrics.marked??0,...["changed","corrected","spoiled","other","unknown"].map(k=>r[k]??0),
    (r.wins??0)+" / "+(r.losses??0)].join(" | ")+" |");
}
console.log("\n| Group / subset | Distinct pair-roles | Changed | Fixed / spoiled / other / unknown | Word wins / losses | Weighted wins / losses |");
console.log("|---|---:|---:|---:|---:|---:|");
for(const [name,g] of groups)for(const k of ["seen","unseen","min","other governor","report head","report marker","prep marker"]){
  const b=g.bins[k];
  if(!b?.raw.changed)continue;
  const r=b.raw,w=b.weighted;
  console.log("| "+[name+" / "+k,b.distinct,r.changed,[r.corrected,r.spoiled,r.other,r.unknown].join(" / "),
    r.wins+" / "+r.losses,w.wins.toFixed(2)+" / "+w.losses.toFixed(2)].join(" | ")+" |");
}
console.log("\n| Compound cue | Occurrences | Labeled markers | Ḍamma | Kasra | Changed |");
console.log("|---|---:|---:|---:|---:|---:|");
for(const [name,g] of groups)for(const [key,c] of Object.entries(g.compounds))
  console.log("| "+[name+" / "+key,c.tokens,c.labeled,c.damma,c.kasra,c.changed].join(" | ")+" |");
