## 0.3.11 (2027-01-01)

- Updated `greek.cdr` to **Polytonic Gentium 6.115** (`GR-HQ-8`): added scoped proclitic `ἐκ → ἔκ` before unambiguously enclitic `τε`/`γε`/`τ’`/`θ’`/`γ’` (`Smyth §183e`, `98.8%` on train, keeping `ἐκ τινῶν` orthotone), tagged `enclitic_space` in `Pass 5B-0` before elided `θ’`/`μ’`/`ῥ’` and Ionic `μευ`, fixed `Pass 4C` enclitic throwback across retained iota subscript (`Μενέλεῴ τε`), added `Pass 4C-3` (`Smyth §185` enclitic chains guarded against already-accented followers such as `ἐστίν`/`φησίν`/`σοῦ`), added `Pass 4B-3` (`Smyth §175` anastrophe of `πέρι`/`πάρα`/`μέτα`/`ἄπο`/`ὕπο` before clause-ending punctuation, guarded against `..` ellipses), and added high-purity syntactic guards (`Πῇ`/`πῇ`, capitalized `Ἆρ’`, `ἦ μάλα`, `ὅτι εἰσί(ν)`, and `οἶδ’ ὅ`).

## 0.3.10 (2027-01-01)

- Updated `greek.cdr` to **Polytonic Gentium 6.114** (`GR-HQ-7`): extended `Pass 4D` (`Smyth §183c`) with paroxytone-dative `-ᾳ`/`-ῃ`/`-ῳ` backtrack (`λόγῳ ἐστίν`, `τούτῳ ἐστίν`, `ἐνεργείᾳ ἐστίν`, `ἑτέρᾳ ἐστίν`) and 12 unaccented disyllabic enclitics after paroxytones (`τινός`, `τινί`, `τινά`, `τινές`, `τινῶν`, `τινάς`, `ποτέ`, `ποθέν`, `φησί`, `φησίν`, `φασί`, `φασίν`, `98.8%–100.0%` on train, guarded against double-accenting), accented `εἰσί(ν)` at clause start (`,.;:!?··;(—–` `100%`, capitalized `Εἰσί(ν)` `100%`) and after `ὡς` (`96.2%`, with `Pass 5B-0` space clearing), added `ἦ` formulas (`ἦ δ’`, `ἦ μήν`, `ἦ μέν`, `ἦ ῥα`, `98.0%–100.0%` on train) in `typed_guard` on `ἠ`/`Ἠ`, tagged `enclitic_space` before elided enclitics `γ’`/`τ’` (`οἷόν τ’`, `ὅ γ’`, `οἵ τ’`, `καλός γ’`), extended `Pass 4B-2a` to subscript + final `ς`/`ν` (`-ᾷς`, `-ᾷν`, `-ῇν`, `-ῷς`, `-ῷν`, `99.6%` on train), and added `ὅ οἱ` to `Pass 4C-1`.

## 0.3.9 (2027-01-01)

- Updated `greek.cdr` to **Polytonic Gentium 6.113** (`GR-HQ-6`): fixed `Pass 4B-2a` earlier-accent protection for words containing `ρ` (moving Attic `πρῴ`/`Πρῴ` to a dedicated 1-rule post-pass restore), added `Pass 4B-2d` (Smyth §183a drop of stale final enclitic-throwback acute on `-ᾳ`/`-ῃ`/`-ῳ` after a penult acute, fixing `ἑτερᾳ τε → ἑτέρᾳ τε` and `ἐνεργειᾳ ἐστιν → ἐνεργείᾳ ἐστιν`), and added 40 train-verified (`99.7%–100.0%` purity) conflicting-breathing/iota-subscript/diaeresis forms to `typed_guard` (`εἷς`, `οὕς`, `ἑνί`, `ἠδέ`, `οἵδε`, `αἵδε`, `ὅδε`, `αὗται`, `αὐτῇ`, `αὑτῇ`, `κᾆτ`, `κᾆτα`, `ἐρωτᾷ`, `ἐρωτᾷς`, `ἀπαντᾷ`, `ἕκτος`, `ἐπαίνῳ`, `αἴρει`, `αἴρειν`, `αἱρεῖ`, `αἱρεῖν`, `αἱροῦσι`, `αἱροῦσιν`, `ἡδεῖς`, `εὑρεθῇ`, `ἀπόρῳ`, `ἀδίκῳ`, `ὅρῳ`, `ὄκνῳ`, `ἐᾷς`, `ἐᾷν`, `ἀφέλῃς`, `ἀφέλῃ`, `ἀξίῳ`, `ἑῇ`, `ἱστῷ`, `ἱκανῷ`, `ἐΰ`, `ἐύ`, `υἱέϊ`).

