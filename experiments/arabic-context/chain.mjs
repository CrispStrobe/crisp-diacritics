const marker=w=>w==="بن" || w==="ابن";
export const chainGovernor=w=>/^[وف]?(حدثنا|حدثني|أخبرنا|أخبرني)$/u.test(w)?"report":
  /^[وف]?(من|عن|في|على|إلى|حتى)$/u.test(w)?"prep":null;

// Direct X بن Y only. Do not propagate nominative case into Y.
export function chainRole(row,i){
  const at=j=>row[j]?.w;
  const j=marker(at(i))?i:marker(at(i+1))?i+1:marker(at(i-1))?i-1:-1;
  if(j<2 || !at(j+1) || marker(at(j-1)) || chainGovernor(at(j-1)))return;
  const cue=chainGovernor(at(j-2));
  if(cue)return cue+" "+(i===j?"marker":i<j?"head":"dependent");
}

export function chainTrial(prior,{reportingOnly=false}={}){
  return (row,i,base)=>{
    const vote=prior(row,i,base), j=vote.diff.length-1;
    if(vote.m[j]==="ِ" && vote.diff[j]<=20 &&
       ["report head","report marker"].includes(chainRole(row,i))){
      vote.alt[j]="ُ";
      vote.diff[j]=21;
    }
    if(!reportingOnly && ["ُ","َ"].includes(vote.m[j]) && vote.diff[j]<=20 && chainRole(row,i)==="prep marker"){
      vote.alt[j]="ِ";
      vote.diff[j]=21;
    }
    return vote;
  };
}

export function chainCounts(rows){
  const bins={};
  for(const row of rows)for(let i=0;i<row.length;i++){
    const role=chainRole(row,i), mark=row[i].m.at(-1);
    if(!role || !mark)continue;
    const b=bins[role]??={total:0,damma:0,kasra:0};
    b.total++;
    b.damma+=mark==="ُ";
    b.kasra+=mark==="ِ";
  }
  return bins;
}
