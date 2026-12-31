import 'package:crisp_diacritics/crisp_diacritics.dart';
import 'package:test/test.dart';

void main() {
  test('preserve non-BMP text, case, punctuation and existing quantities', () {
    const text = '📜 Ava, ā.';
    final edits = latinMarkChanges(text, [
      (start: 3, end: 4, replacement: 'Ā'),
      (start: 5, end: 6, replacement: 'ā'),
    ]);
    expect(applyChanges(text, edits), '📜 Āvā, ā.');
    expect(
      applyChanges(applyChanges(text, edits), [
        for (final e in edits)
          TextChange(e.start, e.end, text.substring(e.start, e.end)),
      ]),
      text,
    );
  });
  test('reject stale, duplicate and combining edits', () {
    const edit = (start: 0, end: 1, replacement: 'ā');
    for (final source in ['', 'b', 'A', 'a\u0301', 'ā', 'e']) {
      expect(() => latinMarkChanges(source, [edit]), throwsArgumentError);
    }
    expect(() => latinMarkChanges('a', [edit, edit]), throwsArgumentError);
  });
}
