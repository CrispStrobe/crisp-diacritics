import test from "node:test";
import assert from "node:assert/strict";
import { rhyme } from "../web/rhyme.js";
test("rhyme needs at least three readings and a dominant ending", () => {
  assert.equal(rhyme(["لم", "لم"]), null);
  assert.equal(rhyme(["لم", "لي", "قم"]), null);
  assert.equal(rhyme(["يا", "يا", "يا"]), null);
  assert.deepEqual(rhyme(["لام", "لمي", "موا", "طما", "عمر"]), { letter: "م", count: 4, total: 5 });
  assert.deepEqual(rhyme(["أ", "ئ", "ء"]), { letter: "ء", count: 3, total: 3 });
});
