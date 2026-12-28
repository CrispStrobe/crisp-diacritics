import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { parse,holdoutIndex } from "./prepare_model.mjs";
import { sourceLines,reserve } from "./neural_data.mjs";
import { sample } from "./paired.mjs";
import { readerRows } from "./reader_rows.mjs";
import { prosePredictions } from "./font_model.mjs";

export const morphManifest=new URL("morph-inputs.json",import.meta.url);
const registry=name=>Object.entries(JSON.parse(readFileSync(new URL(name,import.meta.url))));
export const tierA=new Set(["CC-BY-4.0","Unlicense","LicenseRef-Public-Domain"]);
export function morphInputs(){
  const all=registry("morph-inputs.json"),roles={train:"morph-fit",calibrate:"transition-fit",validate:"policy-validation",test:"evaluation-only"};
  const authors=new Map(),hashes=new Set();
  for(const [id,p] of all){
    assert.equal(p.role,roles[p.split],id);assert.ok(p.role&&p.author&&p.family&&Number.isInteger(p.limit)&&p.limit>0,id);
    assert.match(p.pin,/^[0-9a-f]{40}$/u,id);assert.match(p.hash,/^[0-9a-f]{64}$/u,id);
    assert.ok(!hashes.has(p.hash),id);hashes.add(p.hash);
    if(p.split!=="test")assert.ok(tierA.has(p.licence),id+" not Tier A");
    assert.ok(!authors.has(p.author)||authors.get(p.author)===p.split,id+" author overlap");
    authors.set(p.author,p.split);
  }
  assert.equal(authors.get("al-kulayni"),"train");assert.equal(authors.get("al-mawardi"),"train");
  return all;
}
// Exclude both previous learned-classifier samples when available. Use their
// pre-screened candidate rows (a superset of actual retained samples).
export function freshLines(lines,p){
  const old=registry("case-inputs.json").find(([,q])=>q.hash===p.hash&&q.split==="test")?.[1];
  const neural=registry("neural-inputs.json").find(([,q])=>q.hash===p.hash&&q.split==="test")?.[1];
  const candidates=[];
  if(old)candidates.push(...sample(lines,old.limit));
  if(neural){
    if(neural.priorLimit)candidates.push(...sample(lines,neural.priorLimit));
    candidates.push(...sample(reserve(lines,neural).lines,neural.limit));
  }
  // The earlier compound evaluation used these additional legal/historical
  // witnesses, including ones not present in the neural registry.
  const compound=registry("compound-tier-b-inputs.json").find(([,q])=>q.hash===p.hash)?.[1];
  if(compound)candidates.push(...sample(lines,compound.limit));
  if(!candidates.length)return {lines,excluded:0};
  const exact=new Set(candidates),idx=holdoutIndex(candidates.map(parse)),remaining=lines.filter(x=>!exact.has(x)),kept=[];
  idx.screen(remaining,s=>kept.push(s));
  return {lines:kept,excluded:lines.length-kept.length};
}
export async function prepareMorph(cache,id,p,blocked,{fresh=false}={}){
  const lines=await sourceLines(cache,id,p),cut=fresh?freshLines(lines,p):{lines,excluded:0},reader=[];
  const selected=sample(cut.lines,p.limit);
  const {kept,counts}=blocked.screen(selected,s=>reader.push(...readerRows(s)));
  blocked.add(kept);
  const bases=reader.length?prosePredictions(reader):[];
  return {reader,bases,counts:{...counts,previousExcluded:cut.excluded},kept};
}
