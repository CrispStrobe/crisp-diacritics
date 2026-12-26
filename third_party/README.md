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
