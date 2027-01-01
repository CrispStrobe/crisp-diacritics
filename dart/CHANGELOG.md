## 0.3.3 (2026-12-31)

- Updated `greek.cdr` to **Polytonic Gentium 6.109** (`GR-HQ-2`): added partial-word obligatory Ancient Greek phonological rules — `οὔ` before explicit punctuation (Smyth §180a), orthotone `ἔστι(ν)` after `εἰ`, `καί`, and `ὡς` alongside `οὐκ` (Smyth §187b), proclitic acute before an unaccented enclitic (`εἰ`, `οὐ`, `ὡς`, `ἐν`, `εἰς`, `ὁ`, `ἡ`, `οἱ`, `αἱ`, Smyth §183e) with `MultipleSubst` marker output for exact HarfBuzz/Dart/`ss02` parity, disyllabic enclitic `ἐστί(ν)` / `εἰσί(ν)` accent retention after paroxytone words (Smyth §183c), and circumflex/precomposed-accent recognition in `Pass 5B-0`.

## 0.3.2 (2026-12-31)

- Updated `greek.cdr` to **Polytonic Gentium 6.108** (`GR-GUARD-2`): modal `ἂν ᾖ` now runs after `Pass 2B` next-bigrams so learned `ἡ` + feminine-noun/genitive bigrams (`εἴη ἂν ἡ ψυχή`) take priority while preserving `ἂν ᾖ` elsewhere (`ἕως ἂν ᾖ`) and `ἐὰν ᾖ`.

## 0.3.1 (2026-12-31)

- Added `latinMarkChanges`, `reverseLatinMarkChanges`, `latinMacronRemovals`, and `withoutLatinMacrons` to validate, reverse, and selectively strip Latin vowel macrons while protecting existing marks, accents, breves, Greek macrons, and case.
- Added `latin --strip` (with optional `--changes` JSON spans and `-i`/`-o` file I/O) to `bin/crisp_diacritics.dart` for selective Latin macron removal.
- Added CLI `--check` (with optional `--json` and Greek `--pitch-only`) offline mark-accuracy evaluator and `-V`/`--version`, with word-alignment hardening for standalone Arabic recitation letters (`U+06E5`/`U+06E6`).

## 0.3.0 (2026-12-29)

- Updated Hebrew and Greek rule assets to match Niqqud Noto 2.008 (`ענין זה` construct fix) and Polytonic Gentium 6.107 (boundary-aware `ss08` context and grave flip).
- Added `MarkOption.mishnah` (`--mishnah`), `MarkOption.bareWordsOnly` (`--bare-words`), and CLI `--rules <path>`, `--strip-only <kinds>`, `--changes` (JSON `TextChange` spans), and `-i`/`--input` + `-o`/`--output` UTF-8 file I/O.
- Improved pitch recovery on short Greek forms, including ἑν, Ὠ and οὐκ ἐστιν.
- Preserved context across Hebrew hyphens and Greek editorial spacing, completed partially marked Greek and corrected shuruq filtering in reduced and dots-only Hebrew.
- Added regression checks for manual pointing, Unicode punctuation, CLI options and partial input.

## 0.2.0

- Hebrew: 1,900 more full spellings of Rabbinic texts, `מקודשת`, `חייבין`, `שיתחייב`.
- Vowel signs for Arabic by the rules of Tashkeel Kitab, with or without case endings.
- `LatinToArabic`: Arabic typed as it sounds, `mar7aba` for مرحبا.
- `MarkOption`: Hebrew words that the lexicon lacks or the Tetragrammaton stay bare, Greek graves become acutes.
- `LatinToArabic.changes` and `betaCodeChanges` tell what a conversion changes, so that formatting can stay.
- Rules for Hebrew and Greek learned from more texts.

## 0.1.0

- Points for Hebrew and accents for Ancient Greek by the rules of the fonts, removal of marks by kind, keyboard layouts, palettes, Beta Code.
