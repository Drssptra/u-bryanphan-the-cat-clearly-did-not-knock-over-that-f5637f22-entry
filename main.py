#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

One square picture, drawn programmatically with pure Python stdlib:
a calm orange house cat sits primly beside a freshly tipped coffee mug,
wide innocent eyes fixed on the ceiling, halo slightly askew, while a
glossy coffee spill and a trail of coffee paw prints tell the real story.
Rendered at 2x and box-downsampled to a smooth 1024x1024 PNG at
/output/entry.png (falling back to ./entry.png when /output is unwritable).
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

# palette
INK = (58, 38, 30)
WALL_T = (250, 226, 190)
WALL_B = (243, 196, 150)
WOOD = (176, 116, 72)
WOOD_D = (146, 90, 52)
WOOD_L = (199, 142, 92)
ORANGE = (244, 150, 58)
ORANGE_D = (214, 110, 34)
ORANGE_X = (188, 88, 26)
CREAM = (255, 240, 214)
PINK = (244, 150, 160)
TEAL = (22, 150, 152)
TEAL_D = (14, 108, 114)
TEAL_L = (92, 196, 196)
COFFEE = (96, 52, 28)
COFFEE_D = (66, 34, 18)
COFFEE_L = (150, 92, 52)
GOLD = (250, 196, 64)
WHITE = (255, 252, 246)
GREEN = (92, 158, 92)
GREEN_D = (64, 122, 70)
RED = (216, 84, 76)


def px(x, y, c, a=255):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        if a == 255:
            buf[i:i + 3] = bytes(c)
        else:
            t = a / 255.0
            buf[i] = int(buf[i] * (1 - t) + c[0] * t)
            buf[i + 1] = int(buf[i + 1] * (1 - t) + c[1] * t)
            buf[i + 2] = int(buf[i + 2] * (1 - t) + c[2] * t)


def rect(x0, y0, x1, y1, c, a=255):
    for y in range(int(y0 * SS), int(y1 * SS)):
        for x in range(int(x0 * SS), int(x1 * SS)):
            px(x, y, c, a)


def ellipse(cx, cy, rx, ry, c, a=255):
    x0, x1 = int((cx - rx) * SS), int((cx + rx) * SS)
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    for y in range(y0, y1 + 1):
        dy = (y / SS - cy) / ry
        if abs(dy) > 1:
            continue
        half = rx * math.sqrt(1 - dy * dy)
        for x in range(int((cx - half) * SS), int((cx + half) * SS) + 1):
            px(x, y, c, a)


def circle(cx, cy, r, c, a=255):
    ellipse(cx, cy, r, r, c, a)


def ring(cx, cy, rx, ry, thick, c, a=255, start=0.0, end=360.0):
    steps = max(24, int(abs(end - start) * 2))
    for i in range(steps + 1):
        t = math.radians(start + (end - start) * i / steps)
        circle(cx + rx * math.cos(t), cy + ry * math.sin(t), thick / 2, c, a)


def polygon(pts, c, a=255):
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(pts)
    for y in range(y0, y1 + 1):
        fy = y / SS
        nodes = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= fy < yy2) or (yy2 <= fy < yy1):
                nodes.append(x1 + (fy - yy1) / (yy2 - yy1) * (x2 - x1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i] * SS), int(nodes[i + 1] * SS) + 1):
                px(x, y, c, a)


def line(x1, y1, x2, y2, thick, c, a=255):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, thick / 2, c, a)


def curve(pts, thick, c, a=255):
    # Catmull-Rom through pts
    p = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(len(p) - 3):
        for s in range(41):
            t = s / 40
            x = 0.5 * ((2 * p[i + 1][0]) + (-p[i][0] + p[i + 2][0]) * t +
                       (2 * p[i][0] - 5 * p[i + 1][0] + 4 * p[i + 2][0] - p[i + 3][0]) * t * t +
                       (-p[i][0] + 3 * p[i + 1][0] - 3 * p[i + 2][0] + p[i + 3][0]) * t ** 3)
            y = 0.5 * ((2 * p[i + 1][1]) + (-p[i][1] + p[i + 2][1]) * t +
                       (2 * p[i][1] - 5 * p[i + 1][1] + 4 * p[i + 2][1] - p[i + 3][1]) * t * t +
                       (-p[i][1] + 3 * p[i + 1][1] - 3 * p[i + 2][1] + p[i + 3][1]) * t ** 3)
            circle(x, y, thick / 2, c, a)


