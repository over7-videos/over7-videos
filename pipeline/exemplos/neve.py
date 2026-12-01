import numpy as np, subprocess, os, sys, math, random, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

# Historinha: colina de neve no crepúsculo — "Bola de neve começa pequena. Só cresce se você rolar."
W, H, FPS = 1080, 1920, 30
DUR = 31.8
N = int(DUR * FPS)
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
OUT = "/home/claude/neve"
os.makedirs(OUT, exist_ok=True)
random.seed(41); np.random.seed(41)

# palette: navy/lilac twilight, snow white-blue, coral-red (Lia), pine green + orange (Beto), ice cyan accents
WHITE = (255, 255, 255)
INK = (18, 22, 58)
ICE = (150, 236, 255)
CORAL = (255, 92, 104)
PINE = (40, 150, 120)
TANGER = (255, 150, 50)
SNOW = (244, 247, 255)
SNOWSH = (186, 198, 240)

# ---------- timeline (vidIQ voiceover lines, voz Roberta) ----------
V = [0.0, 2.273, 4.075, 7.001, 11.128, 14.289, 18.077, 22.282, 26.253, 28.682]
S1, S2, S3, S4, S5, S6, S7, S8, S9 = V[1:]
DAYS = [S5, S5 + 1.26, S5 + 2.52]
RV = 20.35          # reveal "a Lia já tinha isso"
S7B = S7 + 2.05     # "só cresce se você rolar"
IMP = [(0.0, .5), (S1, .3), (S3 + 1.6, .35), (DAYS[0], .4), (DAYS[1], .45), (DAYS[2], .5), (S6, .4), (RV, 1.0), (S7, .6), (S7B, .5), (S8, .5), (S9, .6)]
FLASH = [(DAYS[0], .25), (DAYS[1], .25), (DAYS[2], .3), (RV, .8), (S7, .4), (S9, .45)]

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
def glow(im, color=ICE, r=18):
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

def clamp(x, a=0, b=1): return max(a, min(b, x))
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return x * x * (3 - 2 * x)
def eback(x):
    x = clamp(x); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def prog(t, t0, d): return clamp((t - t0) / d)
def lerp(a, b, p): return a + (b - a) * p

# ---------- background ----------
GROUND = 1300
HZ = 1130
yy = np.arange(H, dtype=np.float32)[:, None]
def grad(stops):
    arr = np.zeros((H, W, 3), np.float32)
    for (y0, c0), (y1, c1) in zip(stops[:-1], stops[1:]):
        k = np.clip((yy - y0) / max(1, y1 - y0), 0, 1)
        seg = (yy[:, 0] >= y0) & (yy[:, 0] < y1)
        col = np.array(c0, np.float32) * (1 - k) + np.array(c1, np.float32) * k
        arr[seg] = col[seg][:, None, :]
    return arr
