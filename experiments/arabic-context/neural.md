# AR-HQ-20b: compact character encoder and abstention

This CPU-only research arm predicts a replacement final vowel on top of
the frozen article and reporting-only models. It is not a new default
font, a replacement for the existing bidirectional LSTM, or a full Arabic
vocalizer. It cannot change shadda, insert/remove a mark, alter an internal
vowel, or override an accepted earlier correction.

## Corpus and design

The [input registry](neural-inputs.json) pins 51 editions or volumes, with
source credits, licence, exact digest and sampling limits. Ten training
inputs cover six authors: al-Ṭūsī, Ibn Qūlawayh, al-Kulaynī, al-Māwardī,
al-Ǧāḥiẓ and Ibn al-Muqaffaʿ. The last three literary/adab sources broaden
the domain beyond hadith. They are source-supplied marks; their human
vocalization is not independently established. All fitting and calibration
inputs are CC BY 4.0. All other licences (including Tier B) are evaluation
only. No OCR or generated reference readings are used. Previously acquired
CrispFolio texts are downloaded by immutable revision and verified against
their source manifest rather than copied into the repository.

Calibration has separate authors (al-Ṣadūq, al-Raḍī and two Hallberg
publisher authors). One volume of al-Ṣadūq has no fresh passages after
the previous-sample/overlap exclusion; the other volume retains evidence.
The fit is screened against all calibration records; reference labels from
the test reserve remain unopened by the fitting and selection scripts.
The test screen excludes the full new training and calibration inputs,
the previous case classifier’s train/dev inputs and original article training
rows, using normalized row identities and shared eight-word passages.
Where specified, the earlier case sample and passages overlapping it are
also removed before sampling the reserve. Some families and topics were
used in earlier development and the upstream fonts' training cannot be
fully reconstructed. Consequently this is an author-separated, partially
fresh diagnostic reserve for the learned classifier, not a completely
blind evaluation of the entire system.

Only observed comparable final vowels supervise training; an omitted mark
in a partially pointed edition is unknown, not a negative label. An
author cap of 12,000 examples gives 44,791 labels from six authors.
The neural batches additionally apply inverse-square-root author weighting
(capped at 3); this mitigates, but does not eliminate, the predominance of
religious report labels. The hashed perceptron control uses the same capped
examples without additional weighting.

The neural model uses a five-word window. A shared 8-dimensional character
embedding encodes the first four and last four characters of each word,
preserving hamza variants and distinct padding/unknown IDs. A shared
24-unit word encoder feeds a 48-unit contextual layer with 47 baseline,
shape, grammatical cue and name-chain features, then seven final-vowel
logits. Both hidden layers use ReLU. Training uses NumPy, 12 fixed seeded
epochs, Adam and batch size 256. The feature extractor never reads source
marks, including those of adjacent words. A portable JavaScript inference
implementation checks synthetic Python logits to 1e-4.

Before opening test data, compare 29 predeclared thresholds: nine neural
softmax cutoffs, five new hashed-linear margins, and fifteen agreement
policies. Select only on calibration authors, requiring at least 25
known changes, at least 80% correct changes among known edits, strictly
positive aggregate exact-word gain, and no net exact-word or final-mark
loss for any observed calibration author. Softmax scores are **not**
guaranteed calibrated probabilities. No policy passed; the test uses three
predeclared diagnostic arms (neural ≥.95, linear margin >40, consensus
neural ≥.90 and linear margin >24), without retuning. The previous case
classifier is rebuilt byte-for-byte and compared at its already frozen
margin >24. This comparison is descriptive only.

## Results on the reserved texts

36 intended test inputs, 33 with at least one marked word after
screening; 171,177 marked words and 128,765 supplied final positions.
Three inputs (Kašf al-asrār, al-Umm and the Ibn Sīnā selection) yielded no marked
words after screening and provide no accuracy evidence. Do not count them as successes. See the [complete report](neural-results.json)
for retained-row counts, per-work coverage and corrections.

| Source family | Marked words | Kitab | Prose | Reporting-only | Previous case | Neural ≥.95 | Linear >40 | Agreement |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hadith-api | 81,664 | 58,640 | 58,940 | 61,165 | 61,628 | 61,505 | 61,273 | 61,308 |
| tashkeela | 54,017 | 36,809 | 36,927 | 37,518 | 37,531 | 37,581 | 37,603 | 37,580 |
| wikimedia | 12,393 | 3,082 | 3,090 | 3,143 | 3,145 | 3,143 | 3,144 | 3,143 |
| ebible | 9,637 | 6,440 | 6,590 | 6,647 | 6,660 | 6,652 | 6,654 | 6,653 |
| tanzil | 4,158 | 3,620 | 3,620 | 3,577 | 3,573 | 3,577 | 3,576 | 3,576 |
| hallberg | 5,404 | 240 | 240 | 240 | 239 | 240 | 239 | 240 |
| scholarly-graeco-arabic | 3,904 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **Total** | 171,177 | 108,831 | 109,407 | 112,290 | 112,776 | 112,698 | 112,489 | 112,500 |

