# Ancient Greek Pitch-Only Error Study (`GR-HQ-1`)

- **Font:** `dist/PolytonicGentium.ttf` (`sha256: fdbe3e311d9eeff3…`)
- **Method:** `scripts/eval_greek_pitch_errors.py`
- **Scope:** 37 Greek works (516,553 scored words; 181,377 words retaining non-pitch marks and needing pitch recovery).

## 1. Bare-Text vs Pitch-Only Accuracy by Edition Group

| Edition group | Works | Words | Bare exact | Pitch-removed exact | Retained-mark subset (`both`) | Supplied conflicts |
|---|---:|---:|---:|---:|---:|---:|
| `greek_tei` | 5 | 87,582 | 92.836% | 93.875% | 89.972% (27,231/30,266) | 0 / 37,555 |
| `greek_readers_20` | 20 | 253,576 | 95.826% | 96.228% | 94.313% (85,950/91,133) | 0 / 110,875 |
| `paired_10` | 10 | 151,369 | 96.399% | 96.704% | 94.724% (48,598/51,305) | 0 / 62,292 |
| `ud_tests` | 2 | 24,026 | 95.097% | 95.551% | 94.373% (8,185/8,673) | 0 / 10,721 |
| **Total** | **37** | **516,553** | **95.453%** | **95.937%** | **93.708% (169,964/181,377)** | **0 / 221,443** |

## 2. Mutually Exclusive Pitch-Error Taxonomy

Across all **20,987** pitch-removed word mismatches (`words - partial_exact`):

| Error category | Count | Share of errors | Notes |
|---|---:|---:|---|
| `grave_acute_only` | 2,766 | 13.2% | Oxytone acute vs grave only (punctuation, enclitics, or clause boundary) |
| `wrong_syllable` | 4,388 | 20.9% | Single pitch placed on a different vowel (e.g. OOV / homograph / inflection) |
| `pitch_kind_only` | 1,584 | 7.5% | Acute/grave vs circumflex on the same vowel |
| `spurious_pitch` | 758 | 3.6% | Added pitch to an unaccented word (enclitics/proclitics) |
| `enclitic_double_accent` | 779 | 3.7% | Missing or extra second accent from enclitic throwback |
| `missing_pitch` | 8,751 | 41.7% | Left an accented word without pitch |
| `non_pitch_change` | 1,961 | 9.3% | Breathing/subscript difference on a bare word lacking supplied marks |

### Cross-cutting structural flags (non-exclusive)

- **Enclitic context** (enclitic word, word before an enclitic, or double-accent throwback): **7,182** (34.2%)
- **Immediately before punctuation** (`, . ; · · ; : ! ?`): **4,156** (19.8%)
- **Inside retained-mark subset (`both`)**: **11,413** (54.4%)

## 3. Top Pitch-Only Mismatches (All Words)

| Reference | Prediction | Count |
|---|---|---:|
| `ὃ` | `ὁ` | 778 |
| `ἔστι` | `ἐστι` | 725 |
| `καὶ` | `καί` | 534 |
| `ἔστιν` | `ἐστιν` | 424 |
| `ἐστὶν` | `ἐστιν` | 217 |
| `τί` | `τι` | 189 |
| `δὲ` | `δέ` | 173 |
| `ἐστὶ` | `ἐστι` | 172 |
| `τι` | `τί` | 163 |
| `τὸ` | `τό` | 160 |
| `ἢ` | `ἤ` | 136 |
| `αὕτη` | `αὑτῇ` | 131 |
| `εἰσὶ` | `εἰσι` | 110 |
| `ἦ` | `ἢ` | 109 |
| `ὁτὲ` | `ὅτε` | 103 |
| `γὰρ` | `γάρ` | 97 |
| `εἶ` | `εἰ` | 97 |
| `τίς` | `τις` | 96 |
| `εἰσὶν` | `εἰσιν` | 90 |
| `οἳ` | `οἱ` | 90 |

## 4. Top Mismatches in the Retained-Mark Subset (`both`)

| Reference | Prediction | Count |
|---|---|---:|
| `ὃ` | `ὁ` | 778 |
| `ἔστι` | `ἐστι` | 725 |
| `ἔστιν` | `ἐστιν` | 424 |
| `ἐστὶν` | `ἐστιν` | 217 |
| `ἐστὶ` | `ἐστι` | 172 |
| `ἢ` | `ἤ` | 136 |
| `αὕτη` | `αὑτῇ` | 131 |
| `εἰσὶ` | `εἰσι` | 110 |
| `ἦ` | `ἢ` | 109 |
| `ὁτὲ` | `ὅτε` | 103 |
| `εἶ` | `εἰ` | 97 |
| `εἰσὶν` | `εἰσιν` | 90 |
| `οἳ` | `οἱ` | 90 |
| `ἆρα` | `ἄρα` | 89 |
| `ἐστίν` | `ἐστιν` | 83 |
