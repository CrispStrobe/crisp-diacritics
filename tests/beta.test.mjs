import assert from "node:assert/strict";
import test from "node:test";

import { betaCodeToGreek, greekToBetaCode, hasBetaCode } from "../web/beta.js";

test("betaCodeToGreek converts Perseids and Diorisis polytonic forms", () => {
  assert.equal(betaCodeToGreek("xai=re w)= ko/sme"), "χαῖρε ὦ κόσμε");
  assert.equal(betaCodeToGreek("mh=nin a)/eide qea\\ *phlhi+a/dew *)axilh=os"), "μῆνιν ἄειδε θεὰ Πηληϊάδεω Ἀχιλῆος");
  assert.equal(betaCodeToGreek("w(=|*(=w|"), "ᾧᾯ");
  assert.equal(betaCodeToGreek("*ta/de me\\n *persw=n oi)xome/nwn *(ella/s"), "Τάδε μὲν Περσῶν οἰχομένων Ἑλλάς");
  assert.equal(betaCodeToGreek("*(/A *A(/ a(/"), "Ἅ Ἅ ἅ");
  assert.equal(betaCodeToGreek("v *v"), "ϝ Ϝ");
  assert.equal(betaCodeToGreek('lo/gos! "qe/os"'), 'λόγος! "θέος"');
});

test("betaCodeToGreek keeps stray asterisks, isolated marks and non-Greek untouched", () => {
  assert.equal(betaCodeToGreek("a * b"), "α * β");
  assert.equal(betaCodeToGreek("a / + b"), "α / + β");
  assert.equal(betaCodeToGreek("*( b"), "*( β");
  assert.equal(betaCodeToGreek("μῆνιν 42"), "μῆνιν 42");
  assert.equal(hasBetaCode("μῆνιν 42"), false);
  assert.equal(hasBetaCode("mh=nin"), true);
});

test("greekToBetaCode converts Unicode polytonic Greek and round-trips", () => {
  const pairs = [
    ["χαῖρε ὦ κόσμε", "xai=re w)= ko/sme"],
    ["μῆνιν ἄειδε θεὰ Πηληϊάδεω Ἀχιλῆος", "mh=nin a)/eide qea\\ *phlhi+a/dew *)axilh=os"],
    ["ᾧᾯ", "w(=|*(=w|"],
    ["Ἐν ἀρχῇ ἦν ὁ λόγος, καὶ ὁ λόγος ἦν πρὸς τὸν θεόν.", "*)en a)rxh=| h)=n o( lo/gos, kai\\ o( lo/gos h)=n pro\\s to\\n qeo/n."],
  ];
  for (const [greek, beta] of pairs) {
    assert.equal(greekToBetaCode(greek), beta);
    assert.equal(betaCodeToGreek(beta), greek);
  }
});
