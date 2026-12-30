import { rhyme } from "./rhyme.js";
import { convertLatinArabic, exportUnicode } from "./export.js";
import { compareMarks, inspectText, reviewAdditions, stats, stripMarks } from "./unicode.js";

const el = id => document.getElementById(id);
const examples = {
  prose: "إنما الأعمال بالنيات وإنما لكل امرئ ما نوى",
  verse: "قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ # بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ",
};
const sampleLists = {
  prose: [
    ["Hadith · Intention", examples.prose],
    ["Context · عن أبان بن", "عن أبان بن عثمان عن أبيه"],
    ["Editorial · partial vowels", "عن أَبَانَ بن عثمان قال"],
    ["Check · Vowelled hadith", "إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ وَإِنَّمَا لِكُلِّ امْرِئٍ مَا نَوَى"],
    ["Modern prose", "ذهب الرجل إلى المدرسة في الصباح الباكر"],
    ["Arabizi · Latin to Arabic", "mar7aba keef 7alak, inshallah"],
  ],
  verse: [
    ["Imruʾ al-Qays · Ṭawīl", examples.verse],
    [
      "Muʿallaqa · 3 lines (rawī)",
      "قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ # بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ\n" +
        "فَتُوضِحَ فَالْمِقْرَاةِ لَمْ يَعْفُ رَسْمُهَا # لِمَا نَسَجَتْهَا مِنْ جَنُوبٍ وَشَمْأَلِ\n" +
        "تَرَى بَعَرَ الْآرَامِ فِي عَرَصَاتِهَا # وَقِيعَانِهَا كَأَنَّهُ حَبُّ فُلْفُلِ",
    ],
    ["al-Mutanabbī · Basīṭ", "الْخَيْلُ وَاللَّيْلُ وَالْبَيْدَاءُ تَعْرِفُنِي # وَالسَّيْفُ وَالرُّمْحُ وَالْقِرْطَاسُ وَالْقَلَمُ"],
  ],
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
  el("strip-marks").disabled = el("remove-some").disabled = !marks;
  el("review").disabled = !source.trim();
  el("copy-draft").disabled = !source;
  el("from-latin").disabled = !/[a-z]/i.test(source);
  el("undo-draft").hidden = before[mode] === undefined;
  const matchIdx = sampleLists[mode].findIndex(([, text]) => text === source);
  el("arabic-sample").value = matchIdx >= 0 ? String(matchIdx) : "";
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
  el("endings").hidden = el("convert").hidden = el("check-marks").hidden = el("review").hidden = el("from-latin").hidden = verse;
  const picker = el("arabic-sample");
  picker.replaceChildren(
    new Option("Examples", ""),
    ...sampleLists[mode].map(([title], i) => new Option(title, String(i))),
  );
  picker.options[0].disabled = true;
  el("draft").value = drafts[mode];
  render();
}

for (const id of ["prose", "verse"]) el(id).onclick = () => {
  select(id);
  history.replaceState(null, "", "#" + mode);
};
el("clear").onclick = () => { replaceDraft(""); el("draft").focus(); };
el("strip-marks").onclick = () => replaceDraft(stripMarks(el("draft").value, "arabic"));
el("from-latin").onclick = async () => {
  const source = drafts.prose;
  if (!/[a-z]/i.test(source)) return;
  const request = revision;
  el("from-latin").disabled = true;
  el("status").textContent = "Converting Latin-script Arabic locally…";
  try {
    const converted = await convertLatinArabic(source);
    if (revision !== request) return;
    if (converted === source) {
      el("status").textContent = "No Latin-script Arabic words to convert.";
    } else {
      replaceDraft(converted);
      el("status").textContent = "Converted Latin-script Arabic.";
    }
  } catch (error) {
    if (revision === request) el("status").textContent = error.message;
  } finally {
    if (revision === request) el("from-latin").disabled = !/[a-z]/i.test(el("draft").value);
  }
};
el("arabic-sample").onchange = e => {
  const idx = Number(e.target.value);
  if (Number.isInteger(idx) && sampleLists[mode][idx]) replaceDraft(sampleLists[mode][idx][1]);
};
el("remove-some").onchange = e => {
  const clean = stripMarks(el("draft").value, "arabic", e.target.value);
  e.target.value = "";
  if (el("draft").value === clean) el("status").textContent = "No matching marks in the original.";
  else replaceDraft(clean);
};
async function loadLocalFile(file) {
  if (!file) return;
  try {
    const raw = (await file.text()).replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n");
    if (raw.length > 50_000) {
      el("status").textContent = "Open files up to 50,000 characters.";
      return;
    }
    replaceDraft(raw);
    el("status").textContent = "Loaded " + file.name + ".";
  } catch {
    el("status").textContent = "Could not read that file.";
  }
}
el("open-file").onclick = () => el("file-input").click();
el("file-input").onchange = async e => {
  const [file] = e.target.files ?? [];
  e.target.value = "";
  await loadLocalFile(file);
};
const arabicSurface = document.querySelector(".surface");
el("read-toggle").onclick = () => {
  const reading = arabicSurface.classList.toggle("reading-only");
  el("read-toggle").setAttribute("aria-pressed", String(reading));
  el("keyboard-toggle").hidden = reading;
  if (reading) {
    el("keys").hidden = true;
    el("keyboard-toggle").setAttribute("aria-expanded", "false");
  }
};
el("copy-draft").onclick = async () => {
  const source = drafts[mode];
  try {
    await navigator.clipboard.writeText(source);
    el("status").textContent = "Original copied.";
  } catch {
    openDialog(
      "source",
      "Original text",
      "Clipboard unavailable. Copy the selected text manually.",
      source,
    );
  }
};
arabicSurface.addEventListener("dragover", e => {
  if (!e.dataTransfer?.types?.includes("Files")) return;
  e.preventDefault();
  arabicSurface.classList.add("dropping");
});
arabicSurface.addEventListener("dragleave", e => {
  if (e.target === arabicSurface || !arabicSurface.contains(e.relatedTarget)) arabicSurface.classList.remove("dropping");
});
arabicSurface.addEventListener("drop", async e => {
  const [file] = e.dataTransfer?.files ?? [];
  if (!file) return;
  e.preventDefault();
  arabicSurface.classList.remove("dropping");
  await loadLocalFile(file);
});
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

