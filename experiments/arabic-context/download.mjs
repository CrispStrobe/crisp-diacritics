import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import { sha, decode } from "./model_io.mjs";

export async function download(cache,id,pin){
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
