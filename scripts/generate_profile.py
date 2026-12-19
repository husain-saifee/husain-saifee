#!/usr/bin/env python3
"""Generate Vectrex ice-phosphor animated SVG assets for husain-saifee's profile README.

Zero external dependencies (Python stdlib only). Produces:
  - assets/scope-hero.svg  : Frameless glass oscilloscope with spinning 3D trefoil torus
                             knot, depth-cued dual-pass phosphor bloom, crisp Bayer-4x4
                             halftone floor reflection, orbiting beacons, and live telemetry.
  - assets/os-desktop.svg  : Matching 90s wireframe OS desktop strip with minimal
                             evergreen skill windows and CRT animation polish.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
CACHE_PATH = ROOT / "assets" / ".stats-cache.json"

USERNAME = os.environ.get("PROFILE_USERNAME", "husain-saifee")
DISPLAY_NAME = "HUSAIN SAIFEE"
LOCATION_TAG = "INDIA"
START_DATE = dt.date(2024, 8, 4)

# 6 evergreen sectors (cryptic, minimal tags — arranged in balanced left/right flank columns)
LEFT_SECTORS = [
    ("01", "AI"),
    ("02", "SYSTEMS"),
    ("03", "SPATIAL"),
]
RIGHT_SECTORS = [
    ("04", "HARDWARE"),
    ("05", "AUTOMATION"),
    ("06", "PRODUCT"),
]

CAPABILITIES = [
    ("AI / ML", 9),
    ("SYSTEMS", 9),
    ("SPATIAL / 3D", 8),
    ("HARDWARE", 7),
    ("AUTOMATION", 8),
    ("PRODUCT", 9),
]

INTERESTS = [
    "APPLIED AI",
    "AUTOMATION",
    "SPATIAL & XR",
    "EMBEDDED IOT",
    "CALM SOFTWARE",
    "BUILD IN PUBLIC",
]

FALLBACK_STATS: dict[str, Any] = {
    "public_repos": 14,
    "commits": 154,
    "prs": 5,
    "contributions": 173,
    "languages": [
        {"code": "PY", "name": "Python", "pct": 38.0},
        {"code": "JS", "name": "JavaScript", "pct": 21.3},
        {"code": "NB", "name": "Jupyter Notebook", "pct": 15.4},
        {"code": "C#", "name": "C#", "pct": 11.7},
        {"code": "ETC", "name": "Other", "pct": 13.6},
    ],
    "updated_at": "2026-12-19",
}

LANG_CODES = {
    "Python": "PY",
    "JavaScript": "JS",
    "TypeScript": "TS",
    "Jupyter Notebook": "NB",
    "C#": "C#",
    "C++": "C++",
    "C": "C",
    "CSS": "CSS",
    "HTML": "HTML",
    "Java": "JV",
    "Go": "GO",
    "Rust": "RS",
    "Shell": "SH",
    "PowerShell": "PS",
    "ShaderLab": "GL",
}

# Classic 4x4 Bayer ordered dither matrix normalized to [0, 1)
BAYER_4X4 = [
    [0 / 16, 8 / 16, 2 / 16, 10 / 16],
    [12 / 16, 4 / 16, 14 / 16, 6 / 16],
    [3 / 16, 11 / 16, 1 / 16, 9 / 16],
    [15 / 16, 7 / 16, 13 / 16, 5 / 16],
]

# ---------------------------------------------------------------------------
# Data fetching (GitHub GraphQL with safe cache/fallback)
# ---------------------------------------------------------------------------

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER) {
      totalCount
      nodes {
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar {
        totalContributions
      }
    }
  }
}
"""


def _summarize_languages(repo_nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    totals: dict[str, int] = {}
    for node in repo_nodes:
        for edge in node.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            size = int(edge["size"])
            totals[name] = totals.get(name, 0) + size

    grand = sum(totals.values())
    if grand <= 0:
        return FALLBACK_STATS["languages"]

    ordered = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    top = ordered[:4]
    other_bytes = sum(sz for _, sz in ordered[4:])

    result: list[dict[str, Any]] = []
    for name, sz in top:
        code = LANG_CODES.get(name, name[:3].upper())
        result.append({"code": code, "name": name, "pct": round(100.0 * sz / grand, 1)})
    if other_bytes > 0:
        result.append(
            {"code": "ETC", "name": "Other", "pct": round(100.0 * other_bytes / grand, 1)}
        )
    return result


def load_stats() -> dict[str, Any]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        payload = json.dumps(
            {"query": GRAPHQL_QUERY, "variables": {"login": USERNAME}}
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "husain-saifee-profile-generator",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            user = body.get("data", {}).get("user")
            if user:
                repos = user["repositories"]
                contrib = user["contributionsCollection"]
                stats = {
                    "public_repos": int(repos["totalCount"]),
                    "commits": int(contrib["totalCommitContributions"]),
                    "prs": int(contrib["totalPullRequestContributions"]),
                    "contributions": int(contrib["contributionCalendar"]["totalContributions"]),
                    "languages": _summarize_languages(repos["nodes"]),
                    "updated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
                }
                CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
                CACHE_PATH.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
                return stats
            print("Warning: GraphQL response missing user field", file=sys.stderr)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError) as exc:
            print(f"Warning: GitHub API fetch failed ({exc}); using cache/fallback", file=sys.stderr)

    if CACHE_PATH.exists():
        try:
            return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return FALLBACK_STATS


def format_uptime(start: dt.date) -> str:
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()
    months = (today.year - start.year) * 12 + (today.month - start.month)
    if today.day < start.day:
        months -= 1
    months = max(0, months)
    years, rem = divmod(months, 12)
    return f"{years}Y {rem}M"


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


# ---------------------------------------------------------------------------
# 3D math utilities (zero dependencies)
# ---------------------------------------------------------------------------

Vec3 = tuple[float, float, float]


def v_add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_mul(a: Vec3, s: float) -> Vec3:
    return (a[0] * s, a[1] * s, a[2] * s)


def v_dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_norm(a: Vec3) -> Vec3:
    length = math.sqrt(v_dot(a, a))
    if length < 1e-12:
        return (0.0, 0.0, 1.0)
    return (a[0] / length, a[1] / length, a[2] / length)


def rot_y(v: Vec3, angle: float) -> Vec3:
    c, s = math.cos(angle), math.sin(angle)
    return (v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c)


def rot_x(v: Vec3, angle: float) -> Vec3:
    c, s = math.cos(angle), math.sin(angle)
    return (v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c)


def rot_z(v: Vec3, angle: float) -> Vec3:
    c, s = math.cos(angle), math.sin(angle)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2])


