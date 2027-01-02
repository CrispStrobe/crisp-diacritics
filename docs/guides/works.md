# Results by work and reproduction procedures

[Project overview](../../README.md) · [Guide index](README.md)

## Results by work

The playground lists [57 Greek readings](https://crispstrobe.github.io/crisp-diacritics/#greek?works=overview) and [86 Hebrew texts](https://crispstrobe.github.io/crisp-diacritics/#hebrew?works=overview). Choose a collection, filter by title and follow the work link to the source. Comparisons weight each word equally.

### Greek

| Author or edition | Readings | Words | Bare | Pitch removed | Partial subset, 6.102 → 6.115 |
|---|---:|---:|---:|---:|---:|
| Plato | 15 | 283,429 | 96.23% | 97.19% | 87.06% → 96.31% |
| Aristotle | 13 | 331,837 | 96.02% | 97.00% | 86.21% → 95.48% |
| Pseudo-Dionysius | 3 | 36,437 | 90.54% | 91.97% | 83.41% → 87.62% |
| Proclus | 3 | 216,873 | 92.67% | 93.83% | 87.80% → 92.34% |
| Swete, apocrypha and related texts | 16 | 104,324 | 94.95% | 95.72% | 93.24% → 95.02% |
| Other Greek prose | 7 | 86,343 | 96.18% | 96.90% | 90.41% → 96.14% |

Across 1,059,243 words, bare input yielded 1,007,424 matches, 3,936 more than 6.102 (+83 over 6.114). Removing only pitch yielded 1,017,887 matches, up from 988,948 in 6.102 (+182 over 6.114). Among the 380,942 words with both a retained mark and a missing pitch accent, 361,523 matched (94.90%), up from 333,987 in 6.102 (+116 over 6.114). There were 0 conflicts on 466,196 words retaining marks.

We set aside [20 additional works](https://crispstrobe.github.io/crisp-diacritics/#greek?works=readers) for the comparison with 6.102. The [report](../../dist/benchmark_greek_readers.json) covers seven Plato dialogues, six Aristotle works and texts attributed to Albinus, Alcinous, Ammonius, Dexippus, Macarius, Plutarch and Porphyry. Of 91,133 partially marked words, 87,293 matched, up from 79,718 in 6.102 (87.47% → 95.79%, +35 over 6.114). Bare input gained 1,073 matches in 253,576 words (+33 over 6.114). Original model training may overlap these works. Six CC BY-SA Vetera Novis texts were used for evaluation only.

The evaluation counts breathings, diaeresis, subscript and pitch, including words with no marks. Multi-letter capitals and vowel quantity are outside the comparison. Fifteen sentences with residual combining characters after NFC were excluded. The Vetera Novis comparison reads Greek edition paragraphs and omits headings and notes.

- The Plato and Aristotle Readers supply the Greek texts via CrispFolio. Several works also occur in the reconstructed Perseus training list. Four Aristotle works without a listed training counterpart scored 95.38% from bare input across 92,633 words. Plato’s *Laches* falls in the reconstructed work split and scored 94.88%. The original training revisions are unknown.
- The [Dionysius and Proclus report](../../dist/benchmark_greek_tei.json) covers the Vetera Novis texts of *Mystical Theology*, *Divine Names*, *Celestial Hierarchy*, *Elements of Theology* and the *Cratylus* commentary. The [other Greek readings](../../dist/benchmark_greek_works.json) include Proclus on the *Republic* (Kroll, University of Leipzig via First1KGreek). No corresponding training works were identified for these authors. Quotations can overlap.
- Swete was used in training. The 16 readings include two versions each of Susanna and Bel and the Dragon. Rights labels and upstream URLs are in the reports. No First1K or Swete source text is redistributed.

A separate [Vetera Novis Greek commentary stress panel](../../experiments/greek-vetera-commentaries.json)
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

**Rashi on the Torah.** On [five commentary volumes](../../PLAN.md#hebrew-cross-check-on-rashi) with 128,711 pointed words, Niqqud Noto 2.006 restored 107,743 exactly (83.71%) by default and 105,381 (81.87%) with the Mishnah option. Default pointing won in all five volumes. This separate edition check has no training-overlap screen. It counts words with at least two letters and a supplied mark.

| Edition group | Marked words | Exact words | After five-word overlap screening |
|---|---:|---:|---:|
| Kaufmann Mishnah, 61 tractates, default | 180,705 | 78.25% | 76.94% |
| Pirkei DeRabbi Eliezer and Sifrei Devarim | 113,914 | 89.62% | 88.72% |
| Medieval Hebrew, six works | 352,303 | 86.73% | 85.86% |
| Mesillat Yesharim | 30,234 | 87.55% | 86.92% |
| Bnei Machshava Tova and Mei HaShiloach | 188,492 | 86.61% | 85.96% |
| Wisdom of Solomon, Warsaw 1885 | 5,982 | 82.11% | 82.13% |
| Pesach Haggadah, including Aramaic passages | 5,459 | 84.34% | 78.74% |

**[Mishnah readings](https://crispstrobe.github.io/crisp-diacritics/#hebrew?works=kaufmann)** uses 2,643 rules derived from 43 public-domain tractates in Dan Be’eri’s edition based on the Kaufmann manuscript. We reserved 18 other tractates for this [comparison](../../dist/benchmark_mishnah.json). Exact matches rose in all 18, from 40,566 to 43,921 of 51,565 marked words (78.67% → 85.18%) with `ss06`. After overlap screening, agreement rose from 77.26% to 84.29%. The default in 2.005 had 40,473 matches (78.49%). Use the option specifically for this tradition. Bible measurements use the default.

The [21 pointed Hebrew editions in CrispFolio](https://huggingface.co/datasets/cstr/crispfolio-sources/commit/2e6d641fd030eb4ae9c2b1310571420bce3fb36f) include the eight commentaries above. We keep those separate from the older edition groups.

Scores compare all normalized niqqud on eligible reference words with at least one mark. Single letters and recognized abbreviations are excluded. The [Hebrew report](../../dist/benchmark_hebrew_works.json) records the version, licence, hash and counts for each edition. The two Kaufmann files for Ta’anit and Pirkei Avot reported an unknown licence and were excluded. The screen removes words in matching five-word runs against the WLC and non-literary training candidates. It cannot catch shorter phrases, literary overlap or hand-built rules. Editorial pointing conventions also affect scores.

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

**Greek pitch-only error breakdown (`GR-HQ-1`–`GR-HQ-8`).** Across 37 Greek editions (516,553 scored words; 181,377 words retaining non-pitch marks and needing pitch recovery; **0** supplied-mark conflicts on 221,443 words), `Polytonic Gentium 6.115` reaches `95.672%` bare exact (`+0.010%` over `6.114`, **`+51 / 0` = `100.00%` precision**), `96.561%` pitch-removed exact (`+0.020%` over `6.114`, `+1.102%` over `6.108`), and `95.022%` on the retained-mark subset (`172,348 / 181,377`, up from `94.986%` in `6.114`, `94.870%` in `6.113`, `94.805%` in `6.112`, `94.665%` in `6.111`, `94.054%` in `6.110`, `93.708%` in `6.109`, and `92.272%` in `6.108`; `6.114 → 6.115` **`+106` gains vs `2` losses = `98.15%` precision**). Of the `17,766` remaining pitch-removed mismatches (down from `17,869` in `6.114` and `23,459` in `6.108`), `40.1%` are missing pitch accents (`30.1%` in enclitic contexts), `23.7%` wrong syllable, `12.2%` grave-vs-acute only, `9.6%` non-pitch differences on bare words, `6.5%` acute-vs-circumflex, `4.3%` spurious pitch, and `3.6%` enclitic double-accent; see [`experiments/greek-pitch/report.md`](../../experiments/greek-pitch/report.md).

**Hebrew niqqud error breakdown (`HEB-HQ-1`–`HEB-HQ-3`).** Across 11 Hebrew evaluation sources (564,208 pointed words: 8 CC0 Sefaria commentaries plus held-out classical, modern, and Dicta sets), `Niqqud Noto 2.010` reaches `86.426%` exact (`+0.248%` over `2.008`, cutting mismatches from `77,986 → 76,585`, `−1,401`), `88.745%` reduced (`ss01`), `94.263%` exact letters, and `88.526%` on `ss03` in-vocabulary words (`3.11%` OOV rate), improving every corpus group (`commentaries_8` `87.850% → 88.219%`, `classical_test` `83.035% → 83.046%`, `modern_test` `83.883% → 83.898%`, `dicta_test` `76.558% → 76.665%`). Across the `76,585` remaining word mismatches, `81.9%` (`62,724`) are in-vocabulary (`ss03`-known) words and `18.1%` (`13,861`) are OOV; by primary category, `66.8%` are stem/homograph differences, `17.1%` dagesh-only, `7.3%` kamatz/patach-only, `5.6%` proclitic prefix-only, `1.2%` suffix-only, `1.3%` tzere/segol-only, and `0.6%` shin/sin-only; see [`experiments/hebrew-errors/report.md`](../../experiments/hebrew-errors/report.md).
