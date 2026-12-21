/**
 * Vendored minimal Commit FM entry point (OthmanAdi/commit-fm, MIT).
 * Keeps assertNoActiveContent as the render boundary.
 */

import { assertNoActiveContent } from "./sanitize.mjs";
import * as vinyl from "./styles/vinyl.mjs";

export function render(state, options = {}) {
  if (!state || typeof state !== "object") {
    throw new TypeError("render(state): state must be an object");
  }
  const svg = vinyl.render(
    {
      user: "",
      theme: "dark",
      note: "",
      noteBy: "",
      live: false,
      rotation: [],
      generatedAt: new Date(0).toISOString(),
      ...state,
      stats: {
        pushesThisWeek: 0,
        privateContributions: 0,
        hourly: new Array(24).fill(0),
        ...(state.stats || {}),
        privateContributions: 0, // strictly public-only
      },
    },
    options,
  );
  assertNoActiveContent(svg);
  return svg;
}