def rrect(x0, y0, x1, y1, r, c, a=255):
    rect(x0 + r, y0, x1 - r, y1, c, a)
    rect(x0, y0 + r, x1, y1 - r, c, a)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c, a)


def blob(cx, cy, rx, ry, wobble, seed, c, a=255):
    pts = []
    for i in range(48):
        t = i / 48 * 2 * math.pi
        k = 1 + wobble * math.sin(3 * t + seed) + wobble * 0.6 * math.sin(5 * t + seed * 2)
        pts.append((cx + rx * k * math.cos(t), cy + ry * k * math.sin(t)))
    polygon(pts, c, a)


def paw_print(cx, cy, s, ang, c, a=200):
    ca, sa = math.cos(ang), math.sin(ang)
    def rot(dx, dy):
        return cx + dx * ca - dy * sa, cy + dx * sa + dy * ca
    x, y = rot(0, 6 * s)
    ellipse(x, y, 11 * s, 9 * s, c, a)
    for dx, dy in ((-13, -6), (-4.5, -11), (4.5, -11), (13, -6)):
        x, y = rot(dx * s, dy * s)
        ellipse(x, y, 4.6 * s, 6 * s, c, a)


# ---------- background: warm kitchen wall ----------
for y in range(SH):
    t = y / SH
    c = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
    row = bytes(c) * SW
    buf[y * SW * 3:(y + 1) * SW * 3] = row

# window, top right, soft morning light
rrect(688, 52, 972, 356, 18, (255, 246, 220))
rrect(706, 70, 954, 338, 12, (196, 226, 232))
ellipse(884, 140, 52, 52, (255, 224, 130))          # sun
ellipse(768, 150, 62, 26, WHITE, 200)
ellipse(812, 132, 46, 22, WHITE, 200)
rect(822, 70, 838, 338, (255, 246, 220))
rect(706, 196, 954, 212, (255, 246, 220))
polygon([(706, 338), (954, 338), (1024, 640), (560, 640)], (255, 240, 200), 46)  # light shaft

# shelf with jars, top left
rect(56, 196, 330, 214, WOOD_D)
for jx, jc, jh in ((84, TEAL, 74), (152, RED, 92), (224, GOLD, 66), (282, GREEN, 84)):
    rrect(jx, 196 - jh, jx + 44, 196, 8, jc)
    rect(jx + 4, 196 - jh - 12, jx + 40, 196 - jh, WOOD_D)
    rect(jx + 8, 196 - jh + 12, jx + 16, 188, WHITE, 90)

# hanging plant
line(560, 0, 560, 74, 5, WOOD_D)
polygon([(512, 74), (608, 74), (592, 138), (528, 138)], RED)
for dx, dy, r in ((-46, 66, 30), (0, 44, 36), (46, 66, 30), (-24, 96, 24), (26, 98, 24)):
    circle(560 + dx, 74 + dy - 40, r, GREEN)
    circle(560 + dx - 8, 74 + dy - 48, r * 0.55, GREEN_D)

# picture frame on wall, crooked (something bumped it, surely not the cat)
polygon([(392, 108), (520, 92), (532, 196), (404, 212)], WOOD_D)
polygon([(404, 120), (510, 106), (520, 186), (414, 200)], (255, 248, 230))
ellipse(462, 150, 30, 24, ORANGE)                    # tiny cat portrait
polygon([(440, 134), (446, 116), (458, 130)], ORANGE)
polygon([(470, 130), (484, 116), (488, 136)], ORANGE)

# ---------- table ----------
polygon([(0, 620), (1024, 620), (1024, 1024), (0, 1024)], WOOD)
for i, yy in enumerate((700, 788, 884, 972)):
    line(0, yy, 1024, yy - 14, 5, WOOD_D, 130)
for gx, gy, gl in ((120, 664, 180), (700, 656, 220), (240, 940, 260), (60, 830, 150)):
    line(gx, gy, gx + gl, gy - 6, 4, WOOD_L, 120)
rect(0, 612, 1024, 626, WOOD_L)

# napkin under the crime scene, askew
polygon([(580, 846), (884, 812), (962, 964), (626, 1006)], (250, 244, 228))
polygon([(580, 846), (884, 812), (902, 854), (602, 890)], (238, 228, 204))
for i in range(4):
    line(640 + i * 8, 950 - i * 2, 910, 906 - i * 34, 3, (226, 212, 184), 160)

