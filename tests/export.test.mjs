// Run after npm run build: exercise the exact compiled engine shipped to browsers.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { convertLatinArabic, exportUnicode } from "../build/export.js";

globalThis.self = globalThis;
await import("../build/export-dart.js");
const read = file => readFileSync(new URL("../" + file, import.meta.url));
const shaped = JSON.parse(read("dart/test/fixtures/shaped.json"));
const load = language => self.createDiacritizer(new Uint8Array(read("build/" + language + ".cdr")));
const hebrew = load("hebrew"), greek = load("greek");

for (const [language, convert] of Object.entries({ hebrew, greek, arabic: load("arabic") })) {
  test(language + " export agrees with the HarfBuzz fixtures", () => {
    assert.ok(shaped[language].length);
    for (const [text, expected] of shaped[language]) {
      assert.equal(convert(text, []).normalize(), expected.normalize(), text);
    }
  });
}

test("font feature tags select matching Dart options", () => {
  assert.equal(hebrew("בראשית שוב", ["ss01"]), "בְרֵאשִׁית שׁוּב");
  assert.equal(hebrew("תצוה", ["ss01"]), "תְצַוֶה");
  assert.match(hebrew("סעראדאריו יהוה מלך", ["ss03", "ss04"]), /^סעראדאריו יהוה מ/u);
  assert.equal(hebrew("רבי אינו הלל", ["ss06"]).normalize(), "רְבִּי אֵינוּ הֶלֵּל".normalize());
  assert.equal(hebrew("רַבי", ["ss06"]).normalize(), "רַבִּי".normalize());
  assert.equal(greek("το εν τω κοσμω", []), "τὸ ἐν τῷ κόσμῳ");
  assert.equal(greek("Ὠ ανδρες", []), "Ὦ ἄνδρες");
  assert.equal(hebrew("שמע ישראל", ["ss05"]), "שׁמע ישׂראל");
  assert.equal(greek("εν αρχη ην ο λογος", ["ss02"]), "ἐν ἀρχῃ ἠν ὁ λογος");
  assert.equal(greek("αυτον και θεον ειδεν", ["ss06"]), "αὐτόν καί θεόν εἶδεν");
});

test("export keeps manual marks and unrelated text, including line endings", () => {
  const latin = "cafe\u0301 🌍\r\n";
  assert.equal(hebrew(latin + "λόγος, בַראשית", []), latin + "λόγος, בַרֵאשִׁית");
  assert.equal(greek(latin + "שָׁלוֹם, καλος\nανθρωπος", []), latin + "שָׁלוֹם, καλός\nἄνθρωπος");
  assert.equal(greek("ανθρώπου", []), "ἀνθρώπου");
  for (const form of ["NFC", "NFD"]) {
    assert.equal(greek("ἐν ἀρχῃ".normalize(form), []).normalize(), "ἐν ἀρχῇ");
    assert.equal(greek("λόγος τινος, λόγος τιμη", ["ss08"]), "λόγος τινος, λόγος τιμῇ");
    assert.equal(greek("ἁνθρωπος".normalize(form), []).normalize(), "ἅνθρωπος");
  }
});

test("raw selections, empty input and validation never need a worker or network", async () => {
  assert.equal(await exportUnicode("hebrew", "בַראשית", ["ss02", "ss03"]), "בַראשית");
  assert.equal(await exportUnicode("greek", "ἀρχη", ["ss03"]), "ἀρχη");
  assert.equal(await exportUnicode("greek", ""), "");
  assert.equal(await convertLatinArabic(""), "");
  await assert.rejects(exportUnicode("hebrew", "א".repeat(50_001)), RangeError);
  await assert.rejects(convertLatinArabic("a".repeat(50_001)), RangeError);
  await assert.rejects(exportUnicode("unknown", "λόγος"), TypeError);
});

test("ss08 keeps editorial readings and still completes adjacent bare words", () => {
  assert.equal(greek("ἁ ἀγαθος, ανθρωπος", ["ss08"]), "ἁ ἀγαθος, ἄνθρωπος");
  assert.equal(greek("ἀγαθος, καλος ανθρωπος", ["ss08", "ss06"]), "ἀγαθος, καλός ἄνθρωπος");
});

test("Arabic plain mode leaves the input alone", async () => {
  assert.equal(await exportUnicode("arabic", "كتاب", ["ss02"]), "كتاب");
});

test("compiled LatinToArabic converts Arabizi phrases locally", () => {
  const latin = self.createLatinToArabic(new Uint8Array(read("build/arabic_words.xz")));
  assert.equal(latin("mar7aba keef 7alak"), "مرحبا كيف حالك");
  assert.equal(latin("inshallah"), "إن شاء الله");
});
