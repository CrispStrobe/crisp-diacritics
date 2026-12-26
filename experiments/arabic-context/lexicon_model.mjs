export function trainLexicon(rows){
 const pools=new Map();
 function add(key,value){
   let c=pools.get(key);if(!c)pools.set(key,c=new Map());c.set(value,(c.get(value)||0)+1);
 }
 for(let r of rows)for(let i=0;i<r.length;i++){
    let {w,m,marked}=r[i];if(!marked||w.length<2)continue;
    const a=r[i-1]?.w||"",b=r[i+1]?.w||"";
    const stem=m.slice(0,-1).join(":").replaceAll("ٰ",""),end=m.at(-1).replaceAll("ٰ","");
    add("I"+w,stem);
    if(a){add("A"+a+" "+w,stem);add("J"+a+" "+w,end)}
    if(b){add("B"+b+" "+w,stem);add("K"+b+" "+w,end)}
 }
 let rules=new Map();
 for(let [k,counts] of pools){
    let best=0,all=0,value;
    for(let [label,n] of counts){all+=n;if(n>best){best=n;value=label}}
    if(all>=(k[0]==="I"?8:4)&&best/all>=.95)rules.set(k,value);
 }
 return (row,i,base)=>{
   const {w}=row[i],m=base.split(":"),alt=m.slice(),diff=m.map(()=>0);
   const left=(row[i-1]?.w||"")+" "+w,right=(row[i+1]?.w||"")+" "+w;
   const inner=rules.get("A"+left)??rules.get("B"+right)??rules.get("I"+w);
   const end=rules.get("J"+left)??rules.get("K"+right);
   function change(j,v){if(m[j].replaceAll("ٰ","")!==v&&!m[j].includes("ٰ")){alt[j]=v;diff[j]=100}}
   if(inner!==undefined)inner.split(":").forEach((v,j)=>change(j,v));
   if(end!==undefined)change(m.length-1,end);
   return {m,alt,diff};
 }
}
