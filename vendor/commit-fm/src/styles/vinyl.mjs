/**
 * Vinyl — V3.1 Bold & Crystal-Clear edition (vendored from OthmanAdi/commit-fm, MIT).
 *
 * Customizations vs upstream:
 * - Warm Studio Press palette (espresso #161412 / cotton #f6f2ea, terracotta #d96348 / #a83b26,
 *   tungsten amber #f2b24c / #c47a0e stylus tip) matching Option A's 3D stone knot.
 * - Bold 896x276 scale with larger LP (r=104), thicker bronze tonearm, rounded rx="14" sleeve.
 * - Self-explanatory copy: "LATEST PUSH · AUTO-UPDATED" replaces "NOW PLAYING · SIDE A";
 *   "FOCUS:" replaces cryptic "B/ DEEP CUTS:" (and "ALSO RECENT:" marquee for multi-repo weeks).
 * - Bold cross-OS sans repo title (52px, wt 800) with auto-sizing before truncation.
 * - Clean 2-line whole-word description wrapping (no mid-word cuts).
 * - Static sheen stays outside <g class="cfm-disc">. Public-only (zero +N PRIVATE).
 */

import { svgOpen, svgClose, esc, n, marquee, ago } from "../svg.mjs";
import { measure, fitText, flowRow } from "../measure.mjs";

export const meta = {
  id: "vinyl",
  name: "Vinyl",
  blurb: "Bold auto-updating latest-push record sleeve.",
};

const PALETTE = {
  light: {
    bg: "#f6f2ea",
    edge: "#dfd8ca",
    ink: "#1b1815",
    mid: "#635b51",
    accent: "#a83b26",
    rule: "#dfd8ca",
    disc1: "#2d2925",
    disc2: "#0e0c0a",
    groove: "#4a433d",
    arm: "#4d463e",
    gimbal: "#73685c",
    pivot: "#292520",
    stylus: "#c47a0e",
  },
  dark: {
    bg: "#161412",
    edge: "#2e2923",
    ink: "#f1ece2",
    mid: "#a39a8e",
    accent: "#d96348",
    rule: "#2e2923",
    disc1: "#332f2b",
    disc2: "#0b0a09",
    groove: "#453f39",
    arm: "#4d463e",
    gimbal: "#6d6358",
    pivot: "#292520",
    stylus: "#f2b24c",
  },
};

const SANS = ` font-family="-apple-system,BlinkMacSystemFont,'Segoe UI','Helvetica Neue',Arial,sans-serif"`;
const SERIF = ` font-family="Georgia,'Iowan Old Style','Palatino Linotype','Times New Roman',serif"`;
const MONO = ` font-family="ui-monospace,'SF Mono','Cascadia Mono',Menlo,Consolas,'Liberation Mono',monospace"`;

const FOCUS_TAGS = ["AI", "SYSTEMS", "SPATIAL", "HARDWARE", "AUTOMATION", "PRODUCT"];

function wrapLines(text, maxWidth, fontSize, maxLines = 2, kind = "sans") {
  if (!text) return [];
  const words = text.split(/\s+/).filter(Boolean);
  const lines = [];
  let current = "";
  let i = 0;

  while (i < words.length && lines.length < maxLines) {
    const word = words[i];
    const candidate = current ? `${current} ${word}` : word;
    if (measure(candidate, fontSize, kind, 0) <= maxWidth) {
      current = candidate;
      i++;
    } else if (!current) {
      lines.push(fitText(word, maxWidth, fontSize, kind, 0));
      i++;
    } else {
      lines.push(current);
      current = "";
    }
  }
  if (current) lines.push(current);

  // If words still remain after maxLines, add clean ellipsis on the last line.
  if (i < words.length && lines.length) {
    let last = lines[lines.length - 1];
    const ell = "…";
    while (last && measure(last + ell, fontSize, kind, 0) > maxWidth) {
      const idx = last.lastIndexOf(" ");
      last = idx > 0 ? last.slice(0, idx) : "";
    }
    lines[lines.length - 1] = (last || words[0]).replace(/[ ·,;:\-—]+$/, "") + ell;
  }
  return lines;
}

function fitTitleSize(text, maxWidth, startSize = 52, minSize = 28) {
  let sz = startSize;
  while (sz > minSize && measure(text, sz, "sans-bold", -sz * 0.025) > maxWidth) {
    sz -= 2;
  }
  return sz;
}

