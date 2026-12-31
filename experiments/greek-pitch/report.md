# Ancient Greek Pitch-Only Error Study (`GR-HQ-1`)

- **Font:** `dist/PolytonicGentium.ttf` (`sha256: 31dcf62c3d29ca7b…`)
- **Method:** `scripts/eval_greek_pitch_errors.py`
- **Scope:** 37 Greek works (516,553 scored words; 181,377 words retaining non-pitch marks and needing pitch recovery).

## 1. Bare-Text vs Pitch-Only Accuracy by Edition Group

| Edition group | Works | Words | Bare exact | Pitch-removed exact | Retained-mark subset (`both`) | Supplied conflicts |
|---|---:|---:|---:|---:|---:|---:|
| `greek_tei` | 5 | 87,582 | 92.838% | 93.494% | 88.753% (26,862/30,266) | 0 / 37,555 |
| `greek_readers_20` | 20 | 253,576 | 95.826% | 95.707% | 92.791% (84,563/91,133) | 0 / 110,875 |
| `paired_10` | 10 | 151,369 | 96.398% | 96.209% | 93.201% (47,817/51,305) | 0 / 62,292 |
| `ud_tests` | 2 | 24,026 | 95.097% | 95.276% | 93.601% (8,118/8,673) | 0 / 10,721 |
| **Total** | **37** | **516,553** | **95.453%** | **95.459%** | **92.272% (167,360/181,377)** | **0 / 221,443** |

## 2. Mutually Exclusive Pitch-Error Taxonomy

Across all **23,459** pitch-removed word mismatches (`words - partial_exact`):

| Error category | Count | Share of errors | Notes |
|---|---:|---:|---|
| `grave_acute_only` | 2,718 | 11.6% | Oxytone acute vs grave only (punctuation, enclitics, or clause boundary) |
| `wrong_syllable` | 4,236 | 18.1% | Single pitch placed on a different vowel (e.g. OOV / homograph / inflection) |
| `pitch_kind_only` | 1,584 | 6.8% | Acute/grave vs circumflex on the same vowel |
| `spurious_pitch` | 628 | 2.7% | Added pitch to an unaccented word (enclitics/proclitics) |
| `enclitic_double_accent` | 781 | 3.3% | Missing or extra second accent from enclitic throwback |
| `missing_pitch` | 11,551 | 49.2% | Left an accented word without pitch |
| `non_pitch_change` | 1,961 | 8.4% | Breathing/subscript difference on a bare word lacking supplied marks |

### Cross-cutting structural flags (non-exclusive)

- **Enclitic context** (enclitic word, word before an enclitic, or double-accent throwback): **9,356** (39.9%)
- **Immediately before punctuation** (`, . ; · · ; : ! ?`): **4,860** (20.7%)
- **Inside retained-mark subset (`both`)**: **14,017** (59.8%)

## 3. Top Pitch-Only Mismatches (All Words)

| Reference | Prediction | Count |
|---|---|---:|
| `ἔστι` | `ἐστι` | 879 |
| `ὃ` | `ὁ` | 794 |
| `ἔστιν` | `ἐστιν` | 617 |
| `ἐστὶν` | `ἐστιν` | 535 |
| `καὶ` | `καί` | 534 |
| `ἐστὶ` | `ἐστι` | 469 |
| `εἴ` | `εἰ` | 381 |
| `ἐστίν` | `ἐστιν` | 379 |
| `οὔ` | `οὐ` | 366 |
| `ὅ` | `ὁ` | 190 |
| `τί` | `τι` | 189 |
| `δὲ` | `δέ` | 173 |
| `τι` | `τί` | 163 |
| `τὸ` | `τό` | 160 |
| `εἰσὶ` | `εἰσι` | 160 |
| `εἰσὶν` | `εἰσιν` | 155 |
| `ἢ` | `ἤ` | 136 |
| `ἐστί` | `ἐστι` | 135 |
| `αὕτη` | `αὑτῇ` | 131 |
| `ἦ` | `ἢ` | 109 |

## 4. Top Mismatches in the Retained-Mark Subset (`both`)

| Reference | Prediction | Count |
|---|---|---:|
| `ἔστι` | `ἐστι` | 879 |
| `ὃ` | `ὁ` | 794 |
| `ἔστιν` | `ἐστιν` | 617 |
| `ἐστὶν` | `ἐστιν` | 535 |
| `ἐστὶ` | `ἐστι` | 469 |
| `εἴ` | `εἰ` | 381 |
| `ἐστίν` | `ἐστιν` | 379 |
| `οὔ` | `οὐ` | 366 |
| `ὅ` | `ὁ` | 190 |
| `εἰσὶ` | `εἰσι` | 160 |
| `εἰσὶν` | `εἰσιν` | 155 |
| `ἢ` | `ἤ` | 136 |
| `ἐστί` | `ἐστι` | 135 |
| `αὕτη` | `αὑτῇ` | 131 |
| `ἦ` | `ἢ` | 109 |
