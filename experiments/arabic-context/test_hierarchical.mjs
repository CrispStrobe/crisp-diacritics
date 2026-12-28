import assert from 'node:assert/strict';
import {evidence,collect,fitHierarchy,hierarchicalGuess} from './hierarchical.mjs';
const n={next:'ِ',probability:.97},w={next:'ِ',probability:.93},bad={next:'ُ',probability:.99};
assert.deepEqual(evidence({narrow:n,morph:w}),{arm:'agreement',next:'ِ',probability:.93});
assert.equal(evidence({narrow:n,morph:bad}),null);
assert.equal(evidence({narrow:n,morph:null}).arm,'narrow-only');
assert.equal(evidence({narrow:null,morph:w}).arm,'wide-only');
const obs={gold:'ِ',last:'َ',before:false,marked:true,reference:'ِ',prefix:''};
const g=evidence({narrow:n,morph:w});
let t={};for(let i=0;i<30;i++)collect(t,'a','x',obs,g);
assert.equal(Object.keys(fitHierarchy(t).rules).length,0);
for(let i=0;i<10;i++){collect(t,'b','y',obs,g);collect(t,'c','y',obs,g);}
assert.equal(fitHierarchy(t).counts.fixed,50);
assert.ok(hierarchicalGuess(fitHierarchy(t),obs,g));
assert.equal(hierarchicalGuess(fitHierarchy(t),obs,{...g,arm:'wide-only'}),null);
for(let i=0;i<4;i++)collect(t,'d','z',{...obs,gold:'َ',before:true,reference:'َ'},g);
assert.equal(Object.keys(fitHierarchy(t).rules).length,0);
console.log('Hierarchical abstention and support tests passed');

import {metric} from './strict_metrics.mjs';
const x=metric([{m:['َ','','ُ']},{m:['ٰ','ّ']}],['َ:ِ:ِ',':ّ']);
assert.deepEqual(x,{words:2,exact:1,positions:5,errors:2,innerPositions:3,innerErrors:1,supplied:3,suppliedErrors:1,empty:2,emptyErrors:1});
assert.throws(()=>metric([{m:['َ']}],[]));
