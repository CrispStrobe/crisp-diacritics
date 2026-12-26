# Crisp Diacritics

**Niqqud Noto 2.005** adds Hebrew vowel points as you type. **Polytonic Gentium 6.102** supplies Ancient Greek breathings, accents and iota subscripts. Both work through OpenType alone, so the source text stays searchable and ordinary copy preserves what you typed. Use **Export with marks** in the playground or the Dart package when you want Unicode diacritics in the text itself.

Inspired by [Tashkeel Kitab](https://github.com/ieasybooks/tashkeel-kitab).

- **Live playground:** [crispstrobe.github.io/crisp-diacritics](https://crispstrobe.github.io/crisp-diacritics/) ([Hebrew](https://crispstrobe.github.io/crisp-diacritics/#hebrew) · [Greek](https://crispstrobe.github.io/crisp-diacritics/#greek))
- **Biblical & Classical Hebrew (`Niqqud Noto`):** [`dist/NiqqudNoto.woff2`](dist/NiqqudNoto.woff2) (`2.63 MiB`) · [`dist/NiqqudNoto.ttf`](dist/NiqqudNoto.ttf) (`14.74 MiB`)
- **Ancient Greek (`Polytonic Gentium`):** [`dist/PolytonicGentium.woff2`](dist/PolytonicGentium.woff2) (`1.19 MiB`) · [`dist/PolytonicGentium.ttf`](dist/PolytonicGentium.ttf) (`7.38 MiB`)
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
- **Anki (Flashcards):** Copy `NiqqudNoto.woff2` / `PolytonicGentium.woff2` into `collection.media` prefixed with `_` (e.g. `_NiqqudNoto.woff2`), then use `"ss02" 1` for Hebrew or `"ss03" 1` for Greek in the front’s `font-feature-settings`. Use the default pointing on the back.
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

**Compare** shows the source alongside the live font. **Read** hides the editing controls. Use the keyboard to insert individual characters, inspect Unicode code points, or remove just one kind of mark and undo the change. To try the Greek completion rules, choose *Breathings without pitch accents* or strip just the pitch accents from your own passage.

**Copy original** preserves your source. **Export with marks** runs the Dart rules locally in a worker and lets you copy or save a separate text file. It loads the selected language’s rules on demand and handles up to 50,000 UTF-16 code units per export. Supplied marks remain in the export even if a display mode hides them. **Share link** includes the passage and settings in the URL fragment. Anyone with the link can read it. The page keeps drafts in memory and stores only the theme preference in local storage.

### 5. Running the playground locally

Use Node.js 22, Dart 3.12 or later in the 3.x series, and a static file server. The first build fetches the Dart dependencies. Serve `build/` so that the generated reports, worker, font files and licenses are available.

```sh
git clone https://github.com/CrispStrobe/crisp-diacritics.git
cd crisp-diacritics
npm run build
python3 -m http.server 8000 --directory build
# Open http://localhost:8000 (or http://localhost:8000/#greek)
```

---

## Verified End-to-End HarfBuzz Benchmarks

These evaluations shape the compiled TTFs with HarfBuzz. Scripture results measure reproduction of training editions. The other sets test generalization with the caveats below. The [Hebrew](dist/benchmark_hebrew.json) and [Greek](dist/benchmark_greek.json) reports include timings, which depend on machine and load.

### 1. Biblical & Classical Hebrew — Niqqud Noto 2.005

Built on [Noto Serif Hebrew](base/OFL-notoserifhebrew.txt) (SIL OFL 1.1) with 444,429 compiled rule entries, 121 lookups and 1,067 glyphs. The lexicon combines Tanakh, rabbinic, literary and modern Hebrew. The reduced comparison ignores dagesh except dots on vav.

| Corpus | Words | Exact letters | Exact words | Words, reduced |
|---|---:|---:|---:|---:|
| WLC Tanakh | 305,517 | 99.9996% | 99.9984% | — |
| Modern Hebrew | 20,694 | 93.46% | 83.70% | 84.91% |
| Classical and rabbinic Hebrew | 166,292 | 93.33% | 82.99% | 87.67% |
| Dicta | 5,798 | 90.60% | 76.04% | 77.35% |

The font reproduced all 23,213 canonical WLC verses and 23,208 individual printed instances. Five instances have identical consonants but different readings. In a separate consistency check, replacing eligible spaces with U+2010 or U+2011 preserved the readings of all 287 test passages for each hyphen, up from 106 on `6e77804`.

Earlier evaluations of Project Ben-Yehuda and Sefaria were not repeated for this build.

- Held-out Project Ben-Yehuda authors (154,925 pointed words) scored 81.23% exact and 84.41% non-conflicting.
- In 715 partly pointed Project Ben-Yehuda works (`160,576` pointed words), `73.67%` of words do not conflict with the human pointing (up from `68.79%` before literary Hebrew training).
- In 77 unpointed Rabbinic works from Sefaria, the lexicon knows `95.6%` of the words of the Tosefta, `95.8%` of the Midrashim and `95.6%` of codes, minor tractates and philosophy. The rest is pointed by its letters and endings, which often goes wrong.
- Training passages sharing 5 consecutive words with any held-out test passage are removed from training (`19%` of classical, `1.7%` of literary, and `197` modern segments) to prevent cross-collection leakage.

### 2. Ancient Greek — Polytonic Gentium 6.102

Built on [Gentium Plus](base/OFL-gentiumplus.txt) (SIL OFL 1.1) with 158,827 rule entries, 165 lookups and 5,823 glyphs. Training includes the SBLGNT, Byzantine New Testament, Swete Septuagint, Perseus and Universal Dependencies. The reduced comparison ignores pitch accents.

| Bare input | Words | Exact letters | Exact words | Words, reduced |
|---|---:|---:|---:|---:|
| SBLGNT (all 7,927 verses exact) | 137,554 | 100% | 100% | — |
| UD PROIEL (Herodotus) | 13,314 | 99.13% | 96.39% | 99.19% |
| UD Perseus (Athenaeus) | 18,599 | 98.41% | 93.48% | 98.30% |
| Perseus held-out works, previous build | 62,555 | 98.68% | 94.34% | 98.61% |

#### Completing partially marked Greek

We removed acute, grave and circumflex accents from the reference, leaving breathings, diaereses and iota subscripts in place. Scores count exact whole words. The comparison uses the previous font from `6e77804`. Clement of Alexandria ([Patrologia Graeca 9](https://github.com/clement315/Patrologiae-Graecae-Patris-Migne/tree/7f6462d77cbb67756fee7e4bb5bbf5ea41ce65c5/texts/PG009), clement315, CC BY 4.0) is outside the training set. Examples were inspected during development.

| Input after removing pitch | Words scored | Previous | 6.102 |
|---|---:|---:|---:|
| Clement, all words marked in the reference | 106,174 | 75.656% | 91.966% |
| Clement, words with both a retained mark and a missing pitch accent | 36,301 | 39.798% | 87.752% |
| Herodotus, all test words | 13,314 | 76.28% | 95.67% |
| Athenaeus, all test words | 18,599 | 76.31% | 93.16% |
| SBLGNT, all words | 137,554 | 77.75% | 98.67% |

Across the 106,174 marked Clement words, 17,639 readings improved and 322 regressed. No supplied marks were lost on the 45,656 words retaining them. With **all** marks removed, both fonts scored 97,210/106,174 (91.557%). With the already accented Athenaeus text, three fewer words matched exactly (18,514 vs 18,517). Inspect proposed completions before adopting them in an edition.

Earlier Byzantine NT measurements (140,366 words in training) gave 97.05% exact verses and 99.80% exact words.

- On the unpunctuated, lowercase Byzantine edition, `67.76%` of verses are exact by default, rising to `94.13%` with `ss06` (comparing graves as acutes). In five other editions without punctuation or accents (Antoniades, Elzevir, Scrivener, Stephens, Westcott–Hort), `99.87–99.96%` of the words that have a counterpart in the accented texts are right with `ss06`.

---

## Results by work

The playground has [37 Greek readings](https://crispstrobe.github.io/crisp-diacritics/#greek?works=overview) and [79 Hebrew texts](https://crispstrobe.github.io/crisp-diacritics/#hebrew?works=overview). Choose a collection to drill down to an individual work. All scores use the released fonts. No new evaluation material was added to their rules.

### Greek

| Author or edition | Readings | Words | Bare | Pitch removed | Partial subset, previous → 6.102 |
|---|---:|---:|---:|---:|---:|
| Plato | 8 | 209,618 | 95.77% | 93.54% | 29.82% → 87.52% |
| Aristotle | 7 | 238,415 | 95.52% | 93.41% | 29.26% → 86.13% |
| Pseudo-Dionysius | 3 | 36,437 | 90.36% | 90.33% | 42.67% → 83.41% |
| Proclus | 3 | 216,873 | 92.49% | 92.37% | 38.06% → 87.80% |
| Swete, apocrypha and related texts | 16 | 104,324 | 94.84% | 95.00% | 50.02% → 93.24% |

Exact word agreement is pooled across words. The previous font is from `6e77804`. Bare input yielded 760,919 matches in 805,667 words, six more than before. Removing only pitch yielded 751,125 matches, up from 597,854. The partial subset consists of 289,809 words with both a retained mark and a missing pitch accent. Of those, 254,269 matched, up from 100,983. No counted marks were lost on 355,321 words retaining marks.

The evaluation counts breathings, diaeresis, subscript and pitch, including words with no marks. Multi-letter capitals and vowel quantity are outside the comparison. Eleven Proclus sentences with residual combining characters after NFC were excluded. The Vetera Novis comparison reads Greek edition paragraphs and omits headings and notes.

- The Plato and Aristotle Readers supply the Greek texts via CrispFolio. Several works also occur in the reconstructed Perseus training list. Four Aristotle works without a listed training counterpart scored 95.20% from bare input across 92,633 words. Plato’s *Laches* falls in the reconstructed work split and scored 94.79%. The original training revisions are unknown.
- The [Dionysius and Proclus report](dist/benchmark_greek_tei.json) covers the Vetera Novis texts of *Mystical Theology*, *Divine Names*, *Celestial Hierarchy*, *Elements of Theology* and the *Cratylus* commentary. The [other Greek readings](dist/benchmark_greek_works.json) include Proclus on the *Republic* (Kroll, University of Leipzig via First1KGreek). No corresponding training works were identified for these authors. Quotations can overlap.
- Swete was used in training. The 16 readings include two versions each of Susanna and Bel and the Dragon. Rights labels and upstream URLs are in the reports. No First1K or Swete source text is redistributed.

### Hebrew

| Edition group | Marked words | Exact words | After five-word overlap screening |
|---|---:|---:|---:|
| Kaufmann Mishnah, 61 tractates | 180,705 | 77.92% | 76.56% |
| Pirkei DeRabbi Eliezer and Sifrei Devarim | 113,914 | 89.60% | 88.71% |
| Duties of the Heart, Sefer HaChinukh and Sha’arei Teshuvah | 343,857 | 86.90% | 86.04% |
| Mesillat Yesharim | 30,234 | 87.56% | 86.93% |

Scores compare all normalized niqqud on eligible reference words with at least one mark. Single letters and recognized abbreviations are excluded. The [Hebrew report](dist/benchmark_hebrew_works.json) records the version, licence, hash and counts for each edition. The two Kaufmann files for Ta’anit and Pirkei Avot reported an unknown licence and were excluded. The screen removes words in matching five-word runs against the WLC and non-literary training candidates. It cannot catch shorter phrases, literary overlap or hand-built rules. Editorial pointing conventions also affect scores.

Judah ibn Tibbon’s translation of *Duties of the Heart* scored 85.20% on 80,713 marked words. Samuel ibn Tibbon’s *Guide for the Perplexed* is almost entirely unpointed. In known-words-only mode the font supplied some pointing to 123,886 of 130,072 eligible words (95.24%). The [six medieval texts](https://crispstrobe.github.io/crisp-diacritics/#hebrew?works=medieval_unpointed) and [six Midrash works](https://crispstrobe.github.io/crisp-diacritics/#hebrew?works=midrash_unpointed) measure coverage only. These texts previously informed spelling improvements.

### Reproduce the comparisons

Use the Python dependencies below. Greek references are downloaded individually. The Hebrew overlap screen also uses the prepared WLC TSV and the pinned `hebrew_diacritized` checkout. The evaluators verify cached file hashes and fail on changed source data. Keep the published report in place when rerunning Hebrew, since its source records are the download manifest.

```sh
mkdir -p data
git show 6e77804:dist/PolytonicGentium.ttf > data/old-grc.ttf
python scripts/eval_greek_works.py --download --jobs 3 --baseline data/old-grc.ttf > data/greek-works.json
python scripts/eval_greek_tei.py --download --baseline data/old-grc.ttf > data/greek-tei.json
python scripts/eval_hebrew_works.py --download --out data/hebrew-works.json
python scripts/eval_hebrew_works.py --only mishnah-kelim --top 8 --out data/kelim.json
```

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
.venv/bin/python scripts/rebuild_greek_font.py /tmp/previous-greek.ttf
.venv/bin/python scripts/export_dart_rules.py --no-fixtures
```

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
- **Font outlines (`NiqqudNoto.*`, `PolytonicGentium.*`, `base/NotoSerifHebrew.ttf`, `base/GentiumPlus-Regular.ttf`):** SIL Open Font License 1.1.
- **Corpora:** WLC / OSHB (Public Domain / CC BY 4.0), SBLGNT (CC BY 4.0), Swete LXX (MIT), Perseus `canonical-greekLit` (CC BY-SA 4.0), Universal Dependencies Ancient Greek, Byzantine New Testament of Robinson & Pierpont ([byztxt](https://github.com/byztxt/byzantine-majority-text), Public Domain), *Patrologia Graeca* 9 in the transcription of [clement315](https://github.com/clement315/Patrologiae-Graecae-Patris-Migne) (CC BY 4.0, for measuring only), Project Ben-Yehuda ([public_domain_dump](https://github.com/projectbenyehuda/public_domain_dump)), and `elazarg/hebrew_diacritized`. For the Arabic lexicon see [`dart/README.md`](dart/README.md).
- **Third-party fonts in `third_party/`:** Tashkeel Kitab and Poetry Kitab by ieasybooks (SIL OFL 1.1), see [`third_party/README.md`](third_party/README.md).
