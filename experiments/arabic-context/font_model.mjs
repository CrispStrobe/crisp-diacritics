import { existsSync, readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { sha } from "./model_io.mjs";

const venv = fileURLToPath(new URL(
  process.platform === "win32" ? "../../.venv/Scripts/python.exe" : "../../.venv/bin/python",
  import.meta.url,
));
const python = process.env.PYTHON || (existsSync(venv) ? venv : process.platform === "win32" ? "python" : "python3");

function predictions(font,corpus,expected){
  if(sha(readFileSync(font))!==expected)throw Error("Font SHA-256 mismatch");
  const script=fileURLToPath(new URL("shape_model.py",import.meta.url));
  const child=spawnSync(python,[script,font],{
    input:JSON.stringify(corpus.map(row=>row.map(x=>x.w))),
    encoding:"utf8",maxBuffer:128*1024*1024
  });
  if(child.error)throw child.error;
  if(child.status!==0)throw Error(child.stderr);
  return JSON.parse(child.stdout);
}
const a="2968c37f4a56bc026bb657ad56750a98936c0f1ba5459d771e76f4742aaf9a37";
const b="b0235c5b60907f04afdc2a130c74d477d67f47c68f67e83a4ed8939ed16ca561";

const upstream=fileURLToPath(new URL("../../third_party/tashkeel-kitab/TashkeelKitab.ttf",import.meta.url));
const prose=fileURLToPath(new URL("../../dist/CrispTashkeelProse.ttf",import.meta.url));
export const kitabPredictions=rows=>predictions(upstream,rows,a);
export const prosePredictions=rows=>predictions(prose,rows,b);
