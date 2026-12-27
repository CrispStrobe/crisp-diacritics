# Frozen article model on additional prose

Ibn Qūlawayh’s *Kāmil al-ziyārāt* is the new author check. With reader boundaries, the trial increased whole-word agreement from 4,987 to 4,997 of 6,587 marked words (+0.152 percentage points). It gained 12 and lost two. It recovered 15 more supplied positions. The 79 retained reports come from the same platform as part of training. Editorial independence and the origin of the markings remain unverified. Keep the trial opt-in.

| Source | Relation to model | Rows retained / sampled | CLI → trial matches | Marked words |
|---|---|---:|---:|---:|
| Ibn Qūlawayh | New author | 79 / 192 | 4,987 → 4,997 | 6,587 |
| al-Ṣadūq, two volumes | Other work used in development | 187 / 384 | 14,529 → 14,542 | 27,989 |
| al-Kulaynī, eleven books | Other volume used in training | 169 / 1,641 | 8,443 → 8,455 | 12,743 |

Volume seven, book one of al-Kāfī lost one match overall. Filtering removes many repeated formulas, especially in al-Kāfī. The scores describe the retained passages. No measured net gain came from sentence endings. The new author's sample had no explicitly delimited quotations.

## Method and limitations

The [input manifest](prose-inputs.json) pins [CrispFolio](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/4a701d2e73bade7de82eb7f96dc2437e05d3f60a) with per-file hashes, rights and credits. No source was used to refit the two models. All ten OpenITI Altafsir CSV witnesses lack the supported Arabic vowel marks throughout the text column. These Tier B sources stay outside training and distribution. They contribute preservation checks only.

Sample up to 192 rows per Thaqalayn input and 64 per commentary at evenly spaced midpoints. Remove duplicate rows within an input and screen against training, the original nine controls and earlier retained inputs in manifest order for whole rows and shared eight-word passages. Shorter overlaps and upstream font exposure remain possible.

The reader comparison strips pointing, folds alif waṣla and preserves separators. Whole-word agreement ignores dagger alif. Position recovery counts letters retaining all supplied marks. An edit at an unlabeled ending has uncertain correctness. The overlapping context groups use observable cues.

- **final** includes line ends and sentence punctuation, allowing closing quotes.
- **name** means a word next to بن, ابن or بنت in the same reader group. This proxy misses other names.
- **quoted** covers paired guillemets, braces, Qurʾānic brackets and double quotation marks within one line.
- **other** contains words outside those three groups.

## Reproduce

Use the [article trial setup](README.md#article-trial) with a fresh report path. The tested model SHA-256 was `9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90`. Before reporting, the harness checks selected rows with the real trial for underlying text drift and with forced edits for protected words, separators and second-pass stability.

```sh
node prose_reader.mjs ./cache article.bin prose-report.json
node prose_summary.mjs prose-report.json
```

## By source and context

| Input | Marked words | Positions | Word wins | Word losses | Positions gained | Positions lost | Edits at blank endings |
|---|---:|---:|---:|---:|---:|---:|---:|
| training-author · all | 12743 | 38702 | 14 | 2 | 16 | 2 | 0 |
| training-author · final | 162 | 595 | 0 | 0 | 0 | 0 | 0 |
| training-author · name | 868 | 3025 | 4 | 0 | 4 | 0 | 0 |
| training-author · quoted | 22 | 78 | 0 | 0 | 0 | 0 | 0 |
| training-author · other | 11693 | 35013 | 10 | 2 | 12 | 2 | 0 |
| development-author · all | 27989 | 82316 | 20 | 7 | 27 | 10 | 1 |
| development-author · final | 838 | 2829 | 0 | 0 | 0 | 0 | 0 |
| development-author · name | 1514 | 4774 | 1 | 0 | 1 | 0 | 0 |
| development-author · quoted | 345 | 1051 | 1 | 0 | 1 | 0 | 0 |
| development-author · other | 25301 | 73689 | 18 | 7 | 25 | 10 | 1 |
| new-author · all | 6587 | 19285 | 12 | 2 | 17 | 2 | 0 |
| new-author · final | 76 | 296 | 0 | 0 | 0 | 0 | 0 |
| new-author · name | 678 | 2412 | 0 | 0 | 0 | 0 | 0 |
| new-author · quoted | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| new-author · other | 5833 | 16577 | 12 | 2 | 17 | 2 | 0 |

## By input

| Input | Marked words | Positions | Word wins | Word losses | Positions gained | Positions lost | Edits at blank endings |
|---|---:|---:|---:|---:|---:|---:|---:|
| al-kulayni/al-kafi-vol-7-book-1 | 2376 | 7148 | 1 | 2 | 2 | 2 | 0 |
| al-kulayni/al-kafi-vol-7-book-2 | 1582 | 4657 | 2 | 0 | 2 | 0 | 0 |
| al-kulayni/al-kafi-vol-7-book-5 | 499 | 1491 | 0 | 0 | 0 | 0 | 0 |
| al-kulayni/al-kafi-vol-7-book-6 | 484 | 1463 | 1 | 0 | 1 | 0 | 0 |
| al-kulayni/al-kafi-vol-7-book-7 | 165 | 484 | 0 | 0 | 0 | 0 | 0 |
| al-kulayni/al-kafi-vol-1-book-1 | 731 | 2251 | 1 | 0 | 1 | 0 | 0 |
| al-kulayni/al-kafi-vol-1-book-2 | 649 | 1965 | 1 | 0 | 1 | 0 | 0 |
| al-kulayni/al-kafi-vol-1-book-3 | 3746 | 11772 | 1 | 0 | 1 | 0 | 0 |
| al-saduq/uyun-akhbar-al-rida-vol-1 | 19945 | 58448 | 19 | 7 | 26 | 7 | 1 |
| al-saduq/uyun-akhbar-al-rida-vol-2 | 8044 | 23868 | 1 | 0 | 1 | 3 | 0 |
| ibn-qulawayh/kamil-al-ziyarat | 6587 | 19285 | 12 | 2 | 17 | 2 | 0 |
| al-kulayni/al-kafi-vol-2-book-2 | 1466 | 4445 | 3 | 0 | 3 | 0 | 0 |
| al-kulayni/al-kafi-vol-2-book-3 | 461 | 1357 | 1 | 0 | 1 | 0 | 0 |
| al-kulayni/al-kafi-vol-2-book-4 | 584 | 1669 | 3 | 0 | 4 | 0 | 0 |

## No supplied vowels · accuracy unavailable

- al-sulami/haqaiq
- al-wahidi/wajiz
- ibn-al-jawzi/zad-al-masir
- izz-al-din-ibn-abd-al-salam/tafsir
- abu-al-barakat-al-nasafi/madarik
- ibn-juzayy/tashil
- abu-hayyan/nahr
- ibn-arafa/tafsir
- al-thaalibi/jawahir
- al-fayd-al-kashani/safi
