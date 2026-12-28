import { chainGovernor } from "./chain.mjs";

// The cue is a reporting verb, عبد, a single article-bearing component,
// بن or ابن, and another name token. Match only within one reader group.
const marker=w=>w==="بن" || w==="ابن";
export function abdMarker(row,i){
  const at=j=>row[j]?.w;
  const component=at(i-1), dependent=at(i+1);
  return !!(i>=3 && marker(at(i)) && chainGovernor(at(i-3))==="report" &&
    at(i-2)==="عبد" && component?.startsWith("ال") && component.length>2 &&
    dependent && !marker(dependent) && !chainGovernor(dependent));
}
export function compoundTrial(prior){
  return (row,i,base)=>{
    const vote=prior(row,i,base), j=vote.diff.length-1;
    if(vote.m[j]==="ِ" && vote.diff[j]<=20 && abdMarker(row,i)){
      vote.alt[j]="ُ";
      vote.diff[j]=21;
    }
    return vote;
  };
}
