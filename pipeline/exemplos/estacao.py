import numpy as np, subprocess, os, sys, math, random, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# SÉRIE "A Banquinha da Estação" — PARTE 1
# Seu Tonho (58) perde o emprego na fábrica de calçados, monta uma banquinha de conserto de sapatos
# na frente da estação de trem; 29 dias sem cliente; Lara desce do trem com o salto quebrado,
# ele conserta e não cobra; no dia seguinte um carro preto para... "o senhor não faz ideia de quem eu sou".
W, H, FPS = 1080, 1920, 30
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
OUT = "/home/claude/estacao"
os.makedirs(OUT, exist_ok=True)
random.seed(11); np.random.seed(11)

WHITE = (255, 255, 255)
INK = (32, 22, 40)
AMBER = (255, 190, 70)
CHERRY = (222, 44, 76)
COBALT = (52, 104, 214)
EMER = (26, 150, 112)
CREAM = (248, 232, 196)
TERRA = (192, 98, 72)
GOLD = (255, 214, 90)

# ---------- timeline (vidIQ voiceover, voz Roberta) ----------
V = [0.0, 2.926, 8.333, 10.762, 13.035, 15.882, 20.323, 23.327, 28.082, 31.791, 37.982]
S1, S2, S3, S4, S5, S6, S7, S8, S9, S10 = V[1:]
LOGO_T = 40.75
DUR = 43.6
N = int(DUR * FPS)
STOP = S5 + 1.5        # train stops
DOOR = S5 + 1.75       # Lara comes out
HEEL = S5 + 2.95       # "com o salto quebrado"
CAR_STOP = S8 + 2.3
STEP_OUT = S9 + 0.6
IMP = [(0.0, .5), (0.9, .5), (S1, .3), (S1 + 1.0, .35), (S1 + 1.8, .35), (S2, .45), (S3, .45), (S4, .5), (STOP, .4), (HEEL, .9),
       (S6, .5), (S7, .3), (S7 + 2.4, .4), (S7 + 3.3, .5), (S8, .35), (CAR_STOP, .7), (STEP_OUT, .4), (S9 + 2.4, .5), (S9 + 4.2, .9), (S10, .6), (LOGO_T, .3)]
FLASH = [(S2, .25), (S3, .25), (S4, .3), (HEEL, .4), (S8, .3), (S9 + 4.2, .35), (S10, .3)]

_fc = {}
def F(size, w="Black"):
    k = (size, w)
    if k not in _fc:
        if w == "Anton":
            f = ImageFont.truetype(GF + "anton/Anton-Regular.ttf", size)
        else:
            f = ImageFont.truetype(GF + "montserrat/Montserrat[wght].ttf", size)
            f.set_variation_by_name(w)
        _fc[k] = f
    return _fc[k]

_tc = {}
def T(text, size, color=WHITE, w="Black", stroke=8, sfill=INK, maxw=900):
    k = (text, size, color, w, stroke, sfill, maxw)
    if k in _tc: return _tc[k]
    f = F(size, w)
    bb = f.getbbox(text, stroke_width=stroke)
    im = Image.new("RGBA", (bb[2] - bb[0] + 24, bb[3] - bb[1] + 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((12 - bb[0], 12 - bb[1]), text, font=f, fill=color, stroke_width=stroke, stroke_fill=sfill)
    if im.width > maxw:
        s = maxw / im.width; im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    _tc[k] = im
    return im

_gc = {}
def glow(im, color=AMBER, r=18):
    k = (id(im), color, r)
    if k in _gc: return _gc[k]
    pad = r * 3
    g = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    col = Image.new("RGBA", im.size, color + (255,)); col.putalpha(im.split()[3])
    g.paste(col, (pad, pad), col)
    g = g.filter(ImageFilter.GaussianBlur(r))
    _gc[k] = g
    return g

def put(L, im, cx, cy, s=1.0, a=1.0, rot=0):
    if a <= 0.01 or s <= 0.01: return
    if s != 1.0:
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
    if rot:
        im = im.rotate(rot, resample=Image.BILINEAR, expand=True)
    if a < 1.0:
        im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * a)))
    L.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def put_pivot(L, im, px, py, fx, fy, rot=0.0):
    if abs(rot) < 0.05:
        L.alpha_composite(im, (int(fx - px), int(fy - py))); return
    hw = int(max(px, im.width - px)) + 2; hh = int(max(py, im.height - py)) + 2
    c = Image.new("RGBA", (2 * hw, 2 * hh), (0, 0, 0, 0))
    c.alpha_composite(im, (int(hw - px), int(hh - py)))
    c = c.rotate(rot, resample=Image.BICUBIC, expand=True)
    L.alpha_composite(c, (int(fx - c.width / 2), int(fy - c.height / 2)))

def clamp(x, a=0, b=1): return max(a, min(b, x))
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return x * x * (3 - 2 * x)
def eback(x):
    x = clamp(x); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def prog(t, t0, d): return clamp((t - t0) / d)
def lerp(a, b, p): return a + (b - a) * p
def lerpc(a, b, p): return tuple(int(lerp(x, y, p)) for x, y in zip(a, b))

# ---------- world ----------
GROUND = 1330
HZ = 1000
yy = np.arange(H, dtype=np.float32)[:, None]
def grad(stops):
    arr = np.zeros((H, W, 3), np.float32)
    for (y0, c0), (y1, c1) in zip(stops[:-1], stops[1:]):
        k = np.clip((yy - y0) / max(1, y1 - y0), 0, 1)
        seg = (yy[:, 0] >= y0) & (yy[:, 0] < y1)
        col = np.array(c0, np.float32) * (1 - k) + np.array(c1, np.float32) * k
        arr[seg] = col[seg][:, None, :]
    return arr
