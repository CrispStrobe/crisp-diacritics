# Arabic readings across speakers

The retained CLI matched 175 of 360 consistently marked words in the multi-reader sample. The article, bracketed and quoted modes each matched 174. This small difference gives no reason to change defaults. The most visible gap was at word endings. The retained model recovered 199 of 274 agreed final positions (72.6%) and 1,073 of 1,133 internal positions (94.7%).

| Mode | Exact words / 360 | Internal / 1,133 | Final / 274 |
|---|---:|---:|---:|
| Upstream Kitab | 175 | 1,074 | 197 |
| Retained CLI | 175 | 1,073 | 199 |
| Article | 174 | 1,073 | 198 |
| Bracketed | 174 | 1,073 | 198 |
| Quoted | 174 | 1,073 | 198 |

## What counts as a reading

[Nahw.ai](https://huggingface.co/datasets/NahwAI/arabic-tashkeel-speech) describes human review of recordings. Speaker IDs identify readers. They do not label characters or independently adjudicate every vowel. This is a speech control, with very little natural quotation punctuation. See the [reported speech comparison](dialogue.md) for a separate test.

The [pinned CrispFolio text mirror](speech-input.json) contains 1,093 records from ten speakers under CC BY 4.0. No audio or training updates are required. The evaluator checks the bare letters against each transcript, groups identical prompts and removes repeated takes with identical readings per speaker. Screening 155 prompts against training and controls found no overlaps. Normalizing punctuation and spelling for duplicate detection left 150 prompts. The first spelling of each duplicate group is retained.

- 132 prompts had multiple readers. A position counts only if all their distinct transcriptions supply the same nonempty marks. This excludes 150 disputed and 748 blank positions. A predicted position must include all agreed marks.
- Exact words must have at least one mark and no disputed positions. Extra predicted marks at consistently blank positions prevent an exact match, so word agreement can be low even with high position recovery.
- On 18 single-reader prompts, all five modes matched 37 of 77 words and recovered 165 of 176 internal and 38 of 55 final positions. These are reported separately.

## Boundary checks

We separately wrapped each retained prompt in four generated contexts and checked both quotation modes. The 1,200 comparisons test nested outermost pairs, unbalanced lines and isolation across line breaks. They provide no additional human accuracy labels. Vertical tabs, form feeds and Unicode next-line characters now reset quotation state alongside CR, LF and Unicode line and paragraph separators.

## Reproduce

Follow the [article trial setup](README.md#article-trial) and use a new report path.

```sh
node speech_eval.mjs ./cache article.bin speech-report.json
```

The measured bundle SHA-256 was `9ee082d4fb7237c244b6b0bf4b52601cc1273ce5f0086ff7871946429baeae90`.
