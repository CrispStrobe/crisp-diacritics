# Crisp Diacritics

**Niqqud Noto 2.010** adds Hebrew vowel points as you type. **Polytonic Gentium 6.113** supplies Ancient Greek breathings, accents and iota subscripts. Both work through OpenType alone, so the source text stays searchable and ordinary copy preserves what you typed. Use **Export with marks** in the playground or the Dart package when you want Unicode diacritics in the text itself.

The [Arabic playground](https://crispstrobe.github.io/crisp-diacritics/arabic.html) opens with **Crisp Tashkeel Prose 0.200** for vowel suggestions. Switch to [**Crisp Arud 1.001**](https://crispstrobe.github.io/crisp-diacritics/arabic.html#verse) to scan vowelled classical verse. The work of **iEasyBooks** inspired both fonts and provided their starting points. We extended [Tashkeel Kitab](https://github.com/ieasybooks/tashkeel-kitab) for prose and adapted [Poetry Kitab](https://github.com/ieasybooks/poetry-kitab) for verse. You can compare the original fonts in the same editor.

[How we built the Arabic fonts](#how-we-built-the-arabic-fonts) · [About and Impressum](https://crispstrobe.github.io/crisp-diacritics/about.html#impressum) · [Arabic benchmarks](https://crispstrobe.github.io/crisp-diacritics/arabic.html#benchmarks) · [Fonts and licences](third_party/README.md)

Explore word classes, grammatical dependencies and names in the [CrispNLP sentence explorer](https://crispstrobe.github.io/CrispEmbed/nlp/) from [CrispEmbed](https://github.com/CrispStrobe/CrispEmbed). Open [Hebrew](https://crispstrobe.github.io/CrispEmbed/nlp/#he), [Ancient Greek](https://crispstrobe.github.io/CrispEmbed/nlp/#grc) or [Arabic](https://crispstrobe.github.io/CrispEmbed/nlp/#ar) directly. The same browser demo also supports Persian and Latin. Both playgrounds process text locally.

- **Live playground:** [crispstrobe.github.io/crisp-diacritics](https://crispstrobe.github.io/crisp-diacritics/) ([Arabic](https://crispstrobe.github.io/crisp-diacritics/arabic.html) · [Hebrew](https://crispstrobe.github.io/crisp-diacritics/#hebrew) · [Greek](https://crispstrobe.github.io/crisp-diacritics/#greek))
- **Classical Arabic prose** · [Crisp Tashkeel Prose WOFF2](dist/CrispTashkeelProse.woff2) · [TTF](dist/CrispTashkeelProse.ttf)
- **Arabic verse** · [Crisp Arud WOFF2](dist/CrispArud.woff2) · [TTF](dist/CrispArud.ttf)
- **Biblical & Classical Hebrew (`Niqqud Noto`):** [`dist/NiqqudNoto.woff2`](dist/NiqqudNoto.woff2) (`2.46 MiB`) · [`dist/NiqqudNoto.ttf`](dist/NiqqudNoto.ttf) (`14.66 MiB`)
- **Ancient Greek (`Polytonic Gentium`):** [`dist/PolytonicGentium.woff2`](dist/PolytonicGentium.woff2) (`1.14 MiB`) · [`dist/PolytonicGentium.ttf`](dist/PolytonicGentium.ttf) (`7.38 MiB`)
- **Pure-Dart package (for editors, Flutter & CLI):** [`dart/`](dart/README.md) runs the exact same `GSUB` rules in Dart to write marks into Unicode text (Hebrew, Greek, and Arabic via Tashkeel Kitab), converts Latin-script Arabizi (`mar7aba` → `مرحبا`) and Greek Beta Code (`mh=nin` → `μῆνιν`) word by word, and includes keyboard layouts for Arabic, Persian, Hebrew, Greek, Syriac, and Coptic.

---

## What It Does (and Why)

Reading or typing vocalized Hebrew or polytonic Ancient Greek normally requires a specialized keyboard layout, a backend ML model, or heavily marked Unicode strings that complicate full-text search and diffs.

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

1. Download [`dist/NiqqudNoto.ttf`](dist/NiqqudNoto.ttf) and/or [`dist/PolytonicGentium.ttf`](dist/PolytonicGentium.ttf).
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
- **Flutter, CLI & Apps That Need Actual Unicode Marks:** Engines that cannot pick a `COLR` palette (or editors/pipelines that need real Unicode diacritics saved to disk/DOCX/Markdown) should use the pure-Dart package in [`dart/`](dart/README.md) (`dart run crisp_diacritics hebrew|greek|arabic|beta|latin ...`), which runs the exact same rules (including `ss03`–`ss08`, `--rules <path>`, `--strip-only <kinds>`, `--changes` JSON spans, and UTF-8 `-i`/`-o` file I/O) and returns word-by-word `TextChange` spans so rich formatting stays intact.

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

---

## New default-reading benchmarks · 26 December 2026 – 1 January 2027

The [paired report](dist/benchmark_defaults.json) lists the exact font hashes, edition hashes, sources, gains and losses for each work. We used HarfBuzz with default features on bare input and counted exact word matches. A single wrong mark loses the word. See the [breakdown by reading](PLAN.md#paired-reading-changes-grouped-by-prediction), the [Greek guard study](experiments/greek-guards/report.md) (`6.107 → 6.108`), the [Greek pitch-only error study](experiments/greek-pitch/report.md) (`GR-HQ-1`–`GR-HQ-6`, `6.108 → 6.113`), and the [Hebrew niqqud error study](experiments/hebrew-errors/report.md) (`HEB-HQ-1`–`HEB-HQ-3`, `2.008 → 2.010`).

| Sample | Scored words | Previous | Current | Net correct |
|---|---:|---:|---:|---:|
| Greek, ten additional works (6.105 → 6.113) | 151,369 | 145,807 (96.326%) | 146,085 (96.510%) | +278 |
| Hebrew, eight complete commentaries (2.006 → 2.010) | 372,258 | 326,841 (87.800%) | 328,402 (88.219%) | +1,561 |

**Greek 6.105 → 6.113.** We tested punctuation after οὐ, elision in ἆρ’ and conditional ᾖ (6.106; boundary-aware `ss08` in 6.107), moved modal `ἂν ᾖ` after `Pass 2B` next-bigrams in **6.108**, added obligatory partial-word phonological rules in **6.109**, added train-verified orthotone `ἔστι(ν)` triggers, exact-boundary relative `ὃ`/`οἳ`/`αἳ` rules (`Pass 4C-1`), and targeted `Pass 5B-0` space restoration in **6.110**, added `Pass 4B-2` word-final iota-subscript acute → circumflex (`Smyth §214/§216`), 11 retained-mark `typed_guard` forms, `εἶ` before strong punctuation (guarded against `..` ellipses), Smyth §187c elision retention, and uppercase-start `Τί`/`Τίς`/`Τίνα` in **6.111**, added Smyth §163/§176 long-final `-ᾳ`/`-ῃ`/`-ῳ` limitation (`Pass 4B-2b`/`4B-2c`), initial-diphthong double-breathing guard (`οἱῳ → οἵῳ`), and 13 retained-mark `typed_guard` forms in **6.112**, and fixed `Pass 4B-2a`/`4B-2d` earlier-accent and Smyth §183a paroxytone-enclitic edge cases plus 40 train-verified conflicting-breathing/iota-subscript/diaeresis `typed_guard` forms (`εἷς`, `αὐτῇ`, `αὑτῇ`, `ἑνί`, `οἵδε`, `ἠδέ`, `οὕς`, `αὗται`, `ἐρωτᾷ`, `ὅρῳ`, `κᾆτ`, etc.) in **6.113**. Across the ten [CrispFolio Vetera Novis texts](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/5548ba48f4e478774f2b653d4da217c8554c94e6) (Aristotle’s *De mundo*, *Politics* and *Rhetoric* and the Platonic *Alcibiades I*, *Hippias Major*, *Hipparchus*, *Hippias Minor*, *Menexenus*, *Minos* and *Theages*), 6.113 corrected 304 words and introduced 26 errors (`+278` net vs 6.105; `+0 / 0` bare vs 6.112, `+45 / 0` pitch-removed vs 6.112). We excluded sentences with unresolved combining marks after NFC or pitch removal. UD Perseus scored 93.24% exact (`93.61%` grave-agnostic) and PROIEL 96.39%.

**Hebrew 2.006 → 2.010.** Across [eight CC0 editions](https://huggingface.co/datasets/cstr/crispfolio-sources/commit/2e6d641fd030eb4ae9c2b1310571420bce3fb36f), 2.007–2.008 added construct forms (`לְשׁוֹן הַכָּתוּב`, `עַל מְנָת`, and six noun-construct `עִנְיַן`/`בְּעִנְיַן` rules without demonstrative `זה`). In **2.009** (`HEB-HQ-2`), we added `Pass 4H` phonological holam (`U+05B9`) restoration before shin dot (`U+05C1`) on non-mater consonants (fixing 48 literary-coalescence forms such as `משה` → `מֹשֶׁה`, `שלש` → `שָׁלֹשׁ`, `בשלשה` → `בִּשְׁלֹשָׁה`, `השלשים` → `הַשְּׁלֹשִׁים`, `לרכש` → `לִרְכֹּשׁ`, with `0` exceptions in WLC and full preservation of manual marks, abbreviations, and `ss01`–`ss06`) plus 10 zero-conflict rabbinic collocations (`+1,131 / −6`, `99.47%` precision). In **2.010** (`HEB-HQ-3`), we added 14 further training-verified zero-conflict rabbinic collocation families (`ויש מפרשים` → `מְפָרְשִׁים`, `והנכון בעיני` → `בְּעֵינַי`, `קאי על` → `קָאֵי`, `כמבאר למעלה` → `כַּמְבֹאָר`, `פרש הכתוב` → `פֵּרֵשׁ`, `דקדק`/`ודקדק לומר` → `דִּקְדֵּק`, `ספר הכתוב` → `סִפֵּר`, `משמע לן` → `מַשְׁמַע`, `שכר העולם` → `שְׂכַר`, `כפל לומר` → `כָּפַל`, `היינו דכתיב` → `הַיְינוּ`, `ויש דרש` → `דְּרָשׁ`, `טעם אמרו` → `אָמְרוֹ`, plus unambiguous `לְשׁוֹן`/`עִנְיַן`/`בְּעִנְיַן` constructs), adding **`+249 / 0`** (`100.00%` precision) on the 8 commentaries and `+51` exact / `+51` screened across the 86 Sefaria works with zero regressions anywhere (`2.008 → 2.010`: `+1,092` exact / `+1,046` screened across 86 works, `+2` net on 18 Mishnah tractates `ss06`).

| Commentary | Words | Corrected | Newly wrong |
|---|---:|---:|---:|
| Kli Yakar on Exodus | 80,407 | 490 | 4 |
| Or HaChaim on Leviticus | 80,641 | 701 | 5 |
| Radak on Genesis | 85,806 | 145 | 2 |
| Ramban on Genesis | 85,857 | 148 | 0 |
| Rashi on Amos | 3,698 | 2 | 0 |
| Rashi on Job | 19,075 | 15 | 1 |
| Rashi on Jonah | 725 | 1 | 0 |
| Sforno on Deuteronomy | 16,049 | 71 | 0 |
| **Total** | **372,258** | **1,573** | **12** |

The other seven Hebrew works and all ten Greek works were separate from rule development. Quotation and earlier training overlap remain possible. Both fonts retained 7,927/7,927 SBLGNT and 23,213/23,213 canonical WLC verses. Both scripture checks include training material.

### Arabic prose and verse

#### How we built the Arabic fonts

Both fonts build on [iEasyBooks’ Kitab fonts](third_party/README.md), which inspired this work. Your text renderer applies OpenType glyph substitutions as it draws the text. Neither font runs a neural network or learns from what you type. In the [playground](https://crispstrobe.github.io/crisp-diacritics/arabic.html#origins), you can switch to each original font and compare the same passage.

**Crisp Tashkeel Prose 0.200** suggests vowels for unvowelled Arabic prose. *Tashkīl* (تَشْكِيل) means adding diacritical marks. We started with [Tashkeel Kitab](https://github.com/ieasybooks/tashkeel-kitab/tree/813fc31dd3132eabd23ce709f4faeb1aaab9ff11), which already includes Quran phrase rules, Modern Standard Arabic word pairs, a lexicon and character patterns. Its builder also uses Tashkeela for less familiar words.

We learned **2,850 additional rules** by comparing the original font’s suggestions with the marks printed in source editions. For each word we counted readings with the preceding word, the following word, or both. For example, in **عن أبان بن** our font suggests **أَبَانِ** where the original suggests **أَبَانَ**. These suggestions depend on the wording and the edition.

| Source of our rules | Selection | Rules retained |
|---|---|---:|
| [Van Dyck Arabic Bible](https://ebible.org/Scriptures/arb-vd_vpl.zip), public domain | Split by whole book, at least five observations per context | 2,182 |
| Al-Māwardī’s *Adab al-dunyā wa-l-dīn* via [ClArTTS](https://huggingface.co/datasets/MBZUAI/ClArTTS) and al-Kulaynī’s *al-Kāfī*, vol. 8 via [Thaqalayn](https://thaqalayn.com/book/8), Arabic text under CC BY 4.0 | 126,314 words after filtering, at least four observations per context | 668 |

In both stages, a reading had to account for at least 95% of observations and match at least three more examples than the original font. **95% is a rule selection threshold.** See the [measured agreement](#what-the-trial-changes) for results on other texts. In the second stage we excluded sparsely marked rows, duplicates and rows matching evaluation text in full or over eight consecutive words.

We excluded proposed contexts found in Tanzil Simple to preserve the original Quran readings. This makes Tanzil a development control. The nine Tashkeela samples, *Ṣifāt al-šīʿa* and *Nahǧ al-balāġa* supplied no new rules. Earlier exposure in the original font is possible. We compiled the retained rules into OpenType with checks for existing marks. The browser’s editable export uses the selected font’s rules.

[Source credits](third_party/prose-credits.txt) · [First-stage training code](https://github.com/CrispStrobe/crisp-diacritics/blob/e0d98ed82d86bca8c9dfa2fb383b8293364ebc03/experiments/arabic-context/train_context.py) · [Prose inputs, filters and reproduction](https://github.com/CrispStrobe/crisp-diacritics/blob/e0d98ed82d86bca8c9dfa2fb383b8293364ebc03/experiments/arabic-context/prose.md#training-and-limitations)

**Crisp Arud 1.001** scans already vowelled verse. *ʿArūḍ* (عَرُوض) is the study of poetic metre. [Poetry Kitab](https://github.com/ieasybooks/poetry-kitab/tree/6327c2c298fcaf7532f68a24a09e4e28154637e0) encodes pronunciation as a rhythm pattern and compares it with the forms of 16 classical Arabic metres. A badge names the metre and a wave flags a possible break.

**Arud required no new training.** Our [font builder](scripts/build_arabic_font.py) copies the original asterisk delimiter behaviour to `#` in two substitution tables and gives the font a new family name and version. The [metre recognizer](third_party/poetry-kitab/scripts/arud_engine.py) is unchanged. The 20 Shawared poems tested separator handling. They overlap with iEasyBooks’ development material. Run `python scripts/build_arabic_font.py` from the repository root with fontTools and WOFF support to rebuild both formats without a corpus.

The [C++ verse inspector](arud/README.md) shows feet, competing metres and the rhythm position to check in near matches. Select **Inspect metre and feet** in the [verse playground](https://crispstrobe.github.io/crisp-diacritics/arabic.html#verse). All 754 lines returned identical native and browser results. Of 97 misses, 68 had the expected metre among the review suggestions. These remain outside the 657 exact matches.

On [540 further Shawared poems](arud/README.md#additional-poems-and-rhyme), the inspector matched the catalogue metre on 18,615 of 20,718 lines (89.85%). The playground suggests a possible rhyme consonant across lines. It returned 482 suggestions on 507 labelled poems, with 440 matching the catalogue.

#### Neural comparison

In the [Arabic playground](https://crispstrobe.github.io/crisp-diacritics/arabic.html), choose **Compare neural vowels** to run [Crisp Tashkeel Q8](https://huggingface.co/cstr/CrispTashkeel-GGUF/tree/78e7ed684af9add2dd2b4f2e60e8e5fd0ca88d77). The browser loads the WebAssembly runtime and a SHA-256-checked 3.08 MB model from this site only when requested. A worker runs the C++ ggml graph locally on up to 2,048 UTF-16 code units. The comparison preserves words with existing marks. The full-endings result appears separately from the original draft and the editable font export.

CrispStrobe trained two bidirectional LSTMs on 96,390 words of al-Māwardī and al-Kulaynī. On two held-out Thaqalayn volumes, Q8 matched 82,382 of 146,206 normalized marked words (56.35%) and the Prose font matched 78,172 (53.47%). Ichkil led on a smaller sample. These partial editions cannot validate every predicted vowel. Check any passage against its edition before citing it. See [training, evaluation and caveats](https://github.com/CrispStrobe/CrispEmbed/tree/feature/crisp-arabic/docs/validation/nlp/vowels) and [model and runtime credits](dist/vowel-credits.txt).

#### Offline correction and browser export

For offline use, the [Arabic contextual CLI](experiments/arabic-context/README.md) fits a compact final-vowel model once, then restores new UTF-8 copies with the local Prose font. The playground continues to use the font rules. Both protect partially pointed words. The CLI preserves original line endings and refuses to replace existing output files.

In the [three-work Arabic comparison](experiments/arabic-context/independent.md), offline correction raised normalized agreement from 76,255 to 77,223 of 145,557 marked words. Recovery of supplied positions rose from 336,190 to 338,494 of 405,399. These are edition matches on normalized input. Partial vocalization affects both measures.

The [selective ending experiment](experiments/arabic-context/selective.md) gained 85 normalized word matches over the CLI on those three works and two on 13 publisher texts. It lost 36 on six hadith samples. The CLI keeps the retained-ending model. [Tracing the regressions](experiments/arabic-context/calibration.md) showed that excluding kasra-to-sukūn substitutions would turn the 36-word loss into an 83-word gain. This is a post-hoc estimate.

On [additional editions](experiments/arabic-context/connecting.md), protecting kasra only before ال gained 58 normalized matches over the CLI in 81,223 marked words. Broad protection gained 30. All five al-Ṭūsī volumes improved under the narrower rule, but ten Van Dyck books declined. The rule remains experimental.

The [opt-in Arabic CLI](experiments/arabic-context/README.md#article-trial) now supports this rule. With [reader punctuation and spacing](experiments/arabic-context/hadith-reader.md), it raised whole-word agreement from 101,343 to 101,468 of 136,576 marked words across six hadith samples. The reserve gained 11 matches overall, with one loss in al-Tirmidhī. These samples were previously used for diagnosis. The default CLI and fonts are unchanged.

In the [additional prose check](experiments/arabic-context/prose-reader.md), the frozen trial gained 12 matches and lost two on 6,587 marked words from Ibn Qūlawayh. The other scored authors appeared in training or development. Ten unpointed tafsīrs passed preservation checks and supplied no accuracy labels.

On [three classical Tafsir Center commentaries](experiments/arabic-context/tafsir.md), the article trial matched 12,944 of 29,846 marked words, compared with 12,865 for upstream Kitab and 12,932 for the retained CLI. The trial gained 121 matches over Kitab outside explicit quotations and lost 42 inside. The editions vary in pointing density and the vocalization process is unverified.

The [optional quotation mode](experiments/arabic-context/README.md#quotation-trial) keeps Kitab inside paired quotations. On [fresh passages from those three commentaries](experiments/arabic-context/quotation.md), it matched 15,521 of 21,349 marked words, up 82 over the article trial and 178 over upstream Kitab. It still trailed Kitab by three matches in Ibn Kaṯīr.

On [605 additional hadith passages](experiments/arabic-context/dialogue.md), the article model matched 25,616 of 35,450 marked words. The new [bracket-only option](experiments/arabic-context/README.md#bracket-only-trial) matched 25,615, compared with 25,547 when routing all quotations to Kitab. Prefer the article model for reported speech.

On [132 multi-reader speech prompts](experiments/arabic-context/speech.md), the retained CLI recovered 94.7% of agreed internal positions and 72.6% of agreed final positions. The article trial matched one fewer whole word. The quotation modes now reset at form feeds, vertical tabs and Unicode next-line characters.

Seven apparent omissions were [fatḥatan placement differences](experiments/arabic-context/speech.md#where-the-final-vowel-errors-occur). Accepting either spelling raises final-position agreement from 199 to 206 of 274 without changing the model. The [optional CLI style](experiments/arabic-context/README.md#final-alif-style) places newly generated fatḥatan on alif.

The [connected-prose audit](experiments/arabic-context/kasra.md) found 4,598 plain final kasra predictions against 3,358 supplied across 14,646 labeled endings. A two-predictor correction gained 20 whole-word matches across six hadith collections but lost 13 in five volumes of al-Ṭūsī. The CLI keeps the existing rules.

[Weighting each local context equally](experiments/arabic-context/kasra-context.md) gave kasra precision / recall of 72.2% / 88.3% on al-Ṭūsī and 56.9% / 85.3% on Hadith API. Contexts containing name markers accounted for 11 of the 13 net word losses and 14 of the 20 gains before weighting.

The optional [name-chain rule](experiments/arabic-context/chain.md) raised whole-word agreement from 9,270 to 9,522 of 13,145 marked words on fresh passages from the same editions. It gained 247 matches on Hadith API and five on al-Ṭūsī, with no observed losses. Use `restore-chain` for offline experiments.

On [105 further name-chain controls](experiments/arabic-context/chain-controls.md), the broader rule gained 122 whole-word matches and lost two (9,343 marked words in targeted passages). All three spoiled supplied endings came from the preposition branch. The optional `restore-chain-reporting` mode skips that branch. On a separate reserve of 2,102 marked words it gained ten matches with no observed losses (12 supplied endings corrected, 97 other edits unscorable).

On [six further Tashkeela e-text witnesses](experiments/arabic-context/compound.md),
including al-Muḥallā and Kašf al-asrār, whole-word agreement on 69,035 marked
words was 44,516 upstream Kitab (64.48%), 44,652 Crisp Prose font (64.68%),
45,351 article CLI (65.69%) and 45,417 optional reporting-only CLI (65.79%).
The latter gains 901 matches over upstream and 66 over the article CLI.
The compound-name trial gains another 20 on this sample but spoils two
supplied endings on separate targeted controls, so remains evaluation-only.
The six witnesses are newly mirrored Tier B, not verified gold, and excluded
from correction training. No default change.

A [learned contextual case-ending classifier](experiments/arabic-context/case.md)
adds 429 whole-word matches on 33 separately screened source-family holdouts
(164,826 marked words): 102,610 for original Kitab, 103,146 Prose font,
105,607 reporting-only CLI and 106,036 for the learned arm. On seven Hadith API
collections alone, the new arm adds 370 over reporting-only and 2,469 over
Kitab (53,136 / 69,894). The 124 KB CPU-trained model is opt-in research for
hadith because some legal witnesses and scripture controls regress. Existing
defaults remain unchanged; no Tier B fit or threshold calibration.

The [small character encoder experiment](experiments/arabic-context/neural.md)
uses 44,791 observed endings from six Tier A authors. On a separately
screened reserve of 171,177 marked words (33 evidence-bearing inputs),
Kitab matched 108,831, Crisp Prose 109,407, reporting-only 112,290,
the previous case classifier 112,776 and the new high-confidence neural
diagnostic 112,698. The latter corrects 520 supplied endings and spoils
18 (92.2% known-edit precision), versus 1,016 and 298 for the previous
case classifier. Its 10,271 parameters occupy about 41 KB in raw float32.
No new policy passed the stricter development gate, so neither the
font nor the CLI default changes. Partially marked prose, including the
scholarly Galen edition, remains a weak accuracy reference.

The [wider morphology and transition-calibration experiment](experiments/arabic-context/morph.md)
fits 55,809 observed endings from eight authors. On a further screened
81,690 marked words, Kitab matches 47,652, Crisp Prose 47,986, the
reporting-only prior 48,929, the previous neural arm 49,026, and the
same-fit narrow, wider, agreement and transition diagnostics match
49,064, 49,075, 49,067 and 49,074 respectively. Agreement spoils only 12
supplied endings; the transition policy fails the separate-author
validation gate and scripture control. On a paired 3,255-word subsample,
the existing Q8 LSTM matches 1,846 words versus 1,985 for Crisp Prose
and 2,037 for the transition diagnostic. These are source-edition
matches, not certified full vocalization. Defaults remain unchanged.

The [hierarchical abstention and SadeedDiac-25 benchmark](experiments/arabic-context/hierarchical.md)
compares all 1,200 expert-reviewed paragraphs, 51,701 reader words and 224,976
positions (Tier B, evaluation only). Kitab, Crisp Prose, Q8 LSTM, reporting-only
and the wide encoder match 38,641, 38,670, 32,560, 38,826 and 38,866 words,
respectively. Strict position errors are 7.67%, 7.65%, 13.24%, 7.44% and
7.42%; these are reader metrics, not directly the official benchmark scores.
The new hierarchy has only one known edit across five independent validation
authors and fails promotion. No defaults change. Internal-vowel accuracy and
dense independently vocalized Tier A prose are the next priorities.

The [masked internal-vowel residual trial](experiments/arabic-context/internal.md)
fits 85,637 supplied comparable positions from eight Tier A authors. It
corrects 315 of 327 known calibration proposals but gains only three
internal positions on two new validation authors (60,362 words); the
promotion gate fails. On the full paired Sadeed benchmark, combining
the frozen wide ending with the internal policy matches 38,870/51,701
words (7.413% strict position errors), vs 38,641 for Kitab, 38,670 for
Crisp Prose and 32,560 for Q8. This adds only four exact words over the
previous wide ending and regresses some historical controls. No default
changes. Full internal/final error budget, direct source pins and speed
measurements are in the report.

The [shared masked word/context encoder and commentary review](experiments/arabic-context/sequence.md)
fits 121,341 comparable internal and final vowels from ten Tier A authors
(23,447 parameters). On 71,303 newly held-out reader words from al-Baġawī,
al-Ṭabarī and Aḥmad Šawqī, the earlier combined trial gains 37 exact
marked-word matches over reporting-only; the new raw high-confidence encoder
gains just two, and no calibrated transition qualifies. On Sadeed the new
diagnostic matches 38,823/51,701 words, below the earlier combined trial
(38,870). Defaults stay unchanged. A text-free review queue identifies
78 exact verse/segment anchors in two dense Tier A commentary sources;
blank positions are unknown until a human adjudicates them.

The [dense publisher-edited joint-mark trial](experiments/arabic-context/dense.md)
adds six densely vocalized historical-literature translations and three
partially marked Arabic literary/linguistic texts (131,964 words total).
Four fit translations supply 94,023 capped mark labels, including 15,313
heuristic long-vowel blank labels. On the full Sadeed comparison, the raw
joint .95 candidate matches 38,893/51,701 words (7.3795% strict position
errors), versus Kitab 38,641 (7.6666%), Crisp Prose 38,670 (7.6488%) and
the previous combined 38,870 (7.4128%). On the independently edited
Crane translation it gains 14 exact words over the previous combined;
on the 15 Global ASP stories it gains one. WikiNewsTruth, Our-Benchmark
and Quran controls regress, and no new calibrated transition qualifies.
This remains a research diagnostic; **no default change**. The highest
density acquisitions are modern translations, not classical Arabic
prose. The report ranks edition- and rights-verified acquisition leads.

The [pooled classical/dense joint trial](experiments/arabic-context/pooled.md)
adds independent scholarly medieval witnesses: four HumaReC Pauline
letters (Arabic/Greek/Latin, CC BY 4.0) and the CERES edition of
al-Samarqandī’s dialectical logic (Arabic/English, CC BY-SA 4.0, Tier B).
All 14 reading witnesses are independently byte-verified at [HF revision 28c0237](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/28c0237b6077a7f6321ed44fddd5b1fbfd0e802a) and available in CrispFolio; the five Arabic
witnesses are evaluation only (10,316 reader words, 15.12% marked).
On Sadeed the new raw joint .95 matches 34,623/51,701 words (9.9704%
strict position errors), versus the earlier raw joint .95 (38,893;
7.3795%) and combined candidate (38,870; 7.4128%). The pooled fit is
not promoted. A fail-closed deployment preflight rejects adding marks
at previously blank positions without independently verified absence
evidence and rejects transitions with fewer than half of attempted edits
annotated. This is a conservative safety guard, not a new accuracy claim.

The [observed-mark KEEP/replacement residual](experiments/arabic-context/residual.md)
reduces the pooled model's harmful insertions by design: 90,853 supervised
labels, 25,055 parameters, no edits at blank positions. On full Sadeed:

| Experimental arm | Exact words / 51,701 | Strict position error |
| --- | ---: | ---: |
| Original Tashkeel Kitab | 38,641 | 7.6666% |
| Crisp prose baseline | 38,670 | 7.6488% |
| Frozen combined | 38,870 | 7.4128% |
| Earlier dense raw .95 | 38,893 | 7.3795% |
| Pooled raw .95 | 34,623 | 9.9704% |
| Residual raw .95 | 38,862 | 7.4061% |
| Residual selected | 38,869 | 7.4132% |

The residual's selected transition fails independent per-domain regression
gates (Fadel and three classical controls); **no default change**. The font
and contextual candidates remain distinct; these scores are experimental,
not claims about the released font alone.

The [Arabic playground](https://crispstrobe.github.io/crisp-diacritics/arabic.html) now opens with the experimental **Crisp Tashkeel Prose** font. Select **Tashkeel Kitab · reference** for the original. The preview and editable export use the selected font’s rules. Switching between fonts preserves the latest editable copy per font and ending setting for the same draft. For Canvas readers that lose cross-word context, copy the editable Unicode result. The text then contains actual combining marks.

#### What the trial changes

On the same normalized input, exact source matches among words with at least one mark were as follows.

| Evaluation | Words | Tashkeel Kitab | Crisp Tashkeel Prose | Net |
|---|---:|---:|---:|---:|
| Nine Tashkeela samples | 73,240 | 47,579 | 48,616 | +1,037 |
| Ṣifāt al-šīʿa | 7,361 | 4,225 | 4,308 | +83 |
| Nahǧ al-balāġa | 65,836 | 33,791 | 33,869 | +78 |
| al-Māwardī, same-work test | 1,693 | 1,073 | 1,123 | +50 |
| Tanzil Simple, fixed control | 78,218 | 68,294 | 68,294 | 0 |

All nine Tashkeela samples improved, with 1,077 gains and 40 losses. In the 123-book check, only 28 additional positions matched out of 44,456 supplied marks. Editorial conventions vary, and upstream training overlap is unknown. The default Arabic rule pack in the standalone Dart package remains Tashkeel Kitab. See the [paired reports and reproduction steps](https://github.com/CrispStrobe/crisp-diacritics/blob/e0d98ed82d86bca8c9dfa2fb383b8293364ebc03/experiments/arabic-context/prose.md), [credits](third_party/prose-credits.txt) and [font licence](third_party/OFL-crisp-prose.txt).

#### Effect of spacing alone

The reference files are the original [Tashkeel Kitab at 813fc31](https://github.com/ieasybooks/tashkeel-kitab/tree/813fc31dd3132eabd23ce709f4faeb1aaab9ff11/dist). The two columns below compare input preparation with that same font. They measure the playground’s contribution on hadith. Upstream’s MSA, Tashkeela and Quran scores use other texts and cannot establish a relative gain here.

| Tashkeel Kitab · first 150 records each | Pointed words | Bare source | Cleaned spacing |
|---|---:|---:|---:|
| al-Dārimī | 11,943 | 8,228 | 8,360 |
| al-Nasāʾī | 8,287 | 5,881 | 6,016 |
| Ibn Mājah | 9,315 | 6,295 | 6,513 |
| **Total** | **29,545** | **69.06%** | **70.70%** |

Removing U+200F and collapsing horizontal spaces before shaping gained 485 exact matches on the [vocalized Open Hadith CSVs](https://github.com/mhashim6/Open-Hadith-Data/tree/1515f6cba21efed20d8916bf55acef1dffa0d2d5). Ignoring the last letter, matches rose from 24,954 to 25,103. The font binary was identical in both passes. The preview leaves the editor text intact.

**Poetry Kitab** scans already vowelled lines. On 754 complete lines from 20 [Shawared poems](https://github.com/ieasybooks/shawared/tree/2cd5c301df55b454d77713cd0a56a3fe32820b39), upstream gave a single correct metre badge and no error wave on 657 lines with three spaces, but zero with a spaced `#`. Our **Crisp Arud** fork obtained 657 with either separator. This measures separator handling. The corpus overlaps upstream development and carries noncommercial terms. Neither Arabic evaluation collection is redistributed here. The demo converts a spaced `#` to three spaces to avoid splitting the shaping run in browsers. [Per-source results](dist/benchmark_arabic.json).

## Verified End-to-End HarfBuzz Benchmarks

These evaluations shape the compiled TTFs with HarfBuzz. Scripture results measure reproduction of training editions. The other sets test generalization with the caveats below. The [Hebrew](dist/benchmark_hebrew.json) and [Greek](dist/benchmark_greek.json) reports include timings, which depend on machine and load.

### 1. Biblical & Classical Hebrew — Niqqud Noto 2.010

Built on [Noto Serif Hebrew](base/OFL-notoserifhebrew.txt) (SIL OFL 1.1) with 447,245 compiled rule entries, 125 lookups and 1,067 glyphs. The lexicon combines Tanakh, rabbinic, literary and modern Hebrew. The reduced comparison ignores dagesh except dots on vav.

| Corpus | Words | Exact letters | Exact words | Words, reduced |
|---|---:|---:|---:|---:|
| WLC Tanakh | 305,517 | 99.9996% | 99.9984% | — |
| Modern Hebrew | 20,694 | 93.45% | 83.69% | 84.90% |
| Classical and rabbinic Hebrew | 166,292 | 93.33% | 83.02% | 87.69% |
| Dicta | 5,798 | 90.62% | 76.13% | 77.44% |

Against 2.008, exact words rose on all three held-out sets (`+0.02` on classical Hebrew, `+0.01` on modern Hebrew, `+0.10` on Dicta), `+1,374` net across the eight CC0 commentaries (`+249 / 0` over 2.009), `+1,092` net across the 86 Sefaria works (`+1,046` screened; `+51` exact / `+51` screened over 2.009 with `0` regressed works), and `+2` net across the 18 Mishnah tractates (`ss06`). The font reproduced all 23,213 canonical WLC verses and 23,208 individual printed instances. Five instances have identical consonants but different readings. In a separate consistency check, replacing eligible spaces with U+2010 or U+2011 preserved the readings of all 287 test passages for each hyphen, up from 106 on `6e77804`.

Earlier evaluations of Project Ben-Yehuda and Sefaria were not repeated for this build.

- Held-out Project Ben-Yehuda authors (154,925 pointed words) scored 81.23% exact and 84.41% non-conflicting.
- In 715 partly pointed Project Ben-Yehuda works (`160,576` pointed words), `73.67%` of words do not conflict with the human pointing (up from `68.79%` before literary Hebrew training).
- In 77 unpointed Rabbinic works from Sefaria, the lexicon knows `95.6%` of the words of the Tosefta, `95.8%` of the Midrashim and `95.6%` of codes, minor tractates and philosophy. The rest is pointed by its letters and endings, which often goes wrong.
- Training passages sharing 5 consecutive words with any held-out test passage are removed from training (`19%` of classical, `1.7%` of literary, and `197` modern segments) to prevent cross-collection leakage.

### 2. Ancient Greek — Polytonic Gentium 6.113

Use [Complete bare words only](https://crispstrobe.github.io/crisp-diacritics/#greek?flags=bare&text=ἁ%20ἀγαθος%2C%20ανθρωπος) when transcribing a mixed edition. For example, `ἁ ἀγαθος, ανθρωπος` becomes `ἁ ἀγαθος, ἄνθρωπος`. The default still restores missing pitch. The guard recognizes precomposed marked vowels and rho after shaping normalization. It does not recognize every standalone combining mark. Unmarked words adjacent to protected words can still acquire accents.

**What changed in 6.105–6.113.** In bare-only mode (`ss08`), 6.105 kept diagram labels such as `τῷ Ζ Η Θ Ι` intact and distinguished `ἕνεκά του` (preceding double accent) from `περὶ του` → `περὶ τοῦ`. [Try the two readings](https://crispstrobe.github.io/crisp-diacritics/#greek?flags=bare&text=ἕνεκά%20του%2C%20περὶ%20του). In **6.107**, protected words expose their word-start/word-end boundaries to adjacent bare words so neighboring bigrams, enclitic checks, and live acute-to-grave conversion still fire. In **6.108**, modal `ἂν ᾖ` runs after `Pass 2B` next-bigrams (`+60` net across 91 Greek works; [`experiments/greek-guards/report.md`](experiments/greek-guards/report.md)). In **6.109**, partial-word pitch recovery added obligatory Ancient Greek phonological rules (`+2,630 / −135`, `95.12%` precision). In **6.110**, train-verified `GR-HQ-3` rules added orthotone `ἔστι(ν)` triggers, exact-boundary relative `ὃ`/`οἳ`/`αἳ` rules (`Pass 4C-1`), and targeted `Pass 5B-0` space restoration (`+1,089 / −31`, `97.23%` precision). In **6.111**, train-verified `GR-HQ-4` rules added `Pass 4B-2` word-final iota-subscript acute → circumflex (`Smyth §214/§216`), 11 retained-mark `typed_guard` forms, `εἶ` before strong punctuation (guarded against `..` ellipses), `Pass 4D` Smyth §187c elision retention, and uppercase-start `Τί`/`Τίς`/`Τίνα` (`+1,141 / −5`, `99.56%` precision). In **6.112**, train-verified `GR-HQ-5` rules added Smyth §163/§176 long-final `-ᾳ`/`-ῃ`/`-ῳ` limitation (`Pass 4B-2b`/`4B-2c`), initial-diphthong double-breathing guard (`οἱῳ → οἵῳ`), and 13 further retained-mark `typed_guard` forms (`+268 / −14`, `95.04%` precision). In **6.113**, train-verified `GR-HQ-6` rules fix `Pass 4B-2a` earlier-accent protection across `ρ` (with a 1-rule post-pass `πρῴ`/`Πρῴ` restore), add `Pass 4B-2d` (Smyth §183a stale final enclitic-throwback drop after a penult acute: `ἑτερᾳ τε → ἑτέρᾳ τε`, `ἐνεργειᾳ ἐστιν → ἐνεργείᾳ ἐστιν`), and add 40 train-verified (`99.7%–100.0%` purity) conflicting-breathing/iota-subscript/diaeresis forms to `typed_guard` (`εἷς`, `αὐτῇ`, `αὑτῇ`, `ἑνί`, `οἵδε`, `ἠδέ`, `οὕς`, `αὗται`, `κᾆτ`, `ἐρωτᾷ`, `ἀπαντᾷ`, `ὅρῳ`, `εὑρεθῇ`, `αἴρει`/`αἱρεῖ`, `ἐᾷς`/`ἐᾷν`, etc.: **`+119 / −1`**, **`99.17%`** pitch-only precision across 37 editions, **`+219`** partial-subset gains across 57 works, **0** regressions across SBLGNT, UD Perseus/PROIEL, and 40 `ss08` intact editions; [`experiments/greek-pitch/report.md`](experiments/greek-pitch/report.md)).

| [Intact editions](dist/benchmark_greek_intact.json) | Words | Already marked | Changes, default | Changes, ss08 6.104 | Changes, ss08 6.113 |
|---|---:|---:|---:|---:|---:|
| [20 development readings](https://crispstrobe.github.io/crisp-diacritics/#greek?works=development) | 253,576 | 243,379 | 374 | 85 | 65 |
| [10 earlier comparisons](https://crispstrobe.github.io/crisp-diacritics/#greek?works=intact) | 219,138 | 211,535 | 325 | 67 | 48 |
| [10 fresh readings](https://crispstrobe.github.io/crisp-diacritics/#greek?works=fresh) | 241,871 | 230,591 | 292 | 62 | 31 |
| **40 readings** | **714,585** | **685,505** | **991** | **214** | **144** |

Across all 40 readings, `ss08` in 6.113 matched 70 more words than 6.104 with **0** regressions and **0** already marked words changed. Fewer changes mean closer agreement with the source. These figures do not measure recovery from bare input.

The first 30 texts informed the rules. The fresh comparison includes *Prior Analytics*, *Meteorology*, *On Indivisible Lines*, Ammonius on *De interpretatione* and six Platonic dialogues. We used these ten to check the candidate before correcting a label-sequence regression in the earlier texts. Their totals were unchanged by that correction. Older training data may overlap.

**Masked controls on the ten fresh texts.** `ss08` in 6.113 preserved **3,249/3,249 (100%)** recovery of `τοῦ` after stripping that form, and raised recovery of stripped isolated marked capitals (`Ἡ Ὁ Ὦ Ἢ Ἤ`) from **24/60 (40.0%)** in 6.104/6.106 to **58/60 (96.67%)** (+34). Each control strips one class at a time and retains surrounding text.

**Browser export in 6.105.** The Dart web build agreed with HarfBuzz on 1,000/1,000 inputs in ss08 mode after NFC normalization. We sampled 25 passages per fresh work and tested each intact, with pitch removed, in decomposed form and without marks. This measures agreement between implementations, independent of whether the reading is correct.

The [pinned CrispFolio sources](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/5548ba48f4e478774f2b653d4da217c8554c94e6) are evaluation inputs only. The report records paths, rights labels and SHA-256 digests. To repeat the comparison, run the following after installing the evaluation dependencies.

```sh
git show d55f00b:dist/PolytonicGentium.ttf > /tmp/PolytonicGentium-6.104.ttf
python scripts/audit_greek_editions.py --baseline /tmp/PolytonicGentium-6.104.ttf --download --jobs 2
```

Built on [Gentium Plus](base/OFL-gentiumplus.txt) (SIL OFL 1.1) with 160,314 rule entries, 196 lookups and 6,919 glyphs. Training includes the SBLGNT, Byzantine New Testament, Swete Septuagint, Perseus and Universal Dependencies. The reduced comparison ignores pitch accents.

| Bare input | Words | Exact letters | Exact words | Words, reduced |
|---|---:|---:|---:|---:|
| SBLGNT (all 7,927 verses exact) | 137,554 | 100% | 100% | — |
| UD PROIEL (Herodotus) | 13,314 | 99.13% | 96.39% | 99.18% |
| UD Perseus (Athenaeus) | 18,599 | 98.36% | 93.24% | 97.99% |
| Perseus held-out works | 62,555 | 98.69% | 94.40% | 98.61% |

#### Completing partially marked Greek

We removed acute, grave and circumflex accents from the reference, leaving breathings, diaereses and iota subscripts in place. Scores count exact whole words. The comparison uses the previous font from `6e77804`. Clement of Alexandria ([Patrologia Graeca 9](https://github.com/clement315/Patrologiae-Graecae-Patris-Migne/tree/7f6462d77cbb67756fee7e4bb5bbf5ea41ce65c5/texts/PG009), clement315, CC BY 4.0) is outside the training set. Examples were inspected during development.

| Input after removing pitch | Words scored | 6e77804 | 6.103 |
|---|---:|---:|---:|
| Clement, all words marked in the reference | 106,174 | 75.656% | 92.830% |
| Clement, words with both a retained mark and a missing pitch accent | 36,301 | 39.798% | 90.306% |
| Herodotus, all test words | 13,314 | 76.28% | 96.19% |
| Athenaeus, all test words | 18,599 | 76.31% | 93.74% |
| SBLGNT, all words | 137,554 | 77.75% | 99.22% |

Across the 106,174 marked Clement words, 18,566 readings improved and 332 regressed. No supplied marks were lost on the 45,656 words retaining them. With **all** marks removed, 6.103 scored 97,219/106,174 (91.566%), nine more than the baseline. With the already accented Athenaeus text, three fewer words matched exactly (18,514 vs 18,517). Inspect proposed completions before adopting them in an edition.

Earlier Byzantine NT measurements (140,366 words in training) gave 97.05% exact verses and 99.80% exact words.

- On the unpunctuated, lowercase Byzantine edition, `67.76%` of verses are exact by default, rising to `94.13%` with `ss06` (comparing graves as acutes). In five other editions without punctuation or accents (Antoniades, Elzevir, Scrivener, Stephens, Westcott–Hort), `99.87–99.96%` of the words that have a counterpart in the accented texts are right with `ss06`.

---

## Results by work

The playground lists [57 Greek readings](https://crispstrobe.github.io/crisp-diacritics/#greek?works=overview) and [86 Hebrew texts](https://crispstrobe.github.io/crisp-diacritics/#hebrew?works=overview). Choose a collection, filter by title and follow the work link to the source. Comparisons weight each word equally.

### Greek

| Author or edition | Readings | Words | Bare | Pitch removed | Partial subset, 6.102 → 6.113 |
|---|---:|---:|---:|---:|---:|
| Plato | 15 | 283,429 | 96.07% | 96.91% | 87.06% → 95.84% |
| Aristotle | 13 | 331,837 | 95.92% | 96.87% | 86.21% → 95.35% |
| Pseudo-Dionysius | 3 | 36,437 | 90.49% | 91.91% | 83.41% → 87.59% |
| Proclus | 3 | 216,873 | 92.62% | 93.77% | 87.80% → 92.29% |
| Swete, apocrypha and related texts | 16 | 104,324 | 94.94% | 95.72% | 93.24% → 95.02% |
| Other Greek prose | 7 | 86,343 | 96.10% | 96.78% | 90.41% → 96.03% |

Across 1,059,243 words, bare input yielded 1,006,434 matches, 2,946 more than 6.102 (+0 vs 6.112). Removing only pitch yielded 1,016,394 matches, up from 988,948 in 6.102 (+217 over 6.112). Among the 380,942 words with both a retained mark and a missing pitch accent, 360,756 matched (94.70%), up from 333,987 in 6.102 (+219 over 6.112). There were 0 conflicts on 466,196 words retaining marks.

We set aside [20 additional works](https://crispstrobe.github.io/crisp-diacritics/#greek?works=readers) for the comparison with 6.102. The [report](dist/benchmark_greek_readers.json) covers seven Plato dialogues, six Aristotle works and texts attributed to Albinus, Alcinous, Ammonius, Dexippus, Macarius, Plutarch and Porphyry. Of 91,133 partially marked words, 87,127 matched, up from 79,718 in 6.102 (87.47% → 95.60%, +56 over 6.112). Bare input gained 745 matches in 253,576 words (+0 vs 6.112). Original model training may overlap these works. Six CC BY-SA Vetera Novis texts were used for evaluation only.

The evaluation counts breathings, diaeresis, subscript and pitch, including words with no marks. Multi-letter capitals and vowel quantity are outside the comparison. Fifteen sentences with residual combining characters after NFC were excluded. The Vetera Novis comparison reads Greek edition paragraphs and omits headings and notes.

- The Plato and Aristotle Readers supply the Greek texts via CrispFolio. Several works also occur in the reconstructed Perseus training list. Four Aristotle works without a listed training counterpart scored 95.38% from bare input across 92,633 words. Plato’s *Laches* falls in the reconstructed work split and scored 94.88%. The original training revisions are unknown.
- The [Dionysius and Proclus report](dist/benchmark_greek_tei.json) covers the Vetera Novis texts of *Mystical Theology*, *Divine Names*, *Celestial Hierarchy*, *Elements of Theology* and the *Cratylus* commentary. The [other Greek readings](dist/benchmark_greek_works.json) include Proclus on the *Republic* (Kroll, University of Leipzig via First1KGreek). No corresponding training works were identified for these authors. Quotations can overlap.
- Swete was used in training. The 16 readings include two versions each of Susanna and Bel and the Dragon. Rights labels and upstream URLs are in the reports. No First1K or Swete source text is redistributed.

A separate [Vetera Novis Greek commentary stress panel](experiments/greek-vetera-commentaries.json)
covers 20 editions (101,435 scored words, 4,975 sentences selected at
evenly spaced positions; five sentences / 160 estimated tokens excluded
by the existing NFC parser). Comparing 6.102 with current 6.106:

| Greek commentary test | 6.102 | 6.106 |
| --- | ---: | ---: |
| Bare exact | 96,883 / 101,435 (95.51%) | 96,961 / 101,435 (95.59%) |
| Pitch removed exact | 95,733 / 101,435 (94.38%) | 97,060 / 101,435 (95.69%) |
| Retained marks + missing pitch | 31,135 / 34,991 (88.98%) | 32,460 / 34,991 (92.77%) |
| Supplied mark conflicts | 0 / 44,026 | 0 / 44,026 |

Every work is non-decreasing for bare and retained-mark subset exactness.
The source registry pins each edition and licence. These editions are
often corrected First1K Greek; potential overlap with training and earlier
evaluation means this is **not independent gold**. No text was used to fit
or alter the font. Reproduce with `scripts/eval_greek_vetera_commentaries.py`
and CrispFolio's commentary registry.

### Hebrew

**Rashi on the Torah.** On [five commentary volumes](PLAN.md#hebrew-cross-check-on-rashi) with 128,711 pointed words, Niqqud Noto 2.006 restored 107,743 exactly (83.71%) by default and 105,381 (81.87%) with the Mishnah option. Default pointing won in all five volumes. This separate edition check has no training-overlap screen. It counts words with at least two letters and a supplied mark.

| Edition group | Marked words | Exact words | After five-word overlap screening |
|---|---:|---:|---:|
| Kaufmann Mishnah, 61 tractates, default | 180,705 | 78.25% | 76.94% |
| Pirkei DeRabbi Eliezer and Sifrei Devarim | 113,914 | 89.62% | 88.72% |
| Medieval Hebrew, six works | 352,303 | 86.73% | 85.86% |
| Mesillat Yesharim | 30,234 | 87.55% | 86.92% |
| Bnei Machshava Tova and Mei HaShiloach | 188,492 | 86.61% | 85.96% |
| Wisdom of Solomon, Warsaw 1885 | 5,982 | 82.11% | 82.13% |
| Pesach Haggadah, including Aramaic passages | 5,459 | 84.34% | 78.74% |

**[Mishnah readings](https://crispstrobe.github.io/crisp-diacritics/#hebrew?works=kaufmann)** uses 2,643 rules derived from 43 public-domain tractates in Dan Be’eri’s edition based on the Kaufmann manuscript. We reserved 18 other tractates for this [comparison](dist/benchmark_mishnah.json). Exact matches rose in all 18, from 40,566 to 43,921 of 51,565 marked words (78.67% → 85.18%) with `ss06`. After overlap screening, agreement rose from 77.26% to 84.29%. The default in 2.005 had 40,473 matches (78.49%). Use the option specifically for this tradition. Bible measurements use the default.

The [21 pointed Hebrew editions in CrispFolio](https://huggingface.co/datasets/cstr/crispfolio-sources/commit/2e6d641fd030eb4ae9c2b1310571420bce3fb36f) include the eight commentaries above. We keep those separate from the older edition groups.

Scores compare all normalized niqqud on eligible reference words with at least one mark. Single letters and recognized abbreviations are excluded. The [Hebrew report](dist/benchmark_hebrew_works.json) records the version, licence, hash and counts for each edition. The two Kaufmann files for Ta’anit and Pirkei Avot reported an unknown licence and were excluded. The screen removes words in matching five-word runs against the WLC and non-literary training candidates. It cannot catch shorter phrases, literary overlap or hand-built rules. Editorial pointing conventions also affect scores.

Judah ibn Tibbon’s translation of *Duties of the Heart* scored 85.20% on 80,713 marked words. Samuel ibn Tibbon’s *Guide for the Perplexed* is almost entirely unpointed. In known-words-only mode the font supplied some pointing to 123,886 of 130,072 eligible words (95.24%). The [six medieval texts](https://crispstrobe.github.io/crisp-diacritics/#hebrew?works=medieval_unpointed) and [six Midrash works](https://crispstrobe.github.io/crisp-diacritics/#hebrew?works=midrash_unpointed) measure coverage only. These texts previously informed spelling improvements.

### Reproduce the comparisons

Use the previous release as the baseline for the 18 paired comparisons. The downloader checks each file against the report before scoring.

```sh
mkdir -p data/previous
for family in NiqqudNoto PolytonicGentium; do
  git show "34b573f:dist/$family.ttf" > "data/previous/$family.ttf"
done
python scripts/compare_defaults.py --baseline data/previous --download greek
python scripts/compare_defaults.py --baseline data/previous --download hebrew
```


Use the Python dependencies below. Greek references are downloaded individually. The Hebrew overlap screen also uses the prepared WLC TSV and the pinned `hebrew_diacritized` checkout. The evaluators verify cached file hashes and fail on changed source data. Keep the published reports in place when rerunning Hebrew and the additional Greek readers. Their source records serve as download manifests.

```sh
mkdir -p data
git show 22dc600:dist/PolytonicGentium.ttf > data/old-grc.ttf
python scripts/eval_greek_works.py --download --jobs 3 --baseline data/old-grc.ttf > data/greek-works.json
python scripts/eval_greek_tei.py --download --baseline data/old-grc.ttf > data/greek-tei.json
python scripts/eval_greek_readers.py --download --jobs 3 --baseline data/old-grc.ttf > data/greek-readers.json
python scripts/eval_greek_guards.py --json experiments/greek-guards/report.json --md experiments/greek-guards/report.md
python scripts/eval_greek_pitch_errors.py --jobs 4 --json experiments/greek-pitch/report.json --md experiments/greek-pitch/report.md
python scripts/eval_hebrew_works.py --download --out data/hebrew-works.json
python scripts/eval_hebrew_works.py --mishnah --out data/mishnah.json
python scripts/eval_hebrew_works.py --only mishnah-kelim --top 8 --out data/kelim.json
python scripts/eval_hebrew_errors.py --json experiments/hebrew-errors/report.json --md experiments/hebrew-errors/report.md
```

**Greek pitch-only error breakdown (`GR-HQ-1`–`GR-HQ-6`).** Across 37 Greek editions (516,553 scored words; 181,377 words retaining non-pitch marks and needing pitch recovery; **0** supplied-mark conflicts on 221,443 words), `Polytonic Gentium 6.113` reaches `95.569%` bare exact, `96.433%` pitch-removed exact (`+0.023%` over `6.112`, `+0.974%` over `6.108`), and `94.870%` on the retained-mark subset (`172,072 / 181,377`, up from `94.805%` in `6.112`, `94.665%` in `6.111`, `94.054%` in `6.110`, `93.708%` in `6.109`, and `92.272%` in `6.108`; `6.112 → 6.113` **`+119` gains vs `1` loss = `99.17%` precision**). Of the `18,424` remaining pitch-removed mismatches (down from `18,542` in `6.112` and `23,459` in `6.108`), `41.3%` are missing pitch accents (`31.9%` in enclitic contexts), `22.8%` wrong syllable, `12.1%` grave-vs-acute only, `9.2%` non-pitch differences on bare words, `6.3%` acute-vs-circumflex, `4.1%` enclitic double-accent, and `4.1%` spurious pitch; see [`experiments/greek-pitch/report.md`](experiments/greek-pitch/report.md).

**Hebrew niqqud error breakdown (`HEB-HQ-1`–`HEB-HQ-3`).** Across 11 Hebrew evaluation sources (564,208 pointed words: 8 CC0 Sefaria commentaries plus held-out classical, modern, and Dicta sets), `Niqqud Noto 2.010` reaches `86.426%` exact (`+0.248%` over `2.008`, cutting mismatches from `77,986 → 76,585`, `−1,401`), `88.745%` reduced (`ss01`), `94.263%` exact letters, and `88.526%` on `ss03` in-vocabulary words (`3.11%` OOV rate), improving every corpus group (`commentaries_8` `87.850% → 88.219%`, `classical_test` `83.035% → 83.046%`, `modern_test` `83.883% → 83.898%`, `dicta_test` `76.558% → 76.665%`). Across the `76,585` remaining word mismatches, `81.9%` (`62,724`) are in-vocabulary (`ss03`-known) words and `18.1%` (`13,861`) are OOV; by primary category, `66.8%` are stem/homograph differences, `17.1%` dagesh-only, `7.3%` kamatz/patach-only, `5.6%` proclitic prefix-only, `1.2%` suffix-only, `1.3%` tzere/segol-only, and `0.6%` shin/sin-only; see [`experiments/hebrew-errors/report.md`](experiments/hebrew-errors/report.md).

## Known Limits

- **Narrow context:** The fonts resolve homographs using neighboring words (not full-sentence syntax). In rabbinic or modern Hebrew roughly 1 word in 4–6 still has at least one wrong or missing mark; in unseen Classical Greek roughly 1 word in 20. Proofread before publishing, or override ambiguous letters inline by typing a mark directly.
- **No separate Hebrew dev split:** The mixing weights across Hebrew corpora were chosen from a handful of settings against the held-out sets above, so those scores are slightly optimistic.
- **Aramaic (Talmud, Targum):** Pointed like Hebrew where the corpora lack an example.
- **Sentence-level Hebrew homographs** (`את` *you* vs. object marker, `אל`, `עם`, `דבר`) need a neural model rather than fixed-window font rules. See [`PLAN.md`](PLAN.md) for detailed corpus audits and open work.

---

## Rebuild, Test & Export Locally

To rebuild these versions from the frozen learned rules without fetching the training corpora, install the Python tools below and run the following in a clone with the history of `6e77804`. The scripts check the input hashes and recompile contextual logic, stylistic sets and palettes from source.

```sh
git show 6e77804:dist/NiqqudNoto.ttf > /tmp/previous-hebrew.ttf
git show 6e77804:dist/PolytonicGentium.ttf > /tmp/previous-greek.ttf
.venv/bin/python scripts/rebuild_hebrew_font.py /tmp/previous-hebrew.ttf
.venv/bin/python scripts/build_arabic_font.py
.venv/bin/python scripts/rebuild_greek_font.py /tmp/previous-greek.ttf
.venv/bin/python scripts/export_dart_rules.py --no-fixtures
```

The Mishnah feature uses `scripts/mishnah_rules.tsv`. To regenerate this file separately, run `python scripts/derive_mishnah.py /tmp/previous-hebrew.ttf --download`. This step only reads the 43 development tractates. The frozen builds used fontTools 4.61.1, Brotli 1.2.1 and uharfbuzz 0.57.0.

For full training and evaluation, use the commands below. The browser tests need Chrome or Chromium on the path (or set `CHROME_BIN`).

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python "fonttools[woff]" uharfbuzz brotli playwright

# Download open-licensed Hebrew & Greek corpora into data/ (gitignored)
./scripts/fetch_corpora.sh

# Biblical & Classical Hebrew (Niqqud Noto)
.venv/bin/python scripts/prepare_hebrew_data.py
.venv/bin/python scripts/derive_full_spellings.py  # points מקודשת by מְקֻדֶּשֶׁת; the result is in the repository
.venv/bin/python scripts/build_hebrew_font.py
.venv/bin/python scripts/eval_hebrew_font.py

# Ancient Greek (Polytonic Gentium)
.venv/bin/python scripts/prepare_greek_data.py
.venv/bin/python scripts/build_greek_font.py
.venv/bin/python scripts/eval_greek_font.py

# Corpus evaluations at pinned commits (Byzantine NT, Project Ben-Yehuda, Rabbinic works from Sefaria)
.venv/bin/python scripts/eval_corpora.py greek
.venv/bin/python scripts/eval_corpora.py greek-editions --features ss06
.venv/bin/python scripts/eval_corpora.py fathers
git show 6e77804:dist/PolytonicGentium.ttf > data/old-grc.ttf
.venv/bin/python scripts/eval_greek_partial.py --baseline data/old-grc.ttf
.venv/bin/python scripts/eval_greek_variants.py
.venv/bin/python scripts/eval_greek_variants.py --sentences data/greek_ud_proiel_test.txt
.venv/bin/python scripts/eval_greek_variants.py --sentences data/greek_ud_perseus_test.txt
# Repeat the variants commands with --font data/old-grc.ttf to compare.
.venv/bin/python scripts/eval_corpora.py hebrew
.venv/bin/python scripts/eval_corpora.py rabbinic

# Export rules for the Dart package & run Dart tests
.venv/bin/python scripts/export_dart_rules.py --no-fixtures
(cd dart && dart pub get && dart analyze --fatal-infos && dart test)

# Build and test the site and fonts (no corpora needed)
npm run build
node --test tests/*.test.mjs
.venv/bin/python -m unittest discover -s tests -v
```

---

## License

- **Code, build/eval scripts, Dart package, and playground:** MIT (see [`LICENSE`](LICENSE) and [`dart/LICENSE`](dart/LICENSE)).
- **Font outlines (`CrispArud.*`, `NiqqudNoto.*`, `PolytonicGentium.*`, `base/NotoSerifHebrew.ttf`, `base/GentiumPlus-Regular.ttf`):** SIL Open Font License 1.1.
- **Corpora:** WLC / OSHB (Public Domain / CC BY 4.0), SBLGNT (CC BY 4.0), Swete LXX (MIT), Perseus `canonical-greekLit` (CC BY-SA 4.0), Universal Dependencies Ancient Greek, Byzantine New Testament of Robinson & Pierpont ([byztxt](https://github.com/byztxt/byzantine-majority-text), Public Domain), *Patrologia Graeca* 9 in the transcription of [clement315](https://github.com/clement315/Patrologiae-Graecae-Patris-Migne) (CC BY 4.0, for measuring only), Project Ben-Yehuda ([public_domain_dump](https://github.com/projectbenyehuda/public_domain_dump)), and `elazarg/hebrew_diacritized`. For the Arabic lexicon see [`dart/README.md`](dart/README.md).
- **Third-party fonts in `third_party/`:** Tashkeel Kitab and Poetry Kitab by ieasybooks (SIL OFL 1.1), see [`third_party/README.md`](third_party/README.md).