xx_, yy_ = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
VIG = (1 - 0.4 * np.clip((np.sqrt((xx_ - W / 2) ** 2 + (yy_ - H * 0.47) ** 2) / (H * 0.62) - 0.45) / 0.6, 0, 1))[..., None]
SKIES = [
    grad([(0, (92, 70, 140)), (520, (236, 128, 96)), (HZ, (255, 200, 120)), (H, (255, 200, 120))]) * VIG,    # 0 golden afternoon
    grad([(0, (34, 26, 72)), (560, (126, 60, 112)), (HZ, (236, 120, 92)), (H, (236, 120, 92))]) * VIG,       # 1 dusk
    grad([(0, (110, 168, 232)), (560, (250, 200, 206)), (HZ, (255, 236, 204)), (H, (255, 236, 204))]) * VIG,  # 2 morning
]
GRAIN = [np.kron(np.random.normal(0, 3.2, (H // 2, W // 2)).astype(np.float32), np.ones((2, 2), np.float32))[..., None] for _ in range(6)]
_skyc = {}
def sky_img(m, fi):
    q = round(m * 10) / 10
    k = (q, fi % 6)
    if k not in _skyc:
        a = int(math.floor(q)); b = min(2, a + 1); f = q - a
        arr = SKIES[a] * (1 - f) + SKIES[b] * f + GRAIN[fi % 6]
        _skyc[k] = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    return _skyc[k].copy()

def skyline():
    im = Image.new("RGBA", (W * 2, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rng = random.Random(4); x = 0
    while x < W * 2:
        w = rng.randint(70, 150); h = rng.randint(140, 420)
        d.rectangle((x, 520 - h, x + w, 520), fill=(0, 0, 0, 255))
        x += w + rng.randint(-10, 14)
    return im
SKYL = skyline()
SKYL_WIN = [(random.uniform(0, W * 2), random.uniform(160, 500)) for _ in range(160)]

def building_mask_color(m):
    return lerpc(lerpc((150, 92, 110), (70, 46, 86), clamp(m)), (170, 150, 190), clamp(m - 1))

# station building (right) + viaduct
def station_img():
    S = 2; w, h = 520, 560
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def R(x0, y0, x1, y1, **k): d.rectangle((x0 * S, y0 * S, x1 * S, y1 * S), **k)
    def RR(x0, y0, x1, y1, r, **k): d.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), r * S, **k)
    RR(0, 60, w, h, 10, fill=INK)
    RR(8, 68, w - 8, h, 6, fill=TERRA)
    for x in range(30, w - 20, 70):
        R(x, 90, x + 14, h, fill=(176, 86, 62))
    # cornice
    RR(-4, 52, w + 4, 92, 8, fill=INK); RR(2, 58, w - 2, 86, 6, fill=CREAM)
    # big arch entrance
    d.chord((150 * S, 250 * S, 370 * S, 470 * S), 180, 360, fill=INK)
    R(150, 360, 370, h, fill=INK)
    d.chord((162 * S, 262 * S, 358 * S, 458 * S), 180, 360, fill=(255, 210, 140))
    R(162, 360, 358, h, fill=(255, 210, 140))
    d.chord((176 * S, 276 * S, 344 * S, 444 * S), 180, 360, fill=(255, 232, 180))
    R(176, 360, 344, h, fill=(255, 232, 180))
    # side windows
    for x in (40, 420):
        RR(x, 300, x + 64, 420, 30, fill=INK); RR(x + 7, 307, x + 57, 413, 24, fill=(255, 214, 150))
    # sign
    RR(120, 180, 400, 240, 14, fill=INK); RR(127, 187, 393, 233, 10, fill=EMER)
    lab = T("ESTAÇÃO", 42, CREAM, "Black", 0)
    im.alpha_composite(lab.resize((lab.width * S, lab.height * S), Image.LANCZOS), (int((260 - lab.width / 2) * S), int((210 - lab.height / 2) * S)))
    return im.resize((w, h), Image.LANCZOS)
STATION = station_img()
STATION_X = 820          # center x
ARCH_X = STATION_X       # Lara exits here

def clock_img(t_hours):
    S = 2; r = 50; sz = 2 * r + 24
    im = Image.new("RGBA", (sz * S, sz * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = sz / 2
    d.ellipse(((c - r - 8) * S, (c - r - 8) * S, (c + r + 8) * S, (c + r + 8) * S), fill=INK)
    d.ellipse(((c - r) * S, (c - r) * S, (c + r) * S, (c + r) * S), fill=CREAM)
    for k in range(12):
        a = k * math.pi / 6
        d.line([((c + math.cos(a) * (r - 6)) * S, (c + math.sin(a) * (r - 6)) * S), ((c + math.cos(a) * (r - 16)) * S, (c + math.sin(a) * (r - 16)) * S)], fill=INK, width=int(5 * S))
    ah = t_hours / 12 * 2 * math.pi - math.pi / 2; am = (t_hours % 1) * 2 * math.pi - math.pi / 2
    d.line([(c * S, c * S), ((c + math.cos(ah) * 26) * S, (c + math.sin(ah) * 26) * S)], fill=INK, width=int(8 * S))
    d.line([(c * S, c * S), ((c + math.cos(am) * 38) * S, (c + math.sin(am) * 38) * S)], fill=CHERRY, width=int(5 * S))
    d.ellipse(((c - 7) * S, (c - 7) * S, (c + 7) * S, (c + 7) * S), fill=INK)
    return im.resize((sz, sz), Image.LANCZOS)

VIA_Y = 990   # viaduct deck top
def train_img():
    S = 2; w, h = 1500, 170
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def RR(x0, y0, x1, y1, r, **k): d.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), r * S, **k)
    for car in range(3):
        x0 = car * 500 + 6
        RR(x0, 6, x0 + 488, h - 18, 26 if car else 46, fill=INK)
        RR(x0 + 7, 13, x0 + 481, h - 25, 20 if car else 40, fill=EMER)
        RR(x0 + 7, 96, x0 + 481, 118, 4, fill=CREAM)
        for k in range(6):
            wx = x0 + 40 + k * 74
            if k in (2, 3):
                RR(wx, 26, wx + 56, h - 30, 6, fill=INK); RR(wx + 5, 31, wx + 51, h - 35, 4, fill=(60, 120, 100))
                RR(wx + 9, 36, wx + 47, 80, 4, fill=(255, 220, 150))
            else:
                RR(wx, 30, wx + 56, 84, 8, fill=INK); RR(wx + 5, 35, wx + 51, 79, 6, fill=(255, 214, 140))
        for k in range(4):
            ex = x0 + 60 + k * 120
            d.ellipse(((ex - 16) * S, (h - 34) * S, (ex + 16) * S, (h - 2) * S), fill=INK)
    # headlight on first car
    d.ellipse((14 * S, 100 * S, 34 * S, 120 * S), fill=(255, 250, 200))
    return im.resize((w, h), Image.LANCZOS)
TRAIN = train_img()

def viaduct(im, m):
    d = ImageDraw.Draw(im, "RGBA")
    col = lerpc((176, 150, 160), (96, 76, 112), clamp(m)) if m <= 1 else (186, 172, 190)
    dark = tuple(int(c * 0.75) for c in col)
    d.rectangle((0, VIA_Y, W, VIA_Y + 46), fill=INK)
    d.rectangle((0, VIA_Y + 6, W, VIA_Y + 40), fill=col)
    for x in range(-40, W + 200, 260):
        d.rectangle((x, VIA_Y + 40, x + 60, GROUND - 60), fill=dark)
        d.arc((x + 60, VIA_Y + 30, x + 260, VIA_Y + 230), 180, 360, fill=dark, width=18)
    # rail
    d.rectangle((0, VIA_Y - 6, W, VIA_Y), fill=INK)

def calcada(im, t, pan=0):
    d = ImageDraw.Draw(im, "RGBA")
    d.rectangle((0, GROUND - 70, W, GROUND + 44), fill=(238, 232, 220))
    for row in range(4):
        y0 = GROUND - 56 + row * 28
        pts = [(x, y0 + 9 * math.sin((x + pan) / 46 + row * 1.3)) for x in range(-10, W + 20, 12)]
        d.line(pts, fill=(40, 36, 46), width=9)
    d.rectangle((0, GROUND + 44, W, GROUND + 64), fill=(170, 164, 160))
    d.rectangle((0, GROUND + 64, W, H), fill=(70, 70, 84))
    for k in range(8):
        x = (k * 200 - pan * 1.2) % (W + 200) - 100
        d.rectangle((x, GROUND + 250, x + 110, GROUND + 262), fill=(240, 220, 120, 200))

FIREFLY = [dict(x=random.uniform(0, W), y=random.uniform(320, 1250), v=random.uniform(-18, -6), s=random.uniform(2, 4), ph=random.uniform(0, 6.28)) for _ in range(36)]

def background(t, fi, m=0.0, train_x=None, clock_h=17.0, darken=0.0, station=True):
    im = sky_img(m, fi)
    d = ImageDraw.Draw(im, "RGBA")
    if m < 1.6:
        # sun low
        sa = clamp(1.2 - m)
        sx, sy = 260, 760 + 200 * clamp(m)
        for r, a in [(210, 30), (150, 50), (100, 80)]:
            d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(255, 220, 150, int(a * sa)))
        d.ellipse((sx - 70, sy - 70, sx + 70, sy + 70), fill=(255, 226, 160, int(255 * sa)))
    else:
        sa = clamp(m - 1.6) * 2.5
        d.ellipse((780 - 90, 560 - 90, 780 + 90, 560 + 90), fill=(255, 245, 220, int(90 * clamp(sa))))
    if 0.6 < m < 1.6:
        for k in range(40):
            rr = random.Random(k)
            x = rr.uniform(0, W); y = rr.uniform(300, 700)
            a = int(200 * clamp(m - 0.6) * clamp(1.6 - m) * 2 * (0.6 + 0.4 * math.sin(t * 3 + k)))
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 255, 255, a))
    sc = building_mask_color(m)
    sk = Image.new("RGBA", SKYL.size, sc + (255,)); sk.putalpha(SKYL.split()[3])
    im.alpha_composite(sk, (int(-120 - t * 4), VIA_Y - 440))
    if m > 0.5 and m < 1.8:
        d = ImageDraw.Draw(im, "RGBA")
        for x, y in SKYL_WIN:
            xx = x - 120 - t * 4
            if 0 < xx < W:
                a = int(220 * clamp((m - 0.5) * 2) * clamp((1.8 - m) * 2))
                d.rectangle((xx, VIA_Y - 440 + y, xx + 7, VIA_Y - 440 + y + 9), fill=(255, 220, 140, a))
    if train_x is not None:
        im.alpha_composite(TRAIN, (int(train_x), VIA_Y - TRAIN.height + 8))
    viaduct(im, m)
    if station:
        im.alpha_composite(STATION, (int(STATION_X - STATION.width / 2), GROUND - 66 - STATION.height))
        ck = clock_img(clock_h)
        im.alpha_composite(ck, (int(STATION_X - ck.width / 2), int(GROUND - 66 - STATION.height + 110 - ck.height / 2)))
    calcada(im, t)
    d = ImageDraw.Draw(im, "RGBA")
    for p in FIREFLY:
        y = (p["y"] + p["v"] * t) % 950 + 320; x = (p["x"] + 26 * math.sin(t * .7 + p["ph"])) % W
        a = int(110 + 70 * math.sin(t * 2 + p["ph"]))
        d.ellipse((x - p["s"], y - p["s"], x + p["s"], y + p["s"]), fill=(255, 240, 200, a))
    if darken:
        ov = Image.new("RGBA", (W, H), (16, 10, 30, int(255 * darken))); im.alpha_composite(ov)
    return im

# ---------- the stand ----------
STAND_X = 290
def stand_front():
    S = 2; w, h = 360, 260
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def RR(x0, y0, x1, y1, r, **k): d.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), r * S, **k)
    RR(0, 0, w, h, 14, fill=INK)
    RR(7, 7, w - 7, h - 7, 10, fill=(204, 128, 74))
    for y in range(40, h - 20, 46):
        d.line((14 * S, y * S, (w - 14) * S, y * S), fill=(176, 104, 58), width=int(5 * S))
    RR(-12, -10, w + 12, 26, 10, fill=INK); RR(-6, -4, w + 6, 20, 8, fill=(226, 160, 96))
    # shoe icon plaque
    RR(110, 70, 250, 170, 18, fill=INK); RR(117, 77, 243, 163, 14, fill=CREAM)
    shoe = [(132, 140), (150, 108), (172, 116), (200, 130), (228, 134), (230, 148), (132, 148)]
    d.polygon([(x * S, y * S) for x, y in shoe], fill=CHERRY, outline=INK, width=int(4 * S))
    d.rectangle((136 * S, 148 * S, 144 * S, 158 * S), fill=INK)
    return im.resize((w, h), Image.LANCZOS)
STAND = stand_front()

