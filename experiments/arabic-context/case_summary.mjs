import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { add,blank,choose } from "./case_metrics.mjs";

const [path,fitPath,speedPath]=process.argv.slice(2);
if(!path||!fitPath||!speedPath)throw Error("Expected EVAL_REPORT FIT_REPORT SPEED_REPORT");
const r=JSON.parse(readFileSync(path)),f=JSON.parse(readFileSync(fitPath)),speed=JSON.parse(readFileSync(speedPath));
for(const k of ["article","manifest","fit","development","selection"])assert.deepEqual(f[k],r[k],k);
assert.ok(r.selection);
const dev=Object.fromEntries(Object.entries(r.development).map(([m,v])=>[m,v.authors]));
const modes=Object.keys(dev),thresholds=Object.keys(dev[modes[0]]).map(Number);
assert.deepEqual(choose(dev,thresholds,modes),r.selection);
const families={},works={};
for(const [id,p] of Object.entries(r.test)){
  const g=families[p.family]??={works:0,rows:0,metrics:blank(),kitab:0,prose:0,positions:0,recovered:{kitab:0,prose:0,reporting:0,case:0}};
  g.works++;g.rows+=p.counts.kept;
  if(!p.metrics)continue;
  const q=p.metrics,w=p.whole;
  assert.equal(q.wins-q.losses,q.exact-q.priorExact,id);
  assert.equal(q.fixed-q.spoiled,q.final-q.priorFinal,id);
  assert.equal(q.edits,q.fixed+q.spoiled+q.other+q.unlabeled,id);
  assert.equal(w.marked,q.marked,id);
  assert.equal(w.before,q.priorExact,id);assert.equal(w.after,q.exact,id);
  assert.equal(w.addedMarks+w.removedMarks,0,id);
  add(g.metrics,q);
  g.kitab+=p.kitab.after;g.prose+=p.prose.after;g.positions+=w.positions;
  const recovered={kitab:p.kitab.recoveredAfter,prose:p.prose.recoveredAfter,reporting:w.recoveredBefore,case:w.recoveredAfter};
  add(g.recovered,recovered);
  works[id]={family:p.family,counts:p.counts,metrics:q,kitab:p.kitab.after,prose:p.prose.after,positions:w.positions,recovered};
}
const summary={article:r.article,manifest:r.manifest,model:{sha256:f.candidateSha256,bytes:f.candidateBytes,
  weightBytes:r.fit[r.selection.mode].bytes,weightSha256:r.fit[r.selection.mode].weights},
  fit:r.fit[r.selection.mode],selection:r.selection,calibration:Object.fromEntries(modes.map(m=>[m,choose(dev,thresholds,[m])])),
  selectedCalibrationAuthors:dev[r.selection.mode][r.selection.threshold],families,works,
  speed:{words:speed.words,medianMs:speed.median}};
console.log(JSON.stringify(summary,null,2));
