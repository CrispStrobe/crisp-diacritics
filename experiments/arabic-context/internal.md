# Internal vowel residual: AR-HQ-20e (2026-12-28)

**Research only. Not a production model or font update.** A compact per-position
substitution classifier combines word identity, character window, affixes,
position, contextual surface words and the font's predicted mark pattern.
A separate lexical comparator requires repeated evidence across authors.
The fixed final-vowel encoder and previously accepted reporting corrections
are unchanged. No target/reference marks are used in inference. Unsupported
mark bundles, bare positions, final positions and previously accepted
internal edits are ineligible; shadda and mark presence cannot change.

Fit: 21 previously SHA-pinned Tier A editions spanning eight fitting authors,
85,637 comparable observed internal labels after a 15,000-per-author cap,
229,376 float weights (896 KiB before compression), 1,314 cross-author lexical
entries. Five deterministic CPU SGD epochs, 91.51% training-label accuracy
(not held-out accuracy). The fitted local model hash is
`7941daf98f2de41a5ecc46f2001ca1c1e52d0f92e1deaa2e0417d54999a833bc`.
The raw JSON model is local only (5,028,623 bytes). No training text,
per-word examples, weights, or Tier B material is vendored.

The older 14 development works are explicitly calibration, not independent
validation. Thresholds were selected on those sources alone, requiring
20 known proposals, support from at least two authors, >=85% known-edit
precision, nominal Wilson lower bound >=70%, and no negative known-position
net for any calibration author. Two substitution directions survived
(kasra/fatha). On calibration: 417 proposals, 327 known, 315 fixes, 9 spoils,
3 other wrong substitutions; 90 had no supplied gold mark. No threshold was
selected using the new sources or Sadeed.

## New author validation

Exact matches here require matching the entire normalized marked word,
even when the source has only partial pointing; supplied internal/final
positions are counted separately and no absent mark is treated as a negative.
A supplied mark mismatch is literal (including dagger-alif), whereas the
exact word comparison ignores dagger-alif. The latter is a conservative
source-edition comparison, not full-vocalization accuracy.

| Source | Reader words | Supplied internal positions | Reporting errors | Policy errors | Reporting / policy exact |
|---|---:|---:|---:|---:|---:|
| al-Khwārizmī, *Mafātīḥ al-ʿulūm* | 36,648 | 18,278 | 4,134 | 4,133 | 832 / 832 |
| Ibn al-Jawzī, *Aḫbār al-ḥumqā* | 23,714 | 3,140 | 619 | 617 | 518 / 520 |
| Total | 60,362 | 21,418 | 4,753 | 4,750 | 1,350 / 1,352 |

Fresh authors relative to the case/neural/morphology/hierarchy registries,
with prior-fit and normalized paragraph overlap screening. These are newly
verified publisher e-texts in CrispFolio (Hallberg), not independently
re-vocalized dense gold editions. The validation gate requires >=10 net
supplied internal fixes, positive gain on both new authors, and no loss in
exact marked words per author. **Fails:** only three net internal fixes.
No promotion regardless of external test results.

Additional evaluation-only controls: Cheikho's four Graeco-Arabic treatises
(anthology, not an author-disjoint claim), al-Farazdaq's poetry, 19th-century
Ḫayr al-Dīn al-Tūnisī, al-Jaṣṣāṣ, Qurʾān, al-Āǧurrī, the Brethren of Purity
and al-Maʿarrī. The internal policy loses one exact marked word on al-Jaṣṣāṣ;
the combined ending + internal policy also loses four on the Qurʾān and one
on al-Maʿarrī. These are post-calibration controls, not tuning inputs.
See exact source hashes, counts and per-arm metrics in
[internal-results.json](internal-results.json) and [input pins](internal-inputs.json).

## External SadeedDiac-25 (Tier B, evaluation only)

All 1,200 paragraphs, 51,701 reader words, 224,976 positions (173,275 internal),
no alignment or Q8 failures. 26 potentially overlapping paragraphs are
reported separately in the screened results. Strict reader metric includes
empty positions and ignores dagger-alif; it is not the leaderboard DER.
The unchanged Q8 WASM and model are byte-pinned, rerun on the same tokens.

| Arm | Strict exact words | Strict position errors | Internal errors |
|---|---:|---:|---:|
| Original Tashkeel Kitab | 38,641 | 17,248 (7.667%) | 6,894 |
| Crisp Tashkeel Prose | 38,670 | 17,208 (7.649%) | 6,889 |
| Q8 LSTM | 32,560 | 29,797 (13.245%) | 19,206 |
| Reporting-only | 38,826 | 16,741 (7.441%) | 6,889 |
| Frozen wide ending | 38,866 | 16,682 (7.415%) | 6,889 |
| Internal linear >=.95 | 38,829 | 16,738 (7.440%) | 6,886 |
| Internal lexical >=.95 | 38,825 | 16,739 (7.440%) | 6,887 |
| Internal calibrated | 38,830 | 16,736 (7.439%) | 6,884 |
| Combined calibrated | 38,870 | 16,677 (7.413%) | 6,884 |

The combined research diagnostic gains 229 exact words over Kitab, but
only four over the earlier wide ending. A post-fit error decomposition of
the frozen reporting prior attributes 5,678/6,889 internal errors to
same-shadda vowel substitutions, 673 to shadda disagreement, 295 to
missing marks, 237 to extra marks and 6 to other bundles. Final errors
total 9,852, of which 8,976 are comparable substitutions. More annotation
coverage and transferable whole-word/context modeling are higher ROI than
more narrowly calibrated exception rules. Do not select rules on this test.

## Speed and reproduction

Free Linux x64 Node v24.24.0 CPU: 2,006 calibration words, 4,859 eligible
internal positions, median 164.26 ms across five warm scans (12,212 words/s
for just the internal classifier, excluding font shaping, prior, ending
inference and loading). The speed sample ran concurrently with the evaluation,
so this is indicative rather than a dedicated throughput benchmark.

Use the same cached, checksum-verified model and dataset inputs described in
[morph.md](morph.md) and [hierarchical.md](hierarchical.md). Outputs must not
exist beforehand.

```sh
node --expose-gc internal_fit.mjs CACHE article.bin internal-model.json fit.json
node --expose-gc internal_eval.mjs CACHE article.bin internal-model.json fit.json dev.json morph-model.json sadeed.json report.json
node internal_speed.mjs article.bin internal-model.json dev.json speed.json
node internal_diagnose.mjs article.bin sadeed.json diagnostic.json
node --test test_internal.mjs
```

The versioned result combines the numeric report, speed and error budget;
no full corpus text is committed. Local non-build Node checks passed (34),
as did the two relevant real-model integration checks (article and case).
Dart SDK is unavailable here, so the build-dependent browser export suite
was not rerun. No new Actions job is required for an experiment that does
not change live assets. See the [rights review](internal-rights.md) for
CAMeL Treebank and CATT exclusions.
