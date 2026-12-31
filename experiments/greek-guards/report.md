# Greek Clause-Initial `ἆρ’` and Modal `ἂν ᾖ` Guard Evaluation (`GR-GUARD-1`)

- **Font:** `/tmp/greek-6.107.ttf` (`sha256: 871f36442c46d6a6…`)
- **Method:** `scripts/eval_greek_guards.py`

## 1. Elided `ἆρ’` vs `ἄρ’` before `{ου, ουκ, ουχ, ουν, αν, εστι, εστιν}`

| Corpus group | Works | Start (`ἆρ`/`ἄρ`) | Strong stop (`ἆρ`/`ἄρ`) | Comma (`ἆρ`/`ἄρ`) | Mid-clause word (`ἆρ`/`ἄρ`) | Policy A net (start+stop) | Policy B net (start+stop+comma) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `defaults_dev` | 10 | 34/0 | 0/0 | 6/0 | 1/6 | -2 | +4 |
| `greek_readers` | 40 | 158/0 | 24/0 | 35/0 | 41/11 | -64 | -29 |
| `greek_works` | 32 | 187/1 | 14/0 | 24/0 | 21/8 | -37 | -13 |
| `greek_tei` | 5 | 0/0 | 0/0 | 0/0 | 0/0 | +0 | +0 |
| `ud_tests` | 2 | 0/0 | 0/0 | 0/0 | 0/0 | +0 | +0 |
| `sblgnt` | 1 | 0/0 | 0/0 | 0/0 | 0/0 | +0 | +0 |
| `perseus_test` | 1 | 39/0 | 2/0 | 7/0 | 0/1 | -6 | +1 |

## 2. `ἂν η` and `ἐὰν η` (`ᾖ` vs `ἤ`/`ἢ` vs `ἡ`)

| Corpus group | `ἐὰν ᾖ` / other | `ἂν ᾖ` | `ἂν ἤ`/`ἢ` | `ἂν ἡ` | `ἂν` other | `ἂν ᾖ` precision |
|---|---:|---:|---:|---:|---:|---:|
| `defaults_dev` | 7/1 | 19 | 4 | 5 | 1 | 65.5% |
| `greek_readers` | 9/8 | 84 | 11 | 41 | 3 | 60.4% |
| `greek_works` | 19/5 | 56 | 21 | 43 | 3 | 45.5% |
| `greek_tei` | 0/0 | 4 | 0 | 1 | 0 | 80.0% |
| `ud_tests` | 1/0 | 0 | 0 | 0 | 0 | — |
| `sblgnt` | 7/2 | 0 | 0 | 0 | 0 | — |
| `perseus_test` | 16/9 | 29 | 8 | 10 | 2 | 59.2% |

## 3. Preceding/following context for `ἂν` + non-subjunctive `η` (unseen groups combined)

| Preceding token before `ἂν` | Non-subjunctive `η` (losses) | Subjunctive `ᾖ` (wins) |
|---|---:|---:|
| `<'>` | 19 | 6 |
| `ειη` | 17 | 0 |
| `<ʼ>` | 14 | 10 |
| `γαρ` | 8 | 4 |
| `πως` | 3 | 0 |
| `ων` | 3 | 4 |
| `<,>` | 3 | 21 |
| `εως` | 3 | 9 |
| `ο` | 3 | 26 |
| `αισθοιτο` | 2 | 0 |
| `αχρις` | 2 | 0 |
| `ην` | 2 | 0 |

Top unseen `(prev, ref_η, after)` non-subjunctive triples:

- `<ʼ>` `ἂν` `ἡ` `οσφρησις`: **2**
- `αισθοιτο` `ἂν` `ἡ` `ψυχη`: **2**
- `γαρ` `ἂν` `ἡ` `επιφανεια`: **2**
- `<'>` `ἂν` `ἡ` `αισθησις`: **2**
- `ειη` `ἂν` `ἡ` `σωφροσυνη`: **2**
- `ην` `ἂν` `ἡ` `του`: **2**
- `ου` `ἂν` `ἡ` `βουλη`: **1**
- `αλλοιωθειη` `ἂν` `ἤ` `επι`: **1**
- `ειη` `ἂν` `ἡ` `οσφρησις`: **1**
- `πως` `ἂν` `ἡ` `κορη`: **1**
- `οποια` `ἂν` `ἡ` `της`: **1**
- `ειη` `ἂν` `ἡ` `οσμη`: **1**

## 4. Verdict

- **Do not restrict `ἆρ’` to clause-initial only:** on the unseen corpora, mid-clause elided `αρ’` before the target words is **62 `ἆρ’` vs 20 `ἄρ’`** (and comma-preceded is exclusively `ἆρ’`). Restricting `short_rule("ἆρ", ...)` to start/stop/comma would cause a net loss of **-41** words on unseen works.
- **Order modal `ἂν ᾖ` after `Pass 2B` next-bigrams (`Polytonic Gentium 6.108`):** unconditional `ἂν ᾖ` before `Pass 2B` overrides learned `ἡ` + feminine-noun/genitive bigrams (`189` `ἡ` vs `11` `ᾖ` on `greek_perseus_train.txt`, 94.5%). Moving `ἂν ᾖ` to `Pass 2B-2` immediately after `st_p2b_eta` lets learned `ἡ` bigrams fire first (e.g. `εἴη ἂν ἡ ψυχή`) while preserving `ἂν ᾖ` elsewhere (`ἕως ἂν ᾖ`, `ὃ ἂν ᾖ`) and keeping `ἐὰν ᾖ`, SBLGNT, UD tests, and `ss08` intact controls unchanged.

## 5. Candidate HarfBuzz Comparison

- **Candidate:** `dist/PolytonicGentium.ttf` (`sha256: 31dcf62c3d29ca7b…`)

| Corpus group | Changed | Gains | Losses | Changed errors | Net | `ss08` regressions |
|---|---:|---:|---:|---:|---:|---:|
| `defaults_dev` | 6 | +4 | -2 | 0 | +2 | 0 |
| `greek_readers` | 35 | +26 | -8 | 1 | +18 | 0 |
| `greek_works` | 41 | +38 | -3 | 0 | +35 | 0 |
| `greek_tei` | 1 | +1 | -0 | 0 | +1 | 0 |
| `ud_tests` | 0 | +0 | -0 | 0 | +0 | 0 |
| `sblgnt` | 0 | +0 | -0 | 0 | +0 | 0 |
| `perseus_test` | 7 | +5 | -1 | 1 | +4 | 0 |
| **Total** | **90** | **+74** | **-14** | **2** | **+60** | **0** |
