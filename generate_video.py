#!/usr/bin/env python3
"""Procedural generator for 'Astral Age Sprint: One Minute of Star Magic'.

Builds a 60-second vertical (720x1280, 24fps, H.264 + AAC) 80s New Age
space magic fantasy pilot entirely from Python stdlib + ffmpeg.
No external assets, stock footage, or borrowed music.
"""

import concurrent.futures
import math
import os
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

FFMPEG = "/usr/bin/ffmpeg"
WIDTH = 720
HEIGHT = 1280
FPS = 24
SCENE_DUR = 7.5
SCENE_FRAMES = int(round(SCENE_DUR * FPS))  # 180 frames per scene
TOTAL_DUR = SCENE_DUR * 8  # 60.0 seconds

BG_W, BG_H = 864, 1536      # 1.2x canvas for smooth zoompan / parallax
FG_W, FG_H = 792, 1408      # 1.1x canvas for foreground parallax
SIGIL_SIZE = 540


def run_cmd(cmd: list[str], label: str) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"{label} failed (exit {proc.returncode}):\n{proc.stderr[-1500:]}"
        )


def rasterize_svg(svg_text: str, svg_path: Path, png_path: Path) -> None:
    svg_path.write_text(svg_text, encoding="utf-8")
    run_cmd(
        [FFMPEG, "-v", "error", "-y", "-i", str(svg_path), str(png_path)],
        f"rasterize {svg_path.name}",
    )


def svg_wrap(w: int, h: int, defs: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'
        f"<defs>\n{defs}\n</defs>\n{body}\n</svg>\n"
    )


def common_defs() -> str:
    return """
    <filter id="blur4" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="4"/>
    </filter>
    <filter id="blur10" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="10"/>
    </filter>
    <filter id="blur24" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="24"/>
    </filter>
    <filter id="blur48" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="22"/>
    </filter>
    <linearGradient id="chromeV" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#1c274d"/>
      <stop offset="22%" stop-color="#76c8ff"/>
      <stop offset="44%" stop-color="#ffffff"/>
      <stop offset="50%" stop-color="#19102e"/>
      <stop offset="62%" stop-color="#b86bff"/>
      <stop offset="82%" stop-color="#ffd580"/>
      <stop offset="100%" stop-color="#2a1d44"/>
    </linearGradient>
    <linearGradient id="chromeH" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#1b2244"/>
      <stop offset="25%" stop-color="#a8e6ff"/>
      <stop offset="48%" stop-color="#ffffff"/>
      <stop offset="54%" stop-color="#271b45"/>
      <stop offset="78%" stop-color="#e59eff"/>
      <stop offset="100%" stop-color="#22193c"/>
    </linearGradient>
    <linearGradient id="chromeGold" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#4e2a00"/>
      <stop offset="28%" stop-color="#ffcf5c"/>
      <stop offset="48%" stop-color="#fff8d6"/>
      <stop offset="55%" stop-color="#6b3400"/>
      <stop offset="80%" stop-color="#ff9933"/>
      <stop offset="100%" stop-color="#3a1800"/>
    </linearGradient>
    <linearGradient id="chromeRose" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#3b0822"/>
      <stop offset="26%" stop-color="#ff7eb8"/>
      <stop offset="48%" stop-color="#fff0f7"/>
      <stop offset="55%" stop-color="#4d0d2e"/>
      <stop offset="80%" stop-color="#ffaa66"/>
      <stop offset="100%" stop-color="#2b0618"/>
    </linearGradient>
    <linearGradient id="chromeEmerald" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#042b24"/>
      <stop offset="26%" stop-color="#48ffd5"/>
      <stop offset="48%" stop-color="#eafffb"/>
      <stop offset="56%" stop-color="#093d38"/>
      <stop offset="80%" stop-color="#8b6bff"/>
      <stop offset="100%" stop-color="#051c24"/>
    </linearGradient>
    <linearGradient id="cloakMain" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1f1a54"/>
      <stop offset="45%" stop-color="#110c33"/>
      <stop offset="100%" stop-color="#060417"/>
    </linearGradient>
    <linearGradient id="cloakInner" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0b1542"/>
      <stop offset="60%" stop-color="#28125c"/>
      <stop offset="100%" stop-color="#0b2847"/>
    </linearGradient>
    """


def svg_star_flare(cx: float, cy: float, r: float, color: str = "#ffffff", halo: str = "#7df9ff") -> str:
    ri = r * 0.14
    pts = [
        (cx, cy - r),
        (cx + ri, cy - ri),
        (cx + r * 0.78, cy),
        (cx + ri, cy + ri),
        (cx, cy + r),
        (cx - ri, cy + ri),
        (cx - r * 0.78, cy),
        (cx - ri, cy - ri),
    ]
    pt_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return (
        f'<g>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * 0.42:.1f}" fill="{halo}" opacity="0.45" filter="url(#blur10)"/>'
        f'<polygon points="{pt_str}" fill="{color}" opacity="0.95"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{max(1.8, r * 0.12):.1f}" fill="#ffffff"/>'
        f'</g>'
    )


def svg_starfield(rng: random.Random, w: int, h: int, count: int, tints: list[str], flares: int = 8) -> str:
    parts: list[str] = []
    for _ in range(count):
        x = rng.uniform(0, w)
        y = rng.uniform(0, h)
        r = rng.choices([0.9, 1.4, 2.1, 3.0], weights=[55, 28, 12, 5])[0]
        c = rng.choice(tints)
        op = rng.uniform(0.35, 0.95)
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{c}" opacity="{op:.2f}"/>')
    for _ in range(flares):
        x = rng.uniform(w * 0.06, w * 0.94)
        y = rng.uniform(h * 0.05, h * 0.78)
        r = rng.uniform(14, 34)
        halo = rng.choice(tints)
        parts.append(svg_star_flare(x, y, r, "#ffffff", halo))
    return "\n".join(parts)


def svg_nebula_clouds(
    rng: random.Random,
    cx: float,
    cy: float,
    spread_x: float,
    spread_y: float,
    colors: list[str],
    count: int = 8,
) -> str:
    count = min(count, 8)
    parts: list[str] = []
    for i in range(count):
        x = cx + rng.uniform(-spread_x, spread_x)
        y = cy + rng.uniform(-spread_y, spread_y)
        rx = rng.uniform(spread_x * 0.35, spread_x * 0.95)
        ry = rng.uniform(spread_y * 0.22, spread_y * 0.65)
        ang = rng.uniform(-35, 35)
        c = colors[i % len(colors)]
        op = rng.uniform(0.16, 0.42)
        parts.append(
            f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
            f'fill="{c}" opacity="{op:.2f}" filter="url(#blur48)" '
            f'transform="rotate({ang:.1f} {x:.1f} {y:.1f})"/>'
        )
    return "\n".join(parts)


