// Source text only. OpenType substitutions never change these values.
const greek = {
  script: /\p{Script=Greek}/u,
  names: {
    "\u0300": "Grave", "\u0301": "Acute", "\u0304": "Macron", "\u0306": "Breve",
    "\u0308": "Diaeresis", "\u0313": "Smooth breathing", "\u0314": "Rough breathing",
    "\u0342": "Circumflex", "\u0345": "Iota subscript",
  },
};

// U+0591 through U+05BD, including the cantillation signs.
const hebrewMarks = [
  "Etnahta", "Segol accent", "Shalshelet", "Zaqef qatan", "Zaqef gadol", "Tipeha",
  "Revia", "Zarqa", "Pashta", "Yetiv", "Tevir", "Geresh accent", "Geresh muqdam",
  "Gershayim accent", "Qarney para", "Telisha gedola", "Pazer", "Atnah hafukh",
  "Munah", "Mahapakh", "Merkha", "Merkha kefula", "Darga", "Qadma", "Telisha qetana",
  "Yerah ben yomo", "Ole", "Iluy", "Dehi", "Zinor", "Masora circle",
  "Sheva", "Hataf segol", "Hataf patah", "Hataf qamats", "Hiriq", "Tsere", "Segol",
  "Patah", "Qamats", "Holam", "Holam haser for vav", "Qubuts", "Dagesh or mappiq", "Meteg",
];
const hebrew = {
  script: /\p{Script=Hebrew}/u,
  names: {
    ...Object.fromEntries(hebrewMarks.map((name, i) => [String.fromCodePoint(0x0591 + i), name])),
    "\u05BF": "Rafe", "\u05C1": "Shin dot", "\u05C2": "Sin dot",
    "\u05C4": "Upper dot", "\u05C5": "Lower dot", "\u05C7": "Qamats qatan",
    "\uFB1E": "Judeo-Spanish varika",
  },
};

// Inspect a scalar at a time. Normalizing the entire string would change e.g.
// the Greek question mark to ';' and could recompose unrelated Latin text.
// A combining acute belongs to Greek only when attached to a Greek letter.
function scan(text, language, visit, limit = Infinity) {
  const profile = language === "hebrew" ? hebrew : language === "greek" ? greek : null;
  if (!profile) throw new RangeError("Expected hebrew or greek");
  const { script, names } = profile;
  let onLetter = false;
  for (const char of text) {
    if (limit-- <= 0) break;
    const combining = /\p{M}/u.test(char);
    if (!combining) onLetter = script.test(char) && /\p{L}/u.test(char);
    if (onLetter) {
      // Only replace characters actually holding recognized marks. This also
      // handles multi-mark Greek vowels and pointed Hebrew presentation forms.
      const parts = char.normalize("NFD");
      const marks = combining ? parts : parts.slice(1);
      if (marks && [...marks].every(mark => names[mark])) {
        visit(char, combining ? "" : parts[0], marks, names);
        continue;
      }
    }
    visit(char, char, "", names);
  }
}

// Keep other supplied marks and untouched source characters, including unrelated
// normalization forms, when preparing partially marked samples.
const markGroups = {
  greek: { pitch: /[\u0300\u0301\u0342]/u, breathings: /[\u0313\u0314]/u },
  hebrew: { cantillation: /[\u0591-\u05af]/u, points: /[\u05b0-\u05bc\u05bf\u05c1\u05c2\u05c7]/u },
};
export function stripMarks(text, language, group = "all") {
  let result = "";
  const selected = markGroups[language]?.[group];
  if (group !== "all" && !(selected instanceof RegExp)) throw new RangeError("Invalid mark group");
  scan(text, language, (char, bare, marks) => {
    if (!selected) result += bare;
    else if (!selected.test(marks)) result += char;
    else result += (bare + [...marks].filter(mark => !selected.test(mark)).join("")).normalize("NFC");
  });
  return result;
}

export function stats(text, language) {
  // Count words in all scripts. Allow internal apostrophes, geresh and
  // gershayim in abbreviations. A maqqef separates two lexical words.
  const words = text.match(/\p{L}[\p{L}\p{M}]*(?:['’"׳״]\p{L}[\p{L}\p{M}]*)*/gu)?.length ?? 0;
  let marks = 0;
  let characters = 0;
  scan(text, language, (_, __, found) => {
    characters++;
    marks += found.length; // All recognized combining marks are BMP scalars.
  });
  return { words, marks, characters };
}

export function inspectText(text, language, limit = 80) {
  const entries = [];
  scan(text, language, (char, _, marks, names) => {
    const code = "U+" + char.codePointAt(0).toString(16).toUpperCase().padStart(4, "0");
    const name = Array.from(marks, mark => names[mark]).join(", ");
    entries.push({ char, code, name, isMark: marks.length > 0 });
  }, limit);
  return entries;
}
