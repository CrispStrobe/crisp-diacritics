import {readFileSync} from 'node:fs';
import {performance} from 'node:perf_hooks';
import {unpackArticle} from './article_model.mjs';
import {chainTrial} from './chain.mjs';
import {propose,eligible,baseline} from './internal.mjs';
import {sha,destinations,publish} from './model_io.mjs';
const [af,mf,df,out]=process.argv.slice(2),paths=destinations([out]),a=readFileSync(af),m=readFileSync(mf);
const prior=chainTrial(unpackArticle(a).prior,{reportingOnly:true}),model=JSON.parse(m);model.w=Float32Array.from(model.w);
const {dev}=JSON.parse(readFileSync(df)),rows=[];let n=0,k=0;const d=dev[0];
for(const r of d.reader){const bases=d.bases.slice(k,k+r.length);k+=r.length;
 rows.push({row:r.map(t=>({w:t.w})),bases});n+=r.length;if(n>=2000)break;}
const candidateRows=rows.map(({row,bases})=>({row,bases,votes:row.map((_,i)=>prior(row,i,bases[i]))}));
function scan(){let positions=0,proposals=0;
 for(const {row,bases,votes} of candidateRows)for(let i=0;i<row.length;i++){const v=votes[i];for(let j=0;j<v.m.length-1;j++)if(eligible(v,j)){positions++;if(propose(model,row,i,bases[i],v,j).linear)proposals++;}}
 return {positions,proposals};
}
scan();const timings=[];let totals;for(let i=0;i<5;i++){const t=performance.now();totals=scan();timings.push(performance.now()-t);}
const sorted=timings.slice().sort((a,b)=>a-b),q={article:sha(a),model:sha(m),words:n,...totals,timingsMs:timings,medianMs:sorted[2],wordsPerSecond:n*1000/sorted[2],node:process.version,platform:process.platform,arch:process.arch,excludes:'shaping, prior votes, ending model, file load'};
publish(paths,[JSON.stringify(q,null,2)+'\n']);console.log(q);
