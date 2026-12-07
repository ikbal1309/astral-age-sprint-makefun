#!/usr/bin/env python3
"""Astral Age Sprint — procedural 80s New Age space magic fantasy video.

Generates a 45 s vertical (720x1280, 24 fps) MP4 entirely from code:
numpy/PIL-drawn nebulae, chrome geometry, glowing sigils, crystals, a
portal, and an original hooded traveller character; plus an original
synthesised synth-pad soundtrack (numpy -> WAV -> AAC via ffmpeg).

Everything is original: no stock footage, no borrowed music/art/characters.

Usage: python3 generate_video.py [--out video.mp4] [--seconds 45]
"""
import argparse
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280
FPS = 24
DUR = 45
N_SHOTS = 8
SHOT_FRAMES = int(DUR * FPS / N_SHOTS)  # 135

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# ---------------------------------------------------------------- palette
INK = (10, 6, 22)
GOLD = (255, 209, 102)
MAGENTA = (255, 46, 136)
PINK = (255, 122, 217)
CYAN = (0, 229, 255)
VIOLET = (123, 47, 255)
WHITE = (255, 255, 255)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def with_alpha(rgb, a):
    return (rgb[0], rgb[1], rgb[2], max(0, min(255, int(a))))


# ---------------------------------------------------------------- backgrounds
def nebula_bg(seed, top, mid, bot, blobs, star_n=260):
    """Vertical gradient + soft coloured nebula clouds + stars (numpy/PIL)."""
    rng = np.random.default_rng(seed)
    # vertical gradient top -> mid -> bot
    ys = np.linspace(0, 1, H)[:, None, None]
    top_a = np.array(top, dtype=float)
    mid_a = np.array(mid, dtype=float)
    bot_a = np.array(bot, dtype=float)
    grad = np.where(ys < 0.5,
                    top_a + (mid_a - top_a) * (ys * 2),
                    mid_a + (bot_a - mid_a) * ((ys - 0.5) * 2))
    grad = np.repeat(grad, W, axis=1)
    # soft clouds: low-res random fields, blurred + upscaled
    clouds = np.zeros((H, W, 3), dtype=float)
    for (color, strength) in blobs:
        small = rng.random((36, 20, 1)).astype(float)
        im = Image.fromarray((small[:, :, 0] * 255).astype(np.uint8), "L")
        im = im.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(90))
        field = np.asarray(im, dtype=float) / 255.0
        field = np.clip((field - 0.35) * 2.2, 0, 1) ** 1.5
        for c in range(3):
            clouds[:, :, c] += field * color[c] * strength
    img = np.clip(grad + clouds, 0, 255).astype(np.uint8)
    # stars
    xs = rng.integers(0, W, star_n)
    ys2 = rng.integers(0, H, star_n)
    br = rng.random(star_n)
    for x, y, b in zip(xs, ys2, br):
        v = int(90 + 165 * b)
        img[y, x] = (v, v, min(255, v + 20))
        if b > 0.92:
            img[max(0, y - 1):y + 2, x] = (v, v, 255)
            img[y, max(0, x - 1):x + 2] = (v, v, 255)
    # vignette
    yy, xx = np.mgrid[0:H, 0:W]
    dx = (xx - W / 2) / (W / 2)
    dy = (yy - H / 2) / (H / 2)
    vig = 1.0 - 0.38 * np.clip(dx ** 2 + dy ** 2 - 0.35, 0, 1)
    img = np.clip(img * vig[:, :, None], 0, 255).astype(np.uint8)
    return Image.fromarray(img, "RGB").convert("RGBA")


def zoom_crop(bg, t, zx=1.12, pan=0.0):
    """Slow push-in: crop a shrinking window of the oversized background."""
    bw, bh = bg.size
    z = 1.0 + (zx - 1.0) * t
    cw, ch = int(W / z * 1.12), int(H / z * 1.12)
    cw, ch = min(cw, bw), min(ch, bh)
    cx = int((bw - cw) / 2 + pan * (bw - cw) * (t - 0.5))
    cy = int((bh - ch) / 2)
    return bg.crop((cx, cy, cx + cw, cy + ch)).resize((W, H), Image.BICUBIC)


