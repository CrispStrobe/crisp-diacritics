import assert from "node:assert/strict";
import { parse, rows, prepare } from "./prepare_model.mjs";
import { trainModel, correction, endingsOnly, retainEnding } from "./context_model.mjs";
import { score } from "./score_model.mjs";

assert.deepEqual(rows('"1","قال ""زيد"""\r\n"2","ب"\n',{}),['قال "زيد"','ب']);
assert.equal(parse("ٱلْعِلْمُ")[0].w,"العلم");
assert.deepEqual(parse("الشَّمْسُ")[0].m,["","","َّ","ْ","ُ"]);
const r=parse("كَتَبَ زَيْدٌ"), labels=r.map(x=>x.m.join(":"));
const m=trainModel([r],labels,{epochs:2,bits:10});
assert.equal(correction(m,r,0,labels[0],{internal:Infinity,ending:Infinity}),labels[0]);
assert.equal(score([r],[labels,labels],m).all.kitab.exact,2);
assert.throws(()=>score([r],[labels,labels.slice(0,1)],m));
const gold=parse("هٰذَا");
const a=["ٰ:َ:"],b=["َ:َ:"];
const x=score([gold],[a,b],(row,i,base)=>({m:base.split(":"),alt:base.split(":"),diff:[0,0,0]}));
assert.equal(x.all.kitab.exact,1);
assert.equal(x.all.prose.normalized,0);
const p=prepare({"train.csv":["قَالَ زَيْدٌ","قَالَ عَمْرٌو"],"al-kafi.csv":[],"holdout":["قَالَ زَيْدٌ"]});
assert.equal(p.train.length,1);
assert.equal(p.train[0][1].w,"عمرو");
const fake=(row,i,base)=>({m:base.split(":"),alt:["ُ","ُ","ُ"],diff:[100,100,100]});
assert.equal(correction(endingsOnly(fake),r,0,labels[0]),"َ:َ:ُ");
const erase=()=>({m:["َ","َ","َ"],alt:["ُ","ُ",""],diff:[100,100,100]});
assert.equal(correction(retainEnding(erase),r,0,labels[0]),labels[0]);
assert.equal(correction(retainEnding(fake),r,0,labels[0]),"َ:َ:ُ");
import { restore } from "./restore_model.mjs";
const seen=[];
function unmarked(groups) {
  seen.push(...groups.map(row=>row.map(x=>x.w)));
  return groups.flat().map(x=>":".repeat(x.w.length-1));
}
function forceDamma(row,i,base) {
  const m=base.split(":");
  return {m,alt:m.map(()=>"ُ"),diff:m.map(()=>100)};
}
const source="📜 قال  زيد، ثم\tخرج.\r\nسَلَمَ كَتب شـرح ع\u200dلي بن2 xعلم ع\u0654لم ٱسم الله";
const rendered=restore(source,unmarked,forceDamma);
assert.equal(rendered,"📜 قالُ  زيدُ، ثمُ\tخرجُ.\r\nسَلَمَ كَتب شـرح ع\u200dلي بن2 xعلم ع\u0654لم ٱسم اللهُ");
assert.deepEqual(seen,[["قال","زيد"],["ثم","خرج"],["الله"]]);
assert.equal(restore(rendered,()=>{throw Error("already marked")},forceDamma),rendered);
assert.equal(restore("قال",()=>["َ::َ"],erase),"قَالَ");
assert.throws(()=>restore("قال",()=>["َ::x"],forceDamma));
assert.throws(()=>restore("قال",()=>["::","::"],forceDamma));
assert.throws(()=>restore("قال",()=>[],forceDamma));
for(const mark of ["َ","ِ","ُ","ً","ٍ","ٌ","ّ","ْ","ٰ","ًّ","\u06d6","\u0654"]){
  const supplied="ب"+mark+"سم";
  assert.equal(restore(supplied,()=>{throw Error("marked word")},forceDamma),supplied);
}


import { holdout } from "./prepare_model.mjs";
const control=holdout(["قَالَ زَيْدٌ","سلام","سلام","123"],[parse("قال زيد")]);
assert.deepEqual(control.counts,{total:4,kept:1,duplicate:1,overlap:1,empty:1});
assert.throws(()=>score([parse("كتب")],[[""],["::"]],m));
const masked=trainModel([parse("كَتب")],["::َ"],{bits:10,epochs:1,target:"final"});
assert.ok(masked.weights().every(x=>x===0));
assert.deepEqual(trainModel([],[],{bits:10,initial:m.weights()})(r,0,labels[0]),m(r,0,labels[0]));

