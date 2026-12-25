import 'package:crisp_diacritics/crisp_diacritics.dart';
import 'package:test/test.dart';

void main() {
  const accented = 'בְּרֵאשִׁ֖ית בָּרָ֣א אֱלֹהִ֑ים';

  test('Hebrew points and accents go separately', () {
    expect(withoutMarks(accented, {MarkKind.hebrewAccents}), 'בְּרֵאשִׁית בָּרָא אֱלֹהִים');
    expect(withoutMarks(accented, {MarkKind.hebrewPoints, MarkKind.hebrewAccents}), 'בראשית ברא אלהים');
    expect(withoutMarks('אוֹר ׀ יוֹם', {MarkKind.hebrewAccents}), 'אוֹר יוֹם');
    expect(withoutMarks('\uFB2Aלום', {MarkKind.hebrewPoints}), 'שלום');
    expect(withoutMarks('על־פני', MarkKind.values.toSet()), 'על־פני');
  });

  test('Arabic vowel signs go, hamza and madda stay', () {
    expect(withoutMarks('الْقُرْآنُ', {MarkKind.arabicVowels}), 'القرآن');
    expect(withoutMarks('سُؤَالٌ', {MarkKind.arabicVowels}), 'سؤال');
    expect(withoutMarks('ا\u0654\u064E', {MarkKind.arabicVowels}), 'ا\u0654');
    expect(withoutMarks('رَيْبَ ۛ فِيهِ', {MarkKind.arabicRecitation}), 'رَيْبَ فِيهِ');
    expect(withoutMarks('بِهِۦ', {MarkKind.arabicRecitation}), 'بِهِ');
  });

  test('Greek marks by kind, composed or not', () {
    expect(withoutMarks('ἐν ἀρχῇ ἦν', {MarkKind.greekAccents}), 'ἐν ἀρχῃ ἠν');
    expect(withoutMarks('ἐν ἀρχῇ ἦν', {MarkKind.greekAccents, MarkKind.greekBreathings}), 'εν αρχῃ ην');
    expect(
      withoutMarks('ἐν ἀρχῇ ἦν', {MarkKind.greekAccents, MarkKind.greekBreathings, MarkKind.greekOther}),
      'εν αρχη ην',
    );
    expect(withoutMarks('α\u0313\u0301', {MarkKind.greekAccents}), 'α\u0313');
  });

  test('other scripts keep their accents', () {
    expect(withoutMarks('café, naïve, e\u0301, й', MarkKind.values.toSet()), 'café, naïve, e\u0301, й');
  });

  test('changes say what was where', () {
    expect(removalOf('בָּא', {MarkKind.hebrewPoints}), const [TextChange(1, 2, ''), TextChange(2, 3, '')]);
    expect(removalOf('ὁ', {MarkKind.greekBreathings}), const [TextChange(0, 1, 'ο')]);
  });
}
