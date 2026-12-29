// Greek Beta Code converter matching dart/lib/src/beta_code.dart.
const LETTERS = {
  a: "α", b: "β", g: "γ", d: "δ", e: "ε", z: "ζ", h: "η", q: "θ",
  i: "ι", k: "κ", l: "λ", m: "μ", n: "ν", c: "ξ", o: "ο", p: "π",
  r: "ρ", s: "σ", j: "ς", t: "τ", u: "υ", f: "φ", x: "χ", y: "ψ",
  w: "ω", v: "ϝ",
};

const MARKS = {
  ")": "\u0313", // smooth breathing
  "(": "\u0314", // rough breathing
  "/": "\u0301", // acute
  "\\": "\u0300", // grave
  "=": "\u0342", // circumflex
  "|": "\u0345", // iota subscript
  "+": "\u0308", // diaeresis
};

// Canonical composition order: breathing, diaeresis, accent, iota subscript.
const ORDER = ["\u0313", "\u0314", "\u0308", "\u0300", "\u0301", "\u0342", "\u0345"];

const GREEK_TO_BETA = {
  α: "a", β: "b", γ: "g", δ: "d", ε: "e", ζ: "z", η: "h", θ: "q",
  ι: "i", κ: "k", λ: "l", μ: "m", ν: "n", ξ: "c", ο: "o", π: "p",
  ρ: "r", σ: "s", ς: "s", τ: "t", υ: "u", φ: "f", χ: "x", ψ: "y",
  ω: "w", ϝ: "v",
};

const MARK_TO_BETA = {
  "\u0313": ")", "\u0314": "(", "\u0308": "+",
  "\u0300": "\\", "\u0301": "/", "\u0342": "=", "\u0345": "|",
};

const BETA_RANK = Object.fromEntries(ORDER.map((m, i) => [m, i]));

/** Return true if text contains any ASCII Beta Code letter. */
export function hasBetaCode(source) {
  return /[a-z]/i.test(source);
}

/** Convert Greek Beta Code (TLG / Perseus / Diorisis) to NFC Unicode Greek. */
export function betaCodeToGreek(source) {
  let out = "";
  let upper = false;
  let base = "";
  const marks = [];
  const rawMarks = [];

  function flush() {
    if (!base) return;
    marks.sort((a, b) => ORDER.indexOf(a) - ORDER.indexOf(b));
    out += (upper ? base.toUpperCase() : base) + marks.join("");
    base = "";
    marks.length = 0;
    rawMarks.length = 0;
    upper = false;
  }

  function flushStrayUpper() {
    if (!upper) return;
    out += "*" + rawMarks.join("");
    marks.length = 0;
    rawMarks.length = 0;
    upper = false;
  }

  for (const ch of source) {
    if (ch === "*") {
      flush();
      flushStrayUpper();
      upper = true;
    } else if (Object.hasOwn(LETTERS, ch.toLowerCase())) {
      flush();
      base = LETTERS[ch.toLowerCase()];
    } else if (Object.hasOwn(MARKS, ch)) {
      if (!base && !upper) {
        out += ch;
      } else {
        marks.push(MARKS[ch]);
        rawMarks.push(ch);
      }
    } else {
      flush();
      flushStrayUpper();
      out += ch;
    }
  }
  flush();
  flushStrayUpper();
  return out.normalize("NFC").replace(/σ(?![\p{Script=Greek}\p{M}])/gu, "ς");
}

/** Convert Unicode polytonic Greek back to canonical Perseus/TLG Beta Code. */
export function greekToBetaCode(source) {
  const chars = [...source.normalize("NFD")];
  let out = "";
  for (let i = 0; i < chars.length;) {
    const base = chars[i++];
    const marks = [];
    while (i < chars.length && /\p{M}/u.test(chars[i])) {
      marks.push(chars[i++]);
    }
    const lower = base.toLowerCase();
    const beta = Object.hasOwn(GREEK_TO_BETA, lower) ? GREEK_TO_BETA[lower] : null;
    if (!beta) {
      out += base + marks.join("");
      continue;
    }
    const isUpper = base !== lower;
    marks.sort((a, b) => (BETA_RANK[a] ?? 99) - (BETA_RANK[b] ?? 99));
    let betaMarks = "";
    let hasSubscript = false;
    for (const m of marks) {
      if (m === "\u0345") hasSubscript = true;
      else if (Object.hasOwn(MARK_TO_BETA, m)) betaMarks += MARK_TO_BETA[m];
    }
    out += (isUpper ? "*" + betaMarks + beta : beta + betaMarks) + (hasSubscript ? "|" : "");
  }
  return out;
}
