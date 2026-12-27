# Dialogue and reported speech

**Use the article model for reported speech.** In 605 retained hadith passages, switching every paired quotation to Kitab cost 69 whole-word matches against the article model. Of these, 68 were in ordinary quotation marks. Bracket-only routing recovered 68 of the 69 but still lost one. On the [earlier classical commentary sample](quotation.md) bracket-only routing gained 80 against the article model.

The six Hindawi volumes of *Alf layla wa-layla* contributed only 444 marked words inside ordinary quotation marks. Switching those words to Kitab gained one match and lost two. The source is sparsely pointed. Most tokens cannot establish complete word readings, so prefer the supplied-position counts. The article model recovered 357 of 588 positions there, compared with Kitab's 352.

## Design

- **K** uses upstream Kitab. **A** uses the article model.
- **V** uses Kitab in braces or ornate brackets and A elsewhere. Select it with `restore-bracketed`.
- **Q** also uses Kitab inside paired double quotes and guillemets. Select it with `restore-quoted`.
- The first four scores are marked words matching after dagger-alif normalization. The last four are letter positions recovering all supplied marks. Wins and losses compare Q with A.
- *Speech* and *verse* refer only to delimiters. Some quoted material is neither direct speech nor scripture. Ambiguous lines retain A throughout. The evaluation also searched for complete pairs before a malformed span. No marked words qualified for that comparison. Keep the existing fallback.

Use all lines with guillemets or double quotes from the [six Hindawi e-texts](dialogue-inputs.json). For the [six hadith collections](extended-inputs.json), first remove the previous 512 original and 512 reserve selections per collection, including discarded rows. Then take every remaining quote-bearing row. The filter excludes whole-row and eight-word overlap with training, controls, the earlier hadith selections and earlier retained inputs. It also removes within-input duplicate rows. This favors unusual formulations. The Nights inputs are additional reader checks, with possible exposure in earlier publisher tests. Neither group establishes independent accuracy on modern dialogue.

## Reproduce

Use the [article bundle](README.md#article-trial) and a fresh report path. All texts are evaluation-only. The cache uses the pinned CrispFolio copies and verifies their hashes.

```sh
node --max-old-space-size=1600 quotation_eval.mjs ./cache article.bin dialogue-report.json --dialogue
node quotation_summary.mjs dialogue-report.json
node test_real_export.mjs article.bin --bracketed
```

## By group and delimiter

| Input | Rows | Words | K | A | V | Q | Q wins / losses vs A | Positions | K | A | V | Q |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nights | 139 | 2608 | 87 | 90 | 90 | 89 | 1 / 2 | 3593 | 2366 | 2382 | 2382 | 2377 |
| nights · outside | — | 2164 | 83 | 85 | 85 | 85 | 0 / 0 | 3005 | 2014 | 2025 | 2025 | 2025 |
| nights · speech | — | 444 | 4 | 5 | 5 | 4 | 1 / 2 | 588 | 352 | 357 | 357 | 352 |
| hadith | 605 | 35450 | 25109 | 25616 | 25615 | 25547 | 46 / 115 | 110580 | 97146 | 97891 | 97890 | 97764 |
| hadith · outside | — | 27990 | 20537 | 20974 | 20974 | 20974 | 0 / 0 | 86999 | 77517 | 78133 | 78133 | 78133 |
| hadith · speech | — | 7338 | 4475 | 4543 | 4543 | 4475 | 46 / 114 | 23181 | 19254 | 19380 | 19380 | 19254 |
| hadith · verse | — | 101 | 83 | 84 | 83 | 83 | 0 / 1 | 330 | 317 | 318 | 317 | 317 |
| hadith · ambiguous | — | 21 | 14 | 15 | 15 | 15 | 0 / 0 | 70 | 58 | 60 | 60 | 60 |

## By source

| Input | Rows | Words | K | A | V | Q | Q wins / losses vs A | Positions | K | A | V | Q |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nights-1 | 14 | 274 | 19 | 19 | 19 | 19 | 0 / 0 | 396 | 255 | 258 | 258 | 257 |
| nights-2 | 72 | 1112 | 13 | 14 | 14 | 14 | 0 / 0 | 1421 | 921 | 926 | 926 | 924 |
| nights-3 | 17 | 359 | 45 | 45 | 45 | 45 | 0 / 0 | 600 | 448 | 449 | 449 | 448 |
| nights-4 | 16 | 285 | 4 | 5 | 5 | 4 | 0 / 1 | 372 | 234 | 235 | 235 | 234 |
| nights-5 | 5 | 34 | 2 | 2 | 2 | 2 | 0 / 0 | 54 | 37 | 36 | 36 | 36 |
| nights-6 | 15 | 544 | 4 | 5 | 5 | 5 | 1 / 1 | 750 | 471 | 478 | 478 | 478 |
| bukhari | 181 | 10377 | 7256 | 7378 | 7378 | 7367 | 19 / 30 | 32588 | 28495 | 28703 | 28703 | 28671 |
| muslim-ibn-al-hajjaj | 130 | 6828 | 4851 | 4937 | 4937 | 4925 | 9 / 21 | 21607 | 19127 | 19239 | 19239 | 19225 |
| abu-dawud | 166 | 10567 | 7519 | 7695 | 7695 | 7670 | 7 / 32 | 32604 | 28597 | 28840 | 28840 | 28799 |
| tirmidhi | 15 | 1088 | 775 | 790 | 790 | 789 | 3 / 4 | 3321 | 2918 | 2942 | 2942 | 2938 |
| nasai | 65 | 4098 | 2947 | 3027 | 3026 | 3015 | 4 / 16 | 12682 | 11173 | 11287 | 11286 | 11264 |
| ibn-majah | 48 | 2492 | 1761 | 1789 | 1789 | 1781 | 4 / 12 | 7778 | 6836 | 6880 | 6880 | 6867 |
