const preposition=/^[وف]?(?:من|عن|في|على|إلى|حتى)$/u;
const name=new Set(["بن","ابن","بنت","أبو","أبي","أبا"]);
const speech=/^[وف]?(?:قال|قالت|حدثنا|حدثني|أخبرنا|أخبرني|سمعت)$/u;

export function cue(left,word,right) {
  if(preposition.test(left)) return "after preposition";
  if([left,word,right].some(w=>name.has(w))) return "name marker";
  if(speech.test(left)||speech.test(word)) return "reporting verb";
  return "other";
}

export function auditContexts() {
  const groups=new Map();
  function record(row,i,result,trial) {
    const gold=row[i].m.at(-1), predicted=result.split(":").at(-1), joint=trial.split(":").at(-1);
    const clean=s=>s.replaceAll("ٰ","");
    const reference=clean(row[i].m.join(":"));
    const triple=[row[i-1]?.w??"^",row[i].w,row[i+1].w];
    const key=JSON.stringify(triple);
    const t=groups.get(key)??{category:cue(...triple),n:0,tp:0,fp:0,fn:0,delta:0,words:0};
    t.n++;
    t.tp+=predicted==="ِ" && gold==="ِ";
    t.fp+=predicted==="ِ" && gold!=="ِ";
    t.fn+=predicted!=="ِ" && gold==="ِ";
    t.delta+=Number(joint===gold)-Number(predicted===gold);
    t.words+=Number(clean(trial)===reference)-Number(clean(result)===reference);
    groups.set(key,t);
  }
  function finish() {
    const bins={};
    for(const {category,n,...counts} of groups.values()){
      for(const key of ["all",category,n>1?"repeated":"single"]){
        const bin=bins[key]??={contexts:0,tokens:0,raw:{},weighted:{}};
        bin.contexts++;
        bin.tokens+=n;
        for(const [k,v] of Object.entries(counts)){
          bin.raw[k]=(bin.raw[k]??0)+v;
          bin.weighted[k]=(bin.weighted[k]??0)+v/n;
        }
      }
    }
    return bins;
  }
  return {record,finish};
}
