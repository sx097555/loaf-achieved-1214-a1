#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Procedural 1024x1024 PNG, Python standard library only. Drawn at 2x and
box-downsampled for anti-aliasing; PNG is encoded by hand with zlib.
"""
import math
import os
import random
import struct
import zlib

SS = 2
W = H = 1024
CW = W * SS
rows = [bytearray(CW * 3) for _ in range(H * SS)]


def col(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


_luts = {}


def span(y, x0, x1, c, alpha=1.0):
    if y < 0 or y >= len(rows) or alpha <= 0:
        return
    x0 = max(0, int(x0)); x1 = min(CW - 1, int(x1))
    if x1 < x0:
        return
    r = rows[y]
    if alpha >= 1.0:
        r[x0 * 3:(x1 + 1) * 3] = bytes(c) * (x1 - x0 + 1)
    else:
        # Blend via per-channel translation tables (C speed, no pixel loop).
        key = (c, round(alpha, 3))
        luts = _luts.get(key)
        if luts is None:
            ia = 1.0 - alpha
            luts = [bytes(int(v * ia + c[ch] * alpha) for v in range(256))
                    for ch in range(3)]
            _luts[key] = luts
        n = x1 - x0 + 1
        for ch in range(3):
            seg = bytes(r[x0 * 3 + ch:(x1 + 1) * 3:3])
            r[x0 * 3 + ch:(x1 + 1) * 3:3] = seg.translate(luts[ch])[:n]


def ellipse(cx, cy, rx, ry, c, alpha=1.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, c, alpha)


def circle(cx, cy, r, c, alpha=1.0):
    ellipse(cx, cy, r, r, c, alpha)


def rrect(x, y, w, h, rad, c, alpha=1.0):
    x, y, w, h, rad = x * SS, y * SS, w * SS, h * SS, rad * SS
    for yy in range(int(y), int(y + h) + 1):
        dy = 0
        if yy < y + rad:
            dy = y + rad - yy
        elif yy > y + h - rad:
            dy = yy - (y + h - rad)
        inset = rad - math.sqrt(max(0.0, rad * rad - dy * dy)) if dy else 0
        span(yy, x + inset, x + w - inset, c, alpha)


def poly(pts, c, alpha=1.0):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c, alpha)


def line(x1, y1, x2, y2, w, c, alpha=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS / 3))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c, alpha)


def curve(pts, w, c, alpha=1.0):
    # Quadratic-ish chain through control points (Catmull-Rom-lite: polyline of beziers)
    for i in range(len(pts) - 1):
        p0 = pts[max(0, i - 1)]; p1 = pts[i]; p2 = pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        for s in range(25):
            t = s / 24
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t * t +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t ** 3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t * t +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t ** 3)
            circle(x, y, w / 2, c, alpha)


def arc(cx, cy, rx, ry, a0, a1, w, c, alpha=1.0):
    steps = 60
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        circle(cx + rx * math.cos(a), cy + ry * math.sin(a), w / 2, c, alpha)


def star(cx, cy, r, c, alpha=1.0):
    poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
          (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
          (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
          (cx - r * 0.22, cy - r * 0.22)], c, alpha)


def heart(cx, cy, s, c, alpha=1.0):
    circle(cx - s * 0.42, cy - s * 0.25, s * 0.48, c, alpha)
    circle(cx + s * 0.42, cy - s * 0.25, s * 0.48, c, alpha)
    poly([(cx - s * 0.86, cy - s * 0.05), (cx + s * 0.86, cy - s * 0.05),
          (cx, cy + s)], c, alpha)


# ---------- palette ----------
CREAM, PEACH, WALL = col("#fbe3b8"), col("#f3b57e"), col("#e58e5c")
WOOD, WOOD_D, WOOD_L = col("#9c5a33"), col("#71401f"), col("#c07c46")
TEAL, TEAL_D, MINT = col("#2e7f86"), col("#17454e"), col("#bfe6dd")
METAL, METAL_D = col("#f4ede0"), col("#cbb99e")
AMBER, AMBER_L = col("#ffb340"), col("#ffe08a")
CRUST, CRUST_D, CRUST_L = col("#c97a34"), col("#8f4c1c"), col("#eda856")
FLOUR, WHITE, PINK = col("#fffaf0"), col("#ffffff"), col("#ff9d8a")
RED = col("#d94f3d")

# ---------- warm kitchen backdrop ----------
top, mid, bot = col("#fdeecb"), col("#f6c48b"), col("#dd8a58")
for y in range(H * SS):
    t = y / (H * SS)
    c = mix(top, mid, t / 0.62) if t < 0.62 else mix(mid, bot, (t - 0.62) / 0.38)
    span(y, 0, CW - 1, c)
# sun glow + arched window, left
ellipse(150, 250, 210, 250, col("#fff3cf"), 0.55)
rrect(48, 92, 196, 330, 92, col("#fff6da"))
rrect(66, 110, 160, 294, 76, col("#bfe3e2"))
ellipse(126, 205, 54, 50, col("#fff0b0"), 0.9)
ellipse(112, 356, 58, 46, col("#8fc7a8"))
ellipse(188, 374, 48, 36, col("#6fae8c"))
line(146, 112, 146, 402, 10, col("#fff6da"))
line(68, 258, 224, 258, 10, col("#fff6da"))
# shelf with jars, right (kept quiet, low contrast)
rrect(782, 300, 210, 16, 7, WOOD)
for jx, jh, jc in [(800, 78, "#d98c5f"), (862, 104, "#7fb3a3"), (928, 66, "#e3b26a")]:
    rrect(jx, 300 - jh, 46, jh, 12, col(jc))
    rrect(jx + 4, 300 - jh - 12, 38, 14, 6, WOOD_D)
# hanging lamp glow, top right
line(880, 0, 880, 66, 6, WOOD_D)
poly([(828, 118), (932, 118), (902, 62), (858, 62)], col("#c65b3f"))
ellipse(880, 128, 90, 42, col("#ffe6a3"), 0.45)
circle(880, 116, 17, AMBER_L)

# ---------- counter ----------
rrect(-20, 842, 1064, 200, 30, WOOD)
rrect(-20, 842, 1064, 34, 16, WOOD_L)
for gx in range(70, 1024, 150):
    line(gx, 900, gx + 90, 900, 5, WOOD_D, 0.35)
ellipse(512, 930, 300, 42, col("#5e3418"), 0.35)   # robot shadow

# flour sack slumped at left of counter, spilling
ellipse(150, 884, 104, 66, col("#e8d3ac"))
ellipse(150, 838, 78, 40, col("#f4e4c2"))
ellipse(150, 826, 58, 26, FLOUR)
curve([(96, 862), (150, 842), (206, 864)], 7, col("#c9a86f"))
ellipse(258, 922, 72, 14, FLOUR, 0.55)             # spilled flour
# rolling pin, right
line(760, 916, 946, 886, 34, col("#d9a05f"))
line(724, 924, 766, 914, 18, WOOD_D)
line(940, 888, 984, 878, 18, WOOD_D)
ellipse(850, 928, 92, 12, FLOUR, 0.45)

# ---------- robot: legs & feet ----------
line(452, 828, 440, 902, 34, TEAL_D)
line(572, 828, 588, 902, 34, TEAL_D)
ellipse(428, 912, 56, 24, RED)
ellipse(600, 912, 56, 24, RED)
ellipse(428, 902, 56, 18, col("#ef735c"))
ellipse(600, 902, 56, 18, col("#ef735c"))

# ---------- body + apron ----------
ellipse(512, 716, 168, 152, TEAL)
ellipse(512, 700, 168, 152, col("#37949c"))
ellipse(462, 632, 86, 60, col("#5fb3b8"), 0.55)    # sheen
# apron: bib + skirt, flour-dusted
poly([(442, 612), (582, 612), (626, 852), (398, 852)], FLOUR)
poly([(442, 612), (582, 612), (596, 700), (428, 700)], col("#fff3dc"))
curve([(442, 612), (512, 648), (582, 612)], 10, col("#e5cf9f"))
rrect(462, 748, 100, 74, 16, col("#f7e8c8"))        # pocket
rrect(462, 748, 100, 20, 10, col("#ecd9ae"))
heart(512, 792, 20, PINK)                          # pocket heart
# apron bow at the side
circle(640, 700, 16, RED)
poly([(640, 700), (690, 668), (694, 716)], RED)
poly([(640, 700), (688, 736), (652, 752)], col("#c24332"))
# neckerchief
poly([(452, 588), (572, 588), (512, 660)], RED)
circle(512, 596, 17, col("#b93a2b"))

# ---------- arms raised, hoisting the board ----------
# upper arms (behind board), forearms up to board underside
curve([(372, 660), (298, 540), (292, 268)], 52, TEAL)
curve([(652, 660), (726, 540), (732, 268)], 52, TEAL)
curve([(372, 660), (298, 540), (292, 268)], 20, col("#37949c"))
curve([(652, 660), (726, 540), (732, 268)], 20, col("#37949c"))
circle(300, 556, 34, METAL_D)                      # elbow joints
circle(724, 556, 34, METAL_D)
circle(300, 556, 13, TEAL_D)
circle(724, 556, 13, TEAL_D)

# ---------- head ----------
# ear caps
circle(332, 470, 42, RED); circle(692, 470, 42, RED)
circle(332, 470, 22, AMBER); circle(692, 470, 22, AMBER)
# dome head
rrect(342, 308, 340, 300, 130, METAL)
rrect(342, 308, 340, 300, 130, col("#faf3e4"))
ellipse(430, 372, 110, 52, WHITE, 0.75)            # dome sheen
# face screen
rrect(378, 376, 268, 196, 84, TEAL_D)
rrect(378, 376, 268, 196, 84, col("#1d5561"))
ellipse(452, 420, 92, 34, col("#3d8494"), 0.65)    # screen sheen
# ONE glowing eye, squinting with pride: big amber eye, lid lowered, happy
ellipse(512, 462, 78, 78, AMBER, 0.18)             # glow
circle(512, 462, 62, AMBER)
circle(512, 462, 62, col("#ffc25e"))
circle(512, 452, 32, col("#8a4517"))               # pupil lifted toward the loaf
circle(512, 452, 17, col("#4a2408"))
circle(500, 438, 12, WHITE)                        # highlight
circle(532, 474, 6, AMBER_L)
# proud squint: a slim lid band + lash line, eye still big and glowing
arc(512, 462, 63, 63, 195, 345, 17, col("#1d5561"))  # lid flattening the eye top = proud squint
# raised happy brow above the lid
curve([(452, 398), (512, 374), (572, 398)], 14, AMBER_L)
# rosy cheeks + tiny proud smile
ellipse(416, 522, 30, 18, PINK, 0.85)
ellipse(608, 522, 30, 18, PINK, 0.85)
arc(512, 516, 34, 26, 25, 155, 11, AMBER_L)
# flour dusted all over the face/head
rng = random.Random(7)
for _ in range(46):
    fx = rng.uniform(356, 668); fy = rng.uniform(322, 596)
    if 392 < fx < 632 and 392 < fy < 556 and rng.random() < 0.55:
        continue
    circle(fx, fy, rng.uniform(3, 11), FLOUR, rng.uniform(0.5, 0.95))
ellipse(512, 330, 120, 26, FLOUR, 0.8)             # flour cap on dome

# (flour cap on the dome above is the hat now)

# ---------- the board ----------
ellipse(512, 238, 330, 26, col("#5e3418"), 0.22)   # soft shadow under board
rrect(196, 206, 632, 34, 17, WOOD)
rrect(196, 206, 632, 15, 8, WOOD_L)
for gx in (300, 470, 640):
    line(gx, 224, gx + 110, 224, 4, WOOD_D, 0.4)
# hands gripping board edges from below
for hx in (292, 732):
    circle(hx, 246, 34, METAL)
    for f in (-20, 0, 20):
        circle(hx + f, 222, 13, METAL)
    circle(hx, 250, 14, METAL_D)

# ---------- THE LOAF: tall on the left, sagging off the right ----------
# body built from overlapping lobes along a drooping spine
spine = [(300, 168, 62), (360, 132, 84), (440, 112, 96), (525, 112, 94),
         (605, 128, 86), (672, 158, 76), (724, 200, 64), (756, 250, 50),
         (762, 302, 38), (752, 344, 27)]
for x, y, r in spine:                              # dark base = crust shadow
    circle(x, y + 13, r, CRUST_D)
for x, y, r in spine:
    circle(x, y, r, CRUST)
ellipse(488, 178, 238, 52, CRUST)                  # smooth belly, no scallops
ellipse(488, 196, 238, 34, CRUST_D, 0.35)
for x, y, r in spine[:6]:                          # soft top light
    ellipse(x - r * 0.15, y - r * 0.45, r * 0.66, r * 0.4, CRUST_L, 0.35)
# the droopy tip hangs past the board, one brave drip
ellipse(748, 372, 20, 30, CRUST)
circle(748, 406, 11, CRUST_L)
# flour dusting across the top
for x, y, r in spine[:7]:
    ellipse(x, y - r * 0.8, r * 0.52, r * 0.2, FLOUR, 0.38)
# scoring slashes (pale, opened)
for sx, sy, ln in [(372, 100, 58), (478, 82, 68), (584, 98, 60), (672, 136, 46)]:
    curve([(sx - ln / 2, sy + 14), (sx, sy), (sx + ln / 2, sy - 14)], 14, col("#f6ddae"))
    curve([(sx - ln / 2, sy + 14), (sx, sy), (sx + ln / 2, sy - 14)], 5, col("#fff3d4"))
# a crack where it folds over the edge
curve([(700, 168), (726, 208), (738, 252)], 9, CRUST_D)

# ---------- flour clouds + sparkles: the punchline air ----------
for cx, cy, r in [(238, 330, 44), (196, 392, 34), (792, 420, 40), (836, 356, 30),
                  (268, 520, 30), (762, 560, 34), (180, 640, 26), (848, 660, 28)]:
    circle(cx, cy, r, FLOUR, 0.30)
    circle(cx + r * 0.7, cy + 8, r * 0.66, FLOUR, 0.26)
    circle(cx - r * 0.7, cy + 10, r * 0.6, FLOUR, 0.26)
for _ in range(70):
    circle(rng.uniform(120, 904), rng.uniform(60, 820),
           rng.uniform(2, 6), FLOUR, rng.uniform(0.35, 0.8))
for sx, sy, sr in [(238, 150, 26), (856, 210, 22), (150, 520, 18),
                   (884, 520, 20), (330, 66, 16), (700, 60, 18)]:
    star(sx, sy, sr, AMBER_L)
heart(852, 300, 22, PINK, 0.95)
heart(168, 262, 18, PINK, 0.9)

# warm dark corners
for cx, cy in [(0, 0), (W, 0), (0, H), (W, H)]:
    ellipse(cx, cy, 330, 330, col("#8a4a1c"), 0.10)


def downsample():
    out = []
    for y in range(H):
        r0, r1 = rows[2 * y], rows[2 * y + 1]
        line_b = bytearray(W * 3)
        for x in range(W):
            i, j = x * 6, x * 3
            line_b[j] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) >> 2
            line_b[j + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) >> 2
            line_b[j + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) >> 2
        out.append(bytes(line_b))
    return out


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def main():
    raw = b"".join(b"\x00" + r for r in downsample())
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    with open(out, "wb") as f:
        f.write(png)
    print(f"wrote {out}: {W}x{H}, {len(png)} bytes")


if __name__ == "__main__":
    main()
