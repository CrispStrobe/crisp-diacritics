# Pooled classical/dense joint model and independent scholarly TEI — AR-HQ-20h2

2026-12-28. **Research, not a production release.** The previous defaults and
earlier combined candidate remain unchanged.

## Independent acquisition (non-OCR)

Four source TEI documents from [HumaReC](https://github.com/humarec/humarec-tei/tree/b847ab365a7289099cd1fac985c008cb0c33bb19)
are pinned to the original project commit. The project README expressly
licenses the *transcription* CC BY 4.0; the TEI headers themselves say
availability unknown. The grant is for the transcription, not external
facsimiles. Sara Schulthess transcribed and encoded the Marciana Gr. Z. 11
(379) manuscript (12th–13th century); HumaReC, Claire Clivaz and SIB.
Three languages (Arabic, Greek, Latin) across four
letters, twelve distinct reading witnesses. Do not duplicate its older
separate Galatians columns.

The [CERES edition](https://git.noc.ruhr-uni-bochum.de/elwerfkp/ayn-al-nazar/-/tree/bf6d5c01b805fbc8ea3f802809fbdfa1dd37e6de)
of *ʿAyn al-Naẓar fī ʿIlm al-Jadal*, attributed to Shams al-Dīn al-Samarqandī
(d. 1322), is a critical Arabic edition and English translation (2019).
Walter Edward Young edited and translated; Frederik Elwert and Young
encoded. Both TEI publication statements explicitly grant CC BY-SA 4.0.
Tier B only; no training or store bundling. Its 56 numbered segments
align by source IDs rather than by a newly generated translation.

| Work | Arabic words (edition estimate) | Marked | Scope | Rights |
| --- | ---: | ---: | --- | --- |
| Romans | 3,846 | 602 | 1:1–9:18, partial; 243 rows | CC BY 4.0 |
| 1 Corinthians | 1,530 | 280 | 1:1–5:1, partial; 90 rows | CC BY 4.0 |
| Galatians | 2,230 | 248 | 1:1–6:18; 149 rows | CC BY 4.0 |
| 1 Thessalonians | 1,336 | 115 | 1:1–5:28; 88 rows | CC BY 4.0 |
| ʿAyn al-Naẓar | 1,371 | 315 | 56 paired main-text segments | CC BY-SA 4.0 |

14 local reading witnesses, 300,483 exact UTF-8 bytes; 10,313 estimated
Arabic words, 1,560 marked words (15.1%). Five Arabic files are held out
only, no generated marks. Numbers are estimates, not evidence of complete
vocalization. Source references remain in the reading bytes; the scorer
removes them before tokenization and overlap screening. Missing verse rows,
duplicates, and partial letters remain visible. Editorial alternatives are
not concatenated; one preferred reading per choice; notes, forthcoming
placeholders, facsimile references and front/back matter excluded.
Manuscript line breaks are normalized to spaces except explicitly
nonbreaking lines. Ambiguous choices and duplicate markers are audited.
Not a complete normalized Bible edition.

CrispFolio acquisition on branch
[`corpus/scholarly-tei-1`](https://github.com/CrispStrobe/CrispFolio/tree/corpus/scholarly-tei-1)
commit `a035962819f45a7e8cf4dc38e1cc0870217cc109`; one
[HF publish workflow](https://github.com/CrispStrobe/CrispFolio/actions/runs/52360655890).
Do not claim HF publication or use a reader revision until the upload and
readback have succeeded. Source/payload SHA-256 pins in the importer and
[scholarly input registry](scholarly-inputs.json).

## Training and evaluation

The fixed pooled design combines train-only classical authors from the
existing morph and sequence registries with the four connected Hindawi
translation fit books. Cap by author group, inner/final head and label
(1,400 classical, 1,200 connected modern). Fit 112,099 labels from 27
source files across eleven groups, 23,967 parameters, eight CPU epochs.
No CERES or HumaReC, no validation/test texts in fit; only prior-approved
Tier A material. Classical blanks remain unknown, dense translation
structural long-vowel blanks remain heuristics. The prior article,
ending, internal and previous dense joint models are pinned. The
calibration screen also rechecks precomputed dev rows against the new
actual fit; test source lines are screened on normalized eight-word
quotation overlap. Combined, raw .95, policy, and earlier raw .95 are
tested on identical retained rows.


## Results and release decision

[Machine-readable benchmark](pooled-results.json). The re-screening removed
23 precomputed calibration rows overlapping new fit; the diagnostic rules
and scores were unchanged. On the same full 51,701-word external Sadeed
comparison (224,976 mark positions):

| Arm | Strict exact words | Strict position errors |
|---|---:|---:|
| Original Tashkeel Kitab | 38,641 | 7.6666% |
| Crisp Prose font | 38,670 | 7.6488% |
| Reporting | 38,826 | 7.4412% |
| Frozen combined | 38,870 | 7.4128% |
| Previous dense joint .95 | 38,893 | 7.3795% |
| New pooled raw .95 | 34,623 | 9.9704% |
| New pooled diagnostic policy | 36,450 | 8.5769% |

The new pooled model **regresses**. Do not publish it as default. The five
new independent Arabic witnesses contain 10,265 screened reader words
and 1,703 supplied marked positions. Supplied-mark errors (not full
vocalization DER, because all omitted marks are unknown):

| Source cluster | Supplied positions | Kitab errors | Previous combined | Prior joint .95 | Pooled raw .95 | Diagnostic policy |
|---|---:|---:|---:|---:|---:|---:|
| HumaReC | 1,352 | 874 | 872 | 869 | 871 | 871 |
| CERES | 351 | 320 | 316 | 316 | 200 | 198 |

The CERES final supplied-mark gains are notable (169 → 51 errors on 182
supplied final positions under diagnostic policy), but do **not** justify
general use: sparse sources cannot assess insertions at absent positions,
and the HumaReC literal marked-word match count drops from 68 to 40 for
the diagnostic policy. The validation gate is false. Treat literal exact
matches on partial witnesses as a conservative diagnostic, not full
editorial truth; no threshold tuning on these new witnesses.

**Root cause / systematic fix:** the two diagnostic transitions insert
previously absent final marks. The first is judged on only 93 of 1,205
attempted edits (7.7%); the second on 109 of 587 (18.6%). Their
high accuracy on the *known* positions is selection-biased, because final
blank positions in these sources lack gold negatives. The deployment
preflight now requires at least 50% known proposed edits and prohibits
blank insertions until independently adjudicated negative evidence exists.
It rejects both rules (empty deployment preflight); the old diagnostic
calibration is kept reproducible. This preflight is a deliberately
conservative post-benchmark safeguard, not a newly validated accuracy
gain. Next fit a residual correction/abstention model separately for
inner and ending positions with actual known-correct as well as known-error
proposals, and add verified fully annotated development clusters that
certify absent marks. Do not use partial-source blanks as negatives,
nor use Sadeed or the new scholarly witnesses to tune.

Local verification: 19 synthetic Node tests including seven focused
joint-model tests, plus two real-model export checks with pinned article
and case blobs; 18 acquisition/importer Python tests and two focused Dart
tests (using the existing cached SDK/dependencies). No paid resources or
additional Pages workflow.

## Next acquisition priorities (edition-level checks)

1. **Fully marked Judaeo-Arabic, 12th century:** Posegay and Arrant,
   [*Three Fragments of a Judaeo-Arabic Translation of Ecclesiastes*](https://doi.org/10.1163/2212943X-bja10001),
   [Cambridge repository](https://doi.org/10.17863/CAM.66173), explicitly
   CC BY 4.0. Human scholarly edition, Hebrew script with Tiberian marks.
   The repository exposes a born-digital PDF and extracted text layer
   (99,509 bytes, SHA-256
   `509d0ca32e22e861f19568ec3083efbedfa7c2db1fe079b455958254a04313db`);
   that extraction reverses Hebrew sequences/detaches marks. Do not treat
   it as gold or ingest it automatically. Seek source Unicode/TEI or
   independently verify the logical codepoint order against the published
   edition before importing. Distinguish Judeo-Arabic language from script.
2. **Historical documentary and legal prose:** [Princeton Geniza Project raw
   transcriptions](https://github.com/princetongenizalab/pgp-text) and
   [metadata/technical documentation](https://geniza.princeton.edu/en/about/technical/).
   Includes Arabic and Judaeo-Arabic, Hebrew and Aramaic, with unpublished
   transcripts, legal documents and historical correspondence. The
   [citation guidance](https://geniza.princeton.edu/en/how-to/how-to-cite/)
   invites reuse with citation and distinguishes third-party print editions;
   metadata is stated non-commercial. Check each contributor's grant and
   manuscript identity, prioritize project-authored transcriptions and
   explicit rights, preserve shelfmark and line references. No blanket
   Tier A clearance for the entire repo; confirm redistribution and
   adaptation rights before mirroring. Quantify supplied marks first.
3. **Tarsian** medieval Arabic 1 Corinthians has a standardized/vocalized
   layer, but [the exact repository](https://github.com/msank/tarsian-tei)
   licence is CC BY-ND 3.0, confirmed also by the
   [project author's article](https://doi.org/10.1515/opth-2019-0016).
   The TEI directory describes a different licence. Do not transform,
   import or fit until rights are clarified; not eligible Tier B.
4. **Dabīrān / Taḥrīr**, scholarly logic and philosophy editions:
   [project](https://www.dabiran.org/) site default CC BY-NC-ND 4.0.
   Look for separately granted source files; no blanket import.
5. The [five-school Fiqh text corpus](https://github.com/arabic-digital-humanities/fiqh)
   is high-volume but sourced from multiple sites, including Shamela;
   no verified edition-level rights across all schools. The
   [Arabic Papyrology Database](https://www.naher-osten.uni-muenchen.de/apd/index.html)
   is valuable for 7th–16th-century documents but its access is not a
   clear unrestricted redistribution grant. Pursue source-specific
   permissions; avoid bulk raw OCR, generic catalogue rights assumptions,
   and current commercial Mulla Sadra parallel editions.
6. Continue the Maqraah / Nahwi classical prose leads and explicit human
   review of existing Tafsir Center anchors. Prioritize a verified full
   ending annotation with true negatives over acquiring more sparse texts.

## Reproduction

Use the existing pinned source cache and fixed earlier models from
[dense.md](dense.md). For new scholarly inputs, run the CrispFolio
`tool/mirror_scholarly_tei.py` from the exact acquisition commit (no
`--publish` needed); place each Arabic reading file in CACHE under its
SHA-256 filename, checking the byte count and hash in
`scholarly-inputs.json`. No protected source bytes or weights are
bundled here.

```sh
node --expose-gc pooled_fit.mjs CACHE article.bin train.json fit.json kept.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python neural_train.py train.json pooled-model.json 8
node --expose-gc dense_eval.mjs CACHE article.bin pooled-model.json fit.json kept.json dev.json morph-model.json internal-model.json sadeed.json pooled-results.json scholarly-inputs.json dense-model.json
```

The previous dense model is the one whose hash appears in
`dense-results.json`. The output is exclusively created; do not overwrite
prior reports. The preflight compares a proposed deployment policy to
the diagnostic calibrated policy; a difference fails release validation.

## Publication follow-up

CrispFolio workflow 52360655890 succeeded. All 14 payloads and catalogue, manifest and audit independently match [HF revision 28c0237](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/28c0237b6077a7f6321ed44fddd5b1fbfd0e802a). Main merge 77328754058523661b7e483031f76ef0972d704e pins the reader URLs; 10,316 reader Arabic words, 1,560 marked. See the [subsequent KEEP/replacement trial](residual.md).
