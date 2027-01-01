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
  final arabic = Diacritizer.read(File('lib/assets/arabic.cdr').readAsBytesSync());
  final shaped = jsonDecode(File('test/fixtures/shaped.json').readAsStringSync()) as Map<String, Object?>;

  group('writes what the font shows', () {
    for (final (name, rules) in [('hebrew', hebrew), ('greek', greek), ('arabic', arabic)]) {
      test(name, () {
        final pairs = shaped[name]! as List<Object?>;
        final wrong = _differences(pairs, rules.convert);
        expect(wrong.take(5).join('\n'), isEmpty, reason: '${wrong.length} of ${pairs.length}');
      });
    }
  });

  test('Mishnah readings keep manual points and combine with other display options', () {
    const m = MarkOption.mishnah;
    expect(compose(hebrew.convert('רבי אינו הלל')), compose('רַבִּי אֵינוֹ הִלֵּל'));
    expect(compose(hebrew.convert('רבי אינו הלל', options: {m})), compose('רְבִּי אֵינוּ הֶלֵּל'));
    expect(compose(hebrew.convert('רבי יהוה', options: {m, MarkOption.divineNameBare})), compose('רְבִּי יהוה'));
    expect(compose(hebrew.convert('רבי אינו', options: {m}, amount: Amount.reduced)), compose('רְבִי אֵינוּ'));
    expect(compose(hebrew.convert('רַבי', options: {m})), contains('רַ'));
  });

  test('Niqqud Noto 2.009 restores holam before shin and resolves rabbinic collocations', () {
    for (final (source, expected) in [
      ('משה', 'מֹשֶׁה'),
      ('במשה', 'בְּמֹשֶׁה'),
      ('שלש', 'שָׁלֹשׁ'),
      ('בשלשה', 'בִּשְׁלֹשָׁה'),
      ('השלשים', 'הַשְּׁלֹשִׁים'),
      ('לרכש', 'לִרְכֹּשׁ'),
      ('מַשה', 'מַשֶׁה'),
      ('והוא אמרו', 'וְהוּא אָמְרוֹ'),
      ('דרך אמרם', 'דֶּרֶךְ אָמְרָם'),
      ('אמרם זכרונם', 'אָמְרָם זִכְרוֹנָם'),
      ('הצרך לומר', 'הֻצְרַךְ לוֹמַר'),
      ('למה הצרך', 'לָמָּה הֻצְרַךְ'),
      ('הערב רב', 'הָעֵרֶב רַב'),
      ('מאמר הכתוב', 'מַאֲמַר הַכָּתוּב'),
      ('עון העגל', 'עֲוֹן הָעֵגֶל'),
      ('הוה ליה', 'הֲוָה לֵיהּ'),
      ('הדא הוא', 'הֲדָא הוּא'),
      ('ועין מה', 'וְעַיֵּן מַה'),
      ('ויש מפרשים', 'וְיֵשׁ מְפָרְשִׁים'),
      ('והנכון בעיני', 'וְהַנָּכוֹן בְּעֵינַי'),
      ('קאי על', 'קָאֵי עַל'),
      ('כמבאר למעלה', 'כַּמְבֹאָר לְמַעְלָה'),
      ('דקדק לומר', 'דִּקְדֵּק לוֹמַר'),
      ('ספר הכתוב', 'סִפֵּר הַכָּתוּב'),
      ('משמע לן', 'מַשְׁמַע לָן'),
      ('שכר העולם', 'שְׂכַר הָעוֹלָם'),
      ('כפל לומר', 'כָּפַל לוֹמַר'),
      ('היינו דכתיב', 'הַיְינוּ דִּכְתִיב'),
      ('ויש דרש', 'וְיֵשׁ דְּרָשׁ'),
      ('טעם אמרו', 'טַעַם אָמְרוֹ'),
    ]) {
      expect(compose(hebrew.convert(source)), compose(expected));
    }
    expect(compose(hebrew.convert('משה', amount: Amount.reduced)), compose('מֹשֶׁה'));
    expect(compose(hebrew.convert('משה', options: {MarkOption.dageshAndShinOnly})), compose('משׁה'));
  });

  test('short Greek forms preserve the selected breathing and resolve in context', () {
    for (final (source, expected) in [
      ('Ὠ ανδρες', 'Ὦ ἄνδρες'),
      ('ἠ καλος', 'ἢ καλός'),
      ('ᾩ', 'ᾯ'),
      ('Ἠν ο λογος', 'Ἦν ὁ λόγος'),
      ('ἑν και', 'ἓν καί'),
      ('οὐκ ἐστιν', 'οὐκ ἔστιν'),
      ('το εν', 'τὸ ἕν'),
      ('το εν τω κοσμω', 'τὸ ἐν τῷ κόσμῳ'),
      ('η γαρ γνωσις', 'ἡ γὰρ γνῶσις'),
      ('εστιν η ουκ εστιν', 'ἐστιν ἢ οὐκ ἔστιν'),
      ('ειη αν η ψυχη', 'εἴη ἂν ἡ ψυχή'),
      ('εως αν η', 'ἕως ἂν ᾖ'),
    ]) {
      expect(compose(greek.convert(source)), expected);
      expect(compose(greek.convert(String.fromCharCodes(decompose(source)))), expected);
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

  test('a consonantal vav loses its dagesh in reduced mode, a shuruq stays', () {
    expect(compose(hebrew.convert('תצוה', amount: Amount.reduced)), compose('תְצַוֶה'));
    expect(compose(hebrew.convert('תצוה', options: {MarkOption.dageshAndShinOnly})), compose('תּצוּה'));
    expect(compose(hebrew.convert('שוב', amount: Amount.reduced)), compose('שׁוּב'));
  });

  test('hyphen variants retain the same Hebrew context, doubled apostrophes protect abbreviations', () {
    for (final separator in ['־', '-', '‐', '‑', '\u00A0']) {
      final text = 'על פני תהום'.replaceAll(' ', separator);
      expect(compose(hebrew.convert(text)), compose('עַל פְּנֵי תְהוֹם'.replaceAll(' ', separator)));
    }
    for (final abbr in ["רש''י", 'רמב’’ם', 'חז׳׳ל']) {
      expect(hebrew.convert(abbr), abbr);
    }
  });

  test('a typed point on the last letter does not make an unknown word known', () {
    const known = {MarkOption.knownWordsOnly};
    expect(hebrew.convert('קליאטשקאָ', options: known), 'קליאטשקאָ');
    expect(compose(hebrew.convert('מלךְ', options: known)), compose('מֶלֶךְ'));
  });

  test('Arabic without the endings that tell the case', () {
    expect(compose(arabic.convert('ذهب الرجل إلى المدرسة')), compose('ذَهَبَ الرَّجُلُ إِلَى الْمَدْرَسَةِ'));
    expect(
      compose(arabic.convert('ذهب الرجل إلى المدرسة', amount: Amount.reduced)),
      compose('ذَهَب الرَّجُل إِلَى الْمَدْرَسَة'),
    );
  });

  test('tanwin that was typed on the alef is not written twice', () {
    expect(compose(arabic.convert('قرأت كتاباً')), compose('قَرَأْتُ كِتَاباً'));
  });

  test('unknown words and the name of God can stay bare', () {
    const text = 'סעראדאריו יהוה מלך';
    expect(hebrew.convert(text).split(' ').first, isNot('סעראדאריו'));
    final careful = hebrew.convert(text, options: {MarkOption.knownWordsOnly, MarkOption.divineNameBare});
    expect(careful, startsWith('סעראדאריו יהוה מ'));
    expect(withoutMarks(careful, {MarkKind.hebrewPoints}), text);
    expect(careful, isNot(text));
  });

  test('only dagesh and shin dots (ss05)', () {
    const opts = {MarkOption.dageshAndShinOnly};
    expect(compose(hebrew.convert('הדברים האלה', options: opts)), compose('הדּברים האלּה'));
    expect(compose(hebrew.convert('שמע ישראל', options: opts)), compose('שׁמע ישׂראל'));
    expect(compose(hebrew.convert('שוב', options: opts)), compose('שׁוב'));
    expect(compose(hebrew.convert('וצונו', options: opts)), compose('וצוּנו'));
  });

  test('preserve editorial readings beside bare words', () {
    const opts = {MarkOption.bareWordsOnly};
    expect(greek.convert('ἁ ἀγαθος, ανθρωπος', options: opts), 'ἁ ἀγαθος, ἄνθρωπος');
    expect(greek.convert('Ανθρωπῳ τιμῃ', options: opts), 'Ανθρωπῳ τιμῃ');
  });

  test('distinguish labels, initials and ambiguous tou after a marked word', () {
    const opts = {MarkOption.bareWordsOnly};
    expect(greek.convert('τῷ Ζ Η Θ Ι', options: opts), 'τῷ Ζ Η Θ Ι');
    expect(greek.convert('τὸ Ηθος', options: opts), 'τὸ Ἦθος');
    expect(greek.convert('ἕνεκά του', options: opts), 'ἕνεκά του');
    expect(greek.convert('περὶ του', options: opts), 'περὶ τοῦ');
    expect(greek.convert('καλος ἄνθρωπος', options: opts), 'καλὸς ἄνθρωπος');
    expect(greek.convert('καλος ἐστιν', options: opts), 'καλός ἐστιν');
    expect(greek.convert('Η γὰρ', options: opts), 'Ἢ γὰρ');
    expect(greek.convert('Η μὲν', options: opts), 'Ἡ μὲν');
  });

  test('texts without punctuation get no grave', () {
    expect(greek.convert('αυτον και θεον ειδεν'), contains('ὸ'));
    expect(greek.convert('αυτον και θεον ειδεν', options: {MarkOption.acuteForGrave}), 'αὐτόν καί θεόν εἶδεν');
  });

  test('other scripts, joiners and direction marks stay', () {
    expect(greek.changes('Hello, шалом 123 שלום'), isEmpty);
    expect(hebrew.convert('\u200Fשלום\u200F, x'), '\u200F${hebrew.convert('שלום')}\u200F, x');
    expect(greek.convert('😀 λογος'), '😀 λόγος');
    expect(hebrew.convert(''), '');
  });

  test('partial-word Greek phonological rules (6.109)', () {
    expect(
      greek.convert('οὐ, εἰ τις οὐ πω ὡς φησι ὁ γε ἡ τε οἱ τε αἱ τε ἐν τινι εἰς τι'),
      'οὔ, εἴ τις οὔ πω ὥς φησι ὅ γε ἥ τε οἵ τε αἵ τε ἔν τινι εἴς τι',
    );
    expect(
      greek.convert('λογος ἐστιν ἀγαθος. λογος ἐστιν. λογοι εἰσιν ἀληθεις.'),
      'λόγος ἐστὶν ἀγαθός. λόγος ἐστίν. λόγοι εἰσὶν ἀληθεῖς.',
    );
    expect(
      greek.convert('εἰ ἐστιν ὁ θεος. ὡς ἐστιν ἀγαθον. οὐκ ἐστιν ἀγαθον.'),
      'εἰ ἔστιν ὁ θεός. ὡς ἔστιν ἀγαθόν. οὐκ ἔστιν ἀγαθόν.',
    );
    expect(greek.convert('ὡς νῦν γε'), 'ὡς νῦν γε');
    expect(greek.convert('εἰ τις ὁ γε λογος ἐστιν', amount: Amount.reduced), 'εἰ τις ὁ γε λογος ἐστιν');
    expect(greek.convert('εἰ τις ὁ γε λογος ἐστιν', options: {MarkOption.bareWordsOnly}), 'εἰ τις ὁ γε λόγος ἐστιν');
  });

  test('orthotone esti, relative ho/hoi, and grave before circumflex/esti (6.110)', () {
    expect(
      greek.convert('και ἐστιν ἀγαθον. και πως; ἠ πως; το νυν ειναι. Ἐστιν ἀγαθον. λογος, ἐστιν. ἀλλ’ ἐστιν.'),
      'καὶ ἔστιν ἀγαθόν. καὶ πῶς; ἢ πῶς; τὸ νῦν εἶναι. Ἔστιν ἀγαθόν. λόγος, ἔστιν. ἀλλ’ ἔστιν.',
    );
    expect(
      greek.convert(
        'καθ’ ὁ λεγει. καθ’ ὁ τι. δι’ ὁ γινεται. προς ὁ βλεπει. ὁ ἀν ῃ. ὁ λεγω. οἱ ἀν ὠσιν. οἱ δη λεγουσιν. ὁ ἀνθρωπος.',
      ),
      'καθ’ ὃ λέγει. καθ’ ὅ τι. δι’ ὃ γίνεται. πρὸς ὃ βλέπει. ὃ ἂν ῃ. ὃ λέγω. οἳ ἂν ὦσιν. οἳ δὴ λέγουσιν. ὁ ἄνθρωπος.',
    );
    expect(
      greek.convert('καθ’ ὁ λεγει. οἱ δη λεγουσιν.', options: {MarkOption.acuteForGrave}),
      'καθ’ ὅ λέγει. οἵ δή λέγουσιν.',
    );
    expect(greek.convert('καθ’ ὁ λεγει. οἱ δη λεγουσιν.', amount: Amount.reduced), 'καθ’ ὁ λεγει. οἱ δη λεγουσιν.');
    expect(greek.convert('καθ’ ὁ λογος οἱ δη', options: {MarkOption.bareWordsOnly}), 'καθ’ ὁ λόγος οἱ δή');
  });

  test('iota-subscript circumflex, retained-mark forms, elision retention, and capitalized interrogatives (6.111)', () {
    expect(
      greek.convert('ψυχῃ δε πολλῃ ἀρετῃ μιᾳ ὡν αὑτη αὐτη δε ταὐτα δε ἑξ ἡδε αὐται δε ἑκαστη ὁρᾳ ἐᾳ'),
      'ψυχῇ δὲ πολλῇ ἀρετῇ μιᾷ ὧν αὕτη αὐτὴ δὲ ταὐτὰ δὲ ἓξ ἥδε αὐταὶ δὲ ἑκάστη ὁρᾷ ἐᾷ',
    );
    expect(
      greek.convert('αὑτῃ αὐτῃ ἑκαστῃ ὁρα. ἐα. εἰ. εἰ; εἰ, εἰ... ει. ει...'),
      'αὑτῇ αὐτῇ ἑκάστῃ ὅρα. ἔα. εἶ. εἶ; εἰ, εἰ... εἶ. εἰ...',
    );
    expect(
      greek.convert('δ’ ἐστιν ὁ λογος. δ’ εἰσιν. ἀλλ’ ἐστιν. ἀλλ’ εἰσιν. Τι. Τις. Τινα. τι. τις. τινα.'),
      'δ’ ἐστὶν ὁ λόγος. δ’ εἰσίν. ἀλλ’ ἔστιν. ἀλλ’ εἰσίν. Τί. Τίς. Τίνα. τι. τις. τινα.',
    );
    expect(greek.convert('δ’ ἐστιν ὁ λογος αὐτη δε', options: {MarkOption.acuteForGrave}), 'δ’ ἐστίν ὁ λόγος αὐτή δέ');
    expect(greek.convert('ψυχῃ αὑτη εἰ. δ’ ἐστιν Τις', amount: Amount.reduced), 'ψυχῃ αὑτη εἰ. δ’ ἐστιν Τις');
    expect(greek.convert('ψυχῃ αὑτη εἰ. δ’ ἐστιν', options: {MarkOption.bareWordsOnly}), 'ψυχῃ αὑτη εἰ. δ’ ἐστιν');
  });

  test('Smyth §163/§176 iota-subscript limitation, double-breathing guard, and retained forms (6.112)', () {
    expect(
      greek.convert('ἑτερᾳ. ετερᾳ. δευτερᾳ. ἐνεργειᾳ. ἀλλοτριᾳ. θαλασσᾳ. μοιρᾳ. θειᾳ. οἰκειᾳ. οἱᾳ. οἱῳ.'),
      'ἑτέρᾳ. ἑτέρᾳ. δευτέρᾳ. ἐνεργείᾳ. ἀλλοτρίᾳ. θαλάσσᾳ. μοίρᾳ. θείᾳ. οἰκείᾳ. οἵᾳ. οἵῳ.',
    );
    expect(
      greek.convert('Μενελεῳ. ἱλεῳ. Ἁιδᾳ. ὠν δε. ὠν. ᾁ. οὐς. οὑς. ἡπερ. ἠπερ. οὐδεμιᾳ. παϊς. ἐρεις. πρῳ δε. εἰδῃ.'),
      'Μενέλεῳ. ἵλεῳ. Ἅιδᾳ. ὢν δέ. ὤν. ᾇ. οὖς. οὕς. ἥπερ. ἤπερ. οὐδεμιᾷ. πάϊς. ἐρεῖς. πρῲ δέ. εἰδῇ.',
    );
    expect(greek.convert('ὠν δε πρῳ δε', options: {MarkOption.acuteForGrave}), 'ὤν δέ πρῴ δέ');
    expect(greek.convert('ἑτερᾳ μοιρᾳ οἱῳ ὠν πρῳ', amount: Amount.reduced), 'ἑτερᾳ μοιρᾳ οἱῳ ὠν πρῳ');
    expect(greek.convert('ἑτερᾳ μοιρᾳ οἱῳ ὠν πρῳ', options: {MarkOption.bareWordsOnly}), 'ἑτερᾳ μοιρᾳ οἱῳ ὠν πρῳ');
  });

  test('conflicting-breathing/subscript bigram guards and Smyth §183a paroxytone fix (6.113)', () {
    expect(
      greek.convert(
        'δε εἱς. και εἱς. Εἱς δε. αὐτῃ δε. αὑτῃ δε. και ἠδε. ἠδε και. οἱδε δε. το οὑς. οὑς δε. αὑται τε. οὐκ ἑνι. ὡς ἑνι των.',
      ),
      'δὲ εἷς. καὶ εἷς. Εἷς δέ. αὐτῇ δέ. αὑτῇ δέ. καὶ ἠδέ. ἠδὲ καί. οἵδε δέ. τὸ οὕς. οὓς δέ. αὗταί τε. οὐκ ἑνί. ὡς ἑνὶ τῶν.',
    );
    expect(
      greek.convert(
        'ἑτερᾳ τε. μεν ἐνεργειᾳ ἐστιν. κᾀτ’. κᾀτα τε. ἐρωτᾳ. και ἐρωτᾳς ὠ. ἀπαντᾳ. ἑκτος. ἐπαινῳ. αἰρει. και αἱρει το. εὑρεθῃ. ὁρῳ. ἐᾳς. ἐᾳν. ἀφελῃ. ἐϋ. υἱεϊ. Πρῳ δε.',
      ),
      'ἑτέρᾳ τε. μὲν ἐνεργείᾳ ἐστίν. κᾆτ’. κᾆτά τε. ἐρωτᾷ. καὶ ἐρωτᾷς ὦ. ἀπαντᾷ. ἕκτος. ἐπαίνῳ. αἴρει. καὶ αἱρεῖ τό. εὑρεθῇ. ὅρῳ. ἐᾷς. ἐᾷν. ἀφέλῃ. ἐΰ. υἱέϊ. Πρῲ δέ.',
    );
    expect(
      greek.convert('ἠδε και οὑς δε ὡς ἑνι των', options: {MarkOption.acuteForGrave}),
      'ἠδέ καί οὕς δέ ὡς ἑνί τῶν',
    );
    expect(greek.convert('δε εἱς αὐτῃ δε ἑτερᾳ τε ἐρωτᾳ', amount: Amount.reduced), 'δε εἱς αὐτῃ δε ἑτερᾳ τε ἐρωτᾳ');
    expect(
      greek.convert('δε εἱς αὐτῃ δε ἑτερᾳ τε ἐρωτᾳ', options: {MarkOption.bareWordsOnly}),
      'δὲ εἱς αὐτῃ δὲ ἑτερᾳ τε ἐρωτᾳ',
    );
  });

  test('Smyth §183c disyllabic enclitics, εἰσί(ν), ἦ formulas, elided γ’/τ’, and subscript codas (6.114)', () {
    expect(
      greek.convert(
        'λογῳ ἐστιν. τουτῳ ἐστιν. ἐνεργειᾳ ἐστιν. λογος τινος ἀγαθου. λογος τινι. λογος τινα. λογων τινων. λογος ποτε. λογος φησιν. λογος φασιν.',
      ),
      'λόγῳ ἐστίν. τούτῳ ἐστίν. ἐνεργείᾳ ἐστίν. λόγος τινὸς ἀγαθοῦ. λόγος τινί. λόγος τινά. λόγων τινῶν. λόγος ποτέ. λόγος φησίν. λόγος φασίν.',
    );
    expect(
      greek.convert(
        'λογος, εἰσιν ἀγαθοι. λογος. Εἰσιν ἀγαθοι. ὡς εἰσιν ἀγαθοι. ἠ δ’ ὁς. Ἠ μην. ἠ μεν. ἠ ῥα. ὁ γ’ ἀνηρ. οἱ τ’ ἀνδρες. οἱον τ’ ἐστιν. καλος γ’ ἀνηρ. τιμᾳς. χρῳς. ζῃν.',
      ),
      'λόγος, εἰσὶν ἀγαθοί. λόγος. Εἰσὶν ἀγαθοί. ὡς εἰσὶν ἀγαθοί. ἦ δ’ ὅς. Ἦ μήν. ἦ μέν. ἦ ῥα. ὅ γ’ ἀνήρ. οἵ τ’ ἄνδρες. οἷόν τ’ ἐστίν. καλός γ’ ἀνήρ. τιμᾷς. χρῷς. ζῇν.',
    );
    expect(
      greek.convert('λογος τινος ἀγαθου ὡς εἰσιν ἀγαθοι', options: {MarkOption.acuteForGrave}),
      'λόγος τινός ἀγαθοῦ ὡς εἰσίν ἀγαθοί',
    );
    expect(
      greek.convert('λογῳ ἐστιν ἠ δ’ ὁς ὁ γ’ ἀνηρ τιμᾳς', amount: Amount.reduced),
      'λογῳ ἐστιν ἠ δ’ ὁς ὁ γ’ ἀνηρ τιμᾳς',
    );
    expect(
      greek.convert('λογῳ ἐστιν ἠ δ’ ὁς ὁ γ’ ἀνηρ τιμᾳς', options: {MarkOption.bareWordsOnly}),
      'λογῳ ἐστιν ἠ δ’ ὁς ὁ γ’ ἀνηρ τιμᾳς',
    );
  });

  test(
    'Smyth §175/§183e/§185 proclitic ἐκ, elided θ’/μ’/ῥ’, enclitic chains, anastrophe, and syntactic guards (6.115)',
    () {
      expect(
        greek.convert(
          'ἐκ τε. ἐκ γε. ἐκ θ’. ἐκ τινων. ἀνθρωπος θ’ ὁς. δωκε μ’. εἰ ῥ’. ἀνθρωπος μευ. Μενελεῳ τε. εἰ τις γ’. εἰ τινι τις. η σαρξ μου εστιν.',
        ),
        'ἔκ τε. ἔκ γε. ἔκ θ’. ἐκ τινων. ἄνθρωπός θ’ ὅς. δῶκέ μ’. εἴ ῥ’. ἄνθρωπός μευ. Μενέλεῴ τε. εἴ τίς γ’. εἴ τινί τις. ἡ σάρξ μου ἐστίν.',
      );
      expect(
        greek.convert(
          'περι. περι, περι; περι... παρα. μετα. ἀπο, ὑπο. περι του. Πῃ. . πῃ δε. Ἀρ’. ἠ μαλα. ὁτι εἰσιν. οἰδ’ ὁ λεγω.',
        ),
        'πέρι. πέρι, πέρι; περί... πάρα. μέτα. ἄπο, ὕπο. περὶ τοῦ. Πῇ. . πῇ δέ. Ἆρ’. ἦ μάλα. ὅτι εἰσίν. οἶδ’ ὃ λέγω.',
      );
      expect(greek.convert('ἐκ τε περι. Πῃ ἠ μαλα', amount: Amount.reduced), 'ἐκ τε περι. Πῃ ἠ μαλα');
      expect(greek.convert('ἐκ τε πῃ δε ἠ μαλα', options: {MarkOption.bareWordsOnly}), 'ἐκ τε πῃ δὲ ἠ μάλα');
    },
  );

  test('a file that holds no rules', () {
    expect(() => Diacritizer.read(utf8.encode('nothing')), throwsFormatException);
  });
}
