import numpy as np, subprocess, os, sys, math, random, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# NOTÍCIA DO DIA 02/12/2026 — 13º salário vai colocar R$ 399,1 bi na economia (Dieese).
# Média R$ 3.720/pessoa; 2ª parcela até 18/12 (dia 20 é domingo) e vem com desconto de INSS/IR;
# janeiro chega com IPVA, IPTU, material escolar → dica: quita a dívida mais cara + separa pra janeiro.
W, H, FPS = 1080, 1920, 30
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
OUT = "/home/claude/decimo"
os.makedirs(OUT, exist_ok=True)
random.seed(13); np.random.seed(13)

# palette: vinho/bordô natalino + dourado + menta + creme
WHITE = (255, 255, 255)
INK = (40, 10, 26)
GOLD = (255, 204, 74)
MINT = (94, 226, 176)
CREAM = (255, 244, 224)
RED = (255, 84, 96)
WINE = (122, 22, 56)

# ---------- timeline (vidIQ voiceover lines, voz Roberta) ----------
V = [0.0, 3.553, 8.150, 12.016, 19.017, 24.503, 30.145, 33.228]
S1, S2, S3, S4, S5, S6, S7 = V[1:]
S3B = S3 + 3.55          # "e vem menor..."
IPVA_T, IPTU_T, MAT_T = S4 + 2.05, S4 + 2.85, S4 + 3.7
TIP2 = S5 + 3.0          # "e separa uma parte..."
SEGUE = S6 + 1.75        # "Segue pra mais!"
LOGO_T = S7 + 0.25
DUR = S7 + 2.6
N = int(DUR * FPS)
IMP = [(0.0, .6), (0.45, .5), (S1, .35), (S1 + 0.9, .5), (S2, .4), (S2 + 0.5, .4), (S3, .3), (S3 + 1.9, .4), (S3 + 2.5, .4),
       (S3B, .35), (S3B + 1.3, .45), (S3B + 2.1, .45), (S4, .3), (IPVA_T, .6), (IPTU_T, .6), (MAT_T, .7), (S5, .35),
       (S5 + 2.2, .7), (TIP2, .35), (S6, .35), (SEGUE, .5), (LOGO_T, .4)]
FLASH = [(0.0, .35), (S1, .2), (S2, .25), (S4, .2), (S5, .25), (SEGUE, .3)]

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
def glow(im, color=GOLD, r=22):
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

def rrect(w, h, rad, fill, outline=None, width=0):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), rad, fill=fill, outline=outline, width=width)
    return im

