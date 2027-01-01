// The editor always contains the original text. Only an export or mark check starts
// the optional Dart worker. The preview itself uses the two OpenType fonts.
import { fonts, initial, readLink, shareLink, palettes, features, embedCSS } from "./playground.js";
import { reviewAdditions, compareMarks, inspectText, stats, stripMarks } from "./unicode.js";
import { betaCodeToGreek, greekToBetaCode, hasBetaCode } from "./beta.js";
import { reports, corpora } from "./reports.js";
import { exportUnicode } from "./export.js";

const $ = id => document.getElementById(id);
const all = selector => [...document.querySelectorAll(selector)];
const root = document.documentElement;
const editor = $("editor"), original = $("original"), result = $("result"), modal = $("modal");
const tabs = all("[data-lang-tab]");
const drafts = { hebrew: initial("hebrew"), greek: initial("greek") };
let s, font, timer, request = 0;
const el = (tag, text, cls = "") => {
  const node = document.createElement(tag);
  node.className = cls;
  node.textContent = text;
  return node;
};
const button = (text, click, cls) => {
  const b = el("button", text, cls);
  b.addEventListener("click", click);
  return b;
};
const pressed = (b, yes) => b.setAttribute("aria-pressed", String(yes));
const plural = (n, key) => n.toLocaleString("en-US") + " " + key + (n === 1 ? "" : "s");
const setScript = node => { node.dir = font.dir; node.lang = font.lang; };
const featureCSS = tags => tags.map(tag => '"' + tag + '" 1').join(", ") || "normal";

function notify(message) {
  $("notice").textContent = message;
  clearTimeout(timer);
  timer = setTimeout(() => { $("notice").textContent = ""; }, 2400);
}

if (matchMedia("(max-width: 650px)").matches) {
  for (const draft of Object.values(drafts)) draft.sz = 30;
}
const systemTheme = matchMedia("(prefers-color-scheme: dark)");
function defaults(language) {
  const state = initial(language);
  if (root.dataset.theme === "dark") state.pal = "sky";
  if (matchMedia("(max-width: 650px)").matches) state.sz = 30;
  return state;
}

function theme(dark) {
  // Follow the page theme until the reader selects a palette or opens a shared link.
  const following = Object.values(drafts).filter(draft => !draft.fixedPalette);
  root.dataset.theme = dark ? "dark" : "light";
  for (const draft of following) draft.pal = dark ? "sky" : "blue";
  if (s) display();
  const toggle = $("theme-toggle");
  pressed(toggle, dark);
  toggle.querySelector("use").setAttribute("href", dark ? "#icon-sun" : "#icon-moon");
  toggle.title = dark ? "Switch to light mode" : "Switch to dark mode";
}
let preference;
try { preference = localStorage.getItem("crisp-theme"); } catch { /* private browsing */ }
theme(preference ? preference === "dark" : systemTheme.matches);
systemTheme.addEventListener("change", () => { if (!preference) theme(systemTheme.matches); });
$("theme-toggle").onclick = () => {
  theme(root.dataset.theme !== "dark");
  preference = root.dataset.theme;
  try { localStorage.setItem("crisp-theme", preference); } catch { /* still works for the session */ }
};

function renderText() {
  // Avoid assigning a value back to the focused control while composing text.
  if (editor.value !== s.text) editor.value = s.text;
  if (s.scene === "compare" && original.value !== s.text) original.value = s.text;
  if (s.scene === "book") $("reader").textContent = s.text;
  const { words, marks } = stats(s.text, s.language);
  $("counts").textContent = plural(words, "word") + " · " + plural(marks, "typed mark");
  $("strip").disabled = $("remove-some").disabled = !marks;
  $("undo").hidden = s.before === undefined;
  for (const id of ["clear-text", "copy", "export"]) $(id).disabled = !s.text;
  $("review").disabled = !s.text.trim();
  $("from-beta").hidden = s.language !== "greek";
  $("from-beta").disabled = !hasBetaCode(s.text);
  $("sample").value = String(font.samples.findIndex(([, text]) => s.text === text));
}

