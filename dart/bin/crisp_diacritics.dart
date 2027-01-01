import 'dart:convert';
import 'dart:io';
import 'dart:isolate';
import 'dart:typed_data';

import 'package:crisp_diacritics/crisp_diacritics.dart';

const _version = '0.3.10';

const _usage = '''
Usage: dart run crisp_diacritics <command> [options] [text...]

Commands:
  hebrew   Add Biblical/Rabbinic/Modern Hebrew niqqud (or strip with --strip)
  greek    Add Ancient Greek polytonic diacritics (or strip with --strip)
  arabic   Add Arabic tashkeel via Tashkeel Kitab rules (or strip with --strip)
  beta     Convert Greek Beta Code (e.g. mh=nin a)/eide) to Unicode
  latin    Convert Arabic typed in Latin letters (Arabizi) to Arabic script,
           or strip Latin vowel macrons with --strip

Options:
  --reduced            Reduced marks (Hebrew no consonant dagesh, Greek no
                       accents, Arabic no case endings)
  --known-only         Hebrew: leave words outside the lexicon bare (ss03)
  --bare-name          Hebrew: leave the Tetragrammaton bare (ss04)
  --dots-only          Hebrew: dagesh/mappiq and shin/sin dots only (ss05)
  --mishnah            Hebrew: prefer Kaufmann Mishnah readings (ss06)
  --bare-words         Greek: complete bare words only (ss08)
  --no-grave           Greek: keep acute in place of every grave (ss06)
  --rules <path>       Load a custom .cdr rules file (e.g. build/prose.cdr)
  --strip              Remove all diacritics for the language (or Latin vowel
                       macrons on latin, preserving accents and Greek macrons)
  --strip-only <kinds> Remove comma-separated mark kinds:
                       hebrew: points, cantillation (or accents)
                       greek:  accents, breathings, other
                       arabic: vowels, recitation
  --changes            Emit UTF-16 TextChange spans as JSON instead of text
  --check              Strip marks, predict locally, and score exact word matches
  --pitch-only         Greek --check: strip and score pitch accents only
  --json               Emit --check evaluation report as JSON
  -i, --input <path>   Read UTF-8 input from a file instead of stdin/args
  -o, --output <path>  Write UTF-8 output to a file instead of stdout
  --to-beta            Beta: convert Unicode Greek back to Beta Code
  -V, --version        Show CLI version
  -h, --help           Show this help message

If no text arguments or --input are given, reads UTF-8 lines from stdin.
''';

final _wordPattern = RegExp(r'''\p{L}[\p{L}\p{M}]*(?:['’"׳״]\p{L}[\p{L}\p{M}]*)*''', unicode: true);

const _stripKindMap = {
  'hebrew': {
    'points': MarkKind.hebrewPoints,
    'cantillation': MarkKind.hebrewAccents,
    'accents': MarkKind.hebrewAccents,
  },
  'greek': {'accents': MarkKind.greekAccents, 'breathings': MarkKind.greekBreathings, 'other': MarkKind.greekOther},
  'arabic': {'vowels': MarkKind.arabicVowels, 'recitation': MarkKind.arabicRecitation},
};

Set<MarkKind>? _parseStripKinds(String command, String spec, StringSink err) {
  final allowed = _stripKindMap[command];
  if (allowed == null) {
    err.writeln('--strip-only is only valid for hebrew, greek, or arabic');
    return null;
  }
  final kinds = <MarkKind>{};
  for (final raw in spec.split(',')) {
    final name = raw.trim().toLowerCase();
    if (name.isEmpty) continue;
    final kind = allowed[name];
    if (kind == null) {
      err.writeln('Unknown mark kind for $command: $name (valid: ${allowed.keys.join(', ')})');
      return null;
    }
    kinds.add(kind);
  }
  if (kinds.isEmpty) {
    err.writeln('Missing mark kinds after --strip-only');
    return null;
  }
  return kinds;
}

String _encodeChanges(List<TextChange> changes) => jsonEncode([
  for (final c in changes) {'start': c.start, 'end': c.end, 'text': c.text},
]);

bool _sameFilePath(String a, String b) {
  final fileA = File(a);
  final fileB = File(b);
  if (fileA.absolute.uri.normalizePath() == fileB.absolute.uri.normalizePath()) return true;
  if (fileA.existsSync() && fileB.existsSync()) {
    return fileA.resolveSymbolicLinksSync() == fileB.resolveSymbolicLinksSync();
  }
  return false;
}

