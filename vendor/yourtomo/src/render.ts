// Living Arcade-Desk V3.1 edition of YourTomo's scene renderer (MIT, knowprasad/YourTomo).
//
// Customizations vs upstream:
// - Warm Studio Press PALETTES rewrite (alabaster/espresso fur matching Option A knot,
//   kiln terracotta eyes/collar/brows, studio tungsten amber yarn/tag/fire/moon, muted clay-peach ears).
//   Zero GitHub blue, purple, neon green, or neon pink anywhere.
// - Bigger, bolder 896x268 stage with chunkier PX=7 pixel art and crisp shape-rendering.
// - Unmistakable self-explanatory cues: "EMPTY · 5D" directly above empty stoneware bowl,
//   "Last repo: <repo>" right bubble, and "STATUS: GRUMPY · NO COMMITS IN 5D → EMPTY BOWL · 174 THIS YEAR".
// - Yarn ball stays still in grumpy/hungry/sick states (zero ghost-rolling!).
// - Seamless radial horizon glow, layered cardboard box with peeking tail, prefers-reduced-motion.

import * as sprites from "./sprites.ts";
import { skyPhase } from "./state.ts";

const PX = 7;
const WIDTH = 896, HEIGHT = 268;
const GROUND_Y = 216;
const CAT_Y = GROUND_Y - 16 * PX; // 104
const HOME_X = 68, YARN_X = 432, BOWL_X = 638;
const FIRE_X = 236, CAKE_X = 796;
const CAT_AT_BOWL = 498, CAT_AT_YARN = 308;
const INTRO_S = 7;

type Pal = Record<string, string>;

export const PALETTES: Record<string, Pal> = {
    dark: {
        bg: "#0d1117",
        body: "#ede8de",
        accent: "#d96348",
        pink: "#e89c84",
        ground: "#302b25",
        emptyBowl: "#7d7164",
        text: "#a39a8e",
        heart: "#e05a47",
        lid: "#0d1117",
        yarn: "#f2b24c",
        collar: "#d96348",
        tag: "#f2b24c",
        fire: "#f2b24c",
        ember: "#d96348",
        wood: "#7c5a3c",
        moon: "#f2b24c",
        star: "#ede8de",
        gold: "#f2b24c",
        pumpkin: "#d96348",
        lemon: "#f2b24c",
        shades: "#292520",
        bubble: "#1c1916",
        bubbleEdge: "#352f28",
        boxBack: "#36271a",
        boxFront: "#5e452e",
        boxFlap: "#4d3825",
        boxTape: "#9b7650",
        boxEdge: "#7c5a3c",
        glow: "#d96348",
    },
    light: {
        bg: "#ffffff",
        body: "#26221e",
        accent: "#a83b26",
        pink: "#cf6c53",
        ground: "#dcd5c8",
        emptyBowl: "#7a7065",
        text: "#635b51",
        heart: "#b83227",
        lid: "#ffffff",
        yarn: "#c47a0e",
        collar: "#a83b26",
        tag: "#c47a0e",
        fire: "#d97706",
        ember: "#b83227",
        wood: "#8c6541",
        moon: "#c47a0e",
        star: "#635b51",
        gold: "#b87300",
        pumpkin: "#c45a28",
        lemon: "#d99b1c",
        shades: "#26221e",
        bubble: "#f6f2ea",
        bubbleEdge: "#dfd8ca",
        boxBack: "#b79977",
        boxFront: "#cfb596",
        boxFlap: "#c3a684",
        boxTape: "#9e774f",
        boxEdge: "#8c6541",
        glow: "#c47a0e",
    },
};

const SANS = `-apple-system,BlinkMacSystemFont,'Segoe UI','Helvetica Neue',Arial,sans-serif`;
const MONO = `ui-monospace,'SF Mono','Cascadia Mono',Menlo,Consolas,'Liberation Mono',monospace`;
const STATE_TEMPO: Record<string, number> = { zoomies: 14, content: 32, overheat: 20, release: 20, sick: 44 };

let PAL_CURRENT: Pal = PALETTES.dark;

