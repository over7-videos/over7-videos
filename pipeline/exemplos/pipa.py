import numpy as np, subprocess, os, sys, math, random, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

# Historinha: pipa na praia ao pôr do sol — "A pipa sobe CONTRA o vento."
W, H, FPS = 1080, 1920, 30
DUR = 31.6
N = int(DUR * FPS)
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
OUT = "/home/claude/pipa"
os.makedirs(OUT, exist_ok=True)
random.seed(23); np.random.seed(23)

# palette: indigo/magenta/orange sunset, turquoise sea, sand, lemon kite
WHITE = (255, 255, 255)
INK = (34, 14, 56)          # outline / text stroke (deep violet)
LEMON = (255, 222, 60)
TURQ = (40, 210, 214)
MAGENTA = (240, 70, 150)
ORANGE = (255, 140, 60)
SAND = (246, 206, 150)

# ---------- timeline (synced to vidIQ voiceover lines, voz Roberta) ----------
V = [0.0, 1.802, 3.291, 9.404, 10.893, 13.009, 16.64, 18.207, 22.805, 26.514, 28.709]
S2 = V[2]     # run with the wind / falls
TRY = [3.6, 5.4, 7.2]
CAIU = V[3]
S3 = V[4]     # friend mocks
S4 = V[5]     # turn into the wind
TURN = S4 + 1.5
S5 = V[6]     # run into the wind
LIFT = S5 + 0.7
BURST = V[7]  # kite pops high
S6 = V[8]     # phrase
S6B = S6 + 2.2
S7 = V[9]     # closing card (no selling)
S8 = V[10]    # segue / logo
IMP = [(0.0, .5), (TRY[0] + 1.1, .35), (TRY[1] + 1.1, .4), (TRY[2] + 1.1, .45), (CAIU, .6), (TURN, .5), (BURST, 1.0), (S6, .6), (S6B, .6), (S7, .6), (S8, .7)]
FLASH = [(S4, .35), (BURST, .8), (S6, .45), (S8, .5)]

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
def glow(im, color=LEMON, r=18):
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

# ---------- background (tall: 600px extra sky above for tilt-up) ----------
EXTRA = 600
TH = H + EXTRA
HORIZON = 980 + EXTRA     # sea starts (world y + EXTRA)
SANDY = 1180 + EXTRA
yy = np.arange(TH, dtype=np.float32)[:, None]
def build_bg():
    arr = np.zeros((TH, W, 3), np.float32)
    stops = [(0, (14, 8, 40)), (EXTRA + 100, (52, 24, 96)), (EXTRA + 560, (196, 64, 140)), (HORIZON - 40, (255, 150, 90)), (HORIZON, (255, 196, 120))]
    for (y0, c0), (y1, c1) in zip(stops[:-1], stops[1:]):
        k = np.clip((yy - y0) / max(1, y1 - y0), 0, 1)
        seg = (yy >= y0) & (yy < y1)
        col = np.array(c0, np.float32) * (1 - k) + np.array(c1, np.float32) * k
        arr[seg[:, 0]] = col[seg[:, 0]][:, None, :]
    # sea
    k = np.clip((yy - HORIZON) / (SANDY - HORIZON), 0, 1)
    sea = np.array((70, 120, 170), np.float32) * (1 - k) + np.array((30, 190, 200), np.float32) * k
    m = (yy[:, 0] >= HORIZON) & (yy[:, 0] < SANDY)
    arr[m] = sea[m][:, None, :]
    # sand
    k = np.clip((yy - SANDY) / (TH - SANDY), 0, 1)
    sand = np.array((250, 214, 160), np.float32) * (1 - k) + np.array((214, 150, 110), np.float32) * k
    m = yy[:, 0] >= SANDY
    arr[m] = sand[m][:, None, :]
    return arr
