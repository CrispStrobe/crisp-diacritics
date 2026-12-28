# Shared masked word/context encoder and dense commentary review — AR-HQ-20g

2026-12-28. **Research diagnostic only; not a new default.** The previous
reporting, wider ending and internal models remain frozen. This experiment
uses a single learned position-conditioned encoder for both internal and
final comparable vowels: three full (up to 16 characters) bare words,
character embeddings, shared word projections, target letter/position,
surface affix cues and neighboring predicted mark categories. No reference
mark enters inference. The candidate cannot change letters, shadda, or the
presence of a mark, and cannot overwrite previously accepted prior edits.
This is a shared per-position whole-word/context classifier, not a recurrent
or transformer sequence-to-sequence system.

## Train and calibration

23 fitting works, ten Tier A authors, 121,341 explicitly supplied comparable
labels, capped deterministically at 12,000 internal + 8,000 final positions
per author. The 21 previous works are supplemented with the verified Hindawi
versions of *al-ʿUrwa al-wuṯqā* (al-Afġānī / Muḥammad ʿAbduh, nineteenth-century
journal) and Ḥabīb al-Zayyāt's *al-Marʾa fī l-ǧāhiliyya* (historical research,
not classical prose). Both are partial pointing, not newly certified gold.
Use only supplied comparable labels, including correct baseline labels.
23,447 float parameters (93,788 bytes as float32), eight fixed CPU Adam
epochs; final training accuracy 87.40%, not held-out accuracy. JSON weights
are local only. Model SHA256:
`8cac944aaa3d2fc07ae276ef7814fb392a725027c7497c265c05084503cbfebb`.

No Tafsir Center, Sadeed, scripture or earlier test material was newly
fitted. Calibration uses a fixed evenly spaced sample of up to 200 reader
groups per older development work: 18,084 words from 14 works. The separate
internal/final transition gates require >=20 known proposals, >=2 authors
with >=3 known, >=85% known-edit precision, Wilson lower bound >=70%, and no
negative known-position net on any author. **No transition qualifies**.
This empty policy is a failure of support, not a perfect model.

## Three new author/source validation panels

The exact HF source revision is
`7780b56659e0eac7a17d02d2bcab84089e188b96`. [Sequence inputs](sequence-inputs.json)
record full edition credit and checksums; older fit/calibration paragraph
overlap and normalized eight-word quotation overlaps are excluded. Tafsīr
contains embedded scripture and other citations; this is a mixed commentary
diagnostic, not an author-disjoint proof for every quoted phrase. The Arabic
originals remain unmodified. Missing marks are unknown.

| Source | Reader words | Kitab exact | Prose exact | Reporting exact | Prior combined exact | New raw .95 exact |
|---|---:|---:|---:|---:|---:|---:|
| al-Baġawī, *Maʿālim al-tanzīl* | 12,605 | 8,637 | 8,667 | 8,788 | 8,822 | 8,789 |
| al-Ṭabarī, *Ǧāmiʿ al-bayān* | 27,178 | 3,883 | 3,883 | 3,862 | 3,863 | 3,862 |
| Aḥmad Šawqī, *ʿAḏrāʾ al-Hind* | 31,520 | 283 | 287 | 290 | 292 | 291 |
| Total | 71,303 | 12,803 | 12,837 | 12,940 | 12,977 | 12,942 |

These are exact matches of source-marked words (dagger-alif ignored), not
full-vocalization accuracy. The unchanged previous combined trial gains
37 exact words versus reporting-only on this new panel, versus two for the
new uncalibrated .95 diagnostic. Supplied internal/final error totals are
reported separately in [sequence-results.json](sequence-results.json).
No promotion: the preregistered gate requires >=20 net supplied fixes,
positive net on >=2 new authors, and no per-author exact/position regression.
The calibrated policy changes nothing. The .95 diagnostic also loses two
exact marked words on the Brethren of Purity test; the previous combined
candidate still loses four Quran word matches on its overlap-screened control.

## Paired SadeedDiac-25 (Tier B, evaluation only)

All 1,200 paragraphs, 51,701 aligned reader words, 224,976 positions, immutable
Sadeed source. No fitting or tuning on these paragraphs. The Q8 result is
reused from the previous byte-pinned paired full run after asserting identical
paragraph/group counts and identical per-file strict scores of Kitab, Prose,
reporting, wide ending and previous combined arms. The Q8 screened results
are not reused because new fit/validation changes overlap exclusions.

