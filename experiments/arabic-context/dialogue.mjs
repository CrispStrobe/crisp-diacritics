import { readFileSync } from "node:fs";
import { sample } from "./paired.mjs";

export function quotationPins(dialogue) {
  const read=file=>JSON.parse(readFileSync(new URL(file,import.meta.url)));
  if (!dialogue) return read("tafsir-inputs.json");
  const hadith=Object.entries(read("extended-inputs.json")).filter(([,p])=>p.group==="hadith");
  return {...read("dialogue-inputs.json"),...Object.fromEntries(hadith)};
}

export function dialogueSample(lines,pin) {
  const blocked=[];
  if (pin.group==="hadith") {
    for(let i=0;i<2;i++){
      const previous=sample(lines,pin.limit);
      blocked.push(...previous);
      const seen=new Set(previous);
      lines=lines.filter(line=>!seen.has(line));
    }
  }
  const eligible=lines.filter(s=>/[«»“”"]/u.test(s));
  return {blocked,selected:eligible};
}
