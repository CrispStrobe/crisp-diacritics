# Keeping upstream readings inside quotations

On **357 new rows from three classical commentaries**, the hybrid matched 15,521 of 21,349 marked words (72.70%). The article trial matched 15,439 and upstream Kitab matched 15,343. Switching to Kitab inside explicit quotations gained 94 matches and lost 12 against the article trial. It recovered 63 more supplied positions.

Of the 82 net word gains, 80 came from braces and ornate brackets. Ordinary quotation marks added two matches across just 292 marked words in the classical sample. The hybrid still trailed upstream Kitab by three words in Ibn Kaṯīr. The four supporting sources together gained 20 over the article trial and tied Kitab. Only four rows survived for the occasions collection.

## Reading the results

The first four scores count matching marked words after ignoring dagger alif. The second four count letter positions with all supplied marks recovered. Wins and losses are paired whole-word changes.

- **K** uses upstream Tashkeel Kitab throughout.
- **A** uses the frozen article trial throughout.
- **V** uses Kitab in braces or ornate brackets and A elsewhere.
- **Q** also uses Kitab in guillemets, paired curly double quotes and straight double quotes. This is the opt-in CLI mode.

The labels *verse* and *speech* describe delimiters. They do not authenticate scripture or identify the speaker. Outer pairs determine nested spans. Unmatched or crossed pairs make the entire line ambiguous, so Q and V use A there. Existing pointing is preserved in export. The benchmark reconstructs stripped input with reader boundaries and normalized alif waṣla. Empty labels do not establish that a vowel is wrong.

## Reproduction

Use the [article bundle](README.md#article-trial) with SHA-256 `9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90` and a fresh report path.

```sh
node --max-old-space-size=1200 quotation_eval.mjs ./cache article.bin quotation-report.json
node quotation_summary.mjs quotation-report.json
node test_real_export.mjs article.bin --quoted
```

The [seven pinned editions](tafsir-inputs.json) are the same as in the [earlier study](tafsir.md). Remove its 128 sampled records per input before selecting up to 256 evenly spaced remaining records. Screen against training, original controls, all 896 earlier selections and earlier retained inputs in manifest order. Exclude duplicate rows and shared eight-word passages. This favors less repetitive passages. These are fresh passages from familiar editions with unverified pointing provenance. Shorter overlaps and upstream exposure remain possible.

## By group and delimiter

| Input | Rows | Words | K | A | V | Q | Q wins / losses vs A | Positions | K | A | V | Q |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| classical | 357 | 21349 | 15343 | 15439 | 15519 | 15521 | 94 / 12 | 66029 | 59892 | 60184 | 60245 | 60247 |
| classical · outside | — | 13755 | 8222 | 8398 | 8398 | 8398 | 0 / 0 | 41115 | 35638 | 35990 | 35990 | 35990 |
| classical · verse | — | 7109 | 6754 | 6674 | 6754 | 6754 | 92 / 12 | 23313 | 22811 | 22750 | 22811 | 22811 |
| classical · speech | — | 292 | 214 | 212 | 212 | 214 | 2 / 0 | 1000 | 886 | 884 | 884 | 886 |
| classical · ambiguous | — | 193 | 153 | 155 | 155 | 155 | 0 / 0 | 601 | 557 | 560 | 560 | 560 |
| other | 633 | 5737 | 1826 | 1806 | 1826 | 1826 | 21 / 1 | 11338 | 9270 | 9292 | 9311 | 9312 |
| other · verse | — | 2265 | 1658 | 1638 | 1658 | 1658 | 21 / 1 | 6443 | 6250 | 6231 | 6250 | 6250 |
| other · outside | — | 3440 | 163 | 163 | 163 | 163 | 0 / 0 | 4836 | 2986 | 3028 | 3028 | 3028 |
| other · speech | — | 32 | 5 | 5 | 5 | 5 | 0 / 0 | 59 | 34 | 33 | 33 | 34 |

## By source

| Input | Rows | Words | K | A | V | Q | Q wins / losses vs A | Positions | K | A | V | Q |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| al-tabari/jami-al-bayan | 65 | 3225 | 1088 | 1078 | 1090 | 1090 | 15 / 3 | 6440 | 5467 | 5524 | 5533 | 5533 |
| ibn-kathir/tafsir-quran | 105 | 2892 | 2638 | 2606 | 2635 | 2635 | 30 / 1 | 9020 | 8875 | 8849 | 8872 | 8872 |
| al-baghawi/maalim | 187 | 15232 | 11617 | 11755 | 11794 | 11796 | 49 / 8 | 50569 | 45550 | 45811 | 45840 | 45842 |
| al-sadi/taysir | 150 | 4230 | 1492 | 1469 | 1488 | 1488 | 20 / 1 | 8622 | 7160 | 7172 | 7190 | 7191 |
| king-fahd-complex/muyassar | 239 | 775 | 10 | 12 | 12 | 12 | 0 / 0 | 1055 | 668 | 673 | 673 | 673 |
| tafsir-center/mukhtasar | 240 | 359 | 4 | 4 | 4 | 4 | 0 / 0 | 516 | 339 | 339 | 339 | 339 |
| tafsir-center/occasions | 4 | 373 | 320 | 321 | 322 | 322 | 1 / 0 | 1145 | 1103 | 1108 | 1109 | 1109 |
