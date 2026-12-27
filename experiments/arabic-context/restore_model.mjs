// Conservative Unicode export. Preserve the source byte-for-byte outside
// completely bare Arabic words. Adjacent supported words share context only
// over horizontal whitespace. Never normalize the caller's text.
import { positionFathatan } from "./fathatan.mjs";
import { quotationLabels } from "./quotation.mjs";
import { correction, retainEnding } from "./context_model.mjs";

const supported = /^[ابتثجحخدذرزسشصضطظعغفقكلمنهوىيءآأؤإئة]+$/u;
const runs = /[\p{L}\p{M}\p{N}\p{Pc}\u200c\u200d]+/gu;
const safeMarks = /^(?:\u0651?[\u064b-\u0650]?|\u0652|\u0651?\u064e?\u0670)$/u;

export function readerGroups(source) {
  const groups = [];
  let last = 0;
  for (const match of source.matchAll(runs)) {
    const w = match[0], start = match.index;
    if (!supported.test(w)) continue;
    if (!groups.length || !/^[\t \u00a0]+$/u.test(source.slice(last,start))) groups.push([]);
    groups.at(-1).push({w,start});
    last = start + w.length;
  }
  return groups;
}

export function restore(source, predict, model, quotePredict, quotePolicy="all", tanwinOnAlif=false) {
  const groups = readerGroups(source);
  if (!groups.length) return source;
  const {labels,routed} = quotePredict
    ? quotationLabels(source,groups,predict,quotePredict,quotePolicy)
    : {labels:predict(groups)};
  const guarded = retainEnding(model);
  let result = "", cursor = 0, index = 0;
  for (const row of groups) {
    for (let i=0; i<row.length; i++) {
      const {w,start} = row[i];
      const base = labels[index++];
      if (typeof base !== "string" || base.split(":").length !== w.length ||
          base.split(":").some(x=>!safeMarks.test(x))) throw Error("Invalid font prediction");
      const marks = base.split(":");
      const ending = routed?.has(row) ? marks.at(-1) : correction(guarded,row,i,base).split(":").at(-1);
      if (ending) marks[marks.length-1] = ending;
      if (marks.length !== w.length || marks.some(x=>!safeMarks.test(x))) throw Error("Invalid correction");
      const placed=tanwinOnAlif ? positionFathatan(w,marks,true) : marks;
      result += source.slice(cursor,start);
      for (let j=0; j<w.length; j++) result += w[j]+placed[j];
      cursor = start+w.length;
    }
  }
  if (labels.length !== index) throw Error("Unexpected font prediction count");
  return result + source.slice(cursor);
}
