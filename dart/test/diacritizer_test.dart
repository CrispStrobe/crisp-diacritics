import 'dart:convert';
import 'dart:io';

import 'package:crisp_diacritics/crisp_diacritics.dart';
import 'package:test/test.dart';

/// The first mistakes of [convert] on pairs of a text and what HarfBuzz makes of it with the font.
List<String> _differences(List<Object?> pairs, String Function(String) convert) => [
  for (final pair in pairs.cast<List<Object?>>())
    if (convert(pair[0]! as String) case final got when compose(got) != compose(pair[1]! as String))
      '${pair[0]}\n  got  $got\n  font ${pair[1]}',
];

void main() {
  final hebrew = Diacritizer.read(File('lib/assets/hebrew.cdr').readAsBytesSync());
  final greek = Diacritizer.read(File('lib/assets/greek.cdr').readAsBytesSync());
  final shaped = jsonDecode(File('test/fixtures/shaped.json').readAsStringSync()) as Map<String, Object?>;

  group('writes what the font shows', () {
    for (final (name, rules) in [('hebrew', hebrew), ('greek', greek)]) {
      test(name, () {
        final pairs = shaped[name]! as List<Object?>;
        final wrong = _differences(pairs, rules.convert);
        expect(wrong.take(5).join('\n'), isEmpty, reason: '${wrong.length} of ${pairs.length}');
      });
    }
  });

  test('says where each mark goes', () {
    expect(greek.changes('ο λογος'), const [TextChange(0, 1, 'ὁ'), TextChange(3, 4, 'ό')]);
    expect(hebrew.changes('ברא').first, const TextChange(1, 1, '\u05B8\u05BC'));
  });

  test('a part of the text is read with the rest', () {
    const text = 'ανθρωπος τις';
    expect(applyChanges(text, greek.changes(text, start: 0, end: 8)), 'ἄνθρωπός τις');
    expect(applyChanges(text, greek.changes('ανθρωπος', start: 0, end: 8)), 'ἄνθρωπος τις');
    expect(greek.changes(text, start: 9), isEmpty);
  });

  test('changes nothing the second time', () {
    for (final (text, rules) in [('ανθρωπος τις δωρον μου', greek), ('בראשית ברא אלהים את השמים', hebrew)]) {
      final once = rules.convert(text);
      expect(once, isNot(text));
      expect(rules.changes(once), isEmpty);
    }
  });

  test('reduced marks', () {
    expect(greek.convert('εν αρχη ην ο λογος', amount: Amount.reduced), 'ἐν ἀρχῃ ἠν ὁ λογος');
    expect(compose(hebrew.convert('בראשית שוב', amount: Amount.reduced)), compose('בְרֵאשִׁית שׁוּב'));
  });

  test('other scripts, joiners and direction marks stay', () {
    expect(greek.changes('Hello, шалом 123 שלום'), isEmpty);
    expect(hebrew.convert('\u200Fשלום\u200F, x'), '\u200F${hebrew.convert('שלום')}\u200F, x');
    expect(greek.convert('😀 λογος'), '😀 λόγος');
    expect(hebrew.convert(''), '');
  });

  test('a file that holds no rules', () {
    expect(() => Diacritizer.read(utf8.encode('nothing')), throwsFormatException);
  });
}
