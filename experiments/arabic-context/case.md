# AR-HQ-20: learned contextual final-vowel substitutions

2026-12-28. This is a new CPU-trainable residual classifier, not a change to
the default Arabic font or CLI. It learns vowel substitutions on top of
the frozen article bundle with the optional reporting-only policy. The
model is small enough to fit and run locally without a GPU.

## Training and calibration

The [input registry](case-inputs.json) pins every file and credit. The
original article bundle stays byte-identical. Additional fit sources are
five volumes of al-Ṭūsī and Ibn Qūlawayh (Thaqalayn, CC BY 4.0).
These authors were used for earlier evaluation work and are explicitly
assigned to fitting only for this new research arm. Mark provenance remains
source-supplied and unverified, so the classifier is not certified gold.
Calibration uses two al-Ṣadūq works and Nahǧ al-balāġa (separate authors,
same platform). All 33 test inputs belong to other author and source families.
The old article fit used al-Kulaynī and al-Māwardī; both are excluded from the
new test.

Screen the added fit against all old article training rows and all calibration
records using normalized row identities and shared eight-word passages.
The test records are screened against fit, calibration and preceding tests,
after selection. Prior font training exposure and earlier evaluation-driven
development cannot be excluded. These are source-family holdouts for the
new classifier, not a blind benchmark of the entire historic system.

After the overlap screen, 577 fitting records (39,996 words) remain.
There are 30,880 eligible positions, of which 2,264 lack a supplied
ending and 192 have incomparable marks. Train on 28,424 comparable
labels. No unlabeled position is treated as genuinely bare. Because there is
not yet a reliable bare-label corpus, the learned arm never inserts or
removes a mark or changes shadda. It also never overrides the prior's
accepted correction or changes an internal vowel.

Compare three nested hashed multiclass perceptrons with four seeded epochs,
7 final-vowel classes and 32,768 feature buckets:
- Word-only plus baseline mark and neighboring intra-word mark.
- Add neighboring words, boundary cues and name-chain roles.
- Add character prefixes and suffixes (1–4 characters), word shapes and
  wider context, providing affix backoff rather than a neural character
  encoder. No feature reads reference marks from the target or neighbors.

Calibrate an abstaining margin threshold on the two calibration authors
alone. Require at least 25 known changes, at least 65% precision amongst
known changes, and no net loss of word agreement or final-mark agreement
for either author. Among passing policies choose the largest whole-word
gain, then final-mark gain, then higher threshold.

| Feature arm | Best passing margin | Exact word gain | Supplied final gain |
|---|---:|---:|---:|
| Word-only | none | — | — |
| Context | 24 | 20 | 26 |
| Affix + context | 24 | 216 | 341 |

The chosen arm gained 190 whole words in al-Ṣadūq and 26 in al-Raḍī.
Across 71,707 marked calibration words, 36,037 became 36,253 matches.
Of 759 edits, 420 correct an observed ending, 79 spoil one, 110 change
one incorrect ending into another, and 150 have no supplied reference.
The calibration stage selects the policy and freezes it before opening the
new test inputs. No Tier B labels are used for fitting or policy selection.

## Held-out evaluation

Deterministic representative samples, real HarfBuzz fonts, normalized
whole-word agreement ignoring dagger alif. As before, partial pointing means
word agreement is not equivalent to verified linguistic accuracy. The
[compact numerical report](case-results.json) includes every test work,
overlap counts, edition-specific errors, all supplied-position totals,
and the fitting/calibration statistics.

| Source family | Works | Retained rows | Marked words | Kitab | Crisp Prose font | Reporting-only | Learned arm | Learned net |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Hallberg publisher prose | 13 | 1,438 | 6,153 | 1,015 | 1,016 | 1,010 | 1,011 | +1 |
| Hadith API | 7 | 1,132 | 69,894 | 50,667 | 50,976 | 52,766 | 53,136 | +370 |
| Arabic Wikisource maqāmāt | 2 | 750 | 20,167 | 5,385 | 5,391 | 5,496 | 5,496 | 0 |
| New Tashkeela witnesses | 6 | 992 | 58,184 | 37,691 | 37,801 | 38,408 | 38,459 | +51 |
| Van Dyck Bible | 4 | 512 | 6,378 | 4,292 | 4,402 | 4,416 | 4,425 | +9 |
| Tanzil Quran (control only) | 1 | 350 | 4,050 | 3,560 | 3,560 | 3,511 | 3,509 | −2 |
| **Total** | **33** | **5,174** | **164,826** | **102,610** | **103,146** | **105,607** | **106,036** | **+429** |

Exact agreement gains 429 over reporting-only and 3,426 over original
Kitab. Supplied-mark position matches out of 498,580 are 433,181 for
Kitab, 433,791 for Prose, 437,423 for reporting-only and 438,105 for the
learned arm. Across 124,745 supplied final positions the prior matches
93,008 and the learned arm 93,690 (+682).

