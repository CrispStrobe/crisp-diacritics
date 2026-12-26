// Explicit local training and offline export. No downloads during restore.
import { readFileSync, writeFileSync, mkdirSync, existsSync } from "node:fs";
import { join } from "node:path";
import { trainModel, endingsOnly, retainEnding, splitModel } from "./context_model.mjs";
import { trainLexicon } from "./lexicon_model.mjs";
import { rows, prepare, holdout } from "./prepare_model.mjs";
import { checkPreservation } from "./check_preservation.mjs";
import { restore } from "./restore_model.mjs";
import { score } from "./score_model.mjs";
import { kitabPredictions, prosePredictions } from "./font_model.mjs";
import { sha, settings, pack, unpack, destinations, publish, decode } from "./model_io.mjs";
import { verify } from "./verify_model.mjs";

const manifest=name=>JSON.parse(readFileSync(new URL(name,import.meta.url),"utf8"));
async function download(cache,id,pin){
  const local=join(cache,pin.hash);
  let bytes;
  if(existsSync(local))bytes=readFileSync(local);
  else{
    const url="https://huggingface.co/datasets/cstr/crispfolio-sources/resolve/"+pin.pin+"/"+pin.file;
    for(let attempt=0;attempt<3;attempt++){
      try {
        const r=await fetch(url,{signal:AbortSignal.timeout(45000)});
        if(!r.ok)throw Error(id+" HTTP "+r.status);
        bytes=Buffer.from(await r.arrayBuffer());
        if(sha(bytes)!==pin.hash)throw Error(id+" digest mismatch");
        break;
      } catch(error) {
        if(attempt===2)throw error;
        await new Promise(resolve=>setTimeout(resolve,1500*(attempt+1)));
      }
    }
  }
  if(sha(bytes)!==pin.hash)throw Error(id+" SHA-256");
  if(!existsSync(local))writeFileSync(local,bytes,{flag:"wx"});

  if(pin.bytes && bytes.length!==pin.bytes)throw Error(id+" size");
  return decode(bytes);
}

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
  const lexicon=trainLexicon(train);
  const report={method:"HarfBuzz",settings,preservation,trainRows:train.length,
    trainWords:base.length,modelSha256:sha(weights),works:{},holdouts:{}};
  function evaluate(r){
    const pred=[kitabPredictions(r),prosePredictions(r)];
    const results={};
    for(const [name,fn] of Object.entries({perceptron:model,endings:ending,retained,lexicon,
        final:retainEnding(final),split})){
      results[name]=score(r,pred,fn);
    }
    return results;
  }
  for(const [id,r] of Object.entries(test))report.works[id]=evaluate(r);
  verify(report);
  // No evaluation-only source participates in fitting, even in overlap filtering.
  if(extra)for(const [id,pin] of Object.entries(manifest("holdouts.json"))){
    if(pin.role!=="evaluation-only")throw Error("Holdout role mismatch");
    const source=await download(cache,id,pin);
    const lines=rows(source,pin);
    if(lines.length!==pin.rows)throw Error(id+" row count");
    const {kept,counts}=holdout(lines,train);
    if(!kept.length)throw Error("Empty holdout "+id);
    report.holdouts[id]={counts,metrics:evaluate(kept)};
  }
  publish(paths,[JSON.stringify(report,null,2)+"\n",weights]);
}

const [command,...args]=process.argv.slice(2);
if(command==="fit" && (args.length===3||(args.length===4&&args[3]==="--holdouts"))){
  await fit(...args);
}else if(command==="restore"&&args.length===3){
  const [weights,input,output]=args;
  const paths=destinations([output]);
  const model=unpack(readFileSync(weights));
  const result=restore(decode(readFileSync(input)),prosePredictions,model);
  publish(paths,[result]);
}else{
  throw Error("Expected fit CACHE REPORT MODEL [--holdouts] or restore MODEL INPUT OUTPUT");
}
