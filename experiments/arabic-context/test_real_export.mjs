// Explicit end-to-end checks with a freshly fitted local model and real fonts.
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, readFileSync, rmSync, existsSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { tmpdir } from "node:os";
import { spawnSync } from "node:child_process";
import { kitabPredictions, prosePredictions } from "./font_model.mjs";
import { destinations, publish, unpack } from "./model_io.mjs";

const dir=mkdtempSync(join(tmpdir(),"crisp-export-"));
const model=process.argv[2];
const cli=fileURLToPath(new URL("run_model.mjs",import.meta.url));
const run=(input,output)=>spawnSync(process.execPath,[cli,"restore",model,input,output],{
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
  ].join("\r\n")+"\r\n";
  const input=join(dir,"input.txt"), first=join(dir,"out.txt"), next=join(dir,"second.txt");
  writeFileSync(input,source);
  const a=run(input,first);
  assert.equal(a.status,0,a.stderr);
  const text=readFileSync(first,"utf8");
  assert.equal(readFileSync(input,"utf8"),source);
  assert.deepEqual(text.split("\r\n").slice(0,3),source.split("\r\n").slice(0,3));
  assert.equal(text.replace(/[ً-ْٰ]/gu,""),source.replace(/[ً-ْٰ]/gu,""));
  assert.match(text.split("\r\n")[4],/[ً-ْ]/u);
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
  assert.throws(()=>unpack(corrupt));
  console.log("Real-font mixed export, round trip and file protection passed");
} finally {
  rmSync(dir,{recursive:true,force:true});
}
