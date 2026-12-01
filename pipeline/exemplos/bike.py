import numpy as np, subprocess, os, sys, math, random, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

# Historinha: parque ensolarado + bicicleta — "Ninguém aprende a pedalar lendo manual."
# Duda empilha manuais no banco; Caio sobe na bike, cai, levanta e um mês depois passa voando.
W, H, FPS = 1080, 1920, 30
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
OUT = "/home/claude/bike"
os.makedirs(OUT, exist_ok=True)
random.seed(7); np.random.seed(7)

# palette: daylight park — sky blue, mint/lime greens, sand path; lilac (Duda), tomato (Caio), mustard bike, teal cap
WHITE = (255, 255, 255)
INK = (34, 26, 64)
YEL = (255, 210, 60)
LIL = (176, 134, 255)
TOM = (255, 104, 72)
TEAL = (30, 180, 170)
MINT = (130, 235, 190)
SAND = (244, 220, 176)

# ---------- timeline (vidIQ voiceover lines, voz Roberta) ----------
V = [0.0, 1.802, 3.527, 6.113, 10.397, 13.558, 17.189, 20.663, 24.294, 27.220, 29.806, 33.593]
S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11 = V[1:]
DUR = 36.4
N = int(DUR * FPS)
BOOKT = [S3 + 0.1, S3 + 1.7, S3 + 2.85]          # "um manual / depois outro / e mais outro"
FALL1 = S4 + 2.05                                 # "...e caiu"
FALL2 = S5 + 1.1                                  # "caiu de novo"
UP2 = S5 + 2.15                                   # "levantou de novo"
DAYS = [S6, S6 + 1.15, S6 + 2.3]
CAP2 = S7 + 1.9
PASS = S8 + 0.75                                  # Caio cruza o centro
WORDS = [S10 + 0.0, S10 + 0.85, S10 + 1.65, S10 + 2.6]
IMP = [(0.0, .5), (S1, .3), (S2, .3), (BOOKT[0], .3), (BOOKT[1], .35), (BOOKT[2], .4), (FALL1, .9), (FALL2, .7), (UP2, .3),
       (DAYS[0], .4), (DAYS[1], .45), (DAYS[2], .5), (S7, .35), (PASS, 1.0), (S9, .6), (WORDS[0], .35), (WORDS[1], .35),
       (WORDS[2], .35), (WORDS[3], .6), (S11, .4)]
FLASH = [(DAYS[0], .25), (DAYS[1], .25), (DAYS[2], .3), (S7, .3), (PASS, .5), (S9, .35), (WORDS[3], .3)]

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
def glow(im, color=YEL, r=18):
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
    """paste im so that its pixel (px,py) lands on (fx,fy), rotated (deg, CCW) around that pixel"""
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

