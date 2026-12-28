# AR-HQ-20c: wider morphology and transition-specific confidence

The prior character model improved precision but had too few calibration
edits to pass the safety gate. This iteration fits both the original narrow
feature schema and a wider encoder on exactly the same author-capped fit
records. It also compares the shipped Q8 LSTM using its exact local WASM model.

## Data and method

[62 immutable input pins](morph-inputs.json): 21 fit inputs from eight authors,
10 transition-calibration inputs, four untouched policy-validation inputs
and 27 intended test inputs. Additional fit material includes the legal books
of al-Kulaynī, further al-Ṭūsī volumes, al-Ǧāḥiẓ's *Bayān* and *Rasāʾil*,
Bar Hebraeus' psychology and al-Sarrāǧ's *Maṣāriʿ al-ʿuššāq*. The fit and
both calibration partitions use Tier A only (CC BY 4.0 or upstream-declared
Unlicense for Hadith API calibration/validation); Tier B and Tanzil are
test-only. Marks, including publisher and API marks, remain source-supplied,
not certified gold. Some anthologies contain poetry and introductions.

The fit is determined before scoring transition-calibration data. The
calibration and validation author sets are distinct from fit and each other.
Some prior test authors are now explicitly assigned to calibration or
validation, never to the new test. For test rows, exclude selected new fit
and both calibration partitions, original article training rows, full
previous case/neural training and development source rows, and recorded
earlier case, neural and compound candidate samples when present. Exclusion
uses exact normalized rows and overlapping eight-word passages. Source
families and some older diagnostic editions recur, and original font
training exposure is unknown. This is a new passage reserve, not a fully
blind test of the entire historical system. Four intended inputs have no
marked words after screening; no accuracy claim is made for them.

The capped fit has **55,809 observed comparable endings**. Both neural
networks use the same seeded NumPy training and author weights. The wider
model preserves all characters up to 16, extends the word window to seven,
and adds potential preposition, conjunction, governing particle, relative,
demonstrative, verbal prefix and nominal/pronominal suffix features. These
are surface cues, not asserted morphological analyses. The same-fit narrow
model is the matched ablation; it has 10,271 parameters, the wider model
29,911. The older frozen model and hashed affix control are also compared.
All learned residuals protect accepted earlier corrections and preserve
inner vowels, the presence/count of marks and shadda.

### Transition-specific calibration

For each candidate arm (narrow, wide or agreement), independently enumerate
eight fixed confidence cutoffs per vowel transition. Require ≥20 known edits,
at least two authors each supplying three known edits, ≥85% observed
precision, nominal one-sided Wilson lower bound ≥70%, positive exact-word
gain, and no net exact-word or final loss for any observed calibration
author. The Wilson bound is only a support heuristic: correlated passages
do not establish independent Bernoulli trials. Choose the largest aggregate
exact gain, then final gain. Freeze thresholds and validate on a separate
four-author partition, requiring ≥25 known edits, ≥80% precision, positive
exact gain and no net loss for any validation author. Failure does not cause
threshold retuning, genre routing or automatic fallback.

The transition calibration selects the **wider model** with 8
supported transitions. It fixes 720 of 811 known
edits (88.8%), spoils 32,
and gains 566 exact word matches. Validation fixes
145 of 160 known edits (90.6%),
spoils 10 and gains 103 word matches.
However Muḥammad Kurd ʿAlī regresses; the gate **fails**. Retain the candidate
for diagnostic evaluation only.

## Paired reserve

| Source family | Marked words | Kitab | Crisp Prose | Reporting-only | Previous case | Previous neural | Same-fit narrow | Wide | Agreement | Transition |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| hadith-api | 16,089 | 11,534 | 11,600 | 12,077 | 12,152 | 12,147 | 12,177 | 12,176 | 12,184 | 12,187 |
| tashkeela | 39,565 | 24,034 | 24,108 | 24,575 | 24,605 | 24,602 | 24,610 | 24,625 | 24,603 | 24,602 |
| tanzil | 4,366 | 3,791 | 3,791 | 3,740 | 3,733 | 3,737 | 3,739 | 3,730 | 3,740 | 3,736 |
| scholarly-graeco-arabic | 3,364 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| hallberg | 7,593 | 959 | 959 | 964 | 966 | 963 | 965 | 962 | 963 | 964 |
| ebible | 10,713 | 7,333 | 7,527 | 7,572 | 7,589 | 7,576 | 7,572 | 7,581 | 7,576 | 7,584 |
| **Total** | 81,690 | 47,652 | 47,986 | 48,929 | 49,046 | 49,026 | 49,064 | 49,075 | 49,067 | 49,074 |

