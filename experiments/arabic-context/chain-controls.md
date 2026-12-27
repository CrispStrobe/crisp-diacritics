# Name-chain controls and reporting-verb mode

The broader `restore-chain` rule gained 120 net whole-word matches on targeted passages from 51 of 105 additional inputs. It also introduced errors in Tashkeela and one supplied ending in classical tafsīr. The new `restore-chain-reporting` mode only enables the reporting-verb branch. No default change.

## Additional controls

These are targeted samples of groups containing an applicable direct chain or a compound-name cue. The books were previously used for other evaluation tasks; the selected records are not a random sample of all prose. The source labels belong to the edition and can be partial or of uncertain origin.

| Group | Works with retained rows / total | Rows | Marked words | Changed endings | Fixed | Spoiled | Other known | Unknown | Word wins / losses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| publisher | 8 / 13 | 219 | 399 | 283 | 1 | 0 | 0 | 282 | 1 / 0 |
| nights | 6 / 6 | 87 | 82 | 32 | 1 | 0 | 0 | 31 | 0 / 0 |
| maqamat | 2 / 2 | 33 | 183 | 4 | 2 | 0 | 2 | 0 | 0 / 0 |
| muwatta | 1 / 1 | 121 | 943 | 8 | 8 | 0 | 0 | 0 | 8 / 0 |
| arabic-wikisource | 0 / 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 |
| tashkeela | 8 / 9 | 227 | 4474 | 79 | 75 | 2 | 1 | 1 | 73 / 2 |
| van-dyck | 19 / 66 | 44 | 482 | 0 | 0 | 0 | 0 | 0 | 0 / 0 |
| tafsir-classical | 3 / 3 | 224 | 2635 | 509 | 328 | 1 | 0 | 180 | 39 / 0 |
| tafsir-other | 4 / 4 | 65 | 145 | 19 | 1 | 0 | 0 | 18 | 1 / 0 |

Across the 1,020 retained records, 9,343 marked words went from 4,923 to 5,043 whole-word matches. The rule changed 934 final vowels, but 512 of these changes lacked a supplied ending. The 422 known changes comprise 416 improvements, three spoiled endings and three cases where both readings disagree. Two of the spoiled endings were previously correct whole words.

The 66 Van Dyck inputs yielded 44 records containing a relevant cue but no edits. Many publisher and Nights records have no supplied marks at the precise target. This checks applicability and abstention on some witnesses but cannot establish grammatical accuracy on unpointed texts.

## Separating the two correction branches

| Input set / branch | Changes | Endings fixed / spoiled / other wrong | Unknown | Word wins / losses |
|---|---:|---:|---:|---:|
| 105 controls / reporting verbs | 761 | 378 / 0 / 0 | 383 | 87 / 0 |
| 105 controls / prepositions | 173 | 38 / 3 / 3 | 129 | 35 / 2 |
| Previous al-Ṭūsī reserve / reporting verbs | 2 | 2 / 0 / 0 | 0 | 2 / 0 |
| Previous al-Ṭūsī reserve / prepositions | 4 | 3 / 0 / 0 | 1 | 3 / 0 |
| Previous six Hadith API reserves / reporting verbs | 249 | 249 / 0 / 0 | 0 | 244 / 0 |
| Previous six Hadith API reserves / prepositions | 3 | 3 / 0 / 0 | 0 | 3 / 0 |

All three spoiled endings in the wider controls arose in the preposition branch. One involved من in classical tafsīr, where the bare spelling is also used for the interrogative or relative pronoun. The other two were in Tashkeela. The measurements do not establish which grammatical analysis the editor intended. Excluding من alone would leave the other errors.

On the combined historical controls, the reporting-verb branch would retain 333 whole-word gains with no observed losses (87 plus 246). This is a retrospective comparison on the samples that guided the narrower rule. It is exact for these samples because the two branches edit disjoint positions and each word's internal marks are unchanged.

## Fresh reserve for the reporting-verb mode

We ran the narrower rule itself on the remaining eligible records, excluding all earlier selected records and shared eight-word passages within each of the two evaluations (tafsīr and other sources). This yielded 199 records from five inputs. The overlap screen left only four classical tafsīr records and no labeled words in their selected groups.

