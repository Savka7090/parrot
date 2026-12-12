# -*- coding: utf-8 -*-
"""
ПОПУГАЙ-ЛЁТЧИК  -  аркада на Python (pygame)

Установка:   pip install pygame-ce
Запуск:      python parrot_game.py

Управление:
  Пробел / W / стрелка вверх / левая кнопка мыши - взмах (лететь вверх)
  A, D или стрелки влево/вправо - лететь назад / быстрее
  Esc или P - пауза
Цель: собрать ВСЕ семечки на уровне. Пока не собрал - проход закрыт!
"""
import os
import sys
import math
import random
import json
import pygame

W, H = 1100, 650
FPS = 60
WATER_Y = 592
CW = 40
SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parrot_save.json")

pygame.init()
ANDROID = "ANDROID_ARGUMENT" in os.environ or "ANDROID_ROOT" in os.environ
screen = pygame.display.set_mode(
    (W, H), (pygame.SCALED | pygame.FULLSCREEN) if ANDROID else (pygame.SCALED | pygame.RESIZABLE))
CFG = {"low": False}   # авто-режим слабого телефона
TOUCH_L = (100, H - 100, 64)
TOUCH_R = (245, H - 100, 64)
PAUSE_B = (W - 215, 40, 28)


def in_circle(p, c, grow=0):
    return (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 <= (c[2] + grow) ** 2
pygame.display.set_caption("Попугай-Лётчик")
clock = pygame.time.Clock()


# ----------------------------------------------------------------- утилиты
def lerp(a, b, t):
    return a + (b - a) * t


def lerp_col(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def clamp(v, a, b):
    return max(a, min(b, v))


def hrand(i, k=0):
    return (math.sin(i * 12.9898 + k * 78.233) * 43758.5453) % 1.0


_fonts = {}


def F(size, bold=True):
    key = (size, bold)
    if key not in _fonts:
        _fonts[key] = pygame.font.SysFont(
            "segoeui,arial,dejavusans,liberationsans,freesans,tahoma", size, bold=bold)
    return _fonts[key]


_tc = {}


def text(surf, s, size, color, pos, anchor="center", shadow=True):
    k = (s, size, color)
    v = _tc.get(k)
    if v is None:
        if len(_tc) > 300:
            _tc.clear()
        f = F(size)
        v = (f.render(s, True, color), f.render(s, True, (45, 25, 15)))
        _tc[k] = v
    img, sh = v
    r = img.get_rect(**{anchor: pos})
    if shadow:
        surf.blit(sh, r.move(2, 3))
    surf.blit(img, r)
    return r


def title(surf, s, size, pos, col, out=(70, 35, 15)):
    f = F(size)
    img = f.render(s, True, col)
    o = f.render(s, True, out)
    r = img.get_rect(center=pos)
    for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4), (-3, -3), (3, 3), (-3, 3), (3, -3)):
        surf.blit(o, r.move(dx, dy))
    surf.blit(o, r.move(0, 7))
    surf.blit(img, r)


_pc = {}


def panel(surf, rect, color=(30, 20, 15), alpha=150, radius=16):
    k = (rect[2], rect[3], color, alpha, radius)
    s = _pc.get(k)
    if s is None:
        if len(_pc) > 60:
            _pc.clear()
        s = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
        pygame.draw.rect(s, (*color, alpha), (0, 0, rect[2], rect[3]), border_radius=radius)
        _pc[k] = s
    surf.blit(s, (rect[0], rect[1]))


def star_pts(cx, cy, r):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts


def draw_star(surf, cx, cy, r, on):
    pygame.draw.polygon(surf, (255, 205, 40) if on else (95, 85, 85), star_pts(cx, cy, r))
    pygame.draw.polygon(surf, (130, 75, 10) if on else (50, 45, 45), star_pts(cx, cy, r), 2)


def draw_heart(surf, x, y, s, col):
    pygame.draw.circle(surf, col, (int(x - s * 0.25), int(y)), int(s * 0.3))
    pygame.draw.circle(surf, col, (int(x + s * 0.25), int(y)), int(s * 0.3))
    pygame.draw.polygon(surf, col, [(x - s * 0.52, y + s * 0.1), (x + s * 0.52, y + s * 0.1), (x, y + s * 0.62)])


# ----------------------------------------------------------------- уровни
LEVELS = [
    dict(name="Золотые джунгли", length=4200, seeds=10, hawks=0, gaps=1, spacing=(560, 760), trees="palm",
         sky=((247, 228, 175), (238, 196, 125)), far=(226, 184, 118), mid=(208, 156, 88),
         tree=(176, 108, 62), ground=(150, 85, 50), dark=(108, 60, 38), line=(255, 190, 80),
         grass=(40, 150, 130), water=(50, 170, 230), night=False),
    dict(name="Тихое болото", length=5200, seeds=15, hawks=0, gaps=3, spacing=(480, 680), trees="palm",
         sky=((200, 232, 200), (120, 190, 150)), far=(112, 176, 140), mid=(80, 148, 112),
         tree=(52, 118, 84), ground=(92, 90, 52), dark=(62, 62, 36), line=(170, 220, 90),
         grass=(70, 200, 110), water=(60, 150, 140), night=False),
    dict(name="Огненный закат", length=6400, seeds=20, hawks=3, gaps=4, spacing=(430, 620), trees="palm",
         sky=((255, 176, 120), (240, 100, 110)), far=(214, 96, 110), mid=(170, 70, 96),
         tree=(120, 48, 80), ground=(112, 52, 62), dark=(78, 36, 52), line=(255, 170, 90),
         grass=(255, 150, 70), water=(210, 90, 130), night=False),
    dict(name="Ледяной край", length=7600, seeds=25, hawks=6, gaps=5, spacing=(390, 570), trees="pine",
         sky=((205, 232, 252), (150, 192, 232)), far=(170, 200, 236), mid=(130, 168, 214),
         tree=(90, 130, 180), ground=(120, 150, 190), dark=(84, 112, 158), line=(240, 250, 255),
         grass=(190, 230, 255), water=(120, 200, 245), night=False),
    dict(name="Звёздная ночь", length=9000, seeds=32, hawks=9, gaps=6, spacing=(340, 520), trees="pine",
         sky=((18, 22, 66), (76, 52, 124)), far=(50, 44, 106), mid=(38, 34, 84),
         tree=(26, 24, 62), ground=(52, 42, 92), dark=(34, 28, 64), line=(150, 130, 230),
         grass=(120, 110, 220), water=(40, 70, 160), night=True),
]

