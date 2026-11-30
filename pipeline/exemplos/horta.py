import numpy as np, subprocess, os, sys, math, random, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
DUR = 30.6
N = int(DUR * FPS)
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
OUT = "/home/claude/horta"
random.seed(11); np.random.seed(11)

# palette: teal night -> peach dawn, mint / coral / gold accents
WHITE = (255, 255, 255)
INK = (12, 34, 40)          # outline / text stroke (dark teal)
MINT = (95, 227, 176)
CORAL = (255, 111, 89)
GOLD = (255, 209, 102)
PEACH = (255, 179, 138)
LILAC = (170, 140, 255)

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
def glow(im, color=GOLD, r=18):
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

def put_feet(L, im, fx, fy, a=1.0):
    """paste image whose feet are at bottom-center"""
    if a < 1.0:
        im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * a)))
    L.alpha_composite(im, (int(fx - im.width / 2), int(fy - im.height + 10)))

def clamp(x, a=0, b=1): return max(a, min(b, x))
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return x * x * (3 - 2 * x)
def eback(x):
    x = clamp(x); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def prog(t, t0, d): return clamp((t - t0) / d)
def lerp(a, b, p): return a + (b - a) * p
def lerpc(a, b, p): return tuple(int(lerp(a[i], b[i], p)) for i in range(len(a)))

# ---------- voice timing (vidIQ voiceover lines) ----------
V = [0.0, 3.631, 9.509, 14.341, 17.894, 20.820, 24.216, 26.645, 27.873]
SEED_DROP = 4.05
DAYS = [(5.35, "1"), (6.55, "7"), (7.75, "30")]
NADA = 8.55
BURST = 18.75

IMP = [(0.0, .5), (SEED_DROP, .45), (NADA, .6), (V[3], .5), (BURST, 1.0), (V[5], .7), (V[6], .6), (V[7], .8)]
FLASH = [(V[3], .35), (BURST, .8), (V[5], .45), (V[7], .5)]

# ---------- sky ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
gy = (yy / H)[..., None]
def grad(top, mid, bot):
    top, mid, bot = [np.array(c, np.float32) for c in (top, mid, bot)]
    k1 = np.clip(gy / 0.55, 0, 1); k2 = np.clip((gy - 0.55) / 0.45, 0, 1)
    return (top * (1 - k1) + mid * k1) * (1 - k2) + bot * k2
