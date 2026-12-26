import test from "node:test";
import assert from "node:assert/strict";
import { initial, readLink, shareLink, embedCSS, features } from "../web/playground.js";

test("empty, multiline and mixed-script links round-trip all controls", () => {
  for (const text of ["", "  ", "α?שלום#👋\n + & %"]) {
    const s = { ...initial("hebrew"), mode: "minimal", flags: ["known", "name"], scene: "book", pal: "sky", sz: 25, text };
    assert.deepEqual(readLink(shareLink(s)), s);
    assert.deepEqual(features(s), ["ss01", "ss03", "ss04"]);
    assert.match(embedCSS(s), /base-palette: 5;/);
  }
});
test("parse existing links and reject malformed control values", () => {
  assert.deepEqual(readLink("#greek"), { language: "greek" });
  assert.equal(readLink("#__proto__?text=no"), null);
  const s = readLink('#greek?mode=full"]&flags=name,acute,acute&sz=-1&scene=compare&pal=constructor&text=τις?');
  assert.deepEqual(s, { ...initial("greek"), flags: ["acute"], scene: "compare", text: "τις?" });
  assert.equal(readLink("#hebrew?mode=minimal&flags=known").sz, 30);
  assert.match(embedCSS(s), /"ss06" 1/);
});

test("the Hebrew reading option round-trips independently of Greek ss06", () => {
  const state = { ...initial("hebrew"), flags: ["mishnah", "known", "name"] };
  assert.deepEqual(readLink(shareLink(state)), state);
  assert.deepEqual(features(state), ["ss06", "ss03", "ss04"]);
  assert.deepEqual(readLink("#greek?flags=mishnah&text=τις").flags, []);
});

test("Greek bare-word mode survives links and CSS export", () => {
  const state = { ...initial("greek"), flags: ["bare", "acute"] };
  assert.deepEqual(readLink(shareLink(state)), state);
  assert.deepEqual(features(state), ["ss08", "ss06"]);
  assert.match(embedCSS(state), /"ss08" 1/);
});