el("copy-neural").onclick = async () => {
  try {
    await navigator.clipboard.writeText(el("suggestion").value);
    el("status").textContent = "Neural comparison copied.";
  } catch {
    el("suggestion").select();
    el("status").textContent = "Clipboard unavailable. Copy the selected text manually.";
  }
};

// Synchronize vertical scrolling between original draft and live preview panes.
for (const [src, dst] of [[el("draft"), el("reading")], [el("reading"), el("draft")]]) {
  src.addEventListener("scroll", () => {
    const srcMax = src.scrollHeight - src.clientHeight;
    const dstMax = dst.scrollHeight - dst.clientHeight;
    if (srcMax <= 0 || dstMax <= 0) return;
    const target = src.scrollTop * dstMax / srcMax;
    if (Math.abs(dst.scrollTop - target) > 1) dst.scrollTop = target;
  });
}

// On-screen Arabic letter and tashkeel keyboard.
const arabicLetters = "ابتثجحخدذرزسشصضطظعغفقكلمنهوىيءآأؤإئة";
const arabicMarks = "\u064e\u064f\u0650\u0651\u0652\u064b\u064c\u064d\u0670";
function buildKeyboard() {
  const host = el("keys");
  host.replaceChildren();
  const makeRow = () => {
    const row = document.createElement("div");
    row.className = "key-row";
    row.dir = "rtl";
    row.lang = "ar";
    return row;
  };
  const addKey = (insert, display, title, row) => {
    const btn = document.createElement("button");
    btn.textContent = display;
    btn.title = title;
    btn.setAttribute("aria-label", title);
    btn.onmousedown = e => e.preventDefault();
    btn.onclick = () => {
      const target = el("draft");
      const prev = target.value;
      target.setRangeText(insert, target.selectionStart, target.selectionEnd, "end");
      if (target.value !== prev) {
        before[mode] = prev;
        render();
      }
      target.focus({ preventScroll: true });
    };
    row.append(btn);
  };
  const lettersRow = makeRow();
  for (const ch of arabicLetters) addKey(ch, ch, ch, lettersRow);
  const marksRow = makeRow();
  for (const mark of arabicMarks) {
    const [, entry] = inspectText("ب" + mark, "arabic");
    addKey(mark, "◌" + mark, entry?.name || mark, marksRow);
  }
  addKey(" # ", "#", "Hemistich separator", marksRow);
  addKey(" ", "␣", "Space", marksRow);
  host.append(lettersRow, marksRow);
}
buildKeyboard();
el("keyboard-toggle").onclick = () => {
  const open = el("keys").hidden;
  el("keys").hidden = !open;
  el("keyboard-toggle").setAttribute("aria-expanded", String(open));
};

const modal = el("modal");
const dialogText = el("dialog-text");
let modalRequest = 0;