# ---------- coffee spill (drawn before mug & cat paws) ----------
blob(800, 902, 238, 82, 0.13, 1.7, COFFEE_D)
blob(796, 894, 222, 74, 0.13, 1.7, COFFEE)
blob(760, 878, 130, 38, 0.16, 4.2, COFFEE_L, 120)
ellipse(688, 866, 66, 15, WHITE, 70)                 # gloss
ellipse(884, 920, 44, 10, WHITE, 55)
for dx, dy, r in ((-268, 30, 15), (-226, 74, 10), (196, 66, 13), (238, 18, 9), (120, 96, 11), (-96, 104, 9)):
    ellipse(800 + dx, 902 + dy, r, r * 0.55, COFFEE)
# stream from mug mouth into the pool
polygon([(700, 768), (748, 776), (806, 872), (716, 884)], COFFEE)
polygon([(712, 776), (730, 780), (770, 866), (730, 870)], COFFEE_L, 140)

# paw-print trail: from the spill, straight to the cat. Case closed.
paw_print(600, 952, 1.35, -0.6, COFFEE, 225)
paw_print(512, 916, 1.25, -1.0, COFFEE, 215)
paw_print(452, 962, 1.2, -0.5, COFFEE, 205)
paw_print(398, 922, 1.1, -0.95, COFFEE, 195)

# spoon; sugar cubes (saucer omitted: it read as a second mug mouth)
line(560, 972, 668, 922, 13, (196, 200, 206))
ellipse(682, 916, 30, 17, (214, 218, 224))
ellipse(682, 913, 20, 10, (238, 240, 244))
for sx, sy in ((930, 806), (968, 838)):
    polygon([(sx, sy), (sx + 34, sy - 10), (sx + 46, sy + 16), (sx + 12, sy + 28)], WHITE)
    polygon([(sx, sy), (sx + 34, sy - 10), (sx + 38, sy + 4), (sx + 8, sy + 12)], (238, 234, 224))

# ---------- the cat: calm, prim, utterly innocent ----------
# tail curled neatly around the side, tip twitching toward the mug
curve([(196, 856), (120, 880), (104, 790), (150, 726)], 52, ORANGE)
curve([(196, 856), (120, 880), (104, 790), (150, 726)], 52, ORANGE)
for tx, ty in ((118, 852), (108, 796), (128, 744)):
    circle(tx, ty, 27, ORANGE_D, 150)
curve([(470, 872), (556, 884), (600, 838), (584, 788)], 44, ORANGE)
circle(584, 782, 24, CREAM)                          # cream tail tip
for tx, ty in ((540, 872), (584, 830)):
    circle(tx, ty, 23, ORANGE_D, 140)

# haunches + body (pear)
ellipse(238, 806, 118, 104, ORANGE)
ellipse(452, 806, 118, 104, ORANGE)
ellipse(345, 700, 168, 216, ORANGE)
ellipse(345, 736, 104, 168, CREAM)                   # chest bib
# body stripes
for sx, sy, ang in ((206, 640, 0.5), (196, 716, 0.2), (484, 640, -0.5), (494, 716, -0.2)):
    line(sx - 26 * math.cos(ang), sy - 26 * math.sin(ang),
         sx + 26 * math.cos(ang), sy + 26 * math.sin(ang), 15, ORANGE_D, 170)

# front legs, paws neatly together like a tiny defendant
rrect(288, 716, 338, 896, 24, ORANGE)
rrect(352, 716, 402, 896, 24, ORANGE)
ellipse(313, 900, 34, 24, CREAM)
ellipse(377, 900, 34, 24, CREAM)
for tx in (300, 313, 326, 364, 377, 390):
    line(tx, 888, tx, 904, 4, ORANGE_X, 160)
# one paw is coffee-stained. Coincidence, obviously.
ellipse(377, 906, 26, 15, COFFEE, 165)
ellipse(366, 898, 10, 7, COFFEE, 165)

# ears
polygon([(238, 372), (252, 238), (348, 322)], ORANGE)
polygon([(452, 372), (438, 238), (342, 322)], ORANGE)
polygon([(262, 344), (268, 272), (324, 326)], PINK)
polygon([(428, 344), (422, 272), (366, 326)], PINK)

# head
ellipse(345, 442, 168, 146, ORANGE)
ellipse(345, 500, 104, 82, CREAM)                    # muzzle
for sx in (306, 345, 384):                           # forehead stripes
    line(sx, 312, sx + (sx - 345) * 0.25, 356, 14, ORANGE_D, 180)
for sx, sy in ((196, 452), (494, 452)):              # cheek stripes
    line(sx, sy, sx + (44 if sx < 345 else -44), sy + 10, 12, ORANGE_D, 160)