Set<MarkKind> _allKindsFor(String command) => switch (command) {
  'hebrew' => {MarkKind.hebrewPoints, MarkKind.hebrewAccents},
  'greek' => {MarkKind.greekAccents, MarkKind.greekBreathings, MarkKind.greekOther},
  'arabic' => {MarkKind.arabicVowels, MarkKind.arabicRecitation},
  _ => const <MarkKind>{},
};

String _normalizeForCheck(String word, String command, {bool pitchOnly = false}) {
  final cleaned = switch (command) {
    'hebrew' => withoutMarks(word, {MarkKind.hebrewAccents}),
    'arabic' => withoutMarks(word, {MarkKind.arabicRecitation}),
    'greek' =>
      pitchOnly
          ? withoutMarks(word, {MarkKind.greekBreathings, MarkKind.greekOther})
          : String.fromCharCodes(decompose(word).where((r) => r != 0x0304 && r != 0x0306)),
    _ => word,
  };
  return compose(cleaned);
}

Map<String, Object?> _evaluateCheck(
  String command,
  List<String> lines,
  Diacritizer diacritizer,
  Amount amount,
  Set<MarkOption> options, {
  bool pitchOnly = false,
}) {
  final allKinds = _allKindsFor(command);
  final stripKinds = pitchOnly ? const {MarkKind.greekAccents} : allKinds;
  var total = 0;
  var matches = 0;
  var wordPos = 0;
  final diffs = <Map<String, Object?>>[];

  for (final line in lines) {
    final bare = withoutMarks(line, stripKinds);
    final predictedLine = diacritizer.convert(bare, amount: amount, options: options);
    final origWords = [
      for (final m in _wordPattern.allMatches(line))
        if (withoutMarks(m[0]!, allKinds).isNotEmpty) m[0]!,
    ];
    final predWords = [
      for (final m in _wordPattern.allMatches(predictedLine))
        if (withoutMarks(m[0]!, allKinds).isNotEmpty) m[0]!,
    ];
    final count = origWords.length < predWords.length ? origWords.length : predWords.length;
    for (var i = 0; i < count; i++) {
      wordPos++;
      final orig = origWords[i];
      final pred = predWords[i];
      final origNorm = _normalizeForCheck(orig, command, pitchOnly: pitchOnly);
      final bareWord = compose(withoutMarks(origNorm, allKinds));
      if (origNorm == bareWord) continue; // Ignore unmarked (or breathing-only in pitchOnly) words.
      total++;
      final predNorm = _normalizeForCheck(pred, command, pitchOnly: pitchOnly);
      if (origNorm == predNorm) {
        matches++;
      } else if (diffs.length < 20) {
        diffs.add({'word': wordPos, 'expected': orig, 'predicted': pred});
      }
    }
  }

  return {
    'total': total,
    'matches': matches,
    'accuracy': total == 0 ? 0.0 : matches / total,
    if (pitchOnly) 'pitchOnly': true,
    'differences': diffs,
  };
}

Future<Uint8List> _readAsset(String name) async {
  final uri = await Isolate.resolvePackageUri(Uri.parse('package:crisp_diacritics/assets/$name'));
  if (uri != null) {
    final file = File.fromUri(uri);
    if (file.existsSync()) return file.readAsBytesSync();
  }
  final fallback = File('lib/assets/$name');
  if (fallback.existsSync()) return fallback.readAsBytesSync();
  throw FileSystemException('Asset not found: $name');
}