# ---------- world / background ----------
GROUND = 1330
HZ = 1120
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
VIG = (1 - 0.35 * np.clip((np.sqrt((xx_ - W / 2) ** 2 + (yy_ - H * 0.47) ** 2) / (H * 0.62) - 0.45) / 0.6, 0, 1))[..., None]
SKY_A = grad([(0, (78, 160, 245)), (560, (130, 200, 255)), (HZ, (226, 244, 246)), (H, (226, 244, 246))]) * VIG
SKY_B = grad([(0, (110, 120, 220)), (560, (250, 170, 150)), (HZ, (255, 226, 170)), (H, (255, 226, 170))]) * VIG   # golden afternoon
GRAIN = [np.kron(np.random.normal(0, 3.0, (H // 2, W // 2)).astype(np.float32), np.ones((2, 2), np.float32))[..., None] for _ in range(6)]
_skyc = {}
def sky_img(gold, fi):
    q = round(gold * 12) / 12
    k = (q, fi % 6)
    if k not in _skyc:
        arr = SKY_A * (1 - q) + SKY_B * q + GRAIN[fi % 6]
        _skyc[k] = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    return _skyc[k].copy()

def cloud(w):
    S = 2; h = int(w * 0.42)
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rng = random.Random(w)
    blobs = [(0.28, 0.6, 0.22), (0.47, 0.45, 0.28), (0.68, 0.55, 0.24)]
    for bx, by, br in blobs:
        r = br * w
        d.ellipse(((bx * w - r) * S, (by * h - r) * S, (bx * w + r) * S, (by * h + r) * S), fill=(255, 255, 255, 235))
    d.rounded_rectangle((0.08 * w * S, 0.6 * h * S, 0.92 * w * S, 0.9 * h * S), int(0.15 * h * S), fill=(255, 255, 255, 235))
    return im.resize((w, h), Image.LANCZOS)
CLOUDS = [(cloud(random.randint(220, 360)), random.uniform(0, W + 400), random.uniform(330, 760), random.uniform(8, 20)) for _ in range(5)]

def hills_img():
    w = W * 2
    im = Image.new("RGBA", (w, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(x, 120 + 60 * math.sin(x / 300) + 26 * math.sin(x / 110)) for x in range(0, w + 20, 20)]
    d.polygon(pts + [(w, 420), (0, 420)], fill=(150, 214, 176))
    pts2 = [(x, 210 + 40 * math.sin(x / 220 + 2) + 18 * math.sin(x / 80)) for x in range(0, w + 20, 20)]
    d.polygon(pts2 + [(w, 420), (0, 420)], fill=(112, 196, 140))
    return im
HILLS = hills_img()

def tree(h, c1, c2, trunk=(120, 80, 60)):
    S = 2; w = int(h * 0.8)
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle(((w / 2 - h * 0.05) * S, h * 0.45 * S, (w / 2 + h * 0.05) * S, h * S), int(h * 0.03 * S), fill=trunk)
    rng = random.Random(h)
    blobs = [(0.5, 0.3, 0.3), (0.3, 0.4, 0.22), (0.7, 0.42, 0.22), (0.5, 0.48, 0.24), (0.38, 0.2, 0.18), (0.64, 0.22, 0.18)]
    for bx, by, br in blobs:
        r = br * h * 0.9
        d.ellipse(((bx * w - r) * S, (by * h - r) * S, (bx * w + r) * S, (by * h + r) * S), fill=c1)
    for bx, by, br in blobs[:4]:
        r = br * h * 0.55
        d.ellipse(((bx * w - r - h * 0.04) * S, (by * h - r - h * 0.05) * S, (bx * w + r - h * 0.04) * S, (by * h + r - h * 0.05) * S), fill=c2)
    return im.resize((w, h), Image.LANCZOS)
MIDTREES = [tree(260, (70, 160, 110), (110, 196, 120)), tree(210, (60, 146, 104), (98, 184, 112)), tree(300, (76, 168, 112), (122, 204, 126))]
MID_POS = [(i * 330 + random.uniform(-60, 60), i % 3, random.uniform(-12, 12)) for i in range(12)]
BIGTREE = tree(820, (64, 150, 96), (112, 196, 110), (110, 72, 56))

def bench_img():
    S = 2; w, h = 440, 300
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    wood = (196, 120, 70); wood2 = (226, 150, 90)
    for lx in (50, 390):
        d.rounded_rectangle(((lx - 12) * S, 100 * S, (lx + 12) * S, 300 * S), 8 * S, fill=INK)
        d.rounded_rectangle(((lx - 7) * S, 104 * S, (lx + 7) * S, 296 * S), 6 * S, fill=(80, 70, 90))
    for k, y in enumerate((10, 58)):
        d.rounded_rectangle((6 * S, y * S, (w - 6) * S, (y + 36) * S), 12 * S, fill=INK)
        d.rounded_rectangle((12 * S, (y + 5) * S, (w - 12) * S, (y + 30) * S), 9 * S, fill=wood2)
    d.rounded_rectangle((0 * S, 150 * S, w * S, 186 * S), 12 * S, fill=INK)
    d.rounded_rectangle((6 * S, 155 * S, (w - 6) * S, 180 * S), 9 * S, fill=wood)
    return im.resize((w, h), Image.LANCZOS)
BENCH = bench_img()
BENCH_X = 330          # world x of bench center
STACK_X = 640          # world x of book stack
TREE_X = 150

FLOWERS = [(random.uniform(0, W * 3), random.uniform(GROUND + 190, H), random.choice([(255, 140, 170), WHITE, YEL, (190, 150, 255)]), random.uniform(5, 9)) for _ in range(110)]
POLLEN = [dict(x=random.uniform(0, W), y=random.uniform(300, 1400), v=random.uniform(-25, -8), s=random.uniform(2, 4.5), ph=random.uniform(0, 6.28)) for _ in range(40)]
LEAVES = [dict(x=random.uniform(0, W), y=random.uniform(-200, H), v=random.uniform(90, 160), s=random.uniform(10, 16), ph=random.uniform(0, 6.28),
               c=random.choice([(255, 160, 60), (240, 110, 60), (255, 200, 70)])) for _ in range(22)]

def background(t, fi, pan=0.0, gold=0.0, darken=0.0, bench=True, leaves=False):
    im = sky_img(gold, fi)
    d = ImageDraw.Draw(im, "RGBA")
    # sun
    sx, sy = 870 - pan * 0.01, 420
    for r, a in [(230, 26), (170, 40), (120, 60)]:
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(255, 244, 190, a))
    d.ellipse((sx - 84, sy - 84, sx + 84, sy + 84), fill=(255, 236, 150, 255))
    for c, x0, y0, v in CLOUDS:
        x = (x0 + v * t - pan * 0.05) % (W + 600) - 300
        im.alpha_composite(c, (int(x - c.width / 2), int(y0)))
    oh = -(pan * 0.2) % W
    im.alpha_composite(HILLS, (int(oh - W), HZ - 230))
    for px, k, dy in MID_POS:
        x = (px - pan * 0.45) % (330 * 12) - 300
        if -300 < x < W + 300:
            tr = MIDTREES[k]; im.alpha_composite(tr, (int(x - tr.width / 2), int(HZ + 70 + dy - tr.height)))
    d = ImageDraw.Draw(im, "RGBA")
    # grass band + path
    d.rectangle((0, HZ + 40, W, H), fill=(120, 204, 104))
    d.rectangle((0, GROUND - 70, W, GROUND + 170), fill=SAND)
    d.rectangle((0, GROUND - 76, W, GROUND - 64), fill=(214, 186, 140))
    d.rectangle((0, GROUND + 166, W, GROUND + 178), fill=(214, 186, 140))
    for k in range(14):
        x = (k * 160 - pan) % (W + 160) - 80
        d.ellipse((x - 30, GROUND + 40, x + 30, GROUND + 50), fill=(226, 198, 150, 200))
    # big tree + bench (world objects)
    if bench:
        tx = TREE_X - pan
        if -500 < tx < W + 500:
            im.alpha_composite(BIGTREE, (int(tx - BIGTREE.width / 2), int(GROUND - 60 - BIGTREE.height)))
        bx = BENCH_X - pan
        if -300 < bx < W + 300:
            sh = Image.new("RGBA", (520, 60), (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse((20, 15, 500, 45), fill=(60, 80, 60, 70))
            im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (int(bx - 260), GROUND - 30))
            im.alpha_composite(BENCH, (int(bx - BENCH.width / 2), GROUND - BENCH.height + 6))
    d = ImageDraw.Draw(im, "RGBA")
    for x0, y, c, r in FLOWERS:
        x = (x0 - pan * 1.1) % (W + 40) - 20
        d.ellipse((x - r, y - r, x + r, y + r), fill=c + (230,)); d.ellipse((x - r * .35, y - r * .35, x + r * .35, y + r * .35), fill=(255, 220, 80))
    for p in POLLEN:
        y = (p["y"] + p["v"] * t) % 1200 + 250; x = (p["x"] + 30 * math.sin(t * .7 + p["ph"]) - pan * 0.3) % W
        a = int(150 + 80 * math.sin(t * 2 + p["ph"]))
        d.ellipse((x - p["s"], y - p["s"], x + p["s"], y + p["s"]), fill=(255, 250, 210, a))
    if leaves:
        for p in LEAVES:
            y = (p["y"] + p["v"] * t) % (H + 200) - 100; x = (p["x"] + 60 * math.sin(t * 1.3 + p["ph"]) - pan * 0.5) % W
            s = p["s"]; a = t * 3 + p["ph"]
            pts = [(x + math.cos(a) * s, y + math.sin(a) * s * .5), (x - math.cos(a) * s, y - math.sin(a) * s * .5)]
            d.ellipse((x - s, y - s * .55, x + s, y + s * .55), fill=p["c"] + (230,))
    if darken:
        ov = Image.new("RGBA", (W, H), (20, 16, 50, int(255 * darken))); im = im.convert("RGB").convert("RGBA"); im.alpha_composite(ov)
    return im

# ---------- characters (2-bone IK) ----------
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

DUDA = dict(top=LIL, pants=(44, 70, 120), skin=(150, 96, 70), hair=(40, 24, 30), style="bun", glasses=True, shoe=WHITE)
CAIO = dict(top=TOM, pants=(62, 96, 176), skin=(250, 205, 170), hair=(96, 58, 36), style="cap", cap=TEAL, shoe=(50, 46, 70))

def draw_person(d, S, ox, oy, cfg, hip, lean=0.0, feet=None, hands=None, expr="smile", look=0.0, lookdown=0.0, blink=False,
                plasters=0, t=0.0, extra=None, hairwind=0.0):
    def P(x, y): return ((ox + x) * S, (oy + y) * S)
    lr = math.radians(lean)
    neck = (hip[0] + math.sin(lr) * 118, hip[1] - math.cos(lr) * 118)
    sh = (neck[0] - math.sin(lr) * 0, neck[1] + 18)
    segs = []; dots = []
    if feet is None: feet = [(hip[0] - 14, 560), (hip[0] + 14, 560)]
    for k, ft in enumerate(feet):
        hp = (hip[0] + (-10 if k == 0 else 10), hip[1])
        kn, en = ik(hp, ft, 98, 98, -1)
        segs.append((hp, kn, 36, cfg["pants"])); segs.append((kn, en, 33, cfg["pants"]))
        dots.append((en[0] + 12, en[1] - 4, 25, 14, cfg["shoe"]))
    segs.append((hip, neck, 90, cfg["top"]))
    if hands is None: hands = [(sh[0] - 30, sh[1] + 128), (sh[0] + 30, sh[1] + 128)]
    hpos = []
    for k, hd in enumerate(hands):
        s0 = (sh[0] + (-24 if k == 0 else 24), sh[1])
        el, en = ik(s0, hd, 70, 66, 1)
        segs.append((s0, el, 30, cfg["top"])); segs.append((el, en, 27, cfg["skin"] if cfg.get("sleeve") else cfg["top"]))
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
    # shirt detail
    a = P(neck[0] + 4, neck[1] + 34); b = P(hip[0] + 6, hip[1] - 20)
    d.line([a, b], fill=(255, 255, 255, 90), width=int(5 * S))
    # head
    hx, hy = neck[0] + math.sin(lr) * 56, neck[1] - math.cos(lr) * 56 - 6
    R = 56
    def E(x0, y0, x1, y1, **kw): d.ellipse(((ox + x0) * S, (oy + y0) * S, (ox + x1) * S, (oy + y1) * S), **kw)
    if cfg["style"] == "bun":
        bx, by = hx - 22 - hairwind * 10, hy - R - 18
        E(bx - 34, by - 34, bx + 34, by + 34, fill=INK); E(bx - 28, by - 28, bx + 28, by + 28, fill=cfg["hair"])
    E(hx - R - 6, hy - R - 6, hx + R + 6, hy + R + 6, fill=INK)
    E(hx - R, hy - R, hx + R, hy + R, fill=cfg["skin"])
    if cfg["style"] == "bun":
        d.chord(((ox + hx - R - 2) * S, (oy + hy - R - 4) * S, (ox + hx + R + 2) * S, (oy + hy + R * 0.7) * S), 175, 360, fill=cfg["hair"])
        d.polygon([P(hx - R + 2, hy - 6), P(hx - R - 4 - hairwind * 26, hy + 34), P(hx - R + 22, hy + 8)], fill=cfg["hair"])
        # hair clip
        E(hx + 6, hy - R + 2, hx + 30, hy - R + 18, fill=YEL, outline=INK, width=int(3 * S))
    else:
        d.chord(((ox + hx - R - 4) * S, (oy + hy - R - 12) * S, (ox + hx + R + 4) * S, (oy + hy + R * 0.45) * S), 180, 360, fill=INK)
        d.chord(((ox + hx - R + 2) * S, (oy + hy - R - 6) * S, (ox + hx + R - 2) * S, (oy + hy + R * 0.32) * S), 180, 360, fill=cfg["cap"])
        d.rounded_rectangle(((ox + hx + 10) * S, (oy + hy - 24) * S, (ox + hx + R + 44) * S, (oy + hy - 8) * S), int(8 * S), fill=cfg["cap"], outline=INK, width=int(4 * S))
        E(hx - 9, hy - R - 16, hx + 9, hy - R + 2, fill=INK)
        d.polygon([P(hx - R + 2, hy - 8), P(hx - R + 6, hy + 22), P(hx - R + 24, hy - 4)], fill=cfg["hair"])
    # face
    ex = hx + 14 + look * 8; ey = hy + 12 + lookdown * 4
    for dx in (-20, 20):
        cx = ex + dx
        if blink or expr in ("laugh",):
            d.arc(((ox + cx - 11) * S, (oy + ey - 8) * S, (ox + cx + 11) * S, (oy + ey + 10) * S), 200, 340, fill=INK, width=int(5 * S))
        elif expr == "ouch":
            d.line([P(cx - 9, ey - 9), P(cx + 9, ey + 9)], fill=INK, width=int(5 * S)); d.line([P(cx - 9, ey + 9), P(cx + 9, ey - 9)], fill=INK, width=int(5 * S))
        elif expr == "shock":
            E(cx - 13, ey - 15, cx + 13, ey + 15, fill=WHITE, outline=INK, width=int(4 * S)); E(cx - 5, ey - 5, cx + 5, ey + 5, fill=INK)
        elif expr == "read":
            E(cx - 8, ey - 4, cx + 8, ey + 10, fill=INK)
            d.line([P(cx - 12, ey - 3), P(cx + 12, ey - 3)], fill=INK, width=int(4 * S))
        else:
            E(cx - 8, ey - 11, cx + 8, ey + 11, fill=INK); E(cx - 1, ey - 8, cx + 4, ey - 3, fill=WHITE)
    if cfg.get("glasses"):
        for dx in (-20, 20):
            cx = ex + dx
            E(cx - 17, ey - 16, cx + 17, ey + 16, outline=INK, width=int(5 * S))
        d.line([P(ex - 3, ey - 2), P(ex + 3, ey - 2)], fill=INK, width=int(5 * S))
    if expr == "determined":
        for dx in (-20, 20):
            cx = ex + dx; inner = -dx / abs(dx)
            d.line([P(cx - 12, ey - 22 - 4 * inner), P(cx + 12, ey - 22 + 4 * inner)], fill=INK, width=int(6 * S))
    mx, my = ex, hy + 36
    if expr in ("smile", "determined", "read"):
        d.arc(((ox + mx - 15) * S, (oy + my - 12) * S, (ox + mx + 15) * S, (oy + my + 6) * S), 20, 160, fill=INK, width=int(5 * S))
    elif expr == "laugh":
        d.chord(((ox + mx - 20) * S, (oy + my - 14) * S, (ox + mx + 20) * S, (oy + my + 18) * S), 0, 180, fill=(150, 36, 56), outline=INK, width=int(4 * S))
    elif expr in ("shock", "ouch"):
        E(mx - 11, my - 8, mx + 11, my + 16, fill=(150, 36, 56), outline=INK, width=int(4 * S))
    for dx in (-34, 34):
        E(ex + dx - 12, hy + 22, ex + dx + 12, hy + 33, fill=(255, 110, 130, 120))
    for k in range(plasters):
        px_, py_ = [(hx - 28, hy - 22), (hx + 34, hy + 30), (hx - 6, hy + 44)][k]
        ang = [25, -30, 10][k]
        pl = [(math.cos(math.radians(ang)) * u - math.sin(math.radians(ang)) * v, math.sin(math.radians(ang)) * u + math.cos(math.radians(ang)) * v)
              for u, v in [(-16, -6), (16, -6), (16, 6), (-16, 6)]]
        d.polygon([P(px_ + u, py_ + v) for u, v in pl], fill=(250, 214, 160), outline=INK, width=int(3 * S))
    if extra: extra(d, P, hpos)
    for hd in hpos:
        E(hd[0] - 15, hd[1] - 15, hd[0] + 15, hd[1] + 15, fill=INK); E(hd[0] - 10, hd[1] - 10, hd[0] + 10, hd[1] + 10, fill=cfg["skin"])
    return hpos, (hx, hy)

# ---------- bike ----------
RH = (112, 470); FH = (336, 470); BB = (214, 476); WR = 68
def draw_bike(d, S, ox, oy, ang, frame=YEL):
    def P(x, y): return ((ox + x) * S, (oy + y) * S)
    for c in (RH, FH):
        d.ellipse(((ox + c[0] - WR - 6) * S, (oy + c[1] - WR - 6) * S, (ox + c[0] + WR + 6) * S, (oy + c[1] + WR + 6) * S), fill=INK)
        d.ellipse(((ox + c[0] - WR + 9) * S, (oy + c[1] - WR + 9) * S, (ox + c[0] + WR - 9) * S, (oy + c[1] + WR - 9) * S), fill=(236, 240, 246))
        d.ellipse(((ox + c[0] - WR + 15) * S, (oy + c[1] - WR + 15) * S, (ox + c[0] + WR - 15) * S, (oy + c[1] + WR - 15) * S), fill=(0, 0, 0, 0), outline=(150, 160, 180), width=int(3 * S))
        for k in range(8):
            a = ang + k * math.pi / 4
            d.line([P(*c), P(c[0] + math.cos(a) * (WR - 12), c[1] + math.sin(a) * (WR - 12))], fill=(120, 126, 150), width=int(3 * S))
        d.ellipse(((ox + c[0] - 9) * S, (oy + c[1] - 9) * S, (ox + c[0] + 9) * S, (oy + c[1] + 9) * S), fill=INK)
    ST = (186, 362); HT = (302, 372); HB = (296, 336); GRIP = (276, 330)
    tubes = [(RH, BB), (RH, ST), (BB, ST), (BB, HT), (ST, HT), (HT, FH)]
    for a, b in tubes: d.line([P(*a), P(*b)], fill=INK, width=int(20 * S))
    for a, b in tubes: d.line([P(*a), P(*b)], fill=frame, width=int(11 * S))
    d.line([P(*HT), P(*HB)], fill=INK, width=int(14 * S)); d.line([P(*HB), P(*GRIP)], fill=INK, width=int(14 * S))
    d.line([P(*HB), P(*GRIP)], fill=(200, 205, 220), width=int(6 * S))
    d.line([P(ST[0] - 2, ST[1] + 4), P(ST[0] - 6, ST[1] - 10)], fill=INK, width=int(12 * S))
    d.rounded_rectangle(((ox + ST[0] - 34) * S, (oy + ST[1] - 24) * S, (ox + ST[0] + 22) * S, (oy + ST[1] - 8) * S), int(8 * S), fill=INK)
    # basket on the front (little flourish)
    d.ellipse(((ox + BB[0] - 18) * S, (oy + BB[1] - 18) * S, (ox + BB[0] + 18) * S, (oy + BB[1] + 18) * S), fill=INK)
    d.ellipse(((ox + BB[0] - 11) * S, (oy + BB[1] - 11) * S, (ox + BB[0] + 11) * S, (oy + BB[1] + 11) * S), fill=(200, 205, 220))
    return GRIP

CW, CH, GL = 460, 620, 540
def rider(pedal, t, expr="determined", lean=26, wave=False, plasters=0, scale=1.25, look=0.0):
    S = 2
    im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ox = 20; oy = 0
    p1 = (BB[0] + 34 * math.cos(pedal), BB[1] + 34 * math.sin(pedal)); p2 = (BB[0] - 34 * math.cos(pedal), BB[1] - 34 * math.sin(pedal))
    # far leg first (behind bike), then bike, then person
    tmp_far = p2
    grip = draw_bike(d, S, ox, oy, pedal * 0.62)
    hands = [(grip[0] + 4, grip[1] + 2), (grip[0] + 8, grip[1] - 2)]
    if wave: hands[1] = (420, 110 + 30 * math.sin(t * 16))
    draw_person(d, S, ox, oy, CAIO, (180, 340), lean=lean, feet=[p2, p1], hands=hands, expr=expr, plasters=plasters, t=t, look=look)
    d.line([((ox + p1[0] - 14) * S, (oy + p1[1]) * S), ((ox + p1[0] + 14) * S, (oy + p1[1]) * S)], fill=INK, width=int(8 * S))
    out = im.resize((int(CW * scale), int(CH * scale)), Image.LANCZOS)
    return out, ((CW / 2) * scale, GL * scale)

def caio_stand(t, expr="smile", wave=False, plasters=0, scale=1.25, bike=True, look=0.0, blink=False, hand_hip=False):
    S = 2
    im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ox = 20
    hip = (150, 352)
    grip = (276, 330)
    hands = [(hip[0] - 40, hip[1] + 6) if hand_hip else (hip[0] - 34, hip[1] + 110), (grip[0] + 4, grip[1] + 2) if bike else (hip[0] + 34, hip[1] + 110)]
    if wave: hands[0] = (hip[0] - 70 + 16 * math.sin(t * 14), 120)
    draw_person(d, S, ox, 0, CAIO, hip, lean=2, feet=[(hip[0] - 18, GL - 6), (hip[0] + 18, GL - 6)], hands=hands, expr=expr, plasters=plasters, t=t, look=look, blink=blink)
    if bike:
        draw_bike(d, S, ox, 0, 0.3)
        # redraw hand on top of grip
        hx, hy = grip[0] + 4, grip[1] + 2
        d.ellipse(((ox + hx - 15) * S, (hy - 15) * S, (ox + hx + 15) * S, (hy + 15) * S), fill=INK)
        d.ellipse(((ox + hx - 10) * S, (hy - 10) * S, (ox + hx + 10) * S, (hy + 10) * S), fill=CAIO["skin"])
    out = im.resize((int(CW * scale), int(CH * scale)), Image.LANCZOS)
    return out, ((CW / 2) * scale, GL * scale)

def open_book(cover, label=None):
    def ex(d, P, hpos):
        cx = (hpos[0][0] + hpos[1][0]) / 2 + 6; cy = (hpos[0][1] + hpos[1][1]) / 2 - 30
        S = P(1, 0)[0] - P(0, 0)[0]
        cov = [(cx - 70, cy + 6), (cx, cy + 22), (cx + 70, cy + 6), (cx + 66, cy - 58), (cx, cy - 44), (cx - 66, cy - 58)]
        d.polygon([P(*p) for p in cov], fill=cover, outline=INK, width=int(5 * S))
        for sg in (-1, 1):
            pg = [(cx, cy + 12), (cx + sg * 62, cy - 2), (cx + sg * 58, cy - 60), (cx, cy - 48)]
            d.polygon([P(*p) for p in pg], fill=(252, 250, 240), outline=INK, width=int(4 * S))
            for k in range(4):
                y0 = cy - 40 + k * 11
                d.line([P(cx + sg * 10, y0 + 2), P(cx + sg * 46, y0 - 4)], fill=(170, 170, 190), width=int(3 * S))
    return ex

def duda_seated(t, expr="read", cover=(80, 200, 255), scale=1.25, blink=False, hairwind=0.0, look=0.0, lookdown=1.0, book=True, arms_up=False):
    S = 2
    im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ox = 20
    hip = (170, 420)
    hands = [(242, 352), (282, 352)] if book else [(150, 470), (196, 470)]
    if arms_up: hands = [(120, 230), (260, 220)]
    draw_person(d, S, ox, 0, DUDA, hip, lean=6, feet=[(262, GL - 6), (290, GL - 6)], hands=hands, expr=expr, blink=blink, t=t,
                extra=open_book(cover) if book and not arms_up else None, hairwind=hairwind, look=look, lookdown=lookdown)
    out = im.resize((int(CW * scale), int(CH * scale)), Image.LANCZOS)
    return out, ((CW / 2) * scale, GL * scale)

SC = 1.1
def place(L, sprite, fx, fy, rot=0.0, shadow_a=70, sw=150):
    im, (px, py) = sprite
    if shadow_a:
        sh = Image.new("RGBA", (int(sw * 2) + 40, 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((20, 15, int(sw * 2) + 20, 45), fill=(70, 80, 60, shadow_a))
        L.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (int(fx - sh.width / 2), int(fy - 30)))
    put_pivot(L, im, px, py, fx, fy, rot)

# ---------- books ----------
BOOKCOL = [(80, 200, 255), TOM, (120, 220, 140), YEL, LIL, (255, 140, 190), TEAL, (255, 160, 70), (110, 130, 255), (240, 90, 120),
           MINT, (255, 200, 120), (150, 110, 230), (90, 190, 200), (255, 120, 90), (200, 230, 90)]
def book_sprite(i):
    rng = random.Random(i * 13)
    w = rng.randint(150, 186); h = rng.randint(34, 42)
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), 10, fill=INK)
    d.rounded_rectangle((8, 8, w * 2 - 9, h * 2 - 9), 7, fill=BOOKCOL[i % len(BOOKCOL)])
    d.rectangle((w * 2 - 34, 8, w * 2 - 9, h * 2 - 9), fill=(252, 248, 236))
    lab = T("MANUAL DA BIKE" if i % 2 == 0 else f"VOL. {i + 1}", 34, WHITE, "Black", 5)
    s = min(1.0, (w * 2 - 70) / lab.width, (h * 2 - 18) / lab.height)
    lab = lab.resize((int(lab.width * s), int(lab.height * s)), Image.LANCZOS)
    im.alpha_composite(lab, (int((w * 2 - 34) / 2 - lab.width / 2), int(h - lab.height / 2)))
    return im.resize((w, h), Image.LANCZOS)
BOOKS = [book_sprite(i) for i in range(16)]
BOOK_DX = [random.uniform(-14, 14) for _ in range(16)]

def draw_stack(L, x, n, t, popt=None, wob=0.0):
    y = GROUND + 4
    for i in range(int(math.ceil(n))):
        b = BOOKS[i]
        s = 1.0
        if popt is not None and i == int(math.ceil(n)) - 1:
            s = eback(prog(t, popt, .35))
        yy_ = y - b.height / 2
        dx = BOOK_DX[i] + wob * math.sin(t * 9 + i * 0.5) * (i / 10)
        yoff = (1 - s) * -120
        put(L, b, x + dx, yy_ + yoff, 1.0, clamp(s * 2), rot=wob * math.sin(t * 8 + i) * 0.4)
        y -= b.height - 2

# ---------- misc graphics ----------
def rrect(w, h, rad, fill, outline=None, width=0):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), rad, fill=fill, outline=outline, width=width)
    return im

def pill(text, fill=TOM, tc=WHITE, size=52, outline=INK):
    t = T(text, size, tc, "Black", stroke=0)
    im = rrect(t.width + 80, t.height + 40, (t.height + 40) // 2, fill + (255,), outline=outline, width=7)
    im.alpha_composite(t, (40, 20)); return im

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
    y = 30
    for l in lines:
        im.alpha_composite(l, (w // 2 - l.width // 2, y)); y += l.height
    return im

def wheel_img(r, ang):
    S = 2; sz = int(2 * r + 40)
    im = Image.new("RGBA", (sz * S, sz * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = sz / 2
    d.ellipse(((c - r) * S, (c - r) * S, (c + r) * S, (c + r) * S), fill=INK)
    d.ellipse(((c - r + 30) * S, (c - r + 30) * S, (c + r - 30) * S, (c + r - 30) * S), fill=(0, 0, 0, 0))
    d.ellipse(((c - r + 26) * S, (c - r + 26) * S, (c + r - 26) * S, (c + r - 26) * S), outline=YEL, width=int(12 * S))
    for k in range(12):
        a = ang + k * math.pi / 6
        d.line([(c * S, c * S), ((c + math.cos(a) * (r - 34)) * S, (c + math.sin(a) * (r - 34)) * S)], fill=(255, 255, 255, 220), width=int(6 * S))
    d.ellipse(((c - 34) * S, (c - 34) * S, (c + 34) * S, (c + 34) * S), fill=YEL, outline=INK, width=int(8 * S))
    return im.resize((sz, sz), Image.LANCZOS)

LOGO = Image.open("/home/claude/over7-videos/pipeline/OVER7_foto_perfil.png").convert("RGBA").resize((600, 600), Image.LANCZOS)
m = Image.new("L", LOGO.size, 0); ImageDraw.Draw(m).ellipse((40, 40, 560, 560), fill=255)
LOGO.putalpha(m.filter(ImageFilter.GaussianBlur(30)))

def zoomed(img, z, cx, cy):
    if abs(z - 1) < 1e-3: return img
    cx = clamp(cx, W / 2 / z, W - W / 2 / z); cy = clamp(cy, H / 2 / z, H - H / 2 / z)
    return img.transform((W, H), Image.AFFINE, (1 / z, 0, cx - W / 2 / z, 0, 1 / z, cy - H / 2 / z), Image.BICUBIC)

def stars(L, cx, cy, t, a=1.0):
    d = ImageDraw.Draw(L, "RGBA")
    for k in range(4):
        ang = t * 5 + k * math.pi / 2
        x = cx + math.cos(ang) * 70; y = cy + math.sin(ang) * 22
        r = 16
        pts = [(x + math.cos(j * math.pi / 5 - math.pi / 2) * (r if j % 2 == 0 else r * .45), y + math.sin(j * math.pi / 5 - math.pi / 2) * (r if j % 2 == 0 else r * .45)) for j in range(10)]
        d.polygon(pts, fill=YEL + (int(255 * a),), outline=INK + (int(255 * a),))

def dust(L, cx, cy, dt):
    if not (0 <= dt < 0.8): return
    d = ImageDraw.Draw(L, "RGBA")
    for k in range(9):
        a = math.pi + k * math.pi / 8
        r = 40 + dt * 260
        x = cx + math.cos(a) * r; y = cy + math.sin(a) * r * 0.35
        s = 26 * (1 - dt / 0.8) + 6
        d.ellipse((x - s, y - s, x + s, y + s), fill=(236, 214, 170, int(220 * (1 - dt / 0.8))))

DUDA_SX = BENCH_X - 40    # Duda sprite ground x (world)

def duda_at(L, pan, t, **kw):
    place(L, duda_seated(t, **kw), DUDA_SX - pan, GROUND - 4, shadow_a=0)

def ride_pose(t, speed=9.0):
    return t * speed

# ---------- scenes ----------
def scene_park(t, fi, Lt):
    """S0..S4: bench + Caio standing; S3 zoom on Duda and books"""
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pan = 0.0; z, zc = 1.0, (W / 2, H / 2)
    bg = background(t, fi, pan)
    nb = 0
    if t >= S3:
        nb = sum(1 for b in BOOKT if t >= b)
    else:
        nb = 1
    cover = BOOKS[max(0, nb - 1)]
    covcol = BOOKCOL[max(0, nb - 1)]
    if t < S1:
        z = 1.25 - 0.08 * eo(t / S1); zc = (400, 1080)
        draw_stack(L, STACK_X, 1, t)
        duda_at(L, pan, t, cover=covcol, blink=(0.9 < t < 1.03))
    elif t < S3:
        draw_stack(L, STACK_X, 1, t)
        duda_at(L, pan, t, cover=covcol, expr="smile" if t < S2 else "smile", lookdown=0.0 if t < S2 else -0.5, look=0.6,
                book=t < S1 + 0.5 or t >= S2 + 1.2, arms_up=False, blink=(2.6 < t < 2.73))
        place(L, caio_stand(t, expr="smile", wave=(S1 + 0.3 < t < S2), look=-0.4, blink=(5.1 < t < 5.23)), 860, GROUND + 6)
        z = 1.0 + 0.02 * (t - S1)
        if t >= S2:
            z = 1.04 + 0.1 * eio(prog(t, S2, 1.0)); zc = (700, 1080)
    else:
        lt = t - S3
        popt = BOOKT[nb - 1] if nb else None
        draw_stack(L, STACK_X, nb, t, popt=popt)
        duda_at(L, pan, t, cover=covcol, expr="read", blink=(lt > 3.6 and lt < 3.73))
        z = 1.0 + 0.5 * eio(prog(lt, 0, 0.7)) + 0.03 * lt; zc = (470, 1080)
    bg.alpha_composite(L)
    bg = zoomed(bg, z, *zc)
    # titles
    if t < S1:
        e = eo(prog(t, 0, .3))
        t1 = T("AINDA ESTUDANDO", 104, WHITE, "Black", 11)
        t2 = T("PRA COMEÇAR?", 132, YEL, "Black", 13)
        put(Lt, glow(t2, TOM, 22), W / 2, 580, 1, 0.55)
        put(Lt, t1, W / 2, 440, 1.0 + 0.05 * (1 - e))
        put(Lt, t2, W / 2, 580, 1.0 + 0.07 * (1 - e))
    if S1 <= t < S2:
        lt = t - S1
        put(Lt, pill("DUDA", LIL, WHITE, 66), 300, 700, eback(prog(lt, 0.0, .35)), eo(prog(lt, 0, .12)), rot=-4)
        put(Lt, pill("CAIO", TOM, WHITE, 66), 840, 640, eback(prog(lt, 0.6, .35)), eo(prog(lt, .6, .12)), rot=4)
    if S2 <= t < S3:
        lt = t - S2
        a1 = T("OS DOIS QUERIAM", 92, WHITE, "Black", 10)
        a2 = T("ANDAR DE BIKE", 128, YEL, "Black", 13)
        put(Lt, a1, W / 2, 430, 1.2 - .2 * eo(prog(lt, 0.05, .2)), eo(prog(lt, .05, .12)))
        put(Lt, glow(a2, TOM, 22), W / 2, 570, 1, .55 * eo(prog(lt, .7, .2)))
        put(Lt, a2, W / 2, 570, 1.3 - .3 * eo(prog(lt, .7, .2)), eo(prog(lt, .7, .12)))
    if S3 <= t < S4:
        lt = t - S3
        for (a, b, txt, col) in [(BOOKT[0], BOOKT[1], "UM MANUAL.", WHITE), (BOOKT[1], BOOKT[2], "DEPOIS OUTRO.", LIL), (BOOKT[2], 99, "E MAIS OUTRO.", YEL)]:
            if a <= t < b:
                q = t - a
                im = T(txt, 116, col, "Black", 12)
                put(Lt, im, W / 2, 470, 1.3 - .3 * eo(prog(q, 0, .2)), eo(prog(q, 0, .12)))
    return bg

def scene_fall(t, fi, Lt):
    """S4..S6: Caio rides, wobbles, falls; gets up, falls again, gets up"""
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pan = 1250.0
    bg = background(t, fi, pan, bench=True)
    z, zc = 1.06, (W / 2, 1080)
    X0 = 560
    if t < FALL1:
        lt = t - S4
        p = eo(prog(lt, 0, 1.7))
        x = lerp(-250, X0, p)
        wob = 6 + 10 * prog(lt, 0.8, 1.2)
        rot = wob * math.sin(lt * 7.5)
        place(L, rider(ride_pose(t, 8 * (1 - p) + 2), t, expr="shock" if lt > 1.3 else "determined", lean=22), x, GROUND + 10, rot=rot)
        z = 1.06 + 0.12 * eio(prog(lt, 1.0, 1.0)); zc = (x, 1100)
    elif t < S5:
        lt = t - FALL1
        rot = lerp(-8, -82, eo(prog(lt, 0, .25)))
        place(L, rider(0.6, t, expr="ouch", lean=22, plasters=0), X0 + 30 * eo(prog(lt, 0, .25)), GROUND + 10, rot=rot, shadow_a=50, sw=200)
        dust(L, X0 + 160, GROUND + 10, lt)
        if lt > 0.1: stars(L, X0 + 230, GROUND - 120, t, eo(prog(lt, .1, .2)))
        z = 1.18; zc = (X0 + 80, 1120)
    elif t < FALL2:
        lt = t - S5
        q = eio(prog(lt, 0.0, .7))
        rot = lerp(-82, 0, q)
        if q < 0.5:
            place(L, rider(0.6, t, expr="ouch", lean=22), X0 + 30, GROUND + 10, rot=rot, shadow_a=50, sw=200)
        else:
            place(L, caio_stand(t, expr="determined", plasters=1), X0 + 30, GROUND + 6, rot=rot * 0.6)
        z = 1.12; zc = (X0, 1100)
    elif t < UP2:
        lt = t - FALL2
        rot = lerp(-6, -84, eo(prog(lt, 0, .22)))
        place(L, rider(0.6, t, expr="ouch", lean=22, plasters=1), X0 + 40, GROUND + 10, rot=rot, shadow_a=50, sw=200)
        dust(L, X0 + 170, GROUND + 10, lt)
        if lt > 0.1: stars(L, X0 + 240, GROUND - 120, t, eo(prog(lt, .1, .2)))
        z = 1.2; zc = (X0 + 80, 1120)
    else:
        lt = t - UP2
        q = eback(prog(lt, 0.0, .5))
        place(L, caio_stand(t, expr="determined", plasters=2, hand_hip=lt > 0.5), X0 + 40, GROUND + 6, rot=lerp(-60, 0, clamp(q)))
        z = 1.12 - 0.04 * eo(prog(lt, 0.3, 1)); zc = (X0, 1100)
    bg.alpha_composite(L)
    bg = zoomed(bg, z, *zc)
    if S4 <= t < FALL1:
        lt = t - S4
        im = T("SUBIU NA BIKE...", 108, WHITE, "Black", 11)
        put(Lt, im, W / 2, 470, 1.2 - .2 * eo(prog(lt, 0.05, .2)), eo(prog(lt, .05, .12)))
    if FALL1 <= t < S5:
        lt = t - FALL1
        im = T("CAIU.", 190, TOM, "Black", 15)
        put(Lt, glow(im, WHITE, 20), W / 2, 500, 1, .4)
        put(Lt, im, W / 2, 500, 1.5 - .5 * eo(prog(lt, 0, .18)), eo(prog(lt, 0, .1)), rot=-4)
    if S5 <= t < S6:
        for (a, b, txt, col) in [(S5, FALL2, "LEVANTOU.", MINT), (FALL2, UP2, "CAIU DE NOVO.", TOM), (UP2, 99, "LEVANTOU DE NOVO.", YEL)]:
            if a <= t < b:
                q = t - a
                im = T(txt, 112, col, "Black", 12)
                put(Lt, im, W / 2, 470, 1.3 - .3 * eo(prog(q, 0, .2)), eo(prog(q, 0, .12)))
    return bg

def scene_days(t, fi, Lt):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    k = 0 if t < DAYS[1] else (1 if t < DAYS[2] else 2)
    lt = t - DAYS[k]
    pan = 2000 + (t - S6) * [380, 520, 700][k]
    gold = [0.0, 0.25, 0.55][k]
    bg = background(t, fi, pan, gold=gold, bench=False)
    wob = [9, 4, 0.8][k]
    exprs = ["shock", "determined", "laugh"]
    place(L, rider(ride_pose(t, [7, 10, 13][k]), t, expr=exprs[k], lean=[18, 24, 28][k], plasters=[2, 3, 3][k]), 540, GROUND + 10,
          rot=wob * math.sin(t * 6.5))
    d = ImageDraw.Draw(L, "RGBA")
    if k == 2:
        for j in range(6):
            y = GROUND - 120 - j * 55; x0 = 240 - (j % 2) * 60 - ((t * 900) % 200)
            d.rounded_rectangle((x0, y, x0 + 150, y + 10), 5, fill=(255, 255, 255, 170))
    bg.alpha_composite(L)
    bg = zoomed(bg, 1.08, W / 2, 1100)
    p = pill(f"DIA {[1, 3, 7][k]}", [WHITE, MINT, YEL][k], INK, 104)
    put(Lt, p, W / 2, 500, eback(prog(lt, 0, .3)), eo(prog(lt, 0, .1)), rot=[-4, 3, -2][k])
    return bg

TOPPLE = []
_rng = random.Random(5)
for i in range(14):
    TOPPLE.append((_rng.uniform(250, 900), _rng.uniform(-500, -150), _rng.uniform(-400, 400)))

def scene_month(t, fi, Lt):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pan = 0.0
    bg = background(t, fi, pan, gold=0.35, leaves=True)
    NB = 14
    if t < S8:
        lt = t - S7
        draw_stack(L, STACK_X, NB, t, wob=0.6)
        duda_at(L, pan, t, expr="read", cover=BOOKCOL[1], blink=(1.2 < lt < 1.33))
        # tiny cobweb on bench? -> sleepy dots
        z = 1.08 + 0.06 * eo(lt / 3.6); zc = (520, 1000)
        bg.alpha_composite(L); bg = zoomed(bg, z, *zc)
    else:
        lt = t - S8
        # stack: stands until Caio passes, then topples
        y = GROUND + 4
        for i in range(NB):
            b = BOOKS[i]
            by = y - b.height / 2
            dt = t - (PASS + 0.05 + i * 0.012)
            if dt > 0 and i >= 2:
                vx, vy, vr = TOPPLE[i]
                bx = STACK_X + BOOK_DX[i] + vx * dt * 0.9
                yy2 = by + vy * dt + 1500 * dt * dt
                land = GROUND - 10 - (i % 3) * 20
                rr = vr * dt
                if yy2 > land:
                    yy2 = land; rr = vr * 0.35
                    bx = STACK_X + BOOK_DX[i] + vx * min(dt, 0.6) * 0.9
                put(L, b, bx, yy2, rot=rr)
            else:
                put(L, b, STACK_X + BOOK_DX[i] + 0.6 * math.sin(t * 9 + i * 0.5) * (i / 10), by)
            y -= b.height - 2
        after = t > PASS - 0.15
        duda_at(L, pan, t, expr="shock" if after else "read", cover=BOOKCOL[1], hairwind=1.0 if after else 0.0,
                lookdown=0.0 if after else 1.0, look=0.8 if after else 0.0)
        # Caio passes in the foreground lane
        x = lerp(-420, 1500, prog(t, PASS - 0.75, 1.5))
        d = ImageDraw.Draw(L, "RGBA")
        for j in range(7):
            yl = GROUND - 30 - j * 70; xl = x - 260 - (j % 3) * 70
            d.rounded_rectangle((xl - 240, yl, xl, yl + 12), 6, fill=(255, 255, 255, 190))
        place(L, rider(t * 16, t, expr="laugh", lean=30, wave=True, plasters=3, scale=1.4), x, GROUND + 120, rot=-3)
        dust(L, x - 200, GROUND + 120, (t - (PASS - 0.2)) % 0.8 if t > PASS - 0.6 else -1)
        z = 1.0; zc = (W / 2, H / 2)
        bg.alpha_composite(L)
    # titles
    if S7 <= t < S8:
        lt = t - S7
        p = pill("1 MÊS DEPOIS", WHITE, INK, 84)
        put(Lt, p, W / 2, 420, eback(prog(lt, 0, .35)), eo(prog(lt, 0, .1)), rot=-2)
        if t >= CAP2:
            q = t - CAP2
            im = T("CAPÍTULO 2...", 118, LIL, "Black", 12)
            put(Lt, im, W / 2, 590, 1.3 - .3 * eo(prog(q, 0, .2)), eo(prog(q, 0, .12)))
    if t >= PASS - 0.1 and t < S9:
        q = t - (PASS - 0.1)
        im = T("PASSOU VOANDO!", 120, YEL, "Black", 13)
        put(Lt, glow(im, TOM, 20), W / 2, 500, 1, .5 * eo(prog(q, .1, .2)))
        put(Lt, im, W / 2, 500, 1.4 - .4 * eo(prog(q, 0, .2)), eo(prog(q, 0, .1)), rot=-3)
    return bg

def scene_phrase(t, fi, Lt):
    lt = t - S9
    bg = background(t, fi, 600 + lt * 40, gold=0.2, darken=0.35, bench=False)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cy = 930
    d = ImageDraw.Draw(L, "RGBA")
    for k in range(3):
        rr = 300 + k * 55 + 18 * math.sin(lt * 2 + k)
        d.ellipse((W / 2 - rr, cy - rr, W / 2 + rr, cy + rr), outline=(255, 220, 120, 80 - k * 22), width=5)
    wh = wheel_img(250, lt * 3.2)
    put(L, glow(wheel_img(250, 0), YEL, 30), W / 2, cy, 1, 0.5)
    put(L, wh, W / 2, cy, eback(prog(lt, 0, .5)))
    bg.alpha_composite(L)
    a1 = T("NINGUÉM APRENDE", 98, WHITE, "Black", 11)
    a2 = T("A PEDALAR", 140, YEL, "Black", 13)
    b1 = T("LENDO MANUAL.", 112, WHITE, "Black", 12)
    put(Lt, a1, W / 2, 420, 1.25 - .25 * eo(prog(lt, .05, .2)), eo(prog(lt, .05, .12)))
    put(Lt, glow(a2, TOM, 22), W / 2, 560, 1, .55 * eo(prog(lt, .55, .2)))
    put(Lt, a2, W / 2, 560, 1.25 - .25 * eo(prog(lt, .55, .2)), eo(prog(lt, .55, .12)))
    put(Lt, glow(b1, TOM, 18), W / 2, 1300, 1, .4 * eo(prog(lt, 1.3, .2)))
    put(Lt, b1, W / 2, 1300, 1.25 - .25 * eo(prog(lt, 1.3, .2)), eo(prog(lt, 1.3, .12)))
    return bg

WCOL = [(WHITE, INK), (TOM, WHITE), (MINT, INK), (YEL, INK)]
WTXT = ["SOBE.", "CAI.", "LEVANTA.", "PEDALA."]
def scene_words(t, fi, Lt):
    lt = t - S10
    bg = background(t, fi, 900 + lt * 60, gold=0.3, darken=0.3, bench=False)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # small rider crossing bottom-center, steady
    place(L, rider(t * 12, t, expr="laugh", lean=28, plasters=3, scale=0.7), lerp(300, 780, lt / 3.8), GROUND + 60, shadow_a=50, sw=90)
    bg.alpha_composite(L)
    for i, (tw, txt) in enumerate(zip(WORDS, WTXT)):
        if t >= tw:
            q = t - tw
            fill, tc = WCOL[i]
            size = 92 if i < 3 else 120
            p = pill(txt, fill, tc, size)
            y = 420 + i * 150 + (20 if i == 3 else 0)
            if i == 3: put(Lt, glow(p, YEL, 26), W / 2, y, 1, .6 * eo(prog(q, .1, .2)))
            put(Lt, p, W / 2, y, eback(prog(q, 0, .3)), eo(prog(q, 0, .1)), rot=[-3, 2, -2, 0][i])
    return bg

def scene_end(t, fi, Lt):
    lt = t - S11
    bg = background(t, fi, 1200, gold=0.3, darken=0.45, bench=False)
    s1 = T("SEGUE", 190, WHITE, "Black", 12); s2 = T("PRA MAIS", 150, YEL, "Black", 12)
    fade = 1 - eo(prog(lt, 1.15, .2))
    put(Lt, s1, W / 2, 780, 1.3 - .3 * eo(prog(lt, 0, .2)), eo(prog(lt, 0, .15)) * fade)
    put(Lt, s2, W / 2, 970, 1.3 - .3 * eo(prog(lt, .2, .2)), eo(prog(lt, .2, .15)) * fade)
    if lt > 1.3:
        l2 = lt - 1.3
        put(Lt, LOGO, W / 2, 820, 0.85 * eback(prog(l2, 0, .5)), eo(prog(l2, 0, .2)))
        h = T("@over7oficial", 64, WHITE, "ExtraBold", 8)
        put(Lt, h, W / 2, 1180, 1, eo(prog(l2, .3, .3)))
    return bg

def compose(t, fi):
    Lt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < S4: img = scene_park(t, fi, Lt)
    elif t < S6: img = scene_fall(t, fi, Lt)
    elif t < S7: img = scene_days(t, fi, Lt)
    elif t < S9: img = scene_month(t, fi, Lt)
    elif t < S10: img = scene_phrase(t, fi, Lt)
    elif t < S11: img = scene_words(t, fi, Lt)
    else: img = scene_end(t, fi, Lt)
    img.alpha_composite(Lt)
    return img

def frame(fi):
    t = fi / FPS
    img = compose(t, fi)
    # wipe transitions
    for tc, dur in ((S4, .35), (S6, .3), (S7, .35)):
        if tc <= t < tc + dur:
            p = eio((t - tc) / dur)
            prev = compose(tc - 0.01, fi)
            m = Image.new("L", (W, H), 0); xx = p * (W + 300)
            ImageDraw.Draw(m).polygon([(0, 0), (xx, 0), (xx - 300, H), (0, H)], fill=255)
            prev.paste(img, (0, 0), m); img = prev
    if S9 <= t < S9 + 0.45:
        p = eio((t - S9) / 0.45)
        prev = compose(S9 - 0.01, fi)
        m = Image.new("L", (W, H), 0); rr = p * 1200
        ImageDraw.Draw(m).ellipse((W / 2 - rr, 930 - rr, W / 2 + rr, 930 + rr), fill=255)
        prev.paste(img, (0, 0), m); img = prev
        ImageDraw.Draw(img, "RGBA").ellipse((W / 2 - rr, 930 - rr, W / 2 + rr, 930 + rr), outline=(255, 220, 120, 200), width=10)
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

# ---------- audio: lo-fi Rhodes + warm pad + soft guitar plucks + birds, no beat ----------
def audio(path):
    SR = 44100; NS = int(SR * DUR); A = np.zeros(NS, np.float32); R = np.random.default_rng(3)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < NS: e = min(NS, i + len(sig)); A[i:e] += g * sig[:e - i]
    def mt(m): return 440 * 2 ** ((m - 69) / 12)
    def rhodes(f, d=2.6, g=0.05):
        x = X(d); env = np.exp(-x * 1.5) * np.clip(x / 0.006, 0, 1)
        trem = 1 + 0.12 * np.sin(2 * np.pi * 4.5 * x)
        s = np.sin(2 * np.pi * f * x + 0.8 * np.sin(2 * np.pi * f * x) * np.exp(-x * 4)) + 0.2 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x * 3)
        return s * env * trem * g
    def pad(fs, d, g=0.03):
        x = X(d); env = np.clip(x / 1.4, 0, 1) * np.clip((d - x) / 1.4, 0, 1)
        s = sum(np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * f * 1.004 * x) + 0.3 * np.sin(2 * np.pi * f * 0.996 * x) for f in fs)
        return s * env * g
    def pluck(f, d=1.6, g=0.05):
        n = int(d * SR); p = max(2, int(SR / f))
        buf = R.uniform(-1, 1, p).astype(np.float32); out = np.zeros(n, np.float32)
        for i in range(n):
            out[i] = buf[i % p]
            buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.996
        return out * g
    def soft_noise(n, k=60):
        z = R.normal(0, 1, n).astype(np.float32); c = np.cumsum(np.concatenate([np.zeros(k), z])); return (c[k:] - c[:-k]) / k
    # F major lo-fi: Bbmaj7 - Am7 - Gm7 - Fmaj7(add9), ~ 72 bpm feel, no drums
    chords = [[46, 57, 62, 65, 69], [45, 55, 60, 64, 67], [43, 53, 58, 62, 65], [41, 52, 57, 60, 67]]
    bar = 3.2
    mel = [72, None, 69, 67, 69, None, 72, 74, 72, None, 70, 69, 67, None, 65, 67]
    t0 = 0.05; i = 0
    while t0 < DUR - 0.6:
        ch = chords[i % 4]
        add(pad([mt(m) for m in ch[1:4]], bar + 1.4, 0.010), t0)
        add(rhodes(mt(ch[0]), 3.0, 0.05), t0)
        for j, m in enumerate(ch[1:]):
            add(rhodes(mt(m), 2.6, 0.022), t0 + 0.03 * j)
        add(rhodes(mt(ch[2]), 1.8, 0.016), t0 + bar * 0.5 + 0.1)
        for k in range(4):
            m = mel[(i * 4 + k) % len(mel)]
            if m and i >= 1: add(pluck(mt(m), 1.4, 0.035), t0 + k * bar / 4 + 0.02)
        t0 += bar; i += 1
    x = X(DUR)[:NS]; n = soft_noise(NS, 300)
    A += n * (0.4 + 0.6 * (0.5 + 0.5 * np.sin(2 * np.pi * x / 9.0))) * 0.025   # soft breeze
    def chirp(t0, g=0.01):
        for k in range(R.integers(2, 4)):
            d = 0.09; xx = X(d); f0 = R.uniform(2800, 3600)
            s = np.sin(2 * np.pi * (f0 * xx + 3000 * xx * xx)) * np.sin(np.pi * xx / d)
            add(s * g, t0 + k * 0.13)
    for tb in [1.0, 4.2, 8.8, 12.5, 16.0, 21.5, 26.0]:
        chirp(tb)
    def chime(f, d=1.2, g=0.05): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2.01 * f * x)) * np.exp(-x * 3.5) * g
    def whoosh(d, g, up=True):
        n = soft_noise(int(d * SR), 90); x = X(d)[:len(n)]; e = (x / d) ** 2 if up else np.sin(np.pi * x / d)
        return n * e * g
    def thud(g=0.12):
        x = X(0.4); return np.sin(2 * np.pi * (90 - 40 * x) * x) * np.exp(-x * 12) * g
    def page(g=0.06):
        n = R.normal(0, 1, int(0.18 * SR)).astype(np.float32); x = X(0.18)[:len(n)]
        hp = np.diff(np.concatenate([[0], n])); return hp * np.sin(np.pi * x / 0.18) ** 2 * g
    def bell(t0, g=0.035):
        for k in range(2):
            add(chime(2350, 0.5, g) + chime(3100, 0.5, g * .5), t0 + k * 0.16)
    def pop(f=700, g=0.05): x = X(0.12); return np.sin(2 * np.pi * (f + 900 * x) * x) * np.exp(-x * 30) * g
    add(whoosh(0.8, 0.25, False), 0.0); add(chime(1046, 1.2, 0.035), 0.1)
    add(pop(800), S1 + 0.02); add(pop(950), S1 + 0.62); bell(S1 + 0.4)
    add(chime(1318, 1.0, 0.03), S2 + 0.7)
    for b in BOOKT: add(page(0.08), b); add(pop(600, 0.04), b + 0.05)
    tt = S4
    while tt < FALL1: add(soft_noise(int(0.05 * SR), 20) * 0.02, tt); tt += 0.2
    for tf in (FALL1, FALL2):
        add(thud(0.14), tf); add(whoosh(0.3, 0.15, True), tf - 0.3)
        for k in range(3): add(chime(1760 + 220 * k, 0.4, 0.015), tf + 0.15 + k * 0.08)
    add(chime(880, 0.8, 0.03), S5 + 0.1); add(chime(988, 0.8, 0.03), UP2)
    for k, td in enumerate(DAYS):
        add(whoosh(0.35, 0.18, True), td - 0.3); add(chime([784, 880, 1046][k], 1.0, 0.04), td)
    add(chime(660, 1.4, 0.03), S7); add(page(0.06), CAP2)
    bell(PASS - 0.8, 0.04); add(whoosh(1.0, 0.45, False), PASS - 0.5)
    for k in range(6): add(page(0.04), PASS + 0.1 + k * 0.07)
    add(thud(0.06), PASS + 0.5)
    add(whoosh(0.5, 0.2), S9 - 0.4); add(chime(1046, 2.0, 0.05), S9); add(chime(1318, 2.0, 0.035), S9 + 0.1)
    for k, tw in enumerate(WORDS): add(pop(700 + 120 * k, 0.05), tw)
    add(chime(1568, 1.6, 0.04), WORDS[3]); bell(S11 + 1.3, 0.03)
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
