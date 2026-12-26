# Crisp Diacritics

**Pure-OpenType fonts that automatically add Biblical Hebrew niqqud and Ancient Greek polytonic diacritics live as you type — zero JavaScript, zero server, zero text mutation — plus a pure-Dart package that writes the same marks (and Arabic via Tashkeel Kitab) directly into text.**

Inspired by [Tashkeel Kitab](https://github.com/ieasybooks/tashkeel-kitab).

- **Live playground:** [crispstrobe.github.io/crisp-diacritics](https://crispstrobe.github.io/crisp-diacritics/) ([Hebrew](https://crispstrobe.github.io/crisp-diacritics/#hebrew) · [Greek](https://crispstrobe.github.io/crisp-diacritics/#greek))
- **Biblical & Classical Hebrew (`Niqqud Noto`):** [`dist/NiqqudNoto.woff2`](dist/NiqqudNoto.woff2) (`2.63 MB`) · [`dist/NiqqudNoto.ttf`](dist/NiqqudNoto.ttf) (`14.7 MB`)
- **Ancient Greek (`Polytonic Gentium`):** [`dist/PolytonicGentium.woff2`](dist/PolytonicGentium.woff2) (`1.19 MB`) · [`dist/PolytonicGentium.ttf`](dist/PolytonicGentium.ttf) (`7.28 MB`)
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
- **Works anywhere OpenType shaping runs** — browsers, `<textarea>` inputs, desktop editors, Anki cards, Obsidian notes, and XeLaTeX/LuaLaTeX PDFs.
- **Zero JavaScript & zero server** — works 100% offline with zero network calls.
- **Zero text mutation** — underlying search indices, databases, diffs, and copy/paste remain clean plain text.
- **Writing-aid color palettes (`COLR`/`CPAL`)** — auto-added marks render in soft blue by default (palette `0`) so nobody mistakes them for an edition's own pointing, while manually typed marks keep the text color. Switch to palette `1` (black) or `2` (white) for classic monochrome print/reading.
- **Manual marks always win** — typing a mark on a letter (e.g., `בַראשית` or `שׂרה` or `ανθρώπου`) preserves your mark untouched while the font still completes what is missing (`בַרֵאשִׁית`, `שָׂרָה`, `ἀνθρώπου`).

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
   0 = Writing-Aid Blue (default), 1 = Black Ink, 2 = Dark-Mode White, 3 = Amber, 4 = Emerald */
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

All Hebrew sets (`ss01`–`ss05`) can be combined (for example `font-feature-settings: "ss03" 1, "ss04" 1;` for known words only + bare Tetragrammaton):

| Font | Feature | Effect |
|---|---|---|
| **Niqqud Noto** | *(default `ccmp`)* | Full Biblical, Classical, Rabbinic & Modern Hebrew niqqud |
| **Niqqud Noto** | `ss01` | Vowels & shin/sin dots only (hides consonant dagesh/mappiq; keeps vav *shuruq* `וּ`) |
| **Niqqud Noto** | `ss02` | Hide all niqqud (raw consonantal Hebrew) |
| **Niqqud Noto** | `ss03` | Known lexicon words only — unseen names and loanwords (e.g. `קליאטשקא`) stay bare |
| **Niqqud Noto** | `ss04` | Leave the Tetragrammaton (`יהוה`, `ליהוה`) bare |
| **Niqqud Noto** | `ss05` | Only dagesh/mappiq and shin/sin dots |
| **Polytonic Gentium** | *(default `ccmp`)* | Full polytonic diacritics + live syntactic grave & enclitic rules |
| **Polytonic Gentium** | `ss02` | Breathings & iota subscript only (hides pitch accents) *(uses `ss02`/`ss03` to avoid Gentium Plus's built-in `ss01`)* |
| **Polytonic Gentium** | `ss03` | Hide all polytonic diacritics (raw unaccented Greek) |
| **Polytonic Gentium** | `ss06` | Acute in place of every grave — useful for unpunctuated texts where clause ends are unmarked |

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
- **Anki (Flashcards):** Copy `NiqqudNoto.woff2` / `PolytonicGentium.woff2` into `collection.media` prefixed with `_` (e.g. `_NiqqudNoto.woff2`), render the front of the card with `font-feature-settings: "ss02" 1;` (plain) and the back with default full pointing!
- **Obsidian / VS Code:** Reference the font family in a CSS snippet or editor font setting.
- **XeLaTeX / LuaLaTeX:**
  ```tex
  \newfontfamily\hebrewfont[Script=Hebrew]{Niqqud Noto}
  \newfontfamily\greekfont[Script=Greek]{Polytonic Gentium}
  ```
- **Flutter, CLI & Apps That Need Actual Unicode Marks:** Engines that cannot pick a `COLR` palette (or editors/pipelines that need real Unicode diacritics saved to disk/DOCX/Markdown) should use the pure-Dart package in [`dart/`](dart/README.md) (`dart run crisp_diacritics hebrew|greek|arabic|beta|latin ...`), which runs the exact same rules (including `ss03`–`ss06`) and returns word-by-word `TextChange` spans so rich formatting stays intact.

---

### 3. Typing Rules & Manual Overrides

- **Hebrew — Partial vocalization:** Typing any niqqud/cantillation mark on a letter locks that letter untouched while the font vocalizes the rest (`בַראשית` → `בַרֵאשִׁית`); typing only a shin/sin dot still allows the vowel to be added (`שׂרה` → `שָׂרָה`).
- **Hebrew — Maqqef (`־`) & spaces:** `על פני תהום` and `על־פני תהום` vocalize identically.
- **Hebrew — Abbreviations & single letters:** Acronyms and letter numerals (`רש״י`, `רמב״ם`, `כ״ג`, `ר׳`) and single letters (`א ב ג`) stay bare; `וכו׳` and `וגו׳` receive their points.
- **Greek — Syntactic grave & enclitics:**
  - `καλος` → `καλός`, `καλος ανθρωπος` → `καλὸς ἄνθρωπος`, `καλος, και αγαθος` → `καλός, καὶ ἀγαθός`
  - `καλος εστιν` → `καλός ἐστιν`, `ανθρωπος τις` → `ἄνθρωπός τις`, `δωρον μου` → `δῶρόν μου`
  - `τις εστιν ουτος;` → `τίς ἐστιν οὗτος;`
- **Greek — Case, numerals & pasted editions:** Lowercase and Title Case share rules (`Εν αρχη` → `Ἐν ἀρχῇ`, `Ω Τιμοθεε` → `Ὦ Τιμόθεε`), while ALL-CAPS (`ΚΑΤΑ ΙΩΑΝΝΗΝ`), single-capital labels (`Α.`), numerals with keraia (`ιβʹ`), and already-accented words stay untouched (missing breathings on accented words are still completed: `ανθρώπου` → `ἀνθρώπου`).

---

### 4. Running the Playground Locally

```sh
git clone https://github.com/CrispStrobe/crisp-diacritics.git
cd crisp-diacritics
npm run build
python3 -m http.server 8000 --directory build
# Open http://localhost:8000 (or http://localhost:8000/#greek)
```

*(Serving the repository root and opening `/web/` also works directly — `web/style.css` falls back to `../dist/` and `../base/`.)*

---

## Verified End-to-End HarfBuzz Benchmarks

Every number below is measured by shaping raw undiacritized text end-to-end through HarfBuzz (`uharfbuzz`) against the compiled `.ttf` files in `dist/`.

### 1. Biblical & Classical Hebrew — `Niqqud Noto` (`dist/NiqqudNoto.ttf`)

Built on [Noto Serif Hebrew](base/OFL-notoserifhebrew.txt) (SIL OFL 1.1) with **444,429 compiled OpenType `GSUB` rules** (`66` niqqud classes, `120` lookups, `1,040` glyphs; `2.62 MB` WOFF2 / `14.7 MB` TTF). Tanakh, rabbinic, literary (Project Ben-Yehuda), and modern Hebrew are combined in one lexicon so post-Biblical vocabulary does not lose to rare Biblical readings, while the exact Tanakh tiers sit above it and reproduce every canonical WLC verse verbatim.

| Benchmark | Full Niqqud Char Acc | No-Dagesh Char Acc | Word / Verse Exact | Speed |
|---|---:|---:|---:|---:|
| **All 23,213 WLC Tanakh Verses** (`305,517` words) | **99.9996%** | **99.9997%** | **100.00%** *(23,213/23,213 canonical; 23,208/23,213 incl. 5 identical-consonant WLC micro-variants)* | `1.23 ms/verse` (`10,702 w/s`) |
| **Modern Hebrew Held-Out** (`20,694` words) | **93.46%** | **94.54%** | `83.70%` / `84.91%` word | `1.26 ms/seg` (`7,986 w/s`) |
| **Classical & Rabbinic Held-Out** (`166,292` words) | **93.33%** | **95.13%** | `82.99%` / `87.67%` word | `0.63 ms/seg` (`10,168 w/s`) |
| **Dicta Test Corpus** (`5,798` words) | **90.60%** | **91.73%** | `76.04%` / `77.35%` word | `1.68 ms/seg` (`5,517 w/s`) |
| **Project Ben-Yehuda, pointed** (`154,925` words, held-out authors) | **92.19%** | — | `81.23%` word (`84.41%` non-conflicting) | — |

- In 715 partly pointed Project Ben-Yehuda works (`160,576` pointed words), `73.67%` of words do not conflict with the human pointing (up from `68.79%` before literary Hebrew training).
- In 77 unpointed Rabbinic works from Sefaria, the lexicon knows `95.6%` of the words of the Tosefta, `95.8%` of the Midrashim and `95.6%` of codes, minor tractates and philosophy. The rest is pointed by its letters and endings, which often goes wrong.
- Training passages sharing 5 consecutive words with any held-out test passage are removed from training (`19%` of classical, `1.7%` of literary, and `197` modern segments) to prevent cross-collection leakage.
- **Longest Tanakh verse (Esther 8:9 — 43 words):** `3.6 ms`, zero HarfBuzz ops cutoffs.

### 2. Ancient Greek — `Polytonic Gentium` (`dist/PolytonicGentium.ttf`)

Built on [Gentium Plus](base/OFL-gentiumplus.txt) (SIL OFL 1.1) with **157,317 compiled OpenType `GSUB` rules** (`155` lookups, `5,802` glyphs, `232` composite-split `COLR`/`CPAL` glyphs; `1.19 MB` WOFF2 / `7.28 MB` TTF), trained on **10M+ words** of SBLGNT, Byzantine New Testament (Robinson–Pierpont), Swete Septuagint, Perseus `canonical-greekLit`, and Universal Dependencies Ancient Greek (with Athenaeus `tlg0008.tlg001`, Herodotus `tlg0016`, and 5% of Perseus works strictly held out).

| Benchmark | Full Polytonic Char Acc | Breathings+Sub Char Acc | Word / Verse Exact | Speed |
|---|---:|---:|---:|---:|
| **All 7,927 SBLGNT Verses** (`137,554` words) | **100.00%** | **100.00%** | **100.00%** *(7,927/7,927 verses; 137,554 words)* | `3.26 ms/verse` (`5,326 w/s`) |
| **Byzantine New Testament** (`140,366` words, in training) | — | — | `97.05%` verses; `99.80%` full / `99.95%` breath+sub word | — |
| **UD PROIEL Held-Out (Herodotus)** (`13,314` words) | **99.13%** | **99.83%** | `96.39%` full / `99.19%` breath+sub word | `2.62 ms/sent` (`4,858 w/s`) |
| **Perseus 5% Work-Split Held-Out** (`62,555` words) | **98.68%** | **99.74%** | `94.34%` full / `98.61%` breath+sub word | `2.69 ms/sent` (`4,652 w/s`) |
| **UD Perseus Held-Out (Athenaeus)** (`18,599` words) | **98.41%** | **99.68%** | `93.48%` full / `98.30%` breath+sub word | `3.68 ms/sent` (`3,872 w/s`) |

- On a church father, none of whose works are in the training (Clement of Alexandria, *Patrologia Graeca* 9, `106,174` words), `91.56%` of the words are right, `93.44%` with graves as acutes, and `96.8%` in breathings and iota subscripts.
- On the unpunctuated, lowercase Byzantine edition, `67.76%` of verses are exact by default, rising to `94.13%` with `ss06` (comparing graves as acutes). In five other editions without punctuation or accents (Antoniades, Elzevir, Scrivener, Stephens, Westcott–Hort), `99.87–99.96%` of the words that have a counterpart in the accented texts are right with `ss06`.
- **Longest NT verse (Rev 20:4 — 58 words):** `9.2 ms`, zero HarfBuzz ops cutoffs.

---

## Known Limits

- **Narrow context:** The fonts resolve homographs using neighboring words (not full-sentence syntax). In rabbinic or modern Hebrew roughly 1 word in 4–6 still has at least one wrong or missing mark; in unseen Classical Greek roughly 1 word in 20. Proofread before publishing, or override ambiguous letters inline by typing a mark directly.
- **No separate Hebrew dev split:** The mixing weights across Hebrew corpora were chosen from a handful of settings against the held-out sets above, so those scores are slightly optimistic.
- **Aramaic (Talmud, Targum):** Pointed like Hebrew where the corpora lack an example.
- **Sentence-level Hebrew homographs** (`את` *you* vs. object marker, `אל`, `עם`, `דבר`) need a neural model rather than fixed-window font rules. See [`PLAN.md`](PLAN.md) for detailed corpus audits and open work.

---

## Rebuild, Test & Export Locally

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python "fonttools[woff]" uharfbuzz brotli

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
.venv/bin/python scripts/eval_corpora.py hebrew
.venv/bin/python scripts/eval_corpora.py rabbinic

# Regression tests for the compiled fonts in dist/ (no corpora needed)
.venv/bin/python -m unittest discover -s tests -v

# Export rules for the Dart package & run Dart tests
.venv/bin/python scripts/export_dart_rules.py --no-fixtures
(cd dart && dart pub get && dart analyze --fatal-infos && dart test)

# Build static playground into build/ and check strict CSP
npm run build
```

---

## License

- **Code, build/eval scripts, Dart package, and playground:** MIT (see [`LICENSE`](LICENSE) and [`dart/LICENSE`](dart/LICENSE)).
- **Font outlines (`NiqqudNoto.*`, `PolytonicGentium.*`, `base/NotoSerifHebrew.ttf`, `base/GentiumPlus-Regular.ttf`):** SIL Open Font License 1.1.
- **Corpora:** WLC / OSHB (Public Domain / CC BY 4.0), SBLGNT (CC BY 4.0), Swete LXX (MIT), Perseus `canonical-greekLit` (CC BY-SA 4.0), Universal Dependencies Ancient Greek, Byzantine New Testament of Robinson & Pierpont ([byztxt](https://github.com/byztxt/byzantine-majority-text), Public Domain), *Patrologia Graeca* 9 in the transcription of [clement315](https://github.com/clement315/Patrologiae-Graecae-Patris-Migne) (CC BY 4.0, for measuring only), Project Ben-Yehuda ([public_domain_dump](https://github.com/projectbenyehuda/public_domain_dump)), and `elazarg/hebrew_diacritized`. For the Arabic lexicon see [`dart/README.md`](dart/README.md).
- **Third-party fonts in `third_party/`:** Tashkeel Kitab and Poetry Kitab by ieasybooks (SIL OFL 1.1), see [`third_party/README.md`](third_party/README.md).
