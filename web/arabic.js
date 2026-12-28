import { rhyme } from "./rhyme.js";
import { exportUnicode } from "./export.js";
import { inspectText, stats, stripMarks } from "./unicode.js";

const el = id => document.getElementById(id);
const examples = {
  prose: "إنما الأعمال بالنيات وإنما لكل امرئ ما نوى",
  verse: "قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ # بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ",
};
const drafts = { ...examples };
const before = { prose: undefined, verse: undefined };
let mode = "prose";
let revision = 0;
// Only keep the last copy per font and feature setting, in this tab.
const copies = new Map();
const copyKey = () => el("font").value + (el("reduced").checked ? "-short" : "-full");
const plural = (n, key) => n.toLocaleString("en-US") + " " + key + (n === 1 ? "" : "s");

function applyLink(hash) {
  const [section, ...rest] = hash.replace(/^#/, "").split("?");
  if (section !== "prose" && section !== "verse") return false;
  mode = section;
  if (rest.length) {
    const q = new URLSearchParams(rest.join("?"));
    const font = q.get("font");
    if (mode === "prose" && (font === "prose" || font === "arabic")) el("font").value = font;
    if (mode === "verse" && (font === "arud" || font === "poetry")) el("verseFont").value = font;
    if (mode === "prose" && q.has("reduced")) el("reduced").checked = q.get("reduced") === "1";
    const size = Number(q.get("sz"));
    if (Number.isInteger(size) && size >= 22 && size <= 56) el("size").value = String(size);
    if (q.has("text")) drafts[mode] = q.get("text").replace(/\r\n?/g, "\n");
  }
  return true;
}

function buildLink() {
  const verse = mode === "verse";
  const params = new URLSearchParams({
    font: verse ? el("verseFont").value : el("font").value,
    ...(verse ? {} : { reduced: el("reduced").checked ? "1" : "0" }),
    sz: el("size").value,
    text: drafts[mode],
  });
  return "#" + mode + "?" + params;
}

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

let vowelWorker, predicting = false;
function render() {
  revision++;
  const verse = mode === "verse";
  const source = el("draft").value;
  drafts[mode] = source;
  el("prosody").hidden = true;
  if (predicting) {
    vowelWorker.terminate();
    vowelWorker = undefined;
    predicting = false;
  }
  el("comparison").hidden = true;
  el("suggestion").value = "";
  el("neural").hidden = verse;
  el("neural").disabled = !source.trim();
  el("analyseVerse").hidden = !verse;
  el("analyseVerse").disabled = !source.trim();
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
  const { marks } = stats(source, "arabic");
  el("counts").textContent = plural(count, "word") + " · " + plural(marks, "typed mark");
  el("strip-marks").disabled = !marks;
  el("undo-draft").hidden = before[mode] === undefined;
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

function replaceDraft(next) {
  const current = el("draft").value;
  if (current === next) return;
  before[mode] = current;
  el("draft").value = next;
  render();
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
el("clear").onclick = () => { replaceDraft(""); el("draft").focus(); };
el("strip-marks").onclick = () => replaceDraft(stripMarks(el("draft").value, "arabic"));
el("undo-draft").onclick = () => {
  if (before[mode] === undefined) return;
  el("draft").value = before[mode];
  before[mode] = undefined;
  render();
};
el("verseFont").onchange = render;
el("size").oninput = () => {
  el("reading").style.fontSize = el("size").value + "px";
  el("px").value = el("size").value + " px";
};
el("sample").onclick = () => replaceDraft(examples[mode]);
el("font").onchange = el("reduced").onchange = render;
el("draft").oninput = () => { before[mode] = undefined; render(); };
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
    // Match the preview's spacing cleanup so cross-word GSUB rules fire across
    // repeated spaces, tabs, NBSP and RLM while preserveSource keeps the original separators.
    const normalized = source.replace(/[ \t\u00a0\u200f]+/g, " ");
    const converted = await exportUnicode(el("font").value, normalized, el("reduced").checked ? ["ss01"] : []);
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
el("copy-marked").onclick = async () => {
  const value = el("marked").value;
  try {
    await navigator.clipboard.writeText(value);
    el("status").textContent = "Editable Unicode copied.";
  } catch {
    el("marked").select();
    el("status").textContent = "Clipboard unavailable. Copy the selected text manually.";
  }
};
el("save-marked").onclick = () => {
  const url = URL.createObjectURL(new Blob([el("marked").value], { type: "text/plain;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = (el("font").value === "prose" ? "CrispTashkeelProse" : "TashkeelKitab") + ".txt";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
};
el("scan").onclick = () => {
  if (drafts.verse !== examples.verse && !confirm("Replace your current verse draft?")) return;
  drafts.verse = el("marked").value;
  el("verse").click();
  el("draft").focus();
};

const modal = el("modal");
const dialogText = el("dialog-text");
function paintInspection() {
  const { characters, marks } = stats(dialogText.value, "arabic");
  el("summary").textContent = plural(characters, "code point") + " · " + plural(marks, "typed mark")
    + (characters > 80 ? " · First 80 shown" : "");
  const codes = el("codes");
  codes.replaceChildren();
  for (const { char, isMark, code, name } of inspectText(dialogText.value, "arabic")) {
    const item = document.createElement("span");
    if (isMark) item.className = "marked";
    const display = ({ " ": "SP", "\n": "LF", "\t": "TAB" })[char] || (/\p{M}/u.test(char) ? "◌" + char : char);
    const glyph = document.createElement("bdi");
    glyph.textContent = display;
    item.append(glyph, code + (name ? " · " + name : ""));
    codes.append(item);
  }
}
dialogText.oninput = () => { if (!el("inspection").hidden) paintInspection(); };
el("dismiss").onclick = () => modal.close();
modal.onclose = () => {
  dialogText.value = "";
  el("codes").replaceChildren();
};
el("copy-dialog").onclick = async () => {
  try {
    await navigator.clipboard.writeText(dialogText.value);
    el("hint").textContent = "Copied.";
  } catch {
    dialogText.select();
    el("hint").textContent = "Clipboard unavailable. Copy the selection manually.";
  }
};
el("inspect").onclick = () => {
  el("dialog-title").textContent = "Unicode inspector";
  el("hint").textContent = "Your original Arabic text appears below. Paste another sample here to inspect it without changing your draft.";
  dialogText.readOnly = false;
  dialogText.dir = "rtl";
  dialogText.lang = "ar";
  dialogText.classList.remove("url");
  dialogText.value = drafts[mode];
  el("inspection").hidden = false;
  el("copy-dialog").textContent = "Copy text";
  paintInspection();
  if (!modal.open) modal.showModal();
};
el("share-arabic").onclick = async () => {
  const url = new URL(location.href);
  url.hash = buildLink();
  if (url.href.length > 32_000) {
    el("status").textContent = "Too long for a link. Share a shorter passage or save as text.";
    return;
  }
  history.replaceState(null, "", url);
  try {
    await navigator.clipboard.writeText(url.href);
    el("status").textContent = "Link copied with text and settings.";
  } catch {
    el("dialog-title").textContent = "Share link";
    el("hint").textContent = "Copy the selected link. Anyone with this link can read the included text.";
    dialogText.readOnly = true;
    dialogText.dir = "ltr";
    dialogText.lang = "en";
    dialogText.classList.add("url");
    dialogText.value = url.href;
    el("inspection").hidden = true;
    el("copy-dialog").textContent = "Copy link";
    if (!modal.open) modal.showModal();
    dialogText.select();
  }
};

window.addEventListener("hashchange", () => {
  if (applyLink(location.hash)) {
    el("size").oninput();
    select(mode);
  }
});
applyLink(location.hash);
el("size").oninput();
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

// The C++ inspector works on the source, independently of the preview font.
let scanner;
function add(parent, tag, content) {
  const part = document.createElement(tag);
  part.textContent = content;
  parent.append(part);
  return part;
}
function inspectLine(parent, scan, line, index) {
  const parts = line.trim().split(/[ \t]+#[ \t]+| {3,}|\t+/);
  const title = "Line " + index + " · ";
  if (line.length > 1024 || line.includes("\0")) {
    add(parent, "h4", title + "Use a shorter, plain text line.");
    return;
  }
  if (parts.length !== 2 || parts.some(s => !s.trim() || s.includes("#"))) {
    add(parent, "h4", title + "Separate the two halves with a spaced #.");
    return;
  }
  const r = JSON.parse(scan.ccall("arud_scan", "string", ["string", "string"], parts));
  const names = {
    exact: "Exact match", first: "Check first half", second: "Check second half",
    both: "Check both halves", incompatible: "Incompatible forms",
    needs_vowels: "Please supply vowels in both halves.",
  };
  const heading = add(parent, "h4", title + names[r.status]);
  if (!r.matches) return;
  for (const match of r.matches) {
    add(heading, "bdi", " · " + match.name).lang = "ar";
    add(parent, "code", match.first + "  #  " + match.second).dir = "ltr";
  }
  if (!r.matches.length) add(parent, "code", r.first + "  #  " + r.second).dir = "ltr";
  if (r.review.length) {
    const details = add(parent, "details", "");
    add(details, "summary", "Review possible readings");
    for (const option of r.review) {
      const row = add(details, "p", "Half " + option.half + ", rhythm position " + option.position + " · ");
      add(row, "bdi", option.name).lang = "ar";
      add(row, "code", option.pattern).dir = "ltr";
    }
  }
  if (r.ending) add(parent, "p", "Final letters · " + r.ending);
  return r.ending;
}
el("analyseVerse").onclick = async () => {
  const current = revision;
  el("analyseVerse").disabled = true;
  el("status").textContent = "Scanning on this device…";
  try {
    scanner ??= import("./scan.mjs").then(module => module.default());
    const scan = await scanner;
    if (current !== revision) return;
    const lines = drafts.verse.split(/\r?\n/);
    const list = el("verses");
    list.replaceChildren();
    const endings = lines.slice(0, 100).map((line, i) =>
      line.trim() && inspectLine(list, scan, line, i+1)).filter(Boolean);
    const candidate = rhyme(endings);
    if (candidate) {
      const row = document.createElement("p");
      row.textContent = "Possible rhyme consonant (rawī) · ";
      add(row, "bdi", candidate.letter).lang = "ar";
      row.append(" · " + candidate.count + " of " + candidate.total +
        " scanned endings. Check the pronunciation and suffixes.");
      list.prepend(row);
    }
    el("prosody").hidden = false;
    el("status").textContent = lines.length > 100 ? "Showing the first 100 lines." : "Scansion ready.";
  } catch {
    scanner = undefined;
    if (current === revision) el("status").textContent = "Unable to load the inspector. The font preview still works.";
  } finally {
    if (current === revision) el("analyseVerse").disabled = false;
  }
};

// A comparison never writes to the original draft or to the editable font export.
el("neural").onclick = () => {
  const source = drafts.prose;
  if (source.includes("\0") || source.length > 2048) {
    el("status").textContent = "Choose plain text up to 2,048 characters for the neural model.";
    return;
  }
  const current = revision;
  const finish = output => {
    predicting = false;
    el("neural").disabled = false;
    try {
      if (!output) throw Error();
      const text = preserveSource(source, output);
      el("suggestion").value = text;
      el("comparison").hidden = false;
      if (current === revision) el("status").textContent = "Neural comparison ready.";
    } catch {
      vowelWorker?.terminate();
      vowelWorker = undefined;
      el("status").textContent = "Neural comparison unavailable. You can still use the font.";
    }
  };
  try {
    vowelWorker ??= new Worker("./vowel-worker.js", {type:"module"});
    const worker = vowelWorker;
    worker.onmessage = e => { if (worker === vowelWorker) finish(e.data); };
    worker.onerror = () => { if (worker === vowelWorker) finish(null); };
    el("status").textContent = "Loading the model and reading locally…";
    el("neural").disabled = predicting = true;
    worker.postMessage(source);
  } catch { finish(null); }
};
