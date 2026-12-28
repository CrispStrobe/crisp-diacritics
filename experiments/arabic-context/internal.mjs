import assert from 'node:assert/strict';
import {label,vowels} from './case_model.mjs';
import {addStats,wilson} from './transition_calibration.mjs';

// A masked, position-conditioned residual classifier. Inputs are bare words
// and *predicted* marks only. The last character and accepted chain edits
// belong to the independently frozen ending/chain policy.
export const bins=1<<15,K=vowels.length;
const hash=s=>{let h=2166136261;for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619);return (h^(h>>>16))&(bins-1)};
export const baseline=v=>v.m.map((m,j)=>v.diff[j]>(j===v.m.length-1?20:40)?v.alt[j]:m);
export function eligible(v,j){return j>=0&&j<v.m.length-1&&v.diff[j]<=40?label(v.m[j]):null;}
export function features(row,i,base,j){
  const w=row[i].w,l=row[i-1]?.w??'#',r=row[i+1]?.w??'#',m=base.split(':');
  assert.equal(w.length,m.length);
  const old=m[j],a=w.slice(Math.max(0,j-2),j+3),b=w.slice(Math.max(0,j-1),j+2),char=w[j];
  const pattern=m.map((v,k)=>k===j?'?':k===w.length-1?'!':v).join(':');
  const lead=w.slice(0,j),tail=w.slice(j+1),suffix=w.length-j-1;
  const f=['bias','old='+old,'char='+char,'char/old='+char+'/'+old,
    'left='+lead.slice(-1)+'/'+char+'/'+old,'right='+char+'/'+tail.slice(0,1)+'/'+old,
    'trigram='+b+'/'+old,'window='+a+'/'+old,'start='+Math.min(j,5)+'/'+char+'/'+old,
    'end='+Math.min(suffix,5)+'/'+char+'/'+old,'len='+Math.min(w.length,12)+'/'+char+'/'+old,
    'word='+w+'/'+j,'word/old='+w+'/'+j+'/'+old,
    'pattern='+pattern+'/'+j+'/'+old,'word/pattern='+w+'/'+pattern+'/'+j,
    'prevmark='+(m[j-1]??'#')+'/'+char+'/'+old,'nextmark='+(j+1===w.length-1?'!':m[j+1])+'/'+char+'/'+old,
    'leftword='+l+'/'+w+'/'+j,'rightword='+r+'/'+w+'/'+j,
    'leftsuffix='+l.slice(-2)+'/'+char+'/'+old,'rightprefix='+r.slice(0,2)+'/'+char+'/'+old,
    'pref='+w.slice(0,Math.min(3,w.length))+'/'+j+'/'+old,
    'suf='+w.slice(-3)+'/'+suffix+'/'+old];
  return Uint32Array.from(new Set(f.map(s=>hash(s)*K)));
}
export const lexicalKey=(row,i,base,j)=>row[i].w+'/'+j+'/'+base.split(':')[j];
function logits(x,w,s){s.fill(0);for(const f of x)for(let k=0;k<K;k++)s[k]+=w[f+k];}
function probabilities(s){const max=Math.max(...s);let total=0;for(let k=0;k<K;k++){s[k]=Math.exp(s[k]-max);total+=s[k];}for(let k=0;k<K;k++)s[k]/=total;return s;}
export function fitInternal(examples,{epochs=5,seed=127}={}){
  assert.ok(examples.length);const w=new Float32Array(bins*K),s=new Float64Array(K),order=Uint32Array.from(examples.keys()),dictionary=new Map(),history=[];
  for(const {key,y,author} of examples){const item=dictionary.get(key)??{counts:Array(K).fill(0),authors:Array.from({length:K},()=>new Set())};item.counts[y]++;item.authors[y].add(author);dictionary.set(key,item);}
  for(let epoch=0;epoch<epochs;epoch++){
    for(let i=order.length-1;i>0;i--){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const j=seed%(i+1),t=order[i];order[i]=order[j];order[j]=t;}
    let correct=0,loss=0;
    for(const i of order){const {x,y}=examples[i];logits(x,w,s);probabilities(s);correct+=Number(s[y]===Math.max(...s));loss-=Math.log(Math.max(s[y],1e-12));
      const eta=.08/Math.sqrt(epoch+1)/Math.sqrt(x.length);
      for(const f of x)for(let k=0;k<K;k++)w[f+k]+=eta*(Number(y===k)-s[k]-.0002*w[f+k]);
    }
    history.push({epoch:epoch+1,accuracy:correct/examples.length,loss:loss/examples.length});
  }
  // Keep only independently attested lexical alternatives. No single author's
  // idiosyncratic spelling can create a high-support dictionary override.
  const lex={};
  for(const [key,{counts,authors}] of dictionary){const n=counts.reduce((a,b)=>a+b,0),best=counts.indexOf(Math.max(...counts));if(n>=6&&authors[best].size>=2&&counts[best]/n>=.8)lex[key]={id:best,n,probability:counts[best]/n,authors:authors[best].size};}
  return {w,lex,history};
}
export function propose(model,row,i,base,vote,j){
  const old=eligible(vote,j);if(!old)return {};
  const scores=new Float64Array(K);logits(features(row,i,base,j),model.w,scores);probabilities(scores);
  const best=scores.indexOf(Math.max(...scores)),linear=best!==old.id?{next:old.sh+vowels[best],probability:scores[best]}:null;
  const q=model.lex[lexicalKey(row,i,base,j)],lex=q&&q.id!==old.id?{next:old.sh+vowels[q.id],probability:q.probability}:null;
  return {linear,lex,agree:linear&&lex&&linear.next===lex.next?{next:linear.next,probability:Math.min(linear.probability,lex.probability)}:null};
}
export const cuts=[.80,.85,.90,.93,.95,.97,.99];
export const modes=['linear','lex','agree'];
const transition=(old,next)=>label(old).id+':'+label(next).id;
export function observe(table,author,old,gold,guesses){
  for(const a of modes){const g=guesses[a];if(!g)continue;const key=transition(old,g.next),grid=((table[a]??={})[key]??={});
    for(const p of cuts)if(g.probability>=p){const byAuthor=grid[p]??={},q=byAuthor[author]??={edits:0,known:0,fixed:0,spoiled:0,other:0};
      q.edits++;if(gold){q.known++;if(g.next===gold)q.fixed++;else if(old===gold)q.spoiled++;else q.other++;}
    }
  }
}
export function calibrate(table){
  const policies=modes.map(mode=>{const rules={},tot={edits:0,known:0,fixed:0,spoiled:0,other:0};
    for(const [key,grid] of Object.entries(table[mode]??{})){const good=[];
      for(const [cut,authors] of Object.entries(grid)){const list=Object.values(authors),q=list.reduce((a,b)=>addStats(a,b),{});if(q.known<20||list.filter(a=>a.known>=3).length<2||q.fixed/q.known<.85||wilson(q.fixed,q.known)<.70||list.some(a=>a.fixed<a.spoiled))continue;
        good.push({cut:Number(cut),counts:q,authors});}
      good.sort((a,b)=>(b.counts.fixed-b.counts.spoiled)-(a.counts.fixed-a.counts.spoiled)||b.cut-a.cut);
      if(good.length){rules[key]=good[0];addStats(tot,good[0].counts);}
    }return {mode,rules,counts:tot};});
  policies.sort((a,b)=>(b.counts.fixed-b.counts.spoiled)-(a.counts.fixed-a.counts.spoiled));
  return policies[0];
}
export function choose(policy,old,guesses){
  const g=guesses[policy.mode];if(!g)return null;
  const rule=policy.rules[transition(old,g.next)];return rule&&g.probability>=rule.cut?g:null;
}
// Supplied-only errors: unmarked positions are unknown, not negatives. Exact
// marked-word score is retained as a separate strict diagnostic.
export function partial(row,pred){
  const q={words:0,marked:0,exact:0,inner:0,innerErrors:0,final:0,finalErrors:0};
  for(let i=0;i<row.length;i++){const {m,marked}=row[i],p=pred[i].split(':');assert.equal(p.length,m.length);q.words++;q.marked+=Number(marked);q.exact+=Number(marked&&m.join(':').replaceAll('ٰ','')===pred[i].replaceAll('ٰ',''));
    for(let j=0;j<m.length;j++)if(m[j]){const k=j===m.length-1?'final':'inner';q[k]++;q[k+'Errors']+=Number(m[j]!==p[j]);}}
  return q;
}
