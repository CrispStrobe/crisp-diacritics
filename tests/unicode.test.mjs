import test from "node:test";
import assert from "node:assert/strict";
import { reviewAdditions, compareMarks, inspectText, stats, stripMarks } from "../web/unicode.js";

test("the same marks count in composed and decomposed Greek or Hebrew", () => {
  for (const [language, text, bare, words, marks] of [
    ["greek", "Ἐν ἀρχῇ ἦν ὁ λόγος", "Εν αρχη ην ο λογος", 5, 8],
    ["hebrew", "בְּרֵאשִׁית בָּרָא אֱלֹהִים", "בראשית ברא אלהים", 3, 11],
    ["hebrew", "\uFB2D\uFB31", "שב", 1, 3],
    ["greek", "ι\u0344 ῡ ῐ ὴ", "ι υ ι η", 4, 5],
  ]) {
    for (const form of [text, text.normalize("NFD"), text.normalize("NFC")]) {
      assert.deepEqual(stats(form, language), { words, marks, characters: [...form].length });
      assert.equal(stripMarks(form, language), bare);
      assert.equal(stats(bare, language).marks, 0);
    }
  }
});

test("mark removal leaves other scripts, punctuation and normalization untouched", () => {
  const unchanged = "café cafe\u0301 ſ مَرْحَبًا \r\n 한 🌈\uFE0F \u037E\u0387 ι Ω \u1FCD ﬡ";
  const mixed = unchanged + " ἄλφα\u0323 👋 שָׁלוֹם׃";
  assert.equal(stripMarks(mixed, "hebrew"), unchanged + " ἄλφα\u0323 👋 שלום׃");
  assert.equal(stripMarks(mixed, "greek"), unchanged + " αλφα\u0323 👋 שָׁלוֹם׃");
  assert.equal(stats(mixed, "hebrew").marks, 3);
  assert.equal(stats(mixed, "greek").marks, 2);
  assert.equal(inspectText(unchanged, "greek").some(x => x.isMark), false);
});

test("only recognized marks on letters of their own script are removed", () => {
  const greek = "\u0301·\u0313 a\u0301 α\u0323\u0301 β\u034F\u0314 α\u05B0 !\u0300";
  assert.equal(stripMarks(greek, "greek"), "\u0301·\u0313 a\u0301 α\u0323 β\u034F α\u05B0 !\u0300");
  assert.equal(stripMarks(greek, "hebrew"), greek);
  assert.equal(stripMarks("בְּ ׀ אָ֑ב־בֵּן׃ ׆ שֽׂ", "hebrew"), "ב ׀ אב־בן׃ ׆ ש");
  assert.equal(stripMarks("ב\uFB1E", "hebrew"), "ב");
  assert.throws(() => stripMarks("ἄ", "unknown"), RangeError);
});

test("inspection reports actual scalars, including supplementary characters and composite mark names", () => {
  assert.deepEqual(inspectText("ᾧ𝄞ε\u0301", "greek"), [
    { char: "ᾧ", code: "U+1FA7", name: "Rough breathing, Circumflex, Iota subscript", isMark: true },
    { char: "𝄞", code: "U+1D11E", name: "", isMark: false },
    { char: "ε", code: "U+03B5", name: "", isMark: false },
    { char: "\u0301", code: "U+0301", name: "Acute", isMark: true },
  ]);
  assert.deepEqual(inspectText("\uFB2Dבָ", "hebrew").map(row => row.name), [
    "Dagesh or mappiq, Sin dot", "", "Qamats",
  ]);
  assert.equal(inspectText("😃".repeat(90), "greek").length, 80);
  assert.equal(inspectText("😃β", "greek", 1)[0].char, "😃");
  assert.deepEqual(inspectText("א", "hebrew", 0), []);
});

