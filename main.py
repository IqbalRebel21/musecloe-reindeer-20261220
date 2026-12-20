#!/usr/bin/env python3
"""One wordless picture: Santa's reindeer caught napping on the job.

Pure-stdlib flat illustration. Drawn at 2x and box-downsampled to
1024x1024, written as a PNG to /output/entry.png.
The gag: the reindeer is fast asleep with its head on the gift sack,
Santa's hat slipped down over one eye like a sleep mask, its harness
half off and dangling, an alarm clock ringing unheard in the snow,
while the loaded sleigh waits behind it. No letters anywhere.
"""
import math
import os
import struct
import zlib

SS = 2                      # supersample factor
W = 1024 * SS
H = 1024 * SS

# palette -------------------------------------------------------------
INK = (38, 30, 46)          # warm dark outline
SKY_TOP = (18, 30, 66)
SKY_LOW = (52, 84, 138)
MOON = (255, 233, 176)
SNOW = (238, 244, 255)
SNOW_SH = (178, 202, 238)
PINE = (20, 58, 50)
PINE_D = (14, 42, 38)
FUR = (168, 104, 62)
FUR_D = (128, 74, 42)
FUR_L = (232, 195, 154)
ANTLER = (107, 66, 38)
NOSE = (226, 59, 59)
RED = (201, 42, 50)
RED_D = (158, 28, 38)
GOLD = (242, 185, 59)
GREEN = (46, 125, 91)
GREEN_D = (34, 94, 68)
CREAM = (255, 248, 232)
TEAL = (44, 150, 160)
PLUM = (122, 78, 150)


def C(rgb, a=255):
    return (rgb[0], rgb[1], rgb[2], a)


