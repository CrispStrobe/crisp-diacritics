import assert from 'node:assert/strict';

const clean=s=>s.replaceAll('ٰ','');
export function metric(row,output){
  assert.equal(row.length,output.length);
  const q={words:0,exact:0,positions:0,errors:0,innerPositions:0,innerErrors:0,supplied:0,suppliedErrors:0,empty:0,emptyErrors:0};
  for(let i=0;i<row.length;i++){
    const gold=row[i].m.map(clean),pred=output[i].split(':').map(clean);assert.equal(gold.length,pred.length);q.words++;q.exact+=Number(gold.every((m,j)=>m===pred[j]));
    for(let j=0;j<gold.length;j++){
      const mismatch=Number(gold[j]!==pred[j]);q.positions++;q.errors+=mismatch;
      if(j<gold.length-1){q.innerPositions++;q.innerErrors+=mismatch;}
      if(gold[j]){q.supplied++;q.suppliedErrors+=mismatch;}else{q.empty++;q.emptyErrors+=mismatch;}
    }
  }
  return q;
}
