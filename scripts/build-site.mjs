#!/usr/bin/env node
/** Assemble static site directory (`build/`) from `web/`, `dist/`, and `base/`. */
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";

import { readCorpora } from "./corpora.mjs";
import { readBenchmarks } from "./benchmarks.mjs";
import { buildUnicode } from "../web/export-build.mjs";

const root = resolve(import.meta.dirname, "..");
const outDir = join(root, "build");

rmSync(outDir, { recursive: true, force: true });
mkdirSync(join(outDir, "fonts"), { recursive: true });

const site = ["about.html", "theme.js", "arabic.html", "arabic.js", "rhyme.js", "vowel-worker.js", "arabic.css", "index.html", "style.css", "mark.svg", "app.js", "playground.js", "unicode.js", "beta.js"];
for (const file of site) {
  cpSync(join(root, "web", file), join(outDir, file));
}

const arabic = ["TashkeelKitab.woff2", "PoetryKitab.woff2"];
for (const [i, folder] of ["tashkeel-kitab", "poetry-kitab"].entries()) {
  cpSync(join(root, "third_party", folder, arabic[i]), join(outDir, arabic[i]));
}

// Base plain fonts for A/B comparison
cpSync(join(root, "base", "NotoSerifHebrew.ttf"), join(outDir, "fonts", "NotoSerifHebrew.ttf"));
cpSync(join(root, "base", "GentiumPlus-Regular.ttf"), join(outDir, "fonts", "GentiumPlus-Regular.ttf"));

// Compiled auto-diacritizing fonts & benchmark JSONs
const distAssets = [
  "scan.mjs", "scan.wasm", "vowel.mjs", "vowel.wasm", "arabic-q8_0.gguf", "vowel-credits.txt",
  "CrispTashkeelProse.woff2", "CrispTashkeelProse.ttf",
  "CrispArud.woff2", "CrispArud.ttf", "benchmark_defaults.json", "benchmark_arabic.json", "benchmark_prose.json",
  "NiqqudNoto.ttf",
  "NiqqudNoto.woff2",
  "PolytonicGentium.ttf",
  "PolytonicGentium.woff2",
  "benchmark_hebrew.json",
  "benchmark_greek.json",
  "benchmark_greek_works.json",
  "benchmark_greek_tei.json",
  "benchmark_hebrew_works.json",
  "benchmark_greek_readers.json",
  "benchmark_greek_intact.json",
  "benchmark_mishnah.json",
];
for (const file of distAssets) {
  cpSync(join(root, "dist", file), join(outDir, file));
}

writeFileSync(join(outDir, "reports.js"), "export const reports = " + JSON.stringify(readBenchmarks()) +
  ";\nexport const corpora = " + JSON.stringify(readCorpora()) + ";\n");
buildUnicode(root, outDir);

const required = [
  ...site, ...arabic, "arabic.cdr", "prose.cdr", "arabic_words.xz",
  "reports.js", "export.js", "export-dart.js", "export-worker.js", "export-licenses.txt",
  "hebrew.cdr", "greek.cdr",
  "fonts/NotoSerifHebrew.ttf",
  "fonts/GentiumPlus-Regular.ttf",
  ...distAssets,
];

let totalBytes = 0;
for (const rel of required) {
  const full = join(outDir, rel);
  if (!existsSync(full)) {
    throw new Error(`Missing built asset: ${rel}`);
  }
  const sz = statSync(full).size;
  if (sz === 0) {
    throw new Error(`Empty built asset: ${rel}`);
  }
  totalBytes += sz;
}

for (const page of site.filter(file => file.endsWith(".html"))) {
  const html = readFileSync(join(outDir, page), "utf8");
  if (/<style[\s>]/i.test(html) || /\sstyle=/i.test(html)) {
    throw new Error(`Inline <style> or style= attribute in ${page} violates strict CSP`);
  }
  if (/<script(?![^>]*\bsrc=)/i.test(html)) {
    throw new Error(`Inline <script> in ${page} violates strict CSP`);
  }
}

console.log(`Built ${required.length} assets into build/ (${(totalBytes / 1024 / 1024).toFixed(2)} MB total)`);
