# Arabic contextual endings

This experimental CLI trains on the Arabic texts of al-Māwardī and al-Kulaynī and applies a compact correction to the last letter of bare words. It uses the two fonts already in this repository. Ordinary site builds do not download training corpora. The site still uses the font rules for Unicode export.

## Local use

Run from this directory with Node 22 and Python 3 with fontTools and uharfbuzz. Set PYTHON to select an interpreter. Choose new output paths. The first command downloads pinned e-texts to a local cache, fits the model and checks nine [frozen controls](publisher-evaluation.md). Add `--holdouts` to include additional evaluation-only sources after fitting. Subsequent restore calls need just the local software, model, font and source text.

```sh
node run_model.mjs fit /tmp/crisp-etext report.json endings.bin --holdouts
node test_real_export.mjs endings.bin
node run_model.mjs restore endings.bin original.txt restored.txt
node summary.mjs report.json
```

The model file contains compressed little-endian float weights, a version and a SHA-256 integrity check. Keep its report and [training attribution](model-inputs.json) with it. Treat the model as experimental. A checksum detects accidental damage and does not authenticate a third party's model.

The command preserves the source and refuses to replace outputs. It processes supported bare Arabic words, protects entire words with supplied marks, and retains punctuation, spacing, bidi controls and original line endings. Punctuation, newlines and protected words interrupt the model context. The normalized benchmark rejoins tokens with single spaces. Its figures describe that benchmark, not verbatim mixed-text export.

## Name chains

Use `node run_model.mjs restore-chain endings.bin original.txt names.txt` with the ordinary compact model to distinguish forms such as حَدَّثَنَا مُحَمَّدُ بْنُ and عَنْ مُحَمَّدِ بْنِ. See the [paired evaluation and limitations](chain.md).

Use `restore-chain-reporting` with the same model and arguments to enable only the reporting-verb corrections. The [expanded controls and fresh reserve](chain-controls.md) show that the preposition branch caused regressions on some non-hadith texts. Both commands are optional. The [compound-name trial and six new Tier B controls](compound.md) extend the comparison; the compound rule stays evaluation-only because targeted samples exposed regressions.

## Learned case experiment

The [source-family holdout benchmark](case.md) compares a new compact
affix-and-context classifier. It is an explicit hadith research arm, not a
general restoration default. Fit and restore locally using the separate
`case_run.mjs` commands, keeping the pinned article model. The evaluation
identifies scripture and legal-prose regressions; it is not safe to apply
this policy automatically.

The [small character encoder and agreement trial](neural.md) extends the
masked fit to six authors, with portable JS inference and a stricter
calibration gate. It is evaluation-only: no new policy cleared calibration.
The [input pins](neural-inputs.json) and [full metrics](neural-results.json)
include partially pointed scholarly and publisher prose, legal texts and
scripture controls. The reproduction is CPU-only; model and source payloads
stay local.

The [wider morphology and transition calibration](morph.md) compares a
same-fit narrow and seven-word encoder, learned confidence per vowel
transition, model agreement and the existing Q8 WASM engine. It has a
separate validation-author gate; none is promoted. See the [62 exact input
pins](morph-inputs.json) and [per-work report](morph-results.json).

The [hierarchical abstention and independent external benchmark](hierarchical.md)
adds 15 edition pins and all 1,200 SadeedDiac-25 paragraphs as evaluation-only
Tier B. Validation support is insufficient; report full and overlap-screened
strict and supplied-only metrics without promoting any new arm.

## Article trial

The optional two-model bundle protects connecting kasra before words starting with ال. It uses the same [training inputs and credits](model-inputs.json) as the retained model. Use distinct model and output paths. The two formats are checked separately.

```sh
node run_model.mjs fit-article ./cache article.bin
node test_real_export.mjs article.bin --article
node run_model.mjs restore-article article.bin original.txt article-output.txt
```

Fitting uses pinned sources. Restoration works offline. The ordinary `restore` command still uses the original compact file. See [reader results and regressions](hadith-reader.md).

## Quotation trial

Use the same article bundle for optional quotation-aware export.

```sh
node run_model.mjs restore-quoted article.bin original.txt quoted-output.txt
```

This applies upstream Kitab inside balanced `{…}`, `﴿…﴾`, `«…»`, `“…”` and straight double quotes. It uses the article model elsewhere. Pairing resets each line. Malformed lines fall back to the article model throughout. Existing marks remain untouched. Delimiters can occur in ordinary text, so check the output before citing it. See [measurements and limitations](quotation.md).

