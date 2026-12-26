// Configuration shared by the controls, deep links, CSS generator and export.
export const fonts = {
  hebrew: {
    lang: "he", dir: "rtl", family: "Niqqud Noto", base: "Noto Serif Hebrew", file: "NiqqudNoto",
    specimen: "בראשית",
    caption: "Type unpointed Hebrew. The font adds niqqud as you write, leaving your text intact.",
    placeholder: "הקלידו או הדביקו טקסט כאן",
    modes: {
      full: ["Full niqqud"], minimal: ["Without dagesh", "ss01"],
      dots: ["Dagesh and shin/sin dots", "ss05"], raw: ["Hide all points", "ss02"],
    },
    flags: {
      mishnah: ["Mishnah readings", "ss06", "Prefer readings from the Kaufmann manuscript tradition. Typed points still take priority."],
      known: ["Known words only", "ss03", "Leave words outside the lexicon unpointed."],
      name: ["Keep יהוה unpointed", "ss04", "Leave the divine name bare, including after a prefix."],
    },
    samples: [
      ["Genesis 1:1–2", "בראשית ברא אלהים את השמים ואת הארץ\nוהארץ היתה תהו ובהו וחשך על־פני תהום ורוח אלהים מרחפת על־פני המים"],
      ["Genesis 1:1, 3", "בראשית ברא אלהים את השמים ואת הארץ\nויאמר אלהים יהי אור ויהי אור"],
      ["Shema · Deuteronomy 6:4–5", "שמע ישראל יהוה אלהינו יהוה אחד\nואהבת את יהוה אלהיך בכל לבבך ובכל נפשך ובכל מאדך"],
      ["Psalm 23:1–2", "מזמור לדוד יהוה רעי לא אחסר\nבנאות דשא ירביצני על מי מנחות ינהלני"],
      ["Mishnah Berakhot 1:1", "מאימתי קורין את שמע בערבין משעה שהכהנים נכנסים לאכול בתרומתן"],
      ["Mishnah · compare readings", "רבי יהודה אומר\nבית שמי אומרים ובית הלל אומרים\nשנים עשר"],
      ["Check · Wisdom of Solomon 1:1", "שֹׁפְטֵי אֶרֶץ אֶהֱבוּ צֶדֶק. חִשְׁבוּ טוֹב עַל יְיָ בַּקְּשׁוּהוּ בְּתֹם לֵבָב:"],
      ["Check · Ibn Gabirol, Keter Malkhut", "בִּתְפִלָּתִי יִסְכָּן־גָּבֶר. כִּי בָהּ יִלְמַד יֹשֶׁר וּזְכוּת:"],
      ["Check · Judah ibn Tibbon, Duties of the Heart", "אָמַר הַמְחַבֵּר בָּרוּךְ ה׳ אֱלֹהֵי יִשְׂרָאֵל אֲשֶׁר לוֹ יֵאוֹת עִנְיַן הָאֶחָד הָאֲמִתִּי."],
      ["Hyphens and initials", "קורין את‑שמע בערבין\nרש''י אמר ר' עקיבא"],
      ["Rabbinic abbreviations", "רש״י אמר: תנו רבנן, וכתוב בתורה בראשית ברא אלהים את השמים ואת הארץ"],
    ],
    letters: "אבגדהוזחטיךכלםמןנסעףפץצקרשת",
    marks: "\u05b0\u05b1\u05b2\u05b3\u05b4\u05b5\u05b6\u05b7\u05b8\u05b9\u05ba\u05bb\u05bc\u05bd\u05c1\u05c2\u05c7־׀׃׳״",
    examples: [
      ["Reading the Mishnah", "Compare the vowel under resh in רבי. The Mishnah option follows the Kaufmann tradition. A point you type takes priority.",
        [["Default", "רבי יהודה אומר"], ["Mishnah", "רבי יהודה אומר", "mishnah"],
         ["Typed patah", "רַבי יהודה אומר", "mishnah"], ["Hillel", "בית הלל אומרים", "mishnah"]]],
      ["Word boundaries", "Change the space to a maqqef or a nonbreaking hyphen. The surrounding words still guide the reading.",
        [["Space", "על פני תהום"], ["Maqqef", "על־פני תהום"], ["Hyphen", "על‑פני‑תהום"],
         ["Genesis 1:2", "על־פני המים"], ["Rabbinic", "מאמתי שאין שנאמר"], ["Shema", "קורין את‑שמע"]]],
      ["Manual points and abbreviations", "A typed vowel guides the reading. Compare a manual patah with the automatic sheva under the initial bet.",
        [["Automatic", "בראשית ברא אלהים"], ["Typed patah", "בַראשית ברא אלהים"], ["Abbreviations", "רש״י אמר ר׳ עקיבא"],
         ["No dagesh", "בראשית ברא אלהים", "minimal"], ["Bare name", "שמע ישראל יהוה אלהינו", "name"],
         ["Dots only", "שמע ישראל", "dots"]]],
    ],
  },
  greek: {
    lang: "grc", dir: "ltr", family: "Polytonic Gentium", base: "Gentium Plus", file: "PolytonicGentium",
    specimen: "λογος",
    caption: "Type unaccented Greek. The font adds breathings and accents without changing your text.",
    placeholder: "Γράψτε ή επικολλήστε κείμενο εδώ",
    modes: {
      full: ["Full polytonic"], minimal: ["Without pitch accents", "ss02"], raw: ["Hide all marks", "ss03"],
    },
    flags: {
      bare: ["Complete bare words only", "ss08", "Keep words with a polytonic vowel or marked rho as supplied. Some enclitics and diagram labels can also stay bare."],
      acute: ["Use acute instead of grave", "ss06", "Useful for editions with little or no punctuation."],
    },
    samples: [
      ["John 1:1–2", "Εν αρχη ην ο λογος, και ο λογος ην προς τον θεον, και θεος ην ο λογος.\nουτος ην εν αρχη προς τον θεον."],
      ["Breathings without pitch accents", "Ἐν ἀρχῃ ἠν ὁ λογος, και ὁ λογος ἠν προς τον θεον."],
      ["Philosophy · one or in?", "το εν και τα πολλα · εν τω κοσμω\nεστιν η ουκ εστιν; ἑν και ἀγαθον."],
      ["Check · Plato, Crito 43a", "ΣΩ. Τί τηνικάδε ἀφῖξαι, ὦ Κρίτων; ἢ οὐ πρῲ ἔτι ἐστίν; ΚΡ. Πάνυ μὲν οὖν."],
      ["Check · Plato, Phaedrus 227a", "ΣΩ. Ὦ φίλε Φαῖδρε, ποῖ δὴ καὶ πόθεν; ΦΑΙ. Παρὰ Λυσίου, ὦ Σώκρατες, τοῦ Κεφάλου, πορεύομαι δὲ πρὸς περίπατον ἔξω τείχους·"],
      ["Elision and spacing", "δι’ου μεθ’ων\nκαλος ανθρωπος"],
      ["Matthew 6:9–10", "Πατερ ημων ο εν τοις ουρανοις, αγιασθητω το ονομα σου, ελθετω η βασιλεια σου, γενηθητω το θελημα σου, ως εν ουρανω και επι γης."],
      ["Homer · Iliad 1.1–2", "Μηνιν αειδε θεα Πηληιαδεω Αχιληος\nουλομενην, η μυρι Αχαιοις αλγε εθηκε."],
      ["Homer · Odyssey 1.1–2", "Ανδρα μοι εννεπε, μουσα, πολυτροπον, ος μαλα πολλα\nπλαγχθη, επει Τροης ιερον πτολιεθρον επερσεν."],
      ["Plato · Republic 327a", "Κατεβην χθες εις Πειραια μετα Γλαυκωνος του Αριστωνος προσευξομενος τε τη θεω και αμα την εορτην βουλομενος θεασασθαι."],
    ],
    letters: "αβγδεζηθικλμνξοπρσςτυφχψω",
    marks: "\u0313\u0314\u0301\u0300\u0342\u0345\u0308\u0304\u0306’·;",
    examples: [
      ["One or in?", "Without breathings, εν can mean “one” or “in”. Compare the article before it with the article after it. Try supplying just the breathing.",
        [["One", "το εν"], ["In", "εν τω κοσμω"], ["Rough breathing", "ἑν και"], ["Smooth breathing", "ἐν τω"]]],
      ["Labels and readings", "Complete bare words only can keep a diagram label after an article or leave του after a double accent. Compare the same letters in ordinary words.",
        [["Labels", "τῷ Ζ Η Θ Ι", "bare"], ["A word", "τὸ Ηθος", "bare"],
         ["Enclitic", "ἕνεκά του", "bare"], ["Article", "περὶ του", "bare"]]],
      ["The accent in context", "A final acute can become a grave before another word. Compare what happens before an enclitic or a comma.",
        [["Alone", "καλος"], ["Next word", "καλος ανθρωπος"], ["Enclitic", "καλος εστιν"],
         ["Second accent", "ανθρωπος τις"], ["Comma", "καλος, και αγαθος"], ["Question", "τις εστιν ουτος;"]]],
      ["Breathings and case", "Try an elision with and without a space. Compare title case with capitals, which the font leaves alone.",
        [["Elision", "δι’ ου μεθ’ ων"], ["No space", "δι’ου μεθ’ων"], ["Title case", "Εν αρχη ην ο λογος"], ["Partial", "ἐν ἀρχῃ ἠν ὁ λογος"],
         ["Capitals", "ΚΑΤΑ ΙΩΑΝΝΗΝ"], ["No pitch", "Εν αρχη ην ο λογος", "minimal"],
         ["Bare words only", "ἁ ἀγαθος, ανθρωπος", "bare"], ["No grave", "αυτον και θεον ειδεν", "acute"]]],
    ],
  },
};