def awning():
    S = 2; w, h = 440, 300
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x in (30, w - 30):
        d.rectangle(((x - 8) * S, 70 * S, (x + 8) * S, h * S), fill=INK)
        d.rectangle(((x - 4) * S, 74 * S, (x + 4) * S, h * S), fill=(120, 80, 60))
    d.rounded_rectangle((0, 0, w * S, 92 * S), 14 * S, fill=INK)
    sw = (w - 12) / 8
    for k in range(8):
        col = GOLD if k % 2 == 0 else CREAM
        d.rectangle(((6 + k * sw) * S, 6 * S, (6 + (k + 1) * sw) * S, 70 * S), fill=col)
        d.chord(((6 + k * sw) * S, 48 * S, (6 + (k + 1) * sw) * S, 92 * S), 0, 180, fill=col, outline=INK, width=int(4 * S))
    return im.resize((w, h), Image.LANCZOS)
AWN = awning()
def sign_img():
    p = T("CONSERTO DE SAPATOS", 36, INK, "Black", 0)
    im = Image.new("RGBA", (p.width + 50, p.height + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), 12, fill=CREAM, outline=INK, width=6)
    im.alpha_composite(p, (25, 15)); return im
SIGN = sign_img()

# ---------- characters ----------
def ik(a, b, l1, l2, sgn):
    dx, dy = b[0] - a[0], b[1] - a[1]
    dist = math.hypot(dx, dy)
    dist = clamp(dist, abs(l1 - l2) + 1e-3, l1 + l2 - 1e-3)
    base = math.atan2(dy, dx)
    cA = clamp((l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist), -1, 1)
    ang = base + sgn * math.acos(cA)
    j = (a[0] + l1 * math.cos(ang), a[1] + l1 * math.sin(ang))
    e = (j[0] + l2 * math.cos(math.atan2(b[1] - j[1], b[0] - j[0])), j[1] + l2 * math.sin(math.atan2(b[1] - j[1], b[0] - j[0])))
    return j, e

TONHO = dict(top=COBALT, pants=(84, 84, 100), skin=(240, 196, 160), hair=(236, 236, 240), style="old", cap=(72, 72, 84), shoe=(90, 56, 40), apron=(150, 98, 62))
LARA = dict(top=CHERRY, pants=(40, 32, 46), skin=(150, 96, 66), hair=(48, 28, 22), style="curly", shoe=CHERRY, blouse=CREAM)

def draw_person(d, S, ox, oy, cfg, hip, lean=0.0, feet=None, hands=None, expr="smile", look=0.0, lookdown=0.0, blink=False, extra=None, flip=False):
    def P(x, y): return ((ox + x) * S, (oy + y) * S)
    lr = math.radians(lean)
    neck = (hip[0] + math.sin(lr) * 118, hip[1] - math.cos(lr) * 118)
    sh = (neck[0], neck[1] + 18)
    segs = []; dots = []
    if feet is None: feet = [(hip[0] - 14, 540), (hip[0] + 14, 540)]
    for k, ft in enumerate(feet):
        hp = (hip[0] + (-10 if k == 0 else 10), hip[1])
        kn, en = ik(hp, ft, 98, 98, -1)
        segs.append((hp, kn, 34, cfg["pants"])); segs.append((kn, en, 31, cfg["pants"]))
        dots.append((en[0] + 12, en[1] - 4, 24, 13, cfg["shoe"]))
    segs.append((hip, neck, 90, cfg["top"]))
    if hands is None: hands = [(sh[0] - 30, sh[1] + 128), (sh[0] + 30, sh[1] + 128)]
    hpos = []
    for k, hd in enumerate(hands):
        s0 = (sh[0] + (-24 if k == 0 else 24), sh[1])
        el, en = ik(s0, hd, 70, 66, 1)
        segs.append((s0, el, 29, cfg["top"])); segs.append((el, en, 26, cfg["top"]))
        hpos.append(en)
    for p1, p2, w, c in segs:
        d.line([P(*p1), P(*p2)], fill=INK, width=int((w + 12) * S))
        for p in (p1, p2):
            r = (w + 12) / 2 * S; q = P(*p); d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=INK)
    for x, y, rx, ry, c in dots:
        d.ellipse(((ox + x - rx - 6) * S, (oy + y - ry - 6) * S, (ox + x + rx + 6) * S, (oy + y + ry + 6) * S), fill=INK)
    for p1, p2, w, c in segs:
        d.line([P(*p1), P(*p2)], fill=c, width=int(w * S))
        for p in (p1, p2):
            r = w / 2 * S; q = P(*p); d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=c)
    for x, y, rx, ry, c in dots:
        d.ellipse(((ox + x - rx) * S, (oy + y - ry) * S, (ox + x + rx) * S, (oy + y + ry) * S), fill=c)
    # torso details
    if cfg.get("apron"):
        ap = [(neck[0] - 26, neck[1] + 30), (neck[0] + 30, neck[1] + 30), (hip[0] + 40, hip[1] + 70), (hip[0] - 34, hip[1] + 70)]
        d.polygon([P(*p) for p in ap], fill=cfg["apron"], outline=INK, width=int(5 * S))
        d.rounded_rectangle((P(hip[0] - 18, hip[1] - 4)[0], P(0, hip[1] - 4)[1], P(hip[0] + 24, 0)[0], P(0, hip[1] + 26)[1]), int(6 * S), outline=INK, width=int(4 * S))
    if cfg.get("blouse"):
        d.polygon([P(neck[0] - 18, neck[1] + 14), P(neck[0] + 18, neck[1] + 14), P(neck[0] + 2, neck[1] + 70)], fill=cfg["blouse"], outline=INK, width=int(4 * S))
        for k in range(2):
            q = P(neck[0] + 22, neck[1] + 80 + k * 34); d.ellipse((q[0] - 5 * S, q[1] - 5 * S, q[0] + 5 * S, q[1] + 5 * S), fill=INK)
    # head
    hx, hy = neck[0] + math.sin(lr) * 56, neck[1] - math.cos(lr) * 56 - 6
    R = 56
    def E(x0, y0, x1, y1, **kw): d.ellipse(((ox + x0) * S, (oy + y0) * S, (ox + x1) * S, (oy + y1) * S), **kw)
    if cfg["style"] == "curly":
        rng = random.Random(3)
        blobs = [(hx + math.cos(a) * 58, hy - 10 + math.sin(a) * 52, 34) for a in [math.pi * (0.75 + k * 0.17) for k in range(9)]]
        for bx, by, br in blobs: E(bx - br - 6, by - br - 6, bx + br + 6, by + br + 6, fill=INK)
        for bx, by, br in blobs: E(bx - br, by - br, bx + br, by + br, fill=cfg["hair"])
    E(hx - R - 6, hy - R - 6, hx + R + 6, hy + R + 6, fill=INK)
    E(hx - R, hy - R, hx + R, hy + R, fill=cfg["skin"])
    if cfg["style"] == "curly":
        d.chord(((ox + hx - R - 2) * S, (oy + hy - R - 8) * S, (ox + hx + R + 2) * S, (oy + hy + R * 0.5) * S), 190, 345, fill=cfg["hair"])
        for k in range(5):
            bx = hx - 40 + k * 20; by = hy - R + 4 + abs(k - 2) * 6
            E(bx - 16, by - 16, bx + 16, by + 16, fill=cfg["hair"])
        # earring
        E(hx - 22 - 9, hy + 26, hx - 22 + 9, hy + 44, fill=GOLD, outline=INK, width=int(3 * S))
    else:
        # white side hair + cap
        d.polygon([P(hx - R + 4, hy - 14), P(hx - R - 6, hy + 8), P(hx - R + 4, hy + 30), P(hx - R + 22, hy + 4)], fill=(222, 222, 230), outline=INK, width=int(3 * S))
        d.chord(((ox + hx - R - 6) * S, (oy + hy - R - 16) * S, (ox + hx + R + 6) * S, (oy + hy + R * 0.4) * S), 180, 360, fill=INK)
        d.chord(((ox + hx - R) * S, (oy + hy - R - 10) * S, (ox + hx + R) * S, (oy + hy + R * 0.28) * S), 180, 360, fill=cfg["cap"])
        d.rounded_rectangle(((ox + hx + 6) * S, (oy + hy - 26) * S, (ox + hx + R + 22) * S, (oy + hy - 12) * S), int(7 * S), fill=cfg["cap"], outline=INK, width=int(4 * S))
    ex = hx + 14 + look * 8; ey = hy + 10 + lookdown * 5
    for dx in (-20, 20):
        cx = ex + dx
        if blink or expr == "laugh":
            d.arc(((ox + cx - 11) * S, (oy + ey - 8) * S, (ox + cx + 11) * S, (oy + ey + 10) * S), 200, 340, fill=INK, width=int(5 * S))
        elif expr == "sad":
            d.arc(((ox + cx - 10) * S, (oy + ey - 2) * S, (ox + cx + 10) * S, (oy + ey + 14) * S), 20, 160, fill=INK, width=int(5 * S))
            inner = -dx / abs(dx)
            d.line([P(cx - 12, ey - 12 + 5 * inner), P(cx + 12, ey - 12 - 5 * inner)], fill=INK, width=int(5 * S))
        elif expr in ("shock", "worried"):
            E(cx - 13, ey - 15, cx + 13, ey + 15, fill=WHITE, outline=INK, width=int(4 * S)); E(cx - 5 + look * 3, ey - 5, cx + 5 + look * 3, ey + 5, fill=INK)
            if expr == "worried":
                inner = -dx / abs(dx)
                d.line([P(cx - 12, ey - 24 + 5 * inner), P(cx + 12, ey - 24 - 5 * inner)], fill=INK, width=int(5 * S))
        else:
            E(cx - 8, ey - 11, cx + 8, ey + 11, fill=INK); E(cx - 1, ey - 8, cx + 4, ey - 3, fill=WHITE)
    if expr == "determined":
        for dx in (-20, 20):
            cx = ex + dx; inner = -dx / abs(dx)
            d.line([P(cx - 12, ey - 22 - 4 * inner), P(cx + 12, ey - 22 + 4 * inner)], fill=INK, width=int(6 * S))
    mx, my = ex, hy + 36
    if cfg["style"] == "old":
        d.chord(((ox + mx - 24) * S, (oy + my - 22) * S, (ox + mx + 24) * S, (oy + my + 2) * S), 180, 360, fill=WHITE, outline=INK, width=int(3 * S))
        my += 6
    if expr in ("smile", "determined"):
        d.arc(((ox + mx - 15) * S, (oy + my - 12) * S, (ox + mx + 15) * S, (oy + my + 6) * S), 20, 160, fill=INK, width=int(5 * S))
    elif expr == "laugh":
        d.chord(((ox + mx - 20) * S, (oy + my - 12) * S, (ox + mx + 20) * S, (oy + my + 18) * S), 0, 180, fill=(150, 36, 56), outline=INK, width=int(4 * S))
    elif expr == "sad":
        d.arc(((ox + mx - 14) * S, (oy + my + 2) * S, (ox + mx + 14) * S, (oy + my + 18) * S), 200, 340, fill=INK, width=int(5 * S))
    elif expr in ("shock", "worried"):
        E(mx - 11, my - 6, mx + 11, my + 16, fill=(150, 36, 56), outline=INK, width=int(4 * S))
    for dx in (-34, 34):
        E(ex + dx - 12, hy + 22, ex + dx + 12, hy + 33, fill=(255, 110, 130, 110))
    if extra: extra(d, P, hpos)
    for hd in hpos:
        E(hd[0] - 15, hd[1] - 15, hd[0] + 15, hd[1] + 15, fill=INK); E(hd[0] - 10, hd[1] - 10, hd[0] + 10, hd[1] + 10, fill=cfg["skin"])
    return hpos

