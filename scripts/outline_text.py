"""Generate static cross-OS SVG display headings with outlined Franklin Gothic Heavy paths.

Produces pure <path> outlines from C:\\Windows\\Fonts\\FRAHV.TTF via fontTools so
GitHub renders identical bold display typography on Windows, macOS, Linux, iOS,
and Android with zero fallback drift and zero external font URLs.

CI (.github/workflows/update-desk.yml) never regenerates or overwrites these static SVGs.
"""

from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

FONT_PATH = Path(r"C:\Windows\Fonts\FRAHV.TTF")
OUT_DIR = Path(__file__).resolve().parent.parent / "assets"

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "ink": "#f1ece2",
        "mid": "#a39a8e",
        "accent": "#d96348",
        "rule": "#2e2923",
    },
    "light": {
        "bg": "#ffffff",
        "ink": "#1b1815",
        "mid": "#635b51",
        "accent": "#a83b26",
        "rule": "#dfd8ca",
    },
}

SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Helvetica Neue',Arial,sans-serif"
MONO = "ui-monospace,'SF Mono','Cascadia Mono',Menlo,Consolas,'Liberation Mono',monospace"


def load_font():
    font = TTFont(str(FONT_PATH))
    cmap = font.getBestCmap()
    glyph_set = font.getGlyphSet()
    hmtx = font["hmtx"]
    upm = font["head"].unitsPerEm
    # Read optional legacy 'kern' table pairs for crisp display spacing.
    kern_pairs = {}
    if "kern" in font:
        for sub in font["kern"].kernTables:
            if getattr(sub, "kernTable", None):
                for (a, b), val in sub.kernTable.items():
                    kern_pairs[(a, b)] = kern_pairs.get((a, b), 0) + val
    return font, cmap, glyph_set, hmtx, upm, kern_pairs


def text_to_paths(text, font_size, tracking=0.0, accent_last_dot=False):
    """Return (ink_d, accent_d, total_width_px, cap_height_px) in baseline-at-0 coordinates."""
    font, cmap, glyph_set, hmtx, upm, kern_pairs = load_font()
    scale = font_size / upm
    cap_height = (getattr(font["OS/2"], "sCapHeight", 0) or 0.67 * upm) * scale

    x = 0.0
    ink_parts = []
    accent_parts = []
    prev_glyph = None

    for i, ch in enumerate(text):
        gname = cmap[ord(ch)]
        if prev_glyph is not None:
            x += kern_pairs.get((prev_glyph, gname), 0) * scale
            x += tracking
        pen = SVGPathPen(glyph_set)
        # Flip Y axis (font Y-up -> SVG Y-down), translate to current x.
        tpen = TransformPen(pen, (scale, 0, 0, -scale, x, 0))
        glyph_set[gname].draw(tpen)
        d = pen.getCommands()
        if d:
            import re
            d = re.sub(r"-?\d+\.\d+", lambda m: f"{float(m.group(0)):.1f}".rstrip("0").rstrip("."), d)
            if accent_last_dot and i == len(text) - 1 and ch == ".":
                accent_parts.append(d)
            else:
                ink_parts.append(d)
        adv = hmtx[gname][0] * scale
        x += adv
        prev_glyph = gname

    return " ".join(ink_parts), " ".join(accent_parts), x, cap_height


def write_nameplate(theme, c):
    # Target visual scale ~72px em (crisp bold presence right beneath 896x480 knot).
    font_size = 74.0
    ink_d, dot_d, total_w, _cap_h = text_to_paths("Husain Saifee.", font_size, tracking=-0.6, accent_last_dot=True)
    x0 = (896.0 - total_w) / 2.0
    baseline_y = 76.0
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="896" height="140" viewBox="0 0 896 140" '
        f'role="img" aria-label="Husain Saifee — India, est. 2024. Things that move, think, or break.">\n'
        f'  <title>Husain Saifee.</title>\n'
        f'  <rect width="896" height="140" fill="{c["bg"]}"/>\n'
        f'  <g transform="translate({x0:.2f},{baseline_y:.2f})">\n'
        f'    <path d="{ink_d}" fill="{c["ink"]}"/>\n'
        f'    <path d="{dot_d}" fill="{c["accent"]}"/>\n'
        f'  </g>\n'
        f'  <text x="448" y="116" text-anchor="middle" font-family="{SANS}" font-size="18" font-weight="500" '
        f'fill="{c["mid"]}">India &#183; est. 2024 &#183; things that move, think, or break</text>\n'
        f'</svg>\n'
    )
    out = OUT_DIR / f"nameplate-{theme}.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"wrote {out.name} ({len(svg.encode('utf-8'))} B)")


def write_section_header(filename_prefix, number, title, hint, theme, c):
    # Target ~28px cap height -> em size ~ 28 / 0.67 ≈ 40px? Let's compute exact from OS/2 sCapHeight!
    font, _, _, _, upm, _ = load_font()
    cap_ratio = (getattr(font["OS/2"], "sCapHeight", 0) or upm * 0.67) / upm
    font_size = 24.0 / cap_ratio  # ~35.8px em => crisp 24px solid cap height!
    ink_d, _, _, cap_h = text_to_paths(title, font_size, tracking=0.4)
    # Baked vertical rhythm: 0..24 top air, 24 hairline rule, 76 baseline, 76..100 bottom air.
    baseline_y = 76.0
    title_x = 34.0
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="896" height="100" viewBox="0 0 896 100" '
        f'role="img" aria-label="{number} {title} — {hint}">\n'
        f'  <title>{number} {title}</title>\n'
        f'  <rect width="896" height="100" fill="{c["bg"]}"/>\n'
        f'  <line x1="0" y1="24" x2="896" y2="24" stroke="{c["rule"]}" stroke-width="1"/>\n'
        f'  <text x="2" y="{baseline_y:.0f}" font-family="{MONO}" font-size="15" font-weight="700" '
        f'letter-spacing="1" fill="{c["accent"]}">{number}</text>\n'
        f'  <g transform="translate({title_x:.2f},{baseline_y:.2f})">\n'
        f'    <path d="{ink_d}" fill="{c["ink"]}"/>\n'
        f'  </g>\n'
        f'  <text x="894" y="{baseline_y - 2:.0f}" text-anchor="end" font-family="{SANS}" '
        f'font-size="15" font-weight="500" fill="{c["mid"]}">{hint}</text>\n'
        f'</svg>\n'
    )
    out = OUT_DIR / f"{filename_prefix}-{theme}.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"wrote {out.name} ({len(svg.encode('utf-8'))} B, cap_h={cap_h:.1f}px)")


def write_divider(theme, c):
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="896" height="48" viewBox="0 0 896 48" '
        f'aria-hidden="true">\n'
        f'  <rect width="896" height="48" fill="{c["bg"]}"/>\n'
        f'  <line x1="0" y1="28" x2="896" y2="28" stroke="{c["rule"]}" stroke-width="1"/>\n'
        f'</svg>\n'
    )
    out = OUT_DIR / f"divider-{theme}.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"wrote {out.name} ({len(svg.encode('utf-8'))} B)")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for theme, c in THEMES.items():
        write_nameplate(theme, c)
        write_section_header(
            "header-push",
            "01",
            "LATEST PUSH",
            "Auto-updates from GitHub &#183; whatever I touched last",
            theme,
            c,
        )
        write_section_header(
            "header-pet",
            "02",
            "COMMIT PET",
            "Commits fill his bowl &#183; skip 5 days and he sulks",
            theme,
            c,
        )
        write_divider(theme, c)


if __name__ == "__main__":
    main()
