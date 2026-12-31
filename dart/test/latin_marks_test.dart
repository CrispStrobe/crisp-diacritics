import 'package:crisp_diacritics/crisp_diacritics.dart';
import 'package:test/test.dart';

void main() {
  test('preserve non-BMP text, case, punctuation and existing quantities', () {
    const text = '📜 Ava, ā.';
    final edits = latinMarkChanges(text, [(start: 3, end: 4, replacement: 'Ā'), (start: 5, end: 6, replacement: 'ā')]);
    final marked = applyChanges(text, edits);
    expect(marked, '📜 Āvā, ā.');
    expect(applyChanges(marked, reverseLatinMarkChanges(text, edits)), text);
  });

  test('supports all twelve Latin vowels and empty edit lists', () {
    const text = 'aeiouy AEIOUY';
    const expected = 'āēīōūȳ ĀĒĪŌŪȲ';
    final edits = latinMarkChanges(text, [
      for (var i = 0; i < text.length; i++)
        if (text[i] != ' ') (start: i, end: i + 1, replacement: expected[i]),
    ]);
    final marked = applyChanges(text, edits);
    expect(marked, expected);
    expect(applyChanges(marked, reverseLatinMarkChanges(text, edits)), text);
    expect(latinMarkChanges('Roma', const []), isEmpty);
    expect(reverseLatinMarkChanges('Roma', const []), isEmpty);
  });

  test('reject stale, duplicate, out-of-order, malformed and combining edits', () {
    const edit = (start: 0, end: 1, replacement: 'ā');
    for (final source in ['', 'b', 'A', 'a\u0301', 'a\u0304', 'a\u0306', 'ā', 'e']) {
      expect(() => latinMarkChanges(source, [edit]), throwsArgumentError);
    }
    expect(() => latinMarkChanges('a', [edit, edit]), throwsArgumentError);
    expect(() => latinMarkChanges('aa', [(start: -1, end: 0, replacement: 'ā')]), throwsArgumentError);
    expect(() => latinMarkChanges('aa', [(start: 0, end: 0, replacement: 'ā')]), throwsArgumentError);
    expect(() => latinMarkChanges('aa', [(start: 0, end: 2, replacement: 'ā')]), throwsArgumentError);
    expect(
      () => latinMarkChanges('aa', [(start: 1, end: 2, replacement: 'ā'), (start: 0, end: 1, replacement: 'ā')]),
      throwsArgumentError,
    );
    expect(() => reverseLatinMarkChanges('ab', const [TextChange(1, 2, 'ā')]), throwsArgumentError);
    expect(() => reverseLatinMarkChanges('a', const [TextChange(0, 1, 'ē')]), throwsArgumentError);
    expect(() => reverseLatinMarkChanges('a\u0301', const [TextChange(0, 1, 'ā')]), throwsArgumentError);
  });

  test('strip Latin macrons while keeping accents, breves, Greek macrons and other scripts', () {
    const sample = '📜 Āvā, café, ă, ᾱ, a\u0304, a\u0301\u0304, מָלֵא.';
    expect(withoutLatinMacrons(sample), '📜 Ava, café, ă, ᾱ, a, a\u0301, מָלֵא.');
    expect(withoutLatinMacrons('Āēīōūȳ', start: 1, end: 4), 'Āeioūȳ');
    expect(() => latinMacronRemovals('ā', start: -1), throwsRangeError);
    expect(() => latinMacronRemovals('ā', start: 2, end: 1), throwsRangeError);
  });
}
