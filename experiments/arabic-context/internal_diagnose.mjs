import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {unpackArticle} from './article_model.mjs';
import {chainTrial} from './chain.mjs';
import {baseline} from './internal.mjs';
import {kitabPredictions,prosePredictions} from './font_model.mjs';
import {readerRows} from './reader_rows.mjs';
import {sha,destinations,publish} from './model_io.mjs';
// Post-fit error budget; no use in policy selection. Empty positions are
// scored only for the complete benchmark, not for sparsely vocalized sources.
const [af,sf,out]=process.argv.slice(2),paths=destinations([out]),a=readFileSync(af),s=readFileSync(sf);
assert.equal(sha(s),'c717c9c1462bd1a47da4fb849da9f050b63a6d71c37c5f9f64c18f867a597200');
const prior=chainTrial(unpackArticle(a).prior,{reportingOnly:true}),raw=JSON.parse(s);
const counts=()=>({positions:0,correct:0,missing:0,extra:0,shadda:0,substitution:0,other:0});
function add(q,g,p){g=g.replaceAll('ٰ','');p=p.replaceAll('ٰ','');q.positions++;
 if(g===p)q.correct++;
 else if(!p)q.missing++;
 else if(!g)q.extra++;
 else if(g.includes('ّ')!==p.includes('ّ'))q.shadda++;
 else if(/^[ّ]?[ً-ِْ]$/u.test(g)&&/^[ّ]?[ً-ِْ]$/u.test(p))q.substitution++;
 else q.other++;
}
const report={schema:1,article:sha(a),benchmark:sha(s),sources:{}};
for(const name of ['Fadel_test.txt','Our-Benchmark.csv','WikiNewsTruth.txt']){
 const docs=raw.rows.filter(x=>x.filename===name),rows=[];
 for(const x of docs){const i=readerRows(x.input),o=readerRows(x.output),key=r=>r.map(g=>g.map(t=>t.w));assert.equal(JSON.stringify(key(i)),JSON.stringify(key(o)));rows.push(...o);}
 const k=kitabPredictions(rows),p=prosePredictions(rows),q={};let offset=0;
 for(const r of rows)for(let i=0;i<r.length;i++){const w=r[i],idx=offset++,pred={kitab:k[idx].split(':'),prose:p[idx].split(':'),reporting:baseline(prior(r,i,p[idx]))};
  for(const [id,m] of Object.entries(pred)){assert.equal(m.length,w.m.length);const by=q[id]??={inner:counts(),final:counts()};
   for(let j=0;j<m.length;j++)add(j===m.length-1?by.final:by.inner,w.m[j],m[j]);}}
 assert.equal(offset,k.length);assert.equal(offset,p.length);report.sources[name]=q;
}
publish(paths,[JSON.stringify(report,null,2)+'\n']);
