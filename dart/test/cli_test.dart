import 'dart:convert';
import 'dart:io';

import 'package:crisp_diacritics/crisp_diacritics.dart';
import 'package:test/test.dart';

import '../bin/crisp_diacritics.dart' as cli;

void main() {
  test('help and unknown commands/options', () async {
    final out = StringBuffer(), err = StringBuffer();
    expect(await cli.runCli(['--help'], out: out, err: err), 0);
    expect(out.toString(), contains('Usage:'));
    expect(err.toString(), isEmpty);

    out.clear();
    expect(await cli.runCli(['bogus'], out: out, err: err), 2);
    expect(err.toString(), contains('Unknown command'));

    err.clear();
    expect(await cli.runCli(['hebrew', '--nope', 'שלום'], out: out, err: err), 2);
    expect(err.toString(), contains('Unknown option'));
  });

  test('diacritizes Hebrew, Greek, and Arabic with options', () async {
    Future<String> run(List<String> args, {List<String>? stdinLines}) async {
      final out = StringBuffer(), err = StringBuffer();
      final code = await cli.runCli(
        args,
        out: out,
        err: err,
        inputLines: stdinLines == null ? null : Stream.fromIterable(stdinLines),
      );
      expect(code, 0, reason: err.toString());
      return out.toString().trimRight();
    }

    expect(compose(await run(['hebrew', 'בראשית ברא אלהים'])), compose('בְּרֵאשִׁית בָּרָא אֱלֹהִים'));
    expect(compose(await run(['hebrew', '--known-only', 'סעראדאריו מלך'])), startsWith('סעראדאריו מ'));
    expect(compose(await run(['hebrew', '--bare-name', '--dots-only', 'יהוה שמע ישראל'])), compose('יהוה שׁמע ישׂראל'));
    expect(compose(await run(['hebrew', '--mishnah', 'רבי יהודה אומר'])), compose('רְבִּי יְהוּדָה אוֹמֵר'));
    expect(await run(['hebrew', '--strip', 'בְּרֵאשִׁית']), 'בראשית');
    expect(compose(await run(['hebrew', '--strip-only', 'cantillation', 'בְּרֵאשִׁ֖ית'])), compose('בְּרֵאשִׁית'));
    expect(compose(await run(['hebrew', '--strip-only=points', 'בְּרֵאשִׁ֖ית'])), compose('בראש֖ית'));

    expect(await run(['greek', 'Εν αρχη ην ο λογος']), 'Ἐν ἀρχῇ ἦν ὁ λόγος');
    expect(await run(['greek', '--bare-words', 'ἁ ἀγαθος, ανθρωπος']), 'ἁ ἀγαθος, ἄνθρωπος');
    expect(await run(['greek', '--no-grave', 'αυτον και θεον ειδεν']), 'αὐτόν καί θεόν εἶδεν');
    expect(await run(['greek', '--strip', 'Ἐν ἀρχῇ ἦν ὁ λόγος']), 'Εν αρχη ην ο λογος');
    expect(await run(['greek', '--strip-only', 'accents', 'Ἐν ἀρχῇ']), 'Ἐν ἀρχῃ');

    expect(
      compose(await run(['arabic', '--reduced', 'ذهب الرجل إلى المدرسة'])),
      compose('ذَهَب الرَّجُل إِلَى الْمَدْرَسَة'),
    );
    expect(await run(['arabic', '--strip-only', 'vowels', 'كِتَابٌ\u06D6']), 'كتاب\u06D6');
    expect(await run(['arabic', '--strip-only=recitation', 'كِتَابٌ\u06D6']), 'كِتَابٌ');

    final rawChanges = jsonDecode(await run(['greek', '--changes', 'ο λογος'])) as List<Object?>;
    final parsedChanges = [
      for (final item in rawChanges.cast<Map<String, Object?>>())
        TextChange(item['start']! as int, item['end']! as int, item['text']! as String),
    ];
    expect(applyChanges('ο λογος', parsedChanges), 'ὁ λόγος');

    final stripChanges =
        jsonDecode(await run(['greek', '--strip-only', 'accents', '--changes', 'Ἐν ἀρχῇ'])) as List<Object?>;
    final parsedStrips = [
      for (final item in stripChanges.cast<Map<String, Object?>>())
        TextChange(item['start']! as int, item['end']! as int, item['text']! as String),
    ];
    expect(applyChanges('Ἐν ἀρχῇ', parsedStrips), 'Ἐν ἀρχῃ');

    expect(await run(['beta', 'mh=nin a)/eide']), 'μῆνιν ἄειδε');
    expect(await run(['beta', '--to-beta', 'μῆνιν ἄειδε']), 'mh=nin a)/eide');
    expect(await run(['latin', 'mar7aba keef 7alak']), 'مرحبا كيف حالك');

    expect(await run(['beta'], stdinLines: ['lo/gos', '*qe/os']), 'λόγος\nΘέος');
    expect(compose(await run(['hebrew', '--rules', 'lib/assets/hebrew.cdr', 'שלום'])), compose('שָׁלוֹם'));
    expect(compose(await run(['hebrew', '--rules=lib/assets/hebrew.cdr', 'שלום'])), compose('שָׁלוֹם'));

    final tempDir = Directory.systemTemp.createTempSync('crisp_cli_test_');
    try {
      final inputFile = File('${tempDir.path}/in.txt')..writeAsStringSync('\uFEFFΕν αρχη\r\nην ο λογος\n');
      final outputFile = File('${tempDir.path}/out.txt');
      expect(await run(['greek', '-i', inputFile.path, '-o', outputFile.path]), isEmpty);
      expect(outputFile.readAsStringSync().trimRight(), 'Ἐν ἀρχῇ\nἦν ὁ λόγος');

      final outErr = StringBuffer(), errBuf = StringBuffer();
      expect(await cli.runCli(['greek', '-i', inputFile.path, '-o', inputFile.path], out: outErr, err: errBuf), 2);
      expect(errBuf.toString(), contains('Input and output paths must differ'));

      errBuf.clear();
      expect(await cli.runCli(['greek', '--input=${inputFile.path}', 'extra'], out: outErr, err: errBuf), 2);
      expect(errBuf.toString(), contains('Cannot combine --input'));

      errBuf.clear();
      expect(await cli.runCli(['greek', '-i', '${tempDir.path}/missing.txt'], out: outErr, err: errBuf), 2);
      expect(errBuf.toString(), contains('Input file not found'));
    } finally {
      tempDir.deleteSync(recursive: true);
    }

    expect(await run(['--version']), 'crisp_diacritics 0.3.11');
    expect(await run(['-V']), 'crisp_diacritics 0.3.11');

    expect(await run(['latin', '--strip', '📜 Āvā, café, ă, ᾱ, a\u0304.']), '📜 Ava, café, ă, ᾱ, a.');
    final latinStripChanges = jsonDecode(await run(['latin', '--strip', '--changes', 'Āvā, café, ᾱ'])) as List<Object?>;
    final parsedLatinStrips = [
      for (final item in latinStripChanges.cast<Map<String, Object?>>())
        TextChange(item['start']! as int, item['end']! as int, item['text']! as String),
    ];
    expect(applyChanges('Āvā, café, ᾱ', parsedLatinStrips), 'Ava, café, ᾱ');

    final hebCheck = await run(['hebrew', '--check', 'בְּרֵאשִׁ֖ית בָּרָא אֱלֹהִים']);
    expect(hebCheck, contains('Exact matches: 3 / 3 (100.00%)'));

    final grcJson = jsonDecode(await run(['greek', '--check', '--json', 'Ἐν ἀρχῇ ἦν ὁ λόγος'])) as Map<String, Object?>;
    expect(grcJson['total'], 5);
    expect(grcJson['matches'], 5);
    expect(grcJson['differences'], isEmpty);

    // Pitch-only excludes breathing-only words (Ἐν, ὁ) and scores ἀρχῇ, ἦν, λόγος.
    final grcPitch =
        jsonDecode(await run(['greek', '--check', '--pitch-only', '--json', 'Ἐν ἀρχῇ ἦν ὁ λόγος']))
            as Map<String, Object?>;
    expect(grcPitch['pitchOnly'], true);
    expect(grcPitch['total'], 3);
    expect(grcPitch['matches'], 3);
    expect(grcPitch['differences'], isEmpty);

    final arbJson = jsonDecode(await run(['arabic', '--check', '--json', 'عَنْ أَبَانِ بْنِ'])) as Map<String, Object?>;
    expect(arbJson['total'], 3);
    expect(arbJson['matches'], lessThan(3));
    expect(arbJson['differences'], isNotEmpty);

    // Standalone small waw (U+06E5) and recitation signs stay aligned and ignored.
    final arbRec =
        jsonDecode(await run(['arabic', '--check', '--json', 'بِسْمِ \u06E5 اللَّهِ\u06D6'])) as Map<String, Object?>;
    expect(arbRec['total'], 2);

    final out = StringBuffer(), err = StringBuffer();
    expect(await cli.runCli(['arabic', '--rules'], out: out, err: err), 2);
    expect(err.toString(), contains('Missing path'));
    err.clear();
    expect(await cli.runCli(['arabic', '--rules', 'does_not_exist.cdr', 'كتاب'], out: out, err: err), 2);
    expect(err.toString(), contains('Rules file not found'));
    err.clear();
    expect(await cli.runCli(['hebrew', '--strip-only', 'vowels', 'שלום'], out: out, err: err), 2);
    expect(err.toString(), contains('Unknown mark kind'));
    err.clear();
    expect(await cli.runCli(['beta', '--changes', 'lo/gos'], out: out, err: err), 2);
    expect(err.toString(), contains('only valid for hebrew, greek, or arabic'));
    err.clear();
    expect(await cli.runCli(['latin', '--changes', 'mar7aba'], out: out, err: err), 2);
    expect(err.toString(), contains('--changes on latin requires --strip'));
    err.clear();
    expect(await cli.runCli(['latin', '--strip-only', 'macrons', 'Āvā'], out: out, err: err), 2);
    expect(err.toString(), contains('--strip-only is only valid'));
    err.clear();
    expect(await cli.runCli(['hebrew', '--json', 'שלום'], out: out, err: err), 2);
    expect(err.toString(), contains('--json is only valid with --check'));
    err.clear();
    expect(await cli.runCli(['hebrew', '--check', '--pitch-only', 'שָׁלוֹם'], out: out, err: err), 2);
    expect(err.toString(), contains('--pitch-only is only valid with greek --check'));
    err.clear();
    expect(await cli.runCli(['greek', '--pitch-only', 'λόγος'], out: out, err: err), 2);
    expect(err.toString(), contains('--pitch-only is only valid with greek --check'));
    err.clear();
    expect(await cli.runCli(['greek', '--check', '--pitch-only', '--bare-words', 'λόγος'], out: out, err: err), 2);
    expect(err.toString(), contains('--pitch-only cannot be combined with --bare-words'));
    err.clear();
    expect(await cli.runCli(['hebrew', '--check', '--strip', 'שלום'], out: out, err: err), 2);
    expect(err.toString(), contains('--check cannot be combined'));
    err.clear();
    expect(await cli.runCli(['beta', '--check', 'lo/gos'], out: out, err: err), 2);
    expect(err.toString(), contains('--check is only valid'));
  });
}