def knot_point(
    t: float,
    p: int = 2,
    q: int = 3,
    r_major: float = 2.18,
    r_amp: float = 0.86,
    y_amp: float = 0.92,
) -> Vec3:
    """Balanced (2,3) trefoil torus knot in XZ plane; Y-axis has exact 3-fold symmetry."""
    r = r_major + r_amp * math.cos(q * t)
    x = r * math.cos(p * t)
    z = r * math.sin(p * t)
    y = -y_amp * math.sin(q * t)
    return (x, y, z)


def build_knot_frames(u_steps: int, p: int = 2, q: int = 3) -> list[tuple[Vec3, Vec3, Vec3, Vec3]]:
    """Return (center, T, N, B) with closed rotation-minimizing framing (no seam kink)."""
    eps = 1e-4
    centers: list[Vec3] = []
    tangents: list[Vec3] = []
    for i in range(u_steps):
        t = 2.0 * math.pi * i / u_steps
        c = knot_point(t, p, q)
        c_p = knot_point(t + eps, p, q)
        c_m = knot_point(t - eps, p, q)
        centers.append(c)
        tangents.append(v_norm(v_sub(c_p, c_m)))

    ref: Vec3 = (0.0, 1.0, 0.0) if abs(tangents[0][1]) < 0.85 else (1.0, 0.0, 0.0)
    N = v_norm(v_sub(ref, v_mul(tangents[0], v_dot(ref, tangents[0]))))
    normals: list[Vec3] = [N]
    binormals: list[Vec3] = [v_norm(v_cross(tangents[0], N))]

    for i in range(1, u_steps):
        T_curr = tangents[i]
        N_next = v_sub(normals[-1], v_mul(T_curr, v_dot(normals[-1], T_curr)))
        if v_dot(N_next, N_next) < 1e-8:
            alt = v_cross(tangents[i - 1], T_curr)
            N_next = alt if v_dot(alt, alt) > 1e-8 else binormals[-1]
        N_next = v_norm(N_next)
        normals.append(N_next)
        binormals.append(v_norm(v_cross(T_curr, N_next)))

    # Close holonomy mismatch smoothly around the full loop
    N_close = v_norm(v_sub(normals[-1], v_mul(tangents[0], v_dot(normals[-1], tangents[0]))))
    err = math.atan2(v_dot(binormals[0], N_close), v_dot(normals[0], N_close))

    result: list[tuple[Vec3, Vec3, Vec3, Vec3]] = []
    for i in range(u_steps):
        corr = -err * (i / u_steps)
        cc, ss = math.cos(corr), math.sin(corr)
        Ni = v_add(v_mul(normals[i], cc), v_mul(binormals[i], ss))
        Bi = v_norm(v_cross(tangents[i], Ni))
        result.append((centers[i], tangents[i], Ni, Bi))
    return result


def build_shadow_dots(
    pts_3d: list[Vec3],
    cx: float,
    cy: float,
    cam_dist: float,
    fov: float,
    pitch: float,
    floor_y: float = -2.45,
    grid_w: int = 52,
    grid_h: int = 24,
    span_x: float = 3.85,
    span_z: float = 3.85,
) -> tuple[str, str]:
    """Return (soft_d, bright_d) Bayer-4x4 ordered-dither trefoil projection on floor plane."""
    acc = [[0.0] * grid_w for _ in range(grid_h)]
    # Overhead key light casts crisp trefoil silhouette onto floor beneath knot
    for (x, y, z) in pts_3d:
        h_above = max(0.0, y - floor_y)
        sx = x * 1.02 - 0.04 * h_above
        sz = z * 1.02 - 0.04 * h_above
        gx = (sx / (span_x * 2.0) + 0.5) * grid_w
        gz = (sz / (span_z * 2.0) + 0.5) * grid_h
        igx, igz = int(gx), int(gz)
        strength = max(0.45, 1.0 - max(0.0, h_above - 1.0) * 0.09)
        for dz in (-1, 0, 1):
            rz = igz + dz
            if 0 <= rz < grid_h:
                for dx in (-1, 0, 1):
                    rx = igx + dx
                    if 0 <= rx < grid_w:
                        dist2 = (rx + 0.5 - gx) ** 2 + (rz + 0.5 - gz) ** 2
                        if dist2 < 1.85:
                            val = strength * math.exp(-dist2 * 1.25)
                            if val > acc[rz][rx]:
                                acc[rz][rx] = val

    soft_parts: list[str] = []
    bright_parts: list[str] = []
    for rz in range(grid_h):
        for rx in range(grid_w):
            val = acc[rz][rx]
            if val < 0.14:
                continue
            threshold = BAYER_4X4[rz & 3][rx & 3]
            if val * 0.96 <= threshold:
                continue
            wx = ((rx + 0.5) / grid_w - 0.5) * (span_x * 2.0)
            wz = ((rz + 0.5) / grid_h - 0.5) * (span_z * 2.0)
            vx, vy, vz = rot_x((wx, floor_y, wz), pitch)
            denom = cam_dist - vz
            if denom <= 0.5:
                continue
            scale = fov / denom
            px = cx + vx * scale
            py = cy - vy * scale
            if val > 0.66:
                s = 2.6
                bright_parts.append(f"M{px - 1.3:.0f},{py - 1.3:.0f}h{s}v{s}h-{s}z")
            else:
                s = 1.8
                soft_parts.append(f"M{px - 0.9:.0f},{py - 0.9:.0f}h{s}v{s}h-{s}z")
    return "".join(soft_parts), "".join(bright_parts)


def build_floor_grid(cx: float, cy: float, cam_dist: float, fov: float, pitch: float, floor_y: float = -2.45) -> str:
    """Crisp Vectrex perspective grid plane beneath the hovering sculpture."""
    extent = 4.25
    steps = 10
    parts: list[str] = []

    def proj(wx: float, wz: float) -> tuple[float, float]:
        vx, vy, vz = rot_x((wx, floor_y, wz), pitch)
        scale = fov / (cam_dist - vz)
        return cx + vx * scale, cy - vy * scale

    for i in range(steps + 1):
        u = -extent + 2.0 * extent * i / steps
        x0, y0 = proj(u, -extent)
        x1, y1 = proj(u, extent)
        parts.append(f"M{x0:.1f},{y0:.1f}L{x1:.1f},{y1:.1f}")
        x2, y2 = proj(-extent, u)
        x3, y3 = proj(extent, u)
        parts.append(f"M{x2:.1f},{y2:.1f}L{x3:.1f},{y3:.1f}")
    return "".join(parts)


