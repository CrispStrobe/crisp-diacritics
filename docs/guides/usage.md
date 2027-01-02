# Using the fonts on the web and desktop

[Project overview](../../README.md) · [Guide index](README.md)

## What It Does (and Why)

The examples below compare typed characters with the glyphs displayed during reading.

**Crisp Diacritics puts the diacritizer inside the OpenType font file itself** via compiled `GSUB` contextual substitution rules:

| You type (plain Unicode — 0 marks) | Rendered live by the font | What stays on your clipboard when you copy |
|---|---|---|
| `בראשית ברא אלהים את השמים ואת הארץ` | `בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ` | `בראשית ברא אלהים את השמים ואת הארץ` |
| `Εν αρχη ην ο λογος, και ο λογος ην προς τον θεον, και θεος ην ο λογος.` | `Ἐν ἀρχῇ ἦν ὁ λόγος, καὶ ὁ λόγος ἦν πρὸς τὸν θεόν, καὶ θεὸς ἦν ὁ λόγος.` | `Εν αρχη ην ο λογος, και ο λογος ην προς τον θεον, και θεος ην ο λογος.` |
| `καλος` → `καλος ανθρωπος` → `καλος εστιν` → `ανθρωπος τις` | `καλός` → `καλὸς ἄνθρωπος` → `καλός ἐστιν` → `ἄνθρωπός τις` | plain unaccented text |

Because the rules live in the **font shaping layer**:
- **Works in applications with compatible OpenType shaping** — browsers, `<textarea>` inputs, desktop editors, Anki cards, Obsidian notes, and XeLaTeX/LuaLaTeX PDFs.
- **Offline use** — installed fonts need neither JavaScript nor a server.
- **Zero text mutation** — underlying search indices, databases, diffs, and copy/paste remain clean plain text.
- **Mark colors** — OpenType color palettes apply to mark glyphs, including typed marks. Compare with the original or use the Unicode inspector to see what the source actually contains. Applications without color support may render in a single color.
- **Partial input** — try `בַראשית`, `שׂרה`, `ἀνθρωπος` or `ἐν ἀρχῃ`. The default rules respect supplied vowels and breathings while filling gaps. Some stylistic sets hide marks in the display.

---

## How to Use It

### 1. On a Website or Web App (HTML + CSS)

Copy `dist/NiqqudNoto.woff2` and/or `dist/PolytonicGentium.woff2` into your static assets (or load via jsDelivr CDN: `https://cdn.jsdelivr.net/gh/CrispStrobe/crisp-diacritics@main/dist/NiqqudNoto.woff2`):

```css
@font-face {
  font-family: "Niqqud Noto";
  src: url("./NiqqudNoto.woff2") format("woff2");
  font-display: swap;
}

@font-face {
  font-family: "Polytonic Gentium";
  src: url("./PolytonicGentium.woff2") format("woff2");
  font-display: swap;
}

/* Built-in COLR/CPAL palettes:
   0 = Writing-Aid Blue (default), 1 = Black Ink, 2 = Dark-Mode White, 3 = Amber, 4 = Emerald, 5 = Sky Blue */
@font-palette-values --hebrew-ink  { font-family: "Niqqud Noto"; base-palette: 1; }
@font-palette-values --hebrew-dark { font-family: "Niqqud Noto"; base-palette: 2; }
@font-palette-values --greek-ink   { font-family: "Polytonic Gentium"; base-palette: 1; }
@font-palette-values --greek-dark  { font-family: "Polytonic Gentium"; base-palette: 2; }

.hebrew-study {
  font-family: "Niqqud Noto", serif;
  direction: rtl;
  /* Default palette 0 renders added marks in blue; uncomment for monochrome black ink: */
  /* font-palette: --hebrew-ink; */
}

.greek-study {
  font-family: "Polytonic Gentium", serif;
  /* font-palette: --greek-ink; */
}

@media (prefers-color-scheme: dark) {
  .hebrew-study { font-palette: --hebrew-dark; }
  .greek-study  { font-palette: --greek-dark; }
}
```

Then write plain unvocalized HTML — no JavaScript needed:

```html
<p class="hebrew-study" lang="he" dir="rtl">בראשית ברא אלהים את השמים ואת הארץ</p>
<p class="greek-study" lang="grc">Εν αρχη ην ο λογος, και ο λογος ην προς τον θεον.</p>
```

#### OpenType Stylistic Sets (`font-feature-settings`)

Choose one Hebrew display mode (default, `ss01`, `ss02` or `ss05`). You can add `ss03` and `ss04` together to point only known words and leave the divine name bare. Both fonts include descriptive names for the stylistic sets and palettes in applications that expose them.

