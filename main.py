#!/usr/bin/env python3
"""One Image: A Snowman Waiting in Line for Hot Coffee.

Pure-stdlib procedural illustration. Renders a 1024x1024 PNG of a snowman
patiently queuing behind two cafe customers for a steaming cup of coffee,
holding ticket number 3 while he slowly melts.

Output: $MAKEFUN_OUTPUT_DIR/entry.png (fallback: next to this script).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor for antialiased edges


def C(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# palette
INK = C("3b2a20")
WALL_TOP = C("f9e7c8")
WALL_BOT = C("f3cf9f")
FLOOR = C("b5794a")
FLOOR_D = C("9c6339")
TEAL = C("1f6f6b")
TEAL_D = C("17514e")
WOOD = C("8a5a33")
WOOD_L = C("a9743f")
CREAM = C("fff6e8")
SNOW = C("ffffff")
SNOW_SH = C("d9ecf7")
SNOW_DP = C("b7d9ee")
RED = C("d64541")
RED_D = C("b23330")
ORANGE = C("f07f2e")
BROWN = C("6b4226")
COFFEE = C("4a2c17")
GOLD = C("f2b33d")
PURPLE = C("7a5aa6")
GREEN = C("4e7a4e")
SKIN1 = C("f2c29b")
SKIN2 = C("c98a5e")
HAIR = C("4a3220")
PINK = C("f6a8a8")
BLUE = C("a8d4ea")


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def span(self, y, x0, x1, col):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(col) * n

    def span_blend(self, y, x0, x1, col, a):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        ia = 1.0 - a
        r, g, b = col
        for k in range(x1 - x0 + 1):
            i = base + k * 3
            self.px[i] = int(self.px[i] * ia + r * a)
            self.px[i + 1] = int(self.px[i + 1] * ia + g * a)
            self.px[i + 2] = int(self.px[i + 2] * ia + b * a)

    def rect(self, x, y, w, h, col):
        for yy in range(int(y), int(y + h)):
            self.span(yy, x, x + w - 1, col)

    def rrect(self, x, y, w, h, r, col):
        r = min(r, w / 2, h / 2)
        for yy in range(int(y), int(y + h)):
            dy = 0
            if yy < y + r:
                dy = (y + r) - yy
            elif yy > y + h - r:
                dy = yy - (y + h - r)
            inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
            self.span(yy, x + inset, x + w - 1 - inset, col)

    def ellipse(self, cx, cy, rx, ry, col, blend=None):
        y0, y1 = int(cy - ry), int(cy + ry)
        for yy in range(y0, y1 + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            if blend is None:
                self.span(yy, cx - dx, cx + dx, col)
            else:
                self.span_blend(yy, cx - dx, cx + dx, col, blend)

    def circle(self, cx, cy, r, col, blend=None):
        self.ellipse(cx, cy, r, r, col, blend)

    def poly(self, pts, col, blend=None):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                if blend is None:
                    self.span(yy, nodes[i], nodes[i + 1], col)
                else:
                    self.span_blend(yy, nodes[i], nodes[i + 1], col, blend)

    def line(self, x1, y1, x2, y2, wdt, col):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / (wdt * 0.4)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, wdt / 2, col)

    def arc(self, cx, cy, r, a0, a1, wdt, col):
        steps = max(8, int(abs(a1 - a0) * r / (wdt * 0.4)))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a), wdt / 2, col)

    def curve(self, pts, wdt, col):
        # quadratic bezier through 3 points, or polyline smoothing for more
        if len(pts) == 3:
            (x0, y0), (x1, y1), (x2, y2) = pts
            steps = 60
            prev = None
            for i in range(steps + 1):
                t = i / steps
                x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * x1 + t * t * x2
                y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * y1 + t * t * y2
                if prev:
                    self.line(prev[0], prev[1], x, y, wdt, col)
                prev = (x, y)
        else:
            for i in range(len(pts) - 1):
                self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], wdt, col)


# 5x7 bitmap font (only glyphs this picture needs)
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    " ": ["00000"] * 7,
}


def text(cv, s, cx, y, scale, col, tracking=None):
    """Draw text centered at cx, top at y. scale = pixels per font cell."""
    tracking = tracking if tracking is not None else scale
    w = len(s) * (5 * scale + tracking) - tracking
    x = cx - w / 2
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    cv.rrect(x + gx * scale, y + gy * scale,
                             scale * 0.92, scale * 0.92, scale * 0.3, col)
        x += 5 * scale + tracking
    return w


class P:
    """Coordinate-scaling proxy: draw in 1024-space on a supersampled canvas."""

    def __init__(self, cv, k):
        self.cv, self.k = cv, k

    def rect(self, x, y, w, h, col):
        k = self.k
        self.cv.rect(x * k, y * k, w * k, h * k, col)

    def rrect(self, x, y, w, h, r, col):
        k = self.k
        self.cv.rrect(x * k, y * k, w * k, h * k, r * k, col)

    def ellipse(self, cx, cy, rx, ry, col, blend=None):
        k = self.k
        self.cv.ellipse(cx * k, cy * k, rx * k, ry * k, col, blend)

    def circle(self, cx, cy, r, col, blend=None):
        k = self.k
        self.cv.circle(cx * k, cy * k, r * k, col, blend)

    def poly(self, pts, col, blend=None):
        k = self.k
        self.cv.poly([(x * k, y * k) for x, y in pts], col, blend)

    def line(self, x1, y1, x2, y2, wdt, col):
        k = self.k
        self.cv.line(x1 * k, y1 * k, x2 * k, y2 * k, wdt * k, col)

    def arc(self, cx, cy, r, a0, a1, wdt, col):
        k = self.k
        self.cv.arc(cx * k, cy * k, r * k, a0, a1, wdt * k, col)

    def curve(self, pts, wdt, col):
        k = self.k
        self.cv.curve([(x * k, y * k) for x, y in pts], wdt * k, col)


def steam(d, x, y, hgt, wdt, col):
    """A curling wisp of steam rising from (x, y)."""
    pts = []
    for i in range(25):
        t = i / 24
        pts.append((x + math.sin(t * math.pi * 2.2) * 16 * (0.4 + t),
                    y - t * hgt))
    d.curve(pts, wdt, col)


def cup(d, cx, cy, s, body=CREAM):
    """Takeaway coffee cup centered at cx, top rim at cy, size scale s."""
    # body (tapered)
    d.poly([(cx - 34 * s, cy), (cx + 34 * s, cy),
            (cx + 26 * s, cy + 92 * s), (cx - 26 * s, cy + 92 * s)], body)
    d.poly([(cx - 34 * s, cy), (cx + 34 * s, cy),
            (cx + 26 * s, cy + 92 * s), (cx - 26 * s, cy + 92 * s)],
           C("000000"), blend=0.0)
    # sleeve
    d.poly([(cx - 31 * s, cy + 34 * s), (cx + 31 * s, cy + 34 * s),
            (cx + 29 * s, cy + 66 * s), (cx - 29 * s, cy + 66 * s)], RED)
    d.circle(cx, cy + 50 * s, 11 * s, CREAM)
    d.circle(cx, cy + 50 * s, 6 * s, COFFEE)
    # lid
    d.rrect(cx - 38 * s, cy - 14 * s, 76 * s, 16 * s, 6 * s, BROWN)
    d.rrect(cx - 20 * s, cy - 24 * s, 40 * s, 12 * s, 5 * s, BROWN)


def human(d, cx, feet, hgt, coat, skin, hair_col, style):
    """Simple cute cafe customer facing right, feet at `feet`, height hgt."""
    head_r = hgt * 0.115
    head_cy = feet - hgt + head_r
    # legs / boots
    d.rrect(cx - hgt * 0.10, feet - hgt * 0.30, hgt * 0.085, hgt * 0.30,
            hgt * 0.03, C("3a3f4a"))
    d.rrect(cx + hgt * 0.02, feet - hgt * 0.30, hgt * 0.085, hgt * 0.30,
            hgt * 0.03, C("2e333d"))
    d.ellipse(cx - hgt * 0.045, feet - 4, hgt * 0.075, 9, INK)
    d.ellipse(cx + hgt * 0.085, feet - 4, hgt * 0.075, 9, INK)
    # coat body
    d.poly([(cx - hgt * 0.17, feet - hgt * 0.26),
            (cx + hgt * 0.17, feet - hgt * 0.26),
            (cx + hgt * 0.13, head_cy + head_r * 0.9),
            (cx - hgt * 0.13, head_cy + head_r * 0.9)], coat)
    d.ellipse(cx, feet - hgt * 0.26, hgt * 0.17, hgt * 0.045, coat)
    # arm reaching forward (toward counter)
    d.line(cx + hgt * 0.10, head_cy + head_r * 1.7,
           cx + hgt * 0.30, feet - hgt * 0.52, hgt * 0.075, coat)
    d.circle(cx + hgt * 0.315, feet - hgt * 0.52, hgt * 0.045, skin)
    # head
    d.circle(cx, head_cy, head_r, skin)
    # eye looking right + smile
    d.circle(cx + head_r * 0.42, head_cy - head_r * 0.05, head_r * 0.11, INK)
    d.arc(cx + head_r * 0.35, head_cy + head_r * 0.28, head_r * 0.34,
          0.15 * math.pi, 0.75 * math.pi, 4, INK)
    d.circle(cx + head_r * 0.62, head_cy + head_r * 0.32, head_r * 0.20,
             PINK, blend=0.55)
    if style == "bun":
        d.arc(cx, head_cy - head_r * 0.08, head_r * 1.0,
              math.pi * 0.95, math.pi * 2.05, head_r * 0.55, hair_col)
        d.circle(cx - head_r * 0.85, head_cy - head_r * 0.85, head_r * 0.42,
                 hair_col)
        # scarf
        d.rrect(cx - head_r * 1.05, head_cy + head_r * 0.78,
                head_r * 2.1, head_r * 0.55, head_r * 0.27, GOLD)
    else:  # beanie
        d.ellipse(cx, head_cy - head_r * 0.55, head_r * 1.02, head_r * 0.72,
                  hair_col)
        d.rrect(cx - head_r * 1.05, head_cy - head_r * 0.72,
                head_r * 2.1, head_r * 0.42, head_r * 0.2, hair_col)
        d.circle(cx, head_cy - head_r * 1.35, head_r * 0.30, CREAM)


def snowman(d):
    cx = 295
    # melting puddle + wet trail
    d.ellipse(cx, 905, 215, 42, SNOW_DP, blend=0.75)
    d.ellipse(cx - 30, 898, 150, 30, C("e8f6ff"), blend=0.8)
    for (x, y, rx) in [(105, 935, 46), (180, 958, 34), (60, 905, 30)]:
        d.ellipse(x, y, rx, rx * 0.28, SNOW_DP, blend=0.55)
    # body: big lower ball, slightly slumped to his left
    d.ellipse(cx, 735, 168, 175, SNOW_SH)
    d.ellipse(cx - 8, 725, 160, 168, SNOW)
    d.ellipse(cx - 62, 660, 78, 105, C("ffffff"), blend=0.9)
    # melt drips down the body
    for (x, y, ln) in [(cx + 128, 640, 66), (cx + 148, 700, 44),
                       (cx - 150, 690, 52)]:
        d.rrect(x - 9, y, 18, ln, 9, SNOW)
        d.circle(x, y + ln, 13, SNOW)
    # buttons
    for y in (665, 725, 785):
        d.circle(cx + 18, y, 13, INK)
        d.circle(cx + 14, y - 4, 4, CREAM)
    # head
    hx, hy, hr = cx + 6, 452, 122
    d.circle(hx, hy, hr, SNOW_SH)
    d.circle(hx - 6, hy - 7, hr - 4, SNOW)
    # earmuffs
    d.arc(hx, hy - 6, hr + 4, math.pi * 1.02, math.pi * 1.98, 13, TEAL)
    d.ellipse(hx - hr + 2, hy + 6, 30, 42, TEAL)
    d.ellipse(hx + hr - 6, hy + 6, 30, 42, TEAL)
    d.ellipse(hx - hr + 2, hy + 6, 17, 27, GOLD)
    d.ellipse(hx + hr - 6, hy + 6, 17, 27, GOLD)
    # worried-patient face, eyes glancing right toward the coffee
    for ex in (hx - 42, hx + 44):
        d.ellipse(ex, hy - 26, 21, 25, C("ffffff"))
        d.circle(ex + 10, hy - 22, 10.5, INK)
        d.circle(ex + 14, hy - 26, 3.5, CREAM)
    # raised worried brows
    d.line(hx - 66, hy - 66, hx - 22, hy - 80, 9, INK)
    d.line(hx + 24, hy - 82, hx + 68, hy - 64, 9, INK)
    # carrot nose pointing at the coffee
    d.poly([(hx + 6, hy + 2), (hx + 6, hy + 34), (hx + 138, hy + 26)], ORANGE)
    d.line(hx + 34, hy + 10, hx + 40, hy + 26, 5, C("d96a1e"))
    d.line(hx + 66, hy + 15, hx + 71, hy + 27, 5, C("d96a1e"))
    # small wavy 'oh no, the wait' mouth
    d.ellipse(hx - 2, hy + 54, 16, 12, INK)
    d.ellipse(hx - 2, hy + 54, 8, 5, C("8a4a3a"))
    # rosy melting cheeks + sweat/melt drops
    d.circle(hx - 74, hy + 42, 24, PINK, blend=0.6)
    d.circle(hx + 82, hy + 46, 20, PINK, blend=0.6)
    for (x, y, r) in [(hx + 108, hy - 58, 11), (hx - 116, hy - 30, 9),
                      (hx + 126, hy + 30, 9)]:
        d.poly([(x - r, y), (x + r, y), (x, y - r * 1.9)], BLUE)
        d.circle(x, y + r * 0.4, r, BLUE)
    # scarf
    d.ellipse(hx, hy + hr - 8, 118, 40, RED_D)
    d.ellipse(hx, hy + hr - 18, 118, 38, RED)
    for i in range(-3, 4):
        d.line(hx + i * 32 - 6, hy + hr - 46, hx + i * 32 + 6,
               hy + hr + 4, 6, GOLD)
    # scarf tail
    d.poly([(hx - 92, hy + hr + 6), (hx - 38, hy + hr + 6),
            (hx - 46, hy + hr + 118), (hx - 100, hy + hr + 104)], RED)
    for i in range(3):
        d.line(hx - 96 + i * 18, hy + hr + 106, hx - 96 + i * 18,
               hy + hr + 130, 7, RED_D)
    # left stick arm drooping (melting, tired of waiting)
    d.line(cx - 118, 660, cx - 228, 745, 13, BROWN)
    d.line(cx - 205, 722, cx - 248, 700, 8, BROWN)
    d.line(cx - 212, 730, cx - 252, 742, 8, BROWN)
    d.circle(cx - 232, 752, 10, BLUE)  # drip off the fingertip
    # right stick arm held up, clutching his queue ticket
    d.line(cx + 142, 650, cx + 246, 512, 13, BROWN)
    d.line(cx + 230, 528, cx + 272, 500, 8, BROWN)
    # ticket
    tx, ty = cx + 242, 398
    d.rrect(tx - 6, ty - 6, 104, 122, 12, INK)
    d.rrect(tx, ty, 92, 110, 10, CREAM)
    text(d, "3", tx + 46, ty + 18, 11, RED)
    for i in range(4):
        d.circle(tx + 8 + i * 26, ty + 104, 5, WALL_BOT)


def scene(d):
    # warm cafe wall, vertical gradient
    for y in range(H):
        t = y / H
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        d.rect(0, y, W, 1, col)
    # window with snow outside (top-left): he came in from the cold
    d.rrect(52, 58, 250, 300, 26, WOOD)
    d.rrect(68, 74, 218, 268, 18, C("bfe3f5"))
    d.ellipse(128, 318, 60, 24, SNOW)
    d.ellipse(238, 322, 50, 20, SNOW)
    d.rect(170, 74, 12, 268, WOOD)
    d.rect(68, 198, 218, 12, WOOD)
    for (x, y, r) in [(105, 120, 7), (140, 165, 5), (235, 115, 6),
                      (262, 170, 5), (110, 255, 5), (245, 262, 7),
                      (205, 150, 4), (95, 205, 4)]:
        d.circle(x, y, r, SNOW)
    # hanging lamps
    for lx in (430, 640):
        d.line(lx, 0, lx, 74, 6, INK)
        d.poly([(lx - 52, 128), (lx + 52, 128), (lx + 24, 74),
                (lx - 24, 74)], TEAL_D)
        d.circle(lx, 140, 17, GOLD)
        d.circle(lx, 140, 44, GOLD, blend=0.16)
    # floor
    d.rect(0, 800, W, H - 800, FLOOR)
    d.rect(0, 800, W, 10, FLOOR_D)
    for i, y in enumerate((856, 912, 968)):
        d.rect(0, y, W, 5, FLOOR_D)
    for x in range(60, W, 170):
        d.line(x, 810, x - 46, H, 5, FLOOR_D)

    # ---- coffee counter (right) ----
    # menu board
    d.rrect(706, 66, 292, 238, 18, WOOD)
    d.rrect(720, 80, 264, 210, 12, C("2e3a36"))
    text(d, "HOT", 852, 104, 10, GOLD)
    text(d, "COFFEE", 852, 192, 7, CREAM)
    # little chalk cup under the words
    d.poly([(822, 262), (882, 262), (874, 292), (830, 292)], CREAM)
    d.arc(890, 276, 13, -math.pi / 2, math.pi / 2, 6, CREAM)
    steam(d, 840, 256, 34, 6, C("cfd8d2"))
    steam(d, 864, 256, 34, 6, C("cfd8d2"))
    # shelf with cups
    d.rect(766, 356, 222, 12, WOOD)
    for i, col in enumerate((RED, GOLD, TEAL, CREAM)):
        x = 782 + i * 52
        d.rrect(x, 322, 40, 34, 6, col)
        d.arc(x + 46, 339, 10, -math.pi / 2, math.pi / 2, 6, col)
    # barista behind counter
    bx, by = 905, 438
    d.poly([(bx - 62, 600), (bx + 62, 600), (bx + 46, by + 52),
            (bx - 46, by + 52)], CREAM)
    d.poly([(bx - 40, 600), (bx + 40, 600), (bx + 32, by + 66),
            (bx - 32, by + 66)], TEAL)
    d.circle(bx, by, 52, SKIN2)
    d.ellipse(bx, by - 40, 54, 30, HAIR)
    d.circle(bx, by - 74, 20, HAIR)
    d.circle(bx - 18, by + 2, 5.5, INK)
    d.circle(bx + 18, by + 2, 5.5, INK)
    d.arc(bx, by + 14, 20, 0.15 * math.pi, 0.85 * math.pi, 5, INK)
    d.circle(bx - 34, by + 16, 11, PINK, blend=0.55)
    d.circle(bx + 34, by + 16, 11, PINK, blend=0.55)
    # barista arm offering the cup toward the queue
    d.line(bx - 44, by + 92, 756, 536, 30, CREAM)
    d.circle(752, 538, 17, SKIN2)
    # counter body + top
    d.rrect(676, 566, 348, 300, 10, TEAL)
    for i in range(5):
        d.rect(706 + i * 64, 600, 34, 232, TEAL_D)
    d.rrect(656, 536, 368, 42, 12, WOOD_L)
    d.rrect(656, 536, 368, 14, 7, C("c08b4e"))
    # THE steaming cup on the counter, steam drifting toward the snowman
    cup(d, 718, 452, 1.05)
    steam(d, 700, 420, 105, 10, C("b9ccd6"))
    steam(d, 734, 420, 125, 10, C("b9ccd6"))
    # heat shimmer drifting left toward the queue
    for i in range(3):
        y = 470 + i * 44
        pts = [(636 - j * 24, y + math.sin(j * 1.4) * 9) for j in range(5)]
        d.curve(pts, 7, C("f6b26b"))
    # NOW SERVING sign plate on the counter front
    d.rrect(736, 648, 228, 96, 14, INK)
    d.rrect(742, 654, 216, 84, 11, CREAM)
    text(d, "NOW SERVING", 850, 668, 3.2, INK)
    text(d, "1", 850, 696, 5, RED)

    # ---- the queue (front to back, so the snowman overlaps last) ----
    # soft shadows
    d.ellipse(648, 812, 86, 16, C("7a4a26"), blend=0.45)
    d.ellipse(506, 862, 96, 18, C("7a4a26"), blend=0.45)
    d.ellipse(295, 918, 190, 30, C("7a4a26"), blend=0.35)
    # customer 1 (front, being served)
    human(d, 640, 808, 300, GREEN, SKIN1, RED_D, "beanie")
    # customer 2 (middle, patient, holding an empty cup)
    human(d, 498, 858, 330, PURPLE, SKIN2, HAIR, "bun")
    cup(d, 598, 660, 0.62, body=C("e8e2d4"))
    # hero: the snowman, back of the line, ticket 3, melting
    snowman(d)

    # queue rope barrier in front
    posts = [(120, 968), (420, 938), (660, 900)]
    for i in range(len(posts) - 1):
        (x1, y1), (x2, y2) = posts[i], posts[i + 1]
        pts = [(x1 + (x2 - x1) * t / 20,
                y1 + (y2 - y1) * t / 20 + math.sin(t / 20 * math.pi) * 34)
               for t in range(21)]
        d.curve(pts, 13, RED_D)
        d.curve(pts, 8, RED)
    for (x, y) in posts:
        d.rrect(x - 7, y - 92, 14, 92, 6, GOLD)
        d.circle(x, y - 98, 15, GOLD)
        d.ellipse(x, y, 34, 10, C("c78f2a"))


def downsample(cv, k):
    """Box-downsample the supersampled canvas to W x H RGB bytes."""
    out = bytearray(W * H * 3)
    src, sw = cv.px, cv.w
    n = k * k
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            base = (y * k * sw + x * k) * 3
            for dy in range(k):
                i = base + dy * sw * 3
                for dx in range(k):
                    j = i + dx * 3
                    r += src[j]
                    g += src[j + 1]
                    b += src[j + 2]
            o = (y * W + x) * 3
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    cv = Canvas(W * SS, H * SS)
    scene(P(cv, SS))
    rgb = downsample(cv, SS)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.dirname(
        os.path.abspath(__file__))
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, rgb)
    print(f"wrote {path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
