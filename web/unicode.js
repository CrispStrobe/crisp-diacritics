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

const arabic = {
  script: /\p{Script=Arabic}/u,
  names: {
    "\u064B": "Fathatan", "\u064C": "Dammatan", "\u064D": "Kasratan",
    "\u064E": "Fatha", "\u064F": "Damma", "\u0650": "Kasra",
    "\u0651": "Shadda", "\u0652": "Sukun",
    "\u0656": "Subscript alef", "\u0657": "Inverted damma", "\u0658": "Mark noon ghunna",
    "\u0670": "Superscript alef",
    "\u06D6": "Small high sad-lam-alef", "\u06D7": "Small high qaf-lam-alef",
    "\u06D8": "Small high meem initial", "\u06D9": "Small high lam alef",
    "\u06DA": "Small high jeem", "\u06DB": "Small high three dots", "\u06DC": "Small high seen",
    "\u06DF": "Small high rounded zero", "\u06E0": "Small high upright zero",
    "\u06E1": "Small high dotless khah", "\u06E2": "Small high meem isolated",
    "\u06E3": "Small low seen", "\u06E4": "Small high madda",
    "\u06E7": "Small high yeh", "\u06E8": "Small high noon",
    "\u06EA": "Empty centre low stop", "\u06EB": "Empty centre high stop",
    "\u06EC": "Rounded high stop", "\u06ED": "Small low meem",
    "\u08F0": "Open fathatan", "\u08F1": "Open dammatan", "\u08F2": "Open kasratan",
  },
};

const profiles = { hebrew, greek, arabic };

// Inspect a scalar at a time. Normalizing the entire string would change e.g.
// the Greek question mark to ';' and could recompose unrelated Latin text.
// A combining acute belongs to Greek only when attached to a Greek letter.
function scan(text, language, visit, limit = Infinity) {
  const profile = Object.hasOwn(profiles, language) ? profiles[language] : null;
  if (!profile) throw new RangeError("Expected hebrew, greek, or arabic");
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
  arabic: {
    vowels: /[\u064b-\u0652\u0656\u0657\u0670\u08f0-\u08f2]/u,
    recitation: /[\u0658\u06d6-\u06dc\u06df-\u06e4\u06e7\u06e8\u06ea-\u06ed]/u,
  },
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

// Keep editor counts and comparison positions aligned, including across
// scripts. Apostrophes may join words, but a maqqef separates them.
const wordPattern = /\p{L}[\p{L}\p{M}]*(?:['’"׳״]\p{L}[\p{L}\p{M}]*)*/gu;

export function stats(text, language) {
  const words = text.match(wordPattern)?.length ?? 0;
  let marks = 0;
  let characters = 0;
  scan(text, language, (_, __, found) => {
    characters++;
    marks += found.length; // All recognized combining marks are BMP scalars.
  });
  return { words, marks, characters };
}

// Compare the marks the engine can supply, attached to their own letters.
// Retain the supplied forms for display, including e.g. cantillation.
export function compareMarks(source, prediction, language, limit = 12, pitchOnly = false) {
  const relevant = language === "hebrew" ? markGroups.hebrew.points :
    language === "arabic" ? markGroups.arabic.vowels :
    pitchOnly ? markGroups.greek.pitch : /[\u0300\u0301\u0308\u0313\u0314\u0342\u0345]/u;
  function reading(word) {
    let bare = "", marked = "";
    scan(word.normalize("NFD"), language, (_, letter, marks) => {
      bare += letter;
      marked += letter + [...marks].filter(mark => relevant.test(mark)).join("");
    });
    return { bare, marked };
  }
  const original = source.match(wordPattern) ?? [], predicted = prediction.match(wordPattern) ?? [];
  const alignmentError = "The words changed during prediction. Try a shorter passage.";
  if (original.length !== predicted.length) throw new Error(alignmentError);
  const differences = [];
  let total = 0, matches = 0;
  for (const [i, word] of original.entries()) {
    const ref = reading(word), guess = reading(predicted[i]);
    if (ref.bare !== guess.bare) throw new Error(alignmentError);
    if (ref.bare === ref.marked) continue;
    total++;
    if (ref.marked === guess.marked) matches++;
    else if (differences.length < limit) {
      differences.push({ position: i + 1, source: word, prediction: predicted[i] });
    }
  }
  return { total, matches, differences };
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

// Shared vocabulary with the Greek font. A form alone cannot establish its role.
const enclitics = new Set("γε ειμι εισι εισιν εσμεν εστε εστι εστιν εστον κε κεν με μιν μοι μου νιν νυ νυν περ πη ποθεν ποθι ποι ποτε που πω πως ρα σε σοι σου σφι σφιν σφισι σφισιν σφωιν σφων τε τι τινα τινας τινες τινι τινοιν τινος τινων τις τισι τισιν τοι φαμεν φασι φασιν φατε φατον φημι φησι φησιν".split(" "));

// Rebuild from source offsets, never from the worker's normalized passage.
export function reviewAdditions(source, prediction, language) {
  const profile = Object.hasOwn(profiles, language) ? profiles[language] : null;
  if (!profile) throw new RangeError("Expected hebrew, greek, or arabic");
  const words = [...source.matchAll(wordPattern)];
  const guesses = prediction.match(wordPattern) ?? [];
  const changes = [];
  const bare = word => stripMarks(word, language).normalize("NFD");
  const error = "The words changed during prediction. Try a shorter passage.";
  if (words.length !== guesses.length) throw new Error(error);
  for (const [i, match] of words.entries()) {
    const word = match[0], guess = guesses[i];
    const base = bare(word);
    if (base !== bare(guess)) throw new Error(error);
    if (![...word].every(c => profile.script.test(c))) continue;
    if (word.normalize("NFD") !== base || guess.normalize("NFD") === base) continue;
    // Keep these editorial hints separate from the font rules. Automatically
    // treating του as enclitic would also suppress the article τοῦ.
    const greekWord = language === "greek";
    const left = words[i - 1], right = words[i + 1];
    const start = left && match.index - left.index <= 48 ? left.index : match.index;
    const end = match.index + word.length;
    const nextEnd = right && right.index + right[0].length;
    changes.push({
      position: i + 1, start: match.index, word, guess,
      ambiguous: greekWord && (enclitics.has(word.toLowerCase()) || word === "του"),
      possibleLabel: greekWord && /^[Α-Ω]$/u.test(word),
      before: source.slice(start, match.index),
      after: source.slice(end, nextEnd && nextEnd - end <= 48 ? nextEnd : end),
    });
  }
  return {
    changes,
    render(selected) {
      let text = "", start = 0;
      for (const change of changes) {
        if (!selected.has(change.position)) continue;
        text += source.slice(start, change.start) + change.guess;
        start = change.start + change.word.length;
      }
      return text + source.slice(start);
    },
  };
}
