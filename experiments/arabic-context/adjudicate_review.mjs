#!/usr/bin/env node
/**
 * Fail-closed offline adjudication workbench for AR-HQ-20h5 review anchors.
 *
 * Reads experiments/arabic-context/sequence-review.json (78 pinned commentary
 * anchors), verifies source/span SHA-256 digests when raw text is supplied,
 * lists observed vs unknown vowel positions without inventing labels, and
 * validates human adjudication records before any downstream training use.
 */
import { createHash } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const DEFAULT_QUEUE = fileURLToPath(new URL("sequence-review.json", import.meta.url));
const ARABIC_LETTER = /^[ابتثجحخدذرزسشصضطظعغفقكلمنهوىيءآأؤإئة]$/u;
const VOWEL_MARKS = /[\u064B-\u0652\u0656\u0657\u0670]/gu;

export const ALLOWED_DECISIONS = new Set([
  "confirmed_absent",
  "confirmed_mark",
  "quoted_skip",
  "ambiguous",
]);

export function sha256(text) {
  return createHash("sha256").update(text, "utf8").digest("hex");
}

export function anchorId(sourceId, bucket, anchor) {
  const base = `${sourceId}:${bucket}:${anchor.row}`;
  return anchor.start !== undefined ? `${base}:${anchor.start}-${anchor.end}` : base;
}

export function loadQueue(queuePath = DEFAULT_QUEUE) {
  const data = JSON.parse(readFileSync(queuePath, "utf8"));
  if (data.schema !== 1 || !data.sources) throw new Error("Unexpected review queue schema");
  const anchors = [];
  for (const [sourceId, source] of Object.entries(data.sources)) {
    for (const [bucket, items] of Object.entries(source.review || {})) {
      for (const anchor of items) {
        anchors.push({
          id: anchorId(sourceId, bucket, anchor),
          source: sourceId,
          bucket,
          pin: source.pin,
          file: source.file,
          source_sha256: source.sha256,
          ...anchor,
        });
      }
    }
  }
  return { schema: data.schema, purpose: data.purpose, anchors };
}

export function extractSpan(rowText, anchor) {
  if (anchor.row_sha256 && sha256(rowText) !== anchor.row_sha256) {
    throw new Error(`Row SHA-256 mismatch for ${anchor.id || anchor.row}`);
  }
  const span = anchor.start !== undefined
    ? [...rowText].slice(anchor.start, anchor.end).join("")
    : rowText;
  if (anchor.text_sha256 && sha256(span) !== anchor.text_sha256) {
    throw new Error(`Span SHA-256 mismatch for ${anchor.id || anchor.row}`);
  }
  return span;
}

/**
 * Enumerate every Arabic letter position in a span, labeling only explicitly
 * supplied marks as "observed" and leaving blank positions "unknown".
 */
export function listPositions(spanText) {
  const positions = [];
  const words = spanText.match(/[\p{Script=Arabic}\p{M}]+/gu) || [];
  for (const [wordIndex, word] of words.entries()) {
    const letters = [];
    for (const scalar of word) {
      if (ARABIC_LETTER.test(scalar)) {
        letters.push({ letter: scalar, marks: "" });
      } else if (letters.length && VOWEL_MARKS.test(scalar)) {
        letters.at(-1).marks += scalar;
      }
      VOWEL_MARKS.lastIndex = 0;
    }
    for (const [letterIndex, entry] of letters.entries()) {
      positions.push({
        index: positions.length,
        wordIndex,
        letterIndex,
        isFinal: letterIndex === letters.length - 1,
        letter: entry.letter,
        observedMarks: entry.marks,
        status: entry.marks ? "observed" : "unknown",
      });
    }
  }
  return positions;
}

