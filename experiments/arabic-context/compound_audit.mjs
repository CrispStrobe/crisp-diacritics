import { correction } from "./context_model.mjs";
import { abdMarker } from "./compound.mjs";

const clean=s=>s.replaceAll("ٰ","");
const normalize=s=>s.replace(/[أإآ]/gu,"ا").replaceAll("ى","ي");
const pair=(row,i)=>normalize(row[i-1].w+" "+row[i+1].w);

export function compoundNames(rows){
  const found=new Set();
  for(const row of rows)for(let i=2;i+1<row.length;i++){
    if(["بن","ابن"].includes(row[i].w)&&row[i-2].w==="عبد")found.add(pair(row,i));
  }
  return found;
}

function counters(){return {targets:0,labeled:0,damma:0,kasra:0,changed:0,unknown:0,fixed:0,spoiled:0,other:0,wins:0,losses:0};}
export function auditCompound(rows,base,prior,trial,known) {
  const strata=new Map();
  let index=0;
  for(const row of rows)for(let i=0;i<row.length;i++,index++){
    const a=correction(prior,row,i,base[index]),b=correction(trial,row,i,base[index]);
    if(!abdMarker(row,i)){
      if(a!==b)throw Error("Changed outside compound marker");
      continue;
    }
    if(a.length!==b.length || a.split(":").slice(0,-1).join(":")!==b.split(":").slice(0,-1).join(":"))
      throw Error("Non-final or mark count drift");
    const gold=row[i].m.at(-1), before=a.split(":").at(-1),after=b.split(":").at(-1);
    const changed=a!==b,ref=clean(row[i].m.join(":"));
    const data={targets:1,labeled:Number(!!gold),damma:Number(gold==="ُ"),kasra:Number(gold==="ِ"),
      changed:Number(changed),unknown:Number(changed&&!gold),
      fixed:Number(changed&&!!gold&&before!==gold&&after===gold),
      spoiled:Number(changed&&!!gold&&before===gold&&after!==gold),
      other:Number(changed&&!!gold&&before!==gold&&after!==gold),
      wins:Number(clean(a)!==ref&&clean(b)===ref),losses:Number(clean(a)===ref&&clean(b)!==ref)};
    const k=pair(row,i);
    for(const label of ["all",known.has(k)?"seen":"unseen"]){
      const map=strata.get(label)??new Map(), t=map.get(k)??counters();
      for(const field of Object.keys(t))t[field]+=data[field];
      map.set(k,t);strata.set(label,map);
    }
  }
  if(index!==base.length)throw Error("Prediction count");
  const bins={};
  for(const [label,map] of strata){
    const raw=counters(),weighted=counters();
    for(const t of map.values()){
      for(const k of Object.keys(t)){raw[k]+=t[k];weighted[k]+=t[k]/t.targets;}
    }
    bins[label]={distinct:map.size,raw,weighted};
  }
  return bins;
}
