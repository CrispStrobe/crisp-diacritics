import { readFileSync } from "node:fs";
import { buildCase } from "./case_fit.mjs";
import { packCase,unpackCase } from "./case_io.mjs";
import { unpackArticle } from "./article_model.mjs";
import { chainTrial } from "./chain.mjs";
import { caseTrial } from "./case_model.mjs";
import { prosePredictions } from "./font_model.mjs";
import { restore } from "./restore_model.mjs";
import { decode,destinations,publish,sha } from "./model_io.mjs";

const [mode,...args]=process.argv.slice(2);
if(mode==="fit"&&args.length===4){
  const [cache,article,model,reportFile]=args,paths=destinations([model,reportFile]);
  const articleBytes=readFileSync(article);
  const {selected,weights,report}=await buildCase(cache,articleBytes);
  if(!selected)throw Error("No case policy passed development calibration");
  const candidate=packCase(weights[selected.mode],selected,articleBytes);
  report.candidateSha256=sha(candidate);report.candidateBytes=candidate.length;
  publish(paths,[candidate,JSON.stringify(report,null,2)+"\n"]);
}else if(mode==="restore-hadith-experimental"&&args.length===4){
  // Explicit research opt-in only. This candidate has documented failures
  // on scripture and some legal/prose witnesses. No automatic genre routing.
  const [article,model,input,output]=args,paths=destinations([output]);
  const articleBytes=readFileSync(article),{w,policy}=unpackCase(readFileSync(model),articleBytes);
  const prior=chainTrial(unpackArticle(articleBytes).prior,{reportingOnly:true});
  const source=decode(readFileSync(input));
  const result=restore(source,prosePredictions,caseTrial(prior,w,policy.mode,policy.threshold));
  publish(paths,[result]);
}else throw Error("Expected fit CACHE ARTICLE_MODEL CASE_MODEL FIT_REPORT or restore-hadith-experimental ARTICLE_MODEL CASE_MODEL INPUT OUTPUT");
