import { readFileSync, mkdirSync } from "node:fs";
import { download } from "./download.mjs";
import { rows, prepare } from "./prepare_model.mjs";
import { trainModel, retainEnding, selectiveEnding } from "./context_model.mjs";
import { protectBeforeArticle } from "./calibration.mjs";
import { kitabPredictions } from "./font_model.mjs";
import { settings, pack, unpack, sha } from "./model_io.mjs";

const magic = "Crisp Arabic article trial v1";

export async function articleRows(cache) {
  mkdirSync(cache,{recursive:true});
  const manifest = name=>JSON.parse(readFileSync(new URL(name,import.meta.url),"utf8"));
  const data = {};
  for (const [id,pin] of Object.entries(manifest("model-inputs.json"))) {
    if (["train.csv","al-kafi.csv"].includes(id)!==(pin.role==="train") ||
        pin.licence!=="CC-BY-4.0") throw Error("Fit manifest");
    data[id] = rows(await download(cache,id,pin),pin);
  }
  return prepare(data);
}

export async function fitArticle(cache) {
  const {train} = await articleRows(cache);
  const base = kitabPredictions(train);
  const weights = pack(trainModel(train,base,settings));
  const final = pack(trainModel(train,base,{...settings,target:"final"}));
  const body = Buffer.concat([weights,final]);
  const header = Buffer.from(magic+"\n"+weights.length+"\n"+sha(body)+"\n");
  return Buffer.concat([header,body]);
}

export function unpackArticle(blob) {
  const match = /^([^\n]+)\n([1-9][0-9]{0,8})\n([0-9a-f]{64})\n/.exec(blob.subarray(0,128).toString("latin1"));
  if (!match || match[1]!==magic) throw Error("Expected article trial model");
  const body = blob.subarray(match[0].length);
  const split = Number(match[2]);
  if (split>=body.length || sha(body)!==match[3]) throw Error("Damaged article trial model");
  const model = unpack(body.subarray(0,split));
  const prior = retainEnding(model);
  const observed = unpack(body.subarray(split));
  const selective = selectiveEnding(model,observed);
  return {prior,observed,selective,narrow:protectBeforeArticle(prior,selective)};
}
