import assert from "node:assert/strict";
import { parse } from "./prepare_model.mjs";
import { correction } from "./context_model.mjs";
import { caseFeatures,caseTrial,fitCase,label,trainingExamples,variants,vowels } from "./case_model.mjs";
import { scoreCases,choose,blank } from "./case_metrics.mjs";

const identity=(row,i,base)=>{const m=base.split(":");return {m,alt:[...m],diff:m.map(()=>0)}};
const row=parse("حَدَّثَنَا زَيْدُ بْنُ عَمْرٍو");
const bare=parse("حدثنا زيد بن عمرو");
const bases=row.map(w=>w.m.map((m,j)=>j===w.m.length-1?"ِ":m).join(":"));
for(const mode of variants){
  // Features may depend on bare context and base font prediction, never on supplied gold.
  for(let i=0;i<row.length;i++)
    assert.deepEqual(caseFeatures(row,i,bases[i],mode),caseFeatures(bare,i,bases[i],mode));
}
assert.deepEqual(vowels.map(v=>label(v).id),[0,1,2,3,4,5,6]);
assert.equal(label("ُّ").sh,"ّ");
for(const invalid of ["","ّ","ٰ","َٰ",null,"َُ"])assert.equal(label(invalid),null);

const data=[...Array.from({length:16},()=>row),bare];
const inputs=data.flatMap(()=>bases);
const {examples,stats}=trainingExamples(data,inputs,identity,"affix");
assert.equal(stats.unknown,bare.length+16*row.filter(w=>!w.m.at(-1)).length);
assert.equal(stats.labels,examples.length);
const weights=fitCase(examples);
assert.deepEqual(weights,fitCase(examples),"fixed seed weights must be deterministic");
const trial=caseTrial(identity,weights,"affix",0);
const before=correction(identity,row,2,bases[2]);
assert.equal(before,"ْ:ِ");
assert.equal(correction(trial,row,2,bases[2]),"ْ:ُ");
const weak=caseTrial(identity,weights,"affix",10000);
assert.equal(correction(weak,row,2,bases[2]),before);
const trusted=(r,i,b)=>{const v=identity(r,i,b);v.alt[v.alt.length-1]="َ";v.diff[v.diff.length-1]=21;return v;};
assert.equal(correction(caseTrial(trusted,weights,"affix",0),row,2,bases[2]),"ْ:َ");
for(const b of ["ْ:","ْ:ّ","ْ:ٰ"])assert.equal(correction(trial,row,2,b),b);
const q=scoreCases([row,bare],[...bases,...bases],identity,weights,"affix",[0,10000]);
assert.ok(q[0].fixed>0&&q[0].unlabeled>0);
assert.equal(q[10000].edits,0);
const good={...blank(),priorExact:100,exact:120,priorFinal:100,final:120,edits:30,fixed:25,spoiled:5};
const bad={...good,exact:99};
assert.equal(choose({word:{0:{a:good,b:bad}}},[0],["word"]),null);
assert.equal(choose({word:{0:{a:good,b:good}}},[0],["word"]).threshold,0);
console.log("Case classifier, label mask, calibration and preservation checks passed");