def twinkle_stars(ov, seed, t, n=46):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        x = rng.integers(30, W - 30)
        y = rng.integers(30, H - 30)
        ph = rng.random() * 6.28
        sp = 0.6 + rng.random() * 1.8
        a = 0.5 + 0.5 * math.sin(t * 6.28 * sp + ph)
        r = 1.0 + rng.random() * 2.2
        c = (255, 255, 255) if rng.random() > 0.3 else (150, 240, 255)
        ov.ellipse([x - r, y - r, x + r, y + r], fill=with_alpha(c, 60 + 195 * a))


def glow_circle(ov, cx, cy, r, color, a=150, layers=6):
    for k in range(layers, 0, -1):
        rr = r * k / layers
        ov.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                   fill=with_alpha(color, a * (1 - k / layers) * 0.55 + 8))


def ring(ov, cx, cy, r, width, color, a=220):
    for k in range(width):
        aa = a * (1 - abs(k - width / 2) / (width / 2 + 1))
        ov.ellipse([cx - r - k, cy - r - k, cx + r + k, cy + r + k],
                   outline=with_alpha(color, aa))


def star4(ov, cx, cy, r, color, a=255):
    pts = [(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
           (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
           (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
           (cx - r * 0.22, cy - r * 0.22)]
    ov.polygon(pts, fill=with_alpha(color, a))


def draw_traveller(ov, cx, top_y, s, rim=GOLD, eyes=None, staff=True,
                   sway=0.0, face_a=255):
    """Original hooded traveller: dark cloak + hood, rim light, optional staff."""
    # staff (behind figure, right side)
    if staff:
        sx = cx + 0.62 * s
        ov.line([sx, top_y + 0.15 * s, sx, top_y + 2.75 * s],
                fill=with_alpha((90, 60, 40), 255), width=max(3, int(s * 0.045)))
        glow_circle(ov, sx, top_y + 0.05 * s, s * 0.18, CYAN, a=110)
        ov.ellipse([sx - s * 0.10, top_y - s * 0.05, sx + s * 0.10, top_y + s * 0.15],
                   fill=with_alpha(CYAN, 255))
        ov.ellipse([sx - s * 0.05, top_y - s * 0.0, sx + s * 0.05, top_y + s * 0.10],
                   fill=with_alpha(WHITE, 255))
    hem = sway
    cloak = [(cx - 0.58 * s, top_y + 0.62 * s), (cx + 0.58 * s, top_y + 0.62 * s),
             (cx + 0.46 * s, top_y + 1.55 * s), (cx + 0.78 * s + hem, top_y + 2.62 * s),
             (cx - 0.78 * s + hem, top_y + 2.62 * s), (cx - 0.46 * s, top_y + 1.55 * s)]
    ov.polygon(cloak, fill=with_alpha((12, 7, 26), 255))
    # hood
    ov.ellipse([cx - 0.44 * s, top_y - 0.12 * s, cx + 0.44 * s, top_y + 0.76 * s],
               fill=with_alpha((12, 7, 26), 255))
    # face shadow
    ov.ellipse([cx - 0.27 * s, top_y + 0.10 * s, cx + 0.27 * s, top_y + 0.62 * s],
               fill=with_alpha((4, 2, 10), face_a))
    # gold rim light on the left edge of hood + cloak
    ov.arc([cx - 0.44 * s, top_y - 0.12 * s, cx + 0.44 * s, top_y + 0.76 * s],
           90, 250, fill=with_alpha(rim, 235), width=max(3, int(s * 0.05)))
    ov.line([cx - 0.58 * s, top_y + 0.62 * s, cx - 0.46 * s, top_y + 1.55 * s],
            fill=with_alpha(rim, 170), width=max(2, int(s * 0.035)))
    if eyes:
        for dx in (-0.11 * s, 0.11 * s):
            glow_circle(ov, cx + dx, top_y + 0.36 * s, s * 0.075, CYAN, a=160)
            ov.ellipse([cx + dx - s * 0.035, top_y + 0.325 * s,
                        cx + dx + s * 0.035, top_y + 0.395 * s],
                       fill=with_alpha((220, 250, 255), 255))


def hill(ov, base_y, color, amp=60, seed=1):
    rng = np.random.default_rng(seed)
    pts = [(0, H)]
    xs = np.linspace(0, W, 24)
    for x in xs:
        pts.append((x, base_y + math.sin(x / W * 6.28 + seed) * amp * 0.4
                    + rng.normal(0, 8)))
    pts.append((W, H))
    ov.polygon(pts, fill=with_alpha(color, 255))


# ---------------------------------------------------------------- shots
def shot1(bg, t, f):
    img = zoom_crop(bg, t, 1.10, pan=0.1)
    ov = ImageDraw.Draw(img, "RGBA")
    # big glowing planet / moon
    glow_circle(ov, 360, 435, 260, PINK, a=90)
    ov.ellipse([185, 260, 535, 610], fill=with_alpha((255, 190, 220), 255))
    ov.ellipse([245, 300, 545, 580], fill=with_alpha((255, 120, 180), 120))
    ov.ellipse([185, 260, 455, 530], fill=with_alpha((255, 220, 235), 160))
    ring(ov, 360, 435, 190, 5, GOLD, a=150)
    twinkle_stars(ov, 11, t)
    hill(ov, 1080, (8, 4, 18), seed=3)
    glow_circle(ov, 360, 700, 220, MAGENTA, a=35)
    draw_traveller(ov, 360, 640, 200, rim=GOLD, sway=math.sin(t * 6.28) * 6)
    # title
    if t > 0.06:
        a = min(1.0, (t - 0.06) / 0.25)
        font = ImageFont.truetype(FONT_BOLD, 64)
        small = ImageFont.truetype(FONT_BOLD, 26)
        for dx, dy, col, aa in [(0, 3, (0, 0, 0), 160), (0, 0, GOLD, 255)]:
            ov.text((360 + dx, 92 + dy), "ASTRAL AGE", font=font,
                    fill=with_alpha(col, aa * a), anchor="mm")
        ov.text((360, 150), "A PILOT IN STAR MAGIC", font=small,
                fill=with_alpha((255, 220, 240), 230 * a), anchor="mm")
    return img


def shot2(bg, t, f):
    img = zoom_crop(bg, t, 1.08)
    ov = ImageDraw.Draw(img, "RGBA")
    cx, cy, R = 360, 620, 300
    pulse = 1 + 0.05 * math.sin(t * 6.28 * 2)
    glow_circle(ov, cx, cy, R * 1.15, VIOLET, a=120)
    ring(ov, cx, cy, R * pulse, 8, GOLD, a=230)
    ring(ov, cx, cy, R * 0.78 * pulse, 4, CYAN, a=200)
    ang = t * 6.28 * 0.5
    # 8-point star, rotating
    pts = []
    for k in range(16):
        rr = R * 0.62 if k % 2 == 0 else R * 0.26
        a2 = ang + k * 6.28 / 16
        pts.append((cx + rr * math.cos(a2), cy + rr * math.sin(a2)))
    ov.polygon(pts, outline=with_alpha(MAGENTA, 255), width=5)
    ov.polygon(pts, fill=with_alpha((90, 20, 120), 90))
    # rune ticks around outer ring
    for k in range(24):
        a2 = k * 6.28 / 24 + ang * 0.3
        x1, y1 = cx + R * 0.86 * math.cos(a2), cy + R * 0.86 * math.sin(a2)
        x2, y2 = cx + R * 0.98 * math.cos(a2), cy + R * 0.98 * math.sin(a2)
        ov.line([x1, y1, x2, y2], fill=with_alpha(GOLD, 220), width=4)
    # orbiting dots
    for k in range(5):
        a2 = ang * 2 + k * 6.28 / 5
        x, y = cx + R * 0.88 * math.cos(a2), cy + R * 0.88 * math.sin(a2)
        glow_circle(ov, x, y, 16, CYAN, a=150)
    glow_circle(ov, cx, cy, 70 * pulse, WHITE, a=170)
    ov.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=with_alpha(WHITE, 235))
    ov.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=with_alpha((255, 240, 200), 255))
    twinkle_stars(ov, 22, t)
    return img


def shot3(bg, t, f):
    img = zoom_crop(bg, t, 1.08, pan=-0.1)
    ov = ImageDraw.Draw(img, "RGBA")
    cx, cy = 360, 600
    bob = math.sin(t * 6.28) * 22
    cy += bob
    # chrome octahedron: top/bottom pyramids, facet shading shifts with rotation
    w = 200 * (0.75 + 0.25 * abs(math.sin(t * 6.28 * 0.5)))
    top = (cx, cy - 260)
    bot = (cx, cy + 260)
    left, right = (cx - w, cy), (cx + w, cy)
    mid_l = (cx - w * 0.55, cy + 40)
    mid_r = (cx + w * 0.55, cy + 40)
    facets = [
        ([top, left, mid_l], (235, 245, 255)),
        ([top, mid_l, mid_r], (160, 210, 235)),
        ([top, mid_r, right], (255, 140, 200)),
        ([bot, mid_l, left], (90, 120, 180)),
        ([bot, mid_r, mid_l], (200, 90, 160)),
        ([bot, right, mid_r], (120, 230, 245)),
    ]
    glow_circle(ov, cx, cy, 330, CYAN, a=42)
    for pts, col in facets:
        ov.polygon(pts, fill=with_alpha(col, 255))
        ov.polygon(pts, outline=with_alpha(WHITE, 200), width=3)
    # orbit ring (ellipse) around the gem
    ov.arc([cx - 300, cy - 110, cx + 300, cy + 110], 200, 340,
           fill=with_alpha(GOLD, 230), width=6)
    ov.arc([cx - 300, cy - 110, cx + 300, cy + 110], 20, 160,
           fill=with_alpha(CYAN, 200), width=4)
    # small chrome spheres orbiting
    for k in range(3):
        a2 = t * 6.28 + k * 6.28 / 3
        x = cx + 300 * math.cos(a2)
        y = cy + 110 * math.sin(a2)
        glow_circle(ov, x, y, 26, WHITE, a=140)
        ov.ellipse([x - 16, y - 16, x + 16, y + 16], fill=with_alpha((220, 235, 255), 255))
        ov.ellipse([x - 8, y - 10, x + 2, y], fill=with_alpha(WHITE, 255))
    twinkle_stars(ov, 33, t)
    return img


def crystal(ov, cx, base, w, h, hue, t, lean=0.0):
    pts = [(cx - w, base), (cx - w * 0.55, base - h * 0.82),
           (cx + lean, base - h), (cx + w * 0.55, base - h * 0.82),
           (cx + w, base)]
    ov.polygon(pts, fill=with_alpha(hue, 235))
    ov.polygon(pts, outline=with_alpha((255, 255, 255), 220), width=3)
    tipx, tipy = cx + lean, base - h
    glow_circle(ov, tipx, tipy, 18, WHITE, a=70)
    star4(ov, tipx, tipy, 18, WHITE, a=220)


def shot4(bg, t, f):
    img = zoom_crop(bg, t, 1.09)
    ov = ImageDraw.Draw(img, "RGBA")
    glow_circle(ov, 360, 1150, 420, MAGENTA, a=80)
    hill(ov, 1120, (10, 4, 22), seed=7)
    crystal(ov, 360, 1150, 150, 560, (0, 200, 235), t, lean=10)
    crystal(ov, 180, 1150, 105, 380, (150, 80, 255), t + 0.3, lean=-14)
    crystal(ov, 545, 1150, 115, 430, (255, 80, 190), t + 0.6, lean=12)
    crystal(ov, 90, 1150, 60, 220, (0, 229, 255), t + 0.1, lean=-8)
    crystal(ov, 640, 1150, 60, 240, (200, 120, 255), t + 0.8, lean=8)
    # light beams from the main crystal tip
    for k, a2 in enumerate([-0.5, -0.22, 0.08, 0.38]):
        x2 = 370 + math.sin(a2) * 500
        ov.line([370, 590, x2, 60], fill=with_alpha(CYAN, 60), width=10 - k)
    twinkle_stars(ov, 44, t)
    return img


def shot5(bg, t, f):
    img = zoom_crop(bg, t, 1.08)
    ov = ImageDraw.Draw(img, "RGBA")
    cx, cy, R = 360, 640, 320
    swirl = t * 6.28 * 0.8
    glow_circle(ov, cx, cy, R * 1.25, GOLD, a=110)
    glow_circle(ov, cx, cy, R * 0.8, CYAN, a=90)
    # inner swirl arcs, counter-rotating
    for k in range(5):
        r = R * (0.25 + k * 0.13)
        a0 = swirl * (1 if k % 2 == 0 else -1) + k
        ov.arc([cx - r, cy - r, cx + r, cy + r], math.degrees(a0),
               math.degrees(a0 + 4.2), fill=with_alpha((255, 240, 200), 200), width=7)
    ring(ov, cx, cy, R, 14, GOLD, a=240)
    ring(ov, cx, cy, R * 1.06, 4, CYAN, a=200)
    ring(ov, cx, cy, R * 0.94, 3, PINK, a=180)
    # particles spiralling inward
    rng = np.random.default_rng(55)
    for _ in range(42):
        ph = rng.random() * 6.28
        rr = R * (0.25 + 0.75 * ((rng.random() + t * 0.7) % 1.0))
        a2 = ph + t * 3.0 * (1.2 - rr / R)
        x, y = cx + rr * math.cos(a2), cy + rr * math.sin(a2)
        col = (255, 220, 140) if rng.random() > 0.5 else (140, 240, 255)
        ov.ellipse([x - 4, y - 4, x + 4, y + 4], fill=with_alpha(col, 230))
    # portal light spill on the ground
    ov.polygon([(190, 1280), (530, 1280), (450, 1010), (270, 1010)],
               fill=with_alpha((255, 210, 120), 26))
    twinkle_stars(ov, 55, t)
    return img


def shot6(bg, t, f):
    img = zoom_crop(bg, t, 1.07)
    ov = ImageDraw.Draw(img, "RGBA")
    # light bridge: converging glowing lines to a vanishing point
    vx, vy = 360, 470
    glow_circle(ov, vx, vy, 90, GOLD, a=130)
    for k in range(-3, 4):
        x0 = 360 + k * 130
        ov.line([x0, 1280, vx + k * 8, vy], fill=with_alpha(GOLD, 150), width=5)
    for k in range(9):
        yy = vy + (1280 - vy) * (k / 9) ** 1.6
        wdt = 30 + (340 - 30) * ((yy - vy) / (1280 - vy))
        ov.line([360 - wdt, yy, 360 + wdt, yy], fill=with_alpha(CYAN, 170), width=6)
    ov.polygon([(300, 1280), (420, 1280), (368, vy), (352, vy)],
               fill=with_alpha((255, 210, 120), 40))
    # traveller walking toward viewer: grows as it approaches
    prog = t
    s = 90 + prog * 130
    bob = abs(math.sin(t * 6.28 * 2)) * -14
    cy_top = 700 + prog * 130 + bob
    cx = 360 + math.sin(t * 6.28) * 8
    draw_traveller(ov, cx, cy_top, s, rim=CYAN,
                   sway=math.sin(t * 6.28 * 2) * 10, staff=True)
    twinkle_stars(ov, 66, t)
    return img


def shot7(bg, t, f):
    img = zoom_crop(bg, t, 1.12)
    ov = ImageDraw.Draw(img, "RGBA")
    cx, cy = 360, 640
    # expanding rings
    for k in range(3):
        ph = ((t * 1.4 + k / 3) % 1.0)
        r = 60 + ph * 560
        a = int(230 * (1 - ph))
        ring(ov, cx, cy, r, 6, GOLD if k % 2 == 0 else CYAN, a=a)
    # radial burst rays, slowly rotating
    rot = t * 0.9
    for k in range(24):
        a2 = rot + k * 6.28 / 24
        ln = 300 + (90 if k % 3 == 0 else 0) + 60 * math.sin(t * 12.56 + k)
        x2, y2 = cx + ln * math.cos(a2), cy + ln * math.sin(a2)
        ov.line([cx + 90 * math.cos(a2), cy + 90 * math.sin(a2), x2, y2],
                fill=with_alpha((255, 220, 150), 150), width=7)
    glow_circle(ov, cx, cy, 260, WHITE, a=190)
    glow_circle(ov, cx, cy, 130, GOLD, a=200)
    ov.ellipse([cx - 85, cy - 85, cx + 85, cy + 85], fill=with_alpha(WHITE, 245))
    ov.ellipse([cx - 45, cy - 45, cx + 45, cy + 45], fill=with_alpha((255, 250, 230), 255))
    # particles flying outward
    rng = np.random.default_rng(77)
    for _ in range(60):
        ph = rng.random() * 6.28
        rr = 120 + ((rng.random() + t * 0.9) % 1.0) * 620
        x, y = cx + rr * math.cos(ph), cy + rr * math.sin(ph)
        col = (255, 200, 120) if rng.random() > 0.4 else (150, 235, 255)
        ov.ellipse([x - 4, y - 4, x + 4, y + 4], fill=with_alpha(col, 220))
    twinkle_stars(ov, 88, t)
    return img


def shot8(bg, t, f):
    img = zoom_crop(bg, t, 1.10)
    ov = ImageDraw.Draw(img, "RGBA")
    glow_circle(ov, 360, 300, 260, PINK, a=100)
    ov.ellipse([190, 130, 530, 470], fill=with_alpha((255, 170, 210), 230))
    ov.ellipse([250, 170, 540, 450], fill=with_alpha((255, 110, 175), 120))
    ring(ov, 360, 300, 185, 4, GOLD, a=140)
    twinkle_stars(ov, 99, t)
    # close-up traveller, slow push-in via growing scale
    s = 300 + t * 40
    draw_traveller(ov, 360, 480, s, rim=GOLD, eyes=True,
                   sway=math.sin(t * 6.28) * 5)
    # glowing sigil on the chest
    sig_cx, sig_cy = 360, 480 + 1.45 * s
    pulse = 1 + 0.06 * math.sin(t * 12.56)
    ring(ov, sig_cx, sig_cy, int(52 * pulse), 4, CYAN, a=230)
    star4(ov, sig_cx, sig_cy, 34 * pulse, GOLD, a=240)
    return img


SHOTS = [shot1, shot2, shot3, shot4, shot5, shot6, shot7, shot8]

BGS = [
    nebula_bg(1, (26, 8, 54), (90, 20, 110), (12, 4, 30),
              [((255, 60, 140), 0.55), ((120, 60, 255), 0.5), ((255, 170, 90), 0.35)]),
    nebula_bg(2, (16, 6, 44), (60, 16, 110), (8, 4, 26),
              [((150, 60, 255), 0.6), ((255, 60, 160), 0.45)]),
    nebula_bg(3, (6, 20, 44), (10, 60, 90), (6, 10, 30),
              [((0, 200, 220), 0.5), ((120, 80, 255), 0.45), ((255, 80, 170), 0.3)]),
    nebula_bg(4, (30, 6, 50), (110, 20, 100), (10, 4, 28),
              [((255, 60, 170), 0.55), ((0, 180, 220), 0.4), ((180, 80, 255), 0.4)]),
    nebula_bg(5, (8, 10, 48), (30, 30, 110), (6, 6, 26),
              [((60, 90, 255), 0.5), ((255, 180, 80), 0.4), ((200, 60, 255), 0.35)]),
    nebula_bg(6, (20, 8, 50), (80, 25, 110), (10, 4, 28),
              [((255, 150, 60), 0.45), ((120, 60, 255), 0.5), ((0, 200, 220), 0.3)]),
    nebula_bg(7, (24, 6, 48), (100, 25, 105), (10, 4, 26),
              [((255, 120, 60), 0.55), ((255, 60, 150), 0.5), ((150, 90, 255), 0.4)]),
    nebula_bg(8, (26, 8, 54), (95, 22, 110), (12, 4, 30),
              [((255, 60, 140), 0.55), ((120, 60, 255), 0.5), ((255, 190, 100), 0.4)]),
]

# oversize backgrounds for the push-in zoom
BGS_BIG = [b.resize((int(W * 1.15), int(H * 1.15)), Image.BICUBIC) for b in BGS]


def render_frame(n):
    shot = min(N_SHOTS - 1, n // SHOT_FRAMES)
    local = (n % SHOT_FRAMES) / SHOT_FRAMES
    frame = SHOTS[shot](BGS_BIG[shot], local, n)
    # 12-frame cross-dissolve from the previous shot's last frame
    if shot > 0 and (n % SHOT_FRAMES) < 12:
        k = (n % SHOT_FRAMES) / 12.0
        prev = SHOTS[shot - 1](BGS_BIG[shot - 1], 0.999, n)
        frame = Image.blend(prev, frame, k)
    return frame.convert("RGB")


# ---------------------------------------------------------------- audio
def synth_audio(path, seconds=DUR, sr=22050):
    t = np.arange(int(seconds * sr)) / sr
    chords = [  # (start, [freqs]) — Am9, Fmaj7, Cmaj7, G6
        (0.0, [110.0, 130.81, 164.81, 196.0, 246.94]),
        (11.25, [87.31, 110.0, 130.81, 164.81]),
        (22.5, [65.41, 98.0, 123.47, 164.81]),
        (33.75, [98.0, 123.47, 146.83, 164.81]),
    ]
    sig = np.zeros_like(t)
    for ci, (start, freqs) in enumerate(chords):
        seg = np.clip(t - start, 0, 11.25)
        env = np.minimum(1.0, seg / 2.5) * np.minimum(1.0, (11.25 - seg) / 2.5 + 0.15)
        env = np.clip(env, 0, 1)
        # crossfade with next chord in last 2 s
        for f in freqs:
            for mult, amp in [(1.0, 0.16), (2.0, 0.05), (0.5, 0.07)]:
                det = 1.0 + 0.0012 * math.sin(f)
                sig += amp * env * np.sin(2 * np.pi * f * mult * det * t)
            # slow shimmer tremolo
            sig += 0.03 * env * np.sin(2 * np.pi * f * 3 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t))
    # sparse high plucks (pentatonic shimmer)
    rng = np.random.default_rng(9)
    notes = [440.0, 523.25, 659.25, 783.99, 880.0, 1046.5]
    for start in np.arange(1.5, seconds - 2, 2.7):
        f = notes[rng.integers(0, len(notes))]
        idx = (t >= start) & (t < start + 2.2)
        decay = np.exp(-(t[idx] - start) * 1.6)
        sig[idx] += 0.10 * decay * np.sin(2 * np.pi * f * t[idx])
    # soft wind: smoothed noise swell
    noise = rng.normal(0, 1, len(t))
    k = np.ones(400) / 400
    wind = np.convolve(noise, k, mode="same") * 0.5
    swell = 0.5 + 0.5 * np.sin(2 * np.pi * t / seconds)
    sig += 0.05 * wind * swell
    # master fade in/out + normalise
    sig *= np.minimum(1.0, t / 1.5) * np.minimum(1.0, (seconds - t) / 2.0)
    peak = np.max(np.abs(sig)) or 1.0
    sig = (sig / peak * 0.55 * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(sig.tobytes())
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="video.mp4")
    ap.add_argument("--seconds", type=int, default=DUR)
    ap.add_argument("--workdir", default=".")
    args = ap.parse_args()
    os.makedirs(args.workdir, exist_ok=True)
    nosound = os.path.join(args.workdir, "video_nosound.mp4")
    wav = os.path.join(args.workdir, "pads.wav")
    total = args.seconds * FPS
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
           "-preset", "medium", "-movflags", "+faststart", nosound]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(total):
        frame = render_frame(n)
        proc.stdin.write(frame.tobytes())
        if n % 120 == 0:
            print(f"frame {n}/{total}", flush=True)
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        sys.exit("ffmpeg video encode failed")
    synth_audio(wav, seconds=args.seconds)
    out = args.out
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", nosound, "-i", wav,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                    "-shortest", out], check=True)
    print(out)


if __name__ == "__main__":
    main()
