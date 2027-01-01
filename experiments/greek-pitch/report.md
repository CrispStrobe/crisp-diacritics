# Ancient Greek Pitch-Only Error Study (`GR-HQ-1`)

- **Font:** `dist/PolytonicGentium.ttf` (`sha256: 691f3e078881ff9f…`)
- **Method:** `scripts/eval_greek_pitch_errors.py`
- **Scope:** 37 Greek works (516,553 scored words; 181,377 words retaining non-pitch marks and needing pitch recovery).

## 1. Bare-Text vs Pitch-Only Accuracy by Edition Group

| Edition group | Works | Words | Bare exact | Pitch-removed exact | Retained-mark subset (`both`) | Supplied conflicts |
|---|---:|---:|---:|---:|---:|---:|
| `greek_tei` | 5 | 87,582 | 92.949% | 94.274% | 90.861% (27,500/30,266) | 0 / 37,555 |
| `greek_readers_20` | 20 | 253,576 | 95.953% | 96.788% | 95.604% (87,127/91,133) | 0 / 110,875 |
| `paired_10` | 10 | 151,369 | 96.509% | 97.208% | 95.963% (49,234/51,305) | 0 / 62,292 |
| `ud_tests` | 2 | 24,026 | 95.134% | 95.684% | 94.673% (8,211/8,673) | 0 / 10,721 |
| **Total** | **37** | **516,553** | **95.569%** | **96.433%** | **94.870% (172,072/181,377)** | **0 / 221,443** |

## 2. Mutually Exclusive Pitch-Error Taxonomy

Across all **18,424** pitch-removed word mismatches (`words - partial_exact`):

| Error category | Count | Share of errors | Notes |
|---|---:|---:|---|
| `grave_acute_only` | 2,238 | 12.1% | Oxytone acute vs grave only (punctuation, enclitics, or clause boundary) |
| `wrong_syllable` | 4,206 | 22.8% | Single pitch placed on a different vowel (e.g. OOV / homograph / inflection) |
| `pitch_kind_only` | 1,156 | 6.3% | Acute/grave vs circumflex on the same vowel |
| `spurious_pitch` | 758 | 4.1% | Added pitch to an unaccented word (enclitics/proclitics) |
| `enclitic_double_accent` | 758 | 4.1% | Missing or extra second accent from enclitic throwback |
| `missing_pitch` | 7,604 | 41.3% | Left an accented word without pitch |
| `non_pitch_change` | 1,704 | 9.2% | Breathing/subscript difference on a bare word lacking supplied marks |

### Cross-cutting structural flags (non-exclusive)

- **Enclitic context** (enclitic word, word before an enclitic, or double-accent throwback): **5,871** (31.9%)
- **Immediately before punctuation** (`, . ; · · ; : ! ?`): **3,885** (21.1%)
- **Inside retained-mark subset (`both`)**: **9,305** (50.5%)

## 3. Top Pitch-Only Mismatches (All Words)

| Reference | Prediction | Count |
|---|---|---:|
| `ὃ` | `ὁ` | 608 |
| `ἔστι` | `ἐστι` | 414 |
| `ἔστιν` | `ἐστιν` | 269 |
| `καὶ` | `καί` | 260 |
| `τί` | `τι` | 178 |
| `τι` | `τί` | 163 |
| `δὲ` | `δέ` | 136 |
| `τὸ` | `τό` | 126 |
| `ἔστι` | `ἐστὶ` | 111 |
| `ἦ` | `ἢ` | 109 |
| `ὁτὲ` | `ὅτε` | 103 |
| `ἔστιν` | `ἐστὶν` | 102 |
| `τίς` | `τις` | 93 |
| `ἢ` | `ἤ` | 92 |
| `ἆρα` | `ἄρα` | 89 |
| `γὰρ` | `γάρ` | 88 |
| `εἰσὶ` | `εἰσι` | 84 |
| `εἶ` | `εἰ` | 82 |
| `τινὸς` | `τινος` | 81 |
| `οἳ` | `οἱ` | 79 |

## 4. Top Mismatches in the Retained-Mark Subset (`both`)

| Reference | Prediction | Count |
|---|---|---:|
| `ὃ` | `ὁ` | 608 |
| `ἔστι` | `ἐστι` | 414 |
| `ἔστιν` | `ἐστιν` | 269 |
| `ἔστι` | `ἐστὶ` | 111 |
| `ἦ` | `ἢ` | 109 |
| `ὁτὲ` | `ὅτε` | 103 |
| `ἔστιν` | `ἐστὶν` | 102 |
| `ἢ` | `ἤ` | 92 |
| `ἆρα` | `ἄρα` | 89 |
| `εἰσὶ` | `εἰσι` | 84 |
| `εἶ` | `εἰ` | 82 |
| `οἳ` | `οἱ` | 79 |
| `εἰσὶν` | `εἰσιν` | 68 |
| `ἆρ` | `ἄρ` | 67 |
| `ἐστὶν` | `ἐστιν` | 59 |