function openDialog(kind, title, hint, value = "") {
  const isInspect = kind === "inspect";
  const isUrl = kind === "url";
  const isCss = kind === "css";
  const isCheck = kind === "check";
  const isReview = kind === "review";
  const isSource = kind === "source";
  const isLoading = kind === "loading";
  el("dialog-title").textContent = title;
  el("hint").textContent = hint;
  dialogText.hidden = isCss || isCheck || isLoading;
  dialogText.readOnly = !isInspect;
  dialogText.dir = isUrl ? "ltr" : "rtl";
  dialogText.lang = isUrl ? "en" : "ar";
  dialogText.classList.toggle("url", isUrl);
  dialogText.value = value;
  el("suggestions").hidden = !isReview;
  el("inspection").hidden = !isInspect;
  el("mark-check").hidden = !isCheck;
  el("snippet").hidden = !isCss;
  el("snippet").textContent = isCss ? value : "";
  el("save-dialog").hidden = !(isReview || isSource);
  el("copy-dialog").hidden = isCheck || isLoading;
  el("copy-dialog").textContent = isCss ? "Copy CSS" : isUrl ? "Copy link" : "Copy text";
  if (isInspect) paintInspection();
  if (!modal.open) modal.showModal();
  if (isUrl) dialogText.select();
}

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
  ++modalRequest;
  dialogText.value = "";
  el("suggestions").replaceChildren();
  el("codes").replaceChildren();
  el("mark-differences").tBodies[0].replaceChildren();
  el("mark-score").textContent = "";
};
el("save-dialog").onclick = () => {
  const url = URL.createObjectURL(new Blob([dialogText.value], { type: "text/plain;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = (el("font").value === "prose" ? "CrispTashkeelProse" : "TashkeelKitab") + ".txt";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
};
el("copy-dialog").onclick = async () => {
  const isCss = !el("snippet").hidden;
  const value = isCss ? el("snippet").textContent : dialogText.value;
  try {
    await navigator.clipboard.writeText(value);
    el("hint").textContent = isCss ? "CSS copied." : "Copied.";
  } catch {
    if (isCss) {
      const range = document.createRange();
      range.selectNodeContents(el("snippet"));
      window.getSelection().removeAllRanges();
      window.getSelection().addRange(range);
    } else {
      dialogText.select();
    }
    el("hint").textContent = "Clipboard unavailable. Copy the selection manually.";
  }
};
el("inspect").onclick = () => openDialog(
  "inspect",
  "Unicode inspector",
  "Your original Arabic text appears below. Paste another sample here to inspect it without changing your draft.",
  drafts[mode],
);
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
    openDialog(
      "url",
      "Share link",
      "Copy the selected link. Anyone with this link can read the included text.",
      url.href,
    );
  }
};

function embedArabicCSS() {
  const verse = mode === "verse";
  const fontKey = verse ? el("verseFont").value : el("font").value;
  const meta = {
    prose: ["Crisp Tashkeel Prose", "CrispTashkeelProse.woff2"],
    arabic: ["Tashkeel Kitab", "TashkeelKitab.woff2"],
    arud: ["Crisp Arud", "CrispArud.woff2"],
    poetry: ["Poetry Kitab", "PoetryKitab.woff2"],
  }[fontKey];
  const reduced = !verse && el("reduced").checked;
  return `@font-face {
  font-family: "${meta[0]}";
  src: url("./${meta[1]}") format("woff2");
  font-display: swap;
}

.arabic-${verse ? "verse" : "prose"} {
  font-family: "${meta[0]}", serif;
  direction: rtl;${reduced ? '\n  font-feature-settings: "ss01" 1;' : ""}${verse ? "\n  white-space: pre;" : ""}
  line-height: 2;
}`;
}
el("css-arabic").onclick = () => openDialog(
  "css",
  "Embed " + el("heading").textContent.replace(" · reference", ""),
  "Place the WOFF2 file next to your stylesheet. This CSS matches the active Arabic font and options.",
  embedArabicCSS(),
);

el("check-marks").onclick = async () => {
  const id = ++modalRequest;
  const source = drafts.prose;
  const table = el("mark-differences");
  table.hidden = true;
  table.tBodies[0].replaceChildren();
  el("mark-score").textContent = "";
  const instructions = "Paste vowelled Arabic prose (or copy an editable result here) to compare against a fresh local prediction.";
  if (stripMarks(source, "arabic", "vowels") === source) return openDialog("check", "Check marks", instructions);
  const bare = stripMarks(source, "arabic");
  openDialog("loading", "Check marks", "Predicting vowels from an unmarked copy on this device…");
  try {
    const normalized = bare.replace(/[ \t\u00a0\u200f]+/g, " ");
    const predicted = await exportUnicode(el("font").value, normalized, el("reduced").checked ? ["ss01"] : []);
    if (id !== modalRequest || !modal.open) return;
    const aligned = preserveSource(bare, predicted);
    const { total, matches, differences } = compareMarks(source, aligned, "arabic", 12);
    if (!total) return openDialog("check", "Check marks", instructions);
    openDialog(
      "check",
      "Check marks",
      "A fresh local prediction uses " + el("heading").textContent + (el("reduced").checked ? " (final vowels hidden)" : "") +
        ". Recitation signs are ignored; your draft stays unchanged.",
    );
    el("mark-score").textContent = "Exact matches · " + matches.toLocaleString("en-US") + " of " +
      plural(total, "marked word") + " (" + (100 * matches / total).toFixed(1) + "%)";
    if (!differences.length) return;
    table.caption.textContent = (differences.length < total - matches ? "First " : "") +
      plural(differences.length, "difference") + " · Word numbers include unmarked words";
    for (const { position, source: srcWord, prediction: predWord } of differences) {
      const tr = table.tBodies[0].insertRow();
      const th = document.createElement("th");
      th.scope = "row";
      th.textContent = String(position);
      tr.append(th);
      for (const word of [srcWord, predWord]) {
        const cell = tr.insertCell();
        cell.dir = "rtl";
        cell.lang = "ar";
        cell.textContent = word;
      }
    }
    table.hidden = false;
  } catch (error) {
    if (id === modalRequest && modal.open) el("hint").textContent = error.message;
  }
};

el("review").onclick = async () => {
  const id = ++modalRequest;
  const source = drafts.prose;
  const title = "Review additions";
  openDialog("loading", title, "Looking for bare Arabic words on this device…");
  try {
    const normalized = source.replace(/[ \t\u00a0\u200f]+/g, " ");
    const predicted = await exportUnicode(el("font").value, normalized, el("reduced").checked ? ["ss01"] : []);
    if (id !== modalRequest || !modal.open) return;
    const aligned = preserveSource(source, predicted);
    const { changes, render: renderSelected } = reviewAdditions(source, aligned, "arabic");
    if (!changes.length) return openDialog("source", title, "No additions to bare Arabic words were found.", source);
    openDialog(
      "review",
      title,
      "Select readings for the copy below (" + el("heading").textContent + (el("reduced").checked ? ", final vowels hidden" : "") +
        "). Your draft and words with typed marks stay intact.",
      source,
    );
    const make = (tag, text, cls) => {
      const node = document.createElement(tag);
      node.textContent = text;
      if (cls) node.className = cls;
      return node;
    };
    const selected = new Set();
    const summary = make("p", "");
    summary.role = "status";
    const list = make("div", "");
    const controls = make("div", "", "buttons");
    const selectAll = make("button", "Select all", "btn");
    const clearAll = make("button", "Clear", "btn");
    const previous = make("button", "Previous", "btn");
    const next = make("button", "Next", "btn");
    const size = 6;
    const paginated = changes.length > size;
    previous.hidden = next.hidden = !paginated;
    controls.append(selectAll, clearAll, previous, next);
    let offset = 0;
    const panel = el("suggestions");
    panel.replaceChildren(summary, list, controls);
    controls.hidden = changes.length <= 1;
    function update() {
      summary.textContent = (offset + 1) + "–" + Math.min(changes.length, offset + size) +
        " of " + plural(changes.length, "suggestion") + " · " + selected.size + " selected";
      selectAll.disabled = selected.size === changes.length;
      clearAll.disabled = !selected.size;
      dialogText.value = renderSelected(selected);
    }
    function page() {
      list.replaceChildren();
      for (const { position, word, guess, before, after } of changes.slice(offset, offset + size)) {
        const label = make("label", "");
        const box = make("input", "");
        box.type = "checkbox";
        box.checked = selected.has(position);
        box.onchange = () => {
          if (box.checked) selected.add(position);
          else selected.delete(position);
          update();
        };
        label.append(box, make("small", "Word " + position));
        for (const value of [word, guess]) {
          const reading = make("bdi", value);
          reading.dir = "rtl";
          reading.lang = "ar";
          label.append(reading);
        }
        if (before || after) {
          const context = make("span", before);
          context.dir = "rtl";
          context.lang = "ar";
          context.append(make("strong", word), after);
          label.append(context);
        }
        list.append(label);
      }
      previous.disabled = !offset;
      next.disabled = offset + size >= changes.length;
      update();
    }
    selectAll.onclick = () => {
      for (const { position } of changes) selected.add(position);
      page();
    };
    clearAll.onclick = () => {
      selected.clear();
      page();
    };
    previous.onclick = () => { offset -= size; page(); };
    next.onclick = () => { offset += size; page(); };
    page();
  } catch (error) {
    if (id === modalRequest && modal.open) el("hint").textContent = error.message;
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
