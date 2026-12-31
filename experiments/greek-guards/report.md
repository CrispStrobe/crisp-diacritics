# Greek Clause-Initial `ἆρ’` and Modal `ἂν ᾖ` Guard Evaluation (`GR-GUARD-1`)

- **Font:** `dist/PolytonicGentium.ttf` (`sha256: 871f36442c46d6a6…`)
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

## 2. `ἂν η` and `ἐὰν η` (`ᾖ` vs `ἤ`/`ἢ` vs `ἡ`)

| Corpus group | `ἐὰν ᾖ` / other | `ἂν ᾖ` | `ἂν ἤ`/`ἢ` | `ἂν ἡ` | `ἂν` other | `ἂν ᾖ` precision |
|---|---:|---:|---:|---:|---:|---:|
| `defaults_dev` | 7/1 | 19 | 4 | 5 | 1 | 65.5% |
| `greek_readers` | 9/8 | 84 | 11 | 41 | 3 | 60.4% |
| `greek_works` | 19/5 | 56 | 21 | 43 | 3 | 45.5% |
| `greek_tei` | 0/0 | 4 | 0 | 1 | 0 | 80.0% |
| `ud_tests` | 1/0 | 0 | 0 | 0 | 0 | — |
| `sblgnt` | 7/2 | 0 | 0 | 0 | 0 | — |

## 3. Preceding/following context for `ἂν` + non-subjunctive `η` (unseen groups combined)

| Preceding token before `ἂν` | Non-subjunctive `η` (losses) | Subjunctive `ᾖ` (wins) |
|---|---:|---:|
| `<'>` | 19 | 6 |
| `ειη` | 17 | 0 |
| `<ʼ>` | 11 | 7 |
| `γαρ` | 6 | 4 |
| `ων` | 3 | 4 |
| `<,>` | 3 | 15 |
| `εως` | 3 | 9 |
| `ο` | 3 | 26 |
| `πως` | 2 | 0 |
| `αισθοιτο` | 2 | 0 |
| `ην` | 2 | 0 |
| `οπερ` | 2 | 0 |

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

## 4. Verdict (keep `6.107` defaults unchanged)

- **Do not restrict `ἆρ’` to clause-initial only:** on the unseen corpora, mid-clause elided `αρ’` before the target words is **62 `ἆρ’` vs 19 `ἄρ’`** (and comma-preceded is exclusively `ἆρ’`). Restricting `short_rule("ἆρ", ...)` to start/stop/comma would cause a net loss of **-42** words on unseen works.
- **Unconditional `ἂν ᾖ` is noisy on unseen prose (144 `ᾖ` vs 123 non-subjunctive):** losses are dominated by feminine article `ἡ` and conjunction `ἤ`/`ἢ` after a potential optative or past indicative (e.g. `εἴη ἂν ἡ ...`: 17 losses, 0 wins; elided `δʼ`/`τʼ ἂν η`: 30 losses vs 13 wins), whereas relative/subordinating `ὃ ἂν ᾖ` (26–3), `ἕως ἂν ᾖ` (9–3), and `, ἂν ᾖ` (15–3) are strongly subjunctive. Keep `PolytonicGentium.ttf` `6.107` defaults unchanged until a scoped optative/article guard is validated on fresh held-out editions.
