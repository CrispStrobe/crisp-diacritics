import 'package:crisp_diacritics/crisp_diacritics.dart';
import 'package:test/test.dart';

void main() {
  test('the examples of the Perseids tests', () {
    expect(betaCodeToGreek('xai=re w)= ko/sme'), 'χαῖρε ὦ κόσμε');
    expect(betaCodeToGreek('mh=nin a)/eide qea\\ *phlhi+a/dew *)axilh=os'), 'μῆνιν ἄειδε θεὰ Πηληϊάδεω Ἀχιλῆος');
    expect(betaCodeToGreek('w(=|*(=w|'), 'ᾧᾯ');
  });

  test('forms as Diorisis writes them', () {
    expect(betaCodeToGreek('*ta/de'), 'Τάδε');
    expect(betaCodeToGreek('me\\n'), 'μὲν');
    expect(betaCodeToGreek('*persw=n'), 'Περσῶν');
    expect(betaCodeToGreek('oi)xome/nwn'), 'οἰχομένων');
    expect(betaCodeToGreek('*(ella/d'), 'Ἑλλάδ');
    expect(betaCodeToGreek('*(ella/s'), 'Ἑλλάς');
  });

  test('marks in any order and before their letter', () {
    expect(betaCodeToGreek('a(/'), 'ἅ');
    expect(betaCodeToGreek('*(/A'), 'Ἅ');
    expect(betaCodeToGreek('*A(/'), 'Ἅ');
  });

  test('every Latin letter has a Greek form, and digamma is not an exception', () {
    const greek = r'[\u0370-\u03FF\u1F00-\u1FFF]';
    for (final c in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('')) {
      final small = betaCodeToGreek(c.toLowerCase());
      expect(small, matches(greek), reason: c);
      expect(betaCodeToGreek('*$c'), small.toUpperCase(), reason: '*$c');
    }
    expect(betaCodeToGreek('v'), 'ϝ');
    expect(betaCodeToGreek('*v'), 'Ϝ');
  });

  test('a part of a text is read as Beta Code, word by word', () {
    const text = 'see mh=nin a)/eide here';
    final changes = betaCodeChanges(text, start: 4, end: 18);
    expect(applyChanges(text, changes), 'see μῆνιν ἄειδε here');
    expect(changes, hasLength(2));
  });

  test('stray asterisk does not capitalize a later word and final sigma handles quotes and exclamation', () {
    expect(betaCodeToGreek('a * b'), 'α * β');
    expect(betaCodeToGreek('lo/gos! "qe/os"'), 'λόγος! "θέος"');
  });
}