test("word count keeps abbreviations and ignores punctuation, isolated marks and emoji", () => {
  assert.deepEqual(stats("אַ֑ב־בְּ ג״ד ד׳ ! 😊", "hebrew"), { words: 4, marks: 4, characters: 19 });
  assert.equal(stats("καὶ,μόνον\nδ’ ἄνθρωπος. 12", "greek").words, 4);
  assert.deepEqual(stats("  ׀\n\u0301🕮", "greek"), { words: 0, marks: 0, characters: 6 });
  assert.deepEqual(stats("", "hebrew"), { words: 0, marks: 0, characters: 0 });
});

test("all canonically pointed letters in the supported Unicode blocks are handled", () => {
  for (const [language, start, end] of [
    ["hebrew", 0xFB1D, 0xFB4F], ["greek", 0x0370, 0x03FF], ["greek", 0x1F00, 0x1FFF],
  ]) {
    for (let cp = start; cp <= end; cp++) {
      const char = String.fromCodePoint(cp);
      const nfd = char.normalize("NFD");
      if (!/\p{L}/u.test(char) || nfd.length <= 1) continue;
      assert.equal(stripMarks(char, language), nfd[0], char);
      assert.equal(stats(char, language).marks, nfd.length - 1, char);
      assert.ok(inspectText(char, language)[0].name, char);
    }
  }
});

test("strip one kind of mark and keep unrelated marks, spelling and line breaks", () => {
  const text = "ᾧ ἄνθρωπος λόγος\nα\u0313\u0301 café\nשָׁ֣לוֹם";
  assert.equal(stripMarks(text, "greek", "pitch"), "ᾡ ἀνθρωπος λογος\nα\u0313 café\nשָׁ֣לוֹם");
  assert.equal(stripMarks("ἄ ν ἂ ὦ ᾧ", "greek", "breathings"), "ά ν ὰ ῶ ῷ");
  assert.equal(stripMarks(text, "hebrew", "cantillation"), text.replace("\u05a3", ""));
  assert.equal(stripMarks("שָׁ֣לוֹם", "hebrew", "points"), "ש֣לום");
  assert.throws(() => stripMarks("ἄ", "greek", "points"), RangeError);
});

test("a Hebrew mark check ignores cantillation, meteg, other scripts and unmarked words", () => {
  const source = "café אָ֑ב־בֵּן אָֽב א֑ב אב ἦν \uFB31";
  const prediction = "café אָב־בֶּן אָב אָב אָב ἦν בּ";
  assert.deepEqual(compareMarks(source, prediction, "hebrew"), {
    total: 4, matches: 3, differences: [{ position: 3, source: "בֵּן", prediction: "בֶּן" }],
  });
  assert.equal(compareMarks("א֑ב וֽ", "אָב וֹ", "hebrew").total, 0);
});

test("Greek checks normalize the reading but display the source, ignoring quantity", () => {
  const source = "Ἐν ἀρχῇ ῡ α\u0304\u0313\u0301 ἡ ᾧ".normalize("NFD");
  const prediction = "Ἐν ἀρχῇ ὔ ἄ ἠ ὧ";
  assert.deepEqual(compareMarks(source, prediction, "greek", 1), {
    total: 5, matches: 3, differences: [{ position: 5, source: "ἡ".normalize("NFD"), prediction: "ἠ" }],
  });
  assert.equal(compareMarks("ἦν· ὁ", "ἦν· ὁ".normalize("NFD"), "greek").matches, 2);
  assert.equal(compareMarks("λό́γος", "λόγος", "greek").matches, 0);
  assert.throws(() => compareMarks("μόνον", "μό νο ν", "greek"), /words changed/);
  assert.throws(() => compareMarks("μόνον", "μόνος", "greek"), /words changed/);
});

test("review keeps source offsets, partial readings and ambiguous forms", () => {
  const text = "📜 á  ἀρχη\nτις; λογος, τις";
  const { changes, render } = reviewAdditions(text, "á ἀρχῇ τίς; λόγος, τίς", "greek");
  assert.deepEqual(changes.map(c => [c.position, c.ambiguous]), [[3, true], [4, false], [5, true]]);
  assert.equal(render(new Set()), text);
  assert.equal(render(new Set([4, 5])), "📜 á  ἀρχη\nτις; λόγος, τίς");
  assert.throws(() => reviewAdditions("τι", "τίς", "greek"), /words changed/);
  assert.throws(() => reviewAdditions("א ב", "א", "hebrew"), /words changed/);
});

