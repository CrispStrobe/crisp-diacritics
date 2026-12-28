# Observed-mark KEEP/replacement residual, 2026-12-28

The previous pooled trial allowed a model to propose insertions conditioned on
a biased observed-mark subset. Here class zero is **KEEP**, not absence. The
frozen combined baseline is loaded from the exact published article, wide
ending and internal model hashes. The candidate may replace only a nonblank
known mark at an eligible base-vote position not already altered by the
frozen prior; it cannot insert, delete, undo prior corrections, or treat a
shadda-only or dagger-alif annotation as a complete label. Gold blanks are
unknown, never negative. Features depend on undiacritized context, the frozen
prediction and margin, not the reference marks.

The 27 existing Tier A training inputs (including six connected modern
publisher-edited translations) yield 285,019 screened words and 391,682
eligible observed labels: 350,657 KEEP, 41,025 replacement. Another 529,271
eligible positions are unknown, and 265,105 ineligible. Cap each group ×
inner/final × target class at 3,500 KEEP or 1,200 replacement examples; keep
90,853, with a shared encoder and separate inner/final sampling strata and
thresholds, not two separately trained networks. Eight CPU epochs, 25,055
parameters, final training accuracy 69.75%; not a test result.

Calibration uses preceding author-blocked development sources and independent
calibration translations; re-screen against actual fit. It observes 48
attempted edits on final mark class 7→6 at .93: 39 correct, 3 spoiled, 6
unannotated; 42 known. This satisfies the conservative preflight. There is
no statement about correct absence or a learned false-insertion budget.

| Full paired Sadeed panel | Previous combined exact / errors | Residual raw .95 | Residual selected |
| --- | ---: | ---: | ---: |
| Fadel (23,530 words) | 17,609 / 8,071 | 17,587 / 8,075 | 17,587 / 8,093 |
| Our Benchmark (21,850) | 16,313 / 7,013 | 16,319 / 7,003 | 16,325 / 7,001 |
| WikiNews (6,321) | 4,948 / 1,593 | 4,956 / 1,584 | 4,957 / 1,584 |
| All (51,701) | 38,870 / 16,677 | 38,862 / 16,662 | 38,869 / 16,678 |

The strict denominator is 224,976 mark positions. The earlier dense raw .95
was 38,893 exact, 16,602 errors; the pooled raw .95 was 34,623 exact.
The selected residual fails validation (author net +0, +3, +0, +15, −2),
fails Fadel full and overlap-screened, and fails three controls (Ahkam al-Quran,
al-Ajurri, Ikhwan Rasail). Quran and al-Maarri pass. HumaReC and CERES
scholarly groups pass unchanged, and raw .95 reduces five supplied errors on
HumaReC only. **Reject promotion.** The rules and frozen models are unaffected
in the released font. The external gate checks both full and screened sets
and each control separately, without selecting on test results.

[Complete report](residual-results.json), including separate author and
corpus figures, raw and screened evaluation, training counts and model SHA.
Reproduce with prior article, wide, internal, dense model, data cache and
development artifacts pinned in [dense.md](dense.md) and [pooled.md](pooled.md):

```sh
node --expose-gc residual_fit.mjs CACHE article.bin morph-model.json internal-model.json train.json fit.json kept.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python neural_train.py train.json model.json 8
node --expose-gc dense_eval.mjs CACHE article.bin model.json fit.json kept.json dev.json morph-model.json internal-model.json sadeed.json residual-results.json scholarly-inputs.json dense-model.json
```

Next: collect fully annotated editorial prose with explicit absent labels
and new independently edited author/genre groups; calibrate both heads
without looking at these frozen validation and external panels. Do not use
Vetera Novis's provisional machine translations as gold, nor claim corrected
First1K Greek editions are independent of their underlying First1K sources.
