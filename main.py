#!/usr/bin/env python3
"""Santa's Reindeer Caught Napping on the Job.

A wordless picture, drawn from scratch with the standard library only:
one very sleepy reindeer curled up on the snow, head pillowed on a
wrapped gift, harness only half buckled, while the loaded sleigh waits
and Santa checks his pocket watch. No words anywhere in the picture;
the gag is carried by the closed eye, the rising sleep bubbles, the
dangling unbuckled strap and Santa's tapping foot.

Output: entry.png (1024x1024) in $MAKEFUN_OUTPUT_DIR, else /output,
else ./output when /output is not writable (local runs).
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor, box-downsampled for clean edges
CW, CH = W * SS, H * SS

# Palette: deep Christmas night against warm reds and golds.
SKY_TOP = (16, 24, 64)
SKY_LOW = (52, 62, 122)
MOON = (250, 240, 205)
STAR = (255, 248, 220)
PINE = (18, 58, 54)
PINE_LIT = (28, 84, 72)
SNOW = (238, 244, 252)
SNOW_SHADE = (196, 214, 240)
FUR = (150, 94, 58)
FUR_DARK = (116, 68, 40)
FUR_LIGHT = (196, 140, 92)
CREAM = (246, 226, 196)
ANTLER = (110, 76, 48)
NOSE = (224, 44, 44)
NOSE_GLOW = (255, 120, 110)
RED = (196, 36, 44)
RED_DARK = (148, 24, 34)
GOLD = (244, 184, 64)
GOLD_DARK = (198, 138, 36)
GREEN = (34, 120, 76)
TEAL = (36, 140, 150)
PURPLE = (116, 76, 168)
SKIN = (250, 205, 168)
WHITE = (252, 250, 246)
INK = (38, 30, 34)
BUBBLE = (206, 228, 252)


class Canvas:
    """Tiny RGB raster with slice-based scanline fills."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.dy = 0  # vertical offset, used to stand Santa in the sleigh
        self.rows = [bytearray(w * 3) for _ in range(h)]

    def _span(self, y, x0, x1, color):
        y += self.dy
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        row = self.rows[y]
        row[x0 * 3:(x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0), int(y1) + 1):
            self._span(y, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(y, cx - dx, cx + dx, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, nodes[i], nodes[i + 1], color)

    def line(self, x0, y0, x1, y1, width, color):
        """Thick round-capped segment, stamped along its length."""
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1.0, width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, color)

    def curve(self, pts, width, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) * r / 6))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p


def s(v):
    return v * SS


