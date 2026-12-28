import { readFileSync } from "node:fs";
import { prosePredictions,kitabPredictions } from "./font_model.mjs";
import { paired } from "./paired.mjs";
import { caseTrial } from "./case_model.mjs";
import { scoreCases } from "./case_metrics.mjs";
import { buildCase } from "./case_fit.mjs";
import { destinations,publish } from "./model_io.mjs";
import assert from "node:assert/strict";

const [cache,file,output]=process.argv.slice(2);
if(process.argv.length!==5)throw Error("Expected CACHE ARTICLE_MODEL REPORT");
const paths=destinations([output]),blob=readFileSync(file);
const {report,selected,weights,prior,prepare,test}=await buildCase(cache,blob);
// Even a failed calibration is a valid result; do not select on test evidence.
if(selected){
  const {mode,threshold}=selected,w=weights[mode],candidate=caseTrial(prior,w,mode,threshold);
  const identity=(row,i,base)=>{const m=base.split(":");return {m,alt:m,diff:m.map(()=>0)}};
  // Keep the holdout independent of training and calibration, and avoid
  // duplicate passages across test works. Same-source authors are reported by family.
  for(const [id,p] of test){
    const {reader,counts}=await prepare(id,p);
    if(!reader.length){report.test[id]={family:p.family,counts};continue;}
    const bases=prosePredictions(reader),kitab=kitabPredictions(reader);
    const metrics=scoreCases(reader,bases,prior,w,mode,[threshold])[threshold];
    const whole=paired(reader,bases,prior,candidate);
    assert.equal(whole.before,metrics.priorExact);assert.equal(whole.after,metrics.exact);
    assert.equal(whole.addedMarks+whole.removedMarks,0);
    report.test[id]={family:p.family,counts,metrics,
      kitab:paired(reader,kitab,identity,identity),prose:paired(reader,bases,identity,identity),whole};
    console.log("result",id,metrics.fixed,metrics.spoiled,metrics.other,metrics.unlabeled,metrics.wins,metrics.losses);
    global.gc?.();
  }
}
publish(paths,[JSON.stringify(report,null,2)+"\n"]);