| Arm | Exact words | Strict position errors | Internal errors |
|---|---:|---:|---:|
| Original Tashkeel Kitab | 38,641 | 17,248 (7.667%) | 6,894 |
| Crisp Tashkeel Prose | 38,670 | 17,208 (7.649%) | 6,889 |
| Q8 LSTM (prior paired run) | 32,560 | 29,797 (13.245%) | 19,206 |
| Reporting-only | 38,826 | 16,741 (7.441%) | 6,889 |
| Frozen wide ending | 38,866 | 16,682 (7.415%) | 6,889 |
| Previous combined | 38,870 | 16,677 (7.413%) | 6,884 |
| New sequence .95 | 38,823 | 16,695 (7.421%) | 6,897 |
| New calibrated sequence | 38,826 | 16,741 (7.441%) | 6,889 |

The raw sequence diagnostic improves 46 positions over reporting-only but
loses three exact words. It is inferior to the earlier combined model.
Do not select thresholds/architectures on these external test results.

## Reviewable dense source queue

The two Tier A commentary editions are already available in CrispFolio with
immutable source pins. A full-source density measurement (not a model
benchmark) found:

| Edition | Arabic words | Marked words | Observed internal-vowel positions | Observed final vowels |
|---|---:|---:|---:|---:|
| al-Baġawī | 995,708 | 828,748 | 66.26% | 63.07% |
| al-Ṭabarī | 3,568,310 | 1,698,334 | 19.55% | 31.57% |

Despite high marked-word coverage, whole paragraphs with no explicit
bracket/quote cue and sufficient density are extremely scarce: one in
al-Baġawī, zero in al-Ṭabarī. Balanced explicit bracket segmentation exposes
4,025 and 5 additional dense contiguous outside-brackets candidate spans,
respectively. This is a review heuristic, **not** reliable detection of
Quran quotations or proof of complete pointing.

[sequence-review.json](sequence-review.json) stores 78 deterministic review
anchors (25 whole al-Baġawī rows, 24 whole al-Ṭabarī rows, plus 24 and 5
outside-bracket spans), with the original verse key, full source SHA, row/
span SHA and exact Unicode offsets. Candidate conditions are fixed:
20–160 words, >=85% marked words and >=30% observed internal vowels. All
annotations are explicitly pending human review; absent vowel marks remain
unknown. Use these anchors to review whether long vowels, quote boundaries,
shadda, genuinely empty positions and editorial marks are reliable before
training an insertion/removal head. No corpus text or derived pseudo-labels
are stored in the repository.

## Corpora and provenance follow-up

* DCGAS: all 15 original TEI editions have now been independently verified at
  the HF revision above (2,803,622 bytes), with an optional Tier B reading
  collection and exact digests in CrispFolio. Publisher estimates 255,644
  Arabic words; the reader's NFC-aware convention counts 255,645. Include
  the works for scholarship, not fit or calibration.
* Mullā Ṣadrā: the [TextSurf entry for *al-Mabdaʾ wa-l-maʿād*](https://text.surf/works/mabda-wa-maad)
  attributes its 2001 edition to the existing [OpenITI source](https://github.com/OpenITI/RELEASE/tree/v2025.1.9/data/1050SadrDinShirazi/1050SadrDinShirazi.MabdaWaMacad),
  CC BY-NC-SA 4.0. CrispFolio already exposes that work through a pinned
  OpenITI witness; do not mirror the normalized intermediary as a novel
  independent e-text or assume its vocalization is gold.
* al-Nābulusī: his [Arabic Wikisource agriculture work](https://ar.wikisource.org/wiki/علم_الملاحة_في_علم_الفلاحة)
  is a table of contents with linked chapters, but the project classifies
  the source as unknown. Defer as HQ gold until the edition and transcription
  provenance are verified. CrispFolio already includes pinned OpenITI
  witnesses of *Jawhar kullī*, *Kašf nūr* and *Taʿṭīr al-anām* as unmarked Tier B
  readings. Seek edition-identified, born-digital scholarly e-texts instead.

## Reproduction and speed

Linux Node v24.24.0 CPU: 1,002 words, 3,309 eligible internal/final positions,
five warm passes, median 195.84 ms (5,116 words/s for the classifier only;
excludes shaping, previous votes, ending inference and loading). Timings
were collected concurrently with evaluation and are indicative only.
The JSON model was 483060 bytes; float32 weights are much
smaller. Use the existing immutable article, morphology and internal model
artifacts and prior preparation. No GPU or new Actions run.

```sh
node --expose-gc sequence_fit.mjs CACHE article.bin train.json fit.json kept.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python neural_train.py train.json sequence-model.json 8
node --expose-gc sequence_eval.mjs CACHE article.bin sequence-model.json fit.json kept.json dev.json morph-model.json internal-model.json sadeed.json report.json
node sequence_speed.mjs article.bin sequence-model.json dev.json speed.json
python sequence_review.py CACHE review.json
node --test test_sequence.mjs
python -m unittest test_sequence_review.py
```

All source and model pins, criteria, counts, calibration grid and per-source
metrics are in the report. 37 non-build Node checks and three review tests
passed. Dart-dependent browser export was not rerun (SDK unavailable).
No production font, model, UI or default assets change.
