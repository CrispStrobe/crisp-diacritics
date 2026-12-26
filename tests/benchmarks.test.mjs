import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { readBenchmarks } from "../scripts/benchmarks.mjs";

test("the published reports distinguish scripture and corpus measurements", () => {
  for (const [language, report] of Object.entries(readBenchmarks())) {
    assert.equal(report.source, `benchmark_${language}.json`);
    if (language === "greek") assert.ok([3, 4].includes(report.rows.length));
    else assert.equal(report.rows.length, 4);
    assert.equal(report.rows[0].reducedChar, "—");
    assert.equal(report.rows[0].reducedWord, "—");
    for (const row of report.rows.slice(1)) {
      assert.match(row.reducedChar, /%$/);
      assert.match(row.reducedWord, /%$/);
    }
  }
});

test("changing a report or font updates the display without rounding near-perfect results up", t => {
  const dir = mkdtempSync(join(tmpdir(), "diacritics-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const load = name => JSON.parse(readFileSync(join(import.meta.dirname, "../dist", name), "utf8"));
  const he = load("benchmark_hebrew.json");
  const gr = load("benchmark_greek.json");
  for (const font of ["NiqqudNoto", "PolytonicGentium"]) {
    writeFileSync(join(dir, font + ".woff2"), Buffer.alloc(512 * 1024));
    writeFileSync(join(dir, font + ".ttf"), Buffer.alloc(1024 * 1024));
  }
  Object.assign(he.wlc_tanakh, {
    char_acc_pct: 99.9998, word_acc_pct: 99.9987, words_per_sec: 1234.6,
    verses_total: 1235, canonical_verses_exact: 1222, all_instance_verses_exact: 1211,
  });
  Object.assign(he.modern_held_out, { segments: 400, elapsed_s: 0.6, nodag_word_acc: 85 });
  Object.assign(gr.ud_proiel_test, { sentences: 200, elapsed_s: 0.9, breathing_char_acc: 97.08 });
  gr.perseus_work_held_out = { ...gr.ud_perseus_test, measured_on: "prior release" };
  gr.clement_pg9 = { scores: { both: { partial: {
    words: 100, baseline_exact_pct: 71, exact_pct: 73, improvements: 4, regressions: 2,
  } } } };
  writeFileSync(join(dir, "benchmark_hebrew.json"), JSON.stringify(he));
  writeFileSync(join(dir, "benchmark_greek.json"), JSON.stringify(gr));

  const { hebrew, greek } = readBenchmarks(dir);
  assert.equal(hebrew.woff2, "0.50 MiB");
  assert.equal(greek.ttf, "1.00 MiB");
  assert.match(hebrew.note, /1,235.*1,211.*1,222/);
  assert.equal(hebrew.rows[0].char, "99.9998%");
  assert.equal(hebrew.rows[0].word, "99.9987%");
  assert.equal(hebrew.rows[0].rate, "1,235");
  assert.equal(hebrew.rows[1].speed, "1.50 ms/segment");
  assert.equal(hebrew.rows[1].reducedWord, "85.00%");
  assert.match(greek.note, /Clement of Alexandria.*71\.00% to 73\.00%.*4 gains, 2 losses/);
  assert.match(greek.rows[2].label, /prior build/);
  assert.equal(greek.rows[1].speed, "4.50 ms/sentence");
  assert.equal(greek.rows[1].reducedChar, "97.08%");

  // A fresh run of eval_greek_font.py does not include Clement or a carry-over label.
  delete gr.clement_pg9;
  delete gr.perseus_work_held_out.measured_on;
  writeFileSync(join(dir, "benchmark_greek.json"), JSON.stringify(gr));
  const fresh = readBenchmarks(dir).greek;
  assert.doesNotMatch(fresh.note, /Clement/);
  assert.equal(fresh.rows[2].label, "Perseus (held-out works)");
  delete gr.perseus_work_held_out;
  writeFileSync(join(dir, "benchmark_greek.json"), JSON.stringify(gr));
  const reduced = readBenchmarks(dir).greek;
  assert.equal(reduced.rows.length, 3);
  assert.match(reduced.rows[2].label, /Athenaeus/);

  delete gr.ud_proiel_test.full_char_acc;
  writeFileSync(join(dir, "benchmark_greek.json"), JSON.stringify(gr));
  assert.throws(() => readBenchmarks(dir), /Invalid benchmark value/);
});