### Correction accounting

| Arm | Exact-word net | Corrected final | Spoiled final | Wrong→wrong | Unknown | Final net | Known edit precision |
|---|---:|---:|---:|---:|---:|---:|---:|
| previous-case | +486 | 1,016 | 298 | 160 | 822 | +718 | 68.9% |
| neural-0.95 | +408 | 520 | 18 | 26 | 102 | +502 | 92.2% |
| linear-40 | +199 | 371 | 47 | 34 | 282 | +324 | 82.1% |
| agree-0.9-24 | +210 | 273 | 5 | 5 | 115 | +268 | 96.5% |

Whole words normalize dagger alif; missing source marks cannot establish that
a prediction is incorrect. Known-edit precision counts only edits with observed
final labels. Unknown edits are excluded from precision, not hidden.

### Calibration and model footprint

| Diagnostic arm | Known edits | Correct | Precision | Exact-word net |
|---|---:|---:|---:|---:|
| neural-0.95 | 24 | 14 | 58.3% | +6 |
| linear-40 | 47 | 34 | 72.3% | +11 |
| agree-0.9-24 | 16 | 13 | 81.2% | +9 |

Observed fit: 101,823 words, 75,198 eligible
positions, 18,717 unknown and 616
incomparable; 55,865 comparable before the author cap.
The neural model has 10,271 parameters (41,084
bytes as raw float32 weights; 95,550 bytes for the compressed
JSON including metadata and probes). Median warm CPU inference on
20,342 calibration words, after font/prior prediction:
40,350 words/s neural,
66,726 words/s linear
(Node v24.24.0, Linux x64, AMD EPYC 9V74, one local process per arm).
This excludes font shaping, I/O and prior computation; not an end-to-end
restoration speed. Shared host load may vary.

The neural diagnostic is substantially safer than the old case trial on the
reserve (18 rather than 298 spoiled supplied endings), with 408 rather than
486 net exact matches. On the ten evidence-bearing Tashkeela works it gains
63 exact matches against 13 from the older case trial. It still loses one
word and one supplied ending in Ibn Āǧurrūm. On Tanzil the neural arm makes no
changes, while the other learned arms each lose at least one match.
The agreement arm has the highest observed correction precision but its
calibration only contains 16 known changes, below the minimum 25.

In the scholarly Galen witness, 3,904 partially marked words have zero
whole-word exact matches for all arms, reflecting sparse editorial pointing;
supplied-position recovery is the useful diagnostic. Kitab recovers 3,028 of
3,973 supplied positions, the Prose font 3,029, and the reporting-only prior
3,074 (77.37%); all learned arms retain 3,074. The neural arm makes 15 edits,
all at unknown positions (the previous case arm makes 216). The Galen source
is already mirrored in CrispFolio and is not new training data.

No policy cleared the predeclared calibration gate, so none is promoted.
The next step is more densely and independently edited classical non-hadith
prose, especially fiqh and philosophy, and a distinct calibration reserve
with enough supported ending changes. Evaluate transition-specific
confidence/abstention, a whole-word character encoder and broader
morphological context on the same fit pool. Compare the existing LSTM on
exactly the same supplied-label metric, without routing by assumed genres.


## Reproduction (free, local CPU)

From this directory, with Node.js, Python, NumPy and uharfbuzz 0.57.0:

```sh
mkdir -p cache
node --expose-gc run_model.mjs fit-article cache article.bin
node --expose-gc --max-old-space-size=1600 case_run.mjs fit cache article.bin old-case.bin old-case-report.json
node --expose-gc --max-old-space-size=1600 neural_prepare.mjs cache article.bin features.json dev.json linear.f32
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python neural_train.py features.json neural.json
node test_neural.mjs neural.json
node neural_speed.mjs article.bin neural.json dev.json linear.f32
node --expose-gc --max-old-space-size=1800 neural_eval.mjs cache article.bin neural.json dev.json linear.f32 old-case.bin neural-report.json
```

All inputs, fit settings and selection criteria are fixed. Model byte
reproducibility can depend on NumPy/BLAS versions; the report records the
actual model hash and environment's NumPy version. The report's numerical
counts come from real HarfBuzz shaping of the pinned desktop fonts.
The generated files and input text remain local; no training jobs or
downloads are added to ordinary GitHub CI. No candidate is shipped as a
runtime default.
