#!/usr/bin/env python3
"""The sky waited for the laundry.

Renders one 1024x1024 PNG: a clothesline of fresh laundry under a clear
blue sky, except for the single dark cloud parked directly overhead,
delivering its first fat raindrops while the owner freezes mid-realisation.

Pure standard library. The scene is painted on a 2048x2048 canvas and
box-downsampled by two for anti-aliasing, then encoded by hand.
"""

import math
import os
import struct
import zlib

SS = 2048          # supersampled canvas edge
OUT = 1024         # delivered edge


class Canvas:
    """A flat RGB pixel buffer with a handful of painter's primitives."""

    def __init__(self, edge):
        self.edge = edge
        self.px = bytearray(edge * edge * 3)

    def _set(self, x, y, rgb):
        if 0 <= x < self.edge and 0 <= y < self.edge:
            i = (y * self.edge + x) * 3
            self.px[i:i + 3] = bytes(rgb)

    def wash(self, top, bottom, y0=0, y1=None):
        """Vertical gradient between two colours."""
        y1 = self.edge if y1 is None else y1
        span = max(1, y1 - y0 - 1)
        for y in range(y0, y1):
            t = (y - y0) / span
            rgb = tuple(round(top[c] + (bottom[c] - top[c]) * t)
                        for c in range(3))
            row = bytes(rgb) * self.edge
            i = y * self.edge * 3
            self.px[i:i + len(row)] = row

    def rect(self, x0, y0, x1, y1, rgb):
        x0, x1 = max(0, int(x0)), min(self.edge, int(x1))
        y0, y1 = max(0, int(y0)), min(self.edge, int(y1))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(rgb) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.edge + x0) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, rgb):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            if not 0 <= y < self.edge:
                continue
            k = 1.0 - ((y - cy) / ry) ** 2
            if k < 0:
                continue
            half = rx * math.sqrt(k)
            self.rect(cx - half, y, cx + half, y + 1, rgb)

    def disc(self, cx, cy, r, rgb):
        self.ellipse(cx, cy, r, r, rgb)

    def poly(self, pts, rgb):
        """Scanline polygon fill."""
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.edge, int(max(ys)) + 1)):
            hits = []
            n = len(pts)
            for i in range(n):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % n]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    hits.append(x_a + (y - y_a) * (x_b - x_a) / (y_b - y_a))
            hits.sort()
            for j in range(0, len(hits) - 1, 2):
                self.rect(hits[j], y, hits[j + 1], y + 1, rgb)

    def stroke(self, x0, y0, x1, y1, width, rgb):
        """Thick line: stamp discs along the segment."""
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1.0, width * 0.35)))
        for s in range(steps + 1):
            t = s / steps
            self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, rgb)

    def ring(self, cx, cy, r, width, rgb):
        steps = max(24, int(r * 1.6))
        for s in range(steps):
            a = 2 * math.pi * s / steps
            self.disc(cx + r * math.cos(a), cy + r * math.sin(a) * 0.42,
                      width / 2, rgb)


# --- palette -------------------------------------------------------------
SKY_TOP = (86, 168, 235)
SKY_LOW = (196, 232, 252)
SUN = (255, 214, 64)
SUN_RIM = (255, 170, 40)
CLOUD_DARK = (74, 78, 102)
CLOUD_MID = (96, 101, 128)
CLOUD_LIP = (128, 133, 158)
GRASS = (96, 184, 92)
GRASS_DARK = (70, 152, 72)
POLE = (120, 84, 52)
ROPE = (70, 62, 58)
SKIN = (246, 196, 152)
HAIR = (84, 52, 36)
DROP = (64, 150, 235)
DROP_HI = (190, 228, 255)
SPLASH = (120, 195, 250)
WHITE = (250, 250, 248)
INK = (38, 36, 44)