def draw():
    c = Canvas(CW, CH)

    # --- sky: vertical gradient bands, stars, moon -------------------
    for y in range(CH):
        t = y / CH
        col = tuple(int(SKY_TOP[i] + (SKY_LOW[i] - SKY_TOP[i]) * t)
                    for i in range(3))
        c._span(y, 0, CW - 1, col)
    seed = 20261224
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1000 + 12
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 430 + 16
        r = 2.2 if seed % 5 else 3.6
        c.circle(s(x), s(y), s(r), STAR)
    # soft halo rings, then the moon itself
    c.circle(s(892), s(118), s(86), (44, 54, 106))
    c.circle(s(892), s(118), s(74), (64, 74, 128))
    c.circle(s(892), s(118), s(62), MOON)
    c.circle(s(868), s(100), s(13), (238, 224, 184))
    c.circle(s(914), s(140), s(9), (238, 224, 184))

    # --- distant pines ------------------------------------------------
    def pine(x, base, hgt, color):
        wdt = hgt * 0.34
        for i, frac in enumerate((1.0, 0.78, 0.55)):
            top = base - hgt * (0.45 + 0.27 * i)
            bot = base - hgt * 0.27 * i
            c.polygon([(s(x - wdt * frac / 2), s(bot)),
                       (s(x + wdt * frac / 2), s(bot)),
                       (s(x), s(top))], color)
        c.rect(s(x - 7), s(base - 4), s(x + 7), s(base + 22), FUR_DARK)

    pine(58, 742, 330, PINE)
    pine(140, 756, 250, PINE_LIT)
    pine(966, 748, 300, PINE)
    pine(902, 762, 210, PINE_LIT)

    # --- snow ground ---------------------------------------------------
    c.ellipse(s(512), s(1090), s(760), s(380), SNOW)
    c.ellipse(s(180), s(1010), s(420), s(240), SNOW)
    c.ellipse(s(860), s(1030), s(430), s(250), SNOW)
    for x, y, rx in ((240, 918, 150), (700, 946, 190)):
        c.ellipse(s(x), s(y), s(rx), s(10), (214, 228, 246))

    # soft contact shadows under the actors
    c.ellipse(s(408), s(824), s(300), s(34), SNOW_SHADE)
    c.ellipse(s(792), s(820), s(205), s(28), SNOW_SHADE)

    # --- the waiting sleigh (right) -----------------------------------
    # runners with the classic front curl
    c.curve([(s(648), s(792)), (s(900), s(792)), (s(952), s(772)),
             (s(958), s(724)), (s(930), s(706))], s(13), GOLD_DARK)
    c.line(s(700), s(792), s(712), s(724), s(11), GOLD_DARK)
    c.line(s(856), s(792), s(848), s(724), s(11), GOLD_DARK)
    # body: deep red tub with a swept back
    c.polygon([(s(652), s(612)), (s(676), s(726)), (s(716), s(756)),
               (s(884), s(756)), (s(934), s(700)), (s(946), s(588)),
               (s(902), s(640)), (s(700), s(648))], RED)
    c.polygon([(s(652), s(612)), (s(700), s(648)), (s(902), s(640)),
               (s(946), s(588)), (s(930), s(664)), (s(884), s(716)),
               (s(716), s(716)), (s(676), s(686))], RED_DARK)
    c.curve([(s(652), s(612)), (s(700), s(648)), (s(902), s(640)),
             (s(946), s(588))], s(14), GOLD)
    c.circle(s(800), s(700), s(17), GOLD)
    c.circle(s(800), s(700), s(8), GOLD_DARK)
    # gift sack and presents piled in the sleigh
    c.ellipse(s(866), s(566), s(74), s(82), GREEN)
    c.polygon([(s(822), s(512)), (s(910), s(512)), (s(888), s(462)),
               (s(844), s(462))], GREEN)
    c.rect(s(826), s(500), s(906), s(524), GOLD)
    c.rect(s(700), s(548), s(786), s(632), PURPLE)
    c.rect(s(734), s(548), s(752), s(632), GOLD)
    c.rect(s(700), s(580), s(786), s(596), GOLD)
    c.rect(s(758), s(492), s(836), s(562), TEAL)
    c.rect(s(788), s(492), s(806), s(562), RED)
    c.circle(s(797), s(484), s(15), RED)
    c.circle(s(780), s(478), s(12), RED)
    c.circle(s(814), s(478), s(12), RED)

    # --- Santa, standing in the sleigh, watch out, foot tapping -------
    # Drawn with a vertical offset so he towers over the reindeer,
    # fully visible against the sky instead of hidden behind the haunch.
    c.dy = s(-178)
    sx = 652  # Santa stands in the front of the sleigh, facing left
    # boots and legs (one foot raised mid-tap)
    c.line(s(sx + 6), s(724), s(sx + 2), s(800), s(30), RED_DARK)
    c.line(s(sx + 44), s(724), s(sx + 66), s(776), s(30), RED_DARK)
    c.ellipse(s(sx - 8), s(812), s(30), s(14), INK)
    c.ellipse(s(sx + 78), s(784), s(30), s(14), INK)
    for r in (26, 42):
        c.arc(s(sx + 104), s(812), s(r), math.radians(200),
              math.radians(285), s(6), SNOW_SHADE)
    # coat, belt, trim
    c.polygon([(s(sx - 46), s(736)), (s(sx - 40), s(566)),
               (s(sx + 74), s(566)), (s(sx + 84), s(736))], RED)
    c.rect(s(sx - 44), s(652), s(sx + 82), s(686), INK)
    c.rect(s(sx + 4), s(656), s(sx + 38), s(682), GOLD)
    c.rect(s(sx - 46), s(714), s(sx + 84), s(740), WHITE)
    c.line(s(sx + 18), s(566), s(sx + 18), s(652), s(16), WHITE)
    # arm holding the pocket watch out toward the reindeer
    c.line(s(sx - 30), s(596), s(sx - 92), s(648), s(34), RED)
    c.circle(s(sx - 98), s(654), s(17), SKIN)
    c.curve([(s(sx - 98), s(664)), (s(sx - 114), s(682)),
             (s(sx - 104), s(694))], s(5), GOLD_DARK)
    c.circle(s(sx - 102), s(714), s(27), GOLD)
    c.circle(s(sx - 102), s(714), s(20), WHITE)
    c.line(s(sx - 102), s(714), s(sx - 102), s(700), s(5), INK)
    c.line(s(sx - 102), s(714), s(sx - 90), s(722), s(5), INK)
    # other arm akimbo
    c.line(s(sx + 66), s(596), s(sx + 112), s(656), s(34), RED)
    c.line(s(sx + 112), s(656), s(sx + 76), s(690), s(30), RED)
    c.circle(s(sx + 72), s(692), s(16), SKIN)
    # head, beard, hat
    c.circle(s(sx + 18), s(512), s(46), SKIN)
    c.ellipse(s(sx + 14), s(566), s(52), s(58), WHITE)
    c.ellipse(s(sx - 6), s(536), s(30), s(20), WHITE)
    c.circle(s(sx - 14), s(520), s(11), (240, 150, 140))
    c.circle(s(sx - 22), s(502), s(6), INK)          # eye, aimed left
    c.line(s(sx - 36), s(486), s(sx - 8), s(492), s(8), WHITE)  # brow
    c.polygon([(s(sx - 34), s(478)), (s(sx + 72), s(478)),
               (s(sx + 96), s(412)), (s(sx + 40), s(428))], RED)
    c.rect(s(sx - 38), s(464), s(sx + 76), s(492), WHITE)
    c.circle(s(sx + 100), s(410), s(19), WHITE)
    c.dy = 0

    # --- the reindeer, fast asleep (centre-left, the star) -----------
    # gift used as a pillow, under the head
    c.rect(s(96), s(716), s(268), s(812), TEAL)
    c.rect(s(168), s(716), s(196), s(812), GOLD)
    c.rect(s(96), s(752), s(268), s(776), GOLD)
    c.circle(s(182), s(706), s(20), GOLD)
    c.circle(s(156), s(700), s(15), GOLD)
    c.circle(s(208), s(700), s(15), GOLD)

    # tail, body, cream belly
    c.ellipse(s(612), s(646), s(40), s(28), CREAM)
    c.ellipse(s(415), s(675), s(235), s(132), FUR)
    c.ellipse(s(408), s(720), s(188), s(88), CREAM)
    c.ellipse(s(535), s(632), s(108), s(90), FUR)   # haunch
    c.arc(s(535), s(645), s(70), math.radians(315), math.radians(65),
          s(6), FUR_DARK)

    # folded legs with dark hooves, one foreleg flopped over the clock
    c.line(s(300), s(776), s(452), s(792), s(44), FUR_DARK)
    c.ellipse(s(466), s(792), s(30), s(19), INK)
    c.line(s(520), s(788), s(648), s(800), s(46), FUR)
    c.ellipse(s(664), s(800), s(31), s(20), INK)
    c.line(s(332), s(742), s(268), s(806), s(40), FUR)
    # alarm clock snoozed under that hoof, clear of the gift pillow
    c.circle(s(292), s(834), s(38), RED)
    c.circle(s(292), s(834), s(30), WHITE)
    c.circle(s(260), s(802), s(14), GOLD)
    c.circle(s(324), s(802), s(14), GOLD)
    c.line(s(292), s(834), s(292), s(814), s(6), INK)
    c.line(s(292), s(834), s(308), s(842), s(6), INK)
    c.ellipse(s(310), s(824), s(30), s(19), INK)    # hoof on top of it

    # neck flowing down to the pillowed head
    c.polygon([(s(300), s(580)), (s(392), s(640)), (s(330), s(748)),
               (s(238), s(724))], FUR)
    c.ellipse(s(300), s(700), s(66), s(52), CREAM)  # throat fluff

    # antlers, with a strand of lights tangled in them
    for base_x, lean in ((252, -1), (306, 1)):
        tip_x = base_x + lean * 66
        c.curve([(s(base_x), s(606)), (s(base_x + lean * 30), s(520)),
                 (s(tip_x), s(438))], s(17), ANTLER)
        c.line(s(base_x + lean * 18), s(548), s(base_x + lean * 74),
               s(500), s(12), ANTLER)
        c.line(s(base_x + lean * 30), s(500), s(base_x + lean * 84),
               s(472), s(11), ANTLER)
        c.line(s(base_x + lean * 8), s(578), s(base_x - lean * 44),
               s(536), s(11), ANTLER)
    bulb_cols = (RED, GOLD, TEAL, PURPLE)
    bulb_pts = [(196, 520), (238, 478), (286, 462), (338, 478),
                (382, 512), (352, 540), (300, 522), (248, 540)]
    c.curve([(s(x), s(y)) for x, y in bulb_pts], s(4), INK)
    for i, (x, y) in enumerate(bulb_pts):
        c.circle(s(x), s(y + 10), s(11), bulb_cols[i % 4])
        c.circle(s(x - 3), s(y + 6), s(4), WHITE)

    # head resting sideways on the gift, muzzle to the left
    c.ellipse(s(252), s(660), s(96), s(76), FUR)
    c.ellipse(s(168), s(696), s(64), s(46), FUR_LIGHT)
    c.ellipse(s(150), s(712), s(46), s(32), CREAM)
    c.circle(s(112), s(700), s(27), NOSE)            # the famous nose
    c.circle(s(103), s(690), s(9), NOSE_GLOW)
    c.arc(s(168), s(724), s(26), math.radians(15), math.radians(105),
          s(6), FUR_DARK)                            # sleepy smile
    # drooping ear and the shut eye with lashes
    c.ellipse(s(330), s(622), s(44), s(22), FUR_DARK)
    c.ellipse(s(332), s(624), s(28), s(13), (232, 170, 160))
    c.arc(s(238), s(648), s(30), math.radians(20), math.radians(160),
          s(9), INK)
    for dx in (-24, 0, 24):
        c.line(s(238 + dx), s(672), s(232 + dx), s(688), s(6), INK)
    c.circle(s(196), s(682), s(17), (238, 166, 150))  # warm cheek
    # Santa hat slipped down over one side of the head
    c.polygon([(s(250), s(592)), (s(338), s(616)), (s(392), s(532)),
               (s(312), s(548))], RED)
    c.line(s(250), s(592), s(338), s(616), s(24), WHITE)
    c.circle(s(396), s(528), s(21), WHITE)

    # --- harness: half on ----------------------------------------------
    # chest strap buckled, with bells
    c.polygon([(s(352), s(556)), (s(404), s(566)), (s(420), s(756)),
               (s(366), s(764))], RED)
    c.polygon([(s(352), s(556)), (s(404), s(566)), (s(408), s(606)),
               (s(356), s(596))], GOLD)
    for y in (636, 686, 732):
        c.circle(s(390), s(y), s(17), GOLD)
        c.circle(s(384), s(y - 6), s(6), WHITE)
        c.line(s(378), s(y + 8), s(402), s(y + 8), s(5), GOLD_DARK)
    # belly strap hanging open: loose end dragging in the snow,
    # buckle undone and nowhere near its other half
    c.curve([(s(404), s(700)), (s(470), s(778)), (s(548), s(826)),
             (s(632), s(838))], s(22), RED_DARK)
    c.rect(s(624), s(818), s(668), s(852), GOLD)
    c.rect(s(636), s(828), s(656), s(842), SNOW)
    # one rein made it to the sleigh and sags, slack, the whole way;
    # the second rein never got attached and pools by the gift pillow
    c.curve([(s(396), s(590)), (s(500), s(668)), (s(600), s(676)),
             (s(668), s(628))], s(9), FUR_DARK)
    c.curve([(s(360), s(620)), (s(300), s(716)), (s(210), s(800)),
             (s(120), s(838)), (s(66), s(820))], s(9), FUR_DARK)
    c.circle(s(62), s(818), s(13), GOLD)
    c.circle(s(62), s(818), s(6), SNOW)

    # --- sleep bubbles rising from the nose (no letters!) -------------
    for x, y, r in ((120, 640, 13), (96, 584, 19), (118, 512, 27),
                    (84, 428, 37)):
        c.circle(s(x), s(y), s(r), BUBBLE)
        c.circle(s(x - r * 0.35), s(y - r * 0.35), s(r * 0.32), WHITE)

    # a few snowflakes drifting through the scene
    for x, y in ((70, 300), (430, 210), (560, 330), (760, 250),
                 (330, 120), (660, 140), (180, 180), (840, 380)):
        c.circle(s(x), s(y), s(6), WHITE)
        c.line(s(x - 13), s(y), s(x + 13), s(y), s(4), WHITE)
        c.line(s(x), s(y - 13), s(x), s(y + 13), s(4), WHITE)

    return c


