import test from "node:test";
import assert from "node:assert/strict";
import { readCorpora } from "../scripts/corpora.mjs";

test("the Greek overview weights words equally across different work lengths", () => {
  const { greek } = readCorpora();
  assert.equal(greek.plato.rows.length, 8);
  assert.deepEqual(greek.overview.rows[0].slice(-2), ["29.82%", "87.52%"]);
  assert.equal(greek.aristotle.rows.length, 7);
  assert.equal(greek.dionysius.rows.length, 3);
  assert.equal(greek.proclus.rows.length, 3);
  assert.equal(greek.swete.rows.length, 16);
  assert.ok(greek.swete.rows.every(r => r.at(-1) === "Training source"));
  assert.deepEqual(greek.overview.rows[2].slice(0, 3), ["Pseudo-Dionysius", "36,437", "90.36%"]);
});

test("known-only output for unpointed Hebrew has a separate denominator", () => {
  const { hebrew } = readCorpora();
  assert.equal(hebrew.mishnah.rows.length, 61);
  assert.deepEqual(hebrew.overview.rows[0], ["Mishnah", "180,705", "77.92%", "91.34%", "76.56%"]);
  assert.equal(hebrew.medieval_unpointed.headers.at(-1), "Coverage");
  assert.doesNotMatch(hebrew.medieval_unpointed.headers.join(" "), /Exact/);
  assert.equal(hebrew.overview.rows.length, 4);
});
