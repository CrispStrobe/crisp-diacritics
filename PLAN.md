# Plan

Open problems and planned work. Font README benchmark claims stay in `README.md`;
this file records what fails outside the benchmark sets.

## 2026-12-25: CrispFolio unvocalized Greek and Hebrew test

Tested the `dist/` fonts at commit `4ac5d9a` against two newly mirrored corpora in
`cstr/crispfolio-sources` (catalog commit `1b5df9542c4a11e82f44c8b20be62c5bb045c9f2`):

- **Byzantine NT (Greek, unaccented):** 27 books of the Robinson-Pierpont Byzantine
  Textform (RP2018 with 2023 adjustments), `authors/new-testament/works/<book>/byztxt-rp2018-2023/grc-unaccented-tei.xml`,
  3.69 MB, 7,957 verses, 140,149 words, 690,527 letters. Source pin:
  `byztxt/byzantine-majority-text@ec71074459e13b7ef9c3831fcc804d5e364f2dfc`, public domain / CC0 1.0.
- **Project Ben-Yehuda (Hebrew, unpointed):** 715 public-domain works from the
  `txt_stripped` dump, `authors/<author>/works/pby-<id>/project-ben-yehuda/he-plain.txt`,
  22.76 MB, 2,406,885 Hebrew word tokens. Source pin:
  `projectbenyehuda/public_domain_dump@5e4277fead7b565f32cc4b352abd3565023a77d8`; per-entry rights
  check from `HeOCR/htext@dfd22d675b41a2f69730606c99980ed32d5d830b`.