def downsample(canvas):
    """Box-average the supersampled canvas to W x H RGB rows."""
    rows = []
    for y in range(H):
        top = canvas.rows[y * SS]
        bot = canvas.rows[y * SS + 1]
        out = bytearray(W * 3)
        for x in range(W):
            i = x * SS * 3
            o = x * 3
            for ch in range(3):
                out[o + ch] = (top[i + ch] + top[i + 3 + ch] +
                               bot[i + ch] + bot[i + 3 + ch] + 2) // 4
        rows.append(bytes(out))
    return rows


def write_png(path, rows):
    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def output_dir():
    env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env:
        os.makedirs(env, exist_ok=True)
        return env
    try:
        os.makedirs("/output", exist_ok=True)
        probe = os.path.join("/output", ".write-probe")
        with open(probe, "wb") as fh:
            fh.write(b"ok")
        os.remove(probe)
        return "/output"
    except OSError:
        local = os.path.join(os.getcwd(), "output")
        os.makedirs(local, exist_ok=True)
        return local


def main():
    rows = downsample(draw())
    path = os.path.join(output_dir(), "entry.png")
    size = write_png(path, rows)
    if size <= 0:  # an empty PNG would be a silent no-entry; fail loudly
        raise ValueError("entry.png came out empty")
    print(f"wrote {path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
