// Keep Unicode export independent of the live, entirely OpenType preview.
import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

export function buildUnicode(root, outDir) {
  const cwd = join(root, "dart");
  const config = join(cwd, ".dart_tool/package_config.json");
  const dart = args => execFileSync("dart", args, { cwd, stdio: "inherit" });
  if (!existsSync(config)) dart(["pub", "get"]);
  const js = join(outDir, "export-dart.js");
  dart(["compile", "js", "-O2", "--csp", "--no-source-maps", "--packages=" + config,
    "-o", js, join(root, "web/export.dart")]);
  for (const name of ["export.js", "export-worker.js"]) {
    copyFileSync(join(root, "web", name), join(outDir, name));
  }
  for (const name of ["hebrew.cdr", "greek.cdr", "arabic.cdr", "arabic_words.xz"]) {
    copyFileSync(join(cwd, "lib/assets", name), join(outDir, name));
  }

  // Keep the opt-in rule pack separate from the default Dart assets.
  const venv = join(root, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
  const python = process.env.PYTHON || (existsSync(venv) ? venv : process.platform === "win32" ? "python" : "python3");
  execFileSync(python, [join(root, "scripts/export_dart_rules.py"), "--prose-output",
    join(outDir, "prose.cdr")], { stdio: "inherit" });

  // Include notices for the SDK and the actual packages used by dart2js.
  // Never publish the compiler's .deps file (it contains absolute build paths).
  const read = path => readFileSync(path, "utf8").trim();
  const inputs = read(js + ".deps").split(/\r?\n/);
  rmSync(js + ".deps");
  const sdk = inputs.find(url => url.endsWith("/lib/libraries.json"));
  if (!sdk) throw new Error("Cannot locate the Dart SDK license");
  const notices = [
    read(join(root, "LICENSE")),
    read(join(root, "third_party/OFL-scheherazadenew.txt")),
    read(join(root, "third_party/OFL-crisp-prose.txt")),
    read(join(root, "third_party/prose-credits.txt")),
    read(join(root, "third_party/tashkeel-kitab/LICENSE")),
    read(join(root, "third_party/poetry-kitab/LICENSE")),
    read(join(root, "base/OFL-gentiumplus.txt")),
    read(join(root, "base/OFL-notoserifhebrew.txt")),
    read(join(root, "web/export-unicode-license.txt")),
    "Dart SDK\n" + read(new URL("../LICENSE", sdk)),
  ];
  for (const { name, rootUri } of JSON.parse(read(config)).packages) {
    const dir = new URL(rootUri.replace(/\/?$/, "/"), pathToFileURL(config));
    if (!inputs.some(url => url.startsWith(dir.href + "lib/"))) continue;
    const files = readdirSync(dir).filter(file => /^LICEN[SC]E([.-]|$)/i.test(file)).sort();
    if (!files.length) throw new Error("Missing license for " + name);
    notices.push(name + "\n" + files.map(file => read(join(fileURLToPath(dir), file))).join("\n\n"));
  }
  writeFileSync(join(outDir, "export-licenses.txt"), notices.join("\n\n---\n\n") + "\n");
}
