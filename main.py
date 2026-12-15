#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest (make.fun).

Entry for u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.
Writes one 1024x1024 PNG editorial cartoon to /output/entry.png: a golden
retriever sitting proudly in the exploded fluff of a sofa cushion, one paw
raised in solemn denial, a cat witness pointing at him from the armrest,
and the speech bubble "I HAVE NEVER SEEN THIS SOFA BEFORE IN MY LIFE."

The kit's harness lists only the node22 / python3.13 runtimes with no
packages, so this uses the standard library alone: a small supersampling
rasterizer (span-filled ellipses and polygons, stamped thick strokes, a
stroke font for the lettering) and a PNG encoder built on zlib/struct.
Rendering at 2x and box-downsampling gives clean anti-aliased edges.
The drawing is deterministic (fixed seed for the scattered fluff).
"""

import math
import os
import random
import struct
import zlib

SIZE = 1024
SS = 2  # supersampling factor
W = SIZE * SS

# Palette: warm room, teal sofa, golden dog, white fluff.
INK = (46, 36, 30)
WALL = (248, 233, 199)
WALL_SHADE = (238, 217, 176)
FLOOR = (201, 144, 92)
FLOOR_LINE = (172, 116, 70)
RUG = (176, 60, 54)
RUG_EDGE = (244, 222, 180)
SOFA = (32, 124, 143)
SOFA_DARK = (22, 94, 110)
SOFA_LIGHT = (70, 161, 176)
CUSHION_IN = (243, 233, 212)
FLUFF = (255, 253, 247)
FLUFF_SHADE = (224, 232, 242)
DOG = (233, 166, 74)
DOG_DARK = (197, 118, 45)
DOG_CREAM = (251, 228, 180)
NOSE = (42, 33, 31)
TONGUE = (238, 128, 138)
COLLAR = (192, 48, 48)
TAG = (246, 196, 69)
CAT = (124, 132, 144)
CAT_DARK = (92, 100, 114)
CAT_CREAM = (226, 230, 236)
WHITE = (255, 255, 255)
BLUSH = (244, 160, 130)


class Canvas:
    """RGB bytearray canvas with span fills, in 1024-space coordinates."""

    def __init__(self):
        self.px = bytearray(W * W * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        off = (y * W + x0) * 3
        self.px[off:off + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * SS), int(y1 * SS) + 1):
            self._span(y, int(x0 * SS), int(x1 * SS), color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self._span(yy, int((cx - dx) * SS), int((cx + dx) * SS), color)

    def outlined_ellipse(self, cx, cy, rx, ry, color, outline=INK, ow=5):
        self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        self.ellipse(cx, cy, rx, ry, color)

    def polygon(self, pts, color):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), color)

    def rot_ellipse(self, cx, cy, rx, ry, deg, color):
        a = math.radians(deg)
        pts = []
        for i in range(48):
            t = 2 * math.pi * i / 48
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                        cy + ex * math.sin(a) + ey * math.cos(a)))
        self.polygon(pts, color)

    def outlined_rot_ellipse(self, cx, cy, rx, ry, deg, color, ow=5):
        self.rot_ellipse(cx, cy, rx + ow, ry + ow, deg, INK)
        self.rot_ellipse(cx, cy, rx, ry, deg, color)

    def stroke(self, pts, width, color):
        """Thick polyline with round joints, stamped along each segment."""
        r = width / 2
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            steps = max(1, int(math.hypot(x1 - x0, y1 - y0) / max(1.0, r * 0.6)))
            for s in range(steps + 1):
                t = s / steps
                self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        pts = []
        steps = max(8, int(abs(a1 - a0) / 6))
        for i in range(steps + 1):
            t = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
        self.stroke(pts, width, color)

    def rounded_rect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, color)

    def outlined_rounded_rect(self, x0, y0, x1, y1, r, color, ow=5):
        self.rounded_rect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, INK)
        self.rounded_rect(x0, y0, x1, y1, r, color)


# Stroke font on a 4x6 grid (y down); only the letters the cartoon uses.
GLYPHS = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(0.7, 4), (3.3, 4)]],
    "B": [[(0, 0), (0, 6)], [(0, 0), (2.6, 0), (3.6, 1), (3.6, 2), (2.6, 3), (0, 3)],
          [(2.6, 3), (3.8, 4), (3.8, 5), (2.6, 6), (0, 6)]],
    "C": [[(3.8, 1.2), (2.6, 0.2), (1.2, 0.4), (0.2, 2), (0.2, 4), (1.2, 5.6),
           (2.6, 5.8), (3.8, 4.8)]],
    "D": [[(0, 0), (0, 6)], [(0, 0), (2.2, 0), (3.8, 1.8), (3.8, 4.2),
           (2.2, 6), (0, 6)]],
    "E": [[(3.6, 0), (0, 0), (0, 6), (3.6, 6)], [(0, 3), (2.8, 3)]],
    "F": [[(3.6, 0), (0, 0), (0, 6)], [(0, 3), (2.8, 3)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(2, 0), (2, 6)], [(0.6, 0), (3.4, 0)], [(0.6, 6), (3.4, 6)]],
    "L": [[(0, 0), (0, 6), (3.6, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3.4), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(1.2, 0.2), (2.8, 0.2), (3.9, 1.8), (3.9, 4.2), (2.8, 5.8),
           (1.2, 5.8), (0.1, 4.2), (0.1, 1.8), (1.2, 0.2)]],
    "P": [[(0, 6), (0, 0), (2.6, 0), (3.7, 1.1), (3.7, 2.3), (2.6, 3.3),
           (0, 3.3)]],
    "R": [[(0, 6), (0, 0), (2.6, 0), (3.7, 1.1), (3.7, 2.2), (2.6, 3.2), (0, 3.2)],
          [(2.2, 3.2), (3.9, 6)]],
    "S": [[(3.7, 1.1), (2.5, 0.1), (1.1, 0.5), (0.3, 1.8), (1.2, 2.9),
           (3, 3.4), (3.7, 4.5), (2.8, 5.8), (1.1, 5.7), (0.2, 4.8)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "V": [[(0, 0), (2, 6), (4, 0)]],
    "Y": [[(0, 0), (2, 2.8), (4, 0)], [(2, 2.8), (2, 6)]],
    ".": [[(2, 5.8), (2, 6)]],
    "!": [[(2, 0), (2, 4.2)], [(2, 5.8), (2, 6)]],
}


def draw_text(cv, text, cx, y, size, color=INK, width=6):
    """Centered stroke-font text; size is the cap height in pixels."""
    unit = size / 6
    advance = 5.4 * unit
    x = cx - advance * len(text) / 2 + 0.7 * unit
    for ch in text:
        if ch != " ":
            for line in GLYPHS[ch]:
                cv.stroke([(x + gx * unit, y + gy * unit) for gx, gy in line],
                          width, color)
        x += advance


def fluff_ball(cv, cx, cy, r, rng):
    """One puff of cushion stuffing: shaded under-lobes, white top lobes."""
    lobes = [(0, 0, 1.0), (-0.55, 0.18, 0.62), (0.55, 0.15, 0.66),
             (-0.25, -0.38, 0.6), (0.3, -0.34, 0.58), (0, 0.34, 0.7)]
    for dx, dy, s in lobes:
        cv.ellipse(cx + dx * r, cy + dy * r + r * 0.16, r * s, r * s * 0.82,
                   FLUFF_SHADE)
    for dx, dy, s in lobes:
        cv.ellipse(cx + dx * r, cy + dy * r, r * s, r * s * 0.82, FLUFF)
    cv.arc(cx - r * 0.25, cy + r * 0.1, r * 0.4, r * 0.28, 35, 140, 3,
           FLUFF_SHADE)
    if rng.random() < 0.5:
        cv.arc(cx + r * 0.32, cy - r * 0.2, r * 0.28, r * 0.2, 215, 320, 3,
               FLUFF_SHADE)


def draw_room(cv, rng):
    cv.rect(0, 0, SIZE, 706, WALL)
    cv.rect(0, 706, SIZE, SIZE, FLOOR)
    for x in range(-200, SIZE + 200, 128):  # floorboards in perspective
        cv.stroke([(x, 706), (x - 90, SIZE)], 4, FLOOR_LINE)
    cv.stroke([(0, 706), (SIZE, 706)], 6, FLOOR_LINE)
    cv.rect(0, 676, SIZE, 706, WALL_SHADE)  # skirting board
    # Rug under the sofa.
    cv.ellipse(512, 905, 470, 108, RUG_EDGE)
    cv.ellipse(512, 905, 432, 92, RUG)
    cv.ellipse(512, 905, 360, 70, (188, 76, 66))
    # Crooked picture frame, knocked askew by the explosion.
    frame = [(742, 84), (952, 118), (928, 292), (718, 258)]
    cv.polygon([(x, y + 8) for x, y in frame], INK)
    cv.polygon(frame, (146, 96, 58))
    inner = [(762, 108), (928, 136), (910, 268), (744, 240)]
    cv.polygon(inner, (168, 214, 232))
    cv.ellipse(884, 162, 26, 26, TAG)  # sun
    cv.polygon([(744, 240), (820, 168), (872, 220), (910, 190), (910, 268)],
               (104, 168, 110))  # hills
    cv.stroke([(790, 120), (806, 138)], 4, INK)  # crack
    cv.stroke([(806, 138), (796, 152)], 4, INK)
    # Wall clock, hands at the moment of the crime.
    cv.outlined_ellipse(678, 120, 44, 44, WHITE, ow=6)
    cv.stroke([(678, 120), (678, 90)], 7, INK)
    cv.stroke([(678, 120), (700, 132)], 7, INK)
    cv.ellipse(678, 120, 6, 6, COLLAR)


def draw_sofa(cv, rng):
    # Legs and shadow.
    cv.ellipse(512, 812, 440, 42, (160, 102, 64))
    for x in (150, 850):
        cv.rect(x, 764, x + 34, 818, (110, 72, 44))
    # Backrest, tall enough that the wreckage shows behind the dog.
    cv.outlined_rounded_rect(118, 296, 906, 648, 56, SOFA, ow=6)
    cv.rounded_rect(142, 320, 882, 420, 40, SOFA_LIGHT)
    # Left back cushion: intact, smug about it.
    cv.outlined_rounded_rect(150, 336, 478, 622, 38, SOFA_LIGHT, ow=5)
    cv.stroke([(314, 356), (314, 604)], 4, SOFA_DARK)
    for y in (420, 540):
        cv.ellipse(232, y, 9, 9, SOFA_DARK)
        cv.ellipse(396, y, 9, 9, SOFA_DARK)
    # ...except this corner, which also exploded. He has never seen it.
    tear2 = [(182, 402), (238, 368), (268, 416), (322, 384), (330, 452),
             (272, 478), (238, 440), (196, 472), (206, 432)]
    cv.polygon(tear2, CUSHION_IN)
    cv.stroke(tear2 + [tear2[0]], 6, INK)
    fluff_ball(cv, 252, 424, 40, rng)
    fluff_ball(cv, 206, 456, 30, rng)
    cv.polygon([(182, 402), (140, 362), (196, 348), (238, 368)], SOFA_DARK)
    cv.stroke([(182, 402), (140, 362), (196, 348), (238, 368)], 5, INK)
    # Right back cushion: burst open, stuffing spilling out.
    cv.outlined_rounded_rect(502, 336, 874, 622, 38, SOFA_LIGHT, ow=5)
    tear = [(548, 436), (616, 382), (666, 448), (738, 388), (786, 462),
            (854, 428), (828, 530), (750, 498), (702, 570), (638, 508),
            (566, 548), (590, 482)]
    cv.polygon(tear, CUSHION_IN)
    cv.stroke(tear + [tear[0]], 6, INK)
    for cx, cy, r in ((636, 466, 46), (732, 452, 54), (800, 500, 40),
                      (688, 524, 42), (580, 512, 34)):
        fluff_ball(cv, cx, cy, r, rng)
    # Torn fabric flaps curling away from the burst seam.
    cv.polygon([(548, 436), (486, 380), (540, 356), (616, 382)], SOFA_DARK)
    cv.stroke([(548, 436), (486, 380), (540, 356), (616, 382)], 5, INK)
    cv.polygon([(854, 428), (908, 364), (862, 350), (786, 462)], SOFA_DARK)
    cv.stroke([(854, 428), (908, 364), (862, 350), (786, 462)], 5, INK)
    # Seat base.
    cv.outlined_rounded_rect(118, 606, 906, 786, 40, SOFA, ow=6)
    cv.rect(140, 730, 884, 762, SOFA_DARK)
    # Armrests.
    cv.outlined_rounded_rect(74, 478, 216, 776, 52, SOFA, ow=6)
    cv.outlined_rounded_rect(808, 478, 950, 776, 52, SOFA, ow=6)
    cv.ellipse(145, 512, 58, 30, SOFA_LIGHT)
    cv.ellipse(879, 512, 58, 30, SOFA_LIGHT)
    cv.stroke([(104, 600), (186, 600)], 4, SOFA_DARK)  # armrest seams
    cv.stroke([(838, 640), (920, 640)], 4, SOFA_DARK)
    fluff_ball(cv, 140, 492, 34, rng)  # fluff landed on the armrest too


def draw_dog(cv, rng):
    # Tail wagging behind him, entirely unbothered.
    cv.stroke([(668, 742), (770, 700), (812, 612)], 52, INK)
    cv.stroke([(668, 742), (770, 700), (812, 612)], 40, DOG)
    cv.stroke([(812, 612), (830, 576)], 34, DOG_CREAM)
    for pts in ([(846, 560), (876, 540)], [(856, 606), (892, 600)],
                [(838, 516), (862, 488)]):
        cv.stroke(pts, 7, INK)  # wag motion lines
    # Sitting body and haunches.
    cv.outlined_rot_ellipse(368, 742, 96, 76, -24, DOG, ow=6)
    cv.outlined_rot_ellipse(656, 742, 96, 76, 24, DOG, ow=6)
    cv.outlined_ellipse(512, 668, 188, 176, DOG, ow=6)
    cv.ellipse(512, 700, 112, 126, DOG_CREAM)  # chest
    # Hind paws poking out of the fluff.
    for cx in (330, 694):
        cv.outlined_ellipse(cx, 822, 62, 34, DOG_CREAM, ow=5)
        for dx in (-24, 0, 24):
            cv.stroke([(cx + dx, 800), (cx + dx, 822)], 5, INK)
    # Right front leg planted firmly in the evidence.
    cv.stroke([(596, 668), (612, 800)], 68, INK)
    cv.stroke([(596, 668), (612, 800)], 52, DOG)
    cv.outlined_ellipse(616, 812, 46, 30, DOG_CREAM, ow=5)
    # Left paw raised in solemn oath, clear of the ear: "I swear."
    cv.stroke([(424, 656), (316, 566), (282, 496)], 66, INK)
    cv.stroke([(424, 656), (316, 566), (282, 496)], 52, DOG)
    cv.outlined_ellipse(278, 462, 48, 56, DOG_CREAM, ow=5)
    for dx, dy in ((-27, -34), (0, -45), (27, -34)):
        cv.outlined_ellipse(278 + dx, 462 + dy, 15, 20, DOG_CREAM, ow=4)
    cv.ellipse(278, 476, 20, 16, TONGUE)  # paw pad
    for dx in (-16, 16):
        cv.ellipse(278 + dx, 450, 8, 10, TONGUE)
    # Ears, one with fluff stuck to it.
    cv.outlined_rot_ellipse(378, 438, 62, 128, 18, DOG_DARK, ow=6)
    cv.outlined_rot_ellipse(650, 438, 62, 128, -18, DOG_DARK, ow=6)
    cv.rot_ellipse(384, 452, 34, 92, 18, (172, 96, 38))
    cv.rot_ellipse(644, 452, 34, 92, -18, (172, 96, 38))
    # Head.
    cv.outlined_ellipse(514, 452, 158, 142, DOG, ow=6)
    cv.ellipse(514, 396, 118, 84, (240, 182, 96))  # forehead light
    # Muzzle, nose, and the smuggest little smile.
    cv.outlined_ellipse(514, 530, 92, 64, DOG_CREAM, ow=5)
    cv.outlined_ellipse(514, 494, 40, 28, NOSE, ow=4)
    cv.ellipse(500, 484, 13, 8, (120, 108, 104))  # nose shine
    cv.stroke([(514, 520), (514, 540)], 6, INK)
    cv.arc(488, 532, 27, 20, 15, 165, 7, INK)
    cv.arc(542, 532, 27, 20, 15, 165, 7, INK)
    cv.rot_ellipse(560, 560, 15, 23, -16, TONGUE)  # tongue tip, mid-lick
    cv.stroke([(560, 544), (556, 574)], 3.5, (206, 96, 108))
    # Eyes looking pointedly up and away: never seen it, never will.
    for cx in (448, 582):
        cv.outlined_ellipse(cx, 436, 30, 34, WHITE, ow=5)
        cv.ellipse(cx - 13, 420, 14, 17, INK)  # pupils averted up-left
        cv.ellipse(cx - 18, 413, 5, 6, WHITE)
        cv.arc(cx, 428, 32, 34, 200, 340, 10, DOG)  # heavy innocent lids
    cv.arc(448, 384, 36, 20, 195, 330, 8, DOG_DARK)  # raised brows
    cv.arc(582, 384, 36, 20, 210, 345, 8, DOG_DARK)
    cv.ellipse(402, 516, 26, 15, BLUSH)
    cv.ellipse(626, 516, 26, 15, BLUSH)
    # Collar and tag.
    cv.arc(514, 548, 118, 92, 25, 155, 26, COLLAR)
    cv.outlined_ellipse(514, 646, 22, 24, TAG, ow=4)
    cv.ellipse(514, 646, 7, 7, (214, 158, 40))
    # A wig of fluff on his head, which he has also never seen.
    fluff_ball(cv, 514, 312, 52, rng)
    fluff_ball(cv, 452, 336, 34, rng)
    fluff_ball(cv, 578, 334, 36, rng)
    fluff_ball(cv, 652, 392, 30, rng)  # stuck to the ear
    fluff_ball(cv, 556, 486, 17, rng)  # stuck to the nose


def draw_cat(cv, rng):
    """The witness, on the right armrest, pointing at the culprit."""
    cv.stroke([(916, 548), (958, 566), (988, 548)], 26, INK)  # tail lying
    cv.stroke([(916, 548), (958, 566), (988, 548)], 17, CAT)  # along the arm
    cv.stroke([(988, 548), (994, 530)], 15, CAT_DARK)
    cv.outlined_ellipse(882, 478, 56, 66, CAT, ow=5)  # body
    cv.ellipse(882, 500, 30, 40, CAT_CREAM)
    # Pointing foreleg, aimed straight at the dog.
    cv.stroke([(842, 462), (776, 438)], 34, INK)
    cv.stroke([(842, 462), (776, 438)], 24, CAT)
    cv.outlined_ellipse(764, 436, 20, 16, CAT_CREAM, ow=4)
    cv.stroke([(748, 436), (726, 432)], 9, INK)  # the accusing toe
    cv.stroke([(748, 436), (726, 432)], 5, CAT_CREAM)
    cv.outlined_ellipse(908, 540, 34, 18, CAT_CREAM, ow=4)  # hind paw
    # Head with flat, unimpressed ears.
    cv.polygon([(846, 392), (838, 344), (876, 372)], INK)
    cv.polygon([(850, 388), (845, 356), (870, 374)], CAT)
    cv.polygon([(918, 392), (930, 344), (892, 372)], INK)
    cv.polygon([(914, 388), (922, 356), (898, 374)], CAT)
    cv.outlined_ellipse(882, 404, 52, 46, CAT, ow=5)
    for cx in (862, 902):  # half-lidded stare
        cv.outlined_ellipse(cx, 402, 13, 11, WHITE, ow=4)
        cv.ellipse(cx - 4, 402, 5, 8, INK)
        cv.stroke([(cx - 14, 394), (cx + 14, 394)], 8, CAT)
        cv.stroke([(cx - 14, 396), (cx + 14, 396)], 4, INK)
    cv.polygon([(876, 420), (888, 420), (882, 428)], TONGUE)  # nose
    cv.stroke([(882, 428), (882, 434)], 4, INK)
    cv.stroke([(868, 440), (896, 440)], 5, INK)  # flat mouth
    for dy in (-6, 4):  # whiskers
        cv.stroke([(838, 422 + dy), (800, 416 + dy * 2)], 3.5, INK)
        cv.stroke([(926, 422 + dy), (962, 416 + dy * 2)], 3.5, INK)
    fluff_ball(cv, 882, 352, 22, rng)  # fluff landed on the witness too


def draw_fluff_field(cv, rng):
    # The great drift he is sitting in, mounded around the seat.
    mound = [(250, 700, 62), (330, 736, 74), (430, 762, 70), (540, 770, 76),
             (650, 758, 70), (748, 728, 66), (806, 684, 54), (196, 756, 52),
             (842, 756, 50), (300, 800, 56), (470, 822, 62), (620, 824, 58),
             (736, 800, 52)]
    for cx, cy, r in mound:
        fluff_ball(cv, cx, cy, r, rng)
    # Scattered across the rug and floor.
    for cx, cy, r in ((128, 872, 40), (238, 928, 48), (404, 946, 42),
                      (612, 952, 50), (788, 930, 44), (916, 876, 40),
                      (88, 964, 34), (952, 962, 36), (512, 902, 38),
                      (168, 812, 34), (876, 820, 36)):
        fluff_ball(cv, cx, cy, r, rng)
    # Still drifting in the air.
    for cx, cy, r in ((196, 300, 30), (286, 208, 24), (700, 300, 28),
                      (806, 356, 22), (140, 420, 26), (640, 196, 20),
                      (392, 150, 18), (908, 300, 24)):
        fluff_ball(cv, cx, cy, r, rng)
    # A torn cushion label on the rug, Exhibit A.
    cv.polygon([(716, 884), (792, 872), (800, 916), (724, 928)], INK)
    cv.polygon([(720, 886), (788, 875), (795, 913), (727, 924)], WHITE)
    draw_text(cv, "RIP", 758, 884, 30, COLLAR, width=5)


def draw_speech(cv):
    # Bubble with a tail aimed at the dog's raised paw / head.
    cv.polygon([(348, 196), (440, 322), (406, 196)], INK)
    cv.polygon([(356, 190), (436, 314), (410, 190)], WHITE)
    cv.outlined_rounded_rect(44, 40, 624, 206, 44, WHITE, ow=6)
    draw_text(cv, "I HAVE NEVER SEEN", 334, 58, 37)
    draw_text(cv, "THIS SOFA BEFORE", 334, 108, 37)
    draw_text(cv, "IN MY LIFE.", 334, 158, 37)


def render():
    rng = random.Random(20261215)
    cv = Canvas()
    draw_room(cv, rng)
    draw_sofa(cv, rng)
    draw_fluff_field(cv, rng)   # drift behind/around, dog sits in it
    draw_dog(cv, rng)
    draw_cat(cv, rng)
    draw_speech(cv)
    # A few hero puffs in front of the paws so he is buried, not placed.
    for cx, cy, r in ((392, 848, 44), (560, 856, 48), (688, 846, 40),
                      (486, 884, 40)):
        fluff_ball(cv, cx, cy, r, rng)
    return cv


def downsample(cv):
    """Box-downsample the supersampled canvas to 1024x1024 RGB bytes."""
    src = cv.px
    out = bytearray(SIZE * SIZE * 3)
    stride = W * 3
    for y in range(SIZE):
        row0 = (2 * y) * stride
        row1 = row0 + stride
        dst = y * SIZE * 3
        for x in range(SIZE):
            s = row0 + x * 6
            t = row1 + x * 6
            d = dst + x * 3
            out[d] = (src[s] + src[s + 3] + src[t] + src[t + 3]) >> 2
            out[d + 1] = (src[s + 1] + src[s + 4] + src[t + 1] + src[t + 4]) >> 2
            out[d + 2] = (src[s + 2] + src[s + 5] + src[t + 2] + src[t + 5]) >> 2
    return bytes(out)


def encode_png(rgb):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    png = encode_png(downsample(render()))
    if len(png) > 1024 * 1024:
        raise SystemExit("entry.png exceeds 1 MiB")
    path = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
