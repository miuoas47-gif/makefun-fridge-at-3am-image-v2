#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Deterministic pure-stdlib program. Draws a single 1024x768 PNG of a dark
kitchen at night: the fridge door standing open, warm light spilling across
the floor, a person in pajamas caught in the glow, a wall clock reading
3:00, moonlight through the window, shelves with jars and a half-empty milk
carton, and a cat watching from the counter.

Writes entry.png into MAKEFUN_OUTPUT_DIR (default ./output).
No third-party imports, no network, no wall-clock time, no randomness.
"""

import os
import struct
import zlib

W = 1024
H = 768

# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def blend(self, x, y, color, alpha):
        """Blend color over the pixel with alpha in [0, 1]."""
        if 0 <= x < self.w and 0 <= y < self.h and alpha > 0:
            i = (y * self.w + x) * 3
            a = max(0.0, min(1.0, alpha))
            for k in range(3):
                self.px[i + k] = int(self.px[i + k] * (1 - a) + color[k] * a)

    def rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w, x1); y1 = min(self.h, y1)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            row = bytes(color) * (x1 - x0)
            self.px[i:i + len(row)] = row

    def vgrad(self, x0, y0, x1, y1, top, bottom):
        """Vertical gradient rectangle."""
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w, x1); y1 = min(self.h, y1)
        span = max(1, y1 - y0)
        for y in range(y0, y1):
            t = (y - y0) / span
            c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            i = (y * self.w + x0) * 3
            row = bytes(c) * (x1 - x0)
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(cy - ry, cy + ry + 1):
            dy = (y - cy) / max(1, ry)
            if abs(dy) > 1:
                continue
            dx = int(rx * (1 - dy * dy) ** 0.5)
            for x in range(cx - dx, cx + dx + 1):
                if alpha >= 1.0:
                    self.set(x, y, color)
                else:
                    self.blend(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def line(self, x0, y0, x1, y1, color, width=1):
        """Bresenham line with round caps via circles."""
        dx = abs(x1 - x0); dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        r = max(1, width // 2)
        while True:
            self.circle(x, y, r, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy; x += sx
            if e2 < dx:
                err += dx; y += sy

    def poly(self, pts, color, alpha=1.0):
        """Scanline fill of a convex polygon."""
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            if len(xs) >= 2:
                xs.sort()
                for x in range(int(xs[0]), int(xs[-1]) + 1):
                    if alpha >= 1.0:
                        self.set(x, y, color)
                    else:
                        self.blend(x, y, color, alpha)


def lerp(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


# ---------------------------------------------------------------- palette

NIGHT_TOP = (10, 14, 34)
NIGHT_BOT = (24, 30, 58)
FLOOR_TOP = (52, 38, 26)
FLOOR_BOT = (30, 21, 14)
WARM = (255, 196, 110)
WARM_HOT = (255, 224, 160)
WARM_DIM = (214, 150, 70)
MOON = (235, 238, 245)
MOON_GLOW = (170, 185, 220)
FRIDGE_BODY = (168, 178, 190)
FRIDGE_DARK = (120, 130, 145)
FRIDGE_IN = (255, 214, 140)
SKIN = (232, 190, 150)
HAIR = (58, 38, 24)
PAJAMA = (126, 168, 214)
PAJAMA_DARK = (88, 124, 172)
CAT = (38, 36, 44)
COUNTER = (74, 60, 48)


# ---------------------------------------------------------------- scene

def draw(c):
    # --- wall and floor -------------------------------------------------
    c.vgrad(0, 0, W, 560, NIGHT_TOP, NIGHT_BOT)
    c.vgrad(0, 560, W, H, FLOOR_TOP, FLOOR_BOT)
    # floor boards
    for y in (600, 648, 700, 744):
        c.line(0, y, W, y, (20, 14, 9), 2)
    # baseboard
    c.rect(0, 548, W, 560, (16, 18, 34))

    # --- window, upper right: moonlight --------------------------------
    c.rect(700, 60, 980, 340, (8, 12, 30))            # frame shadow
    c.rect(712, 72, 968, 328, (26, 38, 74))            # night sky
    # stars
    for (sx, sy, r) in [(740, 100, 2), (790, 88, 1), (830, 120, 2),
                        (900, 95, 1), (940, 130, 2), (760, 160, 1),
                        (920, 200, 2), (745, 240, 1), (880, 260, 1),
                        (800, 250, 2), (955, 90, 1), (855, 300, 1)]:
        c.circle(sx, sy, r, (220, 226, 240))
    # moon + halo
    c.circle(862, 158, 62, MOON_GLOW, 0.25)
    c.circle(862, 158, 46, MOON_GLOW, 0.35)
    c.circle(862, 158, 36, MOON)
    c.circle(850, 148, 7, (205, 210, 224))
    c.circle(874, 168, 5, (210, 215, 228))
    c.circle(868, 142, 4, (212, 216, 228))
    # window crossbars
    c.rect(836, 72, 844, 328, (12, 14, 28))
    c.rect(712, 196, 968, 204, (12, 14, 28))
    c.rect(700, 60, 980, 72, (14, 16, 30))
    c.rect(700, 328, 980, 340, (14, 16, 30))
    c.rect(700, 60, 712, 340, (14, 16, 30))
    c.rect(968, 60, 980, 340, (14, 16, 30))
    # moonlight pool on the floor beneath the window
    for i in range(40):
        t = i / 40.0
        x0 = int(730 + t * 60); x1 = int(1000 - t * 40)
        y = 560 + i * 3
        c.line(x0, y, x1, y, (120, 140, 190), 1)
        for x in range(x0, x1):
            c.blend(x, y, (120, 140, 190), 0.10 * (1 - t))
    # windowsill
    c.rect(692, 340, 988, 352, (20, 22, 38))

    # --- wall clock reading 3:00 ---------------------------------------
    cx, cy, r = 560, 132, 56
    c.circle(cx, cy, r + 4, (8, 10, 22))               # rim shadow
    c.circle(cx, cy, r, (240, 236, 222))               # face
    c.circle(cx, cy, r - 6, (250, 247, 236))
    for k in range(12):                                 # hour ticks
        import math
        ang = math.pi * 2 * k / 12
        x0 = cx + int((r - 8) * math.sin(ang))
        y0 = cy - int((r - 8) * math.cos(ang))
        x1 = cx + int((r - 2) * math.sin(ang))
        y1 = cy - int((r - 2) * math.cos(ang))
        c.line(x0, y0, x1, y1, (40, 40, 50), 2 if k % 3 == 0 else 1)
    # minute hand pointing straight up (12) and hour hand pointing right (3)
    c.line(cx, cy, cx, cy - (r - 14), (30, 30, 40), 3)  # minute -> 12
    c.line(cx, cy, cx + (r - 22), cy, (30, 30, 40), 4)  # hour   -> 3
    c.circle(cx, cy, 5, (30, 30, 40))
    # warm fridge light kissing the left edge of the clock face
    c.ellipse(cx - r + 8, cy, 12, 40, WARM, 0.18)
    c.ellipse(cx - r + 4, cy, 6, 34, WARM_HOT, 0.22)

    # --- counter on the right ------------------------------------------
    c.rect(700, 520, W, 560, COUNTER)
    c.rect(700, 520, W, 528, (96, 78, 62))
    # a mug and a small plant on the counter
    c.rect(730, 492, 758, 520, (150, 60, 50))
    c.rect(758, 500, 766, 512, (150, 60, 50))
    c.ellipse(952, 512, 10, 12, (52, 110, 60))
    c.ellipse(944, 500, 6, 14, (66, 128, 72))
    c.ellipse(960, 498, 6, 15, (58, 118, 66))

    # --- fridge body, left ---------------------------------------------
    c.rect(120, 150, 330, 560, FRIDGE_BODY)
    c.vgrad(120, 150, 330, 560, (182, 192, 204), (138, 148, 162))
    c.rect(120, 150, 330, 162, (150, 160, 174))         # top trim
    c.rect(120, 548, 330, 560, (100, 110, 126))         # kick plate
    # fridge interior glow (visible through the open door)
    c.rect(196, 178, 322, 540, FRIDGE_IN)
    c.vgrad(196, 178, 322, 540, WARM_HOT, (240, 168, 84))
    # interior back wall shading
    c.rect(196, 178, 210, 540, (226, 158, 78))
    # shelves
    for sy in (262, 348, 434):
        c.rect(200, sy, 318, sy + 6, (232, 222, 205))
    # jars on the shelves
    def jar(x, y, w, h, col):
        c.rect(x, y, x + w, y + h, col)
        c.rect(x, y, x + w, y + 5, (222, 222, 214))
        c.rect(x + 3, y + 8, x + w - 3, y + h - 3, lerp(col, (255, 255, 255), 0.25))
    jar(208, 224, 26, 38, (196, 120, 60))               # jam
    jar(242, 230, 22, 32, (150, 170, 80))               # pickles
    jar(272, 218, 30, 44, (210, 90, 70))                # sauce
    jar(210, 310, 24, 38, (180, 150, 90))
    jar(244, 316, 28, 32, (120, 150, 170))
    jar(282, 306, 22, 42, (170, 120, 150))
    jar(212, 396, 26, 38, (190, 140, 70))
    jar(246, 402, 22, 32, (140, 170, 120))
    # half-empty milk carton on the bottom shelf area
    c.poly([(286, 470), (310, 470), (314, 540), (282, 540)], (250, 248, 240))
    c.poly([(286, 470), (298, 458), (310, 470)], (236, 232, 224))
    c.rect(288, 492, 308, 500, (90, 140, 200))          # label band
    c.rect(292, 506, 304, 524, (200, 60, 60))           # cow spot hint
    c.line(286, 470, 310, 470, (200, 196, 188), 2)
    # butter dish and eggs on the lowest shelf
    c.rect(206, 506, 250, 518, (240, 230, 170))
    for ex in (216, 228, 240):
        c.ellipse(ex, 500, 7, 9, (252, 246, 232))

    # --- open fridge door (swung out toward the viewer) ----------------
    c.poly([(330, 168), (452, 196), (452, 548), (330, 548)],
           (150, 160, 174))
    c.poly([(330, 168), (452, 196), (452, 548), (330, 548)],
           (255, 210, 130), 0.12)                        # warm light on door
    c.poly([(330, 168), (452, 196), (452, 548), (330, 548)],
           (0, 0, 0), 0.0)
    c.line(330, 168, 452, 196, (110, 120, 134), 3)
    c.line(452, 196, 452, 548, (110, 120, 134), 3)
    c.line(452, 548, 330, 548, (110, 120, 134), 3)
    # door handle
    c.line(430, 240, 430, 330, (90, 98, 112), 6)
    # door shelves with a bottle and a small jar
    c.poly([(352, 300), (440, 316), (440, 326), (352, 316)], (120, 128, 142))
    c.rect(392, 272, 412, 316, (90, 130, 80))
    c.rect(396, 262, 408, 272, (60, 90, 60))
    c.poly([(352, 420), (440, 430), (440, 440), (352, 430)], (120, 128, 142))
    c.rect(368, 392, 392, 430, (200, 150, 60))

    # --- warm light spilling across the floor --------------------------
    for i in range(90):
        t = i / 90.0
        y0 = 560 + i
        x0 = int(330 + t * 40)
        x1 = int(760 - t * 260)
        a = 0.55 * (1 - t) ** 1.4
        for x in range(x0, x1):
            edge = min((x - x0) / 30.0, (x1 - x) / 30.0, 1.0)
            c.blend(x, y0, WARM, a * max(0.0, edge))
    # bright core of the spill right at the fridge base
    for i in range(34):
        t = i / 34.0
        y0 = 560 + i
        x0 = int(330 + t * 16)
        x1 = int(560 - t * 110)
        a = 0.45 * (1 - t)
        for x in range(x0, x1):
            c.blend(x, y0, WARM_HOT, a)
    # soft outer halo: faint warm wash reaching further across the floor
    for i in range(120):
        t = i / 120.0
        y0 = 560 + i
        x0 = int(330 + t * 55)
        x1 = int(880 - t * 330)
        a = 0.16 * (1 - t) ** 2
        for x in range(x0, x1):
            edge = min((x - x0) / 40.0, (x1 - x) / 40.0, 1.0)
            c.blend(x, y0, WARM, a * max(0.0, edge))
    # warm puddle of light pooling around the person's feet
    c.ellipse(480, 560, 66, 10, WARM, 0.28)
    c.ellipse(480, 560, 44, 7, WARM_HOT, 0.30)

    # --- person in pajamas, caught in the glow -------------------------
    px = 480  # centre of the figure
    # slippers
    c.ellipse(px - 14, 556, 16, 7, (90, 60, 50))
    c.ellipse(px + 14, 556, 16, 7, (90, 60, 50))
    # pajama pants
    c.poly([(px - 22, 452), (px + 22, 452), (px + 18, 552), (px - 18, 552)],
           PAJAMA_DARK)
    c.line(px, 452, px, 550, (70, 100, 140), 2)
    # pajama top
    c.poly([(px - 30, 380), (px + 30, 380), (px + 24, 458), (px - 24, 458)],
           PAJAMA)
    for sy in (398, 414, 430, 446):
        c.line(px - 28, sy, px + 28, sy, (200, 220, 240), 2)
    # arms reaching toward the fridge
    c.line(px - 26, 392, px - 66, 430, PAJAMA, 12)
    c.line(px + 26, 392, px + 40, 440, PAJAMA, 12)
    c.circle(px - 66, 430, 8, SKIN)
    c.circle(px + 40, 440, 8, SKIN)
    # neck and head
    c.rect(px - 7, 352, px + 7, 372, SKIN)
    c.circle(px, 330, 26, SKIN)
    # sleepy hair
    c.ellipse(px, 310, 27, 16, HAIR)
    c.ellipse(px - 20, 322, 10, 12, HAIR)
    c.ellipse(px + 22, 320, 9, 11, HAIR)
    # closed, sleepy eyes and a small yawn
    c.line(px - 14, 328, px - 4, 328, (40, 30, 24), 2)
    c.line(px + 4, 328, px + 14, 328, (40, 30, 24), 2)
    c.ellipse(px, 346, 5, 3, (120, 60, 50))
    # warm rim light on the side facing the fridge
    for i in range(26):
        t = i / 26.0
        c.blend(px - 26 + i, 312, WARM, 0.0)  # no-op guard, kept for clarity
    c.line(px - 25, 312, px - 25, 352, WARM, 2)
    c.line(px - 29, 384, px - 29, 452, WARM, 2)

    # --- cat on the counter, watching ----------------------------------
    # body
    c.ellipse(852, 506, 34, 16, CAT)
    # haunches and tail curled up
    c.ellipse(824, 508, 16, 14, CAT)
    c.line(884, 500, 906, 470, CAT, 7)
    c.circle(906, 468, 5, CAT)
    # head with ears
    c.circle(880, 478, 15, CAT)
    c.poly([(868, 468), (874, 452), (880, 466)], CAT)
    c.poly([(884, 466), (892, 452), (894, 468)], CAT)
    # glowing eyes catching the fridge light
    c.circle(876, 478, 3, (255, 214, 90))
    c.circle(887, 478, 3, (255, 214, 90))
    c.circle(877, 478, 1, (20, 20, 20))
    c.circle(888, 478, 1, (20, 20, 20))
    # whiskers
    c.line(892, 484, 908, 480, (200, 200, 200), 1)
    c.line(892, 487, 908, 488, (200, 200, 200), 1)
    # warm rim light on the cat's back and head, facing the open fridge
    c.line(822, 494, 818, 512, WARM, 2)
    c.ellipse(868, 470, 5, 10, WARM, 0.35)
    c.ellipse(838, 496, 12, 6, WARM, 0.25)

    # --- soft vignette --------------------------------------------------
    for y in range(H):
        for x in (0, 1, W - 2, W - 1):
            c.blend(x, y, (0, 0, 0), 0.35)
    for x in range(W):
        for y in (0, 1, H - 2, H - 1):
            c.blend(x, y, (0, 0, 0), 0.35)


# ---------------------------------------------------------------- PNG

def png_bytes(c):
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += c.px[y * W * 3:(y + 1) * W * 3]
    idat = zlib.compress(bytes(raw), 9)
    sig = b"\x89PNG\r\n\x1a\n"
    return sig + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "./output")
    os.makedirs(out_dir, exist_ok=True)
    c = Canvas(W, H)
    draw(c)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png_bytes(c))
    os.chmod(path, 0o644)
    print("Wrote entry.png (1024x768) to %s" % out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