| Arm | Exact net | Fixed | Spoiled | Wrong→wrong | Unknown | Final net | Known-edit precision |
|---|---:|---:|---:|---:|---:|---:|---:|
| prior-neural | +97 | 142 | 14 | 10 | 89 | +128 | 85.5% |
| same-fit-narrow | +135 | 182 | 16 | 11 | 86 | +166 | 87.1% |
| morph | +146 | 261 | 52 | 29 | 329 | +209 | 76.3% |
| linear | +74 | 279 | 57 | 52 | 462 | +222 | 71.9% |
| consensus | +138 | 194 | 12 | 11 | 93 | +182 | 89.4% |
| transition | +145 | 261 | 58 | 15 | 307 | +203 | 78.1% |
| previous-case | +117 | 323 | 111 | 92 | 630 | +212 | 61.4% |

The wider representation modestly increases exact and supplied-final
matches over the same-fit narrow model, but makes more incorrect changes.
The predetermined agreement diagnostic is safer than the learned transition
filter on this reserve and improves on the older neural arm. This is
post-selection diagnostic evidence, not permission to promote agreement.
The transition arm loses four exact words in Tanzil, five in al-Āǧurrī
(despite seven net supplied-final gains), and one in the Brethren of Purity.
It also cannot validate unlabeled Galen edits.

### Existing Q8 LSTM on a paired subsample

A deterministic fixed 32-reader-group sample per work, or all if fewer,
preserves reader group boundaries. Only long groups are split at a word
boundary at 512 UTF-16 code units. The published Q8 WASM and GGUF bytes
are SHA-256 checked, with no network or retraining. All 736 selected groups
align; no failures are silently dropped. The same 3,255 marked words and
9,984 supplied positions are used for each arm.

| Arm | Exact marked words | Recovered supplied positions |
|---|---:|---:|
| kitab | 1,967 | 8,765 |
| prose | 1,985 | 8,786 |
| q8 | 1,846 | 8,541 |
| transition | 2,037 | 8,845 |
| morph | 2,035 | 8,844 |
| prior-neural | 2,035 | 8,842 |

This sample is not a full LSTM benchmark. Because the Q8 model rediacritizes
all positions (rather than only supported final marks), its errors and gains
cannot be directly interpreted as residual correction precision.

## Reproduce

From this directory, prepare the article, previous case and previous
neural artifacts as described in [case.md](case.md) and [neural.md](neural.md).
Then (CPU-only):

```sh
node --expose-gc --max-old-space-size=2000 morph_prepare.mjs cache article.bin narrow-features.json morph-features.json dev.json linear.f32 meta.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python neural_train.py narrow-features.json narrow.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python neural_train.py morph-features.json morph.json
node test_morph.mjs morph.json
node --expose-gc --max-old-space-size=2200 morph_eval.mjs cache article.bin narrow.json morph.json old-neural.json old-case.bin dev.json linear.f32 meta.json morph-report.json
```

[Committed numerical report](morph-results.json) preserves every work, the
paired Q8 comparisons, model hashes, fit counts, selected transition rules
and validation results; the offline evaluation regenerates the full
threshold grid. No model or corpus payloads are added to the font
repository; no default or production runtime changes. NumPy/BLAS differences
can affect training bytes. Old artifact hashes are checked.

## Acquisition and next work

The current CrispFolio corpus was audited; no additional dense, documented
human-vocalized classical prose was found in the new manifest at the start
of the experiment. Three missing Hallberg/Hindawi classical editions were
subsequently retrieved and checked against both their publisher colophons
and original metadata (al-Ḫwārizmī's *Mafātīḥ al-ʿulūm*, Ibn al-Ǧawzī's
*Aḫbār al-ḥumqā*, and Louis Cheikho's four Graeco-Arabic treatises).
These are partial/unverified, not new training labels for this result.
Noor-Sharaye (DOI 10.5334/johd.572, Zenodo 21481222, CC BY 4.0) is a promising
manually validated morphology benchmark, not continuous e-text or validated
ending gold; its repository file request returned HTTP 403 here. Do not
import until byte-verified and schema-reviewed.

Next: improve abstention using hierarchical agreement and transition
support across independently edited genres, with a new untouched validation
reserve. Preserve scripture and legal controls, compare on explicitly
labeled empty positions when available, and do not infer missing marks as
negative labels. No default changes until a policy genuinely clears all
gates.
