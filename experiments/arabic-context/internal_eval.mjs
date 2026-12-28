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
import {baseline,eligible,propose,observe,calibrate,choose,partial,K,bins} from './internal.mjs';
import {addStats} from './transition_calibration.mjs';
import {sha,destinations,publish} from './model_io.mjs';
import {kitabPredictions,prosePredictions} from './font_model.mjs';
import {readerRows} from './reader_rows.mjs';
import {metric} from './strict_metrics.mjs';
import {q8Local,q8Hashes} from './q8_local.mjs';

// All calibration occurs before the first new validation or Tier B gold label is loaded.
const [cache,af,mf,fitf,df,wf,sf,out]=process.argv.slice(2),paths=destinations([out]);
const bytes=readFileSync(mf),fit=JSON.parse(readFileSync(fitf)),article=readFileSync(af),wide=readFileSync(wf);
assert.equal(sha(bytes),fit.modelSha256);assert.equal(sha(article),fit.article);
const old=JSON.parse(readFileSync(new URL('morph-results.json',import.meta.url)));assert.equal(sha(wide),old.models.morph.sha256);
const model=JSON.parse(bytes);assert.equal(model.version,1);assert.equal(model.w.length,bins*K);assert.ok(model.w.every(Number.isFinite));model.w=Float32Array.from(model.w);
const ending=loadNeural(JSON.parse(wide),{dims:morphDimensions,features:morphFeatures});
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
const registry=new URL('internal-inputs.json',import.meta.url);
const sources=Object.entries(JSON.parse(readFileSync(registry)));
const priorAuthors=new Set(['case','neural','morph','hierarchical'].flatMap(x=>Object.values(JSON.parse(readFileSync(new URL(x+'-inputs.json',import.meta.url)))).map(p=>p.author)));
for(const [id,p] of sources){assert.ok(!priorAuthors.has(p.author),id);assert.match(p.hash,/^[a-f0-9]{64}$/);assert.match(p.pin,/^[a-f0-9]{40}$/);assert.ok(tierA.has(p.licence));assert.equal(p.role,p.split==='test'?'evaluation-only':'validation-only');}
const {dev,fitRows}=JSON.parse(readFileSync(df));
const blocked=holdoutIndex((await articleRows(cache)).train);blocked.add(fitRows);
for(const d of dev)blocked.add(d.kept);
const seen=new Set();for(const name of ['case-inputs.json','neural-inputs.json','hierarchical-inputs.json'])for(const [id,p] of Object.entries(JSON.parse(readFileSync(new URL(name,import.meta.url))))){if(p.split==='test'||seen.has(p.hash))continue;seen.add(p.hash);blocked.add((await sourceLines(cache,id,p)).map(parse));}
const table={};
function collect(reader,bases,author){let k=0;
 for(const row of reader)for(let i=0;i<row.length;i++){const base=bases[k++],v=prior(row,i,base);for(let j=0;j<v.m.length-1;j++)if(eligible(v,j))observe(table,author,v.m[j],row[i].m[j],propose(model,row,i,base,v,j));}
 assert.equal(k,bases.length);
}
for(const d of dev){collect(d.reader,d.bases,d.author);console.log('reused calibration',d.id);}
const policy=calibrate(table);console.log('frozen policy',JSON.stringify({mode:policy.mode,rules:Object.keys(policy.rules),counts:policy.counts}));
const report={schema:1,registry:sha(readFileSync(registry)),fit,endingSha256:sha(wide),policy,calibrationGrid:table,validation:{},test:{},external:{}};
const arms=['kitab','prose','reporting','wide-ending','internal-linear95','internal-lex95','internal-policy','combined-policy','combined-linear95'];
function predictions(row,k,p){
 const outputs={kitab:k,prose:p,...Object.fromEntries(arms.slice(2).map(a=>[a,[]]))};
 for(let i=0;i<row.length;i++){
   const v=prior(row,i,p[i]),before=baseline(v),e=ending.guess(row,i,p[i],v),wide=before.slice();if(e?.probability>=.95)wide[wide.length-1]=e.next;
   const lin=before.slice(),lex=before.slice(),select=before.slice();
   for(let j=0;j<v.m.length-1;j++){const g=propose(model,row,i,p[i],v,j);if(g.linear?.probability>=.95)lin[j]=g.linear.next;if(g.lex?.probability>=.95)lex[j]=g.lex.next;if(eligible(v,j)){const q=choose(policy,before[j],g);if(q)select[j]=q.next;}}
   const combined=select.slice(),cl=lin.slice();combined[combined.length-1]=wide.at(-1);cl[cl.length-1]=wide.at(-1);
   for(const [a,vals] of Object.entries({'reporting':before,'wide-ending':wide,'internal-linear95':lin,'internal-lex95':lex,'internal-policy':select,'combined-policy':combined,'combined-linear95':cl}))outputs[a].push(vals.join(':'));
 }
 return outputs;
}
function score(d){const kb=kitabPredictions(d.reader),tot={};let k=0;const start=performance.now();
 for(const r of d.reader){const values=predictions(r,kb.slice(k,k+r.length),d.bases.slice(k,k+r.length));k+=r.length;for(const a of arms)addStats(tot[a]??={},partial(r,values[a]));}
 assert.equal(k,d.bases.length);return {scores:tot,ms:performance.now()-start,words:k};
}
for(const [id,p] of sources.filter(([,p])=>p.split==='validate')){const d=await prepareMorph(cache,id,p,blocked),s=score(d);report.validation[id]={author:p.author,counts:d.counts,...s};console.log('validation',id,JSON.stringify(s));global.gc?.();}
const val=Object.values(report.validation);
const gain=d=>d.scores.reporting.innerErrors-d.scores['internal-policy'].innerErrors;
report.validationGate={pass:val.length>=2&&val.every(d=>gain(d)>=0&&d.scores['internal-policy'].exact>=d.scores.reporting.exact)&&val.reduce((s,d)=>s+gain(d),0)>=10&&val.filter(d=>gain(d)>0).length>=2,minimumGain:10,authorNet:Object.fromEntries(val.map(d=>[d.author,gain(d)]))};
console.log('gate',report.validationGate);
for(const [id,p] of [...sources.filter(([,p])=>p.split==='test'),...morphInputs().filter(([id,p])=>p.split==='test'&&['quran','al-ajurri','ikhwan-rasail-2','ahkam-al-quran','al-maarri-malaika'].includes(id))]){
 const d=await prepareMorph(cache,id,p,blocked),s=score(d);report.test[id]={author:p.author,counts:d.counts,role:p.family==='hallberg-anthology'?'anthology diagnostic':sources.some(([key])=>key===id)?'new source diagnostic':'previous control',...s};console.log('test',id,JSON.stringify(s));global.gc?.();
}
const rawBytes=readFileSync(sf);assert.equal(sha(rawBytes),'c717c9c1462bd1a47da4fb849da9f050b63a6d71c37c5f9f64c18f867a597200');const raw=JSON.parse(rawBytes);assert.equal(raw.rows.length,1200);const q8=await q8Local();
for(const name of ['Fadel_test.txt','Our-Benchmark.csv','WikiNewsTruth.txt']){
 const docs=raw.rows.filter(x=>x.filename===name),groups=[];let mismatched=0,empty=0,overlapping=0;
 for(const x of docs){const a=readerRows(x.input),b=readerRows(x.output),key=r=>r.map(g=>g.map(t=>t.w));if(JSON.stringify(key(a))!==JSON.stringify(key(b))){mismatched++;continue;}if(!b.length){empty++;continue;}
   const overlap=blocked.screen([x.output]).counts.overlap>0;if(overlap)overlapping++;for(const r of b)groups.push({r,overlap});}
 const rows=groups.map(g=>g.r),kb=kitabPredictions(rows),pb=prosePredictions(rows),full={},screened={};let k=0,failed=0,failedWords=0;const start=performance.now();
 for(const {r,overlap} of groups){const a=kb.slice(k,k+r.length),p=pb.slice(k,k+r.length);k+=r.length;const q=q8(r);if(!q){failed++;failedWords+=r.length;continue;}
   const values={...predictions(r,a,p),q8:q};for(const [id,v] of Object.entries(values)){const m=metric(r,v);addStats(full[id]??={},m);if(!overlap)addStats(screened[id]??={},m);}}
 assert.equal(k,kb.length);assert.equal(k,pb.length);
 report.external[name]={paragraphs:docs.length,mismatched,empty,overlapping,readerGroups:groups.length,q8Failed:failed,q8FailedWords:failedWords,full,screened,ms:performance.now()-start};console.log('external',name,JSON.stringify(full));global.gc?.();
}
report.externalPin={repo:'Misraj/SadeedDiac-25',revision:'39dff9541fbfbc313c904c2c5853bc77eb69112d',sha256:raw.sha256,licence:'CC-BY-NC-SA-4.0',role:'evaluation-only',q8Hashes};
publish(paths,[JSON.stringify(report,null,2)+'\n']);
