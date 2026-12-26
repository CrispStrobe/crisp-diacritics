import { createHash } from "node:crypto";
import { realpathSync, lstatSync, writeFileSync, unlinkSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { gzipSync, gunzipSync } from "node:zlib";
import { trainModel } from "./context_model.mjs";

export const settings={epochs:2,bits:16,seed:127};
export const sha=bytes=>createHash("sha256").update(bytes).digest("hex");
export const decode=bytes=>new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(bytes);
const bytes=4*16*(1<<settings.bits);
const magic="Crisp Arabic contextual endings v1";

export function pack(model) {
  const values=model.weights();
  const raw=Buffer.alloc(bytes);
  if(values.byteLength!==bytes)throw Error("Wrong model dimensions");
  values.forEach((v,i)=>raw.writeFloatLE(v,4*i));
  return Buffer.concat([Buffer.from(magic+"\n"+sha(raw)+"\n"),gzipSync(raw)]);
}

export function unpack(blob) {
  const offset=magic.length+66;
  if(blob.subarray(0,magic.length+1).toString()!==magic+"\n" || blob[offset-1]!==10)
    throw Error("Unknown model");
  const raw=gunzipSync(blob.subarray(offset),{maxOutputLength:bytes});
  if(raw.length!==bytes || sha(raw)!==blob.subarray(magic.length+1,offset-1).toString())
    throw Error("Damaged model");
  const initial=new Float32Array(bytes/4);
  for(let i=0;i<initial.length;i++){
    initial[i]=raw.readFloatLE(4*i);
    if(!Number.isFinite(initial[i]))throw Error("Invalid weight");
  }
  return trainModel([],[],{...settings,initial});
}

export function destinations(paths) {
  const resolved=paths.map(path=>{
    const target=resolve(path);
    const canonical=join(realpathSync(dirname(target)),basename(target));
    if(lstatSync(canonical,{throwIfNoEntry:false}))throw Error("Output already exists: "+path);
    return canonical;
  });
  if(new Set(resolved).size!==resolved.length)throw Error("Output paths must differ");
  return resolved;
}

// Exclusive creation protects existing files even if a path appears after validation.
export function publish(paths, contents) {
  if(paths.length!==contents.length)throw Error("Output count mismatch");
  const created=[];
  try {
    paths.forEach((path,i)=>{
      writeFileSync(path,contents[i],{flag:"wx",mode:0o600});
      created.push(path);
    });
  } catch(error) {
    for(const path of created)unlinkSync(path);
    throw error;
  }
}
