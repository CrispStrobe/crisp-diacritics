# High-quality e-text generalization check

This research batch uses six existing publisher editions from [CrispFolio at a6c76d9d](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/a6c76d9dbc56c995b509720ee81e93f0ea0850f7). All six file byte counts and SHA-256 digests matched their published audit. The original Hindawi EPUB-derived publisher texts are credited through Andreas Hallberg, *The Arabic E-Book Corpus*, DOI [10.5878/7rbh-gy93](https://doi.org/10.5878/7rbh-gy93), CC BY 4.0. Their publisher original-text notices are recorded in the upstream [audit](https://github.com/CrispStrobe/CrispFolio/blob/823028ee91cfb54a1c1a7de1db61a0cba61c1412/docs/hq-arabic-etexts.md).

No OCR, machine-generated gold, Tier B data or publisher payloads are added here. The selected works are held out from the correction fit. Upstream Kitab training overlap remains unknown; the publisher files include poetry, headings and editorial material. These are source agreement checks, not a fully vocalized gold corpus.

The fit uses only al-Māwardī ClArTTS train and al-Kāfī volume 8, after excluding full folded rows or 8-word sequences seen in the nine evaluation files. Development and prior test results are included only as controls. The 9,647 selected rows contain 126,183 Arabic words. The context model is an averaged hashed multiclass perceptron. The larger four-epoch, 18-bit run did not finish in the available runtime. The completed compact model uses two epochs, 16-bit feature buckets, seed 127, and the same margins. The conservative margins (40 internal, 20 final) were chosen from the earlier experiment before this new evaluation. The lexicon comparison uses 95% consensus, support 4 for contextual labels and 8 for internal word labels. It does not alter dagger-alif-bearing letters.

## Publisher witness results

The in-memory normalized-stream evaluator applies the packed Kitab GSUB and the published Prose rules. It reproduced the earlier HarfBuzz exact counts on three controls (33,791/33,869 on Nahǧ, 4,225/4,308 on Ṣifāt, 1,073/1,123 on al-Māwardī's same-work test). The [HarfBuzz reproduction](https://github.com/CrispStrobe/crisp-diacritics/actions/runs/52013937453) subsequently matched the stored compact and ending-only metrics for all nine evaluation files, including dense subsets. Punctuation is normalized to spaces by both paths.

| Work | Marked words | Exact Kitab | Exact Prose | Supplied positions | Recovered Kitab | Recovered Prose | Lexicon delta, normalized words |
|---|---:|---:|---:|---:|---:|---:|---:|
| نوادر الخلفاء | 5125 | 3565 | 3593 | 16770 | 14931 | 14944 | -1 |
| فاكهة الندماء في مراسلات الأدباء | 16474 | 2927 | 2934 | 41212 | 31635 | 31640 | -5 |
| Ṭawq al-ḥamāma | 13795 | 4575 | 4580 | 32026 | 25234 | 25241 | -11 |
| مختصر في علم النفس الإنسانية | 3424 | 42 | 43 | 4608 | 3806 | 3808 | 0 |
| رسائل البلغاء | 22996 | 4624 | 4647 | 51510 | 38098 | 38133 | -7 |
| Risālat al-malāʾika | 734 | 62 | 62 | 1263 | 715 | 715 | 0 |

Six editions total 62,548 distinct-row marked words and 147,389 supplied positions. The Prose trial recovers 114,481 supplied positions vs 114,419 for Kitab. Its normalized whole-word gain is 29, and the lexicon correction loses 24 normalized matches against Prose. These small numbers support retaining the current defaults.

Dense segments here are five words or longer with at least 85% of words containing some marks. A dense segment does not establish that all vowels are supplied. Score exact and dagger-alif-normalized agreement, internal character-string agreement, and supplied-position recovery separately. Missing, wrong, and extra normalized mark counts are measured only on source-marked positions. Never score unmarked positions as reliable negatives in a partially pointed edition. Bar Hebraeus and al-Maʿarrī have no dense rows here. Zaydān is the next strong independent prose witness; al-Yāziǧī includes verse and correspondence and needs editorial separation.

## Compact model and ending-only ablation

The two-epoch compact run used the same training rows and frozen publisher witnesses as above. “Ending-only” leaves every non-final position untouched. It improves supplied mark recovery on every witness, gains 329 normalized word matches and preserves Prose internal agreement exactly. The unrestricted variant gains 311 normalized matches but loses 18 internal matches. Both are research-time comparisons, with no default activation.

| Witness | Normalized Prose | Compact both | Compact endings only | Supplied positions recovered, Prose | Ending-only recovered |
|---|---:|---:|---:|---:|---:|
| نوادر الخلفاء | 3658 | 3719 | 3721 | 14944 | 15020 |
| فاكهة الندماء في مراسلات الأدباء | 2960 | 3055 | 3052 | 31640 | 31943 |
| Ṭawq al-ḥamāma | 4627 | 4680 | 4692 | 25241 | 25409 |
| مختصر في علم النفس الإنسانية | 43 | 45 | 43 | 3808 | 3832 |
| رسائل البلغاء | 4701 | 4801 | 4810 | 38133 | 38547 |
| Risālat al-malāʾika | 65 | 65 | 65 | 715 | 731 |
| All six | 16054 | 16365 | 16383 | 114481 | 115482 |

In the dense-row subset (22,355 marked words), normalized matches increase from 10,386 to 10,591. Supplied-mark recovery increases from 51,544/62,530 to 51,905/62,530. The ending-only model still increases missing normalized marks at supplied positions by 57 overall while reducing substitutions by 1,088 and extra marks by 41. This is a tradeoff worth examining at the passage level before release. Sparse editions remain partial-label tests; neither exact word agreement nor mark coverage alone establishes grammatical accuracy.

The complete [compact results](compact-model-eval.json) include both ablations, all metrics, earlier controls and parameters. The next development check should use a newly acquired publisher/edition split. Do not select thresholds on these six witnesses.

## Keeping existing final marks

The [HarfBuzz comparison](retained-harfbuzz.json) at 80ee1b8 tests a simple guard. When the correction would erase a final mark, keep the Prose font prediction. This applies to model-generated text. Explicit source marks have separate protection.

| Six publisher editions | Prose | Ending only | Retain final mark |
|---|---:|---:|---:|
| Exact words | 15,859 | 16,183 | 16,195 |
| Ignoring dagger alif | 16,054 | 16,383 | 16,395 |
| Internal agreement | 23,063 | 23,063 | 23,063 |
| Recovered positions | 114,481 | 115,482 | 115,518 |
| Substitutions | 31,169 | 30,081 | 30,132 |
| Missing marks | 3,119 | 3,176 | 3,086 |
| Extra marks | 1,547 | 1,506 | 1,514 |

The guard reduces omissions by 90 against ending-only, with 51 more substitutions and eight more extra marks. It costs three normalized words on the al-Māwardī control and gains 49 on Nahǧ. The six publisher works informed this adjustment, so confirmation requires fresh material. The later mixed-text command has separate unit and preservation checks. The HarfBuzz run covers normalized streams only.

## Reproduce with the current runner

See [local training and offline Unicode export](README.md). Select the optional held-out e-texts only for evaluation. The original research command and report are preserved at [8a0208b](https://github.com/CrispStrobe/crisp-diacritics/tree/8a0208bfdb16dbbaa413d4a5b3bfb23e2f9d57c2/experiments/arabic-context).

## Mixed text preservation

On the opening 20,000 UTF-16 code units through the last complete line of each of the six publisher files, a deliberately aggressive test predictor requested a final ḍamma on every eligible bare word. All 7,555 tokens containing a combining mark and 18,296 separator runs were unchanged. The test modified 10,450 eligible words. A second pass produced identical output. These [per-edition checks](preservation.json) test source protection independently of model accuracy. The runner repeats the probes when loading the pinned publisher files.

## Next steps

- Screen publisher EPUB editions for density at paragraph and letter level, separate prose from verse/paratext, review each witness. Prefer independent classical prose by genre and author to additional editions of the same text.
- The [full publisher corpus](https://spraakbanken.gu.se/en/resources/arabic-ebooks) has 1,745 books; select further edited prose via original publication metadata and exact text-specific colophon. Use the unscrambled publisher edition, not the scrambled concordance. Coordinate with CrispFolio corpus acquisition before mirroring additional files.
- Keep the six publisher witnesses frozen for regression testing. Acquire new independent fully pointed prose before choosing any model thresholds or extracting new font rules.