| Family | Edits | Fixed | Spoiled | Other known | Unknown | Word wins / losses |
|---|---:|---:|---:|---:|---:|---:|
| Publisher prose | 454 | 6 | 3 | 5 | 440 | 2 / 1 |
| Hadith API | 644 | 539 | 61 | 43 | 1 | 421 / 51 |
| Wikisource | 241 | 137 | 58 | 29 | 17 | 41 / 41 |
| Tashkeela | 502 | 259 | 146 | 69 | 28 | 186 / 135 |
| Van Dyck | 33 | 20 | 8 | 5 | 0 | 15 / 6 |
| Quran | 3 | 0 | 3 | 0 | 0 | 0 / 2 |
| Total | 1,877 | 961 | 279 | 151 | 486 | 665 / 236 |

Correction precision is 961 / 1,391 known changes (69.1%); 486 changes
(25.9%) are unscorable. The gross recovery of previously missed known
final positions is 961 / 31,737 (3.0%), before subtracting spoiled
positions. On Hadith API, precision is 539/643 (83.8%) and the model
improves whole-word agreement on all seven collections separately.
The legal-prose results are mixed, including small declines in al-Muḥallā,
Kašf al-asrār and al-Umm; the Quran control loses two whole-word matches
and three supplied marks. Publisher prose annotation is mostly sparse;
440 of 454 changes in that group have no supplied reference ending.
The aggregate gain is not a license to overlook those regressions.

**Decision:** retain all defaults. Expose a separately fitted, explicitly
named `restore-hadith-experimental` research command only. Do not select
it automatically by detecting a religious quotation, and do not recommend
it for scripture, legal prose, philosophy or scholarly transcription.
The strongest next step is more diverse human-edited Tier A prose and a
source/author-balanced learned residual gate, not lowering the selected
threshold on these test results.

## Supplemental grammar witness

CrispFolio also acquired Ibn Hišām al-Anṣārī's 14th-century
*Qaṭr al-nadā* as partially pointed direct Wikisource prose, Tier B.
The [new acquisition report](https://github.com/CrispStrobe/CrispFolio/blob/eb5b1193764dfdaa9376c8ff347b716aa3276281/docs/ARABIC_WIKISOURCE_QATR.md)
records the source revision, exact rendered-token sequence and licence.
On 120 of 121 records (one shared passage excluded against all fit and
calibration source rows), the model has 1,816 marked words and 1,562
supplied final positions. Kitab and Prose both match 69 complete words,
reporting-only 73 and the learned arm 74. Supplied-mark matches go from
1,569 / 2,862 upstream to 1,596 reporting-only and 1,600 learned.
Only 14 edits have a supplied ending: eight fixed, four spoiled and two
other wrong. The extremely low exact-word counts reflect sparse pointing;
do not interpret them as grammar accuracy. This fresh check stays separate
from the 33-work benchmark, and does not change policy selection.

The [extra pinned input](case-extra-inputs.json) and
[extra results](case-extra-results.json) permit exact replay without
refitting. No new corpus text is used for model training.

## Reproducibility and offline experiment

From this directory, with existing pinned font files and dependencies:

```sh
node run_model.mjs fit-article ./cache article.bin
node --expose-gc --max-old-space-size=1700 case_eval.mjs ./cache article.bin case-eval.json
node --expose-gc --max-old-space-size=1700 case_run.mjs fit ./cache article.bin case.bin case-fit.json
node test_case_export.mjs article.bin case.bin
node case_speed.mjs ./cache article.bin case.bin > case-speed.json
node case_summary.mjs case-eval.json case-fit.json case-speed.json
node --expose-gc --max-old-space-size=1700 case_extra_eval.mjs ./cache article.bin case.bin case-extra.json
node case_run.mjs restore-hadith-experimental article.bin case.bin input.txt output.txt
```

All artifacts are generated locally. Fit reproduces the selected weights and
calibration report byte-for-byte; the compact case bundle (124,469 bytes,
917,504 bytes uncompressed weights) has SHA-256
`79ee197e503b8e994c4ed4ed9585e332cd3a758871236b948152762a5104df72`.
It binds its policy and training manifest to the exact original article
bundle. Checksums reject damage, not malicious models from other sources.
The command preserves original letters, marked words and punctuation and
refuses to overwrite outputs. Synthetic and real-model checks passed.

On a local 14,070-word cached font-prediction run (five repetitions, median),
reporting-only took 171.5 ms (~82k words/s) versus the learned arm's 368.8 ms
(~38k words/s). This is correction latency only, excluding font shaping,
input I/O and model loading; it is not a browser or mobile benchmark.
