import { alignFathatan } from "./fathatan.mjs";
import { parse } from "./prepare_model.mjs";

export function prompts(records) {
  const groups=new Map();
  for (const {sentence,transcription,speaker_id} of records) {
    if (!speaker_id || !sentence || transcription.replace(/[ً-ْٰ]/gu,"")!==sentence)
      throw Error("Misaligned speech transcript");
    if (!groups.has(sentence)) groups.set(sentence,new Map());
    const speakers=groups.get(sentence);
    if (!speakers.has(speaker_id)) speakers.set(speaker_id,new Set());
    speakers.get(speaker_id).add(transcription);
  }
  return groups;
}

// A prompt position gets one vote only when all readings agree, including
// alternate takes by the same reader. Never turn a majority into gold.
export function consensus(speakers) {
  const readings=Array.from(speakers.values()).flatMap(takes=>Array.from(takes,parse));
  if (readings.length===0) throw Error("Empty prompt");
  if (readings.some(row=>row.length!==readings[0].length)) throw Error("Reading length");
  return readings[0].map(({w,m},i)=>{
    if (readings.some(row=>row[i].w!==w)) throw Error("Word mismatch");
    return {w,m:m.map((mark,j)=>readings.every(row=>row[i].m[j]===mark)?mark:null)};
  });
}

export function scoreSpeech(gold,output,toleratePlacement=false) {
  const predicted=parse(output);
  if (predicted.length!==gold.length) throw Error("Prediction length");
  const score={words:0,exact:0,internal:0,internalHits:0,final:0,finalHits:0,
    disputed:0,blank:0,unmarked:0};
  for (const [i,{w,m}] of gold.entries()) {
    if (predicted[i].w!==w) throw Error("Prediction changed letters");
    const got=toleratePlacement ? alignFathatan(w,predicted[i].m,m) : predicted[i].m;
    if (!m.includes(null) && m.some(Boolean)) {
      score.words++;
      score.exact+=m.join(":")===got.join(":");
    }
    for (const [j,mark] of m.entries()) {
      if (mark===null) {score.disputed++;continue;}
      if (!mark) {score.blank++;continue;}
      const field=j===m.length-1?"final":"internal";
      score[field]++;
      score[field+"Hits"]+=[...mark].every(c=>got[j].includes(c));
      score.unmarked+=!got[j];
    }
  }
  return score;
}
