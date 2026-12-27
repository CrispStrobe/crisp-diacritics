// Reposition an existing fatḥatan on a plain final alif or its preceding
// consonant. Never resolve a competing vowel or move a shadda.
export function positionFathatan(word,marks,onAlif) {
  const j=word.length-1;
  if (j<1 || word[j]!=="ا" || marks.length!==word.length) return marks;
  const from=onAlif?j-1:j, to=onAlif?j:j-1;
  const consonant=marks[j-1];
  if (!["","ّ","ً","ًّ"].includes(consonant) || !["","ً"].includes(marks[j]) ||
      !marks[from].endsWith("ً") || marks[to].includes("ً")) return marks;
  const result=marks.slice();
  result[from]=marks[from].slice(0,-1);
  result[to]+="ً";
  return result;
}

// For the separate placement-tolerant metric only. Require both reference
// positions, and accept a move only if the resulting pair matches exactly.
export function alignFathatan(word,marks,gold) {
  if (word.length<2 || gold.length!==word.length) return marks;
  const moved=positionFathatan(word,marks,gold.at(-1)==="ً");
  return moved.at(-1)===gold.at(-1) && moved.at(-2)===gold.at(-2) ? moved : marks;
}
