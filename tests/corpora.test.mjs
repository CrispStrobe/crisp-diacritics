import test from "node:test";
import assert from "node:assert/strict";
import { readCorpora } from "../scripts/corpora.mjs";

test("the Greek overview weights words equally across different work lengths", () => {
  const { greek } = readCorpora();
  assert.equal(greek.plato.rows.length, 15);
  assert.deepEqual(greek.overview.rows[0].slice(-2), ["87.06%", "93.40%"]);
  assert.equal(greek.aristotle.rows.length, 13);
  assert.equal(greek.dionysius.rows.length, 3);
  assert.equal(greek.proclus.rows.length, 3);
  assert.equal(greek.swete.rows.length, 16);
  assert.equal(greek.others.rows.length, 7);
  assert.ok(greek.swete.rows.every(r => r.at(-1) === "Training source"));
  assert.deepEqual(greek.overview.rows[2].slice(0, 3), ["Pseudo-Dionysius", "36,437", "90.37%"]);
  assert.equal(greek.readers.rows.length, 20);
  assert.ok(greek.readers.rows.every(row => Number(row.at(-1)) > 0));
});

test("known-only output for unpointed Hebrew has a separate denominator", () => {
  const { hebrew } = readCorpora();
  assert.equal(hebrew.mishnah.rows.length, 61);
  assert.deepEqual(hebrew.overview.rows[0], ["Mishnah · default", "180,705", "78.25%", "91.49%", "76.94%"]);
  assert.equal(hebrew.medieval_unpointed.headers.at(-1), "Coverage");
  assert.doesNotMatch(hebrew.medieval_unpointed.headers.join(" "), /Exact/);
  assert.equal(hebrew.overview.rows.length, 7);
  assert.equal(hebrew.kaufmann.rows.length, 18);
  assert.equal(hebrew.apocrypha.rows[0][0], "The Wisdom of Solomon");
  assert.ok(hebrew.kaufmann.rows.every(row => Number(row[4]) > 0));
});

test("each edition links to the corresponding pinned source", () => {
  for (const language of Object.values(readCorpora())) {
    for (const [key, table] of Object.entries(language)) {
      if (key === "overview") continue;
      assert.equal(table.links.length, table.rows.length);
      assert.ok(table.links.every(url => /^https:\/\//.test(url)));
      assert.ok(table.rows.every(row => row.length === table.headers.length));
    }
  }
});

test("the intact-edition audit separates development and additional witnesses", () => {
  const { greek } = readCorpora();
  assert.equal(greek.intact.rows.length, 10);
  assert.equal(greek.fresh.rows.length, 10);
  assert.equal(greek.development.rows.length, 20);
  assert.equal(new Set([...greek.intact.links, ...greek.development.links, ...greek.fresh.links]).size, 40);
  assert.ok(greek.intact.rows.every(r => r.at(-1) === "0"));
  const possible = set => set.rows.reduce((sum, row) => sum + Number(row.at(-2)), 0);
  assert.equal(possible(greek.intact), 1);
  assert.equal(possible(greek.development), 8);
});