def garment(cv, cx, top, w, h, rgb, kind):
    """One piece of laundry hanging from the line at (cx, top)."""
    dark = tuple(max(0, c - 42) for c in rgb)
    if kind == "shirt":
        # torso plus two short sleeves angled down
        cv.poly([(cx - w * 0.34, top), (cx + w * 0.34, top),
                 (cx + w * 0.30, top + h), (cx - w * 0.30, top + h)], rgb)
        cv.poly([(cx - w * 0.34, top + 6), (cx - w * 0.62, top + h * 0.30),
                 (cx - w * 0.40, top + h * 0.46), (cx - w * 0.30, top + h * 0.22)], rgb)
        cv.poly([(cx + w * 0.34, top + 6), (cx + w * 0.62, top + h * 0.30),
                 (cx + w * 0.40, top + h * 0.46), (cx + w * 0.30, top + h * 0.22)], rgb)
        # collar scoop
        cv.ellipse(cx, top + 14, w * 0.13, h * 0.045, dark)
        # hem shading
        cv.rect(cx - w * 0.30, top + h - 16, cx + w * 0.30, top + h, dark)
    elif kind == "pants":
        cv.rect(cx - w * 0.42, top, cx + w * 0.42, top + h * 0.34, rgb)
        cv.poly([(cx - w * 0.42, top + h * 0.30), (cx - w * 0.06, top + h * 0.30),
                 (cx - w * 0.12, top + h), (cx - w * 0.46, top + h)], rgb)
        cv.poly([(cx + w * 0.06, top + h * 0.30), (cx + w * 0.42, top + h * 0.30),
                 (cx + w * 0.46, top + h), (cx + w * 0.12, top + h)], rgb)
        cv.rect(cx - w * 0.42, top, cx + w * 0.42, top + 26, dark)
    elif kind == "sheet":
        cv.poly([(cx - w / 2, top), (cx + w / 2, top),
                 (cx + w / 2 - 14, top + h), (cx - w / 2 + 14, top + h)], rgb)
        for fx in (-0.28, 0.0, 0.28):           # soft fold stripes
            cv.rect(cx + fx * w - 9, top + 10, cx + fx * w + 9, top + h - 8, dark)
    elif kind == "socks":
        pale = tuple(min(255, c + 90) for c in rgb)
        for off in (-w * 0.30, w * 0.24):
            cv.rect(cx + off - w * 0.11, top, cx + off + w * 0.11, top + h * 0.66, rgb)
            cv.poly([(cx + off - w * 0.11, top + h * 0.64),
                     (cx + off + w * 0.11, top + h * 0.64),
                     (cx + off + w * 0.11, top + h * 0.80),
                     (cx + off + w * 0.38, top + h * 0.86),
                     (cx + off + w * 0.38, top + h),
                     (cx + off - w * 0.11, top + h)], rgb)
            cv.rect(cx + off + w * 0.24, top + h * 0.86,
                    cx + off + w * 0.38, top + h, pale)          # toe cap
            cv.rect(cx + off - w * 0.11, top, cx + off + w * 0.11, top + 24, pale)
            cv.rect(cx + off - w * 0.11, top + 34, cx + off + w * 0.11, top + 52, pale)
    # clothespins
    for px in (cx - w * 0.26, cx + w * 0.26):
        cv.rect(px - 11, top - 44, px + 11, top + 26, (232, 180, 96))
        cv.rect(px - 11, top - 44, px + 11, top - 30, (196, 140, 64))


def raindrop(cv, cx, cy, size):
    """A fat teardrop: round belly, pointed crown, bright highlight."""
    cv.disc(cx, cy + size * 0.28, size * 0.52, DROP)
    cv.poly([(cx - size * 0.46, cy + size * 0.34),
             (cx + size * 0.46, cy + size * 0.34),
             (cx, cy - size * 0.95)], DROP)
    cv.ellipse(cx - size * 0.18, cy + size * 0.34,
               size * 0.13, size * 0.24, DROP_HI)