CW, CH, GL = 460, 620, 540
def sprite(cfg, hip=(200, 352), feet=None, hands=None, scale=1.15, flip=False, **kw):
    S = 2
    im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    draw_person(d, S, 30, 0, cfg, hip, feet=feet, hands=hands, **kw)
    out = im.resize((int(CW * scale), int(CH * scale)), Image.LANCZOS)
    px = (hip[0] + 30) * scale
    if flip:
        out = out.transpose(Image.FLIP_LEFT_RIGHT); px = out.width - px
    return out, (px, GL * scale)

def walk(cfg, ph, stride=40, lift=22, lean=6, run=False, hip_x=200, **kw):
    hipy = 352 - 6 * abs(math.sin(ph))
    st = stride * (1.5 if run else 1)
    f1 = (hip_x + st * math.sin(ph), GL - max(0, lift * math.cos(ph)))
    f2 = (hip_x - st * math.sin(ph), GL - max(0, -lift * math.cos(ph)))
    sw = (34 if run else 24) * math.sin(ph)
    hands = [(hip_x - 20 - sw, hipy - 10 if run else hipy + 6), (hip_x + 30 + sw, hipy - 10 if run else hipy + 6)]
    return sprite(cfg, hip=(hip_x, hipy), feet=[f2, f1], hands=hands, lean=lean, **kw)

def place(L, spr, fx, fy, rot=0.0, shadow_a=70, sw=120):
    im, (px, py) = spr
    if shadow_a:
        sh = Image.new("RGBA", (int(sw * 2) + 40, 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((20, 15, int(sw * 2) + 20, 45), fill=(40, 30, 50, shadow_a))
        L.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (int(fx - sh.width / 2), int(fy - 30)))
    put_pivot(L, im, px, py, fx, fy, rot)

# props drawn in hands
def shoe_poly(cx, cy, s=1.0, heel=True):
    pts = [(-48, 18), (-30, -22), (-6, -12), (22, 2), (50, 6), (52, 20)]
    out = [[(cx + x * s, cy + y * s) for x, y in pts]]
    if heel: out.append([(cx - 46 * s, cy + 18 * s), (cx - 36 * s, cy + 18 * s), (cx - 38 * s, cy + 46 * s), (cx - 44 * s, cy + 46 * s)])
    return out

def ex_shoe(heel=False, hammer=None):
    def ex(d, P, hpos):
        S = P(1, 0)[0] - P(0, 0)[0]
        hx, hy = hpos[0]
        for poly in shoe_poly(hx + 30, hy - 6, 1.0, heel):
            d.polygon([P(*p) for p in poly], fill=CHERRY, outline=INK, width=int(4 * S))
        if hammer is not None:
            ax, ay = hpos[1]; a = math.radians(hammer)
            tip = (ax + math.cos(a) * 74, ay + math.sin(a) * 74)
            d.line([P(ax, ay), P(*tip)], fill=INK, width=int(16 * S)); d.line([P(ax, ay), P(*tip)], fill=(176, 120, 70), width=int(9 * S))
            nx, ny = -math.sin(a), math.cos(a)
            hd = [(tip[0] + nx * 26, tip[1] + ny * 26), (tip[0] - nx * 26, tip[1] - ny * 26)]
            d.line([P(*hd[0]), P(*hd[1])], fill=INK, width=int(30 * S)); d.line([P(*hd[0]), P(*hd[1])], fill=(190, 196, 210), width=int(20 * S))
    return ex

def ex_box():
    def ex(d, P, hpos):
        S = P(1, 0)[0] - P(0, 0)[0]
        cx = (hpos[0][0] + hpos[1][0]) / 2; cy = (hpos[0][1] + hpos[1][1]) / 2
        d.rounded_rectangle((P(cx - 80, cy - 70)[0], P(0, cy - 70)[1], P(cx + 80, 0)[0], P(0, cy + 20)[1]), int(6 * S), fill=(206, 160, 104), outline=INK, width=int(5 * S))
        d.line([P(cx - 80, cy - 40), P(cx + 80, cy - 40)], fill=INK, width=int(4 * S))
        # stuff in box: a hammer handle + boot
        d.rounded_rectangle((P(cx - 50, cy - 112)[0], P(0, cy - 112)[1], P(cx - 36, 0)[0], P(0, cy - 68)[1]), int(4 * S), fill=(176, 120, 70), outline=INK, width=int(3 * S))
        d.ellipse((P(cx + 6, cy - 100)[0], P(0, cy - 100)[1], P(cx + 56, 0)[0], P(0, cy - 66)[1]), fill=(120, 76, 50), outline=INK, width=int(4 * S))
    return ex

def ex_sign():
    def ex(d, P, hpos):
        S = P(1, 0)[0] - P(0, 0)[0]
        cx = (hpos[0][0] + hpos[1][0]) / 2; cy = (hpos[0][1] + hpos[1][1]) / 2
        d.rounded_rectangle((P(cx - 96, cy - 56)[0], P(0, cy - 56)[1], P(cx + 96, 0)[0], P(0, cy + 10)[1]), int(8 * S), fill=WHITE, outline=INK, width=int(5 * S))
        d.text(P(cx, cy - 23), "FECHADO", font=F(int(34 * S)), fill=CHERRY, anchor="mm")
    return ex

# ---------- other sprites ----------
PASSERS = [dict(top=c, pants=p, skin=s, hair=(40, 30, 30), style="curly" if k % 2 else "old", cap=c2, shoe=INK)
           for k, (c, p, s, c2) in enumerate([((120, 110, 160), (60, 60, 80), (220, 170, 130), (90, 90, 120)),
                                                ((90, 150, 140), (70, 60, 60), (140, 90, 60), (60, 100, 90)),
                                                ((200, 150, 90), (50, 50, 70), (250, 210, 180), (140, 100, 60)),
                                                ((150, 90, 110), (60, 66, 90), (110, 70, 50), (110, 60, 80))])]

def car_img(door=0.0):
    S = 2; w, h = 620, 250
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def RR(x0, y0, x1, y1, r, **k): d.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), r * S, **k)
    body = (26, 24, 34); edge = (120, 120, 150)
    cab = [(150, 110), (210, 30), (420, 30), (500, 110)]
    d.polygon([(x * S, y * S) for x, y in cab], fill=edge)
    cab2 = [(162, 108), (216, 38), (414, 38), (486, 108)]
    d.polygon([(x * S, y * S) for x, y in cab2], fill=body)
    d.polygon([(x * S, y * S) for x, y in [(186, 102), (226, 48), (310, 48), (310, 102)]], fill=(70, 90, 130))
    d.polygon([(x * S, y * S) for x, y in [(322, 102), (322, 48), (404, 48), (466, 102)]], fill=(70, 90, 130))
    d.polygon([(x * S, y * S) for x, y in [(240, 52), (262, 52), (226, 100), (206, 100)]], fill=(150, 170, 210))
    RR(10, 100, w - 10, 200, 40, fill=edge); RR(16, 106, w - 16, 194, 36, fill=body)
    d.line((30 * S, 136 * S, (w - 30) * S, 136 * S), fill=(80, 80, 110), width=int(4 * S))
    RR(w - 46, 120, w - 12, 146, 10, fill=(255, 236, 160))
    RR(14, 124, 40, 146, 8, fill=(220, 50, 60))
    for cx in (130, w - 130):
        d.ellipse(((cx - 58) * S, (200 - 58) * S, (cx + 58) * S, (200 + 58) * S), fill=INK)
        d.ellipse(((cx - 30) * S, (200 - 30) * S, (cx + 30) * S, (200 + 30) * S), fill=(170, 170, 190))
        d.ellipse(((cx - 10) * S, (200 - 10) * S, (cx + 10) * S, (200 + 10) * S), fill=INK)
    if door > 0:
        # rear door opening toward the viewer: dark gap + panel swinging out
        d.polygon([(x * S, y * S) for x, y in [(322, 40), (322, 190), (470, 190), (470, 108), (404, 40)]], fill=(10, 8, 16))
        dw = 150 * (1 - 0.55 * door)
        x0 = 322 - 40 * door
        d.polygon([(x * S, y * S) for x, y in [(x0, 46), (x0, 196 + 10 * door), (x0 + dw, 196 + 18 * door), (x0 + dw, 110 + 8 * door)]], fill=edge)
        d.polygon([(x * S, y * S) for x, y in [(x0 + 5, 52), (x0 + 5, 190 + 10 * door), (x0 + dw - 5, 192 + 18 * door), (x0 + dw - 5, 114 + 8 * door)]], fill=body)
    out = im.resize((w, h), Image.LANCZOS)
    return out

