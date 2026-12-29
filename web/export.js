// Convert only on request. Normal typing, selection and copy remain plain Unicode.
const pending = new Map();
let worker, idleTimer, nextId = 0;

function reset() {
  clearTimeout(idleTimer);
  worker?.terminate();
  worker = undefined;
  for (const { reject, timer } of pending.values()) {
    clearTimeout(timer);
    reject(new Error("Unicode export did not finish. Try a shorter passage or reload the page."));
  }
  pending.clear();
}

function start() {
  const thread = new Worker(new URL("./export-worker.js", import.meta.url));
  thread.onerror = thread.onmessageerror = reset;
  thread.onmessage = ({ data: { id, result, error } }) => {
    const request = pending.get(id);
    if (!request) return;
    clearTimeout(request.timer);
    pending.delete(id);
    // Release the decoded tables when the reader stops exporting.
    if (!pending.size) idleTimer = setTimeout(reset, 120_000);
    if (error) request.reject(new Error(error));
    else request.resolve(result);
  };
  return thread;
}

/** Return a new string, matching the selected font features (e.g. ["ss01", "ss04"]). */
export async function exportUnicode(language, text, features = []) {
  if (language !== "hebrew" && language !== "greek" && language !== "arabic" && language !== "prose") throw new TypeError("Unknown language");
  const tags = [...features];
  if (!text || tags.includes(language === "greek" ? "ss03" : "ss02")) return text;
  if (text.length > 50_000) throw new RangeError("Export up to 50,000 characters at a time.");
  clearTimeout(idleTimer);
  worker ??= start();
  return new Promise((resolve, reject) => {
    const id = ++nextId;
    worker.postMessage({ id, language, text, features: tags });
    pending.set(id, { resolve, reject, timer: setTimeout(reset, 60_000) });
  });
}

/** Convert Latin-script Arabic (Arabizi) to Arabic script lazily on this device. */
export async function convertLatinArabic(text) {
  if (!text) return text;
  if (text.length > 50_000) throw new RangeError("Convert up to 50,000 characters at a time.");
  clearTimeout(idleTimer);
  worker ??= start();
  return new Promise((resolve, reject) => {
    const id = ++nextId;
    worker.postMessage({ id, language: "latin", text, features: [] });
    pending.set(id, { resolve, reject, timer: setTimeout(reset, 60_000) });
  });
}
