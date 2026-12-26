import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const expected=JSON.parse(readFileSync(new URL("compact-model-eval.json",import.meta.url)));
const retained=JSON.parse(readFileSync(new URL("retained-harfbuzz.json",import.meta.url)));
const preservation=JSON.parse(readFileSync(new URL("preservation.json",import.meta.url)));
export function verify(actual) {
assert.deepEqual(actual.preservation,preservation);
assert.equal(actual.method,"HarfBuzz");
for(const k of ["trainRows","trainWords"])assert.equal(actual[k],expected[k]);
for(const k of ["epochs","bits","seed"])assert.equal(actual.settings[k],expected.settings[k]);
assert.deepEqual(Object.keys(actual.works).sort(),Object.keys(expected.works).sort());
const errors=[];
for(const [id,r] of Object.entries(actual.works)){
  assert.deepEqual(r.retained.all.model,retained.works[id].retained);
  for(const name of ["perceptron","endings"]){
    for(const group of ["all","dense"]){
      const ref=expected.works[id][name][group],got=r[name][group];
      for(const sys of Object.keys(ref)){
        for(const [metric,n] of Object.entries(ref[sys])){
          if(got[sys]?.[metric]!==n)errors.push([id,name,group,sys,metric,n,got[sys]?.[metric]]);
        }
      }
    }
  }
  for(const k of ["endings","retained"]){
    assert.equal(r[k].all.model.internal,r[k].all.prose.internal);
  }
  assert.ok(r.retained.all.model.missing<=r.endings.all.model.missing);
}
if(errors.length)console.error("Mismatches",errors.length,JSON.stringify(errors.slice(0,12)));
assert.equal(errors.length,0);
console.log("Verified",Object.keys(actual.works).length,"edition reports");

}