def _append_bucket_polylines(
    buckets: list[list[str]],
    bloom_parts: list[str],
    segs: list[tuple[int, float, float, float, float, bool]],
) -> None:
    """Merge consecutive segments in the same bucket into compact M..L..L.. polylines."""
    prev_b = -1
    prev_x = -9999.0
    prev_y = -9999.0
    for b, x0, y0, x1, y1, add_bloom in segs:
        if b == prev_b and abs(x0 - prev_x) < 0.01 and abs(y0 - prev_y) < 0.01:
            buckets[b].append(f"L{x1:.0f},{y1:.0f}")
        else:
            buckets[b].append(f"M{x0:.0f},{y0:.0f}L{x1:.0f},{y1:.0f}")
        if add_bloom:
            bloom_parts.append(f"M{x0:.0f},{y0:.0f}L{x1:.0f},{y1:.0f}")
        prev_b, prev_x, prev_y = b, x1, y1


def generate_scope_hero(stats: dict[str, Any]) -> str:
    w, h = 1100, 620
    cx, cy = 550.0, 260.0
    cam_dist = 10.6
    fov = 665.0
    pitch = 0.66  # ~38 deg elevated angle keeps all 3 trefoil lobes wide open!
    floor_y = -2.45

    n_frames = 36          # 36 frames across 120-deg trefoil symmetry = 3.33 deg/step
    frame_dur = 0.095      # 3.42s per 120-deg cycle (10.26s full 360-deg spin)
    total_dur = n_frames * frame_dur

    u_smooth = 96          # smooth curve resolution around the trefoil loop
    ring_stride = 3        # 32 crisp circular cross-sectional rings
    k_sides = 10           # smooth decagonal rings (round & sculptural!)
    v_rails = 6            # 6 continuous helical longitudinal rails
    tube_r = 0.44          # sculpted negative space between interlacing lobes

    knot_frames = build_knot_frames(u_smooth, p=2, q=3)
    light_dir = v_norm((-0.34, 0.72, 0.60))

    # Static tilted orbital guide rings (back/front split)
    orbit_defs = [
        (3.85, 0.16, -0.34, 0.0),
        (4.20, -0.22, 0.36, 1.05),
    ]
    orbit_back_paths: list[str] = []
    orbit_front_paths: list[str] = []
    for rad, tx, tz, _ in orbit_defs:
        seg_back: list[str] = []
        seg_front: list[str] = []
        samples = 96
        prev = None
        for s in range(samples + 1):
            ang = 2.0 * math.pi * s / samples
            pt = rot_x(rot_z((rad * math.cos(ang), 0.0, rad * math.sin(ang)), tz), tx)
            pt = rot_x(pt, pitch)
            denom = cam_dist - pt[2]
            px = cx + pt[0] * (fov / denom)
            py = cy - pt[1] * (fov / denom)
            if prev is not None:
                seg = f"M{prev[0]:.1f},{prev[1]:.1f}L{px:.1f},{py:.1f}"
                if (prev[2] + pt[2]) * 0.5 < 0.0:
                    seg_back.append(seg)
                else:
                    seg_front.append(seg)
            prev = (px, py, pt[2])
        orbit_back_paths.append("".join(seg_back))
        orbit_front_paths.append("".join(seg_front))

    # Balanced left/right flank discipline columns (ZERO collision with header, knot, or floor grid!)
    sector_svg: list[str] = []
    flank_y = [178, 286, 394]
    for i, (num, label) in enumerate(LEFT_SECTORS):
        sy = flank_y[i]
        delay = -total_dur + i * (total_dur / 6.0)
        sector_svg.append(
            f'<g class="sector" style="animation-delay:{delay:.2f}s">'
            f'<line x1="176" y1="{sy}" x2="210" y2="{sy}" stroke="#7de8ff" stroke-opacity="0.48" stroke-width="1"/>'
            f'<circle cx="176" cy="{sy}" r="2.6" fill="#050a14" stroke="#b8f3ff" stroke-width="1.2"/>'
            f'<text x="162" y="{sy+4}" text-anchor="end" class="tag">'
            f'<tspan class="tag-idx">{num}</tspan> {esc(label)}</text>'
            f'</g>'
        )
    for i, (num, label) in enumerate(RIGHT_SECTORS):
        sy = flank_y[i]
        delay = -total_dur + (i + 3) * (total_dur / 6.0)
        sector_svg.append(
            f'<g class="sector" style="animation-delay:{delay:.2f}s">'
            f'<line x1="890" y1="{sy}" x2="924" y2="{sy}" stroke="#7de8ff" stroke-opacity="0.48" stroke-width="1"/>'
            f'<circle cx="924" cy="{sy}" r="2.6" fill="#050a14" stroke="#b8f3ff" stroke-width="1.2"/>'
            f'<text x="938" y="{sy+4}" text-anchor="start" class="tag">'
            f'<tspan class="tag-idx">{num}</tspan> {esc(label)}</text>'
            f'</g>'
        )

    # Precompute all frames
    frame_groups_svg: list[str] = []
    for f_idx in range(n_frames):
        frac = f_idx / n_frames
        yaw = frac * (2.0 * math.pi / 3.0)
        v_twist = frac * (2.0 * math.pi / v_rails)
        bob = math.sin(frac * 2.0 * math.pi) * 0.06

        # 4 luminance/depth buckets: 0=far ghost, 1=mid, 2=near crisp, 3=specular white-cyan
        buckets: list[list[str]] = [[], [], [], []]
        bloom_parts: list[str] = []
        shadow_pts: list[Vec3] = []

        def xform(pt: Vec3) -> tuple[Vec3, float, float]:
            wp = rot_y(pt, yaw)
            wp = (wp[0], wp[1] + bob, wp[2])
            cp = rot_x(wp, pitch)
            scale = fov / (cam_dist - cp[2])
            return cp, cx + cp[0] * scale, cy - cp[1] * scale

        # Subtle depth-sorted center spine gives extra volumetric readability
        spine_segs: list[tuple[int, float, float, float, float, bool]] = []
        spine_pts = [xform(knot_frames[u][0]) for u in range(0, u_smooth, 2)]
        for idx_s in range(len(spine_pts)):
            cp0, x0, y0 = spine_pts[idx_s]
            cp1, x1, y1 = spine_pts[(idx_s + 1) % len(spine_pts)]
            zm = 0.5 * (cp0[2] + cp1[2])
            # Spine only peeks softly as a far/mid axis guide
            spine_segs.append((0, x0, y0, x1, y1, zm > 0.6))

        # 1) Cross-sectional rings (stronger depth contrast so foreground cleanly overlaps background!)
        for u in range(0, u_smooth, ring_stride):
            c, _, N, B = knot_frames[u]
            ring_data: list[tuple[Vec3, Vec3, float, float]] = []
            for k in range(k_sides):
                phi = 2.0 * math.pi * k / k_sides + v_twist
                n_dir = v_add(v_mul(N, math.cos(phi)), v_mul(B, math.sin(phi)))
                pt = v_add(c, v_mul(n_dir, tube_r))
                wp = rot_y(pt, yaw)
                wp = (wp[0], wp[1] + bob, wp[2])
                if k % 2 == 0:
                    shadow_pts.append(wp)
                n_world = rot_x(rot_y(n_dir, yaw), pitch)
                cp = rot_x(wp, pitch)
                scale = fov / (cam_dist - cp[2])
                ring_data.append((cp, n_world, cx + cp[0] * scale, cy - cp[1] * scale))

            ring_segs: list[tuple[int, float, float, float, float, bool]] = []
            for k in range(k_sides):
                cp0, n0, x0, y0 = ring_data[k]
                cp1, n1, x1, y1 = ring_data[(k + 1) % k_sides]
                zm = 0.5 * (cp0[2] + cp1[2])
                nm = v_norm(v_add(n0, n1))
                facing = max(0.0, nm[2])
                lit = max(0.0, v_dot(nm, light_dir))
                depth_t = max(0.0, min(1.0, (zm + 3.0) / 6.0))
                score = depth_t * 0.66 + facing * 0.20 + lit * 0.22
                # Back-facing far edges stay muted in bucket 0 for crystal-clear 3D overlap!
                if nm[2] < -0.25 and zm < 0.0:
                    b = 0
                elif score < 0.40:
                    b = 0
                elif score < 0.62:
                    b = 1
                elif score < 0.84:
                    b = 2
                else:
                    b = 3
                ring_segs.append((b, x0, y0, x1, y1, b == 3))
            _append_bucket_polylines(buckets, bloom_parts, ring_segs)

        # 2) Continuous spiraling longitudinal rails (define the sleek liquid trefoil contours!)
        for r_idx in range(v_rails):
            phi = 2.0 * math.pi * r_idx / v_rails + v_twist
            pts: list[tuple[Vec3, Vec3, float, float]] = []
            for u in range(u_smooth):
                c, _, N, B = knot_frames[u]
                n_dir = v_add(v_mul(N, math.cos(phi)), v_mul(B, math.sin(phi)))
                pt = v_add(c, v_mul(n_dir, tube_r))
                cp, px, py = xform(pt)
                n_world = rot_x(rot_y(n_dir, yaw), pitch)
                pts.append((cp, n_world, px, py))
                if r_idx % 2 == 0 and u % 3 == 0:
                    wp = rot_y(pt, yaw)
                    shadow_pts.append((wp[0], wp[1] + bob, wp[2]))

            rail_segs: list[tuple[int, float, float, float, float, bool]] = []
            for u in range(u_smooth):
                cp0, n0, x0, y0 = pts[u]
                cp1, n1, x1, y1 = pts[(u + 1) % u_smooth]
                zm = 0.5 * (cp0[2] + cp1[2])
                nm = v_norm(v_add(n0, n1))
                lit = max(0.0, v_dot(nm, light_dir))
                depth_t = max(0.0, min(1.0, (zm + 3.0) / 6.0))
                score = depth_t * 0.72 + lit * 0.24 + 0.08
                if nm[2] < -0.35 and zm < -0.2:
                    b = 0
                elif score < 0.39:
                    b = 0
                elif score < 0.59:
                    b = 1
                elif score < 0.80:
                    b = 2
                else:
                    b = 3
                rail_segs.append((b, x0, y0, x1, y1, b >= 2))
            _append_bucket_polylines(buckets, bloom_parts, rail_segs)

        # 3) Orbiting energy beacons (3 per ring => exact 120-deg seamless symmetry)
        beacons_back: list[str] = []
        beacons_front: list[str] = []
        for ring_i, (rad, tx, tz, phase0) in enumerate(orbit_defs):
            direction = 1.0 if ring_i == 0 else -1.0
            for b in range(3):
                ang = phase0 + (b * 2.0 * math.pi / 3.0) + direction * frac * (2.0 * math.pi / 3.0)
                pt = rot_x(rot_z((rad * math.cos(ang), 0.0, rad * math.sin(ang)), tz), tx)
                cp = rot_x(pt, pitch)
                scale = fov / (cam_dist - cp[2])
                bx = cx + cp[0] * scale
                by = cy - cp[1] * scale
                tail_ang = ang - direction * 0.16
                tpt = rot_x(rot_z((rad * math.cos(tail_ang), 0.0, rad * math.sin(tail_ang)), tz), tx)
                tcp = rot_x(tpt, pitch)
                tscale = fov / (cam_dist - tcp[2])
                txp = cx + tcp[0] * tscale
                typ = cy - tcp[1] * tscale
                if cp[2] < 0.0:
                    beacons_back.append(
                        f'<line x1="{txp:.1f}" y1="{typ:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="#48a8c4" stroke-width="1.2" stroke-opacity="0.38"/>'
                        f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="2.2" fill="#5cc2dc" fill-opacity="0.52"/>'
                    )
                else:
                    beacons_front.append(
                        f'<line x1="{txp:.1f}" y1="{typ:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="#c2f6ff" stroke-width="1.9" stroke-opacity="0.8"/>'
                        f'<polygon points="{bx:.1f},{by-4.8:.1f} {bx+4.8:.1f},{by:.1f} {bx:.1f},{by+4.8:.1f} {bx-4.8:.1f},{by:.1f}" fill="#f2ffff" filter="url(#glow-soft)"/>'
                        f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="8" fill="none" stroke="#b8f3ff" stroke-width="0.85" stroke-opacity="0.48"/>'
                    )

        # 4) Crisp projected Bayer-4x4 ordered-dither floor reflection
        sh_soft, sh_bright = build_shadow_dots(shadow_pts, cx, cy, cam_dist, fov, pitch=pitch, floor_y=floor_y)

        # Optional faint axis spine dots omitted from clutter — pure sculpted volume!
        _ = spine_segs

        delay = 0.0 if f_idx == 0 else -(total_dur - f_idx * frame_dur)
        frame_groups_svg.append(
            f'<g class="fr" style="animation-delay:{delay:.3f}s">'
            f'<path d="{sh_soft}" fill="#3bb6d6" fill-opacity="0.52"/>'
            f'<path d="{sh_bright}" fill="#9beeff" fill-opacity="0.72"/>'
            f'{"".join(beacons_back)}'
            f'<path d="{"".join(buckets[0])}" fill="none" stroke="#113c52" stroke-width="0.75" stroke-opacity="0.28"/>'
            f'<path d="{"".join(buckets[1])}" fill="none" stroke="#2d8ca8" stroke-width="1.05" stroke-opacity="0.60"/>'
            f'<path d="{"".join(bloom_parts)}" fill="none" stroke="#5edaf8" stroke-width="3.8" stroke-opacity="0.28" filter="url(#glow-bloom)"/>'
            f'<path d="{"".join(buckets[2])}" fill="none" stroke="#85e5fa" stroke-width="1.4" stroke-opacity="0.90"/>'
            f'<path d="{"".join(buckets[3])}" fill="none" stroke="#f2ffff" stroke-width="1.85" stroke-opacity="1"/>'
            f'{"".join(beacons_front)}'
            f'</g>'
        )

    floor_grid_d = build_floor_grid(cx, cy, cam_dist, fov, pitch, floor_y=floor_y)

    # Bottom-right live language spectrum bar (accounting for full 100% including ETC!)
    langs = stats.get("languages", FALLBACK_STATS["languages"])
    bx = 796.0
    bw_total = 256.0
    shades = ["#f0ffff", "#9cebff", "#50bad6", "#2a7e99", "#1c5770"]
    lang_bar_parts: list[str] = []
    cursor_x = bx
    shown_langs = langs[:5]
    for i, item in enumerate(shown_langs):
        seg_w = max(5.0, (float(item["pct"]) / 100.0) * bw_total - 2.0)
        if i == len(shown_langs) - 1:
            seg_w = max(4.0, bx + bw_total - cursor_x)
        lang_bar_parts.append(
            f'<rect x="{cursor_x:.1f}" y="564" width="{seg_w:.1f}" height="6.5" rx="1" fill="{shades[i % len(shades)]}"/>'
        )
        cursor_x += seg_w + 2.0

    cap_tokens: list[str] = []
    for item in shown_langs:
        code = item["code"]
        pct = round(float(item["pct"]))
        cap_tokens.append(f"+{pct}%" if code == "ETC" else f"{code} {pct}%")
    lang_caption = "  ·  ".join(cap_tokens)

    vis_pct = min(100.0, (100.0 / n_frames) + 0.08)
    brackets = "M20,38V20H38 M1062,20H1080V38 M20,582V600H38 M1062,600H1080V582"

    repos = int(stats.get("public_repos", 14))
    commits = int(stats.get("commits", 154))
    prs = int(stats.get("prs", 5))
    contribs = int(stats.get("contributions", 173))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{DISPLAY_NAME} — Vectrex Ice-Phosphor 3D Torus Knot Oscilloscope">
  <defs>
    <radialGradient id="crt-bg" cx="50%" cy="43%" r="62%">
      <stop offset="0%" stop-color="#0d223a"/>
      <stop offset="50%" stop-color="#060f1e"/>
      <stop offset="100%" stop-color="#03070f"/>
    </radialGradient>
    <radialGradient id="crt-vignette" cx="50%" cy="50%" r="72%">
      <stop offset="58%" stop-color="#000000" stop-opacity="0"/>
      <stop offset="100%" stop-color="#000208" stop-opacity="0.56"/>
    </radialGradient>
    <radialGradient id="floor-glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#5cd7f5" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#4fd2f2" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="glass-sheen" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#b8f3ff" stop-opacity="0.075"/>
      <stop offset="28%" stop-color="#b8f3ff" stop-opacity="0.02"/>
      <stop offset="52%" stop-color="#b8f3ff" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="sweep-grad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#b8f3ff" stop-opacity="0"/>
      <stop offset="50%" stop-color="#b8f3ff" stop-opacity="0.07"/>
      <stop offset="100%" stop-color="#b8f3ff" stop-opacity="0"/>
    </linearGradient>
    <pattern id="scanlines" width="4" height="4" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="4" y2="0" stroke="#000812" stroke-width="1.2" stroke-opacity="0.26"/>
    </pattern>
    <filter id="glow-bloom" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="3.5"/>
    </filter>
    <filter id="glow-soft" x="-100%" y="-100%" width="300%" height="300%">
      <feGaussianBlur stdDeviation="2.6" result="b"/>
      <feMerge>
        <feMergeNode in="b"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="screen-clip">
      <rect x="6" y="6" width="{w-12}" height="{h-12}" rx="18"/>
    </clipPath>
    <style>
      text {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace; }}
      .hud-title {{ fill: #ecfdff; font-size: 16px; font-weight: 700; letter-spacing: 3.6px; }}
      .hud-sub {{ fill: #84d6ec; font-size: 10.5px; letter-spacing: 2.2px; }}
      .hud-meta {{ fill: #dffcff; font-size: 10.5px; font-weight: 600; letter-spacing: 2px; }}
      .hud-dim {{ fill: #78c3d9; font-size: 10px; letter-spacing: 1.7px; }}
      .hud-val {{ fill: #f0ffff; font-size: 11px; font-weight: 700; letter-spacing: 1.2px; }}
      .hud-foot {{ fill: #73c0d8; font-size: 9.8px; letter-spacing: 1.9px; }}
      .tag {{ fill: #cef7ff; font-size: 10.8px; font-weight: 600; letter-spacing: 2.2px; }}
      .tag-idx {{ fill: #76cce4; font-weight: 500; }}
      .fr {{
        visibility: hidden;
        animation: frameLoop {total_dur:.3f}s steps(1, end) infinite;
      }}
      @keyframes frameLoop {{
        0% {{ visibility: visible; }}
        {vis_pct:.3f}% {{ visibility: hidden; }}
        100% {{ visibility: hidden; }}
      }}
      .live-dot {{
        animation: pulseDot 1.6s ease-in-out infinite;
      }}
      @keyframes pulseDot {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.3; }}
      }}
      .sector {{
        opacity: 0.78;
        animation: sectorGlow {total_dur:.3f}s ease-in-out infinite;
      }}
      @keyframes sectorGlow {{
        0%, 20%, 100% {{ opacity: 0.72; }}
        7% {{ opacity: 1; }}
      }}
      .scan-sweep {{
        animation: sweepDown 6.8s linear infinite;
      }}
      @keyframes sweepDown {{
        0% {{ transform: translateY(-90px); }}
        100% {{ transform: translateY(680px); }}
      }}
    </style>
  </defs>

  <!-- Double-bezel edge for machined depth on both dark & white GitHub themes -->
  <rect x="2" y="2" width="{w-4}" height="{h-4}" rx="21" fill="none" stroke="#9db2c4" stroke-opacity="0.32" stroke-width="1"/>
  <rect x="3.5" y="3.5" width="{w-7}" height="{h-7}" rx="20" fill="#061224" stroke="#1d4464" stroke-width="1.5"/>

  <g clip-path="url(#screen-clip)">
    <rect x="6" y="6" width="{w-12}" height="{h-12}" fill="url(#crt-bg)"/>

    <!-- Faint oscilloscope graticule axes & dial circles -->
    <g stroke="#b8f3ff" stroke-opacity="0.065" stroke-width="1">
      <line x1="550" y1="62" x2="550" y2="540"/>
      <line x1="76" y1="260" x2="1024" y2="260"/>
      <circle cx="550" cy="260" r="218" fill="none" stroke-dasharray="3 9"/>
      <circle cx="550" cy="260" r="292" fill="none" stroke-dasharray="1 11"/>
    </g>

    <!-- Perspective floor grid & phosphor reflection pool -->
    <ellipse cx="550" cy="442" rx="280" ry="68" fill="url(#floor-glow)"/>
    <path d="{floor_grid_d}" fill="none" stroke="#4cc5e3" stroke-opacity="0.16" stroke-width="0.9"/>

    <!-- Back halves of tilted orbital tracks -->
    <path d="{orbit_back_paths[0]}" fill="none" stroke="#2d7a94" stroke-opacity="0.30" stroke-width="1" stroke-dasharray="4 6"/>
    <path d="{orbit_back_paths[1]}" fill="none" stroke="#25667d" stroke-opacity="0.24" stroke-width="0.9" stroke-dasharray="2 7"/>

    <!-- Animated 3D trefoil torus knot + Bayer-4x4 floor reflection + orbiting beacons -->
    <g stroke-linecap="round" stroke-linejoin="round">
      {"".join(frame_groups_svg)}
    </g>

    <!-- Front halves of tilted orbital tracks -->
    <path d="{orbit_front_paths[0]}" fill="none" stroke="#85e1f5" stroke-opacity="0.34" stroke-width="1" stroke-dasharray="4 6"/>
    <path d="{orbit_front_paths[1]}" fill="none" stroke="#6ccde6" stroke-opacity="0.28" stroke-width="0.9" stroke-dasharray="2 7"/>

    <!-- Balanced left/right flank discipline columns -->
    {"".join(sector_svg)}

    <!-- Top rule & HUD headers -->
    <path d="M48,60H1052" stroke="#b8f3ff" stroke-opacity="0.16" stroke-width="1"/>
    <text x="48" y="42" class="hud-title">{esc(DISPLAY_NAME)}</text>
    <text x="278" y="41" class="hud-dim">//</text>
    <text x="302" y="41" class="hud-sub">OSC · VECTREX-01</text>

    <text x="968" y="42" text-anchor="end" class="hud-dim">{esc(LOCATION_TAG)} · EST. {START_DATE.year}</text>
    <circle cx="992" cy="38" r="5.5" fill="#7ee8ff" fill-opacity="0.25" class="live-dot"/>
    <circle cx="992" cy="38" r="3.4" fill="#f0ffff" class="live-dot" filter="url(#glow-soft)"/>
    <text x="1006" y="42" class="hud-meta">LIVE</text>

    <!-- Bottom rule & live telemetry -->
    <path d="M48,540H1052" stroke="#b8f3ff" stroke-opacity="0.16" stroke-width="1"/>
    <text x="48" y="570" class="hud-dim">REPOS <tspan class="hud-val">{repos}</tspan>   ·   COMMITS <tspan class="hud-val">{commits}</tspan>   ·   PRS <tspan class="hud-val">{prs}</tspan>   ·   CONTRIB <tspan class="hud-val">{contribs}</tspan></text>

    <text x="550" y="591" text-anchor="middle" class="hud-foot">KNOT(2,3) · BAYER-4X4 HALFTONE · ZERO JS</text>

    <!-- Right-side full-100% language spectrum bar -->
    <text x="1052" y="556" text-anchor="end" class="hud-dim" font-size="9.5">{esc(lang_caption)}</text>
    <rect x="796" y="564" width="256" height="6.5" rx="1" fill="#0d2236"/>
    {"".join(lang_bar_parts)}

    <!-- Corner calibration brackets -->
    <path d="{brackets}" fill="none" stroke="#b8f3ff" stroke-opacity="0.52" stroke-width="1.5"/>

    <!-- CRT scanlines, refresh sweep, glass sheen & curvature vignette -->
    <rect x="6" y="6" width="{w-12}" height="{h-12}" fill="url(#scanlines)" pointer-events="none"/>
    <rect x="6" y="0" width="{w-12}" height="74" fill="url(#sweep-grad)" class="scan-sweep" pointer-events="none"/>
    <rect x="6" y="6" width="{w-12}" height="{h-12}" fill="url(#glass-sheen)" pointer-events="none"/>
    <rect x="6" y="6" width="{w-12}" height="{h-12}" fill="url(#crt-vignette)" pointer-events="none"/>
  </g>

  <!-- Crisp inner glass rim -->
  <rect x="6.5" y="6.5" width="{w-13}" height="{h-13}" rx="18" fill="none" stroke="#b8f3ff" stroke-opacity="0.30" stroke-width="1"/>
</svg>
'''


def _window_chrome(x: int, y: int, ww: int, wh: int, title: str, active: bool = True) -> str:
    """Crisp 90s wireframe OS window with offset dither shadow and title bar stripes."""
    stroke = "#b8f3ff" if active else "#7dd3e8"
    stroke_op = "0.82" if active else "0.64"
    title_fill = "#ecfdff" if active else "#c0f0fa"
    stripes_x0 = x + 16 + len(title) * 7.8 + 10
    stripes_x1 = x + ww - 64
    stripes = ""
    if stripes_x1 > stripes_x0 + 8:
        lines = "".join(
            f'<line x1="{stripes_x0:.1f}" y1="{y+8+i*4}" x2="{stripes_x1:.1f}" y2="{y+8+i*4}"/>'
            for i in range(4)
        )
        stripes = f'<g stroke="{stroke}" stroke-opacity="0.28" stroke-width="1">{lines}</g>'
    return (
        f'<rect x="{x+6}" y="{y+6}" width="{ww}" height="{wh}" fill="url(#dither-shadow)"/>'
        f'<rect x="{x}" y="{y}" width="{ww}" height="{wh}" fill="#061221" fill-opacity="0.96" stroke="{stroke}" stroke-opacity="{stroke_op}" stroke-width="1.25"/>'
        f'<line x1="{x}" y1="{y+26}" x2="{x+ww}" y2="{y+26}" stroke="{stroke}" stroke-opacity="{stroke_op}" stroke-width="1"/>'
        f'{stripes}'
        f'<text x="{x+14}" y="{y+17}" fill="{title_fill}" font-size="10.5" font-weight="700" letter-spacing="1.6">{esc(title)}</text>'
        f'<g stroke="{stroke}" stroke-opacity="0.72" fill="none" stroke-width="1">'
        f'<rect x="{x+ww-54}" y="{y+7}" width="12" height="12"/>'
        f'<line x1="{x+ww-51}" y1="{y+15}" x2="{x+ww-45}" y2="{y+15}"/>'
        f'<rect x="{x+ww-38}" y="{y+7}" width="12" height="12"/>'
        f'<rect x="{x+ww-35}" y="{y+10}" width="6" height="6"/>'
        f'<rect x="{x+ww-22}" y="{y+7}" width="12" height="12"/>'
        f'<path d="M{x+ww-19},{y+10}L{x+ww-13},{y+16}M{x+ww-13},{y+10}L{x+ww-19},{y+16}"/>'
        f'</g>'
    )


def generate_os_desktop(stats: dict[str, Any]) -> str:
    w, h = 1100, 326
    repos = int(stats.get("public_repos", 14))
    uptime = format_uptime(START_DATE)

    # Window 1: CAPABILITIES.SYS
    cap_rows: list[str] = []
    for i, (label, level) in enumerate(CAPABILITIES):
        ry = 112 + i * 26
        segs: list[str] = []
        for s in range(10):
            sx = 188 + s * 16
            if s < level:
                delay = i * 0.22 + s * 0.06
                segs.append(
                    f'<rect x="{sx}" y="{ry-9}" width="12" height="11" fill="#9deaff" '
                    f'class="seg-lit" style="animation-delay:{delay:.2f}s"/>'
                )
            else:
                segs.append(
                    f'<rect x="{sx}" y="{ry-9}" width="12" height="11" fill="none" stroke="#317791" stroke-width="1"/>'
                )
        cap_rows.append(
            f'<text x="58" y="{ry}" class="row-key">&gt; {esc(label)}</text>'
            + "".join(segs)
            + f'<text x="358" y="{ry}" class="row-pct">{level*10}%</text>'
        )

    # Window 2: INTERESTS.TXT
    int_rows: list[str] = []
    for i, item in enumerate(INTERESTS):
        ry = 112 + i * 26
        cursor = (
            f'<rect x="{488 + len(item)*7.6 + 6:.1f}" y="{ry-10}" width="7.5" height="13" fill="#e6fcff" class="blink"/>'
            if i == len(INTERESTS) - 1
            else ""
        )
        int_rows.append(
            f'<text x="456" y="{ry}" class="gutter">0{i+1}</text>'
            f'<text x="488" y="{ry}" class="row-val">{esc(item)}</text>'
            f'{cursor}'
        )

    # Window 3: LINKS.URL (honest handles without awkward truncation)
    links_rows = [
        ("GITHUB", "/husain-saifee"),
        ("LINKEDIN", "/in/hussain…"),
        ("REPOS", f"{repos} PUBLIC"),
        ("HOST", "INDIA // IST"),
    ]
    link_svg = "".join(
        f'<text x="812" y="{112 + i*23}" class="row-dim">▸ {k}</text>'
        f'<text x="898" y="{112 + i*23}" class="row-val">{esc(v)}</text>'
        for i, (k, v) in enumerate(links_rows)
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Vectrex-OS 9.5 Retro Wireframe Desktop — Capabilities, Interests, Links">
  <defs>
    <radialGradient id="desk-bg" cx="50%" cy="50%" r="65%">
      <stop offset="0%" stop-color="#0b1d34"/>
      <stop offset="100%" stop-color="#03070f"/>
    </radialGradient>
    <pattern id="dither-shadow" width="4" height="4" patternUnits="userSpaceOnUse">
      <rect x="0" y="0" width="2" height="2" fill="#46b6d4" fill-opacity="0.24"/>
      <rect x="2" y="2" width="2" height="2" fill="#46b6d4" fill-opacity="0.24"/>
    </pattern>
    <pattern id="desk-grid" width="28" height="28" patternUnits="userSpaceOnUse">
      <circle cx="1" cy="1" r="0.85" fill="#7adbf2" fill-opacity="0.16"/>
    </pattern>
    <pattern id="desk-scan" width="4" height="4" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="4" y2="0" stroke="#000812" stroke-width="1.1" stroke-opacity="0.22"/>
    </pattern>
    <linearGradient id="desk-sweep" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#b8f3ff" stop-opacity="0"/>
      <stop offset="50%" stop-color="#b8f3ff" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#b8f3ff" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="desk-clip">
      <rect x="6" y="6" width="{w-12}" height="{h-12}" rx="18"/>
    </clipPath>
    <style>
      text {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace; }}
      .bar-txt {{ fill: #b2ecfa; font-size: 10px; letter-spacing: 1.6px; }}
      .bar-bold {{ fill: #ecfdff; font-size: 10.5px; font-weight: 700; letter-spacing: 2px; }}
      .bar-dim {{ fill: #69b5cc; font-size: 10px; letter-spacing: 1.4px; }}
      .row-key {{ fill: #c2f5ff; font-size: 10.5px; letter-spacing: 1.2px; }}
      .row-val {{ fill: #f0ffff; font-size: 10.5px; letter-spacing: 1.2px; }}
      .row-pct {{ fill: #8cdff2; font-size: 10px; font-weight: 600; letter-spacing: 0.8px; }}
      .row-dim {{ fill: #74c7de; font-size: 10px; letter-spacing: 1px; }}
      .gutter {{ fill: #4d9bb3; font-size: 10px; letter-spacing: 0.8px; }}
      .blink {{ animation: curBlink 1.05s steps(1, end) infinite; }}
      @keyframes curBlink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
      .seg-lit {{ animation: segWave 3.6s ease-in-out infinite; }}
      @keyframes segWave {{
        0%, 70%, 100% {{ fill: #8ce7fa; fill-opacity: 0.80; }}
        35% {{ fill: #f2ffff; fill-opacity: 1; }}
      }}
      .spin {{ animation: spinShow 0.8s steps(1, end) infinite; opacity: 0; }}
      @keyframes spinShow {{ 0% {{ opacity: 1; }} 25% {{ opacity: 0; }} 100% {{ opacity: 0; }} }}
      .d-sweep {{ animation: dsweep 7.5s linear infinite; }}
      @keyframes dsweep {{ 0% {{ transform: translateY(-60px); }} 100% {{ transform: translateY(360px); }} }}
    </style>
  </defs>

  <rect x="2" y="2" width="{w-4}" height="{h-4}" rx="21" fill="none" stroke="#9db2c4" stroke-opacity="0.32" stroke-width="1"/>
  <rect x="3.5" y="3.5" width="{w-7}" height="{h-7}" rx="20" fill="#061224" stroke="#1d4464" stroke-width="1.5"/>

  <g clip-path="url(#desk-clip)">
    <rect x="6" y="6" width="{w-12}" height="{h-12}" fill="url(#desk-bg)"/>
    <rect x="6" y="38" width="{w-12}" height="{h-74}" fill="url(#desk-grid)"/>

    <!-- Top OS Menu Bar -->
    <rect x="6" y="6" width="{w-12}" height="34" fill="#071528" fill-opacity="0.92"/>
    <line x1="6" y1="40" x2="{w-6}" y2="40" stroke="#b8f3ff" stroke-opacity="0.34" stroke-width="1"/>
    <text x="30" y="27" class="bar-bold">◈ VECTREX-OS 9.5</text>
    <text x="206" y="27" class="bar-txt">SYS</text>
    <text x="256" y="27" class="bar-txt">CRAFT</text>
    <text x="320" y="27" class="bar-txt">NOTES</text>
    <text x="382" y="27" class="bar-txt">LINKS</text>
    <text x="1068" y="27" text-anchor="end" class="bar-dim">IST UTC+5:30  ·  UP {esc(uptime)}  ·  <tspan fill="#eaffff" font-weight="700">OK</tspan></text>

    <!-- Window 1: CAPABILITIES.SYS -->
    {_window_chrome(38, 60, 368, 206, "CAPABILITIES.SYS", active=True)}
    {"".join(cap_rows)}

    <!-- Window 2: INTERESTS.TXT -->
    {_window_chrome(436, 60, 326, 206, "INTERESTS.TXT", active=True)}
    <line x1="478" y1="87" x2="478" y2="265" stroke="#2a677e" stroke-width="1"/>
    {"".join(int_rows)}

    <!-- Window 3: LINKS.URL -->
    {_window_chrome(792, 60, 270, 134, "LINKS.URL", active=False)}
    {link_svg}

    <!-- Window 4: SIGNAL.PID (generous breathing room & exact baseline alignment) -->
    {_window_chrome(792, 206, 270, 60, "SIGNAL.PID", active=True)}
    <text x="812" y="251" class="row-val">SHIPPING</text>
    <text x="886" y="251" class="row-dim">·</text>
    <text x="902" y="251" class="row-val" font-weight="700"><tspan class="spin" style="animation-delay:0s">|</tspan></text>
    <text x="902" y="251" class="row-val" font-weight="700"><tspan class="spin" style="animation-delay:-0.6s">/</tspan></text>
    <text x="902" y="251" class="row-val" font-weight="700"><tspan class="spin" style="animation-delay:-0.4s">-</tspan></text>
    <text x="902" y="251" class="row-val" font-weight="700"><tspan class="spin" style="animation-delay:-0.2s">\\</tspan></text>
    <text x="922" y="251" class="row-dim">LINKS BELOW ↓</text>

    <!-- Bottom retro taskbar (lists all 4 windows!) -->
    <rect x="6" y="288" width="{w-12}" height="32" fill="#071528" fill-opacity="0.94"/>
    <line x1="6" y1="288" x2="{w-6}" y2="288" stroke="#b8f3ff" stroke-opacity="0.30" stroke-width="1"/>
    <rect x="24" y="295" width="76" height="19" fill="none" stroke="#b8f3ff" stroke-opacity="0.65" stroke-width="1"/>
    <text x="62" y="308" text-anchor="middle" class="bar-bold" font-size="9.5">◈ MENU</text>
    <text x="122" y="308" class="bar-txt" font-size="9.5">CAPABILITIES.SYS</text>
    <text x="262" y="308" class="bar-dim" font-size="9.5">│  INTERESTS.TXT  │  LINKS.URL  │  SIGNAL.PID</text>
    <text x="1068" y="308" text-anchor="end" class="bar-dim" font-size="9.5">READY ▸</text>

    <rect x="6" y="6" width="{w-12}" height="{h-12}" fill="url(#desk-scan)" pointer-events="none"/>
    <rect x="6" y="0" width="{w-12}" height="48" fill="url(#desk-sweep)" class="d-sweep" pointer-events="none"/>
  </g>

  <rect x="6.5" y="6.5" width="{w-13}" height="{h-13}" rx="18" fill="none" stroke="#b8f3ff" stroke-opacity="0.30" stroke-width="1"/>
</svg>
'''


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    stats = load_stats()

    hero_svg = generate_scope_hero(stats)
    desk_svg = generate_os_desktop(stats)

    hero_path = ASSETS_DIR / "scope-hero.svg"
    desk_path = ASSETS_DIR / "os-desktop.svg"
    hero_path.write_text(hero_svg, encoding="utf-8")
    desk_path.write_text(desk_svg, encoding="utf-8")

    if not CACHE_PATH.exists():
        CACHE_PATH.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")

    print(f"Generated {hero_path} ({len(hero_svg.encode('utf-8'))/1024:.1f} KB)")
    print(f"Generated {desk_path} ({len(desk_svg.encode('utf-8'))/1024:.1f} KB)")
    print(f"Stats: repos={stats['public_repos']} commits={stats['commits']} prs={stats['prs']} contribs={stats['contributions']}")


if __name__ == "__main__":
    main()
