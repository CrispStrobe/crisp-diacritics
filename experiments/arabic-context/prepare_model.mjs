export function rows(raw,cfg) {
  if(cfg.txt)return raw.split(/\r?\n/).filter(s=>s.trim());
  const out=[];let row=[],s="",quoted=false;
  for(let i=0;i<raw.length;i++){
    const c=raw[i];
    if(c==='"'){if(quoted && raw[i+1]==='"'){s+='"';i++}else quoted=!quoted}
    else if(!quoted && (c===',' || c==='\n')){row.push(s);s="";if(c==='\n'){if(row.length!==2)throw Error("CSV");out.push(row[1]);row=[]}}
    else if(c!=='\r')s+=c;
  }
  if(quoted)throw Error("CSV quote");if(row.length)out.push(s);
  return cfg.tier&&out.length>256?Array.from({length:256},(_,i)=>out[Math.floor((2*i+1)*out.length/512)]):out;
}
export function parse(line) {
  const parsed=[];
  for(const word of line.replaceAll("ٱ","ا").match(/(?:[ابتثجحخدذرزسشصضطظعغفقكلمنهوىيءآأؤإئة][\u064b-\u0652\u0670]*)+/gu)||[]){
    let w="", marks=[];
    for(const [,ch,d] of word.matchAll(/(.)([\u064b-\u0652\u0670]*)/gu)){
      w+=ch;const sh=d.includes("ّ"),dag=d.includes("ٰ");
      let v=d.replace(/[ّٰ]/gu,"").slice(-1);
      if(sh&&v==="ْ")v="";
      marks.push(dag?(sh?"َّٰ":v==="َ"?"َٰ":"ٰ"):(sh?"ّ":"")+v);
    }
    parsed.push({w,m:marks,marked:marks.some(Boolean)});
  }
  return parsed;
}
function signature(row) {return row.map(x=>x.w).join(" ").replace(/[أإآ]/gu,"ا").replaceAll("ى","ي")}
function grams(s) {
  const a=s.split(" "),out=[s];
  for(let i=0;i+8<=a.length;i++)out.push(a.slice(i,i+8).join(" "));
  return out;
}
export function prepare(data) {
  const train=[],test={},exclude=new Set(),used=new Set();
  for(const [id,lines] of Object.entries(data)){
    if(["train.csv","al-kafi.csv"].includes(id))continue;
    const seen=new Set(),out=[];
    for(const s of lines){
      const row=parse(s),bare=row.map(x=>x.w).join(" ");
      if(!row.length||seen.has(bare))continue;
      out.push(row);seen.add(bare);
      for(const k of grams(signature(row)))exclude.add(k);
    }
    test[id]=out;
  }
  for(const id of ["train.csv","al-kafi.csv"]){
    for(const s of data[id]){
      const row=parse(s);
      if(!row.length||row.filter(x=>x.marked).length<.85*row.length)continue;
      const key=signature(row);
      if(used.has(key)||grams(key).some(k=>exclude.has(k)))continue;
      used.add(key); train.push(row);
    }
  }
  return {train,test};
}

// Apply only after training. Exclude complete duplicate rows and any
// shared eight-word quotation, including spelling variants used above.
export function holdout(lines, train, onKeep) {
  return holdoutIndex(train).screen(lines,onKeep);
}

// Build once for sequential evaluations. Adding exclusions is explicit so
// that similar rows in the same edition are handled as in holdout().
export function holdoutIndex(train) {
  const blocked=new Set();
  function add(rows) {
    for(const row of rows)for(const gram of grams(signature(row)))blocked.add(gram);
  }
  add(train);
  return {add,screen:(lines,onKeep)=>screen(lines,blocked,onKeep)};
}

function screen(lines,blocked,onKeep) {
  const seen=new Set(), kept=[];
  let duplicate=0, overlap=0, empty=0;
  for(const line of lines){
    const row=parse(line);
    if(!row.length){empty++;continue;}
    const key=signature(row);
    if(seen.has(key)){duplicate++;continue;}
    seen.add(key);
    if(grams(key).some(k=>blocked.has(k))){overlap++;continue;}
    kept.push(row);
    onKeep?.(line,row);
  }
  return {kept,counts:{total:lines.length,kept:kept.length,duplicate,overlap,empty}};
}