// Keep CPAL order stable. Existing shared URLs use these keys.
export const palettes = { blue: "Blue", ink: "Ink", white: "White", amber: "Amber", emerald: "Emerald", sky: "Sky blue" };
const scenes = ["editor", "compare", "book"];

export function initial(language) {
  return { language, text: fonts[language].samples[0][1], mode: "full", pal: "blue", sz: 38, flags: [], scene: "editor" };
}

export function features({ language, mode, flags }) {
  const font = fonts[language];
  return [font.modes[mode][1], ...flags.map(key => font.flags[key][1])].filter(Boolean);
}

export function readLink(hash) {
  const [language, ...rest] = hash.replace(/^#/, "").split("?");
  if (!Object.hasOwn(fonts, language)) return null;
  if (!rest.length) return { language };
  const q = new URLSearchParams(rest.join("?"));
  const state = initial(language);
  const font = fonts[language];
  if (Object.hasOwn(font.modes, q.get("mode"))) state.mode = q.get("mode");
  if (Object.hasOwn(palettes, q.get("pal"))) state.pal = q.get("pal");
  if (scenes.includes(q.get("scene"))) state.scene = q.get("scene");
  const size = Number(q.get("sz"));
  if (Number.isInteger(size) && size >= 20 && size <= 72) state.sz = size;
  // The original playground used 30px and a different Hebrew default.
  else if (!q.has("sz")) state.sz = 30;
  const flags = (q.get("flags") || "").split(",");
  state.flags = Object.keys(font.flags).filter(key => flags.includes(key));
  if (q.has("text")) state.text = q.get("text").replace(/\r\n?/g, "\n");
  return state;
}

export function shareLink(state) {
  const { language, scene, mode, pal, sz, flags, text } = state;
  const q = new URLSearchParams({ scene, mode, pal, sz, flags: flags.join(","), text });
  return "#" + language + "?" + q;
}

export function embedCSS(state) {
  const { language, pal } = state;
  const font = fonts[language];
  const palette = "--" + language + "-" + pal;
  const settings = features(state).map(tag => '"' + tag + '" 1');
  return `@font-face {
  font-family: "${font.family}";
  src: url("./${font.file}.woff2") format("woff2");
  font-display: swap;
}

@font-palette-values ${palette} {
  font-family: "${font.family}";
  base-palette: ${Object.keys(palettes).indexOf(pal)};
}

.${language}-text {
  font-family: "${font.family}", serif;
  direction: ${font.dir};
  font-palette: ${palette};${settings.length ? "\n  font-feature-settings: " + settings.join(", ") + ";" : ""}
  line-height: 1.8;
}`;
}