function esc(s: string): string {
    return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function rects(grid: string[], colors: Record<string, string>, x0: number, y0: number, scale = PX): string[] {
    const out: string[] = [];
    for (let r = 0; r < grid.length; r++) {
        const row = grid[r];
        let c = 0;
        while (c < row.length) {
            const ch = row[c];
            if (ch in colors) {
                const s = c;
                while (c < row.length && row[c] === ch) c++;
                out.push(`<rect shape-rendering="crispEdges" x="${x0 + s * scale}" y="${y0 + r * scale}" width="${(c - s) * scale}" height="${scale}" fill="${colors[ch]}"/>`);
            } else {
                c++;
            }
        }
    }
    return out;
}

function pixels(coords: Array<[number, number]>, color: string, x0: number, y0: number, scale = PX): string[] {
    return coords.map(([cx, cy]) => `<rect shape-rendering="crispEdges" x="${x0 + cx * scale}" y="${y0 + cy * scale}" width="${scale}" height="${scale}" fill="${color}"/>`);
}

function blink(pal: Pal, y0: number): string[] {
    const openR = pixels(sprites.SIT_EYES, pal.accent, 0, y0).join("");
    const lidR = pixels(sprites.SIT_EYES, pal.lid, 0, y0).join("");
    return [
        `<g><animate attributeName="opacity" values="1;0;1" keyTimes="0;0.96;1" calcMode="discrete" dur="4.2s" repeatCount="indefinite"/>${openR}</g>`,
        `<g opacity="0"><animate attributeName="opacity" values="0;1;0" keyTimes="0;0.96;1" calcMode="discrete" dur="4.2s" repeatCount="indefinite"/>${lidR}</g>`,
    ];
}

function tailWag(pal: Pal, y0: number, dur = "1.4s"): string[] {
    const a = pixels(sprites.TAIL_A, pal.body, 0, y0).join("");
    const b = pixels(sprites.TAIL_B, pal.body, 0, y0).join("");
    return [
        `<g><animate attributeName="opacity" values="1;0;1" keyTimes="0;0.5;1" calcMode="discrete" dur="${dur}" repeatCount="indefinite"/>${a}</g>`,
        `<g opacity="0"><animate attributeName="opacity" values="0;1;0" keyTimes="0;0.5;1" calcMode="discrete" dur="${dur}" repeatCount="indefinite"/>${b}</g>`,
    ];
}

function headGroup(state: string, pal: Pal, colors: Record<string, string>, y0: number, masterDur: number, eatWindow?: [number, number], begin = 0): string[] {
    const [h0, h1] = sprites.SIT_HEAD_ROWS;
    const head: string[] = [];
    if (eatWindow) {
        const [w0, w1] = eatWindow;
        const step = (w1 - w0) / 6.0;
        const times = [0.0, w0, w0 + step, w0 + 2 * step, w0 + 3 * step, w0 + 4 * step, w0 + 5 * step, w1, 1.0].map((t) => Math.min(Math.max(t, 0), 1));
        const vals = ["0 0", "0 0", "0 9", "0 0", "0 9", "0 0", "0 9", "0 0", "0 0"];
        const kt = times.map((t) => t.toFixed(3)).join(";");
        head.push(`<g><animateTransform attributeName="transform" type="translate" values="${vals.join(";")}" keyTimes="${kt}" dur="${masterDur}s" begin="${begin}s" repeatCount="indefinite"/>`);
    } else {
        head.push("<g>");
    }
    head.push(...rects(sprites.SIT_FRONT.slice(h0, h1 + 1), colors, 0, y0));
    head.push(...pixels(sprites.SIT_INNER_EARS, PAL_CURRENT.pink, 0, y0));
    head.push(...pixels(sprites.SIT_WHISKERS, pal.body, 0, y0));
    head.push(...blink(pal, y0));
    if (state === "grumpy") head.push(...pixels(sprites.SIT_BROWS, pal.accent, 0, y0));
    head.push("</g>");
    return head;
}

function bodyGroup(pal: Pal, colors: Record<string, string>, y0: number, masterDur: number, batWindow?: [number, number], wag = "1.4s", begin = 0, showTail = true): string[] {
    const [b0, b1] = sprites.SIT_BODY_ROWS;
    const body = rects(sprites.SIT_FRONT.slice(b0, b1 + 1), colors, 0, y0 + b0 * PX);
    body.push(...pixels(sprites.SIT_COLLAR_BAND, PAL_CURRENT.collar, 0, y0));
    body.push(...pixels(sprites.SIT_COLLAR_TAG, PAL_CURRENT.tag, 0, y0));
    if (showTail) body.push(...tailWag(pal, y0, wag));
    if (batWindow) {
        const [w0, w1] = batWindow;
        const mid = (w0 + w1) / 2.0;
        const tucked = pixels(sprites.PAW_TUCKED, pal.body, 0, y0).join("");
        const out = pixels(sprites.PAW_EXTENDED, pal.body, 0, y0).join("");
        const kt = `0;${w0.toFixed(3)};${mid.toFixed(3)};${w1.toFixed(3)};1`;
        body.push(`<g><animate attributeName="opacity" values="1;1;0;0;1" keyTimes="${kt}" calcMode="discrete" dur="${masterDur}s" begin="${begin}s" repeatCount="indefinite"/>${tucked}</g>`);
        body.push(`<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="${kt}" calcMode="discrete" dur="${masterDur}s" begin="${begin}s" repeatCount="indefinite"/>${out}</g>`);
    }
    return body;
}

function hearts(pal: Pal): string[] {
    const out: string[] = [];
    for (const [bx, by, beg] of [[14, -2, "0.4s"], [17, -4, "1.9s"]] as Array<[number, number, string]>) {
        const cells = rects(sprites.HEART, { h: pal.heart }, bx * PX, by * PX, 4).join("");
        out.push(`<g opacity="0"><animateTransform attributeName="transform" type="translate" values="0 0;6 -26" dur="2.6s" begin="${beg}" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.2;0.7;1" dur="2.6s" begin="${beg}" repeatCount="indefinite"/>${cells}</g>`);
    }
    return out;
}

function yarnProp(pal: Pal, masterDur: number, batWindow?: [number, number], begin = 0): string[] {
    const y0 = GROUND_Y - 6 * PX;
    const cells = rects(sprites.YARN, { h: pal.yarn }, 0, y0);
    if (batWindow) {
        const [w0, w1] = batWindow;
        const kt = `0;${w0.toFixed(3)};${(w0 + 0.03).toFixed(3)};${w1.toFixed(3)};${Math.min(w1 + 0.08, 0.99).toFixed(3)};1`;
        const vals = "0 0;0 0;56 -12;56 0;56 0;0 0";
        return [`<g><animateTransform attributeName="transform" type="translate" values="${vals}" keyTimes="${kt}" dur="${masterDur}s" begin="${begin}s" repeatCount="indefinite"/>${cells.join("")}</g>`];
    }
    return cells;
}

// Cozy layered cardboard box sized around PX=7 cat centered at x=128 (cols 2..17 => 72..184).
function cardboardBoxBack(pal: Pal): string[] {
    return [
        `<polygon points="50,180 32,167 112,167 124,180" fill="${pal.boxFlap}" stroke="${pal.boxEdge}" stroke-width="1.6" stroke-linejoin="round"/>`,
        `<polygon points="132,180 144,167 224,167 206,180" fill="${pal.boxFlap}" stroke="${pal.boxEdge}" stroke-width="1.6" stroke-linejoin="round"/>`,
        `<rect x="50" y="180" width="156" height="36" fill="${pal.boxBack}" stroke="${pal.boxEdge}" stroke-width="1.6"/>`,
    ];
}

function cardboardBoxFront(pal: Pal): string[] {
    // Sits cleanly y=189..216 so head, angry brows, whiskers, terracotta collar & amber bell peek over rim!
    return [
        `<rect x="50" y="189" width="156" height="27" rx="1.5" fill="${pal.boxFront}" stroke="${pal.boxEdge}" stroke-width="1.6"/>`,
        `<rect x="121" y="189" width="14" height="27" fill="${pal.boxTape}" opacity="0.58"/>`,
        `<line x1="50" y1="193" x2="206" y2="193" stroke="${pal.boxTape}" stroke-width="1.2" opacity="0.45"/>`,
    ];
}

function parseEmptyAge(caption: string): string {
    const m = /\b(\d+[mhdw])\b/i.exec(caption);
    return m ? m[1].toUpperCase() : "";
}

function props(pal: Pal, state: string, caption: string, masterDur?: number, batWindow?: [number, number], begin = 0): string[] {
    const parts: string[] = [];
    parts.push(...cardboardBoxBack(pal));
    if (masterDur && batWindow) {
        parts.push(`<g transform="translate(${YARN_X},0)">` + yarnProp(pal, masterDur, batWindow, begin).join("") + "</g>");
    } else {
        parts.push(`<g transform="translate(${YARN_X},0)">` + yarnProp(pal, 1, undefined).join("") + "</g>");
    }
    const isEmpty = state === "hungry" || state === "grumpy";
    const bowlColor = isEmpty ? pal.emptyBowl : pal.body;
    parts.push(...rects(sprites.BOWL, { X: bowlColor }, BOWL_X, GROUND_Y - 5 * PX));
    if (isEmpty) {
        const age = parseEmptyAge(caption);
        const tag = age ? `EMPTY · ${age}` : "EMPTY";
        const bx = BOWL_X + 6 * PX; // exact center of 12-col bowl
        parts.push(
            `<text x="${bx}" y="164" text-anchor="middle" font-family="${MONO}" font-size="11.5" font-weight="700" letter-spacing="0.8" fill="${pal.accent}">${esc(tag)}</text>`,
            `<line x1="${bx}" y1="169" x2="${bx}" y2="179" stroke="${pal.accent}" stroke-width="1.5" stroke-linecap="round" opacity="0.75"/>`,
            `<polygon points="${bx - 3.5},177 ${bx + 3.5},177 ${bx},182" fill="${pal.accent}" opacity="0.85"/>`,
        );
    } else {
        parts.push(`<rect shape-rendering="crispEdges" x="${BOWL_X + 4 * PX}" y="${GROUND_Y - 5 * PX}" width="${PX}" height="${PX}" fill="${pal.pink}"/>`);
        parts.push(`<rect shape-rendering="crispEdges" x="${BOWL_X + 6 * PX}" y="${GROUND_Y - 5 * PX}" width="${PX}" height="${PX}" fill="${pal.pink}"/>`);
    }
    return parts;
}

function zzz(pal: Pal): string[] {
    const out: string[] = [];
    for (const [dx, size, beg] of [[0, 14, "0s"], [16, 18, "1s"], [36, 22, "2s"]] as Array<[number, number, string]>) {
        out.push(`<text x="${190 + dx}" y="96" font-family="${MONO}" font-size="${size}" font-weight="700" fill="${pal.accent}" opacity="0">z<animateTransform attributeName="transform" type="translate" values="0 0;8 -28" dur="3s" begin="${beg}" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.25;0.75;1" dur="3s" begin="${beg}" repeatCount="indefinite"/></text>`);
    }
    return out;
}

function sleepingCat(pal: Pal, colors: Record<string, string>, topLang = ""): string[] {
    const y0 = GROUND_Y - 14 * PX;
    const parts = rects(sprites.CURL_BODY, colors, 90, y0);
    for (const [ex, ey] of sprites.CURL_LIDS) {
        parts.push(`<rect shape-rendering="crispEdges" x="${90 + ex * PX}" y="${y0 + ey * PX}" width="${PX}" height="${PX}" fill="${pal.lid}"/>`);
    }
    parts.push(...zzz(pal));
    if (topLang) {
        parts.push(`<text x="240" y="64" font-family="${SANS}" font-style="italic" font-size="14" fill="${pal.text}">dreaming in ${esc(topLang)}</text>`);
    }
    return parts;
}

function sublineFor(state: string): string {
    if (state === "grumpy") return "Pull up a chair. He's mad I haven't committed.";
    if (state === "hungry") return "Pull up a chair — bowl's running low.";
    if (state === "zoomies" || state === "release") return "Pull up a chair — fresh pushes keeping him busy.";
    if (state === "content") return "Pull up a chair. Bowl's full, morale is high.";
    if (state === "sleeping" || state === "hibernating") return "Shh — off the clock for now.";
    return "Pull up a chair · links below.";
}

function welcome(pal: Pal, greeting: string, state: string): string[] {
    const sub = sublineFor(state);
    // Estimate generous pill width for bold 15.5px sans greeting and 13px subtitle.
    const gw = greeting.length * 8.4;
    const sw = sub.length * 6.8;
    const bw = Math.min(480, Math.max(360, Math.ceil(Math.max(gw, sw) + 40)));
    return [
        `<g>`,
        `<rect x="50" y="12" width="${bw}" height="58" rx="12" fill="${pal.bubble}" stroke="${pal.bubbleEdge}" stroke-width="1.2"/>`,
        `<polygon points="116,70 136,70 125,82" fill="${pal.bubble}"/>`,
        `<path d="M116,70 L125,82 L136,70" fill="none" stroke="${pal.bubbleEdge}" stroke-width="1.2"/>`,
        `<line x1="117" y1="70" x2="135" y2="70" stroke="${pal.bubble}" stroke-width="1.8"/>`,
        `<text x="70" y="37" font-family="${SANS}" font-size="15.5" font-weight="700" fill="${pal.body}">${esc(greeting)}</text>`,
        `<text x="70" y="57" font-family="${SANS}" font-size="13" font-weight="500" fill="${pal.text}">${esc(sub)}</text>`,
        `</g>`,
    ];
}

function statusBubble(pal: Pal, hackingOn = "", contact = ""): string[] {
    const label = hackingOn ? `Last repo: ${hackingOn}` : (contact ? `Say hi: ${contact}` : "");
    if (!label) return [];
    const w = Math.ceil(label.length * 8.1 + 44);
    const x = WIDTH - 20 - w;
    return [
        `<g>`,
        `<rect x="${x}" y="20" width="${w}" height="38" rx="12" fill="${pal.bubble}" stroke="${pal.bubbleEdge}" stroke-width="1.2"/>`,
        `<polygon points="${x + 28},58 ${x + 48},58 ${x + 37},70" fill="${pal.bubble}"/>`,
        `<path d="M${x + 28},58 L${x + 37},70 L${x + 48},58" fill="none" stroke="${pal.bubbleEdge}" stroke-width="1.2"/>`,
        `<line x1="${x + 29}" y1="58" x2="${x + 47}" y2="58" stroke="${pal.bubble}" stroke-width="1.8"/>`,
        `<circle cx="${x + 18}" cy="39" r="3.6" fill="${pal.yarn}"/>`,
        `<text x="${x + 30}" y="44" font-family="${SANS}" font-size="14" font-weight="700" fill="${pal.body}">${esc(label)}</text>`,
        `</g>`,
    ];
}

function sky(pal: Pal, phase: string, dark: boolean): string[] {
    const out: string[] = [];
    if (phase === "dawn" || phase === "dusk") {
        const peak = dark ? (phase === "dusk" ? 0.14 : 0.11) : (phase === "dusk" ? 0.10 : 0.08);
        out.push(
            `<defs><radialGradient id="yt-horizon" cx="0.5" cy="1" r="0.62" fx="0.5" fy="1">` +
            `<stop offset="0" stop-color="${pal.glow}" stop-opacity="${peak}"/>` +
            `<stop offset="0.65" stop-color="${pal.glow}" stop-opacity="${(peak * 0.25).toFixed(3)}"/>` +
            `<stop offset="1" stop-color="${pal.glow}" stop-opacity="0"/>` +
            `</radialGradient></defs>`,
            `<rect width="${WIDTH}" height="${GROUND_Y}" fill="url(#yt-horizon)"/>`,
        );
    }
    if (phase === "night") {
        out.push(...rects(sprites.MOON, { m: pal.moon }, 20, 16, 4));
        const spots: Array<[number, number, string]> = [[520, 44, "0s"], [578, 72, "0.7s"], [632, 86, "1.3s"], [468, 92, "0.4s"], [740, 96, "1.7s"], [830, 110, "1s"]];
        for (const [sx, sy, beg] of spots) {
            out.push(`<rect x="${sx}" y="${sy}" width="4" height="4" fill="${pal.star}" opacity="0.75"><animate attributeName="opacity" values="0.85;0.2;0.85" dur="2.6s" begin="${beg}" repeatCount="indefinite"/></rect>`);
        }
    }
    return out;
}

function fireProp(pal: Pal): string[] {
    const y0 = GROUND_Y - 8 * 4;
    const colorsA = { f: pal.ember, F: pal.fire, w: pal.wood };
    const a = rects(sprites.FIRE_A, colorsA, FIRE_X, y0, 4).join("");
    const b = rects(sprites.FIRE_B, colorsA, FIRE_X, y0, 4).join("");
    return [
        `<g><animate attributeName="opacity" values="1;0;1" keyTimes="0;0.5;1" calcMode="discrete" dur="0.7s" repeatCount="indefinite"/>${a}</g>`,
        `<g opacity="0"><animate attributeName="opacity" values="0;1;0" keyTimes="0;0.5;1" calcMode="discrete" dur="0.7s" repeatCount="indefinite"/>${b}</g>`,
        `<rect x="${FIRE_X + 16}" y="${y0 - 8}" width="5" height="5" rx="2" fill="${pal.ground}" opacity="0"><animate attributeName="y" values="${y0 - 8};${y0 - 46}" dur="2s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;0.7;0" keyTimes="0;0.3;1" dur="2s" repeatCount="indefinite"/></rect>`,
    ];
}

function cakeProp(pal: Pal): string[] {
    const y0 = GROUND_Y - 7 * 4;
    const parts = rects(sprites.CAKE, { k: pal.body, p: pal.pink, c: pal.accent }, CAKE_X, y0, 4);
    const [fx, fy] = sprites.CAKE_FLAME[0];
    parts.push(`<rect x="${CAKE_X + fx * 4 - 1}" y="${y0 + fy * 4}" width="6" height="6" fill="${pal.fire}"><animate attributeName="opacity" values="1;0.4;1" dur="0.6s" repeatCount="indefinite"/></rect>`);
    return parts;
}

function confettiProp(pal: Pal): string[] {
    const cols = [pal.accent, pal.pink, pal.heart, pal.tag, pal.yarn, pal.gold];
    const out: string[] = [];
    for (let i = 0; i < 10; i++) {
        const x = 60 + i * 82, beg = (i * 0.35).toFixed(2) + "s", col = cols[i % cols.length];
        out.push(`<rect x="${x}" y="-6" width="6" height="6" fill="${col}" opacity="0"><animate attributeName="y" values="-6;${GROUND_Y - 12}" dur="3.2s" begin="${beg}" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.8;1" dur="3.2s" begin="${beg}" repeatCount="indefinite"/></rect>`);
    }
    return out;
}

function fireworksProp(pal: Pal): string[] {
    const bursts: Array<[number, number, string, string]> = [[180, 48, pal.heart, "0s"], [450, 38, pal.accent, "1.1s"], [720, 56, pal.gold, "2.2s"]];
    const out: string[] = [];
    for (const [bx, by, col, beg] of bursts) {
        const dirs: Array<[number, number]> = [[16, 0], [-16, 0], [0, 16], [0, -16], [12, 12], [-12, -12], [12, -12], [-12, 12]];
        for (const [dx, dy] of dirs) {
            out.push(`<rect x="${bx}" y="${by}" width="4" height="4" fill="${col}"><animateTransform attributeName="transform" type="translate" values="0 0;${dx} ${dy}" dur="1.6s" begin="${beg}" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;0" keyTimes="0;0.25;1" dur="1.6s" begin="${beg}" repeatCount="indefinite"/></rect>`);
        }
    }
    return out;
}

function signProp(pal: Pal): string[] {
    const x = 300, y = GROUND_Y - 30;
    return [
        `<rect x="${x + 22}" y="${y + 16}" width="5" height="24" fill="${pal.wood}"/>`,
        `<rect x="${x}" y="${y}" width="96" height="20" rx="4" fill="${pal.bubble}" stroke="${pal.bubbleEdge}" stroke-width="1"/>`,
        `<text x="${x + 48}" y="${y + 14}" font-family="${MONO}" font-size="10" font-weight="700" fill="${pal.body}" text-anchor="middle">touch grass</text>`,
    ];
}

function routineCat(state: string, pal: Pal, colors: Record<string, string>, weekendShades = false): string[] {
    const dur = STATE_TEMPO[state] ?? 32;
    if (state === "sick") {
        const cat = [`<g transform="translate(${HOME_X},0)">`];
        cat.push(...bodyGroup(pal, colors, CAT_Y, dur, undefined, "2.8s"));
        cat.push(...headGroup(state, pal, colors, CAT_Y, dur));
        cat.push("</g>");
        cat.push(...rects(sprites.THERMOMETER, { w: pal.body, r: pal.heart }, HOME_X + 148, GROUND_Y - 7 * 4, 4));
        return cat;
    }
    if (state === "hungry") {
        const cat = [`<g transform="translate(${CAT_AT_BOWL},0)">`];
        cat.push(...bodyGroup(pal, colors, CAT_Y, dur));
        cat.push(...headGroup(state, pal, colors, CAT_Y, 6.0, [0.1, 0.9]));
        cat.push("</g>");
        return cat;
    }
    if (state === "grumpy") {
        // Centered at x=128 inside the cardboard box (50..206), flush on GROUND_Y=216!
        const cat = [`<g transform="translate(${HOME_X - 10},0)">`];
        cat.push(...bodyGroup(pal, colors, CAT_Y, dur, undefined, "3.2s", 0, false));
        cat.push(...headGroup(state, pal, colors, CAT_Y, dur));
        cat.push("</g>");
        // Tail wagging playfully right beside the box edge (x=206)!
        cat.push(`<g transform="translate(${HOME_X + 10},0)">${tailWag(pal, CAT_Y, "3.2s").join("")}</g>`);
        cat.push(...cardboardBoxFront(pal));
        return cat;
    }
    const kt = "0;0.12;0.35;0.45;0.62;0.82;1";
    const xs = [HOME_X, CAT_AT_BOWL, CAT_AT_BOWL, CAT_AT_YARN, CAT_AT_YARN, HOME_X, HOME_X];
    const vals = xs.map((x) => `${x} 0`).join(";");
    const cat = [`<g transform="translate(${HOME_X},0)"><animateTransform attributeName="transform" type="translate" values="${vals}" keyTimes="${kt}" dur="${dur}s" begin="${INTRO_S}s" repeatCount="indefinite"/>`];
    cat.push(`<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 0" dur="0.7s" repeatCount="indefinite"/>`);
    cat.push(...bodyGroup(pal, colors, CAT_Y, dur, [0.66, 0.78], "1.4s", INTRO_S));
    cat.push(...headGroup(state, pal, colors, CAT_Y, dur, [0.15, 0.33], INTRO_S));
    const wave = pixels(sprites.PAW_WAVE, pal.body, 0, CAT_Y).join("");
    cat.push(`<g opacity="0"><animate attributeName="opacity" values="1;1;0;0;1;1" keyTimes="0;0.12;0.13;0.82;0.83;1" calcMode="discrete" dur="${dur}s" begin="${INTRO_S}s" repeatCount="indefinite"/>` +
        `<g><animate attributeName="opacity" values="1;0;1" calcMode="discrete" dur="0.5s" repeatCount="indefinite"/>${wave}</g></g>`);
    if (weekendShades) cat.push(...pixels(sprites.SHADES, pal.shades, 0, CAT_Y));
    if (state === "content") cat.push(...hearts(pal));
    if (state === "zoomies") {
        [[-48, 36], [-68, 64], [-42, 92]].forEach(([ox, oy], i) => {
            cat.push(`<rect x="${ox}" y="${CAT_Y + oy}" width="${6 * PX}" height="4" fill="${pal.body}" opacity="0.6"><animate attributeName="opacity" values="0.6;0.1;0.6" dur="0.5s" begin="${i * 0.15}s" repeatCount="indefinite"/></rect>`);
        });
    }
    if (state === "overheat") {
        ([[46, "0s"], [66, "0.5s"], [86, "1s"]] as Array<[number, string]>).forEach(([sx, beg]) => {
            cat.push(`<rect x="${sx}" y="${CAT_Y - 12}" width="7" height="7" rx="3" fill="${pal.ground}" opacity="0"><animate attributeName="y" values="${CAT_Y - 12};${CAT_Y - 48}" dur="1.6s" begin="${beg}" repeatCount="indefinite"/><animate attributeName="opacity" values="0;0.9;0" keyTimes="0;0.3;1" dur="1.6s" begin="${beg}" repeatCount="indefinite"/></rect>`);
        });
    }
    cat.push("</g></g>");
    if (state === "release") cat.push(...rects(sprites.TROPHY, { y: pal.gold }, 756, GROUND_Y - 8 * 4, 4));
    return cat;
}

export interface SceneOpts {
    hackingOn?: string;
    streakDays?: number;
    birthday?: boolean;
    hour?: number;
    bodyOverride?: string;
    accent?: string;
    weekend?: boolean;
    topLang?: string;
    seasonal?: string;
    touchGrass?: boolean;
    confetti?: boolean;
    yearTotal?: number;
    labelExtra?: string[];
}

function cleanCaption(state: string, raw: string): string {
    let c = raw.trim();
    const prefix = `${state} - `;
    if (c.toLowerCase().startsWith(prefix.toLowerCase())) {
        c = c.slice(prefix.length).trim();
    }
    return c;
}

function reasonText(state: string, caption: string): string {
    const clean = cleanCaption(state, caption);
    const age = parseEmptyAge(clean);
    if (state === "grumpy") {
        return age ? `NO COMMITS IN ${age} \u2192 EMPTY BOWL` : "NO RECENT COMMITS \u2192 EMPTY BOWL";
    }
    if (state === "hungry") {
        return age ? `NO COMMITS IN ${age} \u2192 BOWL LOW` : "BOWL GETTING LOW";
    }
    if (state === "content") {
        return age ? `FED ${age} AGO` : "BOWL FULL";
    }
    return clean.toUpperCase();
}

export function buildSvg(state: string, caption: string, palette = "dark", greeting = "Good evening — welcome to Husain's desk", contact = "", attribution = false, opts: SceneOpts = {}): string {
    const pal: Pal = { ...PALETTES[palette] };
    PAL_CURRENT = pal;
    if (opts.bodyOverride) pal.body = opts.bodyOverride;
    if (opts.accent && /^#[0-9a-f]{6}$/i.test(opts.accent)) {
        pal.accent = opts.accent;
        pal.collar = opts.accent;
    }
    if (state === "overheat") pal.body = pal.heart;
    const colors = { X: pal.body, p: pal.pink };
    const parts = [
        `<svg xmlns="http://www.w3.org/2000/svg" width="${WIDTH}" height="${HEIGHT}" viewBox="0 0 ${WIDTH} ${HEIGHT}" role="img" aria-label="commit pet: ${esc(state)}">`,
        `<title>commit pet &#8212; ${esc(state)}</title>`,
        `<style>@media (prefers-reduced-motion:reduce){animate,animateTransform{display:none}}</style>`,
        `<rect width="${WIDTH}" height="${HEIGHT}" fill="${pal.bg}"/>`,
        ...sky(pal, skyPhase(opts.hour ?? 12), palette === "dark"),
        `<line x1="0" y1="${GROUND_Y}" x2="${WIDTH}" y2="${GROUND_Y}" stroke="${pal.ground}" stroke-width="2" stroke-dasharray="10 9"/>`,
    ];
    if ((opts.streakDays ?? 0) >= 3) parts.push(...fireProp(pal));
    if (opts.touchGrass) parts.push(...signProp(pal));
    if (opts.birthday) parts.push(...cakeProp(pal));
    if (opts.seasonal === "pumpkin") parts.push(...rects(sprites.PUMPKIN, { o: pal.pumpkin, g: pal.gold }, 240, GROUND_Y - 7 * 4, 4));
    if (opts.seasonal === "nye") parts.push(...fireworksProp(pal));
    const shadesOn = !!opts.weekend && ["content", "zoomies", "release"].includes(state);
    if (opts.weekend && state !== "sleeping" && state !== "hibernating") {
        parts.push(...rects(sprites.LEMONADE, { y: pal.lemon, s: pal.pink }, BOWL_X + 128, GROUND_Y - 6 * 4, 4));
    }
    if (state === "sleeping" || state === "hibernating") {
        parts.push(...sleepingCat(pal, colors, opts.topLang ?? ""));
    } else {
        const dur = STATE_TEMPO[state] ?? 32;
        const intro = state === "content" || state === "zoomies" || state === "release";
        const movesToYarn = intro || state === "overheat";
        parts.push(...props(pal, state, caption, dur, movesToYarn ? [0.66, 0.78] : undefined, intro ? INTRO_S : 0));
        parts.push(...routineCat(state, pal, colors, shadesOn));
        parts.push(...welcome(pal, greeting, state));
        parts.push(...statusBubble(pal, opts.hackingOn ?? "", contact));
    }
    if (opts.confetti) parts.push(...confettiProp(pal));

    const reason = reasonText(state, caption);
    const extras: string[] = [];
    if ((opts.streakDays ?? 0) >= 3) extras.push(`${opts.streakDays}D STREAK`);
    if (opts.birthday) extras.push("GITHUB BIRTHDAY");
    if (opts.labelExtra && opts.labelExtra.length) {
        extras.push(...opts.labelExtra.map((e) => e.toUpperCase()));
    }
    const tail = extras.length ? ` &#183; ${esc(extras.join(" · "))}` : "";
    const attr = attribution ? ` &#183; YOURTOMO BY PRSDX` : "";
    parts.push(
        `<text x="16" y="${HEIGHT - 16}" font-family="${MONO}" font-size="13.5" font-weight="600" letter-spacing="0.4">` +
        `<tspan fill="${pal.text}">STATUS: </tspan>` +
        `<tspan fill="${pal.accent}" font-weight="700">${esc(state.toUpperCase())}</tspan>` +
        `<tspan fill="${pal.text}"> &#183; ${esc(reason)}${tail}${attr}</tspan>` +
        `</text>`
    );
    parts.push("</svg>");
    return parts.join("\n");
}