export function render(state, opts = {}) {
  const W = opts.width ?? 896;
  const H = opts.height ?? 276;
  const c = PALETTE[state.theme === "dark" ? "dark" : "light"];
  const hasNow = !!(state.now && state.now.name);
  const now = hasNow
    ? { ...state.now, description: (state.now.description || "").replace(/\s+…$/, "…") }
    : { name: "quiet turntable", description: "No public pushes in the last week — drop the needle again soon.", language: "", ageMinutes: 0 };
  const out = [];

  out.push(svgOpen({
    width: W,
    height: H,
    title: `Latest push on GitHub: ${now.name}`,
    label: `Latest push auto-updated from GitHub: ${now.name}. ${now.description || ""}`,
  }));

  out.push(
    `<style>@media (prefers-reduced-motion:reduce){.cfm-disc animateTransform{display:none}}</style>`
  );

  const cx = 144, cy = 138, r = 104;
  out.push(
    `<defs>` +
    `<radialGradient id="cfm-disc" cx="0.38" cy="0.32" r="0.82">` +
    `<stop offset="0" stop-color="${c.disc1}"/>` +
    `<stop offset="0.62" stop-color="#171412"/>` +
    `<stop offset="1" stop-color="${c.disc2}"/>` +
    `</radialGradient>` +
    `<linearGradient id="cfm-sheen" x1="0" y1="0" x2="1" y2="1">` +
    `<stop offset="0" stop-color="#f7eee0" stop-opacity="0.18"/>` +
    `<stop offset="0.45" stop-color="#f7eee0" stop-opacity="0.02"/>` +
    `<stop offset="1" stop-color="#f7eee0" stop-opacity="0.09"/>` +
    `</linearGradient>` +
    `<clipPath id="cfm-discclip"><circle cx="${cx}" cy="${cy}" r="${r}"/></clipPath>` +
    `</defs>`
  );

  // Rounded tactile record sleeve jacket.
  out.push(`<rect width="${W}" height="${H}" rx="14" fill="${c.bg}"/>`);
  out.push(`<rect x="0.5" y="0.5" width="${W - 1}" height="${H - 1}" rx="14" fill="none" stroke="${c.edge}"/>`);

  // Larger LP record & rotating groove/label assembly.
  out.push(`<circle cx="${cx}" cy="${cy}" r="${r}" fill="url(#cfm-disc)"/>`);
  out.push(`<g class="cfm-disc">`);
  out.push(
    `<animateTransform attributeName="transform" type="rotate" ` +
    `from="0 ${cx} ${cy}" to="360 ${cx} ${cy}" dur="5.2s" repeatCount="indefinite"/>`
  );
  out.push(`<g fill="none" stroke="${c.groove}" stroke-width="0.75" opacity="0.55">`);
  for (let rr = 46; rr <= 98; rr += 5) out.push(`<circle cx="${cx}" cy="${cy}" r="${rr}"/>`);
  out.push(`</g>`);
  out.push(`<circle cx="${cx}" cy="${cy}" r="36" fill="${c.accent}"/>`);
  out.push(`<path d="M${cx} ${cy - 28} A28 28 0 0 1 ${cx + 28} ${cy}" fill="none" stroke="${c.bg}" stroke-width="1.3" opacity="0.55"/>`);
  const initial = (now.name || "?").trim().charAt(0).toLowerCase() || "?";
  out.push(`<text x="${cx}" y="${cy + 9.5}" font-size="28" font-weight="700" font-style="italic" fill="${c.bg}" text-anchor="middle"${SERIF}>${esc(initial)}</text>`);
  out.push(`<circle cx="${cx}" cy="${cy}" r="4.2" fill="${c.bg}"/>`);
  out.push(`</g>`);

  // Static specular sheen OUTSIDE the rotating group so light stays physically fixed.
  out.push(`<circle cx="${cx}" cy="${cy}" r="${r}" fill="url(#cfm-sheen)" clip-path="url(#cfm-discclip)"/>`);
  out.push(`<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${c.edge}"/>`);

  // Warm brushed-bronze tonearm with tungsten-amber stylus tip locked on needle endpoint.
  out.push(
    `<g stroke="${c.arm}" fill="${c.arm}">` +
    `<circle cx="264" cy="38" r="11.5" fill="${c.gimbal}"/>` +
    `<circle cx="264" cy="38" r="4.5" fill="${c.pivot}"/>` +
    `<path d="M264 38 L202 110" stroke-width="3.8" stroke-linecap="round"/>` +
    `<g transform="translate(202,110) rotate(-49)">` +
    `<rect x="-6" y="-2.5" width="20" height="11" rx="2" fill="${c.gimbal}"/>` +
    `<path d="M14 3 L19 10" stroke-width="2" stroke-linecap="round"/>` +
    `<circle cx="19" cy="10" r="1.8" fill="${c.stylus}" stroke="none"/>` +
    `</g></g>`
  );

  // Bold editorial right column.
  const tx = 308;
  const RIGHT = W - 36;
  const maxW = RIGHT - tx;
  const eyebrow = state.live ? "BROADCASTING  ·  AUTO-UPDATED" : "LIVE FEED  ·  AUTO-UPDATED";
  out.push(`<circle cx="${tx + 4}" cy="48" r="3.6" fill="${c.accent}"/>`);
  out.push(`<text x="${tx + 15}" y="52" font-size="11.5" font-weight="700" letter-spacing="2.1" fill="${c.mid}"${MONO}>${esc(eyebrow)}</text>`);

  const titleSize = fitTitleSize(now.name, maxW, 52, 28);
  const titleTracking = n(-titleSize * 0.025);
  out.push(
    `<text x="${tx}" y="110" font-size="${titleSize}" font-weight="800" letter-spacing="${titleTracking}" fill="${c.ink}"${SANS}>` +
    `${esc(fitText(now.name, maxW, titleSize, "sans-bold", -titleSize * 0.025))}</text>`
  );

  const rawDesc = (state.live && state.note ? state.note : now.description || "").replace(/\s+…$/, "…");
  const descLines = wrapLines(rawDesc, maxW, 16.5, 2, "sans");
  descLines.forEach((ln, idx) => {
    out.push(
      `<text x="${tx}" y="${142 + idx * 22}" font-size="16.5" font-weight="400" fill="${c.mid}"${SANS}>` +
      `${esc(ln)}</text>`
    );
  });

  const metaY = descLines.length <= 1 ? 182 : 196;
  const items = [];
  if (now.language) items.push({ text: now.language.toUpperCase(), size: 13, kind: "mono", fill: c.accent, letterSpacing: 1.0 });
  if (state.stats.pushesThisWeek) {
    const noun = state.stats.pushesThisWeek === 1 ? "PUSH" : "PUSHES";
    items.push({ text: `${state.stats.pushesThisWeek} ${noun} THIS WEEK`, size: 13, kind: "mono", fill: c.ink, letterSpacing: 1.0 });
  }
  if (hasNow) {
    items.push({ text: `${ago(now.ageMinutes).toUpperCase()} AGO`, size: 13, kind: "mono", fill: c.ink, letterSpacing: 1.0 });
  }
  const withDots = [];
  items.forEach((it, i) => {
    if (i) withDots.push({ text: "·", size: 13, kind: "mono", fill: c.mid, letterSpacing: 1.0 });
    withDots.push(it);
  });
  for (const it of flowRow(withDots, tx, RIGHT, 10)) {
    out.push(`<text x="${n(it.x)}" y="${metaY}" font-size="13" font-weight="700" letter-spacing="1" fill="${it.fill}"${MONO}>${esc(it.text)}</text>`);
  }

  out.push(`<path d="M${tx} 218 H${RIGHT}" stroke="${c.rule}" stroke-width="1"/>`);

  // Bottom strip: ALSO RECENT marquee for multi-repo weeks, FOCUS tags otherwise.
  const queue = (state.rotation || []).map((rr) => rr.name.toUpperCase());
  if (queue.length) {
    const lbl = "ALSO RECENT:";
    const labelW = measure(lbl, 11.5, "mono", 1.2);
    const qx = tx + labelW + 12;
    out.push(`<text x="${tx}" y="250" font-size="11.5" font-weight="700" letter-spacing="1.2" fill="${c.mid}"${MONO}>${lbl}</text>`);
    const plain = queue.join("   ·   ");
    const content = queue
      .map((q, i) => (i ? `<tspan fill="${c.accent}">&#8195;&#183;&#8195;</tspan>` : "") + `<tspan fill="${c.ink}">${esc(q)}</tspan>`)
      .join("");
    out.push(marquee({
      id: "cfm-sideb", x: qx, y: 250, width: RIGHT - qx, height: 24,
      content, plain, size: 12, kind: "mono", attrs: MONO + ` font-weight="600" letter-spacing="1"`,
      letterSpacing: 1, pxPerSecond: 13, gap: 80,
    }));
  } else {
    const tags = FOCUS_TAGS
      .map((t, i) => (i ? `<tspan fill="${c.accent}"> &#183; </tspan>` : "") + `<tspan fill="${c.ink}">${esc(t)}</tspan>`)
      .join("");
    out.push(
      `<text x="${tx}" y="250" font-size="11.5" font-weight="600" letter-spacing="0.8"${MONO}>` +
      `<tspan fill="${c.mid}">FOCUS: </tspan>${tags}</text>`
    );
  }

  out.push(svgClose);
  return out.join("");
}
