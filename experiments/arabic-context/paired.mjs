import { correction } from "./context_model.mjs";

// Count the tradeoff on exactly the same marked words. Whole words use
// dagger-alif normalization. Supplied positions use the original marks.
export function paired(rows, baseline, prior, trial, changes) {
  const result = {
    marked: 0, positions: 0, changed: 0, changesOnEmpty: 0,
    before: 0, after: 0, wins: 0, losses: 0,
    recoveredBefore: 0, recoveredAfter: 0, added: 0, lost: 0,
    addedMarks: 0, removedMarks: 0,
  };
  const clean = text => text.replaceAll("ٰ", "");
  let index = 0;
  for (const row of rows) {
    for (let i=0; i<row.length; i++) {
      const {marked,m} = row[i];
      const base = baseline[index++];
      if (base?.split(":").length !== m.length) throw Error("Word alignment");
      if (!marked) continue;
      const a = correction(prior,row,i,base);
      const b = correction(trial,row,i,base);
      const old = a.split(":"), next = b.split(":");
      const gold = clean(m.join(":"));
      const was = clean(a) === gold, now = clean(b) === gold;
      result.marked++;
      result.before += was;
      result.after += now;
      result.wins += !was && now;
      result.losses += was && !now;
      result.changed += a !== b;
      for (let j=0; j<m.length; j++) {
        if (old[j] !== next[j]) {
          if (j !== m.length-1) throw Error("Internal vowel drift");
          result.changesOnEmpty += !m[j];
          result.addedMarks += Math.max(0,next[j].length-old[j].length);
          result.removedMarks += Math.max(0,old[j].length-next[j].length);
        }
        if (!m[j]) continue;
        const recovered = v => [...m[j]].every(c=>v.includes(c));
        const first = recovered(old[j]), second = recovered(next[j]);
        result.positions++;
        result.recoveredBefore += first;
        result.recoveredAfter += second;
        if (changes && old[j] !== next[j]) {
          changes.push({
            pair: old[j]+"→"+next[j], word: row[i].w,
            phrase: [row[i-1]?.w ?? "^", row[i].w, row[i+1]?.w ?? "$"].join(" "),
            words: Number(now)-Number(was), positions: Number(second)-Number(first),
          });
        }
        result.added += !first && second;
        result.lost += first && !second;
      }
    }
  }
  if (index!==baseline.length) throw Error("Prediction count");
  return result;
}

export function sample(lines, limit) {
  if (limit === undefined) return lines;
  if (!Number.isSafeInteger(limit) || limit<=0) throw Error("Invalid sample limit");
  if (lines.length<=limit) return lines;
  return Array.from({length:limit},(_,i)=>lines[Math.floor((i+0.5)*lines.length/limit)]);
}