## Bracket-only trial

For mixed commentary and dialogue, keep ordinary double quotes and guillemets on the article model. Use Kitab only inside balanced braces or ornate brackets.

```sh
node run_model.mjs restore-bracketed article.bin original.txt bracketed-output.txt
```

The outermost pair controls nested spans. Unbalanced lines use the article model throughout. For ordinary reported speech, prefer `restore-article`. See [dialogue tests](dialogue.md).

## Evaluation

The frozen compact predictor uses 16-bit hashed features, two training epochs and seed 127. The exported model retains the Prose final mark if the predicted replacement is empty. The report separately evaluates two experimental predictors trained on observed final or internal labels. Each skips positions without a supplied mark after ignoring dagger alif. The article trial also uses the observed-final predictor. Internal prediction stays evaluation-only.

[The additional e-texts](holdouts.json) include the Maqāmāt of al-Hamaḏānī and al-Ḥarīrī, with verse as well as prose, and Mālik's Muwaṭṭaʾ. Use the linked audit files in the [CrispFolio snapshot](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/621cdddc983baab0b75d00c70bf60680f51898ac/audit) for source credits, scope and revision history. The Wikisource records retain CC BY-SA 4.0 and are evaluation only. Human vocalization provenance is uncertain. We include no OCR, artificial labels or third-party text payloads in this folder. Full-row duplicates and shared eight-word sequences are screened against the correction training rows. Exposure during upstream font training remains unknown.

For partial editions prefer recovery of supplied marks. An absent mark gives no reliable negative label. The dense subset requires a minimum of five words and at least 85% marked words. Keep author-level results separate.

Use `--extended` in place of `--holdouts` to include the [selective ending comparison](selective.md) across 19 additional inputs. Ordinary fitting exports only the compact model.

The [calibration study](calibration.md) explains the repeated phrases, separate reserve and post-hoc kasra comparison reported by the extended command.

The [connecting-vowel comparison](connecting.md) runs separately from fitting and reports all 81 inputs, including regressions.

The [additional prose audit](prose-reader.md) checks the frozen trial by author and context and keeps unpointed commentary separate.

The [tafsīr comparison](tafsir.md) checks upstream Kitab and both CLI modes separately inside and outside explicit quotations.

The [speech audit](speech.md) separates agreed readings across speakers from generated quotation boundary checks.

## Final alif style

Append `--tanwin-on-alif` to any restore command to put newly generated fatḥatan on a plain final alif. For example, the generated form جِدًّا becomes جِدّاً. Shadda stays on the consonant. The option never adds a missing vowel or changes a word that already has marks.

```sh
node run_model.mjs restore endings.bin original.txt styled.txt --tanwin-on-alif
```

Omit the flag for the original spelling convention. [Speech results](speech.md#where-the-final-vowel-errors-occur) report both conventions and separate prompt endings from words followed by more text.

The [connected kasra experiment](kasra.md) compares three research rules against retained predictions. All training and evaluation runs remain opt-in.

The [breakdown by context](kasra-context.md) compares precision and recall with and without repeated phrase weighting.

## Sequence, dense, residual trials & AR-HQ-20h5 adjudication workbench

Subsequent evaluation-only studies (none promoted to production defaults):

- [Shared masked word/context encoder & dense commentary review](sequence.md) (`AR-HQ-20g`): identified 78 exact human-review verse/span anchors (including 29 outside explicit brackets); unknown blanks remain unknown.
- [Dense publisher-edited joint-mark trial](dense.md) (`AR-HQ-20h1`): 9 Hallberg editions + 15 CC-BY Global ASP stories; calibrated policy empty, individual domains regress.
- [Pooled classical/dense and scholarly TEI trial](pooled.md) (`AR-HQ-20h2`): showed sparse-mark calibration can admit biased blank insertions; added conservative deployment preflight.
- [Observed-mark KEEP/replacement residual](residual.md) (`AR-HQ-20h4`): no blank prediction or insertion; independent tests regressed slightly vs frozen combined, no promotion.

To adjudicate the 78 pinned `AR-HQ-20h5` human-review anchors offline before treating blank positions as confirmed negatives, use the fail-closed CLI and browser workbench (both verified in CI via `tests/arabic-context.test.mjs` and `tests/test_site.py`):

```sh
node adjudicate_review.mjs summary
node adjudicate_review.mjs validate decisions.json
# Or open adjudicate_workbench.html locally (SHA-256 span verification + JSON export)
```