# halo, slightly askew
ring(345, 252, 86, 24, 13, GOLD, 235)
ring(345, 252, 86, 24, 5, (255, 232, 150), 235)

# raised innocent brows
curve([(238, 392), (272, 372), (308, 388)], 10, ORANGE_X)
curve([(382, 388), (418, 372), (452, 392)], 10, ORANGE_X)

# huge wide eyes, gaze fixed up and AWAY from the mug (to the left)
for ex in (276, 414):
    ellipse(ex, 448, 46, 52, WHITE)
    ellipse(ex, 448, 46, 52, INK, 0)
    ring(ex, 448, 45, 51, 6, INK)
    circle(ex - 17, 428, 27, (64, 120, 72))          # iris, looking up-left
    circle(ex - 19, 426, 15, INK)                    # pupil
    circle(ex - 27, 416, 8, WHITE)                   # sparkle
    circle(ex - 8, 440, 4, WHITE, 220)

# nose + prim little mouth, cheeks
polygon([(330, 506), (360, 506), (345, 524)], (232, 110, 128))
curve([(345, 524), (345, 536), (328, 544), (314, 536)], 6, INK)
curve([(345, 536), (362, 544), (376, 536)], 6, INK)
ellipse(238, 516, 30, 17, PINK, 110)
ellipse(452, 516, 30, 17, PINK, 110)
# tiny coffee smudge on one cheek. From where? Nobody knows.
ellipse(462, 492, 13, 8, COFFEE, 150)

# whiskers, fanned primly
for wy, dy in ((496, -16), (514, 2), (532, 20)):
    line(262, wy, 128, wy + dy, 5, WHITE, 220)
    line(428, wy, 562, wy + dy, 5, WHITE, 220)

# ---------- the mug: freshly tipped, still steaming ----------
# handle (behind body, sticking up)
ring(852, 690, 62, 58, 26, TEAL_D)
ring(852, 690, 62, 58, 15, TEAL)
# body lying on its side, mouth toward the cat
polygon([(716, 700), (906, 664), (928, 812), (736, 852)], TEAL)
polygon([(716, 700), (906, 664), (914, 716), (724, 754)], TEAL_L, 160)
polygon([(736, 800), (924, 762), (928, 812), (736, 852)], TEAL_D, 150)
# white stripe + polka dots on the mug
polygon([(792, 688), (824, 682), (842, 830), (810, 836)], WHITE, 235)
for dx, dy in ((758, 742), (770, 796), (872, 720), (884, 776)):
    circle(dx, dy, 13, WHITE, 220)
# solid base (right end), flat and pale so only the mouth reads as an opening
ellipse(916, 738, 24, 74, TEAL_D)
ellipse(918, 738, 15, 62, TEAL_L)
# mouth (left end): dark coffee inside, one drip escaping
ellipse(726, 776, 34, 78, WHITE)
ellipse(724, 776, 27, 68, COFFEE_D)
ellipse(720, 752, 16, 34, COFFEE_L, 160)
ellipse(706, 852, 9, 15, COFFEE)
ellipse(690, 884, 7, 11, COFFEE, 220)
# steam wisps rising from the fallen mug
for sx, ph in ((742, 0.0), (800, 1.6), (856, 3.1)):
    pts = [(sx + 20 * math.sin(ph + i * 0.9), 648 - i * 34) for i in range(5)]
    curve(pts, 11, WHITE, 130)

# soft vignette corners
for cx, cy in ((0, 0), (1024, 0), (0, 1024), (1024, 1024)):
    for r in range(340, 0, -34):
        circle(cx, cy, r, (90, 50, 30), 7)

# ---------- downsample + write PNG ----------
out = bytearray(W * H * 3)
for y in range(H):
    for x in range(W):
        r = g = b = 0
        for dy in range(SS):
            base = ((y * SS + dy) * SW + x * SS) * 3
            for dx in range(SS):
                i = base + dx * 3
                r += buf[i]
                g += buf[i + 1]
                b += buf[i + 2]
        o = (y * W + x) * 3
        n = SS * SS
        out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n

raw = b"".join(b"\x00" + bytes(out[y * W * 3:(y + 1) * W * 3]) for y in range(H))


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


png = (b"\x89PNG\r\n\x1a\n" +
       chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
       chunk(b"IDAT", zlib.compress(raw, 9)) +
       chunk(b"IEND", b""))

path = "/output/entry.png"
try:
    os.makedirs("/output", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
except OSError:
    path = "entry.png"
    with open(path, "wb") as f:
        f.write(png)
print(f"wrote {path} ({len(png)} bytes, {W}x{H})")
