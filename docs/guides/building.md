# Rebuilding fonts, testing and exporting rules

[Project overview](../../README.md) · [Guide index](README.md)

## Rebuild, Test & Export Locally

To rebuild these versions from the frozen learned rules without fetching the training corpora, install the Python tools below and run the following in a clone with the history of `6e77804`. The scripts check the input hashes and recompile contextual logic, stylistic sets and palettes from source.

```sh
git show 6e77804:dist/NiqqudNoto.ttf > /tmp/previous-hebrew.ttf
git show 6e77804:dist/PolytonicGentium.ttf > /tmp/previous-greek.ttf
.venv/bin/python scripts/rebuild_hebrew_font.py /tmp/previous-hebrew.ttf
.venv/bin/python scripts/build_arabic_font.py
.venv/bin/python scripts/rebuild_greek_font.py /tmp/previous-greek.ttf
.venv/bin/python scripts/export_dart_rules.py --no-fixtures
```

The Mishnah feature uses `scripts/mishnah_rules.tsv`. To regenerate this file separately, run `python scripts/derive_mishnah.py /tmp/previous-hebrew.ttf --download`. This step only reads the 43 development tractates. The frozen builds used fontTools 4.61.1, Brotli 1.2.1 and uharfbuzz 0.57.0.

For full training and evaluation, use the commands below. The browser tests need Chrome or Chromium on the path (or set `CHROME_BIN`).

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python "fonttools[woff]" uharfbuzz brotli playwright

# Download open-licensed Hebrew & Greek corpora into data/ (gitignored)
./scripts/fetch_corpora.sh

# Biblical & Classical Hebrew (Niqqud Noto)
.venv/bin/python scripts/prepare_hebrew_data.py
.venv/bin/python scripts/derive_full_spellings.py  # points מקודשת by מְקֻדֶּשֶׁת; the result is in the repository
.venv/bin/python scripts/build_hebrew_font.py
.venv/bin/python scripts/eval_hebrew_font.py

# Ancient Greek (Polytonic Gentium)
.venv/bin/python scripts/prepare_greek_data.py
.venv/bin/python scripts/build_greek_font.py
.venv/bin/python scripts/eval_greek_font.py

# Corpus evaluations at pinned commits (Byzantine NT, Project Ben-Yehuda, Rabbinic works from Sefaria)
.venv/bin/python scripts/eval_corpora.py greek
.venv/bin/python scripts/eval_corpora.py greek-editions --features ss06
.venv/bin/python scripts/eval_corpora.py fathers
git show 6e77804:dist/PolytonicGentium.ttf > data/old-grc.ttf
.venv/bin/python scripts/eval_greek_partial.py --baseline data/old-grc.ttf
.venv/bin/python scripts/eval_greek_variants.py
.venv/bin/python scripts/eval_greek_variants.py --sentences data/greek_ud_proiel_test.txt
.venv/bin/python scripts/eval_greek_variants.py --sentences data/greek_ud_perseus_test.txt
# Repeat the variants commands with --font data/old-grc.ttf to compare.
.venv/bin/python scripts/eval_corpora.py hebrew
.venv/bin/python scripts/eval_corpora.py rabbinic

# Export rules for the Dart package & run Dart tests
.venv/bin/python scripts/export_dart_rules.py --no-fixtures
(cd dart && dart pub get && dart analyze --fatal-infos && dart test)

# Build and test the site and fonts (no corpora needed)
npm run build
node --test tests/*.test.mjs
.venv/bin/python -m unittest discover -s tests -v
```