| Font | Feature | Effect |
|---|---|---|
| **Niqqud Noto** | *(default `ccmp`)* | Full Biblical, Classical, Rabbinic & Modern Hebrew niqqud |
| **Niqqud Noto** | `ss01` | Vowels & shin/sin dots only (hides consonant dagesh/mappiq; keeps vav *shuruq* `וּ`) |
| **Niqqud Noto** | `ss02` | Hide all niqqud (raw consonantal Hebrew) |
| **Niqqud Noto** | `ss03` | Known lexicon words only — unseen names and loanwords (e.g. `קליאטשקא`) stay bare |
| **Niqqud Noto** | `ss04` | Leave the Tetragrammaton (`יהוה`, `ליהוה`) bare |
| **Niqqud Noto** | `ss05` | Only dagesh/mappiq and shin/sin dots |
| **Niqqud Noto** | `ss06` | Prefer readings from the Kaufmann tradition of the Mishnah. Compatible with the other Hebrew options. |
| **Polytonic Gentium** | *(default `ccmp`)* | Full polytonic diacritics + live syntactic grave & enclitic rules |
| **Polytonic Gentium** | `ss02` | Breathings & iota subscript only (hides pitch accents) *(uses `ss02`/`ss03` to avoid Gentium Plus's built-in `ss01`)* |
| **Polytonic Gentium** | `ss03` | Hide all polytonic diacritics (raw unaccented Greek) |
| **Polytonic Gentium** | `ss06` | Acute in place of every grave — useful for unpunctuated texts where clause ends are unmarked |
| **Polytonic Gentium** | `ss08` | Complete bare words only. Keep supplied polytonic vowels and rho, and preserve unmarked enclitics following a marked word. |

---

### 2. On Desktop (LibreOffice, Word, Anki, Obsidian, VS Code, LaTeX)

1. Download [`dist/NiqqudNoto.ttf`](../../dist/NiqqudNoto.ttf) and/or [`dist/PolytonicGentium.ttf`](../../dist/PolytonicGentium.ttf).
2. Install them like any normal font:
   - **macOS:** double-click → *Install Font* (Font Book).
   - **Windows:** right-click → *Install*.
   - **Linux:** copy to `~/.local/share/fonts/` and run `fc-cache -fv`.
3. Choose **Niqqud Noto** or **Polytonic Gentium** in your editor and type plain Hebrew or unaccented Greek.

**Workflow tips:**
- **LibreOffice Writer:** Supports `GSUB`, `COLR`, and stylistic sets natively (append `:ss01` or `:ss03&ss04` in the font box, e.g. `Niqqud Noto:ss04`).
- **Anki (Flashcards):** Copy `NiqqudNoto.woff2` / `PolytonicGentium.woff2` into `collection.media` prefixed with `_` (e.g. `_NiqqudNoto.woff2`), then use `"ss02" 1` for Hebrew or `"ss03" 1` for Greek in the front’s `font-feature-settings`. Use the default pointing on the back.
- **Obsidian / VS Code:** Reference the font family in a CSS snippet or editor font setting.
- **XeLaTeX / LuaLaTeX:**
  ```tex
  \newfontfamily\hebrewfont[Script=Hebrew]{Niqqud Noto}
  \newfontfamily\greekfont[Script=Greek]{Polytonic Gentium}
  ```
- **Flutter, CLI & Apps That Need Actual Unicode Marks:** Engines that cannot pick a `COLR` palette (or editors/pipelines that need real Unicode diacritics saved to disk/DOCX/Markdown) should use the pure-Dart package in [`dart/`](../../dart/README.md) (`dart run crisp_diacritics hebrew|greek|arabic|beta|latin ...`), which runs the exact same rules (including `ss03`–`ss08`, `--rules <path>`, `--strip-only <kinds>`, `--changes` JSON spans, and UTF-8 `-i`/`-o` file I/O) and returns word-by-word `TextChange` spans so rich formatting stays intact.

---

### 3. Typing Rules & Manual Overrides

- **Hebrew — Partial vocalization:** Typing any niqqud/cantillation mark on a letter locks that letter untouched while the font vocalizes the rest (`בַראשית` → `בַרֵאשִׁית`); typing only a shin/sin dot still allows the vowel to be added (`שׂרה` → `שָׂרָה`).
- **Hebrew — Maqqef (`־`) & spaces:** `על פני תהום` and `על־פני תהום` vocalize identically. Context also crosses regular hyphens, Unicode hyphens (U+2010) and nonbreaking hyphens (U+2011). Paired apostrophes inside abbreviations work like gershayim.
- **Hebrew — Abbreviations & single letters:** Acronyms and letter numerals (`רש״י`, `רמב״ם`, `כ״ג`, `ר׳`) and single letters (`א ב ג`) stay bare; `וכו׳` and `וגו׳` receive their points.
- **Greek — Partial words and spacing** — `ἀνθρωπος` becomes `ἄνθρωπος`, and `ἐν ἀρχῃ` becomes `ἐν ἀρχῇ`. Elision works in both `δι’ου` and `δι’ ου`. Rules can cross thin, narrow nonbreaking and repeated spaces and recognize word-final σ while preserving its spelling.
- **Greek — Syntactic grave & enclitics:**
  - `καλος` → `καλός`, `καλος ανθρωπος` → `καλὸς ἄνθρωπος`, `καλος, και αγαθος` → `καλός, καὶ ἀγαθός`
  - `καλος εστιν` → `καλός ἐστιν`, `ανθρωπος τις` → `ἄνθρωπός τις`, `δωρον μου` → `δῶρόν μου`
  - `τις εστιν ουτος;` → `τίς ἐστιν οὗτος;`
- **Greek — Case, numerals & pasted editions:** Lowercase and Title Case share rules (`Εν αρχη` → `Ἐν ἀρχῇ`, `Ω Τιμοθεε` → `Ὦ Τιμόθεε`), while ALL-CAPS (`ΚΑΤΑ ΙΩΑΝΝΗΝ`), single-capital labels (`Α.`), numerals with keraia (`ιβʹ`), and supplied accents are protected. A missing breathing can still be added, as in `ανθρώπου` → `ἀνθρώπου`.

---

### 4. Using the playground

**Compare** shows the source alongside the live font with synchronized scrolling. **Read** hides the editing controls. Use the on-screen keyboard to insert letters or marks (Hebrew, Ancient Greek, and Arabic), inspect Unicode code points, open or drag-and-drop a local UTF-8 `.txt` file (up to 50,000 characters), or remove all marks or one kind of mark (`Niqqud`/`Cantillation`, `Pitch`/`Breathings`, `Vowels`/`Recitation signs`) with single-step Undo. To try the Greek completion rules, choose *Breathings without pitch accents* or strip just the pitch accents from your own passage.

In Ancient Greek, **Beta → Greek** converts pasted TLG/Perseus/Diorisis Beta Code (`mh=nin a)/eide, *)axilh=os` → `μῆνιν ἄειδε, Ἀχιλῆος`) directly in the editor with Undo, and **Copy Beta Code** inside the Export and Review dialogs converts the polytonic Unicode result back to canonical Beta Code. In Arabic prose, **Latin → Arabic** lazily loads the local `LatinToArabic` dictionary (`arabic_words.xz`) to convert Arabizi (`mar7aba keef 7alak` → `مرحبا كيف حالك`) with Undo and immediate live tashkeel preview.

**Review additions** offers word-by-word readings for bare Hebrew, Ancient Greek, and Arabic words, with **Select all** and **Clear** controls alongside pagination. Select individual suggestions, then copy or save the reviewed text. Nothing is selected initially. Words with existing marks stay as supplied. A possible Greek enclitic may legitimately be unaccented.

In Greek, **Check pitch only** inside **Check marks** removes only acute, grave and circumflex accents. It scores words originally bearing pitch, retains other marks and temporarily ignores the bare-only option.

**Check marks** predicts from an unmarked copy of your passage on your device across Hebrew, Ancient Greek, and Arabic. It uses full pointing and your current reading options, even in a reduced display mode (or active Arabic font/ending toggle). Only words with relevant marks in the original count. The first twelve differences appear alongside the original spellings. Partly marked words can disagree simply because a mark was missing. Try the Hebrew *Wisdom of Solomon* (Warsaw 1885), Ibn Gabirol or Ibn Tibbon samples via Sefaria, Plato’s *Crito* and *Phaedrus* via the Plato Reader, or the curated Arabic prose and verse examples (including `عن أبان بن` and a 3-line Muʿallaqa *rawī* check).

**Mishnah readings** switches `רבי` from `רַבִּי` to `רְבִּי`. A typed patah overrides that preference. In Greek, compare `το εν` → `τὸ ἕν` with `το εν τω κοσμω` → `τὸ ἐν τῷ κόσμῳ`. A supplied breathing can determine the reading, as in `ἑν και` → `ἓν καί`.

**Copy original** preserves your source. **Export with marks** (and **Prepare editable Unicode** on Arabic) runs the Dart rules locally in a worker and lets you copy or save a separate `.txt` file. It loads the selected language’s rules on demand and handles up to 50,000 UTF-16 code units per export. Supplied marks remain in the export even if a display mode hides them. **Embed CSS** generates ready-to-paste `@font-face` and `font-feature-settings` rules matching your active font and options. **Share link** includes the passage and settings in the URL fragment. Anyone with the link can read it. The page keeps drafts in memory and stores only the theme preference in local storage.

### 5. Running the playground locally

Use Node.js 22, Dart 3.12 or later in the 3.x series, Python 3 with fontTools and Brotli, and a static file server. The build extracts the trial rules directly from the desktop font and checks them against the webfont. Set `PYTHON` to choose an interpreter. The first build fetches the Dart dependencies. Serve `build/` so that the generated reports, worker, font files and licenses are available.

```sh
git clone https://github.com/CrispStrobe/crisp-diacritics.git
cd crisp-diacritics
python3 -m venv .venv
.venv/bin/python -m pip install "fonttools[woff]" brotli
npm run build
python3 -m http.server 8000 --directory build
# Open http://localhost:8000 (or http://localhost:8000/#greek)
```
