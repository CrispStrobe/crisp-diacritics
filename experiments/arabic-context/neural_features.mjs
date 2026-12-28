import { label } from "./case_model.mjs";
import { chainRole,chainGovernor } from "./chain.mjs";
import { abdMarker } from "./compound.mjs";

// A fixed Unicode alphabet, shared between training and the portable inference
// path. Keep hamza variants distinct; padding and out-of-alphabet are separate.
export const alphabet="ابتثجحخدذرزسشصضطظعغفقكلمنهوىيءآأؤإئة";
export const W=5, S=8, E=8, H=24, C=48, K=7;
export const A=alphabet.length+2;
const roleNames=["report head","report marker","report dependent","prep head","prep marker","prep dependent"];
const preposition=/^[وف]?(?:من|عن|في|على|إلى|حتى|ب|ل|ك)$/u;
const connector=/^(?:إن|أن|كان|ليس|لم|لن|لا|ما|يا|قد|إذ|إذا|ثم)$/u;
export function wordChars(word){
  const w=[...(word??"")],ids=w.map(c=>{const i=alphabet.indexOf(c);return i<0?1:i+2});
  const first=ids.slice(0,4),last=ids.slice(-4);
  return [...first,...Array(4-first.length).fill(0),...Array(4-last.length).fill(0),...last];
}
const onehot=(n,i)=>Array.from({length:n},(_,k)=>Number(k===i));
export function neuralFeatures(row,i,base){
  const words=Array.from({length:W},(_,j)=>row[i+j-2]?.w??"");
  const m=base.split(":"),f=label(m.at(-1)),p=label(m.at(-2));
  if(!f)throw Error("Neural features require comparable predicted final mark");
  const [ll,l,w,r,rr]=words,role=chainRole(row,i);
  const x=words.flatMap(wordChars);
  const z=[
    ...onehot(K,f.id),...onehot(K+1,p?.id??K),Number(!!f.sh),Number(!!p?.sh),
    ...onehot(roleNames.length+1,roleNames.indexOf(role)+1),Number(abdMarker(row,i)),
    Number(!l),Number(!r),Number(preposition.test(l)),Number(preposition.test(r)),
    Number(connector.test(l)),Number(connector.test(r)),Number(chainGovernor(l)==="report"),
    ...words.map(s=>Math.min(s.length,12)/12),
    Number(w.startsWith("ال")),Number(w.startsWith("وال")||w.startsWith("فال")),
    Number(w.endsWith("ون")),Number(w.endsWith("ين")),Number(w.endsWith("ات")),
    Number(w.endsWith("ة")),Number(w.endsWith("ان")),Number(w.endsWith("ه")),
    Number(w.endsWith("ا")),Number(w.endsWith("ي"))
  ];
  if(x.length!==W*S||z.length!==Z)throw Error("Neural feature dimensions");
  return {x,z};
}
export const Z=47;
export const dimensions={A,W,S,E,H,C,K,Z};
