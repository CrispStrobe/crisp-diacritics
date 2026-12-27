import { correction } from "./context_model.mjs";

function contexts(row,i) {
  const word=row[i].w, next=row[i+1].w;
  const left=row[i-1]?.w ?? "^";
  return ["L "+left+" "+word,"R "+word+" "+next,"W "+word];
}

// Each training row contributes at most one observation per context.
// Ambiguous repeats in one row count against accepting a replacement.
export function fitKasra(rows) {
  const stats=new Map();
  for (const row of rows) {
    const seen=new Map();
    for(let i=0;i+1<row.length;i++){
      const mark=row[i].m.at(-1);
      if(!mark) continue;
      for(const key of contexts(row,i)){
        seen.set(key,seen.has(key) && seen.get(key)!==mark ? "mixed" : mark);
      }
    }
    for (const [key,mark] of seen) {
      const t=stats.get(key)??{n:0,u:0,a:0};
      t.n++;
      t.u+=mark==="ُ";
      t.a+=mark==="َ";
      stats.set(key,t);
    }
  }
  const rules=new Map();
  for (const [key,{n,u,a}] of stats) {
    if (n>=8 && 10*Math.max(u,a)>=9*n) rules.set(key,u>a?"ُ":"َ");
  }
  return rules;
}

export function kasraTrial(prior,rules,allowWord=false) {
  return (row,i,base)=>{
    const vote=prior(row,i,base), j=vote.diff.length-1;
    if(!row[i+1] || vote.diff[j]>20 || vote.m[j]!=="ِ") return vote;
    const matches=contexts(row,i).slice(0,allowWord?3:2).map(k=>rules.get(k)).filter(Boolean);
    if(matches.length && matches.every(x=>x===matches[0])) {
      vote.alt[j]=matches[0];
      vote.diff[j]=21;
    }
    return vote;
  };
}

export function countEndings(rows,baseline,model,observe) {
  const t={labeled:0,correct:0,predictedKasra:0,suppliedKasra:0,correctKasra:0,
    forDamma:0,forFatha:0};
  let index=0;
  for(const row of rows) for(let i=0;i<row.length;i++,index++){
    const gold=row[i].m.at(-1);
    if(!row[i+1] || !gold) continue;
    const result=correction(model,row,i,baseline[index]);
    const predicted=result.split(":").at(-1);
    observe?.(row,i,baseline[index],result);
    t.labeled++;
    t.correct+=predicted===gold;
    t.suppliedKasra+=gold==="ِ";
    if(predicted==="ِ"){
      t.predictedKasra++;
      t.correctKasra+=gold==="ِ";
      t.forDamma+=gold==="ُ";
      t.forFatha+=gold==="َ";
    }
  }
  if(index!==baseline.length) throw Error("Prediction count");
  return t;
}

// Exploratory: allow a half-margin decision only when the learner trained
// on explicit endings independently votes for the same replacement.
export function agreementTrial(prior,observed) {
  return (row,i,base)=>{
    const vote=prior(row,i,base), j=vote.diff.length-1;
    if(!row[i+1] || vote.m[j]!=="ِ" || vote.diff[j]<=10 || vote.diff[j]>20 ||
       !["َ","ُ"].includes(vote.alt[j])) return vote;
    const second=observed(row,i,base);
    if(second.alt[j]===vote.alt[j] && second.diff[j]>10) vote.diff[j]=21;
    return vote;
  };
}
