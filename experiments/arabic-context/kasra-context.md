# Does repetition explain excess kasra?

Repetition does not explain the reversal. Even among triples seen only once within an input, the joint rule gains 15 whole words across Hadith API and loses eight across the five al-Ṭūsī volumes (Thaqalayn).

**Name markers account for most of the difference.** The joint rule gains 14 words there in Hadith API and loses eleven in al-Ṭūsī. After equal weighting the changes are +11.5 and −8. Excluding this category retrospectively would still leave a two-word loss in al-Ṭūsī. Keep the existing defaults.

A likely next distinction is whether the name follows a reporting verb or a preposition farther back in the chain. Test this with a bounded lookback that respects reader boundaries. The samples already guided this hypothesis, so any improvement needs confirmation on fresh text.

## Method

Reuse the [connected prose samples and frozen models](kasra.md). After running the evaluation, generate the table with `node kasra_context_summary.mjs kasra-report.json`. The summary checks each input against the original paired results.

Each distinct unvocalized triple (previous word, target, next word) gets one vote per volume or collection. A boundary occupies the first slot at group start. With *n* labeled occurrences of a triple, each contributes 1/*n* to weighted counts. This preserves conflicting readings. The same triple in two volumes gets two votes. Repetition is a proxy for formulaic language. It can include ordinary phrases and miss longer formulas with variations.

The first matching cue wins. These are spelling cues and can be ambiguous, especially من.

1. The preceding word is من، عن، في، على، إلى or حتى, optionally prefixed by و or ف.
2. Any of the three words is بن، ابن، بنت، أبو، أبي or أبا.
3. The preceding or target word is قال، قالت، حدثنا، حدثني، أخبرنا، أخبرني or سمعت, optionally prefixed by و or ف.
4. All other triples.

The four cues partition each source group. Single and repeated triples give a separate breakdown of the same observations. Precision (P) measures how often a predicted plain kasra agrees with the edition. Recall (R) measures how often the model finds a supplied plain kasra. Both describe the retained predictor. The last three columns measure the change under the experimental joint rule in exact final marks and whole words normalized for dagger alif. Weighted changes are in units of distinct triples.

| Source / subset | Tokens | Triples | False positives | P / R % | Weighted P / R % | Δ ends | Δ words | Weighted Δ words |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| thaqalayn / all | 5144 | 4661 | 411 | 73.3 / 89.8 | 72.2 / 88.3 | -3 | -13 | -10.00 |
| thaqalayn / after preposition | 504 | 442 | 32 | 89.5 / 96.5 | 88.3 / 95.9 | 0 | -1 | -1.00 |
| thaqalayn / name marker | 759 | 593 | 90 | 76.8 / 92.3 | 79.9 / 91.1 | -11 | -11 | -8.00 |
| thaqalayn / reporting verb | 106 | 103 | 1 | 75.0 / 100.0 | 75.0 / 100.0 | 0 | 0 | 0.00 |
| thaqalayn / other | 3775 | 3523 | 288 | 65.7 / 85.6 | 63.6 / 83.8 | 8 | -1 | -1.00 |
| thaqalayn / single | 4386 | 4386 | 337 | 71.4 / 87.4 | 71.4 / 87.4 | 2 | -8 | -8.00 |
| thaqalayn / repeated | 758 | 275 | 74 | 79.3 / 97.6 | 79.5 / 96.9 | -5 | -5 | -2.00 |
| hadith / all | 9502 | 8015 | 1221 | 60.1 / 87.4 | 56.9 / 85.3 | 30 | 20 | 17.50 |
| hadith / after preposition | 769 | 650 | 39 | 92.4 / 93.2 | 91.1 / 92.2 | 0 | 0 | 0.00 |
| hadith / name marker | 2642 | 1912 | 697 | 49.3 / 89.7 | 44.1 / 85.6 | 14 | 14 | 11.50 |
| hadith / reporting verb | 1066 | 850 | 35 | 14.6 / 54.5 | 15.4 / 54.5 | 4 | 1 | 1.00 |
| hadith / other | 5025 | 4603 | 450 | 60.2 / 82.3 | 57.0 / 81.5 | 12 | 5 | 5.00 |
| hadith / single | 7322 | 7322 | 948 | 56.6 / 84.5 | 56.6 / 84.5 | 25 | 15 | 15.00 |
| hadith / repeated | 2180 | 693 | 273 | 68.8 / 94.2 | 59.2 / 91.5 | 5 | 5 | 2.50 |
| tahdhib-al-ahkam | 853 | 771 | 56 | 77.2 / 89.6 | 77.3 / 88.0 | -5 | -5 | -3.00 |
| tahdhib-al-ahkam-vol-2 | 972 | 840 | 78 | 75.6 / 92.0 | 73.4 / 90.6 | -2 | -2 | -2.00 |
| tahdhib-al-ahkam-vol-3 | 837 | 777 | 73 | 69.1 / 88.6 | 68.4 / 87.9 | 3 | 0 | 0.00 |
| tahdhib-al-ahkam-vol-4 | 1249 | 1183 | 104 | 71.9 / 86.9 | 71.0 / 85.6 | -1 | -3 | -3.00 |
| tahdhib-al-ahkam-vol-5 | 1233 | 1090 | 100 | 72.7 / 91.7 | 71.8 / 90.3 | 2 | -3 | -2.00 |
| bukhari | 2350 | 1978 | 273 | 58.4 / 88.3 | 55.2 / 86.9 | 9 | 6 | 5.00 |
| muslim-ibn-al-hajjaj | 1413 | 1140 | 199 | 59.2 / 85.0 | 58.7 / 81.3 | 2 | 1 | 1.00 |
| abu-dawud | 2358 | 2013 | 311 | 59.2 / 87.6 | 55.8 / 86.2 | 8 | 7 | 6.00 |
| tirmidhi | 1437 | 1232 | 195 | 60.5 / 87.4 | 55.7 / 84.9 | 6 | 3 | 3.00 |
| nasai | 989 | 839 | 118 | 60.0 / 85.9 | 56.8 / 83.0 | 1 | 0 | 0.00 |
| ibn-majah | 955 | 813 | 125 | 65.6 / 90.2 | 62.1 / 88.2 | 4 | 3 | 2.50 |
