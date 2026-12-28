# Compound reporting names and six further Arabic e-texts

AR-HQ-18 and AR-HQ-19 (2026-12-28). The candidate handles the marker after
a reporting verb followed by عبد, one definite-article-bearing name
component, بن or ابن, and another token. It only replaces a plain kasra
with a damma, without overriding an already accepted confident prediction.
It does not change the head, dependent, preposition branch, or أبو-family
names. No production model, font, CLI mode or reader default is changed.

## New witnesses

CrispFolio acquired six additional digitized source witnesses from the
pinned Tashkeela v0.3 archive (1,405,222 words). The
[reader acquisition report](https://github.com/CrispStrobe/CrispFolio/blob/a85e772b1b6cda5eccea87db362e63ec91ca62d0/docs/ARABIC_TASHKEELA_2.md)
documents edition uncertainty and automatic-vocalization exclusions. All
six are Tier B, GPL-2.0-only, evaluation only. The reading CSVs and original
sources were byte-verified at
[HF revision d8a3617](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/d8a3617712e58f884c149fa19067125a92e490b5).
No newly acquired text enters training. They are e-texts, not an OCR
conversion, but the provenance and human editing of the supplied marks
are not independently established.

Representative deterministic samples use the existing reader segmentation
and overlap screen against the correction training and test rows, including
shared eight-word passages and duplicate rows. The most recent two
al-Kāfī books also enter the targeted controls, but both yield zero
retained compound records. Upstream font training exposure remains unknown.
These are additional source witnesses, not certified independent gold sets.

| Work | Records | Marked words | Upstream Kitab | Crisp Prose font | Article CLI | Reporting-only | Compound trial |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ibn Ḥazm, al-Muḥallā | 241 | 12,056 | 8,284 | 8,324 | 8,456 | 8,494 | 8,500 |
| ʿAbd al-ʿAzīz al-Buḫārī, Kašf al-asrār | 90 | 15,277 | 10,963 | 10,978 | 11,123 | 11,123 | 11,123 |
| Ibn Hišām, Sīra | 252 | 8,396 | 4,651 | 4,663 | 4,727 | 4,732 | 4,733 |
| Al-Wāqidī, Maġāzī | 222 | 14,081 | 7,409 | 7,428 | 7,519 | 7,536 | 7,548 |
| Al-Šāfiʿī, al-Umm (extract) | 32 | 5,075 | 3,657 | 3,666 | 3,714 | 3,717 | 3,717 |
| Al-Ṣaḥīfa al-saǧǧādiyya (attributed) | 249 | 14,150 | 9,552 | 9,593 | 9,812 | 9,815 | 9,816 |
| Total | 1,086 | 69,035 | 44,516 | 44,652 | 45,351 | 45,417 | 45,437 |

Whole-word agreement ignores dagger alif and requires the same normalized
marks as the witness. Partial pointing can count an otherwise plausible
prediction as a mismatch. The corresponding supplied-mark position matches
are 190,123 / 190,284 / 191,349 / 191,415 / 191,435 out of 215,358.
Reporting-only gains 66 exact words with no observed losses versus the
article prior. The compound trial gains another 20 with no observed losses
on this representative sample alone. These are comparison scores, not
linguistically verified accuracy or results of the font alone for CLI modes.

## Separate compound-target controls

The narrow target reserve excludes all representative selections and their
shared eight-word passages. Earlier editions also exclude prior chain
selections. Assess both changed and unchanged targets, counting edits without
a supplied final mark as unknown. Report per-input weighted unseen linked
pairs (one total vote per normalized pair per input; individual names may
still be familiar). Do not combine targeted and representative samples into a
general accuracy figure.

| Target set | Records | Marked words | Edits | Fixed | Spoiled | Unknown | Whole-word wins / losses | Weighted unseen wins / losses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Earlier reports (27 inputs) | 5 | 28 | 5 | 4 | 1 | 0 | 4 / 1 | 1 / 1 |
| Earlier other prose (32 inputs) | 17 | 90 | 14 | 4 | 0 | 10 | 4 / 0 | 3 / 0 |
| Earlier tafsīr (7 inputs) | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0 / 0 |
| Six new witnesses | 170 | 2,069 | 176 | 162 | 1 | 13 | 162 / 1 | 62 / 1 |

The new targeted records come from al-Muḥallā (45 wins), Ibn Hišām (33 wins,
one loss) and al-Wāqidī (84 wins). There were 181 compound targets with 168
supplied endings. The unseen-pair weighting retains the predominance of
gains, but both Ibn Hišām and the earlier al-Ṣadūq control contain a spoiled
supplied ending. The case cue is not universally valid. No extra marks or
internal mark changes occur. A source may follow a different editorial
convention; it is not safe to treat a known counterexample as a typo.

**Decision:** keep the compound rule an evaluation-only arm. Retain the
existing optional reporting-only mode. Avoid adding more fixed case rules
until there is better independent evidence. The next learned case classifier
should distinguish observed endings, genuinely bare endings and unknown
positions, use author/source-separated training and calibration, and be
tested against unseen witnesses with explicit abstention metrics.

## Reproduction

Use the existing pinned dependencies and training inputs. The frozen article
model rebuilt byte-exact to SHA-256
`9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90`.
The [two new al-Kāfī inputs](compound-inputs.json) and
[six Tier B inputs](compound-tier-b-inputs.json) are immutable and digest checked.

From this directory, using a fresh output directory and a cache containing
the original pinned inputs (missing inputs are fetched and verified):

```sh
node run_model.mjs fit-article ./cache article.bin
node --expose-gc --max-old-space-size=950 compound_eval.mjs ./cache article.bin reports.json --reports
node --expose-gc --max-old-space-size=950 compound_eval.mjs ./cache article.bin other.json --other
node --expose-gc --max-old-space-size=950 compound_eval.mjs ./cache article.bin tafsir.json --tafsir
node --expose-gc --max-old-space-size=950 compound_new_eval.mjs ./cache article.bin new.json
node compound_summary.mjs reports.json other.json tafsir.json new.json
node --test test_context_model.mjs
```

The optional replay flag is diagnostic only and was not used for these numbers.
