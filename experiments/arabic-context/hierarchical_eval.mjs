import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {articleRows,unpackArticle} from './article_model.mjs';
import {chainTrial} from './chain.mjs';
import {holdoutIndex,parse} from './prepare_model.mjs';
import {sourceLines} from './neural_data.mjs';
import {morphInputs,prepareMorph,tierA} from './morph_data.mjs';
import {morphDimensions,morphFeatures} from './morph_features.mjs';
import {loadNeural} from './neural_model.mjs';
import {observed,edit,editStats,baseStats,observeBase,finish,addStats,passesValidation,transitionGuess} from './transition_calibration.mjs';
import {proposalsFor} from './morph_score.mjs';
import {collect,evidence,fitHierarchy,hierarchicalGuess} from './hierarchical.mjs';
import {sha,destinations,publish} from './model_io.mjs';
import {kitabPredictions,prosePredictions} from './font_model.mjs';
import {readerRows} from './reader_rows.mjs';
import {q8Local,q8Hashes} from './q8_local.mjs';
import {metric} from './strict_metrics.mjs';

// External benchmark must be extracted independently from its immutable Parquet
// pin. No external reference is loaded until calibration and validation finish.
if(process.argv.length!==10)throw Error('CACHE ARTICLE NARROW WIDE DEV META SADEED_JSON OUTPUT');
const [cache,af,nf,wf,df,mf,sf,out]=process.argv.slice(2),paths=destinations([out]);
const old=JSON.parse(readFileSync(new URL('morph-results.json',import.meta.url)));
const meta=JSON.parse(readFileSync(mf)),article=readFileSync(af),n=readFileSync(nf),w=readFileSync(wf);
assert.equal(sha(article),meta.article);assert.equal(sha(n),old.models.narrow.sha256);assert.equal(sha(w),old.models.morph.sha256);
const model={narrow:loadNeural(JSON.parse(n)),morph:loadNeural(JSON.parse(w),{dims:morphDimensions,features:morphFeatures})};
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
const manifest=new URL('hierarchical-inputs.json',import.meta.url),sources=Object.entries(JSON.parse(readFileSync(manifest)));
const priorAuthors=new Set(['case','neural','morph'].flatMap(x=>Object.values(JSON.parse(readFileSync(new URL(x+'-inputs.json',import.meta.url)))).map(p=>p.author)));
const authorSplit=new Map(),hashes=new Set();for(const [id,p] of sources){
  assert.ok(!priorAuthors.has(p.author),id);assert.ok(!authorSplit.has(p.author)||authorSplit.get(p.author)===p.split,id);authorSplit.set(p.author,p.split);
  assert.ok(!hashes.has(p.hash));hashes.add(p.hash);assert.match(p.hash,/^[a-f0-9]{64}$/);assert.match(p.pin,/^[a-f0-9]{40}$/);
  if(p.split!=='test')assert.ok(tierA.has(p.licence),id);assert.equal(p.role,{calibrate:'calibration-only',validate:'validation-only',test:'evaluation-only'}[p.split]);
}
const prediction=v=>v.m.map((m,j)=>v.diff[j]>(j===v.m.length-1?20:40)?v.alt[j]:m);
const arms=['reporting','narrow','wide','agreement','old-transition','hierarchy'];
function scan(reader,bases,table,author,family,policy){
  const b=baseStats(),actions=Object.fromEntries(arms.map(a=>[a,editStats()]));let k=0;
  for(const row of reader)for(let i=0;i<row.length;i++){
    const base=bases[k++],vote=prior(row,i,base),obs=observed(row[i],prediction(vote)),p=proposalsFor(model,row,i,base,vote),e=evidence(p);
    observeBase(b,obs);
    if(table){collect(table,author,family,obs,e);continue;}
    for(const [a,g] of Object.entries({narrow:p.narrow?.probability>=.95?p.narrow:null,wide:p.morph?.probability>=.95?p.morph:null,
       agreement:p.consensus?.probability>=.90?p.consensus:null,'old-transition':transitionGuess(old.calibration.candidate,obs,p),hierarchy:hierarchicalGuess(policy,obs,e)}))if(g)addStats(actions[a],edit(obs,g.next));
  }
  assert.equal(k,bases.length);return Object.fromEntries(arms.map(a=>[a,finish(b,actions[a])]));
}
const {dev,fitRows}=JSON.parse(readFileSync(df));
const report={schema:1,registry:sha(readFileSync(manifest)),models:{narrow:sha(n),wide:sha(w),article:sha(article)},calibration:{},validation:{},test:{},external:{}};
const blocked=holdoutIndex((await articleRows(cache)).train);blocked.add(fitRows);
for(const d of dev)blocked.add(d.kept);
const seen=new Set();for(const name of ['case-inputs.json','neural-inputs.json'])for(const [id,p] of Object.entries(JSON.parse(readFileSync(new URL(name,import.meta.url))))){
  if(p.split==='test'||seen.has(p.hash))continue;seen.add(p.hash);blocked.add((await sourceLines(cache,id,p)).map(parse));
}
const table={};
// Older validation is explicitly reassigned to calibration; no claim it is blind.
for(const d of dev){scan(d.reader,d.bases,table,d.author,d.family,null);console.log('reused calibration',d.id);}
// Drop the large prepared reader objects once the fit ends.
for(const [id,p] of sources.filter(([,p])=>p.split==='calibrate')){
  const d=await prepareMorph(cache,id,p,blocked);scan(d.reader,d.bases,table,p.author,'hallberg',null);
  report.calibration[id]={counts:d.counts,author:p.author};console.log('new calibration',id,d.bases.length);global.gc?.();
}
const policy=fitHierarchy(table);report.policy=policy;report.calibrationGrid=table;
console.log('frozen policy',JSON.stringify({rules:Object.keys(policy.rules),counts:policy.counts}));
const byAuthor={};
for(const [id,p] of sources.filter(([,p])=>p.split==='validate')){
  const d=await prepareMorph(cache,id,p,blocked),scores=scan(d.reader,d.bases,null,p.author,p.family,policy);
  report.validation[id]={counts:d.counts,author:p.author,scores};addStats(byAuthor[p.author]??={},scores.hierarchy);
  console.log('validation',id,scores.hierarchy.marked,scores.hierarchy.wins-scores.hierarchy.losses);global.gc?.();
}
report.validationGate=passesValidation(byAuthor);console.log('validation gate',JSON.stringify(report.validationGate));
for(const [id,p] of sources.filter(([,p])=>p.split==='test')){
  const d=await prepareMorph(cache,id,p,blocked),scores=scan(d.reader,d.bases,null,p.author,p.family,policy);
  report.test[id]={counts:d.counts,author:p.author,family:p.family,scores};console.log('test',id,scores.hierarchy.marked,scores.hierarchy.wins-scores.hierarchy.losses);global.gc?.();
}
// Score strict position and word errors, and supplied-only errors, on the same
// reader-compatible aligned tokens. No official external metric equivalence
// claimed: this reader normalizes dagger-alif and groups punctuation differently.
const rawBytes=readFileSync(sf);assert.equal(sha(rawBytes),'c717c9c1462bd1a47da4fb849da9f050b63a6d71c37c5f9f64c18f867a597200');
const raw=JSON.parse(rawBytes);assert.equal(raw.sha256,'d727d08f1e18ac514526ad572c26d9647bdc08395ef9aceb8673c0f69fdd08a9');
assert.equal(raw.rows.length,1200);const q8=await q8Local();
const externalIds=['kitab','prose','q8',...arms];
for(const name of ['Fadel_test.txt','Our-Benchmark.csv','WikiNewsTruth.txt']){
  const docs=raw.rows.filter(x=>x.filename===name), groups=[];let mismatched=0,overlapping=0,empty=0;
  for(const x of docs){
    const a=readerRows(x.input),b=readerRows(x.output);const key=r=>r.map(g=>g.map(t=>t.w));
    if(JSON.stringify(key(a))!==JSON.stringify(key(b))){mismatched++;continue;}
    if(!b.length){empty++;continue;}
    const overlap=blocked.screen([x.output]).counts.overlap>0;if(overlap)overlapping++;
    for(const r of b)groups.push({r,overlap});
  }
  const rows=groups.map(g=>g.r),kb=kitabPredictions(rows),pb=prosePredictions(rows),full={},screened={};let offset=0,failed=0,failedWords=0;
  for(const {r,overlap} of groups){
    const k=kb.slice(offset,offset+r.length),p=pb.slice(offset,offset+r.length);offset+=r.length;
    const q=q8(r);if(!q){failed++;failedWords+=r.length;continue;}
    const values={kitab:k,prose:p,q8:q,...Object.fromEntries(arms.map(a=>[a,[]]))};
    for(let i=0;i<r.length;i++){
      const vote=prior(r,i,p[i]),before=prediction(vote),obs=observed(r[i],before),g=proposalsFor(model,r,i,p[i],vote);
      const proposals={narrow:g.narrow?.probability>=.95?g.narrow:null,wide:g.morph?.probability>=.95?g.morph:null,
       agreement:g.consensus?.probability>=.90?g.consensus:null,'old-transition':transitionGuess(old.calibration.candidate,obs,g),hierarchy:hierarchicalGuess(policy,obs,evidence(g))};
      for(const a of arms){const next=before.slice();if(proposals[a])next[next.length-1]=proposals[a].next;values[a].push(next.join(':'));}
    }
    for(const a of externalIds){const m=metric(r,values[a]);addStats(full[a]??={},m);if(!overlap)addStats(screened[a]??={},m);}
  }
  assert.equal(offset,kb.length);assert.equal(offset,pb.length);
  report.external[name]={paragraphs:docs.length,mismatched,empty,overlapping,readerGroups:groups.length,q8Failed:failed,q8FailedWords:failedWords,full,screened};
  console.log('external',name,JSON.stringify({paragraphs:docs.length,mismatched,overlapping,failed,metrics:full}));global.gc?.();
}
report.externalPin={repo:'Misraj/SadeedDiac-25',revision:'39dff9541fbfbc313c904c2c5853bc77eb69112d',sha256:raw.sha256,licence:'CC-BY-NC-SA-4.0',role:'evaluation-only',q8Hashes};
publish(paths,[JSON.stringify(report,null,2)+'\n']);
