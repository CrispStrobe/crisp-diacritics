/** Build compact tables from raw counts. Pooled scores weight each word equally. */
import { readFileSync } from "node:fs";
import { join } from "node:path";

const count = n => n.toLocaleString("en-US");
function rate(n, total) {
  if (!Number.isInteger(n) || !Number.isInteger(total) || n < 0 || total < n)
    throw Error("Invalid corpus counts");
  return total ? (100 * n / total).toFixed(2) + "%" : "—";
}

const names = {
  "mystical-theology": "Mystical Theology",
  "on-the-divine-names": "On the Divine Names",
  "the-celestial-hierarchy": "The Celestial Hierarchy",
  "elementatio-theologica-proclus": "Elements of Theology",
  "proclus-in-platonis-cratylum": "Commentary on the Cratylus",
};
const greekHeaders = ["Work", "Words", "Bare input", "Pitch removed", "Partial words", "Prior · subset", "Now · subset"];
const greekNote = "Exact words with all marks removed or with only pitch accents removed. The subset kept a mark and needed a pitch accent. The last two columns compare this subset in the prior font (6e77804) and 6.102. Multi-letter capitals and vowel length are excluded.";
const pointedHeaders = ["Work", "Marked words", "Exact words", "Exact letters", "After screening"];
const pointedNote = "Exact agreement with the edition on words carrying niqqud. Screening excludes words in five-word runs shared with the WLC or possible training texts. It cannot remove all overlap.";
const coverageHeaders = ["Work", "Words", "Pointed in known-only mode", "Coverage"];
const coverageNote = "These editions are largely unpointed. Coverage measures how often the font supplied points with the known-words-only option (ss03). It cannot tell us whether the vowels were correct.";
const exposure = { possible: "Possible training overlap", work_split: "Likely held out",
  not_listed: "Outside audited lists", training: "Training source" };

function greekRow(name, r) {
  return [name, count(r.words), rate(r.bare_exact, r.words), rate(r.partial_exact, r.words),
    count(r.both_words), rate(r.baseline.both_exact, r.both_words), rate(r.both_exact, r.both_words)];
}
function hebrewRow(name, r) {
  return [name, count(r.marked), rate(r.exact, r.marked), rate(r.exact_letters, r.letters),
    rate(r.screened_exact, r.screened_words)];
}
function coverageRow(name, r) {
  return [name, count(r.words), count(r.pointed_by_ss03), rate(r.pointed_by_ss03, r.words)];
}

export function readCorpora(dist = join(import.meta.dirname, "..", "dist")) {
  const load = name => JSON.parse(readFileSync(join(dist, name + ".json"), "utf8"));
  const heb = load("benchmark_hebrew_works");
  const gr = load("benchmark_greek_works");
  const tei = load("benchmark_greek_tei");
  if (gr.font_sha256 !== tei.font_sha256 || gr.baseline_sha256 !== tei.baseline_sha256) throw Error("Greek results use different fonts");

  const greek = {}, hebrew = {};
  const works = [...Object.values(gr.works), ...tei.works.map(r => ({
    ...r, title: names[r.work], exposure: "not_listed",
    author: r.author === "proclus" ? "Proclus" : "Dionysius",
  }))];
  const overview = [];
  for (const [author, label] of Object.entries({
    Plato: "Plato", Aristotle: "Aristotle", Dionysius: "Pseudo-Dionysius",
    Proclus: "Proclus", Swete: "Septuagint · Apocrypha",
  })) {
    const rows = works.filter(w => w.author === author);
    if (!rows.length) throw Error("Missing work group " + author);
    const total = { baseline: { both_exact: rows.reduce((sum, r) => sum + r.baseline.both_exact, 0) } };
    for (const k of ["words", "bare_exact", "partial_exact", "both_words", "both_exact"]) {
      total[k] = rows.reduce((sum, r) => sum + r[k], 0);
    }
    overview.push(greekRow(label, total));
    greek[author.toLowerCase()] = {
      label, headers: [...greekHeaders, "Training history"],
      note: greekNote + " Training history is reconstructed from available lists and can miss shared passages.",
      rows: rows.map(w => {
        if (!w.title || !exposure[w.exposure]) throw Error("Missing edition metadata");
        return [...greekRow(w.title, w), exposure[w.exposure]];
      }),
    };
  }
  const heOverview = [];
  for (const [id, label] of Object.entries({
    mishnah: "Mishnah", midrash: "Pointed Midrash", medieval: "Medieval Hebrew",
    early_modern: "Early modern Hebrew", midrash_unpointed: "Midrash · coverage",
    medieval_unpointed: "Medieval Hebrew · coverage",
  })) {
    const coverage = id.endsWith("_unpointed");
    const rows = Object.entries(heb.works).filter(([k]) => heb.sources[k].group === id)
      .map(([k, w]) => (coverage ? coverageRow : hebrewRow)(heb.sources[k].title, w));
    if (!rows.length) throw Error("Missing work group " + id);
    if (!coverage) heOverview.push(hebrewRow(label, heb.groups[id]));
    hebrew[id] = { label, headers: coverage ? coverageHeaders : pointedHeaders,
      note: coverage ? coverageNote : pointedNote, rows };
  }
  return {
    hebrew: { overview: { label: "Pointed texts · overview", headers: ["Collection", ...pointedHeaders.slice(1)],
      note: pointedNote, rows: heOverview }, ...hebrew },
    greek: { overview: { label: "Greek · overview", headers: ["Collection", ...greekHeaders.slice(1)],
      note: greekNote + " Some Plato and Aristotle works may overlap training. Swete was a training source. Select a collection for details.",
      rows: overview }, ...greek },
  };
}
