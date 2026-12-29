// Only loaded on explicit request. Both the engine and its rules are local.
importScripts("./export-dart.js");
const converters = new Map();

async function load(language) {
  if (language === "latin") {
    const response = await fetch("./arabic_words.xz");
    if (!response.ok) throw new Error("Dictionary unavailable");
    const convert = self.createLatinToArabic(new Uint8Array(await response.arrayBuffer()));
    return text => convert(text);
  }
  const path = { hebrew: "./hebrew.cdr", greek: "./greek.cdr", arabic: "./arabic.cdr", prose: "./prose.cdr" }[language];
  const response = await fetch(path);
  if (!response.ok) throw new Error("Rules unavailable");
  return self.createDiacritizer(new Uint8Array(await response.arrayBuffer()));
}

self.onmessage = async ({ data: { id, language, text, features } }) => {
  try {
    if (!converters.has(language)) {
      converters.set(language, load(language).catch(error => {
        converters.delete(language); // A later click can retry after a transient failure.
        throw error;
      }));
    }
    const convert = await converters.get(language);
    self.postMessage({ id, result: convert(text, features) });
  } catch {
    self.postMessage({ id, error: "Could not prepare Unicode text. Check the connection and try again." });
  }
};
