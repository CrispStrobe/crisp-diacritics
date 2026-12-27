import { correction } from "./context_model.mjs";
import { chainRole,chainGovernor } from "./chain.mjs";

const marker=w=>w==="بن" || w==="ابن";
const normalize=w=>w.replace(/[أإآ]/gu,"ا").replaceAll("ى","ي");
const key=(head,dependent)=>[head,dependent].map(normalize).join(" ");

// Lexical novelty deliberately ignores the governor and marker spelling.
// Count even training chains whose case or syntactic role is unknown.
export function trainingNames(rows){
  const found=new Set();
  for(const row of rows)for(let i=1;i+1<row.length;i++)
    if(marker(row[i].w))found.add(key(row[i-1].w,row[i+1].w));
  return found;
}

export function chainCue(row,i){
  const role=chainRole(row,i);
  if(!role)return;
  const j=marker(row[i].w)?i:marker(row[i+1]?.w)?i+1:i-1;
  return {role,key:key(row[j-1].w,row[j+1].w),governor:row[j-2].w.replace(/^[وف]?(من)$/u,"$1")};
}

// These are diagnostic cues. The current rule should abstain from these
// multi-token heads. Do not infer the case of the second name component.
export function compoundCue(row,i){
  if(!marker(row[i]?.w) || i<3 || !row[i+1])return;
  const [g,a,b]=row.slice(i-3,i).map(w=>w.w);
  const family=a==="عبد"?"abd":["أبو","أبي","أبا"].includes(a)?"abu":null;
  if(family && chainGovernor(g) && !marker(b) && !chainGovernor(b))
    return {family,kind:chainGovernor(g),mark:row[i].m.at(-1)};
}

export function hasChain(row) {
  return row.some((_,i)=>chainRole(row,i)||compoundCue(row,i));
}

function counters(){return {tokens:0,labeled:0,changed:0,unknown:0,corrected:0,spoiled:0,other:0,wins:0,losses:0};}
function add(t,b){
  for(const k of Object.keys(t))t[k]+=b[k];
}
const clean=s=>s.replaceAll("ٰ","");
export function auditChains(rows,base,prior,trial,known) {
  const strata=new Map(), compounds={};
  let index=0,allChanges=0;
  for(const row of rows)for(let i=0;i<row.length;i++,index++){
    const c=compoundCue(row,i);
    if(c){
      const label=c.kind+" "+c.family;
      const t=compounds[label]??={tokens:0,labeled:0,damma:0,kasra:0,changed:0};
      t.tokens++;t.labeled+=!!c.mark;t.damma+=c.mark==="ُ";t.kasra+=c.mark==="ِ";
      t.changed+=correction(trial,row,i,base[index])!==correction(prior,row,i,base[index]);
      compounds[label]=t;
    }
    const a=correction(prior,row,i,base[index]), b=correction(trial,row,i,base[index]);
    allChanges+=a!==b;
    const cue=chainCue(row,i);
    if(!cue) {
      if(a!==b)throw Error("Changed outside a direct chain");
      continue;
    }
    const gold=row[i].m.at(-1), before=a.split(":").at(-1), after=b.split(":").at(-1);
    const changed=a!==b;
    if(changed && (a.length!==b.length || a.split(":").slice(0,-1).join(":")!==b.split(":").slice(0,-1).join(":")))throw Error("Non-final or mark count drift");
    const ref=clean(row[i].m.join(":"));
    const data={tokens:1,labeled:Number(!!gold),changed:Number(changed),
      unknown:Number(changed&&!gold),
      corrected:Number(changed&&!!gold&&before!==gold&&after===gold),
      spoiled:Number(changed&&!!gold&&before===gold&&after!==gold),
      other:Number(changed&&!!gold&&before!==gold&&after!==gold),
      wins:Number(clean(a)!==ref&&clean(b)===ref),
      losses:Number(clean(a)===ref&&clean(b)!==ref)};
    const novelty=known.has(cue.key)?"seen":"unseen";
    for(const label of ["all",novelty,cue.role,cue.role+" / "+novelty,
      cue.governor==="من"?"min":"other governor"]){
      const map=strata.get(label)??new Map();
      // One vote per lexical pair and role, including conflicting labels.
      const k=cue.role+" "+cue.key;
      const t=map.get(k)??counters();
      add(t,data);
      map.set(k,t);strata.set(label,map);
    }
  }
  if(index!==base.length)throw Error("Prediction count");
  const bins={};
  for(const [label,map] of strata){
    const raw=counters(),weighted=counters();
    for(const t of map.values()){
      add(raw,t);
      for(const k of Object.keys(t))weighted[k]+=t[k]/t.tokens;
    }
    bins[label]={distinct:map.size,raw,weighted};
  }
  if((bins.all?.raw.changed??0)!==allChanges)throw Error("Audit edit count");
  return {bins,compounds};
}