SKY_NIGHT = grad((6, 20, 34), (14, 44, 62), (24, 62, 74))
SKY_DAWN = grad((22, 58, 78), (236, 138, 120), (255, 196, 150))
SKY_DAY = grad((80, 170, 196), (170, 222, 220), (255, 228, 190))
VIG = (1 - 0.55 * np.clip((np.sqrt((xx - W / 2) ** 2 + (yy - H * 0.45) ** 2) / (H * 0.62) - 0.45) / 0.6, 0, 1))[..., None]
GRAIN = [np.kron(np.random.normal(0, 4.5, (H // 2, W // 2)).astype(np.float32), np.ones((2, 2), np.float32))[..., None] for _ in range(6)]

def sky_mix(t):
    """returns weights night, dawn, day"""
    if t < SEED_DROP + 1.0: return (0.25, 0.75, 0.0)
    if t < NADA:  # day cycles at each counter
        for i, (td, _) in enumerate(DAYS):
            pass
        ph = (t - 5.0) / 1.2 * 2 * math.pi
        dayness = 0.5 + 0.5 * math.sin(ph)
        return ((1 - dayness) * 0.8, 0.2, dayness * 0.8)
    if t < V[3]: return (0.1, 0.35, 0.55)
    if t < BURST: return (0.15, 0.75, 0.10)
    if t < V[6]: return (0.0, 0.55, 0.45)
    return (0.35, 0.65, 0.0)

# city silhouettes
def city(seed, col, hmin, hmax, wmin, wmax, base_y, win_col, win_p):
    rng = random.Random(seed)
    im = Image.new("RGBA", (W + 400, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = -20
    while x < W + 400:
        w = rng.randint(wmin, wmax); h = rng.randint(hmin, hmax)
        d.rectangle((x, base_y - h, x + w, H), fill=col + (255,))
        if rng.random() < 0.3: d.rectangle((x + w // 3, base_y - h - 40, x + w // 3 + 8, base_y - h), fill=col + (255,))
        for wy in range(base_y - h + 24, base_y - 10, 34):
            for wx in range(x + 14, x + w - 18, 28):
                if rng.random() < win_p:
                    d.rectangle((wx, wy, wx + 12, wy + 16), fill=win_col)
        x += w + rng.randint(4, 26)
    return im
CITY_FAR = city(3, (30, 70, 88), 120, 330, 70, 150, 1160, (255, 214, 150, 110), 0.25)
CITY_NEAR = city(9, (14, 40, 52), 60, 220, 110, 200, 1240, (255, 200, 120, 170), 0.18)

# dust particles
P = [dict(x=random.uniform(0, W), y=random.uniform(0, H), vy=random.uniform(-30, -8), s=random.uniform(1.5, 4),
          a=random.uniform(.2, .7), ph=random.uniform(0, 6.28)) for _ in range(110)]
BURSTP = [(BURST, 640, 980, math.cos(a) * sp, math.sin(a) * sp, random.uniform(3, 7), random.choice([GOLD, MINT, WHITE]))
          for a, sp in [(random.uniform(0, 6.283), random.uniform(400, 1500)) for _ in range(110)]]

def sky(t, fi, par=0.0):
    wn, wd, wy_ = sky_mix(t)
    arr = SKY_NIGHT * wn + SKY_DAWN * wd + SKY_DAY * wy_
    arr = arr * VIG + GRAIN[fi % 6]
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    # sun / moon
    sunp = 0.5 + 0.5 * math.sin((t - 5.0) / 1.2 * 2 * math.pi) if SEED_DROP + 1 < t < NADA else (0.35 if t < V[3] else 0.6)
    sx, sy = 780, 820 - 260 * sunp
    for r, a in [(170, 30), (120, 50), (78, 255)]:
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(255, 226, 170, a))
    # parallax city
    im.alpha_composite(CITY_FAR, (int(-200 - par * 40 - t * 3), 0))
    im.alpha_composite(CITY_NEAR, (int(-200 - par * 90 - t * 7), 0))
    for p in P:
        y = (p["y"] + p["vy"] * t) % H; x = p["x"] + 12 * math.sin(t * .7 + p["ph"])
        a = int(255 * p["a"] * (0.6 + 0.4 * math.sin(t * 2 + p["ph"]))); s = p["s"]
        d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 236, 200, a))
    return im

# ---------- character ----------
def person(shirt, pants, skin, hair, expr="smile", armL=(10, 10), armR=(-10, -10), walk=0.0, lean=0.0, bob=0.0,
           hairstyle="short", blink=False, look=0.0, scale=1.0):
    """1x canvas 360x480, feet at (180, 470). angles in degrees, 0 = hanging down, positive = forward (+x)."""
    S = 2
    CW, CH = 360, 480
    im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def P(x, y): return (x * S, y * S)
    hip = (180, 330 - bob)
    lr = math.radians(lean)
    neck = (hip[0] + math.sin(lr) * 110, hip[1] - math.cos(lr) * 110)
    segs = []; dots = []
    # legs
    for side, ph in ((-1, walk), (1, -walk)):
        a = math.radians(26 * math.sin(ph))
        knee = (hip[0] + side * 10 + math.sin(a) * 72, hip[1] + math.cos(a) * 72)
        kb = math.radians(26 * math.sin(ph) - 18 * max(0, math.cos(ph)))
        foot = (knee[0] + math.sin(kb) * 70, min(470, knee[1] + math.cos(kb) * 70))
        segs.append(((hip[0] + side * 10, hip[1]), knee, 30, pants)); segs.append((knee, foot, 28, pants))
        dots.append((foot[0] + 12, foot[1] - 4, 20, 13, (40, 40, 52)))
    # torso
    segs.append((hip, neck, 70, shirt))
    # arms
    sh = (neck[0], neck[1] + 18)
    arms = {}
    for side, (a1, a2) in ((-1, armL), (1, armR)):
        r1 = math.radians(a1); r2 = math.radians(a1 + a2)
        el = (sh[0] + side * 22 + math.sin(r1) * 66, sh[1] + math.cos(r1) * 66)
        hd = (el[0] + math.sin(r2) * 62, el[1] + math.cos(r2) * 62)
        segs.append(((sh[0] + side * 22, sh[1]), el, 26, shirt)); segs.append((el, hd, 24, skin))
        dots.append((hd[0], hd[1], 15, 15, skin)); arms[side] = hd
    # outline pass then fill pass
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
    # head
    hx, hy = neck[0] + math.sin(lr) * 50, neck[1] - math.cos(lr) * 50 - 8
    R = 52
    d.ellipse(((hx - R - 6) * S, (hy - R - 6) * S, (hx + R + 6) * S, (hy + R + 6) * S), fill=INK)
    d.ellipse(((hx - R) * S, (hy - R) * S, (hx + R) * S, (hy + R) * S), fill=skin)
    # hair
    if hairstyle == "short":
        d.chord(((hx - R) * S, (hy - R - 4) * S, (hx + R) * S, (hy + R * 0.6) * S), 180, 360, fill=hair)
        d.ellipse(((hx + 10) * S, (hy - R - 14) * S, (hx + 40) * S, (hy - R + 14) * S), fill=hair)
    elif hairstyle == "bun":
        d.ellipse(((hx - 26) * S, (hy - R - 40) * S, (hx + 26) * S, (hy - R + 8) * S), fill=hair, outline=INK, width=5 * S)
        d.chord(((hx - R) * S, (hy - R - 2) * S, (hx + R) * S, (hy + R * 0.5) * S), 180, 360, fill=hair)
    elif hairstyle == "cap":
        d.chord(((hx - R - 2) * S, (hy - R - 6) * S, (hx + R + 2) * S, (hy + R * 0.4) * S), 180, 360, fill=hair)
        d.rounded_rectangle(((hx - 10) * S, (hy - 22) * S, (hx + R + 34) * S, (hy - 8) * S), 7 * S, fill=hair, outline=INK, width=4 * S)
    # face
    ex = hx + 10 + look * 8; ey = hy + 4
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
    # brows
    if expr in ("determined", "sad"):
        k = 1 if expr == "determined" else -1
        for dx in (-20, 20):
            cx = ex + dx; inner = -dx / abs(dx)
            d.line([((cx - 12) * S, (ey - 22 - k * 4 * inner) * S), ((cx + 12) * S, (ey - 22 + k * 4 * inner) * S)], fill=INK, width=6 * S)
    # mouth
    mx, my = ex, hy + 30
    if expr in ("smile", "determined"):
        d.arc(((mx - 16) * S, (my - 12) * S, (mx + 16) * S, (my + 8) * S), 20, 160, fill=INK, width=5 * S)
    elif expr == "laugh":
        d.chord(((mx - 20) * S, (my - 14) * S, (mx + 20) * S, (my + 18) * S), 0, 180, fill=(120, 30, 40), outline=INK, width=4 * S)
    elif expr == "shock":
        d.ellipse(((mx - 10) * S, (my - 8) * S, (mx + 10) * S, (my + 16) * S), fill=(120, 30, 40), outline=INK, width=4 * S)
    elif expr == "sad":
        d.arc(((mx - 14) * S, (my) * S, (mx + 14) * S, (my + 18) * S), 200, 340, fill=INK, width=5 * S)
    # blush
    for dx in (-34, 34):
        d.ellipse(((ex + dx - 10) * S, (hy + 14) * S, (ex + dx + 10) * S, (hy + 24) * S), fill=(255, 120, 120, 90))
    out = im.resize((int(CW * scale), int(CH * scale)), Image.LANCZOS)
    hands = {k: (v[0] * scale, v[1] * scale) for k, v in arms.items()}
    return out, hands, (CW * scale, CH * scale)

def shadow(L, x, y, w, a=90):
    sh = Image.new("RGBA", (int(w * 2) + 40, 60), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((20, 15, int(w * 2) + 20, 45), fill=(0, 0, 0, a))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    L.alpha_composite(sh, (int(x - sh.width / 2), int(y - 30)))

HERO = dict(shirt=CORAL, pants=(40, 60, 90), skin=(244, 194, 160), hair=(50, 30, 24), hairstyle="bun")
NEIGH = dict(shirt=LILAC, pants=(60, 50, 80), skin=(196, 140, 104), hair=(30, 120, 110), hairstyle="cap")

def place_person(L, cfg, fx, fy, **kw):
    im, hands, (cw, ch) = person(**cfg, **kw)
    shadow(L, fx, fy, 70)
    put_feet(L, im, fx, fy)
    ox, oy = fx - cw / 2, fy - ch + 10
    return {k: (ox + v[0], oy + v[1]) for k, v in hands.items()}

# ---------- props ----------
GROUND = 1200; POTX = 650
def pot_img():
    w, h = 210, 170
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(10, 30), (w + 10, 30), (w - 15, h + 10), (35, h + 10)], fill=(196, 96, 62), outline=INK, width=6)
    d.rounded_rectangle((2, 10, w + 18, 46), 10, fill=(214, 116, 78), outline=INK, width=6)
    d.ellipse((22, 14, w - 2, 34), fill=(70, 44, 34))
    d.line((40, 70, 60, h - 10), fill=(230, 140, 100), width=6)
    return im
POT = pot_img()

def can_img(tilt):
    im = Image.new("RGBA", (220, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 50, 140, 140), 18, fill=MINT, outline=INK, width=6)
    d.polygon([(130, 80), (205, 40), (212, 52), (138, 110)], fill=MINT, outline=INK)
    d.line((130, 80, 205, 40), fill=INK, width=6); d.line((138, 110, 212, 52), fill=INK, width=6)
    d.arc((50, 10, 130, 90), 180, 360, fill=INK, width=12)
    d.arc((50, 10, 130, 90), 180, 360, fill=(70, 190, 150), width=6)
    return im.rotate(-tilt, resample=Image.BICUBIC, expand=True)

def seed_img(r=26):
    im = Image.new("RGBA", (r * 4, r * 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = r * 2
    d.ellipse((c - r * 0.75, c - r, c + r * 0.75, c + r), fill=GOLD, outline=INK, width=5)
    d.arc((c - r * 0.4, c - r * 0.6, c + r * 0.4, c + r * 0.6), 100, 260, fill=(255, 245, 200), width=4)
    return im
SEED = seed_img()
SEEDBIG = seed_img(70)

# tree structure
def build_tree():
    rng = random.Random(5)
    segs = []  # (x0,y0,x1,y1,width,t0,t1)
    def br(x, y, ang, ln, w, depth, t0):
        x1 = x + math.sin(ang) * ln; y1 = y - math.cos(ang) * ln
        t1 = t0 + 0.16 + 0.03 * depth
        segs.append((x, y, x1, y1, w, t0, t1, depth))
        if depth < 5:
            n = 2 if depth < 4 else rng.choice([2, 3])
            for i in range(n):
                na = ang + (i - (n - 1) / 2) * rng.uniform(0.45, 0.75) + rng.uniform(-0.15, 0.15)
                br(x1, y1, na, ln * rng.uniform(0.66, 0.8), w * 0.68, depth + 1, t1 - 0.03)
    br(0, 0, 0.0, 190, 34, 0, 0.0)
    return segs
TREE = build_tree()
TIPS = [(s[2], s[3]) for s in TREE if s[7] >= 4]
rng_ = random.Random(8)
LEAVES = [(x + rng_.uniform(-40, 40), y + rng_.uniform(-40, 30), rng_.uniform(30, 52), rng_.choice([(70, 200, 140), (95, 227, 176), (60, 170, 120), (130, 235, 170)])) for (x, y) in TIPS for _ in range(2)]
FRUITS = [(x + rng_.uniform(-20, 20), y + rng_.uniform(0, 30)) for (x, y) in TIPS[::3]]

def build_roots():
    rng = random.Random(21)
    segs = []
    def br(x, y, ang, ln, w, depth, t0):
        x1 = x + math.sin(ang) * ln; y1 = y + math.cos(ang) * ln
        t1 = t0 + 0.2
        segs.append((x, y, x1, y1, w, t0, t1, depth))
        if depth < 5:
            for i in range(2):
                na = ang + (i - 0.5) * rng.uniform(0.6, 1.1) + rng.uniform(-0.2, 0.2)
                br(x1, y1, na, ln * rng.uniform(0.62, 0.82), w * 0.66, depth + 1, t1 - 0.05)
    br(0, 0, 0.0, 120, 18, 0, 0.0)
    return segs
ROOTS = build_roots()

def draw_segs(segs, g, col, scale=1.0, glowc=None, outline=True):
    """returns image (2x supersampled then reduced) and origin offset; coords relative to base (0,0)."""
    S = 2
    xs = [v for s in segs for v in (s[0], s[2])]; ys = [v for s in segs for v in (s[1], s[3])]
    mnx, mxx, mny, mxy = min(xs) - 80, max(xs) + 80, min(ys) - 80, max(ys) + 80
    w = int((mxx - mnx) * scale); h = int((mxy - mny) * scale)
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    tmax = max(s[6] for s in segs)
    tt = g * tmax
    vis = []
    for (x0, y0, x1, y1, wd, t0, t1, dep) in segs:
        if tt <= t0: continue
        p = clamp((tt - t0) / (t1 - t0))
        ex, ey = lerp(x0, x1, p), lerp(y0, y1, p)
        vis.append((((x0 - mnx) * scale * S, (y0 - mny) * scale * S), ((ex - mnx) * scale * S, (ey - mny) * scale * S), max(2, wd * scale * S)))
    if outline:
        for a, b, wd in vis:
            d.line([a, b], fill=INK, width=int(wd + 10 * S))
            for p in (a, b): r = (wd + 10 * S) / 2; d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=INK)
    for a, b, wd in vis:
        d.line([a, b], fill=col, width=int(wd))
        for p in (a, b): r = wd / 2; d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=col)
    im = im.resize((w, h), Image.LANCZOS)
    if glowc:
        gl = glow(im, glowc, 14)
        out = Image.new("RGBA", gl.size, (0, 0, 0, 0)); out.alpha_composite(gl); out.alpha_composite(im, (42, 42))
        return out, (mnx * scale - 42, mny * scale - 42)
    return im, (mnx * scale, mny * scale)

def tree_draw(L, bx, by, g, scale=1.0, t=0.0, leaves=True):
    if g <= 0: return
    im, (ox, oy) = draw_segs(TREE, clamp(g / 0.75), (120, 78, 52), scale)
    L.alpha_composite(im, (int(bx + ox), int(by + oy)))
    if leaves and g > 0.45:
        lg = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lg)
        q = eback(prog(g, 0.45, 0.4))
        for i, (x, y, r, c) in enumerate(LEAVES):
            rr = r * q * scale * (1 + 0.04 * math.sin(t * 2 + i))
            if rr <= 1: continue
            cx, cy = bx + x * scale + 3 * math.sin(t * 1.5 + i), by + y * scale
            d.ellipse((cx - rr - 5, cy - rr - 5, cx + rr + 5, cy + rr + 5), fill=INK)
        for i, (x, y, r, c) in enumerate(LEAVES):
            rr = r * q * scale * (1 + 0.04 * math.sin(t * 2 + i))
            if rr <= 1: continue
            cx, cy = bx + x * scale + 3 * math.sin(t * 1.5 + i), by + y * scale
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=c)
            d.ellipse((cx - rr * 0.5, cy - rr * 0.7, cx + rr * 0.1, cy - rr * 0.2), fill=(200, 255, 220, 120))
        L.alpha_composite(lg)
    if g > 0.8:
        q = eback(prog(g, 0.8, 0.2))
        for i, (x, y) in enumerate(FRUITS):
            cx, cy = bx + x * scale, by + y * scale + 4 * math.sin(t * 2.4 + i)
            put(L, glow(COIN, GOLD, 16), cx, cy, q * scale, 0.8)
            put(L, COIN, cx, cy, q * scale)

def coin_img():
    r = 30; im = Image.new("RGBA", (r * 2 + 12, r * 2 + 12), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((6, 6, 6 + 2 * r, 6 + 2 * r), fill=GOLD, outline=INK, width=5)
    d.ellipse((16, 16, 2 * r - 4, 2 * r - 4), outline=(230, 170, 50), width=4)
    t = T("$", 34, (190, 120, 20), "Black", stroke=0)
    im.alpha_composite(t, (im.width // 2 - t.width // 2, im.height // 2 - t.height // 2))
    return im
COIN = coin_img()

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

def cal_card(num):
    im = rrect(300, 330, 34, (250, 246, 236, 255), outline=INK, width=8)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 299, 96), 34, fill=CORAL, outline=INK, width=8)
    d.rectangle((8, 60, 291, 92), fill=CORAL)
    for x in (80, 220): d.rounded_rectangle((x - 10, -6, x + 10, 40), 8, fill=INK)
    t = T("DIA", 50, WHITE, "Black", stroke=0); im.alpha_composite(t, (150 - t.width // 2, 20))
    n = T(num, 170, INK, "Black", stroke=0); im.alpha_composite(n, (150 - n.width // 2, 105))
    return im
CALS = {n: cal_card(n) for _, n in DAYS}

def bubble(text_lines, w=560):
    lines = [T(s, 46, INK, "ExtraBold", stroke=0) for s in text_lines]
    h = sum(l.height for l in lines) + 60
    im = Image.new("RGBA", (w, h + 50), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, w - 4, h), 40, fill=WHITE, outline=INK, width=7)
    d.polygon([(w - 150, h - 6), (w - 90, h + 44), (w - 100, h - 6)], fill=WHITE, outline=INK)
    d.line([(w - 150, h - 4), (w - 90, h + 44), (w - 100, h - 4)], fill=INK, width=7)
    d.rectangle((w - 146, h - 12, w - 104, h - 2), fill=WHITE)
    y = 30
    for l in lines:
        im.alpha_composite(l, (w // 2 - l.width // 2, y)); y += l.height
    return im
BUB = bubble(["Desiste...", "isso aí não cresce."])

def pill(text, fill=CORAL, tc=WHITE, size=52):
    t = T(text, size, tc, "Black", stroke=0)
    im = rrect(t.width + 80, t.height + 40, (t.height + 40) // 2, fill + (255,), outline=INK, width=7)
    im.alpha_composite(t, (40, 20)); return im

LOGO = Image.open("/home/claude/over7-videos/pipeline/OVER7_foto_perfil.png").convert("RGBA").resize((600, 600), Image.LANCZOS)
m = Image.new("L", LOGO.size, 0); ImageDraw.Draw(m).ellipse((40, 40, 560, 560), fill=255)
LOGO.putalpha(m.filter(ImageFilter.GaussianBlur(30)))

# ---------- balcony set ----------
def balcony(L, t, show_neigh_balcony=False):
    d = ImageDraw.Draw(L, "RGBA")
    # back railing
    for x in range(60, 1040, 46):
        d.rectangle((x, GROUND - 150, x + 10, GROUND), fill=(24, 52, 60, 255))
    d.rounded_rectangle((40, GROUND - 168, 1060, GROUND - 146), 8, fill=(34, 70, 80, 255), outline=INK, width=4)
    # string lights
    for i in range(14):
        x = 70 + i * 72; y = GROUND - 330 + 26 * math.sin(i / 13 * math.pi)
        a = int(170 + 80 * math.sin(t * 3 + i))
        d.ellipse((x - 22, y - 22, x + 22, y + 22), fill=(255, 210, 140, 40))
        d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(255, 220, 150, a))
    d.line([(70 + i * 72, GROUND - 330 + 26 * math.sin(i / 13 * math.pi)) for i in range(14)], fill=(20, 40, 46, 200), width=3)
    # floor slab + wall
    d.rectangle((0, GROUND, W, H), fill=(18, 40, 48, 255))
    d.rectangle((0, GROUND, W, GROUND + 34), fill=(64, 104, 110, 255))
    d.line((0, GROUND, W, GROUND), fill=INK, width=6)
    for x in range(0, W, 120):
        d.line((x, GROUND + 34, x + 40, H), fill=(26, 52, 60, 255), width=3)
    # small plants decoration on left
    for px, ph_ in ((120, 90), (190, 60)):
        d.rounded_rectangle((px - 30, GROUND - 60, px + 30, GROUND), 10, fill=(90, 130, 140, 255), outline=INK, width=4)
        for k in range(5):
            a = -1 + k * 0.5
            d.ellipse((px + math.sin(a) * 30 - 16, GROUND - 60 - ph_ * (0.6 + 0.4 * math.cos(a)) - 16,
                       px + math.sin(a) * 30 + 16, GROUND - 60 - ph_ * (0.6 + 0.4 * math.cos(a)) + 16), fill=(60, 160, 120, 255), outline=INK, width=3)

NGROUND = 1010
def neigh_balcony(L, slide):
    d = ImageDraw.Draw(L, "RGBA")
    x0 = min(W, 760 + (1 - slide) * 400)
    d.rectangle((x0, NGROUND, W + 10, NGROUND + 40), fill=(80, 70, 120, 255), outline=INK, width=5)
    d.rectangle((x0 + 10, NGROUND + 40, W + 10, GROUND), fill=(40, 34, 70, 255))
    for x in range(int(x0) + 10, W, 40):
        d.rectangle((x, NGROUND - 120, x + 8, NGROUND), fill=(60, 52, 100, 255))
    d.rounded_rectangle((x0, NGROUND - 136, W + 20, NGROUND - 116), 8, fill=(100, 90, 150, 255), outline=INK, width=4)
    return x0

def water(L, x0, y0, x1, y1, t, a=1.0):
    d = ImageDraw.Draw(L, "RGBA")
    for i in range(18):
        q = ((t * 2.2 + i / 18) % 1)
        x = lerp(x0, x1, q); y = lerp(y0, y1, q) + 60 * math.sin(q * math.pi) * 0 + (q ** 2) * 40
        r = 7 - 3 * q
        d.ellipse((x - r, y - r * 1.4, x + r, y + r * 1.4), fill=(140, 210, 255, int(220 * a)))

# ---------- scenes ----------
def sc_balcony(L, t, fi, Lt=None):
    """scenes 0-2 + 4 on the balcony"""
    balcony(L, t)
    showN = V[2] - 0.2 < t < V[3] + 0.1 or t >= BURST - 0.3
    if showN:
        slide = eo(prog(t, V[2] - 0.2, 0.6)) if t < V[3] + 0.5 else 1.0
        neigh_balcony(L, slide)
    # pot
    shadow(L, POTX, GROUND + 8, 110, 110)
    # tree (burst)
    if t >= BURST - 0.05:
        g = eo(prog(t, BURST - 0.05, 1.6))
        tree_draw(L, POTX, GROUND - 150, g, 0.66, t)
    elif t >= V[2] + 2.5:
        # tiny sprout hint (barely)
        pass
    put(L, POT, POTX, GROUND - 85)
    # hero
    if t < SEED_DROP + 0.3:
        # holding glowing seed up
        u = t
        lift = eo(prog(u, 0, 0.6))
        hands = place_person(L, HERO, 430, GROUND, expr="smile", armL=(-10, 10), armR=(150 * lift + 20, 10), bob=3 * math.sin(t * 3), lean=4, blink=(1.6 < t < 1.75))
        hx, hy = hands[1]
        if t < SEED_DROP:
            sx_, sy_ = hx + 10, hy - 30
            if t > 3.0:
                q = eio(prog(t, 3.0, SEED_DROP - 3.0))
                sx_ = lerp(hx + 10, POTX, q); sy_ = lerp(hy - 30, GROUND - 160, q) - 120 * math.sin(q * math.pi)
            put(L, glow(SEED, GOLD, 22), sx_, sy_, 1.4 + 0.1 * math.sin(t * 6), 0.9)
            put(L, SEED, sx_, sy_, 1.2, 1, rot=t * 40)
    elif t < V[2] - 0.2 or (V[2] - 0.2 <= t < BURST - 0.3):
        # watering
        lt = t - SEED_DROP
        walk = 0.0
        pour = 0.5 + 0.5 * math.sin(t * 2.5)
        expr = "smile"
        if NADA - 0.1 < t < V[2]: expr = "sad"
        if V[2] <= t: expr = "determined"
        bob = 3 * math.sin(t * 2.2)
        hands = place_person(L, HERO, 470, GROUND, expr=expr, armL=(-8, 8), armR=(70 + 12 * pour, -30), lean=6 + 3 * pour, bob=bob, look=0.5)
        hx, hy = hands[1]
        tilt = 20 + 20 * pour
        can = can_img(tilt)
        put(L, can, hx + 40, hy - 10)
        water(L, hx + 120, hy - 20 + tilt * 0.6, POTX, GROUND - 165, t, a=clamp(pour * 1.6 - 0.3))
        # sweat / days pass
    else:
        # burst reaction
        lt = t - BURST
        jump = max(0, math.sin(clamp(lt / 0.7) * math.pi)) * 70 if lt < 0.7 else 0
        hands = place_person(L, HERO, 420, GROUND - jump, expr="shock" if lt < 0.9 else "laugh", armL=(-150, -10), armR=(150, 10), bob=0, lean=-4)
    # neighbor
    if showN:
        slide = eo(prog(t, V[2] - 0.2, 0.6)) if t < V[3] + 0.5 else 1.0
        nx = 880 + (1 - slide) * 300
        if t < V[3] + 0.2:
            laugh = (t > V[2] + 0.4)
            shake = 6 * math.sin(t * 22) if laugh else 0
            place_person(L, NEIGH, nx, NGROUND, expr="laugh" if laugh else "smile", armL=(40 + shake, 60), armR=(-20, -60), lean=-6 + shake * 0.5, bob=abs(shake), scale=0.85, look=-1)
        else:
            lt = t - BURST
            place_person(L, NEIGH, nx, NGROUND, expr="shock", armL=(-160, 0), armR=(-40, -80), lean=-10 * eo(prog(lt, 0, .3)), scale=0.85, look=-1)

    # ---- titles / bubbles ----
    L = Lt
    if t < V[1]:
        a = 1.0 if t < 0.05 else 1.0
        t1 = T("PLANTEI UMA", 104, WHITE, "Black", 10)
        t2 = T("IDEIA...", 150, GOLD, "Black", 12)
        put(L, glow(t2, CORAL, 20), W / 2, 560, 1, 0.7)
        put(L, t1, W / 2, 420, 1.0 + 0.04 * (1 - eo(prog(t, 0, .3))), a)
        put(L, t2, W / 2, 560, 1.0 + 0.06 * (1 - eo(prog(t, 0, .3))), a)
    if SEED_DROP + 0.9 < t < NADA:
        # calendar flips
        for i, (td, n) in enumerate(DAYS):
            nxt = DAYS[i + 1][0] if i + 1 < len(DAYS) else NADA
            if td - 0.0 <= t < nxt:
                lt = t - td
                ay = (1 - eo(prog(lt, 0, .35))) * 80
                c3 = rot3d(CALS[n], ay, 6)
                put(L, c3, W / 2 - 220, 560, 0.9 + 0.1 * eback(prog(lt, 0, .35)))
    if NADA <= t < V[2] - 0.1:
        lt = t - NADA
        e = T("E NADA.", 170, WHITE, "Black", 12)
        put(L, e, W / 2, 520, 1.3 - .3 * eo(prog(lt, 0, .2)), eo(prog(lt, 0, .12)))
    if V[2] + 1.25 < t < V[3] - 0.05:
        lt = t - (V[2] + 1.25)
        put(L, BUB, 560, 470, eback(prog(lt, 0, .35)), eo(prog(lt, 0, .15)), rot=2 * math.sin(t * 3))
    if BURST <= t < V[5]:
        lt = t - BURST
        ex = T("EXPLODIU!", 150, GOLD, "Black", 12)
        put(L, glow(ex, CORAL, 24), W / 2, 370, 1, 0.8 * eo(prog(lt, .1, .2)))
        put(L, ex, W / 2, 370, 1.35 - .35 * eo(prog(lt, .1, .2)), eo(prog(lt, .1, .1)), rot=-3)

def soil_scene(L, t, g_roots):
    """underground cross-section"""
    d = ImageDraw.Draw(L, "RGBA")
    top = 520
    # soil gradient
    arr = np.zeros((H - top, W, 4), np.uint8)
    k = np.linspace(0, 1, H - top)[:, None]
    c0 = np.array([92, 58, 44]); c1 = np.array([34, 20, 18])
    arr[..., :3] = (c0 * (1 - k) + c1 * k)[:, None, :].astype(np.uint8).repeat(1, 1).reshape(H - top, 1, 3)
    arr[..., 3] = 255
    L.alpha_composite(Image.fromarray(arr, "RGBA"), (0, top))
    d.rectangle((0, top - 20, W, top + 10), fill=(60, 140, 90, 255))
    d.line((0, top + 10, W, top + 10), fill=INK, width=6)
    rng = random.Random(4)
    for i in range(70):
        x = rng.uniform(0, W); y = rng.uniform(top + 40, H); r = rng.uniform(5, 18)
        d.ellipse((x - r, y - r * .7, x + r, y + r * .7), fill=(120, 84, 64, 150), outline=(40, 24, 20, 200), width=2)
    # seed at top
    put(L, glow(SEED, GOLD, 26), W / 2, top + 110, 1.6, 0.9)
    put(L, SEED, W / 2, top + 110, 1.4)
    im, (ox, oy) = draw_segs(ROOTS, g_roots, GOLD, 1.9, glowc=(255, 170, 60), outline=True)
    L.alpha_composite(im, (int(W / 2 + ox), int(top + 130 + oy)))
    # tiny sprout tip
    if g_roots > 0.5:
        q = eo(prog(g_roots, 0.5, 0.5))
        d.line((W / 2, top + 90, W / 2 + 6, top + 90 - 80 * q), fill=INK, width=16)
        d.line((W / 2, top + 90, W / 2 + 6, top + 90 - 80 * q), fill=MINT, width=9)

def sc_soil(L, t, fi):
    lt = t - V[3]
    soil_scene(L, t, eo(prog(lt, 0.3, 3.0)))
    tt = T("EMBAIXO DA TERRA...", 92, WHITE, "Black", 10)
    put(L, tt, W / 2, 400, 1.2 - .2 * eo(prog(lt, .15, .25)), eo(prog(lt, .15, .15)))

def sc_phrase(L, t, fi):
    lt = t - V[5]
    # ground line at y 1000, tree above, roots below
    gy_ = 1010
    d = ImageDraw.Draw(L, "RGBA")
    arr = np.zeros((H - gy_, W, 4), np.uint8)
    k = np.linspace(0, 1, H - gy_)[:, None]
    c0 = np.array([84, 52, 40]); c1 = np.array([26, 16, 16])
    arr[..., :3] = (c0 * (1 - k) + c1 * k).reshape(H - gy_, 1, 3).astype(np.uint8)
    arr[..., 3] = 255
    L.alpha_composite(Image.fromarray(arr, "RGBA"), (0, gy_))
    d.rectangle((0, gy_ - 14, W, gy_ + 8), fill=(60, 150, 96, 255)); d.line((0, gy_ + 8, W, gy_ + 8), fill=INK, width=6)
    im, (ox, oy) = draw_segs(ROOTS, 1.0, GOLD, 0.9, glowc=(255, 170, 60))
    pulse = 0.75 + 0.25 * math.sin(lt * 4)
    put(L, im, W / 2 + ox + im.width / 2, gy_ + 10 + oy + im.height / 2, 1, pulse * eo(prog(lt, 0, .3)))
    tree_draw(L, W / 2, gy_, 1.0, 0.56, t)
    a1 = T("NINGUÉM VÊ A RAIZ.", 84, GOLD, "Black", 10)
    a2 = T("TODO MUNDO", 104, WHITE, "Black", 10)
    a3 = T("VÊ A ÁRVORE.", 104, MINT, "Black", 10)
    put(L, a1, W / 2, 1400, 1.25 - .25 * eo(prog(lt, .05, .2)), eo(prog(lt, .05, .12)))
    put(L, a2, W / 2, 345, 1.25 - .25 * eo(prog(lt, 1.35, .2)), eo(prog(lt, 1.35, .12)))
    put(L, a3, W / 2, 450, 1.25 - .25 * eo(prog(lt, 1.6, .2)), eo(prog(lt, 1.6, .12)))

def sc_cta(L, t, fi):
    lt = t - V[6]
    ay = (1 - eo(prog(lt, 0, .8))) * 90 + 14 * math.sin(lt * 2.2)
    card = rrect(640, 560, 60, (250, 246, 236, 255), outline=INK, width=10)
    cc = Image.new("RGBA", card.size, (0, 0, 0, 0)); cc.alpha_composite(card)
    cc.alpha_composite(glow(SEEDBIG, GOLD, 26), (320 - glow(SEEDBIG, GOLD, 26).width // 2, 190 - glow(SEEDBIG, GOLD, 26).height // 2))
    cc.alpha_composite(SEEDBIG, (320 - SEEDBIG.width // 2, 190 - SEEDBIG.height // 2))
    l1 = T("PLANTA A SUA", 70, INK, "Black", 0); l2 = T("HOJE.", 110, CORAL, "Black", 0)
    cc.alpha_composite(l1, (320 - l1.width // 2, 330)); cc.alpha_composite(l2, (320 - l2.width // 2, 410))
    c3 = rot3d(cc, ay, 5)
    put(L, glow(card, GOLD, 40), W / 2, 760, 1.02, .5 * eo(prog(lt, .2, .4)))
    put(L, c3, W / 2, 760, 0.95 + 0.05 * eback(prog(lt, 0, .5)), eo(prog(lt, 0, .2)))
    p = pill("LINK NA BIO", CORAL, WHITE, 64)
    bounce = abs(math.sin(lt * 4)) * 14
    put(L, p, W / 2, 1210 - bounce, eback(prog(lt, .9, .35)), eo(prog(lt, .9, .2)))

def sc_end(L, t, fi):
    lt = t - V[7]
    s1 = T("SEGUE", 190, WHITE, "Black", 12); s2 = T("PRA MAIS", 150, GOLD, "Black", 12)
    fade = 1 - eo(prog(lt, 1.15, .2))
    put(L, s1, W / 2, 780, 1.3 - .3 * eo(prog(lt, 0, .2)), eo(prog(lt, 0, .15)) * fade)
    put(L, s2, W / 2, 970, 1.3 - .3 * eo(prog(lt, .2, .2)), eo(prog(lt, .2, .15)) * fade)
    if lt > 1.3:
        l2 = lt - 1.3
        put(L, LOGO, W / 2, 820, 0.85 * eback(prog(l2, 0, .5)), eo(prog(l2, 0, .2)))
        h = T("@over7oficial", 64, WHITE, "ExtraBold", 8)
        put(L, h, W / 2, 1180, 1, eo(prog(l2, .3, .3)))

# captions (narration parts NOT already shown as big text)
CAPS = [(1.55, V[1] - 0.05, "...e ninguém acreditou."),
        (V[1] + 0.05, V[1] + 1.65, "Todo dia eu regava."),
        (V[2] + 0.05, V[2] + 1.2, "O vizinho ria:"),
        (V[3] + 0.7, V[4] - 0.05, "ninguém via o que acontecia"),
        (V[4] + 0.05, BURST - 0.05, "E aí, do nada..."),
        ]
def captions(L, t):
    for t0, t1, s in CAPS:
        if t0 <= t < t1:
            lt = t - t0
            im = T(s, 66, WHITE, "Black", 9)
            put(L, im, W / 2, 1405, 0.85 + 0.15 * eback(lt / .2), eo(lt / .1) * (1 - prog(t, t1 - 0.08, 0.08)))

BURST_FIX = BURSTP
def particles_fg(L, t):
    d = ImageDraw.Draw(L, "RGBA")
    for t0, x0, y0, vx, vy, s, c in BURST_FIX:
        dt = t - t0
        if 0 <= dt < 1.4:
            dmp = (1 - math.exp(-dt * 3)) / 3
            x = x0 + vx * dmp; y = y0 + vy * dmp + 120 * dt * dt
            a = int(255 * (1 - dt / 1.4))
            d.ellipse((x - s, y - s, x + s, y + s), fill=c + (a,))
    for t0, s in IMP:
        dt = t - t0
        if s >= .6 and 0 <= dt < 1.0:
            rr = 80 + dt * 900
            a = int(160 * s * (1 - dt))
            cy = 900
            d.ellipse((W / 2 - rr, cy - rr, W / 2 + rr, cy + rr), outline=(255, 230, 170, a), width=5)

def compose_scene(t, fi):
    # which scene
    par = 0.0
    if t < V[3] or V[4] <= t < V[5]:
        bg = sky(t, fi, 1.0 if t >= V[4] else 0.0)
        Lw = Image.new("RGBA", (W, H), (0, 0, 0, 0)); Lt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sc_balcony(Lw, t, fi, Lt)
        z = 1.3
        Lw = Lw.transform((W, H), Image.AFFINE, (1 / z, 0, 640 - 540 / z, 0, 1 / z, 1200 - 1320 / z), Image.BICUBIC)
        bg.alpha_composite(Lw); bg.alpha_composite(Lt)
        return bg
    elif t < V[4]:
        bg = sky(t, fi); L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sc_soil(L, t, fi)
    elif t < V[5]:
        bg = sky(t, fi, 1.0); L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sc_balcony(L, t, fi)
    elif t < V[6]:
        bg = sky(t, fi); L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sc_phrase(L, t, fi)
    elif t < V[7]:
        bg = sky(t, fi); L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sc_cta(L, t, fi)
    else:
        bg = sky(t, fi); L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sc_end(L, t, fi)
    bg.alpha_composite(L)
    return bg

def frame(fi):
    t = fi / FPS
    img = compose_scene(t, fi)
    # wipe from balcony into soil (vertical push) at V[3]
    if V[3] <= t < V[3] + 0.45:
        p = eio((t - V[3]) / 0.45)
        prev = compose_scene(V[3] - 0.01, fi)
        out = Image.new("RGBA", (W, H))
        out.alpha_composite(prev, (0, int(-p * H)))
        out.alpha_composite(img, (0, int(H - p * H)))
        img = out
    FG = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    particles_fg(FG, t)
    img.alpha_composite(FG)
    # camera: slow push + punches
    z = 1.0 + 0.025 * ((t % 6) / 6)
    sx = sy = 0.0; ca = 0.0
    for t0, s in IMP:
        dt = t - t0
        if 0 <= dt < 0.6:
            e = math.exp(-dt * 9)
            z += 0.06 * s * e; sx += 14 * s * e * math.sin(dt * 90); sy += 10 * s * e * math.cos(dt * 77); ca += 8 * s * e
    cx, cy = W / 2 + sx, H / 2 + sy
    img = img.transform((W, H), Image.AFFINE, (1 / z, 0, cx - W / 2 / z, 0, 1 / z, cy - H / 2 / z), Image.BILINEAR)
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

# ---------- audio: soft lo-fi piano + pad, no beat ----------
def audio(path):
    SR = 44100; NS = int(SR * DUR); A = np.zeros(NS, np.float32); R = np.random.default_rng(3)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < NS: e = min(NS, i + len(sig)); A[i:e] += g * sig[:e - i]
    def mt(m): return 440 * 2 ** ((m - 69) / 12)
    def piano(f, d=2.5, g=0.1):
        x = X(d); env = np.exp(-x * 2.2) * np.clip(x / 0.008, 0, 1)
        s = np.sin(2 * np.pi * f * x) + 0.35 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x * 3) + 0.12 * np.sin(2 * np.pi * 3 * f * x) * np.exp(-x * 5)
        return s * env * g
    def pad(fs, d, g=0.03):
        x = X(d); env = np.clip(x / 1.2, 0, 1) * np.clip((d - x) / 1.2, 0, 1)
        s = sum(np.sin(2 * np.pi * f * x + 0.3 * np.sin(2 * np.pi * 0.25 * x)) + 0.5 * np.sin(2 * np.pi * f * 1.003 * x) for f in fs)
        return s * env * g
    # Fmaj7 - Em7 - Dm7 - Cmaj7 (warm, slow)
    chords = [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]]
    bar = 3.3
    mel = [72, 69, 67, None, 71, 67, 64, None, 69, 65, 64, 62, 67, 64, None, 60]
    t0 = 0.2; i = 0
    while t0 < DUR - 1.0:
        ch = chords[i % 4]
        add(pad([mt(m - 12) for m in ch[:2]] + [mt(m) for m in ch[2:]], bar + 1.2, 0.012), t0)
        add(piano(mt(ch[0] - 12), 3.0, 0.06), t0)
        for k, m in enumerate(ch[1:]):
            add(piano(mt(m), 2.6, 0.035), t0 + 0.12 * (k + 1))
        add(piano(mt(ch[2]), 2.0, 0.025), t0 + bar / 2)
        for k in range(4):
            m = mel[(i * 4 + k) % len(mel)]
            if m and i >= 1: add(piano(mt(m), 1.6, 0.03), t0 + k * bar / 4 + 0.05)
        t0 += bar; i += 1
    # SFX (discreet)
    def chime(f, d=1.4, g=0.08): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2.01 * f * x)) * np.exp(-x * 3.5) * g
    def soft_noise(d, k=60):
        n = R.normal(0, 1, int(d * SR)).astype(np.float32); c = np.cumsum(np.concatenate([np.zeros(k), n])); return (c[k:] - c[:-k]) / k
    add(chime(1318, 1.2, 0.05), 0.1)
    x = X(0.25); add(np.sin(2 * np.pi * (600 - 300 * x / 0.25) * x) * np.exp(-x * 18) * 0.12, SEED_DROP)  # plip
    for td, _ in DAYS:
        x = X(0.12); add(soft_noise(0.12, 20) * np.exp(-x * 30) * 0.25, td)  # page flip
        add(chime(988, 0.8, 0.03), td + 0.05)
    add(soft_noise(4.0, 30) * 0.05 * np.sin(np.pi * X(4.0) / 4.0), SEED_DROP + 0.4)  # water
    add(chime(392, 1.6, 0.05), NADA)
    x = X(1.0); add(soft_noise(1.0, 200) * (x / 1.0) ** 2 * 0.25, V[3] - 0.6)  # whoosh into soil
    x = X(2.5); add(np.sin(2 * np.pi * 70 * x) * np.exp(-x * 1.5) * 0.10, V[3] + 0.3)  # low rumble roots
    x = X(1.0); add(soft_noise(1.0, 120) * (x / 1.0) ** 3 * 0.3, BURST - 1.0)
    add(chime(1046, 2.0, 0.07), BURST); add(chime(1318, 2.0, 0.05), BURST + 0.08); add(chime(1568, 2.0, 0.04), BURST + 0.16)
    for k in range(6): add(chime(2093 + 200 * k, 0.6, 0.015), BURST + 0.3 + k * 0.11)
    add(chime(784, 1.5, 0.05), V[5]); add(chime(880, 1.2, 0.04), V[6]); add(chime(1046, 2.2, 0.06), V[7] + 1.3)
    fi_ = int(1.0 * SR); A[:fi_] *= np.linspace(0, 1, fi_)
    fo = int(2.0 * SR); A[-fo:] *= np.linspace(1, 0, fo)
    pk = np.max(np.abs(A)); A = A / pk * (10 ** (-18 / 20))
    st = np.stack([A, np.roll(A, 220)], 1)
    with wave.open(path, "wb") as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        for s in sys.argv[2:]:
            t = float(s); Image.fromarray(frame(int(t * FPS))).save(f"{OUT}/s_{t:05.2f}.png")
        sys.exit()
    vid = f"{OUT}/v.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    for fi in range(N):
        p.stdin.write(frame(fi).tobytes())
    p.stdin.close(); p.wait()
    audio(f"{OUT}/music.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", f"{OUT}/music.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", f"{OUT}/final.mp4"], check=True)
    print("ok")
