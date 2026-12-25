# Crisp Diacritics

**Live Biblical Hebrew (Niqqud) & Ancient Greek (Polytonic) auto-diacritization compiled directly inside OpenType font files — zero JavaScript, zero server, zero text mutation.**

Inspired by [Tashkeel Kitab](https://github.com/ieasybooks/tashkeel-kitab). Type plain unvocalized Hebrew (`בראשית ברא אלהים`) or plain unaccented Greek (`Εν αρχη ην ο λογος`) anywhere you can load a font — `<textarea>`, web pages, or desktop editors — and full diacritics appear live inside the OpenType `GSUB` shaping pass. Any mark you type is preserved while the font completes what is missing, and copying always leaves clean plain text on your clipboard.

- **Live playground:** [crispstrobe.github.io/crisp-diacritics](https://crispstrobe.github.io/crisp-diacritics/)
- **Biblical Hebrew — Niqqud Noto:** [`dist/NiqqudNoto.woff2`](dist/NiqqudNoto.woff2) (`2.62 MB`) · [`dist/NiqqudNoto.ttf`](dist/NiqqudNoto.ttf) (`14.7 MB`)
- **Ancient Greek — Polytonic Gentium:** [`dist/PolytonicGentium.woff2`](dist/PolytonicGentium.woff2) (`1.18 MB`) · [`dist/PolytonicGentium.ttf`](dist/PolytonicGentium.ttf) (`7.19 MB`)
- **For editors:** [`dart/`](dart/README.md) runs the same rules in pure Dart and writes the marks into the text, for Arabic by the rules of Tashkeel Kitab. It also types Arabic from Latin letters (`mar7aba` → مرحبا) and has keyboard layouts for Arabic, Persian, Hebrew, Greek, Syriac and Coptic.

---

## 1. Biblical Hebrew — `Niqqud Noto`

Built on [Noto Serif Hebrew](base/OFL-notoserifhebrew.txt) (SIL OFL 1.1). Compiles **444,122 OpenType `GSUB` rules** (`65` canonical niqqud classes: all Biblical vowels, hataf vowels, dagesh/mappiq/shuruq, shin/sin dots, and authentic dual vowels like `יְרוּשָׁלִַם`) prepended before Noto's native `ccmp`/`calt` and `GPOS` mark positioning.

- **Maqqef equivalence:** Both spaces (`על פני תהום`) and maqqef (`על־פני תהום`) share the exact same word-boundary class, so Biblical passages vocalize identically with or without maqqef.
- **Manual-mark protection:** Typing any niqqud or cantillation mark on a letter (e.g. `בַראשית ברא אלהים`) locks that letter untouched while the rest of the word and verse still match full Tanakh/bigram/lexicon rules. A shin on which only the dot was typed still gets its vowel (`שׂרה` → `שָׂרָה`).
- **Abbreviations and numerals:** Acronyms and letter numerals (`רש״י`, `רמב״ם`, `כ״ג`, `ר׳`) stay bare, with Hebrew or ASCII marks. `וכו׳` and `וגו׳`, which are read as words, keep their points.
- **One lexicon for all periods:** Tanakh, rabbinic, literary and modern text are counted together, so later spelling and vocabulary no longer lose to rare Biblical readings. The exact Tanakh rules stand above it and still give every verse exactly.

### Verified HarfBuzz Accuracy (`dist/NiqqudNoto.ttf`)

Evaluated end-to-end by shaping raw unvocalized Hebrew directly through HarfBuzz (`uharfbuzz`) on:
1. **All 23,213 Westminster Leningrad Codex (WLC) Tanakh verses** (`openscriptures/morphhb`, Qere readings, `305,517` words / `1,197,101` letters)
2. **Modern Hebrew held-out test set** (`20,694` words)
3. **Classical & Rabbinic held-out test set** (`166,292` words, document-split from Rambam/Rabbinic & Pre-Modern Hebrew)
4. **Dicta Test Corpus** (`5,798` words)
5. **Project Ben-Yehuda** (modern and literary Hebrew): works pointed throughout, by authors of whom nothing was used in training (`154,925` words), and the pointed words of 715 partly pointed works (`160,576` words)

| Benchmark | Full Niqqud Char Acc | No-Dagesh Char Acc | Word / Verse Exact | Speed |
|---|---:|---:|---:|---:|
| **All 23,213 WLC Tanakh Verses** (`305,517` words) | **99.9996%** | **99.9997%** | **100.00%** *(23,213/23,213 canonical; 23,208/23,213 incl. 5 identical-consonant WLC micro-variants)* | `1.23 ms/verse` (`10,702 w/s`) |
| **Modern Hebrew Held-Out** (`20,694` words) | **93.44%** | **94.51%** | `83.65%` / `84.85%` word | `1.26 ms/seg` (`7,986 w/s`) |
| **Classical & Rabbinic Held-Out** (`166,292` words) | **93.31%** | **95.11%** | `82.93%` / `87.57%` word | `0.63 ms/seg` (`10,168 w/s`) |
| **Dicta Test Corpus** (`5,798` words) | **90.51%** | **91.63%** | `76.03%` / `77.34%` word | `1.68 ms/seg` (`5,517 w/s`) |
| **Ben-Yehuda, pointed** (`154,925` words) | **92.19%** | | `81.21%` word, `84.38%` without conflict | |

In the partly pointed works, `73.67%` of the words do not conflict with the points that are there (before literary Hebrew was in the training: `68.79%`). `scripts/eval_corpora.py hebrew` measures the last two.

**Earlier versions of this table were too favourable.** The sources hold some passages more than once, also across collections, so parts of the tests had been in the training. Every training passage that shares five words in a row with a test is now left out: 19 % of the classical, 1.7 % of the literary, and 197 modern ones. The modern score was 85.15 % before. On the 452 test passages that the old training contained the old font had 97 % of the words right and the new one has 83 %; on the other 1,603 it went from 82.6 % to 84.4 %.

- **Longest Tanakh verse (Esther 8:9 — 43 words):** shapes in **`3.6 ms`** with zero HarfBuzz ops cutoffs.
- **Font stats:** `2.62 MB` WOFF2 · `14.7 MB` TTF · `1,040` glyphs · `120` GSUB lookups · `444,122` compiled rules · `66` niqqud classes.

### OpenType Features (`Niqqud Noto`)
- **Default (`ccmp`):** Full Biblical & Classical Hebrew auto-niqqud
- **`ss01` (`font-feature-settings: "ss01" 1`):** Vowels & shin/sin dot only — hides consonant dagesh/mappiq while preserving vav *shuruq* (`וּ`)
- **`ss02` (`font-feature-settings: "ss02" 1`):** Raw consonantal mode — hides all niqqud marks
- **`ss03`:** Points only for words that the lexicon has. Names and loan words such as `קליאטשקא` stay bare; of the guesses at them only about a fifth is right in every point
- **`ss04`:** The Tetragrammaton without points
- **`ss05`:** Only dagesh/mappiq and the dots of shin and sin
- **`COLR` / `CPAL` (`font-palette`):** Palette `0` Writing-Aid Blue, `1` Black Ink, `2` White Ink (dark mode), `3` Warm Amber, `4` Emerald Green

---

## 2. Ancient Greek — `Polytonic Gentium`

Built on [Gentium Plus](base/OFL-gentiumplus.txt) (SIL OFL 1.1). Compiles **155,553 OpenType `GSUB` rules** trained on **10M+ words** of Ancient Greek (SBLGNT, the Byzantine New Testament of Robinson and Pierpont, Swete Septuagint, Perseus `canonical-greekLit`, and Universal Dependencies Ancient Greek) into native Gentium Plus precomposed polytonic glyphs (`ἀ ἁ ἄ ἅ ἆ ἇ ῇ Ἐ Ἀ Ὁ Ῥ ᾈ`), with **232 composite-split `COLR`/`CPAL` color layers** so base Greek letters inherit foreground text color (`0xFFFF`) while breathings, accents, and iota subscript take the active writing-aid color palette.

- **Live Syntactic Grave Accent & Enclitics (Pass 5B):** Oxytone words flip live between acute and grave as you type (`καλος` → `καλός`, `καλος ανθρωπος` → `καλὸς ἄνθρωπος`), automatically preserving acute before punctuation (`καλος, και` → `καλός, καὶ`), before 58 Greek enclitics (`καλος εστιν` → `καλός ἐστιν`), and on interrogative `τίς`/`τί` (`τις εστιν ουτος;` → `τίς ἐστιν οὗτος;`).
- **Title Case vs ALL-CAPS:** Lowercase and Title Case share class IDs (`εν` → `ἐν`, `Εν` → `Ἐν`, `Ο λογος` → `Ὁ λόγος`, `Ω Τιμοθεε` → `Ὦ Τιμόθεε`), while ALL-CAPS headings (`ΚΑΤΑ ΙΩΑΝΝΗΝ`) are left untouched.
- **One accent per word, and the enclitic's extra one:** Whatever the statistics suggest, a word gets one accent, on one of its last three syllables. Before an enclitic it gets the second accent the rules ask for (`ανθρωπος τις` → `ἄνθρωπός τις`, `δωρον μου` → `δῶρόν μου`).
- **Manual-mark protection:** Words that already bear an accent stay as typed, so pasting an edited text changes nothing; only a breathing missing from the first syllable is added (`ανθρώπου` → `ἀνθρώπου`). A typed breathing or iota subscript stays, and the rest of the word is completed (`ἀρχη` → `ἀρχή`).
- **Numerals and labels:** Greek numerals with keraia (`ιβʹ`) and single capitals used as labels (`Α.`, `Ε 1`) stay bare.

### Verified HarfBuzz Accuracy (`dist/PolytonicGentium.ttf`)

Evaluated end-to-end by shaping raw unaccented Greek directly through HarfBuzz (`uharfbuzz`) on:
1. **All 7,927 SBLGNT verses** (`LogosBible/SBLGNT`, `137,554` words / `678,956` chars)
2. **UD Ancient Greek PROIEL Test — Herodotus** (`13,314` unseen words; Herodotus `tlg0016` excluded from Perseus training)
3. **Perseus 5% Work-Split Held-Out** (`62,555` unseen words from held-out works in `canonical-greekLit`)
4. **UD Ancient Greek Perseus Test — Athenaeus** (`18,599` unseen words; Athenaeus `tlg0008.tlg001` excluded from training)
5. **All 7,972 verses of the Byzantine New Testament** (Robinson-Pierpont 2018, 2023; `140,366` words), which is in the training like SBLGNT

| Benchmark | Full Polytonic Char Acc | Breathings+Sub Char Acc | Word / Verse Exact | Speed |
|---|---:|---:|---:|---:|
| **All 7,927 SBLGNT Verses** (`137,554` words) | **99.9994%** | **99.9999%** | **99.9622%** *(7,924/7,927 verses; 137,551/137,554 words)* | `3.24 ms/verse` (`5,357 w/s`) |
| **Byzantine New Testament** (`140,366` words) | | | `97.05%` verses; `99.80%` full / `99.95%` breath+sub word | |
| **UD PROIEL Held-Out (Herodotus)** (`13,314` words) | **99.13%** | **99.83%** | `96.38%` full / `99.18%` breath+sub word | `2.53 ms/sent` (`5,024 w/s`) |
| **Perseus 5% Work-Split Held-Out** (`62,555` words) | **98.66%** | **99.73%** | `94.25%` full / `98.56%` breath+sub word | `2.65 ms/sent` (`4,715 w/s`) |
| **UD Perseus Held-Out (Athenaeus)** (`18,599` words) | **98.35%** | **99.63%** | `93.19%` full / `98.03%` breath+sub word | `3.04 ms/sent` (`4,686 w/s`) |

The Byzantine verses that differ are those whose words the SBL edition has too, with other accents or breathings (`Ἰερουσαλήμ`, `Ἱερουσαλήμ`); there SBL wins. Without punctuation and capitals, the way the unaccented edition is published, the font cannot see where a sentence ends and `67.25%` of the verses are exact; with `ss06` `93.35%` are, if the graves of the edition are read as acutes too.

- **Longest NT verse (Rev 20:4 — 58 words):** shapes in **`8.9 ms`** with zero HarfBuzz ops cutoffs.
- **Font stats:** `1.18 MB` WOFF2 · `7.19 MB` TTF · `5,802` glyphs · `154` GSUB lookups · `155,553` compiled rules · `232` COLR composite-split glyphs.

### OpenType Features (`Polytonic Gentium`)
- **Default (`ccmp`):** Full Ancient Greek polytonic diacritization + live syntactic grave & enclitic guards
- **`ss02` (`font-feature-settings: "ss02" 1`):** Breathings & iota subscript only (hides pitch accents) *(uses `ss02`/`ss03` to avoid colliding with Gentium Plus's native `ss01`)*
- **`ss03` (`font-feature-settings: "ss03" 1`):** Raw unaccented Greek (hides all polytonic diacritics)
- **`ss06` (`font-feature-settings: "ss06" 1`):** Acute in place of every grave that the font would add, for texts without punctuation
- **`COLR` / `CPAL` (`font-palette`):** Palette `0` Writing-Aid Blue, `1` Black Ink, `2` White Ink (dark mode), `3` Warm Amber, `4` Emerald Green

---

## CSS Quickstart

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

@font-palette-values --aid-blue-heb { font-family: "Niqqud Noto"; base-palette: 0; }
@font-palette-values --aid-blue-grk { font-family: "Polytonic Gentium"; base-palette: 0; }

.biblical-hebrew {
  font-family: "Niqqud Noto", serif;
  font-palette: --aid-blue-heb;
  direction: rtl;
}

.ancient-greek {
  font-family: "Polytonic Gentium", serif;
  font-palette: --aid-blue-grk;
}
```

**Which palette?** Blue, the default, shows which marks the font has added, so that nobody takes them for the text of an edition. For a page that shall look like any other, choose palette 1 (black) or 2 (white). Marks that stand in the text always have the colour of the text. Text engines that offer no choice of palette, such as Flutter's, are better served by the Dart package, which writes the marks into the text.

## Known Limits

- The fonts choose the most frequent reading in a narrow context. In a rabbinic or modern text about one Hebrew word in four to six still has at least one wrong or missing mark; in unseen classical Greek it is about one word in twenty. Proofread before you print.
- The weights with which the Hebrew corpora are mixed were picked from a handful of settings by the scores on the held-out sets above, so those scores are slightly optimistic. The published numbers have no separate development set.
- Aramaic (Talmud, Targum) is pointed like Hebrew where the corpora hold no example.
- Three SBLGNT verses differ from the edition.
- What depends on the whole sentence (`את` as *you* or as the sign of the object) is beyond rules that see only the neighbouring words. [PLAN.md](PLAN.md) lists what is known to go wrong.

## Rebuild & Evaluate Locally

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python "fonttools[woff]" uharfbuzz brotli

# Download open-licensed Hebrew & Greek corpora into data/ (gitignored)
./scripts/fetch_corpora.sh

# Biblical Hebrew (Niqqud Noto)
.venv/bin/python scripts/prepare_hebrew_data.py
.venv/bin/python scripts/build_hebrew_font.py
.venv/bin/python scripts/eval_hebrew_font.py

# Ancient Greek (Polytonic Gentium)
.venv/bin/python scripts/prepare_greek_data.py
.venv/bin/python scripts/build_greek_font.py
.venv/bin/python scripts/eval_greek_font.py

# Byzantine New Testament and Project Ben-Yehuda, at pinned commits (--features ss06, --top 50, …)
.venv/bin/python scripts/eval_corpora.py greek
.venv/bin/python scripts/eval_corpora.py hebrew

# Regression tests for the fonts in dist/ (no corpora needed)
.venv/bin/python -m unittest discover -s tests

# Rules for the Dart package in dart/
.venv/bin/python scripts/export_dart_rules.py

# Build static playground into build/
npm run build
```

## License

Code, build/eval scripts, and playground: **MIT**.
Font outlines (`NiqqudNoto.*`, `PolytonicGentium.*`, `base/NotoSerifHebrew.ttf`, `base/GentiumPlus-Regular.ttf`): **SIL Open Font License 1.1**.
Corpora: WLC / OSHB (Public Domain / CC BY 4.0), SBLGNT (CC BY 4.0), Swete LXX (MIT), Perseus `canonical-greekLit` (CC BY-SA 4.0), Universal Dependencies Ancient Greek, the Byzantine New Testament of Robinson and Pierpont ([byztxt](https://github.com/byztxt/byzantine-majority-text), public domain), Project Ben-Yehuda ([public domain dump](https://github.com/projectbenyehuda/public_domain_dump)), and `elazarg/hebrew_diacritized`. For the words of the Arabic part see [dart/README.md](dart/README.md).
Fonts of others in `third_party/`: Tashkeel Kitab and Poetry Kitab by ieasybooks (**SIL OFL 1.1**), see [third_party/README.md](third_party/README.md).
