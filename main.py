#!/usr/bin/env python3
"""Deny Everything: a golden retriever, an exploded sofa cushion, no regrets.

Pure-stdlib editorial cartoon renderer. Draws at 2x and box-downsamples to a
1024x1024 PNG at /output/entry.png (override with argv[1] for local tests).
"""
import math
import os
import struct
import sys
import zlib

SS = 2                      # supersample factor
W = H = 1024
INK = (34, 43, 54)          # confident navy outline
WALL = (250, 231, 199)
WALL2 = (244, 214, 170)
FLOOR = (196, 116, 74)
FLOOR_D = (170, 94, 58)
RUG = (176, 72, 62)
RUG2 = (214, 138, 92)
SOFA = (23, 126, 137)
SOFA_L = (38, 152, 160)
SOFA_D = (14, 92, 102)
GOLD = (232, 163, 61)
GOLD_D = (199, 124, 38)
GOLD_L = (247, 196, 106)
CREAM = (255, 240, 214)
FLUFF = (255, 255, 252)
FLUFF_S = (198, 214, 224)
PINK = (244, 160, 140)
RED = (205, 62, 52)


class Canvas:
    def __init__(self):
        self.w = self.h = W * SS
        self.px = bytearray(self.w * self.h * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(round(x0 * SS)))
        x1 = min(self.w - 1, int(round(x1 * SS)))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for yy in range(int(y0 * SS), int(y1 * SS) + 1):
            self.span(yy, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0):
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
        exty = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
        for yy in range(int((cy - exty) * SS), int((cy + exty) * SS) + 1):
            dy = yy / SS - cy
            # ((dx*ca+dy*sa)/rx)^2 + ((-dx*sa+dy*ca)/ry)^2 = 1  -> quadratic in dx
            A = (ca / rx) ** 2 + (sa / ry) ** 2
            B = 2 * dy * sa * ca * (1 / rx ** 2 - 1 / ry ** 2)
            C = (dy * sa / rx) ** 2 + (dy * ca / ry) ** 2 - 1
            disc = B * B - 4 * A * C
            if disc < 0:
                continue
            r = math.sqrt(disc)
            self.span(yy, cx + (-B - r) / (2 * A), cx + (-B + r) / (2 * A), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            xs = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], color)

    def line(self, p, q, width, color):
        dx, dy = q[0] - p[0], q[1] - p[1]
        n = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / n * width / 2, dx / n * width / 2
        self.polygon([(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny),
                      (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)], color)
        self.circle(p[0], p[1], width / 2, color)
        self.circle(q[0], q[1], width / 2, color)

    def polyline(self, pts, width, color, close=False):
        seq = list(pts) + ([pts[0]] if close else [])
        for p, q in zip(seq, seq[1:]):
            self.line(p, q, width, color)

    def bezier(self, p0, p1, p2, p3, width, color, steps=36):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            u = 1 - t
            pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                        3 * u * t * t * p2[0] + t**3 * p3[0],
                        u**3 * p0[1] + 3 * u * u * t * p1[1] +
                        3 * u * t * t * p2[1] + t**3 * p3[1]))
        self.polyline(pts, width, color)
        return pts

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        pts = [(cx + rx * math.cos(math.radians(a)),
                cy + ry * math.sin(math.radians(a)))
               for a in [a0 + (a1 - a0) * i / 40 for i in range(41)]]
        self.polyline(pts, width, color)

    def rrect_pts(self, x0, y0, x1, y1, r):
        pts = []
        for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                           (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            for i in range(13):
                a = math.radians(a0 + 90 * i / 12)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        return pts

    def rrect(self, x0, y0, x1, y1, r, color, outline=None, ow=9):
        pts = self.rrect_pts(x0, y0, x1, y1, r)
        self.polygon(pts, color)
        if outline:
            self.polyline(pts, ow, outline, close=True)

    def blob(self, ctrl, color, outline=None, ow=9):
        """Closed Catmull-Rom blob through control points: soft body shapes."""
        pts = []
        n = len(ctrl)
        for i in range(n):
            p0, p1 = ctrl[(i - 1) % n], ctrl[i]
            p2, p3 = ctrl[(i + 1) % n], ctrl[(i + 2) % n]
            for j in range(14):
                t = j / 14
                pts.append(tuple(
                    0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t +
                           (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t +
                           (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t ** 3)
                    for k in (0, 1)))
        self.polygon(pts, color)
        if outline:
            self.polyline(pts, ow, outline, close=True)
        return pts

    def cloud(self, cx, cy, s, bumps=((0, 0, 1.0), (-0.8, 0.25, 0.72),
                                     (0.8, 0.25, 0.75), (-0.4, -0.35, 0.7),
                                     (0.45, -0.38, 0.66))):
        for bx, by, br in bumps:                     # shadow/outline pass
            self.circle(cx + bx * s, cy + by * s + s * 0.10, br * s + 4.5, FLUFF_S)
        for bx, by, br in bumps:                     # white pass
            self.circle(cx + bx * s, cy + by * s, br * s, FLUFF)


# ---- tiny stroke font (unit box, y down) -----------------------------------
GLYPHS = {
    "I": [[(0.2, 0), (0.8, 0)], [(0.5, 0), (0.5, 1)], [(0.2, 1), (0.8, 1)]],
    "T": [[(0, 0), (1, 0)], [(0.5, 0), (0.5, 1)]],
    "W": [[(0, 0), (0.24, 1), (0.5, 0.3), (0.76, 1), (1, 0)]],
    "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.24, 0.66), (0.76, 0.66)]],
    "S": [[(0.85, 0.18), (0.55, 0), (0.2, 0.12), (0.15, 0.4), (0.5, 0.55),
           (0.85, 0.65), (0.8, 0.9), (0.45, 1), (0.12, 0.85)]],
    "N": [[(0, 1), (0, 0), (1, 1), (1, 0)]],
    "'": [[(0.55, 0), (0.42, 0.3)]],
    "M": [[(0, 1), (0, 0), (0.5, 0.55), (1, 0), (1, 1)]],
    "E": [[(0.85, 0), (0.1, 0), (0.1, 1), (0.85, 1)], [(0.1, 0.5), (0.7, 0.5)]],
    "!": [[(0.5, 0), (0.5, 0.68)]],
}


def draw_text(c, text, cx, cy, size, color, width=9):
    adv = size * 0.78
    x = cx - adv * len(text) / 2
    for ch in text:
        if ch in GLYPHS:
            for stroke in GLYPHS[ch]:
                pts = [(x + px * size * 0.62, cy - size / 2 + py * size)
                       for px, py in stroke]
                c.polyline(pts, width, color)
            if ch == "!":
                c.circle(x + 0.31 * size, cy + size / 2 - width * 0.4,
                         width * 0.62, color)
        x += adv


def draw():
    c = Canvas()
    # room ------------------------------------------------------------------
    c.rect(0, 0, 1024, 1024, WALL)
    for gx in range(64, 1024, 128):                  # faint wallpaper dots
        for gy in range(56, 700, 112):
            c.circle(gx + (32 if (gy // 112) % 2 else 0), gy, 5, WALL2)
    c.rect(0, 822, 1024, 1024, FLOOR)
    for fy in (862, 908, 958):
        c.line((0, fy), (1024, fy), 5, FLOOR_D)
    for fx, fy in ((180, 822), (560, 862), (860, 822), (330, 908),
                   (730, 908), (120, 958), (520, 958), (900, 958)):
        c.line((fx, fy), (fx, fy + 44), 5, FLOOR_D)
    c.line((0, 822), (1024, 822), 8, INK)
    c.ellipse(512, 922, 448, 92, RUG)
    c.ellipse(512, 922, 398, 74, RUG2)
    c.ellipse(512, 922, 338, 56, RUG)

    # crooked picture frame, knocked askew by the blast ----------------------
    frame = [(78, 96), (268, 66), (292, 238), (102, 268)]
    c.polygon(frame, (146, 92, 52))
    c.polyline(frame, 9, INK, close=True)
    inner = [(100, 114), (252, 90), (272, 222), (120, 246)]
    c.polygon(inner, (176, 216, 226))
    c.circle(150, 138, 22, (250, 199, 90))           # sun
    c.polygon([(104, 240), (170, 168), (224, 232), (268, 196), (274, 224),
               (122, 248)], (110, 168, 104))         # hills

    # sofa -------------------------------------------------------------------
    c.ellipse(512, 848, 440, 46, (150, 80, 54))      # ground shadow
    for lx in (168, 812):                            # legs
        c.polygon([(lx, 800), (lx + 44, 800), (lx + 36, 856), (lx + 8, 856)], INK)
    c.rrect(118, 322, 906, 680, 76, SOFA, INK, 10)   # backrest
    for bx in (150, 382, 614):                       # back cushions
        c.rrect(bx, 352, bx + 212, 640, 44, SOFA_L)
        c.circle(bx + 106, 470, 10, SOFA_D)          # button
        c.circle(bx + 106, 560, 10, SOFA_D)
    c.rrect(140, 636, 884, 826, 40, SOFA, INK, 10)   # seat base
    c.rrect(196, 618, 412, 734, 36, SOFA_L, INK, 8)  # surviving cushions
    c.rrect(612, 618, 828, 734, 36, SOFA_L, INK, 8)
    for sx in range(222, 396, 34):                   # their seams, still intact
        c.line((sx, 646), (sx + 14, 662), 6, CREAM)
    for sx in range(640, 812, 34):
        c.line((sx, 646), (sx + 14, 662), 6, CREAM)
    for ax in (78, 818):                             # arms
        c.rrect(ax, 502, ax + 128, 816, 54, SOFA, INK, 10)
        c.ellipse(ax + 64, 528, 52, 30, SOFA_L)
    c.cloud(142, 494, 28)                            # fluff on the arms
    c.cloud(882, 488, 32)

    # the exploded centre cushion: crater, torn flaps, stuffing volcano -----
    cx, cy = 512, 748
    flap = []
    for i in range(28):
        a = 2 * math.pi * i / 28
        r = 1.0 if i % 2 == 0 else 0.76
        flap.append((cx + 344 * r * math.cos(a), cy + 112 * r * math.sin(a)))
    c.polygon(flap, SOFA_D)
    c.polyline(flap, 8, INK, close=True)
    c.ellipse(cx, cy, 272, 80, (8, 52, 60))          # the hole itself
    for bx, by, bs in ((-228, -26, 60), (-148, -52, 68), (0, -40, 84),
                       (150, -52, 68), (230, -24, 58), (-70, 14, 66),
                       (72, 16, 66)):
        c.cloud(cx + bx, cy + by, bs)                # stuffing mound
    c.cloud(296, 566, 44)                            # blast clouds at his
    c.cloud(730, 566, 44)                            # shoulders, behind him

    # flying fluff + blast motion -------------------------------------------
    for fx, fy, fs in ((238, 402, 34), (330, 262, 26), (706, 252, 24),
                       (826, 392, 36), (168, 600, 30), (872, 606, 30),
                       (408, 168, 20), (640, 150, 18)):
        c.cloud(fx, fy, fs)
    c.cloud(286, 84, 17)                             # fluff landed on the frame
    c.cloud(952, 300, 15)                            # ...and on the wall

    # ---- the dog, planted proudly in the wreckage --------------------------
    c.bezier((640, 742), (770, 760), (812, 668), (742, 622), 46, GOLD_D)  # tail
    c.bezier((640, 742), (770, 760), (812, 668), (742, 622), 30, GOLD)
    c.cloud(748, 618, 26)                            # fluff on the tail tip
    c.ellipse(384, 718, 106, 116, GOLD, -18)         # haunches
    c.ellipse(640, 718, 106, 116, GOLD, 18)
    c.arc(384, 718, 106, 116, 18, 162, 9, INK)
    c.arc(640, 718, 106, 116, 18, 162, 9, INK)
    c.blob([(512, 416), (612, 452), (662, 562), (654, 702), (598, 800),
            (426, 800), (370, 702), (362, 562), (412, 452)], GOLD, INK, 9)
    c.ellipse(512, 624, 98, 168, CREAM)               # chest bib
    for i in range(5):                               # chest fur zigzag
        c.line((456 + i * 28, 474 + (i % 2) * 14), (470 + i * 28, 496), 7, GOLD_L)
    # front leg planted straight down, paw on the stuffing
    c.line((450, 634), (438, 790), 68, GOLD)
    c.line((418, 644), (408, 784), 8, INK)
    c.line((484, 644), (470, 784), 8, INK)
    c.ellipse(440, 802, 58, 32, GOLD_L)
    c.arc(440, 802, 58, 32, 0, 360, 8, INK)
    for tx in (-26, 0, 26):
        c.line((440 + tx, 794), (440 + tx, 810), 6, INK)
    # raised paw: the universal "stop, wasn't me"
    c.line((606, 556), (700, 632), 58, GOLD)         # upper arm
    c.line((700, 632), (726, 508), 52, GOLD)         # forearm up
    c.line((676, 620), (700, 512), 8, INK)
    c.line((728, 640), (752, 518), 8, INK)
    c.ellipse(730, 478, 54, 62, GOLD_L, -8)          # paw pad facing viewer
    c.arc(730, 478, 54, 62, 0, 360, 9, INK)
    c.ellipse(730, 496, 26, 20, PINK)                # main pad
    for px, py in ((694, 452), (718, 436), (744, 436), (766, 454)):
        c.ellipse(px, py, 11, 14, PINK)              # toe beans

    # head: chin up, eyes slid sideways, innocence at maximum ----------------
    c.ellipse(382, 392, 62, 128, GOLD_D, 14)         # ears
    c.ellipse(642, 392, 62, 128, GOLD_D, -14)
    c.arc(382, 392, 62, 128, 60, 330, 9, INK)
    c.arc(642, 392, 62, 128, -150, 120, 9, INK)
    c.ellipse(512, 322, 156, 140, GOLD)
    c.arc(512, 322, 156, 140, -30, 210, 9, INK)
    c.ellipse(512, 262, 118, 78, GOLD_L)             # forehead sheen
    c.ellipse(512, 322, 156, 140, GOLD)              # (re-cover, keep flat)
    c.cloud(452, 196, 46)                            # fluff wig, worn proudly
    c.cloud(540, 178, 30)
    c.cloud(498, 222, 18)                            # one strand escaping
    c.ellipse(512, 398, 92, 64, CREAM)               # muzzle
    c.arc(512, 398, 92, 64, 15, 165, 8, INK)
    c.ellipse(512, 372, 34, 24, INK)                 # nose
    c.ellipse(500, 363, 11, 7, (120, 130, 145))
    c.line((512, 394), (512, 416), 7, INK)
    c.bezier((512, 416), (478, 442), (448, 438), (436, 418), 8, INK)  # smug
    c.bezier((512, 416), (546, 446), (584, 440), (592, 414), 8, INK)  # smile
    c.circle(600, 430, 7, INK)                       # smirk dimple
    for ex in (452, 572):                            # eyes, glancing away
        c.ellipse(ex, 318, 27, 31, (255, 255, 255))
        c.arc(ex, 318, 27, 31, 0, 360, 7, INK)
        c.circle(ex + 13, 314, 13, INK)              # pupils slid right
        c.circle(ex + 17, 308, 4.5, (255, 255, 255))
    c.bezier((416, 262), (448, 240), (484, 242), (500, 260), 10, INK)  # brows
    c.bezier((540, 252), (574, 232), (606, 238), (618, 256), 10, INK)  # raised
    c.ellipse(404, 386, 30, 18, PINK)                # blush of the guilty
    c.ellipse(620, 386, 30, 18, PINK)
    c.cloud(624, 432, 15)                            # fluff stuck to cheek
    c.cloud(392, 500, 22)                            # fluff hanging off ear

    # torn cushion flaps flung outward at the crater rim, over his haunches --
    for flap_pts in ([(312, 726), (204, 682), (238, 750), (176, 778),
                      (300, 806)],
                     [(712, 726), (820, 682), (786, 750), (848, 778),
                      (724, 806)]):
        c.polygon(flap_pts, SOFA)
        c.polyline(flap_pts, 8, INK, close=True)
        mid = ((flap_pts[0][0] + flap_pts[4][0]) / 2,
               (flap_pts[0][1] + flap_pts[4][1]) / 2)
        for t in (0.25, 0.5, 0.75):                  # ripped seam stitches
            sx = mid[0] + (flap_pts[1][0] - mid[0]) * t
            sy = mid[1] + (flap_pts[1][1] - mid[1]) * t
            c.line((sx - 8, sy + 6), (sx + 8, sy - 6), 6, CREAM)
        c.cloud(flap_pts[1][0] + 26, flap_pts[1][1] + 34, 26)
    # a spring, sprung clean out of the cushion, still boinging
    spring = [(318 + 26 * (1 if i % 2 else -1), 742 - i * 19) for i in range(7)]
    c.polyline([(336, 762)] + spring + [(318, 608)], 10, (120, 132, 142))
    c.circle(318, 598, 16, RED)
    c.arc(318, 598, 16, 16, 0, 360, 6, INK)

    # foreground drifts of fluff across rug and floor ------------------------
    for fx, fy, fs in ((170, 902, 46), (332, 938, 54), (548, 912, 42),
                       (722, 942, 58), (888, 898, 44), (442, 974, 40),
                       (642, 980, 36), (252, 866, 16), (792, 864, 15),
                       (612, 874, 13), (122, 960, 18), (932, 964, 16)):
        c.cloud(fx, fy, fs)
    c.cloud(516, 856, 44)                            # drift at his feet

    # speech bubble ------------------------------------------------------------
    c.polygon([(660, 198), (650, 320), (718, 212)], FLUFF)
    c.line((660, 198), (650, 320), 8, INK)
    c.line((650, 320), (718, 212), 8, INK)
    c.rrect(584, 44, 982, 216, 52, FLUFF, INK, 10)
    draw_text(c, "IT WASN'T", 783, 100, 49, INK, 10)
    draw_text(c, "ME!", 783, 168, 60, RED, 12)
    return c


def to_png(c):
    # box-downsample SSxSS -> 1024x1024
    sw, px = c.w, c.px
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * sw * 3
        r1 = (2 * y + 1) * sw * 3
        for x in range(W):
            i = r0 + 6 * x
            j = r1 + 6 * x
            raw.append((px[i] + px[i + 3] + px[j] + px[j + 3]) >> 2)
            raw.append((px[i + 1] + px[i + 4] + px[j + 1] + px[j + 4]) >> 2)
            raw.append((px[i + 2] + px[i + 5] + px[j + 2] + px[j + 5]) >> 2)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    try:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    except OSError:
        out = "entry.png"
    data = to_png(draw())
    with open(out, "wb") as f:
        f.write(data)
    print(f"wrote {out} ({len(data)} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
