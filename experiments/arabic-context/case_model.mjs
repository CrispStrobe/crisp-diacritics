// Final-vowel substitution classifier. Only observed, comparable final
// marks supervise the model. Bare or disputed reference positions are unknown.
import { chainRole,chainGovernor } from "./chain.mjs";
import { abdMarker } from "./compound.mjs";

export const vowels=["ً","ٌ","ٍ","َ","ُ","ِ","ْ"];
export const variants=["word","context","affix"];
const K=vowels.length, bins=1<<15;
export function label(mark) {
  const match=/^(ّ?)([ً-ِْ])$/u.exec(mark??"");
  return match?{sh:match[1],id:vowels.indexOf(match[2])}:null;
}
const fold=w=>(w??"#").replace(/[أإآ]/gu,"ا").replaceAll("ى","ي");
const hash=s=>{let h=2166136261;for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619);return (h^(h>>>16))&(bins-1)};
const prepositions=/^[وف]?(?:من|عن|في|على|إلى|حتى|ب|ل|ك)$/u;
const connectors=/^(?:إن|أن|كان|ليس|لم|لن|لا|ما|يا|قد|إذ|إذا|ثم)$/u;
function shape(w){
  return [w.startsWith("ال"),w.startsWith("وال")||w.startsWith("فال"),
    w.endsWith("ون"),w.endsWith("ين"),w.endsWith("ات"),w.endsWith("ة"),
    w.endsWith("ان"),w.endsWith("ه"),w.endsWith("هم"),w.endsWith("ا"),
    w.endsWith("ي"),w.length<=3].map(Number).join("");
}
export function caseFeatures(row,i,base,mode="affix"){
  if(!variants.includes(mode))throw Error("Invalid feature variant");
  const w=fold(row[i].w),l=fold(row[i-1]?.w),r=fold(row[i+1]?.w),ll=fold(row[i-2]?.w),rr=fold(row[i+2]?.w);
  const m=base.split(":"),f=m.at(-1),p=m.at(-2)??"#";
  // No reference mark is read by this function, including neighbor labels.
  const a=["bias","base="+f,"word="+w,"word/base="+w+"/"+f,
    "prevMark="+p+"/"+f,"last="+w.slice(-1)+"/"+f];
  if(mode!=="word"){
    const role=chainRole(row,i)??"#";
    a.push("left="+l,"right="+r,"left/base="+l+"/"+f,"right/base="+r+"/"+f,
      "lw="+l+"/"+w,"wr="+w+"/"+r,"role="+role+"/"+f,
      "compound="+Number(abdMarker(row,i))+"/"+f,
      "leftCue="+(chainGovernor(row[i-1]?.w??"")??(prepositions.test(l)?"prep":connectors.test(l)?"connector":"#"))+"/"+f,
      "rightCue="+(prepositions.test(r)?"prep":connectors.test(r)?"connector":"#")+"/"+f,
      "boundary="+Number(i===0)+"/"+Number(i===row.length-1)+"/"+f);
  }
  if(mode==="affix"){
    a.push("shape="+shape(w)+"/"+f,"lshape="+shape(l)+"/"+f,"rshape="+shape(r)+"/"+f,
      "l2="+ll+"/"+f,"r2="+rr+"/"+f,"lEnd="+l.slice(-2)+"/"+f,"rStart="+r.slice(0,2)+"/"+f);
    for(let n=1;n<=4;n++)if(w.length>=n){
      a.push("pre"+n+"="+w.slice(0,n)+"/"+f,"suf"+n+"="+w.slice(-n)+"/"+f);
    }
    a.push("left+suf="+l+"/"+w.slice(-2)+"/"+f,"right+pre="+r+"/"+w.slice(0,2)+"/"+f);
  }
  return Uint32Array.from(new Set(a.map(s=>hash(s)*K)));
}
function eligibleVote(vote){
  const j=vote.m.length-1;
  // Do not undo an already accepted correction or change the presence of marks.
  return vote.diff[j]<=20?label(vote.m[j]):null;
}
export function candidate(row,i,base,prior){return eligibleVote(prior(row,i,base));}
export function trainingExamples(rows,bases,prior,mode){
  const examples=[],stats={words:0,eligible:0,unknown:0,incomparable:0,labels:0};
  let index=0;
  for(const row of rows)for(let i=0;i<row.length;i++){
    const base=bases[index++],old=candidate(row,i,base,prior);stats.words++;
    if(!old)continue;
    stats.eligible++;
    const mark=row[i].m.at(-1),gold=label(mark);
    if(!mark){stats.unknown++;continue;}
    if(!gold||old.sh!==gold.sh){stats.incomparable++;continue;}
    stats.labels++;
    examples.push({x:caseFeatures(row,i,base,mode),y:gold.id});
  }
  if(index!==bases.length)throw Error("Misaligned prediction count");
  return {examples,stats};
}
function distribution(x,w,scores){
  scores.fill(0);
  for(const f of x)for(let k=0;k<K;k++)scores[k]+=w[f+k];
  let best=0;for(let k=1;k<K;k++)if(scores[k]>scores[best])best=k;
  return best;
}
export function fitCase(examples,{epochs=4,seed=127}={}){
  if(!examples.length)throw Error("No case labels");
  const w=new Float32Array(bins*K),avg=new Float32Array(w.length),scores=new Float32Array(K);
  const order=Uint32Array.from(examples.keys());
  for(let epoch=0;epoch<epochs;epoch++){
    for(let i=order.length-1;i>0;i--){
      seed=(Math.imul(seed,1664525)+1013904223)>>>0;
      const j=seed%(i+1),t=order[i];order[i]=order[j];order[j]=t;
    }
    for(const i of order){
      const {x,y}=examples[i],k=distribution(x,w,scores);
      if(k!==y)for(const f of x){w[f+y]++;w[f+k]--;}
    }
    for(let i=0;i<w.length;i++)avg[i]+=w[i]/epochs;
  }
  return avg;
}
export function caseGuess(weights,row,i,base,prior,mode,vote){
  const old=vote?eligibleVote(vote):candidate(row,i,base,prior);
  if(!old)return null;
  const scores=new Float32Array(K),best=distribution(caseFeatures(row,i,base,mode),weights,scores);
  if(best===old.id)return null;
  let second=-Infinity;
  for(let k=0;k<K;k++)if(k!==best)second=Math.max(second,scores[k]);
  return {next:old.sh+vowels[best],margin:scores[best]-second};
}
export function caseTrial(prior,weights,mode,threshold){
  if(weights.length!==bins*K||!Number.isFinite(threshold)||threshold<0)throw Error("Invalid case model");
  return (row,i,base)=>{
    const vote=prior(row,i,base),j=vote.m.length-1;
    const guess=caseGuess(weights,row,i,base,prior,mode,vote);
    if(guess&&guess.margin>threshold){vote.alt[j]=guess.next;vote.diff[j]=21;}
    return vote;
  };
}
