// Orthographic hint only. The rawī can precede a vocative or pronominal ending.
export function rhyme(endings) {
  if (endings.length < 3) return null;
  const counts = new Map();
  for (const ending of endings) {
    const letters = ending.replace(/[أإؤئ]/g, "ء").replace(/[اوىي]+$/u, "");
    if (!letters) continue;
    const c = letters.at(-1);
    counts.set(c, (counts.get(c) || 0) + 1);
  }
  for (const [letter, count] of counts) {
    if (count >= 0.8 * endings.length) return { letter, count, total: endings.length };
  }
  return null;
}
