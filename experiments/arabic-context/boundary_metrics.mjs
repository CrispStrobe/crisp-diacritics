import { alignFathatan } from "./fathatan.mjs";
import { parse } from "./prepare_model.mjs";
import { readerGroups } from "./restore_model.mjs";

// A text boundary is evidence about layout, not an acoustic pause.
export function boundaryClasses(sentence) {
  const tokens=readerGroups(sentence).flat();
  const parsed=parse(sentence);
  if (tokens.length!==parsed.length || tokens.some(({w},i)=>w!==parsed[i].w))
    throw Error("Unsupported speech token");
  return tokens.map(({w,start},i)=>{
    const next=tokens[i+1];
    const gap=sentence.slice(start+w.length,next?.start);
    if (!next) return "promptEnd";
    if (/^[ \t\u00a0]+$/u.test(gap)) return "connected";
    if (/[.!?؟۔:،؛,;]/u.test(gap)) return "punctuation";
    return "other";
  });
}

export function recordEndings(totals,sentence,gold,outputs) {
  const kinds=boundaryClasses(sentence);
  const modes=Object.keys(outputs);
  const words=Object.fromEntries(modes.map(mode=>[mode,parse(outputs[mode])]));
  if (kinds.length!==gold.length || modes.some(mode=>words[mode].length!==gold.length))
    throw Error("Speech token count");
  for (const [i,{m,w}] of gold.entries()) {
    if (modes.some(mode=>words[mode][i].w!==w)) throw Error("Speech word mismatch");
    const bin=totals[kinds[i]]??={words:0,blank:0,disputed:0,labeled:0,modes:{}};
    const mark=m.at(-1);
    bin.words++;
    if (mark===null) bin.disputed++;
    else if (!mark) bin.blank++;
    else bin.labeled++;
    for (const mode of modes) {
      const predicted=words[mode][i].m;
      const got=predicted.at(-1);
      const score=bin.modes[mode]??={hits:0,placement:0,missing:0,atBlank:0,errors:{}};
      if (mark===null) continue;
      if (!mark) {score.atBlank+=Boolean(got);continue;}
      if ([...mark].every(c=>got.includes(c))) score.hits++;
      else {
        score.missing+=!got;
        score.placement+=alignFathatan(w,predicted,m)!==predicted;
        const key=mark+"→"+(got||"∅");
        score.errors[key]=(score.errors[key]??0)+1;
      }
    }
  }
}
