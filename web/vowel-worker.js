import init from "./vowel.mjs";

const hash = "9f4d5564611149d8f062fb1580c5e6bda22ef7e105ae34f1e5c9408c1c4b73ae";
let ready;
async function load() {
  const res = await fetch("./arabic-q8_0.gguf");
  if (!res.ok) throw Error("Download failed");
  const data = new Uint8Array(await res.arrayBuffer());
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
  if (Array.from(digest, b => b.toString(16).padStart(2, "0")).join("") !== hash)
    throw Error("Invalid model");
  const engine = await init();
  engine.FS.writeFile("/model.gguf", data);
  try {
    if (!engine._vowel_open()) throw Error("Model could not load");
    return engine;
  } finally { engine.FS.unlink("/model.gguf"); }
}

self.onmessage = async ({data}) => {
  try {
    const engine = await (ready ??= load());
    const output = engine.ccall("vowel_restore", "string", ["string"], [data]);
    if (!output) throw Error("Empty prediction");
    self.postMessage(output);
  } catch {
    self.postMessage(null);
  }
};
