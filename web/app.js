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

document.querySelectorAll("[data-lang-tab]").forEach((btn) => {
  btn.addEventListener("click", () => setActiveLang(btn.dataset.langTab, true));
});

const syncHash = () => {
  if (location.hash === "#greek" || location.hash === "#hebrew") {
    setActiveLang(location.hash.slice(1), false);
  }
};
window.addEventListener("hashchange", syncHash);
syncHash();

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

  const syncPg = (val) => {
    if (pgText.value !== val) pgText.value = val;
    if (cmpAuto.value !== val) cmpAuto.value = val;
    if (cmpPlain.value !== val) cmpPlain.value = val;
    bookBody.textContent = val;
  };
  [pgText, cmpAuto, cmpPlain].forEach((el) => el.addEventListener("input", () => syncPg(el.value)));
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

  document.querySelectorAll(`[data-${prefix}-mode]`).forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(`[data-${prefix}-mode]`).forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const mode = btn.dataset[`${prefix}Mode`];
      autoNodes.forEach((n) => {
        n.classList.remove("mode-full", "mode-minimal", "mode-raw", "mode-dots");
        n.classList.add(mode);
      });
    });
  });

  document.querySelectorAll(`[data-${prefix}-flag]`).forEach((btn) => {
    btn.addEventListener("click", () => {
      const on = btn.classList.toggle("active");
      btn.setAttribute("aria-pressed", String(on));
      const flag = btn.dataset[`${prefix}Flag`];
      autoNodes.forEach((n) => n.classList.toggle(flag, on));
    });
  });

  document.querySelectorAll(`[data-${prefix}-pgpal]`).forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(`[data-${prefix}-pgpal]`).forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const pal = btn.dataset[`${prefix}Pgpal`];
      autoNodes.forEach((n) => {
        n.classList.remove("pal-blue", "pal-ink", "pal-white", "pal-amber", "pal-emerald");
        n.classList.add(pal);
      });
      sceneSurface.classList.toggle("dark-surface", pal === "pal-white");
    });
  });

  document.getElementById(`${prefix}-size`).addEventListener("change", (e) => {
    sizeNodes.forEach((n) => {
      n.classList.remove("sz-24", "sz-30", "sz-36", "sz-44");
      n.classList.add(e.target.value);
    });
  });

  document.querySelectorAll(`[data-${prefix}-sample]`).forEach((btn) => {
    btn.addEventListener("click", () => syncPg(btn.dataset[`${prefix}Sample`]));
  });

  // Copy & paste proof
  const cpSrc = document.getElementById(`${prefix}-cp-source`);
  const cpBtn = document.getElementById(`${prefix}-cp-btn`);
  const cpPaste = document.getElementById(`${prefix}-cp-paste`);
  const cpReport = document.getElementById(`${prefix}-cp-report`);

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
    if (!v) {
      cpReport.textContent = "Paste copied text above to inspect underlying Unicode codepoints.";
      return;
    }
    const m = countMarks(v, lang);
    cpReport.textContent = m === 0
      ? `0 diacritic marks across ${v.length} characters — all vocalization lives purely in the OpenType font!`
      : `${m} explicit diacritic mark(s) found in ${v.length} characters (user-typed marks are preserved untouched).`;
  });
}

initLanguageSection("hebrew", "heb");
initLanguageSection("greek", "grk");