function replaceText(text, scrollToTop = true) {
  if (s.text === text) return;
  s.before = s.text;
  s.text = text;
  renderText();
  if (scrollToTop) editor.scrollTop = original.scrollTop = 0;
}
$("undo").onclick = () => {
  s.text = s.before;
  delete s.before;
  renderText();
};
$("sample").onchange = e => {
  const index = Number(e.target.value);
  replaceText(index === -2 ? "" : font.samples[index][1]);
  if (index === -2) { chooseScene("editor"); editor.focus(); }
};
$("clear-text").onclick = () => { replaceText(""); chooseScene("editor"); editor.focus(); };
$("strip").onclick = () => replaceText(stripMarks(s.text, s.language));
$("from-beta").onclick = () => {
  const converted = betaCodeToGreek(s.text);
  if (converted === s.text) notify("No Beta Code letters to convert.");
  else {
    replaceText(converted);
    notify("Converted Beta Code to Greek.");
  }
};
async function loadLocalFile(file) {
  if (!file) return;
  try {
    const raw = (await file.text()).replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n");
    if (raw.length > 50_000) {
      notify("Open files up to 50,000 characters.");
      return;
    }
    replaceText(raw);
    notify("Loaded " + file.name + ".");
  } catch {
    notify("Could not read that file.");
  }
}
$("open-file").onclick = () => $("file-input").click();
$("file-input").onchange = async e => {
  const [file] = e.target.files ?? [];
  e.target.value = "";
  await loadLocalFile(file);
};
const surface = $("surface");
surface.addEventListener("dragover", e => {
  if (!e.dataTransfer?.types?.includes("Files")) return;
  e.preventDefault();
  surface.classList.add("dropping");
});
surface.addEventListener("dragleave", e => {
  if (e.target === surface || !surface.contains(e.relatedTarget)) surface.classList.remove("dropping");
});
surface.addEventListener("drop", async e => {
  const [file] = e.dataTransfer?.files ?? [];
  if (!file) return;
  e.preventDefault();
  surface.classList.remove("dropping");
  await loadLocalFile(file);
});

$("remove-some").onchange = e => {
  const clean = stripMarks(s.text, s.language, e.target.value);
  e.target.value = "";
  if (s.text === clean) notify("No matching marks in the original.");
  else replaceText(clean);
};

for (const [src, dst] of [[editor, original], [original, editor]]) {
  src.oninput = () => {
    s.text = src.value;
    delete s.before;
    renderText();
  };
  src.onscroll = () => {
    if (s.scene !== "compare") return;
    const target = src.scrollTop * (dst.scrollHeight - dst.clientHeight) / (src.scrollHeight - src.clientHeight || 1);
    if (Math.abs(dst.scrollTop - target) > 1) dst.scrollTop = target;
  };
}

function keyboard(open) {
  $("keys").hidden = !open;
  $("keyboard-toggle").setAttribute("aria-expanded", String(open));
}
$("keyboard-toggle").onclick = () => keyboard($("keys").hidden);

let lastInput = editor;
for (const node of [editor, original]) node.onfocus = () => { lastInput = node; };
function buildKeys() {
  const keys = $("keys");
  keys.replaceChildren();
  function add(text, display, title, row) {
    const key = button(display, () => {
      const target = s.scene === "compare" ? lastInput : editor;
      target.setRangeText(text, target.selectionStart, target.selectionEnd, "end");
      replaceText(target.value, false);
      target.focus({ preventScroll: true });
    }, "plain");
    key.title = title;
    key.setAttribute("aria-label", title);
    key.onmousedown = e => e.preventDefault();
    row.append(key);
  }
  let caps = false;
  function paint() {
    keys.replaceChildren();
    const letters = el("div", "", "key-row"), marks = el("div", "", "key-row");
    setScript(letters);
    setScript(marks);
    if (s.language === "greek") {
      const shift = button("⇧", () => { caps = !caps; paint(); });
      shift.setAttribute("aria-label", "Uppercase");
      pressed(shift, caps);
      letters.append(shift);
    }
    for (const c of new Set(caps ? font.letters.toUpperCase() : font.letters)) add(c, c, c, letters);
    for (const c of font.marks) {
      const base = s.language === "greek" ? "α" : "ב";
      const [, entry] = inspectText(base + c, s.language);
      add(c, entry.isMark ? "◌" + c : c, entry.name || c, marks);
    }
    add(" ", "␣", "Space", marks);
    keys.append(letters, marks);
  }
  paint();
}

