# Hebrew and Greek benchmarks

[Project overview](../../README.md) · [Guide index](README.md)

## New default-reading benchmarks · 26 December 2026 – 1 January 2027

The [paired report](../../dist/benchmark_defaults.json) lists the exact font hashes, edition hashes, sources, gains and losses for each work. We used HarfBuzz with default features on bare input and counted exact word matches. A single wrong mark loses the word. See the [breakdown by reading](../../PLAN.md#paired-reading-changes-grouped-by-prediction), the [Greek guard study](../../experiments/greek-guards/report.md) (`6.107 → 6.108`), the [Greek pitch-only error study](../../experiments/greek-pitch/report.md) (`GR-HQ-1`–`GR-HQ-7`, `6.108 → 6.114`), and the [Hebrew niqqud error study](../../experiments/hebrew-errors/report.md) (`HEB-HQ-1`–`HEB-HQ-3`, `2.008 → 2.010`).

| Sample | Scored words | Previous | Current | Net correct |
|---|---:|---:|---:|---:|
| Greek, ten additional works (6.105 → 6.114) | 151,369 | 145,807 (96.326%) | 146,226 (96.602%) | +419 |
| Hebrew, eight complete commentaries (2.006 → 2.010) | 372,258 | 326,841 (87.800%) | 328,402 (88.219%) | +1,561 |

**Greek 6.105 → 6.114.** Across `6.106`–`6.113`, we added punctuation after `οὐ`, elision in `ἆρ’`, conditional `ᾖ`, boundary-aware `ss08`, modal `ἂν ᾖ` after `Pass 2B`, obligatory partial-word phonological rules (`GR-HQ-2`), orthotone `ἔστι(ν)` and relative `ὃ`/`οἳ`/`αἳ` rules (`GR-HQ-3`), word-final iota-subscript circumflex (`Pass 4B-2a`), elision retention, and capitalized `Τί`/`Τίς`/`Τίνα` (`GR-HQ-4`), Smyth §163/§176 long-final `-ᾳ`/`-ῃ`/`-ῳ` limitation (`Pass 4B-2b`/`4B-2c`, `GR-HQ-5`), and `Pass 4B-2d` Smyth §183a paroxytone cleanup + 40 conflicting-breathing/subscript/diaeresis `typed_guard` forms (`GR-HQ-6`). In **6.114** (`GR-HQ-7`), we extended `Pass 4D` (`Smyth §183c`) to paroxytone datives in `-ᾳ`/`-ῃ`/`-ῳ` (`λόγῳ ἐστίν`, `τούτῳ ἐστίν`, `ἐνεργείᾳ ἐστίν`) and 12 unaccented disyllabic enclitics after paroxytones (`τινός`, `τινί`, `τινά`, `τινές`, `τινῶν`, `τινάς`, `ποτέ`, `ποθέν`, `φησί(ν)`, `φασί(ν)`), accented `εἰσί(ν)` at clause start and after `ὡς`, added `ἦ δ’`/`ἦ μήν`/`ἦ μέν`/`ἦ ῥα` in `typed_guard`, tagged `enclitic_space` before elided `γ’`/`τ’` (`οἷόν τ’`, `ὅ γ’`, `οἵ τ’`), extended `Pass 4B-2a` to `-ᾷς`/`-ᾷν`/`-ῇν`/`-ῷς`/`-ῷν`, and added `ὅ οἱ`. Across the ten [CrispFolio Vetera Novis texts](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/5548ba48f4e478774f2b653d4da217c8554c94e6) (Aristotle’s *De mundo*, *Politics* and *Rhetoric* and the Platonic *Alcibiades I*, *Hippias Major*, *Hipparchus*, *Hippias Minor*, *Menexenus*, *Minos* and *Theages*), 6.114 corrected 451 words and introduced 32 errors (`+419` net vs 6.105; `+147 / −6` = `+141` net bare and `+166 / −6` = `+160` net pitch-removed vs 6.113). We excluded sentences with unresolved combining marks after NFC or pitch removal. UD Perseus rose to 93.42% exact (`93.79%` grave-agnostic), Perseus 5% held-out rose to 94.53% (`95.51%` grave-agnostic), and PROIEL held at 96.39%.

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

## Verified End-to-End HarfBuzz Benchmarks

These evaluations shape the compiled TTFs with HarfBuzz. Scripture results measure reproduction of training editions. The other sets test generalization with the caveats below. The [Hebrew](../../dist/benchmark_hebrew.json) and [Greek](../../dist/benchmark_greek.json) reports include timings, which depend on machine and load.

### 1. Biblical & Classical Hebrew — Niqqud Noto 2.010

Built on [Noto Serif Hebrew](../../base/OFL-notoserifhebrew.txt) (SIL OFL 1.1) with 447,245 compiled rule entries, 125 lookups and 1,067 glyphs. The lexicon combines Tanakh, rabbinic, literary and modern Hebrew. The reduced comparison ignores dagesh except dots on vav.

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

### 2. Ancient Greek — Polytonic Gentium 6.115

Use [Complete bare words only](https://crispstrobe.github.io/crisp-diacritics/#greek?flags=bare&text=ἁ%20ἀγαθος%2C%20ανθρωπος) when transcribing a mixed edition. For example, `ἁ ἀγαθος, ανθρωπος` becomes `ἁ ἀγαθος, ἄνθρωπος`. The default still restores missing pitch. The guard recognizes precomposed marked vowels and rho after shaping normalization. It does not recognize every standalone combining mark. Unmarked words adjacent to protected words can still acquire accents.

**What changed in 6.105–6.115.** Across **6.105–6.114**, we added diagram-label and `του` guards in `ss08`, exposed protected-word boundaries (`6.107`), moved modal `ἂν ᾖ` after `Pass 2B` (`6.108`), and shipped six train-verified `GR-HQ` pitch-recovery waves (`6.109`–`6.114`: Smyth §163/§176/§180a/§183a/§183c/§183e/§187a/§187b/§187c/§214/§216 phonological rules, `Pass 4C-1` relative `ὃ`/`οἳ`/`αἳ`, `Pass 4B-2` iota-subscript limitation & coda circumflex, `Pass 4D` disyllabic enclitics after paroxytones, `ἦ` formulas, elided `γ’`/`τ’`, and 64 conflicting-breathing/subscript/diaeresis `typed_guard` forms). In **6.115** (`GR-HQ-8`), train-verified rules add scoped proclitic `ἐκ → ἔκ` before `τε`/`γε`/`τ’`/`θ’`/`γ’` (`Smyth §183e`, preserving orthotone `ἐκ τινῶν`), tag `enclitic_space` before elided `θ’`/`μ’`/`ῥ’` and Ionic `μευ`, fix `Pass 4C` throwback across retained iota subscript (`Μενέλεῴ τε`), add `Pass 4C-3` (`Smyth §185` enclitic chains guarded against already-accented followers), add `Pass 4B-3` (`Smyth §175` anastrophe of `πέρι`/`πάρα`/`μέτα`/`ἄπο`/`ὕπο` before punctuation, guarded against `..`), and add high-purity `Πῇ`/`πῇ`, capitalized `Ἆρ’`, `ἦ μάλα`, `ὅτι εἰσί(ν)`, and `οἶδ’ ὅ` rules (`+106 / −2` = **`98.15%`** pitch-only precision and `+51 / 0` = **`100.00%`** bare precision across 37 editions, crossing **`95.0%`** on the retained-mark subset; `+182` pitch-removed / `+83` bare across 57 works; **0** regressions across SBLGNT, UD, and 40 intact editions; [`experiments/greek-pitch/report.md`](../../experiments/greek-pitch/report.md)).

| [Intact editions](../../dist/benchmark_greek_intact.json) | Words | Already marked | Changes, default | Changes, ss08 6.104 | Changes, ss08 6.115 |
|---|---:|---:|---:|---:|---:|
| [20 development readings](https://crispstrobe.github.io/crisp-diacritics/#greek?works=development) | 253,576 | 243,379 | 375 | 85 | 65 |
| [10 earlier comparisons](https://crispstrobe.github.io/crisp-diacritics/#greek?works=intact) | 219,138 | 211,535 | 325 | 67 | 48 |
| [10 fresh readings](https://crispstrobe.github.io/crisp-diacritics/#greek?works=fresh) | 241,871 | 230,591 | 294 | 62 | 31 |
| **40 readings** | **714,585** | **685,505** | **994** | **214** | **144** |

Across all 40 readings, `ss08` in 6.115 matched 70 more words than 6.104 with **0** regressions and **0** already marked words changed. Fewer changes mean closer agreement with the source. These figures do not measure recovery from bare input.

The first 30 texts informed the rules. The fresh comparison includes *Prior Analytics*, *Meteorology*, *On Indivisible Lines*, Ammonius on *De interpretatione* and six Platonic dialogues. We used these ten to check the candidate before correcting a label-sequence regression in the earlier texts. Their totals were unchanged by that correction. Older training data may overlap.

**Masked controls on the ten fresh texts.** `ss08` in 6.115 preserved **3,249/3,249 (100%)** recovery of `τοῦ` after stripping that form, and raised recovery of stripped isolated marked capitals (`Ἡ Ὁ Ὦ Ἢ Ἤ`) from **24/60 (40.0%)** in 6.104/6.106 to **58/60 (96.67%)** (+34). Each control strips one class at a time and retains surrounding text.

**Browser export in 6.105.** The Dart web build agreed with HarfBuzz on 1,000/1,000 inputs in ss08 mode after NFC normalization. We sampled 25 passages per fresh work and tested each intact, with pitch removed, in decomposed form and without marks. This measures agreement between implementations, independent of whether the reading is correct.

The [pinned CrispFolio sources](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/5548ba48f4e478774f2b653d4da217c8554c94e6) are evaluation inputs only. The report records paths, rights labels and SHA-256 digests. To repeat the comparison, run the following after installing the evaluation dependencies.

```sh
git show d55f00b:dist/PolytonicGentium.ttf > /tmp/PolytonicGentium-6.104.ttf
python scripts/audit_greek_editions.py --baseline /tmp/PolytonicGentium-6.104.ttf --download --jobs 2
```

Built on [Gentium Plus](../../base/OFL-gentiumplus.txt) (SIL OFL 1.1) with 160,314 rule entries, 204 lookups and 6,919 glyphs. Training includes the SBLGNT, Byzantine New Testament, Swete Septuagint, Perseus and Universal Dependencies. The reduced comparison ignores pitch accents.

| Bare input | Words | Exact letters | Exact words | Words, reduced |
|---|---:|---:|---:|---:|
| SBLGNT (all 7,927 verses exact) | 137,554 | 100% | 100% | — |
| UD PROIEL (Herodotus) | 13,314 | 99.13% | 96.39% | 99.18% |
| UD Perseus (Athenaeus) | 18,599 | 98.39% | 93.44% | 97.99% |
| Perseus held-out works | 62,555 | 98.73% | 94.59% | 98.61% |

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