_sky_cache = {}


def get_sky(idx):
    if idx not in _sky_cache:
        top, bot = LEVELS[idx]["sky"]
        s = pygame.Surface((W, H))
        for y in range(H):
            s.fill(lerp_col(top, bot, y / H), (0, y, W, 1))
        _sky_cache[idx] = s
    return _sky_cache[idx]


# ----------------------------------------------------------------- спрайты
def make_seed():
    s = pygame.Surface((30, 46), pygame.SRCALPHA)
    pygame.draw.polygon(s, (40, 34, 34), [(15, 1), (4, 20), (26, 20)])
    pygame.draw.ellipse(s, (40, 34, 34), (3, 10, 24, 34))
    pygame.draw.polygon(s, (235, 235, 225), [(15, 1), (4, 20), (26, 20)], 2)
    pygame.draw.ellipse(s, (235, 235, 225), (3, 10, 24, 34), 2)
    for dx in (9, 15, 21):
        pygame.draw.line(s, (225, 225, 212), (dx, 14), (dx, 38), 2)
    return pygame.transform.rotate(s, 28)


def make_glow():
    s = pygame.Surface((90, 90), pygame.SRCALPHA)
    for r in range(44, 0, -4):
        pygame.draw.circle(s, (255, 230, 90, int(10 + (44 - r) * 1.6)), (45, 45), r)
    return s


SEED = make_seed()
GLOW = make_glow()


_seedc = {}


def draw_seed(surf, x, y, t, ph=0.0, scale=1.0):
    v = _seedc.get(scale)
    if v is None:
        if scale == 1.0:
            v = (GLOW, SEED)
        else:
            v = (pygame.transform.smoothscale(GLOW, (int(90 * scale), int(90 * scale))),
                 pygame.transform.smoothscale(SEED, (int(SEED.get_width() * scale), int(SEED.get_height() * scale))))
        _seedc[scale] = v
    yy = y + math.sin(t * 3 + ph) * 5
    if not CFG["low"]:
        surf.blit(v[0], v[0].get_rect(center=(int(x), int(yy))))
    surf.blit(v[1], v[1].get_rect(center=(int(x), int(yy))))


_bird_base = {}
_bird_rot = {}


def bird_base(q, face, scale):
    k = (q, face, scale)
    if k in _bird_base:
        return _bird_base[k]
    s = pygame.Surface((150, 100), pygame.SRCALPHA)
    ph = q
    pygame.draw.line(s, (210, 35, 45), (50, 48), (6, 74), 6)
    pygame.draw.line(s, (40, 110, 225), (50, 52), (8, 64), 5)
    pygame.draw.line(s, (240, 200, 40), (50, 50), (12, 52), 4)
    pygame.draw.ellipse(s, (205, 30, 45), (38, 34, 58, 32))
    pygame.draw.ellipse(s, (235, 80, 60), (46, 40, 36, 14))
    tip = 48 + ph * 28
    pygame.draw.polygon(s, (40, 110, 225), [(50, 46), (92, 44), (58, tip)])
    pygame.draw.polygon(s, (245, 205, 40), [(56, 46), (86, 45), (62, lerp(46, tip, 0.72))])
    pygame.draw.polygon(s, (60, 190, 90), [(62, 46), (80, 45), (66, lerp(46, tip, 0.4))])
    pygame.draw.circle(s, (210, 35, 45), (98, 40), 14)
    pygame.draw.circle(s, (252, 246, 236), (103, 43), 9)
    pygame.draw.circle(s, (20, 20, 25), (105, 41), 4)
    pygame.draw.circle(s, (255, 255, 255), (106, 40), 1)
    pygame.draw.polygon(s, (236, 230, 214), [(110, 35), (127, 45), (111, 55)])
    pygame.draw.polygon(s, (70, 60, 55), [(110, 35), (127, 45), (111, 55)], 2)
    if face < 0:
        s = pygame.transform.flip(s, True, False)
    if scale != 1.0:
        s = pygame.transform.smoothscale(s, (int(150 * scale), int(100 * scale)))
    _bird_base[k] = s
    return s


def draw_bird(surf, x, y, t, vy=0.0, face=1, alpha=255, scale=1.0, flap=None):
    ph = math.sin(t * 16) if flap is None else flap
    q = round(ph * 4) / 4
    ang = int(round(clamp(-vy * 0.05, -22, 22) * face / 4.0)) * 4
    k = (q, face, scale, ang)
    s = _bird_rot.get(k)
    if s is None:
        if len(_bird_rot) > 400:
            _bird_rot.clear()
        s = pygame.transform.rotate(bird_base(q, face, scale), ang)
        _bird_rot[k] = s
    if alpha < 255:
        s = s.copy()
        s.set_alpha(alpha)
    surf.blit(s, s.get_rect(center=(int(x), int(y))))


_hawkc = {}


def draw_hawk(surf, x, y, t, ph=0.0):
    q = round(math.sin(t * 10 + ph) * 4) / 4
    s = _hawkc.get(q)
    if s is None:
        s = pygame.Surface((120, 90), pygame.SRCALPHA)
        tip = 42 + q * 30
        pygame.draw.ellipse(s, (45, 36, 52), (26, 32, 62, 26))
        pygame.draw.polygon(s, (100, 48, 56), [(40, 40), (84, 38), (52, tip)])
        pygame.draw.polygon(s, (30, 26, 36), [(30, 44), (8, 54), (30, 54)])
        pygame.draw.circle(s, (45, 36, 52), (30, 40), 13)
        pygame.draw.polygon(s, (250, 190, 40), [(20, 36), (4, 44), (20, 48)])
        pygame.draw.circle(s, (255, 255, 255), (28, 37), 4)
        pygame.draw.circle(s, (220, 30, 30), (27, 37), 2)
        _hawkc[q] = s
    surf.blit(s, s.get_rect(center=(int(x), int(y))))


