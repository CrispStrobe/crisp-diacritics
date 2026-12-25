// UI controls only — zero diacritization logic in JavaScript.
// Every vowel point, dagesh, shin/sin dot, breathing, accent, grave flip,
// and iota subscript is computed strictly inside the OpenType GSUB font tables.

const HEB_MARK_RE = /[\u0591-\u05BD\u05BF\u05C1\u05C2\u05C4\u05C5\u05C7]/g;
const GRK_MARK_RE = /[\u0300-\u036F]/g;

const stripMarks = (s, lang) => {
  if (lang === "hebrew") return s.normalize("NFD").replace(HEB_MARK_RE, "").normalize("NFC");
  return s.normalize("NFD").replace(GRK_MARK_RE, "").normalize("NFC");
};

const countMarks = (s, lang) => {
  if (lang === "hebrew") return (s.match(HEB_MARK_RE) || []).length;
  // Count any Greek combining mark OR precomposed polytonic/monotonic accented char
  let n = 0;
  for (const ch of s) {
    const nfd = ch.normalize("NFD");
    if (nfd.length > 1) n += nfd.length - 1;
  }
  return n;
};

let activeLang = "hebrew";

// Page-wide Light/Dark theme toggle (honors saved preference or OS prefers-color-scheme)
const themeBtn = document.getElementById("theme-toggle");
const applyTheme = (theme, persist = false) => {
  const isDark = theme === "dark";
  document.documentElement.dataset.theme = isDark ? "dark" : "light";
  if (themeBtn) {
    themeBtn.textContent = isDark ? "Light Mode" : "Dark Mode";
    themeBtn.setAttribute("aria-pressed", String(isDark));
  }
  if (persist) {
    try { localStorage.setItem("crisp-theme", isDark ? "dark" : "light"); } catch { /* ignore */ }
  }
};
let initialTheme = "light";
try {
  const saved = localStorage.getItem("crisp-theme");
  if (saved === "dark" || saved === "light") initialTheme = saved;
  else if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) initialTheme = "dark";
} catch { /* ignore */ }
applyTheme(initialTheme, false);
if (themeBtn) {
  themeBtn.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    applyTheme(next, true);
  });
}

// Language panel switching (with #hebrew / #greek URL hash support)
const panels = {
  hebrew: document.getElementById("panel-hebrew"),
  greek: document.getElementById("panel-greek"),
};

function setActiveLang(lang, updateHash = false) {
  if (!panels[lang]) return;
  activeLang = lang;
  document.querySelectorAll("[data-lang-tab]").forEach((b) => {
    const isActive = b.dataset.langTab === lang;
    b.classList.toggle("active", isActive);
    b.setAttribute("aria-selected", String(isActive));
  });
  Object.entries(panels).forEach(([k, el]) => el.classList.toggle("hidden", k !== lang));
  if (updateHash && history.replaceState) {
    history.replaceState(null, "", `#${lang}`);
  }
}

const langTabButtons = [...document.querySelectorAll("[data-lang-tab]")];
langTabButtons.forEach((btn, idx) => {
  btn.addEventListener("click", () => setActiveLang(btn.dataset.langTab, true));
  btn.addEventListener("keydown", (e) => {
    let next = -1;
    if (e.key === "ArrowRight") next = (idx + 1) % langTabButtons.length;
    else if (e.key === "ArrowLeft") next = (idx - 1 + langTabButtons.length) % langTabButtons.length;
    else if (e.key === "Home") next = 0;
    else if (e.key === "End") next = langTabButtons.length - 1;
    if (next >= 0) {
      e.preventDefault();
      langTabButtons[next].focus();
      setActiveLang(langTabButtons[next].dataset.langTab, true);
    }
  });
});

const controllers = {};