def rrect(w, h, rad, fill, outline=None, width=0):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), rad, fill=fill, outline=outline, width=width)
    return im

def pill(text, fill=CHERRY, tc=WHITE, size=52, outline=INK):
    t = T(text, size, tc, "Black", stroke=0)
    im = rrect(t.width + 80, t.height + 40, (t.height + 40) // 2, fill + (255,), outline=outline, width=7)
    im.alpha_composite(t, (40, 20)); return im

_bc = {}
def bubble(lines, w=860, size=58, tail="left"):
    k = (tuple(lines), w, size, tail)
    if k in _bc: return _bc[k]
    ls = [T(s, size, INK, "Black", stroke=0, maxw=w - 80) for s in lines]
    h = sum(l.height for l in ls) + 70
    im = Image.new("RGBA", (w, h + 70), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    tx = 200 if tail == "left" else w - 200
    d.polygon([(tx - 40, h - 10), (tx + 30, h - 10), (tx - 20 if tail == "left" else tx + 50, h + 60)], fill=WHITE, outline=INK)
    d.rounded_rectangle((4, 4, w - 4, h), 46, fill=WHITE, outline=INK, width=8)
    d.polygon([(tx - 34, h - 14), (tx + 24, h - 14), (tx - 18 if tail == "left" else tx + 44, h + 48)], fill=WHITE)
    d.line([(tx - 40, h - 4), (tx - 20 if tail == "left" else tx + 50, h + 60), (tx + 30, h - 4)], fill=INK, width=8)
    y = 35
    for l in ls:
        im.alpha_composite(l, (w // 2 - l.width // 2, y)); y += l.height
    _bc[k] = im
    return im

def bell_icon(sz=120):
    S = 2; im = Image.new("RGBA", (sz * S, sz * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = sz / 2
    body = [(c - 34, 84), (c - 30, 44), (c - 18, 26), (c, 20), (c + 18, 26), (c + 30, 44), (c + 34, 84), (c + 44, 94), (c - 44, 94)]
    d.polygon([(x * S, y * S) for x, y in body], fill=GOLD, outline=INK, width=int(7 * S))
    d.ellipse(((c - 12) * S, 92 * S, (c + 12) * S, 112 * S), fill=GOLD, outline=INK, width=int(6 * S))
    d.ellipse(((c - 7) * S, 8 * S, (c + 7) * S, 22 * S), fill=INK)
    return im.resize((sz, sz), Image.LANCZOS)
BELL = bell_icon(130)

LOGO = Image.open("/home/claude/over7-videos/pipeline/OVER7_foto_perfil.png").convert("RGBA").resize((600, 600), Image.LANCZOS)
m_ = Image.new("L", LOGO.size, 0); ImageDraw.Draw(m_).ellipse((40, 40, 560, 560), fill=255)
LOGO.putalpha(m_.filter(ImageFilter.GaussianBlur(30)))

CAMZ, CAMY = 1.3, 1010
def cam(img, zr, cx):
    return zoomed(img, CAMZ * zr, cx, CAMY)

def zoomed(img, z, cx, cy):
    if abs(z - 1) < 1e-3: return img
    cx = clamp(cx, W / 2 / z, W - W / 2 / z); cy = clamp(cy, H / 2 / z, H - H / 2 / z)
    return img.transform((W, H), Image.AFFINE, (1 / z, 0, cx - W / 2 / z, 0, 1 / z, cy - H / 2 / z), Image.BICUBIC)

def sparks(L, cx, cy, dt, col=GOLD):
    if not (0 <= dt < 0.5): return
    d = ImageDraw.Draw(L, "RGBA")
    for k in range(8):
        a = k * math.pi / 4 + 0.3
        r1 = 20 + dt * 220; r2 = r1 + 30 * (1 - dt / 0.5)
        d.line([(cx + math.cos(a) * r1, cy + math.sin(a) * r1), (cx + math.cos(a) * r2, cy + math.sin(a) * r2)], fill=col + (int(255 * (1 - dt / 0.5)),), width=7)

def titles(Lt, items, t, y=470):
    """items: list of (t0, t1, text, size, color)"""
    for a, b, txt, size, col in items:
        if a <= t < b:
            q = t - a
            im = T(txt, size, col, "Black", max(9, size // 10))
            put(Lt, im, W / 2, y, 1.3 - .3 * eo(prog(q, 0, .2)), eo(prog(q, 0, .12)) * (1 - eo(prog(t, b - 0.12, 0.12))))

def draw_stand(L, tonho_spr=None, awn=1.0, front=1.0, sign=1.0, t=0, sign_s=1.0):
    if awn > 0.01:
        put(L, AWN, STAND_X, GROUND - 40 - AWN.height / 2 - 230, 1.0, clamp(awn * 2), 0)
    if tonho_spr is not None:
        place(L, tonho_spr, STAND_X - 10, GROUND - 40, shadow_a=0)
    if front > 0.01:
        s = eback(front)
        put(L, STAND, STAND_X, GROUND - 40 - STAND.height / 2 * s + (1 - s) * 0, s, clamp(front * 3))
    if sign > 0.01:
        put(L, SIGN, STAND_X, GROUND - 40 - 230 - AWN.height + 40, eback(sign) * sign_s, clamp(sign * 3))

def tonho_behind(t, expr="smile", hands=None, extra=None, look=0.0, blink=False, lean=0, lookdown=0):
    return sprite(TONHO, hip=(200, 352), hands=hands, expr=expr, extra=extra, look=look, blink=blink, lean=lean, lookdown=lookdown, scale=1.1)

# ---------- scenes ----------
def factory_bg(t, fi):
    im = sky_img(0.9, fi); d = ImageDraw.Draw(im, "RGBA")
    d.rectangle((0, 640, W, GROUND - 60), fill=(150, 70, 60))
    for r, y in enumerate(range(650, GROUND - 60, 34)):
        off = 0 if r % 2 == 0 else 45
        for x in range(-90 + off, W, 90):
            d.rectangle((x + 3, y + 3, x + 87, y + 31), fill=(170, 84, 70))
    d.rectangle((0, 620, W, 660), fill=INK); d.rectangle((0, 626, W, 654), fill=(110, 60, 60))
    # sign
    lab = T("FÁBRICA DE CALÇADOS", 54, CREAM, "Black", 0)
    d.rounded_rectangle((W / 2 - lab.width / 2 - 34, 800, W / 2 + lab.width / 2 + 34, 800 + lab.height + 36), 16, fill=INK)
    im.alpha_composite(lab, (int(W / 2 - lab.width / 2), 818))
    # shutter door
    x0, x1, y0, y1 = 200, 880, 910, GROUND - 60
    d.rectangle((x0 - 14, y0 - 14, x1 + 14, y1), fill=INK)
    d.rectangle((x0, y0, x1, y1), fill=(255, 200, 120))
    down = eio(prog(t, 0.25, 0.75))
    yb = lerp(y0 + 60, y1, down)
    d.rectangle((x0, y0, x1, yb), fill=(150, 150, 170))
    for y in range(y0, int(yb), 22):
        d.line((x0, y, x1, y), fill=(110, 110, 130), width=6)
    d.rectangle((x0, yb - 20, x1, yb), fill=(90, 90, 110))
    if down > 0.98:
        p = T("FECHADO", 70, WHITE, "Black", 0)
        pl = rrect(p.width + 60, p.height + 36, 14, CHERRY + (255,), INK, 6); pl.alpha_composite(p, (30, 18))
        put(im, pl, 370, 1060, eback(prog(t, 1.05, .3)), 1, rot=-6)
    d = ImageDraw.Draw(im, "RGBA")
    d.rectangle((0, GROUND - 60, W, H), fill=(110, 100, 110))
    d.rectangle((0, GROUND - 66, W, GROUND - 56), fill=INK)
    return im

def scene_factory(t, fi, Lt):
    bg = factory_bg(t, fi)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bx = 640
    hands = [(150, 420), (250, 420)]
    expr = "sad" if t > 1.0 else "worried"
    place(L, sprite(TONHO, hip=(200, 352), hands=hands, expr=expr, extra=ex_box(), lookdown=1.0 if t > 1.0 else 0.0, scale=1.0), bx, GROUND + 40, shadow_a=90, sw=120)
    bg.alpha_composite(L)
    bg = cam(bg, 1.06 - 0.06 * eo(t / S1), 540)
    e = eo(prog(t, 0, .3))
    put(Lt, pill("PARTE 1", CHERRY, WHITE, 60), W / 2, 360, eback(prog(t, 0, .35)), 1, rot=-3)
    t1 = T("AOS 58 ANOS,", 110, GOLD, "Black", 12)
    t2 = T("A FÁBRICA FECHOU.", 104, WHITE, "Black", 11)
    put(Lt, glow(t1, CHERRY, 22), W / 2, 470, 1, 0.5)
    put(Lt, t1, W / 2, 470, 1.0 + 0.06 * (1 - e))
    put(Lt, t2, W / 2, 595, 1.0 + 0.06 * (1 - eo(prog(t, 0.0, .3))))
    return bg

def scene_setup(t, fi, Lt):
    lt = t - S1
    bg = background(t, fi, m=0.15, clock_h=16.5)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    awn = prog(lt, 1.8, .35); front = prog(lt, 1.0, .35); sign = prog(lt, 2.6, .35)
    wave_ = lt > 3.4
    hands = [(150 - 60, 140 + 20 * math.sin(t * 14)), (250, 440)] if wave_ else None
    tspr = tonho_behind(t, expr="smile" if lt < 3.4 else "laugh", hands=hands, blink=(1.5 < lt < 1.63))
    # envelope "salário" flying into the stand at the start
    draw_stand(L, tspr, awn, front, sign, t)
    if lt < 1.1:
        env = rrect(200, 130, 14, CREAM + (255,), INK, 6); de = ImageDraw.Draw(env)
        de.line([(6, 8), (100, 74), (194, 8)], fill=INK, width=6)
        lab = T("SALÁRIO", 30, CHERRY, "Black", 0); env.alpha_composite(lab, (100 - lab.width // 2, 82))
        p = eio(prog(lt, 0.35, 0.65))
        put(L, env, lerp(760, STAND_X, p), lerp(820, GROUND - 160, p) - 160 * math.sin(p * math.pi), lerp(1.2, 0.3, p), 1 - prog(lt, 0.9, .15), rot=lerp(-10, 340, p))
    if 0.95 < lt < 1.5: sparks(L, STAND_X, GROUND - 170, lt - 0.98)
    bg.alpha_composite(L)
    bg = cam(bg, 1.0 + 0.04 * lt / 5, 440)
    put(Lt, pill("SEU TONHO", COBALT, WHITE, 64), W / 2, 380, eback(prog(lt, 0.05, .35)), eo(prog(lt, .05, .12)), rot=-3)
    titles(Lt, [(S1 + 0.9, S1 + 2.5, "O ÚLTIMO SALÁRIO", 100, WHITE), (S1 + 2.5, S2, "VIROU UMA BANQUINHA", 92, GOLD)], t, y=510)
    return bg

PASS_LANES = [(-1, 0.0, 0), (1, 0.4, 1), (-1, 0.9, 2), (1, 1.3, 3), (-1, 1.7, 0), (1, 2.1, 2)]
def scene_days(t, fi, Lt):
    k = 0 if t < S3 else (1 if t < S4 else 2)
    t0 = [S2, S3, S4][k]; lt = t - t0
    m = [0.2, 0.55, 1.0][k]
    clock = [17.0, 17.6, 18.4][k] + lt * 0.6
    tx = None
    if k == 0: tx = lerp(W + 40, -1700, prog(lt, 0.3, 1.6))
    bg = background(t, fi, m=m, train_x=tx, clock_h=clock)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if k < 2:
        tspr = tonho_behind(t, expr="smile" if k == 0 else "worried", hands=[(130, 300), (300, 420)] if k == 0 else None,
                            look=0.8 * math.sin(t * 2.0), blink=(0.8 < lt < 0.93))
        draw_stand(L, tspr, 1, 1, 1, t)
        # passers-by hurrying past, not stopping
        for dirn, off, ci in PASS_LANES[: (6 if k == 0 else 4)]:
            q = (lt * 0.42 + off * 0.3) % 1.15
            x = lerp(-200, W + 200, q) if dirn > 0 else lerp(W + 200, -200, q)
            spr = walk(PASSERS[ci], t * 9 + off * 3, flip=dirn < 0, scale=1.0, expr="smile", run=False)
            place(L, spr, x, GROUND + 30 + (ci % 2) * 26, shadow_a=50, sw=80)
    else:
        sad_hands = [(150, 300), (260, 300)]
        tspr = tonho_behind(t, expr="sad", hands=sad_hands, extra=ex_sign(), lookdown=1.0)
        draw_stand(L, tspr, 1, 1, 1, t)
        # paint "FECHADO" on the held sign
    bg.alpha_composite(L)
    z = 1.0 + 0.04 * lt / 2.5
    if k == 2: z = 1.02 + 0.14 * eio(prog(lt, 0.2, 2.4))
    bg = cam(bg, z, 360 if k == 2 else 500)
    p = pill(f"DIA {[1, 10, 29][k]}", [CREAM, GOLD, CHERRY][k], [INK, INK, WHITE][k], 100)
    put(Lt, p, W / 2, 400, eback(prog(lt, 0, .3)), eo(prog(lt, 0, .1)), rot=[-4, 3, -2][k])
    txt = ["NINGUÉM PAROU.", "NINGUÉM.", "IA FECHAR TUDO..."][k]
    im = T(txt, 104, WHITE, "Black", 11)
    put(Lt, im, W / 2, 530, 1.3 - .3 * eo(prog(lt, 0.45, .2)), eo(prog(lt, .45, .12)))
    return bg

def lara_run(t, expr="worried", limp=False, scale=1.1, flip=True):
    ph = t * (11 if not limp else 7)
    spr = walk(LARA, ph, stride=44, lift=30, lean=14, run=True, expr=expr, scale=scale, flip=flip)
    return spr

def scene_train(t, fi, Lt):
    lt = t - S5
    tx = lerp(W + 60, -330, eo(prog(lt, 0, 1.5)))
    bg = background(t, fi, m=1.05, train_x=tx, clock_h=18.6)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tspr = tonho_behind(t, expr="sad" if t < DOOR + 0.4 else "shock", hands=[(150, 300), (260, 300)] if t < DOOR + 0.4 else None,
                        extra=ex_sign() if t < DOOR + 0.4 else None, lookdown=1.0 if t < DOOR + 0.4 else 0.0, look=0.8)
    draw_stand(L, tspr, 1, 1, 1, t)
    if t >= DOOR:
        q = t - DOOR
        if t < HEEL:
            x = lerp(ARCH_X, 620, eio(prog(q, 0, HEEL - DOOR)))
            place(L, lara_run(t), x, GROUND + 10, rot=0, shadow_a=60, sw=90)
        else:
            q2 = t - HEEL
            rot = 14 * math.exp(-q2 * 4) * math.sin(q2 * 18)
            x = 620 - 40 * eo(prog(q2, 0, .5))
            place(L, sprite(LARA, hip=(200, 362), hands=[(130, 260), (290, 260)], feet=[(170, GL), (250, GL - 30)], expr="shock", lean=-6, scale=1.1, flip=True),
                  x, GROUND + 10, rot=rot, shadow_a=60, sw=90)
            # heel flying
            hx = x + 60 + 260 * q2; hy = GROUND - 10 - 300 * q2 + 900 * q2 * q2
            if hy > GROUND + 10: hy = GROUND + 10
            hp = Image.new("RGBA", (40, 70), (0, 0, 0, 0)); ImageDraw.Draw(hp).polygon([(6, 4), (34, 4), (28, 66), (14, 66)], fill=CHERRY, outline=INK, width=5)
            put(L, hp, hx, hy, 1, 1, rot=q2 * 900 if hy < GROUND + 10 else 80)
            sparks(L, x + 40, GROUND, q2, WHITE)
    bg.alpha_composite(L)
    z = 1.0; cx = 640
    if t >= DOOR: z = 1.0 + 0.08 * eio(prog(t, DOOR, 1.0)); cx = lerp(640, 560, eio(prog(t, DOOR, 1.0)))
    bg = cam(bg, z, cx)
    titles(Lt, [(S5 + 0.1, HEEL, "ATÉ QUE...", 120, WHITE)], t, y=480)
    if t >= HEEL:
        q = t - HEEL
        im = T("SALTO QUEBRADO!", 116, GOLD, "Black", 12)
        put(Lt, glow(im, CHERRY, 22), W / 2, 500, 1, .5 * eo(prog(q, .1, .2)))
        put(Lt, im, W / 2, 500, 1.4 - .4 * eo(prog(q, 0, .2)), eo(prog(q, 0, .1)), rot=-3)
    return bg

def scene_ask(t, fi, Lt):
    lt = t - S6
    bg = background(t, fi, m=1.05, train_x=-330, clock_h=18.62)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tspr = tonho_behind(t, expr="shock" if lt < 1.4 else "determined", look=0.9)
    draw_stand(L, tspr, 1, 1, 1, t)
    bob = 6 * math.sin(t * 12)
    place(L, sprite(LARA, hip=(200, 352 + bob * 0.3), hands=[(150, 280 + bob), (120, 200)], expr="worried", extra=ex_shoe(heel=False), look=1.0, scale=1.15, flip=True),
          600, GROUND + 10, shadow_a=60, sw=90)
    bg.alpha_composite(L)
    bg = cam(bg, 1.06 + 0.03 * lt, 450)
    b = bubble(["MOÇO, TENHO UMA", "ENTREVISTA EM", "5 MINUTOS!"], w=820, size=66, tail="right")
    put(Lt, b, W / 2, 490, eback(prog(lt, 0.05, .35)), eo(prog(lt, .05, .12)), rot=-1 + 1.5 * math.sin(t * 20) * math.exp(-lt * 3))
    return bg

def scene_fix(t, fi, Lt):
    lt = t - S7
    bg = background(t, fi, m=1.08, train_x=-330, clock_h=18.65 + lt * 0.01)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fixing = lt < 2.2
    if fixing:
        hm = -60 + 80 * abs(math.sin(lt * 9))
        tspr = tonho_behind(t, expr="determined", hands=[(160, 280), (300, 215 - 45 * abs(math.sin(lt * 9)))], extra=ex_shoe(heel=lt > 1.6, hammer=hm), lookdown=1.0, look=0.6)
    else:
        tspr = tonho_behind(t, expr="smile", hands=[(260, 200), (250, 420)], extra=ex_shoe(heel=True), look=1.0)
    draw_stand(L, tspr, 1, 1, 1, t)
    if fixing:
        hit = (lt * 9 / math.pi) % 1.0
        if hit < 0.15: sparks(L, STAND_X + 40, GROUND - 300, hit * 2)
    # Lara waiting then running off waving
    if lt < 2.4:
        place(L, sprite(LARA, hip=(200, 352), hands=[(150, 420), (250, 420)], expr="worried", look=1.0, scale=1.15, flip=True, blink=(1.0 < lt < 1.12)),
              640, GROUND + 10, shadow_a=60, sw=90)
    else:
        q = lt - 2.4
        x = lerp(640, 1300, eio(prog(q, 0.4, 1.8)))
        if q < 0.4:
            place(L, sprite(LARA, hip=(200, 352), hands=[(150, 420), (120, 150 + 20 * math.sin(t * 16))], expr="laugh", scale=1.15, flip=True), x, GROUND + 10, shadow_a=60, sw=90)
        else:
            place(L, walk(LARA, t * 11, stride=44, lift=30, lean=14, run=True, expr="laugh", scale=1.15), x, GROUND + 10, shadow_a=60, sw=90)
    bg.alpha_composite(L)
    bg = cam(bg, 1.08 - 0.08 * eo(prog(lt, 2.2, 1.0)), 460)
    if fixing:
        sec = int(clamp(lt / 1.9) * 120)
        p = pill(f"{sec // 60}:{sec % 60:02d}", CREAM, INK, 96)
        put(Lt, p, W / 2, 420, eback(prog(lt, 0, .3)), eo(prog(lt, 0, .1)))
        im = T("2 MINUTOS.", 100, GOLD, "Black", 11)
        put(Lt, im, W / 2, 540, 1.3 - .3 * eo(prog(lt, 1.0, .2)), eo(prog(lt, 1.0, .12)))
    else:
        titles(Lt, [(S7 + 2.2, S7 + 3.3, "E NÃO COBROU.", 110, WHITE)], t, y=470)
        if lt >= 3.3:
            q = lt - 3.3
            b = bubble(["“PAGA QUANDO", "DER CERTO.”"], w=760, size=72, tail="left")
            put(Lt, b, W / 2, 500, eback(prog(q, 0, .35)), eo(prog(q, 0, .12)))
    return bg

def scene_car(t, fi, Lt):
    lt = t - S8
    bg = background(t, fi, m=2.0, train_x=None, clock_h=8.0 + lt * 0.02)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    after = t > CAR_STOP - 0.3
    tspr = tonho_behind(t, expr="shock" if after else "smile", look=1.0 if after else 0.3, blink=(0.6 < lt < 0.73), hands=[(130, 300), (280, 420)] if not after else None)
    draw_stand(L, tspr, 1, 1, 1, t)
    # car
    if lt > 1.0:
        p = eo(prog(lt, 1.0, CAR_STOP - S8 - 1.0))
        x = lerp(-500, 900, p)
        bounce = 6 * math.exp(-(t - CAR_STOP) * 6) * math.sin((t - CAR_STOP) * 26) if t > CAR_STOP else 0
        car = car_img(0)
        sh = Image.new("RGBA", (680, 70), (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse((10, 15, 670, 55), fill=(0, 0, 0, 90))
        L.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), (int(x - 340), GROUND + 98))
        put(L, car, x, GROUND + 5 + bounce, 1.0, 1.0, rot=-bounce * 0.2)
        if t < CAR_STOP:
            d = ImageDraw.Draw(L, "RGBA")
            for j in range(5):
                yl = GROUND - 50 + j * 34; xl = x - 330 - (j % 2) * 60
                d.rounded_rectangle((xl - 200, yl, xl, yl + 10), 5, fill=(255, 255, 255, 150))
    bg.alpha_composite(L)
    bg = cam(bg, 1.0 + 0.04 * eio(prog(lt, 2.4, 1.2)), 560)
    put(Lt, pill("NO DIA SEGUINTE", CREAM, INK, 80), W / 2, 400, eback(prog(lt, 0, .35)), eo(prog(lt, 0, .1)), rot=-2)
    im = T("UM CARRO PRETO...", 100, WHITE, "Black", 11)
    put(Lt, im, W / 2, 530, 1.3 - .3 * eo(prog(lt, 1.3, .2)), eo(prog(lt, 1.3, .12)))
    return bg

def scene_reveal(t, fi, Lt, freeze=None):
    tt = t if freeze is None else freeze
    lt = tt - S9
    bg = background(tt, fi, m=2.0, clock_h=8.1)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tspr = tonho_behind(tt, expr="shock", look=1.0, hands=[(110, 270), (280, 420)] if lt > 2.4 else None)
    draw_stand(L, tspr, 1, 1, 1, tt)
    door = eio(prog(lt, 0.1, 0.5))
    car = car_img(door)
    # Lara steps out from behind the open door
    def draw_car():
        L.alpha_composite(CARSH, (900 - 340, GROUND + 98))
        put(L, car, 900, GROUND + 5, 1.0, 1.0)
    car_drawn = False
    if lt <= 0.5 or (1 - eo(prog(lt - 0.5, 0, .45))) * 120 < 5:
        draw_car(); car_drawn = True
    if lt > 0.5:
        q = lt - 0.5
        x = lerp(940, 580, eio(prog(q, 0.3, 1.3)))
        rise = (1 - eo(prog(q, 0, .45))) * 120
        if 0.3 < q < 1.6:
            spr = walk(LARA, tt * 7, stride=30, lift=18, lean=4, expr="smile", scale=1.15, flip=True)
        else:
            spr = sprite(LARA, hip=(200, 352), hands=[(150, 420), (250, 420)], expr="smile", look=1.0, scale=1.15, flip=True, blink=(2.9 < lt < 3.02))
        place(L, spr, x, GROUND + 10 + rise, shadow_a=60 if rise < 5 else 0, sw=90)
    if not car_drawn: draw_car()
    bg.alpha_composite(L)
    bg = cam(bg, 1.0 + 0.22 * eio(prog(lt, 1.6, 4.2)), lerp(560, 470, eio(prog(lt, 1.6, 4.2))))
    if lt >= 2.2:
        q = lt - 2.2
        if q < 1.9:
            b = bubble(["SEU TONHO..."], w=620, size=76, tail="right")
        else:
            b = bubble(["O SENHOR NÃO FAZ", "IDEIA DE QUEM", "EU SOU."], w=860, size=70, tail="right")
            q = q - 1.9
        put(Lt, b, W / 2, 490, eback(prog(q, 0, .3)), eo(prog(q, 0, .1)))
    return bg

_sh = Image.new("RGBA", (680, 70), (0, 0, 0, 0)); ImageDraw.Draw(_sh).ellipse((10, 15, 670, 55), fill=(0, 0, 0, 90))
CARSH = _sh.filter(ImageFilter.GaussianBlur(10))

def scene_continua(t, fi, Lt):
    lt = t - S10
    bg = scene_reveal(t, fi, Image.new("RGBA", (W, H), (0, 0, 0, 0)), freeze=S10 - 0.02)
    bg = bg.filter(ImageFilter.GaussianBlur(2 + 10 * eo(prog(lt, 0, .6))))
    ov = Image.new("RGBA", (W, H), (16, 8, 26, int(170 * eo(prog(lt, 0, .5))))); bg.alpha_composite(ov)
    fade = 1 - eo(prog(t, LOGO_T - 0.25, .25))
    if fade > 0.01:
        c1 = T("CONTINUA...", 150, GOLD, "Black", 13)
        put(Lt, glow(c1, CHERRY, 26), W / 2, 560, 1, .55 * fade)
        put(Lt, c1, W / 2, 560, 1.3 - .3 * eo(prog(lt, 0, .25)), eo(prog(lt, 0, .15)) * fade)
        put(Lt, pill("PARTE 2 AMANHÃ 18h37", CHERRY, WHITE, 70), W / 2, 760, eback(prog(lt, .5, .35)), eo(prog(lt, .5, .12)) * fade, rot=-2)
        s = T("SEGUE PRA NÃO PERDER", 76, WHITE, "Black", 9)
        put(Lt, s, W / 2 - 60, 960, 1.2 - .2 * eo(prog(lt, 1.1, .2)), eo(prog(lt, 1.1, .12)) * fade)
        put(Lt, BELL, W / 2 - 60 + s.width / 2 + 80, 950, eback(prog(lt, 1.3, .3)), eo(prog(lt, 1.3, .1)) * fade, rot=14 * math.sin(t * 14) * math.exp(-max(0, lt - 1.3) * 1.2))
    if t >= LOGO_T:
        l2 = t - LOGO_T
        put(Lt, LOGO, W / 2, 820, 0.85 * eback(prog(l2, 0, .5)), eo(prog(l2, 0, .2)))
        h = T("@over7oficial", 64, WHITE, "ExtraBold", 8)
        put(Lt, h, W / 2, 1180, 1, eo(prog(l2, .3, .3)))
    return bg

def compose(t, fi):
    Lt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < S1: img = scene_factory(t, fi, Lt)
    elif t < S2: img = scene_setup(t, fi, Lt)
    elif t < S5: img = scene_days(t, fi, Lt)
    elif t < S6: img = scene_train(t, fi, Lt)
    elif t < S7: img = scene_ask(t, fi, Lt)
    elif t < S8: img = scene_fix(t, fi, Lt)
    elif t < S9: img = scene_car(t, fi, Lt)
    elif t < S10: img = scene_reveal(t, fi, Lt)
    else: img = scene_continua(t, fi, Lt)
    img.alpha_composite(Lt)
    return img

def frame(fi):
    t = fi / FPS
    img = compose(t, fi)
    for tc, dur in ((S1, .35), (S5, .3), (S8, .4)):
        if tc <= t < tc + dur:
            p = eio((t - tc) / dur)
            prev = compose(tc - 0.01, fi)
            m = Image.new("L", (W, H), 0); xx = p * (W + 300)
            ImageDraw.Draw(m).polygon([(0, 0), (xx, 0), (xx - 300, H), (0, H)], fill=255)
            prev.paste(img, (0, 0), m); img = prev
    z = 1.0 + 0.02 * ((t % 5) / 5)
    sx = sy = 0.0; ca = 0.0
    for t0, s in IMP:
        dt = t - t0
        if 0 <= dt < 0.6:
            e = math.exp(-dt * 9)
            z += 0.05 * s * e; sx += 12 * s * e * math.sin(dt * 90); sy += 9 * s * e * math.cos(dt * 77); ca += 6 * s * e
    cx, cy = W / 2 + sx, H / 2 + sy
    img = img.transform((W, H), Image.AFFINE, (1 / z, 0, cx - W / 2 / z, 0, 1 / z, cy - H / 2 / z), Image.BILINEAR)
    arr = np.asarray(img.convert("RGB")).copy()
    if ca > 1:
        k = int(ca); arr[:, :, 0] = np.roll(arr[:, :, 0], k, axis=1); arr[:, :, 2] = np.roll(arr[:, :, 2], -k, axis=1)
    fl = 0.0
    for t0, s in FLASH:
        dt = t - t0
        if 0 <= dt < .4: fl = max(fl, s * math.exp(-dt * 12))
    if fl > .01: arr = (arr.astype(np.float32) * (1 - fl) + 255 * fl).astype(np.uint8)
    if t > DUR - 0.5: arr = (arr.astype(np.float32) * clamp((DUR - t) / 0.5)).astype(np.uint8)
    return arr

# ---------- audio: nostalgic piano + warm strings pad (D minor -> F), no beat; soft sfx ----------
def audio(path):
    SR = 44100; NS = int(SR * DUR); A = np.zeros(NS, np.float32); R = np.random.default_rng(5)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < NS: e = min(NS, i + len(sig)); A[i:e] += g * sig[:e - i]
    def mt(m): return 440 * 2 ** ((m - 69) / 12)
    def piano(f, d=2.8, g=0.05):
        x = X(d); env = np.exp(-x * 1.8) * np.clip(x / 0.004, 0, 1)
        s = np.sin(2 * np.pi * f * x) + 0.35 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x * 3) + 0.12 * np.sin(2 * np.pi * 3 * f * x) * np.exp(-x * 5)
        return s * env * g
    def pad(fs, d, g=0.03):
        x = X(d); env = np.clip(x / 1.6, 0, 1) * np.clip((d - x) / 1.6, 0, 1)
        vib = 1 + 0.002 * np.sin(2 * np.pi * 5 * x)
        s = sum(np.sin(2 * np.pi * f * vib * x) + 0.5 * np.sin(2 * np.pi * f * 1.003 * x) + 0.3 * np.sin(2 * np.pi * f * 0.997 * x) for f in fs)
        return s * env * g
    def soft_noise(n, k=60):
        z = R.normal(0, 1, n).astype(np.float32); c = np.cumsum(np.concatenate([np.zeros(k), z])); return (c[k:] - c[:-k]) / k
    # Dm - Bb - F - C (sad-hopeful), ~70bpm feel
    chords = [[38, 50, 53, 57, 62], [34, 50, 53, 58, 62], [41, 48, 53, 57, 60], [36, 48, 52, 55, 60]]
    mel = [69, None, 67, 65, 65, None, 62, 64, 65, None, 67, 69, 67, None, 64, None]
    bar = 3.4; t0 = 0.05; i = 0
    while t0 < DUR - 0.5:
        ch = chords[i % 4]
        add(pad([mt(m) for m in ch[1:4]], bar + 1.6, 0.011), t0)
        add(piano(mt(ch[0]), 3.2, 0.05), t0)
        for j, mm in enumerate(ch[1:]):
            add(piano(mt(mm), 2.6, 0.018), t0 + 0.25 + 0.18 * j)
        for k in range(4):
            mm = mel[(i * 4 + k) % len(mel)]
            if mm and i >= 1: add(piano(mt(mm + 12), 1.8, 0.022), t0 + k * bar / 4 + 0.05)
        t0 += bar; i += 1
    x = X(DUR)[:NS]; n = soft_noise(NS, 300)
    A += n * 0.018   # city air
    def chime(f, d=1.2, g=0.05): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2.01 * f * x)) * np.exp(-x * 3.5) * g
    def whoosh(d, g, up=True):
        n = soft_noise(int(d * SR), 90); x = X(d)[:len(n)]; e = (x / d) ** 2 if up else np.sin(np.pi * x / d)
        return n * e * g
    def thud(g=0.12, f0=90):
        x = X(0.4); return np.sin(2 * np.pi * (f0 - 40 * x) * x) * np.exp(-x * 12) * g
    def pop(f=700, g=0.05): x = X(0.12); return np.sin(2 * np.pi * (f + 900 * x) * x) * np.exp(-x * 30) * g
    def tick(g=0.03): x = X(0.05); return np.sin(2 * np.pi * 2400 * x) * np.exp(-x * 120) * g
    def rumble(d, g):
        n = soft_noise(int(d * SR), 400); x = X(d)[:len(n)]; return n * np.sin(np.pi * x / d) * g
    # shutter rattle
    tt = 0.3
    while tt < 1.0: add(soft_noise(int(0.04 * SR), 8) * 0.05, tt); tt += 0.06
    add(thud(0.12, 70), 1.0); add(chime(660, 1.4, 0.03), 0.05)
    add(whoosh(0.6, 0.15), S1 + 0.3); add(pop(800), S1 + 1.0); add(pop(900), S1 + 1.8); add(pop(1000), S1 + 2.6); add(chime(1318, 1.2, 0.03), S1 + 2.7)
    for k, td in enumerate((S2, S3, S4)):
        add(whoosh(0.35, 0.15, True), td - 0.3); add(chime([880, 784, 587][k], 1.2, 0.035), td)
        for j in range(8): add(tick(0.012), td + 0.4 + j * 0.25)
    add(rumble(2.2, 0.35), S2 + 0.2)
    add(rumble(2.0, 0.4), S5); add(chime(1046, 0.6, 0.02), STOP); add(chime(1318, 0.6, 0.02), STOP + 0.25)
    for j in range(6): add(tick(0.02), DOOR + 0.1 + j * 0.15)
    add(pop(1600, 0.06), HEEL); add(thud(0.08), HEEL + 0.05)
    for j in range(10): add(tick(0.018), S6 + j * 0.3)
    for j in range(int(2.2 * 9 / math.pi)):
        add(thud(0.05, 220), S7 + (j + 0.05) * math.pi / 9); add(tick(0.02), S7 + (j + 0.05) * math.pi / 9)
    add(chime(1568, 1.2, 0.04), S7 + 2.1); add(chime(1046, 1.6, 0.04), S7 + 3.3)
    add(rumble(2.4, 0.28), S8 + 0.8); add(thud(0.05, 60), CAR_STOP)
    add(thud(0.06, 120), S9 + 0.15)
    for j, tb in enumerate([S9 + 4.3, S9 + 5.0, S10 + 0.2, S10 + 0.9]):
        add(thud(0.07, 55), tb); add(thud(0.04, 55), tb + 0.22)
    add(chime(587, 2.2, 0.04), S10); add(chime(880, 2.2, 0.03), S10 + 0.1)
    add(chime(2349, 0.5, 0.03), S10 + 1.3); add(chime(2349, 0.5, 0.02), S10 + 1.45)
    add(chime(1046, 1.6, 0.03), LOGO_T)
    fi_ = int(1.0 * SR); A[:fi_] *= np.linspace(0, 1, fi_)
    fo = int(2.2 * SR); A[-fo:] *= np.linspace(1, 0, fo)
    pk = np.max(np.abs(A)); A = A / pk * (10 ** (-21 / 20))
    st = np.stack([A, np.roll(A, 240)], 1)
    with wave.open(path, "wb") as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        for s in sys.argv[2:]:
            t = float(s); Image.fromarray(frame(int(t * FPS))).save(f"{OUT}/s_{t:05.2f}.png")
        sys.exit()
    if len(sys.argv) > 2 and sys.argv[1] == "part":
        a, b = int(sys.argv[2]), int(sys.argv[3])
        vid = f"{OUT}/part_{a:04d}.mp4"
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
        for fi in range(a, min(b, N)):
            p.stdin.write(frame(fi).tobytes())
        p.stdin.close(); p.wait(); sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == "audio":
        audio(f"{OUT}/music.wav"); sys.exit()
