# Ancient Greek Pitch-Only Error Study (`GR-HQ-1`)

- **Font:** `dist/PolytonicGentium.ttf` (`sha256: 1f4c49637bc73c34…`)
- **Method:** `scripts/eval_greek_pitch_errors.py`
- **Scope:** 37 Greek works (516,553 scored words; 181,377 words retaining non-pitch marks and needing pitch recovery).

## 1. Bare-Text vs Pitch-Only Accuracy by Edition Group

| Edition group | Works | Words | Bare exact | Pitch-removed exact | Retained-mark subset (`both`) | Supplied conflicts |
|---|---:|---:|---:|---:|---:|---:|
| `greek_tei` | 5 | 87,582 | 92.987% | 94.313% | 90.878% (27,505/30,266) | 0 / 37,555 |
| `greek_readers_20` | 20 | 253,576 | 96.069% | 96.923% | 95.748% (87,258/91,133) | 0 / 110,875 |
| `paired_10` | 10 | 151,369 | 96.602% | 97.314% | 96.104% (49,306/51,305) | 0 / 62,292 |
| `ud_tests` | 2 | 24,026 | 95.197% | 95.755% | 94.696% (8,213/8,673) | 0 / 10,721 |
| **Total** | **37** | **516,553** | **95.662%** | **96.541%** | **94.986% (172,282/181,377)** | **0 / 221,443** |

## 2. Mutually Exclusive Pitch-Error Taxonomy

Across all **17,869** pitch-removed word mismatches (`words - partial_exact`):

| Error category | Count | Share of errors | Notes |
|---|---:|---:|---|
| `grave_acute_only` | 2,165 | 12.1% | Oxytone acute vs grave only (punctuation, enclitics, or clause boundary) |
| `wrong_syllable` | 4,227 | 23.7% | Single pitch placed on a different vowel (e.g. OOV / homograph / inflection) |
| `pitch_kind_only` | 1,148 | 6.4% | Acute/grave vs circumflex on the same vowel |
| `spurious_pitch` | 770 | 4.3% | Added pitch to an unaccented word (enclitics/proclitics) |
| `enclitic_double_accent` | 649 | 3.6% | Missing or extra second accent from enclitic throwback |
| `missing_pitch` | 7,206 | 40.3% | Left an accented word without pitch |
| `non_pitch_change` | 1,704 | 9.5% | Breathing/subscript difference on a bare word lacking supplied marks |

### Cross-cutting structural flags (non-exclusive)

- **Enclitic context** (enclitic word, word before an enclitic, or double-accent throwback): **5,434** (30.4%)
- **Immediately before punctuation** (`, . ; · · ; : ! ?`): **3,834** (21.5%)
- **Inside retained-mark subset (`both`)**: **9,095** (50.9%)

## 3. Top Pitch-Only Mismatches (All Words)

| Reference | Prediction | Count |
|---|---|---:|
| `ὃ` | `ὁ` | 608 |
| `ἔστι` | `ἐστι` | 413 |
| `ἔστιν` | `ἐστιν` | 268 |
| `καὶ` | `καί` | 260 |
| `τί` | `τι` | 178 |
| `τι` | `τί` | 163 |
| `δὲ` | `δέ` | 136 |
| `τὸ` | `τό` | 126 |
| `ἔστι` | `ἐστὶ` | 112 |
| `ἦ` | `ἢ` | 103 |
| `ὁτὲ` | `ὅτε` | 103 |
| `ἔστιν` | `ἐστὶν` | 102 |
| `τίς` | `τις` | 93 |
| `ἢ` | `ἤ` | 92 |
| `ἆρα` | `ἄρα` | 89 |
| `γὰρ` | `γάρ` | 88 |
| `εἶ` | `εἰ` | 82 |
| `οἳ` | `οἱ` | 79 |
| `εἰσὶ` | `εἰσι` | 72 |
| `πως` | `πῶς` | 69 |

## 4. Top Mismatches in the Retained-Mark Subset (`both`)

| Reference | Prediction | Count |
|---|---|---:|
| `ὃ` | `ὁ` | 608 |
| `ἔστι` | `ἐστι` | 413 |
| `ἔστιν` | `ἐστιν` | 268 |
| `ἔστι` | `ἐστὶ` | 112 |
| `ἦ` | `ἢ` | 103 |
| `ὁτὲ` | `ὅτε` | 103 |
| `ἔστιν` | `ἐστὶν` | 102 |
| `ἢ` | `ἤ` | 92 |
| `ἆρα` | `ἄρα` | 89 |
| `εἶ` | `εἰ` | 82 |
| `οἳ` | `οἱ` | 79 |
| `εἰσὶ` | `εἰσι` | 72 |
| `ἆρ` | `ἄρ` | 67 |
| `εἰσὶν` | `εἰσιν` | 61 |
| `πῇ` | `πῃ` | 55 |
