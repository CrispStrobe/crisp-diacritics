import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {sha,decode} from './model_io.mjs';
import {readerRows} from './reader_rows.mjs';
import {prosePredictions} from './font_model.mjs';
import {denseRow} from './dense_joint.mjs';

export const registry=readFileSync(new URL('dense-inputs.json',import.meta.url));
export function inputs(){
 const {hallberg,storybooks}=JSON.parse(registry),groups=new Map();
 for(const [name,p] of Object.entries(hallberg)){
  assert.equal(p.licence,'CC-BY-4.0');assert.match(p.hash,/^[a-f0-9]{64}$/);assert.match(p.htmlSha256,/^[a-f0-9]{64}$/);
  if(p.translation)assert.ok(p.rights.includes('والترجمة العربية لنص هذا الكتاب مرخصة بموجب رخصة المشاع الإبداعي'));
  if(p.split==='fit'||p.split==='calibrate')assert.equal(p.translation,true);
  for(const k of [p.group,p.author,p.translator,p.reviewer].filter(Boolean)){
   assert.ok(!groups.has(k)||groups.get(k)===p.split,'split leakage '+k);groups.set(k,p.split);
  }
 }
 for(const p of Object.values(storybooks)){assert.equal(p.split,'validate');assert.equal(p.licence,'CC-BY');assert.match(p.pin,/^[0-9a-f]{40}$/);}
 return {hallberg,storybooks};
}
export function source(cache,p){
 const bytes=readFileSync(join(cache,p.hash));assert.equal(sha(bytes),p.hash);assert.equal(bytes.length,p.bytes);return decode(bytes);
}
export function storyBody(raw,p){
 const idx=raw.lastIndexOf('\n##\n');assert.ok(idx>=0);
 const meta=raw.slice(idx+4);assert.match(meta,/^\* License: \[CC-BY\]$/m);assert.match(meta,/^\* Language: ar$/m);
 for(const [k,v] of Object.entries(p.credit))assert.ok(meta.split(/\r?\n/).includes('* '+k+': '+v));
 return raw.slice(0,idx).split(/\r?\n/).filter(s=>s.trim()&&!s.startsWith('#'));
}
export function referencedBody(raw){
 return raw.split(/\r?\n/).filter(s=>s.trim()).map(s=>{
  const m=s.match(/^\d+(?::\d+)?\t([^\t]+)$/u);assert.ok(m,"Missing or invalid source reference");return m[1];
 });
}
export function prepare(cache,p,blocked,{denseOnly=false,story=false,referenced=false}={}){
 const raw=source(cache,p),lines=story?storyBody(raw,p):referenced?referencedBody(raw):raw.split(/\r?\n/).filter(s=>s.trim()),reader=[],dense=[];
 const pass=blocked.screen(lines,(line,parsed)=>{
  const isDense=denseRow(parsed);if(denseOnly&&!isDense)return;
  for(const r of readerRows(line)){reader.push(r);dense.push(isDense);}
 });
 blocked.add(pass.kept);
 const bases=reader.length?prosePredictions(reader):[];
 return {reader,dense,bases,counts:pass.counts,kept:pass.kept};
}
