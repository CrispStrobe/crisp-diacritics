#!/usr/bin/env node
/** Assemble static site directory (`build/`) from `web/`, `dist/`, and `base/`. */
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, statSync } from "node:fs";
import { join, resolve } from "node:path";

const root = resolve(import.meta.dirname, "..");
const outDir = join(root, "build");

rmSync(outDir, { recursive: true, force: true });
mkdirSync(join(outDir, "fonts"), { recursive: true });

for (const file of ["index.html", "style.css", "app.js"]) {
  cpSync(join(root, "web", file), join(outDir, file));
}

// Base plain fonts for A/B comparison
cpSync(join(root, "base", "NotoSerifHebrew.ttf"), join(outDir, "fonts", "NotoSerifHebrew.ttf"));
cpSync(join(root, "base", "GentiumPlus-Regular.ttf"), join(outDir, "fonts", "GentiumPlus-Regular.ttf"));

// Compiled auto-diacritizing fonts & benchmark JSONs
const distAssets = [
  "NiqqudNoto.ttf",
  "NiqqudNoto.woff2",
  "PolytonicGentium.ttf",
  "PolytonicGentium.woff2",
  "benchmark_hebrew.json",
  "benchmark_greek.json",
];
for (const file of distAssets) {
  cpSync(join(root, "dist", file), join(outDir, file));
}

const required = [
  "index.html",
  "style.css",
  "app.js",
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

const html = readFileSync(join(outDir, "index.html"), "utf8");
if (/<style[\s>]/i.test(html) || /\sstyle=/i.test(html)) {
  throw new Error("Inline <style> or style= attribute violates strict CSP");
}
if (/<script(?![^>]*\bsrc=)/i.test(html)) {
  throw new Error("Inline <script> violates strict CSP");
}

console.log(`Built ${required.length} assets into build/ (${(totalBytes / 1024 / 1024).toFixed(2)} MB total)`);
