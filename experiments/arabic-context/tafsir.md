# Arabic commentary and quotations

Across the sampled classical commentaries the frozen article trial matched **12,944 of 29,846 marked words**, up 79 from upstream Tashkeel Kitab and 12 from the retained CLI. It recovered 60,455 of 69,356 supplied positions, up 605 from Kitab. Quotation boundaries change the conclusion.

- Outside explicit quotations the trial gained 121 matches over Kitab. Al-Baġawī accounted for 105. Only 511 of 11,413 tokens in Ibn Kaṯīr had any supplied marks here.
- Inside explicit quotations the trial lost 42 matches against Kitab, including 25 in Ibn Kaṯīr. Kitab led in all three classical witnesses.
- Over the full sample Ibn Kaṯīr lost 25, al-Ṭabarī gained two and al-Baġawī gained 102 against Kitab. Keep the trial opt-in.

## How to read the tables

The arrows show **upstream Kitab → retained Prose CLI → article trial**. Trial wins and losses compare the last two on the same words. Whole words ignore dagger alif. Position recovery counts letters where all supplied marks are present. A blank edit changes a prediction where the edition has no final label. Missing marks make whole-word matches particularly hard to interpret in sparse editions.

These are [Tafsir Center e-texts](https://huggingface.co/datasets/tafsircenter/tafsir-mcp-data) from the [pinned CrispFolio mirror](tafsir-inputs.json). Three medieval commentaries are separated from later and supporting material. The [earlier unpointed OpenITI files](prose-reader.md) are different witnesses. We cannot confirm who supplied the vowel marks or rule out upstream training exposure. No evaluation text enters the fit.

For each input we selected 128 evenly spaced entries before filtering. The [prose protocol](prose-reader.md) screens training, control and earlier retained passages and checks preservation on the original samples. Reader boundaries retain punctuation. Explicit quotations use the existing paired delimiters, including braces. They may include non-scriptural material and miss unmarked quotations. Do not equate this split with verified Qurʾān identification.

## Reproduce

Use the [article trial setup](README.md#article-trial) and a fresh report path. The tested bundle SHA-256 was `9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90`. The sampler verifies the one-record-per-line layout of these pinned files. All 896 selections matched a separate full-file Python CSV parse. The summary checks that quoted and outside counts sum to the full sample.

```sh
node --max-old-space-size=1024 prose_reader.mjs ./cache article.bin tafsir-report.json --tafsir
node tafsir_summary.mjs tafsir-report.json
```

## Outside explicit quotations

| Witness | Marked / tokens | Word matches | Trial wins / losses | Positions | Recovered | Blank edits |
|---|---:|---:|---:|---:|---:|---:|
| al-tabari/jami-al-bayan | 14748 / 35456 | 533 → 548 → 549 | 1 / 0 | 20559 | 14178 → 14634 → 14635 | 1 |
| ibn-kathir/tafsir-quran | 511 / 11413 | 189 → 189 → 189 | 0 / 0 | 994 | 922 → 923 → 924 | 0 |
| al-baghawi/maalim | 4628 / 5240 | 3236 → 3332 → 3341 | 10 / 1 | 15341 | 13518 → 13665 → 13675 | 0 |
| **classical** | 19887 / 52109 | 3958 → 4069 → 4079 | 11 / 1 | 36894 | 28618 → 29222 → 29234 | 1 |
| al-sadi/taysir | 804 / 3244 | 44 → 46 → 46 | 0 / 0 | 1115 | 625 → 646 → 647 | 1 |
| king-fahd-complex/muyassar | 334 / 4536 | 6 → 6 → 6 | 0 / 0 | 450 | 287 → 287 → 287 | 0 |
| tafsir-center/mukhtasar | 185 / 3095 | 5 → 5 → 5 | 0 / 0 | 293 | 209 → 211 → 211 | 0 |
| tafsir-center/occasions | 5490 / 13749 | 3530 → 3594 → 3597 | 4 / 1 | 16427 | 14395 → 14489 → 14492 | 0 |
| **other** | 6813 / 24624 | 3585 → 3651 → 3654 | 4 / 1 | 18285 | 15516 → 15633 → 15637 | 1 |

## Inside explicit quotations

| Witness | Marked / tokens | Word matches | Trial wins / losses | Positions | Recovered | Blank edits |
|---|---:|---:|---:|---:|---:|---:|
| al-tabari/jami-al-bayan | 5227 / 6128 | 4520 → 4504 → 4506 | 3 / 1 | 17048 | 16276 → 16271 → 16275 | 0 |
| ibn-kathir/tafsir-quran | 2849 / 3283 | 2684 → 2658 → 2659 | 1 / 0 | 9170 | 8977 → 8967 → 8968 | 0 |
| al-baghawi/maalim | 1883 / 2193 | 1703 → 1701 → 1700 | 0 / 1 | 6244 | 5979 → 5979 → 5978 | 0 |
| **classical** | 9959 / 11604 | 8907 → 8863 → 8865 | 4 / 2 | 32462 | 31232 → 31217 → 31221 | 0 |
| al-sadi/taysir | 600 / 903 | 384 → 378 → 378 | 0 / 0 | 1640 | 1559 → 1556 → 1556 | 0 |
| king-fahd-complex/muyassar | 0 / 13 | 0 → 0 → 0 | 0 / 0 | 0 | 0 → 0 → 0 | 0 |
| tafsir-center/mukhtasar | 0 / 0 | 0 → 0 → 0 | 0 / 0 | 0 | 0 → 0 → 0 | 0 |
| tafsir-center/occasions | 3681 / 4202 | 3435 → 3415 → 3413 | 0 / 2 | 12036 | 11740 → 11725 → 11723 | 0 |
| **other** | 4281 / 5118 | 3819 → 3793 → 3791 | 0 / 2 | 13676 | 13299 → 13281 → 13279 | 0 |

## Full sample

| Witness | Marked / tokens | Word matches | Trial wins / losses | Positions | Recovered | Blank edits |
|---|---:|---:|---:|---:|---:|---:|
| al-tabari/jami-al-bayan | 19975 / 41584 | 5053 → 5052 → 5055 | 4 / 1 | 37607 | 30454 → 30905 → 30910 | 1 |
| ibn-kathir/tafsir-quran | 3360 / 14696 | 2873 → 2847 → 2848 | 1 / 0 | 10164 | 9899 → 9890 → 9892 | 0 |
| al-baghawi/maalim | 6511 / 7433 | 4939 → 5033 → 5041 | 10 / 2 | 21585 | 19497 → 19644 → 19653 | 0 |
| **classical** | 29846 / 63713 | 12865 → 12932 → 12944 | 15 / 3 | 69356 | 59850 → 60439 → 60455 | 1 |
| al-sadi/taysir | 1404 / 4147 | 428 → 424 → 424 | 0 / 0 | 2755 | 2184 → 2202 → 2203 | 1 |
| king-fahd-complex/muyassar | 334 / 4549 | 6 → 6 → 6 | 0 / 0 | 450 | 287 → 287 → 287 | 0 |
| tafsir-center/mukhtasar | 185 / 3095 | 5 → 5 → 5 | 0 / 0 | 293 | 209 → 211 → 211 | 0 |
| tafsir-center/occasions | 9171 / 17951 | 6965 → 7009 → 7010 | 4 / 3 | 28463 | 26135 → 26214 → 26215 | 0 |
| **other** | 11094 / 29742 | 7404 → 7444 → 7445 | 4 / 3 | 31961 | 28815 → 28914 → 28916 | 1 |
