// Hashed multiclass averaged perceptron. Training text is explicit and separate
// from evaluation data. Do not apply to a marked source word.
export function trainModel(rows, predictions, {epochs=4, bits=18, seed=127, target="full", initial=null}={}) {
  if(!Number.isInteger(bits)||bits<8||bits>20||!Number.isInteger(epochs)||epochs<1||
      !["full","final","internal"].includes(target))throw Error("Invalid model settings");
  const N=1<<bits,K=16;
  const w=new Float32Array(N*K),avg=new Float32Array(N*K);
  const labels=["","ً","ٌ","ٍ","َ","ُ","ِ","ّ","ْ","ًّ","ٌّ","ٍّ","َّ","ُّ","ِّ","other"];
  const hash=s=>{let h=17;for(let i=0;i<s.length;i++)h=Math.imul(31,h)+s.charCodeAt(i)|0;return h};
  const H=s=>s.split(":").map(d=>labels.indexOf(d.replaceAll("ٰ","")));
  function features(row,i,base,cb){
    const t=row[i].w,l=row[i-1]?.w||"",r=row[i+1]?.w||"",m=H(base),str="##"+t+"##",n=t.length;
    const a=hash(l),b=hash(r),c=hash(t),f=hash(l.slice(-2)),g=hash(r.slice(0,2)),d=hash(t.slice(-2)),e=hash(t.slice(0,2));
    for(let j=0;j<n;j++){
      const left=str.charCodeAt(j+1),mid=str.charCodeAt(j+2),right=str.charCodeAt(j+3),letter=m[j];
      if(letter<0)continue;
      let h=letter*8+(j===0?1:0)+(j===n-1?2:0)+(j===n-2?4:0);
      let z=left*41+mid,y=mid*41+right,u=z*41+right,q=n-j;
      let x=[
       letter,h,mid*128+h,z*128+h,y*128+h,u*128+h,u*41+str.charCodeAt(j),u*41+str.charCodeAt(j+4),
       c*32+j,c*256+j*16+letter,h*128+(m[j-1]??16),h*128+(m[j+1]??16),
       d*256+h,e*256+h,mid*256+q*16+j,
       a*128+h,b*128+h,f*128+h,g*128+h,
       a*8192+mid*128+h,b*8192+mid*128+h,
       a*65536+c*32+j,b*65536+c*32+j,
       a*8192+d*128+h,b*8192+d*128+h,
       h*256+(r.startsWith("ال")?1:0)+(t.startsWith("ال")?2:0)+(l.startsWith("ال")?4:0)+n*8,
       hash(t.slice(j-1<0?0:j-1,j+3))*128+h
      ];
      for(let k=0;k<x.length;k++){
        let v=Math.imul(x[k]^(x[k]>>>16),0x9e3779b1)+Math.imul(k,0x6a09e667)|0;
        x[k]=((v^(v>>>15))&(N-1))*K;
      }
      cb(x,j,letter);
    }
  }
  const scores=new Float32Array(K);
  function predict(x,weights){
    scores.fill(0);
    for(let p=0;p<x.length;p++)for(let k=0;k<K-1;k++)scores[k]+=weights[x[p]+k];
    let best=0;for(let k=1;k<K-1;k++)if(scores[k]>scores[best])best=k;return best;
  }
  let order=[],idx=0;
  for(let row of rows){order.push([row,idx]);idx+=row.length}
  if(idx!==predictions.length)throw Error('train length');
  if(initial!==null){
    if(!(initial instanceof Float32Array)||initial.length!==avg.length)throw Error("Invalid weights");
    avg.set(initial);
  }
  for(let epoch=0;initial===null&&epoch<epochs;epoch++){
    for(let k=order.length-1;k>0;k--){seed=Math.imul(seed,1664525)+1013904223>>>0;let j=seed%(k+1);[order[k],order[j]]=[order[j],order[k]]}
    for(let [row,offset] of order)for(let i=0;i<row.length;i++)if(row[i].marked){
      features(row,i,predictions[offset+i],(x,j)=>{
        // Keep the historical baseline reproducible. In the split experiment
        // missing positions have no label and never trigger an update.
        if(target!=="full" && (!row[i].m[j].replaceAll("ٰ","") ||
           (target==="final")!==(j===row[i].w.length-1)))return;
        let y=labels.indexOf(row[i].m[j].replaceAll("ٰ",""));if(y<0)return;
        let pred=predict(x,w);if(pred!==y)for(let f of x){w[f+y]++;w[f+pred]--}
      })
    }
    for(let i=0;i<w.length;i++)avg[i]+=w[i]/epochs;
  }
  const classify=(row,i,base)=>{
    let m=base.split(":"),alt=m.slice(),diff=m.map(()=>0);
    features(row,i,base,(x,j,original)=>{
      let k=predict(x,avg);
      if(k!==original){alt[j]=labels[k];diff[j]=scores[k]-scores[original]}
    });
    return {m,alt,diff};
  };
  classify.weights=()=>avg.slice();
  return classify;
}
export function correction(model,row,i,base,{internal=40,ending=20}={}){
  const {m,alt,diff}=model(row,i,base);
  return alt.map((x,j)=>diff[j]>(j===m.length-1?ending:internal)?x:m[j]).join(":");
}

// Use the same model with every internal correction disabled.
export function endingsOnly(model){
  return (row,i,base)=>{
    const o=model(row,i,base);
    return {...o,diff:o.diff.map((x,j)=>j===o.diff.length-1?x:0)};
  };
}

export function retainEnding(model){
  const final=endingsOnly(model);
  return (row,i,base)=>{
    const vote=final(row,i,base);
    const j=vote.diff.length-1;
    if(!vote.alt[j])vote.diff[j]=0;
    return vote;
  };
}

export function splitModel(internal, final) {
  return (row,i,base)=>{
    const vote=internal(row,i,base);
    const ending=final(row,i,base);
    const j=vote.diff.length-1;
    vote.diff[j]=ending.diff[j];
    vote.alt[j]=ending.alt[j];
    return vote;
  };
}

// Research arm. The observed-only learner has no evidence for an empty
// position. It may break a tie between two vowel readings, never fill a
// blank, remove a mark or override a confident retained-model correction.
export function selectiveEnding(model, observed) {
  const prior = retainEnding(model);
  const supported = /^ّ?[ً-ِْ]$/u;
  return (row, i, base) => {
    const vote = prior(row, i, base);
    const j = vote.m.length - 1;
    const source = vote.m[j];
    if (vote.diff[j] > 20 || !supported.test(source)) return vote;
    const other = observed(row, i, base);
    const next = other.alt[j];
    if (other.diff[j] > 30 && supported.test(next) &&
        next.startsWith("ّ") === source.startsWith("ّ")) {
      vote.alt[j] = next;
      vote.diff[j] = other.diff[j];
    }
    return vote;
  };
}