class Canvas:
    def __init__(self):
        self.px = [bytearray(W * 3) for _ in range(H)]

    def blend(self, x, y, col):
        if 0 <= x < W and 0 <= y < H:
            a = col[3]
            row = self.px[y]
            i = x * 3
            if a == 255:
                row[i] = col[0]; row[i + 1] = col[1]; row[i + 2] = col[2]
            elif a:
                ia = 255 - a
                row[i] = (col[0] * a + row[i] * ia) // 255
                row[i + 1] = (col[1] * a + row[i + 1] * ia) // 255
                row[i + 2] = (col[2] * a + row[i + 2] * ia) // 255

    def vgradient(self, top, bottom, y0=0, y1=1024):
        for yy in range(int(y0 * SS), int(y1 * SS)):
            t = (yy / SS - y0) / max(1.0, (y1 - y0))
            r = int(top[0] + (bottom[0] - top[0]) * t)
            g = int(top[1] + (bottom[1] - top[1]) * t)
            b = int(top[2] + (bottom[2] - top[2]) * t)
            self.px[yy][:] = bytes((r, g, b)) * W

    def _fill_row(self, y, xa, xb, col):
        xa = max(0, xa); xb = min(W - 1, xb)
        if xb < xa or not (0 <= y < H):
            return
        row = self.px[y]
        if col[3] == 255:
            row[xa * 3:(xb + 1) * 3] = bytes(col[:3]) * (xb - xa + 1)
        else:
            a = col[3]; ia = 255 - a
            for x in range(xa, xb + 1):
                i = x * 3
                row[i] = (col[0] * a + row[i] * ia) // 255
                row[i + 1] = (col[1] * a + row[i + 1] * ia) // 255
                row[i + 2] = (col[2] * a + row[i + 2] * ia) // 255

    def polygon(self, pts, col):
        """Scanline fill; pts in 1024-space."""
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        y_lo = max(0, int(min(ys))); y_hi = min(H - 1, int(max(ys)))
        n = len(p)
        for y in range(y_lo, y_hi + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x1, y1 = p[i]; x2, y2 = p[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._fill_row(y, int(nodes[i]), int(nodes[i + 1]), col)

    def ellipse(self, cx, cy, rx, ry, col, rot=0.0):
        cx *= SS; cy *= SS; rx *= SS; ry *= SS
        cr = math.cos(rot); sr = math.sin(rot)
        exty = math.sqrt((rx * sr) ** 2 + (ry * cr) ** 2) + 2
        acoef = (cr / rx) ** 2 + (sr / ry) ** 2
        for y in range(max(0, int(cy - exty)), min(H - 1, int(cy + exty)) + 1):
            dy = y + 0.5 - cy
            bcoef = 2 * dy * cr * sr * (1.0 / (rx * rx) - 1.0 / (ry * ry))
            ccoef = dy * dy * ((sr / rx) ** 2 + (cr / ry) ** 2) - 1.0
            disc = bcoef * bcoef - 4 * acoef * ccoef
            if disc < 0:
                continue
            root = math.sqrt(disc)
            xa = cx + (-bcoef - root) / (2 * acoef)
            xb = cx + (-bcoef + root) / (2 * acoef)
            self._fill_row(y, int(xa), int(xb), col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def capsule(self, x1, y1, x2, y2, width, col):
        """Thick segment, filled row by row (the shape is convex)."""
        x1 *= SS; y1 *= SS; x2 *= SS; y2 *= SS
        r = width * SS / 2.0
        dx = x2 - x1; dy = y2 - y1
        length = math.hypot(dx, dy) or 1.0
        y_lo = max(0, int(min(y1, y2) - r - 1)); y_hi = min(H - 1, int(max(y1, y2) + r + 1))
        for y in range(y_lo, y_hi + 1):
            py = y + 0.5
            lo = None; hi = None
            for ex, ey in ((x1, y1), (x2, y2)):       # round caps
                ddy = py - ey
                if abs(ddy) <= r:
                    ext = math.sqrt(r * r - ddy * ddy)
                    lo = ex - ext if lo is None else min(lo, ex - ext)
                    hi = ex + ext if hi is None else max(hi, ex + ext)
            # strip between the caps: |perp| <= r and 0 <= projection <= L^2
            slo, shi = -1e18, 1e18
            if abs(dy) > 1e-9:
                c = (py - y1) * dx
                a1 = x1 + (c - r * length) / dy
                a2 = x1 + (c + r * length) / dy
                slo, shi = min(a1, a2), max(a1, a2)
            elif abs(py - y1) > r:
                slo, shi = 1.0, -1.0
            if abs(dx) > 1e-9:
                c = (py - y1) * dy
                b1 = x1 - c / dx
                b2 = x1 + (length * length - c) / dx
                slo = max(slo, min(b1, b2)); shi = min(shi, max(b1, b2))
            if slo <= shi:
                lo = slo if lo is None else min(lo, slo)
                hi = shi if hi is None else max(hi, shi)
            if lo is not None:
                self._fill_row(y, int(lo), int(hi), col)

    def polyline(self, pts, width, col):
        for i in range(len(pts) - 1):
            self.capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width, col)

    def rrect(self, cx, cy, w, h, rad, col, rot=0.0):
        """Rounded rectangle, optionally rotated (radians)."""
        cx *= SS; cy *= SS; hw = w * SS / 2.0; hh = h * SS / 2.0; rad *= SS
        cr = math.cos(rot); sr = math.sin(rot)
        extx = hw * abs(cr) + hh * abs(sr) + 2
        exty = hw * abs(sr) + hh * abs(cr) + 2
        for y in range(max(0, int(cy - exty)), min(H - 1, int(cy + exty)) + 1):
            dy = y + 0.5 - cy
            for x in range(max(0, int(cx - extx)), min(W - 1, int(cx + extx)) + 1):
                dx = x + 0.5 - cx
                u = abs(dx * cr + dy * sr) - (hw - rad)
                v = abs(-dx * sr + dy * cr) - (hh - rad)
                qu = u if u > 0 else 0.0
                qv = v if v > 0 else 0.0
                if qu * qu + qv * qv <= rad * rad:
                    self.blend(x, y, col)


def bez(p0, p1, p2, p3, steps=40):
    pts = []
    for i in range(steps + 1):
        t = i / steps; u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts


def arc(cx, cy, rx, ry, a0, a1, steps=36):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
             cy + ry * math.sin(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]


def outlined_ellipse(cv, cx, cy, rx, ry, fill, rot=0.0, ow=7):
    cv.ellipse(cx, cy, rx + ow / 2, ry + ow / 2, C(INK), rot)
    cv.ellipse(cx, cy, rx, ry, C(fill), rot)


def star(cv, cx, cy, r, col):
    cv.polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
                (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
                (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
                (cx - r * 0.28, cy - r * 0.28)], col)


def pine(cv, cx, base, hgt, col):
    w = hgt * 0.34
    cv.polygon([(cx - w * 0.12, base), (cx + w * 0.12, base),
                (cx + w * 0.12, base - hgt * 0.16), (cx - w * 0.12, base - hgt * 0.16)], C((74, 48, 32)))
    for i, (yy, ww) in enumerate([(0.10, 1.0), (0.38, 0.78), (0.64, 0.54)]):
        top = base - hgt * (yy + 0.42)
        cv.polygon([(cx - w * ww, base - hgt * yy), (cx + w * ww, base - hgt * yy),
                    (cx, top)], C(col))
        # snow dusting on each tier
        cv.polyline([(cx - w * ww * 0.72, base - hgt * yy - hgt * 0.055),
                     (cx, base - hgt * yy - hgt * 0.10),
                     (cx + w * ww * 0.72, base - hgt * yy - hgt * 0.055)],
                    7, C(SNOW, 200))


def gift(cv, cx, cy, w, h, box, ribbon, rot=0.0):
    cv.rrect(cx, cy, w + 9, h + 9, 10, C(INK), rot)
    cv.rrect(cx, cy, w, h, 8, C(box), rot)
    cr = math.cos(rot); sr = math.sin(rot)
    def rotp(dx, dy):
        return (cx + dx * cr - dy * sr, cy + dx * sr + dy * cr)
    cv.polyline([rotp(0, -h / 2), rotp(0, h / 2)], 10, C(ribbon))
    cv.polyline([rotp(-w / 2, 0), rotp(w / 2, 0)], 10, C(ribbon))
    bx, by = rotp(0, -h / 2 - 3)
    cv.ellipse(bx - 13, by - 5, 14, 8, C(ribbon), rot - 0.6)
    cv.ellipse(bx + 13, by - 5, 14, 8, C(ribbon), rot + 0.6)
    cv.circle(bx, by - 3, 6.5, C(ribbon))


def draw():
    cv = Canvas()
    # --- night sky, moon, stars -------------------------------------
    cv.vgradient(SKY_TOP, SKY_LOW, 0, 760)
    for i in range(90):
        x = ((i + 7) * 2654435761 >> 9) % 1024
        y = ((i + 13) * 2246822519 >> 11) % 560
        r = 2.2 + (i % 3)
        cv.circle(x, y, r, C(CREAM, 150 + (i % 4) * 25))
    star(cv, 150, 120, 17, C(CREAM, 235))
    star(cv, 560, 90, 13, C(CREAM, 220))
    star(cv, 700, 250, 11, C(CREAM, 200))
    for k in range(11):
        cv.circle(852, 152, 196 - k * 10, C(MOON, 8))
    cv.circle(852, 152, 84, C(MOON))
    cv.circle(822, 128, 15, C((242, 214, 150)))
    cv.circle(878, 182, 11, C((242, 214, 150)))
    cv.circle(868, 116, 8, C((242, 214, 150)))

    # --- pines + snow ground ----------------------------------------
    pine(cv, 38, 745, 380, PINE_D)
    pine(cv, 128, 730, 250, PINE)
    pine(cv, 992, 725, 330, PINE_D)
    # string lights on the small pine
    for i in range(9):
        t = i / 8
        x = 84 + 88 * t
        y = 560 + 120 * t + 16 * math.sin(t * math.pi)
        col = [RED, GOLD, TEAL, (240, 130, 170)][i % 4]
        cv.circle(x, y, 10, C(col, 70))
        cv.circle(x, y, 5.5, C(col))
    ground = ([(0, 724)] + bez((0, 724), (300, 692), (700, 716), (1024, 700), 30)
              + [(1024, 1024), (0, 1024)])
    cv.polygon(ground, C(SNOW))
    cv.ellipse(520, 888, 480, 78, C(SNOW_SH, 150))          # hollow shadow
    cv.ellipse(830, 862, 190, 34, C(SNOW_SH, 170))          # sleigh shadow
    for dy in (0, 26):                                      # runner tracks
        cv.polyline(bez((1024, 884 + dy), (900, 900 + dy), (790, 896 + dy), (700, 884 + dy), 20),
                    7, C(SNOW_SH, 190))

    # --- the waiting sleigh (right) ---------------------------------
    gift(cv, 792, 552, 112, 92, TEAL, GOLD, -0.07)
    gift(cv, 908, 540, 102, 112, PLUM, GOLD, 0.09)
    gift(cv, 852, 462, 92, 82, RED, GOLD, 0.04)
    gift(cv, 752, 492, 66, 58, GREEN, GOLD, -0.16)
    sleigh = (bez((694, 628), (730, 592), (820, 584), (892, 592), 16)
              + bez((892, 592), (940, 596), (962, 560), (958, 512), 14)
              + bez((958, 512), (986, 600), (972, 706), (930, 752), 16)
              + bez((930, 752), (850, 782), (748, 780), (712, 744), 16)
              + bez((712, 744), (692, 700), (688, 662), (694, 628), 12))
    cv.polygon([(x, y + 7) for x, y in sleigh], C(INK))
    cv.polygon(sleigh, C(RED_D))
    inner = (bez((716, 640), (760, 614), (850, 608), (912, 618), 14)
             + bez((912, 618), (940, 650), (936, 706), (906, 732), 12)
             + bez((906, 732), (830, 756), (756, 752), (728, 724), 14)
             + bez((728, 724), (714, 692), (712, 664), (716, 640), 10))
    cv.polygon(inner, C(RED))
    cv.polyline(bez((700, 630), (770, 596), (880, 596), (946, 540), 24), 11, C(GOLD))
    cv.polyline(arc(838, 682, 52, 34, math.pi * 0.9, math.pi * 2.15), 9, C(GOLD))
    cv.circle(838, 682, 9, C(GOLD))
    # runner + supports
    runner = bez((648, 812), (700, 856), (880, 862), (982, 846), 24)
    cv.polyline(runner, 17, C(INK))
    cv.polyline(runner, 10, C(GOLD))
    cv.polyline(bez((648, 812), (626, 790), (628, 762), (652, 748), 14), 15, C(INK))
    cv.polyline(bez((648, 812), (626, 790), (628, 762), (652, 748), 14), 8, C(GOLD))
    for x in (756, 896):
        cv.capsule(x, 768, x - 8, 842, 15, C(INK))
        cv.capsule(x, 768, x - 8, 842, 8, C(GOLD))

    # --- reindeer body, curled up asleep ----------------------------
    outlined_ellipse(cv, 478, 668, 288, 162, FUR, -0.04)          # barrel
    outlined_ellipse(cv, 622, 652, 132, 138, FUR, 0.1)            # haunch
    cv.ellipse(486, 736, 214, 96, C((226, 186, 146)), -0.03)      # belly
    cv.ellipse(640, 700, 86, 92, C(FUR_D, 90), 0.2)               # haunch shade
    for cx, cy, r in [(724, 636, 26)]:
        cv.circle(cx, cy, r + 4, C(INK))
    for cx, cy, r in [(724, 636, 26)]:
        cv.circle(cx, cy, r, C(CREAM))                            # tail puff
    # slack traces lying across the belly, harness to sleigh
    for dy in (0, 24):
        trace = bez((448, 648 + dy), (556, 766 + dy), (636, 760 + dy), (706, 668 + dy), 30)
        cv.polyline(trace, 13, C(INK))
        cv.polyline(trace, 7, C((110, 70, 44)))
    # tucked hind leg + hoof
    outlined_ellipse(cv, 606, 792, 118, 50, FUR_D, -0.13)
    outlined_ellipse(cv, 706, 806, 40, 27, (74, 48, 32), -0.2)
    # tucked far front leg
    outlined_ellipse(cv, 446, 822, 96, 38, FUR_D, 0.05)
    outlined_ellipse(cv, 532, 826, 34, 24, (74, 48, 32), 0.1)

    # --- gift sack used as a pillow: plump, seamed, patched ---------
    outlined_ellipse(cv, 238, 792, 200, 132, GREEN, -0.03)
    cv.ellipse(238, 856, 164, 62, C(GREEN_D, 130), -0.03)
    cv.ellipse(180, 726, 118, 44, C((86, 168, 122), 110), -0.08)  # top light
    for sx in (118, 238, 356):                                    # seams
        cv.polyline(bez((sx, 682), (sx - 26, 780), (sx - 20, 866), (sx + 6, 912), 18),
                    7, C(GREEN_D, 170))
    cv.polyline(bez((66, 748), (190, 700), (340, 702), (414, 764), 20), 9, C(GREEN_D))
    cv.rrect(104, 822, 82, 62, 10, C(INK), 0.16)                  # patch
    cv.rrect(104, 822, 72, 52, 8, C((238, 214, 170)), 0.16)
    for i in range(5):
        px_ = 72 + i * 16
        cv.capsule(px_, 801 + i * 3, px_ + 9, 803 + i * 3, 5, C((180, 140, 96)))
        cv.capsule(px_ - 4, 841 + i * 3, px_ + 5, 843 + i * 3, 5, C((180, 140, 96)))

    # front leg draped over the sack
    leg = bez((356, 716), (318, 786), (268, 826), (204, 842), 22)
    cv.polyline(leg, 66, C(INK))
    cv.polyline(leg, 54, C(FUR))
    outlined_ellipse(cv, 186, 846, 42, 27, (74, 48, 32), 0.25)    # hoof

    # --- antlers (behind the head) ----------------------------------
    def antler(base, tip, branches, col, w0):
        beam = bez(base, (base[0] - 26, base[1] - 90), (tip[0] + 30, tip[1] + 90), tip, 24)
        for i in range(len(beam) - 1):
            w = w0 * (1 - 0.55 * i / len(beam))
            cv.capsule(beam[i][0], beam[i][1], beam[i + 1][0], beam[i + 1][1], w + 9, C(INK))
        for i in range(len(beam) - 1):
            w = w0 * (1 - 0.55 * i / len(beam))
            cv.capsule(beam[i][0], beam[i][1], beam[i + 1][0], beam[i + 1][1], w, C(col))
        for (bx, by), (tx, ty) in branches:
            tine = bez((bx, by), (bx + (tx - bx) * 0.4, by - 26), (tx - 8, ty + 30), (tx, ty), 14)
            for i in range(len(tine) - 1):
                w = w0 * 0.62 * (1 - 0.5 * i / len(tine))
                cv.capsule(tine[i][0], tine[i][1], tine[i + 1][0], tine[i + 1][1], w + 8, C(INK))
            for i in range(len(tine) - 1):
                w = w0 * 0.62 * (1 - 0.5 * i / len(tine))
                cv.capsule(tine[i][0], tine[i][1], tine[i + 1][0], tine[i + 1][1], w, C(col))
    antler((356, 478), (330, 262),
           [((344, 392), (272, 330)), ((336, 322), (402, 252)), ((332, 282), (300, 206))],
           (92, 56, 32), 27)
    antler((292, 462), (196, 246),
           [((258, 380), (168, 330)), ((226, 312), (268, 222)), ((206, 272), (140, 214))],
           ANTLER, 31)

    # --- neck + head resting on the sack ----------------------------
    outlined_ellipse(cv, 366, 606, 112, 98, FUR, 0.5)
    outlined_ellipse(cv, 168, 500, 54, 23, FUR_D, -0.52)          # flopped ear
    cv.ellipse(164, 502, 33, 12, C((232, 150, 150)), -0.52)
    outlined_ellipse(cv, 272, 568, 148, 120, FUR, -0.26)          # head
    outlined_ellipse(cv, 168, 644, 94, 68, FUR_L, -0.18)          # muzzle
    cv.ellipse(210, 600, 62, 44, C(FUR_L, 120), -0.3)             # cheek light
    for r, a in [(66, 40), (50, 60)]:
        cv.circle(92, 620, r, C(NOSE, a))                         # nose glow
    cv.circle(92, 620, 38, C(INK))
    cv.circle(92, 620, 33, C(NOSE))
    cv.ellipse(80, 606, 13, 9, C((255, 170, 170)), -0.5)
    # closed sleeping eye + lashes + peaceful brow
    cv.polyline(arc(258, 548, 36, 24, math.pi * 0.12, math.pi * 0.88), 10, C(INK))
    for dx, dy in [(-30, 16), (0, 24), (30, 16)]:
        cv.capsule(258 + dx, 548 + dy, 258 + dx * 1.25, 548 + dy + 15, 7, C(INK))
    cv.polyline(arc(258, 516, 40, 22, math.pi * 1.15, math.pi * 1.85), 8, C(FUR_D))
    cv.ellipse(332, 620, 30, 17, C((240, 140, 140), 150), -0.2)   # blush
    # contented mouth + drool bubble
    cv.polyline(arc(158, 682, 30, 18, math.pi * 0.15, math.pi * 0.75), 8, C(INK))
    cv.circle(196, 706, 15, C((190, 225, 255), 120))
    cv.polyline(arc(196, 706, 15, 15, 0, math.pi * 2), 4, C((230, 245, 255), 220))
    cv.circle(190, 700, 4.5, C(CREAM))

    # --- Santa hat slipped askew, pompom flopped by the ear ---------
    cap = (bez((196, 486), (226, 396), (330, 356), (404, 402), 18)
           + bez((404, 402), (458, 436), (472, 486), (452, 524), 14)
           + bez((452, 524), (400, 500), (330, 492), (268, 498), 14)
           + bez((268, 498), (232, 500), (208, 498), (196, 486), 10))
    cv.polygon([(x, y + 6) for x, y in cap], C(INK))
    cv.polygon(cap, C(RED))
    cv.polyline(bez((250, 452), (320, 410), (392, 420), (438, 468), 16), 10, C(RED_D))
    cv.circle(466, 546, 32, C(INK))
    cv.circle(466, 546, 27, C(CREAM))
    cv.rrect(292, 492, 212, 48, 23, C(INK), -0.30)
    cv.rrect(292, 492, 202, 40, 20, C(CREAM), -0.30)

    # --- harness, half on: askew collar, slipped strap, loose ends --
    collar = bez((398, 502), (448, 576), (452, 648), (428, 712), 22)
    cv.polyline(collar, 48, C(INK))
    cv.polyline(collar, 36, C(RED))
    for t in (0.16, 0.42, 0.68, 0.92):
        i = int(t * (len(collar) - 1))
        bx, by = collar[i]
        cv.circle(bx + 6, by + 16, 17, C(INK))
        cv.circle(bx + 6, by + 16, 13, C(GOLD))
        cv.capsule(bx - 2, by + 24, bx + 14, by + 24, 5, C(INK))
    # dangling collar end with a bell, hanging to the snow
    dangle = bez((428, 712), (452, 772), (446, 824), (424, 862), 18)
    cv.polyline(dangle, 24, C(INK))
    cv.polyline(dangle, 15, C(RED))
    cv.circle(422, 884, 21, C(INK)); cv.circle(422, 884, 16, C(GOLD))
    cv.capsule(412, 894, 432, 894, 6, C(INK))
    # torso strap slipped down to the belly, buckle open, end loose
    strap = bez((512, 524), (556, 618), (600, 716), (624, 792), 24)
    cv.polyline(strap, 42, C(INK))
    cv.polyline(strap, 31, C(RED))
    for t in (0.3, 0.62):
        i = int(t * (len(strap) - 1))
        bx, by = strap[i]
        cv.circle(bx + 4, by + 14, 16, C(INK))
        cv.circle(bx + 4, by + 14, 12, C(GOLD))
    cv.rrect(632, 806, 52, 40, 9, C(INK), 0.5)
    cv.rrect(632, 806, 40, 28, 7, C(GOLD), 0.5)
    cv.rrect(632, 806, 24, 14, 5, C(FUR_L), 0.5)
    loose = bez((646, 822), (676, 862), (672, 902), (644, 928), 16)
    cv.polyline(loose, 22, C(INK))
    cv.polyline(loose, 13, C(RED_D))
    cv.circle(640, 946, 19, C(INK)); cv.circle(640, 946, 14, C(GOLD))

    # lantern hanging at the sleigh's front, still lit and waiting
    for r, a in [(70, 30), (50, 46)]:
        cv.circle(714, 700, r, C((255, 190, 80), a))
    cv.polyline(bez((714, 640), (700, 622), (706, 606), (724, 600), 12), 7, C(INK))
    cv.rrect(714, 702, 46, 62, 12, C(INK))
    cv.rrect(714, 702, 34, 50, 9, C((255, 205, 105)))
    cv.ellipse(714, 706, 10, 16, C((255, 240, 200)))
    cv.polyline(arc(714, 674, 15, 13, math.pi, math.pi * 2), 6, C(INK))

    # --- alarm clock ringing unheard in the snow --------------------
    for cx, cy, r in [(540, 896, 58)]:
        cv.ellipse(cx, cy + 52, 66, 16, C(SNOW_SH, 180))
        for sx in (-1, 1):                                        # ringing arcs
            for rr in (80, 100):
                a0 = math.pi * (1.08 if sx < 0 else 1.62)
                a1 = math.pi * (1.38 if sx < 0 else 1.92)
                cv.polyline(arc(cx, cy, rr, rr, a0, a1, 18), 8, C(GOLD))
        cv.capsule(cx - 34, cy + 48, cx - 48, cy + 74, 13, C(INK))   # feet
        cv.capsule(cx + 34, cy + 48, cx + 48, cy + 74, 13, C(INK))
        cv.circle(cx - 44, cy - 58, 24, C(INK))                   # bells
        cv.circle(cx + 44, cy - 58, 24, C(INK))
        cv.circle(cx - 44, cy - 58, 19, C(GOLD))
        cv.circle(cx + 44, cy - 58, 19, C(GOLD))
        cv.capsule(cx - 30, cy - 44, cx - 12, cy - 56, 9, C(INK))
        cv.capsule(cx + 30, cy - 44, cx + 12, cy - 56, 9, C(INK))
        cv.circle(cx, cy - 66, 11, C(INK))                        # hammer
        cv.circle(cx, cy, r + 6, C(INK))
        cv.circle(cx, cy, r, C(RED))
        cv.circle(cx, cy, r - 13, C(CREAM))
        for k in range(12):                                       # hour dots
            a = k * math.pi / 6
            cv.circle(cx + (r - 26) * math.sin(a), cy - (r - 26) * math.cos(a),
                      4.5 if k % 3 else 6.5, C(INK))
        cv.capsule(cx, cy, cx - 26, cy - 20, 10, C(INK))          # hands
        cv.capsule(cx, cy, cx + 8, cy - 38, 8, C(INK))
        cv.circle(cx, cy, 8, C(RED))

    # --- sleepy breath bubbles drifting from the nose ---------------
    for bx, by, br in [(66, 516, 17), (52, 438, 25), (78, 344, 35)]:
        cv.circle(bx, by, br, C((200, 228, 255), 66))
        cv.polyline(arc(bx, by, br, br, 0, math.pi * 2, 40), 5, C((235, 246, 255), 210))
        cv.circle(bx - br * 0.35, by - br * 0.35, br * 0.22, C(CREAM, 230))

    # --- falling snow ------------------------------------------------
    for i in range(110):
        x = ((i + 31) * 3266489917 >> 8) % 1024
        y = ((i + 47) * 668265263 >> 10) % 1024
        cv.circle(x, y, 2.4 + (i % 4) * 1.0, C(CREAM, 84 + (i % 3) * 36))
    return cv


def encode_png(cv):
    """Box-downsample 2x and encode a 1024x1024 RGB PNG (stdlib only)."""
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0 = cv.px[2 * y]; r1 = cv.px[2 * y + 1]
        for x in range(1024):
            i = 6 * x
            raw.append((r0[i] + r0[i + 3] + r1[i] + r1[i + 3] + 2) >> 2)
            raw.append((r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4] + 2) >> 2)
            raw.append((r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5] + 2) >> 2)
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    png = encode_png(draw())
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
    except OSError:
        out = "entry.png"
    try:
        with open(out, "wb") as fh:
            fh.write(png)
    except OSError:
        with open("entry.png", "wb") as fh:
            fh.write(png)


if __name__ == "__main__":
    main()
