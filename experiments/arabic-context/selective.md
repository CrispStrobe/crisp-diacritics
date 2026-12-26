# Selective final vowels in Arabic

[Verification run](https://github.com/CrispStrobe/crisp-diacritics/actions/runs/52018540869) · [Additional editions and credits](extended-inputs.json) · [Earlier three works](holdouts.json)

Keep the retained-ending CLI. Selective substitution improves the earlier three works, especially Mālik (+71 normalized words), but loses 36 matches on the other hadith samples. Al-Tirmidhī and Muslim account for 37 losses net between them. The 13 publisher texts gain just two matches overall. The four Rasāʾil volumes together lose four. These results do not support general deployment.

## Method

The reference system is the exported compact model on the Prose font. The research arm keeps its confident corrections (margin above 20). Otherwise, a second predictor trained only on supplied final labels can substitute a vowel at a margin above 30. It must preserve shadda and cannot fill or erase an ending. Both models see bare words. These are reconstruction scores, not edits to a reader's pointed input.

The nine original controls are checked against frozen reports. After fitting, we load three earlier evaluation works plus 19 additional inputs from CrispFolio. We scan all nonblank lines of the 13 publisher books and sample 512 evenly spaced rows per hadith collection before filtering. The three earlier works retain their previous sampling. We remove duplicates within each work and screen for overlap with the correction training rows, including shared eight-word passages. We score marked words in retained rows. Repeated passages across evaluation works and exposure during upstream font training remain possible.

The publisher books mix prose, verse, quotations and editorial matter. They are regression controls. The Hadith API sample has uncertain vocalization provenance. Use it as a separate stress test. No evaluation source supplied training labels. No extra or missing mark was introduced relative to the CLI on the scored words. This check covers mark counts, not correctness.

## Paired results

Whole-word agreement ignores dagger alif. Position recovery counts a letter if every supplied mark on it is present. A change at an unmarked final letter has unknown correctness in a partially pointed edition. Of the 232 substitutions on publisher texts, 98 fall in that category. Neither measure establishes full grammatical accuracy.

| Set | Marked words | CLI → trial matches | Supplied positions | CLI → trial recovered | Changed endings | Without final label |
|---|---:|---:|---:|---:|---:|---:|
| Earlier three | 145,557 | 77,223 → 77,308 | 405,399 | 338,494 → 338,646 | 386 | 5 |
| 13 publisher texts | 113,629 | 18,977 → 18,979 | 211,951 | 163,071 → 163,125 | 232 | 98 |
| Six hadith samples | 136,579 | 101,541 → 101,505 | 423,051 | 378,671 → 378,673 | 412 | 0 |

### Earlier three

| Work | Marked words | Word wins / losses | Net words | Position wins / losses | Net positions | Changes without final label |
|---|---:|---:|---:|---:|---:|---:|
| al-hariri | 34,680 | 7 / 0 | +7 | 58 / 7 | +51 | 4 |
| badi-al-zaman-al-hamadhani | 20,373 | 11 / 4 | +7 | 20 / 4 | +16 | 1 |
| malik-ibn-anas | 90,504 | 90 / 19 | +71 | 112 / 27 | +85 | 0 |

### Publisher texts

| Work | Marked words | Word wins / losses | Net words | Position wins / losses | Net positions | Changes without final label |
|---|---:|---:|---:|---:|---:|---:|
| [Rasāʾil Iḫwān al-Ṣafāʾ 95926405](https://www.hindawi.org/books/95926405/) | 10,044 | 2 / 2 | 0 | 15 / 3 | +12 | 2 |
| [Rasāʾil Iḫwān al-Ṣafāʾ 74715296](https://www.hindawi.org/books/74715296/) | 15,863 | 0 / 2 | -2 | 1 / 2 | -1 | 13 |
| [Rasāʾil Iḫwān al-Ṣafāʾ 26362727](https://www.hindawi.org/books/26362727/) | 3,689 | 0 / 0 | 0 | 0 / 0 | 0 | 3 |
| [Rasāʾil Iḫwān al-Ṣafāʾ 82924024](https://www.hindawi.org/books/82924024/) | 14,515 | 0 / 2 | -2 | 2 / 3 | -1 | 14 |
| [Risāla fī maʿrifat al-nafs al-nāṭiqa](https://www.hindawi.org/books/18403864/) | 336 | 0 / 0 | 0 | 1 / 0 | +1 | 0 |
| [Manṭiq al-mašriqiyyīn](https://www.hindawi.org/books/49725914/) | 4,401 | 0 / 0 | 0 | 2 / 0 | +2 | 5 |
| [Risāla fī māhiyyat al-ʿišq](https://www.hindawi.org/books/53714184/) | 285 | 0 / 0 | 0 | 0 / 0 | 0 | 0 |
| [Maʿāriǧ al-quds (attributed)](https://www.hindawi.org/books/51616319/) | 1,974 | 0 / 0 | 0 | 1 / 0 | +1 | 0 |
| [Ḥayy ibn Yaqẓān](https://www.hindawi.org/books/90463596/) | 1,056 | 0 / 1 | -1 | 0 / 1 | -1 | 1 |
| [Ārāʾ ahl al-madīna al-fāḍila](https://www.hindawi.org/books/97152818/) | 2,312 | 0 / 0 | 0 | 0 / 0 | 0 | 3 |
| [مناهج الألباب المصرية في مباهج الآداب العصرية](https://www.hindawi.org/books/47074694/) | 24,448 | 10 / 2 | +8 | 21 / 5 | +16 | 29 |
| [مصارع العشاق](https://www.hindawi.org/books/18482097/) | 32,102 | 0 / 1 | -1 | 28 / 3 | +25 | 26 |
| [Risālat al-ġufrān](https://www.hindawi.org/books/95904020/) | 2,604 | 0 / 0 | 0 | 0 / 0 | 0 | 2 |

### Hadith samples

| Work | Marked words | Word wins / losses | Net words | Position wins / losses | Net positions | Changes without final label |
|---|---:|---:|---:|---:|---:|---:|
| bukhari | 27,995 | 33 / 33 | 0 | 44 / 34 | +10 | 0 |
| muslim-ibn-al-hajjaj | 22,535 | 23 / 38 | -15 | 30 / 38 | -8 | 0 |
| abu-dawud | 21,258 | 21 / 30 | -9 | 31 / 30 | +1 | 0 |
| tirmidhi | 27,428 | 23 / 45 | -22 | 26 / 45 | -19 | 0 |
| nasai | 21,535 | 32 / 28 | +4 | 37 / 28 | +9 | 0 |
| ibn-majah | 15,828 | 22 / 16 | +6 | 25 / 16 | +9 | 0 |

### Original controls

| Work | Marked words | Word wins / losses | Net words | Position wins / losses | Net positions | Changes without final label |
|---|---:|---:|---:|---:|---:|---:|
| nahj-al-balagha.csv | 65,836 | 46 / 18 | +28 | 92 / 21 | +71 | 15 |
| sifat-al-shia.csv | 7,361 | 4 / 0 | +4 | 9 / 0 | +9 | 0 |
| test.csv | 1,693 | 1 / 0 | +1 | 2 / 0 | +2 | 1 |
| نوادر الخلفاء | 5,125 | 2 / 2 | 0 | 2 / 2 | 0 | 0 |
| فاكهة الندماء في مراسلات الأدباء | 16,474 | 3 / 2 | +1 | 15 / 4 | +11 | 1 |
| Ṭawq al-ḥamāma | 13,795 | 4 / 1 | +3 | 5 / 3 | +2 | 13 |
| مختصر في علم النفس الإنسانية | 3,424 | 0 / 0 | 0 | 1 / 0 | +1 | 7 |
| رسائل البلغاء | 22,996 | 8 / 0 | +8 | 24 / 4 | +20 | 19 |
| Risālat al-malāʾika | 734 | 0 / 0 | 0 | 1 / 0 | +1 | 1 |

## Reproduce

Follow the [local setup](README.md) with new output paths.

```sh
node test_context_model.mjs
node run_model.mjs fit ./cache ./extended.json ./endings.bin --extended
node test_real_export.mjs ./endings.bin
node summary.mjs ./extended.json
```

The report stores the trial under `paired`. The binary remains the retained-ending model. Keep these works for regression checks. Tune on separate development authors and reserve new sources for a final comparison.