SKY_N = grad([(0, (10, 14, 52)), (520, (40, 40, 118)), (900, (120, 96, 190)), (HZ, (236, 168, 206)), (H, (236, 168, 206))])
SKY_D = grad([(0, (70, 140, 230)), (600, (130, 190, 245)), (HZ, (230, 240, 255)), (H, (230, 240, 255))])
xx_, yy_ = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
VIG = (1 - 0.5 * np.clip((np.sqrt((xx_ - W / 2) ** 2 + (yy_ - H * 0.47) ** 2) / (H * 0.62) - 0.45) / 0.6, 0, 1))[..., None]
GRAIN = [np.kron(np.random.normal(0, 3.5, (H // 2, W // 2)).astype(np.float32), np.ones((2, 2), np.float32))[..., None] for _ in range(6)]
STARS = [(random.uniform(0, W), random.uniform(40, 900), random.uniform(1.2, 3.2), random.uniform(0, 6.28)) for _ in range(110)]

def mountains_img():
    S = 2; w = W * 2
    im = Image.new("RGBA", (w * S, 420 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rng = random.Random(3)
    x = -100; pts = [(x, 420)]
    peaks = []
    while x < w + 200:
        x += rng.uniform(140, 260); y = rng.uniform(60, 230); pts.append((x, y)); peaks.append((x, y))
        x += rng.uniform(120, 220); pts.append((x, rng.uniform(250, 340)))
    pts.append((w + 200, 420))
    d.polygon([(px * S, py * S) for px, py in pts], fill=(84, 74, 156))
    for px, py in peaks:
        d.polygon([(px * S, py * S), ((px - 60) * S, (py + 70) * S), ((px - 20) * S, (py + 55) * S), ((px + 10) * S, (py + 75) * S), ((px + 55) * S, (py + 62) * S)], fill=(214, 206, 246))
    return im.resize((w, 420), Image.LANCZOS)
MOUNT = mountains_img()

def pine(h, col=(30, 78, 96)):
    S = 2; w = int(h * 0.6)
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle(((w / 2 - 7) * S, (h - 30) * S, (w / 2 + 7) * S, h * S), fill=(70, 50, 60))
    for k in range(3):
        top = h * (0.0 + k * 0.22); bot = h * (0.42 + k * 0.22); hw = w * (0.28 + k * 0.11)
        d.polygon([(w / 2 * S, top * S), ((w / 2 - hw) * S, bot * S), ((w / 2 + hw) * S, bot * S)], fill=col)
        d.polygon([(w / 2 * S, top * S), ((w / 2 - hw * 0.55) * S, (top + (bot - top) * 0.45) * S), ((w / 2 + hw * 0.6) * S, (top + (bot - top) * 0.5) * S)], fill=(236, 240, 255))
    return im.resize((w, h), Image.LANCZOS)
PINES = [pine(220), pine(170, (26, 66, 86)), pine(260, (34, 86, 104)), pine(140, (24, 60, 80))]
PINE_POS = [(random.uniform(0, W * 2), random.choice([0, 1, 2, 3]), random.uniform(-10, 30)) for _ in range(16)]

def hills_img():
    w = W * 2
    im = Image.new("RGBA", (w, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(x, 90 + 50 * math.sin(x / 260) + 30 * math.sin(x / 97)) for x in range(0, w + 20, 20)]
    d.polygon(pts + [(w, 520), (0, 520)], fill=(204, 210, 246))
    return im
HILLS = hills_img()

FLAKES_B = [dict(x=random.uniform(0, W), y=random.uniform(0, H), v=random.uniform(40, 90), s=random.uniform(2, 4), ph=random.uniform(0, 6.28)) for _ in range(90)]
FLAKES_F = [dict(x=random.uniform(0, W), y=random.uniform(0, H), v=random.uniform(110, 200), s=random.uniform(5, 9), ph=random.uniform(0, 6.28)) for _ in range(28)]
SPECK = [(random.uniform(0, W * 2), random.uniform(GROUND - 120, H), random.uniform(2, 5)) for _ in range(90)]

def background(t, fi, pan=0.0, day=0.0, darken=0.0, moon=True):
    if day > 0.01: sky = SKY_N * (1 - day) + SKY_D * day
    else: sky = SKY_N
    arr = sky * VIG + GRAIN[fi % 6]
    if darken: arr = arr * (1 - darken)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    na = 1 - day
    for x, y, s, ph in STARS:
        a = int(255 * na * (0.45 + 0.55 * math.sin(t * 2.2 + ph) ** 2))
        if a > 10: d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 255, 255, a))
    if moon:
        mx, my = 860 - pan * 0.02, 780
        for r, a in [(190, 22), (140, 34), (105, 50)]:
            d.ellipse((mx - r, my - r, mx + r, my + r), fill=(255, 240, 220, int(a * (1 - 0.6 * day))))
        d.ellipse((mx - 78, my - 78, mx + 78, my + 78), fill=(255, 246, 226, 255))
        d.ellipse((mx - 40, my - 30, mx - 14, my - 4), fill=(236, 224, 210, 255)); d.ellipse((mx + 12, my + 14, mx + 34, my + 36), fill=(236, 224, 210, 255))
    ox = -(pan * 0.12) % W
    im.alpha_composite(MOUNT, (int(ox - W), HZ - 330))
    oh = -(pan * 0.35) % W
    hy = HZ - 70
    im.alpha_composite(HILLS, (int(oh - W), hy))
    for px, k, dy in PINE_POS:
        x = (px - pan * 0.35) % (W * 2) - W / 2
        p = PINES[k]
        im.alpha_composite(p, (int(x - p.width / 2), int(hy + 110 + dy - p.height)))
    # front snow field
    d = ImageDraw.Draw(im, "RGBA")
    gy0 = GROUND - 150
    pts = [(x, gy0 + 20 * math.sin((x + pan * 0.7) / 180)) for x in range(0, W + 20, 20)]
    d.polygon(pts + [(W, H), (0, H)], fill=SNOW)
    sh_ = Image.new("RGBA", (W, H - gy0), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh_)
    for k in range(6):
        ds.rectangle((0, 140 + k * 70, W, H), fill=(150, 165, 225, 20 + k * 12))
    if day < 0.99:
        ds.rectangle((0, 0, W, 130), fill=(150, 120, 210, int(18 * (1 - day))))
    im.alpha_composite(sh_.filter(ImageFilter.GaussianBlur(30)), (0, gy0))
    d = ImageDraw.Draw(im, "RGBA")
    for x, y, r in SPECK:
        xx = (x - pan) % (W + 40) - 20
        d.ellipse((xx - r * 1.6, y - r * .5, xx + r * 1.6, y + r * .5), fill=(180, 192, 236, 160))
    # tint for daylight overlay on snow (warmer at night)
    for p in FLAKES_B:
        y = (p["y"] + p["v"] * t) % H; x = (p["x"] + 20 * math.sin(t * .8 + p["ph"]) - pan * 0.2) % W; s = p["s"]
        d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 255, 255, 170))
    return im

def snow_fg(L, t, pan=0.0):
    d = ImageDraw.Draw(L, "RGBA")
    for p in FLAKES_F:
        y = (p["y"] + p["v"] * t) % H; x = (p["x"] + 40 * math.sin(t * .6 + p["ph"]) - pan * 0.6) % W; s = p["s"]
        d.ellipse((x - s - 3, y - s - 3, x + s + 3, y + s + 3), fill=(255, 255, 255, 50))
        d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 255, 255, 220))

# ---------- characters ----------
def person(coat, pants, skin, hair, hat, pom, scarf, mitt, pony=False, expr="smile", armL=(10, 10), armR=(-10, -10), walk=0.0,
           lean=0.0, bob=0.0, blink=False, look=0.0, scale=1.0, flip=False, t=0.0, snowpile=0.0, lookup=0.0):
    S = 2
    CW, CH = 360, 520
    im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def P(x, y): return (x * S, y * S)
    OY = 40
    hip = (180, 330 + OY - bob)
    lr = math.radians(lean)
    neck = (hip[0] + math.sin(lr) * 110, hip[1] - math.cos(lr) * 110)
    segs = []; dots = []
    for side, ph in ((-1, walk), (1, -walk if walk else 0)):
        a = math.radians(30 * math.sin(ph)) if walk else 0
        knee = (hip[0] + side * 12 + math.sin(a) * 72, hip[1] + math.cos(a) * 72)
        kb = math.radians(30 * math.sin(ph) - 26 * max(0, math.cos(ph))) if walk else 0
        foot = (knee[0] + math.sin(kb) * 70, min(470 + OY, knee[1] + math.cos(kb) * 70))
        segs.append(((hip[0] + side * 12, hip[1]), knee, 32, pants)); segs.append((knee, foot, 30, pants))
        dots.append((foot[0] + 12, foot[1] - 2, 23, 14, (92, 56, 52)))
    segs.append((hip, neck, 84, coat))
    sh = (neck[0], neck[1] + 20)
    arms = {}
    for side, (a1, a2) in ((-1, armL), (1, armR)):
        r1 = math.radians(a1); r2 = math.radians(a1 + a2)
        el = (sh[0] + side * 26 + math.sin(r1) * 66, sh[1] + math.cos(r1) * 66)
        hd = (el[0] + math.sin(r2) * 62, el[1] + math.cos(r2) * 62)
        segs.append(((sh[0] + side * 26, sh[1]), el, 30, coat)); segs.append((el, hd, 28, coat))
        dots.append((hd[0], hd[1], 18, 18, mitt)); arms[side] = hd
    hx, hy = neck[0] + math.sin(lr) * 52, neck[1] - math.cos(lr) * 52 - 8
    R = 54
    if pony:
        bx, by = hx - R * 0.85, hy - R * 0.1
        pts = [(bx - 46 * q - 6 * math.sin(t * 3 + q * 3), by + 70 * q) for q in np.linspace(0, 1, 6)]
        for p1, p2 in zip(pts[:-1], pts[1:]): d.line([P(*p1), P(*p2)], fill=INK, width=36 * S)
        for p1, p2 in zip(pts[:-1], pts[1:]): d.line([P(*p1), P(*p2)], fill=hair, width=24 * S)
        for p in pts: d.ellipse(((p[0] - 12) * S, (p[1] - 12) * S, (p[0] + 12) * S, (p[1] + 12) * S), fill=hair)
    for p1, p2, w, c in segs:
        d.line([P(*p1), P(*p2)], fill=INK, width=(w + 12) * S)
        for p in (p1, p2):
            r = (w + 12) / 2 * S; d.ellipse((p[0] * S - r, p[1] * S - r, p[0] * S + r, p[1] * S + r), fill=INK)
    for x, y, rx, ry, c in dots:
        d.ellipse(((x - rx - 6) * S, (y - ry - 6) * S, (x + rx + 6) * S, (y + ry + 6) * S), fill=INK)
    for p1, p2, w, c in segs:
        d.line([P(*p1), P(*p2)], fill=c, width=w * S)
        for p in (p1, p2):
            r = w / 2 * S; d.ellipse((p[0] * S - r, p[1] * S - r, p[0] * S + r, p[1] * S + r), fill=c)
    for x, y, rx, ry, c in dots:
        d.ellipse(((x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S), fill=c)
    # coat zipper + pockets
    d.line([P(neck[0] + math.sin(lr) * 10, neck[1] + 30), P(hip[0] + math.sin(lr) * 4, hip[1] - 6)], fill=(255, 255, 255, 110), width=5 * S)
    # head
    d.ellipse(((hx - R - 6) * S, (hy - R - 6) * S, (hx + R + 6) * S, (hy + R + 6) * S), fill=INK)
    d.ellipse(((hx - R) * S, (hy - R) * S, (hx + R) * S, (hy + R) * S), fill=skin)
    # beanie
    d.chord(((hx - R - 4) * S, (hy - R - 10) * S, (hx + R + 4) * S, (hy + R * 0.5) * S), 180, 360, fill=INK)
    d.chord(((hx - R + 2) * S, (hy - R - 4) * S, (hx + R - 2) * S, (hy + R * 0.38) * S), 180, 360, fill=hat)
    for k in range(-2, 3):
        d.line([P(hx + k * 18, hy - R + 4 + abs(k) * 4), P(hx + k * 20, hy - 14)], fill=(0, 0, 0, 40), width=4 * S)
    d.rounded_rectangle(((hx - R - 6) * S, (hy - 22) * S, (hx + R + 6) * S, (hy - 2) * S), 9 * S, fill=pom, outline=INK, width=4 * S)
    pr = 20
    d.ellipse(((hx - pr - 4) * S, (hy - R - 34 - 4) * S, (hx + pr + 4) * S, (hy - R + 6 - 4 + 4) * S), fill=INK)
    d.ellipse(((hx - pr) * S, (hy - R - 34) * S, (hx + pr) * S, (hy - R + 6) * S), fill=pom)
    if snowpile > 0.02:
        sw = 42 + 34 * snowpile; shh = 16 + 26 * snowpile
        top = hy - R - 2
        d.ellipse(((hx - sw - 4) * S, (top - shh - 4) * S, (hx + sw + 4) * S, (top + shh * 0.5 + 4) * S), fill=INK)
        d.ellipse(((hx - sw) * S, (top - shh) * S, (hx + sw) * S, (top + shh * 0.5) * S), fill=SNOW)
        d.ellipse(((hx - sw * 0.5) * S, (top - shh * 0.85) * S, (hx + sw * 0.1) * S, (top - shh * 0.45) * S), fill=WHITE)
    # face
    ex = hx + 12 + look * 8; ey = hy + 10 - lookup * 6
    for dx in (-20, 20):
        cx = ex + dx
        if expr == "laugh" or blink:
            d.arc(((cx - 11) * S, (ey - 8) * S, (cx + 11) * S, (ey + 10) * S), 200, 340, fill=INK, width=5 * S)
        elif expr == "shock":
            d.ellipse(((cx - 13) * S, (ey - 15) * S, (cx + 13) * S, (ey + 15) * S), fill=WHITE, outline=INK, width=4 * S)
            d.ellipse(((cx - 5) * S, (ey - 5) * S, (cx + 5) * S, (ey + 5) * S), fill=INK)
        else:
            d.ellipse(((cx - 8) * S, (ey - 11 - lookup * 2) * S, (cx + 8) * S, (ey + 11 - lookup * 2) * S), fill=INK)
            d.ellipse(((cx - 1) * S, (ey - 8 - lookup * 3) * S, (cx + 4) * S, (ey - 3 - lookup * 3) * S), fill=WHITE)
            if expr == "bored":
                d.rectangle(((cx - 12) * S, (ey - 16) * S, (cx + 12) * S, (ey - 2) * S), fill=skin)
                d.line([((cx - 12) * S, (ey - 2) * S), ((cx + 12) * S, (ey - 2) * S)], fill=INK, width=5 * S)
    if expr == "determined":
        for dx in (-20, 20):
            cx = ex + dx; inner = -dx / abs(dx)
            d.line([((cx - 12) * S, (ey - 22 - 4 * inner) * S), ((cx + 12) * S, (ey - 22 + 4 * inner) * S)], fill=INK, width=6 * S)
    mx, my = ex, hy + 34
    if expr in ("smile", "determined"):
        d.arc(((mx - 16) * S, (my - 12) * S, (mx + 16) * S, (my + 8) * S), 20, 160, fill=INK, width=5 * S)
    elif expr == "laugh":
        d.chord(((mx - 20) * S, (my - 14) * S, (mx + 20) * S, (my + 18) * S), 0, 180, fill=(140, 30, 50), outline=INK, width=4 * S)
    elif expr == "shock":
        d.ellipse(((mx - 11) * S, (my - 8) * S, (mx + 11) * S, (my + 18) * S), fill=(140, 30, 50), outline=INK, width=4 * S)
    elif expr == "bored":
        d.line([((mx - 12) * S, (my + 2) * S), ((mx + 12) * S, (my - 2) * S)], fill=INK, width=5 * S)
    for dx in (-34, 34):
        d.ellipse(((ex + dx - 12) * S, (hy + 20) * S, (ex + dx + 12) * S, (hy + 32) * S), fill=(255, 100, 130, 130))
    # scarf (on top of neck)
    sx0, sy0 = neck[0], neck[1] + 6
    d.rounded_rectangle(((sx0 - 44) * S, (sy0 - 16) * S, (sx0 + 44) * S, (sy0 + 16) * S), 14 * S, fill=scarf, outline=INK, width=5 * S)
    tail = [(sx0 + 18, sy0 + 8), (sx0 + 40 + 6 * math.sin(t * 5), sy0 + 70), (sx0 + 14 + 6 * math.sin(t * 5), sy0 + 76), (sx0 + 2, sy0 + 10)]
    d.polygon([P(*p) for p in tail], fill=scarf, outline=INK, width=5 * S)
    d.line([P(sx0 - 30, sy0), P(sx0 + 30, sy0)], fill=(255, 255, 255, 110), width=4 * S)
    out = im.resize((int(CW * scale), int(CH * scale)), Image.LANCZOS)
    hands = {k: (v[0] * scale, v[1] * scale) for k, v in arms.items()}
    if flip:
        out = ImageOps.mirror(out)
        hands = {k: (CW * scale - v[0], v[1]) for k, v in hands.items()}
    return out, hands, (CW * scale, CH * scale)

def shadow(L, x, y, w, a=70):
    sh = Image.new("RGBA", (int(w * 2) + 40, 60), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((20, 15, int(w * 2) + 20, 45), fill=(80, 80, 160, a))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    L.alpha_composite(sh, (int(x - sh.width / 2), int(y - 30)))

LIA = dict(coat=CORAL, pants=(48, 50, 110), skin=(176, 116, 84), hair=(40, 24, 30), hat=WHITE, pom=CORAL, scarf=ICE, mitt=ICE, pony=True)
BETO = dict(coat=PINE, pants=(70, 58, 120), skin=(248, 206, 172), hair=(120, 70, 40), hat=TANGER, pom=(255, 220, 80), scarf=(255, 220, 80), mitt=TANGER)
SC = 1.12

def place(L, cfg, fx, fy, shadow_a=70, **kw):
    sc = kw.pop("scale", SC)
    im, hands, (cw, ch) = person(**cfg, scale=sc, **kw)
    shadow(L, fx, fy, 70 * sc, shadow_a)
    oy = fy - (470 + 40) * sc
    L.alpha_composite(im, (int(fx - cw / 2), int(oy)))
    return {k: (fx - cw / 2 + v[0], oy + v[1]) for k, v in hands.items()}

# ---------- props ----------
def snowball(r, ang=0.0, glowing=False):
    S = 2; pad = 14
    sz = int(2 * r + 2 * pad)
    im = Image.new("RGBA", (sz * S, sz * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = sz / 2
    ow = max(4, min(9, r * 0.06))
    d.ellipse(((c - r - ow) * S, (c - r - ow) * S, (c + r + ow) * S, (c + r + ow) * S), fill=INK)
    d.ellipse(((c - r) * S, (c - r) * S, (c + r) * S, (c + r) * S), fill=SNOWSH)
    d.ellipse(((c - r) * S, (c - r) * S, (c + r * 0.82) * S, (c + r * 0.8) * S), fill=SNOW)
    d.ellipse(((c - r * 0.62) * S, (c - r * 0.7) * S, (c - r * 0.18) * S, (c - r * 0.36) * S), fill=WHITE)
    # lumps that rotate (show rolling)
    rng = random.Random(9)
    for k in range(7):
        a = ang + k * 0.9 + rng.uniform(0, .4); rr = r * rng.uniform(0.35, 0.8); lr = max(3, r * rng.uniform(0.05, 0.1))
        x = c + math.cos(a) * rr; y = c + math.sin(a) * rr
        d.arc(((x - lr) * S, (y - lr * 0.7) * S, (x + lr) * S, (y + lr * 0.7) * S), 20, 160, fill=(150, 166, 226), width=max(2, int(lr * 0.35)) * S)
    out = im.resize((sz, sz), Image.LANCZOS)
    if glowing:
        g = glow(out, ICE, max(10, int(r * 0.12)))
        base = Image.new("RGBA", g.size, (0, 0, 0, 0)); base.alpha_composite(g)
        base.alpha_composite(out, ((g.width - sz) // 2, (g.height - sz) // 2)); return base
    return out

def draw_ball(L, cx, cy, r, ang, glowing=False):
    put(L, snowball(r, ang, glowing), cx, cy)

def snowman():
    w, h = 760, 1080
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    base = h - 20
    rb, rm, rh = 215, 150, 100
    cb = (w / 2, base - rb); cm = (w / 2 + 6, base - 2 * rb - rm + 34); ch = (w / 2 - 4, cm[1] - rm - rh + 26)
    d = ImageDraw.Draw(im)
    # stick arms behind
    for sgn in (-1, 1):
        x0 = cm[0] + sgn * rm * 0.8; y0 = cm[1] - 20
        x1 = x0 + sgn * 210; y1 = y0 - 150 if sgn > 0 else y0 - 40
        d.line((x0, y0, x1, y1), fill=INK, width=24); d.line((x0, y0, x1, y1), fill=(120, 76, 56), width=14)
        mx_, my_ = (x0 * .35 + x1 * .65), (y0 * .35 + y1 * .65)
        d.line((mx_, my_, mx_ + sgn * 40, my_ - 60), fill=INK, width=18); d.line((mx_, my_, mx_ + sgn * 40, my_ - 60), fill=(120, 76, 56), width=10)
    for (cx, cy), r, a in ((cb, rb, 0.3), (cm, rm, 1.4), (ch, rh, 2.2)):
        b = snowball(r, a); im.alpha_composite(b, (int(cx - b.width / 2), int(cy - b.height / 2)))
    d = ImageDraw.Draw(im)
    for k in range(3):
        y = cm[1] - 70 + k * 60; d.ellipse((cm[0] - 15, y - 15, cm[0] + 15, y + 15), fill=INK)
    # face
    for dx in (-34, 30):
        d.ellipse((ch[0] + dx - 14, ch[1] - 30, ch[0] + dx + 14, ch[1] - 2), fill=INK)
        d.ellipse((ch[0] + dx - 6, ch[1] - 26, ch[0] + dx, ch[1] - 20), fill=WHITE)
    d.polygon([(ch[0] - 6, ch[1] + 4), (ch[0] + 90, ch[1] + 22), (ch[0] - 6, ch[1] + 28)], fill=TANGER, outline=INK, width=5)
    for k in range(5):
        a = math.radians(30 + k * 30); d.ellipse((ch[0] + math.cos(a) * 52 - 7 - 0, ch[1] + 22 + math.sin(a) * 20 - 7, ch[0] + math.cos(a) * 52 + 7, ch[1] + 22 + math.sin(a) * 20 + 7), fill=INK)
    # big scarf
    sy = cm[1] - rm + 14
    d.rounded_rectangle((cm[0] - 120, sy - 26, cm[0] + 120, sy + 26), 22, fill=CORAL, outline=INK, width=7)
    d.polygon([(cm[0] + 50, sy + 10), (cm[0] + 100, sy + 150), (cm[0] + 40, sy + 160), (cm[0] + 20, sy + 14)], fill=CORAL, outline=INK, width=7)
    for k in range(4): d.line((cm[0] - 100 + k * 60, sy - 22, cm[0] - 80 + k * 60, sy + 22), fill=(255, 255, 255, 140), width=8)
    # beanie
    d.chord((ch[0] - rh - 6, ch[1] - rh - 30, ch[0] + rh + 6, ch[1] + 10), 180, 360, fill=INK)
    d.chord((ch[0] - rh + 2, ch[1] - rh - 22, ch[0] + rh - 2, ch[1] + 2), 180, 360, fill=ICE)
    d.rounded_rectangle((ch[0] - rh - 10, ch[1] - 42, ch[0] + rh + 10, ch[1] - 14), 12, fill=CORAL, outline=INK, width=6)
    d.ellipse((ch[0] - 30, ch[1] - rh - 66, ch[0] + 30, ch[1] - rh - 6), fill=WHITE, outline=INK, width=6)
    return im
SNOWMAN = snowman()

def rrect(w, h, rad, fill, outline=None, width=0):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), rad, fill=fill, outline=outline, width=width)
    return im

def coeffs(pa, pb):
    A = []
    for p1, p2 in zip(pa, pb):
        A.append([p1[0], p1[1], 1, 0, 0, 0, -p2[0] * p1[0], -p2[0] * p1[1]])
        A.append([0, 0, 0, p1[0], p1[1], 1, -p2[1] * p1[0], -p2[1] * p1[1]])
    return np.linalg.solve(np.array(A, float), np.array(pb, float).reshape(8)).tolist()

def rot3d(im, ay, ax=0.0, f=1400):
    w, h = im.size
    cyr, syr = math.cos(math.radians(ay)), math.sin(math.radians(ay))
    sxr = math.sin(math.radians(ax))
    pts = []
    for (x, y) in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]:
        X = x * cyr; Z = x * syr + y * sxr
        s = f / (f + Z); pts.append((X * s, y * s))
    minx = min(p[0] for p in pts); miny = min(p[1] for p in pts)
    maxx = max(p[0] for p in pts); maxy = max(p[1] for p in pts)
    dst = [(p[0] - minx, p[1] - miny) for p in pts]
    return im.transform((int(maxx - minx) + 2, int(maxy - miny) + 2), Image.PERSPECTIVE, coeffs(dst, [(0, 0), (w, 0), (w, h), (0, h)]), Image.BICUBIC)

def bubble(text_lines, w=620, tail="right", think=False, size=48):
    lines = [T(s, size, INK, "ExtraBold", stroke=0) for s in text_lines]
    h = sum(l.height for l in lines) + 60
    im = Image.new("RGBA", (w, h + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, w - 4, h), 46, fill=WHITE, outline=INK, width=7)
    tx = w - 140 if tail == "right" else 140
    if think:
        for k, (dx, dy, r) in enumerate([(0, 26, 18), (24, 58, 11)]):
            x = tx + (dx if tail == "right" else -dx)
            d.ellipse((x - r, h + dy - r, x + r, h + dy + r), fill=WHITE, outline=INK, width=6)
    else:
        sg = 1 if tail == "right" else -1
        d.polygon([(tx - 30, h - 6), (tx + sg * 50, h + 60), (tx + 30 * 0, h - 6)], fill=WHITE)
        d.line([(tx - 30, h - 3), (tx + sg * 50, h + 60), (tx, h - 3)], fill=INK, width=7)
    y = 30
    for l in lines:
        im.alpha_composite(l, (w // 2 - l.width // 2, y)); y += l.height
    return im
BUB_WAIT = bubble(["Ainda não tá", "perfeita..."], 520, "right", think=True)
BUB_ACHEI = bubble(["ACHEI A NEVE", "PERFEITA!"], 600, "right", size=56)

def pill(text, fill=CORAL, tc=WHITE, size=52, outline=INK):
    t = T(text, size, tc, "Black", stroke=0)
    im = rrect(t.width + 80, t.height + 40, (t.height + 40) // 2, fill + (255,), outline=outline, width=7)
    im.alpha_composite(t, (40, 20)); return im

LOGO = Image.open("/home/claude/over7-videos/pipeline/OVER7_foto_perfil.png").convert("RGBA").resize((600, 600), Image.LANCZOS)
m = Image.new("L", LOGO.size, 0); ImageDraw.Draw(m).ellipse((40, 40, 560, 560), fill=255)
LOGO.putalpha(m.filter(ImageFilter.GaussianBlur(30)))

def zoomed(img, z, cx, cy):
    if abs(z - 1) < 1e-3: return img
    cx = clamp(cx, W / 2 / z, W - W / 2 / z); cy = clamp(cy, H / 2 / z, H - H / 2 / z)
    return img.transform((W, H), Image.AFFINE, (1 / z, 0, cx - W / 2 / z, 0, 1 / z, cy - H / 2 / z), Image.BICUBIC)

def push_pose(t, run=True):
    return dict(expr="determined", armL=(62, 14), armR=(72, 10), walk=t * 9 if run else 0, lean=24, bob=abs(math.sin(t * 9)) * 6 if run else 0)

# ---------- scenes ----------
def scene_hill(t, fi, Lt):
    pan = 0.0; day = 0.0
    z, zc = 1.0, (W / 2, H / 2)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < S3:
        z = 1.0 + 0.03 * t / S3
        if t >= S2:
            z = 1.03 + 0.25 * eio(prog(t, S2, 0.9)); zc = (780, 1000)
        bg = background(t, fi, 0)
        # Lia (left) idle / waving ; Beto (right) arms crossed looking at the sky
        wave_ = S1 <= t < S2
        place(L, LIA, 300, GROUND, expr="smile", armL=(10, 10), armR=(-170 + 20 * math.sin(t * 10), -20) if wave_ else (-10, -10),
              bob=3 * math.sin(t * 3), look=0.5, t=t, blink=(1.6 < t < 1.73))
        tap = abs(math.sin(t * 6)) * 4 if t >= S2 else 0
        place(L, BETO, 800, GROUND, expr="bored" if t >= S2 else "smile", armL=(30, 105), armR=(30, 105), bob=tap, flip=True, t=t,
              lookup=1.0 if t >= S2 else 0.0, blink=(3.1 < t < 3.23))
    elif t < S4:
        # close-up: Lia holds a tiny snowball
        lt = t - S3
        bg = background(t, fi, 0)
        place(L, BETO, 800, GROUND, expr="bored", armL=(30, 105), armR=(30, 105), flip=True, t=t, lookup=1.0)
        hands = place(L, LIA, 330, GROUND, expr="smile", armL=(70, 40), armR=(75, 35), look=1.0, t=t, blink=(9.9 < t < 10.03))
        hx = (hands[1][0] + hands[-1][0]) / 2 + 6; hy = (hands[1][1] + hands[-1][1]) / 2 - 22
        r = 26 * eback(prog(lt, 0.15, 0.5))
        if r > 2: draw_ball(L, hx, hy, r, lt * 0.5, glowing=lt > 1.6)
        z = 1.0 + 0.85 * eio(prog(lt, 0, 0.8)) + 0.05 * lt / 4; zc = (380, 1010)
    elif t < S5:
        # rolling: world pans, ball grows a little
        lt = t - S4
        pan = lt * 230
        bg = background(t, fi, pan)
        hands = place(L, LIA, 300, GROUND, t=t, **push_pose(t))
        r = lerp(34, 70, eio(lt / (S5 - S4)))
        cx = max(hands[1][0], hands[-1][0]) + r - 8
        # trail behind
        d = ImageDraw.Draw(L, "RGBA")
        d.rounded_rectangle((-40, GROUND - 14, cx, GROUND + 12), 12, fill=(196, 208, 248, 230))
        draw_ball(L, cx, GROUND - r + 4, r, pan / r)
        hands = place(L, LIA, 300, GROUND, shadow_a=0, t=t, **push_pose(t))  # redraw hero over trail
        z = 1.12; zc = (520, 1100)
    elif t < S6:
        # time-lapse: day counter
        k = 0 if t < DAYS[1] else (1 if t < DAYS[2] else 2)
        lt = t - DAYS[k]
        day = 0.5 + 0.5 * math.sin((t - S5) * 2 * math.pi * 1.6 - math.pi / 2)
        pan = (t - S5) * 300
        bg = background(t, fi, pan, day=day * 0.85)
        R0 = [60, 115, 175, 235]
        r = lerp(R0[k], R0[k + 1], eo(prog(lt, 0, 0.5)))
        lx = 160
        hands = place(L, LIA, lx, GROUND, t=t, **push_pose(t))
        cx = max(hands[1][0], hands[-1][0]) + r - 10
        d = ImageDraw.Draw(L, "RGBA")
        d.rounded_rectangle((-40, GROUND - 16, cx, GROUND + 14), 14, fill=(196, 208, 248, 230))
        draw_ball(L, cx, GROUND - r + 6, r, pan / r)
        place(L, LIA, lx, GROUND, shadow_a=0, t=t, **push_pose(t))
        place(L, BETO, 965, GROUND - 10, scale=0.9, expr="bored", armL=(30, 105), armR=(30, 105), flip=True, t=t, lookup=1.0,
              snowpile=[0.35, 0.7, 1.15][k] * eo(prog(lt, 0, .4)) + [0, 0.35, 0.7][k])
    else:
        lt = t - S6
        bg = background(t, fi, 0)
        found = t < RV
        # giant snowman + Lia
        if not found:
            shadow(L, 400, GROUND + 6, 230, 90)
            put(L, SNOWMAN, 400, GROUND - SNOWMAN.height / 2 + 14)
        if t >= RV:
            place(L, LIA, 110, GROUND + 20, expr="laugh", armL=(10, 10), armR=(-160 + 18 * math.sin(t * 9), -20), t=t)
        if found:
            jump = abs(math.sin(lt * 7)) * 30 * (1 - prog(lt, 1.2, .4))
            place(L, BETO, 860, GROUND, expr="laugh", armL=(-150, -10), armR=(-160, -20), bob=jump, flip=True, t=t, snowpile=1.85 * (1 - prog(lt, 0, .35)))
        else:
            place(L, BETO, 880, GROUND, expr="shock", armL=(-30, -120), armR=(-40, -110), lean=-8, t=t, look=-0.2)
        if found:
            z = 1.38; zc = (880, 1020)
        else:
            q = eo(prog(t, RV, 0.5)); z = lerp(1.38, 1.0, q); zc = (lerp(880, W / 2, q), lerp(1020, H / 2, q))
    bg.alpha_composite(L)
    F_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); snow_fg(F_, t, pan); bg.alpha_composite(F_)
    bg = zoomed(bg, z, *zc)

    # ---- titles (screen space) ----
    if t < S1:
        e = eo(prog(t, 0, .3))
        t1 = T("ESPERANDO A", 112, WHITE, "Black", 11)
        t2 = T("HORA PERFEITA?", 122, ICE, "Black", 12)
        put(Lt, glow(t2, CORAL, 22), W / 2, 560, 1, 0.6)
        put(Lt, t1, W / 2, 420, 1.0 + 0.05 * (1 - e))
        put(Lt, t2, W / 2, 560, 1.0 + 0.07 * (1 - e))
    if S1 <= t < S2:
        lt = t - S1
        put(Lt, pill("LIA", CORAL, WHITE, 64), 300, 620, eback(prog(lt, 0.0, .35)), eo(prog(lt, 0, .12)), rot=-4)
        put(Lt, pill("BETO", PINE, WHITE, 64), 800, 620, eback(prog(lt, 0.35, .35)), eo(prog(lt, .35, .12)), rot=4)
    if S2 + 0.6 <= t < S3:
        lt = t - (S2 + 0.6)
        put(Lt, BUB_WAIT, 470, 560, eback(prog(lt, 0, .35)), eo(prog(lt, 0, .15)), rot=1.5 * math.sin(t * 3))
    if S3 <= t < S4:
        lt = t - S3
        for (a, b, txt, col) in [(0.05, 1.6, "UMA BOLINHA.", WHITE), (1.6, 2.5, "PEQUENA.", ICE), (2.5, 9, "QUASE RIDÍCULA.", ICE)]:
            if a <= lt < b:
                q = lt - a
                im = T(txt, 120, col, "Black", 12)
                put(Lt, im, W / 2, 470, 1.3 - .3 * eo(prog(q, 0, .2)), eo(prog(q, 0, .12)))
        if lt > 1.6:
            put(Lt, pill("3 cm", WHITE, INK, 46), 720, 760, eback(prog(lt, 1.6, .3)), eo(prog(lt, 1.6, .1)), rot=6)
    if S4 <= t < S5:
        lt = t - S4
        a1 = T("UM POUQUINHO", 112, WHITE, "Black", 11)
        a2 = T("TODO DIA.", 150, ICE, "Black", 13)
        put(Lt, a1, W / 2, 420, 1.2 - .2 * eo(prog(lt, 0.1, .2)), eo(prog(lt, .1, .12)))
        put(Lt, glow(a2, CORAL, 22), W / 2, 580, 1, .6 * eo(prog(lt, 1.0, .2)))
        put(Lt, a2, W / 2, 580, 1.3 - .3 * eo(prog(lt, 1.0, .2)), eo(prog(lt, 1.0, .12)))
    if S5 <= t < S6:
        k = 0 if t < DAYS[1] else (1 if t < DAYS[2] else 2)
        lt = t - DAYS[k]
        p = pill(f"DIA {[10, 30, 90][k]}", [ICE, TANGER, CORAL][k], INK if k == 0 else WHITE, 96)
        put(Lt, p, W / 2, 480, eback(prog(lt, 0, .3)), eo(prog(lt, 0, .1)), rot=[-4, 3, -2][k])
    if S6 + 0.1 <= t < RV - 0.05:
        lt = t - (S6 + 0.1)
        put(Lt, BUB_ACHEI, 600, 540, eback(prog(lt, 0, .35)), eo(prog(lt, 0, .12)), rot=-2 + 2 * math.sin(t * 4))
    if RV + 0.15 <= t < S7:
        lt = t - (RV + 0.15)
        p = pill("A LIA JÁ TINHA ISSO!", INK, ICE, 64, outline=ICE)
        put(Lt, p, W / 2, 1420, 1.25 - .25 * eo(prog(lt, 0, .2)), eo(prog(lt, 0, .12)))
    return bg

def scene_phrase(t, fi, Lt):
    lt = t - S7
    bg = background(t, fi, 600 + lt * 30, darken=0.15)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    r = 250 + 10 * math.sin(lt * 2)
    cy = 900
    d = ImageDraw.Draw(L, "RGBA")
    for k in range(3):
        rr = r + 40 + k * 50 + 20 * math.sin(lt * 2 + k)
        d.ellipse((W / 2 - rr, cy - rr, W / 2 + rr, cy + rr), outline=(160, 236, 255, 70 - k * 20), width=5)
    draw_ball(L, W / 2, cy, r, lt * 0.8, glowing=True)
    for k in range(14):
        a = k / 14 * 6.283 + lt * 0.6; rr = r + 90 + 25 * math.sin(lt * 3 + k)
        x, y = W / 2 + math.cos(a) * rr, cy + math.sin(a) * rr * 0.9
        s = 5 + 3 * math.sin(lt * 4 + k)
        d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 255, 255, 200))
    bg.alpha_composite(L)
    F_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); snow_fg(F_, t); bg.alpha_composite(F_)
    a1 = T("BOLA DE NEVE", 124, WHITE, "Black", 12)
    a2 = T("COMEÇA PEQUENA.", 108, ICE, "Black", 12)
    put(Lt, a1, W / 2, 400, 1.25 - .25 * eo(prog(lt, .05, .2)), eo(prog(lt, .05, .12)))
    put(Lt, glow(a2, CORAL, 22), W / 2, 530, 1, .6 * eo(prog(lt, .7, .2)))
    put(Lt, a2, W / 2, 530, 1.25 - .25 * eo(prog(lt, .7, .2)), eo(prog(lt, .7, .12)))
    b1 = T("SÓ CRESCE SE", 96, WHITE, "Black", 11)
    b2 = T("VOCÊ ROLAR.", 118, CORAL, "Black", 12, sfill=INK)
    q = S7B - S7
    put(Lt, b1, W / 2, 1270, 1.25 - .25 * eo(prog(lt, q, .2)), eo(prog(lt, q, .12)))
    put(Lt, glow(b2, WHITE, 18), W / 2, 1385, 1, .35 * eo(prog(lt, q + .4, .2)))
    put(Lt, b2, W / 2, 1385, 1.25 - .25 * eo(prog(lt, q + .4, .2)), eo(prog(lt, q + .4, .12)))
    return bg

SMALLBALL = snowball(70, 0.4)
def scene_card(t, fi, Lt):
    lt = t - S8
    bg = background(t, fi, 800 + lt * 30, darken=0.3)
    F_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); snow_fg(F_, t); bg.alpha_composite(F_)
    ay = (1 - eo(prog(lt, 0, .8))) * 80 + 10 * math.sin(lt * 2.2)
    card = rrect(700, 600, 60, (248, 250, 255, 255), outline=INK, width=10)
    cc = Image.new("RGBA", card.size, (0, 0, 0, 0)); cc.alpha_composite(card)
    cc.alpha_composite(SMALLBALL, (350 - SMALLBALL.width // 2, 170 - SMALLBALL.height // 2))
    l1 = T("COMEÇA HOJE.", 78, INK, "Black", 0); l2 = T("COM O QUE VOCÊ TEM.", 46, CORAL, "Black", 0)
    cc.alpha_composite(l1, (350 - l1.width // 2, 320)); cc.alpha_composite(l2, (350 - l2.width // 2, 440))
    c3 = rot3d(cc, ay, 5)
    put(Lt, glow(card, ICE, 40), W / 2, 800, 1.02, .5 * eo(prog(lt, .2, .4)))
    put(Lt, c3, W / 2, 800, 0.95 + 0.05 * eback(prog(lt, 0, .5)), eo(prog(lt, 0, .2)))
    return bg

def scene_end(t, fi, Lt):
    lt = t - S9
    bg = background(t, fi, 1000, darken=0.4)
    F_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); snow_fg(F_, t); bg.alpha_composite(F_)
    s1 = T("SEGUE", 190, WHITE, "Black", 12); s2 = T("PRA MAIS", 150, ICE, "Black", 12)
    fade = 1 - eo(prog(lt, 1.15, .2))
    put(Lt, s1, W / 2, 780, 1.3 - .3 * eo(prog(lt, 0, .2)), eo(prog(lt, 0, .15)) * fade)
    put(Lt, s2, W / 2, 970, 1.3 - .3 * eo(prog(lt, .2, .2)), eo(prog(lt, .2, .15)) * fade)
    if lt > 1.3:
        l2 = lt - 1.3
        put(Lt, LOGO, W / 2, 820, 0.85 * eback(prog(l2, 0, .5)), eo(prog(l2, 0, .2)))
        h = T("@over7oficial", 64, WHITE, "ExtraBold", 8)
        put(Lt, h, W / 2, 1180, 1, eo(prog(l2, .3, .3)))
    return bg

CAPS = [(S1 + 0.05, S2 - 0.05, "Olha a Lia e o Beto."),
        (S2 + 0.05, S3 - 0.05, "O Beto esperava a neve perfeita."),
        (S4 + 0.05, S5 - 0.05, "E começou a rolar."),
        ]
def captions(L, t):
    for c in CAPS:
        t0, t1, s = c[:3]; cy = c[3] if len(c) > 3 else 1420
        if t0 <= t < t1:
            lt = t - t0
            tx = T(s, 58, WHITE, "Black", 0)
            im = rrect(tx.width + 70, tx.height + 34, (tx.height + 34) // 2, INK + (215,))
            im.alpha_composite(tx, (35, 17))
            put(L, im, W / 2, cy, 0.85 + 0.15 * eback(lt / .2), eo(lt / .1) * (1 - prog(t, t1 - 0.08, 0.08)))

BURSTP = [(RV, 400, 700, math.cos(a) * sp, math.sin(a) * sp, random.uniform(3, 8), random.choice([ICE, WHITE, CORAL, (255, 220, 80)]))
          for a, sp in [(random.uniform(0, 6.283), random.uniform(400, 1500)) for _ in range(130)]]
def particles_fg(L, t):
    d = ImageDraw.Draw(L, "RGBA")
    for t0, x0, y0, vx, vy, s, c in BURSTP:
        dt = t - t0
        if 0 <= dt < 1.4:
            dmp = (1 - math.exp(-dt * 3)) / 3
            x = x0 + vx * dmp; y = y0 + vy * dmp + 120 * dt * dt
            d.ellipse((x - s, y - s, x + s, y + s), fill=c + (int(255 * (1 - dt / 1.4)),))
    for t0, s in IMP:
        dt = t - t0
        if s >= .6 and 0 <= dt < 1.0:
            rr = 80 + dt * 900; a = int(150 * s * (1 - dt))
            cx, cy = (400, 700) if t0 == RV else (W / 2, 900)
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(200, 240, 255, a), width=5)

def compose(t, fi):
    Lt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < S7: img = scene_hill(t, fi, Lt)
    elif t < S8: img = scene_phrase(t, fi, Lt)
    elif t < S9: img = scene_card(t, fi, Lt)
    else: img = scene_end(t, fi, Lt)
    img.alpha_composite(Lt)
    return img

def frame(fi, nocap=False):
    t = fi / FPS
    img = compose(t, fi)
    # iris transition into the phrase scene
    if S7 <= t < S7 + 0.45:
        p = eio((t - S7) / 0.45)
        prev = compose(S7 - 0.01, fi)
        m = Image.new("L", (W, H), 0); rr = p * 1200
        ImageDraw.Draw(m).ellipse((W / 2 - rr, 900 - rr, W / 2 + rr, 900 + rr), fill=255)
        prev.paste(img, (0, 0), m); img = prev
        ImageDraw.Draw(img, "RGBA").ellipse((W / 2 - rr, 900 - rr, W / 2 + rr, 900 + rr), outline=(200, 240, 255, 200), width=10)
    FG = Image.new("RGBA", (W, H), (0, 0, 0, 0)); particles_fg(FG, t); img.alpha_composite(FG)
    z = 1.0 + 0.025 * ((t % 5) / 5)
    sx = sy = 0.0; ca = 0.0
    for t0, s in IMP:
        dt = t - t0
        if 0 <= dt < 0.6:
            e = math.exp(-dt * 9)
            z += 0.05 * s * e; sx += 12 * s * e * math.sin(dt * 90); sy += 9 * s * e * math.cos(dt * 77); ca += 7 * s * e
    cx, cy = W / 2 + sx, H / 2 + sy
    img = img.transform((W, H), Image.AFFINE, (1 / z, 0, cx - W / 2 / z, 0, 1 / z, cy - H / 2 / z), Image.BILINEAR)
    if not nocap:
        C = Image.new("RGBA", (W, H), (0, 0, 0, 0)); captions(C, t); img.alpha_composite(C)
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

# ---------- audio: music box / celesta + warm pad + soft wind, no beat ----------
def audio(path):
    SR = 44100; NS = int(SR * DUR); A = np.zeros(NS, np.float32); R = np.random.default_rng(11)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < NS: e = min(NS, i + len(sig)); A[i:e] += g * sig[:e - i]
    def mt(m): return 440 * 2 ** ((m - 69) / 12)
    def celesta(f, d=2.2, g=0.05):
        x = X(d); env = np.exp(-x * 2.4) * np.clip(x / 0.004, 0, 1)
        s = np.sin(2 * np.pi * f * x) + 0.35 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x * 6) + 0.12 * np.sin(2 * np.pi * 4.01 * f * x) * np.exp(-x * 9)
        return s * env * g
    def piano(f, d=3.0, g=0.06):
        x = X(d); env = np.exp(-x * 1.3) * np.clip(x / 0.008, 0, 1)
        s = np.sin(2 * np.pi * f * x) + 0.4 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x * 3) + 0.15 * np.sin(2 * np.pi * 3 * f * x) * np.exp(-x * 4)
        return s * env * g
    def pad(fs, d, g=0.03):
        x = X(d); env = np.clip(x / 1.6, 0, 1) * np.clip((d - x) / 1.6, 0, 1)
        s = sum(np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * f * 1.003 * x) + 0.3 * np.sin(2 * np.pi * f * 0.997 * x) for f in fs)
        return s * env * g
    def soft_noise(n, k=60):
        z = R.normal(0, 1, n).astype(np.float32); c = np.cumsum(np.concatenate([np.zeros(k), z])); return (c[k:] - c[:-k]) / k
    # D major: Dmaj7 - Bm9 - Gmaj7 - A6sus ; slow 3/4 waltz feel, no drums
    chords = [[50, 57, 61, 64, 66], [47, 54, 57, 61, 62], [43, 50, 54, 57, 59], [45, 52, 54, 57, 62]]
    bar = 3.0
    mel = [78, 76, 74, None, 73, 74, 76, None, 71, 73, 74, 76, 78, None, 81, 76]
    t0 = 0.1; i = 0
    while t0 < DUR - 0.8:
        ch = chords[i % 4]
        add(pad([mt(m) for m in ch[1:4]], bar + 1.6, 0.011), t0)
        add(piano(mt(ch[0]), 3.2, 0.06), t0)
        add(piano(mt(ch[1]), 2.4, 0.028), t0 + bar / 3)
        add(piano(mt(ch[2]), 2.4, 0.026), t0 + 2 * bar / 3)
        for k in range(4):
            m = mel[(i * 4 + k) % len(mel)]
            if m and i >= 1: add(celesta(mt(m), 1.8, 0.03), t0 + k * bar / 4 + 0.03)
        t0 += bar; i += 1
    x = X(DUR)[:NS]; n = soft_noise(NS, 220)
    A += n * (0.3 + 0.7 * (0.5 + 0.5 * np.sin(2 * np.pi * x / 7.0))) * 0.05   # soft winter wind
    def chime(f, d=1.4, g=0.08): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2.01 * f * x)) * np.exp(-x * 3.5) * g
    def whoosh(d, g, up=True):
        n = soft_noise(int(d * SR), 90); x = X(d)[:len(n)]; e = (x / d) ** 2 if up else np.sin(np.pi * x / d)
        return n * e * g
    def crunch(g=0.08):
        n = R.normal(0, 1, int(0.09 * SR)).astype(np.float32); x = X(0.09)[:len(n)]
        return np.diff(np.concatenate([[0], n])) * np.exp(-x * 40) * g
    def pop(f=700, g=0.06): x = X(0.12); return np.sin(2 * np.pi * (f + 900 * x) * x) * np.exp(-x * 30) * g
    def bells(t0, g=0.012):
        for k in range(6):
            add(chime(2600 + R.uniform(-150, 150), 0.25, g), t0 + k * 0.045 + R.uniform(0, .02))
    add(whoosh(1.0, 0.3, False), 0.0); add(chime(1175, 1.2, 0.04), 0.12); bells(0.2)
    add(pop(800), S1 + 0.02); add(pop(950), S1 + 0.37)
    add(chime(660, 1.0, 0.02), S2 + 0.6); add(chime(880, 1.0, 0.015), S2 + 0.75)
    add(chime(1568, 0.8, 0.03), S3 + 0.15); add(pop(1200, 0.04), S3 + 1.6)
    tt = S4
    while tt < S6:
        add(crunch(0.06), tt); tt += 0.35
    for k, td in enumerate(DAYS):
        add(whoosh(0.4, 0.2, True), td - 0.35); add(chime([880, 988, 1175][k], 1.0, 0.04), td)
    add(chime(1318, 0.6, 0.03), S6 + 0.1); bells(S6 + 0.15, 0.014)
    add(whoosh(1.0, 0.4), RV - 0.9)
    add(chime(1046, 2.0, 0.07), RV); add(chime(1318, 2.0, 0.05), RV + 0.08); add(chime(1568, 2.0, 0.04), RV + 0.16)
    for k in range(6): add(chime(2093 + 170 * k, 0.6, 0.014), RV + 0.3 + k * 0.1)
    add(whoosh(0.5, 0.22), S7 - 0.4); add(chime(784, 1.5, 0.05), S7); add(chime(988, 1.2, 0.04), S7B)
    add(chime(880, 1.2, 0.04), S8); add(chime(1175, 2.2, 0.06), S9 + 1.3); bells(S9 + 1.35, 0.012)
    fi_ = int(1.2 * SR); A[:fi_] *= np.linspace(0, 1, fi_)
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
