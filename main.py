#!/usr/bin/env python3
"""Wordless Christmas gag: the reindeer fell asleep on the biggest night
of the year, harness half on, sleigh (and a very patient Santa) waiting."""
import math
import os
import random

from PIL import Image, ImageDraw

S = 2                      # supersample factor
W = H = 1024
OUT = "/output/entry.png"

INK = (27, 32, 58)         # deep navy outline
BROWN = (146, 90, 52)
BROWN_D = (112, 64, 36)
CREAM = (246, 226, 190)
RED = (198, 40, 44)
RED_D = (150, 26, 34)
GOLD = (244, 183, 49)
GREEN = (38, 110, 76)
TEAL_D = (18, 64, 72)


def sc(v):
    return v * S


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, H * S), (16, 24, 58))
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def box(self, x0, y0, x1, y1):
        return [sc(x0), sc(y0), sc(x1), sc(y1)]

    def ellipse(self, cx, cy, w, h, fill, outline=None, width=0):
        self.d.ellipse(self.box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2),
                       fill=fill, outline=outline,
                       width=int(sc(width)) if width else 1)

    def circle(self, cx, cy, r, fill, outline=None, width=0):
        self.ellipse(cx, cy, 2 * r, 2 * r, fill, outline, width)

    def poly(self, pts, fill, outline=None, width=0):
        p = [(sc(x), sc(y)) for x, y in pts]
        self.d.polygon(p, fill=fill)
        if outline and width:
            self.d.line(p + [p[0]], fill=outline, width=int(sc(width)),
                        joint="curve")

    def line(self, pts, fill, width, joint=True):
        p = [(sc(x), sc(y)) for x, y in pts]
        self.d.line(p, fill=fill, width=int(sc(width)), joint="curve")
        if joint:  # round caps / joints
            for x, y in pts:
                self.circle(x, y, width / 2, fill)

    def arc(self, cx, cy, w, h, start, end, fill, width):
        self.d.arc(self.box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2),
                   start, end, fill=fill, width=int(sc(width)))

    def ellipse_rot(self, cx, cy, w, h, angle, fill, outline=None, width=0):
        pad = int(sc(width)) + 4
        layer = Image.new("RGBA", (int(sc(w)) + 2 * pad, int(sc(h)) + 2 * pad),
                          (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.ellipse([pad, pad, pad + sc(w), pad + sc(h)], fill=fill,
                   outline=outline, width=int(sc(width)) if width else 1)
        layer = layer.rotate(angle, expand=True, resample=Image.BICUBIC)
        self.img.paste(layer, (int(sc(cx) - layer.width / 2),
                               int(sc(cy) - layer.height / 2)), layer)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def curve(self, p0, p1, p2, fill, width, n=40):
        pts = []
        for i in range(n + 1):
            t = i / n
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            pts.append((x, y))
        self.line(pts, fill, width)

    def finish(self):
        return self.img.resize((W, H), Image.LANCZOS)


def pine(c, x, base, h, col):
    w = h * 0.42
    c.poly([(x - w / 2, base), (x + w / 2, base), (x, base - h)], col)
    c.poly([(x - w * 0.36, base - h * 0.42), (x + w * 0.36, base - h * 0.42),
            (x, base - h * 1.12)], col)
    c.poly([(x - w * 0.16, base - h * 0.82), (x + w * 0.16, base - h * 0.82),
            (x, base - h * 1.12)], (225, 238, 250))


def gift(c, cx, cy, w, h, body, ribbon, angle=0):
    layer = Image.new("RGBA", (int(sc(w)) + 30, int(sc(h)) + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0 = 15, 15
    d.rectangle([x0, y0, x0 + sc(w), y0 + sc(h)], fill=body,
                outline=INK, width=int(sc(5)))
    d.rectangle([x0 + sc(w) / 2 - sc(7), y0, x0 + sc(w) / 2 + sc(7),
                 y0 + sc(h)], fill=ribbon)
    d.rectangle([x0, y0 + sc(h) / 2 - sc(6), x0 + sc(w),
                 y0 + sc(h) / 2 + sc(6)], fill=ribbon)
    if angle:
        layer = layer.rotate(angle, expand=True, resample=Image.BICUBIC)
    c.img.paste(layer, (int(sc(cx) - layer.width / 2),
                        int(sc(cy) - layer.height / 2)), layer)
    c.d = ImageDraw.Draw(c.img, "RGBA")


def draw_sky(c):
    top, mid, low = (13, 20, 52), (28, 44, 96), (74, 104, 158)
    for y in range(H):
        t = y / H
        if t < 0.55:
            k = t / 0.55
            col = tuple(int(top[i] + (mid[i] - top[i]) * k) for i in range(3))
        else:
            k = (t - 0.55) / 0.45
            col = tuple(int(mid[i] + (low[i] - mid[i]) * k) for i in range(3))
        c.d.line([(0, sc(y)), (sc(W), sc(y))], fill=col, width=sc(1) + 1)
    # huge moon, top right (soft solid halo, no alpha on RGB canvas)
    c.circle(798, 168, 146, (34, 48, 98))
    c.circle(798, 168, 132, (56, 74, 126))
    c.circle(798, 168, 122, (253, 240, 196), INK, 6)
    # shooting star to fill the upper sky
    c.line([(268, 196), (392, 128)], (255, 248, 215), 6)
    c.line([(300, 214), (392, 140)], (190, 205, 245), 4)
    c.circle(398, 124, 8, (255, 252, 235))
    for cx, cy, r in [(752, 128, 20), (838, 205, 15), (812, 108, 11),
                      (762, 222, 12)]:
        c.circle(cx, cy, r, (238, 220, 168))
    rnd = random.Random(25)
    for _ in range(90):
        x, y = rnd.uniform(8, 1016), rnd.uniform(8, 600)
        if math.hypot(x - 798, y - 168) < 165:
            continue
        r = rnd.uniform(1.6, 3.6)
        c.circle(x, y, r, (255, 250, 225, rnd.randint(140, 255)))
    for x, y in [(120, 110), (330, 70), (560, 150), (70, 300), (470, 260)]:
        c.line([(x - 13, y), (x + 13, y)], (255, 248, 210), 4)
        c.line([(x, y - 13), (x, y + 13)], (255, 248, 210), 4)
        c.circle(x, y, 4.5, (255, 252, 235))


def draw_ground(c):
    for x, h in [(40, 190), (105, 140), (955, 210), (1010, 150), (640, 110)]:
        pine(c, x, 742, h, TEAL_D)
    c.ellipse(512, 1010, 1560, 560, (232, 241, 252))
    c.ellipse(180, 790, 760, 190, (243, 248, 255))
    c.ellipse(385, 842, 600, 92, (176, 198, 232, 150))
    c.ellipse(845, 828, 360, 64, (176, 198, 232, 150))
    for dy in (0, 26):
        pts = [(x, 905 - dy - 60 * math.sin((x - 20) / 620 * math.pi * 0.62))
               for x in range(20, 700, 20)]
        c.line(pts, (203, 220, 243), 6, joint=False)
    for i, (x, y) in enumerate([(120, 880), (185, 858), (250, 872),
                                (315, 845), (370, 855)]):
        c.ellipse_rot(x, y, 26, 15, 18 if i % 2 else -14, (196, 216, 242))


def draw_sleigh_and_santa(c):
    sx = 742
    # one boot propped on the sleigh rim, tapping (drawn after the sleigh
    # body below so it stays visible); legs hidden inside the sleigh
    c.line([(sx - 18, 660), (sx - 34, 706)], RED_D, 34)
    c.line([(sx + 26, 660), (sx + 38, 730)], RED_D, 34)
    # body
    c.ellipse_rot(sx, 588, 138, 196, 0, RED, INK, 6)
    c.poly([(sx - 62, 636), (sx + 62, 636), (sx + 58, 672), (sx - 58, 672)],
           INK)
    c.d.rectangle(c.box(sx - 17, 640, sx + 17, 668), outline=GOLD,
                  width=int(sc(7)))
    c.line([(sx, 508), (sx, 636)], (255, 250, 240), 20)
    # arm on hip (resigned)
    c.line([(sx + 58, 545), (sx + 104, 592), (sx + 66, 632)], RED, 36)
    c.circle(sx + 62, 636, 17, (250, 205, 170), INK, 5)
    # arm raised, holding the pocket watch up against the sky where it
    # cannot be hidden by the sleigh
    c.line([(sx - 56, 548), (sx - 132, 474)], RED, 36)
    c.circle(sx - 138, 468, 17, (250, 205, 170), INK, 5)
    c.line([(sx - 138, 482), (sx - 138, 502)], GOLD, 5)
    c.circle(sx - 138, 530, 29, GOLD, INK, 6)
    c.circle(sx - 138, 530, 20, (255, 252, 240))
    c.line([(sx - 138, 530), (sx - 138, 515)], INK, 5)
    c.line([(sx - 138, 530), (sx - 126, 536)], INK, 5)
    # head, beard, hat
    c.circle(sx, 452, 52, (250, 205, 170), INK, 6)
    c.ellipse_rot(sx, 512, 118, 118, 0, (255, 252, 246), INK, 5)
    c.ellipse_rot(sx - 34, 486, 52, 26, -18, (255, 252, 246))
    c.ellipse_rot(sx + 34, 486, 52, 26, 18, (255, 252, 246))
    c.circle(sx, 472, 13, (240, 150, 130), INK, 4)
    c.circle(sx - 24, 448, 6, INK)
    c.circle(sx + 24, 448, 6, INK)
    c.line([(sx - 38, 428), (sx - 12, 420)], (255, 252, 246), 11)
    c.line([(sx + 12, 420), (sx + 38, 428)], (255, 252, 246), 11)
    c.circle(sx - 44, 468, 11, (245, 165, 150, 170))
    c.circle(sx + 44, 468, 11, (245, 165, 150, 170))
    c.poly([(sx - 56, 424), (sx + 56, 424), (sx + 96, 356), (sx + 30, 372),
            (sx - 20, 392)], RED, INK, 6)
    c.ellipse_rot(sx, 424, 122, 34, 0, (255, 252, 246), INK, 5)
    c.circle(sx + 100, 352, 21, (255, 252, 246), INK, 5)

    # sleigh body in front of Santa's legs
    c.curve((688, 806), (838, 852), (992, 796), GOLD, 13)
    c.line([(716, 806), (730, 752)], GOLD, 11)
    c.line([(946, 802), (936, 748)], GOLD, 11)
    c.poly([(676, 742), (700, 646), (760, 626), (952, 626), (986, 668),
            (962, 752), (900, 780), (724, 780)], RED, INK, 7)
    c.poly([(676, 742), (700, 646), (760, 626), (952, 626), (986, 668),
            (978, 700), (700, 700)], RED_D)
    c.line([(700, 700), (978, 700)], GOLD, 9)
    c.arc(678, 668, 96, 96, 90, 400, RED, 30)
    c.arc(678, 668, 96, 96, 90, 400, INK, 5)
    c.circle(678, 620, 17, GOLD, INK, 5)
    # gift sack bulging behind Santa, kept clear of his arm-on-hip
    c.ellipse_rot(938, 572, 164, 190, -8, GREEN, INK, 7)
    c.ellipse_rot(898, 496, 88, 60, -24, GREEN, INK, 6)
    gift(c, 912, 472, 82, 68, (52, 120, 200), GOLD, 12)
    gift(c, 970, 516, 62, 56, (240, 170, 40), RED, -10)
    c.circle(938, 572, 10, GOLD, INK, 4)
    # Santa's boot propped on the front rim, tapping with impatience
    c.line([(716, 668), (676, 624)], RED_D, 32)
    c.ellipse_rot(664, 612, 66, 28, -32, INK)


def leg(c, pts, hoof_angle=0):
    c.line(pts, BROWN, 44)
    hx, hy = pts[-1]
    c.ellipse_rot(hx, hy, 58, 34, hoof_angle, (52, 40, 44), INK, 5)


def draw_reindeer(c):
    # gift-sack pillow under the head, plump enough to read as a pillow
    c.ellipse_rot(162, 800, 272, 142, -6, GREEN, INK, 7)
    c.line([(84, 756), (240, 846)], GOLD, 12)
    c.line([(240, 756), (84, 846)], GOLD, 12)
    gift(c, 66, 824, 58, 50, (52, 120, 200), GOLD, -14)

    c.ellipse_rot(640, 764, 92, 52, -28, BROWN_D, INK, 6)   # tail
    c.ellipse_rot(668, 752, 52, 34, -28, CREAM)

    leg(c, [(300, 640), (238, 524), (178, 486)], -30)       # far legs up
    leg(c, [(540, 660), (548, 532), (566, 446)], 26)

    c.ellipse_rot(408, 706, 520, 300, -7, BROWN, INK, 8)    # body on back
    c.ellipse_rot(420, 672, 356, 196, -7, CREAM, INK, 5)    # belly up

    leg(c, [(286, 676), (318, 540), (392, 478)], 18)        # tangled leg
    leg(c, [(528, 700), (546, 562), (488, 464)], -16)

    for base, tip, tines in [((196, 600), (96, 452),
                              [((150, 524), (84, 512)), ((122, 484), (66, 448))]),
                             ((252, 584), (196, 428),
                              [((222, 506), (152, 486)), ((206, 462), (150, 418))])]:
        c.line([base, tip], (206, 172, 122), 17)
        for a, b in tines:
            c.line([a, b], (206, 172, 122), 13)

    c.ellipse_rot(206, 678, 236, 168, 24, BROWN, INK, 8)    # lolling head
    c.ellipse_rot(292, 612, 74, 40, 58, BROWN_D, INK, 5)    # flopped ear
    c.ellipse_rot(292, 612, 42, 20, 58, (232, 170, 160))
    c.ellipse_rot(128, 716, 150, 104, 24, CREAM, INK, 5)    # muzzle
    c.circle(82, 690, 30, RED, INK, 6)                      # famous nose
    c.circle(72, 678, 9, (255, 190, 180))
    c.arc(214, 652, 72, 50, 15, 165, INK, 10)               # closed eye
    c.line([(188, 678), (180, 692)], INK, 6)
    c.line([(216, 682), (214, 698)], INK, 6)
    c.circle(238, 706, 17, (245, 165, 150, 170))
    c.ellipse_rot(150, 772, 44, 66, 18, (240, 130, 150), INK, 5)  # tongue

    # harness half on: one strap round the belly, bells askew
    c.line([(318, 596), (452, 788)], RED_D, 42)
    c.line([(330, 604), (452, 776)], RED, 30)
    for bx, by in [(352, 640), (388, 692), (424, 744)]:
        c.circle(bx, by, 21, GOLD, INK, 5)
        c.line([(bx - 12, by + 8), (bx + 12, by + 8)], INK, 5)
        c.circle(bx, by + 13, 4, INK)
    c.arc(300, 668, 150, 168, -55, 130, RED, 30)            # crooked collar
    c.circle(330, 742, 22, GOLD, INK, 5)
    c.line([(318, 750), (342, 750)], INK, 5)
    c.circle(330, 757, 4, INK)

    # slack lead strap to the waiting sleigh + loop round the raised leg
    c.curve((452, 640), (560, 700), (664, 668), RED, 17)
    c.curve((452, 640), (560, 700), (664, 668), RED_D, 6)
    c.arc(392, 478, 92, 76, -30, 330, RED, 16)
    c.arc(392, 478, 92, 76, -30, 330, RED_D, 5)
    c.circle(440, 506, 19, GOLD, INK, 5)
    c.line([(429, 513), (451, 513)], INK, 5)

    # empty sleep bubbles drifting up from the nose (no letters!)
    for bx, by, r in [(96, 606, 17), (70, 548, 25), (96, 470, 36),
                      (64, 378, 48)]:
        c.circle(bx, by, r, (220, 238, 255, 110), (240, 248, 255), 6)
        c.arc(bx - r * 0.3, by - r * 0.3, r * 0.9, r * 0.9, 150, 250,
              (255, 255, 255), 6)


def main():
    c = Canvas()
    draw_sky(c)
    draw_ground(c)
    draw_sleigh_and_santa(c)
    draw_reindeer(c)
    # tapping-boot motion arcs on top, hugging the boot toe
    c.arc(650, 614, 52, 42, 120, 250, INK, 6)
    c.arc(644, 614, 84, 64, 128, 238, INK, 6)
    rnd = random.Random(7)
    for _ in range(46):
        x, y = rnd.uniform(16, 1008), rnd.uniform(830, 1004)
        c.circle(x, y, rnd.uniform(2, 4.4), (255, 255, 255, 200))
    img = c.finish()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, optimize=True)
    print(OUT, img.size, os.path.getsize(OUT))


if __name__ == "__main__":
    main()
