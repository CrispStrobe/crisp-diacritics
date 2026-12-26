import { restore } from "./restore_model.mjs";
// Deliberately request a visible change on every eligible bare word.
// Compare the result with the original independently of prediction accuracy.
export function checkPreservation(source) {
  const predict=groups=>groups.flat().map(({w})=>":".repeat(w.length-1));
  function force(row,i,p){
    const m=p.split(":");
    return {m,alt:m.map(()=>"ُ"),diff:m.map(()=>100)};
  }
  const changed=restore(source,predict,force);
  const split=s=>s.match(/[\p{L}\p{M}\p{N}\p{Pc}\u200c\u200d]+|[^\p{L}\p{M}\p{N}\p{Pc}\u200c\u200d]+/gu)||[];
  const before=split(source),after=split(changed);
  if(before.length!==after.length)throw Error("Changed token boundaries");
  const totals={protectedWords:0,correctedWords:0,separators:0};
  before.forEach((s,i)=>{
    if(/\p{M}/u.test(s))totals.protectedWords++;
    if(!/[\p{L}\p{M}\p{N}]/u.test(s))totals.separators++;
    if(s===after[i])return;
    if(!/^\p{Script=Arabic}+$/u.test(s)||/[\p{M}\p{N}]/u.test(s)||after[i]!==s+"ُ")
      throw Error("Source changed at token "+i);
    totals.correctedWords++;
  });
  if(changed!==restore(changed,predict,force))throw Error("Second pass drift");
  return totals;
}