function chooseScene(scene) {
  s.scene = scene;
  const compare = scene === "compare", read = scene === "book";
  for (const b of all("[data-scene]")) pressed(b, b.dataset.scene === scene);
  $("surface").classList.toggle("compare", compare);
  $("preview-label").hidden = $("comparison").hidden = !compare;
  editor.parentElement.hidden = read;
  $("reader").hidden = !read;
  $("keyboard-toggle").hidden = read;
  if (read) keyboard(false);
  renderText();
}
for (const b of all("[data-scene]")) b.onclick = () => chooseScene(b.dataset.scene);

function display() {
  $("mode").value = s.mode;
  $("size").value = s.sz;
  $("size-label").value = s.sz + " px";
  $("size").setAttribute("aria-valuetext", s.sz + " pixels");
  $("surface").style.setProperty("--size", s.sz + "px");
  $("surface").dataset.pal = s.pal;
  for (const b of all("[data-color]")) pressed(b, s.pal === b.dataset.color);
  for (const input of all("[data-flag]")) input.checked = s.flags.includes(input.dataset.flag);
  for (const item of [editor, $("reader")]) {
    item.style.fontPalette = "--" + s.pal;
    item.style.fontFeatureSettings = featureCSS(features(s));
  }
  $("export").querySelector("span").textContent = s.mode === "raw" ? "Save original" : "Export with marks";
}
for (const [key, title] of Object.entries(palettes)) {
  const b = button("", () => { s.pal = key; s.fixedPalette = true; display(); });
  b.dataset.color = key;
  b.title = title;
  b.setAttribute("aria-label", title);
  $("palettes").append(b);
}
$("size").oninput = e => { s.sz = Number(e.target.value); display(); };
$("mode").onchange = e => { s.mode = e.target.value; display(); };
$("reset-view").onclick = () => {
  const { sz, mode, pal, flags } = defaults(s.language);
  Object.assign(s, { sz, mode, pal, flags, fixedPalette: false });
  display();
};

function renderOptions() {
  $("sample").replaceChildren(new Option("Custom text", "-1"), new Option("New blank text", "-2"),
    ...font.samples.map(([title], i) => new Option(title, i)));
  $("sample").options[0].disabled = true;
  const groups = s.language === "greek"
    ? { pitch: "Pitch accents only", breathings: "Breathings only" }
    : { points: "Niqqud only", cantillation: "Cantillation only" };
  $("remove-some").replaceChildren(new Option("Strip selectively", ""),
    ...Object.entries(groups).map(([key, title]) => new Option(title, key)));
  $("remove-some").options[0].disabled = true;
  $("mode").replaceChildren(...Object.entries(font.modes).map(([key, [title]]) => new Option(title, key)));
  $("options").replaceChildren();
  for (const [key, [title, tag, help]] of Object.entries(font.flags)) {
    const label = el("label", title, "row");
    const flag = document.createElement("input");
    flag.dataset.flag = key;
    flag.type = "checkbox";
    flag.setAttribute("role", "switch");
    flag.onchange = () => {
      s.flags = all("[data-flag]:checked").map(item => item.dataset.flag);
      display();
    };
    label.title = tag + " · " + help;
    label.append(flag);
    $("options").append(label);
  }
}

function renderReference() {
  $("examples").replaceChildren();
  for (const [title, body, examples] of font.examples) {
    const card = el("div", "", "example panel");
    const stage = el("div", "", "live");
    stage.setAttribute("aria-live", "polite");
    setScript(stage);
    const group = el("div", "", "buttons");
    for (const [label, text, option] of examples) {
      const b = button(label, () => {
        for (const other of group.children) pressed(other, other === b);
        stage.textContent = text;
        const tag = (font.modes[option] || font.flags[option])?.[1];
        stage.style.fontFeatureSettings = featureCSS(tag ? [tag] : []);
      });
      group.append(b);
    }
    group.firstChild.click();
    card.append(el("h3", title), el("p", body), stage, group);
    $("examples").append(card);
  }
  const report = reports[s.language];
  for (const ext of ["woff2", "ttf"]) {
    $(ext).href = "./" + font.file + "." + ext;
    $(ext).querySelector("small").textContent = report[ext];
  }
  $("use-font").textContent = "Use " + font.family;
  $("license").textContent = "Based on " + font.base + " · SIL Open Font License 1.1";
  $("report").href = "./" + report.source;
  $("notes").textContent = report.note;
  const table = $("benchmarks");
  table.replaceChildren();
  const header = table.createTHead().insertRow();
  for (const title of ["Corpus", "Words", "Letters", "Exact words", "Letters*", "Words*", "Time", "Words/s"]) {
    header.append(el("th", title));
  }
  const body = table.createTBody();
  for (const row of report.rows) {
    const tr = body.insertRow();
    tr.append(el("th", row.label));
    for (const value of [row.words, row.char, row.word, row.reducedChar, row.reducedWord, row.speed, row.rate]) {
      tr.insertCell().textContent = value;
    }
  }
  $("notes").append(" * " + report.reducedLabel + ".");
}