export function validateAdjudications(queue, payload) {
  if (!payload || payload.schema !== 1 || !Array.isArray(payload.records)) {
    throw new Error("Adjudication file must have schema: 1 and a records array");
  }
  const byId = new Map(queue.anchors.map(a => [a.id, a]));
  const seenAnchors = new Set();
  const totals = {
    totalAnchors: queue.anchors.length,
    reviewedAnchors: 0,
    confirmed_absent: 0,
    confirmed_mark: 0,
    quoted_skip: 0,
    ambiguous: 0,
  };
  for (const record of payload.records) {
    const anchor = byId.get(record.anchor_id);
    if (!anchor) throw new Error(`Unknown anchor_id: ${record.anchor_id}`);
    if (seenAnchors.has(record.anchor_id)) throw new Error(`Duplicate anchor_id: ${record.anchor_id}`);
    seenAnchors.add(record.anchor_id);
    if (record.text_sha256 !== anchor.text_sha256) {
      throw new Error(`text_sha256 mismatch for ${record.anchor_id}`);
    }
    if (!record.reviewer || typeof record.reviewer !== "string") {
      throw new Error(`Missing reviewer identifier for ${record.anchor_id}`);
    }
    if (!Array.isArray(record.positions) || !record.positions.length) {
      throw new Error(`Empty positions array for ${record.anchor_id}`);
    }
    const seenPositions = new Set();
    for (const entry of record.positions) {
      if (!Number.isInteger(entry.index) || entry.index < 0) {
        throw new Error(`Invalid position index in ${record.anchor_id}`);
      }
      if (seenPositions.has(entry.index)) {
        throw new Error(`Duplicate position ${entry.index} in ${record.anchor_id}`);
      }
      seenPositions.add(entry.index);
      if (!ALLOWED_DECISIONS.has(entry.decision)) {
        throw new Error(`Invalid decision "${entry.decision}" in ${record.anchor_id}`);
      }
      if (entry.decision === "confirmed_mark" && (!entry.mark || typeof entry.mark !== "string")) {
        throw new Error(`confirmed_mark requires non-empty mark in ${record.anchor_id}:${entry.index}`);
      }
      totals[entry.decision]++;
    }
    totals.reviewedAnchors++;
  }
  return totals;
}

export function queueSummary(queue) {
  const bySource = {};
  let unknownInternal = 0;
  let unknownFinal = 0;
  for (const anchor of queue.anchors) {
    bySource[anchor.source] ??= { anchors: 0, unknownInternal: 0, unknownFinal: 0 };
    bySource[anchor.source].anchors++;
    bySource[anchor.source].unknownInternal += anchor.unknown_internal_positions;
    bySource[anchor.source].unknownFinal += anchor.unknown_final_positions;
    unknownInternal += anchor.unknown_internal_positions;
    unknownFinal += anchor.unknown_final_positions;
  }
  return {
    totalAnchors: queue.anchors.length,
    unknownInternal,
    unknownFinal,
    bySource,
  };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const [cmd = "summary", first, second] = process.argv.slice(2);
  if (cmd === "summary") {
    const queue = loadQueue(first || DEFAULT_QUEUE);
    console.log(JSON.stringify(queueSummary(queue), null, 2));
  } else if (cmd === "init-template") {
    if (!first) throw new Error("Usage: adjudicate_review.mjs init-template <out.json> [queue.json]");
    if (existsSync(first)) throw new Error(`Refusing to overwrite existing file: ${first}`);
    const queue = loadQueue(second || DEFAULT_QUEUE);
    const template = {
      schema: 1,
      note: "Populate human-reviewed position decisions; never commit raw third-party text or synthetic labels.",
      allowed_decisions: [...ALLOWED_DECISIONS],
      records: [],
      pending_anchors: queue.anchors.map(({ id, text_sha256, ref, bucket, unknown_internal_positions, unknown_final_positions }) => ({
        anchor_id: id,
        text_sha256,
        ref,
        bucket,
        unknown_internal_positions,
        unknown_final_positions,
      })),
    };
    writeFileSync(first, JSON.stringify(template, null, 2) + "\n", "utf8");
    console.log(`Wrote adjudication template for ${queue.anchors.length} anchors to ${first}`);
  } else if (cmd === "validate") {
    if (!first) throw new Error("Usage: adjudicate_review.mjs validate <adjudications.json> [queue.json]");
    const queue = loadQueue(second || DEFAULT_QUEUE);
    const payload = JSON.parse(readFileSync(first, "utf8"));
    console.log(JSON.stringify(validateAdjudications(queue, payload), null, 2));
  } else {
    throw new Error(`Unknown command: ${cmd}. Use summary, init-template, or validate.`);
  }
}