BG = build_bg()
xx_, yy_ = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
VIG = (1 - 0.5 * np.clip((np.sqrt((xx_ - W / 2) ** 2 + (yy_ - H * 0.47) ** 2) / (H * 0.62) - 0.45) / 0.6, 0, 1))[..., None]
GRAIN = [np.kron(np.random.normal(0, 4.0, (H // 2, W // 2)).astype(np.float32), np.ones((2, 2), np.float32))[..., None] for _ in range(6)]

# clouds
def cloud_img(w, h, col, seed):
    rng = random.Random(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for _ in range(9):
        r = rng.uniform(h * 0.25, h * 0.45); x = rng.uniform(r, w - r); y = h * 0.62 - rng.uniform(0, h * 0.25)
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    d.rounded_rectangle((int(w * 0.08), int(h * 0.45), int(w * 0.92), int(h * 0.72)), int(h * 0.13), fill=col)
    d.rectangle((0, int(h * 0.72), w, h), fill=(0, 0, 0, 0))
    return im.filter(ImageFilter.GaussianBlur(5))
CLOUDS = [(cloud_img(420, 160, (255, 170, 190, 150), 1), 120, 380, 6), (cloud_img(520, 190, (230, 120, 180, 120), 2), 700, 160, 4),
          (cloud_img(360, 140, (255, 200, 170, 160), 3), 820, 760, 9), (cloud_img(460, 170, (200, 110, 190, 120), 4), 300, 820, 7)]

ISLAND = Image.new("RGBA", (W + 400, 160), (0, 0, 0, 0))
_d = ImageDraw.Draw(ISLAND)
_d.polygon([(60, 160), (220, 70), (330, 100), (470, 40), (640, 160)], fill=(110, 50, 110, 255))
_d.polygon([(900, 160), (1040, 96), (1180, 120), (1300, 160)], fill=(130, 60, 120, 255))

def palm_img():
    S = 2; w, h = 420, 900
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(200 + 60 * math.sin(i / 20 * 1.4) ** 2 * (i / 20), 880 - i * 34) for i in range(21)]
    for i in range(20):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        wd = 46 - i * 1.2
        d.line([(x0 * S, y0 * S), (x1 * S, y1 * S)], fill=INK, width=int((wd + 10) * S))
    for i in range(20):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        wd = 46 - i * 1.2
        d.line([(x0 * S, y0 * S), (x1 * S, y1 * S)], fill=(150, 90, 70) if i % 2 else (170, 106, 80), width=int(wd * S))
    tx, ty = pts[-1]
    for a in (-2.6, -2.0, -1.2, -0.4, 0.3, 0.9):
        ex, ey = tx + math.cos(a) * 200, ty + math.sin(a) * 120 + 90
        mx, my = tx + math.cos(a) * 110, ty + math.sin(a) * 90 - 30
        d.polygon([(tx * S, ty * S), (mx * S, (my - 22) * S), (ex * S, ey * S), (mx * S, (my + 18) * S)], fill=(40, 120, 90), outline=INK, width=6 * S)
    for k in range(3):
        d.ellipse(((tx - 30 + k * 22) * S, (ty + 4) * S, (tx - 6 + k * 22) * S, (ty + 28) * S), fill=(110, 70, 40), outline=INK, width=4 * S)
    return im.resize((w, h), Image.LANCZOS)
PALM = palm_img()

# wind streaks (blow right -> left)
WIND = [dict(x=random.uniform(0, W + 600), y=random.uniform(150, 1500), v=random.uniform(900, 1700), l=random.uniform(90, 260),
             a=random.uniform(.25, .7), ph=random.uniform(0, 6.28)) for _ in range(46)]
SPARK = [(random.uniform(0, W), random.uniform(HORIZON + 8, SANDY - 10), random.uniform(10, 40), random.uniform(0, 6.28)) for _ in range(60)]
DUST = [dict(x=random.uniform(0, W), y=random.uniform(0, H), vy=random.uniform(-25, -6), s=random.uniform(1.5, 3.5), a=random.uniform(.2, .6), ph=random.uniform(0, 6.28)) for _ in range(80)]

def wind_strength(t):
    if t < S2: return 0.6
    if t < S3: return 0.8
    if t < S4: return 0.45
    if t < S6: return 1.0
    if t < S7: return 0.9
    return 0.35

def background(t, fi, tilt=0.0, pan=0.0, darken=0.0):
    """tilt: px the camera has risen (world moves down). pan: horizontal world offset (px)."""
    y0 = int(EXTRA - tilt)
    arr = BG[y0:y0 + H] * VIG + GRAIN[fi % 6]
    if darken: arr = arr * (1 - darken)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    oy = tilt  # world->screen y offset
    # sun (sinks slowly)
    sx, sy = 700, 900 + t * 2 + oy
    for r, a in [(260, 30), (190, 45), (140, 70)]:
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(255, 210, 140, a))
    d.ellipse((sx - 110, sy - 110, sx + 110, sy + 110), fill=(255, 236, 170, 255))
    for c, cx, cy, sp in CLOUDS:
        x = (cx - t * sp - pan * 0.05) % (W + 600) - 300
        im.alpha_composite(c, (int(x - c.width / 2), int(cy + oy * 0.85 - c.height / 2)))
    hz = HORIZON - EXTRA + oy
    # islands + sea cover the sun bottom
    im.alpha_composite(ISLAND, (int(-200 - pan * 0.08), int(hz - 150)))
    seaim = Image.fromarray(np.clip(BG[HORIZON:SANDY] * (1 - darken), 0, 255).astype(np.uint8)).convert("RGBA")
    im.alpha_composite(seaim, (0, int(hz)))
    d = ImageDraw.Draw(im, "RGBA")
    # sun reflection + sparkles
    for k in range(10):
        yk = hz + 10 + k * 18; wk = 120 - k * 8 + 20 * math.sin(t * 3 + k)
        d.rounded_rectangle((sx - wk, yk, sx + wk, yk + 6), 3, fill=(255, 220, 160, 150 - k * 10))
    for x, y, l, ph in SPARK:
        xx = (x - pan * 0.25) % W
        a = int(120 + 100 * math.sin(t * 3 + ph))
        d.line((xx, y - EXTRA + oy, xx + l, y - EXTRA + oy), fill=(220, 255, 255, a), width=3)
    sy0 = SANDY - EXTRA + oy
    # foam line
    wv = [(x, sy0 - 6 + 8 * math.sin(x / 70 + t * 2)) for x in range(0, W + 20, 20)]
    d.line(wv, fill=(255, 255, 255, 220), width=10)
    # sand speckles (move with pan)
    rng = random.Random(7)
    for _ in range(70):
        x = (rng.uniform(0, W * 2) - pan) % (W + 40) - 20; y = rng.uniform(sy0 + 30, sy0 + 760)
        r = rng.uniform(2, 5)
        d.ellipse((x - r, y - r * .6, x + r, y + r * .6), fill=(200, 140, 100, 150))
    # dust
    for p in DUST:
        y = (p["y"] + p["vy"] * t) % H; x = p["x"] + 10 * math.sin(t * .7 + p["ph"])
        a = int(255 * p["a"] * (0.6 + 0.4 * math.sin(t * 2 + p["ph"]))); s = p["s"]
        d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 230, 210, a))
    return im

def wind(L, t, strength):
    d = ImageDraw.Draw(L, "RGBA")
    for w_ in WIND:
        x = (w_["x"] - w_["v"] * t * (0.5 + 0.5 * strength)) % (W + 600) - 300
        y = w_["y"] + 14 * math.sin(t * 2 + w_["ph"])
        a = int(200 * w_["a"] * strength)
        if a < 6: continue
        l = w_["l"] * (0.6 + 0.6 * strength)
        pts = [(x + k * l / 6, y + 6 * math.sin(k * 0.9 + t * 6 + w_["ph"])) for k in range(7)]
        d.line(pts, fill=(255, 255, 255, a), width=4)

# ---------- character ----------
def person(shirt, pants, skin, hair, expr="smile", armL=(10, 10), armR=(-10, -10), walk=0.0, lean=0.0, bob=0.0,
           hairstyle="pony", blink=False, look=0.0, scale=1.0, flip=False, windhair=0.0, shades=False, t=0.0):
    """1x canvas 360x480, feet at (180, 470). angles in degrees, 0 = down, positive = forward (+x). flip = faces left."""
    S = 2
    CW, CH = 360, 480
    im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def P(x, y): return (x * S, y * S)
    hip = (180, 330 - bob)
    lr = math.radians(lean)
    neck = (hip[0] + math.sin(lr) * 110, hip[1] - math.cos(lr) * 110)
    segs = []; dots = []
    for side, ph in ((-1, walk), (1, -walk if walk else 0)):
        a = math.radians(30 * math.sin(ph)) if walk else 0
        knee = (hip[0] + side * 10 + math.sin(a) * 72, hip[1] + math.cos(a) * 72)
        kb = math.radians(30 * math.sin(ph) - 26 * max(0, math.cos(ph))) if walk else 0
        foot = (knee[0] + math.sin(kb) * 70, min(470, knee[1] + math.cos(kb) * 70))
        segs.append(((hip[0] + side * 10, hip[1]), knee, 30, pants)); segs.append((knee, foot, 28, skin))
        dots.append((foot[0] + 10, foot[1] - 4, 19, 11, (255, 255, 255)))
    segs.append((hip, neck, 70, shirt))
    sh = (neck[0], neck[1] + 18)
    arms = {}
    for side, (a1, a2) in ((-1, armL), (1, armR)):
        r1 = math.radians(a1); r2 = math.radians(a1 + a2)
        el = (sh[0] + side * 22 + math.sin(r1) * 66, sh[1] + math.cos(r1) * 66)
        hd = (el[0] + math.sin(r2) * 62, el[1] + math.cos(r2) * 62)
        segs.append(((sh[0] + side * 22, sh[1]), el, 26, shirt)); segs.append((el, hd, 24, skin))
        dots.append((hd[0], hd[1], 15, 15, skin)); arms[side] = hd
    hx, hy = neck[0] + math.sin(lr) * 50, neck[1] - math.cos(lr) * 50 - 8
    R = 52
    # ponytail behind (drawn first)
    if hairstyle == "pony":
        bx, by = hx - R * 0.8, hy - R * 0.5
        pts = []
        for k in range(6):
            q = k / 5
            pts.append((bx - 70 * q * (0.6 + 0.6 * windhair), by + 60 * q * (1 - 0.7 * windhair) + 10 * math.sin(t * 14 + k) * windhair))
        for p1, p2 in zip(pts[:-1], pts[1:]):
            d.line([P(*p1), P(*p2)], fill=INK, width=34 * S)
        for p1, p2 in zip(pts[:-1], pts[1:]):
            d.line([P(*p1), P(*p2)], fill=hair, width=22 * S)
        for p in pts:
            d.ellipse(((p[0] - 11) * S, (p[1] - 11) * S, (p[0] + 11) * S, (p[1] + 11) * S), fill=hair)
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
    # shirt stripe detail
    d.line([P(hip[0] - 30, hip[1] - 40), P(hip[0] + 30, hip[1] - 40)], fill=(255, 255, 255, 120), width=8 * S)
    d.ellipse(((hx - R - 6) * S, (hy - R - 6) * S, (hx + R + 6) * S, (hy + R + 6) * S), fill=INK)
    d.ellipse(((hx - R) * S, (hy - R) * S, (hx + R) * S, (hy + R) * S), fill=skin)
    if hairstyle == "pony":
        d.chord(((hx - R) * S, (hy - R - 4) * S, (hx + R) * S, (hy + R * 0.55) * S), 170, 330, fill=hair)
        d.ellipse(((hx - R - 6) * S, (hy - R * 0.8) * S, (hx - R + 24) * S, (hy - R * 0.2) * S), fill=MAGENTA, outline=INK, width=4 * S)
    elif hairstyle == "cap":
        d.chord(((hx - R - 2) * S, (hy - R - 6) * S, (hx + R + 2) * S, (hy + R * 0.4) * S), 180, 360, fill=hair)
        d.rounded_rectangle(((hx - 10) * S, (hy - 22) * S, (hx + R + 34) * S, (hy - 8) * S), 7 * S, fill=hair, outline=INK, width=4 * S)
    ex = hx + 10 + look * 8; ey = hy + 4
    if shades and expr != "shock":
        d.rounded_rectangle(((ex - 36) * S, (ey - 14) * S, (ex - 4) * S, (ey + 10) * S), 8 * S, fill=INK)
        d.rounded_rectangle(((ex + 4) * S, (ey - 14) * S, (ex + 36) * S, (ey + 10) * S), 8 * S, fill=INK)
        d.line([((ex - 4) * S, (ey - 6) * S), ((ex + 4) * S, (ey - 6) * S)], fill=INK, width=4 * S)
        d.line([((ex - 28) * S, (ey - 8) * S), ((ex - 18) * S, (ey - 8) * S)], fill=(255, 255, 255, 160), width=3 * S)
    else:
        for dx in (-20, 20):
            cx = ex + dx
            if expr == "laugh" or blink:
                d.arc(((cx - 11) * S, (ey - 8) * S, (cx + 11) * S, (ey + 10) * S), 200, 340, fill=INK, width=5 * S)
            elif expr == "shock":
                d.ellipse(((cx - 12) * S, (ey - 14) * S, (cx + 12) * S, (ey + 14) * S), fill=WHITE, outline=INK, width=4 * S)
                d.ellipse(((cx - 5) * S, (ey - 5) * S, (cx + 5) * S, (ey + 5) * S), fill=INK)
            else:
                d.ellipse(((cx - 8) * S, (ey - 11) * S, (cx + 8) * S, (ey + 11) * S), fill=INK)
                d.ellipse(((cx - 1) * S, (ey - 8) * S, (cx + 4) * S, (ey - 3) * S), fill=WHITE)
    if expr in ("determined", "sad"):
        k = 1 if expr == "determined" else -1
        for dx in (-20, 20):
            cx = ex + dx; inner = -dx / abs(dx)
            d.line([((cx - 12) * S, (ey - 22 - k * 4 * inner) * S), ((cx + 12) * S, (ey - 22 + k * 4 * inner) * S)], fill=INK, width=6 * S)
    mx, my = ex, hy + 30
    if expr in ("smile", "determined"):
        d.arc(((mx - 16) * S, (my - 12) * S, (mx + 16) * S, (my + 8) * S), 20, 160, fill=INK, width=5 * S)
    elif expr == "laugh":
        d.chord(((mx - 20) * S, (my - 14) * S, (mx + 20) * S, (my + 18) * S), 0, 180, fill=(120, 30, 40), outline=INK, width=4 * S)
    elif expr == "shock":
        d.ellipse(((mx - 10) * S, (my - 8) * S, (mx + 10) * S, (my + 16) * S), fill=(120, 30, 40), outline=INK, width=4 * S)
    elif expr == "sad":
        d.arc(((mx - 14) * S, (my) * S, (mx + 14) * S, (my + 18) * S), 200, 340, fill=INK, width=5 * S)
    for dx in (-34, 34):
        d.ellipse(((ex + dx - 10) * S, (hy + 16) * S, (ex + dx + 10) * S, (hy + 26) * S), fill=(255, 110, 130, 90))
    out = im.resize((int(CW * scale), int(CH * scale)), Image.LANCZOS)
    hands = {k: (v[0] * scale, v[1] * scale) for k, v in arms.items()}
    if flip:
        out = ImageOps.mirror(out)
        hands = {k: (CW * scale - v[0], v[1]) for k, v in hands.items()}
    return out, hands, (CW * scale, CH * scale)

def shadow(L, x, y, w, a=80):
    sh = Image.new("RGBA", (int(w * 2) + 40, 60), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((20, 15, int(w * 2) + 20, 45), fill=(90, 30, 60, a))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    L.alpha_composite(sh, (int(x - sh.width / 2), int(y - 30)))

HERO = dict(shirt=TURQ, pants=(80, 50, 140), skin=(196, 136, 98), hair=(36, 22, 30), hairstyle="pony")
FRIEND = dict(shirt=ORANGE, pants=(40, 80, 130), skin=(246, 204, 170), hair=MAGENTA, hairstyle="cap", shades=True)
SC = 1.15

def place(L, cfg, fx, fy, shadow_a=80, **kw):
    sc = kw.pop("scale", SC)
    im, hands, (cw, ch) = person(**cfg, scale=sc, **kw)
    shadow(L, fx, fy, 70 * sc, shadow_a)
    L.alpha_composite(im, (int(fx - cw / 2), int(fy - ch + 10 * sc)))
    ox, oy = fx - cw / 2, fy - ch + 10 * sc
    return {k: (ox + v[0], oy + v[1]) for k, v in hands.items()}

# ---------- props ----------
def kite_img(sz=200):
    S = 2; w, h = sz, int(sz * 1.3)
    im = Image.new("RGBA", ((w + 30) * S, (h + 30) * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, top, bot, mid = (w + 30) / 2, 15, h + 15, 15 + h * 0.36
    L_, R_ = 15, w + 15
    pts = {"t": (cx, top), "l": (L_, mid), "r": (R_, mid), "b": (cx, bot), "c": (cx, mid)}
    def Pp(k): return (pts[k][0] * S, pts[k][1] * S)
    d.polygon([Pp("t"), Pp("r"), Pp("b"), Pp("l")], fill=INK)
    sh = 0.86
    def inner(k): return (cx + (pts[k][0] - cx) * sh, mid + (pts[k][1] - mid) * sh)
    def Pi(k): x, y = inner(k); return (x * S, y * S)
    d.polygon([Pi("t"), Pi("r"), Pp("c")], fill=LEMON)
    d.polygon([Pi("t"), Pi("l"), Pp("c")], fill=MAGENTA)
    d.polygon([Pi("b"), Pi("r"), Pp("c")], fill=TURQ)
    d.polygon([Pi("b"), Pi("l"), Pp("c")], fill=LEMON)
    d.line([Pp("t"), Pp("b")], fill=INK, width=6 * S); d.line([Pp("l"), Pp("r")], fill=INK, width=6 * S)
    return im.resize((w + 30, h + 30), Image.LANCZOS)
KITE = kite_img(200)
KITEBIG = kite_img(300)

def draw_kite(L, x, y, t, s=1.0, rot=0.0, tail_dir=(1.0, 0.6), a=1.0, glowing=False):
    """x,y = kite centre. tail streams toward tail_dir (downwind)."""
    d = ImageDraw.Draw(L, "RGBA")
    kh = KITE.height * s
    dd = (KITE.height - 30) * s * 0.5 - 4 * s
    bx, by = x + math.sin(math.radians(rot)) * dd, y + math.cos(math.radians(rot)) * dd
    pts = []
    for k in range(14):
        q = k / 13
        pts.append((bx + tail_dir[0] * 330 * s * q + 22 * s * math.sin(t * 7 + k * 0.8) * q,
                    by + tail_dir[1] * 330 * s * q + 22 * s * math.cos(t * 6 + k * 0.7) * q))
    d.line(pts, fill=INK + (int(255 * a),), width=max(2, int(8 * s)))
    d.line(pts, fill=(255, 255, 255, int(230 * a)), width=max(1, int(4 * s)))
    for k in (3, 6, 9, 12):
        px, py = pts[k]; r = 15 * s
        col = [MAGENTA, TURQ, LEMON, ORANGE][k // 3 - 1]
        d.polygon([(px - r, py - r * 0.6), (px, py), (px - r, py + r * 0.6)], fill=col + (int(255 * a),), outline=INK)
        d.polygon([(px + r, py - r * 0.6), (px, py), (px + r, py + r * 0.6)], fill=col + (int(255 * a),), outline=INK)
    if glowing:
        put(L, glow(KITE, LEMON, 24), x, y, s, 0.75 * a, rot=rot)
    put(L, KITE, x, y, s, a, rot=rot)

def line_to(L, p0, p1, sag=60, a=255):
    d = ImageDraw.Draw(L, "RGBA")
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + sag
    pts = [((1 - q) ** 2 * p0[0] + 2 * (1 - q) * q * mx + q * q * p1[0], (1 - q) ** 2 * p0[1] + 2 * (1 - q) * q * my + q * q * p1[1]) for q in np.linspace(0, 1, 30)]
    d.line(pts, fill=(255, 255, 255, a), width=3)

def umbrella(L, x, ground, t):
    d = ImageDraw.Draw(L, "RGBA")
    top = ground - 560
    d.line((x, ground, x - 30, top), fill=INK, width=16); d.line((x, ground, x - 30, top), fill=(240, 240, 240), width=8)
    cx, cy = x - 30, top + 20; R = 270
    wob = 4 * math.sin(t * 5)
    for i in range(8):
        a0 = 180 + i * 22.5; a1 = a0 + 22.5
        col = MAGENTA if i % 2 == 0 else (255, 246, 236)
        d.pieslice((cx - R, cy - 120 + wob, cx + R, cy + 120 + wob), a0, a1, fill=col, outline=INK, width=6)
    d.ellipse((cx - 14, cy - 140 + wob, cx + 14, cy - 112 + wob), fill=LEMON, outline=INK, width=4)

def phone_img():
    im = Image.new("RGBA", (60, 96), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, 57, 93), 12, fill=INK); d.rounded_rectangle((9, 12, 50, 80), 6, fill=(120, 220, 255))
    return im
PHONE = phone_img()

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

def bubble(text_lines, w=600):
    lines = [T(s, 48, INK, "ExtraBold", stroke=0) for s in text_lines]
    h = sum(l.height for l in lines) + 60
    im = Image.new("RGBA", (w, h + 50), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, w - 4, h), 40, fill=WHITE, outline=INK, width=7)
    d.polygon([(w - 170, h - 6), (w - 100, h + 44), (w - 115, h - 6)], fill=WHITE, outline=INK)
    d.line([(w - 170, h - 4), (w - 100, h + 44), (w - 115, h - 4)], fill=INK, width=7)
    d.rectangle((w - 166, h - 12, w - 119, h - 2), fill=WHITE)
    y = 30
    for l in lines:
        im.alpha_composite(l, (w // 2 - l.width // 2, y)); y += l.height
    return im
BUB = bubble(["Desiste!", "O vento tá contra."])

def pill(text, fill=MAGENTA, tc=WHITE, size=52):
    t = T(text, size, tc, "Black", stroke=0)
    im = rrect(t.width + 80, t.height + 40, (t.height + 40) // 2, fill + (255,), outline=INK, width=7)
    im.alpha_composite(t, (40, 20)); return im

LOGO = Image.open("/home/claude/over7-videos/pipeline/OVER7_foto_perfil.png").convert("RGBA").resize((600, 600), Image.LANCZOS)
m = Image.new("L", LOGO.size, 0); ImageDraw.Draw(m).ellipse((40, 40, 560, 560), fill=255)
LOGO.putalpha(m.filter(ImageFilter.GaussianBlur(30)))

GROUND = 1330  # feet line (screen, tilt 0)

# ---------- scenes ----------
def scene_beach(t, fi, Lt):
    """S1..S5: returns composed image (bg + world) ; texts on Lt (screen space)."""
    tilt = 0.0; pan = 0.0
    if t < S2:
        pan = 0
    elif t < S3:
        pan = -(t - S2) * 260           # running left -> world moves right
    elif t < S5:
        pan = -(S3 - S2) * 260
    else:
        pan = -(S3 - S2) * 260
    if t >= LIFT:
        tilt = 520 * eio(prog(t, LIFT + 0.2, 1.6))
    bg = background(t, fi, tilt, pan)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gy = GROUND + tilt
    # palm (parallax foreground-ish)
    px = (1200 - pan * 0.9) % (W + 700) - 300
    L.alpha_composite(PALM, (int(px - 200), int(gy + 40 - PALM.height)))
    ws = wind_strength(t)
    if t < S2:
        # hook: hero holds kite against chest, hair in the wind
        hands = place(L, HERO, 470, gy, expr="smile", armL=(60, 70), armR=(70, 60), lean=-4, bob=3 * math.sin(t * 3),
                      windhair=0.8, look=0.6, t=t, blink=(1.7 < t < 1.83))
        kx, ky = (hands[1][0] + hands[-1][0]) / 2 + 70, (hands[1][1] + hands[-1][1]) / 2 - 40
        draw_kite(L, kx, ky, t, 1.0, rot=-12 + 4 * math.sin(t * 4), tail_dir=(-0.9, 0.5))
    elif t < S4:
        lt = t - S2
        hx_ = 520
        running = t < CAIU
        if running:
            hands = place(L, HERO, hx_, gy, expr="smile" if lt < 2 else "determined", armL=(-30, 0), armR=(-120, -20), walk=t * 11,
                          lean=10, bob=abs(math.sin(t * 11)) * 10, flip=True, windhair=0.3, t=t)
        else:
            hands = place(L, HERO, hx_, gy, expr="sad", armL=(-10, 10), armR=(-40, 30), lean=4, bob=0, flip=True, windhair=0.3, t=t)
        hand = hands[1]
        # kite behind on the right; bounces up a bit then crashes each try
        kx = hx_ + 260
        hgt = 0
        rot = 70
        for tr in TRY:
            q = (t - tr) / 1.1
            if 0 <= q < 1:
                hgt = math.sin(q * math.pi) * 230 * (1 - 0.25 * TRY.index(tr)); rot = 40 + 50 * q
        if not running: rot = 80
        ky = gy - 40 - hgt
        draw_kite(L, kx, ky, t, 0.8, rot=rot, tail_dir=(-0.4, 0.3))
        line_to(L, hand, (kx - 20, ky + 20), sag=20)
        if t >= S3:
            # friend under umbrella slides in
            sl = eo(prog(t, S3, .6))
            fx = 920 + (1 - sl) * 400
            umbrella(L, fx + 60, gy, t)
            laugh = S3 + 1.1 < t
            shake = 5 * math.sin(t * 22) if laugh else 0
            fh = place(L, FRIEND, fx, gy, expr="laugh" if laugh else "smile", armL=(40 + shake, 60), armR=(-150, 30), lean=-6 + shake * .4,
                       bob=abs(shake), flip=True, scale=1.05, t=t)
            put(L, PHONE, fh[-1][0], fh[-1][1] - 20, 1.0, rot=-15)
    elif t < S5:
        # turn into the wind: zoom on hero
        lt = t - S4
        turn = t > TURN
        hx_ = 520
        if not turn:
            place(L, HERO, hx_, gy, expr="sad", armL=(-10, 10), armR=(-40, 30), lean=4, flip=True, windhair=0.6, t=t)
        else:
            place(L, HERO, hx_, gy, expr="determined", armL=(-20, 20), armR=(30, -40), lean=-8 - 2 * math.sin(t * 8), windhair=1.0, t=t, look=1)
        draw_kite(L, hx_ - 260, gy - 40, t, 0.8, rot=-80, tail_dir=(-0.5, 0.2))
        fx = 920
        umbrella(L, fx + 60, gy, t)
        fh = place(L, FRIEND, fx, gy, expr="smile", armL=(40, 60), armR=(-150, 30), lean=-6, flip=True, scale=1.05, t=t)
        put(L, PHONE, fh[-1][0], fh[-1][1] - 20, 1.0, rot=-15)
    else:
        lt = t - S5
        hx_ = 470 + 170 * eio(prog(lt, 0, 1.6))
        run = t < BURST + 0.6
        hands = place(L, HERO, hx_, gy, expr="determined" if t < BURST else "laugh", armL=(-20, 10), armR=(-150, 30) if t < BURST else (-170, 10),
                      walk=t * 11 if run else 0, lean=12 if run else -6, bob=abs(math.sin(t * 11)) * 10 if run else 0, windhair=1.0, t=t, look=0.4)
        hand = hands[1]
        # kite trajectory: ground behind (left) -> high in sky (left-up)
        q = eo(prog(t, LIFT, 1.5))
        kx = lerp(hx_ - 300, 300, q) + 30 * math.sin(t * 1.7) * q
        ky = lerp(gy - 40, 640 + tilt * 0 + (gy - GROUND) * 0, q) + 20 * math.sin(t * 2.3) * q
        # in screen coordinates kite ends at ~640 regardless of tilt
        ky = lerp(gy - 40, 640, q) + 20 * math.sin(t * 2.3) * q
        rot = lerp(-80, 18 + 6 * math.sin(t * 3), q)
        line_to(L, hand, (kx, ky), sag=lerp(10, 90, q))
        draw_kite(L, kx, ky, t, lerp(0.8, 1.15, q), rot=rot, tail_dir=(-0.2 + 0.6 * q, 0.9), glowing=t > BURST)
        # friend reacts
        fx = 920
        umbrella(L, fx + 60, gy, t)
        shock = t > BURST
        fh = place(L, FRIEND, fx, gy, expr="shock" if shock else "smile", armL=(40, 60) if not shock else (-160, 0),
                   armR=(-150, 30) if not shock else (-40, -60), lean=-6 if not shock else -12, flip=True, scale=1.05, t=t)
        if not shock:
            put(L, PHONE, fh[-1][0], fh[-1][1] - 20, 1.0, rot=-15)
        else:
            dq = prog(t, BURST, .7)
            put(L, PHONE, fh[-1][0] + 60 * dq, fh[-1][1] - 20 + 900 * dq * dq, 1.0, 1 - prog(t, BURST + .5, .2), rot=-15 - 300 * dq)
    bg.alpha_composite(L)
    W_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); wind(W_, t, ws); bg.alpha_composite(W_)

    # ---- titles ----
    if t < S2:
        e = eo(prog(t, 0, .3))
        t1 = T("O VENTO TÁ", 112, WHITE, "Black", 11)
        t2 = T("CONTRA VOCÊ?", 128, LEMON, "Black", 12)
        put(Lt, glow(t2, MAGENTA, 22), W / 2, 560, 1, 0.75)
        put(Lt, t1, W / 2, 420, 1.0 + 0.05 * (1 - e))
        put(Lt, t2, W / 2, 560, 1.0 + 0.07 * (1 - e))
    if S2 + 0.2 <= t < CAIU:
        for i, tr in enumerate(TRY):
            nxt = TRY[i + 1] if i + 1 < len(TRY) else CAIU
            if tr <= t < nxt:
                lt = t - tr
                p = pill(f"TENTATIVA {i + 1}", [TURQ, ORANGE, MAGENTA][i], WHITE, 60)
                put(Lt, p, W / 2, 470, eback(prog(lt, 0, .3)), eo(prog(lt, 0, .12)), rot=-3 + 3 * i)
    if CAIU <= t < S3:
        lt = t - CAIU
        e = T("CAIU DE NOVO.", 128, WHITE, "Black", 12)
        put(Lt, e, W / 2, 500, 1.3 - .3 * eo(prog(lt, 0, .2)), eo(prog(lt, 0, .12)))
    if S3 + 1.3 <= t < S4 - 0.05:
        lt = t - (S3 + 1.3)
        put(Lt, BUB, 600, 560, eback(prog(lt, 0, .35)), eo(prog(lt, 0, .15)), rot=2 * math.sin(t * 3))
    if TURN <= t < S5:
        lt = t - TURN
        a1 = T("ENTÃO ELA VIROU", 96, WHITE, "Black", 10)
        a2 = T("DE FRENTE", 140, LEMON, "Black", 12)
        a3 = T("PRO VENTO.", 140, LEMON, "Black", 12)
        put(Lt, a1, W / 2, 400, 1.2 - .2 * eo(prog(lt, 0, .2)), eo(prog(lt, 0, .12)))
        put(Lt, glow(a2, MAGENTA, 20), W / 2, 540, 1, .6 * eo(prog(lt, .3, .2)))
        put(Lt, a2, W / 2, 540, 1.3 - .3 * eo(prog(lt, .3, .2)), eo(prog(lt, .3, .12)))
        put(Lt, glow(a3, MAGENTA, 20), W / 2, 690, 1, .6 * eo(prog(lt, .5, .2)))
        put(Lt, a3, W / 2, 690, 1.3 - .3 * eo(prog(lt, .5, .2)), eo(prog(lt, .5, .12)))
    if BURST <= t < S6:
        lt = t - BURST
        ex = T("SUBIU!", 170, LEMON, "Black", 14)
        put(Lt, glow(ex, MAGENTA, 26), 600, 395, 1, 0.8 * eo(prog(lt, .1, .2)))
        put(Lt, ex, 600, 395, 1.35 - .35 * eo(prog(lt, .1, .2)), eo(prog(lt, .1, .1)), rot=-4)
    # zoom: S4 push-in on hero
    z = 1.0; cxz, cyz = W / 2, H / 2
    if S4 <= t < S5:
        z = 1.0 + 0.22 * eio(prog(t, TURN - 0.1, 1.2))
        cxz, cyz = 560, 1050
    if z != 1.0:
        bg = bg.transform((W, H), Image.AFFINE, (1 / z, 0, cxz - W / 2 / z, 0, 1 / z, cyz - H / 2 / z), Image.BICUBIC)
    return bg

def scene_phrase(t, fi, Lt):
    lt = t - S6
    bg = background(t, fi, 600, 900 + lt * 40)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wind(L, t, 1.0)
    # kite big, centre, flying with line coming from bottom-right
    kx = W / 2 - 60 + 30 * math.sin(lt * 1.6); ky = 900 + 26 * math.sin(lt * 2.1)
    line_to(L, (kx + 20, ky + 60), (W + 100, H + 200), sag=80, a=230)
    # rings on impact
    draw_kite(L, kx, ky, t, 1.55, rot=14 + 7 * math.sin(lt * 2.6), tail_dir=(-0.95, 0.22), glowing=True)
    bg.alpha_composite(L)
    a1 = T("A PIPA SOBE", 118, WHITE, "Black", 12)
    a2 = T("CONTRA O VENTO.", 112, LEMON, "Black", 12)
    a3 = T("NÃO A FAVOR DELE.", 82, WHITE, "Black", 10)
    put(Lt, a1, W / 2, 400, 1.25 - .25 * eo(prog(lt, .05, .2)), eo(prog(lt, .05, .12)))
    put(Lt, glow(a2, MAGENTA, 22), W / 2, 530, 1, .7 * eo(prog(lt, .4, .2)))
    put(Lt, a2, W / 2, 530, 1.25 - .25 * eo(prog(lt, .4, .2)), eo(prog(lt, .4, .12)))
    put(Lt, a3, W / 2, 1390, 1.25 - .25 * eo(prog(lt, S6B - S6, .2)), eo(prog(lt, S6B - S6, .12)))
    return bg

def scene_cta(t, fi, Lt):
    lt = t - S7
    bg = background(t, fi, 600, 1100 + lt * 40, darken=0.25)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); wind(L, t, 0.5); bg.alpha_composite(L)
    ay = (1 - eo(prog(lt, 0, .8))) * 90 + 12 * math.sin(lt * 2.2)
    card = rrect(660, 600, 60, (255, 248, 240, 255), outline=INK, width=10)
    cc = Image.new("RGBA", card.size, (0, 0, 0, 0)); cc.alpha_composite(card)
    k = KITE.resize((int(KITE.width * 0.95), int(KITE.height * 0.95)), Image.LANCZOS).rotate(12, expand=True, resample=Image.BICUBIC)
    cc.alpha_composite(k, (330 - k.width // 2, 160 - k.height // 2 + 10))
    l1 = T("E O SEU VENTO?", 66, INK, "Black", 0); l2 = T("VIRA DE FRENTE.", 64, MAGENTA, "Black", 0)
    cc.alpha_composite(l1, (330 - l1.width // 2, 340)); cc.alpha_composite(l2, (330 - l2.width // 2, 430))
    c3 = rot3d(cc, ay, 5)
    put(Lt, glow(card, LEMON, 40), W / 2, 760, 1.02, .5 * eo(prog(lt, .2, .4)))
    put(Lt, c3, W / 2, 760, 0.95 + 0.05 * eback(prog(lt, 0, .5)), eo(prog(lt, 0, .2)))
    return bg

def scene_end(t, fi, Lt):
    lt = t - S8
    bg = background(t, fi, 600, 1300, darken=0.35)
    s1 = T("SEGUE", 190, WHITE, "Black", 12); s2 = T("PRA MAIS", 150, LEMON, "Black", 12)
    fade = 1 - eo(prog(lt, 1.15, .2))
    put(Lt, s1, W / 2, 780, 1.3 - .3 * eo(prog(lt, 0, .2)), eo(prog(lt, 0, .15)) * fade)
    put(Lt, s2, W / 2, 970, 1.3 - .3 * eo(prog(lt, .2, .2)), eo(prog(lt, .2, .15)) * fade)
    if lt > 1.3:
        l2 = lt - 1.3
        put(Lt, LOGO, W / 2, 820, 0.85 * eback(prog(l2, 0, .5)), eo(prog(l2, 0, .2)))
        h = T("@over7oficial", 64, WHITE, "ExtraBold", 8)
        put(Lt, h, W / 2, 1180, 1, eo(prog(l2, .3, .3)))
    return bg

CAPS = [(V[1] + 0.05, V[2] - 0.05, "Ela também achava."),
        (V[2] + 0.05, TRY[1] - 0.05, "Correu a favor do vento..."),
        (TRY[1], CAIU - 0.05, "...e a pipa caiu."),
        (S3 + 0.05, S3 + 1.3, "E todo mundo tinha opinião."),
        (S4 + 0.05, TURN - 0.05, "Até que ela entendeu..."),
        (S5 + 0.1, BURST - 0.05, "Correu CONTRA ele..."),
        (BURST + 1.4, S6 - 0.05, "Quanto mais forte o vento, mais alto.", 1100),
        ]
def captions(L, t):
    for c in CAPS:
        t0, t1, s = c[:3]; cy = c[3] if len(c) > 3 else 1420
        if t0 <= t < t1:
            lt = t - t0
            im = T(s, 64, WHITE, "Black", 9)
            put(L, im, W / 2, cy, 0.85 + 0.15 * eback(lt / .2), eo(lt / .1) * (1 - prog(t, t1 - 0.08, 0.08)))

BURSTP = [(BURST, 330, 640, math.cos(a) * sp, math.sin(a) * sp, random.uniform(3, 7), random.choice([LEMON, TURQ, WHITE, MAGENTA]))
          for a, sp in [(random.uniform(0, 6.283), random.uniform(400, 1500)) for _ in range(120)]]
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
            cx, cy = (330, 640) if t0 == BURST else (W / 2, 900)
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(255, 236, 180, a), width=5)

def compose(t, fi):
    Lt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < S6: img = scene_beach(t, fi, Lt)
    elif t < S7: img = scene_phrase(t, fi, Lt)
    elif t < S8: img = scene_cta(t, fi, Lt)
    else: img = scene_end(t, fi, Lt)
    img.alpha_composite(Lt)
    return img

def frame(fi, nocap=False):
    t = fi / FPS
    img = compose(t, fi)
    # wipe into phrase scene (horizontal slide, like wind)
    if S6 <= t < S6 + 0.4:
        p = eio((t - S6) / 0.4)
        prev = compose(S6 - 0.01, fi)
        out = Image.new("RGBA", (W, H))
        out.alpha_composite(prev, (int(-p * W), 0)); out.alpha_composite(img, (int(W - p * W), 0))
        img = out
    FG = Image.new("RGBA", (W, H), (0, 0, 0, 0)); particles_fg(FG, t); img.alpha_composite(FG)
    z = 1.0 + 0.025 * ((t % 5) / 5)
    sx = sy = 0.0; ca = 0.0
    for t0, s in IMP:
        dt = t - t0
        if 0 <= dt < 0.6:
            e = math.exp(-dt * 9)
            z += 0.06 * s * e; sx += 14 * s * e * math.sin(dt * 90); sy += 10 * s * e * math.cos(dt * 77); ca += 8 * s * e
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

# ---------- audio: soft Rhodes + airy pad + ocean bed, no beat ----------
def audio(path):
    SR = 44100; NS = int(SR * DUR); A = np.zeros(NS, np.float32); R = np.random.default_rng(5)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < NS: e = min(NS, i + len(sig)); A[i:e] += g * sig[:e - i]
    def mt(m): return 440 * 2 ** ((m - 69) / 12)
    def rhodes(f, d=2.8, g=0.1):
        x = X(d); env = np.exp(-x * 1.6) * np.clip(x / 0.01, 0, 1)
        s = np.sin(2 * np.pi * f * x + 0.6 * np.exp(-x * 4) * np.sin(2 * np.pi * f * x)) + 0.2 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x * 5)
        trem = 1 + 0.15 * np.sin(2 * np.pi * 4.5 * x)
        return s * env * trem * g
    def pad(fs, d, g=0.03):
        x = X(d); env = np.clip(x / 1.5, 0, 1) * np.clip((d - x) / 1.5, 0, 1)
        s = sum(np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * f * 1.004 * x) + 0.3 * np.sin(2 * np.pi * f * 0.996 * x) for f in fs)
        return s * env * g
    def soft_noise(n, k=60):
        z = R.normal(0, 1, n).astype(np.float32); c = np.cumsum(np.concatenate([np.zeros(k), z])); return (c[k:] - c[:-k]) / k
    # Am9 - Fmaj7 - C(add9) - G6 ; 70 bpm feel
    chords = [[45, 52, 55, 59, 60], [41, 48, 52, 55, 57], [48, 55, 59, 62, 64], [43, 50, 55, 59, 64]]
    bar = 3.4
    mel = [76, None, 74, 72, 72, None, 69, None, 67, 69, 72, None, 74, None, 71, 67]
    t0 = 0.1; i = 0
    while t0 < DUR - 0.8:
        ch = chords[i % 4]
        add(pad([mt(m) for m in ch[1:4]], bar + 1.5, 0.010), t0)
        add(rhodes(mt(ch[0]), 3.2, 0.06), t0)
        for k, m in enumerate(ch[1:]):
            add(rhodes(mt(m), 2.8, 0.028), t0 + 0.09 * (k + 1))
        add(rhodes(mt(ch[2]), 2.2, 0.02), t0 + bar * 0.62)
        for k in range(4):
            m = mel[(i * 4 + k) % len(mel)]
            if m and i >= 1: add(rhodes(mt(m), 1.8, 0.03), t0 + k * bar / 4 + 0.04)
        t0 += bar; i += 1
    # ocean bed: slow swelling filtered noise
    x = X(DUR)[:NS]; n = soft_noise(NS, 160)
    A += n * (0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * np.pi * x / 6.5))) * 0.06
    def chime(f, d=1.4, g=0.08): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2.01 * f * x)) * np.exp(-x * 3.5) * g
    def whoosh(d, g, up=True):
        n = soft_noise(int(d * SR), 90); x = X(d)[:len(n)]; e = (x / d) ** 2 if up else np.sin(np.pi * x / d)
        return n * e * g
    add(whoosh(1.2, 0.4, False), 0.0); add(chime(1175, 1.2, 0.04), 0.15)
    for tr in TRY:
        add(whoosh(0.6, 0.25, False), tr)
        x = X(0.3); add(np.sin(2 * np.pi * (180 - 80 * x / 0.3) * x) * np.exp(-x * 20) * 0.10, tr + 1.05)  # soft thud
        add(chime(880, 0.7, 0.025), tr + 0.05)
    add(chime(330, 1.6, 0.05), CAIU)
    add(chime(988, 0.5, 0.02), S3 + 1.3); add(chime(1318, 0.5, 0.02), S3 + 1.42)
    add(whoosh(1.0, 0.3), TURN - 0.9); add(chime(660, 1.2, 0.04), TURN)
    add(whoosh(1.4, 0.45), BURST - 1.3)
    add(chime(1046, 2.0, 0.07), BURST); add(chime(1318, 2.0, 0.05), BURST + 0.08); add(chime(1568, 2.0, 0.04), BURST + 0.16)
    for k in range(6): add(chime(2093 + 180 * k, 0.6, 0.015), BURST + 0.3 + k * 0.11)
    add(whoosh(0.5, 0.25), S6 - 0.4); add(chime(784, 1.5, 0.05), S6); add(chime(988, 1.2, 0.04), S6B)
    add(chime(880, 1.2, 0.04), S7); add(chime(1046, 2.2, 0.06), S8 + 1.3)
    fi_ = int(1.2 * SR); A[:fi_] *= np.linspace(0, 1, fi_)
    fo = int(2.2 * SR); A[-fo:] *= np.linspace(1, 0, fo)
    pk = np.max(np.abs(A)); A = A / pk * (10 ** (-21 / 20))  # under narration
    st = np.stack([A, np.roll(A, 260)], 1)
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
