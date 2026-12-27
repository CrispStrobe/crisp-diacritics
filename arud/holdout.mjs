/** Evaluate remaining Shawared poems after freezing the inspector. No source text is exported. */
import { readFileSync, readdirSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { join } from "node:path";
import { rhyme } from "../web/rhyme.js";

const [, , binary, repo] = process.argv;
const revision = "2cd5c301df55b454d77713cd0a56a3fe32820b39";
const git = (...args) => execFileSync("git", ["-C", repo, ...args], {encoding:"utf8"}).trim();
if (git("rev-parse","HEAD") !== revision || git("status","--porcelain","--","content/poems"))
  throw Error("expected a clean pinned Shawared checkout");
const dir = join(repo, "content/poems");
const pins = JSON.parse(readFileSync(new URL("../dist/benchmark_arabic.json", import.meta.url)));
const prior = new Set(Object.values(pins).filter(p => p.counts.lines).map(p => p.url.split("/").at(-2)));
const slugs = readdirSync(dir).filter(s => !s.startsWith(".")).sort();
if (slugs.length !== 560 || prior.size !== 20) throw Error("unexpected sample size");
const stats = {revision, excluded_poems:prior.size, poems:0, incomplete:0, repeated:0,
  lines:0, correct:0, wrong:0, unpointed:0, review_includes_target:0,
  crossed:0, crossed_accepted:0, rawiy_labels:0, rawiy_suggestions:0, rawiy_correct:0, metres:{}};
const seen = new Set(), rows = [], poems = [];
const read = slug => JSON.parse(readFileSync(join(dir,slug,"poem.json")));
const halves = line => [line.sadr, line.ajuz].map(t => (t ?? "").trim().replace(/\s+/gu," "));
const key = parts => parts.join("").replace(/[^ء-غف-ي]/gu,"");
for (const slug of prior) for (const line of read(slug).abyat) seen.add(key(halves(line)));
for (const slug of slugs) {
  if (prior.has(slug)) continue;
  const poem = read(slug);
  const item = {label:poem.rawiy, endings:[]};
  poems.push(item);
  stats.poems++;
  for (const line of poem.abyat) {
    const parts = halves(line);
    if (!parts.every(Boolean)) { stats.incomplete++; continue; }
    if (seen.has(key(parts))) { stats.repeated++; continue; }
    seen.add(key(parts));
    rows.push({parts, meter:poem.meter, item});
  }
}
function scan(pairs) {
  const input = pairs.map(([a,b]) => a+" # "+b+"\n").join("");
  const out = execFileSync(binary, [], {input, encoding:"utf8", maxBuffer:64*1024*1024});
  const result = out.trim().split("\n").map(v => JSON.parse(v));
  if (result.length !== pairs.length) throw Error("unaligned results");
  return result;
}
const meter = r => r.form.replace(/_(tam|majzu|mash)$/,"");
const exact = [];
scan(rows.map(r => r.parts)).forEach((r,i) => {
  const row = rows[i], gold = row.meter;
  const m = stats.metres[gold] ??= {lines:0,correct:0};
  m.lines++; stats.lines++;
  if (r.ending) row.item.endings.push(r.ending);
  if (r.status === "needs_vowels") stats.unpointed++;
  else if (r.matches?.length) {
    if (meter(r.matches[0]) === gold) {m.correct++; stats.correct++; exact.push(row);}
    else stats.wrong++;
  } else if (r.review?.some(v => meter(v) === gold)) stats.review_includes_target++;
});
for (const item of poems) {
  if (!item.label) continue;
  stats.rawiy_labels++;
  const result = rhyme(item.endings.slice(0,100));
  if (!result) continue;
  stats.rawiy_suggestions++;
  if (result.letter === item.label) stats.rawiy_correct++;
}
// These pairings are synthetic stresses. The halves can coincidentally fit a shared form.
const crossed = exact.map(({parts, meter}, i) => {
  let j = (i + 1) % exact.length;
  while (j !== i && exact[j].meter === meter) j = (j+1) % exact.length;
  if (j === i) throw Error("need multiple metres");
  return [parts[0], exact[j].parts[1]];
});
stats.crossed = crossed.length;
stats.crossed_accepted = scan(crossed).filter(r => r.status === "exact").length;
console.log(JSON.stringify(stats, null, 2));
