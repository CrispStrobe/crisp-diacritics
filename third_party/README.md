# Third-party fonts

Unmodified copies of two Arabic fonts by [ieasybooks](https://github.com/ieasybooks), kept here so that the Dart package and the apps that use it build from fixed files.

| Font | Source | What it does |
|---|---|---|
| `tashkeel-kitab/TashkeelKitab` | [tashkeel-kitab](https://github.com/ieasybooks/tashkeel-kitab) at `813fc31dd3132eabd23ce709f4faeb1aaab9ff11` | Shows the vowel signs of unvowelled Arabic. `ss01`: none at the end of words, `ss02`: none at all. |
| `poetry-kitab/PoetryKitab` | [poetry-kitab](https://github.com/ieasybooks/poetry-kitab) at `6327c2c298fcaf7532f68a24a09e4e28154637e0` | Names the metre of a vowelled classical verse and marks where it breaks. `ss01`: only the line below, `ss02`: only where it breaks, `ss03`: plain text. |

The fonts are under the SIL Open Font License 1.1 ([text](OFL-scheherazadenew.txt)); they derive from Kitab and Scheherazade New. The code that builds them is under the MIT License (`LICENSE` in each folder). `scripts/export_dart_rules.py` takes the rules of Tashkeel Kitab over into `dart/lib/assets/arabic.cdr`, which is therefore under the Open Font License as well.