import { selectiveEnding } from "./context_model.mjs";
import { paired, sample } from "./paired.mjs";
const vote=(last,margin)=>(row,i,base)=>{
  const m=base.split(":"),alt=m.slice(),diff=m.map(()=>0);
  alt[alt.length-1]=last;
  diff[diff.length-1]=margin;
  return {m,alt,diff};
};
const weak=vote("َ",5),strong=vote("ُ",31),selective=selectiveEnding(weak,strong);
assert.equal(correction(selective,r,0,"َ:َ:َ"),"َ:َ:ُ");
for (const ending of ["","ّ","َّ","ٰ"]) {
  const base="َ:َ:"+ending;
  assert.equal(correction(selective,r,0,base),base);
}
assert.equal(correction(selectiveEnding(vote("ِ",21),strong),r,0,"َ:َ:َ"),"َ:َ:ِ");
assert.equal(correction(selectiveEnding(weak,vote("ُ",30)),r,0,"َ:َ:َ"),"َ:َ:َ");
const audit=paired([parse("كَتَبُ كَتَبَ كَتب")],["َ:َ:َ","َ:َ:َ","َ::َ"],weak,selective);
assert.deepEqual([audit.wins,audit.losses,audit.added,audit.lost,audit.changesOnEmpty],[1,1,1,1,1]);
assert.deepEqual(sample([0,1,2,3,4,5],2),[1,4]);
assert.throws(()=>sample([1],0));

import { calibrate, gatedEnding, breakdown } from "./calibration.mjs";
const changes=[];
paired([parse("كَتَبُ كَتَبَ كَتب")],["َ:َ:َ","َ:َ:َ","َ::َ"],weak,selective,changes);
assert.equal(changes.length,2);
assert.equal(changes[0].phrase,"^ كتب كتب");
assert.deepEqual(breakdown(changes,"pair"),[{label:"َ→ُ",count:2,words:0,positions:0}]);
assert.deepEqual(breakdown(changes,"phrase",2),[]);
const [gain,loss]=changes;
assert.deepEqual(calibrate({a:[gain,gain]}),[]);
assert.deepEqual(calibrate({a:[gain],b:[gain,loss]}),[]);
const rules=calibrate({a:[gain],b:[gain]});
assert.deepEqual(rules,["كتب َ→ُ"]);
const gate=gatedEnding(weak,selective,rules);
assert.equal(correction(gate,parse("كتب"),0,"َ:َ:َ"),"َ:َ:ُ");
assert.equal(correction(gate,parse("ذهب"),0,"َ:َ:َ"),"َ:َ:َ");
assert.equal(correction(gate,parse("كتب"),0,"َ:َ:ِ"),"َ:َ:ِ");

import { protectKasra, protectedDelta } from "./calibration.mjs";
const sukun=selectiveEnding(weak,vote("ْ",31));
const protectedModel=protectKasra(weak,sukun);
const probe=[parse("عَنِ عَنِ عَنْ عَن")], marks=["َ:ِ","َ:ِ","َ:َ","َ:ِ"];
const edits=[];
const raw=paired(probe,marks,weak,sukun,edits);
const actual=paired(probe,marks,weak,protectedModel);
assert.equal(actual.changed,1);
assert.deepEqual(protectedDelta({paired:raw,pairs:breakdown(edits,"pair")}),
  {words:actual.wins-actual.losses,positions:actual.added-actual.lost});
assert.throws(()=>protectedDelta({paired:raw,pairs:[]}));

import { protectBeforeArticle } from "./calibration.mjs";
const connecting=protectBeforeArticle(weak,sukun);
for(const following of ["النبي","ٱلنبي","الكتاب"]) {
  const row=parse("عن "+following);
  assert.equal(correction(connecting,row,0,"َ:ِ"),"َ:ِ");
  assert.equal(correction(connecting,row,0,"َ:ُ"),"َ:ْ");
}
for(const following of ["","زيد","إلى","والناس"]) {
  const row=parse("عن "+following);
  assert.equal(correction(connecting,row,0,"َ:ِ"),"َ:ْ");
  assert.equal(correction(protectedModel,row,0,"َ:ِ"),"َ:ِ");
}