def pill(text, fill=GOLD, tc=INK, size=50, outline=INK):
    t = T(text, size, tc, "Black", stroke=0)
    im = rrect(t.width + 80, t.height + 40, (t.height + 40) // 2, fill + (255,), outline=outline, width=7)
    im.alpha_composite(t, (40, 20)); return im

# ---------- background: vinho com luzes de Natal desfocadas + palco ----------
FLOOR = 1430
xx_, yy_ = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
def make_bg(c_center, c_edge, c_floor):
    r = np.sqrt(((xx_ - W / 2) / W) ** 2 + ((yy_ - H * 0.42) / H) ** 2 * 1.4)
    k = np.clip(r / 0.75, 0, 1)[..., None]
    arr = np.array(c_center, np.float32) * (1 - k) + np.array(c_edge, np.float32) * k
    fl = (yy_ >= FLOOR)[..., None]
    fk = np.clip((yy_ - FLOOR) / (H - FLOOR), 0, 1)[..., None]
    floor = np.array(c_floor, np.float32) * (1 - 0.5 * fk)
    arr = np.where(fl, floor, arr)
    # spotlight
    sp = np.exp(-(((xx_ - W / 2) / 420) ** 2 + ((yy_ - FLOOR - 60) / 120) ** 2))[..., None]
    arr = arr + sp * 60
    vig = (1 - 0.45 * np.clip((np.sqrt((xx_ - W / 2) ** 2 + (yy_ - H * 0.47) ** 2) / (H * 0.6) - 0.4) / 0.6, 0, 1))[..., None]
    return arr * vig
BG_A = make_bg((150, 36, 70), (46, 8, 26), (70, 16, 36))
BG_B = make_bg((26, 96, 86), (8, 30, 34), (14, 48, 46))     # janeiro / dica: verde-petróleo
GRAIN = [np.kron(np.random.normal(0, 3.2, (H // 2, W // 2)).astype(np.float32), np.ones((2, 2), np.float32))[..., None] for _ in range(6)]
_bgc = {}
def bg_img(which, fi):
    k = (which, fi % 6)
    if k not in _bgc:
        base = BG_A if which == "a" else BG_B
        _bgc[k] = Image.fromarray(np.clip(base + GRAIN[fi % 6], 0, 255).astype(np.uint8)).convert("RGBA")
    return _bgc[k].copy()

def bokeh_sprite(r, col):
    im = Image.new("RGBA", (r * 4, r * 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((r, r, 3 * r, 3 * r), fill=col + (120,), outline=col + (200,), width=3)
    return im.filter(ImageFilter.GaussianBlur(r * 0.25))
BOKEH_COLS = [GOLD, (255, 150, 110), CREAM, MINT]
BOKEH = [dict(x=random.uniform(0, W), y=random.uniform(150, 1350), v=random.uniform(6, 18), ph=random.uniform(0, 6.28),
              im=bokeh_sprite(random.randint(14, 42), random.choice(BOKEH_COLS))) for _ in range(26)]
# string of christmas lights at top
LIGHTS = [(x, 250 + 40 * math.sin(x / 170) + 30 * (1 - math.cos(2 * math.pi * x / W)), random.choice([GOLD, RED, MINT, CREAM])) for x in range(-20, W + 40, 64)]

def background(t, fi, which="a"):
    im = bg_img(which, fi)
    for b in BOKEH:
        y = (b["y"] - b["v"] * t) % 1300 + 100
        x = b["x"] + 14 * math.sin(t * 0.6 + b["ph"])
        a = 0.55 + 0.45 * math.sin(t * 1.3 + b["ph"])
        put(im, b["im"], x, y, 1, a * (0.8 if which == "a" else 0.5))
    d = ImageDraw.Draw(im, "RGBA")
    pts = [(x, y) for x, y, c in LIGHTS]
    d.line(pts, fill=(30, 10, 20, 200), width=4)
    for i, (x, y, c) in enumerate(LIGHTS):
        on = 0.6 + 0.4 * math.sin(t * 3 + i * 1.7)
        d.ellipse((x - 22, y - 8, x + 22, y + 36), fill=c + (int(50 * on),))
        d.ellipse((x - 9, y + 4, x + 9, y + 26), fill=c + (int(255 * on),))
    d.line([(0, FLOOR), (W, FLOOR)], fill=(255, 220, 160, 60), width=3)
    return im

# ---------- character: Rafa (camisa menta, calça azul-marinho, cabelo crespo curto) ----------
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

RAFA = dict(top=MINT, pants=(36, 46, 96), skin=(158, 102, 72), hair=(34, 22, 24), shoe=CREAM)
CW, CH, GL = 400, 620, 560
HIP = (200, 352)

def draw_person(d, S, cfg, hip, lean=0.0, feet=None, hands=None, expr="smile", look=0.0, blink=False):
    def P(x, y): return (x * S, y * S)
    def E(x0, y0, x1, y1, **kw): d.ellipse((x0 * S, y0 * S, x1 * S, y1 * S), **kw)
    lr = math.radians(lean)
    neck = (hip[0] + math.sin(lr) * 118, hip[1] - math.cos(lr) * 118)
    sh = (neck[0], neck[1] + 18)
    segs = []; dots = []
    if feet is None: feet = [(hip[0] - 22, GL), (hip[0] + 22, GL)]
    for k, ft in enumerate(feet):
        hp = (hip[0] + (-12 if k == 0 else 12), hip[1])
        kn, en = ik(hp, ft, 102, 102, -1 if k else 1)
        segs.append((hp, kn, 38, cfg["pants"])); segs.append((kn, en, 35, cfg["pants"]))
        dots.append((en[0] + (12 if k else -12), en[1] - 4, 26, 14, cfg["shoe"]))
    segs.append((hip, neck, 92, cfg["top"]))
    if hands is None: hands = [(sh[0] - 40, sh[1] + 130), (sh[0] + 40, sh[1] + 130)]
    hpos = []
    for k, hd in enumerate(hands):
        s0 = (sh[0] + (-26 if k == 0 else 26), sh[1])
        el, en = ik(s0, hd, 72, 68, 1 if k == 0 else -1)
        segs.append((s0, el, 31, cfg["top"])); segs.append((el, en, 27, cfg["skin"]))
        hpos.append(en)
    for p1, p2, w, c in segs:
        d.line([P(*p1), P(*p2)], fill=INK, width=int((w + 12) * S))
        for p in (p1, p2):
            r = (w + 12) / 2 * S; q = P(*p); d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=INK)
    for x, y, rx, ry, c in dots:
        E(x - rx - 6, y - ry - 6, x + rx + 6, y + ry + 6, fill=INK)
    for p1, p2, w, c in segs:
        d.line([P(*p1), P(*p2)], fill=c, width=int(w * S))
        for p in (p1, p2):
            r = w / 2 * S; q = P(*p); d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=c)
    for x, y, rx, ry, c in dots:
        E(x - rx, y - ry, x + rx, y + ry, fill=c)
    # collar + pocket
    d.polygon([P(neck[0] - 22, neck[1] + 4), P(neck[0], neck[1] + 30), P(neck[0] + 22, neck[1] + 4)], fill=(60, 180, 140))
    d.rounded_rectangle((P(neck[0] + 8, neck[1] + 50)[0], P(0, neck[1] + 50)[1], P(neck[0] + 34, 0)[0], P(0, neck[1] + 74)[1]), int(4 * S), outline=(60, 180, 140), width=int(4 * S))
    # head
    hx, hy = neck[0] + math.sin(lr) * 58, neck[1] - math.cos(lr) * 58 - 6
    R = 58
    # curly hair puffs behind
    for ang in range(150, 395, 22):
        a = math.radians(ang)
        cx, cy = hx + math.cos(a) * (R + 4), hy - 8 + math.sin(a) * (R + 2) * 0.95
        if cy < hy + 6:
            E(cx - 24, cy - 24, cx + 24, cy + 24, fill=INK)
    E(hx - R - 6, hy - R - 6, hx + R + 6, hy + R + 6, fill=INK)
    E(hx - R, hy - R, hx + R, hy + R, fill=cfg["skin"])
    for ang in range(150, 395, 22):
        a = math.radians(ang)
        cx, cy = hx + math.cos(a) * (R + 4), hy - 8 + math.sin(a) * (R + 2) * 0.95
        if cy < hy + 6:
            E(cx - 18, cy - 18, cx + 18, cy + 18, fill=cfg["hair"])
    d.chord(((hx - R + 2) * S, (hy - R - 2) * S, (hx + R - 2) * S, (hy + R * 0.2) * S), 185, 355, fill=cfg["hair"])
    # ears
    E(hx - R - 10, hy + 2, hx - R + 12, hy + 26, fill=INK); E(hx - R - 6, hy + 6, hx - R + 10, hy + 22, fill=cfg["skin"])
    E(hx + R - 12, hy + 2, hx + R + 10, hy + 26, fill=INK); E(hx + R - 10, hy + 6, hx + R + 6, hy + 22, fill=cfg["skin"])
    ex = hx + look * 10; ey = hy + 14
    for dx in (-22, 22):
        cx = ex + dx
        if blink or expr == "laugh":
            d.arc(((cx - 11) * S, (ey - 8) * S, (cx + 11) * S, (ey + 10) * S), 200, 340, fill=INK, width=int(5 * S))
        elif expr == "shock":
            E(cx - 14, ey - 16, cx + 14, ey + 16, fill=WHITE, outline=INK, width=int(4 * S)); E(cx - 5 + look * 4, ey - 5, cx + 5 + look * 4, ey + 5, fill=INK)
        else:
            E(cx - 8, ey - 11, cx + 8, ey + 11, fill=INK); E(cx - 1, ey - 8, cx + 4, ey - 3, fill=WHITE)
    if expr in ("worry", "think"):
        for dx in (-22, 22):
            cx = ex + dx; s_ = 1 if dx < 0 else -1
            d.line([P(cx - 12, ey - 20 + 5 * s_), P(cx + 12, ey - 20 - 5 * s_)], fill=INK, width=int(5 * S))
    if expr == "shock":
        for dx in (-22, 22):
            d.arc(((ex + dx - 14) * S, (ey - 34) * S, (ex + dx + 14) * S, (ey - 18) * S), 200, 340, fill=INK, width=int(5 * S))
    mx, my = ex, hy + 38
    if expr in ("smile",):
        d.arc(((mx - 16) * S, (my - 12) * S, (mx + 16) * S, (my + 6) * S), 20, 160, fill=INK, width=int(5 * S))
    elif expr == "laugh":
        d.chord(((mx - 22) * S, (my - 14) * S, (mx + 22) * S, (my + 20) * S), 0, 180, fill=(150, 36, 56), outline=INK, width=int(4 * S))
    elif expr == "shock":
        E(mx - 12, my - 8, mx + 12, my + 18, fill=(150, 36, 56), outline=INK, width=int(4 * S))
    elif expr == "worry":
        d.arc(((mx - 14) * S, (my - 2) * S, (mx + 14) * S, (my + 14) * S), 200, 340, fill=INK, width=int(5 * S))
    elif expr == "think":
        d.line([P(mx - 12, my + 2), P(mx + 10, my - 2)], fill=INK, width=int(5 * S))
    for dx in (-36, 36):
        E(ex + dx - 12, hy + 24, ex + dx + 12, hy + 35, fill=(255, 110, 130, 110))
    for hd in hpos:
        E(hd[0] - 16, hd[1] - 16, hd[0] + 16, hd[1] + 16, fill=INK); E(hd[0] - 11, hd[1] - 11, hd[0] + 11, hd[1] + 11, fill=cfg["skin"])
    return hpos

def rafa(t, expr="smile", hands=None, lean=0.0, look=0.0, bob=True, feet=None):
    S = 2
    im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    hip = (HIP[0], HIP[1] + (3 * math.sin(t * 5) if bob else 0))
    blink = (t % 3.1) < 0.1
    draw_person(d, S, RAFA, hip, lean=lean, feet=feet, hands=hands, expr=expr, look=look, blink=blink and expr not in ("shock",))
    return im.resize((CW, CH), Image.LANCZOS)

def place(L, sprite, fx, fy, sc=1.0, shadow=True):
    if shadow:
        sh = Image.new("RGBA", (int(300 * sc) + 40, 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((20, 15, int(300 * sc) + 20, 45), fill=(10, 0, 6, 110))
        L.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (int(fx - sh.width / 2), int(fy - 30)))
    im = sprite.resize((int(CW * sc), int(CH * sc)), Image.LANCZOS) if sc != 1 else sprite
    L.alpha_composite(im, (int(fx - CW / 2 * sc), int(fy - GL * sc)))
def lw(fx, fy, sc, p):  # local sprite coords -> world
    return fx + (p[0] - CW / 2) * sc, fy + (p[1] - GL) * sc

# ---------- props ----------
def bill_sprite(w=180):
    h = int(w * 0.48); S = 2
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * S - 1, h * S - 1), 12 * S, fill=INK)
    d.rounded_rectangle((5 * S, 5 * S, (w - 5) * S, (h - 5) * S), 9 * S, fill=(120, 214, 150))
    d.rounded_rectangle((14 * S, 14 * S, (w - 14) * S, (h - 14) * S), 6 * S, outline=(70, 160, 100), width=3 * S)
    d.ellipse(((w / 2 - h * 0.26) * S, (h * 0.24) * S, (w / 2 + h * 0.26) * S, (h * 0.76) * S), fill=(80, 170, 110))
    f = F(int(h * 0.3 * S), "Black")
    d.text((22 * S, h * 0.5 * S), "R$", font=f, fill=(40, 110, 70), anchor="lm")
    return im.resize((w, h), Image.LANCZOS)
BILL = bill_sprite()
BILLS = [dict(x=random.uniform(60, W - 60), y0=random.uniform(-1400, -100), v=random.uniform(380, 620), r0=random.uniform(0, 360),
              rv=random.uniform(-160, 160), sw=random.uniform(30, 80), ph=random.uniform(0, 6.28), s=random.uniform(0.6, 1.05)) for _ in range(34)]

def coin_sprite(r=34):
    S = 2; im = Image.new("RGBA", (r * 2 * S + 8, r * 2 * S + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((4, 4, r * 2 * S + 4, r * 2 * S + 4), fill=INK)
    d.ellipse((10, 10, r * 2 * S - 2, r * 2 * S - 2), fill=GOLD)
    d.ellipse((r * 0.5 * S, r * 0.5 * S, r * 1.5 * S + 8, r * 1.5 * S + 8), outline=(220, 150, 30), width=3 * S)
    d.text((r * S + 4, r * S + 4), "$", font=F(int(r * 1.0 * S), "Black"), fill=(200, 130, 20), anchor="mm")
    return im.resize((r * 2 + 4, r * 2 + 4), Image.LANCZOS)
COIN = coin_sprite()

def envelope(w, label="13º", open_p=0.0, sub=None):
    S = 2; h = int(w * 0.64)
    top = int(h * 0.55)
    im = Image.new("RGBA", ((w + 20) * S, (h + top + 20) * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ox, oy = 10 * S, (top + 10) * S
    # flap (open = rotates up)
    fy = oy + (h * 0.55 * S) * (1 - 2 * open_p) if open_p < 1 else oy - h * 0.55 * S
    fy = oy + h * 0.55 * S - open_p * h * 1.1 * S
    flap = [(ox, oy), (ox + w * S, oy), (ox + w * S / 2, fy)]
    if open_p > 0.5:
        d.polygon(flap, fill=(236, 210, 170), outline=INK)
        d.line(flap + [flap[0]], fill=INK, width=8 * S // 2)
    d.rounded_rectangle((ox, oy, ox + w * S, oy + h * S), 18 * S, fill=INK)
    d.rounded_rectangle((ox + 8 * S, oy + 8 * S, ox + (w - 8) * S, oy + (h - 8) * S), 12 * S, fill=CREAM)
    d.line([(ox + 10 * S, oy + h * S - 12 * S), (ox + w * S / 2, oy + h * 0.5 * S), (ox + (w - 10) * S, oy + h * S - 12 * S)], fill=(214, 190, 150), width=5 * S)
    if open_p <= 0.5:
        d.polygon(flap, fill=(244, 226, 196))
        d.line(flap, fill=INK, width=8 * S // 2)
        d.line([flap[1], flap[2], flap[0]], fill=INK, width=4 * S)
    # seal
    cx, cy = ox + w * S / 2, oy + h * 0.56 * S
    r = h * 0.3 * S
    d.ellipse((cx - r - 6 * S, cy - r - 6 * S, cx + r + 6 * S, cy + r + 6 * S), fill=INK)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=RED)
    d.text((cx, cy), label, font=F(int(r * 0.95), "Black"), fill=WHITE, anchor="mm", stroke_width=int(3 * S), stroke_fill=INK)
    if sub:
        d.text((cx, oy + h * 0.15 * S), sub, font=F(int(h * 0.1 * S), "Black"), fill=WINE, anchor="mm")
    return im.resize((w + 20, h + top + 20), Image.LANCZOS)
_envc = {}
def env_c(w, label="13º", open_p=0.0, sub=None):
    k = (w, label, round(open_p * 20), sub)
    if k not in _envc: _envc[k] = envelope(w, label, round(open_p * 20) / 20, sub)
    return _envc[k]

def calendar_sprite(circle=0.0, cross=0.0):
    S = 2; w, h = 780, 700
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * S, h * S), 40 * S, fill=INK)
    d.rounded_rectangle((8 * S, 8 * S, (w - 8) * S, (h - 8) * S), 34 * S, fill=CREAM)
    d.rounded_rectangle((8 * S, 8 * S, (w - 8) * S, 130 * S), 34 * S, fill=RED)
    d.rectangle((8 * S, 90 * S, (w - 8) * S, 130 * S), fill=RED)
    d.text((w / 2 * S, 70 * S), "DEZEMBRO 2026", font=F(56 * S, "Black"), fill=WHITE, anchor="mm")
    days = "DSTQQSS"
    cw = (w - 60) / 7; x0 = 30
    for i, c in enumerate(days):
        d.text(((x0 + cw * i + cw / 2) * S, 170 * S), c, font=F(34 * S, "Black"), fill=(150, 60, 80) if i == 0 else (120, 90, 100), anchor="mm")
    pos = {}
    for day in range(1, 32):
        idx = day + 1   # Dec 1 2026 = terça (col 2)
        r_, c_ = divmod(idx, 7)
        cx = (x0 + cw * c_ + cw / 2); cy = 235 + r_ * 92
        pos[day] = (cx, cy)
        col = (150, 60, 80) if c_ == 0 else INK
        d.text((cx * S, cy * S), str(day), font=F(44 * S, "ExtraBold"), fill=col, anchor="mm")
    if circle > 0:
        cx, cy = pos[18]
        d.arc(((cx - 46) * S, (cy - 42) * S, (cx + 46) * S, (cy + 42) * S), -90, -90 + 360 * circle, fill=(30, 170, 120), width=9 * S)
    if cross > 0:
        cx, cy = pos[20]
        p1 = clamp(cross * 2); p2 = clamp(cross * 2 - 1)
        d.line([((cx - 34) * S, (cy - 34) * S), ((cx - 34 + 68 * p1) * S, (cy - 34 + 68 * p1) * S)], fill=RED, width=10 * S)
        if p2 > 0: d.line([((cx + 34) * S, (cy - 34) * S), ((cx + 34 - 68 * p2) * S, (cy - 34 + 68 * p2) * S)], fill=RED, width=10 * S)
    return im.resize((w, h), Image.LANCZOS), pos
_calc = {}
def cal_c(circle, cross):
    k = (round(circle * 24), round(cross * 24))
    if k not in _calc: _calc[k] = calendar_sprite(k[0] / 24, k[1] / 24)
    return _calc[k]

def boleto(label, col, w=420):
    S = 2; h = 250
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * S, h * S), 22 * S, fill=INK)
    d.rounded_rectangle((7 * S, 7 * S, (w - 7) * S, (h - 7) * S), 17 * S, fill=WHITE)
    d.rounded_rectangle((7 * S, 7 * S, (w - 7) * S, 70 * S), 17 * S, fill=col)
    d.rectangle((7 * S, 45 * S, (w - 7) * S, 70 * S), fill=col)
    d.text((w / 2 * S, 40 * S), "BOLETO · JAN", font=F(26 * S, "Black"), fill=WHITE, anchor="mm")
    d.text((w / 2 * S, 128 * S), label, font=F((62 if len(label) < 8 else 40) * S, "Black"), fill=INK, anchor="mm")
    rnd = random.Random(label)
    x = 30
    while x < w - 30:
        bw = rnd.choice([3, 3, 5, 8])
        d.rectangle((x * S, 175 * S, (x + bw) * S, 228 * S), fill=INK); x += bw + rnd.choice([3, 5, 6])
    return im.resize((w, h), Image.LANCZOS)
BOLETOS = [boleto("IPVA", (230, 120, 40)), boleto("IPTU", (70, 120, 220)), boleto("MATERIAL ESCOLAR", (200, 60, 120), 500)]

def card_sprite(crack=0.0):
    S = 2; w, h = 560, 350
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * S, h * S), 36 * S, fill=INK)
    d.rounded_rectangle((8 * S, 8 * S, (w - 8) * S, (h - 8) * S), 30 * S, fill=(60, 40, 90))
    d.polygon([(8 * S, 200 * S), ((w - 8) * S, 80 * S), ((w - 8) * S, (h - 8) * S), (8 * S, (h - 8) * S)], fill=(80, 56, 120))
    d.rounded_rectangle((50 * S, 90 * S, 140 * S, 160 * S), 12 * S, fill=GOLD)
    d.text((50 * S, 230 * S), "•••• •••• •••• 13", font=F(36 * S, "Bold"), fill=CREAM, anchor="lm")
    d.text(((w - 40) * S, 300 * S), "JUROS ALTOS", font=F(30 * S, "Black"), fill=RED, anchor="rm")
    return im.resize((w, h), Image.LANCZOS)
CARD = card_sprite()

def jar_sprite(fill_p):
    S = 2; w, h = 360, 420
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((40 * S, 10 * S, (w - 40) * S, 70 * S), 14 * S, fill=INK)
    d.rounded_rectangle((48 * S, 18 * S, (w - 48) * S, 62 * S), 10 * S, fill=(200, 150, 60))
    d.rounded_rectangle((10 * S, 60 * S, (w - 10) * S, (h - 4) * S), 60 * S, fill=INK)
    d.rounded_rectangle((18 * S, 68 * S, (w - 18) * S, (h - 12) * S), 54 * S, fill=(200, 240, 235, 255))
    # coins inside
    top = (h - 14) - fill_p * 250
    if fill_p > 0:
        d.rounded_rectangle((20 * S, top * S, (w - 20) * S, (h - 14) * S), 50 * S, fill=GOLD)
        for r_ in range(int((h - 14 - top) // 26)):
            y = h - 30 - r_ * 26
            d.arc((30 * S, (y - 12) * S, (w - 30) * S, (y + 12) * S), 0, 180, fill=(220, 150, 30), width=3 * S)
    d.line([(60 * S, 100 * S), (60 * S, (h - 60) * S)], fill=(255, 255, 255, 160), width=12 * S)
    d.rounded_rectangle((60 * S, 170 * S, (w - 60) * S, 250 * S), 14 * S, fill=WHITE, outline=INK, width=5 * S)
    d.text((w / 2 * S, 210 * S), "JANEIRO", font=F(46 * S, "Black"), fill=WINE, anchor="mm")
    return im.resize((w, h), Image.LANCZOS)
_jc = {}
def jar_c(p):
    k = round(p * 16)
    if k not in _jc: _jc[k] = jar_sprite(k / 16)
    return _jc[k]

LOGO = Image.open("/home/claude/over7-videos/pipeline/OVER7_foto_perfil.png").convert("RGBA").resize((600, 600), Image.LANCZOS)
_m = Image.new("L", LOGO.size, 0); ImageDraw.Draw(_m).ellipse((40, 40, 560, 560), fill=255)
LOGO.putalpha(_m.filter(ImageFilter.GaussianBlur(30)))

def sparkles(L, cx, cy, t, n=10, rad=300, col=GOLD, a=1.0):
    d = ImageDraw.Draw(L, "RGBA")
    for i in range(n):
        ang = i * 2 * math.pi / n + t * 0.8
        r = rad * (0.75 + 0.25 * math.sin(t * 3 + i))
        x, y = cx + math.cos(ang) * r, cy + math.sin(ang) * r * 0.8
        s = 10 + 6 * math.sin(t * 6 + i * 2)
        d.polygon([(x, y - s * 2), (x + s * 0.5, y), (x, y + s * 2), (x - s * 0.5, y)], fill=col + (int(220 * a),))
        d.polygon([(x - s * 2, y), (x, y + s * 0.5), (x + s * 2, y), (x, y - s * 0.5)], fill=col + (int(220 * a),))

def rain_bills(L, t, t0, a=1.0, speed=1.0):
    lt = t - t0
    for b in BILLS:
        y = b["y0"] + b["v"] * lt * speed
        if -200 < y < H + 200:
            x = b["x"] + b["sw"] * math.sin(lt * 2.2 + b["ph"])
            put(L, BILL, x, y, b["s"], a, b["r0"] + b["rv"] * lt)

def selo(L, t, a=1.0):
    p = pill("NOTÍCIA DO DIA · 02/12", GOLD, INK, 46)
    put(L, p, W / 2, 380, 0.9 + 0.1 * eback(prog(t, 0.05, .4)), a)
    # red live dot
    d = ImageDraw.Draw(L, "RGBA")
    on = 0.5 + 0.5 * math.sin(t * 6)
    x0 = W / 2 - p.width * 0.5 + 6
    d.ellipse((x0 - 30, 362, x0 - 2, 390), fill=RED + (int(255 * on * a),))

# ---------- scenes ----------
def scene_hook(t, fi, L):
    bg = background(t, fi, "a")
    rain_bills(bg, t, -0.5, 0.9)
    selo(L, t)
    num = T("399", 330, GOLD, "Anton", 12)
    pulse = 1 + 0.06 * math.exp(-t * 5) * math.sin(t * 20) + 0.015 * math.sin(t * 4)
    put(L, glow(num, GOLD, 30), W / 2 + 60, 640, pulse, 0.3 + 0.35 * prog(t, 0.3, .4))
    put(L, T("R$", 120, WHITE, "Black", 10), 180, 580, 1, 1)
    put(L, num, W / 2 + 60, 640, pulse, 1)
    put(L, T("BILHÕES", 150, WHITE, "Black", 12), W / 2, 850, 1 + 0.04 * math.exp(-t * 4) * math.sin(t * 18), 1)
    put(L, T("vão entrar na economia", 54, CREAM, "ExtraBold", 7), W / 2, 975, 1, eo(prog(t, 0.6, .3)))
    sparkles(L, W / 2 + 40, 700, t, 12, 420, GOLD, 0.4 + 0.6 * prog(t, 0.3, .4))
    # Rafa embaixo, chocado, bracos pra cima pegando notas
    up = 0.5 + 0.5 * math.sin(t * 7)
    hands = [(HIP[0] - 86, 120 + 14 * up), (HIP[0] + 86, 120 + 14 * (1 - up))]
    place(L, rafa(t, "shock", hands=hands, look=0.0), W / 2, 1440, 0.8)
    return bg

def scene_econ(t, fi, L):
    lt = t - S1
    bg = background(t, fi, "a")
    put(L, T("13º SALÁRIO", 120, WHITE, "Black", 10), W / 2, 470, 1.2 - 0.2 * eback(prog(lt, 0, .35)), eo(prog(lt, 0, .2)))
    put(L, T("2026", 70, GOLD, "Black", 8), W / 2, 580, 1, eo(prog(lt, 0.2, .3)))
    op = eio(prog(lt, 0.8, .4))
    ey = lerp(-300, 980, eback(prog(lt, 0, .55)))
    env = env_c(520, "13º", op)
    # bills fountain
    if lt > 0.9:
        d_ = lt - 0.9
        for i in range(16):
            ph = (d_ * 0.9 + i / 16) % 1.0
            ang = -math.pi / 2 + (i % 8 - 3.5) * 0.17
            sp = 900
            x = W / 2 + math.cos(ang) * sp * ph * 0.9
            y = ey - 120 + math.sin(ang) * sp * ph + 1200 * ph * ph
            put(bg, BILL, x, y, 0.7, 1 - ph * 0.6, (i * 37 + d_ * 200) % 360)
    put(L, env, W / 2, ey, 1, 1, 3 * math.sin(lt * 3))
    put(L, T("NA ECONOMIA ESTE ANO", 64, MINT, "Black", 8), W / 2, 1260, 1, eo(prog(lt, 1.5, .3)))
    put(L, pill("FONTE: DIEESE", CREAM, INK, 40), W / 2, 1365, 1, eo(prog(lt, 2.6, .3)))
    return bg

def scene_media(t, fi, L):
    lt = t - S2
    bg = background(t, fi, "a")
    v = int(3720 * eo(prog(lt, 0.2, 1.3)))
    s = f"R$ {v // 1000}.{v % 1000:03d}" if v >= 1000 else f"R$ {v}"
    put(L, glow(T("R$ 3.720", 200, GOLD, "Anton", 10), GOLD, 26), W / 2, 540, 1, 0.5 * prog(lt, 1.4, .3))
    put(L, T(s, 200, GOLD, "Anton", 10), W / 2, 540, 1.2 - 0.2 * eback(prog(lt, 0, .4)), eo(prog(lt, 0, .2)))
    put(L, T("EM MÉDIA, POR PESSOA", 62, WHITE, "Black", 8), W / 2, 700, 1, eo(prog(lt, 0.5, .3)))
    sc = 1.15; fx, fy = W / 2, 1440
    hands = [(HIP[0] - 60, 380), (HIP[0] + 60, 380)]
    sp = rafa(t, "laugh", hands=hands)
    place(L, sp, fx, fy, sc)
    hx, hy = lw(fx, fy, sc, (HIP[0], 380))
    put(L, env_c(260, "13º", 1.0), hx, hy - 20, 1, 1, -4 + 3 * math.sin(lt * 4))
    # coins popping
    for i, dv in enumerate([-3, -2.2, -1.5, 1.5, 2.2, 3]):
        ph = ((lt - 0.4) * 0.8 + i / 6) % 1.0
        if lt > 0.4:
            x = hx + dv * 110 * ph
            y = hy - 60 - 300 * ph + 520 * ph * ph
            put(L, COIN, x, y, 0.9, 1 - ph ** 3)
    if lt > 1.4: sparkles(L, W / 2, 540, t, 10, 360, GOLD, prog(lt, 1.4, .3))
    return bg

def scene_cal(t, fi, L):
    lt = t - S3
    bg = background(t, fi, "a")
    put(L, T("2ª PARCELA", 120, WHITE, "Black", 10), W / 2, 450, 1.2 - 0.2 * eback(prog(lt, 0, .35)), eo(prog(lt, 0, .2)))
    cal, pos = cal_c(eio(prog(lt, 1.9, .5)), eio(prog(lt, 2.5, .4)))
    cy = lerp(1300, 900, eback(prog(lt, 0.1, .5)))
    put(L, cal, W / 2, cy, 1, eo(prog(lt, 0.1, .2)), 0)
    put(L, T("ATÉ SEXTA, 18/12", 80, GOLD, "Black", 10), W / 2, 1310, 1, eo(prog(lt, 1.9, .3)))
    if lt > 2.6: put(L, pill("DIA 20 É DOMINGO", RED, WHITE, 40), W / 2, 1410, eback(prog(lt, 2.6, .35)), 1)
    return bg

def scene_menor(t, fi, L):
    lt = t - S3B
    bg = background(t, fi, "a")
    put(L, T("E VEM MENOR", 120, WHITE, "Black", 10), W / 2, 470, 1.2 - 0.2 * eback(prog(lt, 0, .35)), eo(prog(lt, 0, .2)))
    shrink = 1 - 0.14 * eback(prog(lt, 1.3, .35)) - 0.14 * eback(prog(lt, 2.1, .35))
    env = env_c(560, "2ª", 0.0, "PARCELA")
    put(L, env, W / 2, 930, shrink * (1 + 0.02 * math.sin(lt * 4)), 1)
    for k, (lab, t0, side) in enumerate([("– INSS", 1.3, -1), ("– IMPOSTO DE RENDA", 2.1, 1)]):
        if lt > t0:
            p = prog(lt, t0, .7)
            x = W / 2 + side * 140 * eo(p) if k == 0 else W / 2 + 60 * eo(p)
            y = (760 if k == 0 else 1150) - 30 * eo(p)
            put(L, pill(lab, RED, WHITE, 46), x if k else W / 2 - 200 * eo(p), y, eback(prog(lt, t0, .3)), 1, side * 5)
            # bite bits
            for i in range(6):
                q = prog(lt, t0, .6)
                bx = W / 2 + side * 200 + math.cos(i) * 160 * q
                by = 930 + math.sin(i * 2) * 120 * q + 300 * q * q
                put(L, BILL, bx, by, 0.35, 1 - q, i * 60 + q * 300)
    put(L, T("descontos na 2ª parcela", 50, CREAM, "ExtraBold", 7), W / 2, 1340, 1, eo(prog(lt, 2.5, .3)))
    return bg

def scene_jan(t, fi, L):
    lt = t - S4
    bg = background(t, fi, "b")
    put(L, pill("JANEIRO 2027", MINT, INK, 46), W / 2, 380, eback(prog(lt, 0, .35)), 1)
    put(L, T("JÁ VEM AÍ", 120, WHITE, "Black", 10), W / 2, 520, 1.2 - 0.2 * eback(prog(lt, 0.2, .35)), eo(prog(lt, 0.2, .2)))
    land = [(IPVA_T, 0, 245, 800, -8), (IPTU_T, 1, 835, 800, 7), (MAT_T, 2, 815, 1160, -5)]
    shock = lt > IPVA_T - S4
    # Rafa recua
    sc = 1.05; fx, fy = W / 2, 1440
    hands = [(HIP[0] - 80, 160), (HIP[0] + 80, 160)] if shock else None
    place(L, rafa(t, "shock" if shock else "worry", hands=hands, look=-0.4 if not shock else 0), fx, fy, sc)
    for tt, i, x, y, r in land:
        if t > tt - 0.35:
            p = prog(t, tt - 0.35, 0.35)
            yy = lerp(-200, y, eo(p) if p < 1 else 1)
            bounce = 0 if p < 1 else 18 * math.exp(-(t - tt) * 8) * math.sin((t - tt) * 30)
            put(L, BOLETOS[i], x, yy + bounce, 0.95 if i < 2 else 0.82, 1, r)
    return bg

def scene_dica(t, fi, L):
    lt = t - S5
    bg = background(t, fi, "b")
    put(L, pill("A DICA", GOLD, INK, 56), W / 2, 380, eback(prog(lt, 0, .35)), 1)
    l2 = t - TIP2
    if l2 < 0:
        a = 1
        put(L, T("1. QUITA PRIMEIRO", 88, WHITE, "Black", 10), W / 2, 520, 1, eo(prog(lt, 0.2, .3)))
        put(L, T("A DÍVIDA MAIS CARA", 88, GOLD, "Black", 10), W / 2, 630, 1, eo(prog(lt, 0.5, .3)))
        cr = prog(lt, 2.2, .3)
        if cr <= 0:
            put(L, CARD, W / 2, 1020, 1 - 0.03 * math.sin(lt * 8), eo(prog(lt, 0.4, .3)), -6 + 2 * math.sin(lt * 2))
        else:
            # card splits in two halves falling
            left = CARD.crop((0, 0, CARD.width // 2, CARD.height)); right = CARD.crop((CARD.width // 2, 0, CARD.width, CARD.height))
            put(L, left, W / 2 - 140 - 120 * eo(cr), 1020 + 200 * cr * cr, 1, 1 - cr * 0.3, 20 * eo(cr))
            put(L, right, W / 2 + 140 + 120 * eo(cr), 1020 + 200 * cr * cr, 1, 1 - cr * 0.3, -20 * eo(cr))
            put(L, pill("QUITADA ✓" if False else "QUITADA!", MINT, INK, 54), W / 2, 1020, eback(prog(lt, 2.3, .3)), 1)
    else:
        put(L, T("2. SEPARA UMA PARTE", 82, WHITE, "Black", 10), W / 2 - 600 * (1 - eo(prog(l2, 0, .35))), 520, 1, 1)
        put(L, T("PRAS CONTAS DE JANEIRO", 76, MINT, "Black", 10), W / 2 + 600 * (1 - eo(prog(l2, 0.15, .35))), 630, 1, 1)
        fillp = clamp((l2 - 0.4) / 2.0) * 0.8
        put(L, jar_c(fillp), 690, 1170, 1, eo(prog(l2, 0, .3)))
        sc = 0.95; fx, fy = 330, 1440
        dropping = 0.5 + 0.5 * math.sin(l2 * 8)
        hands = [(HIP[0] - 40, 330), (HIP[0] + 150, 150 + 20 * dropping)]
        place(L, rafa(t, "smile", hands=hands, look=0.6, lean=6), fx, fy, sc)
        for i in range(6):
            tt = 0.4 + i * 0.32
            if l2 > tt:
                q = prog(l2, tt, .45)
                if q < 1:
                    put(L, COIN, lerp(560, 690, q), lerp(880, 1060, q * q), 0.8, 1)
    return bg

def scene_q(t, fi, L):
    lt = t - S6
    bg = background(t, fi, "a")
    put(L, T("E O SEU 13º", 110, WHITE, "Black", 10), W / 2, 500, 1.2 - 0.2 * eback(prog(lt, 0, .35)), eo(prog(lt, 0, .2)))
    put(L, T("JÁ TEM DESTINO?", 104, GOLD, "Black", 10), W / 2, 640, 1.2 - 0.2 * eback(prog(lt, 0.5, .35)), eo(prog(lt, 0.5, .2)))
    sc = 1.05; fx, fy = W / 2, 1440
    hands = [(HIP[0] - 30, 300), (HIP[0] + 70, 210)]
    place(L, rafa(t, "think", hands=hands, look=0.5), fx, fy, sc)
    hx, hy = lw(fx, fy, sc, (HIP[0] - 30, 300))
    put(L, env_c(220, "13º", 0.0), hx - 10, hy - 10, 1, 1, 8)
    for i, (dx, dy) in enumerate([(170, -560), (230, -650), (120, -690)]):
        put(L, T("?", 90 - i * 14, MINT, "Black", 8), fx + dx, fy + dy + 8 * math.sin(lt * 4 + i), 1, eo(prog(lt, 0.6 + i * 0.2, .3)))
    return bg

def scene_end(t, fi, L):
    lt = t - SEGUE
    bg = background(t, fi, "a")
    rain_bills(bg, t, SEGUE - 1.0, 0.5, 0.6)
    fade = 1 - eo(prog(t, LOGO_T - 0.1, .25))
    put(L, T("SEGUE", 190, WHITE, "Black", 12), W / 2, 780, 1.3 - .3 * eo(prog(lt, 0, .2)), eo(prog(lt, 0, .15)) * fade)
    put(L, T("PRA MAIS", 150, GOLD, "Black", 12), W / 2, 970, 1.3 - .3 * eo(prog(lt, .2, .2)), eo(prog(lt, .2, .15)) * fade)
    if t > LOGO_T:
        l2 = t - LOGO_T
        put(L, LOGO, W / 2, 820, 0.85 * eback(prog(l2, 0, .5)), eo(prog(l2, 0, .2)))
        put(L, T("@over7oficial", 64, WHITE, "ExtraBold", 8), W / 2, 1180, 1, eo(prog(l2, .3, .3)))
    return bg

def compose(t, fi):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < S1: img = scene_hook(t, fi, L)
    elif t < S2: img = scene_econ(t, fi, L)
    elif t < S3: img = scene_media(t, fi, L)
    elif t < S3B: img = scene_cal(t, fi, L)
    elif t < S4: img = scene_menor(t, fi, L)
    elif t < S5: img = scene_jan(t, fi, L)
    elif t < S6: img = scene_dica(t, fi, L)
    elif t < SEGUE: img = scene_q(t, fi, L)
    else: img = scene_end(t, fi, L)
    img.alpha_composite(L)
    return img

def frame(fi):
    t = fi / FPS
    img = compose(t, fi)
    for tc, dur in ((S3, .35), (S3B, .3), (S4, .4), (S5, .35), (S6, .35)):
        if tc <= t < tc + dur:
            p = eio((t - tc) / dur)
            prev = compose(tc - 0.01, fi)
            m = Image.new("L", (W, H), 0); xx = p * (W + 300)
            ImageDraw.Draw(m).polygon([(0, 0), (xx, 0), (xx - 300, H), (0, H)], fill=255)
            prev.paste(img, (0, 0), m); img = prev
    z = 1.0 + 0.025 * ((t % 4) / 4)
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
    if t < 0.08: fl = 0.0   # frame 0 limpo (hook legível)
    if fl > .01: arr = (arr.astype(np.float32) * (1 - fl) + 255 * fl).astype(np.uint8)
    if t > DUR - 0.5: arr = (arr.astype(np.float32) * clamp((DUR - t) / 0.5)).astype(np.uint8)
    return arr

# ---------- audio: caixinha de música + celesta + pad quente (natalino suave), sem batida ----------
def audio(path):
    SR = 44100; NS = int(SR * DUR); A = np.zeros(NS, np.float32); R = np.random.default_rng(5)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < NS: e = min(NS, i + len(sig)); A[i:e] += g * sig[:e - i]
    def mt(m): return 440 * 2 ** ((m - 69) / 12)
    def bellv(f, d=1.8, g=0.04):
        x = X(d); env = np.exp(-x * 2.6) * np.clip(x / 0.004, 0, 1)
        return (np.sin(2 * np.pi * f * x) + 0.35 * np.sin(2 * np.pi * 2.0 * f * x) * np.exp(-x * 4) + 0.15 * np.sin(2 * np.pi * 3.01 * f * x) * np.exp(-x * 6)) * env * g
    def epiano(f, d=2.6, g=0.04):
        x = X(d); env = np.exp(-x * 1.4) * np.clip(x / 0.006, 0, 1)
        return (np.sin(2 * np.pi * f * x + 0.6 * np.sin(2 * np.pi * f * x) * np.exp(-x * 4))) * env * g
    def pad(fs, d, g=0.03):
        x = X(d); env = np.clip(x / 1.2, 0, 1) * np.clip((d - x) / 1.2, 0, 1)
        s = sum(np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * f * 1.003 * x) + 0.3 * np.sin(2 * np.pi * f * 0.997 * x) for f in fs)
        return s * env * g
    def soft_noise(n, k=60):
        z = R.normal(0, 1, n).astype(np.float32); c = np.cumsum(np.concatenate([np.zeros(k), z])); return (c[k:] - c[:-k]) / k
    # D major: Dmaj7 - Bm7 - Gmaj7 - A(sus4->A)
    chords = [[50, 57, 61, 66, 69], [47, 54, 57, 62, 66], [43, 54, 59, 62, 66], [45, 57, 62, 64, 69]]
    mel = [81, 78, 76, 78, None, 74, 76, 78, 79, 78, 76, None, 74, 73, 74, 76]
    bar = 3.0; t0 = 0.05; i = 0
    while t0 < DUR - 0.5:
        ch = chords[i % 4]
        add(pad([mt(m) for m in ch[1:4]], bar + 1.2, 0.009), t0)
        add(epiano(mt(ch[0]), 2.8, 0.045), t0)
        for j, m in enumerate(ch[1:]):
            add(epiano(mt(m), 2.4, 0.016), t0 + 0.03 * j)
        for k in range(4):
            m = mel[(i * 4 + k) % len(mel)]
            if m: add(bellv(mt(m), 1.5, 0.022), t0 + k * bar / 4 + 0.02)
        t0 += bar; i += 1
    def chime(f, d=1.2, g=0.05): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2.01 * f * x)) * np.exp(-x * 3.5) * g
    def whoosh(d, g, up=True):
        n = soft_noise(int(d * SR), 90); x = X(d)[:len(n)]; e = (x / d) ** 2 if up else np.sin(np.pi * x / d)
        return n * e * g
    def thud(g=0.1): x = X(0.35); return np.sin(2 * np.pi * (110 - 50 * x) * x) * np.exp(-x * 14) * g
    def pop(f=700, g=0.05): x = X(0.12); return np.sin(2 * np.pi * (f + 900 * x) * x) * np.exp(-x * 30) * g
    def coin(t0, g=0.03):
        add(chime(2637, 0.4, g) + chime(3520, 0.4, g * 0.6), t0)
    def paper(g=0.05):
        n = R.normal(0, 1, int(0.2 * SR)).astype(np.float32); x = X(0.2)[:len(n)]
        hp = np.diff(np.concatenate([[0], n])); return hp * np.sin(np.pi * x / 0.2) ** 2 * g
    add(chime(1175, 1.4, 0.045), 0.02); add(whoosh(0.6, 0.2, False), 0.0)
    for k in range(8): coin(0.1 + k * 0.11, 0.02)
    add(pop(800), 0.45)
    add(whoosh(0.5, 0.18), S1 - 0.3); add(paper(0.06), S1 + 0.8); add(chime(1568, 1.2, 0.035), S1 + 0.9)
    add(pop(900, 0.04), S1 + 2.6)
    add(whoosh(0.4, 0.16), S2 - 0.3)
    for k in range(10): coin(S2 + 0.3 + k * 0.13, 0.016)
    add(chime(1760, 1.4, 0.04), S2 + 1.5)
    add(whoosh(0.4, 0.15), S3 - 0.2); add(paper(0.05), S3 + 0.2)
    add(chime(1318, 0.9, 0.035), S3 + 1.9); add(pop(500, 0.05), S3 + 2.5)
    add(pop(600, 0.05), S3B + 1.3); add(pop(520, 0.05), S3B + 2.1)
    add(whoosh(0.5, 0.18), S4 - 0.3)
    for tt in (IPVA_T, IPTU_T, MAT_T): add(whoosh(0.35, 0.12), tt - 0.35); add(thud(0.1), tt); add(paper(0.04), tt)
    add(whoosh(0.4, 0.15), S5 - 0.3); add(chime(1046, 1.0, 0.035), S5 + 0.05)
    add(pop(400, 0.06), S5 + 2.2); add(chime(1568, 1.2, 0.035), S5 + 2.3)
    add(whoosh(0.4, 0.14), TIP2 - 0.2)
    for i in range(6): coin(TIP2 + 0.4 + i * 0.32 + 0.45, 0.025)
    add(chime(988, 1.2, 0.03), S6 + 0.5)
    add(whoosh(0.5, 0.2), SEGUE - 0.4); add(chime(1175, 1.6, 0.04), SEGUE); add(chime(1568, 1.6, 0.03), LOGO_T)
    fi_ = int(0.4 * SR); A[:fi_] *= np.linspace(0.3, 1, fi_)
    fo = int(2.0 * SR); A[-fo:] *= np.linspace(1, 0, fo)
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