const syncHash = () => {
  const raw = location.hash.replace(/^#/, "");
  const qIdx = raw.indexOf("?");
  const lang = qIdx >= 0 ? raw.slice(0, qIdx) : raw;
  const query = qIdx >= 0 ? raw.slice(qIdx + 1) : "";
  if (lang === "greek" || lang === "hebrew") {
    setActiveLang(lang, false);
    if (query && controllers[lang]) {
      controllers[lang].applyParams(new URLSearchParams(query));
    }
  }
};
window.addEventListener("hashchange", syncHash);

// Wire up an independent language showcase controller (reused for both Hebrew & Greek!)
function initLanguageSection(lang, prefix) {
  const heroInput = document.getElementById(`${prefix}-hero-input`);
  const heroBadge = document.getElementById(`${prefix}-hero-badge`);
  const heroCard = document.getElementById(`${prefix}-hero-surface`);
  const heroStrip = document.getElementById(`${prefix}-hero-strip`);

  const syncHeroBadge = () => {
    const n = countMarks(heroInput.value, lang);
    heroBadge.textContent = `${n} marks in DOM`;
    heroBadge.classList.toggle("has-marks", n > 0);
  };
  heroInput.addEventListener("input", syncHeroBadge);
  if (heroStrip) {
    heroStrip.addEventListener("click", () => {
      heroInput.value = stripMarks(heroInput.value, lang);
      syncHeroBadge();
    });
  }
  syncHeroBadge();

  document.querySelectorAll(`[data-${prefix}-font]`).forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(`[data-${prefix}-font]`).forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      heroInput.classList.toggle("plain", btn.dataset[`${prefix}Font`] === "plain");
    });
  });

  document.querySelectorAll(`[data-${prefix}-pal]`).forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(`[data-${prefix}-pal]`).forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const pal = btn.dataset[`${prefix}Pal`];
      heroInput.classList.remove("pal-blue", "pal-ink", "pal-white", "pal-amber", "pal-emerald");
      heroInput.classList.add(pal);
      heroCard.classList.toggle("dark-surface", pal === "pal-white");
    });
  });

  // Context-flip specimen cards
  document.querySelectorAll(`[data-flip-target^="${prefix}-"]`).forEach((group) => {
    const target = document.getElementById(group.dataset.flipTarget);
    group.querySelectorAll(".chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        group.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
        chip.classList.add("active");
        target.textContent = chip.dataset.val;
        target.classList.remove("mode-minimal", "mode-raw", "mode-known", "mode-name", "mode-dots", "mode-acute");
        if (chip.dataset.mode) target.classList.add(chip.dataset.mode);
      });
    });
  });

  // Multi-scene playground
  const pgText = document.getElementById(`${prefix}-pg-text`);
  const cmpAuto = document.getElementById(`${prefix}-cmp-auto`);
  const cmpPlain = document.getElementById(`${prefix}-cmp-plain`);
  const bookBody = document.getElementById(`${prefix}-book-body`);
  const sceneSurface = document.getElementById(`${prefix}-pg-surface`);
  const pgStrip = document.getElementById(`${prefix}-pg-strip`);
  const pgBadge = document.getElementById(`${prefix}-pg-badge`);

  const syncPg = (val) => {
    if (pgText.value !== val) pgText.value = val;
    if (cmpAuto.value !== val) cmpAuto.value = val;
    if (cmpPlain.value !== val) cmpPlain.value = val;
    bookBody.textContent = val;
    if (pgBadge) {
      const trimmed = val.trim();
      const words = trimmed ? trimmed.split(/\s+/).length : 0;
      const marks = countMarks(val, lang);
      pgBadge.textContent = `${words} ${words === 1 ? "word" : "words"} · ${marks} ${marks === 1 ? "mark" : "marks"}`;
      pgBadge.classList.toggle("has-marks", marks > 0);
    }
  };
  [pgText, cmpAuto, cmpPlain].forEach((el) => el.addEventListener("input", () => syncPg(el.value)));

  // Keep side-by-side comparison panes scrolled together
  let syncingScroll = false;
  const linkScroll = (src, dst) => {
    src.addEventListener("scroll", () => {
      if (syncingScroll) return;
      syncingScroll = true;
      dst.scrollTop = src.scrollTop;
      syncingScroll = false;
    });
  };
  linkScroll(cmpAuto, cmpPlain);
  linkScroll(cmpPlain, cmpAuto);

  if (pgStrip) {
    pgStrip.addEventListener("click", () => syncPg(stripMarks(pgText.value, lang)));
  }
  syncPg(pgText.value);

  const scenes = ["editor", "compare", "book"];
  document.querySelectorAll(`[data-${prefix}-scene]`).forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(`[data-${prefix}-scene]`).forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const target = btn.dataset[`${prefix}Scene`];
      scenes.forEach((s) => {
        document.getElementById(`${prefix}-scene-${s}`).classList.toggle("hidden", s !== target);
      });
    });
  });

  const autoNodes = document.querySelectorAll(`#${prefix}-pg-surface .auto-node`);
  const sizeNodes = document.querySelectorAll(`#${prefix}-pg-surface .size-node`);
  const cssCodeEl = document.getElementById(`${prefix}-css-code`);
  const cssCopyBtn = document.getElementById(`${prefix}-css-copy`);

  const PALETTES = {
    "pal-blue": { idx: 0, name: "blue", label: "Writing-Aid Blue" },
    "pal-ink": { idx: 1, name: "ink", label: "Classic Black Ink" },
    "pal-white": { idx: 2, name: "white", label: "Dark-Mode White" },
    "pal-amber": { idx: 3, name: "amber", label: "Warm Amber" },
    "pal-emerald": { idx: 4, name: "emerald", label: "Emerald Green" },
  };
  let curPal = "pal-blue";
  let curMode = "mode-full";
  const curFlags = new Set();

  const updateCssSnippet = () => {
    if (!cssCodeEl) return;
    const p = PALETTES[curPal] || PALETTES["pal-blue"];
    const isHeb = lang === "hebrew";
    const family = isHeb ? "Niqqud Noto" : "Polytonic Gentium";
    const file = isHeb ? "./NiqqudNoto.woff2" : "./PolytonicGentium.woff2";
    const palId = isHeb ? `--niqqud-${p.name}` : `--polytonic-${p.name}`;
    const clsName = isHeb ? ".hebrew-text" : ".greek-text";
    const tags = [];
    if (isHeb) {
      if (curMode === "mode-minimal") tags.push('"ss01" 1');
      if (curMode === "mode-raw") tags.push('"ss02" 1');
      if (curMode === "mode-dots") tags.push('"ss05" 1');
      if (curFlags.has("mode-known")) tags.push('"ss03" 1');
      if (curFlags.has("mode-name")) tags.push('"ss04" 1');
    } else {
      if (curMode === "mode-minimal") tags.push('"ss02" 1');
      if (curMode === "mode-raw") tags.push('"ss03" 1');
      if (curFlags.has("mode-acute")) tags.push('"ss06" 1');
    }
    const ffsLine = tags.length ? `\n  font-feature-settings: ${tags.join(", ")};` : "";
    const comment = isHeb
      ? `  /* Combinable stylistic sets:
     "ss01" 1  vowels + shin/sin only (keeps vav shuruq וּ)
     "ss02" 1  hide all niqqud
     "ss03" 1  known lexicon words only (foreign names stay bare)
     "ss04" 1  Tetragrammaton bare
     "ss05" 1  dagesh/mappiq and shin/sin dots only */`
      : `  /* Stylistic sets:
     "ss02" 1  breathings & iota subscript only (no pitch accents)
     "ss03" 1  hide all polytonic diacritics
     "ss06" 1  acute in place of every grave (for texts without punctuation) */`;
    cssCodeEl.textContent = `@font-face {
  font-family: "${family}";
  src: url("${file}") format("woff2");
  font-display: swap;
}

@font-palette-values ${palId} {
  font-family: "${family}";
  base-palette: ${p.idx}; /* ${p.label} (0: Blue, 1: Black, 2: White, 3: Amber, 4: Emerald) */
}

${clsName} {
  font-family: "${family}", serif;
  font-palette: ${palId};${ffsLine}
${comment}
}`;
  };

  if (cssCopyBtn && cssCodeEl) {
    cssCopyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(cssCodeEl.textContent);
        cssCopyBtn.textContent = "Copied!";
        setTimeout(() => { cssCopyBtn.textContent = "Copy CSS"; }, 1400);
      } catch {
        cssCopyBtn.textContent = "Select & copy below";
        setTimeout(() => { cssCopyBtn.textContent = "Copy CSS"; }, 1400);
      }
    });
  }

  document.querySelectorAll(`[data-${prefix}-mode]`).forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(`[data-${prefix}-mode]`).forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const mode = btn.dataset[`${prefix}Mode`];
      curMode = mode;
      autoNodes.forEach((n) => {
        n.classList.remove("mode-full", "mode-minimal", "mode-raw", "mode-dots");
        n.classList.add(mode);
      });
      updateCssSnippet();
    });
  });

  document.querySelectorAll(`[data-${prefix}-flag]`).forEach((btn) => {
    btn.addEventListener("click", () => {
      const on = btn.classList.toggle("active");
      btn.setAttribute("aria-pressed", String(on));
      const flag = btn.dataset[`${prefix}Flag`];
      if (on) curFlags.add(flag);
      else curFlags.delete(flag);
      autoNodes.forEach((n) => n.classList.toggle(flag, on));
      updateCssSnippet();
    });
  });

  document.querySelectorAll(`[data-${prefix}-pgpal]`).forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(`[data-${prefix}-pgpal]`).forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const pal = btn.dataset[`${prefix}Pgpal`];
      curPal = pal;
      autoNodes.forEach((n) => {
        n.classList.remove("pal-blue", "pal-ink", "pal-white", "pal-amber", "pal-emerald");
        n.classList.add(pal);
      });
      sceneSurface.classList.toggle("dark-surface", pal === "pal-white");
      updateCssSnippet();
    });
  });

  updateCssSnippet();

  const sizeSelect = document.getElementById(`${prefix}-size`);
  const shareBtn = document.getElementById(`${prefix}-pg-share`);

  const setScene = (target) => {
    if (!scenes.includes(target)) return;
    document.querySelectorAll(`[data-${prefix}-scene]`).forEach((b) => {
      b.classList.toggle("active", b.dataset[`${prefix}Scene`] === target);
    });
    scenes.forEach((s) => {
      document.getElementById(`${prefix}-scene-${s}`).classList.toggle("hidden", s !== target);
    });
  };

  const setSize = (sz) => {
    if (!["sz-24", "sz-30", "sz-36", "sz-44"].includes(sz)) return;
    sizeSelect.value = sz;
    sizeNodes.forEach((n) => {
      n.classList.remove("sz-24", "sz-30", "sz-36", "sz-44");
      n.classList.add(sz);
    });
  };

  sizeSelect.addEventListener("change", (e) => setSize(e.target.value));

  document.querySelectorAll(`[data-${prefix}-sample]`).forEach((btn) => {
    btn.addEventListener("click", () => syncPg(btn.dataset[`${prefix}Sample`]));
  });

  if (shareBtn) {
    shareBtn.addEventListener("click", async () => {
      const params = new URLSearchParams();
      const activeScene = document.querySelector(`[data-${prefix}-scene].active`)?.dataset[`${prefix}Scene`];
      if (activeScene && activeScene !== "editor") params.set("scene", activeScene);
      if (curMode !== "mode-full") params.set("mode", curMode.replace(/^mode-/, ""));
      if (curFlags.size > 0) params.set("flags", [...curFlags].map((f) => f.replace(/^mode-/, "")).join(","));
      if (curPal !== "pal-blue") params.set("pal", curPal.replace(/^pal-/, ""));
      if (sizeSelect.value !== "sz-30") params.set("sz", sizeSelect.value.replace(/^sz-/, ""));
      if (pgText.value.trim()) params.set("text", pgText.value);
      const q = params.toString();
      const hash = q ? `#${lang}?${q}` : `#${lang}`;
      if (history.replaceState) history.replaceState(null, "", hash);
      else location.hash = hash;
      try {
        await navigator.clipboard.writeText(location.href);
        shareBtn.textContent = "Link Copied!";
        setTimeout(() => { shareBtn.textContent = "Share Link"; }, 1400);
      } catch {
        shareBtn.textContent = "URL Updated";
        setTimeout(() => { shareBtn.textContent = "Share Link"; }, 1400);
      }
    });
  }

  // Copy & paste proof
  const cpSrc = document.getElementById(`${prefix}-cp-source`);
  const cpBtn = document.getElementById(`${prefix}-cp-btn`);
  const cpPaste = document.getElementById(`${prefix}-cp-paste`);
  const cpReport = document.getElementById(`${prefix}-cp-report`);
  const cpCodes = document.getElementById(`${prefix}-cp-codes`);

  const renderCodepoints = (v) => {
    if (!cpCodes) return;
    cpCodes.textContent = "";
    if (!v) return;
    const chars = [...v];
    const limit = 24;
    for (const ch of chars.slice(0, limit)) {
      const cp = ch.codePointAt(0);
      const hex = `U+${cp.toString(16).toUpperCase().padStart(4, "0")}`;
      const isExplicitMark =
        lang === "hebrew"
          ? HEB_MARK_RE.test(ch)
          : ch.normalize("NFD").length > 1 || GRK_MARK_RE.test(ch);
      HEB_MARK_RE.lastIndex = 0;
      GRK_MARK_RE.lastIndex = 0;
      const span = document.createElement("span");
      span.className = isExplicitMark ? "cp-code is-mark" : "cp-code";
      const display = ch === " " ? "SP" : ch === "\n" ? "NL" : isExplicitMark && ch.normalize("NFD").length === 1 ? `\u25CC${ch}` : ch;
      span.textContent = `${display} ${hex}`;
      cpCodes.appendChild(span);
    }
    if (chars.length > limit) {
      const more = document.createElement("span");
      more.className = "cp-code";
      more.textContent = `+${chars.length - limit} more`;
      cpCodes.appendChild(more);
    }
  };

  cpBtn.addEventListener("click", async () => {
    const raw = cpSrc.textContent.trim();
    try {
      await navigator.clipboard.writeText(raw);
      cpBtn.textContent = "Copied!";
      setTimeout(() => { cpBtn.textContent = "Copy Plain Text"; }, 1400);
    } catch {
      cpPaste.value = raw;
      cpPaste.dispatchEvent(new Event("input"));
    }
  });

  cpPaste.addEventListener("input", () => {
    const v = cpPaste.value;
    renderCodepoints(v);
    if (!v) {
      cpReport.textContent = "Paste copied text above to inspect underlying Unicode codepoints.";
      return;
    }
    const m = countMarks(v, lang);
    cpReport.textContent = m === 0
      ? `0 diacritic marks across ${v.length} characters — all vocalization lives purely in the OpenType font!`
      : `${m} explicit diacritic mark(s) found in ${v.length} characters (user-typed marks are preserved untouched).`;
  });

  return {
    applyParams(params) {
      if (params.has("scene")) setScene(params.get("scene"));
      if (params.has("mode")) {
        const btn = document.querySelector(`[data-${prefix}-mode="mode-${params.get("mode")}"]`);
        if (btn) btn.click();
      }
      if (params.has("flags")) {
        const want = new Set(params.get("flags").split(",").filter(Boolean).map((f) => `mode-${f}`));
        document.querySelectorAll(`[data-${prefix}-flag]`).forEach((btn) => {
          const flag = btn.dataset[`${prefix}Flag`];
          const isOn = btn.classList.contains("active");
          if (want.has(flag) !== isOn) btn.click();
        });
      }
      if (params.has("pal")) {
        const btn = document.querySelector(`[data-${prefix}-pgpal="pal-${params.get("pal")}"]`);
        if (btn) btn.click();
      }
      if (params.has("sz")) setSize(`sz-${params.get("sz")}`);
      if (params.has("text")) syncPg(params.get("text"));
    },
  };
}

controllers.hebrew = initLanguageSection("hebrew", "heb");
controllers.greek = initLanguageSection("greek", "grk");
syncHash();