def svg_sacred_sigil(
    size: int,
    primary: str,
    secondary: str,
    style: str = "awakening",
) -> str:
    cx = cy = size / 2.0
    r = size * 0.42
    p: list[str] = []

    # Outer glowing aura
    p.append(
        f'<circle cx="{cx}" cy="{cy}" r="{r * 0.92:.1f}" fill="none" '
        f'stroke="{primary}" stroke-width="10" opacity="0.35" filter="url(#blur10)"/>'
    )
    p.append(
        f'<circle cx="{cx}" cy="{cy}" r="{r:.1f}" fill="none" '
        f'stroke="{primary}" stroke-width="2.6" opacity="0.92"/>'
    )
    p.append(
        f'<circle cx="{cx}" cy="{cy}" r="{r * 0.88:.1f}" fill="none" '
        f'stroke="{secondary}" stroke-width="1.6" stroke-dasharray="10 7" opacity="0.85"/>'
    )
    p.append(
        f'<circle cx="{cx}" cy="{cy}" r="{r * 0.62:.1f}" fill="none" '
        f'stroke="{primary}" stroke-width="2.0" opacity="0.88"/>'
    )

    # Radial rune ticks
    ticks = 24 if style in ("orrery", "mandala", "compass") else 16
    for i in range(ticks):
        ang = 2 * math.pi * i / ticks
        r0 = r * (0.88 if i % 2 == 0 else 0.92)
        r1 = r * 1.03
        x0, y0 = cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)
        x1, y1 = cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)
        w = 2.4 if i % 4 == 0 else 1.3
        p.append(
            f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
            f'stroke="{secondary if i % 2 == 0 else primary}" stroke-width="{w}" opacity="0.85"/>'
        )

    # Polygon star geometry
    if style in ("awakening", "mandala", "shield"):
        n = 6 if style != "mandala" else 8
        for offset in (0.0, math.pi / n):
            pts = []
            for k in range(n):
                a = offset + 2 * math.pi * k / n
                pts.append(f"{cx + r * 0.86 * math.cos(a):.1f},{cy + r * 0.86 * math.sin(a):.1f}")
            p.append(
                f'<polygon points="{" ".join(pts)}" fill="none" '
                f'stroke="{primary if offset == 0 else secondary}" stroke-width="2.2" opacity="0.9"/>'
            )
            p.append(
                f'<polygon points="{" ".join(pts)}" fill="none" '
                f'stroke="{primary}" stroke-width="6" opacity="0.25" filter="url(#blur4)"/>'
            )
    elif style == "portal":
        # Interlocking squares + rune arcs
        for rot in (0, 30, 60):
            s = r * 0.68
            p.append(
                f'<rect x="{cx - s:.1f}" y="{cy - s:.1f}" width="{s * 2:.1f}" height="{s * 2:.1f}" '
                f'fill="none" stroke="{primary if rot == 0 else secondary}" stroke-width="2.2" '
                f'opacity="0.88" transform="rotate({rot} {cx} {cy})"/>'
            )
    elif style == "orrery":
        # Chrome armillary ellipses + orbiting moons
        for rot, rx_f, ry_f in ((0, 0.96, 0.34), (60, 0.96, 0.34), (120, 0.96, 0.34)):
            p.append(
                f'<ellipse cx="{cx}" cy="{cy}" rx="{r * rx_f:.1f}" ry="{r * ry_f:.1f}" '
                f'fill="none" stroke="url(#chromeH)" stroke-width="4.5" opacity="0.92" '
                f'transform="rotate({rot} {cx} {cy})"/>'
            )
            p.append(
                f'<ellipse cx="{cx}" cy="{cy}" rx="{r * rx_f:.1f}" ry="{r * ry_f:.1f}" '
                f'fill="none" stroke="{primary}" stroke-width="1.6" opacity="0.85" '
                f'transform="rotate({rot} {cx} {cy})"/>'
            )
    elif style == "compass":
        # 8-point celestial compass rose
        for k in range(8):
            a = k * math.pi / 4
            rl = r * (0.98 if k % 2 == 0 else 0.72)
            rw = r * 0.11
            x_tip = cx + rl * math.cos(a)
            y_tip = cy + rl * math.sin(a)
            x_l = cx + rw * math.cos(a + math.pi / 2)
            y_l = cy + rw * math.sin(a + math.pi / 2)
            x_r = cx + rw * math.cos(a - math.pi / 2)
            y_r = cy + rw * math.sin(a - math.pi / 2)
            col = primary if k % 2 == 0 else secondary
            p.append(
                f'<polygon points="{x_tip:.1f},{y_tip:.1f} {x_l:.1f},{y_l:.1f} '
                f'{cx:.1f},{cy:.1f} {x_r:.1f},{y_r:.1f}" fill="{col}" opacity="0.35" '
                f'stroke="{col}" stroke-width="1.8"/>'
            )

    # Orbiting crescent nodes
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        nx = cx + r * 0.88 * math.cos(a)
        ny = cy + r * 0.88 * math.sin(a)
        p.append(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="7" fill="{secondary}" filter="url(#blur4)" opacity="0.85"/>')
        p.append(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="4" fill="#ffffff"/>')

    # Inner star core
    p.append(svg_star_flare(cx, cy, r * 0.28, "#ffffff", primary))
    return svg_wrap(size, size, common_defs(), "\n".join(p))


def svg_sparks_layer(seed: int, tints: list[str], count: int = 55) -> str:
    rng = random.Random(seed)
    parts: list[str] = []
    for _ in range(count):
        x = rng.uniform(18, WIDTH - 18)
        y = rng.uniform(18, HEIGHT - 18)
        r = rng.uniform(1.4, 4.2)
        c = rng.choice(tints)
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 2.4:.1f}" fill="{c}" opacity="0.30" filter="url(#blur4)"/>'
        )
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#ffffff" opacity="0.88"/>')
    for _ in range(9):
        x = rng.uniform(40, WIDTH - 40)
        y = rng.uniform(40, HEIGHT - 40)
        parts.append(svg_star_flare(x, y, rng.uniform(12, 24), "#ffffff", rng.choice(tints)))
    return svg_wrap(WIDTH, HEIGHT, common_defs(), "\n".join(parts))


def svg_astrolabe_staff(x: float, y: float, height: float, glow: str) -> str:
    """Signature Chrome Crescent Astrolabe Staff carried by the Hooded Traveller."""
    top_y = y - height
    return f"""
    <g>
      <!-- Shaft -->
      <line x1="{x:.1f}" y1="{y:.1f}" x2="{x:.1f}" y2="{top_y + 42:.1f}"
            stroke="url(#chromeH)" stroke-width="8" stroke-linecap="round"/>
      <line x1="{x - 2:.1f}" y1="{y:.1f}" x2="{x - 2:.1f}" y2="{top_y + 42:.1f}"
            stroke="#ffffff" stroke-width="1.8" opacity="0.7"/>
      <!-- Collar rings -->
      <ellipse cx="{x:.1f}" cy="{top_y + 52:.1f}" rx="15" ry="5" fill="url(#chromeGold)"/>
      <ellipse cx="{x:.1f}" cy="{top_y + 66:.1f}" rx="11" ry="4" fill="url(#chromeH)"/>
      <!-- Outer crescent cradle -->
      <path d="M {x - 36:.1f} {top_y + 18:.1f} A 38 38 0 1 0 {x + 36:.1f} {top_y + 18:.1f}
               A 29 29 0 1 1 {x - 36:.1f} {top_y + 18:.1f} Z"
            fill="url(#chromeGold)" stroke="#fff6cc" stroke-width="1.2"/>
      <!-- Astrolabe ring -->
      <circle cx="{x:.1f}" cy="{top_y + 14:.1f}" r="25" fill="none" stroke="url(#chromeH)" stroke-width="3.2"/>
      <ellipse cx="{x:.1f}" cy="{top_y + 14:.1f}" rx="25" ry="9" fill="none"
               stroke="#ffffff" stroke-width="1.5" opacity="0.85"
               transform="rotate(-24 {x:.1f} {top_y + 14:.1f})"/>
      <!-- Levitating crystal core -->
      <circle cx="{x:.1f}" cy="{top_y + 14:.1f}" r="26" fill="{glow}" opacity="0.55" filter="url(#blur10)"/>
      <polygon points="{x:.1f},{top_y - 4:.1f} {x + 11:.1f},{top_y + 14:.1f} {x:.1f},{top_y + 32:.1f} {x - 11:.1f},{top_y + 14:.1f}"
               fill="{glow}" stroke="#ffffff" stroke-width="1.8"/>
      {svg_star_flare(x, top_y + 14, 34, "#ffffff", glow)}
    </g>
    """


def svg_hooded_traveller(
    x: float,
    y: float,
    scale: float,
    pose: str = "cliff_hero",
    rim: str = "#55f7ff",
    eye: str = "#ffe066",
    staff_glow: str = "#00f6ff",
) -> str:
    """Original lead character: the Hooded Astral Traveller."""
    rng = random.Random(42)
    inner_stars = []
    for _ in range(28):
        sx = rng.uniform(-65, 65)
        sy = rng.uniform(-110, 155)
        sr = rng.uniform(0.9, 2.2)
        inner_stars.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{sr:.1f}" fill="#aef8ff" opacity="0.85"/>')
    inner_stars_s = "\n".join(inner_stars)

    if pose == "cliff_hero":
        body = f"""
        <!-- Cloak glow aura -->
        <ellipse cx="0" cy="-10" rx="130" ry="200" fill="{rim}" opacity="0.16" filter="url(#blur24)"/>
        <!-- Billowing outer cape -->
        <path d="M -28 -165 C -95 -120, -145 10, -175 185
                 Q -90 165, -20 190 Q 55 170, 130 185
                 C 105 35, 85 -95, 38 -155 Z"
              fill="url(#cloakMain)" stroke="{rim}" stroke-width="2.5"/>
        <!-- Star-lined inner cloak panel -->
        <path d="M -20 -120 C -55 -20, -72 85, -82 175
                 Q 0 155, 76 175 C 62 75, 45 -35, 22 -120 Z"
              fill="url(#cloakInner)" stroke="url(#chromeGold)" stroke-width="2.2"/>
        {inner_stars_s}
        <!-- Gold geometric hem trim -->
        <path d="M -165 172 Q -88 152, -20 176 Q 55 158, 122 172"
              fill="none" stroke="url(#chromeGold)" stroke-width="4.5"/>
        <!-- Shoulder mantle & gold clasp -->
        <path d="M -68 -118 Q 0 -80, 68 -118 L 88 -72 Q 0 -38, -88 -72 Z"
              fill="#19114a" stroke="url(#chromeGold)" stroke-width="2.4"/>
        <polygon points="0,-108 14,-90 0,-72 -14,-90" fill="url(#chromeGold)" stroke="#fff7cc" stroke-width="1.4"/>
        <!-- Peaked mystic hood -->
        <path d="M 0 -248 C -56 -215, -72 -152, -52 -112
                 Q 0 -92, 52 -112 C 72 -152, 56 -215, 0 -248 Z"
              fill="#140d3d" stroke="{rim}" stroke-width="3.0"/>
        <path d="M 0 -236 C -42 -204, -52 -155, -38 -118
                 Q 0 -104, 38 -118 C 52 -155, 42 -204, 0 -236 Z"
              fill="#04020f" stroke="url(#chromeGold)" stroke-width="1.8"/>
        <!-- Glowing eyes in hood shadow -->
        <ellipse cx="-16" cy="-156" rx="11" ry="4.5" fill="{eye}" opacity="0.45" filter="url(#blur4)"/>
        <ellipse cx="16" cy="-156" rx="11" ry="4.5" fill="{eye}" opacity="0.45" filter="url(#blur4)"/>
        <path d="M -24 -156 Q -16 -163, -8 -156 Q -16 -150, -24 -156 Z" fill="{eye}"/>
        <path d="M 8 -156 Q 16 -163, 24 -156 Q 16 -150, 8 -156 Z" fill="{eye}"/>
        <!-- Left arm gesturing toward sigil -->
        <path d="M -52 -96 C -98 -82, -124 -108, -148 -134 L -132 -146 C -106 -124, -84 -108, -46 -114 Z"
              fill="#181145" stroke="{rim}" stroke-width="2"/>
        <circle cx="-146" cy="-142" r="14" fill="{staff_glow}" opacity="0.55" filter="url(#blur4)"/>
        <!-- Right arm holding Crescent Astrolabe Staff -->
        <path d="M 52 -98 C 88 -74, 108 -62, 126 -72 L 122 -52 C 98 -42, 74 -54, 44 -78 Z"
              fill="#181145" stroke="{rim}" stroke-width="2"/>
        {svg_astrolabe_staff(128, 175, 430, staff_glow)}
        """
    elif pose == "closeup_weaver":
        body = f"""
        <!-- Radiant fan of 80s starlight rays behind hood -->
        <polygon points="0,-130 -260,-460 -175,-460" fill="#d8b4ff" opacity="0.16" filter="url(#blur10)"/>
        <polygon points="0,-130 -75,-480 75,-480" fill="#ffe699" opacity="0.18" filter="url(#blur10)"/>
        <polygon points="0,-130 175,-460 260,-460" fill="#88fff0" opacity="0.16" filter="url(#blur10)"/>
        <circle cx="0" cy="-120" r="195" fill="{rim}" opacity="0.24" filter="url(#blur24)"/>
        <!-- Broad draped cloak shoulders extending cleanly past bottom of frame -->
        <path d="M -320 460 C -285 110, -218 -42, -108 -96
                 L 108 -96 C 218 -42, 285 110, 320 460 Z"
              fill="url(#cloakMain)" stroke="{rim}" stroke-width="3.2"/>
        <path d="M -195 460 C -168 155, -112 -12, -62 -72
                 L 62 -72 C 112 -12, 168 155, 195 460 Z"
              fill="url(#cloakInner)" stroke="url(#chromeGold)" stroke-width="2.4"/>
        {inner_stars_s}
        <!-- Ornate collar & gold mantle -->
        <path d="M -138 -82 Q 0 -8, 138 -82 L 182 -12 Q 0 46, -182 -12 Z"
              fill="#1a114f" stroke="url(#chromeGold)" stroke-width="3.2"/>
        <polygon points="0,-58 24,-28 0,2 -24,-28" fill="url(#chromeGold)" stroke="#ffffff" stroke-width="1.8"/>
        <!-- Large detailed peaked hood -->
        <path d="M 0 -305 C -112 -252, -142 -138, -104 -68
                 Q 0 -28, 104 -68 C 142 -138, 112 -252, 0 -305 Z"
              fill="#150e42" stroke="{rim}" stroke-width="4.0"/>
        <path d="M 0 -284 C -84 -232, -104 -142, -78 -78
                 Q 0 -46, 78 -78 C 104 -142, 84 -232, 0 -284 Z"
              fill="#050312" stroke="url(#chromeGold)" stroke-width="2.6"/>
        <!-- Piercing luminous eyes -->
        <ellipse cx="-30" cy="-148" rx="24" ry="8.5" fill="{eye}" opacity="0.58" filter="url(#blur10)"/>
        <ellipse cx="30" cy="-148" rx="24" ry="8.5" fill="{eye}" opacity="0.58" filter="url(#blur10)"/>
        <path d="M -48 -148 Q -30 -162, -12 -148 Q -30 -136, -48 -148 Z" fill="{eye}"/>
        <path d="M 12 -148 Q 30 -162, 48 -148 Q 30 -136, 12 -148 Z" fill="{eye}"/>
        <circle cx="-30" cy="-148" r="3.8" fill="#ffffff"/>
        <circle cx="30" cy="-148" r="3.8" fill="#ffffff"/>
        <!-- Sculpted casting sleeves with ornate gold cuffs -->
        <path d="M -235 285 C -245 145, -198 62, -134 42 L -108 86 C -150 108, -168 188, -158 295 Z"
              fill="#1d1457" stroke="{rim}" stroke-width="2.6"/>
        <path d="M 235 285 C 245 145, 198 62, 134 42 L 108 86 C 150 108, 168 188, 158 295 Z"
              fill="#1d1457" stroke="{rim}" stroke-width="2.6"/>
        <line x1="-136" y1="44" x2="-110" y2="88" stroke="url(#chromeGold)" stroke-width="7"/>
        <line x1="136" y1="44" x2="110" y2="88" stroke="url(#chromeGold)" stroke-width="7"/>
        <!-- Glowing rune rings orbiting wrists & channeling arcs into diamond -->
        <ellipse cx="-122" cy="64" rx="34" ry="13" fill="none" stroke="#48ffd5" stroke-width="2.2"
                 transform="rotate(-35 -122 64)" opacity="0.9"/>
        <ellipse cx="122" cy="64" rx="34" ry="13" fill="none" stroke="#ffe066" stroke-width="2.2"
                 transform="rotate(35 122 64)" opacity="0.9"/>
        <!-- Tapered mystic hands cupped around the Astral Diamond -->
        <path d="M -124 54 C -112 28, -94 12, -76 8 C -82 26, -88 46, -82 72 C -96 82, -112 80, -124 54 Z"
              fill="url(#chromeV)" stroke="#ffffff" stroke-width="2.0"/>
        <path d="M 124 54 C 112 28, 94 12, 76 8 C 82 26, 88 46, 82 72 C 96 82, 112 80, 124 54 Z"
              fill="url(#chromeV)" stroke="#ffffff" stroke-width="2.0"/>
        <!-- Energy arcs linking palms to diamond -->
        <path d="M -82 38 Q -48 18, -28 42" fill="none" stroke="#48ffd5" stroke-width="5" opacity="0.7" filter="url(#blur4)"/>
        <path d="M 82 38 Q 48 18, 28 42" fill="none" stroke="#ffe066" stroke-width="5" opacity="0.7" filter="url(#blur4)"/>
        <path d="M -82 38 Q -48 18, -28 42" fill="none" stroke="#ffffff" stroke-width="1.8"/>
        <path d="M 82 38 Q 48 18, 28 42" fill="none" stroke="#ffffff" stroke-width="1.8"/>
        <!-- Levitating Faceted Astral Diamond -->
        <circle cx="0" cy="42" r="95" fill="{staff_glow}" opacity="0.48" filter="url(#blur24)"/>
        <polygon points="0,-38 58,42 0,122 -58,42" fill="url(#chromeV)" stroke="#ffffff" stroke-width="2.8"/>
        <polygon points="0,-38 24,42 0,122 -24,42" fill="#e6ffff" opacity="0.68"/>
        <line x1="-58" y1="42" x2="58" y2="42" stroke="#ffffff" stroke-width="2.2"/>
        {svg_star_flare(0, 42, 82, "#ffffff", staff_glow)}
        """
    elif pose == "horizon_rear":
        body = f"""
        <!-- Warm dawn rim aura -->
        <ellipse cx="0" cy="-20" rx="140" ry="210" fill="{rim}" opacity="0.18" filter="url(#blur24)"/>
        <!-- Flowing billowing cloak seen from 3/4 rear-side -->
        <path d="M -22 -168 C -105 -125, -180 15, -215 192
                 Q -95 162, 10 190 Q 72 175, 118 188
                 C 92 25, 76 -92, 34 -158 Z"
              fill="url(#cloakMain)" stroke="{rim}" stroke-width="3.0"/>
        <!-- Starry cloak fold catching dawn light -->
        <path d="M -45 -105 C -95 5, -145 95, -172 178
                 Q -102 158, -42 178 C -28 85, -12 -18, 8 -105 Z"
              fill="url(#cloakInner)" stroke="url(#chromeGold)" stroke-width="2.0"/>
        {inner_stars_s}
        <!-- Gold embroidered astral compass emblem on back of cloak -->
        <circle cx="-18" cy="-15" r="32" fill="none" stroke="url(#chromeGold)" stroke-width="2.2" opacity="0.9"/>
        <polygon points="-18,-44 -10,-22 12,-15 -10,-8 -18,14 -26,-8 -48,-15 -26,-22"
                 fill="url(#chromeGold)" opacity="0.88"/>
        <!-- Gold hem trim -->
        <path d="M -204 176 Q -92 148, 10 176 Q 70 162, 112 174"
              fill="none" stroke="url(#chromeGold)" stroke-width="4.8"/>
        <!-- Peaked hood turned 3/4 toward the galaxy -->
        <path d="M 10 -252 C -48 -226, -72 -162, -52 -114
                 Q 6 -92, 54 -116 C 72 -156, 56 -218, 10 -252 Z"
              fill="#171042" stroke="{rim}" stroke-width="3.2"/>
        <path d="M 12 -246 C 46 -212, 58 -164, 46 -122"
              fill="none" stroke="#fff3c4" stroke-width="3.5" opacity="0.85"/>
        <!-- Crescent Astrolabe Staff planted beside them -->
        {svg_astrolabe_staff(118, 185, 445, staff_glow)}
        """
    elif pose == "orrery_caster":
        body = f"""
        <ellipse cx="0" cy="0" rx="115" ry="170" fill="{rim}" opacity="0.22" filter="url(#blur24)"/>
        <!-- Cloak -->
        <path d="M -24 -145 C -88 -95, -128 30, -142 165
                 Q 0 142, 142 165 C 128 30, 88 -95, 24 -145 Z"
              fill="url(#cloakMain)" stroke="{rim}" stroke-width="2.8"/>
        <path d="M -18 -95 C -52 10, -68 95, -75 155 Q 0 138, 75 155 C 68 95, 52 10, 18 -95 Z"
              fill="url(#cloakInner)" stroke="url(#chromeGold)" stroke-width="2"/>
        <!-- Raised arms channeling twin beams -->
        <path d="M -42 -82 C -85 -115, -108 -160, -118 -205 L -95 -208 C -84 -168, -64 -128, -28 -98 Z"
              fill="#19124d" stroke="{rim}" stroke-width="2.2"/>
        <path d="M 42 -82 C 85 -115, 108 -160, 118 -205 L 95 -208 C 84 -168, 64 -128, 28 -98 Z"
              fill="#19124d" stroke="{rim}" stroke-width="2.2"/>
        <!-- Magic streams shooting upward -->
        <path d="M -108 -205 Q -60 -360, 0 -520" fill="none" stroke="{staff_glow}" stroke-width="10"
              opacity="0.45" filter="url(#blur10)"/>
        <path d="M -108 -205 Q -60 -360, 0 -520" fill="none" stroke="#ffffff" stroke-width="2.8" opacity="0.95"/>
        <path d="M 108 -205 Q 60 -360, 0 -520" fill="none" stroke="{staff_glow}" stroke-width="10"
              opacity="0.45" filter="url(#blur10)"/>
        <path d="M 108 -205 Q 60 -360, 0 -520" fill="none" stroke="#ffffff" stroke-width="2.8" opacity="0.95"/>
        <!-- Peaked hood -->
        <path d="M 0 -225 C -48 -195, -62 -138, -44 -102 Q 0 -86, 44 -102 C 62 -138, 48 -195, 0 -225 Z"
              fill="#140d3d" stroke="{rim}" stroke-width="2.8"/>
        <ellipse cx="-14" cy="-142" rx="9" ry="3.5" fill="{eye}"/>
        <ellipse cx="14" cy="-142" rx="9" ry="3.5" fill="{eye}"/>
        """
    else:  # skiff / shield_caster
        body = f"""
        <ellipse cx="0" cy="-10" rx="110" ry="165" fill="{rim}" opacity="0.18" filter="url(#blur24)"/>
        <path d="M -22 -152 C -90 -108, -148 15, -172 155
                 Q -72 138, 12 155 Q 68 142, 108 152
                 C 86 15, 72 -96, 30 -148 Z"
              fill="url(#cloakMain)" stroke="{rim}" stroke-width="2.6"/>
        <path d="M -158 144 Q -68 128, 12 144 Q 64 132, 102 142"
              fill="none" stroke="url(#chromeGold)" stroke-width="3.8"/>
        <path d="M 0 -232 C -50 -202, -62 -145, -45 -108 Q 0 -92, 45 -108 C 62 -145, 50 -202, 0 -232 Z"
              fill="#140d3d" stroke="{rim}" stroke-width="2.8"/>
        <path d="M 0 -218 C -34 -192, -44 -148, -32 -114 Q 0 -102, 32 -114 C 44 -148, 34 -192, 0 -218 Z"
              fill="#050212" stroke="url(#chromeGold)" stroke-width="1.5"/>
        <ellipse cx="-14" cy="-148" rx="9" ry="3.8" fill="{eye}"/>
        <ellipse cx="14" cy="-148" rx="9" ry="3.8" fill="{eye}"/>
        {svg_astrolabe_staff(98, 150, 390, staff_glow)}
        """

    return f'<g transform="translate({x:.1f},{y:.1f}) scale({scale:.3f})">\n{body}\n</g>'


def svg_prism_familiar(cx: float, cy: float, scale: float, glow: str = "#48ffd5") -> str:
    """Original crystalline chrome-and-emerald star-owl familiar."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.3f})">
      <circle cx="0" cy="0" r="150" fill="{glow}" opacity="0.28" filter="url(#blur24)"/>
      <!-- Left spread faceted wing -->
      <polygon points="-24,-10 -220,-95 -190,-15 -140,18 -24,26"
               fill="url(#chromeEmerald)" stroke="#c8fff4" stroke-width="2.4"/>
      <polygon points="-24,-10 -175,-52 -135,10 -24,26"
               fill="#78ffe4" opacity="0.45"/>
      <polygon points="-60,12 -188,24 -148,68 -48,46"
               fill="url(#chromeV)" stroke="{glow}" stroke-width="1.8" opacity="0.92"/>
      <!-- Right spread faceted wing -->
      <polygon points="24,-10 220,-95 190,-15 140,18 24,26"
               fill="url(#chromeEmerald)" stroke="#c8fff4" stroke-width="2.4"/>
      <polygon points="24,-10 175,-52 135,10 24,26"
               fill="#78ffe4" opacity="0.45"/>
      <polygon points="60,12 188,24 148,68 48,46"
               fill="url(#chromeV)" stroke="{glow}" stroke-width="1.8" opacity="0.92"/>
      <!-- Tail crystal plumes -->
      <polygon points="0,48 -38,145 0,188 38,145" fill="url(#chromeEmerald)" stroke="#ffffff" stroke-width="1.8"/>
      <polygon points="0,58 -16,138 0,170 16,138" fill="#a8ffee" opacity="0.65"/>
      <!-- Crystalline owl torso -->
      <polygon points="0,-64 -42,-8 -28,62 0,88 28,62 42,-8"
               fill="url(#chromeV)" stroke="#ffffff" stroke-width="2.2"/>
      <!-- Head & horned ear-tufts -->
      <polygon points="-36,-56 -56,-106 -16,-78 0,-86 16,-78 56,-106 36,-56 0,-36"
               fill="url(#chromeEmerald)" stroke="#ffffff" stroke-width="2.2"/>
      <!-- Luminous eyes -->
      <polygon points="-24,-62 -10,-68 -8,-54 -22,-52" fill="#fff480"/>
      <polygon points="24,-62 10,-68 8,-54 22,-52" fill="#fff480"/>
      <!-- Glowing star-core chest -->
      {svg_star_flare(0, 8, 42, "#ffffff", glow)}
    </g>
    """


def svg_solar_leviathan(cx: float, cy: float, scale: float) -> str:
    """Original celestial manta-serpent forged of rose-chrome and solar sails."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.3f}) rotate(-18)">
      <!-- Plasma trail -->
      <path d="M -290 40 Q -120 110, 40 20 Q 170 -50, 310 -15"
            fill="none" stroke="#ff9933" stroke-width="26" opacity="0.35" filter="url(#blur24)"/>
      <!-- Sweeping translucent solar-sail wings -->
      <path d="M 45 -18 C -20 -185, -165 -215, -245 -125
               C -175 -75, -120 -18, -75 18 Z"
            fill="url(#chromeRose)" opacity="0.88" stroke="#ffe0b2" stroke-width="2.4"/>
      <path d="M 45 24 C -10 175, -145 205, -230 132
               C -160 85, -110 38, -75 18 Z"
            fill="url(#chromeRose)" opacity="0.82" stroke="#ffd180" stroke-width="2.4"/>
      <!-- Translucent gold wing veins -->
      <path d="M 20 -12 Q -95 -115, -210 -118" fill="none" stroke="#fff3c4" stroke-width="2.0" opacity="0.85"/>
      <path d="M 20 16 Q -90 112, -195 120" fill="none" stroke="#fff3c4" stroke-width="2.0" opacity="0.85"/>
      <!-- Segmented rose-chrome spine & head -->
      <path d="M -310 22 Q -170 46, -40 16 Q 95 -18, 225 -6
               Q 135 28, -35 42 Q -175 64, -310 22 Z"
            fill="url(#chromeGold)" stroke="#ffffff" stroke-width="2.2"/>
      <!-- Crowned dragon-manta head -->
      <polygon points="245,-8 188,-42 155,-12 188,26" fill="url(#chromeRose)" stroke="#ffffff" stroke-width="2.2"/>
      <polygon points="195,-26 142,-78 168,-22" fill="url(#chromeGold)"/>
      <polygon points="195,18 148,66 168,14" fill="url(#chromeGold)"/>
      <circle cx="204" cy="-6" r="7" fill="#66ffff" filter="url(#blur4)"/>
      <circle cx="204" cy="-6" r="3.5" fill="#ffffff"/>
      <!-- Constellation spine nodes -->
      {svg_star_flare(130, 2, 22, "#ffffff", "#ffcc66")}
      {svg_star_flare(45, 10, 26, "#ffffff", "#ff66aa")}
      {svg_star_flare(-55, 24, 22, "#ffffff", "#ffcc66")}
      {svg_star_flare(-155, 36, 18, "#ffffff", "#ff8844")}
    </g>
    """


# =============================================================================
# 8 DISTINCT SCENES
# =============================================================================

def build_scene_1(work: Path) -> dict:
    """Scene 1: The Awakening on the Nebula Cliff (Indigo / Electric Magenta / Cyan-Gold)."""
    rng = random.Random(101)
    bg_defs = common_defs() + """
    <linearGradient id="sky1" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#07031c"/>
      <stop offset="45%" stop-color="#1e0a4a"/>
      <stop offset="80%" stop-color="#4d0f66"/>
      <stop offset="100%" stop-color="#0d1438"/>
    </linearGradient>
    <radialGradient id="planet1" cx="35%" cy="32%" r="68%">
      <stop offset="0%" stop-color="#a8ffff"/>
      <stop offset="38%" stop-color="#28b8d6"/>
      <stop offset="76%" stop-color="#163573"/>
      <stop offset="100%" stop-color="#070b24"/>
    </radialGradient>
    """
    bg_body = f"""
    <rect width="{BG_W}" height="{BG_H}" fill="url(#sky1)"/>
    {svg_nebula_clouds(rng, BG_W * 0.45, BG_H * 0.34, 340, 290, ["#ff2eb8", "#7b2cff", "#00e5ff", "#ff6bd6"], 14)}
    {svg_starfield(rng, BG_W, BG_H, 140, ["#ffffff", "#9ef8ff", "#ffb3f0", "#ffe680"], 12)}
    <!-- Massive ringed turquoise gas giant -->
    <g transform="translate({BG_W * 0.64:.1f}, {BG_H * 0.25:.1f})">
      <circle cx="0" cy="0" r="195" fill="#00e5ff" opacity="0.22" filter="url(#blur24)"/>
      <circle cx="0" cy="0" r="165" fill="url(#planet1)" stroke="#88f7ff" stroke-width="2" opacity="0.96"/>
      <ellipse cx="0" cy="10" rx="310" ry="62" fill="none" stroke="url(#chromeH)" stroke-width="18"
               opacity="0.72" transform="rotate(-18)"/>
      <ellipse cx="0" cy="10" rx="270" ry="50" fill="none" stroke="#ff7ef5" stroke-width="5"
               opacity="0.85" transform="rotate(-18)"/>
    </g>
    """

    mid_body = f"""
    <!-- Floating amethyst crystal shards in mid-sky -->
    <g opacity="0.92">
      <polygon points="120,620 155,510 190,620 155,705" fill="url(#chromeV)" stroke="#ff99f0" stroke-width="2"/>
      <polygon points="685,680 715,595 745,680 715,745" fill="url(#chromeV)" stroke="#88f7ff" stroke-width="2"/>
      <polygon points="190,820 212,765 234,820 212,865" fill="url(#chromeGold)" stroke="#ffffff" stroke-width="1.5"/>
    </g>
    """

    fg_body = f"""
    <!-- Jagged obsidian & amethyst floating cliff -->
    <polygon points="0,1408 0,1045 140,995 275,952 465,948 625,998 792,1075 792,1408"
             fill="#0b0622" stroke="#9f55ff" stroke-width="3"/>
    <polygon points="140,995 275,952 465,948 395,1120 215,1145"
             fill="#1b0d47" opacity="0.9"/>
    <polygon points="465,948 625,998 792,1075 610,1240 395,1120"
             fill="#120933" opacity="0.95"/>
    <!-- Glowing crystal clusters on cliff edge -->
    <polygon points="78,1035 112,920 148,1035" fill="url(#chromeV)" stroke="#7ef9ff" stroke-width="2"/>
    <polygon points="118,1048 158,958 188,1048" fill="url(#chromeRose)" stroke="#ffc4f8" stroke-width="1.8"/>
    <polygon points="620,1042 662,925 705,1042" fill="url(#chromeV)" stroke="#7ef9ff" stroke-width="2"/>
    <!-- Energy arc from Traveller's left hand into the rotating sigil -->
    <path d="M 225,645 Q 235,555 295,485" fill="none" stroke="#00f6ff" stroke-width="10" opacity="0.45" filter="url(#blur10)"/>
    <path d="M 225,645 Q 235,555 295,485" fill="none" stroke="#ffffff" stroke-width="2.6" opacity="0.92"/>
    <!-- Hero Hooded Traveller -->
    {svg_hooded_traveller(375, 795, 1.05, pose="cliff_hero", rim="#55f7ff", eye="#ffe266", staff_glow="#00f6ff")}
    """

    rasterize_svg(svg_wrap(BG_W, BG_H, bg_defs, bg_body), work / "s1_bg.svg", work / "s1_bg.png")
    rasterize_svg(svg_wrap(BG_W, BG_H, common_defs(), mid_body), work / "s1_mid.svg", work / "s1_mid.png")
    rasterize_svg(svg_sacred_sigil(SIGIL_SIZE, "#00f6ff", "#ff66e5", "awakening"), work / "s1_sig.svg", work / "s1_sig.png")
    rasterize_svg(svg_wrap(FG_W, FG_H, common_defs(), fg_body), work / "s1_fg.svg", work / "s1_fg.png")
    rasterize_svg(svg_sparks_layer(101, ["#00f6ff", "#ff77e9", "#ffe680"]), work / "s1_spk.svg", work / "s1_spk.png")

    return {
        "bg": work / "s1_bg.png",
        "mid": work / "s1_mid.png",
        "sigil": work / "s1_sig.png",
        "fg": work / "s1_fg.png",
        "sparks": work / "s1_spk.png",
        "zp": f"z='1.02+0.09*on/{SCENE_FRAMES}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)-18*on/{SCENE_FRAMES}'",
        "mid_xy": ("(W-w)/2 + 16*sin(t*0.7)", "(H-h)/2 + 18*cos(t*0.55)"),
        "sigil_pos": (268, 415),
        "sigil_speed": 0.38,
        "fg_xy": ("(W-w)/2 - 12*t/7.5", "(H-h)/2 + 16 - 14*t/7.5"),
    }


def build_scene_2(work: Path) -> dict:
    """Scene 2: The Chrome Obelisk Gate (Solar Amber / Burnished Copper / Liquid Chrome)."""
    rng = random.Random(202)
    bg_defs = common_defs() + """
    <linearGradient id="sky2" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#170b24"/>
      <stop offset="30%" stop-color="#6e2412"/>
      <stop offset="56%" stop-color="#e87a24"/>
      <stop offset="68%" stop-color="#ffd970"/>
      <stop offset="70%" stop-color="#143242"/>
      <stop offset="100%" stop-color="#06111c"/>
    </linearGradient>
    <radialGradient id="sun2" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="40%" stop-color="#ffe97d"/>
      <stop offset="80%" stop-color="#ff7a1a"/>
      <stop offset="100%" stop-color="#ff4d00" stop-opacity="0"/>
    </radialGradient>
    """
    # Perspective golden horizon grid on mirror water
    grid_lines = []
    hy = int(BG_H * 0.68)
    for k in range(1, 13):
        yy = hy + int((k ** 1.65) * 9.5)
        if yy < BG_H:
            grid_lines.append(
                f'<line x1="0" y1="{yy}" x2="{BG_W}" y2="{yy}" stroke="#ffcf66" stroke-width="1.6" opacity="0.38"/>'
            )
    for k in range(-7, 8):
        x_bot = BG_W / 2 + k * 145
        grid_lines.append(
            f'<line x1="{BG_W/2:.1f}" y1="{hy}" x2="{x_bot:.1f}" y2="{BG_H}" stroke="#ffcf66" stroke-width="1.4" opacity="0.32"/>'
        )
    grid_s = "\n".join(grid_lines)

    bg_body = f"""
    <rect width="{BG_W}" height="{BG_H}" fill="url(#sky2)"/>
    {svg_nebula_clouds(rng, BG_W * 0.5, BG_H * 0.28, 360, 220, ["#ff8c2b", "#ff4568", "#ffdf70", "#9e2a6b"], 12)}
    {svg_starfield(rng, BG_W, int(BG_H * 0.58), 95, ["#fff6cc", "#ffcf80", "#ffffff"], 8)}
    <!-- Blazing molten sun at horizon -->
    <circle cx="{BG_W/2:.1f}" cy="{hy - 30}" r="220" fill="url(#sun2)" opacity="0.9"/>
    <!-- Shimmering water reflection column -->
    <rect x="{BG_W/2 - 110:.1f}" y="{hy}" width="220" height="{BG_H - hy}" fill="#ffbe55" opacity="0.22" filter="url(#blur24)"/>
    {grid_s}
    """

    mid_body = f"""
    <!-- Twin leaning faceted Chrome Obelisks -->
    <g>
      <!-- Left Obelisk -->
      <polygon points="105,1055 215,310 278,245 312,320 262,1055"
               fill="url(#chromeH)" stroke="#fff2cc" stroke-width="2.6"/>
      <polygon points="278,245 312,320 262,1055 225,1055"
               fill="#1a122e" opacity="0.55"/>
      <!-- Right Obelisk -->
      <polygon points="759,1055 649,310 586,245 552,320 602,1055"
               fill="url(#chromeH)" stroke="#fff2cc" stroke-width="2.6"/>
      <polygon points="586,245 552,320 602,1055 639,1055"
               fill="#1a122e" opacity="0.55"/>
      <!-- Glowing rune stripes down obelisks -->
      <line x1="252" y1="330" x2="215" y2="995" stroke="#ffdf66" stroke-width="3.5" opacity="0.85"/>
      <line x1="612" y1="330" x2="649" y2="995" stroke="#ffdf66" stroke-width="3.5" opacity="0.85"/>
      <!-- Starry rift inside portal -->
      <circle cx="{BG_W/2:.1f}" cy="640" r="158" fill="#090726" stroke="url(#chromeGold)" stroke-width="8"/>
      <circle cx="{BG_W/2:.1f}" cy="640" r="138" fill="#1b1464" opacity="0.8" filter="url(#blur10)"/>
      {svg_star_flare(BG_W/2, 640, 88, "#ffffff", "#ffd966")}
    </g>
    """

    fg_body = f"""
    <!-- Floating Crescent Skiff & Traveller approaching the Gate -->
    <g transform="translate(396, 1140)">
      <!-- Water reflection -->
      <ellipse cx="0" cy="82" rx="195" ry="26" fill="#ffcf66" opacity="0.32" filter="url(#blur10)"/>
      <!-- Crescent chrome skiff hull -->
      <path d="M -185 8 Q 0 95, 185 8 Q 0 42, -185 8 Z"
            fill="url(#chromeGold)" stroke="#fff8d6" stroke-width="2.6"/>
      <path d="M -155 18 Q 0 72, 155 18" fill="none" stroke="#66ffff" stroke-width="3" opacity="0.85"/>
    </g>
    {svg_hooded_traveller(396, 1020, 0.72, pose="skiff", rim="#ffd966", eye="#66ffff", staff_glow="#ffdf66")}
    """

    rasterize_svg(svg_wrap(BG_W, BG_H, bg_defs, bg_body), work / "s2_bg.svg", work / "s2_bg.png")
    rasterize_svg(svg_wrap(BG_W, BG_H, common_defs(), mid_body), work / "s2_mid.svg", work / "s2_mid.png")
    rasterize_svg(svg_sacred_sigil(SIGIL_SIZE, "#ffdf66", "#55f7ff", "portal"), work / "s2_sig.svg", work / "s2_sig.png")
    rasterize_svg(svg_wrap(FG_W, FG_H, common_defs(), fg_body), work / "s2_fg.svg", work / "s2_fg.png")
    rasterize_svg(svg_sparks_layer(202, ["#ffe680", "#ff9944", "#ffffff"]), work / "s2_spk.svg", work / "s2_spk.png")

    return {
        "bg": work / "s2_bg.png",
        "mid": work / "s2_mid.png",
        "sigil": work / "s2_sig.png",
        "fg": work / "s2_fg.png",
        "sparks": work / "s2_spk.png",
        "zp": f"z='1.0+0.10*on/{SCENE_FRAMES}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
        "mid_xy": ("(W-w)/2", "(H-h)/2 - 10*t/7.5"),
        "sigil_pos": (360, 520),
        "sigil_speed": -0.32,
        "fg_xy": ("(W-w)/2 + 12*sin(t*0.9)", "(H-h)/2 + 12*cos(t*0.7) - 18*t/7.5"),
    }


def build_scene_3(work: Path) -> dict:
    """Scene 3: The Emerald Crystal Cavern & Prism Familiar (Emerald / Mint-Cyan / Violet)."""
    rng = random.Random(303)
    bg_defs = common_defs() + """
    <linearGradient id="sky3" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#031418"/>
      <stop offset="45%" stop-color="#063632"/>
      <stop offset="80%" stop-color="#0e4a47"/>
      <stop offset="100%" stop-color="#061224"/>
    </linearGradient>
    """
    bg_body = f"""
    <rect width="{BG_W}" height="{BG_H}" fill="url(#sky3)"/>
    {svg_nebula_clouds(rng, BG_W * 0.5, BG_H * 0.45, 340, 380, ["#00ffaa", "#22e6ff", "#8844ff", "#00cc88"], 14)}
    {svg_starfield(rng, BG_W, BG_H, 110, ["#a8ffee", "#ffffff", "#c89eff", "#66ffd9"], 10)}
    <!-- Colossal background crystal spires -->
    <polygon points="0,1536 0,580 185,420 295,620 220,1536" fill="url(#chromeEmerald)" opacity="0.65" stroke="#88ffee" stroke-width="2"/>
    <polygon points="864,1536 864,520 675,380 570,580 650,1536" fill="url(#chromeEmerald)" opacity="0.65" stroke="#88ffee" stroke-width="2"/>
    <polygon points="230,0 320,310 410,0" fill="url(#chromeV)" opacity="0.55" stroke="#a8ffee" stroke-width="2"/>
    <polygon points="520,0 600,260 690,0" fill="url(#chromeEmerald)" opacity="0.55" stroke="#a8ffee" stroke-width="2"/>
    """

    # Prism Familiar hovering in the center
    mid_body = f"""
    {svg_prism_familiar(BG_W / 2, BG_H * 0.44, 1.32, glow="#48ffd5")}
    """

    fg_body = f"""
    <!-- Foreground framing translucent quartz spires -->
    <polygon points="-20,1408 -20,860 155,740 245,960 145,1408"
             fill="url(#chromeEmerald)" stroke="#c8fff4" stroke-width="2.8" opacity="0.92"/>
    <polygon points="812,1408 812,840 640,720 555,950 655,1408"
             fill="url(#chromeEmerald)" stroke="#c8fff4" stroke-width="2.8" opacity="0.92"/>
    <!-- Glowing rune stepping stones at bottom -->
    <ellipse cx="396" cy="1185" rx="215" ry="48" fill="#072b2e" stroke="#48ffd5" stroke-width="3.2"/>
    <ellipse cx="396" cy="1185" rx="155" ry="30" fill="none" stroke="#c89eff" stroke-width="2" stroke-dasharray="12 8"/>
    <ellipse cx="396" cy="1185" rx="115" ry="20" fill="#48ffd5" opacity="0.35" filter="url(#blur10)"/>
    """

    rasterize_svg(svg_wrap(BG_W, BG_H, bg_defs, bg_body), work / "s3_bg.svg", work / "s3_bg.png")
    rasterize_svg(svg_wrap(BG_W, BG_H, common_defs(), mid_body), work / "s3_mid.svg", work / "s3_mid.png")
    rasterize_svg(svg_sacred_sigil(SIGIL_SIZE, "#48ffd5", "#b87cff", "awakening"), work / "s3_sig.svg", work / "s3_sig.png")
    rasterize_svg(svg_wrap(FG_W, FG_H, common_defs(), fg_body), work / "s3_fg.svg", work / "s3_fg.png")
    rasterize_svg(svg_sparks_layer(303, ["#48ffd5", "#b87cff", "#ffffff"]), work / "s3_spk.svg", work / "s3_spk.png")

    return {
        "bg": work / "s3_bg.png",
        "mid": work / "s3_mid.png",
        "sigil": work / "s3_sig.png",
        "fg": work / "s3_fg.png",
        "sparks": work / "s3_spk.png",
        "zp": f"z='1.04+0.06*on/{SCENE_FRAMES}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)+24-48*on/{SCENE_FRAMES}'",
        "mid_xy": ("(W-w)/2 + 12*sin(t*1.1)", "(H-h)/2 + 22*sin(t*1.5)"),
        "sigil_pos": (360, 560),
        "sigil_speed": 0.42,
        "fg_xy": ("(W-w)/2", "(H-h)/2 + 10*sin(t*0.6)"),
    }


def build_scene_4(work: Path) -> dict:
    """Scene 4: The Celestial Orrery of Rings (Midnight Sapphire / Chrome / Neon Cyan)."""
    rng = random.Random(404)
    bg_defs = common_defs() + """
    <linearGradient id="sky4" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#03071c"/>
      <stop offset="50%" stop-color="#0a1f5c"/>
      <stop offset="100%" stop-color="#050b29"/>
    </linearGradient>
    """
    bg_body = f"""
    <rect width="{BG_W}" height="{BG_H}" fill="url(#sky4)"/>
    {svg_nebula_clouds(rng, BG_W * 0.5, BG_H * 0.38, 360, 320, ["#00aaff", "#3355ff", "#00f6ff", "#a64dff"], 14)}
    {svg_starfield(rng, BG_W, BG_H, 160, ["#ffffff", "#88e6ff", "#b8c4ff", "#ff88f5"], 12)}
    <!-- Cosmic constellation orbit arcs -->
    <circle cx="{BG_W/2:.1f}" cy="{BG_H * 0.37:.1f}" r="360" fill="none" stroke="#44ccff" stroke-width="1.5" stroke-dasharray="8 12" opacity="0.5"/>
    <circle cx="{BG_W/2:.1f}" cy="{BG_H * 0.37:.1f}" r="295" fill="none" stroke="#ff66e5" stroke-width="1.4" opacity="0.45"/>
    """

    mid_body = f"""
    <!-- Blazing white-blue star-heart of the Orrery -->
    <circle cx="{BG_W/2:.1f}" cy="{BG_H * 0.37:.1f}" r="140" fill="#00e5ff" opacity="0.45" filter="url(#blur24)"/>
    <circle cx="{BG_W/2:.1f}" cy="{BG_H * 0.37:.1f}" r="62" fill="#e8ffff" stroke="#ffffff" stroke-width="3"/>
    {svg_star_flare(BG_W/2, BG_H * 0.37, 130, "#ffffff", "#00e5ff")}
    <!-- Orbiting miniature planets -->
    <circle cx="{BG_W/2 - 220:.1f}" cy="{BG_H * 0.37 - 150:.1f}" r="28" fill="url(#chromeRose)" stroke="#ffffff" stroke-width="2"/>
    <circle cx="{BG_W/2 + 235:.1f}" cy="{BG_H * 0.37 + 125:.1f}" r="34" fill="url(#chromeGold)" stroke="#ffffff" stroke-width="2"/>
    <polygon points="{BG_W/2 + 195:.1f},{BG_H * 0.37 - 210:.1f} {BG_W/2 + 225:.1f},{BG_H * 0.37 - 165:.1f} {BG_W/2 + 195:.1f},{BG_H * 0.37 - 120:.1f} {BG_W/2 + 165:.1f},{BG_H * 0.37 - 165:.1f}"
             fill="url(#chromeV)" stroke="#ffffff" stroke-width="2"/>
    """

    fg_body = f"""
    <!-- Floating circular astral dais at bottom -->
    <ellipse cx="396" cy="1175" rx="230" ry="52" fill="url(#chromeH)" stroke="#88f7ff" stroke-width="3"/>
    <ellipse cx="396" cy="1165" rx="195" ry="38" fill="#0b1542" stroke="#00f6ff" stroke-width="2.4"/>
    <!-- Traveller channeling starlight upward into the Orrery -->
    {svg_hooded_traveller(396, 1020, 0.85, pose="orrery_caster", rim="#00f6ff", eye="#ffffff", staff_glow="#00f6ff")}
    """

    rasterize_svg(svg_wrap(BG_W, BG_H, bg_defs, bg_body), work / "s4_bg.svg", work / "s4_bg.png")
    rasterize_svg(svg_wrap(BG_W, BG_H, common_defs(), mid_body), work / "s4_mid.svg", work / "s4_mid.png")
    rasterize_svg(svg_sacred_sigil(SIGIL_SIZE, "#00f6ff", "#ff66e5", "orrery"), work / "s4_sig.svg", work / "s4_sig.png")
    rasterize_svg(svg_sacred_sigil(SIGIL_SIZE, "#ffe066", "#88f7ff", "compass"), work / "s4_sig2.svg", work / "s4_sig2.png")
    rasterize_svg(svg_wrap(FG_W, FG_H, common_defs(), fg_body), work / "s4_fg.svg", work / "s4_fg.png")
    rasterize_svg(svg_sparks_layer(404, ["#00f6ff", "#ffffff", "#ff88f5"]), work / "s4_spk.svg", work / "s4_spk.png")

    return {
        "bg": work / "s4_bg.png",
        "mid": work / "s4_mid.png",
        "sigil": work / "s4_sig.png",
        "sigil2": work / "s4_sig2.png",
        "fg": work / "s4_fg.png",
        "sparks": work / "s4_spk.png",
        "zp": f"z='1.10-0.08*on/{SCENE_FRAMES}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
        "mid_xy": ("(W-w)/2", "(H-h)/2 + 12*sin(t*0.8)"),
        "sigil_pos": (360, 470),
        "sigil_speed": 0.48,
        "sigil2_speed": -0.35,
        "fg_xy": ("(W-w)/2", "(H-h)/2 + 8*cos(t*0.9)"),
    }


def build_scene_5(work: Path) -> dict:
    """Scene 5: The Crimson Solar Leviathan (Fiery Crimson / Rose-Gold / Sunset Plasma)."""
    rng = random.Random(505)
    bg_defs = common_defs() + """
    <linearGradient id="sky5" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1c0310"/>
      <stop offset="45%" stop-color="#690b28"/>
      <stop offset="78%" stop-color="#b8321a"/>
      <stop offset="100%" stop-color="#290717"/>
    </linearGradient>
    """
    bg_body = f"""
    <rect width="{BG_W}" height="{BG_H}" fill="url(#sky5)"/>
    {svg_nebula_clouds(rng, BG_W * 0.52, BG_H * 0.36, 360, 310, ["#ff3355", "#ff9933", "#ff55aa", "#ffdd66"], 15)}
    {svg_starfield(rng, BG_W, BG_H, 120, ["#fff2cc", "#ffaa88", "#ffffff", "#ff88cc"], 10)}
    <!-- Radiant solar flare rays -->
    <polygon points="864,0 240,680 420,760 864,180" fill="#ffcf66" opacity="0.16" filter="url(#blur24)"/>
    <polygon points="864,120 120,940 280,1010 864,340" fill="#ff6688" opacity="0.14" filter="url(#blur24)"/>
    """

    mid_body = f"""
    <!-- Sweeping Crimson Solar Leviathan -->
    {svg_solar_leviathan(BG_W * 0.52, BG_H * 0.39, 1.38)}
    """

    fg_body = f"""
    <!-- Floating volcanic asteroid spire at bottom-left -->
    <polygon points="40,1408 115,1095 295,1045 450,1115 385,1408"
             fill="#1f0714" stroke="#ff8855" stroke-width="2.8"/>
    <polygon points="115,1095 295,1045 255,1235 95,1260" fill="#3b0d20" opacity="0.85"/>
    <!-- Traveller summoning protective turquoise shield-sigil -->
    {svg_hooded_traveller(255, 925, 0.86, pose="shield_caster", rim="#ffbb66", eye="#55f7ff", staff_glow="#48ffd5")}
    """

    rasterize_svg(svg_wrap(BG_W, BG_H, bg_defs, bg_body), work / "s5_bg.svg", work / "s5_bg.png")
    rasterize_svg(svg_wrap(BG_W, BG_H, common_defs(), mid_body), work / "s5_mid.svg", work / "s5_mid.png")
    rasterize_svg(svg_sacred_sigil(SIGIL_SIZE, "#48ffd5", "#ffe066", "shield"), work / "s5_sig.svg", work / "s5_sig.png")
    rasterize_svg(svg_wrap(FG_W, FG_H, common_defs(), fg_body), work / "s5_fg.svg", work / "s5_fg.png")
    rasterize_svg(svg_sparks_layer(505, ["#ffcf66", "#ff6688", "#48ffd5"]), work / "s5_spk.svg", work / "s5_spk.png")

    return {
        "bg": work / "s5_bg.png",
        "mid": work / "s5_mid.png",
        "sigil": work / "s5_sig.png",
        "fg": work / "s5_fg.png",
        "sparks": work / "s5_spk.png",
        "zp": f"z='1.03+0.07*on/{SCENE_FRAMES}':x='iw/2-(iw/zoom/2)-20+40*on/{SCENE_FRAMES}':y='ih/2-(ih/zoom/2)'",
        "mid_xy": ("(W-w)/2 - 42 + 12*t", "(H-h)/2 + 16*sin(t*0.9) - 4*t"),
        "sigil_pos": (395, 765),
        "sigil_speed": -0.52,
        "fg_xy": ("(W-w)/2 - 8*t/7.5", "(H-h)/2 + 8*cos(t*0.7)"),
    }


def build_scene_6(work: Path) -> dict:
    """Scene 6: The Synthwave Pyramid Citadel (Hot Pink / Electric Purple / Laser Cyan)."""
    rng = random.Random(606)
    bg_defs = common_defs() + """
    <linearGradient id="sky6" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0a0324"/>
      <stop offset="35%" stop-color="#3d0b66"/>
      <stop offset="60%" stop-color="#d91e85"/>
      <stop offset="70%" stop-color="#ff9955"/>
      <stop offset="71%" stop-color="#140736"/>
      <stop offset="100%" stop-color="#050217"/>
    </linearGradient>
    <linearGradient id="retroSun" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#fff488"/>
      <stop offset="48%" stop-color="#ff5e9c"/>
      <stop offset="100%" stop-color="#9e1eff"/>
    </linearGradient>
    """
    hy = int(BG_H * 0.70)
    # Retro striped sunset orb
    stripes = []
    for k in range(6):
        sy = hy - 210 + k * 28
        sh = 4 + k * 2.5
        stripes.append(f'<rect x="{BG_W/2 - 230:.1f}" y="{sy:.1f}" width="460" height="{sh:.1f}" fill="#3d0b66" opacity="0.82"/>')
    # Neon cyan perspective grid
    grid = []
    for k in range(1, 13):
        yy = hy + int((k ** 1.62) * 9.5)
        if yy < BG_H:
            grid.append(f'<line x1="0" y1="{yy}" x2="{BG_W}" y2="{yy}" stroke="#00f6ff" stroke-width="2" opacity="0.55"/>')
    for k in range(-7, 8):
        xb = BG_W / 2 + k * 140
        grid.append(f'<line x1="{BG_W/2:.1f}" y1="{hy}" x2="{xb:.1f}" y2="{BG_H}" stroke="#00f6ff" stroke-width="1.6" opacity="0.45"/>')

    bg_body = f"""
    <rect width="{BG_W}" height="{BG_H}" fill="url(#sky6)"/>
    {svg_nebula_clouds(rng, BG_W * 0.5, BG_H * 0.25, 350, 220, ["#ff2eb8", "#8833ff", "#00f6ff"], 10)}
    {svg_starfield(rng, BG_W, hy - 40, 110, ["#ffffff", "#88f7ff", "#ff99e6"], 9)}
    <!-- Retro-striped synthwave orb -->
    <circle cx="{BG_W/2:.1f}" cy="{hy - 135}" r="215" fill="url(#retroSun)" opacity="0.95"/>
    {"".join(stripes)}
    <!-- Distant jagged synthwave mountain silhouettes -->
    <polygon points="0,{hy} 120,{hy-95} 230,{hy-35} 360,{hy-115} 510,{hy-40} 670,{hy-105} 864,{hy-30} 864,{hy}"
             fill="#120533" stroke="#ff55cc" stroke-width="2"/>
    {"".join(grid)}
    """

    mid_body = f"""
    <!-- Prismatic cyan-pink starlight beam -->
    <rect x="{BG_W/2 - 36:.1f}" y="685" width="72" height="540" fill="#00f6ff" opacity="0.32" filter="url(#blur24)"/>
    <rect x="{BG_W/2 - 12:.1f}" y="685" width="24" height="540" fill="#ffffff" opacity="0.88"/>
    <!-- Inverted Floating Chrome Pyramid -->
    <g>
      <polygon points="{BG_W/2 - 225:.1f},345 {BG_W/2 + 225:.1f},345 {BG_W/2:.1f},755"
               fill="url(#chromeV)" stroke="#ffffff" stroke-width="3.2"/>
      <polygon points="{BG_W/2:.1f},345 {BG_W/2 + 225:.1f},345 {BG_W/2:.1f},755"
               fill="#1a0840" opacity="0.45"/>
      <polygon points="{BG_W/2 - 225:.1f},345 {BG_W/2:.1f},275 {BG_W/2 + 225:.1f},345 {BG_W/2:.1f},385"
               fill="url(#chromeH)" stroke="#ff99f0" stroke-width="2.4"/>
      {svg_star_flare(BG_W/2, 755, 62, "#ffffff", "#00f6ff")}
    </g>
    <!-- Orbiting floating chrome spheres -->
    <circle cx="{BG_W/2 - 245:.1f}" cy="585" r="36" fill="url(#chromeV)" stroke="#ffffff" stroke-width="2.2"/>
    <circle cx="{BG_W/2 + 245:.1f}" cy="535" r="42" fill="url(#chromeRose)" stroke="#ffffff" stroke-width="2.2"/>
    <circle cx="{BG_W/2 - 180:.1f}" cy="790" r="24" fill="url(#chromeGold)" stroke="#ffffff" stroke-width="1.8"/>
    """

    fg_body = f"""
    <!-- Stepped obsidian temple altar at base -->
    <polygon points="85,1408 165,1195 627,1195 707,1408" fill="#120630" stroke="#00f6ff" stroke-width="3"/>
    <polygon points="185,1195 235,1135 557,1135 607,1195" fill="#1d0b4a" stroke="#ff55cc" stroke-width="2.6"/>
    <polygon points="275,1135 305,1090 487,1090 517,1135" fill="#2c126b" stroke="#00f6ff" stroke-width="2.4"/>
    <ellipse cx="396" cy="1090" rx="95" ry="18" fill="#00f6ff" opacity="0.55" filter="url(#blur10)"/>
    """

    rasterize_svg(svg_wrap(BG_W, BG_H, bg_defs, bg_body), work / "s6_bg.svg", work / "s6_bg.png")
    rasterize_svg(svg_wrap(BG_W, BG_H, common_defs(), mid_body), work / "s6_mid.svg", work / "s6_mid.png")
    rasterize_svg(svg_sacred_sigil(SIGIL_SIZE, "#ff44cc", "#00f6ff", "portal"), work / "s6_sig.svg", work / "s6_sig.png")
    rasterize_svg(svg_wrap(FG_W, FG_H, common_defs(), fg_body), work / "s6_fg.svg", work / "s6_fg.png")
    rasterize_svg(svg_sparks_layer(606, ["#00f6ff", "#ff55cc", "#fff488"]), work / "s6_spk.svg", work / "s6_spk.png")

    return {
        "bg": work / "s6_bg.png",
        "mid": work / "s6_mid.png",
        "sigil": work / "s6_sig.png",
        "fg": work / "s6_fg.png",
        "sparks": work / "s6_spk.png",
        "zp": f"z='1.0+0.10*on/{SCENE_FRAMES}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
        "mid_xy": ("(W-w)/2", "(H-h)/2 + 18*sin(t*1.2)"),
        "sigil_pos": (360, 465),
        "sigil_speed": 0.34,
        "fg_xy": ("(W-w)/2", "(H-h)/2 + 12 - 14*t/7.5"),
    }


def build_scene_7(work: Path) -> dict:
    """Scene 7: The Astral Weaving Spell (Pearl-White / Lavender-Violet / Turquoise-Gold)."""
    rng = random.Random(707)
    bg_defs = common_defs() + """
    <radialGradient id="sky7" cx="50%" cy="46%" r="68%">
      <stop offset="0%" stop-color="#f0e8ff"/>
      <stop offset="22%" stop-color="#9e6bff"/>
      <stop offset="56%" stop-color="#2c126b"/>
      <stop offset="100%" stop-color="#090421"/>
    </radialGradient>
    """
    bg_body = f"""
    <rect width="{BG_W}" height="{BG_H}" fill="url(#sky7)"/>
    {svg_nebula_clouds(rng, BG_W * 0.5, BG_H * 0.45, 360, 360, ["#d8b4ff", "#48ffd5", "#ffe088", "#b366ff"], 14)}
    {svg_starfield(rng, BG_W, BG_H, 130, ["#ffffff", "#e8d8ff", "#88fff0", "#fff2aa"], 12)}
    """

    mid_body = f"""
    <!-- Spiraling ribbons of star-magic -->
    <path d="M 60 1120 C 160 720, 740 820, 790 360" fill="none" stroke="#48ffd5" stroke-width="14" opacity="0.38" filter="url(#blur10)"/>
    <path d="M 60 1120 C 160 720, 740 820, 790 360" fill="none" stroke="#ffffff" stroke-width="3" opacity="0.9"/>
    <path d="M 804 1140 C 700 720, 120 820, 80 340" fill="none" stroke="#ffe066" stroke-width="14" opacity="0.38" filter="url(#blur10)"/>
    <path d="M 804 1140 C 700 720, 120 820, 80 340" fill="none" stroke="#ffffff" stroke-width="3" opacity="0.9"/>
    """

    fg_body = f"""
    <!-- Hero Close-Up: Hooded Traveller weaving the Astral Diamond -->
    {svg_hooded_traveller(396, 865, 1.32, pose="closeup_weaver", rim="#c8a8ff", eye="#ffe666", staff_glow="#48ffd5")}
    """

    rasterize_svg(svg_wrap(BG_W, BG_H, bg_defs, bg_body), work / "s7_bg.svg", work / "s7_bg.png")
    rasterize_svg(svg_wrap(BG_W, BG_H, common_defs(), mid_body), work / "s7_mid.svg", work / "s7_mid.png")
    rasterize_svg(svg_sacred_sigil(SIGIL_SIZE, "#ffe066", "#48ffd5", "mandala"), work / "s7_sig.svg", work / "s7_sig.png")
    rasterize_svg(svg_sacred_sigil(SIGIL_SIZE, "#d8a8ff", "#ffffff", "awakening"), work / "s7_sig2.svg", work / "s7_sig2.png")
    rasterize_svg(svg_wrap(FG_W, FG_H, common_defs(), fg_body), work / "s7_fg.svg", work / "s7_fg.png")
    rasterize_svg(svg_sparks_layer(707, ["#ffffff", "#48ffd5", "#ffe066", "#d8a8ff"]), work / "s7_spk.svg", work / "s7_spk.png")

    return {
        "bg": work / "s7_bg.png",
        "mid": work / "s7_mid.png",
        "sigil": work / "s7_sig.png",
        "sigil2": work / "s7_sig2.png",
        "fg": work / "s7_fg.png",
        "sparks": work / "s7_spk.png",
        "zp": f"z='1.0+0.11*on/{SCENE_FRAMES}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
        "mid_xy": ("(W-w)/2 + 16*sin(t*1.0)", "(H-h)/2 + 16*cos(t*0.8)"),
        "sigil_pos": (360, 560),
        "sigil_speed": 0.62,
        "sigil2_speed": -0.44,
        "fg_xy": ("(W-w)/2", "(H-h)/2 + 12 - 14*t/7.5"),
    }


def build_scene_8(work: Path) -> dict:
    """Scene 8: The New Horizon — Remembered (Cosmic Teal-Indigo / Dawn Gold / Rose Aurora)."""
    rng = random.Random(808)
    bg_defs = common_defs() + """
    <linearGradient id="sky8" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#050d26"/>
      <stop offset="38%" stop-color="#0c3454"/>
      <stop offset="68%" stop-color="#b84a7c"/>
      <stop offset="88%" stop-color="#ffbe66"/>
      <stop offset="100%" stop-color="#171236"/>
    </linearGradient>
    <radialGradient id="moonA" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#fff9e6"/>
      <stop offset="55%" stop-color="#ffd280"/>
      <stop offset="100%" stop-color="#8a4468"/>
    </radialGradient>
    <radialGradient id="moonB" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#e0ffff"/>
      <stop offset="55%" stop-color="#66d9ff"/>
      <stop offset="100%" stop-color="#1a346b"/>
    </radialGradient>
    """
    bg_body = f"""
    <rect width="{BG_W}" height="{BG_H}" fill="url(#sky8)"/>
    {svg_nebula_clouds(rng, BG_W * 0.5, BG_H * 0.42, 380, 320, ["#ff77aa", "#ffcf66", "#33e6cc", "#7755ff"], 15)}
    {svg_starfield(rng, BG_W, BG_H, 160, ["#ffffff", "#fff0b3", "#9ef8ff", "#ffb3d9"], 12)}
    <!-- Sweeping golden-rose aurora ribbons -->
    <path d="M -40 460 Q 260 280, 520 420 T 910 310" fill="none" stroke="#ff99cc" stroke-width="54" opacity="0.34" filter="url(#blur24)"/>
    <path d="M -40 530 Q 280 370, 560 495 T 910 390" fill="none" stroke="#ffd970" stroke-width="44" opacity="0.32" filter="url(#blur24)"/>
    <!-- Twin moons above the newborn galaxy -->
    <circle cx="655" cy="315" r="105" fill="url(#moonA)" stroke="#fff4cc" stroke-width="2.2"/>
    <circle cx="215" cy="405" r="56" fill="url(#moonB)" stroke="#ccffff" stroke-width="1.8"/>
    """

    mid_body = f"""
    <!-- Prism Familiar returning, soaring beside the Traveller -->
    {svg_prism_familiar(BG_W * 0.72, BG_H * 0.44, 0.72, glow="#ffe066")}
    """

    fg_body = f"""
    <!-- Soaring crescent silver astral bridge arching into the cosmos -->
    <path d="M -20 1408 Q 220 1055, 510 1015 Q 680 995, 812 1030 L 812 1140 Q 590 1095, 360 1205 L 180 1408 Z"
          fill="url(#chromeH)" stroke="#fff2cc" stroke-width="3.0"/>
    <path d="M -20 1375 Q 225 1040, 510 1005 Q 680 985, 812 1020"
          fill="none" stroke="#66ffff" stroke-width="4" opacity="0.85"/>
    <!-- Hooded Traveller remembered: iconic 3/4 rear-side hero pose grounded on bridge -->
    {svg_hooded_traveller(310, 932, 1.02, pose="horizon_rear", rim="#ffd970", eye="#ffe666", staff_glow="#ffe066")}
    """

    rasterize_svg(svg_wrap(BG_W, BG_H, bg_defs, bg_body), work / "s8_bg.svg", work / "s8_bg.png")
    rasterize_svg(svg_wrap(BG_W, BG_H, common_defs(), mid_body), work / "s8_mid.svg", work / "s8_mid.png")
    rasterize_svg(svg_sacred_sigil(SIGIL_SIZE, "#ffe066", "#ff88cc", "compass"), work / "s8_sig.svg", work / "s8_sig.png")
    rasterize_svg(svg_wrap(FG_W, FG_H, common_defs(), fg_body), work / "s8_fg.svg", work / "s8_fg.png")
    rasterize_svg(svg_sparks_layer(808, ["#ffe680", "#ff99cc", "#88f7ff", "#ffffff"]), work / "s8_spk.svg", work / "s8_spk.png")

    return {
        "bg": work / "s8_bg.png",
        "mid": work / "s8_mid.png",
        "sigil": work / "s8_sig.png",
        "fg": work / "s8_fg.png",
        "sparks": work / "s8_spk.png",
        "zp": f"z='1.12-0.10*on/{SCENE_FRAMES}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
        "mid_xy": ("(W-w)/2 - 25 + 8*t", "(H-h)/2 + 14*sin(t*1.3) - 6*t"),
        "sigil_pos": (420, 370),
        "sigil_speed": 0.28,
        "fg_xy": ("(W-w)/2 + 8*t/7.5", "(H-h)/2 + 8*sin(t*0.6)"),
    }


def render_scene(idx: int, spec: dict, out_mp4: Path) -> None:
    """Compose and animate a single 7.5s scene with ffmpeg filter_complex."""
    inputs = [
        "-i", str(spec["bg"]),
        "-loop", "1", "-t", str(SCENE_DUR), "-framerate", str(FPS), "-i", str(spec["mid"]),
        "-loop", "1", "-t", str(SCENE_DUR), "-framerate", str(FPS), "-i", str(spec["sigil"]),
        "-loop", "1", "-t", str(SCENE_DUR), "-framerate", str(FPS), "-i", str(spec["fg"]),
        "-loop", "1", "-t", str(SCENE_DUR), "-framerate", str(FPS), "-i", str(spec["sparks"]),
    ]
    has_sig2 = "sigil2" in spec
    if has_sig2:
        inputs += ["-loop", "1", "-t", str(SCENE_DUR), "-framerate", str(FPS), "-i", str(spec["sigil2"])]

    sx, sy = spec["sigil_pos"]
    mx, my = spec["mid_xy"]
    fx, fy = spec["fg_xy"]
    spd = spec["sigil_speed"]

    fc = [
        f"[0:v]zoompan={spec['zp']}:d={SCENE_FRAMES}:s={WIDTH}x{HEIGHT}:fps={FPS},format=rgba[bg]",
        f"[1:v]format=rgba[mid]",
        f"[2:v]format=rgba,rotate='{spd}*t:c=none:ow={SIGIL_SIZE}:oh={SIGIL_SIZE}'[sig]",
        f"[3:v]format=rgba[fg]",
        f"[4:v]format=rgba,split=2[sp1][sp2]",
    ]
    if has_sig2:
        spd2 = spec["sigil2_speed"]
        fc.append(f"[5:v]format=rgba,rotate='{spd2}*t:c=none:ow={SIGIL_SIZE}:oh={SIGIL_SIZE}'[sig2]")

    fc.append(f"[bg][mid]overlay=x='{mx}':y='{my}':shortest=1[v1]")
    fc.append(f"[v1][sig]overlay=x='{sx - SIGIL_SIZE // 2}':y='{sy - SIGIL_SIZE // 2}':shortest=1[v2]")
    if has_sig2:
        fc.append(f"[v2][sig2]overlay=x='{sx - SIGIL_SIZE // 2}':y='{sy - SIGIL_SIZE // 2}':shortest=1[v2b]")
        prev = "v2b"
    else:
        prev = "v2"
    fc.append(f"[{prev}][fg]overlay=x='{fx}':y='{fy}':shortest=1[v3]")
    fc.append(f"[v3][sp1]overlay=x='0':y='mod(-30*t,{HEIGHT})-{HEIGHT}':shortest=1[v4]")
    fc.append(f"[v4][sp2]overlay=x='0':y='mod(-30*t,{HEIGHT})':shortest=1[v5]")
    fc.append(f"[v5]format=yuv420p[vout]")

    cmd = [
        FFMPEG, "-v", "error", "-y",
        *inputs,
        "-filter_complex", ";".join(fc),
        "-map", "[vout]",
        "-t", str(SCENE_DUR),
        "-r", str(FPS),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "19",
        "-threads", "2",
        "-pix_fmt", "yuv420p",
        str(out_mp4),
    ]
    run_cmd(cmd, f"render scene {idx}")


def render_synth_audio(work: Path, out_wav: Path) -> None:
    """Synthesize a 60-second 80s New Age cosmic synth-pad soundtrack with ffmpeg."""
    # 8 chords matching the 8 scenes (7.5s each): layered detuned sines + triangle shimmer
    chords = [
        (73.42, 110.00, 174.61, 220.00, 261.63, 329.63),  # Dm9
        (58.27, 87.31,  146.83, 220.00, 293.66, 349.23),  # Bbmaj7
        (49.00, 73.42,  116.54, 174.61, 220.00, 293.66),  # Gm9
        (65.41, 98.00,  146.83, 196.00, 246.94, 329.63),  # Cmaj9
        (43.65, 65.41,  110.00, 164.81, 220.00, 261.63),  # Fmaj7
        (77.78, 116.54, 196.00, 233.08, 293.66, 392.00),  # Ebmaj7
        (49.00, 98.00,  130.81, 196.00, 246.94, 293.66),  # Gsus4/9
        (73.42, 110.00, 185.00, 220.00, 277.18, 329.63),  # Dmaj9
    ]
    seg_files: list[Path] = []
    for idx, freqs in enumerate(chords, start=1):
        f0, f1, f2, f3, f4, f5 = freqs
        # Lush stereo detuned pad + soft triangle sub + shimmering crystalline high chime
        expr_l = (
            f"0.18*sin(2*PI*{f0}*t)"
            f"+0.12*(2/PI)*asin(sin(2*PI*{f1}*t))"
            f"+0.10*sin(2*PI*{f2 * 1.003:.3f}*t)"
            f"+0.09*sin(2*PI*{f3 * 0.997:.3f}*t)"
            f"+0.07*sin(2*PI*{f4 * 1.004:.3f}*t)*(0.6+0.4*sin(2*PI*0.28*t))"
            f"+0.045*sin(2*PI*{f5 * 2.0:.3f}*t)*(0.5+0.5*sin(2*PI*0.65*t+1.1))"
        )
        expr_r = (
            f"0.18*sin(2*PI*{f0}*t)"
            f"+0.12*(2/PI)*asin(sin(2*PI*{f1}*t))"
            f"+0.10*sin(2*PI*{f2 * 0.997:.3f}*t)"
            f"+0.09*sin(2*PI*{f3 * 1.003:.3f}*t)"
            f"+0.07*sin(2*PI*{f4 * 0.996:.3f}*t)*(0.6+0.4*cos(2*PI*0.26*t))"
            f"+0.045*sin(2*PI*{f5 * 2.0:.3f}*t)*(0.5+0.5*cos(2*PI*0.61*t+0.4))"
        )
        seg = work / f"aud_{idx}.wav"
        # Slow analog phaser sweep + warm lowpass + cosmic stereo echo + dreamy fades
        af = (
            f"lowpass=f=1800,"
            f"aphaser=in_gain=0.6:out_gain=0.8:delay=3.0:decay=0.45:speed=0.22:type=t,"
            f"aecho=0.8:0.75:320|540:0.35|0.25,"
            f"afade=t=in:st=0:d=0.45,afade=t=out:st={SCENE_DUR - 0.45:.2f}:d=0.45"
        )
        run_cmd(
            [
                FFMPEG, "-v", "error", "-y",
                "-f", "lavfi",
                "-i", f"aevalsrc='{expr_l}|{expr_r}':s=48000:d={SCENE_DUR}",
                "-af", af,
                str(seg),
            ],
            f"synth audio segment {idx}",
        )
        seg_files.append(seg)

    concat_txt = work / "aud_concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{p.as_posix()}'" for p in seg_files) + "\n",
        encoding="utf-8",
    )
    run_cmd(
        [
            FFMPEG, "-v", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-af", f"afade=t=in:st=0:d=1.2,afade=t=out:st={TOTAL_DUR - 1.8:.2f}:d=1.8,volume=0.85",
            str(out_wav),
        ],
        "concat audio",
    )


