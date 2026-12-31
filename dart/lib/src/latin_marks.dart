import 'diacritizer.dart';

/// Convert half-open UTF-16 spans from crisp_language into validated edits.
/// Only unmarked vowels may be lengthened. Preserve case and combining text.
List<TextChange> latinMarkChanges(String text, Iterable<({int start, int end, String replacement})> edits) {
  const bases = 'aeiouyAEIOUY', marks = 'āēīōūȳĀĒĪŌŪȲ';
  final changes = <TextChange>[];
  final combining = RegExp(r'\p{M}', unicode: true);
  var limit = 0;
  for (final e in edits) {
    if (e.start < limit || e.end != e.start + 1 || e.end > text.length) {
      throw ArgumentError('Invalid Latin edit range');
    }
    final index = bases.indexOf(text[e.start]);
    if (index < 0 ||
        marks[index] != e.replacement ||
        (e.end < text.length && combining.matchAsPrefix(text, e.end) != null)) {
      throw ArgumentError('Latin edit would change existing text');
    }
    changes.add(TextChange(e.start, e.end, e.replacement));
    limit = e.end;
  }
  return changes;
}
