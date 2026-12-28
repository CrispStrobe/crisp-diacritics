# AR-HQ-20d: hierarchical abstention and independent SadeedDiac-25 evaluation

## Method and promotion gate

Freeze the two matched-fit encoders from [AR-HQ-20c](morph.md), with 55,809
observed comparable endings from eight Tier A fitting authors. Do not retrain
or change the font/runtime. Reassign all 14 previous calibration/validation
works to calibration; these are not blind. Add four books by three previously
unused publisher author identifiers. Select the [15 new edition pins](hierarchical-inputs.json)
by genre, source and marked-word evidence before scoring: four calibration,
five independent validation, six test (including three poetry collections and
one grammar witness). Alias and quotation overlap cannot be excluded completely.

Each edit follows one mutually exclusive evidence path: agreement of both
encoders, a lone narrow proposal or a lone wider proposal. If both disagree,
abstain. For each path/transition, choose from the fixed confidence cutoffs only
on calibration: at least 25 observed edits, three authors with at least three
known edits and two source families with at least five; >=85% known precision,
nominal one-sided Wilson lower bound >=70%, positive exact gain, no author or
family exact/final loss, >=80% precision for each supported family and after
leaving any one author out (with >=15 remaining observed edits). Author/family
are support metadata, not runtime routing features. The rule fit selects only
four agreement transitions, 258/278 known corrections (92.8%), 10 spoiled,
198 net exact matches. The 75 unlabeled proposals are reported separately.

The five new validation authors supply 61,722 words, 8,337 marked words and
2,752 supplied final marks. The policy edits 41 endings; only **one** is
labeled, correct, with no observed spoiled endings. This fails the unchanged
>=25 known edit validation gate despite no author regressions. On the six
additional test sources (11,019 marked words), no exact gains were observed.
This policy is too selective and does not qualify as a production improvement.

## Independent external benchmark: SadeedDiac-25

[Misraj/SadeedDiac-25](https://huggingface.co/datasets/Misraj/SadeedDiac-25),
revision `39dff9541fbfbc313c904c2c5853bc77eb69112d`, is released under CC BY-NC-SA
4.0, used as **Tier B evaluation only**. The publishers describe expert review,
with 600 classical Fadel paragraphs, 454 original MSA paragraphs and 146
WikiNews paragraphs. We do not train, calibrate, tune or ship its data. It is
not a source of full e-books, and the classical subset can overlap Tashkeela.
The extracted Parquet SHA-256 is
`d727d08f1e18ac514526ad572c26d9647bdc08395ef9aceb8673c0f69fdd08a9`.

All 1,200 input/output paragraphs align under the reader tokenizer, and the
published Q8 WASM model aligns on every group. Compare all supported Arabic
word tokens, using exact per-letter marks including empty reference positions
and normalized dagger-alif, not only words that already have a source mark.
The strict position and word error rates here are **our reader metrics**, not
claims of official evaluator equivalence or verified negative labels at every
empty position. Full, supplied-only, inner-position and empty-position errors
are retained in the numerical report. A separate reserve removes paragraphs
sharing a normalized row or eight-word passage with the available prior fit,
calibration, validation, or newly screened test rows; 25 paragraphs are
removed (21 classical, four MSA). Unknown historical font/Q8 training exposure
is not controlled, so even this reserve is not guaranteed training-blind.

| Arm | Classical exact / 23,530 | MSA exact / 21,850 | News exact / 6,321 | Total exact / 51,701 | Strict position error | Strict word error |
|---|---:|---:|---:|---:|---:|---:|
| Kitab | 17,363 | 16,251 | 5,027 | 38,641 | 7.67% | 25.26% |
| Crisp Prose | 17,402 | 16,251 | 5,017 | 38,670 | 7.65% | 25.20% |
| Q8 LSTM | 15,911 | 13,103 | 3,546 | 32,560 | 13.24% | 37.02% |
| Reporting-only | 17,586 | 16,288 | 4,952 | 38,826 | 7.44% | 24.90% |
| Same-fit narrow | 17,597 | 16,294 | 4,955 | 38,846 | 7.42% | 24.86% |
| Wide | **17,604** | 16,314 | 4,948 | **38,866** | **7.42%** | **24.83%** |
| Agreement | 17,599 | 16,295 | 4,953 | 38,847 | 7.43% | 24.86% |
| Old transition | 17,566 | **16,343** | 4,954 | 38,863 | 7.42% | 24.83% |
| Hierarchy | 17,576 | 16,299 | 4,953 | 38,828 | 7.44% | 24.90% |

The wide model gains 225 exact matches over Kitab on the complete paired
benchmark, including 241 on the classical subset, and reduces position
errors by 566/224,976. It still loses WikiNews exact matches. The hierarchy
is worse than the fixed reporting-only arm on classical, and the stricter
support criteria do not overcome the lack of dense independent Tier A labels.
The Q8 model has substantially higher error rates on all three sets. Most
remaining error is not addressed by ending-only substitutions: Kitab has
6,894 inner-position errors and reporting-only 6,889. Q8 has 19,206. Future
training should address whole-word internal vowels and case endings separately,
not simply increase the aggressiveness of the current residual correction.
No threshold changes from this Tier B test; no production promotion.

## Reproduction (free CPU)

Reuse the frozen model/data artifacts from [morph.md](morph.md). Obtain the
Parquet directly from the pinned HF revision above. The only extra Python
dependency is PyArrow for extraction; the evaluator runs locally.

```sh
python sadeed_extract.py train-00000-of-00001.parquet sadeed.json
node test_hierarchical.mjs
node --expose-gc --max-old-space-size=2800 hierarchical_eval.mjs \
  cache article.bin narrow.json morph.json dev.json meta.json sadeed.json hierarchy-report.json
```

[Numerical results](hierarchical-results.json) omit the reproducible full
threshold grid and contain no source text or learned model payloads.

## Corpus acquisition and remaining gaps

The new [2025 DCGAS edition of *Fihrist*](https://www.graeco-arabic-studies.org/texts)
is a corrected transcription of Flügel's 1871 text, explicitly CC BY-SA 4.0
in its TEI header. The editors deliberately removed vocalization and shadda;
this is a valuable Tier B e-text, not an ending reference. The same source
has further Arabic Aristotle, Porphyry, Proclus, Ḥunayn and commentary editions
with individually declared rights. Stage original XML and attribution for
CrispFolio, keep it out of fitting; defer any file lacking explicit licence.
CAMeL Treebank 1.1 contains manually corrected tokenization and dependencies,
not necessarily expert vowel labels; its release is behind the project's
request form. The CATT benchmark mirror refers to upstream licence information;
resolve the data-specific rights before use, not merely the code licence.
