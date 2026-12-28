import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {performance} from 'node:perf_hooks';
import {articleRows,unpackArticle} from './article_model.mjs';
import {chainTrial} from './chain.mjs';
import {holdoutIndex,parse} from './prepare_model.mjs';
import {sourceLines} from './neural_data.mjs';
import {morphInputs,prepareMorph,tierA} from './morph_data.mjs';
import {morphDimensions,morphFeatures} from './morph_features.mjs';
import {loadNeural} from './neural_model.mjs';
import {baseline,partial,eligible,propose,choose} from './internal.mjs';
import {sequenceDimensions,sequenceFeatures,eligiblePosition,guessSequence,observeSequence,calibrateSequence,chooseSequence} from './sequence.mjs';
import {addStats} from './transition_calibration.mjs';
import {sha,destinations,publish} from './model_io.mjs';
import {kitabPredictions,prosePredictions} from './font_model.mjs';
import {readerRows} from './reader_rows.mjs';
import {metric} from './strict_metrics.mjs';
import {sample} from './paired.mjs';

const [cache,af,mf,fitf,keptf,df,wf,imf,sf,out]=process.argv.slice(2),paths=destinations([out]);
const bytes=readFileSync(mf),spec=JSON.parse(bytes),fit=JSON.parse(readFileSync(fitf)),article=readFileSync(af),wide=readFileSync(wf),internal=readFileSync(imf);
assert.equal(spec.trainSha256,fit.fitSha256);assert.equal(spec.examples,fit.examples);assert.equal(sha(article),fit.article);
const old=JSON.parse(readFileSync(new URL('morph-results.json',import.meta.url)));assert.equal(sha(wide),old.models.morph.sha256);
const oldInner=JSON.parse(readFileSync(new URL('internal-results.json',import.meta.url)));assert.equal(sha(internal),oldInner.fit.modelSha256);
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
const model=loadNeural(spec,{dims:sequenceDimensions,features:sequenceFeatures});
const ending=loadNeural(JSON.parse(wide),{dims:morphDimensions,features:morphFeatures});
const im=JSON.parse(internal);im.w=Float32Array.from(im.w);
const registry=readFileSync(new URL('sequence-inputs.json',import.meta.url));assert.equal(sha(registry),fit.manifest);
const sources=Object.entries(JSON.parse(registry));
const priorAuthors=new Set(['case','neural','morph','hierarchical','internal'].flatMap(x=>Object.values(JSON.parse(readFileSync(new URL(x+'-inputs.json',import.meta.url)))).map(p=>p.author)));
for(const [id,p] of sources){assert.ok(!priorAuthors.has(p.author),id);assert.ok(tierA.has(p.licence));assert.match(p.pin,/^[0-9a-f]{40}$/);assert.match(p.hash,/^[0-9a-f]{64}$/);}
const {dev,fitRows}=JSON.parse(readFileSync(df));
const blocked=holdoutIndex((await articleRows(cache)).train);blocked.add(fitRows);blocked.add(JSON.parse(readFileSync(keptf)));
for(const d of dev)blocked.add(d.kept);
const seen=new Set();for(const name of ['case','neural','hierarchical','internal'])for(const [id,p] of Object.entries(JSON.parse(readFileSync(new URL(name+'-inputs.json',import.meta.url))))){if(p.split==='test'||seen.has(p.hash))continue;seen.add(p.hash);blocked.add((await sourceLines(cache,id,p)).map(parse));}
const table={},calibration={};
for(const d of dev){
 let k=0,words=0;const pairs=d.reader.map(row=>{const bases=d.bases.slice(k,k+row.length);k+=row.length;return {row,bases};});assert.equal(k,d.bases.length);
 // Fixed 200 evenly spaced reader groups per existing development work.
 for(const {row,bases} of sample(pairs,200)){words+=row.length;for(let i=0;i<row.length;i++){const base=bases[i],v=prior(row,i,base);for(let j=0;j<v.m.length;j++)if(eligiblePosition(v,j)){const g=guessSequence(model,row,i,base,v,j);observeSequence(table,d.author,v.m[j],row[i].m[j],g,j===v.m.length-1);}}}
 calibration[d.id]=words;console.log('calibration',d.id,words);
}
const policy=calibrateSequence(table);console.log('frozen policy',JSON.stringify({rules:Object.keys(policy.rules),counts:policy.counts}));
const report={schema:1,registry:sha(registry),fit,model:{sha256:sha(bytes),parameters:spec.parameters,epochs:spec.epochs,trainSha256:spec.trainSha256,numpy:spec.numpy},endingSha256:sha(wide),oldInternalSha256:sha(internal),calibration,calibrationGrid:table,policy,validation:{},test:{},external:{}};
const arms=['kitab','prose','reporting','wide-ending','previous-combined','sequence95','sequence-policy'];
function predictions(row,k,p){
 const outputs={kitab:k,prose:p,...Object.fromEntries(arms.slice(2).map(a=>[a,[]]))};
 for(let i=0;i<row.length;i++){
  const v=prior(row,i,p[i]),before=baseline(v),e=ending.guess(row,i,p[i],v),wid=before.slice();if(e?.probability>=.95)wid[wid.length-1]=e.next;
  const previous=wid.slice(),diag=before.slice(),select=before.slice();
  for(let j=0;j<v.m.length;j++){
    if(eligible(v,j)){const g=propose(im,row,i,p[i],v,j),q=choose(oldInner.policy,before[j],g);if(q)previous[j]=q.next;}
    if(!eligiblePosition(v,j))continue;
    const g=guessSequence(model,row,i,p[i],v,j);if(g?.probability>=.95)diag[j]=g.next;
    const q=chooseSequence(policy,before[j],g,j===v.m.length-1);if(q)select[j]=q.next;
  }
  for(const [a,vals] of Object.entries({reporting:before,'wide-ending':wid,'previous-combined':previous,sequence95:diag,'sequence-policy':select}))outputs[a].push(vals.join(':'));
 }
 return outputs;
}
function score(d){const kb=kitabPredictions(d.reader),tot={};let k=0;const start=performance.now();
 for(const row of d.reader){const values=predictions(row,kb.slice(k,k+row.length),d.bases.slice(k,k+row.length));k+=row.length;for(const a of arms)addStats(tot[a]??={},partial(row,values[a]));}
 assert.equal(k,d.bases.length);return {scores:tot,ms:performance.now()-start,words:k};
}
for(const [id,p] of sources.filter(([,p])=>p.split==='validate')){
 const d=await prepareMorph(cache,id,p,blocked),s=score(d);report.validation[id]={author:p.author,family:p.family,counts:d.counts,...s};console.log('validation',id,JSON.stringify(s));global.gc?.();
}
const val=Object.values(report.validation);
function net(d){const b=d.scores.reporting,a=d.scores['sequence-policy'];return b.innerErrors+b.finalErrors-a.innerErrors-a.finalErrors;}
report.validationGate={pass:val.length>=3&&val.every(d=>net(d)>=0&&d.scores['sequence-policy'].exact>=d.scores.reporting.exact)&&val.reduce((s,d)=>s+net(d),0)>=20&&val.filter(d=>net(d)>0).length>=2,minimumGain:20,authorNet:Object.fromEntries(val.map(d=>[d.author,net(d)]))};
console.log('gate',report.validationGate);
for(const [id,p] of [...sources.filter(([,p])=>p.split==='test'),...morphInputs().filter(([id,p])=>p.split==='test'&&['quran','al-ajurri','ikhwan-rasail-2','ahkam-al-quran','al-maarri-malaika'].includes(id))]){
 const d=await prepareMorph(cache,id,p,blocked),s=score(d);report.test[id]={author:p.author,family:p.family,counts:d.counts,role:sources.some(([key])=>key===id)?'new source diagnostic':'previous control',...s};console.log('test',id,JSON.stringify(s));global.gc?.();
}
const rawBytes=readFileSync(sf);assert.equal(sha(rawBytes),'c717c9c1462bd1a47da4fb849da9f050b63a6d71c37c5f9f64c18f867a597200');const raw=JSON.parse(rawBytes);assert.equal(raw.rows.length,1200);
for(const name of ['Fadel_test.txt','Our-Benchmark.csv','WikiNewsTruth.txt']){
 const docs=raw.rows.filter(x=>x.filename===name),groups=[];let mismatched=0,empty=0,overlapping=0;
 for(const x of docs){const a=readerRows(x.input),b=readerRows(x.output),key=r=>r.map(g=>g.map(t=>t.w));if(JSON.stringify(key(a))!==JSON.stringify(key(b))){mismatched++;continue;}if(!b.length){empty++;continue;}
   const overlap=blocked.screen([x.output]).counts.overlap>0;if(overlap)overlapping++;for(const r of b)groups.push({r,overlap});}
 const rows=groups.map(g=>g.r),kb=kitabPredictions(rows),pb=prosePredictions(rows),full={},screened={};let k=0;const start=performance.now();
 for(const {r,overlap} of groups){const a=kb.slice(k,k+r.length),p=pb.slice(k,k+r.length);k+=r.length;
   const values=predictions(r,a,p);for(const [id,v] of Object.entries(values)){const m=metric(r,v);addStats(full[id]??={},m);if(!overlap)addStats(screened[id]??={},m);}}
 assert.equal(k,kb.length);assert.equal(k,pb.length);
 // Q8 is unchanged, and the previous run already evaluated every aligned
 // word. Require exact equality of the immutable full baseline metrics before
 // including the previous paired Q8 result; do not reuse its overlap subset.
 const previous=oldInner.external[name];assert.equal(previous.q8Failed,0);assert.equal(previous.mismatched,mismatched);assert.equal(previous.empty,empty);assert.equal(previous.readerGroups,groups.length);
 for(const a of ['kitab','prose','reporting','wide-ending','previous-combined'])assert.deepEqual(full[a],previous.full[a==='previous-combined'?'combined-policy':a]);
 full.q8=previous.full.q8;
 report.external[name]={paragraphs:docs.length,mismatched,empty,overlapping,readerGroups:groups.length,full,screened,ms:performance.now()-start,q8:'byte-pinned prior full run; identical baseline scores'};console.log('external',name,JSON.stringify(full));global.gc?.();
}
report.externalPin=oldInner.externalPin;report.externalQ8Source=sha(readFileSync(new URL('internal-results.json',import.meta.url)));
publish(paths,[JSON.stringify(report,null,2)+'\n']);