Methods: end-to-end HarfBuzz shaping of the raw text with `dist/PolytonicGentium.ttf` and
`dist/NiqqudNoto.ttf`, plus Chromium/WOFF2 rendering of real corpus passages. For Greek the
ground truth is byztxt's accented CSV at the same pin; for Hebrew it is Project Ben-Yehuda's
parallel partially-pointed `txt/` edition (the PBY dump's `txt_stripped` is the test input).

### What works

- Both fonts load and shape the new texts in HarfBuzz and Chromium with no missing glyphs.
  RTL Hebrew and its punctuation, maqqef and gershayim render in order; Greek final sigma is kept.
- Manual marks are preserved in the feature checks; live grave/enclitic rules, Title Case vs
  ALL-CAPS (`ΚΑΤΑ ΙΩΑΝΝΗΝ`), Greek `ss02`/`ss03`, Hebrew `ss01`/`ss02` and the COLR palettes work.
- PBY unpointed Hebrew is readable when vocalized: 2,385,094 of 2,406,885 word tokens (99.1%)
  receive at least one mark; average shaping cost in this Python/HarfBuzz test was about
  4,332 words/s (555.6 s for the whole corpus, single thread).
- Byzantine Greek shaping cost is about 6,700-7,700 words/s (18-21 s for all 27 books).

### Problems found

#### Polytonic Gentium on Byzantine Greek

1. **Lower accuracy on Byzantine text than the SBLGNT benchmark.** With punctuation and case
   kept from the accented edition, the 7,957 verses / 140,149 words gave:
   - word exact **98.890%**; grave/acute-normalized **99.060%**; breathings+iota kept **99.700%**;
   - verse exact **83.81%** full, **85.72%** with grave/acute normalized.
   The SBLGNT benchmark is 99.9997% character accuracy / 99.9748% exact verses. About 898
   pitch-accent, 420 breathing/iota and 237 grave/acute word mismatches remain on the Byzantine
   text. Training coverage does not extend far enough into Byzantine orthography and names.

2. **Recurring lexical/name errors.** Frequent examples from the punctuation-preserving run:
   - `Ἱερουσαλήμ` -> `ἰερουσαλήμ` (rough breathing lost; 62 occurrences in the top list, plus
     grave variants);
   - `Πιλάτος` -> `πιλᾶτος` (acute vs circumflex; 39 occurrences);
   - `Καπερναούμ` -> `κἄπερναούμ` (false crasis, 13);
   - `Βαρνάβας` -> `βαρναβᾶς` (11), `θλίψις` -> `θλῖψις` (10), `ἔγειραι` -> `ἐγεῖραι` (12),
     `ζῇν` -> `ζῆν` (12), `εἷς` -> `εἰς` (13), `ἀγαπᾷν` -> `ἀγαπᾶν` (8),
     `Ἀνανίας` -> `ἁνανίας` (8, wrong breathing);
   - `Ἀμών` -> `ἁμῶν` (wrong name/vowels), `Ἡρῴδης` -> `ἡρώδης` (iota subscript lost),
     `ὤν` -> `ὢν` (1:10/other forms);
   - `ἐστίν`/`ἐστὶν` sometimes leaves the pitch accent off (`ἐστιν`; 68 cases in the top list)
     and `καί`/`καὶ` disagrees with the Byzantine accentuation convention (77 + 8 cases).
   - Contextual readings that need more than a word lexicon: `ὃ` -> `ὁ`, `τί` -> `τι`,
     `τίς` -> `τις`, `οὗ` -> `οὐ`, `σοῦ` -> `σου`.

3. **Unpunctuated, all-lowercase source interacts badly with live context rules.** The official
   byztxt unaccented TEI (what CrispFolio mirrors) contains only `<w>` words: no punctuation and
   no capitalisation. Shaped directly, the same 140,149 words give only **97.015% exact words**,
   **61.90% exact verses**, and **2,828 grave-only mismatches**: the font cannot see the verse
   end or the punctuation before which the accented edition keeps an acute. Examples: `αυτον`
   becomes `αὐτὸν` where the edition has `αὐτόν`, `δε` becomes `δὲ` for `δέ`, etc. This is partly
   a corpus limitation and partly a need for a feature/option to control contextual grave and
   enclitic resolution when punctuation is absent. It also means the rendered text stays
   lowercase and unpunctuated.

4. **No all-caps/case restoration is possible** from the unaccented TEI because the source has
   discarded case; only lower-case inputs were therefore exercised on the new Greek corpus.
   Case rules themselves pass on synthetic Title Case/ALL-CAPS checks.

5. **Default COLR palette writes auto-added marks in blue.** In Chromium and Flutter the
   writing-aid marks use palette 0 (blue) while base letters use the text colour. That is useful
   as an aid, but a reader wanting black ink needs a palette selection or palette-1 default; CSS
   `font-palette` can select it, while Flutter's default rendering uses palette 0 and needs a
   deliberate app-side decision.

#### Niqqud Noto on modern/literary unpointed Hebrew (Project Ben-Yehuda)

1. **High conflict rate with modern/literary Hebrew pointing.** PBY's `txt/` pointing is
   partial, so exact full-mark comparisons understate compatibility. Two measures:
   - all 682 works with any pointing: 171,402 human-pointed words aligned; exact mark tuple
     **40.94%**, letters **63.89%** (70,163 exact words; 460,621/721,019 exact letters);
   - a conservative compatibility check on the 120 most-pointed works (337,640 human marks;
     133,742 matched pointed words): exact **42.68%**; **67.85%** non-conflicting with every
     human mark on a letter; **32.15%** conflicting (41,147 vowel conflicts, 1,845
     dagesh/shin/sin conflicts). Human-unmarked letters were ignored, so this is a lower bound
     on conflicts.

2. **Contextual homographs are resolved with Biblical/lexical priors, often wrongly for modern
   prose.** Frequent conflicts in the sample (gold PBY -> font output):
   - `את` `אַתְּ` (you f.s.) vs `אֶת` (object marker) — 249;
   - `אל` `אֵל` (God) / `אַל` (not) vs `אֶל` (to) — 187 + 128;
   - `הנה` `הֵנָּה` vs `הִנֵּה` — 174;
   - `לו` `לוּ` (if only) vs `לוֹ` (his) — 133;
   - `עם` `עָם` (people) vs `עִם` (with); `אם` `אֵם` (mother) vs `אִם` (if);
   - `שם` `שֵׁם` (name) vs `שָׁם` (there); `דבר` `דַבֵּר` vs `דִּבֶּר`;
     `רצח` `רֶצַח` vs `רֹצֵחַ`; `אדוני` `אֲדוֹנִי` vs `אֲדוֹנָי`;
     `אתה` `אָתָּה` vs `אַתָּה`; `אני` `אָנִי` vs `אֲנִי`; `מות` `מָוֶת` vs `מוֹת`.
   These are real reading errors in modern Hebrew, not merely missing partial marks.

3. **Dagesh and shin/sin rules differ from modern/PBY conventions.** 1,845 conflicts in the
   compatibility sample involve dagesh or shin/sin. Examples: `בֶּן` -> `בֶן`, `דָּעַת` ->
   `דָעַת`, `כָּבְדָה` -> `כָבְדָה`, `בְּעִקְּבוֹתָי` -> `בְעִקְּבוֹתַי`, `יִטְּשׁוּכֶם` ->
   `יִטְשׁוּכֶם`, plus differing dagesh placement in words such as `אוכל` and `משתלמים`.

4. **Foreign names, loanwords and Yiddish/Hebrew-script words get fabricated Biblical
   vocalisations instead of being left unpointed or treated specially.** Examples from PBY:
   - `חוואלסון` -> `חוָואֲלִסוֹן` (gold `חוואָלסון`);
   - `ערראנד` -> `עָרְרְאֶנְד`; `בראפמאן` -> `בְּרֹאפָמָאֵן`;
   - `קליאטשקא` -> `קְלֵיאַטְשִׁקָא`; `צימרמאן` -> `צִימְרְמָּאֵן`;
   - German names in PBY's *Wilhelm Tell*: `הרמן` -> `הָרְמֹּן`, `קונרד` -> `קוֹנִּרַד`,
     `שמיד` -> `שֶׁמִּיָּד`, `וילהלם` -> `וִילְהֵלְם`.
   Unknown/OOV words should not be guessed by the same biblical fallback as known Hebrew words.

5. **Modern vocabulary still falls back to biblical readings.** Examples from the corpus:
   `מחשב` -> `מְחַשֵּׁב` ("computes/thinker") instead of modern `מַחְשֵׁב` ("computer");
   `מוזיאון` -> `מוּזִיאֵוֹן`; `אוניברסיטה` -> `אוּנִיבֶרְסִיטָה`;
   `טלפון` -> `טֵלֵפוֹן`; `תיכף` -> `תֵּיכֶף`. The built-in lexicon/rules are Tanakh-
   and classical-oriented, not modern Hebrew.

6. **Acronyms and abbreviations are vocalised as ordinary words (or left inconsistently
   untouched).** Observed:
   - `ש"ץ` -> `שֶׁ"ץ`, `לפנה"ס` -> `לְפִנָּה"ס`, `רמב"ם` -> `רָמְבָּ"ם`, `תנ"ך` -> `תָּנָ"ךְ`,
     `וכו'` -> `וְכוּ'`, `א״ב` -> `א״בְּ`;
   - `ז"ל`, `ע"י`, `בס"ד`, `ח"י`, `ר'` stay unpointed.
   A gershayim/geresh/acronym rule is needed and an option to leave abbreviations alone.

7. **Single-letter words can remain unpointed.** E.g. `ג`, `א`, `י`, `ב`, `ה` in PBY's
   pointed text get no marks from the font; 171 human-pointed word tokens in the corpus-wide
   comparison received no font mark at all.

8. **The Tetragrammaton is vocalised as `יְהוָה`.** This may be unacceptable or misleading for
   readers; provide a policy/option (leave unpointed, or user-selected reading) rather than a
   fixed default.

9. **No modern vs biblical mode or partial-marking option.** Besides `ss02` (raw consonantal),
   there is no way to ask for only dagesh/shin dots, to leave OOV words bare, or to suppress
   vocalisation of proper names/acronyms. A default reader that points all modern prose will look
   noisy and frequently wrong even where the marks are valid in some other Hebrew period.

#### Both fonts / integration

- Auto-added marks render in writing-aid blue (palette 0) in Chromium and Flutter; manual marks
  stay in the text colour. Select palette 1 (black ink) or expose the writing-aid palette as an
  app option if the reading view should keep normal ink.
- Shaping speed in HarfBuzz is modest rather than interactive-fast: about 4.3k Hebrew words/s
  and 6.7-7.7k Greek words/s in these single-thread tests. This is fine for a page but should be
  measured in Flutter/WebKit/WASM for large passages and low-end phones.
- No missing-glyph or layout failure was seen on the new corpora; automatic tests for corpus-level
  shaping are not yet part of this repository.

### Planned work

- [ ] **Greek coverage:** add Byzantine/patristic vocabulary, proper names, enclitic/grave
      context and iota-subscript rules; test against the RP2018-2023 corpus and a patristic
      sample (Migne/Calfa) without regressing SBLGNT or held-out Perseus/PROIEL.
- [ ] **Greek punctuation-free mode:** add an OpenType feature or build option for unpunctuated
      sources that disables contextual grave/enclitic flips, or document a required
      punctuation-preserving input variant. Test with CrispFolio's `byzantine-nt` TEI.
- [ ] **Hebrew modern/literary layer:** either separate modern Hebrew lexicon/rules or a
      conservative mode that leaves OOV words, proper names and acronyms unpointed; benchmark on
      PBY with a fully-pointed held-out subset instead of partially-pointed text.
- [ ] **Hebrew acronym/geresh/gershayim/proper-name protection** and a policy for the
      Tetragrammaton; include tests from PBY examples above.
- [ ] **Hebrew dagesh/shin/sin alignment with modern pointing conventions**, including prefixes
      and final forms, measured by conflict rate rather than only exact full-mark match.
- [ ] **Single-letter words:** inspect why some one-letter PBY tokens get no GSUB output and
      add rules where appropriate.
- [ ] **Reader integration:** choose default COLR palette (black vs writing-aid blue), expose a
      raw/partial pointing switch, and benchmark shaping in Flutter and browser WASM.
- [ ] **Reproducible benchmark:** add these corpus checks to an evaluation script with pinned
      corpus hashes and at least a small fixture set so problems above stay fixed or tracked.

## 2026-12-25 later: additional Greek editions and Sefaria Hebrew works

CrispFolio added more unvocalized texts and spot-checked both fonts on them:

- **`greek-nt-editions`** (135 books): Westcott–Hort, Elzevir, Stephanus, Scrivener and
  Antoniades from `byztxt` (public domain, converted from Beta Code to Unicode). All sample
  passages shape with PolytonicGentium without missing glyphs. The same Byzantine/name errors
  seen on RP2018 occur (e.g. `ιερουσαλημ` -> `ἰερουσαλήμ` rather than `ἱερουσαλήμ`,
  `πιλατος` -> `πιλᾶτος`, `καπερναουμ` -> `κἄπερναουμ`). The unpunctuated editions
  (Westcott–Hort, Elzevir, Stephanus, Scrivener) suffer the same live grave-flip problem as the
  mirrored RP TEI; Antoniades keeps punctuation and bracketed readings. All-CAPS edition headings
  (`[ΤΟ ΚΑΤΑ ΜΑΤΘΑΙΟΝ ...]`) are left unaccented by design.
- **Sefaria Hebrew works** (43): 33 unpointed Tosefta tractates (Lieberman edition, CC BY 4.0)
  and 10 unpointed public-domain classics (Shulchan Arukh, Guide for the Perplexed, Eight
  Chapters, Akeidat Yitzchak, Wars of the Lord, HaEmunot veHaDeot, Ohr Hashem). NiqqudNoto
  renders them without missing glyphs, but the same modern/rabbinic problems occur; for
  example Tosefta Berakhot 1:1 `מאמתי` is vocalized `מַאֲמִתִּי` instead of the intended
  `מֵאֵימָתַי` reading, and acronyms/abbreviations such as `עכו"ם` and `עכ"פ` get lexical
  vocalisation. These corpora should be added to the reproducible conflict benchmark planned
  above.

### 2026-12-25 later additions: Midrash and minor tractates

CrispFolio also added 21 Sefaria midrashim and 13 Vilna minor tractates (34 unpointed Hebrew/Aramaic
works). Spot checks with NiqqudNoto show no missing glyphs; manual niqqud embedded in biblical
quotations inside Bereshit Rabbah is preserved. The same limitations apply: acronyms/abbreviations
and Aramaic words in minor tractates receive ordinary Hebrew vocalisation (e.g. `ספרים` / `עכו"ם`
and Talmudic abbreviations), and some works are only partially pointed in Sefaria. Include these
collections in the planned Hebrew conflict benchmark.
