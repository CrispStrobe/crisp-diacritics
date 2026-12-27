import { readerRows } from "./reader_rows.mjs";

// These are surface cues only. Never infer that all unmarked text is prose.
export function proseRows(line) {
  const ranges = [];
  let indexed = false;
  const groups = readerRows(line,(word,bare,start)=>{
    if (!indexed) {
      for (const match of bare.matchAll(/\{[^{}]*\}|«[^«»]*»|﴿[^﴿﴾]*﴾|“[^“”]*”|"[^"]*"/gu))
        ranges.push([match.index,match.index+match[0].length]);
      indexed = true;
    }
    word.quoted = ranges.some(([a,b])=>start>a && start<b);
    word.final = /^[\s»﴾”"}]*(?:[.!?؟۔]|$)/u.test(bare.slice(start+word.w.length));
  });
  const links = new Set(["بن","ابن","بنت"]);
  for (const row of groups) row.forEach((word,i)=>{
    word.name = links.has(row[i-1]?.w) || links.has(row[i+1]?.w);
  });
  return groups;
}