async function checkFont(active) {
  const status = $("font-status");
  status.classList.remove("ready");
  status.textContent = "Loading " + active.family + "…";
  try {
    const faces = await document.fonts.load('38px "' + active.family + '"', active.specimen);
    if (active !== font) return;
    if (!faces.length) throw Error();
    status.classList.add("ready");
    status.textContent = "Live OpenType · Local preview";
  } catch {
    if (active === font) status.textContent = "Font unavailable. Reload to restore the preview.";
  }
}

function activate(state) {
  if (modal.open) modal.close();
  s = drafts[state.language] = state;
  font = fonts[s.language];
  root.dataset.language = s.language;
  $("nlp").href = "https://crispstrobe.github.io/CrispEmbed/nlp/" + (s.language === "greek" ? "#grc" : "#he");
  $("workspace").setAttribute("aria-labelledby", s.language + "-tab");
  for (const tab of tabs) {
    const active = s.language === tab.dataset.langTab;
    tab.tabIndex = active ? 0 : -1;
    tab.setAttribute("aria-selected", String(active));
  }
  for (const node of [editor, original, $("reader"), $("specimen")]) setScript(node);
  $("family").textContent = font.family;
  $("caption").textContent = font.caption;
  $("specimen").textContent = font.specimen;
  $("preview-label").textContent = font.family;
  $("plain-label").textContent = "Original · " + font.base;
  editor.placeholder = original.placeholder = font.placeholder;
  keyboard(false);
  lastInput = editor;
  buildKeys();
  renderOptions();
  display();
  chooseScene(s.scene);
  renderReference();
  checkFont(font);
}