import { readerRows } from "./reader_rows.mjs";
const segmented=readerRows("📜 عَنِ ٱلنَّبِيِّ، عَنْ وَالنَّبِيِّ\nعَنِ النَّبِيِّ xكتب");
assert.deepEqual(segmented.map(group=>group.map(x=>x.w)),[["عن","النبي"],["عن","والنبي"],["عن","النبي"]]);
assert.equal(segmented[0][0].m.at(-1),"ِ");
assert.equal(segmented[1][0].m.at(-1),"ْ");
const predictBoundary=groups=>groups.flatMap(group=>group.map(({w})=>w==="عن"?"َ:ِ":Array(w.length).fill("َ").join(":")));
for(const gap of [" ","\t","\u00a0"]) {
  assert.ok(restore("عن"+gap+"النبي",predictBoundary,connecting).startsWith("عَنِ"+gap));
}
for(const gap of ["، ","؛ ",". ","\n","\r\n"," عَنْ "]) {
  assert.ok(restore("عن"+gap+"النبي",predictBoundary,connecting).startsWith("عَنْ"+gap));
}
for(const attached of ["والنبي","فالنبي"]) {
  assert.ok(restore("عن "+attached,predictBoundary,connecting).startsWith("عَنْ "));
}

import { proseRows } from "./prose_context.mjs";
const contexts=proseRows('قَالَ زَيْدُ بن عَمْرٍ: «عَنْهُ»؟ {كَتَبَ}، فَهَلْ "قَرَأَ"').flat();
const tagged=key=>contexts.filter(x=>x[key]).map(x=>x.w);
assert.deepEqual(tagged("name"),["زيد","عمر"]);
assert.deepEqual(tagged("quoted"),["عنه","كتب","قرأ"]);
assert.deepEqual(tagged("final"),["عنه","قرأ"]);
assert.equal(proseRows("محمد، بن")[0][0].name,false);
assert.equal(proseRows("«كتب")[0][0].quoted,false);

import { tafsirSample } from "./tafsir_sample.mjs";
const csvProbe='"1.1","واحد"\r\n"1.2","قال ""اثنان"", هنا"\r\n"1.3","ثلاثة"';
assert.deepEqual(tafsirSample(csvProbe,{rows:3,limit:1}),['قال "اثنان", هنا']);
assert.deepEqual(tafsirSample(csvProbe+"\r\n",{rows:3,limit:4}),["واحد",'قال "اثنان", هنا',"ثلاثة"]);
assert.throws(()=>tafsirSample(csvProbe,{rows:4,limit:1}));
assert.throws(()=>tafsirSample('"1","قال\nزيد"',{rows:1,limit:1}));

import { quoteRanges,quotationKind,chooseReading } from "./quotation.mjs";
const quoteProbe='«قال {زيد}» ثم ﴿نص﴾ "كلام"';
const quoteKindAt=word=>quotationKind(quoteRanges(quoteProbe),quoteProbe.indexOf(word));
assert.equal(quoteKindAt("قال"),"speech");
assert.equal(quoteKindAt("زيد"),"speech");
assert.equal(quoteKindAt("ثم"),"outside");
assert.equal(quoteKindAt("نص"),"verse");
assert.equal(quoteKindAt("كلام"),"speech");
for(const broken of ["«قال","}","«{كلام»}","{نص} \""]) {
  assert.equal(quotationKind(quoteRanges(broken),1),"ambiguous");
}
for (const policy of ["verse","all"]) {
  assert.equal(chooseReading("verse","a","k",policy),"k");
  assert.equal(chooseReading("ambiguous","a","k",policy),"a");
  assert.equal(chooseReading("outside","a","k",policy),"a");
}
assert.equal(chooseReading("speech","a","k","verse"),"a");
assert.equal(chooseReading("speech","a","k","all"),"k");
assert.throws(()=>chooseReading("verse","a","k","unknown"));
assert.deepEqual(tafsirSample(csvProbe,{rows:3,limit:1},2),["واحد","ثلاثة"]);
assert.deepEqual(tafsirSample(csvProbe,{rows:3,limit:3},1),[]);

