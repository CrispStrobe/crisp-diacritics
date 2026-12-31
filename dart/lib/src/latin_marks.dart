import 'diacritizer.dart';

const _latinBases = 'aeiouyAEIOUY';
const _latinMacrons = 'āēīōūȳĀĒĪŌŪȲ';
final _combining = RegExp(r'\p{M}', unicode: true);

/// Converts half-open UTF-16 spans from `crisp_language` into validated edits.
///
/// Only unmarked ASCII Latin vowels (`aeiouyAEIOUY`) may be lengthened to their
/// precomposed macron equivalents (`āēīōūȳĀĒĪŌŪȲ`). Preserves case, non-BMP
/// offsets, and any existing marks or combining characters.
List<TextChange> latinMarkChanges(String text, Iterable<({int start, int end, String replacement})> edits) {
  final changes = <TextChange>[];
  var limit = 0;
  for (final e in edits) {
    if (e.start < limit || e.end != e.start + 1 || e.end > text.length) {
      throw ArgumentError('Invalid Latin edit range (${e.start}..${e.end})');
    }
    final index = _latinBases.indexOf(text[e.start]);
    if (index < 0 ||
        _latinMacrons[index] != e.replacement ||
        (e.end < text.length && _combining.matchAsPrefix(text, e.end) != null)) {
      throw ArgumentError('Latin edit at ${e.start}..${e.end} would change existing text');
    }
    changes.add(TextChange(e.start, e.end, e.replacement));
    limit = e.end;
  }
  return changes;
}

/// Returns the inverse edits that restore [original] after applying [changes]
/// produced by [latinMarkChanges].
List<TextChange> reverseLatinMarkChanges(String original, Iterable<TextChange> changes) {
  final inverse = <TextChange>[];
  var limit = 0;
  for (final c in changes) {
    if (c.start < limit || c.end != c.start + 1 || c.end > original.length) {
      throw ArgumentError('Invalid Latin edit range (${c.start}..${c.end})');
    }
    final index = _latinBases.indexOf(original[c.start]);
    if (index < 0 ||
        _latinMacrons[index] != c.text ||
        (c.end < original.length && _combining.matchAsPrefix(original, c.end) != null)) {
      throw ArgumentError('Latin change at ${c.start}..${c.end} is not a reversible macron edit');
    }
    inverse.add(TextChange(c.start, c.end, original[c.start]));
    limit = c.end;
  }
  return inverse;
}

/// Returns the ordered [TextChange] edits that strip Latin vowel macrons
/// (precomposed `āēīōūȳĀĒĪŌŪȲ` and combining `U+0304` on ASCII Latin vowels)
/// from [text] within `[start, end)`, leaving accents (`é`), breves (`ă`),
/// Greek macrons (`ᾱ`), and other scripts untouched.
List<TextChange> latinMacronRemovals(String text, {int start = 0, int? end}) {
  final stop = end ?? text.length;
  if (start < 0 || stop < start || stop > text.length) {
    throw RangeError('Invalid range ($start..$stop) for length ${text.length}');
  }
  final changes = <TextChange>[];
  var onLatinVowel = false;
  for (var i = 0; i < stop; i++) {
    final ch = text[i];
    final inRange = i >= start;
    final macronIndex = _latinMacrons.indexOf(ch);
    if (macronIndex >= 0) {
      if (inRange) changes.add(TextChange(i, i + 1, _latinBases[macronIndex]));
      onLatinVowel = true;
    } else if (_combining.matchAsPrefix(text, i) case final match?) {
      if (inRange && onLatinVowel && text.codeUnitAt(i) == 0x0304) {
        changes.add(TextChange(i, i + 1, ''));
      }
      if (match.end > i + 1) i = match.end - 1;
    } else {
      onLatinVowel = _latinBases.contains(ch);
    }
  }
  return changes;
}

/// [text] with Latin vowel macrons removed (optionally limited to `[start, end)`).
String withoutLatinMacrons(String text, {int start = 0, int? end}) =>
    applyChanges(text, latinMacronRemovals(text, start: start, end: end));
