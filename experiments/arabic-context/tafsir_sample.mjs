import { rows } from "./prepare_model.mjs";
import { sample } from "./paired.mjs";

// The pinned Tafsir Center exports have one record per physical line.
// Check the shape before sampling so a multiline edition cannot silently
// shift the row selection. Decode CSV quoting only on the chosen lines.
export function tafsirSample(raw,pin,reserveLimit) {
  const lines=raw.split(/\r?\n/u);
  if (lines.at(-1)==="") lines.pop();
  if (lines.length!==pin.rows || lines.some(s=>!/^"[^"]+","/u.test(s) || !s.endsWith('"')))
    throw Error("Unexpected tafsir record layout");
  let selected=sample(lines,pin.limit);
  if (reserveLimit!==undefined) {
    const prior=new Set(selected);
    selected=sample(lines.filter(line=>!prior.has(line)),reserveLimit);
    if (!selected.length) return [];
  }
  const decoded=rows(selected.join("\n")+"\n",pin);
  if (decoded.length!==selected.length) throw Error("Unexpected sample length");
  return decoded;
}