const routeProse=groups=>groups.flat().map(()=> "َ:ِ");
const routeKitab=groups=>groups.flat().map(()=> "َ:ُ");
const mixedQuotes="عن {عن عن} عن\r\n«عن» عَنْ\nعن ﴿عن﴾\n«عن\nعن»";
assert.equal(restore(mixedQuotes,routeProse,weak,routeKitab),
  "عَنِ {عَنُ عَنُ} عَنِ\r\n«عَنُ» عَنْ\nعَنِ ﴿عَنُ﴾\n«عَنِ\nعَنِ»");
assert.equal(restore("{عن}",routeProse,sukun,routeKitab),"{عَنُ}");
assert.throws(()=>restore("{عن}",routeProse,weak,()=>[]));

import { dialogueSample,quotationPins } from "./dialogue.mjs";
const incomplete='«أول» ثم «ثان';
assert.equal(quoteRanges(incomplete),null);
assert.equal(quotationKind(quoteRanges(incomplete,true),1),"speech");
assert.equal(quotationKind(quoteRanges(incomplete,true),incomplete.indexOf("ثان")),"outside");
assert.deepEqual(quoteRanges("«{نص»}",true),[]);
assert.deepEqual(quoteRanges("} «قال»",true),[]);
const eligible=dialogueSample(["«أ»","«ب»","«ج»","«د»","«ه»"],{group:"hadith",limit:1});
assert.deepEqual(eligible.blocked,["«ج»","«د»"]);
assert.deepEqual(eligible.selected,["«أ»","«ب»","«ه»"]);
assert.deepEqual(dialogueSample(["بلا","«قول»"],{group:"nights"}).selected,["«قول»"]);
assert.equal(Object.keys(quotationPins(true)).length,12);
const denseQuotes="قبل «قول» {نص} ".repeat(128);
const sortedPairs=quoteRanges(denseQuotes);
for (let offset=0;offset<=denseQuotes.length;offset++) {
  const expected=sortedPairs.find(r=>offset>r.start && offset<r.stop)?.kind ?? "outside";
  assert.equal(quotationKind(sortedPairs,offset),expected);
}
assert.equal(restore('عن {عن} «عن» ﴿عن﴾ "عن"',routeProse,weak,routeKitab,"verse"),
  'عَنِ {عَنُ} «عَنِ» ﴿عَنُ﴾ "عَنِ"');
assert.equal(restore('عن {عن} «عن\n{عن}',routeProse,weak,routeKitab,"verse"),
  'عَنِ {عَنِ} «عَنِ\n{عَنُ}');

import { prompts,consensus,scoreSpeech } from "./speech_metrics.mjs";
const take=(speaker_id,transcription)=>({speaker_id,transcription,sentence:"كتب"});
const speechCases=prompts([take("a","كَتَبَ"),take("a","كَتَبَ"),take("b","كَتَبُ")]);
assert.equal(speechCases.get("كتب").get("a").size,1);
const agreed=consensus(speechCases.get("كتب"));
assert.deepEqual(agreed[0].m,["َ","َ",null]);
assert.deepEqual(scoreSpeech(agreed,"كَتَبَ"),{words:0,exact:0,internal:2,internalHits:2,
  final:0,finalHits:0,disputed:1,blank:0,unmarked:0});
assert.throws(()=>prompts([take("a","ذهب")]));
assert.throws(()=>scoreSpeech(agreed,"كَتَمَ"));
assert.throws(()=>consensus(new Map()));
for (const breakChar of ["\n","\r","\r\n","\v","\f","\u0085","\u2028","\u2029"]) {
  const page="«عن"+breakChar+"{عن}";
  assert.equal(restore(page,routeProse,weak,routeKitab),"«عَنِ"+breakChar+"{عَنُ}");
  assert.equal(restore(page,routeProse,weak,routeKitab,"verse"),"«عَنِ"+breakChar+"{عَنُ}");
}

