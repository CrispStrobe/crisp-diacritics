# Independent Arabic e-text check

[Verification run 52015153517](https://github.com/CrispStrobe/crisp-diacritics/actions/runs/52015153517) used the real Kitab and Prose font files, the compact model reloaded from disk, and the [pinned e-texts](holdouts.json) from [CrispFolio](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/621cdddc983baab0b75d00c70bf60680f51898ac). Training completed before any of these three witnesses were read. No OCR or generated reference marks were used. This confirms transfer beyond the correction model’s fit. Exposure during upstream font training is unknown.

We removed duplicate rows, then excluded rows matching a training row or sharing a folded eight-word sequence with it. An independent pass over the source files reproduced the row, word, dense subset and supplied-position denominators. The two Maqāmāt editions mix prose and verse. Al-Ḥarīrī lacks chapter 45. Editorial origins of vocalization are uncertain in all three witnesses.

| Work | Rows retained | Duplicate | Overlap | Marked words | Supplied positions |
|---|---:|---:|---:|---:|---:|
| Al-Ḥarīrī, Maqāmāt | 1,477 | 20 | 1 | 34,680 | 66,361 |
| Al-Hamaḏānī, Maqāmāt | 597 | 25 | 0 | 20,373 | 61,985 |
| Mālik, Muwaṭṭaʾ | 1,491 | 0 | 338 | 90,504 | 277,053 |

## Results by work

Word agreement ignores dagger alif on both sides. Recovery counts positions where all supplied marks were found, including dagger alif. Extra marks can increase recovery while decreasing exact agreement. For sparse editions, especially al-Ḥarīrī, do not interpret a missing mark as a reliable negative label.

| Work | Prose words | CLI words | Net words | Prose recovered | CLI recovered | Net positions |
|---|---:|---:|---:|---:|---:|---:|
| Al-Ḥarīrī, Maqāmāt | 786 | 795 | 9 | 41,001 | 41,673 | 672 |
| Al-Hamaḏānī, Maqāmāt | 8,567 | 8,703 | 136 | 48,521 | 48,848 | 327 |
| Mālik, Muwaṭṭaʾ | 66,902 | 67,725 | 823 | 246,668 | 247,973 | 1,305 |
| All three | 76,255 | 77,223 | +968 | 336,190 | 338,494 | +2,304 |

## What changes when training ignores empty labels?

| System | Strict words | Normalized words | Internal matches | Recovered positions |
|---|---:|---:|---:|---:|
| Prose font | 74,427 | 76,255 | 93,140 | 336,190 |
| CLI with retained endings | 75,345 | 77,223 | 93,140 | 338,494 |
| Dedicated final predictor, observed labels only | 62,555 | 64,209 | 93,140 | 340,624 |
| Split predictors, observed labels only | 62,098 | 63,701 | 92,450 | 340,703 |

The observed-only objectives favor adding marks. The CLI keeps the conservative predictor. It preserves internal agreement and lowers total substitutions from 61,352 to 59,097, though Mālik has nine more missing marks and al-Ḥarīrī has 33 additional extra marks. These metrics describe normalized tokens. The separate UTF-8 CLI test checked real-font mixed export, source protection, repeated export and corrupted model rejection. All nine earlier compact reports and the retained-ending reference passed.

Reproduce with the [local commands](README.md#local-use). Full per-edition counters appear in the generated report. The verification log also records per-work comparisons using the summary command.
