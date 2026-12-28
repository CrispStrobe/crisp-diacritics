import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import init from "../../dist/vowel.mjs";
import { parse } from "./prepare_model.mjs";
import { sha } from "./model_io.mjs";
export const q8Hashes={model:"9f4d5564611149d8f062fb1580c5e6bda22ef7e105ae34f1e5c9408c1c4b73ae",wasm:"2bc843a8eb77de06c922513f000e5b95121ddeabca76dea80dcecff07400665b"};
export async function q8Local(){
  const wasm=readFileSync(new URL("../../dist/vowel.wasm",import.meta.url));
  const model=readFileSync(new URL("../../dist/arabic-q8_0.gguf",import.meta.url));
  assert.equal(sha(wasm),q8Hashes.wasm);assert.equal(sha(model),q8Hashes.model);
  const mod=new WebAssembly.Module(wasm);
  // Published worker build lacks Node file loading; supply exact local bytes
  // through Emscripten's documented instantiation hook. No runtime edits.
  const engine=await init({instantiateWasm:(i,c)=>c(new WebAssembly.Instance(mod,i))});
  engine.FS.writeFile("/model.gguf",new Uint8Array(model));
  try{assert.equal(engine._vowel_open(),1);}finally{engine.FS.unlink("/model.gguf");}
  return row=>{
    const tokens=row.map(w=>w.w),result=[];
    // Keep reader boundaries; split only long groups at a word boundary.
    let start=0;
    while(start<tokens.length){
      let end=start+1,len=tokens[start].length;
      while(end<tokens.length&&len+1+tokens[end].length<=512)len+=1+tokens[end++].length;
      if(len>512)return null;
      const str=tokens.slice(start,end).join(" ");
      const output=engine.ccall("vowel_restore","string",["string"],[str]),words=parse(output??"");
      if(words.length!==end-start||words.some((w,j)=>w.w!==tokens[start+j]))return null;
      result.push(...words.map(w=>w.m.join(":")));start=end;
    }
    return result;
  };
}
