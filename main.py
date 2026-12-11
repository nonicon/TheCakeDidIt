#!/usr/bin/env python3
"""The Cake Did It - one image of a fridge's secret 3 a.m. night life.

A slice of cake stands in the fridge bulb's spotlight with a bite missing,
frosting on its face and the fork hidden behind its back, while the milk
detective and the ketchup witness point at the evidence.  The scene is drawn
with a tiny pure-standard-library rasteriser (scanline fills, no third-party
packages, no network) and written as a 1024x1024 PNG to /output/entry.png.
Set OUTPUT_DIR to write somewhere else (used for local verification).
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor, box-downsampled for smooth edges
CW, CH = W * SS, H * SS

INK = (24, 32, 48)


def hx(s):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


class Canvas:
    """An RGB framebuffer with scanline shape fills."""

    def __init__(self, w, h, colour):
        self.w, self.h = w, h
        self.px = bytearray(bytes(colour) * (w * h))

    def span(self, y, x0, x1, colour):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, colour):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS - 1, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = ((yy / SS) - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(yy, (cx - dx) * SS, (cx + dx) * SS, colour)

    def circle(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def ring(self, cx, cy, r, width, colour):
        self.circle(cx, cy, r, colour)
        return r - width  # caller punches the hole with the backdrop colour

    def polygon(self, pts, colour):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            xs = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                self.span(yy, a * SS, b * SS, colour)

    def rrect(self, x, y, w, h, r, colour):
        self.rect(x + r, y, w - 2 * r, h, colour)
        self.rect(x, y + r, w, h - 2 * r, colour)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, colour)

    def line(self, x1, y1, x2, y2, width, colour):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / max(1.0, width / 3)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, colour)

    def arc(self, cx, cy, r, a0, a1, width, colour):
        steps = max(4, int(abs(a1 - a0) * r / max(1.0, width / 3)))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, colour)
            prev = p


def outlined_poly(c, pts, fill, width=7):
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    big = []
    for x, y in pts:
        d = math.hypot(x - cx, y - cy) or 1
        big.append((x + (x - cx) / d * width, y + (y - cy) / d * width))
    c.polygon(big, INK)
    c.polygon(pts, fill)


def outlined_ellipse(c, cx, cy, rx, ry, fill, width=7):
    c.ellipse(cx, cy, rx + width, ry + width, INK)
    c.ellipse(cx, cy, rx, ry, fill)


def outlined_rrect(c, x, y, w, h, r, fill, width=7):
    c.rrect(x - width, y - width, w + 2 * width, h + 2 * width, r + width, INK)
    c.rrect(x, y, w, h, r, fill)


def eye(c, cx, cy, r, look_x=0, look_y=0, lid=0.0):
    """A cartoon eye; lid 0..1 closes it from the top."""
    c.ellipse(cx, cy, r + 3, r * 1.18 + 3, INK)
    c.ellipse(cx, cy, r, r * 1.18, hx("ffffff"))
    c.circle(cx + look_x, cy + look_y, r * 0.46, INK)
    c.circle(cx + look_x + r * 0.16, cy + look_y - r * 0.2, r * 0.15, hx("ffffff"))
    if lid:
        c.rect(cx - r - 4, cy - r * 1.25, 2 * r + 8, r * 2.5 * lid, INK)


def closed_eye(c, cx, cy, r):
    c.arc(cx, cy - r * 0.4, r, math.radians(25), math.radians(155), 6, INK)


def brow(c, x1, y1, x2, y2):
    c.line(x1, y1, x2, y2, 9, INK)


def arm(c, x1, y1, x2, y2, colour=INK, width=17):
    c.line(x1, y1, x2, y2, width, colour)
    c.circle(x2, y2, width * 0.72, hx("ffffff"))
    c.circle(x2, y2, width * 0.72, hx("ffffff"))


def glove(c, x, y, r=17):
    c.circle(x, y, r + 4, INK)
    c.circle(x, y, r, hx("ffffff"))


def shadow(c, cx, cy, rx):
    c.ellipse(cx, cy, rx, rx * 0.16, hx("1d3a4d"))


# ---------------------------------------------------------------- scene parts

def fridge(c):
    # Dark kitchen around the open fridge.
    c.rect(0, 0, W, H, hx("0a1424"))
    for i in range(26):  # faint stars / dust in the dark kitchen
        x = (i * 173) % 1024
        y = (i * 97) % 1024
        if x < 70 or x > 954 or y < 46:
            c.circle(x, y, 3, hx("33506e"))
    # Open door, swung toward the viewer on the right.
    outlined_poly(c, [(884, 66), (1002, 118), (1002, 918), (884, 972)],
                  hx("9fc6cf"), 6)
    for i, y in enumerate((210, 470, 720)):
        c.rrect(916, y, 62, 150, 14, hx("c7e2e8"))
        c.rrect(916, y + 118, 62, 16, 7, hx("7fa8b4"))
    c.circle(947, 300, 24, hx("e4572e"))          # a tomato in the door rack
    c.polygon([(935, 282), (959, 282), (947, 268)], hx("3f9e4d"))
    outlined_rrect(c, 928, 520, 40, 104, 10, hx("f2b705"), 5)  # mustard
    c.rect(940, 498, 16, 26, hx("d64545"))
    # Cabinet shell and cavity.
    outlined_rrect(c, 66, 44, 826, 940, 42, hx("d9eef2"), 7)
    outlined_rrect(c, 104, 82, 750, 864, 30, hx("2c5872"), 6)
    # Icy gradient down the back wall.
    for i in range(48):
        t = i / 47
        col = tuple(int(a + (b - a) * t)
                    for a, b in zip(hx("3d7596"), hx("22465e")))
        c.rect(110, 88 + i * 17.6, 738, 18.5, col)
    # Bulb glow, layered solid ellipses.
    for rx, ry, col in ((360, 300, "356b88"), (300, 248, "47839f"),
                        (238, 196, "5d9ab2"), (176, 146, "84b8c6")):
        c.ellipse(479, 330, rx, ry, hx(col))
    # Spotlight cone onto the accused.
    c.polygon([(430, 118), (528, 118), (712, 700), (246, 700)], hx("f7df9e"))
    c.polygon([(452, 118), (506, 118), (648, 700), (312, 700)], hx("fbeec0"))
    # The bulb itself.
    c.rrect(438, 92, 82, 26, 10, hx("8fb6c2"))
    outlined_ellipse(c, 479, 140, 40, 34, hx("fff3b0"), 5)
    c.circle(479, 140, 15, hx("ffffff"))
    # Shelves.
    for y in (352, 700):
        c.rect(110, y, 738, 13, hx("bfe6ee"))
        c.rect(110, y + 13, 738, 7, hx("6f9fb2"))
    c.rect(110, 930, 738, 16, hx("6f9fb2"))  # crisper floor line
    # Wall clock showing three o'clock sharp.
    outlined_ellipse(c, 788, 168, 52, 52, hx("fdf6e3"), 6)
    for a in range(0, 360, 30):
        r0, r1 = 40, 47
        c.line(788 + r0 * math.cos(math.radians(a)),
               168 + r0 * math.sin(math.radians(a)),
               788 + r1 * math.cos(math.radians(a)),
               168 + r1 * math.sin(math.radians(a)), 5, INK)
    c.line(788, 168, 788, 132, 9, INK)   # minute hand up
    c.line(788, 168, 824, 168, 11, hx("d64545"))  # hour hand on the 3
    c.circle(788, 168, 8, INK)


def top_shelf(c):
    """Sleepy bystanders on the top shelf, out of the spotlight."""
    # Pickle jar, one pickle awake and watching.
    shadow(c, 205, 356, 72)
    outlined_rrect(c, 146, 196, 118, 156, 20, hx("7fb069"), 6)
    c.rrect(140, 176, 130, 30, 10, hx("c94f4f"))
    for x, y, r in ((182, 262, 26), (228, 300, 30), (190, 322, 22)):
        c.ellipse(x, y, r * 0.62, r, hx("4e7d3a"))
    eye(c, 205, 252, 13, look_x=5, look_y=3)
    eye(c, 240, 252, 13, look_x=5, look_y=3)
    c.ellipse(222, 292, 12, 15, INK)  # little gasp
    c.rrect(158, 208, 20, 120, 9, hx("a8c686"))  # glass shine
    # Egg carton, all asleep.
    shadow(c, 479, 356, 118)
    outlined_rrect(c, 372, 286, 214, 66, 14, hx("d9c7a7"), 6)
    for i in range(4):
        cx = 404 + i * 50
        outlined_ellipse(c, cx, 272, 24, 32, hx("fff8ec"), 5)
        closed_eye(c, cx - 8, 272, 8)
        closed_eye(c, cx + 9, 272, 8)
    c.line(596, 240, 622, 240, 7, hx("bfe6ee"))  # a floating Z, drawn as lines
    c.line(622, 240, 596, 268, 7, hx("bfe6ee"))
    c.line(596, 268, 622, 268, 7, hx("bfe6ee"))
    # Jam jar with a checked lid, snoring.
    shadow(c, 700, 356, 62)
    outlined_rrect(c, 650, 226, 100, 126, 18, hx("b23a48"), 6)
    c.rrect(644, 202, 112, 32, 10, hx("fdf6e3"))
    for x in range(656, 748, 24):
        c.rect(x, 202, 12, 32, hx("d64545"))
    closed_eye(c, 682, 282, 11)
    closed_eye(c, 716, 282, 11)
    c.ellipse(699, 312, 10, 13, hx("7c2430"))


def milk_detective(c):
    """The milk carton, magnifier in hand, pointing at the evidence."""
    shadow(c, 248, 704, 96)
    # Pointing arm first so the body overlaps its root.
    c.line(316, 556, 392, 506, 18, INK)
    glove(c, 400, 502, 18)
    # Carton body and folded roof.
    outlined_poly(c, [(176, 452), (248, 392), (320, 452)], hx("4a90d9"), 6)
    outlined_rrect(c, 176, 448, 144, 252, 12, hx("fdfdf8"), 7)
    c.rect(183, 560, 130, 74, hx("4a90d9"))       # label band
    c.polygon([(248, 574), (228, 606), (268, 606)], hx("fdfdf8"))  # milk drop
    c.circle(248, 606, 20, hx("fdfdf8"))
    c.polygon([(248, 392), (320, 452), (248, 452)], hx("3570b0"))
    # Stern detective face.
    brow(c, 202, 492, 238, 506)
    brow(c, 294, 492, 258, 506)
    eye(c, 220, 528, 16, look_x=7, look_y=2)
    eye(c, 276, 528, 16, look_x=7, look_y=2)
    c.arc(248, 562, 15, math.radians(205), math.radians(335), 7, INK)  # frown
    # Magnifying glass over the crumb trail.
    c.line(196, 610, 300, 664, 16, INK)
    glove(c, 196, 610, 17)
    c.circle(348, 686, 47, INK)
    c.circle(348, 686, 38, hx("dceef5"))
    c.circle(336, 674, 13, hx("ffffff"))
    # Crumbs enlarged under the lens.
    for x, y, r in ((330, 694, 9), (358, 700, 7), (348, 676, 6)):
        c.circle(x, y, r, hx("b5762e"))


def cake_accused(c):
    """The cake slice: bite missing, frosting on its face, fork behind back."""
    shadow(c, 540, 706, 190)
    # Raised innocent arm on the other side.
    c.line(420, 540, 372, 438, 18, INK)
    glove(c, 366, 428, 20)
    for dx, dy in ((-16, -22), (0, -28), (16, -22)):
        c.line(366, 428, 366 + dx, 428 + dy, 10, hx("ffffff"))
    # Slice body: a tall wedge, point to the right where the bite is.
    body = [(404, 470), (676, 548), (676, 668), (404, 668)]
    outlined_poly(c, body, hx("f6c177"), 7)
    # Sponge layers.
    c.polygon([(404, 540), (676, 592), (676, 618), (404, 580)], hx("fdf0d5"))
    c.polygon([(404, 612), (676, 640), (676, 668), (404, 668)], hx("e5989b"))
    # Pink frosting over the top, dripping down the tall back edge.
    c.polygon([(404, 470), (676, 548), (676, 578), (404, 512)], hx("ff8fab"))
    for x, y, r in ((420, 516, 17), (462, 528, 13), (516, 542, 15),
                    (584, 560, 12), (642, 574, 14)):
        c.circle(x, y, r, hx("ff8fab"))
    c.rrect(398, 462, 26, 120, 12, hx("ff8fab"))
    # The bite: one deep scallop punched out of the tip in the dark wall
    # colour, its edge outlined, so the missing chunk reads instantly
    # against the pale sponge.
    c.circle(702, 602, 64, hx("2f5d78"))
    c.circle(676, 542, 27, hx("2f5d78"))
    c.arc(702, 602, 64, math.radians(108), math.radians(252), 8, hx("a85b2a"))
    c.arc(676, 542, 27, math.radians(100), math.radians(260), 7, hx("a85b2a"))
    # The hidden fork behind the cake's back, tines up in the spotlight
    # with frosting still on them, handle running down to the guilty hand.
    c.line(696, 656, 664, 468, 16, hx("8d9aa8"))
    c.line(696, 656, 664, 468, 8, hx("d3dde6"))
    for dx in (-20, -7, 7, 20):
        c.line(664 + dx * 0.7, 468, 656 + dx, 404, 9, hx("d3dde6"))
    c.circle(658, 408, 17, hx("ff8fab"))
    c.circle(640, 418, 11, hx("ff8fab"))
    # Plate in front of the slice's base, and the hand gripping the fork
    # handle behind the cake's back.
    outlined_ellipse(c, 540, 692, 196, 32, hx("fdf6e3"), 6)
    c.ellipse(540, 686, 150, 20, hx("e9dcc0"))
    glove(c, 700, 662, 19)
    # Cherry on top, tilted like a guilty hat.
    c.line(452, 448, 478, 408, 7, hx("5a3a22"))
    outlined_ellipse(c, 448, 452, 30, 27, hx("d64545"), 5)
    c.circle(438, 442, 9, hx("ff9d9d"))
    # Guilty face, eyes sliding toward the fork.
    eye(c, 478, 556, 21, look_x=11, look_y=-3)
    eye(c, 546, 566, 21, look_x=11, look_y=-3)
    brow(c, 452, 518, 500, 508)
    brow(c, 522, 528, 570, 516)
    # Wobbly guilty mouth with frosting smeared all around it.
    c.circle(488, 622, 27, hx("ff8fab"))
    c.circle(548, 628, 21, hx("ff8fab"))
    c.circle(518, 644, 16, hx("ff8fab"))
    c.circle(462, 606, 14, hx("ff8fab"))
    pts = [(492, 618), (504, 610), (516, 620), (528, 612), (540, 620)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        c.line(x1, y1, x2, y2, 8, INK)
    # Sweat drops flying off.
    for x, y in ((384, 548), (604, 494), (640, 522)):
        c.polygon([(x, y - 22), (x - 11, y + 8), (x + 11, y + 8)], hx("7fd4f2"))
        c.circle(x, y + 8, 11, hx("7fd4f2"))
    # Crumb trail from the plate toward the magnifier.
    for x, y, r in ((392, 700, 8), (420, 712, 6), (368, 714, 5), (448, 704, 5)):
        c.circle(x, y, r, hx("b5762e"))


def ketchup_witness(c):
    """The ketchup bottle, gasping and pointing at the cake."""
    shadow(c, 792, 704, 66)
    # Both hands pressed to its cheeks in shock.
    c.line(748, 606, 730, 548, 16, INK)
    c.line(836, 606, 850, 548, 16, INK)
    outlined_rrect(c, 744, 470, 96, 230, 26, hx("d64545"), 7)
    c.polygon([(758, 470), (826, 470), (806, 424), (778, 424)], hx("d64545"))
    outlined_rrect(c, 772, 392, 40, 40, 8, hx("fdf6e3"), 5)  # cap
    c.rrect(758, 576, 68, 76, 12, hx("fdf6e3"))               # label
    c.circle(792, 614, 20, hx("d64545"))
    c.polygon([(780, 600), (804, 600), (792, 586)], hx("3f9e4d"))
    # Shocked face.
    eye(c, 772, 516, 15, look_x=-6, look_y=0)
    eye(c, 812, 516, 15, look_x=-6, look_y=0)
    brow(c, 754, 486, 786, 480)
    brow(c, 830, 486, 798, 480)
    c.ellipse(792, 552, 13, 17, INK)  # gasp
    glove(c, 728, 542, 17)
    glove(c, 852, 542, 17)


def bottom_shelf(c):
    """Dim leftovers below, pretending they saw nothing."""
    # Takeout box of spaghetti, eyes peeking over the rim.
    shadow(c, 250, 936, 96)
    outlined_poly(c, [(172, 824), (328, 824), (308, 934), (192, 934)],
                  hx("fdf6e3"), 6)
    c.polygon([(172, 824), (328, 824), (338, 788), (162, 788)], hx("e9dcc0"))
    for x in (205, 245, 285):  # noodle strands
        c.arc(x, 800, 22, math.radians(180), math.radians(360), 9, hx("f2c14e"))
    c.circle(250, 782, 17, hx("b5762e"))  # meatball on top
    eye(c, 222, 872, 14, look_x=4, look_y=-5)
    eye(c, 278, 872, 14, look_x=4, look_y=-5)
    c.line(232, 908, 268, 908, 7, INK)
    # Broccoli hiding behind the crisper line.
    shadow(c, 500, 936, 80)
    c.polygon([(478, 934), (522, 934), (512, 862), (488, 862)], hx("7fb069"))
    for x, y, r in ((452, 838, 42), (500, 812, 50), (550, 838, 42),
                    (476, 856, 38), (528, 856, 38)):
        c.circle(x, y, r, hx("3f7d3a"))
    eye(c, 482, 842, 13, look_x=0, look_y=-6)
    eye(c, 520, 842, 13, look_x=0, look_y=-6)
    # Cheese wedge asleep on its side.
    shadow(c, 726, 936, 104)
    outlined_poly(c, [(636, 934), (824, 934), (824, 826)], hx("f2b705"), 6)
    for x, y, r in ((770, 884, 20), (716, 910, 14), (800, 852, 12)):
        c.circle(x, y, r, hx("d99a06"))
    closed_eye(c, 748, 872, 13)
    c.arc(782, 896, 14, math.radians(10), math.radians(150), 7, INK)
    c.line(640, 820, 668, 820, 7, hx("bfe6ee"))  # floating Z
    c.line(668, 820, 640, 850, 7, hx("bfe6ee"))
    c.line(640, 850, 668, 850, 7, hx("bfe6ee"))


def render():
    c = Canvas(CW, CH, hx("0a1424"))
    fridge(c)
    top_shelf(c)
    bottom_shelf(c)
    cake_accused(c)
    milk_detective(c)
    ketchup_witness(c)
    # Box-downsample SS x SS blocks to the final size.
    out = bytearray(W * H * 3)
    src, sw = c.px, CW
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            for ch in range(3):
                total = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * sw + x * SS) * 3 + ch
                    for dx in range(SS):
                        total += src[base + dx * 3]
                out[i + ch] = total // (SS * SS)
    return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, render())
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