/// Runs the CLI with [arguments], writing output to [out] and errors to [err].
/// Returns the process exit code (0 on success, 2 on usage error).
Future<int> runCli(List<String> arguments, {StringSink? out, StringSink? err, Stream<String>? inputLines}) async {
  final stdoutSink = out ?? stdout;
  final stderrSink = err ?? stderr;

  if (arguments.isEmpty || arguments.contains('-h') || arguments.contains('--help')) {
    stdoutSink.write(_usage);
    return 0;
  }
  if (arguments.length == 1 && (arguments.first == '-V' || arguments.first == '--version')) {
    stdoutSink.writeln('crisp_diacritics $_version');
    return 0;
  }

  final command = arguments.first;
  if (!const {'hebrew', 'greek', 'arabic', 'beta', 'latin'}.contains(command)) {
    stderrSink.writeln('Unknown command: $command\n');
    stderrSink.write(_usage);
    return 2;
  }

  var amount = Amount.full;
  var strip = false;
  String? stripOnlySpec;
  var emitChanges = false;
  var checkMode = false;
  var pitchOnly = false;
  var jsonMode = false;
  var toBeta = false;
  String? rulesPath;
  String? inputPath;
  String? outputPath;
  final options = <MarkOption>{};
  final positional = <String>[];
  var parseFlags = true;

  final rest = arguments.skip(1).toList();
  for (var i = 0; i < rest.length; i++) {
    final arg = rest[i];
    if (parseFlags && arg == '--') {
      parseFlags = false;
      continue;
    }
    if (parseFlags && arg.startsWith('--rules=')) {
      rulesPath = arg.substring('--rules='.length);
      if (rulesPath.isEmpty) {
        stderrSink.writeln('Missing path after --rules=\n');
        stderrSink.write(_usage);
        return 2;
      }
      continue;
    }
    if (parseFlags && arg == '--rules') {
      if (i + 1 >= rest.length) {
        stderrSink.writeln('Missing path after --rules\n');
        stderrSink.write(_usage);
        return 2;
      }
      rulesPath = rest[++i];
      continue;
    }
    if (parseFlags && arg.startsWith('--input=')) {
      inputPath = arg.substring('--input='.length);
      if (inputPath.isEmpty) {
        stderrSink.writeln('Missing path after --input=\n');
        stderrSink.write(_usage);
        return 2;
      }
      continue;
    }
    if (parseFlags && (arg == '-i' || arg == '--input')) {
      if (i + 1 >= rest.length) {
        stderrSink.writeln('Missing path after $arg\n');
        stderrSink.write(_usage);
        return 2;
      }
      inputPath = rest[++i];
      continue;
    }
    if (parseFlags && arg.startsWith('--output=')) {
      outputPath = arg.substring('--output='.length);
      if (outputPath.isEmpty) {
        stderrSink.writeln('Missing path after --output=\n');
        stderrSink.write(_usage);
        return 2;
      }
      continue;
    }
    if (parseFlags && (arg == '-o' || arg == '--output')) {
      if (i + 1 >= rest.length) {
        stderrSink.writeln('Missing path after $arg\n');
        stderrSink.write(_usage);
        return 2;
      }
      outputPath = rest[++i];
      continue;
    }
    if (parseFlags && arg.startsWith('--strip-only=')) {
      stripOnlySpec = arg.substring('--strip-only='.length);
      if (stripOnlySpec.isEmpty) {
        stderrSink.writeln('Missing mark kinds after --strip-only=\n');
        stderrSink.write(_usage);
        return 2;
      }
      continue;
    }
    if (parseFlags && arg == '--strip-only') {
      if (i + 1 >= rest.length) {
        stderrSink.writeln('Missing mark kinds after --strip-only\n');
        stderrSink.write(_usage);
        return 2;
      }
      stripOnlySpec = rest[++i];
      continue;
    }
    if (parseFlags && arg.startsWith('-')) {
      switch (arg) {
        case '--reduced':
          amount = Amount.reduced;
        case '--known-only':
          options.add(MarkOption.knownWordsOnly);
        case '--bare-name':
          options.add(MarkOption.divineNameBare);
        case '--dots-only':
          options.add(MarkOption.dageshAndShinOnly);
        case '--mishnah':
          options.add(MarkOption.mishnah);
        case '--bare-words':
          options.add(MarkOption.bareWordsOnly);
        case '--no-grave':
          options.add(MarkOption.acuteForGrave);
        case '--strip':
          strip = true;
        case '--changes':
          emitChanges = true;
        case '--check':
          checkMode = true;
        case '--pitch-only':
          pitchOnly = true;
        case '--json':
          jsonMode = true;
        case '--to-beta':
          toBeta = true;
        default:
          stderrSink.writeln('Unknown option: $arg\n');
          stderrSink.write(_usage);
          return 2;
      }
    } else {
      positional.add(arg);
    }
  }

  if (jsonMode && !checkMode) {
    stderrSink.writeln('--json is only valid with --check');
    return 2;
  }
  if (pitchOnly && (!checkMode || command != 'greek')) {
    stderrSink.writeln('--pitch-only is only valid with greek --check');
    return 2;
  }
  if (pitchOnly && options.contains(MarkOption.bareWordsOnly)) {
    stderrSink.writeln('--pitch-only cannot be combined with --bare-words');
    return 2;
  }
  if (checkMode && (strip || stripOnlySpec != null || emitChanges)) {
    stderrSink.writeln('--check cannot be combined with --strip, --strip-only, or --changes');
    return 2;
  }
  if (inputPath != null && positional.isNotEmpty) {
    stderrSink.writeln('Cannot combine --input with positional text arguments');
    return 2;
  }
  if (inputPath != null && !File(inputPath).existsSync()) {
    stderrSink.writeln('Input file not found: $inputPath');
    return 2;
  }
  if (inputPath != null && outputPath != null && _sameFilePath(inputPath, outputPath)) {
    stderrSink.writeln('Input and output paths must differ: $outputPath');
    return 2;
  }

  Future<List<String>> readAllLines() async {
    if (inputPath != null) {
      final raw = File(inputPath).readAsStringSync().replaceFirst('\uFEFF', '');
      return const LineSplitter().convert(raw);
    }
    if (positional.isNotEmpty) return [positional.join(' ')];
    final stream = inputLines ?? stdin.transform(utf8.decoder).transform(const LineSplitter());
    return await stream.toList();
  }

  if (checkMode) {
    if (command == 'beta' || command == 'latin') {
      stderrSink.writeln('--check is only valid for hebrew, greek, or arabic');
      return 2;
    }
    final Uint8List bytes;
    if (rulesPath != null) {
      final file = File(rulesPath);
      if (!file.existsSync()) {
        stderrSink.writeln('Rules file not found: $rulesPath');
        return 2;
      }
      bytes = file.readAsBytesSync();
    } else {
      bytes = await _readAsset('$command.cdr');
    }
    final diacritizer = Diacritizer.read(bytes);
    final lines = await readAllLines();
    final report = _evaluateCheck(command, lines, diacritizer, amount, options, pitchOnly: pitchOnly);
    final fileBuffer = outputPath == null ? null : StringBuffer();
    final sink = fileBuffer ?? stdoutSink;
    if (jsonMode) {
      sink.writeln(jsonEncode(report));
    } else {
      final total = report['total']! as int;
      final matches = report['matches']! as int;
      final pct = total == 0 ? '0.00' : (100 * matches / total).toStringAsFixed(2);
      sink.writeln('Exact matches: $matches / $total ($pct%)');
      for (final diff in (report['differences']! as List<Object?>).cast<Map<String, Object?>>()) {
        sink.writeln('  Word ${diff['word']}: ${diff['expected']} -> ${diff['predicted']}');
      }
    }
    if (outputPath != null) {
      File(outputPath).writeAsStringSync(fileBuffer.toString());
    }
    return 0;
  }

  final String Function(String) transform;
  if (command == 'beta') {
    if (emitChanges || strip || stripOnlySpec != null) {
      stderrSink.writeln('--strip, --strip-only, and --changes are only valid for hebrew, greek, or arabic');
      return 2;
    }
    transform = toBeta ? greekToBetaCode : betaCodeToGreek;
  } else if (command == 'latin') {
    if (stripOnlySpec != null) {
      stderrSink.writeln('--strip-only is only valid for hebrew, greek, or arabic');
      return 2;
    }
    if (strip) {
      transform = emitChanges ? (line) => _encodeChanges(latinMacronRemovals(line)) : withoutLatinMacrons;
    } else if (emitChanges) {
      stderrSink.writeln('--changes on latin requires --strip');
      return 2;
    } else {
      final reader = LatinToArabic.read(await _readAsset('arabic_words.xz'));
      transform = reader.convert;
    }
  } else if (strip || stripOnlySpec != null) {
    final Set<MarkKind> kinds;
    if (stripOnlySpec != null) {
      final parsed = _parseStripKinds(command, stripOnlySpec, stderrSink);
      if (parsed == null) return 2;
      kinds = parsed;
    } else {
      kinds = _allKindsFor(command);
    }
    transform = emitChanges ? (line) => _encodeChanges(removalOf(line, kinds)) : (line) => withoutMarks(line, kinds);
  } else {
    final Uint8List bytes;
    if (rulesPath != null) {
      final file = File(rulesPath);
      if (!file.existsSync()) {
        stderrSink.writeln('Rules file not found: $rulesPath');
        return 2;
      }
      bytes = file.readAsBytesSync();
    } else {
      bytes = await _readAsset('$command.cdr');
    }
    final diacritizer = Diacritizer.read(bytes);
    transform = emitChanges
        ? (line) => _encodeChanges(diacritizer.changes(line, amount: amount, options: options))
        : (line) => diacritizer.convert(line, amount: amount, options: options);
  }

  final fileBuffer = outputPath == null ? null : StringBuffer();
  final sink = fileBuffer ?? stdoutSink;

  if (inputPath != null) {
    final raw = File(inputPath).readAsStringSync().replaceFirst('\uFEFF', '');
    for (final line in const LineSplitter().convert(raw)) {
      sink.writeln(transform(line));
    }
  } else if (positional.isNotEmpty) {
    sink.writeln(transform(positional.join(' ')));
  } else {
    final lines = inputLines ?? stdin.transform(utf8.decoder).transform(const LineSplitter());
    await for (final line in lines) {
      sink.writeln(transform(line));
    }
  }

  if (outputPath != null) {
    File(outputPath).writeAsStringSync(fileBuffer.toString());
  }
  return 0;
}

Future<void> main(List<String> arguments) async {
  exitCode = await runCli(arguments);
}