import { positionFathatan,alignFathatan } from "./fathatan.mjs";
import { boundaryClasses,recordEndings } from "./boundary_metrics.mjs";
assert.deepEqual(boundaryClasses("عن زيد، قال «جدا»"),["connected","punctuation","other","promptEnd"]);
assert.deepEqual(boundaryClasses("هل؟ نعم!"),["punctuation","promptEnd"]);
const beforeAlif=["ِ","ًّ",""], onAlif=["ِ","ّ","ً"];
assert.deepEqual(positionFathatan("جدا",beforeAlif,true),onAlif);
assert.deepEqual(positionFathatan("جدا",onAlif,false),beforeAlif);
assert.deepEqual(alignFathatan("جدا",onAlif,beforeAlif),beforeAlif);
assert.equal(alignFathatan("جدا",beforeAlif,["ِ",null,"ً"]),beforeAlif);
assert.equal(alignFathatan("جدا",beforeAlif,["ِ","","ً"]),beforeAlif);
assert.equal(positionFathatan("هدى",beforeAlif,true),beforeAlif);
for(const marks of [["","ً","ٰ"],["","ً","َ"],["","ً","ً"],["","ٌ",""]])
  assert.equal(positionFathatan("جدا",marks,true),marks);
const probeBins={};
recordEndings(probeBins,"جدا",parse("جِدّاً"),{test:"جِدًّا"});
assert.equal(probeBins.promptEnd.modes.test.placement,1);
assert.equal(probeBins.promptEnd.modes.test.hits,0);
assert.equal(scoreSpeech(parse("جِدّاً"),"جِدًّا",true).exact,1);
assert.equal(scoreSpeech(parse("جِدّاً"),"جِدًّا").exact,0);

import { fitKasra,kasraTrial,countEndings } from "./kasra.mjs";
const trainingRows=Array.from({length:8},(_,i)=>parse("قَالَ زَيْدُ ذَهَبَ "+["أ","ب","ت","ث","ج","ح","خ","د"][i]));
const evidence=fitKasra(trainingRows);
assert.equal(evidence.get("L قال زيد"),"ُ");
assert.equal(fitKasra(trainingRows.slice(1)).size,0);
assert.equal(fitKasra([parse("زيدُ هنا ".repeat(20))]).size,0);
assert.equal(fitKasra([...trainingRows,parse("قال زيدِ ذهب")]).has("W زيد"),false);
const contextTrial=kasraTrial(weak,evidence);
const endingBase="َ:ْ:ِ";
assert.equal(correction(contextTrial,parse("قال زيد ذهب"),1,endingBase),"َ:ْ:ُ");
assert.equal(correction(contextTrial,parse("قال زيد"),1,endingBase),endingBase);
assert.equal(correction(contextTrial,parse("زيد هناك"),0,endingBase),endingBase);
assert.equal(correction(kasraTrial(weak,evidence,true),parse("زيد هناك"),0,endingBase),"َ:ْ:ُ");
assert.equal(correction(contextTrial,parse("قال زيد ذهب"),1,"َ:ْ:ِّ"),"َ:ْ:ِّ");
const conflict=kasraTrial(weak,new Map([["L قال زيد","َ"],["R زيد ذهب","ُ"]]));
assert.equal(correction(conflict,parse("قال زيد ذهب"),1,endingBase),endingBase);
const errorBins=countEndings([parse("زَيْدُ ذَهَبَ")],[endingBase,"َ:َ:َ"],weak);
assert.deepEqual(errorBins,{labeled:1,correct:0,predictedKasra:1,suppliedKasra:0,correctKasra:0,forDamma:1,forFatha:0});

import { agreementTrial } from "./kasra.mjs";
const joint=(a,b)=>correction(agreementTrial(a,b),parse("زيد هناك"),0,endingBase);
assert.equal(joint(vote("ُ",11),vote("ُ",11)),"َ:ْ:ُ");
assert.equal(joint(vote("ُ",10),vote("ُ",11)),endingBase);
assert.equal(joint(vote("ُ",11),vote("ُ",10)),endingBase);
assert.equal(joint(vote("َ",11),vote("ُ",11)),endingBase);
assert.equal(joint(vote("ْ",15),vote("ْ",15)),endingBase);
assert.equal(joint(vote("َ",21),vote("ُ",11)),"َ:ْ:َ");

