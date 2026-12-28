import { gzipSync,gunzipSync } from "node:zlib";
import { readFileSync } from "node:fs";
import { sha } from "./model_io.mjs";
import { variants } from "./case_model.mjs";

const magic="Crisp Arabic case experiment v1";
const n=(1<<15)*7, bytes=n*4;
const manifest=()=>sha(readFileSync(new URL("case-inputs.json",import.meta.url)));
const article="9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90";
function check(policy){
  if(policy.article!==article||policy.manifest!==manifest()||
    !variants.includes(policy.mode)||!Number.isFinite(policy.threshold)||policy.threshold<0)
    throw Error("Incompatible case experiment policy");
}
export function packCase(w,selection,articleBytes){
  const policy={mode:selection.mode,threshold:selection.threshold,article:sha(articleBytes),manifest:manifest()};
  check(policy);
  if(!(w instanceof Float32Array)||w.length!==n)throw Error("Wrong case dimensions");
  const raw=Buffer.alloc(bytes);
  for(let i=0;i<n;i++){
    if(!Number.isFinite(w[i]))throw Error("Invalid weight");
    raw.writeFloatLE(w[i],i*4);
  }
  const header=Buffer.from(JSON.stringify(policy)+"\n");
  const digest=sha(Buffer.concat([header,raw]));
  return Buffer.concat([Buffer.from(magic+"\n"+digest+"\n"),header,gzipSync(raw)]);
}
export function unpackCase(file,articleBytes){
  const start=magic.length+1,second=start+65;
  if(file.subarray(0,start).toString()!==magic+"\n"||file[second-1]!==10||
    !/^[a-f0-9]{64}$/u.test(file.subarray(start,second-1).toString()))throw Error("Invalid case model header");
  const end=file.indexOf(10,second)+1;
  if(end<=second||end>second+1024)throw Error("Invalid case policy header");
  const header=file.subarray(second,end),policy=JSON.parse(header.toString());
  check(policy);
  if(sha(articleBytes)!==policy.article)throw Error("Wrong article model");
  const raw=gunzipSync(file.subarray(end),{maxOutputLength:bytes});
  if(raw.length!==bytes||sha(Buffer.concat([header,raw]))!==file.subarray(start,second-1).toString())throw Error("Damaged case model");
  const w=new Float32Array(n);
  for(let i=0;i<n;i++){
    w[i]=raw.readFloatLE(i*4);
    if(!Number.isFinite(w[i]))throw Error("Invalid weight");
  }
  return {w,policy};
}
