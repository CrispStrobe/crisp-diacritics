# Final kasra in connected prose

The retained CLI predicted plain kasra more often than the reference supplied it in **all eleven inputs**. This pattern extends beyond the [speech check](speech.md). The size of the difference depends on the source.

| Sample | Connected labeled endings | Supplied kasra | Predicted kasra | Correct kasra | Net excess |
|---|---:|---:|---:|---:|---:|
| Al-Ṭūsī, five volumes | 5,144 | 1,255 | 1,538 | 1,127 | 283 |
| Six Hadith API collections | 9,502 | 2,103 | 3,060 | 1,839 | 957 |

Of 4,598 kasra predictions, 2,966 agreed. The reference had ḍamma in 1,113 cases and fatḥa in 355. The model also missed 392 supplied kasras. Net excess is therefore smaller than the number of incorrect kasra predictions.

## Decision

Keep all three alternatives experimental. Each can replace a plain final kasra with plain ḍamma or fatḥa only when another word follows in the same reader group. No trial changes mark counts, shadda or high-margin retained corrections. No candidate changed an unlabeled ending on these samples.

- **Context** requires an exact word and neighbor match learned from at least eight distinct training rows, with at least 90% agreement. It changed only three words, all improvements.
- **Word** additionally allows the word alone to provide evidence. Conflicting qualifying rules veto the edit. The broader rule gained four matches and lost twelve.
- **Joint** is an exploratory follow-up after the initial trials. It requires the retained and observed-ending predictors to favor the same replacement by more than ten points each, below the usual retained cutoff of twenty. It gained 26 and lost six matches in Hadith API. It gained one and lost fourteen in al-Ṭūsī. The two predictors share training sources and can make the same mistakes.

## Reproduce

Use the [article bundle](README.md#article-trial) with SHA-256 `9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90`. The trials compare against its retained predictor. Neither the speech transcripts nor the evaluation texts enter training. The count rules use the original two [CC BY training inputs](model-inputs.json).

```sh
node --max-old-space-size=950 kasra_eval.mjs ./cache article.bin kasra-report.json
node kasra_summary.mjs kasra-report.json
```

Exclude the earlier [al-Ṭūsī sample](connecting-inputs.json) and the original, reserve and [quotation-bearing hadith selections](dialogue.md) within each source. Take up to 512 evenly spaced remaining rows per input. Screen against training, controls, earlier original and reserve samples and earlier retained inputs using whole rows and eight-word passages. The additional dialogue rows are excluded by exact record only. Repeated formulas, shorter overlaps, upstream exposure and edition-specific conventions remain possible. The heavy exclusions limit generalization. These are additional passages from familiar sources.

Connected means the next supported word follows across horizontal whitespace. Actual pauses are unknown. The scoring uses the [reader reconstruction protocol](prose-reader.md) with no fatḥatan placement adjustment. Only explicitly marked endings count toward the kasra distribution. Whole-word wins and losses (W / L) use the same marked words for both predictors. Δ counts net additional correct labeled endings. The ḍamma / fatḥa column counts plain kasra predictions against those two readings.
| Sample | Rows | Labeled endings | Supplied kasra | Predicted kasra | For ḍamma / fatḥa | Context W / L | Word W / L | Joint W / L | Context Δ | Word Δ | Joint Δ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **thaqalayn** | 147 | 5144 | 1255 | 1538 | 222 / 120 | 1 / 0 | 2 / 7 | 1 / 14 | 1 | -5 | -3 |
| **hadith** | 382 | 9502 | 2103 | 3060 | 891 / 235 | 2 / 0 | 2 / 5 | 26 / 6 | 2 | -3 | 30 |
| tahdhib-al-ahkam | 27 | 853 | 212 | 246 | 37 / 10 | 0 / 0 | 0 / 1 | 0 / 5 | 0 | -1 | -5 |
| tahdhib-al-ahkam-vol-2 | 33 | 972 | 263 | 320 | 45 / 24 | 0 / 0 | 1 / 1 | 0 / 2 | 0 | 0 | -2 |
| tahdhib-al-ahkam-vol-3 | 18 | 837 | 184 | 236 | 27 / 27 | 0 / 0 | 0 / 1 | 0 / 0 | 0 | -1 | 3 |
| tahdhib-al-ahkam-vol-4 | 28 | 1249 | 306 | 370 | 60 / 30 | 0 / 0 | 0 / 1 | 0 / 3 | 0 | -1 | -1 |
| tahdhib-al-ahkam-vol-5 | 41 | 1233 | 290 | 366 | 53 / 29 | 1 / 0 | 1 / 3 | 1 / 4 | 1 | -2 | 2 |
| bukhari | 100 | 2350 | 435 | 657 | 183 / 66 | 1 / 0 | 1 / 2 | 6 / 0 | 1 | -1 | 9 |
| muslim-ibn-al-hajjaj | 82 | 1413 | 340 | 488 | 164 / 31 | 1 / 0 | 1 / 0 | 2 / 1 | 1 | 1 | 2 |
| abu-dawud | 92 | 2358 | 516 | 763 | 217 / 72 | 0 / 0 | 0 / 1 | 10 / 3 | 0 | -1 | 8 |
| tirmidhi | 34 | 1437 | 342 | 494 | 147 / 23 | 0 / 0 | 0 / 1 | 4 / 1 | 0 | -1 | 6 |
| nasai | 41 | 989 | 206 | 295 | 81 / 24 | 0 / 0 | 0 / 1 | 1 / 1 | 0 | -1 | 1 |
| ibn-majah | 33 | 955 | 264 | 363 | 99 / 19 | 0 / 0 | 0 / 0 | 3 / 0 | 0 | 0 | 4 |
