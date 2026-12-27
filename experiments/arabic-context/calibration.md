# Arabic final vowels and repeated formulas

The [selective predictor](selective.md) frequently replaced kasra with sukūn. In Muslim, 32 such substitutions cost 26 net whole-word matches. In al-Tirmidhī, 44 cost 36. Repeated contexts include عمر عن النبي (six losses in Muslim) and مسعود عن النبي (five in al-Tirmidhī). In both, the middle word is عن. The edition can mark a connecting vowel where an isolated reading would end with sukūn.

## Paired differences from the retained CLI

Each cell gives net normalized whole-word matches / net recovered supplied positions. Positive numbers favor the experiment. Counts apply to marked words only.

| Sample | Marked words | Selective | Seven-work rule | Protect kasra, exploratory |
|---|---:|---:|---:|---:|
| Maqāmāt and Mālik | 145,557 | +85 / +152 | +3 / +4 | +79 / +145 |
| Publisher controls | 113,629 | +2 / +54 | 0 / +1 | +2 / +52 |
| Six hadith samples | 136,579 | −36 / +2 | 0 / +3 | +83 / +121 |
| Additional passages from the same collections | 15,511 | −3 / 0 | 0 / 0 | +9 / +12 |

**Seven-work rule.** Before scoring these sets, allow a word and vowel substitution only if at least two development works gained supplied positions and no example lost a position or whole word. Count repeated support once per work. Seven original controls qualified for development after excluding the al-Māwardī test split and the second al-Maʿarrī work. Eight substitutions qualified. The rule changed just three words in the original hadith sample and none in the additional passages. Its apparent safety comes at a large cost in coverage.

**Protect kasra.** After inspecting the errors we excluded only plain kasra → sukūn changes proposed by the selective predictor. We computed the counterfactual from per-pair totals. Each change affects one ending, and neither reading matches an unlabeled final position. A synthetic test compares this calculation with direct prediction. All sets were available during diagnosis. Treat these numbers as exploratory, including the reserve.

| Collection | Original protected words / positions | Reserve rows | Reserve protected words / positions |
|---|---:|---:|---:|
| al-Bukhārī | +20 / +30 | 79 | +5 / +4 |
| Muslim | +11 / +18 | 58 | +3 / +4 |
| Abū Dāwūd | +8 / +18 | 111 | +2 / +5 |
| al-Tirmidhī | +14 / +17 | 19 | 0 / 0 |
| al-Nasāʾī | +13 / +18 | 41 | −1 / −1 |
| Ibn Mājah | +17 / +20 | 29 | 0 / 0 |

## Reproduce

Run the [extended comparison](selective.md#reproduce) with the same pinned editions. The summary prints ENDING, VOWELS, FORMULAS and PROTECTED records. Repeated formulas are unpointed three-word windows centered on changed, labeled endings. The report retains aggregate counts, without complete passages.

For each collection, sample another 512 evenly spaced rows after removing the initial selection. Screen against training, seven development works, all six initial hadith selections and earlier accepted reserve rows from other collections in manifest order. Exclude duplicate rows within each sample and shared eight-word passages against the blocked set. Filtering retained 337 marked rows of 3,072 candidates. This changes the mix of formulas and limits generalization. These are additional passages from familiar sources, with uncertain vocalization provenance.

Keep the CLI and fonts unchanged. Freeze the kasra rule before a new publisher comparison. Check whether a narrower rule for connecting vowels retains useful corrections elsewhere.
