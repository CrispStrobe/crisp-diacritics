import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { download } from "./download.mjs";
import { rows,parse,holdoutIndex } from "./prepare_model.mjs";
import { readerRows } from "./reader_rows.mjs";
import { sample } from "./paired.mjs";
import { prosePredictions } from "./font_model.mjs";
export const manifestURL=new URL("neural-inputs.json",import.meta.url);
export function inputs(){
  const m=JSON.parse(readFileSync(manifestURL)),all=Object.entries(m);
  const authors=s=>new Set(all.filter(([,p])=>p.split===s).map(([,p])=>p.author));
  for(const [id,p] of all){
    assert.match(p.pin,/^[0-9a-f]{40}$/u,id);assert.match(p.hash,/^[0-9a-f]{64}$/u,id);
    assert.ok(p.author&&p.family&&Number.isInteger(p.limit)&&p.limit>0,id);
    assert.equal(p.role,{train:"neural-fit",dev:"neural-calibration",test:"evaluation-only"}[p.split],id);
    if(p.split!=="test")assert.equal(p.licence,"CC-BY-4.0",id);
    for(const s of ["train","dev","test"].filter(s=>s!==p.split))assert.ok(!authors(s).has(p.author),id);
    if(p.split==="test")assert.ok(!["al-kulayni","al-mawardi"].includes(p.author),id);
  }
  return all;
}
export async function sourceLines(cache,id,p){
  const text=await download(cache,id,p);
  if(p.format==="vpl")return text.split(/\r?\n/u).filter(Boolean).map(s=>{
    const m=/^[A-Z0-9]{3} \d+:\d+ (.+)$/u.exec(s);if(!m)throw Error("Verse layout: "+id);return m[1];
  });
  if(p.format==="tanzil"){
    const selected=text.split(/\r?\n/u).filter(s=>/^\d+\|\d+\|/u.test(s));
    assert.equal(selected.length,6236);return selected.map(s=>s.replace(/^\d+\|\d+\|/u,""));
  }
  return rows(text,p);
}
export function reserve(lines,p){
  if(!p.priorLimit)return {lines,excluded:0};
  const old=sample(lines,p.priorLimit),seen=new Set(old);
  const idx=holdoutIndex(old.map(parse)),remaining=lines.filter(s=>!seen.has(s));
  const kept=[];
  idx.screen(remaining,s=>kept.push(s));
  return {lines:kept,excluded:lines.length-kept.length};
}
export function makeReader(lines,p,blocked,shape=true){
  const fresh=reserve(lines,p),reader=[];
  const selected=sample(fresh.lines,p.limit);
  const {kept,counts}=blocked.screen(selected,line=>reader.push(...readerRows(line)));
  blocked.add(kept);
  const bases=shape&&reader.length?prosePredictions(reader):[];
  return {reader,bases,counts:{...counts,previousExcluded:fresh.excluded}};
}
