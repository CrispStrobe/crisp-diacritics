// Explicit end-to-end checks with a freshly fitted local model and real fonts.
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, readFileSync, rmSync, existsSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { tmpdir } from "node:os";
import { spawnSync } from "node:child_process";
import { kitabPredictions, prosePredictions } from "./font_model.mjs";
import { unpackArticle } from "./article_model.mjs";
import { destinations, publish, unpack } from "./model_io.mjs";

const dir=mkdtempSync(join(tmpdir(),"crisp-export-"));
const model=process.argv[2];
const quoted=process.argv[3]==="--quoted";
const bracketed=process.argv[3]==="--bracketed";
const trial=bracketed || quoted || process.argv[3]==="--article";
const command=process.argv[3]==="--chain-reporting"?"restore-chain-reporting":process.argv[3]==="--chain"?"restore-chain":bracketed?"restore-bracketed":quoted?"restore-quoted":trial?"restore-article":"restore";
const cli=fileURLToPath(new URL("run_model.mjs",import.meta.url));
const run=(input,output,...options)=>spawnSync(process.execPath,[cli,command,model,input,output,...options],{
  encoding:"utf8"
});
try {
  const row=["عن","أبان","بن"].map(w=>({w}));
  assert.equal(kitabPredictions([row])[1].split(":").at(-1),"َ");
  assert.equal(prosePredictions([row])[1].split(":").at(-1),"ِ");
  const source=[
    "\ufeffبِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ",
    "قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ",
    "📜 \u200fكَتب\t ع\u0654لم شـرح ع\u200dلي بن2 xعلم 124",
    "عن أبان بن، عن، أبان بن",
    "ذهب  الطالب\tإلى المدرسة اليوم.",
    "عن النبي، عن والنبي؛ عن فالنبي. عن\nالنبي عن الْنبي",
    "جدا\nجِدًّا\nجِدّاً",
    "«عن\f{عن أبان بن}\u0085«عن\v﴿عن أبان بن﴾",
    "عن أبان بن {عن أبان بن} «عن أبان بن»",
    "عن النبي\nعن، النبي\nعن والنبي\nعن فالنبي\nبن سعيد بن",
  ].join("\r\n")+"\r\n";
  if(command==="restore-chain" || command==="restore-chain-reporting"){
    const names=join(dir,"names"), result=join(dir,"names-out");
    writeFileSync(names,"حدثنا محمد بن عبد الله، عن محمد بن عبد الله");
    assert.equal(run(names,result).status,0);
    assert.match(readFileSync(result,"utf8"),/مُحَمَّدُ بْنُ .*مُحَمَّدِ بْنِ /u);
  }
  const input=join(dir,"input.txt"), first=join(dir,"out.txt"), next=join(dir,"second.txt");
  writeFileSync(input,source);
  const a=run(input,first);
  assert.equal(a.status,0,a.stderr);
  const text=readFileSync(first,"utf8");
  assert.equal(readFileSync(input,"utf8"),source);
  assert.deepEqual(text.split("\r\n").slice(0,3),source.split("\r\n").slice(0,3));
  assert.equal(text.replace(/[ً-ْٰ]/gu,""),source.replace(/[ً-ْٰ]/gu,""));
  assert.match(text.split("\r\n")[4],/[ً-ْ]/u);
  const styled=join(dir,"styled.txt");
  assert.notEqual(run(input,styled,"--typo").status,0);
  assert.equal(existsSync(styled),false);
  assert.equal(run(input,styled,"--tanwin-on-alif").status,0);
  const placed=readFileSync(styled,"utf8");
  assert.equal(text.split("\r\n").at(-5),"جِدًّا\nجِدًّا\nجِدّاً");
  assert.equal(placed.split("\r\n").at(-5),"جِدّاً\nجِدًّا\nجِدّاً");
  assert.equal(run(input,styled,"--tanwin-on-alif").status===0,false);
  assert.equal(readFileSync(styled,"utf8"),placed);
  const pages=text.split("\r\n").at(-4);
  assert.equal(pages.includes("\f{عَنْ أَبَانَ "),bracketed || quoted);
  assert.equal(pages.includes("\v﴿عَنْ أَبَانَ "),bracketed || quoted);
  const contrast=text.split("\r\n").at(-3);
  assert.match(contrast,/^عَنْ أَبَانِ /u);
  assert.equal(contrast.includes("{عَنْ أَبَانَ "),quoted || bracketed);
  assert.equal(contrast.includes("«عَنْ أَبَانَ "),quoted);
  const endings=text.split("\r\n").at(-2).split("\n");
  assert.match(endings[0],/^عَنِ /u);
  assert.match(endings[1],/^عَنْ، /u);
  for(const line of endings.slice(2,4)) assert.match(line,/^عَنْ /u);
  assert.equal(endings[4].split(" ")[1],trial?"سَعِيدِ":"سَعِيدٍ");
  const b=run(first,next);
  assert.equal(b.status,0,b.stderr);
  assert.equal(readFileSync(next,"utf8"),text);
  assert.notEqual(run(input,first).status,0);
  assert.equal(readFileSync(first,"utf8"),text);
  assert.notEqual(run(input,input).status,0);
  assert.equal(readFileSync(input,"utf8"),source);
  assert.throws(()=>destinations([dir+"/o",dir+"/./o"]));
  assert.throws(()=>publish([join(dir,"temp"),first],["partial","bad"]));
  assert.equal(existsSync(join(dir,"temp")),false);
  assert.equal(readFileSync(first,"utf8"),text);
  const corrupt=readFileSync(model);
  corrupt[corrupt.length-1]^=1;
  const load=trial?unpackArticle:unpack;
  assert.throws(()=>load(corrupt));
  assert.throws(()=>load(corrupt.subarray(0,100)));
  assert.throws(()=>(trial?unpack:unpackArticle)(readFileSync(model)));
  console.log("Real-font mixed export, round trip and file protection passed");
} finally {
  rmSync(dir,{recursive:true,force:true});
}
