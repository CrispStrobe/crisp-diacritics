import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {performance} from 'node:perf_hooks';
import {articleRows} from './article_model.mjs';
import {frozenCombined} from './frozen_combined.mjs';
import {holdoutIndex,parse} from './prepare_model.mjs';
import {sourceLines} from './neural_data.mjs';
import {morphInputs,prepareMorph} from './morph_data.mjs';
import {loadNeural} from './neural_model.mjs';
import {partial} from './internal.mjs';
import {dims,features,target,proposal,observe,calibrate,deploymentPreflight,selected,denseRow} from './dense_joint.mjs';
import {registry,inputs,prepare} from './dense_data.mjs';
import {residualDims,residualProposal} from './residual.mjs';
import {addStats} from './transition_calibration.mjs';
import {sha,destinations,publish} from './model_io.mjs';
import {kitabPredictions,prosePredictions} from './font_model.mjs';
import {readerRows} from './reader_rows.mjs';
import {metric} from './strict_metrics.mjs';

const [cache,af,mf,fitf,keptf,df,wf,imf,sf,out,scholarf,priorf,mode]=process.argv.slice(2),paths=destinations([out]);
const bytes=readFileSync(mf),spec=JSON.parse(bytes),fit=JSON.parse(readFileSync(fitf)),article=readFileSync(af),wide=readFileSync(wf),internal=readFileSync(imf);
assert.equal(spec.trainSha256,fit.fitSha256);assert.equal(spec.examples,fit.examples);assert.equal(sha(article),fit.article);assert.equal(fit.registry,sha(registry));
const old=JSON.parse(readFileSync(new URL('morph-results.json',import.meta.url)));assert.equal(sha(wide),old.models.morph.sha256);
const oldInner=JSON.parse(readFileSync(new URL('internal-results.json',import.meta.url)));assert.equal(sha(internal),oldInner.fit.modelSha256);
if(fit.morphManifest)assert.equal(fit.morphManifest,sha(readFileSync(new URL('morph-inputs.json',import.meta.url))));
if(fit.sequenceManifest)assert.equal(fit.sequenceManifest,sha(readFileSync(new URL('sequence-inputs.json',import.meta.url))));
const residual=fit.kind==='residual-keep';
if(residual){assert.equal(fit.wide,sha(wide));assert.equal(fit.internal,sha(internal));}
const combined=frozenCombined(article,wide,internal);
const model=loadNeural(spec,residual?{dims:residualDims}:{dims,features});
const proposeCandidate=residual?residualProposal:proposal;
const priorSpec=priorf?readFileSync(priorf):null;
if(priorSpec)assert.equal(sha(priorSpec),JSON.parse(readFileSync(new URL('dense-results.json',import.meta.url))).model.sha256);
const oldJoint=priorSpec?loadNeural(JSON.parse(priorSpec),{dims,features}):null;
const {hallberg,storybooks}=inputs();
const {dev,fitRows}=JSON.parse(readFileSync(df));
const currentFit=JSON.parse(readFileSync(keptf));
const blocked=holdoutIndex((await articleRows(cache)).train);blocked.add(fitRows);blocked.add(currentFit);
// Pooled training can introduce quoted phrases shared with precomputed dev rows.
// Re-screen those rows against the actual candidate fit before calibration.
const pooledBlock=fit.morphManifest?holdoutIndex(currentFit):null;
for(const name of ['case','neural','morph','hierarchical','internal','sequence']){
 const source=Object.entries(JSON.parse(readFileSync(new URL(name+'-inputs.json',import.meta.url))));
 // Prior fits and calibration are excluded from new test. Validation/test
 // rows are not loaded into fitting or threshold selection.
 for(const [id,p] of source)if(['train','dev','calibrate'].includes(p.split))blocked.add((await sourceLines(cache,id,p)).map(parse));
}
for(const d of dev)blocked.add(d.kept);
const table={},calibration={},calibrationExcluded={};
function collect(row,bases,group,dense){
 for(let i=0;i<row.length;i++){
  const p=bases[i],{v,prev}=combined(row,i,p);
  for(let j=0;j<prev.length;j++){
    const g=proposeCandidate(model,row,i,p,v,prev,j);observe(table,group,prev[j],g,target(row[i],j,residual?false:dense),j===prev.length-1);
  }
 }
}
for(const d of dev){
 let k=0,words=0,excluded=0;const chosen=new Set(Array.from({length:Math.min(d.reader.length,200)},(_,i)=>Math.floor((2*i+1)*d.reader.length/(2*Math.min(d.reader.length,200)))));
 for(let n=0;n<d.reader.length;n++){
  const row=d.reader[n],bases=d.bases.slice(k,k+row.length);k+=row.length;
  if(chosen.has(n)){
   if(pooledBlock?.screen([row.map(t=>t.w).join(' ')]).counts.overlap){excluded++;continue;}
   collect(row,bases,d.author,false);words+=row.length;
  }
 }
 assert.equal(k,d.bases.length);calibration[d.id]=words;if(pooledBlock)calibrationExcluded[d.id]=excluded;
}
for(const [id,p] of Object.entries(hallberg).filter(([,p])=>p.split==='calibrate')){
 const d=prepare(cache,p,blocked);let k=0;
 for(let n=0;n<d.reader.length;n++){const row=d.reader[n];collect(row,d.bases.slice(k,k+row.length),p.group,d.dense[n]);k+=row.length;}
 assert.equal(k,d.bases.length);calibration[id]=k;console.log('calibration',id,k);
}
const diagnosticPolicy=calibrate(table),preflight=pooledBlock?deploymentPreflight(table):null;
const policy=residual?preflight:diagnosticPolicy;console.log('policy',JSON.stringify(Object.keys(policy)));
const arms=['kitab','prose','reporting','previous-combined','joint95','joint-policy',...(oldJoint?['prior-joint95']:[])];
function predictions(row,k,p){
 const outputs={kitab:k,prose:p,...Object.fromEntries(arms.slice(2).map(a=>[a,[]]))};
 for(let i=0;i<row.length;i++){
  const {v,before,prev}=combined(row,i,p[i]),diag=prev.slice(),select=prev.slice(),oldDiag=prev.slice();
  for(let j=0;j<prev.length;j++){
   const g=proposeCandidate(model,row,i,p[i],v,prev,j);
   if(g?.probability>=.95)diag[j]=g.next;
   if(oldJoint){const q=proposal(oldJoint,row,i,p[i],v,prev,j);if(q?.probability>=.95)oldDiag[j]=q.next;}
   if(selected(policy,prev[j],g,j===prev.length-1))select[j]=g.next;
  }
  for(const [a,vals] of Object.entries({reporting:before,'previous-combined':prev,joint95:diag,'joint-policy':select,...(oldJoint?{'prior-joint95':oldDiag}:{})}))outputs[a].push(vals.join(':'));
 }
 return outputs;
}
function score(d){
 const kb=kitabPredictions(d.reader),tot={},dense={},literal={},denseLiteral={};let k=0;const start=performance.now();
 for(let n=0;n<d.reader.length;n++){
  const row=d.reader[n],values=predictions(row,kb.slice(k,k+row.length),d.bases.slice(k,k+row.length));k+=row.length;
  for(const a of arms){addStats(tot[a]??={},partial(row,values[a]));addStats(literal[a]??={},metric(row,values[a]));
    if(d.dense?.[n]){addStats(dense[a]??={},partial(row,values[a]));addStats(denseLiteral[a]??={},metric(row,values[a]));}
  }
 }
 assert.equal(k,d.bases.length);return {supplied:tot,literal,denseSupplied:dense,denseLiteral,ms:performance.now()-start,words:k};
}
const report={schema:1,registry:sha(registry),fit,model:{sha256:sha(bytes),parameters:spec.parameters,epochs:spec.epochs,examples:spec.examples,numpy:spec.numpy},endingSha256:sha(wide),oldInternalSha256:sha(internal),calibration,...(pooledBlock?{calibrationExcluded}:{}),calibrationGrid:table,policy,...(residual?{diagnosticPolicy}:{}),...(preflight?{deploymentPreflight:preflight}:{}),validation:{},controls:{},external:{}};
if(scholarf){
 const reg=readFileSync(scholarf);report.scholarlyRegistry=sha(reg);report.scholarly={};
 for(const [id,p] of Object.entries(JSON.parse(reg))){
  assert.equal(p.split,'validate');assert.ok(['CC-BY-4.0','CC-BY-SA-4.0'].includes(p.licence));
  const d=prepare(cache,p,blocked,{referenced:true}),s=score(d);
  report.scholarly[id]={group:p.group,counts:d.counts,...s};console.log('scholarly',id,s.words,JSON.stringify(s.supplied));global.gc?.();
 }
}
if(report.scholarly){
 const group={};
 for(const d of Object.values(report.scholarly))for(const a of arms)addStats((group[d.group]??={})[a]??={},d.supplied[a]??{});
 report.scholarlyGroups=group;
 report.scholarlyGate=Object.values(group).every(g=>g['joint-policy'].innerErrors+g['joint-policy'].finalErrors<=g['previous-combined'].innerErrors+g['previous-combined'].finalErrors&&g['joint-policy'].exact>=g['previous-combined'].exact);
}
if(mode==='scholarly-only'){publish(paths,[JSON.stringify(report,null,2)+'\n']);process.exit(0);}
for(const [id,p] of Object.entries(hallberg).filter(([,p])=>p.split==='validate')){
 const d=prepare(cache,p,blocked),s=score(d);report.validation[id]={group:p.group,counts:d.counts,...s};console.log('validation',id,s.words,JSON.stringify(s.literal));global.gc?.();
}
for(const [id,p] of Object.entries(storybooks)){
 const d=prepare(cache,p,blocked,{story:true}),s=score(d);report.validation['story-'+id]={group:p.group,counts:d.counts,...s};global.gc?.();
}
console.log('storybook validation complete');
for(const [id,p] of [...morphInputs().filter(([id,p])=>p.split==='test'&&['quran','al-ajurri','ikhwan-rasail-2','ahkam-al-quran','al-maarri-malaika'].includes(id))]){
 const d=await prepareMorph(cache,id,p,blocked),s=score(d);report.controls[id]={author:p.author,counts:d.counts,...s};console.log('control',id,s.words);global.gc?.();
}
const groupScores={};
for(const d of Object.values(report.validation))for(const a of arms)addStats((groupScores[d.group]??={})[a]??={},d.supplied[a]??{});
report.validationGroups=groupScores;
const net=(a,b)=>a.innerErrors+a.finalErrors-b.innerErrors-b.finalErrors;
report.validationGate={pass:Object.values(groupScores).every(g=>net(g['previous-combined'],g['joint-policy'])>=0&&g['joint-policy'].exact>=g['previous-combined'].exact)&&Object.values(groupScores).filter(g=>net(g['previous-combined'],g['joint-policy'])>0).length>=2&&Object.values(groupScores).reduce((s,g)=>s+net(g['previous-combined'],g['joint-policy']),0)>=20,authorNet:Object.fromEntries(Object.entries(groupScores).map(([k,g])=>[k,net(g['previous-combined'],g['joint-policy'])]))};
if(report.scholarlyGate===false)report.validationGate.pass=false;
if(preflight&&JSON.stringify(preflight)!==JSON.stringify(policy))report.validationGate.pass=false;
console.log('gate',report.validationGate);
const rawBytes=readFileSync(sf);assert.equal(sha(rawBytes),'c717c9c1462bd1a47da4fb849da9f050b63a6d71c37c5f9f64c18f867a597200');const raw=JSON.parse(rawBytes);assert.equal(raw.rows.length,1200);
for(const name of ['Fadel_test.txt','Our-Benchmark.csv','WikiNewsTruth.txt']){
 const docs=raw.rows.filter(x=>x.filename===name),groups=[];let mismatched=0,empty=0,overlapping=0;
 for(const x of docs){const a=readerRows(x.input),b=readerRows(x.output),key=r=>r.map(g=>g.map(t=>t.w));if(JSON.stringify(key(a))!==JSON.stringify(key(b))){mismatched++;continue;}if(!b.length){empty++;continue;}
   const overlap=blocked.screen([x.output]).counts.overlap>0;if(overlap)overlapping++;for(const r of b)groups.push({r,overlap});}
 const rows=groups.map(g=>g.r),kb=kitabPredictions(rows),pb=prosePredictions(rows),full={},screened={};let k=0;
 for(const {r,overlap} of groups){const a=kb.slice(k,k+r.length),p=pb.slice(k,k+r.length);k+=r.length;
   for(const [id,v] of Object.entries(predictions(r,a,p))){const m=metric(r,v);addStats(full[id]??={},m);if(!overlap)addStats(screened[id]??={},m);}}
 assert.equal(k,kb.length);assert.equal(k,pb.length);
 const old=oldInner.external[name];for(const a of ['kitab','prose','reporting','previous-combined'])assert.deepEqual(full[a],old.full[a==='previous-combined'?'combined-policy':a]);
 report.external[name]={paragraphs:docs.length,mismatched,empty,overlapping,readerGroups:groups.length,full,screened};console.log('external',name,JSON.stringify(full));global.gc?.();
}
if(residual){
 // External and control gates are evaluation-only. Never use them to select
 // thresholds. Compare each domain and both full and overlap-screened panels.
 const noRegression=(a,b,error)=>b.exact>=a.exact&&error(b)<=error(a);
 const paired=(g,error)=>Boolean(g?.['previous-combined']&&g?.['joint-policy']&&noRegression(g['previous-combined'],g['joint-policy'],error));
 const external=Object.fromEntries(Object.entries(report.external).map(([id,d])=>[id,{full:paired(d.full,g=>g.errors),screened:paired(d.screened,g=>g.errors)}]));
 const controls=Object.fromEntries(Object.entries(report.controls).map(([id,d])=>[id,{supplied:paired(d.supplied,g=>g.innerErrors+g.finalErrors),literal:paired(d.literal,g=>g.errors)}]));
 report.externalGate={external,controls,pass:[...Object.values(external),...Object.values(controls)].every(g=>Object.values(g).every(Boolean))};
 if(!report.externalGate.pass)report.validationGate.pass=false;
 console.log('externalGate',JSON.stringify(report.externalGate),'finalGate',report.validationGate.pass);
}
report.externalPin=oldInner.externalPin;publish(paths,[JSON.stringify(report,null,2)+'\n']);
