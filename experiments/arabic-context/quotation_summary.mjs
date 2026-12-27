import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { quotationPins } from "./dialogue.mjs";
const report=JSON.parse(readFileSync(process.argv[2],"utf8"));
const pins=quotationPins(report.dialogue);
assert.deepEqual(Object.keys(report.works),Object.keys(pins));
const totals=new Map();
const details=[];
const row=(id,m)=>"| "+[id,m.kept,m.words,m.kitab,m.article,m.verse,m.all,m.wins+" / "+m.losses,m.positions,m.kitabPos,m.articlePos,m.versePos,m.allPos].join(" | ")+" |";
const add=(m,key,n)=>{assert.ok(Number.isSafeInteger(n)&&n>=0);m[key]=(m[key]??0)+n;};
for(const [id,{counts,group,metrics}] of Object.entries(report.works)){
  assert.equal(group,pins[id].group);
  const own={kept:counts.kept};
  if(!totals.has(group)) totals.set(group,{});
  add(totals.get(group),"kept",counts.kept);
  for(const [kind,m] of Object.entries(metrics)){
    assert.ok(["outside","verse","speech","ambiguous","prefix"].includes(kind));
    assert.deepEqual(m.verse,kind==="verse"?m.kitab:m.article);
    const routed=kind==="verse"||kind==="speech";
    assert.deepEqual(m.all,routed?m.kitab:m.article);
    assert.equal(m.kitab.words-m.article.words,m.wins-m.losses);
    const key=group+" · "+kind;
    if(!totals.has(key)) totals.set(key,{kept:"—"});
    for(const target of [own,totals.get(group),totals.get(key)]){
      for(const field of ["words","positions"]) add(target,field,m[field]);
      for(const name of ["article","kitab","all","verse"]){
        add(target,name,m[name].words);
        add(target,name+"Pos",m[name].positions);
      }
      add(target,"wins",routed?m.wins:0);
      add(target,"losses",routed?m.losses:0);
    }
  }
  if (report.dialogue && counts.kept===0 && !Object.keys(metrics).length) {
    details.push("| "+id+" | 0 | — | — | — | — | — | — | — | — | — | — | — |");
    continue;
  }
  assert.ok(own.words>0);
  details.push(row(id,own));
}
function table(title,lines){
  console.log("\n## "+title+"\n");
  console.log("| Input | Rows | Words | K | A | V | Q | Q wins / losses vs A | Positions | K | A | V | Q |");
  console.log("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|");
  console.log(lines.join("\n"));
}
table("By group and delimiter",Array.from(totals,([label,m])=>row(label,m)));
table("By source",details);
