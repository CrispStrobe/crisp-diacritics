// Explicit local training and offline export. No downloads during restore.
import { chainTrial } from "./chain.mjs";
import { readFileSync, mkdirSync } from "node:fs";
import { fitArticle, unpackArticle } from "./article_model.mjs";
import { download } from "./download.mjs";
import { trainModel, endingsOnly, retainEnding, splitModel, selectiveEnding } from "./context_model.mjs";
import { trainLexicon } from "./lexicon_model.mjs";
import { calibrate, gatedEnding, breakdown } from "./calibration.mjs";
import { rows, prepare, holdout, parse } from "./prepare_model.mjs";
import { checkPreservation } from "./check_preservation.mjs";
import { restore } from "./restore_model.mjs";
import { paired, sample } from "./paired.mjs";
import { score } from "./score_model.mjs";
import { kitabPredictions, prosePredictions } from "./font_model.mjs";
import { sha, settings, pack, unpack, destinations, publish, decode } from "./model_io.mjs";
import { verify } from "./verify_model.mjs";

const manifest=name=>JSON.parse(readFileSync(new URL(name,import.meta.url),"utf8"));
async function fit(cache, reportPath, modelPath, extra){
  const paths=destinations([reportPath,modelPath]);
  mkdirSync(cache,{recursive:true});
  const data={},preservation={};
  for(const [id,pin] of Object.entries(manifest("model-inputs.json"))){
    const train=["train.csv","al-kafi.csv"].includes(id);
    if(train!==(pin.role==="train")||pin.licence!=="CC-BY-4.0")throw Error("Invalid fit manifest");
    const source=await download(cache,id,pin);
    data[id]=rows(source,pin);
    if(pin.txt)preservation[id]=checkPreservation(source.slice(0,20000).replace(/[^\n]*$/u,""));
  }
  const {train,test}=prepare(data);
  const base=kitabPredictions(train);
  const weights=pack(trainModel(train,base,settings));
  const model=unpack(weights);
  const ending=endingsOnly(model), retained=retainEnding(model);
  const final=trainModel(train,base,{...settings,target:"final"});
  const internal=trainModel(train,base,{...settings,target:"internal"});
  const split=splitModel(internal,final);
  const selective=selectiveEnding(model,final);
  const lexicon=trainLexicon(train);
  const report={method:"HarfBuzz",settings,preservation,trainRows:train.length,
    trainWords:base.length,modelSha256:sha(weights),works:{},holdouts:{}};
  const development = {};
  let gated;
  function evaluate(r,extended=false,changes=[]){
    const pred=[kitabPredictions(r),prosePredictions(r)];
    const results={paired:paired(r,pred[1],retained,selective,changes)};
    if(results.paired.addedMarks || results.paired.removedMarks)throw Error("Changed mark count");
    if (gated) {
      results.gated = paired(r,pred[1],retained,gated);
      if (results.gated.addedMarks || results.gated.removedMarks ||
          results.gated.changed > results.paired.changed) throw Error("Invalid gate");
      results.pairs = breakdown(changes,"pair");
      results.repeated = breakdown(changes,"phrase",2);
      if (changes.length !== results.paired.changed-results.paired.changesOnEmpty)
        throw Error("Unaccounted substitutions");
    }
    if(extended)return results;
    for(const [name,fn] of Object.entries({perceptron:model,endings:ending,retained,lexicon,
        final:retainEnding(final),split})){
      results[name]=score(r,pred,fn);
    }
    return results;
  }
  const devRows = [];
  for(const [id,r] of Object.entries(test)){
    const changes = [];
    report.works[id]=evaluate(r,false,changes);
    // Exclude the training author's other split and al-Maʿarrī, also in evaluation.
    if(id!=="test.csv" && id!=="Risālat al-malāʾika"){
      development[id]=changes;
      devRows.push(...r);
    }
  }
  verify(report);
  // No evaluation-only source participates in fitting, even in overlap filtering.
  const extended=extra==="--extended"?manifest("extended-inputs.json"):{};
  const collections = [];
  if(extra==="--extended"){
    const rules = calibrate(development);
    report.calibration = {works:Object.keys(development),rules};
    console.log("CALIBRATION",JSON.stringify(report.calibration));
    gated = gatedEnding(retained,selective,rules);
  }
  if(extra)for(const [id,pin] of Object.entries({...manifest("holdouts.json"),...extended})){
    if(pin.role!=="evaluation-only")throw Error("Holdout role mismatch");
    const source=await download(cache,id,pin);
    const lines=rows(source,pin);
    if(pin.rows!==undefined&&lines.length!==pin.rows)throw Error(id+" row count");
    const selected = sample(lines,pin.limit);
    if (pin.group==="hadith") collections.push({id,lines,selected});
    const {kept,counts}=holdout(selected,train);
    if(!kept.length)throw Error("Empty holdout "+id);
    const marked=kept.filter(row=>row.some(word=>word.marked));
    if(!marked.length)throw Error("No supplied labels "+id);
    const metrics=evaluate(marked, Object.hasOwn(extended,id));
    report.holdouts[id]={counts:{...counts,sourceRows:lines.length,scoredRows:marked.length},metrics};
    console.log("PAIRED",JSON.stringify([id,report.holdouts[id].counts,metrics.paired]));
  }
  if(collections.length){
    // Exclude passages from all six original samples, even discarded rows.
    const blocked = [...train,...devRows];
    for(const {selected} of collections) blocked.push(...selected.map(parse));
    report.reserve = {};
    for(const {id,lines,selected} of collections){
      const seen = new Set(selected);
      const candidates = sample(lines.filter(s=>!seen.has(s)),512);
      const {kept,counts} = holdout(candidates,blocked);
      const marked = kept.filter(row=>row.some(word=>word.marked));
      if(!marked.length)throw Error("Empty reserve "+id);
      report.reserve[id] = {counts:{...counts,scoredRows:marked.length},metrics:evaluate(marked,true)};
      blocked.push(...marked);
    }
  }
  publish(paths,[JSON.stringify(report,null,2)+"\n",weights]);
}

const [command,...args]=process.argv.slice(2);
if(command==="fit" && (args.length===3||(args.length===4&&["--holdouts","--extended"].includes(args[3])))){
  await fit(...args);
}else if(command==="fit-article" && args.length===2){
  const [cache,output]=args;
  const paths=destinations([output]);
  publish(paths,[await fitArticle(cache)]);
}else if(["restore","restore-chain","restore-chain-reporting","restore-article","restore-quoted","restore-bracketed"].includes(command) &&
    (args.length===3 || (args.length===4 && args[3]==="--tanwin-on-alif"))){
  const [weights,input,output]=args;
  const paths=destinations([output]);
  const blob=readFileSync(weights);
  const model=command==="restore-chain" || command==="restore-chain-reporting"
    ? chainTrial(retainEnding(unpack(blob)),{reportingOnly:command==="restore-chain-reporting"}) :
    command==="restore" ? unpack(blob) : unpackArticle(blob).narrow;
  const quotePredict=command==="restore-quoted" || command==="restore-bracketed"
    ? kitabPredictions : undefined;
  const result=restore(decode(readFileSync(input)),prosePredictions,model,
    quotePredict,command==="restore-bracketed" ? "verse" : "all",args.length===4);
  publish(paths,[result]);
}else{
  throw Error("Expected fit CACHE REPORT MODEL [--holdouts|--extended] or fit-article CACHE MODEL or restore[-chain|-chain-reporting|-article|-quoted|-bracketed] MODEL INPUT OUTPUT [--tanwin-on-alif]");
}
