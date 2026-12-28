import assert from "node:assert/strict";
import test from "node:test";
import {
  extractSpan,
  listPositions,
  loadQueue,
  queueSummary,
  sha256,
  validateAdjudications,
} from "./adjudicate_review.mjs";

test("loads all 78 pinned AR-HQ-20h5 review anchors with stable IDs", () => {
  const queue = loadQueue();
  const summary = queueSummary(queue);
  assert.equal(summary.totalAnchors, 78);
  assert.equal(summary.bySource["al-baghawi"].anchors, 49);
  assert.equal(summary.bySource["al-tabari"].anchors, 29);
  assert.equal(new Set(queue.anchors.map(a => a.id)).size, 78);
  assert.ok(summary.unknownInternal > 0 && summary.unknownFinal > 0);
});

test("extractSpan verifies row and span SHA-256 hashes using Unicode codepoint offsets", () => {
  const row = "📜 «مثال» كِتَابٌ جديد";
  const start = 9;
  const end = 16;
  const expected = [...row].slice(start, end).join("");
  const anchor = {
    id: "test:outside-brackets:1:9-16",
    row: 1,
    start,
    end,
    row_sha256: sha256(row),
    text_sha256: sha256(expected),
  };
  assert.equal(extractSpan(row, anchor), expected);
  assert.throws(() => extractSpan(row + " ", anchor), /Row SHA-256 mismatch/);
  assert.throws(() => extractSpan(row, { ...anchor, text_sha256: "0".repeat(64) }), /Span SHA-256 mismatch/);
});

test("listPositions leaves unmarked letters unknown and preserves observed vowels", () => {
  const positions = listPositions("كِتَاب جديد");
  assert.equal(positions.length, 8);
  assert.equal(positions[0].observedMarks, "\u0650");
  assert.equal(positions[0].status, "observed");
  assert.equal(positions[2].letter, "ا");
  assert.equal(positions[2].status, "unknown");
  assert.equal(positions[3].isFinal, true);
  assert.equal(positions[3].status, "unknown");
});

test("validateAdjudications enforces hash pins, reviewer identity, and decision schema", () => {
  const queue = loadQueue();
  const first = queue.anchors[0];
  const totals = validateAdjudications(queue, {
    schema: 1,
    records: [
      {
        anchor_id: first.id,
        text_sha256: first.text_sha256,
        reviewer: "annotator-1",
        positions: [
          { index: 2, decision: "confirmed_absent" },
          { index: 4, decision: "confirmed_mark", mark: "\u064E" },
          { index: 7, decision: "ambiguous" },
        ],
      },
    ],
  });
  assert.equal(totals.reviewedAnchors, 1);
  assert.equal(totals.confirmed_absent, 1);
  assert.equal(totals.confirmed_mark, 1);
  assert.equal(totals.ambiguous, 1);

  assert.throws(() => validateAdjudications(queue, {
    schema: 1,
    records: [{ anchor_id: first.id, text_sha256: "bad", reviewer: "a", positions: [{ index: 0, decision: "ambiguous" }] }],
  }), /text_sha256 mismatch/);

  assert.throws(() => validateAdjudications(queue, {
    schema: 1,
    records: [{ anchor_id: first.id, text_sha256: first.text_sha256, reviewer: "a", positions: [{ index: 0, decision: "confirmed_mark" }] }],
  }), /requires non-empty mark/);
});
