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
const greekHeaders = ["Work", "Words", "Bare input", "Pitch removed", "Partial words", "6.102 · subset", "6.105 · subset"];
const greekNote = "Exact words with all marks removed or with only pitch accents removed. The subset kept a mark and needed a pitch accent. The last two columns compare this subset in 6.102 and 6.105. Multi-letter capitals and vowel length are excluded.";
const pointedHeaders = ["Work", "Marked words", "Exact words", "Exact letters", "After screening"];
const pointedNote = "Exact agreement with the edition on words carrying niqqud. Screening excludes words in five-word runs shared with the WLC or possible training texts. It cannot remove all overlap.";
const coverageHeaders = ["Work", "Words", "Pointed in known-only mode", "Coverage"];
const coverageNote = "These editions are largely unpointed. Coverage measures how often the font supplied points with the known-words-only option (ss03). It cannot tell us whether the vowels were correct.";
const exposure = { unknown: "Overlap unknown", possible: "Possible training overlap", work_split: "Likely held out",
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

const hub = "https://huggingface.co/datasets/cstr/crispfolio-sources/";
function edition(url) {
  if (!["huggingface.co", "raw.githubusercontent.com", "storage.googleapis.com"].includes(new URL(url).hostname)
      || !url.startsWith("https://")) throw Error("Unexpected edition URL");
  return url.replace(hub + "resolve/", hub + "blob/");
}
function gain(before, after, total) {
  const change = 100 * (after - before) / total;
  return (change > 0 ? "+" : "") + change.toFixed(2);
}
function greekTotals(rows) {
  const total = { baseline: { both_exact: rows.reduce((sum, r) => sum + r.baseline.both_exact, 0) } };
  for (const k of ["words", "bare_exact", "partial_exact", "both_words", "both_exact"]) {
    total[k] = rows.reduce((sum, r) => sum + r[k], 0);
  }
  return total;
}

export function readCorpora(dist = join(import.meta.dirname, "..", "dist")) {
  const load = name => JSON.parse(readFileSync(join(dist, name + ".json"), "utf8"));
  const heb = load("benchmark_hebrew_works");
  const gr = load("benchmark_greek_works");
  const tei = load("benchmark_greek_tei");
  const extra = load("benchmark_greek_readers");
  const optional = load("benchmark_mishnah");
  if ([tei, extra].some(data => data.font_sha256 !== gr.font_sha256 || data.baseline_sha256 !== gr.baseline_sha256))
    throw Error("Greek results use different fonts");
  if (optional.font_sha256 !== heb.font_sha256 || optional.features.join() !== "ss06")
    throw Error("Inconsistent Mishnah measurements");

  const greek = {}, hebrew = {};
  const batch = Object.entries(extra.works).map(([id, row]) => {
    const source = extra.sources[id];
    return { ...row, ...source, url: hub + "blob/" + extra.revision + "/" + source.file, exposure: "unknown" };
  });
  const works = [...Object.values(gr.works), ...tei.works.map(r => ({
    ...r, title: names[r.work], exposure: "not_listed", url: hub + "blob/" + tei.revision + "/" + r.path,
    author: r.author === "proclus" ? "Proclus" : "Dionysius",
  })), ...batch];
  const overview = [];
  const authors = {
    Plato: "Plato", Aristotle: "Aristotle", Dionysius: "Pseudo-Dionysius", Proclus: "Proclus",
    Swete: "Septuagint · Apocrypha", others: "Other Greek prose",
  };
  for (const [author, label] of Object.entries(authors)) {
    const other = author === "others";
    const rows = works.filter(w => other ? !Object.hasOwn(authors, w.author) : w.author === author);
    if (!rows.length) throw Error("Missing work group " + author);
    overview.push(greekRow(label, greekTotals(rows)));
    greek[author.toLowerCase()] = {
      label, headers: [...greekHeaders, "Training history"],
      note: greekNote + " Training history is reconstructed from available lists and can miss shared passages.",
      links: rows.map(w => edition(w.url)),
      rows: rows.map(w => {
        if (!w.title || !exposure[w.exposure]) throw Error("Missing edition metadata");
        return [...greekRow((other ? w.author + " · " : "") + w.title, w), exposure[w.exposure]];
      }),
    };
  }
  const sample = greekTotals(batch);
  greek.readers = {
    summary: count(sample.both_words) + " partially marked words · " + rate(sample.baseline.both_exact, sample.both_words)
      + " → " + rate(sample.both_exact, sample.both_words) + " exact",
    label: "20 additional Greek works", headers: [...greekHeaders, "Gain in points"],
    note: greekNote + " These 20 works were set aside for this comparison. Earlier training may overlap. The gain is in percentage points on the partial subset.",
    links: batch.map(w => edition(w.url)),
    rows: batch.map(w => [...greekRow(w.author + " · " + w.title, w),
      gain(w.baseline.both_exact, w.both_exact, w.both_words)]),
  };

  const intact = load("benchmark_greek_intact");
  if (intact.font_sha256 !== gr.font_sha256 || intact.revision !== extra.revision || intact.features.join() !== "ss08")
    throw Error("Inconsistent Greek preservation audit");
  for (const [key, label, rows, sources] of [
    ["fresh", "Intact texts · 10 new works", intact.fresh, intact.fresh_sources],
    ["intact", "Intact texts · earlier comparison", intact.evaluation, intact.evaluation_sources],
    ["development", "Intact texts · development", intact.works, extra.sources],
  ]) {
    const ids = Object.keys(rows);
    const total = field => count(ids.reduce((s, id) => s + rows[id][field], 0));
    greek[key] = {
      label, headers: ["Work", "Words", "Already marked", "Changes · default", "6.104 · bare only", "6.105 · bare only", "Of which possible enclitics", "Marked words changed · bare only"],
      summary: total("words") + " words · " + total("previous_changes") + " → " + total("guarded_changes") + " changes in bare-only mode",
      note: "Input retains the edition’s marks. Counts show words changed by the font. Enclitic forms are ambiguous, so an added accent may be unwarranted. Lower means closer to the edition. Earlier training may overlap. The first 30 works informed the new rules. The last ten were reserved for comparison.",
      links: ids.map(id => edition(hub + "blob/" + intact.revision + "/" + sources[id].file)),
      rows: ids.map(id => {
        const r = rows[id];
        return [sources[id].author + " · " + sources[id].title,
          ...[r.words, r.marked, r.default_changes, r.previous_changes, r.guarded_changes, r.bare_enclitic_changes, r.marked_changes].map(count)];
      }),
    };
  }

  const heOverview = [];
  const pairs = Object.entries(optional.works);
  const exact = pairs.reduce((sum, [key]) => sum + heb.works[key].exact, 0);
  const k = optional.groups.mishnah;
  hebrew.kaufmann = {
    summary: count(k.marked) + " marked words · " + rate(exact, k.marked) + " → " + rate(k.exact, k.marked) + " exact",
    label: "Mishnah · compare readings",
    headers: ["Tractate", "Marked words", "Default", "Mishnah option", "Gain in points", "Screened · default", "Screened · option"],
    note: "The Mishnah option (ss06) uses rules derived from 43 tractates. These 18 were kept apart. Gains are percentage points of exact word agreement with Dan Be’eri’s Kaufmann edition. Screening removes five-word runs shared with earlier training candidates.",
    links: pairs.map(([key]) => edition(heb.sources[key].url)),
    rows: pairs.map(([key, opt]) => {
      const base = heb.works[key];
      if (base.marked !== opt.marked || base.screened_words !== opt.screened_words ||
          heb.sources[key].sha256 !== optional.sources[key].sha256) throw Error("Mismatched edition " + key);
      return [heb.sources[key].title.replace(/^Mishnah /, ""), count(base.marked),
        rate(base.exact, base.marked), rate(opt.exact, opt.marked), gain(base.exact, opt.exact, opt.marked),
        rate(base.screened_exact, base.screened_words), rate(opt.screened_exact, opt.screened_words)];
    }),
  };
  for (const [id, label] of Object.entries({
    mishnah: "Mishnah · default", midrash: "Pointed Midrash", medieval: "Medieval Hebrew",
    early_modern: "Early modern Hebrew", hasidic: "Hasidic writings", apocrypha: "Hebrew Apocrypha",
    liturgy: "Liturgy", midrash_unpointed: "Midrash · coverage", medieval_unpointed: "Medieval Hebrew · coverage",
  })) {
    const coverage = id.endsWith("_unpointed");
    const items = Object.entries(heb.works).filter(([k]) => heb.sources[k].group === id);
    const rows = items.map(([k, w]) => (coverage ? coverageRow : hebrewRow)(heb.sources[k].title, w));
    if (!rows.length) throw Error("Missing work group " + id);
    if (!coverage) heOverview.push(hebrewRow(label, heb.groups[id]));
    hebrew[id] = { label, headers: coverage ? coverageHeaders : pointedHeaders,
      note: coverage ? coverageNote : pointedNote, rows, links: items.map(([k]) => edition(heb.sources[k].url)) };
  }
  return {
    hebrew: { overview: { label: "Pointed texts · overview", headers: ["Collection", ...pointedHeaders.slice(1)],
      note: "Default readings. " + pointedNote + " Select Mishnah · compare readings to test the optional setting.",
      rows: heOverview, links: Object.keys(hebrew).filter(key => key !== "kaufmann" && !key.endsWith("_unpointed"))
        .map(key => "#hebrew?works=" + key) }, ...hebrew },
    greek: { overview: { label: "Greek · overview", headers: ["Collection", ...greekHeaders.slice(1)],
      note: greekNote + " Some works may overlap training. Swete was a training source. Select a collection for details.",
      rows: overview, links: Object.keys(authors).map(key => "#greek?works=" + key.toLowerCase()) }, ...greek },
  };
}
