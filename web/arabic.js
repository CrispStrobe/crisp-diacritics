import { exportUnicode } from "./export.js";

const el = id => document.getElementById(id);
const examples = {
  prose: "إنما الأعمال بالنيات وإنما لكل امرئ ما نوى",
  verse: "قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ # بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ",
};
const drafts = { ...examples };
let mode = location.hash === "#verse" ? "verse" : "prose";
let revision = 0;
// Only keep the last copy per font and feature setting, in this tab.
const copies = new Map();
const copyKey = () => el("font").value + (el("reduced").checked ? "-short" : "-full");

// Keep every original separator and every word with an editorial mark.
// Reject a misaligned response instead of inserting vowels into the wrong word.
function preserveSource(source, converted) {
  const tokens = /[\p{L}\p{N}\p{M}\p{Pc}\u200c\u200d]+/gu;
  const output = converted.match(tokens) || [];
  const bare = /^[ابتثجحخدذرزسشصضطظعغفقكلمنهوىيءآأؤإئة]+$/u;
  let index = 0;
  const copy = source.replace(tokens, word => {
    const next = output[index++];
    if (next === undefined) throw Error("Unicode word alignment failed.");
    if (!bare.test(word)) return word;
    if (next.replace(/[\u064b-\u0652\u0670]/gu, "") !== word) {
      throw Error("Unicode export changed a source letter.");
    }
    return next;
  });
  if (index !== output.length) throw Error("Unicode word alignment failed.");
  return copy;
}