function showWorks() {
  const key = $("corpus").value;
  const group = corpora[s.language][key];
  $("corpus-link").href = "#" + s.language + "?works=" + key;
  $("method").textContent = group.note;
  $("work-total").hidden = !group.summary;
  $("work-total").textContent = group.summary || "";
  $("work-filter").value = "";
  $("filtered-count").hidden = true;
  const table = $("work-results");
  table.replaceChildren();
  const header = table.createTHead().insertRow();
  for (const name of group.headers) {
    const th = el("th", name);
    th.scope = "col";
    header.append(th);
  }
  const body = table.createTBody();
  for (const [i, [title, ...values]] of group.rows.entries()) {
    const tr = body.insertRow();
    const th = el("th", title);
    th.scope = "row";
    if (group.links?.[i]) {
      const link = el("a", title);
      link.href = group.links[i];
      if (!group.links[i].startsWith("#")) {
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.title = "View the source edition (opens in a new tab)";
      }
      th.replaceChildren(link);
    }
    tr.append(th);
    for (const value of values) {
      const cell = tr.insertCell();
      cell.textContent = value;
      if (value.startsWith("+")) cell.className = "gain";
    }
  }
  table.parentElement.scrollTo(0, 0);
}
$("corpus").onchange = showWorks;
$("work-filter").oninput = e => {
  const clean = text => text.normalize("NFD").replace(/\p{M}|['’]/gu, "").toLowerCase();
  const query = clean(e.target.value.trim());
  const rows = $("work-results").tBodies[0].rows;
  let found = 0;
  for (const row of rows) {
    row.hidden = !clean(row.cells[0].textContent).includes(query);
    if (!row.hidden) found++;
  }
  $("filtered-count").hidden = !query;
  $("filtered-count").textContent = found + " of " + rows.length + " rows shown";
  $("work-results").parentElement.scrollTo(0, 0);
};

function route() {
  const [language, query] = location.hash.slice(1).split("?");
  const key = new URLSearchParams(query).get("works");
  const direct = Object.hasOwn(corpora, language) && Object.hasOwn(corpora[language], key);
  const parsed = direct ? { language } : readLink(location.hash);
  if (parsed && "text" in parsed) activate({ ...parsed, fixedPalette: true });
  else activate(drafts[parsed?.language || "hebrew"]);
  $("corpus").replaceChildren(...Object.entries(corpora[s.language]).map(([id, group]) => new Option(group.label, id)));
  const greek = s.language === "greek";
  $("data-files").replaceChildren(greek ? "Polytonic Gentium 6.112 · " : "Niqqud Noto 2.010 · ");
  const files = greek
    ? [["greek_works", "Greek readings"], ["greek_tei", "Vetera Novis"], ["greek_readers", "20 additional works"], ["greek_intact", "Intact editions"]]
    : [["hebrew_works", "All Hebrew texts"], ["mishnah", "Mishnah option"]];
  for (const [tag, label] of files) {
    const a = el("a", label + " (JSON)");
    a.href = "./benchmark_" + tag + ".json";
    a.download = "";
    $("data-files").append(a, " ");
  }
  if (direct) $("corpus").value = key;
  showWorks();
  if (direct) {
    $("corpora").open = true;
    $("corpora").scrollIntoView();
  }
}
// A table link may already match the URL after a selection change. Apply
// the selection synchronously in that case too. Keep modified clicks native.
$("corpora").addEventListener("click", event => {
  const link = event.target.closest('a[href^="#"]');
  if (!link || event.defaultPrevented || event.button || event.ctrlKey || event.metaKey ||
      event.shiftKey || event.altKey) return;
  event.preventDefault();
  if (link.hash !== location.hash) history.pushState(null, "", link.hash);
  route();
});
window.addEventListener("hashchange", route);
tabs.forEach((tab, i) => {
  tab.onclick = () => {
    if (tab.dataset.langTab === s.language) return;
    history.replaceState(null, "", "#" + tab.dataset.langTab);
    route();
  };
  tab.onkeydown = e => {
    const j = { ArrowRight: (i + 1) % tabs.length, ArrowLeft: (i + tabs.length - 1) % tabs.length,
      Home: 0, End: tabs.length - 1 }[e.key];
    if (j === undefined) return;
    e.preventDefault();
    tabs[j].focus();
    tabs[j].click();
  };
});

function show(kind, title, hint, value = "") {
  const code = kind === "css", inspect = kind === "inspect", pending = kind === "loading";
  const check = kind === "check";
  $("suggestions").hidden = kind !== "review";
  $("dialog-title").textContent = title;
  $("hint").textContent = hint;
  $("snippet").hidden = !code;
  $("snippet").textContent = code ? value : "";
  $("inspection").hidden = !inspect;
  $("mark-check").hidden = !check;
  $("save").hidden = inspect || code || pending || check || kind === "url";
  $("copy-beta").hidden = s.language !== "greek" || !(kind === "export" || kind === "review" || kind === "source");
  $("copy-result").hidden = pending || check;
  $("copy-result").querySelector("span").textContent = code ? "Copy CSS" : kind === "url" ? "Copy link" : "Copy text";
  result.hidden = code || pending || check;
  result.classList.toggle("url", kind === "url");
  result.readOnly = kind !== "inspect";
  setScript(result);
  if (kind === "url") result.dir = "ltr";
  result.value = value;
  if (inspect) inspectSource();
  if (!modal.open) modal.showModal();
  if (kind === "url") result.select();
}
$("dismiss").onclick = () => modal.close();
modal.onclose = () => {
  ++request;
  result.value = "";
  $("suggestions").replaceChildren();
  $("codes").replaceChildren();
  $("mark-differences").tBodies[0].replaceChildren();
  $("mark-score").textContent = "";
};

function inspectSource() {
  const { characters, marks } = stats(result.value, s.language);
  $("summary").textContent = plural(characters, "code point") + " · " + plural(marks, "typed mark")
    + (characters > 80 ? " · First 80 shown" : "");
  const codes = $("codes");
  codes.replaceChildren();
  for (const { char, isMark, code, name } of inspectText(result.value, s.language)) {
    const item = el("span", "", isMark ? "marked" : "");
    const display = ({ " ": "SP", "\n": "LF", "\t": "TAB" })[char] || (/\p{M}/u.test(char) ? "◌" + char : char);
    const glyph = el("bdi", display);
    item.append(glyph, code + (name ? " · " + name : ""));
    codes.append(item);
  }
}
result.oninput = inspectSource;
$("inspect").onclick = () => show("inspect", "Unicode inspector",
  "Your original text appears below. Paste another sample here to inspect it without changing your draft.", s.text);
$("check-marks").onclick = () => checkMarks(false);
async function checkMarks(pitchOnly) {
  const id = ++request;
  const { text, language } = s;
  const title = pitchOnly ? "Check pitch accents" : "Check marks";
  const toggle = $("check-pitch");
  toggle.hidden = language !== "greek";
  toggle.textContent = pitchOnly ? "Check all marks" : "Check pitch only";
  toggle.onclick = () => checkMarks(!pitchOnly);
  $("mark-score").textContent = "";
  const table = $("mark-differences");
  table.hidden = true;
  table.tBodies[0].replaceChildren();
  const instructions = pitchOnly ? "Include at least one acute, grave or circumflex." : language === "hebrew"
    ? "Choose a pointed sample or paste Hebrew with niqqud, then check again. Cantillation alone does not count."
    : "Choose an accented sample or paste polytonic Greek, then check again. Macrons and breves alone do not count.";
  const bare = stripMarks(text, language, pitchOnly ? "pitch" : "all");
  if (bare === text) return show("check", title, instructions);
  show("loading", title, "Predicting marks from an unmarked copy on this device…");
  try {
    // ss08 would suppress pitch recovery on words retaining breathings.
    const flags = pitchOnly ? s.flags.filter(key => key !== "bare") : s.flags;
    const prediction = await exportUnicode(language, bare, features({ ...s, flags, mode: "full" }));
    if (id !== request || !modal.open) return;
    const { total, matches, differences } = compareMarks(text, prediction, language, 12, pitchOnly);
    if (!total) return show("check", title, instructions);
    const ignored = language === "hebrew" ? "Cantillation and meteg" : "Macrons and breves";
    show("check", title, pitchOnly
      ? "Only pitch accents are removed and scored. Other marks stay in the input. Bare-only mode is off for this check."
      : "A fresh local prediction uses full marks and your reading options. " +
      ignored + " are ignored. Your text stays unchanged.");
    $("mark-score").textContent = "Exact matches · " + matches.toLocaleString("en-US") + " of " +
      plural(total, pitchOnly ? "accented word" : "marked word") + " (" + (100 * matches / total).toFixed(1) + "%)";
    if (!differences.length) return;
    table.caption.textContent = (differences.length < total - matches ? "First " : "") +
      plural(differences.length, "difference") + " · Word numbers include unmarked words";
    for (const { position, source, prediction } of differences) {
      const row = table.tBodies[0].insertRow();
      const number = el("th", position);
      number.scope = "row";
      row.append(number);
      for (const word of [source, prediction]) {
        const cell = row.insertCell();
        setScript(cell);
        cell.textContent = word;
      }
    }
    table.hidden = false;
  } catch (error) {
    if (id === request && modal.open) $("hint").textContent = error.message;
  }
}
$("css").onclick = () => show("css", "Embed " + font.family,
  "Place the WOFF2 file next to your stylesheet. This CSS uses the current palette and display options.", embedCSS(s));

async function copy(value, message, fallback) {
  try {
    await navigator.clipboard.writeText(value);
    if (modal.open) $("hint").textContent = message;
    else notify(message);
  } catch {
    fallback();
  }
}
$("copy").onclick = () => copy(s.text, "Original copied", () => {
  show("source", "Original text", "Clipboard access is unavailable. Copy the selected text manually.", s.text);
  result.select();
});
$("copy-result").onclick = () => {
  const css = !$("snippet").hidden;
  copy(css ? $("snippet").textContent : result.value, css ? "CSS copied" : "Copied", () => {
    $("hint").textContent = "Clipboard access is unavailable. Copy the selection manually.";
    if (css) {
      const range = document.createRange();
      range.selectNodeContents($("snippet"));
      window.getSelection().removeAllRanges();
      window.getSelection().addRange(range);
    } else result.select();
  });
};
$("copy-beta").onclick = () => {
  const beta = greekToBetaCode(result.value);
  copy(beta, "Beta Code copied", () => {
    result.value = beta;
    result.dir = "ltr";
    result.select();
    $("hint").textContent = "Clipboard access is unavailable. Copy the selected Beta Code manually.";
  });
};
$("share").onclick = () => {
  const url = new URL(location.href);
  url.hash = shareLink(s);
  if (url.href.length > 32_000) {
    notify("Too long for a link. Share a shorter passage or save as text.");
    return;
  }
  history.replaceState(null, "", url);
  copy(url.href, "Link copied with text and settings", () => show("url", "Share link",
    "Copy the selected link. Anyone with this link can read the included text.", url.href));
};
$("export").onclick = async () => {
  if (s.mode === "raw") {
    show("source", "Original text", "No automatic marks are added in this mode.", s.text);
    return;
  }
  const id = ++request;
  show("loading", "Export with marks", "Preparing the text on this device…");
  try {
    const value = await exportUnicode(s.language, s.text, features(s));
    if (id !== request || !modal.open) return;
    show("export", "Export with marks",
      "These are real Unicode characters. Typed marks are kept, even when hidden in the preview. Check the reading before use.", value);
  } catch (error) {
    if (id === request && modal.open) $("hint").textContent = error.message;
  }
};
$("save").onclick = () => {
  const url = URL.createObjectURL(new Blob([result.value], { type: "text/plain;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = font.file + ".txt";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
};

route();

$("review").onclick = async () => {
  const id = ++request;
  const { text, language } = s;
  const title = "Review additions";
  show("loading", title, "Looking for bare words on this device…");
  try {
    const prediction = await exportUnicode(language, text, features({ ...s, mode: "full" }));
    if (id !== request || !modal.open) return;
    const { changes, render } = reviewAdditions(text, prediction, language);
    if (!changes.length) return show("source", title, "No additions to bare words were found.", text);
    show("review", title, "Select readings for the copy below. Your draft and words with typed marks stay intact." +
      (changes.some(c => c.ambiguous) ? " Possible enclitics may need no accent." : ""), text);
    const selected = new Set();
    const summary = el("p", "");
    summary.role = "status";
    const list = el("div", "");
    const controls = el("div", "", "buttons");
    const selectAll = el("button", "Select all", "btn"), clearAll = el("button", "Clear", "btn");
    const previous = el("button", "Previous", "btn"), next = el("button", "Next", "btn");
    const panel = $("suggestions");
    const size = 6;
    const paginated = changes.length > size;
    previous.hidden = next.hidden = !paginated;
    controls.append(selectAll, clearAll, previous, next);
    let offset = 0;
    panel.replaceChildren(summary, list, controls);
    controls.hidden = changes.length <= 1;
    function update() {
      summary.textContent = (offset + 1) + "–" + Math.min(changes.length, offset + size) +
        " of " + plural(changes.length, "suggestion") + " · " + selected.size + " selected";
      selectAll.disabled = selected.size === changes.length;
      clearAll.disabled = !selected.size;
      result.value = render(selected);
    }
    function page() {
      list.replaceChildren();
      for (const { position, word, guess, ambiguous, possibleLabel, before, after } of changes.slice(offset, offset + size)) {
        const label = el("label", "");
        const box = el("input", "");
        box.type = "checkbox";
        box.checked = selected.has(position);
        box.onchange = () => {
          if (box.checked) selected.add(position);
          else selected.delete(position);
          update();
        };
        const note = possibleLabel ? " · Possible label" : ambiguous ? " · Possible enclitic" : "";
        label.append(box, el("small", "Word " + position + note));
        for (const value of [word, guess]) {
          const reading = el("bdi", value);
          setScript(reading);
          label.append(reading);
        }
        if (before || after) {
          const context = el("span", before);
          setScript(context);
          context.append(el("strong", word), after);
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
    if (id === request && modal.open) $("hint").textContent = error.message;
  }
};