def splash(cv, cx, cy, r):
    """Impact burst where a drop just landed on cloth."""
    cv.ellipse(cx, cy, r * 0.62, r * 0.20, DROP)
    for a_deg, reach, rad in [(195, 1.05, 0.20), (232, 1.30, 0.24),
                              (268, 1.45, 0.27), (305, 1.28, 0.23),
                              (340, 1.02, 0.19), (250, 0.95, 0.15),
                              (288, 0.92, 0.14)]:
        a = math.radians(a_deg)
        ex = cx + r * reach * math.cos(a)
        ey = cy + r * reach * 0.72 * math.sin(a)
        cv.stroke(cx, cy, ex, ey, r * 0.13, SPLASH)
        cv.disc(ex, ey, r * rad, SPLASH)
    cv.ellipse(cx - r * 0.18, cy - r * 0.05, r * 0.20, r * 0.07, DROP_HI)


def owner(cv, cx, ground):
    """The laundry owner, frozen, face turned up at the cloud."""
    hip = ground - 430
    shoulder = ground - 760
    # legs: one planted, one mid-step
    cv.stroke(cx - 26, hip, cx - 86, ground - 6, 74, (58, 84, 140))
    cv.stroke(cx + 30, hip, cx + 128, ground - 66, 74, (58, 84, 140))
    cv.ellipse(cx - 104, ground - 12, 62, 26, INK)          # shoes
    cv.ellipse(cx + 150, ground - 70, 62, 26, INK)
    # torso: teal tee, slight lean back
    cv.poly([(cx - 118, shoulder), (cx + 118, shoulder - 26),
             (cx + 96, hip + 40), (cx - 96, hip + 40)], (22, 160, 150))
    cv.rect(cx - 96, hip + 6, cx + 96, hip + 44, (16, 128, 120))
    # left arm cradling the basket against the hip
    cv.stroke(cx - 104, shoulder + 30, cx - 238, hip - 96, 58, SKIN)
    # right arm raised, clothespin still in hand, stopped mid-reach
    cv.stroke(cx + 104, shoulder + 6, cx + 268, shoulder - 238, 58, SKIN)
    cv.disc(cx + 282, shoulder - 256, 40, SKIN)
    cv.rect(cx + 268, shoulder - 352, cx + 296, shoulder - 262, (232, 180, 96))
    # head tilted back, staring straight up
    hx, hy = cx + 6, shoulder - 168
    cv.disc(hx, hy, 118, SKIN)
    cv.ellipse(hx - 96, hy - 18, 40, 84, HAIR)              # hair swept back
    cv.ellipse(hx + 98, hy - 22, 36, 78, HAIR)
    cv.ellipse(hx, hy - 104, 96, 34, HAIR)                  # top fringe line
    # wide eyes rolled upward
    for ex in (hx - 46, hx + 48):
        cv.ellipse(ex, hy - 34, 27, 34, WHITE)
        cv.disc(ex, hy - 52, 13, INK)
    # eyebrows up near the hairline
    cv.stroke(hx - 74, hy - 92, hx - 20, hy - 104, 15, HAIR)
    cv.stroke(hx + 22, hy - 104, hx + 76, hy - 92, 15, HAIR)
    # nose pointing skyward, mouth a small shocked O
    cv.poly([(hx - 4, hy - 6), (hx + 22, hy + 22), (hx - 16, hy + 26)], SKIN)
    cv.ellipse(hx + 2, hy + 66, 26, 34, (120, 52, 48))
    cv.ellipse(hx - 76, hy + 40, 30, 18, (248, 168, 140))   # cheeks
    cv.ellipse(hx + 80, hy + 40, 30, 18, (248, 168, 140))
    # laundry basket on the left hip, one sock escaping
    bx, by = cx - 330, hip - 150
    cv.poly([(bx, by), (bx + 330, by), (bx + 292, by + 230),
             (bx + 38, by + 230)], (240, 170, 60))
    for i in range(5):
        cv.stroke(bx + 26 + i * 66, by + 12, bx + 48 + i * 58, by + 216,
                  13, (206, 134, 40))
    cv.rect(bx - 8, by - 26, bx + 338, by + 10, (250, 196, 92))
    cv.ellipse(bx + 110, by - 34, 96, 44, (250, 120, 130))  # clothes heap
    cv.ellipse(bx + 226, by - 28, 84, 40, (120, 200, 240))
    cv.rect(bx + 268, by - 96, bx + 306, by - 8, WHITE)     # escaping sock
    cv.poly([(bx + 268, by - 14), (bx + 306, by - 14), (bx + 340, by + 22),
             (bx + 268, by + 30)], WHITE)