function render() {
  revision++;
  const verse = mode === "verse";
  const source = el("draft").value;
  drafts[mode] = source;
  const preview = el("reading");
  const trial = !verse && el("font").value === "prose";
  el("fontChoice").hidden = verse;
  const reference = verse && el("verseFont").value === "poetry";
  el("verseChoice").hidden = !verse;
  const file = verse ? "CrispArud" : "CrispTashkeelProse";
  el("family").textContent = verse ? "Crisp Arud" : "Crisp Tashkeel Prose";
  el("specimen").textContent = verse ? "العروض" : "الكتاب";
  el("version").textContent = verse ? "Crisp Arud 1.001" : "Crisp Tashkeel Prose 0.200";
  el("trial").textContent = verse ? "Scansion for vowelled classical verse." :
    "Experimental classical prose rules. Review ambiguous forms against your edition.";
  for (const [id, ext] of [["woff", "woff2"], ["ttf", "ttf"]]) {
    el(id).href = "./" + file + "." + ext;
  }
  const count = source.trim() ? source.trim().split(/\s+/u).filter(word => word !== "#").length : 0;
  el("counts").textContent = count + (count === 1 ? " word" : " words");
  preview.classList.toggle("reference", reference);
  el("heading").textContent = verse ? (reference ? "Poetry Kitab · reference" : "Crisp Arud") : trial ? "Crisp Tashkeel Prose" : "Tashkeel Kitab · reference";
  preview.classList.toggle("prose", trial);
  preview.classList.toggle("verse", verse);
  preview.classList.toggle("reduced", !verse && el("reduced").checked);
  preview.textContent = verse ? source.replace(/[ \t]+#[ \t]+|\t+/g, "   ") :
    source.replace(/\u200f/g, "").replace(/[ \t\u00a0]+/g, " ").trim();
  const copy = !verse && copies.get(copyKey());
  const restored = Boolean(copy && copy.source === source);
  el("result").hidden = !restored;
  el("marked").value = restored ? copy.text : "";
  el("convert").disabled = !preview.textContent.trim();
  el("status").textContent = verse ?
    (/[\u064b-\u0652]/.test(source) ? "The badge names the metre. A wave marks a possible break." :
      "Supply vowels first. Bare verse cannot be scanned reliably.") :
    (source !== preview.textContent ? "Spacing is normalized in the preview. Export keeps your original spacing." : "Preview only · Your source text stays unchanged.");
}

function select(next) {
  mode = next;
  const verse = mode === "verse";
  for (const id of ["prose", "verse"]) el(id).setAttribute("aria-pressed", String(mode === id));
  el("guide").textContent = verse ?
    "Enter vowelled classical verse, one line per bayt. Separate the halves with a spaced # or three spaces." :
    "Paste unvowelled Arabic. Review the suggested vowels below or prepare an editable copy.";
  el("endings").hidden = el("convert").hidden = verse;
  el("draft").value = drafts[mode];
  render();
}

for (const id of ["prose", "verse"]) el(id).onclick = () => {
  select(id);
  history.replaceState(null, "", "#" + mode);
};
el("clear").onclick = () => { el("draft").value = ""; render(); el("draft").focus(); };
el("verseFont").onchange = render;
el("size").oninput = () => {
  el("reading").style.fontSize = el("size").value + "px";
  el("px").value = el("size").value + " px";
};
el("size").oninput();
el("sample").onclick = () => { el("draft").value = examples[mode]; render(); };
el("font").onchange = el("reduced").onchange = el("draft").oninput = render;
el("marked").oninput = () => {
  revision++;
  el("convert").disabled = false;
  el("status").textContent = "Edited copy saved in this tab.";
  copies.set(copyKey(), { source: drafts.prose, text: el("marked").value, edited: true });
};
el("convert").onclick = async () => {
  const prior = copies.get(copyKey());
  if (prior?.edited && !el("result").hidden && !confirm("Replace your edited Unicode copy?")) return;
  const request = revision;
  el("convert").disabled = true;
  el("status").textContent = "Preparing Unicode locally…";
  try {
    const source = drafts.prose;
    const converted = await exportUnicode(el("font").value, source, el("reduced").checked ? ["ss01"] : []);
    if (revision !== request) return;
    const text = preserveSource(source, converted);
    copies.set(copyKey(), { source, text });
    el("marked").value = text;
    el("result").hidden = false;
    el("status").textContent = "Editable copy ready · " + el("heading").textContent;
    el("marked").focus();
  } catch (error) {
    if (revision === request) el("status").textContent = error.message;
  } finally {
    if (revision === request) el("convert").disabled = false;
  }
};
el("scan").onclick = () => {
  if (drafts.verse !== examples.verse && !confirm("Replace your current verse draft?")) return;
  drafts.verse = el("marked").value;
  el("verse").click();
  el("draft").focus();
};
select(mode);

const number = n => n.toLocaleString("en-US");
const score = (hits, total) => (100 * hits / total).toFixed(2) + "% · " + number(hits);
function row(id, cells) {
  const tr = el(id).insertRow();
  const headers = tr.closest("table").tHead.rows[0].cells;
  cells.forEach((value, i) => {
    const cell = tr.insertCell();
    cell.dataset.label = headers[i].textContent;
    cell.textContent = value;
  });
}
async function benchmarks() {
  const [prose, verse] = await Promise.all(["prose", "arabic"].map(async name => {
    const response = await fetch("./benchmark_" + name + ".json");
    if (!response.ok) throw Error("Benchmark unavailable");
    return response.json();
  }));
  for (const r of prose.rows) {
    const gain = r.prose - r.kitab;
    row("prose-stats", [r.name, number(r.marked), score(r.kitab, r.marked),
      score(r.prose, r.marked), (gain > 0 ? "+" : "") + number(gain)]);
  }
  const lines = Object.values(verse).map(r => r.counts).filter(r => r.lines);
  const sum = key => lines.reduce((total, r) => total + r[key], 0);
  const total = sum("lines");
  row("verse-stats", ["Spaced #", number(total), score(sum("upstream"), total), score(sum("fork"), total)]);
  // The evaluator records the upstream three-space outcome as a disagreement count.
  const spaces = score(sum("spaces"), total);
  row("verse-stats", ["Three spaces", number(total), sum("changed_spaces") ? "See source data" : spaces, spaces]);
}
benchmarks().catch(() => {
  row("prose-stats", ["Could not load benchmark data. Reload to retry."]);
});