| Group | Marked words | Changed endings | Fixed | Spoiled | Unknown | Word wins / losses |
|---|---:|---:|---:|---:|---:|---:|
| Publisher | 143 | 98 | 1 | 0 | 97 | 0 / 0 |
| Mālik's Muwaṭṭaʾ | 191 | 1 | 1 | 0 | 0 | 1 / 0 |
| Al-Rawḍ al-unuf | 1,768 | 10 | 10 | 0 | 0 | 9 / 0 |
| Classical tafsīr | 0 | 0 | 0 | 0 | 0 | 0 / 0 |
| Total | 2,102 | 109 | 12 | 0 | 97 | 10 / 0 |

Whole-word agreement rose from 1,218 to 1,228 on this reserve. These are fresh passages from the same editions, not new independent editions. The number of confirmed changes is still low, particularly on publisher prose. Keep both modes optional.

## Repeated and unfamiliar names

The training data contains 678 distinct adjacent name pairs linked by بن or ابن. Comparisons fold alif variants and final alif maqṣūra, and ignore the marker spelling. An unseen pair can contain familiar individual names or occur elsewhere without a marker. We weight each distinct pair and grammatical role once per input, averaging all occurrences including conflicting readings.

| Evaluation / unseen pairs | Endings fixed / spoiled / other wrong | Unknown | Word gains / losses | Weighted gains / losses |
|---|---:|---:|---:|---:|
| 105 controls | 268 / 3 / 3 | 373 | 88 / 2 | 64 / 2 |
| Prior al-Ṭūsī reserve | 2 / 0 / 0 | 1 | 2 / 0 | 2 / 0 |
| Prior Hadith API reserve | 204 / 0 / 0 | 0 | 199 / 0 | 168 / 0 |
| Reporting-only fresh reserve | 8 / 0 / 0 | 69 | 7 / 0 | 6 / 0 |

The gains therefore generalize to unseen **linked pairs**, even after reducing repetition. The experiments do not establish generalization to entirely new authors.

## Compound-name cues

Across the 105 controls and the previous al-Ṭūsī and Hadith API reserves, the simple rule abstains at the marker following a two-token head beginning with عبد or أبو، أبي، أبا.

| Cue | Supplied marker endings | Ḍamma | Kasra |
|---|---:|---:|---:|
| Reporting verb + عبد … | 61 | 61 | 0 |
| Reporting verb + أبو family … | 9 | 6 | 3 |
| Preposition + عبد … | 107 | 0 | 107 |
| Preposition + أبو family … | 14 | 0 | 14 |

These are lexical cues rather than a parsed syntactic analysis. The difference between the two compound families is substantial enough to justify separate experiments. Do not copy the report-verb case to the second component of a construct name.

## Reproduction

Use the same frozen article bundle and source pins as [the previous study](chain.md). The controls include CC BY and public-domain e-texts plus CC BY-SA and GPL evaluation-only inputs. No Tier B text enters training. The evaluator selects up to 160 rows per input after finding a direct or compound-name cue. For the large Tafsir Center CSVs, it samples up to 512 candidate physical records before decoding and checking reader boundaries. Runs are split to fit ordinary CPU memory. Both screen against training and the original model tests, and screen cross-edition overlaps in processing order within the run. The confirmation excludes the exact earlier candidate selections and their eight-word passages before evaluating. It can still contain shorter common formulas.

```sh
node --expose-gc --max-old-space-size=950 chain_controls.mjs ./cache article.bin other.json --other
node --expose-gc --max-old-space-size=950 chain_controls.mjs ./cache article.bin tafsir.json --tafsir
node chain_controls_summary.mjs other.json tafsir.json
node --max-old-space-size=950 chain_eval.mjs ./cache article.bin previous-reserve.json
node chain_controls_summary.mjs previous-reserve.json
node --expose-gc --max-old-space-size=950 chain_controls.mjs ./cache article.bin confirm-other.json --other --reserve
node --expose-gc --max-old-space-size=950 chain_controls.mjs ./cache article.bin confirm-tafsir.json --tafsir --reserve
node chain_controls_summary.mjs confirm-other.json confirm-tafsir.json
node test_real_export.mjs endings.bin --chain-reporting
node run_model.mjs restore-chain-reporting endings.bin original.txt names.txt
```

The report contains aggregate counts and corpus pins are reused from the existing manifests. No passages or individual names from the controls are published in the report.
