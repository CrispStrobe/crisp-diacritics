import { exportUnicode } from "./export.js";

const el = id => document.getElementById(id);
const examples = {
  prose: "إنما الأعمال بالنيات وإنما لكل امرئ ما نوى",
  verse: "قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ # بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ",
};
const drafts = { ...examples };
let mode = "prose";
let revision = 0;

function render() {
  revision++;
  const verse = mode === "verse";
  const source = el("draft").value;
  drafts[mode] = source;
  const preview = el("reading");
  preview.classList.toggle("verse", verse);
  preview.classList.toggle("reduced", !verse && el("reduced").checked);
  preview.textContent = verse ? source.replace(/[ \t]+#[ \t]+|\t+/g, "   ") :
    source.replace(/\u200f/g, "").replace(/[ \t\u00a0]+/g, " ").trim();
  el("result").hidden = true;
  el("convert").disabled = !preview.textContent.trim();
  el("status").textContent = verse ?
    (/[\u064b-\u0652]/.test(source) ? "The badge names the metre. A wave marks a possible break." :
      "Supply vowels first. Bare verse cannot be scanned reliably.") :
    (source !== preview.textContent ? "Spacing and right-to-left marks were normalised for preview and export." : "");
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

for (const id of ["prose", "verse"]) el(id).onclick = () => select(id);
el("sample").onclick = () => { el("draft").value = examples[mode]; render(); };
el("reduced").onchange = el("draft").oninput = render;
el("convert").onclick = async () => {
  const request = revision;
  el("convert").disabled = true;
  el("status").textContent = "Preparing Unicode locally…";
  try {
    const text = await exportUnicode("arabic", el("reading").textContent, el("reduced").checked ? ["ss01"] : []);
    if (revision !== request) return;
    el("marked").value = text;
    el("result").hidden = false;
    el("status").textContent = "Editable copy ready.";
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
  select("verse");
  el("draft").focus();
};
select(mode);
