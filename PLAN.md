# Plan

Open problems and planned work. Font README benchmark claims stay in `README.md`;
this file records what fails outside the benchmark sets.

## Arabic Unicode and edited e-texts

The [research results](https://github.com/CrispStrobe/crisp-diacritics/blob/8a0208bfdb16dbbaa413d4a5b3bfb23e2f9d57c2/experiments/arabic-context/publisher-evaluation.md) cover six publisher editions. [HarfBuzz reproduced all nine reports](https://github.com/CrispStrobe/crisp-diacritics/actions/runs/52013937453). Keeping the font's final reading when the model would remove it recovered 36 more supplied positions than ending-only correction, with 51 more substitutions. Treat these six books as regression controls.

| Priority | Work | Acceptance check |
|---|---|---|
| AR-HQ-3b | Bring the compact model and Unicode command to main. Protect partially pointed words, BOM, punctuation, joiners, spacing and mixed scripts. Reject conflicting paths and existing outputs. | Exercise actual Kitab and Prose fonts on scripture, poetry, modern prose and mixed passages. Verify a second pass and untouched originals. |
| AR-HQ-1 | Score further high-quality e-texts after fitting, starting with the two Maqāmāt collections and Mālik's Muwaṭṭaʾ. Coordinate acquisition with CrispFolio COR-03 and DIA-01. Prefer edited 11th–19th century fiqh, philosophy and theology. | Pin provenance, licence, byte count and hash per edition. Separate supplied marks, endings and internal vowels. Keep partial, mixed-genre and uncertain editions labeled. Exclude OCR and generated reference marks. Keep Tier B evaluation outside training. |
| AR-HQ-2 | Test a dedicated ending predictor and mask missing internal labels on partial sources. | Compare with frozen Prose, ending-only and non-deleting controls. Report per-work gains and regressions before considering default changes. |
| HE-HQ-1 | Test commentary-specific rules on unseen authors, including Ibn Tibbon and related philosophical prose. | Preserve Scripture, Mishnah and modern controls. Check the two ענין זה contexts separately. |
| GR-HQ-1 | Study pitch-only errors on independent editions. | Track supplied accents, punctuation, enclitics and bare-text accuracy separately. |

Keep training and downloads out of ordinary CI. Use one consolidated verification when possible. Keep the existing web and Dart defaults until independent evidence supports promotion.

### Implementation checkpoint

- [x] AR-HQ-3b. The [offline CLI](experiments/arabic-context/README.md) passed real-font export, source protection, round-trip and corruption checks. A browser regression test protects edits during a pending conversion.
- [x] AR-HQ-1. Three [fresh evaluation works](experiments/arabic-context/independent.md) were scored after training. Continue sourcing independently edited, densely pointed witnesses with documented human vocalization.
- [x] AR-HQ-2. Compared dedicated and split predictors with the retained-ending model. Keep the latter in the CLI. The masked variants recovered more individual marks but reduced whole-word agreement.
- [x] AR-HQ-4. [Selective substitutions](experiments/arabic-context/selective.md) preserve mark counts. Keep this arm experimental after a net loss of 36 word matches on six hadith samples.
- [x] AR-HQ-5. [Diagnosed repeated final-vowel errors](experiments/arabic-context/calibration.md) and tested a seven-work rule on 337 additional rows. It abstained throughout that reserve.
- [x] AR-HQ-6. [Compared fixed connecting-vowel policies](experiments/arabic-context/connecting.md) on al-Ṭūsī, Ibn Āǧurrūm, Van Dyck and separate Tashkeela controls. The narrower rule gained 58 matches on the additional groups. Keep defaults unchanged.
- [x] AR-HQ-7. [Replayed both segmentations](experiments/arabic-context/hadith-reader.md) on the original samples and reserve. Added opt-in article fitting and offline export with punctuation, attached conjunction, corruption and round-trip tests.
- [x] AR-HQ-8a. [Checked 24 additional prose inputs](experiments/arabic-context/prose-reader.md) with the frozen bundle. Reported punctuation, name and quotation cues, individual regressions and preservation. Ibn Qūlawayh gained ten matches on a familiar platform.
- [x] AR-HQ-9. [Scored seven Tafsir Center inputs](experiments/arabic-context/tafsir.md). The article trial gained outside explicit quotations but lost inside them against Kitab. Human vocalization provenance remains unresolved.
- [x] AR-HQ-10. [Compared quotation policies on fresh passages](experiments/arabic-context/quotation.md). Added opt-in offline export with line-local fallback and real-font tests. Delimiters are proxies for content type.
- [x] AR-HQ-11. [Checked six Nights volumes and six hadith collections](experiments/arabic-context/dialogue.md). Added opt-in bracket-only export. No labeled complete prefix on malformed lines justified changing the fallback.
- [x] AR-HQ-12a. [Scored Nahw prompts once across speakers](experiments/arabic-context/speech.md), excluded disputed positions and tested 1,200 generated quotation contexts. Fixed cross-page quotation leakage.
- [ ] AR-HQ-12b. Seek dialogue with human-labeled character turns and nested spans. Nahw identifies recording speakers only. Keep the unmatched-pair fallback.
- [x] AR-HQ-13. [Separated prompt endings from connected positions](experiments/arabic-context/speech.md#where-the-final-vowel-errors-occur). Only ten prompt endings had agreed marks. Recorded strict and placement-tolerant scores and added optional on-alif export.
- [x] AR-HQ-14. [Confirmed excess final kasra](experiments/arabic-context/kasra.md) across eleven inputs. Tested neighboring words, word-only evidence and predictor agreement. No default change. Text boundaries do not establish acoustic pauses.
- [x] AR-HQ-15. [Compared kasra precision and recall](experiments/arabic-context/kasra-context.md) across eleven inputs with one vote per distinct triple. The reversal survives weighting and concentrates around name markers.
- [x] AR-HQ-16. [Name-chain trial](experiments/arabic-context/chain.md) gained 252 whole words without losses across 13,145 marked words. Available offline via restore-chain.
- [x] AR-HQ-17. [Broader name-chain controls](experiments/arabic-context/chain-controls.md) across 105 inputs. Unseen pairs retain gains after weighting. Three spoiled endings concentrate in the preposition branch. The opt-in restore-chain-reporting mode gained ten whole words with no losses in a fresh reserve. Keep the existing defaults.
- [x] AR-HQ-18. [Compound reporting-name trial](experiments/arabic-context/compound.md). On fresh targeted controls, four plus four whole-word gains and one loss; on six newly mirrored witnesses, 162 gains and one loss in a separate targeted reserve. Keep the candidate evaluation-only and أبو-family heads unchanged.
- [ ] AR-HQ-19. Six additional Tashkeela witnesses are mirrored in CrispFolio (1.405 million words, immutable HF pins). Reporting-only gained 66 matches with no observed losses on 69,035 marked words in representative samples. Tier B is evaluation-only and the edition/marking provenance remains unresolved. Continue seeking independently human-edited legal or philosophical prose, especially 11th–19th century, in coordination with CrispFolio DIA-01 and COR-03. No OCR or generated marking as gold.
- [x] AR-HQ-20a. [Learned contextual ending classifier](experiments/arabic-context/case.md): 28,424 observed comparable labels from two Tier A authors, two calibration authors, 33 source-family test inputs. Character affix backoff wins calibration. 429 net exact-word gains over reporting-only (370 in seven Hadith API collections); 682 net supplied final gains. Compact 124 KB bundle with real offline export checks. Preserve defaults because some legal and scripture witnesses regress. Explicit hadith experiment only.
- [x] AR-HQ-20b. [Character encoder and author-weighted fit](experiments/arabic-context/neural.md): 44,791 observed endings, six Tier A fitting authors, four observed calibration authors, 33 evidence-bearing reserve inputs (171,177 marked words). The high-confidence neural diagnostic gains 408 whole-word matches over reporting-only with 18 spoiled supplied endings, vs 486 gains and 298 spoils for the previous case model on the same reserve. The 80% precision / 25 known edits / no calibration-author loss gate rejects every new policy. No promotion.
- [x] AR-HQ-20c. [Wider character/morphology encoder and transition calibration](experiments/arabic-context/morph.md). Matched fit of 55,809 endings from eight Tier A authors, separate calibration and validation authors, 23 evidence-bearing test inputs (81,690 marked words). Transition calibration reaches 90.6% precision on validation but regresses one author; the test also loses four Quran word matches. Agreement diagnostic gains 138 matches over reporting-only with 12 spoiled endings. Q8 tested on a paired subsample. Keep defaults unchanged.
- [x] AR-HQ-20d. [Hierarchical abstention and SadeedDiac-25](experiments/arabic-context/hierarchical.md): four cross-author/family-supported agreement rules, 258/278 calibration precision, but only one known edit on five new validation authors. No promotion. Full 1,200-paragraph Tier B benchmark: 51,701 aligned reader words, wide model +225 exact vs Kitab; Q8 substantially trails both fonts. Explicitly report strict and supplied-only errors and normalized overlap screen.
- [x] AR-HQ-20e. [Masked internal-vowel residual](experiments/arabic-context/internal.md): 85,637 observed comparable Tier A labels, 21 fitting works, eight authors. Calibration 315/327 fixed, but two new validation authors gain only three supplied internal matches (60,362 words). Gate fails; no promotion. On all Sadeed paragraphs the combined model reaches 38,870 exact / 51,701, only four above frozen wide-ending. Report error budget and speed.
- [x] AR-HQ-20f. Three Hallberg editions and 15 original DCGAS Tier B TEI witnesses now independently byte-verified on HF (DCGAS revision `7780b56659e0eac7a17d02d2bcab84089e188b96`, 255,645 reader-counted Arabic words), pinned in CrispFolio optional reader collection with coverage and rebuild safeguards. CAMeL Treebank and CATT data excluded pending redistribution rights.
- [x] AR-HQ-20g. [Shared masked word/context encoder and dense commentary review](experiments/arabic-context/sequence.md): 121,341 comparable labels, ten Tier A authors, 23,447 parameters. Across three new held-out sources (71,303 words), previous combined +37 exact vs reporting; sequence .95 +2, no transition passes calibration, Sadeed below earlier combined. No promotion. Identify 78 exact human-review verse/span anchors, including 29 outside explicit brackets; unknown blanks remain unknown.
- [ ] AR-HQ-20h. Adjudicate review anchors and source editions before treating blanks as negatives; prioritize independently edited prose/grammar/fiqh beyond commentary with embedded quotations. Use the 4,030 dense outside-bracket candidate spans only after review, not as verified quotation-free gold. Train a compact whole-word joint decoder or contextual character sequence model on separately cleared dense authors; compare against current combined candidate and unmatched word error budget. Require independent new author/publisher validation, no per-domain regression, and no tune on existing external tests.
- [x] AR-HQ-20h1. [Dense publisher-edited joint-mark trial](experiments/arabic-context/dense.md): nine edition-checked Hallberg texts (131,964 words; six dense modern translations) and 15 separate CC-BY Global ASP stories. 94,023 capped labels, 23,967 parameters. Raw joint .95 reaches 38,893/51,701 Sadeed exact words, +23 over previous combined, but individual domains regress and the calibrated policy is empty. No production promotion. All nine independently byte-verified at HF `8346d7ae9212e6d7517a0836b02aa7cea7e69278` (audit, catalogue and manifest checked); CrispFolio reader pins and coverage merged at `82d37ea8f01267f4c1d1ac85348d964149b0820d`.
- [x] AR-HQ-20h2. [Pooled classical/dense and scholarly TEI trial](experiments/arabic-context/pooled.md): 112,099 capped mark labels, eleven groups, 23,967 parameters. Four HumaReC trilingual letters and paired CERES Arabic/English logic edition, 14 local texts, 300,483 bytes; five Arabic evaluation-only inputs. Raw joint .95 regresses on full Sadeed to 34,623/51,701 exact (9.9704% strict position errors). Sparse-mark-conditioned calibration can admit biased blank insertions; added conservative deployment preflight. No promotion.
- [x] AR-HQ-20h3. CrispFolio scholarly TEI publication run `52360655890` passed. Independently verified all 14 HF payloads, catalogue/manifest/audit at `28c0237b6077a7f6321ed44fddd5b1fbfd0e802a`, five Arabic coverage measurements (10,316 reader words, 1,560 marked) and Dart original references. Reader merge `77328754058523661b7e483031f76ef0972d704e` with no duplicate CI.
- [x] AR-HQ-20h4. [Observed-mark KEEP/replacement residual](experiments/arabic-context/residual.md): 90,853 capped labels, 25,055 parameters; frozen prior edits protected, no blank prediction or insertion. Separate medial/final sampling and calibration with shared encoder. One nonblank final transition qualifies preflight (39 fixes, 3 spoiled, 6 unknown in calibration) but independent tests regress: Sadeed 38,869/51,701 selected vs 38,870 previous combined, Fadel and three classical controls regress; no promotion.
- [ ] AR-HQ-20h5. Acquire human-reviewed true absent-mark labels on independently licensed prose, grammar, fiqh and philosophical works; adjudicate the actual incorrect predictions versus correct positions, then compare separate heads with shared encoder under author-blocked calibration. Prefer new fully annotated editorial prose, not generated marks, sparse blanks, repeated children's speech prompts or pausal-only final annotations. Posegay/Arrant CC BY vocalized Judaeo-Arabic edition: born-digital PDF logical RTL glyph stream recoverable with PyMuPDF texttrace, but validate table boundaries, spacing, brackets and original glyphs before publication; exclude third-party Bible translations and evaluate in a separate Judaeo-Arabic script track. Investigate PGP documentary transcription rights by editor, Tarsian rights clarification and Maqraah/Nahwi edition grants. Do not tune against Sadeed or current held-out scholarly tests.
- [x] AR-HQ-20h6. [Vetera Novis Greek reader stress test](experiments/greek-vetera-commentaries.json): 20 editions, 101,435 scored words, 34,991 retained-mark/missing-pitch words; 6.102→6.106 88.98%→92.77% there, 95.51%→95.59% bare, no per-work declines and zero supplied conflicts on 44,026. Corrected First1K editions may overlap existing data; not independent gold, no training or production font changes. CrispFolio 20 pairs locally verified; single HF publication run 52369181593 pending, reader pin after byte readback.
- [ ] AR-HQ-20i. Seek edition/transcriber-specific grants for Maqraah marked classical primers (especially al-Waraqāt) and The Nahwi 1852 Perowne Arabic Āǧurrūmiyya transcription; qualify Sanadset underlying source rights and marking provenance. Use additional independently edited Arabic legal/grammatical/philosophical prose to balance publisher/translator clusters. Adjudicate long-vowel blanks, shadda combinations and unknowns before training a contextual sequence decoder. Reserve entire editorial families for calibration and untouched test; require evidence per transition and non-regression for each domain. Never tune on Sadeed/WikiNewsTruth or substitute scan/OCR/generated pointing.
- [ ] AR-HQ-21. Audit direct grammatical e-text witnesses against exact editions and contributors. Qaṭr al-nadā is byte-verified, revision-pinned and merged in CrispFolio (3,940 words, Tier B and evaluation only); the frozen case model gains four supplied final matches with four spoiled endings on the separate check. Continue acquiring documented editions and defer scan-only Mukhtaṣar Ḫalīl and Matn Abī Šuǧāʿ. Digital Rāwī's Calcutta II and Aghānī have LLM-assisted marking and unclear redistribution access; don't import as gold.
- [ ] AR-HQ-8b. Seek a different publisher with documented human vocalization, especially pointed tafsīr. Verify attribution and independent editing before treating these as reference readings. Keep the trial opt-in.
- [ ] Next, separate confirmed empty positions from unknown positions, calibrate decisions on development authors and test on another publisher. Keep prefaces, poetry, quotations and prose separately labeled. Keep the Dart default separate from the Arabic playground selection.
- [x] 2026-12-28 audit & branch integration: merged `origin/fonts/hebrew-inyan-audit` (`--inyan-trial-dir` + 13-edition `ענין זה` audit + unit test); relocated the prepended Arabic pooled/residual and Vetera Novis Greek stress-panel logs out of the `README.md` intro into their matching benchmark sections; normalized horizontal spacing / RLM before `exportUnicode()` in `web/arabic.js` while keeping original separators via `preserveSource()` so exported Arabic prose retains cross-word GSUB rules matching the live preview; added Copy/Save buttons and `#prose`/`#verse` `hashchange` sync to `web/arabic.html`; extended `scripts/build-site.mjs` strict CSP verification to all HTML pages (`index.html`, `arabic.html`, `about.html`); updated `web/theme.js` toggle labels, disabled `#review` on empty drafts, exposed `benchmark_greek_intact.json` in Greek data links, added `.venv` Python fallback in `experiments/arabic-context/font_model.mjs`, and added Playwright + Dart CLI regression tests.
- [x] 2026-12-28 releases & parity: promoted **Niqqud Noto 2.008** (removed `זה` from the two `ענין`/`בענין` construct overrides while keeping all 6 noun overrides; 8 paired CC0 commentaries `2.006→2.008` improved to `+193 / -6` net `+187`, `2.007→2.008` `+21 / -2` net `+19`; 86 Sefaria works `+129 / 0` regressions across 5 unseen works; WLC `23,213/23,213` and 18 Mishnah tractates unchanged); promoted **Polytonic Gentium 6.107** (added `ss08` frozen word-boundary lookahead scoped strictly to single-letter `η`/`Η` next-bigrams, Pass 5B-0 enclitic protection, and Pass 5B-1 syntactic grave flip; 40 intact editions keep `144` guarded changes with `0` marked-word changes and `0` regressions vs `6.104`; masked `τοῦ` stays `3,249/3,249`; masked single-capital control jumped `24/60 → 58/60` (+34, 96.67%); default mode 100% identical across all 10 paired works and 57 works); diagnosed the 14 default Greek losses (all 6 `ἆρ’` losses are non-initial inferential `ἄρʼ`; all 8 `ᾖ` losses follow modal `ἂν` rather than `ἐὰν`); added Strip marks, Undo, Share link (`#prose?...` / `#verse?...`), and Unicode inspector dialog to `web/arabic.html`; added `--rules <path>` to `dart/bin/crisp_diacritics.dart`; pruned 6 merged/superseded remote branches; added offline fail-closed review workbench `experiments/arabic-context/adjudicate_review.mjs` for the 78 pinned AR-HQ-20h5 anchors.
- [x] 2026-12-29 Arabic studio parity & diagnostics: extended `web/unicode.js` `compareMarks()` to Arabic (ignoring recitation signs, preserving hamza/madda and canonical shadda+vowel order); added on-screen Arabic letter/tashkeel keyboard, local **Check marks** accuracy modal, **Embed CSS** generator, `#draft`↔`#reading` scroll sync, and neural-copy action to `web/arabic.html` + `web/arabic.js`; updated `dart/CHANGELOG.md` for `2.008`/`6.107`/`--rules`; confirmed on paired Greek works that `ἆρ’` is 34/0 at sentence start and 8/6 mid-sentence, `ἂν ᾖ` is 16/8 net positive, Dexippus intact changes are lowercase numeral headings (`α.`, `ιδ.`, etc.), and top Hebrew *Duties of the Heart* mismatches are editorial `מָה`/`מַה` variants plus modern-prior homographs (`מְעַנְיֵן`, `הִבְחִינָה`).
- [x] 2026-12-29 Arabic Review additions & Dart CLI spans: extended `web/unicode.js` `reviewAdditions()` to Arabic and added word-by-word **Review additions** (`#review`, `#suggestions`, `#save-dialog`) to `web/arabic.html` + `web/arabic.js`; added **Select all** and **Clear** controls to Review additions across Hebrew, Ancient Greek, and Arabic; added `--strip-only <kinds>` and `--changes` (JSON `TextChange` spans) to `dart/bin/crisp_diacritics.dart` with Node, Playwright, and Dart CLI test coverage.
- [x] 2026-12-29 Beta Code, Arabic selective strip & local `.txt` import:
  - Added zero-dependency `web/beta.js` (`betaCodeToGreek`, `greekToBetaCode`, `hasBetaCode`) matching `dart/lib/src/beta_code.dart`, added **Beta → Greek** (`#from-beta`, with single-step Undo) to the Ancient Greek playground, and packaged it in `scripts/build-site.mjs` with Node unit tests (`tests/beta.test.mjs`).
  - Added selective mark stripping (`#remove-some`: `Vowels only` / `Recitation signs only`) alongside `#strip-marks` in `web/arabic.html` + `web/arabic.js`.
  - Added on-device **Open `.txt`** (`#open-file` / `#file-input`, 50,000-char guard, BOM/CRLF cleanup, single-step Undo, zero network calls) to both `web/index.html` and `web/arabic.html` with Playwright E2E and 320px zero-overflow coverage.
- [x] 2026-12-29 Greek Copy Beta Code, drag-and-drop `.txt` & Arabic sample picker: added **Copy Beta Code** (`#copy-beta`) to Greek Export/Review modals in `web/index.html` + `web/app.js`; added drag-and-drop `.txt` loading (`.surface.dropping` CSS highlight, zero inline styles) to both playgrounds; added curated Prose & Verse sample picker (`#arabic-sample`, including `عن أبان بن`, partial editorial, vowelled Check marks, and 3-line Muʿallaqa rawī samples) to `web/arabic.html` + `web/arabic.js`.
- [x] 2026-12-29 CI file-load race fix, Dart CLI `-i`/`-o` UTF-8 I/O & README sync:
  - Fixed async `file.text()` race after `set_input_files()` in `tests/test_site.py` (which caused GitHub Pages CI run `52533211709` to fail on line 169) by awaiting the loaded status/notice before asserting editor contents.
  - Added `-i`/`--input <path>` and `-o`/`--output <path>` UTF-8 file I/O flags (with BOM stripping and fail-closed checks against missing inputs, same input/output path, and conflicting positional args) to `dart/bin/crisp_diacritics.dart` + `dart/test/cli_test.dart`.
  - Updated `README.md` Section 4 and Dart docs (`dart/README.md`, `dart/CHANGELOG.md`) to reflect Arabic Review/Check/Strip/samples, Greek Beta Code conversion/export, local `.txt` open/drop, and the new Dart CLI flags.
- [x] 2026-12-29 v0.3.0 release, lazy Latin → Arabic, AR-HQ-20h5 workbench & arud audit:
  - Exposed `LatinToArabic` lazily via `web/export.dart`, `web/export-worker.js`, `web/export.js`, `web/export-build.mjs` (`arabic_words.xz`), and added **Latin → Arabic** (`#from-latin`) + Arabizi sample to `web/arabic.html` + `web/arabic.js` with Node (`tests/export.test.mjs`) and Playwright E2E coverage.
  - Added offline fail-closed browser adjudication workbench `experiments/arabic-context/adjudicate_workbench.html` (SHA-256 span verification, keyboard shortcuts, JSON export verified against `adjudicate_review.mjs validate`) to unblock human review of the 78 AR-HQ-20h5 anchors.
  - Audited the 97 `arud/misses.json` misses (49/97 in didactic *rajaz* poems, cadence `first_dead_bit` concentrated in positions 13–19) and documented the breakdown in `arud/README.md`.
  - Bumped `dart/pubspec.yaml` and `dart/CHANGELOG.md` to `0.3.0` for tagged GitHub Release `v0.3.0` and downstream `CrispFolio` pin sync.
- [x] 2026-12-29 Dart CLI `--check`/`--json`, Arabic Read/print/Copy, native `arud` & workbench E2E:
  - Added `--check` and `--json` offline word-accuracy evaluator to `dart/bin/crisp_diacritics.dart` (ignoring cantillation/meteg, Greek quantity, and Arabic recitation signs) with unit tests in `dart/test/cli_test.dart`.
  - Added **Copy original** (`#copy-draft`), **Read** view toggle (`#read-toggle` / `.surface.reading-only`), and `@media print` stylesheet to `web/arabic.html`, `web/arabic.css`, and `web/arabic.js`.
  - Added native C++17 `crisp-arud` regression suite (`tests/test_arud_cli.py`) and end-to-end Playwright SHA-256 + `adjudicate_review.mjs validate` test for `experiments/arabic-context/adjudicate_workbench.html`.
- [x] 2026-12-30 Audit fixes, CI coverage & Dart CLI Greek pitch-only check:
  - Fix mislabeled `"al-Mutanabbī · Basīṭ"` sample in `web/arabic.js` (replace *al-Ṭawīl* line with canonical *al-Basīṭ* `الْخَيْلُ وَاللَّيْلُ وَالْبَيْدَاءُ تَعْرِفُنِي...`), hide `#keyboard-toggle` when Arabic Read mode is active, and strip Arabic recitation signs before `exportUnicode()` in `#check-marks` so words carrying Quranic recitation signs are scored accurately.
  - Wire `experiments/arabic-context/test_adjudicate_review.mjs` into `tests/arabic-context.test.mjs` so GitHub Actions CI (`node --test tests/*.test.mjs`) executes it on every PR and push.
  - Add `--pitch-only` (Greek pitch-accent-only evaluation with `--check`/`--json` for GR-HQ-1 parity) and `-V`/`--version` to `dart/bin/crisp_diacritics.dart`, plus standalone recitation-letter alignment hardening (`U+06E5`/`U+06E6`) in `--check`.
  - Cover all fixes and flags with Playwright E2E, Node, and Dart CLI regression tests and update `dart/README.md` / `dart/CHANGELOG.md`.
- [x] 2026-12-31 Audit `7385acb` (`latin_marks.dart`), unblock Pages CI & complete reversible Latin macron API:
  - Fix CI run `52915818413` formatting failure in `dart/test/latin_marks_test.dart` and sort `dart/lib/crisp_diacritics.dart` exports.
  - Harden `dart/lib/src/latin_marks.dart`: hoist `_combining` RegExp, include offending span offsets in `ArgumentError` messages, and add `reverseLatinMarkChanges`, `latinMacronRemovals`, and `withoutLatinMacrons` (stripping only Latin macrons while preserving accents, breves, Greek macrons, and non-Latin scripts).
  - Expand `dart/test/latin_marks_test.dart` across all 12 Latin vowels (`aeiouyAEIOUY`), invalid/out-of-order/negative/multi-unit spans, combining macron/breve guards, reversal round-trips, and selective stripping; update `dart/README.md` and `dart/CHANGELOG.md`.
  - Re-run all Dart, build/CSP, Node, Python/HarfBuzz/`crisp-arud`, and Playwright suites and confirm GitHub Pages CI returns to green (run `52988776124` passed).

### Active lane claims (2026-12-31)

| Lane | Owner / Scope | Files | Status |
|---|---|---|---|
| `GR-GUARD-1` | Greek unseen-work evaluation of clause-initial `ἆρ’` and modal `ἂν ᾖ` guards across `data/defaults/`, `data/greek-readers/`, `data/greek-works/`, `data/greek-tei/`, Perseus/PROIEL tests, and SBLGNT | `scripts/eval_greek_guards.py`, `tests/test_greek_guards.py`, `experiments/greek-guards/report.{json,md}` (defaults kept at `6.107`) | `done` |
| `CD-LATIN-031` | CLI Latin macron stripping (`latin --strip`, `--changes`, `-i`/`-o`) via `withoutLatinMacrons` / `latinMacronRemovals` and `crisp_diacritics` `0.3.1` release prep | `dart/bin/crisp_diacritics.dart`, `dart/test/cli_test.dart`, `dart/pubspec.yaml`, `dart/README.md`, `dart/CHANGELOG.md` | `done` |
| `GR-GUARD-2` | Scoped `ἂν ᾖ` guard study trained strictly on `greek_perseus_train.txt` and evaluated with HarfBuzz against `6.107` on held-out `greek_perseus_test.txt`, `greek-readers`, `greek-works`, `greek-tei`, UD tests, SBLGNT, and `ss08` intact controls — promoted as **Polytonic Gentium 6.108** | `scripts/build_greek_font.py`, `scripts/font_metadata.py`, `scripts/corpora.mjs`, `scripts/check_candidates.py`, `scripts/eval_greek_guards.py`, `dist/PolytonicGentium.{ttf,woff2}`, `dist/benchmark_greek_*.json`, `dist/benchmark_defaults.json`, `dart/lib/assets/greek.cdr`, `experiments/greek-guards/report.{json,md}`, `tests/test_greek_context.py`, `dart/test/diacritizer_test.dart` | `done` |
| `GR-HQ-1` | Pitch-only error taxonomy on independent Greek editions (`greek_tei`, `greek_readers_20`, `paired_10`, `ud_tests`) separating supplied-mark conflicts, acute/grave, enclitics, punctuation boundaries, pitch kind, missing/spurious pitch, wrong syllable, and bare-text accuracy | `scripts/eval_greek_pitch_errors.py`, `tests/test_greek_pitch_errors.py`, `experiments/greek-pitch/report.{json,md}` | `done` |
| `DOCS-SYNC-032` | Refresh `.md` docs (`README.md`, `PLAN.md`, `dart/README.md`, `dart/CHANGELOG.md`, `experiments/hebrew-inyan/README.md`, `experiments/arabic-context/README.md`, and `CrispFolio` `README.md` / `docs/HISTORY.md`) and cut `crisp_diacritics 0.3.2` for `6.108` `greek.cdr` | `README.md`, `PLAN.md`, `dart/{pubspec.yaml,README.md,CHANGELOG.md,bin/crisp_diacritics.dart,test/cli_test.dart}`, `experiments/*/README.md` | `done` |
| `GR-HQ-2` | Fix partial-word pitch-restoration gaps diagnosed by `GR-HQ-1` using obligatory Ancient Greek phonological rules — promoted as **Polytonic Gentium 6.109** (`fdbe3e31...`) and `crisp_diacritics 0.3.3`: (1) `οὔ` before punctuation (Smyth §180a) and existential `ἔστι(ν)` after `εἰ`/`καί`/`ὡς` alongside `οὐκ` in `typed_guard` (Smyth §187b), (2) proclitic acute (`εἰ`, `οὐ`, `ὡς`, `ἐν`, `εἰς`, `ὁ`, `ἡ`, `οἱ`, `αἱ`) before unaccented enclitics (`Pass 4C-2`, Smyth §183e, using `MultipleSubst` + `Pass 5C` restore ligation for exact HarfBuzz/Dart/`ss02` parity), (3) disyllabic enclitic `ἐστί(ν)`/`εἰσί(ν)` accent retention after paroxytones (`Pass 4D`, Smyth §183c), and (4) circumflex/precomposed-accent recognition in `Pass 5B-0` (`asks_la`) | `scripts/build_greek_font.py`, `scripts/font_metadata.py`, `scripts/corpora.mjs`, `dist/PolytonicGentium.{ttf,woff2}`, `dist/benchmark_greek*.json`, `dist/benchmark_defaults.json`, `dart/lib/assets/greek.cdr`, `dart/{pubspec.yaml,CHANGELOG.md,bin/crisp_diacritics.dart,test/*}`, `experiments/greek-pitch/report.{json,md}`, `tests/{test_greek_context.py,test_site.py}` | `done` |
| `GR-HQ-3` | Train-only (`greek_perseus_train.txt`) study and gated promotion of the next obligatory partial-word & syntactic Greek pitch rules — promoted as **Polytonic Gentium 6.110** (`390e8b31...`) and `crisp_diacritics 0.3.4`: (1) orthotone `ἔστι(ν)` triggers (capitalized `Ἔστι(ν)`, clause-starting punctuation, elided `ἀλλ’`/`οὐδ’`/`οὔτ’`), (2) exact-boundary relative `ὃ`/`ὅ` and `οἳ`/`αἳ` rules (`Pass 4C-1` using `MultipleSubst` + `Pass 5C` acute/grave ligation for exact HarfBuzz/Dart/`ss02`/`ss06`/`ss08` parity), and (3) targeted `Pass 5B-0` space restoration before circumflexes (`πῶς`, `νῦν`, `σοῦ`, `τινῶν`), orthotone `ἔστι(ν)`, and non-chain `σέ`/`σοί` so preceding oxytones flip to grave without disturbing ambiguous `τί`/`τίς`/`πότε` | `scripts/build_greek_font.py`, `scripts/font_metadata.py`, `scripts/corpora.mjs`, `dist/PolytonicGentium.{ttf,woff2}`, `dist/benchmark_greek*.json`, `dist/benchmark_defaults.json`, `dart/lib/assets/greek.cdr`, `dart/{pubspec.yaml,CHANGELOG.md,bin/crisp_diacritics.dart,test/*}`, `experiments/greek-pitch/report.{json,md}`, `tests/{test_greek_context.py,test_site.py,corpora.test.mjs}` | `done` |
| `HEB-HQ-1` | Hebrew niqqud error taxonomy and contextual homograph audit under **Niqqud Noto 2.008** across 8 CC0 Sefaria commentaries (`data/defaults/*.json`) and held-out classical, modern, and Dicta test sets (`data/hebrew_*_test.txt`), separating dagesh-only, shin/sin-only, kamatz/patach, tzere/segol, proclitic-prefix, final-suffix, missing-niqqud, stem/homograph, and `ss03` OOV vs in-vocabulary errors | `scripts/eval_hebrew_errors.py`, `tests/test_hebrew_errors.py`, `experiments/hebrew-errors/report.{json,md}`, `README.md`, `PLAN.md` | `done` |
| `HEB-HQ-2` | Diagnose and fix high-ROI Hebrew niqqud bugs surfaced by `HEB-HQ-1` — promoted as **Niqqud Noto 2.009** (`02ec713b...`) and `crisp_diacritics 0.3.5`: (1) `Pass 4H` phonological holam (`U+05B9`) restoration before shin dot (`U+05C1`) on non-mater consonants (`flags=0`, fixing 48 literary-coalescence forms including `משה`, `במשה`, `שלש`, `בשלשה`, `לשלשה`, `השלשים`, `לרכש`, `יכבש` while preserving manual marks, abbreviations, and `ss01`–`ss06`), and (2) 10 zero-conflict rabbinic commentary collocations in `rabbinic_rules()` (`והוא`/`דרך אמרו` → `אָמְרוֹ`, `דרך אמרם`/`אמרם זכרונם` → `אָמְרָם`, `למה הצרך`/`הצרך לומר/לכתוב/לפרש/להזכיר/להביא` → `הֻצְרַךְ`, `הערב רב` → `הָעֵרֶב`, `מאמר הכתוב/חכמים/רבותינו/החכם` → `מַאֲמַר`, `עון העגל` → `עֲוֹן`, `הוה ליה` → `הֲוָה`, `הדא הוא` → `הֲדָא`, `ועין מה/שם` → `וְעַיֵּן`, plus 5 `לְשׁוֹן` construct nouns) | `scripts/{build_hebrew_font.py,font_metadata.py,check_candidates.py}`, `dist/NiqqudNoto.{ttf,woff2}`, `dist/benchmark_{hebrew,hebrew_works,mishnah,defaults}.json`, `dart/lib/assets/hebrew.cdr`, `dart/{pubspec.yaml,CHANGELOG.md,bin/crisp_diacritics.dart,test/*}`, `experiments/hebrew-errors/report.{json,md}`, `tests/test_hebrew_features.py`, `web/app.js` | `done` |
| `HEB-HQ-3` | Audit next-wave Hebrew rabbinic/commentary collocations strictly against WLC and training corpora — promoted as **Niqqud Noto 2.010** (`4c6c4fea...`) and `crisp_diacritics 0.3.6`: extended `rabbinic_rules()` with 14 zero-conflict collocation families (`מפרשים`, `בעיני`, `קאי`, `כמבאר`, `פרש`, `דקדק`/`ודקדק`, `ספר`/`וספר`, `משמע`, `שכר`, `כפל`, `היינו`, `דרש`, `אמרו`, plus unambiguous `לשון`/`ענין`/`בענין` construct nouns; excluded 11 training-conflicting candidates) | `scripts/{build_hebrew_font.py,font_metadata.py,check_candidates.py}`, `dist/NiqqudNoto.{ttf,woff2}`, `dist/benchmark_{hebrew,hebrew_works,mishnah,defaults}.json`, `dart/lib/assets/hebrew.cdr`, `dart/{pubspec.yaml,CHANGELOG.md,bin/crisp_diacritics.dart,test/*}`, `experiments/hebrew-errors/report.{json,md}`, `tests/test_hebrew_features.py`, `web/app.js` | `done` |
| `GR-HQ-4` | Train-only (`data/greek_perseus_train.txt`) study and gated promotion of the next high-ROI Ancient Greek pitch-recovery & syntactic rules — promoted as **Polytonic Gentium 6.111** (`e4e136cb…`) and `crisp_diacritics 0.3.7`: (1) `Pass 4B-2` word-final iota-subscript acute → circumflex (Smyth §214/§216, `99.9%+` on train, running before `Pass 4C`), (2) 11 retained-mark `typed_guard` forms (`99.4%–100.0%` on train, generalized for multi-mark words: `ὧν`, `αὕτη`, `αὐτή`, `ταὐτά`, `ἕξ`, `ἥδε`, `αὐταί`, `ἑκάστη`, `ὁρᾷ`, `ἐᾷ`, `μιᾷ`), (3) `εἶ` before strong punctuation (`. ; ; · · ! ?`, `99.1%` on train, guarded against scholarly ellipses `..`), (4) `Pass 4D` Smyth §187c elision retention (`apostrophe` + `ἐστι(ν)`/`εἰσι(ν)`), and (5) uppercase-start interrogative `Τί`/`Τίς`/`Τίνα` (`96.3%–100.0%` on train); rejected low-precision candidates (`ὁτὲ μὲν`/`δὲ`, `Ἆρα`, `εἶ,` before comma, enclitic + `ἐστι(ν)`) | `scripts/{build_greek_font.py,font_metadata.py,corpora.mjs,check_candidates.py}`, `dist/PolytonicGentium.{ttf,woff2}`, `dist/benchmark_greek*.json`, `dist/benchmark_defaults.json`, `dart/lib/assets/greek.cdr`, `dart/{pubspec.yaml,CHANGELOG.md,bin/crisp_diacritics.dart,test/*}`, `experiments/greek-pitch/report.{json,md}`, `tests/*`, `web/app.js` | `done` |
| `GR-HQ-5` | Train-only (`data/greek_perseus_train.txt`) Smyth §163/§176 long-final `-ᾳ`/`-ῃ`/`-ῳ` law of limitation — promoted as **Polytonic Gentium 6.112** (`de0d0dbc…`) and `crisp_diacritics 0.3.8`: (1) `Pass 4B-2b` penult circumflex → acute before `-ᾳ`/`-ῃ`/`-ῳ` (`149,459/149,461` = `99.999%` on train), (2) `Pass 4B-2c` antepenult → penult acute shift before `-ᾳ`/`-ῃ`/`-ῳ` (`99.9%+` on train, preserving Attic `-εῳ` such as `Μενέλεῳ`/`ἵλεῳ` and `Ἅιδᾳ`/`Ἅιδῃ`), (3) `Pass 5A` initial-diphthong double-breathing guard (`οἱῳ → οἵῳ`), and (4) 13 train-verified retained-mark `typed_guard` forms (`ὤν`, `ᾇ`, `οὖς`, `ἥπερ`, `ἤπερ`, `οὐδεμιᾷ`, `μηδεμιᾷ`, `πάϊς`, `ἐρεῖς`, `ἑήν`, `πρῴ`, `εἰδῇ`, `παιδιᾷ`, with `πρῴ` guard in `Pass 4B-2a`) | `scripts/{build_greek_font.py,font_metadata.py,corpora.mjs,check_candidates.py}`, `dist/PolytonicGentium.{ttf,woff2}`, `dist/benchmark_greek*.json`, `dist/benchmark_defaults.json`, `dart/lib/assets/greek.cdr`, `dart/{pubspec.yaml,CHANGELOG.md,bin/crisp_diacritics.dart,test/*}`, `experiments/greek-pitch/report.{json,md}`, `tests/*`, `web/app.js` | `done` |
| `GR-HQ-6` | Train-only (`data/greek_perseus_train.txt`) conflicting-breathing/iota-subscript/diaeresis bigram-hijack protection in `typed_guard` + `Pass 4B-2` earlier-accent & Smyth §183a paroxytone-enclitic fixes — promoted as **Polytonic Gentium 6.113** (`691f3e07…`) and `crisp_diacritics 0.3.9`: (1) restored `DM[ρ]` to class `1` in `Pass 4B-2a` with a dedicated 1-rule post-pass `πρῴ`/`Πρῴ` acute-restore rule, (2) ran `Pass 4B-2b`/`4B-2c` before `Pass 4B-2a` and added `Pass 4B-2d` dropping stale final enclitic-throwback acute on `-ᾳ`/`-ῃ`/`-ῳ` after a penult acute (`Smyth §183a`, fixing `ἑτερᾳ τε → ἑτέρᾳ τε` and `ἐνεργειᾳ ἐστιν → ἐνεργείᾳ ἐστιν`), and (3) added 40 train-verified (`99.7%–100.0%` purity) conflicting-breathing/subscript/diaeresis forms to `typed_guard` (`εἷς`, `οὕς`, `ἑνί`, `ἠδέ`, `οἵδε`, `αἵδε`, `ὅδε`, `αὗται`, `αὐτῇ`, `αὑτῇ`, `κᾆτ`, `κᾆτα`, `ἐρωτᾷ`, `ἐρωτᾷς`, `ἀπαντᾷ`, `ἕκτος`, `ἐπαίνῳ`, `αἴρει`, `αἴρειν`, `αἱρεῖ`, `αἱρεῖν`, `αἱροῦσι`, `αἱροῦσιν`, `ἡδεῖς`, `εὑρεθῇ`, `ἀπόρῳ`, `ἀδίκῳ`, `ὅρῳ`, `ὄκνῳ`, `ἐᾷς`, `ἐᾷν`, `ἀφέλῃς`, `ἀφέλῃ`, `ἀξίῳ`, `ἑῇ`, `ἱστῷ`, `ἱκανῷ`, `ἐΰ`, `ἐύ`, `υἱέϊ`) | `scripts/{build_greek_font.py,font_metadata.py,corpora.mjs,check_candidates.py}`, `dist/PolytonicGentium.{ttf,woff2}`, `dist/benchmark_greek*.json`, `dist/benchmark_defaults.json`, `dart/lib/assets/greek.cdr`, `dart/{pubspec.yaml,CHANGELOG.md,bin/crisp_diacritics.dart,test/*}`, `experiments/greek-pitch/report.{json,md}`, `tests/*`, `web/app.js` | `done` |
| `GR-HQ-7` | Train-only (`data/greek_perseus_train.txt`) Smyth §183c/§187a/§214 enclitic, `ἦ`, and subscript-coda phonological rules — promoted as **Polytonic Gentium 6.114** (`1f4c4963…`) and `crisp_diacritics 0.3.10`: (1) extended `Pass 4D` (`Smyth §183c`) with paroxytone-dative `-ᾳ`/`-ῃ`/`-ῳ` backtrack (`typed["\u0345"]`, subscript marker, and `BLANK_MARK`) plus 12 unaccented disyllabic enclitics after paroxytones (`τινός`, `τινί`, `τινά`, `τινές`, `τινῶν`, `τινάς`, `ποτέ`, `ποθέν`, `φησί`, `φησίν`, `φασί`, `φασίν`, `98.8%–100.0%` on train, guarded against double-accenting), (2) accented `εἰσί(ν)` in `typed_guard` after clause-starting punctuation (`,.;:!?··;(—–`, `100%`), capitalized (`Εἰσί(ν)`, `100%`), and after `ὡς` (`96.2%`, with `[7, 10, 3, 3, 3, 2]` space clearing in `Pass 5B-0`), (3) added `ἦ` formulas (`ἦ δ’` `99.75%`, `ἦ μήν` `99.53%`, `ἦ μέν` `100%`, `ἦ ῥα` `97.99%`) in `typed_guard` on `ἠ`/`Ἠ`, (4) tagged `enclitic_space` in `Pass 5B-0` before elided enclitics `γ’`/`τ’` (`98.8%` throwback / `96%–100%` proclitic acute), (5) added `Pass 4B-2a-coda` for subscript + final `ς`/`ν` (`-ᾷς`, `-ᾷν`, `-ῇν`, `-ῷς`, `-ῷν`, `99.6%` on train), and (6) added `ὅ οἱ` (`100%`) to `Pass 4C-1` | `scripts/{build_greek_font.py,font_metadata.py,corpora.mjs,check_candidates.py}`, `dist/PolytonicGentium.{ttf,woff2}`, `dist/benchmark_greek*.json`, `dist/benchmark_defaults.json`, `dart/lib/assets/greek.cdr`, `dart/{pubspec.yaml,CHANGELOG.md,bin/crisp_diacritics.dart,test/*}`, `experiments/greek-pitch/report.{json,md}`, `tests/*`, `web/app.js` | `done` |
| `GR-HQ-8` | Train-only (`data/greek_perseus_train.txt`) Smyth §175/§183e/§185 proclitic `ἐκ`, elided/Ionic enclitics (`θ’`, `μ’`, `ῥ’`, `μευ`), enclitic-chain & iota-subscript throwback, anastrophe (`πέρι`/`πάρα`/`μέτα`/`ἄπο`/`ὕπο`), and high-purity `Πῇ`/`πῇ`/`Ἆρ’`/`ὅτι εἰσί(ν)`/`ἦ μάλα`/`οἶδ’ ὅ` syntactic rules — promoted as **Polytonic Gentium 6.115** (`373d8525…`) and `crisp_diacritics 0.3.11` | `scripts/{build_greek_font.py,font_metadata.py,corpora.mjs,check_candidates.py}`, `dist/PolytonicGentium.{ttf,woff2}`, `dist/benchmark_greek*.json`, `dist/benchmark_defaults.json`, `dart/lib/assets/greek.cdr`, `dart/{pubspec.yaml,CHANGELOG.md,bin/crisp_diacritics.dart,test/*}`, `experiments/greek-pitch/report.{json,md}`, `tests/*`, `web/app.js` | `done` |

- [x] `GR-HQ-8`: Promoted **Polytonic Gentium 6.115** (`373d8525…`) and `crisp_diacritics 0.3.11` after clearing every pre-declared gate:
  - **Train-only verification (`data/greek_perseus_train.txt`) & gate-driven refinement:** Scoped proclitic `ἐκ → ἔκ` in `Pass 4C-2` strictly before unambiguously enclitic `τε` (`549/555 = 98.92%`), `γε` (`34/35 = 97.14%`), and `τ’`/`θ’`/`γ’` (`99%+`) after our gate audit confirmed `ἐκ τινῶν` (`38.5%`) stays orthotone (`Smyth §187a`); added elided enclitics `θ’` (`1,304/1,304` unaccented, `98.85%` proclitic acute), `μ’` (`1,761/1,761`, `100%` proclitic acute), `ῥ’` (`501/501`, `97.87%` proclitic acute), and Ionic `μευ` (`99.3%`, `100%` oxytone acute) to `Pass 5B-0` (dropping `ποτ’` after the gate caught false `asks_chain` throwback on interrogative `τί ποτ’`); fixed `Pass 4C` throwback across retained iota subscript (`Μενέλεῴ τε`); added `Pass 4C-3` (`Smyth §185` enclitic chains guarded against already-accented followers such as `ἐστίν`/`φησίν`/`σοῦ`, eliminating a 1-word UD PROIEL regression on `ἡ σάρξ μου ἐστίν`); added `Pass 4B-3` (`Smyth §175` anastrophe of `πέρι`/`πάρα`/`μέτα`/`ἄπο`/`ὕπο` `93.1%–95.7%` before `,.;:!?··;)`, guarded against `..` ellipses and locked SBLGNT/`ss08` words); and added high-purity syntactic triggers (`Πῇ` `100%` / `πῇ` after punct `96.1%` / `πῇ δὲ` `95.6%` / `πῇ δὴ` `100%`, capitalized `Ἆρ’` `100%`, `ἦ μάλα` `95.3%`, `ὅτι εἰσί(ν)` `100%`, and `οἶδ’ ὅ` `70/70 = 100%` in `Pass 4C-1`).
  - **Pitch-only & bare gates (37 `GR-HQ-1` editions / 516,553 words):** Pitch-removed **`+106` gains vs `2` losses** (net `+104`, **`98.15%` precision** ≥ 90% gate; `greek_tei` `+11 / 0`, `greek_readers_20` `+63 / 0`, `paired_10` `+29 / −2`, `ud_tests` `+3 / 0`), bare **`+51` gains vs `0` losses** (**`100.00%` precision**; `greek_tei` `+2 / 0`, `greek_readers_20` `+33 / 0`, `paired_10` `+13 / 0`, `ud_tests` `+3 / 0`), **0 / 221,443** supplied-mark conflicts; bare exact rose `95.662% → 95.672%`, pitch-removed exact rose `96.541% → 96.561%` (`17,869 → 17,766` errors), retained-mark subset (`both`) crossed **`95.0%`** (`94.986% → 95.022%`, `172,282 → 172,348 / 181,377`, eliminating `πῇ → πῃ` from the top-15 retained-mark mismatch table). Across all 57 playground works (`1,059,243` words): bare exact rose **`+83`** (`1,007,341 → 1,007,424`, `95.10% → 95.11%`), pitch-removed exact rose **`+182`** (`1,017,705 → 1,017,887`, `96.08% → 96.10%`), and partial subset gained **`+116`** (`361,407 → 361,523 / 380,942`, `94.87% → 94.90%`: Plato `96.31%`, Aristotle `95.48%`, Pseudo-Dionysius `87.62%`, Proclus `92.34%`, Septuagint `95.02%`, Other Greek prose `96.14%`, 20 readers `95.79%`, **0 / 466,196** conflicts).
  - **Held-out bare gains & zero `ss08`/SBLGNT regressions:** Full SBLGNT `7,927/7,927` (`137,554/137,554`, `100.0000%`), UD Perseus `93.42% → 93.44%` (`+0.02%`, grave-agnostic `93.79% → 93.81%`), UD PROIEL `96.39%` (`97.29%` grave-agnostic, `0` regressions), Perseus 5% held-out `94.53% → 94.59%` (`+0.06%`, grave-agnostic `95.51% → 95.55%`), 10 paired defaults `6.105 → 6.115` rose `+419 → +432` net (`+464 / −32`, `96.326% → 96.611%`, `+13 / 0` bare vs `6.114`), and all 40 intact editions in both `ss08` and unguarded `default` modes had **0** diffs vs `6.114` (`144` guarded changes, `0` marked changes, `0` lost marks, `0` regressed, `994` unguarded default changes). Synchronized `dart/lib/assets/greek.cdr`, all six Greek benchmark JSONs, and [`experiments/greek-pitch/report.md`](experiments/greek-pitch/report.md).
- [x] `GR-HQ-7`: Promoted **Polytonic Gentium 6.114** (`1f4c4963…`) and `crisp_diacritics 0.3.10` after clearing every pre-declared gate:
  - **Train-only verification (`data/greek_perseus_train.txt`):** Smyth §183c disyllabic enclitics after strict paroxytones (`τινος` `99.51%`, `τινι` `99.57%`, `τινα` `99.52%`, `τινες` `99.43%`, `τινων` `100.00%`, `τινας` `99.84%`, `ποτε` `98.80%`, `ποθεν` `100.00%`, `φησι` `100.00%`, `φησιν` `99.43%`, `φασι` `100.00%`, `φασιν` `99.70%` across `13,779` occurrences) plus paroxytone-dative `-ᾳ`/`-ῃ`/`-ῳ` backtrack (`typed["\u0345"]`, subscript marker, `BLANK_MARK`); Smyth §187a `εἰσί(ν)` at clause start (`, ( —` `148/148 = 100.00%`, capitalized `Εἰσί(ν)` `14/14 = 100.00%`, after `ὡς` `50/52 = 96.15%`, rejecting `οὐκ εἰσιν` at `91.3%`); `ἦ` formulas in `typed_guard` on `ἠ`/`Ἠ` (`ἦ δ’` `405/406 = 99.75%`, `ἦ μήν` `213/214 = 99.53%`, `ἦ μέν` `51/51 = 100.00%`, `ἦ ῥα` `195/199 = 97.99%`, rejecting `ἦ γάρ`/`ἦ που`/`ἦ τοι`); elided enclitics `γ’`/`τ’` in `Pass 5B-0` (`98.8%` throwback across `2,328` occurrences); `Pass 4B-2a-coda` (`-ᾷς`/`-ᾷν`/`-ῇν`/`-ῷς`/`-ῷν` `1,946/1,954 = 99.59%`, excluding `-ῃς` at `72.4%`); and `ὅ οἱ` (`46/46 = 100.00%`) in `Pass 4C-1`. Our 90% precision gate caught and reverted an overly broad `asks_rules` `range(1, 6)` change that dropped 77 throwback accents before lexicon-accented `φησίν`/`φασίν`, replacing it with the targeted `[7, 10, 3, 3, 3, 2]` rule strictly for `typed_guard` `εἰσί(ν)`.
  - **Pitch-only & bare gates (37 `GR-HQ-1` editions / 516,553 words):** Pitch-removed **`+573` gains vs `18` losses** (net `+555`, **`96.95%` precision** ≥ 90% gate; `greek_readers_20` `+350 / −6`, `paired_10` `+166 / −6`, `greek_tei` `+39 / −5`, `ud_tests` `+18 / −1`), bare **`+496` gains vs `12` losses** (net `+484`, **`97.64%` precision**), **0 / 221,443** supplied-mark conflicts; bare exact rose `95.569% → 95.662%`, pitch-removed exact rose `96.433% → 96.541%` (`18,424 → 17,869` errors, eliminating `τινὸς` and `ἐστὶν` from top-20 mismatches), retained-mark subset (`both`) rose `94.870% → 94.986%` (`172,072 → 172,282 / 181,377`). Across all 57 playground works (`1,059,243` words): bare exact jumped **`+907`** (`1,006,434 → 1,007,341`, `95.01% → 95.10%`), pitch-removed exact jumped **`+1,311`** (`1,016,394 → 1,017,705`, `95.95% → 96.08%`), and partial subset gained **`+651`** (`360,756 → 361,407 / 380,942`, `94.70% → 94.87%`: Plato `96.27%`, Aristotle `95.46%`, Other Greek prose `96.11%`, Septuagint `95.02%`, 20 readers `95.75%`, **0 / 466,196** conflicts).
  - **Held-out bare gains & zero `ss08`/SBLGNT regressions:** Full SBLGNT `7,927/7,927` (`137,554/137,554`, `100.0000%`), UD Perseus jumped `93.24% → 93.42%` (`+0.18%`, grave-agnostic `93.61% → 93.79%`), UD PROIEL `96.39%` (grave-agnostic `97.28% → 97.29%`), Perseus 5% held-out jumped `94.40% → 94.53%` (`+0.13%`, grave-agnostic `95.39% → 95.51%`), 10 paired defaults `6.105 → 6.114` jumped from `+278` to **`+419` net** (`+451 / −32`, `96.326% → 96.602%`, `+141` net bare vs `6.113`), and all 40 intact editions in `ss08` mode had **0** diffs vs `6.113` (`144` guarded changes, `0` marked changes, `0` lost marks, `0` regressed; unguarded `default_changes` `991 → 994`, `+3` across `714,585` words). Synchronized `dart/lib/assets/greek.cdr`, all six Greek benchmark JSONs, and [`experiments/greek-pitch/report.md`](experiments/greek-pitch/report.md).
- [x] `GR-HQ-6`: Promoted **Polytonic Gentium 6.113** (`691f3e07…`) and `crisp_diacritics 0.3.9` after clearing every pre-declared gate:
  - **Train-only verification (`data/greek_perseus_train.txt`):** Audited all `≥99%` purity retained-mark forms with competing breathing/iota-subscript/diaeresis homographs under `6.112`, surfacing both live bigram hijacks (`εἱς → εἷς` `99.88%`, `αὐτῃ → αὐτῇ` `100%`, `αὑτῃ → αὑτῇ` `100%`, `ἑνι → ἑνί` `100%`, `οἱδε → οἵδε` `99.73%`, `ἠδε → ἠδέ` `99.74%`, `οὑς → οὕς` `99.92%`, `αὑται → αὗται` `99.86%`, plus 32 `100.00%`-pure disambiguated forms including `κᾆτ`/`κᾆτα`, `ἐρωτᾷ`/`ἐρωτᾷς`, `ἀπαντᾷ`, `ἕκτος`, `ἐπαίνῳ`, `αἴρει`/`αἱρεῖ`, `εὑρεθῇ`, `ὅρῳ`, `ἐᾷς`/`ἐᾷν`, `ἀφέλῃ`/`ἀφέλῃς`, `ἐΰ`/`ἐύ`, `υἱέϊ`) and two `Pass 4B-2` edge-case bugs (`DM[ρ]` class `5` bypassing earlier-accent guards in `Pass 4B-2a`, and stale final enclitic-throwback acutes surviving Smyth §163 antepenult→penult shifts in `Pass 4B-2c`). Restored `DM[ρ]` to class `1` with a 1-rule `πρῴ`/`Πρῴ` post-pass restore, reordered `4B-2b`/`4B-2c` ahead of `4B-2a`, and added `Pass 4B-2d` (Smyth §183a).
  - **Pitch-only gate (37 `GR-HQ-1` editions / 516,553 words):** **`+119` gains vs `1` loss** (net `+118`, **`99.17%` precision** ≥ 90% gate; `greek_readers_20` `+56 / 0`, `paired_10` `+45 / 0`, `greek_tei` `+17 / −1`, `ud_tests` `+1 / 0`; eliminating `εἷς` / `εἱς` completely from the top-20 error table and fixing impossible double-accented `ἀμεθέκτῲ`, `ἐνυπάρχῇ`, `ἀφέλκῂ`, `οἵᾷ`, `ἀποπαύῇ`, `ἐκφαντίδῂ`, `μιξιδημίδῂ`), **0 / 221,443** supplied-mark conflicts; pitch-removed exact rose `96.410% → 96.433%` (`18,542 → 18,424` errors), retained-mark subset (`both`) rose `94.805% → 94.870%` (`171,954 → 172,072 / 181,377`). Across all 57 playground works (`1,059,243` words): bare exact unchanged (`1,006,434`), pitch-removed exact gained **`+217`** (`1,016,177 → 1,016,394`), and partial subset gained **`+219`** (`360,537 → 360,756 / 380,942`, `94.64% → 94.70%`: Plato `95.84%`, Aristotle `95.35%`, Other Greek prose `96.03%`, Septuagint `95.02%`, 20 readers `95.60%`, **0 / 466,196** conflicts).
  - **Zero regressions across all bare/intact controls:** Full SBLGNT `7,927/7,927` (`137,554/137,554`, `100.0000%`), UD Perseus `93.24%`, UD PROIEL `96.39%`, Perseus 5% held-out `94.40%`, 10 paired defaults `6.105 → 6.113` net `+278` (`304` gains / `26` losses, `+0 / 0` bare vs `6.112`, `+45 / 0` pitch-removed vs `6.112`), and all 40 intact editions in both `ss08` and unguarded `default` modes (**0** diffs vs `6.112`: `144` guarded changes, `0` marked changes, `0` lost marks, `0` regressed, `991` unguarded default changes). Synchronized `dart/lib/assets/greek.cdr`, all six Greek benchmark JSONs, and [`experiments/greek-pitch/report.md`](experiments/greek-pitch/report.md).
- [x] `GR-HQ-5`: Promoted **Polytonic Gentium 6.112** (`de0d0dbc…`) and `crisp_diacritics 0.3.8` after clearing every pre-declared gate:
  - **Train-only verification (`data/greek_perseus_train.txt`):** Smyth §176 penult circumflex → acute before `-ᾳ`/`-ῃ`/`-ῳ` (`-ᾳ` `27,922:1` = `99.996%`, `-ῃ` `45,391:1` = `99.998%`, `-ῳ` `76,146:0` = `100.000%`, total `99.999%`); Smyth §163 antepenult → penult acute shift before `-ᾳ`/`-ῃ`/`-ῳ` (`-ᾳ` `99.968%`, `-ῃ` `99.919%`, `-ῳ` `99.816%` with explicit `-εῳ` Attic 2nd-declension guard for `Μενέλεῳ`/`ἵλεῳ`/`ἀξιόχρεῳ` and `c1 == 0` adscript guard for `Ἅιδᾳ`/`Ἅιδῃ`); initial-diphthong double-breathing guard in `Pass 5A` (`οἱῳ → οἵῳ`); and 13 retained-mark `typed_guard` forms (`ὤν`, `ᾇ`, `οὖς`, `ἥπερ`, `ἤπερ`, `οὐδεμιᾷ`, `μηδεμιᾷ`, `πάϊς`, `ἐρεῖς`, `ἑήν`, `πρῴ`, `εἰδῇ`, `παιδιᾷ`).
  - **Pitch-only gate (37 `GR-HQ-1` editions / 516,553 words):** **`+268` gains vs `14` losses** (net `+254`, **`95.04%` precision** ≥ 90% gate; `greek_readers_20` `+136 / 0`, `paired_10` `+60 / 0`, `greek_tei` `+61 / −1`; 12 of the 14 losses are Ionic Herodotus `ὦν` in `ud_proiel_test`, while `ὤν` gained `+96 / 0` across the other 36 editions; `Pass 4B-2b`/`4B-2c` scored `100%` genuine precision with the lone `-1` being source typo `δήμητρᾳ`), **0 / 221,443** supplied-mark conflicts; pitch-removed exact rose `96.361% → 96.410%` (`18,796 → 18,542` errors), retained-mark subset (`both`) rose `94.665% → 94.805%` (`171,700 → 171,954 / 181,377`). Across all 57 playground works (`1,059,243` words): bare exact unchanged (`1,006,434`), pitch-removed exact gained **`+473`** (`1,015,704 → 1,016,177`), and partial subset gained **`+473`** (`360,064 → 360,537 / 380,942`, `94.52% → 94.64%`: Plato `95.77%`, Aristotle `95.28%`, Other Greek prose `95.98%`, Septuagint `95.00%`, 20 readers `95.54%`, **0 / 466,196** conflicts).
  - **Zero regressions across all bare/intact controls:** Full SBLGNT `7,927/7,927` (`137,554/137,554`, `100.0000%`), UD Perseus `93.24%`, UD PROIEL `96.39%`, Perseus 5% held-out `94.40%`, 10 paired defaults `6.105 → 6.112` net `+278` (`304` gains / `26` losses, `+0 / 0` vs `6.111`), and all 40 intact editions in both `ss08` and unguarded `default` modes (**0** diffs vs `6.111`: `144` guarded changes, `0` marked changes, `0` lost marks, `0` regressed, `991` unguarded default changes). Synchronized `dart/lib/assets/greek.cdr`, all six Greek benchmark JSONs, and [`experiments/greek-pitch/report.md`](experiments/greek-pitch/report.md).
- [x] `GR-HQ-4`: Promoted **Polytonic Gentium 6.111** (`e4e136cb…`) and `crisp_diacritics 0.3.7` after clearing every pre-declared gate:
  - **Train-only selection (`data/greek_perseus_train.txt`):** Admitted only ≥96% rules — word-final iota-subscript circumflex (`-ᾳ` `99.93%`, `-ῃ` `99.97%`, `-ῳ` `99.88%`, `177,071/177,221`), 11 retained-mark `typed_guard` forms (`ὧν` `99.79%`, `αὕτη` `99.68%`, `αὐτή` `99.87%`, `ταὐτά` `99.91%`, `ἕξ` `99.73%`, `ἥδε` `99.36%`, `αὐταί` `99.57%`, `ἑκάστη` `100.0%`, `ὁρᾷ` `100.0%`, `ἐᾷ` `100.0%`, `μιᾷ` `99.67%`), `εἶ` before strong punctuation (`99.14%`, guarded against `..` ellipses after inspecting Syrianus `Καὶ εἰ...`), Smyth §187c elision + `ἐστι(ν)`/`εἰσι(ν)` (`98.2%`/`96.5%`), and capitalized `Τί`/`Τίς`/`Τίνα` (`100%`/`100%`/`96.3%`). Rejected `ὁτὲ μὲν` (`52.3%`), `ὁτὲ δὲ` (`41.5%`), `Ἆρα` (`70%`), `εἶ,` (`78.4%`), and enclitic-preceded `ἐστι(ν)`.
  - **Pitch-only gate (37 `GR-HQ-1` editions / 516,553 words):** **`+1,141` gains vs `5` losses** (net `+1,136`, **`99.56%` precision** ≥ 90% gate; bare **`+34 / 0`** = `100.00%`), **0 / 221,443** supplied-mark conflicts; pitch-removed exact rose `96.141% → 96.361%` (`19,932 → 18,796` errors), retained-mark subset (`both`) rose `94.054% → 94.665%` (`170,593 → 171,700 / 181,377`). Across all 57 playground works (`1,059,243` words): bare exact gained `+97` (`1,006,337 → 1,006,434`), pitch-removed exact gained **`+2,171`** (`1,013,533 → 1,015,704`), and partial subset gained **`+2,091`** (`357,973 → 360,064 / 380,942`, `93.97% → 94.52%`: Plato `95.67%`, Aristotle `95.14%`, Other Greek prose `95.76%`, 20 readers `95.39%`, **0 / 466,196** conflicts).
  - **Zero regressions across all bare/intact controls:** Full SBLGNT `7,927/7,927` (`137,554/137,554`, `100.0000%`), UD Perseus `93.24%`, UD PROIEL `96.39%`, Perseus 5% held-out `94.40%`, 10 paired defaults `6.105 → 6.111` net `+278` (`304` gains / `26` losses; `+4 / 0` over `6.110`), and all 40 intact editions in `ss08` mode (`144` guarded changes, `0` marked changes, `0` lost marks, `0` regressed, `3,249/3,249` `τοῦ`, `58/60` capitals; unguarded `default_changes` `989 → 991`, `+2` across `714,585` words after the `..` ellipsis guard eliminated all 10 Syrianus false positives). Synchronized `dart/lib/assets/greek.cdr`, all six Greek benchmark JSONs, and [`experiments/greek-pitch/report.md`](experiments/greek-pitch/report.md).
- [x] `HEB-HQ-3`: Promoted **Niqqud Noto 2.010** (`4c6c4fea...`) and `crisp_diacritics 0.3.6` after clearing every pre-declared gate with **zero regressions anywhere**:
  - **Training-corpus filtering (`wlc_tanakh.tsv`, `hebrew_classical_train.txt`, `hebrew_modern_train.txt`):** Rejected 11 conflicting forms (`מקדש וקדשיו`, `לשון הרע`, `יצר הרע`, `על תנאי`, `חס ושלום`, `פרש על`, `כמו שפרש`, `והישר`/`והטוב בעיני`, `וטעמו של`, `כמבאר לעיל`, `כי פרש`) and admitted 14 zero-conflict rabbinic collocation families (`99 → 173` rules in `rabbinic_rules()`).
  - **Verified HarfBuzz receipts (`2.009 → 2.010`):** 8 CC0 commentaries (`372,258` words) scored **`+249` gains / `0` losses (`100.00%` precision)** (`2.006 → 2.010` net `+1,561`: `+1,573 / −12`, `87.800% → 88.219%`); 86 Sefaria works gained **`+51` exact / `+51` screened** (`749,439 → 749,490`, `0` regressed works: `mei-hashiloach` `+24`, `sefer-hachinukh` `+19`, `sha-arei-teshuvah` `+6`, `duties-of-the-heart` `+2`); 18 Mishnah tractates (`ss06`) `43,923` (`0` regressions); WLC Tanakh `23,213/23,213` (`100.0000%`, `0` mismatches); held-out Classical `83.01% → 83.02%` (no-dagesh char `95.13% → 95.14%`), Modern `83.69%`, Dicta `76.13%`; 11-source `HEB-HQ-1` study cut mismatches by another `−251` (`76,836 → 76,585`, exact `86.382% → 86.426%`, reduced `88.701% → 88.745%`, in-vocab `88.480% → 88.526%`). Synchronized `dart/lib/assets/hebrew.cdr`, all Hebrew benchmark JSONs, and [`experiments/hebrew-errors/report.md`](experiments/hebrew-errors/report.md).
- [x] `HEB-HQ-2`: Promoted **Niqqud Noto 2.009** (`02ec713b...`) and `crisp_diacritics 0.3.5` after clearing every pre-declared gate:
  - **Root cause verified on WLC (`305,517` words) & training corpora:** The frozen `6e77804` model inherited Ben-Yehuda/Masoretic holam–shin-dot coalescence across 48 unique training words (including bare `משה` → `משֶׁה` and `שלש` → `שָׁלשׁ`), whereas WLC has **0** non-mater consonants lacking a vowel before `שׁ` (`U+05C1`) or `שׂ` (`U+05C2`). Added `Pass 4H` (`flags=0`, right before `Pass 5` cleanup, covering both bare non-mater consonants and dagesh-only consonants before `שׁ`) plus 10 zero-conflict rabbinic collocations in `rabbinic_rules()`.
  - **Paired & 11-source error gates:** Across the 8 CC0 commentaries (`372,258` words), `2.008 → 2.009` scored **`+1,131` gains vs `6` losses** (net `+1,125`, **`99.47%` precision**; 2 of the 6 are edition typos missing holam on `משֶׁה`; `2.006 → 2.009` rose to `+1,324 / −12`, net `+1,312`). Across all 11 `HEB-HQ-1` sources (`564,208` words), mismatches dropped by **`−1,150`** (`77,986 → 76,836`, exact `86.178% → 86.382%`, reduced `88.497% → 88.701%`, in-vocab `88.270% → 88.480%`), with every corpus group up (`commentaries_8` `87.850% → 88.152%`, `classical_test` `83.035% → 83.045%`, `modern_test` `83.883% → 83.898%`, `dicta_test` `76.558% → 76.665%`).
  - **Zero genuine regressions across all controls:** Full WLC Tanakh `23,213/23,213` canonical verses (`100.0000%`, `0` mismatches), held-out `eval_hebrew_font.py` Classical `83.00% → 83.01%`, Dicta `76.03% → 76.13%`, Modern `83.68% → 83.69%`; 86 Sefaria works **`+1,041` net exact** (`748,398 → 749,439`, `+995` screened, 47 improved works, all 3 `-1` diffs are edition typos missing holam on `שָׁלשׁ`/`מִשְּׁלשִׁים`/`לִשְׁלשִׁים`); 18 Mishnah tractates (`ss06`) `43,921 → 43,923` (`+2` net; lone `-1` in `mishnah-yadayim` is edition typo `משֶׁה` → `מֹשֶׁה`). Synchronized `dart/lib/assets/hebrew.cdr`, all Hebrew benchmark JSONs, and [`experiments/hebrew-errors/report.md`](experiments/hebrew-errors/report.md).
- [x] `HEB-HQ-1`: [Hebrew niqqud error study](experiments/hebrew-errors/report.md) (`scripts/eval_hebrew_errors.py`, `tests/test_hebrew_errors.py`) across 11 sources (**564,208** pointed words; `546,678` in-vocab `ss03`, `17,530` OOV = `3.11%`) under **Niqqud Noto 2.008** (`3167d059...`): `86.178%` exact (`77,986` mismatches), `88.497%` reduced (`ss01`), `94.174%` exact letters, `88.270%` in-vocab exact (`commentaries_8` `87.850%` / `89.487%` in-vocab, `classical_test` `83.035%` / `87.720%` reduced, `modern_test` `83.883%` / `89.367%` in-vocab, `dicta_test` `76.558%` / `86.941%` in-vocab). Mutually exclusive breakdown across `77,986` mismatches (`82.2%` = `64,125` in-vocab, `17.8%` = `13,861` OOV): `66.4%` `stem_or_homograph` (`51,752`), `16.8%` `dagesh_only` (`13,085`), `7.2%` `kamatz_patach_only` (`5,628`), `6.1%` `prefix_only` (`4,790`), `1.5%` `suffix_only` (`1,174`), `1.3%` `tzere_segol_only` (`1,049`), `0.6%` `shin_sin_only` (`488`), `0.0%` `missing_niqqud` (`20`). High-ROI bugs & contextual targets identified for `HEB-HQ-2`: (1) bare `משה` → `משֶׁה` (`482` errors) and `שלש` → `שָׁלשׁ` (`110` errors) drop holam `U+05B9` before `שׁ` even though WLC has `811/0` `מֹשֶׁה` and `541/0` `שָׁלֹשׁ` and prefixed `למשה`/`ושלש` retain holam; (2) high-precision contextual bigrams (`והוא`/`דרך אמרו` → `אָמְרוֹ`, `דרך אמרם` / `אמרם זכרונם` → `אָמְרָם`, `הצרך לומר` / `למה הצרך` → `הֻצְרַךְ`, `כענין שנאמר` → `כְּעִנְיָן`, `קל וחמר` → `וָחֹמֶר`, `הא למדת` → `הָא`, `הערב רב` → `הָעֵרֶב`).
- [x] `GR-HQ-3`: Promoted **Polytonic Gentium 6.110** (`390e8b31...`) and `crisp_diacritics 0.3.4` after clearing every pre-declared gate:
  - **Train-only selection (`data/greek_perseus_train.txt`):** Kept only ≥87% orthotone `ἔστι(ν)` triggers (capitalized `Ἔστι(ν)` `98.8%`, `(` `100%`, `—` `97.7%`, `,` `88.4%`, `οὔτ’` `90.5%`, `ἀλλ’` `87.5%`, `οὐδ’` `87.4%`; excluded `τοῦτ’` `54.2%`, `ὅτι` `52.6%`, `μή` `78.7%`) and ≥95% relative `ὃ`/`οἳ`/`αἳ` contexts (`πρὸς`/`ἐς`/`ἐφ’`/`παρ’`/`μεθ’` `100%`, `καθ’` `97.6%`, `δι’` `96.2%`, `ὁ,` `95.8%`, `ὃ ἂν` `97.9%`, `ὃ ἐστι(ν)`/`λέγω`/`δεῖ`/`βούλεται`/`σύ` `100%`, `οἳ ἂν` `100%`, `οἳ δὴ` `97.5%`; excluded `εἰς` `87.8%` and `ὁ.`/`ὁ·`). Targeted `Pass 5B-0` space restoration to circumflexes, orthotone `ἔστι(ν)`, and non-chain `σέ`/`σοί` (keeping `question_space` for ambiguous acute `τί`/`τίς`/`πότε` so UD PROIEL and paired defaults stay regression-free).
  - **Pitch-only gate (37 `GR-HQ-1` editions / 516,553 words):** `+1,089` gains vs `31` losses (net `+1,058`, **`97.23%` precision** ≥ 90% gate), **0 / 221,443** supplied-mark conflicts; pitch-removed exact rose `95.937% → 96.141%` (`20,987 → 19,932` errors), retained-mark subset (`both`) rose `93.708% → 94.054%` (`169,964 → 170,593 / 181,377`). Across all 57 playground works (`1,059,243` words): bare exact gained `+1,213` (`1,005,124 → 1,006,337`), pitch-removed exact gained `+2,008` (`1,011,525 → 1,013,533`), and partial subset gained `+1,172` (`356,801 → 357,973 / 380,942`, `93.97%`, Plato `95.18%`, Other Greek prose `95.24%`, 20 readers `94.75%`, **0 / 466,196** conflicts).
  - **Zero regressions across all bare/intact controls:** Full SBLGNT `7,927/7,927` (`137,554/137,554`, `100.0000%`), UD Perseus `93.18% → 93.24%`, UD PROIEL `96.38% → 96.39%`, Perseus 5% held-out `94.36% → 94.40%`, 10 paired defaults `6.105 → 6.110` net `+274` (`300` gains / `26` losses; `+163` net / `92.23%` over `6.109`), and all 40 intact editions in `ss08` mode (`144` guarded changes, `0` marked changes, `0` lost marks, `0` regressed, `3,249/3,249` `τοῦ`, `58/60` capitals; unguarded `default_changes` `988 → 989`, `+1` across `714,585` words). Synchronized `dart/lib/assets/greek.cdr`, all six Greek benchmark JSONs, and [`experiments/greek-pitch/report.md`](experiments/greek-pitch/report.md).
- [x] `GR-HQ-2`: Promoted **Polytonic Gentium 6.109** (`fdbe3e31...`) and `crisp_diacritics 0.3.3` after clearing every pre-declared gate:
  - **Pitch-only gate (37 `GR-HQ-1` editions / 516,553 words):** `+2,630` gains vs `135` losses (net `+2,495`, **`95.12%` precision** ≥ 90% gate), **0 / 221,443** supplied-mark conflicts; pitch-removed exact rose `95.459% → 95.937%` (`23,459 → 20,987` errors), retained-mark subset (`both`) rose `92.272% → 93.708%` (`167,360 → 169,964 / 181,377`). Across all 57 playground works (`1,059,243` words): pitch-removed exact gained `+4,593` (`1,006,932 → 1,011,525`) and the retained-mark subset gained `+4,843` (`351,958 → 356,801 / 380,942`, `92.39% → 93.66%`, **0 / 466,196** conflicts).
  - **Refinements from initial prototype:** Excluded low-precision `οὐκ`/`οὐχ` (8% before `εἰσὶν`) and `ἐκ`/`ἐξ` (57% before `τινῶν`/`τίνος`) from `Pass 4C-2`; kept `asks_rules` acute bound at `n < 4` (avoiding 4-letter lexical enclitics `φασί`/`φησίν`/`τινός`) while adding unconditional circumflex class `6` (`ὡς νῦν γε`, `ἐκ τινῶν ἐστι`); switched precomposed proclitics (`ἰ`/`ἱ`/`ὁ`/`Ὁ`/`ἡ`/`Ἡ`) from `SingleSubst` to `MultipleSubst` (`+ acute_marker`) + `Pass 5C` restore ligation for exact HarfBuzz–Dart–`ss02` parity.
  - **Zero regressions on bare/intact controls:** Full SBLGNT `7,927/7,927` (`137,554/137,554`, `100.0000%`), UD Perseus `93.08% → 93.18%`, UD PROIEL `96.38%`, Perseus 5% held-out `94.36%`, 10 paired defaults `6.105 → 6.109` net `+111` (`122` gains / `11` losses, `+1` net over `6.108`), and all 40 intact editions in `ss08` mode (`144` guarded changes, `0` marked changes, `0` lost marks, `0` regressed, `3,249/3,249` `τοῦ`, `58/60` capitals; unguarded `default_changes` `981 → 988`, `+7` across `714,585` words: 4 parenthetical `οὐ,` + 3 source-TEI missing accents). Synchronized `dart/lib/assets/greek.cdr`, all six Greek benchmark JSONs, and [`experiments/greek-pitch/report.md`](experiments/greek-pitch/report.md).
- [x] `GR-HQ-1`: [Ancient Greek pitch-only error study](experiments/greek-pitch/report.md) (`scripts/eval_greek_pitch_errors.py`, `tests/test_greek_pitch_errors.py`) across 37 editions (**516,553** words; **181,377** retained-mark words needing pitch; **0 / 221,443** supplied-mark conflicts) under **Polytonic Gentium 6.108**: `95.453%` bare exact, `95.459%` pitch-removed exact, `92.272%` (`167,360 / 181,377`) on the retained-mark subset. Across `23,459` pitch-removed mismatches: `49.2%` `missing_pitch` (`11,551`), `18.1%` `wrong_syllable` (`4,236`), `11.6%` `grave_acute_only` (`2,718`), `8.4%` `non_pitch_change` (`1,961`), `6.8%` `pitch_kind_only` (`1,584`), `3.3%` `enclitic_double_accent` (`781`), `2.7%` `spurious_pitch` (`628`); cross-cutting flags show `39.9%` (`9,356`) involve enclitics (led by `ἐστι`/`ἐστιν`/`εἰσι`, `ὃ`/`ὅ`, `εἴ`, `οὔ`) and `20.7%` (`4,860`) occur immediately before punctuation.
- [x] `DOCS-SYNC-032`: Updated all `.md` documentation across `crisp-diacritics` (`README.md`, `PLAN.md`, `dart/CHANGELOG.md`, `experiments/hebrew-inyan/README.md`, `experiments/arabic-context/README.md`) and `CrispFolio` (`README.md`, `docs/HISTORY.md` pushed at `57498dfa`), bumped `crisp_diacritics` to `0.3.2` for `Polytonic Gentium 6.108` `greek.cdr`, and verified all Dart, Node, Python/HarfBuzz, and Playwright suites.
- [x] `GR-GUARD-2`: Promoted **Polytonic Gentium 6.108** (`31dcf62c...`) after clearing every pre-declared gate in [`experiments/greek-guards/report.md`](experiments/greek-guards/report.md):
  - **Root cause found on `greek_perseus_train.txt` (113 MB):** `Pass 2D` `short_rule("ᾖ", before=prev_word_bt_classes("αν"))` ran *before* `Pass 2B` next-bigrams (`st_p2b_eta`), unconditionally overriding 1,430 learned `η → ἡ` + feminine-noun/genitive bigrams (`189` `ἡ` vs `11` `ᾖ` on train, 94.5%).
  - **Minimal fix (zero new word lists):** Moved modal `ἂν ᾖ` to `Pass 2B-2` immediately after `st_p2b_eta` while keeping `ἐὰν ᾖ` in `Pass 2D`. (Also evaluated a 4-word train-mined skip variant `cand2`, which scored lower at `+57` net / `72.9%` precision vs `cand1`'s `+60` net / `82.2%` precision; kept the cleaner `cand1`.)
  - **Verified HarfBuzz receipts (`6.107 → 6.108`):** `+74 / −14` (net `+60`, `83.3%` unseen precision across all changed words): `greek_works` `+38 / −3` (`+35`), `greek_readers` `+26 / −8` (`+18`), held-out `perseus_test` `+5 / −1` (`+4`), `defaults_dev` `+4 / −2` (`+2`; 10-work paired losses vs `6.105` cut `14 → 10`), `greek_tei` `+1 / −0` (`+1`), **0** regressions on full SBLGNT (`137,554/137,554`), UD Perseus, UD PROIEL, and all 40 intact editions (`ss08`: `144` guarded changes, `0` marked changes, `3,249/3,249` `τοῦ`, `58/60` capitals). Synchronized `dart/lib/assets/greek.cdr` and all five Greek benchmark JSONs.
- [x] `GR-GUARD-1`: [Unseen Greek guard evaluation](experiments/greek-guards/report.md) (`scripts/eval_greek_guards.py`, `tests/test_greek_guards.py`) across 10 paired dev works + 80 additional/unseen works (`greek-readers`, `greek-works`, `greek-tei`, UD Perseus/PROIEL, SBLGNT):
  - **Negative result for clause-initial `ἆρ’` restriction:** although dev looked `+4` net, unseen mid-clause elided `αρ’` before the target words is **62 `ἆρ’` vs 19 `ἄρ’`** (and comma-preceded is `59/0`). Restricting `short_rule("ἆρ", ...)` to start/stop/comma would lose **-42** net words on unseen works (`-29` in `greek-readers`, `-13` in `greek-works`). Keep existing `6.107` rule.
  - **Diagnostic result for `ἂν ᾖ`:** unseen precision is `144` `ᾖ` vs `123` non-subjunctive (`85` `ἡ`, `32` `ἤ`/`ἢ`, `6` other; `60.4%` in `greek-readers`, `45.5%` in `greek-works`). Resolved by moving `ἂν ᾖ` after `Pass 2B` next-bigrams in `GR-GUARD-2` (**Polytonic Gentium 6.108**).
- [x] `CD-LATIN-031`: Added `latin --strip` (with optional `--changes` JSON spans and `-i`/`-o` UTF-8 file I/O) to `dart/bin/crisp_diacritics.dart` using `withoutLatinMacrons` / `latinMacronRemovals`, bumped `dart/pubspec.yaml` / CLI version / `dart/CHANGELOG.md` to `0.3.1`, documented in `dart/README.md`, and verified all Dart, build/CSP, Node, Python, and Playwright suites.

## Priorities after the classical Arabic prose trial

1. **Use the improved rules in the reader.** The default Arabic web preview and its Unicode export share GSUB data. Test the final vowel of أبان in عن أبان بن, draft switching and lazy loading. Keep the two prose modes distinct from metre.
2. **Hebrew ענין זה.** Completed in **Niqqud Noto 2.008** (`3167d059...`): removed `זה` from `ענין`/`בענין` construct overrides, verified `+19` net on the 8 commentaries vs 2.007, `+129 / 0` losses on the 86 Sefaria works, zero regressions on WLC/Mishnah/Modern/Dicta, and synchronized `hebrew.cdr`.
3. **Arabic generalization.** The nine Tashkeela samples gained 1,037 exact words. On Nahǧ al-balāġa only 78 more words matched, and four of 123 sparsely marked books declined. Separate internal and final-letter losses on new editions. Keep GPL inputs evaluation-only. Test Canvas and Flutter consumers with the same cross-word probe before recommending visual-only rendering.
4. **Greek ambiguity.** Completed `GR-GUARD-1` & `GR-GUARD-2` (`experiments/greek-guards/report.md`): **do not** restrict `ἆρ’` to clause-initial (`-41` net loss across unseen works); promoted **Polytonic Gentium 6.108** (`31dcf62c...`) placing modal `ἂν ᾖ` after `Pass 2B` next-bigrams (`+74 / −14` net `+60` across 91 Greek works, `+41` across the 57 playground works, `0` regressions on SBLGNT, UD, and 40 `ss08` intact editions).

## 2026-12-26 — Default readings and Arabic

- [x] Measure paired Greek and Hebrew corrections and losses, including whole-scripture checks. See README for the paired results.
- [x] Add eight verified Sefaria commentaries to CrispFolio. Matched the size and SHA-256 of all 21 published files. CrispFolio now pins the mirror at 2e6d641.
- [x] Keep Arabic vowel prediction separate from scansion. Test both separator conventions and pasted right-to-left marks.
- [x] Rebuild desktop, web and Dart rules together. Recheck all eight complete commentaries and the 40-edition preservation audit.
- [x] Reproduced every work's counts in the [paired report](dist/benchmark_defaults.json) and grouped the 41 losses by old and new reading. The table counts transitions between exact and incorrect only. Changes between two incorrect predictions are excluded.
- [x] Tested removing only זה from the two ענין context lists, keeping construct readings before nouns. Compared local 2.008 candidate and 2.007 with HarfBuzz on segments containing ענין after mark removal. The original eight commentaries gave 21 gains, two losses and one changed error. Sixteen additional CC0 Sefaria Vocalized Edition books gave 71 gains and three losses. We used the four remaining Torah books each for Kli Yakar, Or HaChaim, Ramban and Sforno. These share authors and editorial practice with the development set. The modern and Dicta controls showed no changes, and classical Hebrew gained two. These are targeted checks only.
- [x] Released **Niqqud Noto 2.008** (`3167d059...`), replacing the old `ענין זה` expectation, retaining all six noun-construct controls, synchronizing `hebrew.cdr`, and rerunning full WLC, held-out, 8-commentary, 86-work, and 18-tractate Mishnah benchmarks.
- [x] [Compare trial substitutions on identical inputs](https://github.com/CrispStrobe/crisp-diacritics/blob/e0d98ed82d86bca8c9dfa2fb383b8293364ebc03/experiments/arabic-context/prose-report.json), score internal forms separately and verify zero changed Quran control segments.
- [x] Check whether articles and conjunctions are predictable in the eight Greek losses before ᾖ is selected. Evaluate on new works before changing defaults again. (Completed in `GR-GUARD-1` / [`experiments/greek-guards/report.md`](experiments/greek-guards/report.md): unseen losses are mainly `ἡ`/`ἤ` after optatives like `εἴη ἂν ἡ` (17–0) and elided particles; defaults kept unchanged pending fresh held-out validation.)
- [ ] Evaluate metre on an independently licensed, unseen collection and inspect the 97 remaining misses. Keep noncommercial editions out of the dataset.

### Paired reading changes, grouped by prediction

| Previous | Current | Gains | Losses |
|---|---|---:|---:|
| οὐ | οὔ | 64 | 0 |
| ἄρ | ἆρ | 42 | 6 |
| ἢ | ᾖ | 12 | 4 |
| ἤ | ᾖ | 2 | 0 |
| ἡ | ᾖ | 2 | 4 |
| לָשׁוֹן | לְשׁוֹן | 109 | 6 |
| יִתְבָּרֵךְ | יִתְבָּרַךְ | 72 | 0 |
| מְנַת | מְנָת | 7 | 0 |
| פָּרַס | פְּרָס | 3 | 0 |
| עִנְיָן | עִנְיַן | 2 | 9 |
| בְּעִנְיָן | בְּעִנְיַן | 2 | 12 |

These are edition matches for the same ten Greek and eight Hebrew works in the README. The two עניין forms together cost 17 net matches on these editions. This is diagnostic evidence for a new experiment, not an independent estimate of its benefit.

## 2026-12-26 — Polytonic Gentium 6.105

- [x] Preserve label sequences after marked articles and distinguish double-accent hosts before του. Compare 6.104 with 6.105 on [40 editions](README.md#2-ancient-greek--polytonic-gentium-6106). Add negative controls for ordinary articles, word prefixes and isolated capitals.
- [x] Carry protection through consecutive labels. Protecting only the first capital made four following letters acquire accents in the first candidate.
- [ ] Next, separate sentence-initial articles, disjunctions and vocatives on new passages. The masked capital control recovered only 24/60. Keep a separate false-positive count for labels.
- [ ] Distinguish numeral-only headings such as those in Dexippus from words ending a sentence before adding a punctuation rule.

## 2026-12-26 — preserve editorial choices and reduce runner demand

- [x] Add an optional Greek mode for mixed transcriptions. Leave words bearing a supplied polytonic vowel intact and complete wholly bare words. Check it against intact editions separately from pitch recovery.
- [x] Expose the same option in Dart, the CLI, web export and shared playground links. Compare the default against the 6.103 work tables.
- [x] Verify and publish a single build on main. Keep pull request tests read-only and preserve the rule byte comparison.
- The [intact edition audit](dist/benchmark_greek_intact.json) found 321 changes by default and 67 with ss08 over ten additional readings (219,138 words). No marked words changed with ss08. The 20 earlier readings informed the guard and are reported separately.
- [x] Review additions to bare words one at a time, flag potential Greek enclitics and count them in both edition sets.
- [x] The same 30 works yielded 8 possible enclitics in 85 remaining development changes and 1 in 67 additional changes. These are form matches, not judgments of correctness.
- [x] Check Greek pitch recovery separately in the playground. Cancel queued verification when a PR closes.
- [x] Inspect the 152 residual edits in source context. In development and additional texts respectively, 21 and 25 were literal lowercase του, and 16 and 19 were isolated capitals (18 in the *Mechanica* alone). All 28 Dexippus changes were followed by a full stop. These counts describe the source, without deciding whether a reading is correct.
- [x] Show adjacent words in review. Flag του separately from the font list because it can also stand for the article τοῦ. Flag single capitals as possible labels. The 30 works are now diagnostic material for these hints.
- [x] Check article and isolated-capital recovery on ten further readings before extending ss08. See the 6.105 results above.
- [ ] Compare independent pointed witnesses before extending the Hebrew lexicon.

### Hebrew cross-check on Rashi

The five Hebrew commentary files selected by [CrispFolio](https://github.com/CrispStrobe/CrispFolio/blob/0a628d9eb32c7b2de94ffb850e89ccd35151ff0a/packages/folio_import/lib/src/catalogue/biblical.dart) are Rosenbaum and Silbermann, 1929–1934, including the corrected vocalization of Numbers. Sefaria labels each file Public Domain. The corrections in Numbers are unattributed. Use these as edition comparisons. No independence from training is assumed.

| Book | Pointed words | Default exact | ss06 exact | Sefaria JSON SHA-256 |
|---|---:|---:|---:|---|
| Genesis | 33,536 | 27,997 | 27,225 | `cbc16a6a2593dc06289853feff799a27aa4c8a4efdf99c279cbf7c4faed5fd02` |
| Exodus | 33,948 | 28,409 | 27,798 | `87eb80777f73e10157b5d7adcf92cf3b76eb9d8914a3864bf2e77bfed46cbfb2` |
| Leviticus | 20,069 | 16,652 | 16,427 | `0eb026299faa291b600e51b3a4141ad71002be5561b481bfd12e6678eb666585` |
| Numbers | 21,380 | 17,960 | 17,602 | `8811df8cec380358fbe20449f6f1be7440ff7fa8f8869f5bd59c0ec64b881271` |
| Deuteronomy | 19,778 | 16,725 | 16,329 | `2da361007fb1d5da779f1343d35f9083a7d838a8b89668c956f1aee10d169031` |
| **Total** | **128,711** | **107,743 (83.71%)** | **105,381 (81.87%)** | |

Use `eval_hebrew_works.segments` on each JSON book and `predictions((line, False))` on the stripped reading with Niqqud Noto 2.006, switching `ss06` off and on. Count words with two or more letters and at least one original mark. Compare the entire predicted mark sequence with the edition, before adding any learned library readings. Unpointed quotations are outside this denominator. In each volume, the default reproduced more words. Keep Mishnah readings opt-in.

## 2026-12-26 — Niqqud Noto 2.006 and Polytonic Gentium 6.103

- The [current work tables](README.md#results-by-work) cover 57 Greek readings and 86 Hebrew editions. Twenty Greek works and seven Hebrew editions were new to this round. Keep these out of further tuning unless a new comparison set replaces them.
- Mishnah readings are optional. The [18 reserved tractates](dist/benchmark_mishnah.json) gained 3,368 exact matches over the current default. Keep the 43 development tractates separate and investigate disagreement with Saadia Gaon on a different edition.
- Greek short-word and context rules improved partial readings. Bare Herodotus fell from 96.39% to 96.38%. In five development works, already-marked input picked up three extra accents, including one on ἐστιν after οὐκ. Audit already-accented forms before extending the rule set.
- The playground can check a marked passage against an unpointed copy on the device. It reports exact agreement with a particular reading. Editorial variants still require human judgment.

## Earlier on 2026-12-26 — Input variants and Unicode export

- Rebuilt both fonts from the learned rules at `6e77804`. See [the reproduction commands and full measurements](README.md#rebuild-test--export-locally). No new training corpora are bundled.
- Hebrew context now survives both Unicode hyphens on all 287 applicable fixtures. Paired apostrophes in abbreviations, the distinction between dagesh and shuruq, and the behavior of long unknown words in known-only mode have dedicated tests. General word accuracy is essentially flat. Relative to the pre-#1 main branch, modern Hebrew gained 0.05 percentage points, classical Hebrew lost 0.01 and Dicta lost 0.02.
- Polytonic Gentium completes words with retained breathings, diaereses or subscripts. All 7,927 SBLGNT verses still reproduce from bare input, including a spelling test replacing ς with σ on both sides. Additional tests cover thin spaces, elisions and manual overrides.
- The [Clement comparison](dist/benchmark_greek.json) records gains and regressions. Next, examine the 322 newly incorrect readings after removing pitch accents. Keep the 45,656 supplied-mark words conflict-free and check that fixes also work on unseen prose. Audit additions to already accented text separately.
- The initial playground used the fonts directly and loaded the Dart rules only for explicit Unicode export. CI exercises the browser, compares 603 recorded shaping fixtures and checks the shipped rules against the fonts.

## Earlier on 2026-12-26 — Corpus checks beyond scripture

[Measurements by work](README.md#results-by-work) cover 805,667 Greek words and 79 Hebrew editions. Keep these reports tied to their specific font hashes. Separate future development examples from fresh evaluation witnesses.

- The first Mishnah tests motivated the reading-tradition option. In Kelim the Kaufmann edition’s רְבִּי often differs from the predicted רַבִּי. Ambiguous forms such as טְמֵאָה and טֻמְאָה need surrounding words. Investigate the lower accuracy of Kelim and Oktzin separately.
- The Greek tests highlighted ἡ versus ἢ in Pseudo-Dionysius and ἕν versus ἐν in Proclus. Audit short-word protection on pitch-stripped Plato and Aristotle. Added accents can be inappropriate on fully marked input, so retest both conditions.
- Unpointed Samuel ibn Tibbon and Midrash works measure coverage. To measure correctness, use independently checked samples with explicit edition conventions.

## Next

Taken on 25 December 2026 by `claude/zen-faraday-sl211x`:

1. **Aramaic of the Midrashim and the Tosefta**: most of what is still unknown there and stands more than a few times.
2. **Full spellings with two prefixes** (`שיחוייב`, `בביטול`): `derive_full_spellings.py` leaves them out, since a
   ב, כ or ל may or may not contain the article.

## 2026-12-25: CrispFolio unvocalized Greek and Hebrew test

Tested the `dist/` fonts at commit `4ac5d9a` against two newly mirrored corpora in
`cstr/crispfolio-sources` (catalog commit `1b5df9542c4a11e82f44c8b20be62c5bb045c9f2`):

- **Byzantine NT (Greek, unaccented):** 27 books of the Robinson-Pierpont Byzantine
  Textform (RP2018 with 2023 adjustments), `authors/new-testament/works/<book>/byztxt-rp2018-2023/grc-unaccented-tei.xml`,
  3.69 MB, 7,957 verses, 140,149 words, 690,527 letters. Source pin:
  `byztxt/byzantine-majority-text@ec71074459e13b7ef9c3831fcc804d5e364f2dfc`, public domain / CC0 1.0.
- **Project Ben-Yehuda (Hebrew, unpointed):** 715 public-domain works from the
  `txt_stripped` dump, `authors/<author>/works/pby-<id>/project-ben-yehuda/he-plain.txt`,
  22.76 MB, 2,406,885 Hebrew word tokens. Source pin:
  `projectbenyehuda/public_domain_dump@5e4277fead7b565f32cc4b352abd3565023a77d8`; per-entry rights
  check from `HeOCR/htext@dfd22d675b41a2f69730606c99980ed32d5d830b`.

Methods: end-to-end HarfBuzz shaping of the raw text with `dist/PolytonicGentium.ttf` and
`dist/NiqqudNoto.ttf`, plus Chromium/WOFF2 rendering of real corpus passages. For Greek the
ground truth is byztxt's accented CSV at the same pin; for Hebrew it is Project Ben-Yehuda's
parallel partially-pointed `txt/` edition (the PBY dump's `txt_stripped` is the test input).

### What works

- Both fonts load and shape the new texts in HarfBuzz and Chromium with no missing glyphs.
  RTL Hebrew and its punctuation, maqqef and gershayim render in order; Greek final sigma is kept.
- Manual marks are preserved in the feature checks; live grave/enclitic rules, Title Case vs
  ALL-CAPS (`ΚΑΤΑ ΙΩΑΝΝΗΝ`), Greek `ss02`/`ss03`, Hebrew `ss01`/`ss02` and the COLR palettes work.
- PBY unpointed Hebrew is readable when vocalized: 2,385,094 of 2,406,885 word tokens (99.1%)
  receive at least one mark; average shaping cost in this Python/HarfBuzz test was about
  4,332 words/s (555.6 s for the whole corpus, single thread).
- Byzantine Greek shaping cost is about 6,700-7,700 words/s (18-21 s for all 27 books).

### Problems found

#### Polytonic Gentium on Byzantine Greek

1. **Lower accuracy on Byzantine text than the SBLGNT benchmark.** With punctuation and case
   kept from the accented edition, the 7,957 verses / 140,149 words gave:
   - word exact **98.890%**; grave/acute-normalized **99.060%**; breathings+iota kept **99.700%**;
   - verse exact **83.81%** full, **85.72%** with grave/acute normalized.
   The SBLGNT benchmark is 99.9997% character accuracy / 99.9748% exact verses. About 898
   pitch-accent, 420 breathing/iota and 237 grave/acute word mismatches remain on the Byzantine
   text. Training coverage does not extend far enough into Byzantine orthography and names.

2. **Recurring lexical/name errors.** Frequent examples from the punctuation-preserving run:
   - `Ἱερουσαλήμ` -> `ἰερουσαλήμ` (rough breathing lost; 62 occurrences in the top list, plus
     grave variants);
   - `Πιλάτος` -> `πιλᾶτος` (acute vs circumflex; 39 occurrences);
   - `Καπερναούμ` -> `κἄπερναούμ` (false crasis, 13);
   - `Βαρνάβας` -> `βαρναβᾶς` (11), `θλίψις` -> `θλῖψις` (10), `ἔγειραι` -> `ἐγεῖραι` (12),
     `ζῇν` -> `ζῆν` (12), `εἷς` -> `εἰς` (13), `ἀγαπᾷν` -> `ἀγαπᾶν` (8),
     `Ἀνανίας` -> `ἁνανίας` (8, wrong breathing);
   - `Ἀμών` -> `ἁμῶν` (wrong name/vowels), `Ἡρῴδης` -> `ἡρώδης` (iota subscript lost),
     `ὤν` -> `ὢν` (1:10/other forms);
   - `ἐστίν`/`ἐστὶν` sometimes leaves the pitch accent off (`ἐστιν`; 68 cases in the top list)
     and `καί`/`καὶ` disagrees with the Byzantine accentuation convention (77 + 8 cases).
   - Contextual readings that need more than a word lexicon: `ὃ` -> `ὁ`, `τί` -> `τι`,
     `τίς` -> `τις`, `οὗ` -> `οὐ`, `σοῦ` -> `σου`.

3. **Unpunctuated, all-lowercase source interacts badly with live context rules.** The official
   byztxt unaccented TEI (what CrispFolio mirrors) contains only `<w>` words: no punctuation and
   no capitalisation. Shaped directly, the same 140,149 words give only **97.015% exact words**,
   **61.90% exact verses**, and **2,828 grave-only mismatches**: the font cannot see the verse
   end or the punctuation before which the accented edition keeps an acute. Examples: `αυτον`
   becomes `αὐτὸν` where the edition has `αὐτόν`, `δε` becomes `δὲ` for `δέ`, etc. This is partly
   a corpus limitation and partly a need for a feature/option to control contextual grave and
   enclitic resolution when punctuation is absent. It also means the rendered text stays
   lowercase and unpunctuated.

4. **No all-caps/case restoration is possible** from the unaccented TEI because the source has
   discarded case; only lower-case inputs were therefore exercised on the new Greek corpus.
   Case rules themselves pass on synthetic Title Case/ALL-CAPS checks.

5. **Default COLR palette writes auto-added marks in blue.** In Chromium and Flutter the
   writing-aid marks use palette 0 (blue) while base letters use the text colour. That is useful
   as an aid, but a reader wanting black ink needs a palette selection or palette-1 default; CSS
   `font-palette` can select it, while Flutter's default rendering uses palette 0 and needs a
   deliberate app-side decision.

#### Niqqud Noto on modern/literary unpointed Hebrew (Project Ben-Yehuda)

1. **High conflict rate with modern/literary Hebrew pointing.** PBY's `txt/` pointing is
   partial, so exact full-mark comparisons understate compatibility. Two measures:
   - all 682 works with any pointing: 171,402 human-pointed words aligned; exact mark tuple
     **40.94%**, letters **63.89%** (70,163 exact words; 460,621/721,019 exact letters);
   - a conservative compatibility check on the 120 most-pointed works (337,640 human marks;
     133,742 matched pointed words): exact **42.68%**; **67.85%** non-conflicting with every
     human mark on a letter; **32.15%** conflicting (41,147 vowel conflicts, 1,845
     dagesh/shin/sin conflicts). Human-unmarked letters were ignored, so this is a lower bound
     on conflicts.

2. **Contextual homographs are resolved with Biblical/lexical priors, often wrongly for modern
   prose.** Frequent conflicts in the sample (gold PBY -> font output):
   - `את` `אַתְּ` (you f.s.) vs `אֶת` (object marker) — 249;
   - `אל` `אֵל` (God) / `אַל` (not) vs `אֶל` (to) — 187 + 128;
   - `הנה` `הֵנָּה` vs `הִנֵּה` — 174;
   - `לו` `לוּ` (if only) vs `לוֹ` (his) — 133;
   - `עם` `עָם` (people) vs `עִם` (with); `אם` `אֵם` (mother) vs `אִם` (if);
   - `שם` `שֵׁם` (name) vs `שָׁם` (there); `דבר` `דַבֵּר` vs `דִּבֶּר`;
     `רצח` `רֶצַח` vs `רֹצֵחַ`; `אדוני` `אֲדוֹנִי` vs `אֲדוֹנָי`;
     `אתה` `אָתָּה` vs `אַתָּה`; `אני` `אָנִי` vs `אֲנִי`; `מות` `מָוֶת` vs `מוֹת`.
   These are real reading errors in modern Hebrew, not merely missing partial marks.

3. **Dagesh and shin/sin rules differ from modern/PBY conventions.** 1,845 conflicts in the
   compatibility sample involve dagesh or shin/sin. Examples: `בֶּן` -> `בֶן`, `דָּעַת` ->
   `דָעַת`, `כָּבְדָה` -> `כָבְדָה`, `בְּעִקְּבוֹתָי` -> `בְעִקְּבוֹתַי`, `יִטְּשׁוּכֶם` ->
   `יִטְשׁוּכֶם`, plus differing dagesh placement in words such as `אוכל` and `משתלמים`.

4. **Foreign names, loanwords and Yiddish/Hebrew-script words get fabricated Biblical
   vocalisations instead of being left unpointed or treated specially.** Examples from PBY:
   - `חוואלסון` -> `חוָואֲלִסוֹן` (gold `חוואָלסון`);
   - `ערראנד` -> `עָרְרְאֶנְד`; `בראפמאן` -> `בְּרֹאפָמָאֵן`;
   - `קליאטשקא` -> `קְלֵיאַטְשִׁקָא`; `צימרמאן` -> `צִימְרְמָּאֵן`;
   - German names in PBY's *Wilhelm Tell*: `הרמן` -> `הָרְמֹּן`, `קונרד` -> `קוֹנִּרַד`,
     `שמיד` -> `שֶׁמִּיָּד`, `וילהלם` -> `וִילְהֵלְם`.
   Unknown/OOV words should not be guessed by the same biblical fallback as known Hebrew words.

5. **Modern vocabulary still falls back to biblical readings.** Examples from the corpus:
   `מחשב` -> `מְחַשֵּׁב` ("computes/thinker") instead of modern `מַחְשֵׁב` ("computer");
   `מוזיאון` -> `מוּזִיאֵוֹן`; `אוניברסיטה` -> `אוּנִיבֶרְסִיטָה`;
   `טלפון` -> `טֵלֵפוֹן`; `תיכף` -> `תֵּיכֶף`. The built-in lexicon/rules are Tanakh-
   and classical-oriented, not modern Hebrew.

6. **Acronyms and abbreviations are vocalised as ordinary words (or left inconsistently
   untouched).** Observed:
   - `ש"ץ` -> `שֶׁ"ץ`, `לפנה"ס` -> `לְפִנָּה"ס`, `רמב"ם` -> `רָמְבָּ"ם`, `תנ"ך` -> `תָּנָ"ךְ`,
     `וכו'` -> `וְכוּ'`, `א״ב` -> `א״בְּ`;
   - `ז"ל`, `ע"י`, `בס"ד`, `ח"י`, `ר'` stay unpointed.
   A gershayim/geresh/acronym rule is needed and an option to leave abbreviations alone.

7. **Single-letter words can remain unpointed.** E.g. `ג`, `א`, `י`, `ב`, `ה` in PBY's
   pointed text get no marks from the font; 171 human-pointed word tokens in the corpus-wide
   comparison received no font mark at all.

8. **The Tetragrammaton is vocalised as `יְהוָה`.** This may be unacceptable or misleading for
   readers; provide a policy/option (leave unpointed, or user-selected reading) rather than a
   fixed default.

9. **No modern vs biblical mode or partial-marking option.** Besides `ss02` (raw consonantal),
   there is no way to ask for only dagesh/shin dots, to leave OOV words bare, or to suppress
   vocalisation of proper names/acronyms. A default reader that points all modern prose will look
   noisy and frequently wrong even where the marks are valid in some other Hebrew period.

#### Both fonts / integration

- Auto-added marks render in writing-aid blue (palette 0) in Chromium and Flutter; manual marks
  stay in the text colour. Select palette 1 (black ink) or expose the writing-aid palette as an
  app option if the reading view should keep normal ink.
- Shaping speed in HarfBuzz is modest rather than interactive-fast: about 4.3k Hebrew words/s
  and 6.7-7.7k Greek words/s in these single-thread tests. This is fine for a page but should be
  measured in Flutter/WebKit/WASM for large passages and low-end phones.
- No missing-glyph or layout failure was seen on the new corpora; automatic tests for corpus-level
  shaping are not yet part of this repository.

### What came of it

Measured with `scripts/eval_corpora.py`, which refuses to run on other commits of the two sources than the pinned ones. Numbers are in the README.

**Greek**

- **1, 2 (accuracy, names): fixed.** The Byzantine New Testament is now in the training and in the exact rules. Exact verses with punctuation: 86.5 % → 97.1 %. It is no longer a held-out text, so this says that the edition is reproduced, not that the font does better on others; the held-out sets are unchanged. The 240 clauses that remain have the same words in both editions and other accents or breathings (`Ἰερουσαλήμ` / `Ἱερουσαλήμ`, `Πιλᾶτος` / `Πιλάτος`). There SBLGNT wins, and so it does for a name that stands alone.
- **3 (no punctuation): option.** `ss06`, in Dart `MarkOption.acuteForGrave`, writes an acute wherever the font would add a grave. Compared in the same way, 93.4 % of the bare verses are right, before 86.6 %.
- **4 (case)**: cannot be restored, as noted above.

**Hebrew**

- **1, 2 (literary Hebrew): better, not solved.** The pointed works of Project Ben-Yehuda are in the training, except those of the authors used in the test. Words in conflict with the marks of the partly pointed works: 31.2 % → 26.3 %. Most of what is left needs the sentence, not the two neighbours that a font can look at. Rules with the endings of the neighbouring words were tried and gave nothing; twice as many rules would give 0.4 points.
- **3 (dagesh, dots of shin): better.** `ss05` shows only these.
- **4 (foreign names): option.** `ss03`, in Dart `MarkOption.knownWordsOnly`, leaves words bare that are not in the lexicon. Of the guesses at such words only a fifth is right in every point.
- **5 (modern words): fixed** for the examples and a few more in `scripts/hebrew_phrases.txt`. `טֵלֵפוֹן` is the form of the Academy of the Hebrew Language and stays.
- **6 (abbreviations): fixed.** They stay bare, with Hebrew or ASCII marks, but for `וכו׳` and `וגו׳`.
- **7 (single letters): kept bare** on purpose. Alone they are numerals, list labels or initials.
- **8 (Tetragrammaton): option.** `ss04`, in Dart `MarkOption.divineNameBare`.
- **9 (modes): `ss01` to `ss05`**, which can be combined.

**Both**

- **Colour.** Blue stays the default, since the point of the fonts is to tell added marks from typed ones. Palette 1 is black. Apps whose text engine cannot choose a palette (Flutter) should write the marks into the text with the Dart package; then they are ordinary marks in the colour of the text.
- **Tests:** `tests/test_fonts.py` has the examples from above (plus COLR/hmtx alignment and maqqef-exclusion regression checks).

## 2026-12-25 later: additional Greek editions and Sefaria Hebrew works

CrispFolio added more unvocalized texts and spot-checked both fonts on them (at `4ac5d9a`):

- **`greek-nt-editions`** (135 books): Westcott–Hort, Elzevir, Stephanus, Scrivener and
  Antoniades from `byztxt` (public domain, converted from Beta Code to Unicode). All sample
  passages shape with PolytonicGentium without missing glyphs. The same Byzantine/name errors
  seen on RP2018 occur (e.g. `ιερουσαλημ` -> `ἰερουσαλήμ` rather than `ἱερουσαλήμ`,
  `πιλατος` -> `πιλᾶτος`, `καπερναουμ` -> `κἄπερναουμ`). The unpunctuated editions
  (Westcott–Hort, Elzevir, Stephanus, Scrivener) suffer the same live grave-flip problem as the
  mirrored RP TEI; Antoniades keeps punctuation and bracketed readings. All-CAPS edition headings
  (`[ΤΟ ΚΑΤΑ ΜΑΤΘΑΙΟΝ ...]`) are left unaccented by design. (Byzantine training + `ss06` now
  address most of these; cross-edition spot-check on Westcott–Hort/Stephanus/Antoniades remains.)
- **Sefaria Hebrew works** (43): 33 unpointed Tosefta tractates (Lieberman edition, CC BY 4.0)
  and 10 unpointed public-domain classics (Shulchan Arukh, Guide for the Perplexed, Eight
  Chapters, Akeidat Yitzchak, Wars of the Lord, HaEmunot veHaDeot, Ohr Hashem). NiqqudNoto
  renders them without missing glyphs, but the same modern/rabbinic problems occur; for
  example Tosefta Berakhot 1:1 `מאמתי` is vocalized `מַאֲמִתִּי` instead of the intended
  `מֵאֵימָתַי` reading, and acronyms/abbreviations such as `עכו"ם` and `עכ"פ` previously got lexical
  vocalisation (acronyms with gershayim/quotes are now kept bare). These corpora should be added
  to the reproducible conflict benchmark.

### 2026-12-25 later additions: Midrash and minor tractates

CrispFolio also added 21 Sefaria midrashim and 13 Vilna minor tractates (34 unpointed Hebrew/Aramaic
works). Spot checks with NiqqudNoto show no missing glyphs; manual niqqud embedded in biblical
quotations inside Bereshit Rabbah is preserved. Aramaic words in minor tractates still receive
ordinary Hebrew vocalisation, and some works are only partially pointed in Sefaria. Include these
collections in the planned Hebrew conflict benchmark.

### Rabbinic Hebrew (2026-12-25, later)

`eval_corpora.py rabbinic` reads the 77 Sefaria works (33 tractates of the Tosefta, 21 Midrashim, 13 minor tractates,
10 classics) at commit `8e8c3981` of `cstr/crispfolio-sources`. They have 194 pointed words among 5 million, so there
are no conflicts to count. It counts the words that the lexicon knows instead, and lists the others.

- **The commonest words were wrong.** The Rambam of Mechon Mamre is more than half of the Rabbinic training text and
  follows a tradition of its own: `אֵלָא`, `שְׁאֵין`, `שְׁהוּא`, `אֵינוּ`, `שֶׁנֶּאֱמָר`. Its forms won everywhere. 220 of them
  (`scripts/hebrew_rambam_forms.tsv`) become the usual ones when the text is read. The list was found by comparing with
  the other training texts and gone through by hand, since some differences are other words (`לָעֲזָרָה`, `טֶבֶל`).
- **Full spellings, names and Aramaic**: `scripts/hebrew_rabbinic.txt` has the commonest ones, pointed by hand, among
  them `מֵאֵמָתַי`, `חֲבִירוֹ`, `דְּמַיי`, `יוֹסֵה`.
- Result: 3.0 % of the words of the Tosefta and 1.9 % of those of the Midrashim are pointed differently, nearly all for
  the better in the list of the commonest. Known words in the Tosefta: 93.3 % → 94.6 %. Held-out sets: classical
  82.93 → 83.00 % of words, Dicta 76.03 → 76.06 %, modern 83.65 % as before, Tanakh exact as before.

### Full spellings from the words that are known (2026-12-25, evening)

`derive_full_spellings.py` points the words of the Sefaria works that the training does not have, by those that differ
from them only in a vav or yod or in a conjunction: `מקודשת` by `מְקֻדֶּשֶׁת`, `שיתחייב` by `יִתְחַיֵּב`. It takes only what is
clear, 1,806 words, and they are in `scripts/hebrew_full_spellings.txt`. The commonest 700 were gone through by eye; 138
that it misses or gets wrong are now pointed by hand in `scripts/hebrew_rabbinic.txt`.

- The rules find 95 % of the full spellings that the training does have, when these are hidden from them.
- In the held-out texts, 122 of the new words stand 157 times. 53 were right before, 123 are now. The rest are mostly
  other words with the same letters, and forms that these texts point without a dagesh.
- Known words: Tosefta 94.6 → 95.6 %, Midrashim 95.3 → 95.8 %, others 94.8 → 95.6 %. Hebrew numerals (`יא`, `טז`) count as
  unknown words there and are rightly left to themselves.
- Held-out sets: classical 83.00 → 82.99 % of words, Dicta 76.06 → 76.04 %, modern 83.65 → 83.70 %, Ben-Yehuda 81.23 →
  81.24 %, Tanakh exact as before. The font has the same size, since rare words made room.

### Five other editions of the Greek New Testament (2026-12-25, later)

`eval_corpora.py greek-editions` aligns Antoniades, Elzevir, Scrivener, Stephens and Westcott-Hort verse by verse with
the accented Robinson-Pierpont and SBLGNT. Both are in the training, so this shows how the font copes with other
readings and missing punctuation, not how it does on unseen text. It found two faults:

- **`δι` → `δἰ`, `παρ` → `παῤ`.** Some Perseus texts and all of UD Perseus write the apostrophe of an elision as a smooth
  breathing. `prepare_greek_data.py` writes an apostrophe now, in the test sets too (531 lines of UD Perseus, 97 of
  Perseus). The numbers for these two sets are therefore not quite comparable with older ones.
- **`δι’ ου` → `δι’ οὐ`, `μεθ’ ων` → `μεθ’ ὢν`.** For the font an apostrophe ended the clause, so the relative after an
  elided preposition was read without it. A new pass (2E, 1,510 rules) knows the word before the apostrophe.

| Words right (old and new font on the same tests) | before | after |
|---|---:|---:|
| Antoniades, `ss06`, grave as acute | 99.91 % | 99.96 % |
| Elzevir / Scrivener / Stephens | 99.83 % | 99.88 % |
| Westcott-Hort | 99.82 % | 99.87 % |
| SBLGNT verses exact | 7,924 | 7,927 of 7,927 |
| Perseus, held-out works | 94.25 % | 94.34 % |
| UD Perseus (Athenaeus) | 93.44 % | 93.48 % |
| UD PROIEL (Herodotus) | 96.38 % | 96.39 % |

### Still open

- [ ] Rabbinic Hebrew: about 4 % of the words of the Tosefta and the Midrashim are unknown to the lexicon, mostly Aramaic, rare full spellings and names. There is no pointed text of this kind to measure with, other than the 194 pointed words in the 77 works.
- [ ] `לעזר` in `רבי לעזר` is read as the verb (`לַעֲזֹר`). Editions point the name in different ways, so somebody has to choose.
- [ ] Hebrew homographs that depend on the sentence (`את`, `אל`, `עם`, `דבר`). This needs a model, not a font.
- [ ] Shaping speed in WebKit and on slow phones. Measured so far on desktop CPU: HarfBuzz (README), the Dart package (`dart/benchmark/speed.dart`: ~20k words/s warm for Hebrew, Greek, and Arabic), and headless Chromium WOFF2 forced layout (Hebrew: 14.8 ms / 105 words, 125.6 ms / 1,050 words; Greek: 31.0 ms / 108 words, 293.6 ms / 1,080 words).

### Completed (2026-12-25)

- [x] **Greek church fathers measured:** `eval_corpora.py fathers` sets Clement of Alexandria (*Patrologia Graeca* 9, 106,174 words, none of them in the training). 91.56 % of the words are right, 93.44 % with graves as acutes, 96.8 % in breathings and iota subscripts; the held-out classical works reach 94.34 %. Twenty million words of 100 other volumes were tried as training and left out again: as ordinary texts they bring 0.7 points for Clement and take 0.3 to 0.4 from the classical authors, and if they only add words and pairs that no other text has, they bring 0.2 points for a font that is an eighth larger. What remains wrong are words that only the sense tells apart (`ἡ`/`ἤ`, `ὅ`/`ὁ`, `τίς`/`τις`), Migne's own spellings (`ζῶον`, `ζῇν`, `Μωϋσῆς`) and slips of the transcription (`ἐπτά`).
- [x] **Dart `removalOf` / `withoutMarks` partial-range support:** added optional `{int start = 0, int? end}` to `removalOf()` and `withoutMarks()` in `dart/lib/src/marks.dart` (matching `Diacritizer.changes`, `betaCodeChanges`, and `LatinToArabic.changes`) while preserving script context from before `start` and keeping deletions strictly within `[start, end)`, with unit tests in `dart/test/marks_test.dart`.
- [x] **Dart Beta Code round-trip (`greekToBetaCode`) & stray-mark preservation:** added `greekToBetaCode()` to `dart/lib/src/beta_code.dart` (Perseus/TLG mark ordering and capital `*` placement), preserved stray non-Greek marks outside letters in `betaCodeToGreek()`, added `--to-beta` on `dart run crisp_diacritics beta`, and added round-trip tests in `dart/test/beta_code_test.dart` and `dart/test/cli_test.dart`.
- [x] **Playground Unicode codepoint inspector, keyboard tabs, scroll sync & word/mark badges:** added a strict-CSP `U+XXXX` codepoint pill strip to the Zero Text Mutation Proof inspector, WAI-ARIA `ArrowLeft`/`ArrowRight`/`Home`/`End` keyboard switching on the language tablist, synchronized side-by-side scrolling, and live `N words · M marks` playground badges.
- [x] **Repeatable headless Chrome E2E test suite (`tests/test_site.py`):** committed Playwright browser verification covering font loading, zero console/network errors, `Strip Marks`, combinable `ss01`–`ss06`, live CSS generation, `Share Link` round-trip, codepoint inspector, keyboard tabs, side-by-side scroll sync, and mobile `375px` zero-overflow (skipping cleanly when Chrome/Playwright is absent).
- [x] **CI concurrency & README consistency:** added `concurrency` (`cancel-in-progress: true`) and `dart format --output=none --set-exit-if-changed .` to `.github/workflows/ci.yml`, removed the stale "Three SBLGNT verses" limit in `README.md`, and documented the `dart run crisp_diacritics` CLI and `MarkOption.dageshAndShinOnly`.
- [x] **Dart `LatinToArabic` URL/email/identifier protection & rule caching:** guarded `LatinToArabic._pieces` so `convert()`/`changes()` leave URLs, emails, dotted identifiers, and snake_case tokens untouched while still converting sentence-final words, pre-parsed `_capitals` once in `latin_arabic_rules.dart`, and added unit tests in `dart/test/latin_arabic_test.dart`.
- [x] **Playground page-wide Light/Dark theme toggle:** added a strict-CSP `html[data-theme="dark"]` theme (honoring `prefers-color-scheme: dark` and `localStorage`) with a header toggle button in `web/index.html`, `web/style.css`, and `web/app.js`, verified in `tests/test_site.py`.
