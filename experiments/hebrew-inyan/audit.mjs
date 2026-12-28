// Run with Node 20+. Read only pinned public CrispFolio JSON editions.
// These are source vowel counts, not font accuracy measurements.
import { createHash } from "node:crypto";
import assert from "node:assert/strict";

const root = "https://huggingface.co/datasets/cstr/crispfolio-sources/resolve/76acb123673ed714576ae4ca84b9eb70591af9f9/";
const works = [
  [
    "duties-of-the-heart",
    "authors/bahya-ibn-paquda/works/duties-of-the-heart/sefaria-vocalized/he-json.json",
    "e480f23ccf872487fccc507b694049ee8c91fb7045974752f3b871aad55028bf"
  ],
  [
    "mesillat-yesharim",
    "authors/moshe-chaim-luzzatto/works/mesillat-yesharim/sefaria-vocalized/he-json.json",
    "259ed87bef7fc0b2b5b871f765e2867c0d64ca1c254dca045a85be9f8ade79db"
  ],
  [
    "pirkei-derabbi-eliezer",
    "authors/midrash/works/pirkei-derabbi-eliezer/sefaria-vocalized/he-json.json",
    "18d7a02f99a25fb43ba73a660352099b633b9fb75d7a0c27555c71fbbb7b8dd3"
  ],
  [
    "sefer-hachinukh",
    "authors/sefer-hachinukh/works/sefer-hachinukh/sefaria-vocalized/he-json.json",
    "41a02454e53ebdc0c9c3363b2da75a7bca436069746629eda8952c1741297475"
  ],
  [
    "sha-arei-teshuvah",
    "authors/yonah-of-gerona/works/sha-arei-teshuvah/sefaria-vocalized/he-json.json",
    "81cab3b79d7d158d2306d31bfe2f10945034978cb59b3ea0db5e6de2e35839a4"
  ],
  [
    "sifrei-devarim",
    "authors/midrash/works/sifrei-devarim/sefaria-vocalized/he-json.json",
    "0a4302dc9f9c8ce328417b5c5090aec666969bb0e90b3f925026a46120db1f52"
  ],
  [
    "azharot-of-solomon-ibn-gabirol",
    "authors/solomon-ibn-gabirol/works/azharot-of-solomon-ibn-gabirol/sefaria-vocalized/he-json.json",
    "bfee795577a352d2e62f31edf858e6943fd0d65ed04ba4f49087bba5c4efe0f4"
  ],
  [
    "keter-malkhut",
    "authors/solomon-ibn-gabirol/works/keter-malkhut/sefaria-vocalized/he-json.json",
    "c73cf87e699590a807d66526e2f31ad6044167bf087d25f127ca6948b7655a01"
  ],
  [
    "sefer-hamitzvot-of-rasag",
    "authors/saadia-gaon/works/sefer-hamitzvot-of-rasag/sefaria-vocalized/he-json.json",
    "fb5eb8e1f5a668c001b90979d611e58fbd0ebcac5287dc3a7b3fc37c7e5ed2e9"
  ],
  [
    "bnei-machshava-tova",
    "authors/kalonymus-kalman-shapira/works/bnei-machshava-tova/sefaria-vocalized/he-json.json",
    "75cd54638222d9254bdbd8bc69c910fbfceb1d587e82ce0043d8b4a95a6a9be0"
  ],
  [
    "mei-hashiloach",
    "authors/mordechai-leiner/works/mei-hashiloach/sefaria-vocalized/he-json.json",
    "1d67aa508a3f88248ff02e866405f1276bbebda976102eb4e5d4c0a3748bc682"
  ],
  [
    "the-wisdom-of-solomon",
    "authors/apocrypha/works/the-wisdom-of-solomon/sefaria-vocalized/he-json.json",
    "0a51302047779bc9c72f4be8af82e442721d26d70b1f11b40df9066e86fc37ad"
  ],
  [
    "pesach-haggadah",
    "authors/jewish-liturgy/works/pesach-haggadah/sefaria-vocalized/he-json.json",
    "105b7316aa27e67c6be48231d60462a565b6b64ed3c53570885fe803e7f085a0"
  ]
];

function audit(value) {
  const counts = {};
  function visit(segment) {
    if (typeof segment !== "string") {
      if (segment) Object.values(segment).forEach(visit);
      return;
    }
    const words = segment.normalize("NFD").replace(/<[^>]*>/gu, " ").split(/\s+/u);
    const bare = w => w.replace(/[\u0591-\u05bd\u05bf\u05c1\u05c2\u05c4\u05c5\u05c7]/gu, "");
    for (let i = 1; i < words.length; i++) {
      const first = bare(words[i - 1]);
      if (first !== "ענין" && first !== "בענין") continue;
      const next = bare(words[i]).replace(/[.,:;!?׃]+$/u, "");
      if (!["זה", "המצוה", "הפרשה"].includes(next) &&
          !(first === "ענין" && ["הדבר", "הכתוב"].includes(next))) continue;
      const suffix = words[i - 1].split("י").pop().split("ן")[0];
      const label = suffix.includes("\u05b8") ? "qamats" :
        suffix.includes("\u05b7") ? "patah" : "other";
      const row = counts[first + " " + next] ??= {qamats: 0, patah: 0, other: 0};
      row[label]++;
    }
  }
  visit(value);
  return counts;
}

assert.deepEqual(audit(["עִנְיָן זֶה.", "בְּעִנְיַן הַמִּצְוָה", "ענין", "זה", "עניין זה", "לענין זה"]), {
  "ענין זה": {qamats: 1, patah: 0, other: 0},
  "בענין המצוה": {qamats: 0, patah: 1, other: 0},
});

const results = {};
for (const [id, file, hash] of works) {
  const response = await fetch(root + file);
  if (!response.ok) throw Error(id + " HTTP " + response.status);
  const bytes = Buffer.from(await response.arrayBuffer());
  assert.equal(createHash("sha256").update(bytes).digest("hex"), hash, id);
  const {text} = JSON.parse(bytes.toString("utf8"));
  assert.ok(text, id);
  results[id] = audit(text);
}
console.log(JSON.stringify(results, null, 2));