## 0.3.8 (2027-01-01)

- Updated `greek.cdr` to **Polytonic Gentium 6.112** (`GR-HQ-5`): added Smyth §176 (`Pass 4B-2b`, penult circumflex → acute before long final `-ᾳ`/`-ῃ`/`-ῳ`, `99.999%` on train: `μοῖρᾳ → μοίρᾳ`, `θεῖᾳ → θείᾳ`, `οἰκεῖᾳ → οἰκείᾳ`, `οἷᾳ → οἵᾳ`), Smyth §163 (`Pass 4B-2c`, antepenult → penult acute shift before long final `-ᾳ`/`-ῃ`/`-ῳ`, `99.9%+` on train: `ἕτερᾳ → ἑτέρᾳ`, `δεύτερᾳ → δευτέρᾳ`, `ἐνέργειᾳ → ἐνεργείᾳ`, `ἀλλότριᾳ → ἀλλοτρίᾳ`, preserving Attic `-εῳ` such as `Μενέλεῳ`/`ἵλεῳ` and `Ἅιδᾳ`/`Ἅιδῃ`), initial-diphthong double-breathing guard in `Pass 5A` (`οἱῳ → οἵῳ`), and 13 train-verified retained-mark `typed_guard` forms (`ὤν`, `ᾇ`, `οὖς`, `ἥπερ`, `ἤπερ`, `οὐδεμιᾷ`, `μηδεμιᾷ`, `πάϊς`, `ἐρεῖς`, `ἑήν`, `πρῴ`, `εἰδῇ`, `παιδιᾷ`).

## 0.3.7 (2027-01-01)

- Updated `greek.cdr` to **Polytonic Gentium 6.111** (`GR-HQ-4`): added train-verified (`greek_perseus_train.txt`) word-final iota-subscript acute → circumflex conversion (`Pass 4B-2`, Smyth §214/§216, fixing pitch-removed dative singulars such as `ψυχῃ → ψυχῇ`, `πολλῃ → πολλῇ`, `ἀρετῃ → ἀρετῇ` before `Pass 4C` enclitic throwback), 11 retained-mark `typed_guard` forms including multi-mark words (`ὧν`, `αὕτη`, `αὐτή`, `ταὐτά`, `ἕξ`, `ἥδε`, `αὐταί`, `ἑκάστη`, `ὁρᾷ`, `ἐᾷ`, `μιᾷ`), `εἶ` before strong punctuation (`. ; ; · · ! ?`, guarded against scholarly ellipses `..` such as `Καὶ εἰ...`), Smyth §187c elision retention (`apostrophe` + `ἐστι(ν)`/`εἰσι(ν)` in `Pass 4D`), and uppercase-start interrogative `Τί`/`Τίς`/`Τίνα`.

## 0.3.6 (2027-01-01)

