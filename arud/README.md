# Crisp Arud verse inspector

[Try the inspector](https://crispstrobe.github.io/crisp-diacritics/arabic.html#verse) by choosing **Inspect metre and feet**. Each line needs two vowelled halves separated by a spaced number sign or three spaces. The preview uses OpenType. The inspector runs a C++17 analyzer locally, compiled to WebAssembly in the playground.

## Read the result

- An exact match requires a shared metre **and form** across both halves. Each group in a matched pattern is a foot. Read the digits left to right. A moving consonant is 1, a resting one is 0. Alternative compatible metres remain visible.
- A failed line identifies the affected half, or two incompatible forms. If a single insertion, deletion or substitution would fit the other half’s form, the inspector shows the candidate foot pattern and the first differing rhythm position, counted from 1. This is a place to check pronunciation. It does not specify which written letter to change.
- The last three consonantal spelling characters help compare line endings visually. They alone cannot determine the rawī or classify a rhyme.
- An empty or entirely unmarked half returns `needs_vowels`. The playground limits each request to 100 lines and 1,024 UTF-16 code units per line. The inspector never edits the draft.

## Build and run

Python 3 generates a table from the 16 classical metres in the [iEasyBooks engine](../third_party/poetry-kitab/scripts/arud_engine.py). [scan.cpp](scan.cpp) ports its transcription rules to C++ and adds foot boundaries and review suggestions. The [MIT notice](../third_party/poetry-kitab/LICENSE) applies to the adapted code. No new corpus training is involved. The recognizer works without fonts, Python or a network connection after compilation.

From the repository root run

```sh
bash arud/build.sh
printf '%s\n' 'قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ # بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ' | build/arud/crisp-arud
```

The UTF-8 CLI emits one JSON object per input line. The example matches الطويل. A parseable result has `status`, the raw rhythm strings `first` and `second`, the spelling suffix `ending`, all exact `matches` and the separate `review` list. Positions and half numbers start at 1. The CLI reports invalid input separately.

For the site, activate Emscripten 6.0.2 and run

```sh
bash arud/build.sh build/arud web
cp build/arud/scan.mjs build/arud/scan.wasm dist/
npm run build
```

## Validation

We used the [same pinned 20 Shawared poems](../dist/benchmark_arabic.json) as the font benchmark. The collection overlaps iEasyBooks development and is evaluation-only. We store counts and diagnostics without verse text.

The original Python transcriber misread hamzat al-waṣl in two lines where wāw carried a vowel. Its lookahead treated this consonant as a possible long vowel. The updated transcriber follows the font builder’s rule for marked wāw and yāʾ. The C++ and Python rhythm strings matched for all 1,508 halves. The existing font files are unchanged.

[Exact results](native.json) matched the published font count of 657/754 (87.14%). Among the [97 misses](misses.json), 42 affected the first half, 35 the second, 17 both halves and three paired incompatible forms. One-edit review included the reference metre on 68 of these lines, 62 with a single proposed metre. This diagnostic uses the same poems. Do not count suggestions as successful scans.

Browser and native JSON matched on all 754 lines. The browser accepted zero of 657 artificially overlong variants as exact. This checks an extreme failure case. Natural near-misses still need independent review.

To replay, provide the original local `content/poems` directory as `$POEMS`. Use the source revision and IDs in [third-party notes](../third_party/README.md). The audit uses uharfbuzz and fontTools. The browser check needs Playwright, Chromium and the built site running on localhost.

```sh
python3 scripts/audit_arud.py "$POEMS" /tmp/arud-misses.json
python3 arud/check.py build/arud/crisp-arud "$POEMS"
python3 arud/wasm_check.py build/arud/crisp-arud "$POEMS" http://localhost:8000/arabic.html#verse
```