def draw_palm(surf, x, y, size, col, t):
    top = (x + size * 0.12, y - size)
    pygame.draw.line(surf, col, (x, y), top, max(6, int(size / 12)))
    sway = math.sin(t * 1.5 + x * 0.01) * 0.1
    for a in (-2.9, -2.4, -1.9, -1.2, -0.7, -0.25):
        a2 = a + sway
        tip = (top[0] + math.cos(a2) * size * 0.7, top[1] + math.sin(a2) * size * 0.45 + size * 0.14)
        mid = ((top[0] + tip[0]) / 2, (top[1] + tip[1]) / 2 - size * 0.12)
        pygame.draw.polygon(surf, col, [top, (mid[0], mid[1] - size * 0.08), tip, (mid[0], mid[1] + size * 0.08)])


def draw_pine(surf, x, y, size, col):
    pygame.draw.rect(surf, col, (int(x - 4), int(y - size * 0.2), 8, int(size * 0.2)))
    for k in range(4):
        w = size * 0.5 * (1 - k * 0.2)
        yy = y - size * 0.2 - k * size * 0.2
        pygame.draw.polygon(surf, col, [(x - w, yy), (x + w, yy), (x, yy - size * 0.38)])


def draw_back(surf, idx, cam, t):
    """Небо, облака, холмы и деревья с параллаксом (бесконечный фон)."""
    th = LEVELS[idx]
    surf.blit(get_sky(idx), (0, 0))
    if th["night"]:
        for i in range(70):
            sx = (hrand(i, 1) * W * 1.5 - cam * 0.03) % W
            sy = hrand(i, 2) * 360
            r = 1 + int(hrand(i, 3) * 2)
            tw = 150 + int(100 * abs(math.sin(t * 2 + i)))
            pygame.draw.circle(surf, (tw, tw, 255), (int(sx), int(sy)), r)
        pygame.draw.circle(surf, (245, 240, 210), (880, 110), 44)
        pygame.draw.circle(surf, (18, 22, 66), (900, 100), 38)
    else:
        pygame.draw.circle(surf, lerp_col(th["sky"][0], (255, 255, 235), 0.7), (190, 120), 52)
    cc = lerp_col(th["sky"][1], (255, 255, 255), 0.45) if not th["night"] else (84, 70, 140)
    for i in range(int(cam * 0.1 // 380) - 1, int((cam * 0.1 + W) // 380) + 2) if not CFG["low"] else ():
        cx = i * 380 + hrand(i, 4) * 200 - cam * 0.1
        cy = 70 + hrand(i, 5) * 120
        for dx, dy, r in ((0, 0, 34), (36, 8, 28), (-34, 10, 26), (14, -16, 26)):
            pygame.draw.circle(surf, cc, (int(cx + dx), int(cy + dy)), r)
    for par, base, col, a1, a2 in ((0.18, 390, th["far"], 45, 26), (0.34, 470, th["mid"], 34, 22)):
        pts = [(0, H)]
        for sx in range(0, W + 41, 40):
            wx = sx + cam * par
            pts.append((sx, base + a1 * math.sin(wx * 0.004) + a2 * math.sin(wx * 0.011 + 1)))
        pts.append((W, H))
        pygame.draw.polygon(surf, col, pts)
    par = 0.55
    for i in range(int(cam * par // 300) - 1, int((cam * par + W) // 300) + 2):
        wx = i * 300 + hrand(i, 1) * 200
        sx = wx - cam * par
        base = 480 + hrand(i, 2) * 40
        size = 110 + hrand(i, 3) * 80
        if th["trees"] == "palm":
            draw_palm(surf, sx, base, size, th["tree"], t)
        else:
            draw_pine(surf, sx, base, size, th["tree"])


def draw_water(surf, idx, cam, t):
    th = LEVELS[idx]
    pygame.draw.rect(surf, th["water"], (0, WATER_Y, W, H - WATER_Y))
    x0 = -int((cam + t * 40) % 60)
    for x in range(x0, W, 60):
        pygame.draw.rect(surf, lerp_col(th["water"], (255, 255, 255), 0.7), (x, WATER_Y, 44, 6), border_radius=3)
    pygame.draw.rect(surf, lerp_col(th["water"], (255, 255, 255), 0.3), (0, WATER_Y + 9, W, 3))


# ----------------------------------------------------------------- уровень
class Level:
    def __init__(self, idx):
        self.idx = idx
        d = self.d = self.th = LEVELS[idx]
        rng = random.Random(1000 + idx * 31)
        self.L = d["length"]
        self.world_w = self.L + 700
        n = self.world_w // CW + 3
        ph = rng.random() * 6
        self.hm = []
        for i in range(n):
            x = i * CW
            y = 515 + 38 * math.sin(i * 0.11 + ph) + 24 * math.sin(i * 0.29 + ph * 2)
            y = clamp(y, 440, 568)
            y = lerp(520, y, clamp(x / 560, 0, 1))
            y = lerp(y, 500, clamp((x - (self.L - 400)) / 300, 0, 1))
            self.hm.append(y)
        # водные провалы
        for _ in range(d["gaps"]):
            st = rng.randint(24, self.L // CW - 24)
            for c in range(st, st + rng.randint(4, 7)):
                self.hm[c] = None
        # препятствия
        self.obs = []
        x = 700
        flip = 0
        while x < self.L - 450:
            ok = True
            gys = []
            for k in range(0, 121, 10):
                g = self.gy(x + k)
                if g is None:
                    ok = False
                    break
                gys.append(g)
            if not ok:
                x += 100
                continue
            gy = min(gys)
            if flip % 2 == 0:
                h = min(rng.randint(70, 170), int(gy - 250))
                if h >= 60:
                    w = rng.randint(50, 80)
                    self.obs.append(dict(kind="stump", x=x, w=w, rect=pygame.Rect(int(x), int(gy - h), w, h + 40)))
            else:
                h = rng.randint(120, min(240, int(gy - 240)))
                w = rng.randint(70, 110)
                self.obs.append(dict(kind="stal", x=x, w=w, h=h,
                                     rect=pygame.Rect(int(x + w * 0.22), 0, int(w * 0.56), int(h * 0.82))))
            flip += 1
            x += rng.randint(*d["spacing"])
        # ястребы
        self.hawks = []
        for k in range(d["hawks"]):
            hx = 900 + (self.L - 1500) * (k + rng.random() * 0.7) / max(1, d["hawks"])
            self.hawks.append(dict(x0=hx, cy=rng.randint(200, 380), amp=rng.randint(60, 130),
                                   sp=rng.uniform(1.2, 2.2), ph=rng.random() * 6, rx=rng.randint(60, 160),
                                   x=hx, y=300))
        # семечки
        self.seeds = []
        n = d["seeds"]
        for k in range(n):
            base = 520 + (self.L - 1000) * (k + 0.5) / n
            x, y = base, 300
            for _ in range(60):
                x = base + rng.uniform(-70, 70)
                g = self.gy(x)
                g = WATER_Y if g is None else g
                y = rng.uniform(110, g - 75)
                if self.free(x, y, 34):
                    break
            self.seeds.append(dict(x=x, y=y, got=False, ph=rng.random() * 6))
        self.unlocked = False
        self.gate = 1.0
        self.cage_open = 0.0

    def gy(self, x):
        i = int(x // CW)
        if i < 0 or i + 1 >= len(self.hm):
            return None
        a, b = self.hm[i], self.hm[i + 1]
        if a is None or b is None:
            return None
        f = (x - i * CW) / CW
        return a * (1 - f) + b * f

    def free(self, x, y, m):
        for o in self.obs:
            if o["rect"].inflate(2 * m, 2 * m).collidepoint(x, y):
                return False
        return True

    def remaining(self):
        return sum(1 for s in self.seeds if not s["got"])

    def update_hawks(self, t):
        for h in self.hawks:
            h["x"] = h["x0"] + h["rx"] * math.sin(t * h["sp"] * 0.7 + h["ph"])
            h["y"] = h["cy"] + h["amp"] * math.sin(t * h["sp"] + h["ph"])

    # ---- рисование
    def draw_ground(self, surf, cam):
        th, hm = self.th, self.hm
        c0 = max(0, int(cam // CW) - 1)
        c1 = min(len(hm) - 1, int((cam + W) // CW) + 1)
        run = []

        def flush():
            if len(run) >= 2:
                pts = [(c * CW - cam, hm[c]) for c in run]
                pygame.draw.polygon(surf, th["ground"], pts + [(pts[-1][0], H + 5), (pts[0][0], H + 5)])
                for off, w in ((38, 3), (82, 3), (130, 2)):
                    pygame.draw.lines(surf, th["dark"], False, [(x, y + off) for x, y in pts], w)
                pygame.draw.lines(surf, th["line"], False, pts, 4)
            run.clear()

        for c in range(c0, c1 + 1):
            if hm[c] is None:
                flush()
            else:
                run.append(c)
        flush()
        for c in range(c0, c1 + 1):
            if hm[c] is not None and hrand(c, 5) > 0.55:
                x = c * CW - cam + hrand(c, 6) * 30
                y = hm[c]
                for dx, hh in ((-6, 14), (0, 22), (6, 12)):
                    pygame.draw.line(surf, th["grass"], (x, y + 3), (x + dx, y - hh), 3)

    def draw_obstacles(self, surf, cam):
        th = self.th
        for o in self.obs:
            if o["x"] - cam > W + 20 or o["x"] + 130 - cam < -20:
                continue
            if o["kind"] == "stump":
                r = o["rect"].move(-int(cam), 0)
                pygame.draw.rect(surf, th["ground"], r, border_radius=12)
                for k in range(1, 4):
                    yy = r.y + k * r.h // 4
                    pygame.draw.line(surf, th["dark"], (r.x + 8, yy), (r.right - 8, yy - 8), 3)
                pygame.draw.rect(surf, lerp_col(th["ground"], (255, 255, 255), 0.22),
                                 (r.x + 5, r.y + 5, r.w - 10, 9), border_radius=5)
                pygame.draw.rect(surf, th["line"], r, 4, border_radius=12)
            else:
                x0 = o["x"] - cam
                w, h = o["w"], o["h"]
                pts = [(x0, -6), (x0 + w, -6), (x0 + w * 0.78, h * 0.55), (x0 + w * 0.5, h), (x0 + w * 0.22, h * 0.55)]
                pygame.draw.polygon(surf, th["ground"], pts)
                pygame.draw.lines(surf, th["dark"], False, [(x0 + w * 0.4, 0), (x0 + w * 0.46, h * 0.6)], 3)
                pygame.draw.polygon(surf, th["line"], pts, 4)

    def draw_end(self, surf, cam, t):
        th = self.th
        cx = self.L + 420 - cam
        if cx < -150 or cx > W + 150:
            return
        pygame.draw.polygon(surf, th["ground"], [(cx - 100, 505), (cx - 64, 440), (cx + 64, 440), (cx + 100, 505)])
        pygame.draw.lines(surf, th["line"], False, [(cx - 100, 505), (cx - 64, 440), (cx + 64, 440), (cx + 100, 505)], 4)
        lift = self.cage_open * 90
        hop = -abs(math.sin(t * 6)) * 20 * self.cage_open
        by = 440
        pygame.draw.circle(surf, (255, 215, 60), (int(cx), int(by - 24 + hop)), 20)
        pygame.draw.circle(surf, (255, 235, 130), (int(cx), int(by - 14 + hop)), 12)
        pygame.draw.circle(surf, (20, 20, 25), (int(cx + 7), int(by - 28 + hop)), 4)
        pygame.draw.polygon(surf, (240, 140, 40), [(cx + 14, by - 26 + hop), (cx + 26, by - 22 + hop), (cx + 14, by - 18 + hop)])
        if self.cage_open < 1:
            cl = (70, 60, 60)
            top = by - 96 - lift
            pygame.draw.rect(surf, cl, (cx - 40, top, 80, 8), border_radius=4)
            pygame.draw.rect(surf, cl, (cx - 4, top - 12, 8, 14))
            for k in range(-3, 4):
                pygame.draw.line(surf, cl, (cx + k * 11, top + 6), (cx + k * 11, by - lift), 3)
            pygame.draw.rect(surf, cl, (cx - 40, by - 8 - lift, 80, 8), border_radius=4)

    def draw_gate(self, surf, cam, t):
        if self.gate <= 0.02:
            return
        gx = self.L - cam
        if gx < -60 or gx > W + 60:
            return
        qk = int(t * 12) % 25
        if not hasattr(self, "_gc"):
            self._gc = {}
        s = self._gc.get(qk)
        if s is None:
            s = pygame.Surface((90, H), pygame.SRCALPHA)
            tt = qk / 12.0
            for y in range(0, H, 16):
                x = 45 + math.sin(tt * 3 + y * 0.05) * 9
                pygame.draw.circle(s, (190, 50, 90), (int(x), y), 13)
                pygame.draw.circle(s, (255, 110, 140), (int(x - 3), y - 3), 5)
                pygame.draw.line(s, (255, 190, 200), (x, y), (x + (14 if (y // 16) % 2 else -14), y - 8), 3)
            self._gc[qk] = s
        s.set_alpha(int(255 * self.gate))
        surf.blit(s, (gx - 45, 0))


# ----------------------------------------------------------------- кнопки
class Button:
    def __init__(self, label, cb, rect, color=(255, 170, 40), enabled=True):
        self.label, self.cb, self.rect = label, cb, pygame.Rect(rect)
        self.color, self.enabled = color, enabled

    def draw(self, surf, hover, t):
        r = self.rect.inflate(18, 8) if hover else self.rect
        base = self.color if self.enabled else (110, 105, 105)
        col = lerp_col(base, (255, 255, 255), 0.22) if hover else base
        pygame.draw.rect(surf, (55, 32, 20), r.move(0, 6), border_radius=20)
        pygame.draw.rect(surf, col, r, border_radius=20)
        pygame.draw.rect(surf, lerp_col(col, (255, 255, 255), 0.35), (r.x + 12, r.y + 6, r.w - 24, r.h // 3), border_radius=12)
        pygame.draw.rect(surf, lerp_col(base, (80, 35, 10), 0.5), r, 4, border_radius=20)
        text(surf, self.label, 34, (255, 255, 255), r.center)


class LevelCard(Button):
    def __init__(self, idx, rect, locked, stars, cb):
        super().__init__("", cb, rect, enabled=not locked)
        self.idx, self.locked, self.stars = idx, locked, stars

    def draw(self, surf, hover, t):
        th = LEVELS[self.idx]
        r = self.rect.inflate(14, 14) if hover else self.rect
        pygame.draw.rect(surf, (55, 32, 20), r.move(0, 7), border_radius=22)
        pygame.draw.rect(surf, th["sky"][0], r, border_radius=22)
        pygame.draw.rect(surf, th["sky"][1], (r.x, r.centery, r.w, r.h // 2), border_bottom_left_radius=22,
                         border_bottom_right_radius=22)
        pygame.draw.polygon(surf, th["ground"], [(r.x + 4, r.bottom - 2), (r.x + 4, r.bottom - 38),
                                                  (r.centerx - 30, r.bottom - 55), (r.right - 60, r.bottom - 30),
                                                  (r.right - 4, r.bottom - 44), (r.right - 4, r.bottom - 2)])
        pygame.draw.rect(surf, th["line"] if hover else (255, 255, 255), r, 4, border_radius=22)
        pygame.draw.circle(surf, (50, 30, 20), (r.x + 40, r.y + 40), 26)
        text(surf, str(self.idx + 1), 34, (255, 230, 120), (r.x + 40, r.y + 40), shadow=False)
        text(surf, th["name"], 28, (255, 255, 255), (r.centerx + 20, r.y + 40))
        draw_seed(surf, r.x + 36, r.y + 100, t, self.idx, 0.7)
        text(surf, "x %d" % th["seeds"], 28, (255, 255, 255), (r.x + 64, r.y + 100), anchor="midleft")
        for k in range(3):
            draw_star(surf, r.right - 100 + k * 36, r.y + 100, 15, k < self.stars)
        if self.locked:
            s = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.rect(s, (20, 15, 25, 170), (0, 0, r.w, r.h), border_radius=22)
            surf.blit(s, r.topleft)
            cx, cy = r.center
            pygame.draw.arc(surf, (230, 230, 230), (cx - 18, cy - 44, 36, 44), 0, math.pi, 7)
            pygame.draw.rect(surf, (240, 190, 60), (cx - 26, cy - 14, 52, 40), border_radius=8)
            pygame.draw.circle(surf, (60, 40, 20), (cx, cy + 4), 6)


# ----------------------------------------------------------------- сохранение
def load_save():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        d["unlocked"] = clamp(int(d.get("unlocked", 1)), 1, len(LEVELS))
        st = d.get("stars", [])
        d["stars"] = (list(st) + [0] * len(LEVELS))[:len(LEVELS)]
        return d
    except Exception:
        return dict(unlocked=1, stars=[0] * len(LEVELS))


def write_save(d):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(d, f)
    except Exception:
        pass


# ----------------------------------------------------------------- игра
class Game:
    def __init__(self):
        self.save = load_save()
        self.t = 0.0
        self.pt = 0.0
        self.lv = None
        self.btns = []
        self.sel = 0
        self.idx = 0
        self.particles = []
        self.msg = ("", 0.0)
        self.cam = 0.0
        self.lives = 3
        self.collected = 0
        self.stars_earned = 0
        self.b = dict(x=120, y=300, vx=0, vy=0, face=1, inv=0)
        self.fingers = {}
        self.touch_state = (False, False, False)
        self.go("menu")

    # ---- меню / состояния
    def col_buttons(self, items, y0, w=360, h=64, gap=18):
        out = []
        for i, (label, cb, col) in enumerate(items):
            out.append(Button(label, cb, (W // 2 - w // 2, y0 + i * (h + gap), w, h), col))
        return out

    def go(self, state):
        self.state = state
        self.fingers.clear()
        self.sel = 0
        if state == "menu":
            self.btns = self.col_buttons([
                ("Играть", self.play_next, (255, 165, 35)),
                ("Уровни", lambda: self.go("levels"), (80, 190, 110)),
                ("Как играть", lambda: self.go("help"), (70, 150, 230)),
                ("Выход", self.quit, (220, 80, 80))], 300)
        elif state == "levels":
            self.btns = []
            pos = [(W // 2 - 330, 150), (W // 2, 150), (W // 2 + 330, 150),
                   (W // 2 - 165, 370), (W // 2 + 165, 370)]
            for i, (cx, y) in enumerate(pos):
                locked = i >= self.save["unlocked"]
                self.btns.append(LevelCard(i, (cx - 150, y, 300, 180), locked, self.save["stars"][i],
                                           lambda i=i: self.start_level(i)))
            self.btns.append(Button("Назад", lambda: self.go("menu"), (W // 2 - 110, 578, 220, 54), (220, 80, 80)))
        elif state == "help":
            self.btns = [Button("Назад", lambda: self.go("menu"), (W // 2 - 110, 560, 220, 56), (220, 80, 80))]
        elif state == "pause":
            self.btns = self.col_buttons([
                ("Продолжить", self.resume, (255, 165, 35)),
                ("Заново", lambda: self.start_level(self.idx), (80, 190, 110)),
                ("В меню", lambda: self.go("menu"), (220, 80, 80))], 250)
        elif state == "win":
            items = []
            if self.idx + 1 < len(LEVELS):
                items.append(("Дальше", lambda: self.start_level(self.idx + 1), (255, 165, 35)))
            items += [("Ещё раз", lambda: self.start_level(self.idx), (80, 190, 110)),
                      ("В меню", lambda: self.go("menu"), (220, 80, 80))]
            self.btns = self.col_buttons(items, 380 if len(items) == 3 else 400, h=58, gap=14)
        elif state == "over":
            self.btns = self.col_buttons([
                ("Ещё раз", lambda: self.start_level(self.idx), (255, 165, 35)),
                ("В меню", lambda: self.go("menu"), (220, 80, 80))], 390, h=60)

    def quit(self):
        pygame.quit()
        sys.exit()

    def resume(self):
        self.state = "play"

    def play_next(self):
        self.start_level(min(self.save["unlocked"], len(LEVELS)) - 1)

    def start_level(self, idx):
        self.idx = idx
        self.lv = Level(idx)
        self.b = dict(x=120, y=300, vx=0, vy=0, face=1, inv=0)
        self.lives = 3
        self.collected = 0
        self.particles = []
        self.pt = 0.0
        self.cam = 0.0
        self.fingers.clear()
        self.msg = ("Касайся экрана - взмах. Собери ВСЕ семечки!", 4.0)
        self.state = "play"

    # ---- события
    def handle(self, e):
        if e.type == pygame.QUIT:
            self.quit()
        if e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        if e.type in (pygame.FINGERDOWN, pygame.FINGERMOTION):
            self.fingers[e.finger_id] = (e.x * W, e.y * H)
        elif e.type == pygame.FINGERUP:
            self.fingers.pop(e.finger_id, None)
        if self.state == "play":
            if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_p):
                self.go("pause")
            elif e.type == pygame.FINGERDOWN and in_circle((e.x * W, e.y * H), PAUSE_B, 14):
                self.go("pause")
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and in_circle(e.pos, PAUSE_B, 14):
                self.go("pause")
            return
        if e.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
            return
        if e.type == pygame.MOUSEMOTION:
            for i, b in enumerate(self.btns):
                if b.enabled and b.rect.collidepoint(e.pos):
                    self.sel = i
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in self.btns:
                if b.enabled and b.rect.collidepoint(e.pos):
                    b.cb()
                    break
        elif e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_ESCAPE,):
                if self.state == "menu":
                    self.quit()
                elif self.state == "pause":
                    self.resume()
                else:
                    self.go("menu")
            elif e.key in (pygame.K_UP, pygame.K_LEFT, pygame.K_w, pygame.K_a):
                self.move_sel(-1)
            elif e.key in (pygame.K_DOWN, pygame.K_RIGHT, pygame.K_s, pygame.K_d):
                self.move_sel(1)
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                if self.btns and self.btns[self.sel].enabled:
                    self.btns[self.sel].cb()

    def move_sel(self, d):
        n = len(self.btns)
        for _ in range(n):
            self.sel = (self.sel + d) % n
            if self.btns[self.sel].enabled:
                break

    # ---- логика
    def burst(self, x, y, col, n=14, spd=220):
        if len(self.particles) > (50 if CFG["low"] else 150):
            return
        for _ in range(n):
            a = random.random() * 6.28
            v = random.uniform(40, spd)
            self.particles.append([x, y, math.cos(a) * v, math.sin(a) * v, 0.0, random.uniform(0.4, 0.9), col,
                                   random.randint(3, 6)])

    def safe_spot(self, x0):
        lv = self.lv
        for dx in range(0, 1200, 60):
            x = max(120, x0 - 200 - dx)
            for y in (300, 220, 160, 380, 340):
                g = lv.gy(x)
                if lv.free(x, y, 50) and (g is None or g - y > 110) and y < WATER_Y - 150:
                    return x, y
        return 120, 300

    def hurt(self):
        b = self.b
        self.lives -= 1
        self.burst(b["x"], b["y"], (210, 35, 45), 22, 300)
        if self.lives <= 0:
            self.go("over")
            return
        b["x"], b["y"] = self.safe_spot(b["x"])
        b["vx"] = b["vy"] = 0
        b["inv"] = 2.2
        self.msg = ("Ай! Осталось жизней: %d" % self.lives, 1.5)

    def update_play(self, dt):
        lv, b = self.lv, self.b
        self.pt += dt
        keys = pygame.key.get_pressed()
        pts = list(self.fingers.values())
        if pygame.mouse.get_pressed()[0]:
            pts.append(pygame.mouse.get_pos())
        t_left = any(in_circle(p, TOUCH_L, 14) for p in pts)
        t_right = any(in_circle(p, TOUCH_R, 14) for p in pts)
        t_flap = any(not (in_circle(p, TOUCH_L, 14) or in_circle(p, TOUCH_R, 14) or in_circle(p, PAUSE_B, 14))
                     for p in pts)
        self.touch_state = (t_left, t_right, t_flap)
        up = keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w] or t_flap
        right = keys[pygame.K_RIGHT] or keys[pygame.K_d] or t_right
        left = keys[pygame.K_LEFT] or keys[pygame.K_a] or t_left
        tx = 140 + (190 if right else 0) - (380 if left else 0)
        b["vx"] += (tx - b["vx"]) * min(1, dt * 6)
        b["vy"] = clamp(b["vy"] + (-1300 if up else 950) * dt, -340, 430)
        b["x"] += b["vx"] * dt
        b["y"] += b["vy"] * dt
        if b["vx"] > 20:
            b["face"] = 1
        elif b["vx"] < -20:
            b["face"] = -1
        if b["y"] < 16:
            b["y"], b["vy"] = 16, max(b["vy"], 0)
        if b["x"] < 40:
            b["x"] = 40
        if not lv.unlocked and b["x"] > lv.L - 36:
            b["x"] = lv.L - 36
            b["vx"] = min(b["vx"], 0)
            self.msg = ("Проход закрыт! Осталось семечек: %d" % lv.remaining(), 0.4)
        b["inv"] = max(0, b["inv"] - dt)
        lv.update_hawks(self.pt)
        if lv.unlocked:
            lv.gate = max(0, lv.gate - dt * 0.9)
        if lv.unlocked and b["x"] > lv.L + 250:
            lv.cage_open = min(1, lv.cage_open + dt * 1.5)
        # столкновения
        if b["inv"] <= 0:
            hit = False
            bottom = b["y"] + 16
            for px in (b["x"] - 14, b["x"], b["x"] + 14):
                g = lv.gy(px)
                if g is not None and bottom > g + 4:
                    hit = True
            if bottom > WATER_Y:
                hit = True
            br = pygame.Rect(int(b["x"] - 18), int(b["y"] - 11), 36, 22)
            for o in lv.obs:
                if o["rect"].colliderect(br):
                    hit = True
                    break
            for h in lv.hawks:
                if math.hypot(h["x"] - b["x"], h["y"] - b["y"]) < 32:
                    hit = True
            if hit:
                self.hurt()
                return
        # семечки
        for s in lv.seeds:
            if not s["got"] and math.hypot(s["x"] - b["x"], s["y"] - b["y"]) < 36:
                s["got"] = True
                self.collected += 1
                self.burst(s["x"], s["y"], (255, 225, 80), 12, 200)
                if lv.remaining() == 0 and not lv.unlocked:
                    lv.unlocked = True
                    self.msg = ("Все семечки собраны! Проход открыт - лети к клетке!", 4.0)
        # победа
        if lv.unlocked and b["x"] > lv.L + 400:
            self.finish()
        # камера
        target = b["x"] - W * 0.35
        self.cam += (target - self.cam) * min(1, dt * 5)
        self.cam = clamp(self.cam, 0, lv.world_w - W)
        # частицы
        for p in self.particles:
            p[4] += dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 300 * dt
        self.particles = [p for p in self.particles if p[4] < p[5]]
        self.msg = (self.msg[0], max(0, self.msg[1] - dt))

    def finish(self):
        self.stars_earned = clamp(self.lives, 1, 3)
        self.save["stars"][self.idx] = max(self.save["stars"][self.idx], self.stars_earned)
        self.save["unlocked"] = max(self.save["unlocked"], min(len(LEVELS), self.idx + 2))
        write_save(self.save)
        self.burst(self.lv.L + 420 - 0, 400, (255, 225, 80), 1, 1)
        self.go("win")

    def step(self, dt):
        self.t += dt
        if self.state == "play":
            self.update_play(dt)

    # ---- рисование
    def draw_menu_bg(self):
        cam = self.t * 90
        draw_back(screen, 0, cam, self.t)
        th = LEVELS[0]
        draw_water(screen, 0, cam, self.t)
        pts = []
        for sx in range(-40, W + 81, 40):
            wx = sx + cam
            pts.append((sx, 560 + 18 * math.sin(wx * 0.01) + 10 * math.sin(wx * 0.027)))
        pygame.draw.polygon(screen, th["ground"], pts + [(W + 80, H), (-40, H)])
        pygame.draw.lines(screen, th["line"], False, pts, 4)
        for i in range(int(cam // 230) - 1, int((cam + W) // 230) + 2):
            draw_seed(screen, i * 230 - cam + 100, 250 + 70 * math.sin(i * 1.3), self.t, i)
        draw_bird(screen, 250, 190 + math.sin(self.t * 2) * 22, self.t, math.cos(self.t * 2) * -60, 1, scale=1.5)

    def draw_world(self):
        lv, cam = self.lv, self.cam
        draw_back(screen, lv.idx, cam, self.pt)
        draw_water(screen, lv.idx, cam, self.pt)
        lv.draw_ground(screen, cam)
        lv.draw_obstacles(screen, cam)
        lv.draw_end(screen, cam, self.pt)
        for s in lv.seeds:
            if not s["got"] and -40 < s["x"] - cam < W + 40:
                draw_seed(screen, s["x"] - cam, s["y"], self.pt, s["ph"])
        for h in lv.hawks:
            if -80 < h["x"] - cam < W + 80:
                draw_hawk(screen, h["x"] - cam, h["y"], self.pt, h["ph"])
        lv.draw_gate(screen, cam, self.pt)
        gx = lv.L - cam
        if not lv.unlocked and -100 < gx < W + 100:
            panel(screen, (gx - 150, 90, 130, 44), (70, 20, 40), 200, 12)
            text(screen, "Ещё: %d" % lv.remaining(), 26, (255, 230, 120), (gx - 85, 112))
        b = self.b
        alpha = 255 if b["inv"] <= 0 or int(self.pt * 12) % 2 == 0 else 90
        draw_bird(screen, b["x"] - cam, b["y"], self.pt, b["vy"], b["face"], alpha)
        for p in self.particles:
            k = 1 - p[4] / p[5]
            pygame.draw.circle(screen, p[6], (int(p[0] - cam), int(p[1])), max(1, int(p[7] * k)))

    def draw_hud(self):
        lv = self.lv
        panel(screen, (14, 12, 200, 58))
        draw_seed(screen, 44, 42, self.pt, 0, 0.8)
        text(screen, "%d / %d" % (self.collected, len(lv.seeds)), 34, (255, 235, 130), (72, 42), anchor="midleft")
        panel(screen, (W - 170, 12, 156, 58))
        for i in range(3):
            draw_heart(screen, W - 130 + i * 46, 36, 34, (235, 50, 70) if i < self.lives else (90, 70, 75))
        panel(screen, (W // 2 - 150, 12, 300, 40))
        text(screen, "%d. %s" % (self.idx + 1, lv.th["name"]), 24, (255, 255, 255), (W // 2, 32))
        prog = clamp(self.b["x"] / lv.L, 0, 1)
        pygame.draw.rect(screen, (40, 30, 30), (W // 2 - 150, 58, 300, 8), border_radius=4)
        pygame.draw.rect(screen, (255, 200, 60), (W // 2 - 150, 58, int(300 * prog), 8), border_radius=4)
        rem = lv.remaining()
        if 0 < rem <= 3:
            near = min((s for s in lv.seeds if not s["got"]), key=lambda s: abs(s["x"] - self.b["x"]))
            sx = near["x"] - self.cam
            if sx < 30 or sx > W - 30:
                ax = 36 if sx < 30 else W - 36
                ay = clamp(near["y"], 110, H - 120)
                d = -1 if sx < 30 else 1
                pygame.draw.polygon(screen, (255, 225, 80), [(ax + d * 22, ay), (ax - d * 10, ay - 18), (ax - d * 10, ay + 18)])
                draw_seed(screen, ax - d * 34, ay, self.pt, 0, 0.7)
        if self.msg[1] > 0 and self.msg[0]:
            f = F(28)
            w = f.size(self.msg[0])[0] + 50
            panel(screen, (W // 2 - w // 2, 90, w, 52), (30, 20, 15), 190, 18)
            text(screen, self.msg[0], 28, (255, 240, 170), (W // 2, 116))

    def draw_touch(self):
        tl, tr, tf = self.touch_state
        for c, pressed, d in ((TOUCH_L, tl, -1), (TOUCH_R, tr, 1)):
            panel(screen, (c[0] - c[2], c[1] - c[2], c[2] * 2, c[2] * 2), (255, 255, 255) if pressed else (30, 20, 15),
                  120 if pressed else 105, c[2])
            x, y = c[0], c[1]
            pygame.draw.polygon(screen, (255, 235, 150), [(x + d * 26, y), (x - d * 14, y - 26), (x - d * 14, y + 26)])
        panel(screen, (PAUSE_B[0] - 28, PAUSE_B[1] - 28, 56, 56), (30, 20, 15), 150, 28)
        pygame.draw.rect(screen, (255, 235, 150), (PAUSE_B[0] - 11, PAUSE_B[1] - 12, 8, 24), border_radius=3)
        pygame.draw.rect(screen, (255, 235, 150), (PAUSE_B[0] + 3, PAUSE_B[1] - 12, 8, 24), border_radius=3)

    def draw_buttons(self):
        for i, b in enumerate(self.btns):
            b.draw(screen, i == self.sel, self.t)

    def overlay(self, a=150):
        if not hasattr(self, "_ov"):
            self._ov = {}
        s = self._ov.get(a)
        if s is None:
            s = pygame.Surface((W, H), pygame.SRCALPHA)
            s.fill((15, 10, 20, a))
            self._ov[a] = s
        screen.blit(s, (0, 0))

    def draw(self):
        st = self.state
        if st in ("menu", "levels", "help"):
            self.draw_menu_bg()
            if st == "menu":
                title(screen, "ПОПУГАЙ", 120, (W // 2, 120 + math.sin(self.t * 2) * 6), (255, 205, 60))
                text(screen, "Полёт за семечками", 40, (255, 255, 255), (W // 2, 205))
                self.draw_buttons()
            elif st == "levels":
                self.overlay(110)
                title(screen, "Выбери уровень", 64, (W // 2, 80), (255, 205, 60))
                self.draw_buttons()
            else:
                self.overlay(130)
                title(screen, "Как играть", 64, (W // 2, 70), (255, 205, 60))
                panel(screen, (W // 2 - 430, 120, 860, 410), (30, 20, 15), 190, 24)
                lines = ["Пробел / W / Вверх / касание экрана - взмах (лететь вверх)",
                         "A, D / стрелки / кнопки на экране слева - назад или быстрее",
                         "Собирай семечки - их нужно собрать ВСЕ на уровне!",
                         "Пока не собрал все семечки - проход дальше закрыт",
                         "Не касайся камней, сталактитов, воды и ястребов",
                         "У тебя 3 жизни: чем больше осталось, тем больше звёзд",
                         "Долети до клетки и освободи птенчика!",
                         "Esc или P - пауза"]
                for i, ln in enumerate(lines):
                    text(screen, ln, 27, (255, 255, 255), (W // 2 - 400, 160 + i * 46), anchor="midleft", shadow=False)
                self.draw_buttons()
        else:
            self.draw_world()
            if st == "play":
                self.draw_hud()
                self.draw_touch()
            elif st == "pause":
                self.overlay(150)
                title(screen, "Пауза", 90, (W // 2, 140), (255, 205, 60))
                self.draw_buttons()
            elif st == "win":
                self.overlay(150)
                last = self.idx + 1 >= len(LEVELS)
                title(screen, "Все уровни пройдены!" if last else "Уровень пройден!", 66, (W // 2, 110), (255, 205, 60))
                for k in range(3):
                    draw_star(screen, W // 2 - 90 + k * 90, 230 + (-18 if k == 1 else 0), 40, k < self.stars_earned)
                text(screen, "Семечек: %d / %d" % (self.collected, len(self.lv.seeds)), 34, (255, 255, 255), (W // 2, 320))
                self.draw_buttons()
            elif st == "over":
                self.overlay(160)
                title(screen, "Попугай устал...", 76, (W // 2, 170), (255, 120, 100))
                text(screen, "Собрано семечек: %d / %d" % (self.collected, len(self.lv.seeds)), 34, (255, 255, 255),
                     (W // 2, 270))
                text(screen, "Попробуй ещё раз!", 30, (255, 235, 170), (W // 2, 330))
                self.draw_buttons()


def main():
    g = Game()
    slow = 0.0
    while True:
        dt = min(clock.tick(FPS) / 1000.0, 1 / 30)
        if g.state == "play":
            slow = slow + dt if clock.get_fps() < 38 else max(0.0, slow - dt)
            if slow > 3:
                CFG["low"] = True
        for e in pygame.event.get():
            g.handle(e)
        g.step(dt)
        g.draw()
        pygame.display.flip()


if __name__ == "__main__":
    main()
