// Only edits at supplied positions are eligible to provide evidence.
// Require support in distinct development works so repeated formulas
// within one work cannot independently qualify a substitution.
const key = (word, pair) => word+" "+pair;

export function calibrate(works) {
  const support = new Map(), veto = new Set();
  for (const changes of Object.values(works)) {
    const seen = new Set();
    for (const {word,pair,words,positions} of changes) {
      const k = key(word,pair);
      if (words < 0 || positions < 0) veto.add(k);
      if (positions > 0) seen.add(k);
    }
    for (const k of seen) support.set(k,(support.get(k) ?? 0)+1);
  }
  return [...support].filter(([k,n])=>n>=2 && !veto.has(k)).map(([k])=>k).sort();
}

export function gatedEnding(prior, trial, rules) {
  const accepted = new Set(rules);
  return (row,i,base) => {
    const vote = trial(row,i,base);
    const j = vote.m.length-1;
    return accepted.has(key(row[i].w,vote.m[j]+"→"+vote.alt[j]))
      ? vote : prior(row,i,base);
  };
}

export function breakdown(changes, field, minimum=1) {
  const groups = new Map();
  for (const change of changes) {
    const label = change[field];
    if (!groups.has(label)) groups.set(label,{label,count:0,words:0,positions:0});
    const group = groups.get(label);
    group.count++;
    group.words += change.words;
    group.positions += change.positions;
  }
  return [...groups.values()].filter(g=>g.count>=minimum)
    .sort((a,b)=>a.words-b.words || a.positions-b.positions || b.count-a.count);
}

// Post-hoc diagnostic. Restrict only the experimental changes relative
// to the retained CLI, including when the base model itself changed a mark.
export const blockedPair = "ِ→ْ";
export function protectKasra(prior, trial) {
  return (row,i,base) => {
    const vote = trial(row,i,base);
    const j = vote.m.length-1;
    return vote.m[j]+"→"+vote.alt[j] === blockedPair ? prior(row,i,base) : vote;
  };
}

// A single final edit affects at most one supplied position. Reverting it
// also reverts the entire word. Empty final labels contribute zero to both
// deltas because neither alternative matches an empty ending.
export function protectedDelta({paired,pairs}) {
  const net = {words:paired.wins-paired.losses,positions:paired.added-paired.lost};
  for (const k of ["words","positions"]) {
    if (pairs.reduce((sum,p)=>sum+p[k],0)!==net[k]) throw Error("Incomplete vowel breakdown");
    net[k] -= pairs.find(p=>p.label===blockedPair)?.[k] ?? 0;
  }
  return net;
}

// Frozen before testing the additional editions. Use only visible base
// letters. This prefix is a heuristic, not a morphological analysis.
export function protectBeforeArticle(prior, trial) {
  const protectedModel = protectKasra(prior,trial);
  return (row,i,base) => row[i+1]?.w.startsWith("ال")
    ? protectedModel(row,i,base) : trial(row,i,base);
}
