# Publisher-edited dense Arabic and joint-mark residual — AR-HQ-20h

2026-12-28. **Research diagnostic, not a new default.** The previous combined
candidate remains frozen. New e-texts are original publisher EPUB conversions
(not OCR); the highest-density books are modern Arabic translations of
historical literature, **not classical prose**. Keep the 11th–19th-century
Arabic source acquisition lane active.

## Acquisition and rights

[Hallberg's Arabic E-Book Corpus, v1](https://doi.org/10.5878/7rbh-gy93)
contains 1,745 books (81.5 million words) with per-edition colophon checks.
The [data paper](https://doi.org/10.1016/j.dib.2025.111456) describes the
publisher EPUB conversion, not automatic diacritization. We surveyed 36
selected members from the original text/HTML archives by bounded ZIP ranges;
all reviewed members have verified ZIP CRC, exact uncompressed byte counts
and SHA-256. Do not equate the archive licence with the detailed rights of
a particular translation.

The six densest selected translations have an explicit Arabic-translation
CC BY 4.0 grant, original-work public-domain statement and named translator
and reviewer. The publication registry also includes three partially marked
original Arabic literary/linguistic works, a total of 131,964 words, 96,167
marked words and 2,036,379 text bytes.

| Hindawi ID | Original work | Words | Marked words | Internal vowel coverage | Role |
|---|---|---:|---:|---:|---:|
| 48246418 | Daniel Defoe, *Robinson Crusoe* (1719) | 14,968 | 98.3% | 79.5% | Calibration only |
| 60835807 | Johanna Spyri, *Heidi* (1881) | 14,494 | 94.5% | 75.5% | Fit |
| 72647050 | Jules Verne, *Around the World in Eighty Days* (1872) | 15,528 | 91.1% | 70.1% | Fit |
| 47360402 | Jack London, *The Call of the Wild* (1903) | 18,249 | 93.4% | 74.9% | Fit |
| 18528352 | Frederick H. Martens, Chinese fairy tales (1921) | 13,057 | 98.2% | 78.1% | Fit |
| 83091497 | Stephen Crane, *The Red Badge of Courage* (1895) | 12,918 | 95.0% | 75.2% | Validation only |
| 50259706 | Aḥmad al-Hāšimī, *Mīzān al-ḏahab* (prosody) | 19,753 | 45.6% | 31.4% | Mixed prose/verse validation |
| 40604174 | Ǧubrān Ḫalīl Ǧubrān, *al-Badāʾiʿ wa-l-ṭarāʾif* | 18,054 | 11.0% | 3.4% | Partial-mark validation |
| 53064173 | Ḥāfiẓ Ibrāhīm, *Suʾāl wa-ǧawāb* | 4,943 | 9.3% | 3.0% | Partial-mark validation |

For the first six alone: 89,214 Arabic words, 84,713 marked. These are
coverage counts, not accuracy or independent proofreading adjudication.
The original literary dates and the dates of the Arabic translations
are different. The Martens English intermediary and earlier Richard
Wilhelm collection are historical; both authors died in the 1930s.
Two Buṭrus al-Bustānī texts (30703918 and 48607936) were deferred because
of possible conflation of two authors of the same name: 48607936 cites
20th-century scholarship despite the publisher's 19th-century biography.
Do not infer worldwide public-domain status from ambiguous attribution.

The [Global ASP alternative orthographies](https://github.com/global-asp/gasp-alternates/tree/0659a2993e667a17896395d2821d1f0cdad6034e/ar-diacritics)
provide a separately edited children's-reading control. From 27 pinned
Markdown stories, 15 carry an explicit CC-BY footer; exclude the 12
CC-BY-NC files from this experiment. Keep the footer attribution and
exact source SHA, and exclude titles and metadata from inference. The
15 selected stories have 1,247 body words, 1,237 marked, but their editorial
standard and case-ending conventions differ from classical scholarship.
The footer does not specify a CC-BY version; keep the records as a
pinned external text diagnostic until edition-level version/credit
verification for any mirror. No Storybooks texts were fitted.

## Source acquisition priorities by expected return

| Priority | Source | Evidence and next decision |
|---|---|---|
| 1 | [Maqraah prescribed-text library](https://www.maqraah.net/corpus/library/?lang=en) | Direct marked classical primers, especially [al-Waraqāt](https://www.maqraah.net/corpus/library/40/?lang=en), grammar, hadith methodology and fiqh. A [sources page](https://maqraah.net/corpus/sources/?lang=en) identifies only a few upstream licences (Hadith API and two Wikisource poems); [terms](https://maqraah.net/terms/?lang=en) defer to each source's licence. Request complete edition, transcriber/marking credit and explicit open data grant for additional texts. Mukhtaṣar Ḫalīl and Abū Šuǧāʿ still need verified full e-texts, not just a PDF link. |
| 2 | [The Nahwi](https://thenahwi.com/en/text/ajurrumiyya/) | Ibn Āǧurrūm's 1852 Perowne printed edition has a modern e-text with vowels, and the project identifies public-domain prints. [Terms, 22 November 2026](https://thenahwi.com/en/terms-of-service/) separate old texts from protected translations/courses. Confirm permission for the original Arabic transcription/markup and other texts; do not mirror lessons, paid content or modern translations. |
| 3 | More verified Hallberg editions | Strong dense supplementary evidence, but publisher/translator/reviewer clusters must stay together, and much of the corpus is modern. All currently identified non-translation titles dated before 1900 are already represented in the prior HF catalogue except a 20th-century children's adaptation misdated to the original. Prefer scholarly editions and modern Arabists with verified rights over additional children's fiction. |
| 4 | [Sanadset 650K](https://doi.org/10.17632/5xth87zwb5.5) | 926 books, CC BY 4.0 dataset; the paper reports harvesting existing online Hadith sources. Check source-edition permissions and vocalization provenance before any fit/mirror, and isolate repeated hadiths. Do not treat 651K records as independent annotated gold. |
| 5 | [Digital Rāwī](https://digitalrawi.org/) | Calcutta II and Aghānī are relevant historical editions but AI assisted and no verified open redistribution grant. Seek separate permission and human-reviewed labels before using as gold. |
| 6 | Existing Tafsir Center dense queue | 78 pending review anchors; 4,030 candidate spans are not independently certified. Review quotation boundaries and complete marks with qualified readers, not generated annotations. |

The Nahwi and Maqraah are especially promising leads for actual classical
prose; no permission request was sent and no restricted materials were
downloaded. A public-domain printed original does not automatically clear
a modern editorial contribution. Continue to defer raw OCR and generated
pointing as gold.

## Joint mark model and guardrails

Four translations form one connected **editorial** cluster (overlapping
translators/reviewers); all four are fit only. Defoe's translator and editor
are separate calibration-only contributors; Crane's are separate
validation-only contributors. The entire Global ASP collection is a separate
external comparison. Never random split paragraphs from the same translation
or shared editors across roles.

Choose passages with >=8 Arabic words, >=90% marked words, >=65% observed
internal vowel positions and >=50% observed final vowels. Use explicit
single vowels and vowel+shadda classes together. Do not treat a bare
position as a true negative merely because the surrounding word/paragraph
is dense. A narrow, **weak** blank label is used for medial alif/waw/ya
with no mark and explicit preceding fatḥa/ḍamma/kasra respectively.
Other blanks, final blanks, dagger alif and shadda-only marks remain
unknown. This is a structural heuristic, not human annotation.
The classifier predicts one joint mark per position; it is not a CRF
or a recurrent decoder. Preserve all earlier chain/ending/internal
accepted changes, and allow a deletion only at this structural medial
long-vowel cue. Do not change letters or punctuation.

The shared character/word/context encoder is the same structure as the
previous research model, with the larger joint label space; its inputs
remain bare words and original font predictions. Cap each mark class
at 4,000 examples per fitting work, train eight fixed CPU Adam epochs.
Fit excludes previous article-training overlaps and duplicate/near-duplicate
rows (normalized eight-word screen). Before validation, screen against
earlier fitting/calibration sources as well. Train P/R is not the held-out
score. Calibration only uses the new Defoe edition and fixed samples of
the earlier 14 development sources; require evidence for each transition
from two groups, >=20 known proposals, >=85% known precision, a >=70%
Wilson lower bound and no negative known-position net per group. No
threshold or architecture is selected based on the validation or Sadeed
external results.

## Results

The four fit books yield 49,499 screened words and 179,965 available
labels, including 17,127 structural weak blanks. The per-work cap leaves
94,023 training examples (15,313 weak blanks). The 23,967-parameter model
has 94.46% in-sample classification accuracy after eight epochs. This is
not an estimate of held-out pointing accuracy. The frozen prior combined
model was reproduced on each Sadeed file before measuring the candidate.

### Unseen source results

The table reports **supplied-position errors**, using the existing
reference comparator that splits final and internal positions. Partially
marked texts are not fully pointed gold: an unmarked position is not
necessarily a correct blank. Exact marked-word matches require the whole
word to match, not only its supplied positions.

| Source | Aligned words | Kitab errors | Crisp Prose errors | Previous combined | Joint .95 diagnostic |
|---|---:|---:|---:|---:|---:|
| Gibran literature | 17,961 | 903 | 903 | 890 | 887 |
| al-Hāšimī prosody | 18,669 | 5,600 | 5,594 | 5,470 | 5,458 |
| Ḥāfiẓ Ibrāhīm | 4,917 | 62 | 63 | 61 | 61 |
| Crane translation | 12,823 | 3,247 | 3,202 | 3,156 | 3,120 |
| Global ASP (15 stories) | 1,240 | 616 | 613 | 595 | 590 |

On Crane, literal exact matches rise from 9,746 to 9,760 (Kitab:
9,745; Crisp Prose: 9,757); literal position errors fall from 5,005 to
4,974 of 55,134. On Global ASP literal exact matches rise from 672 to
673 (Kitab: 663), with five fewer literal position errors. Vocabulary and
editorial style are different from classical legal prose.

### Full paired SadeedDiac-25

All 51,701 aligned reader words, 224,976 positions. Strict literal
comparison (including empty reference positions), not official Sadeed
scoring. Sadeed is Tier B evaluation only and reused from earlier trials.

| Arm | Exact words | Strict errors | Error rate | Supplied errors (literal) | Empty errors (literal) |
|---|---:|---:|---:|---:|---:|
| Original Kitab | 38,641 | 17,248 | 7.6666% | 16,857 | 391 |
| Crisp Prose | 38,670 | 17,208 | 7.6488% | 16,819 | 389 |
| Reporting | 38,826 | 16,741 | 7.4412% | 16,308 | 433 |
| Previous combined | 38,870 | 16,677 | 7.4128% | 16,244 | 433 |
| Joint .95 | 38,893 | 16,602 | 7.3795% | 16,134 | 468 |
| Calibrated joint | 38,870 | 16,677 | 7.4128% | 16,244 | 433 |

This is +252 exact words and 646 fewer position errors relative to Kitab,
and +23 exact words / 75 fewer errors relative to the prior combined
candidate. The raw diagnostic is not safe for deployment: WikiNewsTruth
loses two exact words relative to previous combined, Our-Benchmark loses
11, and the Quran control loses seven. Classical control results are
mixed, and the literal empty-position error burden increases on Sadeed.
The supplied-only comparator in the first table and the strict literal
comparator in the second use different normalization conventions; do not
mix their numerators.

**Gate: FAIL**. Zero new transitions qualify on calibration. The
calibrated policy makes no changes. The model was fit on one connected
editorial cluster; more independently edited, genuinely classical
sources and human-adjudicated blanks are required. No font, web export,
Dart or production default changes, no new Q8 comparison in this trial.
See the [complete text-free results](dense-results.json) for exact
counts, source-level results, the overlap screen and calibration grid.

## Reproduction

From this directory, the cached corpus texts are SHA-named. The new
fetcher uses bounded ranges from the original Hallberg release and the
exact Global ASP commit; no text is embedded in Git. Existing immutable
article, development, wide-ending and internal model artifacts are
required as before.

```sh
python dense_fetch.py CACHE
node --expose-gc dense_fit.mjs CACHE article.bin train.json fit.json kept.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python neural_train.py train.json dense-model.json 8
node --expose-gc dense_eval.mjs CACHE article.bin dense-model.json fit.json kept.json dev.json morph-model.json internal-model.json sadeed.json report.json
node --test test_dense.mjs
python -m unittest test_dense_fetch.py
```

The [source registry](dense-inputs.json) holds per-edition rights evidence,
attribution, metadata and source digests. The nine
texts are now independently byte-verified in [CrispFolio on HF](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/8346d7ae9212e6d7517a0836b02aa7cea7e69278),
with exact audit, catalogue and manifest verification, and
[merged reader pins and source-mark coverage](https://github.com/CrispStrobe/CrispFolio/commit/82d37ea8f01267f4c1d1ac85348d964149b0820d).