def paint():
    cv = Canvas(SS)
    ground = 1760

    # --- sky, sun, and the one guilty cloud -------------------------------
    cv.wash(SKY_TOP, SKY_LOW, 0, ground)
    for a_deg in range(0, 360, 30):                          # sun rays
        a = math.radians(a_deg)
        cv.stroke(300 + 168 * math.cos(a), 300 + 168 * math.sin(a),
                  300 + 246 * math.cos(a), 300 + 246 * math.sin(a), 30, SUN)
    cv.disc(300, 300, 158, SUN)
    cv.disc(300, 300, 132, (255, 228, 120))

    # small innocent cloud, far away, minding its own business
    for (x, y, rx, ry) in [(560, 420, 170, 74), (680, 388, 140, 88),
                           (450, 396, 120, 66)]:
        cv.ellipse(x, y, rx, ry, WHITE)

    # THE cloud: huge, dark, parked exactly over the washing line
    for (x, y, rx, ry, c) in [
            (1280, 300, 520, 210, CLOUD_DARK),
            (1010, 360, 360, 180, CLOUD_DARK),
            (1560, 360, 380, 190, CLOUD_DARK),
            (1280, 210, 380, 190, CLOUD_MID),
            (1060, 268, 260, 150, CLOUD_MID),
            (1510, 262, 280, 156, CLOUD_MID),
            (1280, 452, 560, 92, CLOUD_DARK)]:
        cv.ellipse(x, y, rx, ry, c)
    cv.rect(760, 420, 1800, 512, CLOUD_DARK)                  # flat belly
    for (x, y, rx) in [(900, 512, 150), (1180, 528, 180),
                       (1470, 520, 170), (1710, 500, 130)]:
        cv.ellipse(x, y, rx, 58, CLOUD_DARK)
    cv.ellipse(1130, 196, 230, 92, CLOUD_LIP)                # lit crown
    cv.ellipse(1460, 210, 200, 80, CLOUD_LIP)

    # the cloud is smug about it: half-lidded eyes, aimed at the washing
    for ex in (1130, 1430):
        cv.ellipse(ex, 372, 74, 52, WHITE)
        cv.disc(ex, 398, 21, INK)                            # pupils down
        cv.ellipse(ex, 330, 80, 34, CLOUD_DARK)              # heavy lids
        cv.stroke(ex - 72, 344, ex + 72, 352, 13, INK)       # lid line
    cv.stroke(1046, 292, 1206, 312, 17, CLOUD_DARK)          # smug brows
    cv.stroke(1354, 312, 1514, 292, 17, CLOUD_DARK)
    for i in range(13):                                      # sideways smirk
        t = i / 12
        cv.disc(1210 + 150 * t, 462 + 34 * math.sin(t * math.pi * 0.72)
                - 26 * t, 11, INK)

    # --- ground ------------------------------------------------------------
    cv.rect(0, ground, SS, SS, GRASS)
    cv.ellipse(1024, ground + 30, 1250, 90, GRASS_DARK)
    cv.rect(0, ground + 60, SS, SS, GRASS)
    for gx in range(70, SS, 150):                            # grass tufts
        cv.poly([(gx, ground + 190), (gx + 14, ground + 140),
                 (gx + 28, ground + 190)], GRASS_DARK)
        cv.poly([(gx + 60, ground + 250), (gx + 72, ground + 206),
                 (gx + 84, ground + 250)], GRASS_DARK)

    # --- clothesline --------------------------------------------------------
    pole_l, pole_r, line_y = 210, 1900, 800
    for px in (pole_l, pole_r):
        cv.rect(px - 26, line_y - 90, px + 26, ground + 30, POLE)
        cv.rect(px - 86, line_y - 96, px + 86, line_y - 58, POLE)
    # sagging rope, sampled as a shallow parabola
    rope_pts = []
    for i in range(41):
        t = i / 40
        x = pole_l + (pole_r - pole_l) * t
        y = line_y + 118 * 4 * t * (1 - t)
        rope_pts.append((x, y))
    for (x0, y0), (x1, y1) in zip(rope_pts, rope_pts[1:]):
        cv.stroke(x0, y0, x1, y1, 13, ROPE)

    def line_at(x):
        t = (x - pole_l) / (pole_r - pole_l)
        return line_y + 118 * 4 * t * (1 - t)

    # fresh laundry, left to right
    garment(cv, 470, line_at(470) + 8, 330, 400, (240, 84, 84), "shirt")
    garment(cv, 820, line_at(820) + 8, 300, 470, (66, 110, 200), "pants")
    garment(cv, 1170, line_at(1170) + 8, 400, 430, WHITE, "sheet")
    garment(cv, 1520, line_at(1520) + 8, 330, 400, (255, 196, 44), "shirt")
    garment(cv, 1810, line_at(1810) + 8, 220, 300, (150, 96, 220), "socks")

    # --- the owner, centre stage -------------------------------------------
    owner(cv, 1050, ground + 120)

    # --- first rain: only under the cloud, only on the laundry -------------
    # drops still falling
    for (x, y, s) in [(700, 640, 68), (980, 596, 80), (1240, 660, 70),
                      (1500, 612, 84), (1720, 668, 64), (860, 736, 54),
                      (1380, 724, 56), (1100, 700, 50)]:
        cv.stroke(x, y - s * 2.1, x, y - s * 1.15, 11, SPLASH)
        raindrop(cv, x, y, s)
    # impacts already landing on the washing
    splash(cv, 420, line_at(420) + 96, 66)
    splash(cv, 880, line_at(880) + 120, 58)
    splash(cv, 1300, line_at(1300) + 92, 72)
    splash(cv, 1560, line_at(1560) + 110, 62)
    splash(cv, 1056, ground + 120 - 760 - 168 - 112, 40)     # on the forehead
    # wet spots darkening the cloth
    for (x, y, tint) in [(420, line_at(420) + 150, (196, 62, 70)),
                         (1346, line_at(1346) + 236, (176, 204, 228)),
                         (1560, line_at(1560) + 170, (214, 158, 40))]:
        cv.ellipse(x, y, 74, 52, tint)
        cv.ellipse(x + 52, y + 34, 48, 36, tint)
        cv.ellipse(x - 56, y + 40, 42, 32, tint)
        cv.ellipse(x + 6, y + 72, 30, 44, tint)              # drip trail

    return cv


def downsample(cv):
    """2x2 box average from the supersampled canvas to the output edge."""
    out = bytearray(OUT * OUT * 3)
    src, edge = cv.px, cv.edge
    for y in range(OUT):
        row0 = (2 * y) * edge * 3
        row1 = (2 * y + 1) * edge * 3
        dst = y * OUT * 3
        for x in range(OUT):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            j = dst + 3 * x
            for c in range(3):
                out[j + c] = (src[i0 + c] + src[i0 + 3 + c]
                              + src[i1 + c] + src[i1 + 3 + c] + 2) // 4
    return out


def encode_png(pixels):
    raw = bytearray()
    stride = OUT * 3
    for y in range(OUT):
        raw.append(0)                                        # filter: none
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    png = encode_png(downsample(paint()))
    try:
        os.makedirs("/output", exist_ok=True)
        target = "/output/entry.png"
        with open(target, "wb") as fh:
            fh.write(png)
    except OSError:
        os.makedirs("output", exist_ok=True)
        with open(os.path.join("output", "entry.png"), "wb") as fh:
            fh.write(png)


if __name__ == "__main__":
    main()
