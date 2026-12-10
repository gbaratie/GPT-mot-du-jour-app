import { createHash } from "node:crypto";
import { readdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";

const out = new URL("../out/", import.meta.url);

async function exportFiles(directory = "") {
  const entries = await readdir(new URL(directory, out), { withFileTypes: true });
  const lists = await Promise.all(
    entries.map((entry) => {
      const name = join(directory, entry.name);
      if (entry.isDirectory()) return exportFiles(`${name}/`);
      return entry.isFile() && name !== "sw.js" && !name.endsWith(".map") ? [name] : [];
    }),
  );
  return lists.flat();
}

const template = await readFile(new URL("offline-worker.js", import.meta.url), "utf8");
const files = (await exportFiles()).sort();
if (!files.includes("index.html")) throw new Error("Missing Next.js export homepage.");
const hash = createHash("sha256").update(template);
for (const name of files) {
  hash.update(name);
  hash.update(await readFile(new URL(name.split("/").map(encodeURIComponent).join("/"), out)));
}

const paths = files.map((name) => {
  const urlPath = name.split("/").map(encodeURIComponent).join("/");
  // Request directory indexes via the same trailing-slash URL as GitHub Pages.
  return urlPath === "index.html" ? "./" : urlPath.replace(/\/index\.html$/, "/");
});
const script = `const SHELL_VERSION = ${JSON.stringify(hash.digest("hex").slice(0, 20))};\nconst SHELL_PATHS = ${JSON.stringify(paths)};\n\n${template}`;
await writeFile(new URL("sw.js", out), script);
console.log(`Prepared offline shell: ${paths.length} static files.`);
