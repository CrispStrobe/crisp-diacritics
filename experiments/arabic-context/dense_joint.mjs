import assert from 'node:assert/strict';
import {sequenceDimensions,sequenceFeatures} from './sequence.mjs';
import {vowels} from './case_model.mjs';
import {addStats,wilson} from './transition_calibration.mjs';

export const marks=['',...vowels,...vowels.filter(m=>m!=='ْ').map(m=>'ّ'+m),'ّ'];
export const dims={...sequenceDimensions,K:marks.length};
export const features=sequenceFeatures;
const id=m=>marks.indexOf(m);

// A blank is NOT a negative label merely because a passage is densely pointed.
// Only structural long-vowel candidates, with an explicit preceding vowel and
// no supplied mark on the medial long-vowel letter, receive a heuristic blank.
// Other blanks remain unknown, including ALL final blanks.
export function structuralBlank(w,m,j){
  if(j<=0||j>=w.length-1)return false;
  const v={ا:'َ',و:'ُ',ي:'ِ'}[w[j]];
  return Boolean(v&&m[j-1]?.replace('ّ','')===v);
}
export function target(word,j,dense){
  const m=word.m[j];
  if(!m)return dense&&structuralBlank(word.w,word.m,j)?0:null;
  // Shadda alone may deliberately omit its vowel. Dagger alif has separate
  // conventions. Neither supervises a complete mark category.
  if(m==='ّ'||m.includes('ٰ'))return null;
  const k=id(m);return k<0?null:k;
}
export function denseRow(row){
  let n=0,marked=0,inner=0,observed=0,final=0;
  for(const w of row){
    n++;marked+=Number(w.m.some(Boolean));inner+=w.m.length-1;
    observed+=w.m.slice(0,-1).filter(m=>/[ً-ِْ]/u.test(m)).length;
    final+=Number(/[ً-ِْ]/u.test(w.m.at(-1)));
  }
  return n>=8&&marked>=.9*n&&observed>=.65*inner&&final>=.5*n;
}
// Compare against the frozen combined model; never undo earlier accepted
// chain, wide ending or internal edits. Don't invent dagger alif.
export function proposal(model,row,i,base,v,old,j){
  if(j<0||j>=old.length||v.diff[j]>(j===old.length-1?20:40)||v.m[j]!==old[j]||id(old[j])<0)return null;
  const logits=model.logits(features(row,i,base,j)),k=logits.indexOf(Math.max(...logits));
  if(k===id(old[j])||marks[k]==='ّ')return null;
  if(k===0&&!structuralBlank(row[i].w,old,j))return null;
  return {next:marks[k],probability:1/logits.reduce((a,b)=>a+Math.exp(b-logits[k]),0)};
}
const cutoffs=[.85,.90,.93,.95,.97,.99];
function key(old,next,final){return (final?'final:':'inner:')+id(old)+':'+id(next);}
export function observe(table,group,old,g,label,final){
  if(!g)return;
  const grid=table[key(old,g.next,final)]??={};
  for(const cut of cutoffs)if(g.probability>=cut){
    const c=(grid[cut]??={})[group]??={known:0,edits:0,fixed:0,spoiled:0,other:0};
    c.edits++;if(label===null)continue;c.known++;
    if(marks[label]===g.next)c.fixed++;else if(marks[label]===old)c.spoiled++;else c.other++;
  }
}
export function calibrate(table,{minKnownFraction=0,allowBlankInsertion=true}={}){
  assert.ok(minKnownFraction>=0&&minKnownFraction<=1);
  const rules={};
  for(const [k,grid] of Object.entries(table)){
    if(!allowBlankInsertion&&k.split(':')[1]==='0')continue;
    const eligible=[];
    for(const [cut,groups] of Object.entries(grid)){
      const rows=Object.values(groups),counts=rows.reduce((a,b)=>addStats(a,b),{});
      if(counts.known<20||counts.known<minKnownFraction*counts.edits||rows.filter(q=>q.known>=3).length<2||counts.fixed/counts.known<.85||
        wilson(counts.fixed,counts.known)<.70||rows.some(q=>q.fixed<q.spoiled))continue;
      eligible.push({cut:Number(cut),counts,groups});
    }
    eligible.sort((a,b)=>(b.counts.fixed-b.counts.spoiled)-(a.counts.fixed-a.counts.spoiled)||b.cut-a.cut);
    if(eligible.length)rules[k]=eligible[0];
  }
  return rules;
}
// Fail-closed deployment preflight for partially annotated sources. The
// unknown edits are not negatives, but they also cannot establish precision.
// Until explicit absent-mark evidence is independently adjudicated, never
// approve a rule adding a mark at a previously blank position.
export function deploymentPreflight(table){
  return calibrate(table,{minKnownFraction:.5,allowBlankInsertion:false});
}
export function selected(rules,old,g,final){
  if(!g)return false;
  const r=rules[key(old,g.next,final)];return !!r&&g.probability>=r.cut;
}
