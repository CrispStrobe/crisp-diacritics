/** Format recorded HarfBuzz results and font download sizes for the static site. */
import { readFileSync, statSync } from "node:fs";
import { join } from "node:path";

function number(value) {
  if (!Number.isFinite(value) || value < 0) throw new Error(`Invalid benchmark value: ${value}`);
  return value;
}

const count = value => number(value).toLocaleString("en-US", { maximumFractionDigits: 0 });
const percent = value => number(value).toLocaleString("en-US", {
  minimumFractionDigits: 2, maximumFractionDigits: 4,
}) + "%";

// The verse evaluations record full accuracy only. Do not infer the reduced
// scores from the full ones, even for an edition with perfect reproduction.
function verses(label, data) {
  return {
    label,
    words: count(data.words_total),
    char: percent(data.char_acc_pct),
    word: percent(data.word_acc_pct),
    reducedChar: "—",
    reducedWord: "—",
    speed: `${number(data.ms_per_verse).toFixed(2)} ms/verse`,
    rate: count(data.words_per_sec),
  };
}

function corpus(label, data, reduced) {
  const hebrew = reduced === "nodag";
  const ms = number(data.elapsed_s) * 1000 / number(hebrew ? data.segments : data.sentences);
  return {
    label,
    words: count(data.words),
    char: percent(data.full_char_acc),
    word: percent(data.full_word_acc),
    reducedChar: percent(data[`${reduced}_char_acc`]),
    reducedWord: percent(data[`${reduced}_word_acc`]),
    speed: `${number(ms).toFixed(2)} ms/${hebrew ? "segment" : "sentence"}`,
    rate: count(data.words_per_sec),
  };
}

export function readBenchmarks(dist = join(import.meta.dirname, "..", "dist")) {
  const load = source => JSON.parse(readFileSync(join(dist, source), "utf8"));
  const size = file => `${(statSync(join(dist, file)).size / 1024 ** 2).toFixed(2)} MiB`;
  const he = "benchmark_hebrew.json";
  const gr = "benchmark_greek.json";
  const { wlc_tanakh: wlc, modern_held_out, classical_held_out, dicta_test } = load(he);
  const { sblgnt, clement_pg9, ud_proiel_test, perseus_work_held_out, ud_perseus_test } = load(gr);
  // The standard Greek evaluator writes only the corpora present at run
  // time. Clement is measured separately and the work split needs Perseus.
  const partial = clement_pg9?.scores.both.partial;
  const clementNote = partial
    ? ` For ${count(partial.words)} partially marked words in Clement of Alexandria (PG 9), restoring pitch accents ` +
      `raised exact matches from ${percent(partial.baseline_exact_pct)} to ${percent(partial.exact_pct)} ` +
      `(${count(partial.improvements)} gains, ${count(partial.regressions)} losses).`
    : "";
  const workSplitLabel = perseus_work_held_out?.measured_on
    ? "Perseus (held-out works, prior build)"
    : "Perseus (held-out works)";
  return {
    hebrew: {
      woff2: size("NiqqudNoto.woff2"),
      ttf: size("NiqqudNoto.ttf"),
      source: he,
      reducedLabel: "No dagesh",
      note: `Training included the WLC Tanakh. Of ${count(wlc.verses_total)} verses, ` +
        `${count(wlc.all_instance_verses_exact)} match the edition exactly and ` +
        `${count(wlc.canonical_verses_exact)} match when identical consonants share a canonical reading. ` +
        "Tuning on the held-out sets may inflate their scores. The no-dagesh comparison keeps dots on vav.",
      rows: [
        verses("WLC Tanakh", wlc),
        corpus("Modern Hebrew", modern_held_out, "nodag"),
        corpus("Classical and rabbinic Hebrew", classical_held_out, "nodag"),
        corpus("Dicta test corpus", dicta_test, "nodag"),
      ],
    },
    greek: {
      woff2: size("PolytonicGentium.woff2"),
      ttf: size("PolytonicGentium.ttf"),
      source: gr,
      reducedLabel: "No pitch accents",
      note: `Training included the SBLGNT. ${count(sblgnt.verses_exact)} of ${count(sblgnt.verses_total)} verses ` +
        "match the edition exactly. The other rows measure held-out texts. The reduced comparison ignores " +
        "acute, grave and circumflex accents." + clementNote,
      rows: [
        verses("SBLGNT", sblgnt),
        corpus("UD PROIEL (Herodotus)", ud_proiel_test, "breathing"),
        ...(perseus_work_held_out ? [corpus(workSplitLabel, perseus_work_held_out, "breathing")] : []),
        corpus("UD Perseus (Athenaeus)", ud_perseus_test, "breathing"),
      ],
    },
  };
}