import {holdoutIndex} from "./prepare_model.mjs";
const exclusions=[parse("عن زيد"),parse("أ ب ت ث ج ح خ د ذ")];
const indexed=holdoutIndex(exclusions);
const passages=["عن زيد","عن أ ب ت ث ج ح خ د","قال عمرو","قَالَ عَمْرٌو","123"];
const accepted=[];
const firstScreen=indexed.screen(passages,line=>accepted.push(line));
assert.deepEqual(firstScreen,holdout(passages,exclusions));
assert.deepEqual(accepted,["قال عمرو"]);
assert.deepEqual(indexed.screen(passages),firstScreen);
indexed.add(firstScreen.kept);
assert.deepEqual(indexed.screen(passages),holdout(passages,[...exclusions,...firstScreen.kept]));
assert.equal(indexed.screen(passages).counts.kept,0);

import { auditContexts,cue } from "./kasra_context.mjs";
assert.equal(cue("وعن","أبي","زيد"),"after preposition");
assert.equal(cue("زيد","بن","عمر"),"name marker");
assert.equal(cue("فقال","زيد","إن"),"reporting verb");
assert.equal(cue("منزل","زيد","هنا"),"other");
{
  const audit=auditContexts();
  const zayd=parse("زَيْدُ ذَهَبَ");
  const zaydI=parse("زَيْدِ ذَهَبَ");
  audit.record(zayd,0,endingBase,"َ:ْ:ُ");
  audit.record(zaydI,0,endingBase,"َ:ْ:ُ");
  audit.record(parse("زَيْدِ قَالَ"),0,"َ:ْ:ِّ","َ:ْ:ِّ");
  const bins=audit.finish();
  assert.equal(bins.all.contexts,2);
  assert.equal(bins.all.tokens,3);
  assert.deepEqual(bins.repeated.weighted,{tp:0.5,fp:0.5,fn:0,delta:0,words:0});
  assert.deepEqual(bins.single.raw,{tp:0,fp:0,fn:1,delta:0,words:0});
  const partial=auditContexts();
  partial.record(zayd,0,"ُ:ْ:ِ","ُ:ْ:ُ");
  assert.equal(partial.finish().all.raw.delta,1);
  assert.equal(partial.finish().all.raw.words,0);
}
import { chainRole,chainTrial,chainCounts } from "./chain.mjs";
{
  const report=parse("وحدثنا زيدُ بنُ عمرٍو");
  const prep=parse("عن زيدِ بنِ عمرٍو");
  assert.deepEqual(report.map((_,i)=>chainRole(report,i)),
    [undefined,"report head","report marker","report dependent"]);
  assert.equal(chainCounts([prep])["prep marker"].kasra,1);
  const trial=chainTrial(weak);
  assert.equal(correction(trial,report,1,endingBase),"َ:ْ:ُ");
  assert.equal(correction(trial,report,2,"ْ:ِ"),"ْ:ُ");
  assert.equal(correction(trial,report,3,endingBase),endingBase);
  assert.equal(correction(trial,prep,2,"ْ:ُ"),"ْ:ِ");
  const reporting=chainTrial(weak,{reportingOnly:true});
  assert.equal(correction(reporting,prep,2,"ْ:ُ"),"ْ:ُ");
  assert.equal(correction(reporting,report,1,endingBase),"َ:ْ:ُ");
  assert.equal(correction(reporting,report,2,"ْ:ِ"),"ْ:ُ");
  assert.equal(correction(reporting,report,3,endingBase),endingBase);
  assert.equal(correction(reporting,parse("حدثنا عبد الله بن عمرو"),3,"ْ:ِ"),"ْ:ِ");
  assert.equal(correction(trial,prep,1,"َ:ْ:ُ"),"َ:ْ:ُ");
  assert.equal(correction(trial,report,2,"ْ:ِّ"),"ْ:ِّ");
  assert.equal(correction(chainTrial(vote("َ",21)),report,2,"ْ:ِ"),"ْ:َ");
  assert.equal(chainRole(parse("حدثنا عن زيد بن عمرو"),3),"prep marker");
  assert.equal(chainRole(parse("حدثنا عبد الله بن عمرو"),3),undefined);
  assert.equal(chainRole(parse("زيد بن عمرو"),1),undefined);
  assert.equal(chainRole(parse("حدثنا زيد بن"),1),undefined);
}
import { chainCue,compoundCue,trainingNames,auditChains,hasChain } from "./chain_audit.mjs";
{
  const seen=parse("عن زيد بن عمرو");
  const names=trainingNames([seen]);
  const a=parse("حدثنا زَيْدُ بْنُ عَمْرو");
  const b=parse("حدثنا زَيْدِ ابْنِ عَمْرو");
  const c=parse("حدثنا عَمْرُو بْنُ زَيْد");
  assert.equal(chainCue(a,1).key,chainCue(seen,2).key);
  assert.equal(chainCue(a,2).key,chainCue(b,2).key);
  assert.ok(names.has(chainCue(b,1).key));
  assert.ok(!names.has(chainCue(c,1).key));
  assert.equal(chainCue(parse("ومن زيد بن عمرو"),2).governor,"من");
  const compound=parse("حدثنا عبد الله بْنُ عمرو");
  assert.deepEqual(compoundCue(compound,3),{family:"abd",kind:"report",mark:"ُ"});
  assert.ok(hasChain(compound));
  assert.equal(chainRole(compound,3),undefined);
  assert.ok(!readerRows("حدثنا، زيد بن عمرو").some(hasChain));
  const unknown=parse("حدثنا زيد بن عمرو");
  const rows=[a,b,unknown];
  const base=rows.flatMap(row=>row.map(w=>w.m.map((m,i)=>i===w.m.length-1?"ِ":m).join(":")));
  const counts=auditChains(rows,base,weak,chainTrial(weak),names);
  assert.equal(counts.bins.all.distinct,3);
  assert.equal(counts.bins.seen.raw.changed,6);
  assert.equal(counts.bins.seen.raw.unknown,2);
  assert.equal(counts.bins.seen.raw.corrected,2);
  assert.equal(counts.bins.seen.raw.spoiled,2);
  assert.equal(counts.bins.seen.raw.wins,2);
  assert.equal(counts.bins.seen.raw.losses,2);
  assert.equal(counts.bins.seen.weighted.changed,2);
  assert.ok(Math.abs(counts.bins.seen.weighted.corrected-2/3)<1e-10);
}
import { abdMarker,compoundTrial } from "./compound.mjs";
import { auditCompound,compoundNames } from "./compound_audit.mjs";
{
  const a=parse("حدثنا عَبْدُ اللَّهِ بْنُ عَمْرٍو");
  const b=parse("حدثنا عَبْدِ اللَّهِ بْنِ عَمْرٍو");
  const c=parse("حدثنا عبد الله بن عمرو");
  const d=parse("حدثنا عبد الرحمن بن زيد");
  const known=compoundNames([a]);
  assert.ok(abdMarker(a,3));
  assert.ok(abdMarker(parse("وأخبرنا عبد الرحمن ابن زيد"),3));
  assert.ok(!abdMarker(a,2));
  assert.ok(!abdMarker(parse("عن عبد الله بن عمرو"),3));
  assert.ok(!abdMarker(parse("حدثنا أبو محمد بن زيد"),3));
  assert.ok(!abdMarker(parse("حدثنا عبد ربه بن زيد"),3));
  assert.ok(!abdMarker(parse("حدثنا عبد الله بن"),3));
  assert.ok(!readerRows("حدثنا، عبد الله بن عمرو").some(r=>r.some((_,i)=>abdMarker(r,i))));
  const policy=compoundTrial(chainTrial(weak,{reportingOnly:true}));
  assert.equal(correction(policy,a,3,"ْ:ِ"),"ْ:ُ");
  assert.equal(correction(policy,a,1,"َ:ْ:ِ"),"َ:ْ:ِ");
  assert.equal(correction(policy,a,2,"َ:ْ:َ:ِ"),"َ:ْ:َ:ِ");
  assert.equal(correction(policy,a,3,"ْ:ِّ"),"ْ:ِّ");
  assert.equal(correction(compoundTrial(vote("َ",21)),a,3,"ْ:ِ"),"ْ:َ");
  const reader=[a,b,c,d],base=reader.flatMap(r=>r.map(w=>w.m.map((m,i)=>i===w.m.length-1?"ِ":m).join(":")));
  const bins=auditCompound(reader,base,weak,compoundTrial(weak),known);
  assert.equal(bins.all.distinct,2);
  assert.equal(bins.seen.raw.fixed,1);
  assert.equal(bins.seen.raw.spoiled,1);
  assert.equal(bins.seen.raw.unknown,1);
  assert.equal(bins.seen.weighted.changed,1);
  assert.equal(bins.unseen.raw.unknown,1);
}
console.log("context and Unicode checks passed");
