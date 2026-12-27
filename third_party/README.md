# Third-party fonts

Unmodified copies of two Arabic fonts by [ieasybooks](https://github.com/ieasybooks), kept here so that the Dart package and the apps that use it build from fixed files.

| Font | Source | What it does |
|---|---|---|
| `tashkeel-kitab/TashkeelKitab` | [tashkeel-kitab](https://github.com/ieasybooks/tashkeel-kitab) at `813fc31dd3132eabd23ce709f4faeb1aaab9ff11` | Shows the vowel signs of unvowelled Arabic. `ss01`: none at the end of words, `ss02`: none at all. |
| `poetry-kitab/PoetryKitab` | [poetry-kitab](https://github.com/ieasybooks/poetry-kitab) at `6327c2c298fcaf7532f68a24a09e4e28154637e0` | Names the metre of a vowelled classical verse and marks where it breaks. `ss01`: only the line below, `ss02`: only where it breaks, `ss03`: plain text. |

The fonts are under the SIL Open Font License 1.1 ([text](OFL-scheherazadenew.txt)); they derive from Kitab and Scheherazade New. The code that builds them is under the MIT License (`LICENSE` in each folder). `scripts/export_dart_rules.py` takes the rules of Tashkeel Kitab over into `dart/lib/assets/arabic.cdr`, which is therefore under the Open Font License as well.

## In-tree source forks

The Python builders and evaluators in each scripts directory come from the revisions above. The original MIT notices accompany the code. We made the poetry paths relative to this tree, moved data directory creation out of import time and added a number-sign separator. Full upstream training needs the corresponding external inputs, including the base Kitab and IBM Plex font files in the original Tashkeel tree. No training corpus is vendored.

Run `python scripts/build_arabic_font.py` from the repository root to reproduce the **Crisp Arud** derivative directly from the pinned Poetry Kitab binary. It needs fontTools with WOFF support, preserves upstream copyright metadata and runs without a corpus. The new family has its own name. The original Tashkeel font remains unchanged. The demo uses Crisp Arud for scansion and prepares pasted text before shaping it.

For the prose comparison use `python scripts/compare_arabic.py /path/to/Open-Hadith-Data` at revision `1515f6cba21efed20d8916bf55acef1dffa0d2d5`. For verse pass `--poems` followed by local Shawared poem JSON files. Only evaluate editions you are entitled to use. The verse sample below uses the upstream poem IDs.

```sh
python scripts/compare_arabic.py --poems /path/to/shawared/content/poems/{abkiki-law-naqaa,al-muqaddima-al-jazariyya,al-qawaid-al-fiqhiyya,asma-khayl-al-nabi,daawtuka-lil-jafni,durubu-al-nasi,hisani-kana-dallala-al-manaya,juhd-al-muqill,khalilayya-murra-bi,khalli-janbayka,kullu-hayyin-sayamutu,manzumat-al-shabrawi,sanam-al-umr,tafdika-al-nufusu,tayfun-li-alwata,uatibu-dahran,uhaddithuhu,umrur-ala-al-jadath,wa-katibatin-labbastuha,ya-man-hawahu}/poem.json
```

## Optional Arabic neural comparison

[Model weights and source manifest](https://huggingface.co/cstr/CrispTashkeel-GGUF/tree/78e7ed684af9add2dd2b4f2e60e8e5fd0ca88d77) by CrispStrobe, CC BY 4.0. The distributed [credits](../dist/vowel-credits.txt) include attribution, changes and MIT notices for CrispEmbed and ggml. Sites redistributing the worker should serve the credits as well.

Build the browser runtime from [CrispEmbed](https://github.com/CrispStrobe/CrispEmbed/tree/feature/crisp-arabic/tools/diacritics) and its pinned ggml submodule with emsdk 6.0.2. Run `bash tools/diacritics/build-wasm.sh` in that checkout and copy `vowel.mjs` and `vowel.wasm` from `build-wasm-diacritizer` to this repository’s `dist`. Download the pinned `arabic-q8_0.gguf` there and verify against SHA256SUMS at the model link. The worker independently checks the hash before opening the model.

To compare with the native library on Linux, build `dia-build` as described in the linked CrispEmbed training notes. Serve the static site after `npm run build` and run `python scripts/check_neural.py http://localhost:8000/arabic.html /path/to/CrispEmbed` with Playwright, Chromium and NumPy installed. Four probes check native agreement, including existing marks, punctuation, and a passage longer than one window.
