# Arabic prose, verse and evaluation

[Project overview](../../README.md) · [Guide index](README.md)

## Arabic prose and verse

### How we built the Arabic fonts

Both fonts build on [iEasyBooks’ Kitab fonts](../../third_party/README.md), which inspired this work. Your text renderer applies OpenType glyph substitutions as it draws the text. Neither font runs a neural network or learns from what you type. In the [playground](https://crispstrobe.github.io/crisp-diacritics/arabic.html#origins), you can switch to each original font and compare the same passage.

**Crisp Tashkeel Prose 0.200** suggests vowels for unvowelled Arabic prose. *Tashkīl* (تَشْكِيل) means adding diacritical marks. We started with [Tashkeel Kitab](https://github.com/ieasybooks/tashkeel-kitab/tree/813fc31dd3132eabd23ce709f4faeb1aaab9ff11), which already includes Quran phrase rules, Modern Standard Arabic word pairs, a lexicon and character patterns. Its builder also uses Tashkeela for less familiar words.

We learned **2,850 additional rules** by comparing the original font’s suggestions with the marks printed in source editions. For each word we counted readings with the preceding word, the following word, or both. For example, in **عن أبان بن** our font suggests **أَبَانِ** where the original suggests **أَبَانَ**. These suggestions depend on the wording and the edition.

| Source of our rules | Selection | Rules retained |
|---|---|---:|
| [Van Dyck Arabic Bible](https://ebible.org/Scriptures/arb-vd_vpl.zip), public domain | Split by whole book, at least five observations per context | 2,182 |
| Al-Māwardī’s *Adab al-dunyā wa-l-dīn* via [ClArTTS](https://huggingface.co/datasets/MBZUAI/ClArTTS) and al-Kulaynī’s *al-Kāfī*, vol. 8 via [Thaqalayn](https://thaqalayn.com/book/8), Arabic text under CC BY 4.0 | 126,314 words after filtering, at least four observations per context | 668 |

In both stages, a reading had to account for at least 95% of observations and match at least three more examples than the original font. **95% is a rule selection threshold.** See the [measured agreement](#what-the-trial-changes) for results on other texts. In the second stage we excluded sparsely marked rows, duplicates and rows matching evaluation text in full or over eight consecutive words.

We excluded proposed contexts found in Tanzil Simple to preserve the original Quran readings. This makes Tanzil a development control. The nine Tashkeela samples, *Ṣifāt al-šīʿa* and *Nahǧ al-balāġa* supplied no new rules. Earlier exposure in the original font is possible. We compiled the retained rules into OpenType with checks for existing marks. The browser’s editable export uses the selected font’s rules.

[Source credits](../../third_party/prose-credits.txt) · [First-stage training code](https://github.com/CrispStrobe/crisp-diacritics/blob/e0d98ed82d86bca8c9dfa2fb383b8293364ebc03/experiments/arabic-context/train_context.py) · [Prose inputs, filters and reproduction](https://github.com/CrispStrobe/crisp-diacritics/blob/e0d98ed82d86bca8c9dfa2fb383b8293364ebc03/experiments/arabic-context/prose.md#training-and-limitations)

**Crisp Arud 1.001** scans already vowelled verse. *ʿArūḍ* (عَرُوض) is the study of poetic metre. [Poetry Kitab](https://github.com/ieasybooks/poetry-kitab/tree/6327c2c298fcaf7532f68a24a09e4e28154637e0) encodes pronunciation as a rhythm pattern and compares it with the forms of 16 classical Arabic metres. A badge names the metre and a wave flags a possible break.

**Arud required no new training.** Our [font builder](../../scripts/build_arabic_font.py) copies the original asterisk delimiter behaviour to `#` in two substitution tables and gives the font a new family name and version. The [metre recognizer](../../third_party/poetry-kitab/scripts/arud_engine.py) is unchanged. The 20 Shawared poems tested separator handling. They overlap with iEasyBooks’ development material. Run `python scripts/build_arabic_font.py` from the repository root with fontTools and WOFF support to rebuild both formats without a corpus.

The [C++ verse inspector](../../arud/README.md) shows feet, competing metres and the rhythm position to check in near matches. Select **Inspect metre and feet** in the [verse playground](https://crispstrobe.github.io/crisp-diacritics/arabic.html#verse). All 754 lines returned identical native and browser results. Of 97 misses, 68 had the expected metre among the review suggestions. These remain outside the 657 exact matches.

On [540 further Shawared poems](../../arud/README.md#additional-poems-and-rhyme), the inspector matched the catalogue metre on 18,615 of 20,718 lines (89.85%). The playground suggests a possible rhyme consonant across lines. It returned 482 suggestions on 507 labelled poems, with 440 matching the catalogue.

### Neural comparison

In the [Arabic playground](https://crispstrobe.github.io/crisp-diacritics/arabic.html), choose **Compare neural vowels** to run [Crisp Tashkeel Q8](https://huggingface.co/cstr/CrispTashkeel-GGUF/tree/78e7ed684af9add2dd2b4f2e60e8e5fd0ca88d77). The browser loads the WebAssembly runtime and a SHA-256-checked 3.08 MB model from this site only when requested. A worker runs the C++ ggml graph locally on up to 2,048 UTF-16 code units. The comparison preserves words with existing marks. The full-endings result appears separately from the original draft and the editable font export.

CrispStrobe trained two bidirectional LSTMs on 96,390 words of al-Māwardī and al-Kulaynī. On two held-out Thaqalayn volumes, Q8 matched 82,382 of 146,206 normalized marked words (56.35%) and the Prose font matched 78,172 (53.47%). Ichkil led on a smaller sample. These partial editions cannot validate every predicted vowel. Check any passage against its edition before citing it. See [training, evaluation and caveats](https://github.com/CrispStrobe/CrispEmbed/tree/feature/crisp-arabic/docs/validation/nlp/vowels) and [model and runtime credits](../../dist/vowel-credits.txt).

### Offline correction and browser export

For offline use, the [Arabic contextual CLI](../../experiments/arabic-context/README.md) fits a compact final-vowel model once, then restores new UTF-8 copies with the local Prose font. The playground continues to use the font rules. Both protect partially pointed words. The CLI preserves original line endings and refuses to replace existing output files.

In the [three-work Arabic comparison](../../experiments/arabic-context/independent.md), offline correction raised normalized agreement from 76,255 to 77,223 of 145,557 marked words. Recovery of supplied positions rose from 336,190 to 338,494 of 405,399. These are edition matches on normalized input. Partial vocalization affects both measures.

The [selective ending experiment](../../experiments/arabic-context/selective.md) gained 85 normalized word matches over the CLI on those three works and two on 13 publisher texts. It lost 36 on six hadith samples. The CLI keeps the retained-ending model. [Tracing the regressions](../../experiments/arabic-context/calibration.md) showed that excluding kasra-to-sukūn substitutions would turn the 36-word loss into an 83-word gain. This is a post-hoc estimate.

On [additional editions](../../experiments/arabic-context/connecting.md), protecting kasra only before ال gained 58 normalized matches over the CLI in 81,223 marked words. Broad protection gained 30. All five al-Ṭūsī volumes improved under the narrower rule, but ten Van Dyck books declined. The rule remains experimental.

The [opt-in Arabic CLI](../../experiments/arabic-context/README.md#article-trial) now supports this rule. With [reader punctuation and spacing](../../experiments/arabic-context/hadith-reader.md), it raised whole-word agreement from 101,343 to 101,468 of 136,576 marked words across six hadith samples. The reserve gained 11 matches overall, with one loss in al-Tirmidhī. These samples were previously used for diagnosis. The default CLI and fonts are unchanged.

In the [additional prose check](../../experiments/arabic-context/prose-reader.md), the frozen trial gained 12 matches and lost two on 6,587 marked words from Ibn Qūlawayh. The other scored authors appeared in training or development. Ten unpointed tafsīrs passed preservation checks and supplied no accuracy labels.

On [three classical Tafsir Center commentaries](../../experiments/arabic-context/tafsir.md), the article trial matched 12,944 of 29,846 marked words, compared with 12,865 for upstream Kitab and 12,932 for the retained CLI. The trial gained 121 matches over Kitab outside explicit quotations and lost 42 inside. The editions vary in pointing density and the vocalization process is unverified.

The [optional quotation mode](../../experiments/arabic-context/README.md#quotation-trial) keeps Kitab inside paired quotations. On [fresh passages from those three commentaries](../../experiments/arabic-context/quotation.md), it matched 15,521 of 21,349 marked words, up 82 over the article trial and 178 over upstream Kitab. It still trailed Kitab by three matches in Ibn Kaṯīr.

On [605 additional hadith passages](../../experiments/arabic-context/dialogue.md), the article model matched 25,616 of 35,450 marked words. The new [bracket-only option](../../experiments/arabic-context/README.md#bracket-only-trial) matched 25,615, compared with 25,547 when routing all quotations to Kitab. Prefer the article model for reported speech.

On [132 multi-reader speech prompts](../../experiments/arabic-context/speech.md), the retained CLI recovered 94.7% of agreed internal positions and 72.6% of agreed final positions. The article trial matched one fewer whole word. The quotation modes now reset at form feeds, vertical tabs and Unicode next-line characters.

Seven apparent omissions were [fatḥatan placement differences](../../experiments/arabic-context/speech.md#where-the-final-vowel-errors-occur). Accepting either spelling raises final-position agreement from 199 to 206 of 274 without changing the model. The [optional CLI style](../../experiments/arabic-context/README.md#final-alif-style) places newly generated fatḥatan on alif.

The [connected-prose audit](../../experiments/arabic-context/kasra.md) found 4,598 plain final kasra predictions against 3,358 supplied across 14,646 labeled endings. A two-predictor correction gained 20 whole-word matches across six hadith collections but lost 13 in five volumes of al-Ṭūsī. The CLI keeps the existing rules.

[Weighting each local context equally](../../experiments/arabic-context/kasra-context.md) gave kasra precision / recall of 72.2% / 88.3% on al-Ṭūsī and 56.9% / 85.3% on Hadith API. Contexts containing name markers accounted for 11 of the 13 net word losses and 14 of the 20 gains before weighting.

The optional [name-chain rule](../../experiments/arabic-context/chain.md) raised whole-word agreement from 9,270 to 9,522 of 13,145 marked words on fresh passages from the same editions. It gained 247 matches on Hadith API and five on al-Ṭūsī, with no observed losses. Use `restore-chain` for offline experiments.

On [105 further name-chain controls](../../experiments/arabic-context/chain-controls.md), the broader rule gained 122 whole-word matches and lost two (9,343 marked words in targeted passages). All three spoiled supplied endings came from the preposition branch. The optional `restore-chain-reporting` mode skips that branch. On a separate reserve of 2,102 marked words it gained ten matches with no observed losses (12 supplied endings corrected, 97 other edits unscorable).

On [six further Tashkeela e-text witnesses](../../experiments/arabic-context/compound.md),
including al-Muḥallā and Kašf al-asrār, whole-word agreement on 69,035 marked
words was 44,516 upstream Kitab (64.48%), 44,652 Crisp Prose font (64.68%),
45,351 article CLI (65.69%) and 45,417 optional reporting-only CLI (65.79%).
The latter gains 901 matches over upstream and 66 over the article CLI.
The compound-name trial gains another 20 on this sample but spoils two
supplied endings on separate targeted controls, so remains evaluation-only.
The six witnesses are newly mirrored Tier B, not verified gold, and excluded
from correction training. No default change.

A [learned contextual case-ending classifier](../../experiments/arabic-context/case.md)
adds 429 whole-word matches on 33 separately screened source-family holdouts
(164,826 marked words): 102,610 for original Kitab, 103,146 Prose font,
105,607 reporting-only CLI and 106,036 for the learned arm. On seven Hadith API
collections alone, the new arm adds 370 over reporting-only and 2,469 over
Kitab (53,136 / 69,894). The 124 KB CPU-trained model is opt-in research for
hadith because some legal witnesses and scripture controls regress. Existing
defaults remain unchanged; no Tier B fit or threshold calibration.

The [small character encoder experiment](../../experiments/arabic-context/neural.md)
uses 44,791 observed endings from six Tier A authors. On a separately
screened reserve of 171,177 marked words (33 evidence-bearing inputs),
Kitab matched 108,831, Crisp Prose 109,407, reporting-only 112,290,
the previous case classifier 112,776 and the new high-confidence neural
diagnostic 112,698. The latter corrects 520 supplied endings and spoils
18 (92.2% known-edit precision), versus 1,016 and 298 for the previous
case classifier. Its 10,271 parameters occupy about 41 KB in raw float32.
No new policy passed the stricter development gate, so neither the
font nor the CLI default changes. Partially marked prose, including the
scholarly Galen edition, remains a weak accuracy reference.

The [wider morphology and transition-calibration experiment](../../experiments/arabic-context/morph.md)
fits 55,809 observed endings from eight authors. On a further screened
81,690 marked words, Kitab matches 47,652, Crisp Prose 47,986, the
reporting-only prior 48,929, the previous neural arm 49,026, and the
same-fit narrow, wider, agreement and transition diagnostics match
49,064, 49,075, 49,067 and 49,074 respectively. Agreement spoils only 12
supplied endings; the transition policy fails the separate-author
validation gate and scripture control. On a paired 3,255-word subsample,
the existing Q8 LSTM matches 1,846 words versus 1,985 for Crisp Prose
and 2,037 for the transition diagnostic. These are source-edition
matches, not certified full vocalization. Defaults remain unchanged.

The [hierarchical abstention and SadeedDiac-25 benchmark](../../experiments/arabic-context/hierarchical.md)
compares all 1,200 expert-reviewed paragraphs, 51,701 reader words and 224,976
positions (Tier B, evaluation only). Kitab, Crisp Prose, Q8 LSTM, reporting-only
and the wide encoder match 38,641, 38,670, 32,560, 38,826 and 38,866 words,
respectively. Strict position errors are 7.67%, 7.65%, 13.24%, 7.44% and
7.42%; these are reader metrics, not directly the official benchmark scores.
The new hierarchy has only one known edit across five independent validation
authors and fails promotion. No defaults change. Internal-vowel accuracy and
dense independently vocalized Tier A prose are the next priorities.

The [masked internal-vowel residual trial](../../experiments/arabic-context/internal.md)
fits 85,637 supplied comparable positions from eight Tier A authors. It
corrects 315 of 327 known calibration proposals but gains only three
internal positions on two new validation authors (60,362 words); the
promotion gate fails. On the full paired Sadeed benchmark, combining
the frozen wide ending with the internal policy matches 38,870/51,701
words (7.413% strict position errors), vs 38,641 for Kitab, 38,670 for
Crisp Prose and 32,560 for Q8. This adds only four exact words over the
previous wide ending and regresses some historical controls. No default
changes. Full internal/final error budget, direct source pins and speed
measurements are in the report.

The [shared masked word/context encoder and commentary review](../../experiments/arabic-context/sequence.md)
fits 121,341 comparable internal and final vowels from ten Tier A authors
(23,447 parameters). On 71,303 newly held-out reader words from al-Baġawī,
al-Ṭabarī and Aḥmad Šawqī, the earlier combined trial gains 37 exact
marked-word matches over reporting-only; the new raw high-confidence encoder
gains just two, and no calibrated transition qualifies. On Sadeed the new
diagnostic matches 38,823/51,701 words, below the earlier combined trial
(38,870). Defaults stay unchanged. A text-free review queue identifies
78 exact verse/segment anchors in two dense Tier A commentary sources;
blank positions are unknown until a human adjudicates them.

The [dense publisher-edited joint-mark trial](../../experiments/arabic-context/dense.md)
adds six densely vocalized historical-literature translations and three
partially marked Arabic literary/linguistic texts (131,964 words total).
Four fit translations supply 94,023 capped mark labels, including 15,313
heuristic long-vowel blank labels. On the full Sadeed comparison, the raw
joint .95 candidate matches 38,893/51,701 words (7.3795% strict position
errors), versus Kitab 38,641 (7.6666%), Crisp Prose 38,670 (7.6488%) and
the previous combined 38,870 (7.4128%). On the independently edited
Crane translation it gains 14 exact words over the previous combined;
on the 15 Global ASP stories it gains one. WikiNewsTruth, Our-Benchmark
and Quran controls regress, and no new calibrated transition qualifies.
This remains a research diagnostic; **no default change**. The highest
density acquisitions are modern translations, not classical Arabic
prose. The report ranks edition- and rights-verified acquisition leads.

The [pooled classical/dense joint trial](../../experiments/arabic-context/pooled.md)
adds independent scholarly medieval witnesses: four HumaReC Pauline
letters (Arabic/Greek/Latin, CC BY 4.0) and the CERES edition of
al-Samarqandī’s dialectical logic (Arabic/English, CC BY-SA 4.0, Tier B).
All 14 reading witnesses are independently byte-verified at [HF revision 28c0237](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/28c0237b6077a7f6321ed44fddd5b1fbfd0e802a) and available in CrispFolio; the five Arabic
witnesses are evaluation only (10,316 reader words, 15.12% marked).
On Sadeed the new raw joint .95 matches 34,623/51,701 words (9.9704%
strict position errors), versus the earlier raw joint .95 (38,893;
7.3795%) and combined candidate (38,870; 7.4128%). The pooled fit is
not promoted. A fail-closed deployment preflight rejects adding marks
at previously blank positions without independently verified absence
evidence and rejects transitions with fewer than half of attempted edits
annotated. This is a conservative safety guard, not a new accuracy claim.

The [observed-mark KEEP/replacement residual](../../experiments/arabic-context/residual.md)
reduces the pooled model's harmful insertions by design: 90,853 supervised
labels, 25,055 parameters, no edits at blank positions. On full Sadeed:

| Experimental arm | Exact words / 51,701 | Strict position error |
| --- | ---: | ---: |
| Original Tashkeel Kitab | 38,641 | 7.6666% |
| Crisp prose baseline | 38,670 | 7.6488% |
| Frozen combined | 38,870 | 7.4128% |
| Earlier dense raw .95 | 38,893 | 7.3795% |
| Pooled raw .95 | 34,623 | 9.9704% |
| Residual raw .95 | 38,862 | 7.4061% |
| Residual selected | 38,869 | 7.4132% |

The residual's selected transition fails independent per-domain regression
gates (Fadel and three classical controls); **no default change**. The font
and contextual candidates remain distinct; these scores are experimental,
not claims about the released font alone.

The [Arabic playground](https://crispstrobe.github.io/crisp-diacritics/arabic.html) now opens with the experimental **Crisp Tashkeel Prose** font. Select **Tashkeel Kitab · reference** for the original. The preview and editable export use the selected font’s rules. Switching between fonts preserves the latest editable copy per font and ending setting for the same draft. For Canvas readers that lose cross-word context, copy the editable Unicode result. The text then contains actual combining marks.

### What the trial changes

On the same normalized input, exact source matches among words with at least one mark were as follows.

| Evaluation | Words | Tashkeel Kitab | Crisp Tashkeel Prose | Net |
|---|---:|---:|---:|---:|
| Nine Tashkeela samples | 73,240 | 47,579 | 48,616 | +1,037 |
| Ṣifāt al-šīʿa | 7,361 | 4,225 | 4,308 | +83 |
| Nahǧ al-balāġa | 65,836 | 33,791 | 33,869 | +78 |
| al-Māwardī, same-work test | 1,693 | 1,073 | 1,123 | +50 |
| Tanzil Simple, fixed control | 78,218 | 68,294 | 68,294 | 0 |

All nine Tashkeela samples improved, with 1,077 gains and 40 losses. In the 123-book check, only 28 additional positions matched out of 44,456 supplied marks. Editorial conventions vary, and upstream training overlap is unknown. The default Arabic rule pack in the standalone Dart package remains Tashkeel Kitab. See the [paired reports and reproduction steps](https://github.com/CrispStrobe/crisp-diacritics/blob/e0d98ed82d86bca8c9dfa2fb383b8293364ebc03/experiments/arabic-context/prose.md), [credits](../../third_party/prose-credits.txt) and [font licence](../../third_party/OFL-crisp-prose.txt).

### Effect of spacing alone

The reference files are the original [Tashkeel Kitab at 813fc31](https://github.com/ieasybooks/tashkeel-kitab/tree/813fc31dd3132eabd23ce709f4faeb1aaab9ff11/dist). The two columns below compare input preparation with that same font. They measure the playground’s contribution on hadith. Upstream’s MSA, Tashkeela and Quran scores use other texts and cannot establish a relative gain here.

| Tashkeel Kitab · first 150 records each | Pointed words | Bare source | Cleaned spacing |
|---|---:|---:|---:|
| al-Dārimī | 11,943 | 8,228 | 8,360 |
| al-Nasāʾī | 8,287 | 5,881 | 6,016 |
| Ibn Mājah | 9,315 | 6,295 | 6,513 |
| **Total** | **29,545** | **69.06%** | **70.70%** |

Removing U+200F and collapsing horizontal spaces before shaping gained 485 exact matches on the [vocalized Open Hadith CSVs](https://github.com/mhashim6/Open-Hadith-Data/tree/1515f6cba21efed20d8916bf55acef1dffa0d2d5). Ignoring the last letter, matches rose from 24,954 to 25,103. The font binary was identical in both passes. The preview leaves the editor text intact.

**Poetry Kitab** scans already vowelled lines. On 754 complete lines from 20 [Shawared poems](https://github.com/ieasybooks/shawared/tree/2cd5c301df55b454d77713cd0a56a3fe32820b39), upstream gave a single correct metre badge and no error wave on 657 lines with three spaces, but zero with a spaced `#`. Our **Crisp Arud** fork obtained 657 with either separator. This measures separator handling. The corpus overlaps upstream development and carries noncommercial terms. Neither Arabic evaluation collection is redistributed here. The demo converts a spaced `#` to three spaces to avoid splitting the shaping run in browsers. [Per-source results](../../dist/benchmark_arabic.json).
