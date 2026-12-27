import { readerGroups } from "./restore_model.mjs";
import { parse } from "./prepare_model.mjs";

// Locate gold marks by offsets in a stripped copy. Keep punctuation, joined
// scripts and unsupported letters in place for the real reader tokenizer.
export function readerRows(line, annotate) {
  const original = line.replaceAll("ٱ","ا");
  const bare = original.replace(/[ً-ْٰ]/gu,"");
  const offsets = [];
  for (let i=0;i<original.length;i++) {
    if (!/[ً-ْٰ]/u.test(original[i])) offsets.push(i);
  }
  offsets.push(original.length);
  return readerGroups(bare).map(group=>group.map(({start,w})=>{
    const token = original.slice(offsets[start],offsets[start+w.length]);
    const [word] = parse(token);
    if (word?.w!==w) throw Error("Reader alignment");
    if (annotate) annotate(word,bare,start);
    return word;
  }));
}