test("review never replaces an existing Hebrew mark, including cantillation", () => {
  const r = reviewAdditions("ב֑א־בא בָא", "בָא־בָּא בָּא", "hebrew");
  assert.deepEqual(r.changes.map(c => c.position), [2]);
  assert.equal(r.render(new Set([1, 2, 3])), "ב֑א־בָּא בָא");
});

test("Arabic strip, stats and inspection keep hamza, madda and other scripts intact", () => {
  const sample = "إِنَّ الْإِسْلَامَ آمِنٌ رَحْمٰنٌ · café · בָּרָא";
  assert.equal(stripMarks(sample, "arabic"), "إن الإسلام آمن رحمن · café · בָּרָא");
  assert.equal(stats(sample, "arabic").marks, 14);
  const inspected = inspectText("أَبٌ", "arabic");
  assert.deepEqual(
    inspected.map(({ char, name, isMark }) => [char, name, isMark]),
    [["أ", "", false], ["\u064E", "Fatha", true], ["ب", "", false], ["\u064C", "Dammatan", true]],
  );
  assert.equal(stripMarks("قَالُوا\u06D6", "arabic", "recitation"), "قَالُوا");
  assert.equal(stripMarks("قَالُوا\u06D6", "arabic", "vowels"), "قالوا\u06D6");
});

test("Arabic mark check normalizes shadda/vowel order and ignores recitation signs", () => {
  const source = "café إِنَّ أَبَانِ بْنِ\u06D6 كتاب";
  const prediction = "café إِنَ\u0651 أَبَانَ بْنِ كِتَابٌ";
  assert.deepEqual(compareMarks(source, prediction, "arabic"), {
    total: 3,
    matches: 2,
    differences: [{ position: 3, source: "أَبَانِ", prediction: "أَبَانَ" }],
  });
  assert.equal(compareMarks("قالوا\u06D6", "قَالُوا", "arabic").total, 0);
});


test("pitch score excludes breathing-only words and compares the accented letter", () => {
  const score = compareMarks("ὁ ἀρχῇ ἦν", "ο αρχή ῆν", "greek", 12, true);
  assert.equal(score.total, 2);
  assert.equal(score.matches, 1);
  assert.equal(score.differences[0].position, 2);
});

test("context distinguishes possible labels and ambiguous του without changing the source", () => {
  const { changes, render } = reviewAdditions("ἕνεκά του, Η Γ", "ἕνεκά τοῦ, Ἡ Γ", "greek");
  assert.equal(changes[0].ambiguous, true);
  assert.equal(changes[0].before, "ἕνεκά ");
  assert.equal(changes[0].after, ", Η");
  assert.equal(changes[1].possibleLabel, true);
  assert.equal(render(new Set([2])), "ἕνεκά τοῦ, Η Γ");
});

test("Arabic review protects typed vowels, recitation signs and Latin while applying selected bare words", () => {
  const source = "Note: عن  أَبَانَ، بن  قال\u06D6";
  const prediction = "Note: عَنْ  أَبَانَ، بْنِ  قال\u06D6";
  const { changes, render } = reviewAdditions(source, prediction, "arabic");
  assert.deepEqual(changes.map(c => [c.position, c.word, c.guess]), [
    [2, "عن", "عَنْ"],
    [4, "بن", "بْنِ"],
  ]);
  assert.equal(changes[0].before, "Note: ");
  assert.equal(changes[0].after, "  أَبَانَ");
  assert.equal(render(new Set()), source);
  assert.equal(render(new Set([2])), "Note: عَنْ  أَبَانَ، بن  قال\u06D6");
  assert.equal(render(new Set([2, 4])), prediction);
  assert.throws(() => reviewAdditions("كتاب", "كِتَابٌ", "latin"), RangeError);
});
