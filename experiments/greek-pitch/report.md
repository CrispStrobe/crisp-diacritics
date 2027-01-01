# Ancient Greek Pitch-Only Error Study (`GR-HQ-1`)

- **Font:** `dist/PolytonicGentium.ttf` (`sha256: 390e8b3130bec36f…`)
- **Method:** `scripts/eval_greek_pitch_errors.py`
- **Scope:** 37 Greek works (516,553 scored words; 181,377 words retaining non-pitch marks and needing pitch recovery).

## 1. Bare-Text vs Pitch-Only Accuracy by Edition Group

| Edition group | Works | Words | Bare exact | Pitch-removed exact | Retained-mark subset (`both`) | Supplied conflicts |
|---|---:|---:|---:|---:|---:|---:|
| `greek_tei` | 5 | 87,582 | 92.946% | 94.043% | 90.207% (27,302/30,266) | 0 / 37,555 |
| `greek_readers_20` | 20 | 253,576 | 95.942% | 96.472% | 94.752% (86,350/91,133) | 0 / 110,875 |
| `paired_10` | 10 | 151,369 | 96.507% | 96.888% | 95.022% (48,751/51,305) | 0 / 62,292 |
| `ud_tests` | 2 | 24,026 | 95.134% | 95.596% | 94.431% (8,190/8,673) | 0 / 10,721 |
| **Total** | **37** | **516,553** | **95.562%** | **96.141%** | **94.054% (170,593/181,377)** | **0 / 221,443** |

## 2. Mutually Exclusive Pitch-Error Taxonomy

Across all **19,932** pitch-removed word mismatches (`words - partial_exact`):

| Error category | Count | Share of errors | Notes |
|---|---:|---:|---|
| `grave_acute_only` | 2,227 | 11.2% | Oxytone acute vs grave only (punctuation, enclitics, or clause boundary) |
| `wrong_syllable` | 4,402 | 22.1% | Single pitch placed on a different vowel (e.g. OOV / homograph / inflection) |
| `pitch_kind_only` | 1,584 | 7.9% | Acute/grave vs circumflex on the same vowel |
| `spurious_pitch` | 762 | 3.8% | Added pitch to an unaccented word (enclitics/proclitics) |
| `enclitic_double_accent` | 779 | 3.9% | Missing or extra second accent from enclitic throwback |
| `missing_pitch` | 8,217 | 41.2% | Left an accented word without pitch |
| `non_pitch_change` | 1,961 | 9.8% | Breathing/subscript difference on a bare word lacking supplied marks |

### Cross-cutting structural flags (non-exclusive)

- **Enclitic context** (enclitic word, word before an enclitic, or double-accent throwback): **6,308** (31.6%)
- **Immediately before punctuation** (`, . ; · · ; : ! ?`): **4,142** (20.8%)
- **Inside retained-mark subset (`both`)**: **10,784** (54.1%)

## 3. Top Pitch-Only Mismatches (All Words)

| Reference | Prediction | Count |
|---|---|---:|
| `ὃ` | `ὁ` | 608 |
| `ἔστι` | `ἐστι` | 488 |
| `ἔστιν` | `ἐστιν` | 343 |
| `καὶ` | `καί` | 260 |
| `ἐστὶν` | `ἐστιν` | 209 |
| `τί` | `τι` | 189 |
| `ἐστὶ` | `ἐστι` | 167 |
| `τι` | `τί` | 163 |
| `δὲ` | `δέ` | 136 |
| `αὕτη` | `αὑτῇ` | 131 |
| `τὸ` | `τό` | 126 |
| `ἦ` | `ἢ` | 109 |
| `ὁτὲ` | `ὅτε` | 103 |
| `εἰσὶ` | `εἰσι` | 98 |
| `εἶ` | `εἰ` | 97 |
| `τίς` | `τις` | 96 |
| `ἢ` | `ἤ` | 92 |
| `ἆρα` | `ἄρα` | 89 |
| `γὰρ` | `γάρ` | 88 |
| `εἰσὶν` | `εἰσιν` | 88 |

## 4. Top Mismatches in the Retained-Mark Subset (`both`)

| Reference | Prediction | Count |
|---|---|---:|
| `ὃ` | `ὁ` | 608 |
| `ἔστι` | `ἐστι` | 488 |
| `ἔστιν` | `ἐστιν` | 343 |
| `ἐστὶν` | `ἐστιν` | 209 |
| `ἐστὶ` | `ἐστι` | 167 |
| `αὕτη` | `αὑτῇ` | 131 |
| `ἦ` | `ἢ` | 109 |
| `ὁτὲ` | `ὅτε` | 103 |
| `εἰσὶ` | `εἰσι` | 98 |
| `εἶ` | `εἰ` | 97 |
| `ἢ` | `ἤ` | 92 |
| `ἆρα` | `ἄρα` | 89 |
| `εἰσὶν` | `εἰσιν` | 88 |
| `ἐστίν` | `ἐστιν` | 83 |
| `αὐτὴ` | `αὐτῇ` | 79 |