def main() -> None:
    repo_root = Path(__file__).resolve().parent
    out_video = repo_root / "video.mp4"

    builders = [
        build_scene_1,
        build_scene_2,
        build_scene_3,
        build_scene_4,
        build_scene_5,
        build_scene_6,
        build_scene_7,
        build_scene_8,
    ]

    with tempfile.TemporaryDirectory(prefix="astral_age_") as tmpdir:
        work = Path(tmpdir)
        scene_mp4s: list[Path] = [work / f"scene_{i}.mp4" for i in range(1, 9)]

        def build_and_render(idx: int, builder) -> None:
            print(f"Building & rendering scene {idx}/8...", flush=True)
            spec = builder(work)
            render_scene(idx, spec, scene_mp4s[idx - 1])
            print(f"Finished scene {idx}/8.", flush=True)

        workers = min(8, os.cpu_count() or 4)
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            futs = [
                pool.submit(build_and_render, i, b)
                for i, b in enumerate(builders, start=1)
            ]
            for fut in futs:
                fut.result()

        print("Synthesizing 60s original 80s New Age synth-pad audio...", flush=True)
        audio_wav = work / "soundtrack.wav"
        render_synth_audio(work, audio_wav)

        concat_txt = work / "vid_concat.txt"
        concat_txt.write_text(
            "\n".join(f"file '{p.as_posix()}'" for p in scene_mp4s) + "\n",
            encoding="utf-8",
        )
        raw_vid = work / "video_only.mp4"
        run_cmd(
            [
                FFMPEG, "-v", "error", "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-c", "copy",
                str(raw_vid),
            ],
            "concat video scenes",
        )

        print(f"Muxing final MP4 -> {out_video}", flush=True)
        run_cmd(
            [
                FFMPEG, "-v", "error", "-y",
                "-i", str(raw_vid),
                "-i", str(audio_wav),
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "192k",
                "-ar", "48000",
                "-movflags", "+faststart",
                "-shortest",
                str(out_video),
            ],
            "mux final video",
        )

    print(str(out_video))


if __name__ == "__main__":
    main()
