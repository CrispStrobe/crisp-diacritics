# crisp_diacritics

The rules of the [Crisp Diacritics](../README.md) fonts for Dart, and what else an editor needs for old and right-to-left scripts. Pure Dart: Flutter, web, server, command line.

- **`Diacritizer`** adds points to Hebrew and accents to Ancient Greek. It runs the substitution rules of the fonts on the text itself, so it writes exactly what the fonts show, and marks that are there stay. It returns changes with their places, so formatting around them survives.
- **`removalOf` / `withoutMarks`** take marks away by kind: Hebrew points or cantillation, Arabic vowel signs or signs of recitation, Greek accents, breathings, other marks. Hamza, madda and the accents of other scripts stay.
- **`KeyboardLayout` / `KeyboardComposer`** type Arabic, Persian (ISIRI 9147), Urdu, Ottoman, Hebrew (SI 1452, phonetic), Biblical Hebrew with cantillation (Tiro, SIL), polytonic Greek (dead keys or Beta Code), Syriac and Coptic, on any physical keyboard or on one drawn on the screen.
- **`paletteFor`** lists marks, signs and transliteration letters with their names.
- **`betaCodeToGreek`** converts `mh=nin a)/eide` to μῆνιν ἄειδε.

```dart
import 'dart:io';

import 'package:crisp_diacritics/crisp_diacritics.dart';

void main() {
  final greek = Diacritizer.read(File('lib/assets/greek.cdr').readAsBytesSync());
  print(greek.convert('εν αρχη ην ο λογος')); // ἐν ἀρχῇ ἦν ὁ λόγος
  print(greek.changes('ο λογος')); // [TextChange(0, 1, ὁ), TextChange(3, 4, ό)]
  print(withoutMarks('בְּרֵאשִׁית', {MarkKind.hebrewPoints})); // בראשית
}
```

The rules files are `lib/assets/hebrew.cdr` (1.8 MB) and `lib/assets/greek.cdr` (0.9 MB). In Flutter, load them as `packages/crisp_diacritics/assets/…` or ship them yourself. Reading one takes about 0.1 s on a desktop computer and some 10 MB of memory; keep the object.

For how often the result is right, see the [benchmarks and limits](../README.md) of the fonts. There are no rules for Arabic.

## Development

```sh
dart test
dart run benchmark/speed.dart
```

After building the fonts, export their rules and the texts that the tests compare with HarfBuzz (from the root of the repository, corpora needed for the texts):

```sh
.venv/bin/python scripts/export_dart_rules.py
```

`scripts/generate_keyboards.py` writes the layouts from the X11 keyboard data of a Linux system. Unicode tables and Beta Code come from [CrispFolio](https://github.com/CrispStrobe/CrispFolio).
