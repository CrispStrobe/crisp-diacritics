# Connecting vowels in the Arabic reader

With punctuation preserved, the article trial gained 125 whole-word matches in 136,576 marked words (+0.092 percentage points) across the original six hadith samples. It improved every collection in that set. On the 337 reserve passages, it gained 11 matches in 15,510 marked words. The al-Tirmidhī reserve lost one. All samples were used in earlier diagnostics and cannot establish generalization to new editions.

| Reader sample | Retained → article word matches | Retained → article recovered positions | Endings changed |
|---|---:|---:|---:|
| Original | 101,343 → 101,468 | 378,333 → 378,497 | 274 |
| Reserve | 11,381 → 11,392 | 43,194 → 43,206 | 36 |

## Why boundaries matter

The [earlier comparison](calibration.md) joined words with spaces. It obscured how sensitive the unprotected predictor was to input segmentation. Without the new protection, selective prediction lost 36 whole words on normalized input and 267 with reader boundaries. The narrow rule keeps the retained model's reading when the extra predictor proposes plain kasra → sukūn before a word beginning with ال.

Real-font checks cover عَنِ النَّبِيِّ and عَنْ، النَّبِيِّ. Attached conjunctions in والنبي and فالنبي do not trigger this prefix test. A separate check verifies that the opt-in model actually changes the ending of سعيد in بن سعيد بن. These are regression fixtures, not a grammar for all connecting vowels.

## Reproduce

Use the [opt-in commands](README.md#article-trial) first. Run the following in the same directory with a fresh report path.

```sh
node hadith_reader.mjs ./cache article.bin hadith-report.json
node hadith_summary.mjs hadith-report.json
```

Pass a prior extended report as the second argument to the summary to check the normalized selective scores. All twelve matched the earlier report exactly. Two local fits produced the same 1,001,432-byte bundle with SHA-256 `9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90`.

The [six pinned sources](extended-inputs.json) are evaluation-only. We reuse the original sampling, development exclusions and reserve order. Human vocalization provenance is uncertain. Both views remove supplied pointing for reconstruction and fold alif waṣla to alif. The reader view retains separators and uses the CLI's word grouping. Mixed or unsupported tokens can be skipped, accounting for three fewer marked words in the original and one fewer in the reserve. In ordinary export, words already bearing marks remain untouched.

## Results

Each pair in Selective and Narrow gives net whole-word matches / net recovered supplied positions relative to the retained CLI under the same segmentation. Whole words ignore dagger alif. Recovery requires every supplied mark at that letter. Unlabeled edits count changed endings without a supplied final label.

### original · reader

| Collection | Marked words | Positions | Selective | Narrow | Narrow wins / losses | Unlabeled edits |
|---|---:|---:|---:|---:|---:|---:|
| bukhari | 27995 | 87738 | -39 / -28 | +26 / +37 | 31 / 5 | 0 |
| muslim-ibn-al-hajjaj | 22534 | 70549 | -55 / -48 | +11 / +18 | 21 / 10 | 0 |
| abu-dawud | 21257 | 66008 | -51 / -42 | +21 / +30 | 27 / 6 | 0 |
| tirmidhi | 27428 | 83512 | -68 / -64 | +23 / +27 | 27 / 4 | 0 |
| nasai | 21534 | 66720 | -35 / -30 | +20 / +25 | 32 / 12 | 0 |
| ibn-majah | 15828 | 48521 | -19 / -16 | +24 / +27 | 29 / 5 | 0 |
| Total | 136576 | 423048 | -267 / -228 | +125 / +164 | 167 / 42 | 0 |

### original · normalized

| Collection | Marked words | Positions | Selective | Narrow | Narrow wins / losses | Unlabeled edits |
|---|---:|---:|---:|---:|---:|---:|
| bukhari | 27995 | 87738 | 0 / +10 | +25 / +35 | 33 / 8 | 0 |
| muslim-ibn-al-hajjaj | 22535 | 70550 | -15 / -8 | +13 / +20 | 23 / 10 | 0 |
| abu-dawud | 21258 | 66009 | -9 / +1 | +15 / +25 | 21 / 6 | 0 |
| tirmidhi | 27428 | 83512 | -22 / -19 | +18 / +21 | 23 / 5 | 0 |
| nasai | 21535 | 66721 | +4 / +9 | +20 / +25 | 32 / 12 | 0 |
| ibn-majah | 15828 | 48521 | +6 / +9 | +17 / +20 | 22 / 5 | 0 |
| Total | 136579 | 423051 | -36 / +2 | +108 / +146 | 154 / 46 | 0 |

### reserve · reader

| Collection | Marked words | Positions | Selective | Narrow | Narrow wins / losses | Unlabeled edits |
|---|---:|---:|---:|---:|---:|---:|
| bukhari | 3698 | 11533 | -4 / -6 | +5 / +3 | 6 / 1 | 0 |
| muslim-ibn-al-hajjaj | 2088 | 6697 | -1 / 0 | +3 / +4 | 4 / 1 | 0 |
| abu-dawud | 5366 | 16844 | -6 / -4 | +4 / +6 | 5 / 1 | 0 |
| tirmidhi | 970 | 2960 | -4 / -4 | -1 / -1 | 0 / 1 | 0 |
| nasai | 2118 | 6519 | -2 / -2 | 0 / 0 | 2 / 2 | 0 |
| ibn-majah | 1270 | 3882 | -1 / -1 | 0 / 0 | 0 / 0 | 0 |
| Total | 15510 | 48435 | -18 / -17 | +11 / +12 | 17 / 6 | 0 |

### reserve · normalized

| Collection | Marked words | Positions | Selective | Narrow | Narrow wins / losses | Unlabeled edits |
|---|---:|---:|---:|---:|---:|---:|
| bukhari | 3698 | 11533 | +1 / 0 | +5 / +4 | 6 / 1 | 0 |
| muslim-ibn-al-hajjaj | 2088 | 6697 | +3 / +4 | +3 / +4 | 4 / 1 | 0 |
| abu-dawud | 5366 | 16844 | -3 / 0 | +2 / +5 | 4 / 2 | 0 |
| tirmidhi | 970 | 2960 | -1 / -1 | 0 / 0 | 0 / 0 | 0 |
| nasai | 2118 | 6519 | -2 / -2 | -1 / -1 | 1 / 2 | 0 |
| ibn-majah | 1271 | 3883 | -1 / -1 | 0 / 0 | 0 / 0 | 0 |
| Total | 15511 | 48436 | -3 / 0 | +9 / +12 | 15 / 6 | 0 |
