import 'diacritizer.dart';
import 'unicode.dart';

/// The Greek letters of Beta Code. The ASCII case says nothing: a capital is
/// marked with `*`, as in `*logos`.
const _letters = {
  'a': 'α',
  'b': 'β',
  'g': 'γ',
  'd': 'δ',
  'e': 'ε',
  'z': 'ζ',
  'h': 'η',
  'q': 'θ',
  'i': 'ι',
  'k': 'κ',
  'l': 'λ',
  'm': 'μ',
  'n': 'ν',
  'c': 'ξ',
  'o': 'ο',
  'p': 'π',
  'r': 'ρ',
  's': 'σ',
  'j': 'ς',
  't': 'τ',
  'u': 'υ',
  'f': 'φ',
  'x': 'χ',
  'y': 'ψ',
  'w': 'ω',
  'v': 'ϝ',
};

/// The marks that stand after a letter, as combining characters.
const _marks = {
  ')': '\u0313', // smooth breathing
  '(': '\u0314', // rough breathing
  '/': '\u0301', // acute
  '\\': '\u0300', // grave
  '=': '\u0342', // circumflex
  '|': '\u0345', // iota subscript
  '+': '\u0308', // diaeresis
};

/// The order marks are composed in: breathing, diaeresis, accent, iota
/// subscript. Greek letters have precomposed forms only in this order.
const _order = ['\u0313', '\u0314', '\u0308', '\u0300', '\u0301', '\u0342', '\u0345'];

/// Converts Greek in Beta Code to Unicode: `a)/nqrwpos` is ἄνθρωπος and
/// `*logos` is Λόγος.
///
/// Marks may stand in any order and before or after their letter, as some
/// sources write them; they are put in the canonical order and composed. Text
/// that is not Greek passes through as it is.
String betaCodeToGreek(String source) {
  final out = StringBuffer();
  var upper = false;
  var base = '';
  final marks = <String>[];

  void flush() {
    if (base.isEmpty) return;
    marks.sort((a, b) => _order.indexOf(a).compareTo(_order.indexOf(b)));
    out
      ..write(upper ? base.toUpperCase() : base)
      ..writeAll(marks);
    base = '';
    marks.clear();
    upper = false;
  }

  for (final c in source.split('')) {
    if (c == '*') {
      flush();
      if (upper) out.write('*');
      upper = true;
    } else if (_letters[c.toLowerCase()] case final letter?) {
      flush();
      base = letter;
    } else if (_marks[c] case final mark?) {
      marks.add(mark);
    } else {
      flush();
      if (upper) {
        out.write('*');
        upper = false;
      }
      out.write(c);
    }
  }
  flush();
  if (upper) out.write('*');
  return _finalSigma(compose(out.toString()));
}

/// What [betaCodeToGreek] changes in [text], word by word, in order. [start] and
/// [end] limit it to a part of the text.
List<TextChange> betaCodeChanges(String text, {int start = 0, int? end}) => [
  for (final word in RegExp(r'\S+').allMatches(text.substring(start, end)))
    if (betaCodeToGreek(word[0]!) case final greek when greek != word[0])
      TextChange(start + word.start, start + word.end, greek),
];

/// A sigma at the end of a word is written ς.
String _finalSigma(String text) =>
    text.replaceAllMapped(RegExp(r'σ(?![\p{Script=Greek}\p{M}])', unicode: true), (_) => 'ς');
