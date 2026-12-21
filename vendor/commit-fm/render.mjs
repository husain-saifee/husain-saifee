/**
 * Standalone public-only vinyl renderer for the Living Arcade-Desk.
 * Usage: node vendor/commit-fm/render.mjs [--user husain-saifee] [--out ../../assets] [--fixture state.json]
 *
 * Exits 0 without clobbering existing SVGs if GitHub API is unreachable or rate-limited.
 */

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { collect } from "./src/collect.mjs";
import { buildState } from "./src/state.mjs";
import { render } from "./src/index.mjs";

function arg(name, fallback) {
  const idx = process.argv.indexOf(`--${name}`);
  return idx >= 0 && process.argv[idx + 1] ? process.argv[idx + 1] : fallback;
}

const user = arg("user", process.env.DESK_USER || "husain-saifee");
const outDir = resolve(arg("out", process.env.DESK_OUT_DIR || "assets"));
const fixturePath = arg("fixture", "");

async function main() {
  let derived;
  if (fixturePath) {
    derived = JSON.parse(readFileSync(resolve(fixturePath), "utf8"));
  } else {
    const token = process.env.GITHUB_TOKEN || undefined;
    const result = await collect({ user, token });
    if ("failed" in result) {
      console.error("commit-fm: collect failed; leaving existing vinyl SVGs untouched.");
      return;
    }
    if ("notModified" in result) {
      console.log("commit-fm: not modified.");
      return;
    }
    derived = result;
  }

  mkdirSync(outDir, { recursive: true });
  for (const theme of ["dark", "light"]) {
    const state = await buildState({
      config: { user, style: "vinyl", theme },
      derived,
    });
    const svg = render(state, { width: 896, height: 276 });
    const file = join(outDir, `vinyl-${theme}.svg`);
    writeFileSync(file, svg, "utf8");
    console.log(`wrote ${file} (${Buffer.byteLength(svg, "utf8")} bytes)`);
  }
}

main();
