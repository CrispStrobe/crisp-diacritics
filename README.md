# Crisp Diacritics

These OpenType fonts suggest Hebrew vowel points, Ancient Greek accents and breathings, and Arabic vowels during reading. The characters you typed remain available for searching and ordinary copying. To obtain a separate text containing Unicode marks, use **Export with marks** in the playground or the [Dart package](dart/README.md).

[Hebrew playground](https://crispstrobe.github.io/crisp-diacritics/#hebrew) · [Greek playground](https://crispstrobe.github.io/crisp-diacritics/#greek) · [Arabic prose and verse](https://crispstrobe.github.io/crisp-diacritics/arabic.html) · [Guides](docs/guides/README.md)

## Two readings to compare

### Ancient Greek

Enter `το εν` and compare it with `το εν τω κοσμω`. The default rules give **τὸ ἕν** and **τὸ ἐν τῷ κόσμῳ**. The first reading treats εν as “one”, the second as the preposition “in”. Check the breathing as well as the accent. Which features of the following words help you decide?

### Hebrew

Enter `רבי יהודה אומר`. Compare the first word with **Mishnah readings** off and on. The default **רַבִּי** changes to **רְבִּי**. A supplied vowel can resolve the choice. Record the tradition you intend to follow before accepting the result.

Both examples can be repeated from the repository root with Dart 3.12 or later.

```sh
cd dart
dart pub get
dart run crisp_diacritics greek 'το εν'
dart run crisp_diacritics greek 'το εν τω κοσμω'
dart run crisp_diacritics hebrew 'רבי יהודה אומר'
dart run crisp_diacritics hebrew --mishnah 'רבי יהודה אומר'
```

### Arabic

Use [Crisp Tashkeel Prose](https://crispstrobe.github.io/crisp-diacritics/arabic.html) to inspect vowel suggestions. The [verse view](https://crispstrobe.github.io/crisp-diacritics/arabic.html#verse) works with vocalised verse. See [Arabic methods and evaluation](docs/guides/arabic.md) for the distinction between suggesting vowels and scanning metre.

For an example in a historical text, [open the CrispFolio exercise](https://github.com/CrispStrobe/CrispFolio/blob/main/docs/TRY_IT.md#1-arabic-vowel-signs) and toggle the prose font in *Al-Siyāsa*. The separate syntax exercise uses [CrispNLP](https://github.com/CrispStrobe/CrispNLP).

## Fonts and downloads

| Task | Font | Browser | Desktop |
|---|---|---|---|
| Biblical and classical Hebrew | Niqqud Noto 2.010 | [WOFF2](dist/NiqqudNoto.woff2) | [TTF](dist/NiqqudNoto.ttf) |
| Ancient Greek | Polytonic Gentium 6.115 | [WOFF2](dist/PolytonicGentium.woff2) | [TTF](dist/PolytonicGentium.ttf) |
| Classical Arabic prose | Crisp Tashkeel Prose | [WOFF2](dist/CrispTashkeelProse.woff2) | [TTF](dist/CrispTashkeelProse.ttf) |
| Arabic verse | Crisp Arud | [WOFF2](dist/CrispArud.woff2) | [TTF](dist/CrispArud.ttf) |

The [installation guide](docs/guides/usage.md) covers CSS, desktop editors, stylistic sets, manual overrides and the playground. Arabic work builds on Tashkeel Kitab and Poetry Kitab by iEasyBooks. See [attribution and licences](third_party/README.md).

## Working with an edition

Use **Copy original** to preserve the input. **Review additions** allows word-by-word selection. **Export with marks** produces an editable reading. Keep both versions when citing a passage. The share link includes the passage in its URL fragment, so anyone with the link can read it.

For technical work see [building and exporting rules](docs/guides/building.md). For linguistic evidence see the [HarfBuzz comparisons](docs/guides/benchmarks.md) and [results by work](docs/guides/works.md). The benchmark tables identify the versions compared, including earlier releases.

## Known Limits

- **Narrow context:** The fonts resolve homographs using neighboring words (not full-sentence syntax). In rabbinic or modern Hebrew roughly 1 word in 4–6 still has at least one wrong or missing mark; in unseen Classical Greek roughly 1 word in 20. Proofread before publishing, or override ambiguous letters inline by typing a mark directly.
- **No separate Hebrew dev split:** The mixing weights across Hebrew corpora were chosen from a handful of settings against the held-out sets above, so those scores are slightly optimistic.
- **Aramaic (Talmud, Targum):** Pointed like Hebrew where the corpora lack an example.
- **Sentence-level Hebrew homographs** (`את` *you* vs. object marker, `אל`, `עם`, `דבר`) need a neural model rather than fixed-window font rules. See [`PLAN.md`](PLAN.md) for detailed corpus audits and open work.

## License

- **Code, build/eval scripts, Dart package, and playground:** MIT (see [`LICENSE`](LICENSE) and [`dart/LICENSE`](dart/LICENSE)).
- **Font outlines (`CrispArud.*`, `NiqqudNoto.*`, `PolytonicGentium.*`, `base/NotoSerifHebrew.ttf`, `base/GentiumPlus-Regular.ttf`):** SIL Open Font License 1.1.
- **Corpora:** WLC / OSHB (Public Domain / CC BY 4.0), SBLGNT (CC BY 4.0), Swete LXX (MIT), Perseus `canonical-greekLit` (CC BY-SA 4.0), Universal Dependencies Ancient Greek, Byzantine New Testament of Robinson & Pierpont ([byztxt](https://github.com/byztxt/byzantine-majority-text), Public Domain), *Patrologia Graeca* 9 in the transcription of [clement315](https://github.com/clement315/Patrologiae-Graecae-Patris-Migne) (CC BY 4.0, for measuring only), Project Ben-Yehuda ([public_domain_dump](https://github.com/projectbenyehuda/public_domain_dump)), and `elazarg/hebrew_diacritized`. For the Arabic lexicon see [`dart/README.md`](dart/README.md).
- **Third-party fonts in `third_party/`:** Tashkeel Kitab and Poetry Kitab by ieasybooks (SIL OFL 1.1), see [`third_party/README.md`](third_party/README.md).

## Earlier section links

<details>
<summary>Find earlier sections and benchmark tables</summary>

<a id="what-it-does-and-why"></a>

- [What It Does (and Why)](docs/guides/usage.md#what-it-does-and-why)

<a id="how-to-use-it"></a>

- [How to Use It](docs/guides/usage.md#how-to-use-it)

<a id="1-on-a-website-or-web-app-html--css"></a>

- [1. On a Website or Web App (HTML + CSS)](docs/guides/usage.md#1-on-a-website-or-web-app-html--css)

<a id="opentype-stylistic-sets-font-feature-settings"></a>

- [OpenType Stylistic Sets (`font-feature-settings`)](docs/guides/usage.md#opentype-stylistic-sets-font-feature-settings)

<a id="2-on-desktop-libreoffice-word-anki-obsidian-vs-code-latex"></a>

- [2. On Desktop (LibreOffice, Word, Anki, Obsidian, VS Code, LaTeX)](docs/guides/usage.md#2-on-desktop-libreoffice-word-anki-obsidian-vs-code-latex)

<a id="3-typing-rules--manual-overrides"></a>

- [3. Typing Rules & Manual Overrides](docs/guides/usage.md#3-typing-rules--manual-overrides)

<a id="4-using-the-playground"></a>

- [4. Using the playground](docs/guides/usage.md#4-using-the-playground)

<a id="5-running-the-playground-locally"></a>

- [5. Running the playground locally](docs/guides/usage.md#5-running-the-playground-locally)

<a id="new-default-reading-benchmarks--26-december-2026--1-january-2027"></a>

- [New default-reading benchmarks · 26 December 2026 – 1 January 2027](docs/guides/benchmarks.md#new-default-reading-benchmarks--26-december-2026--1-january-2027)

<a id="arabic-prose-and-verse"></a>

- [Arabic prose and verse](docs/guides/arabic.md#arabic-prose-and-verse)

<a id="how-we-built-the-arabic-fonts"></a>

- [How we built the Arabic fonts](docs/guides/arabic.md#how-we-built-the-arabic-fonts)

<a id="neural-comparison"></a>

- [Neural comparison](docs/guides/arabic.md#neural-comparison)

<a id="offline-correction-and-browser-export"></a>

- [Offline correction and browser export](docs/guides/arabic.md#offline-correction-and-browser-export)

<a id="what-the-trial-changes"></a>

- [What the trial changes](docs/guides/arabic.md#what-the-trial-changes)

<a id="effect-of-spacing-alone"></a>

- [Effect of spacing alone](docs/guides/arabic.md#effect-of-spacing-alone)

<a id="verified-end-to-end-harfbuzz-benchmarks"></a>

- [Verified End-to-End HarfBuzz Benchmarks](docs/guides/benchmarks.md#verified-end-to-end-harfbuzz-benchmarks)

<a id="1-biblical--classical-hebrew--niqqud-noto-2010"></a>

- [1. Biblical & Classical Hebrew — Niqqud Noto 2.010](docs/guides/benchmarks.md#1-biblical--classical-hebrew--niqqud-noto-2010)

<a id="2-ancient-greek--polytonic-gentium-6115"></a>

- [2. Ancient Greek — Polytonic Gentium 6.115](docs/guides/benchmarks.md#2-ancient-greek--polytonic-gentium-6115)

<a id="completing-partially-marked-greek"></a>

- [Completing partially marked Greek](docs/guides/benchmarks.md#completing-partially-marked-greek)

<a id="results-by-work"></a>

- [Results by work](docs/guides/works.md#results-by-work)

<a id="greek"></a>

- [Greek](docs/guides/works.md#greek)

<a id="hebrew"></a>

- [Hebrew](docs/guides/works.md#hebrew)

<a id="reproduce-the-comparisons"></a>

- [Reproduce the comparisons](docs/guides/works.md#reproduce-the-comparisons)

<a id="rebuild-test--export-locally"></a>

- [Rebuild, Test & Export Locally](docs/guides/building.md#rebuild-test--export-locally)

</details>