- Updated `hebrew.cdr` to **Niqqud Noto 2.010** (`HEB-HQ-3`): extended `rabbinic_rules()` with 14 zero-conflict rabbinic commentary collocation families (`ויש`/`יש`/`ורוב`/`הרבה מפרשים` + `מפרשים שכתבו/אומרים/אחרים/רבים` → `מְפָרְשִׁים`, `והנכון`/`הנכון בעיני` → `בְּעֵינַי`, `קאי על/אלא` → `קָאֵי`, `כמבאר למעלה/לקמן/במקומו/שם` → `כַּמְבֹאָר`, `וכן`/`וכבר פרש` + `פרש רשי/הרמבן/אונקלוס/הכתוב/אותו/לנו/הרב` → `פֵּרֵשׁ`, `דקדק`/`ודקדק לומר/הכתוב` → `דִּקְדֵּק`/`וְדִקְדֵּק`, `ספר`/`וספר הכתוב` → `סִפֵּר`/`וְסִפֵּר`, `משמע לן/מינה/מכאן/ליה` → `מַשְׁמַע`, `שכר העולם/פעולתם/עמלם` → `שְׂכַר`, `כפל לומר/הכתוב/הלשון/הדבר` → `כָּפַל`, `היינו דכתיב/דאמרינן/שנאמר/לומר/טעמא/הך` → `הַיְינוּ`, `ויש דרש` → `דְּרָשׁ`, `טעם`/`כוונת`/`ענין`/`כמו אמרו` → `אָמְרוֹ`, plus unambiguous `לְשׁוֹן`/`עִנְיַן`/`בְּעִנְיַן` construct nouns).

## 0.3.5 (2027-01-01)

- Updated `hebrew.cdr` to **Niqqud Noto 2.009** (`HEB-HQ-2`): added `Pass 4H` phonological holam (`U+05B9`) restoration before shin dot (`U+05C1`) on non-mater consonants (fixing dropped holams on `משה` → `מֹשֶׁה`, `במשה` → `בְּמֹשֶׁה`, `שלש` → `שָׁלֹשׁ`, `בשלשה` → `בִּשְׁלֹשָׁה`, `לשלשה` → `לִשְׁלֹשָׁה`, `השלשים` → `הַשְּׁלֹשִׁים`, `לרכש` → `לִרְכֹּשׁ`, `יכבש` → `יִכְבֹּשׁ`, while respecting manual marks, abbreviations, and `ss01`–`ss06`), plus zero-conflict rabbinic commentary collocations (`והוא`/`דרך אמרו` → `אָמְרוֹ`, `דרך אמרם` / `אמרם זכרונם` → `אָמְרָם`, `למה הצרך` / `הצרך לומר/לכתוב/לפרש/להזכיר/להביא` → `הֻצְרַךְ`, `הערב רב` → `הָעֵרֶב`, `מאמר הכתוב/חכמים/רבותינו/החכם` → `מַאֲמַר`, `עון העגל` → `עֲוֹן`, `הוה ליה` → `הֲוָה`, `הדא הוא` → `הֲדָא`, `ועין מה/שם` → `וְעַיֵּן`, and extended `לְשׁוֹן` construct nouns).

## 0.3.4 (2026-12-31)

- Updated `greek.cdr` to **Polytonic Gentium 6.110** (`GR-HQ-3`): added train-verified (`greek_perseus_train.txt`) orthotone `ἔστι(ν)` triggers (capitalized `Ἔστι(ν)`, clause-starting punctuation, elided `ἀλλ’`/`οὐδ’`/`οὔτ’`), high-precision relative `ὃ`/`ὅ` and `οἳ`/`αἳ` rules (`Pass 4C-1` with exact word-start/word-end boundaries and `MultipleSubst` + `Pass 5C` acute/grave ligation for exact HarfBuzz/Dart/`ss02`/`ss06`/`ss08` parity), and targeted `Pass 5B-0` space restoration before circumflexes (`πῶς`, `νῦν`, `σοῦ`, `τινῶν`), orthotone `ἔστι(ν)`, and non-chain `σέ`/`σοί` so preceding oxytones flip to grave (`καὶ ἔστιν`, `καὶ πῶς`, `ἢ πῶς`, `τὸ νῦν`) while preserving acute before ambiguous `τί`/`τίς`/`πότε` and enclitic chains.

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
