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

## Evaluation

The frozen compact predictor uses 16-bit hashed features, two training epochs and seed 127. The exported model retains the Prose final mark if the predicted replacement is empty. The report separately evaluates two experimental predictors trained on observed final or internal labels. Each skips positions without a supplied mark after ignoring dagger alif. Those predictors are comparison arms only.

[The additional e-texts](holdouts.json) include the Maqāmāt of al-Hamaḏānī and al-Ḥarīrī, with verse as well as prose, and Mālik's Muwaṭṭaʾ. Use the linked audit files in the [CrispFolio snapshot](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/621cdddc983baab0b75d00c70bf60680f51898ac/audit) for source credits, scope and revision history. The Wikisource records retain CC BY-SA 4.0 and are evaluation only. Human vocalization provenance is uncertain. We include no OCR, artificial labels or third-party text payloads in this folder. Full-row duplicates and shared eight-word sequences are screened against the correction training rows. Exposure during upstream font training remains unknown.

For partial editions prefer recovery of supplied marks. An absent mark gives no reliable negative label. The dense subset requires a minimum of five words and at least 85% marked words. Keep author-level results separate.

Use `--extended` in place of `--holdouts` to include the [selective ending comparison](selective.md) across 19 additional inputs. The research predictor is never exported.

The [calibration study](calibration.md) explains the repeated phrases, separate reserve and post-hoc kasra comparison reported by the extended command.

The [connecting-vowel comparison](connecting.md) runs separately from fitting and reports all 81 inputs, including regressions.
