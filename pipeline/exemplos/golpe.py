import numpy as np, subprocess, os, sys, math, random, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# NOTÍCIA DO DIA 05/12/2026 — Golpes digitais: estudo INCC + GASA (divulgado 04/12) — prejuízo médio R$ 1.287 por vítima,
# 81% foram alvo de tentativa em 12 meses, 16,5 milhões perderam dinheiro; ligação (53%) e mensagem (49%).
# Fontes: Exame, Times Brasil, Metro 1. Dica: desconfia de pressa, confirma por outro canal, limite no Pix.
W, H, FPS = 1080, 1920, 30
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
OUT = "/home/claude/golpe"
os.makedirs(OUT, exist_ok=True)
random.seed(1287); np.random.seed(1287)

# palette: azul-petróleo noturno + ciano + laranja-alerta + amarelo + lima (proteção)
WHITE = (255, 255, 255)
INK = (8, 18, 30)
CYAN = (90, 230, 255)
ORANGE = (255, 140, 48)
YELLOW = (255, 222, 64)
LIME = (190, 250, 90)
RED = (255, 72, 96)
CREAM = (250, 244, 228)
GOLD = YELLOW

# ---------- timeline (vidIQ voiceover lines, voz Roberta) ----------
V = [0.0, 4.598, 11.128, 15.177, 22.021, 28.447, 35.448, 39.079]
S1, S2, S3, S4, S5, S6, S7 = V[1:]
SEGUE = S6 + 2.05
LOGO_T = S7 + 0.2
DUR = S7 + 2.4
N = int(DUR * FPS)
IMP = [(0.0, .6), (S1, .4), (S1 + 2.6, .3), (S2, .4), (S2 + 1.4, .5), (S3, .3), (S3 + 1.3, .35), (S3 + 2.4, .35), (S3 + 3.6, .45),
       (S3 + 4.7, .45), (S3 + 5.7, .45), (S4, .3), (S4 + 1.1, .35), (S4 + 2.9, .35), (S4 + 4.3, .6), (S5, .3), (S5 + 1.2, .3),
       (S5 + 2.6, .3), (S5 + 5.0, .35), (S5 + 5.3, .5), (S6, .4), (SEGUE, .5), (LOGO_T, .4)]
FLASH = [(0.0, .35), (S1, .2), (S2, .25), (S4 + 4.3, .2), (S5, .25), (SEGUE, .3)]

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
    d.polygon([P(neck[0] - 22, neck[1] + 4), P(neck[0], neck[1] + 30), P(neck[0] + 22, neck[1] + 4)], fill=cfg['collar'])
    # hoodie strings
    d.line([P(neck[0] - 10, neck[1] + 24), P(neck[0] - 12, neck[1] + 64)], fill=WHITE, width=int(4 * S)); d.line([P(neck[0] + 10, neck[1] + 24), P(neck[0] + 12, neck[1] + 64)], fill=WHITE, width=int(4 * S))
    # head
    hx, hy = neck[0] + math.sin(lr) * 58, neck[1] - math.cos(lr) * 58 - 6
    R = 58
    # bun on top + head
    E(hx - 34 - 6, hy - R - 52 - 6, hx + 34 + 6, hy - R + 10 + 6, fill=INK)
    E(hx - 34, hy - R - 52, hx + 34, hy - R + 10, fill=cfg["hair"])
    E(hx - R - 6, hy - R - 6, hx + R + 6, hy + R + 6, fill=INK)
    E(hx - R, hy - R, hx + R, hy + R, fill=cfg["skin"])
    d.chord(((hx - R + 2) * S, (hy - R - 2) * S, (hx + R - 2) * S, (hy + R * 0.25) * S), 180, 360, fill=cfg["hair"])
    d.chord(((hx - R - 4) * S, (hy - R - 4) * S, (hx + R + 4) * S, (hy + R + 30) * S), 150, 215, fill=cfg["hair"])
    d.chord(((hx - R - 4) * S, (hy - R - 4) * S, (hx + R + 4) * S, (hy + R + 30) * S), 325, 390, fill=cfg["hair"])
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


GABI = dict(top=(250, 206, 48), collar=(214, 160, 20), pants=(92, 62, 156), skin=(226, 172, 132), hair=(52, 32, 26), shoe=WHITE)
CW, CH, GL = 400, 620, 560
HIP = (200, 352)

def gabi(t, expr="smile", hands=None, lean=0.0, look=0.0, bob=True, feet=None):
    S = 2
    im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    hip = (HIP[0], HIP[1] + (3 * math.sin(t * 5) if bob else 0))
    blink = (t % 3.3) < 0.1
    hp = draw_person(d, S, GABI, hip, lean=lean, feet=feet, hands=hands, expr=expr, look=look, blink=blink and expr not in ("shock",))
    return im.resize((CW, CH), Image.LANCZOS), [(x / S * S, y) for x, y in hp]

def place(L, sprite, fx, fy, sc=1.0, shadow=True):
    if shadow:
        sh = Image.new("RGBA", (int(300 * sc) + 40, 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((20, 15, int(300 * sc) + 20, 45), fill=(0, 6, 12, 120))
        L.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (int(fx - sh.width / 2), int(fy - 30)))
    im = sprite.resize((int(CW * sc), int(CH * sc)), Image.LANCZOS) if sc != 1 else sprite
    L.alpha_composite(im, (int(fx - CW / 2 * sc), int(fy - GL * sc)))
def lw(fx, fy, sc, p):
    return fx + (p[0] - CW / 2) * sc, fy + (p[1] - GL) * sc

# ---------- background: noite azul-petróleo com bolhas de mensagem e anzóis flutuando ----------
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
    sp = np.exp(-(((xx_ - W / 2) / 420) ** 2 + ((yy_ - FLOOR - 60) / 120) ** 2))[..., None]
    arr = arr + sp * 55
    vig = (1 - 0.5 * np.clip((np.sqrt((xx_ - W / 2) ** 2 + (yy_ - H * 0.47) ** 2) / (H * 0.6) - 0.4) / 0.6, 0, 1))[..., None]
    return arr * vig
BG_A = make_bg((24, 78, 110), (6, 14, 34), (10, 32, 52))
BG_B = make_bg((20, 112, 84), (4, 30, 26), (10, 52, 42))     # proteção: verde-esmeralda
GRAIN = [np.kron(np.random.normal(0, 3.2, (H // 2, W // 2)).astype(np.float32), np.ones((2, 2), np.float32))[..., None] for _ in range(6)]
_bgc = {}
def bg_img(which, fi):
    k = (which, fi % 6)
    if k not in _bgc:
        base = BG_A if which == "a" else BG_B
        _bgc[k] = Image.fromarray(np.clip(base + GRAIN[fi % 6], 0, 255).astype(np.uint8)).convert("RGBA")
    return _bgc[k].copy()

def bubble_sprite(w, col):
    h = int(w * 0.55)
    im = Image.new("RGBA", (w + 20, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, w + 10, h + 10), h // 2.5, fill=col + (70,), outline=col + (140,), width=3)
    d.polygon([(30, h + 5), (24, h + 32), (60, h + 8)], fill=col + (70,))
    for i in range(3):
        d.ellipse((w / 2 - 40 + i * 40 - 7, h / 2 + 10 - 7, w / 2 - 40 + i * 40 + 7, h / 2 + 10 + 7), fill=col + (150,))
    return im.filter(ImageFilter.GaussianBlur(1.6))
def hook_sprite(sz, col):
    S = 2; im = Image.new("RGBA", (sz * S, sz * 2 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    w = 5 * S
    d.line([(sz * S / 2 + 10 * S, 0), (sz * S / 2 + 10 * S, sz * 1.3 * S)], fill=col, width=w)
    d.arc((sz * S / 2 - 20 * S, sz * 1.0 * S, sz * S / 2 + 10 * S + 10 * S, sz * 1.6 * S), 0, 180, fill=col, width=w)
    d.line([(sz * S / 2 - 20 * S + 2, sz * 1.3 * S), (sz * S / 2 - 20 * S + 2, sz * 1.15 * S)], fill=col, width=w)
    return im.resize((sz, sz * 2), Image.LANCZOS)
BCOLS = [CYAN, (120, 170, 255), LIME]
FLOATS = [dict(x=random.uniform(0, W), y=random.uniform(150, 1350), v=random.uniform(10, 24), ph=random.uniform(0, 6.28),
               im=bubble_sprite(random.randint(70, 150), random.choice(BCOLS))) for _ in range(16)]
FLOATS += [dict(x=random.uniform(0, W), y=random.uniform(150, 1350), v=random.uniform(8, 16), ph=random.uniform(0, 6.28),
                im=hook_sprite(random.randint(40, 70), ORANGE + (80,))) for _ in range(6)]
DOTS = [(random.uniform(0, W), random.uniform(120, 1400), random.uniform(1.5, 4), random.uniform(0, 6.28)) for _ in range(70)]

def background(t, fi, which="a"):
    im = bg_img(which, fi)
    d = ImageDraw.Draw(im, "RGBA")
    for x, y, r, ph in DOTS:
        a = int(90 + 80 * math.sin(t * 2 + ph))
        yy = (y - 14 * t) % 1300 + 120
        d.ellipse((x - r, yy - r, x + r, yy + r), fill=(170, 240, 255, a))
    for b in FLOATS:
        y = (b["y"] - b["v"] * t) % 1300 + 100
        x = b["x"] + 16 * math.sin(t * 0.6 + b["ph"])
        put(im, b["im"], x, y, 1, (0.75 if which == "a" else 0.35))
    d.line([(0, FLOOR), (W, FLOOR)], fill=(160, 240, 255, 70), width=3)
    return im

# ---------- props ----------
def bill_sprite(w=170):
    h = int(w * 0.48); S = 2
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * S - 1, h * S - 1), 12 * S, fill=INK)
    d.rounded_rectangle((5 * S, 5 * S, (w - 5) * S, (h - 5) * S), 9 * S, fill=(120, 214, 150))
    d.rounded_rectangle((14 * S, 14 * S, (w - 14) * S, (h - 14) * S), 6 * S, outline=(70, 160, 100), width=3 * S)
    d.ellipse(((w / 2 - h * 0.26) * S, (h * 0.24) * S, (w / 2 + h * 0.26) * S, (h * 0.76) * S), fill=(80, 170, 110))
    d.text((22 * S, h * 0.5 * S), "R$", font=F(int(h * 0.3 * S), "Black"), fill=(40, 110, 70), anchor="lm")
    return im.resize((w, h), Image.LANCZOS)
BILL = bill_sprite()

def phone_sprite(w=300, alert=None, glow_col=None):
    S = 2; h = int(w * 1.95)
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * S, h * S), 44 * S, fill=INK)
    d.rounded_rectangle((12 * S, 12 * S, (w - 12) * S, (h - 12) * S), 34 * S, fill=(22, 40, 64))
    d.rounded_rectangle(((w / 2 - 40) * S, 24 * S, (w / 2 + 40) * S, 44 * S), 10 * S, fill=INK)
    # app grid
    for r_ in range(4):
        for c_ in range(3):
            x = 40 + c_ * (w - 80) / 3 + 8; y = 120 + r_ * 110 * w / 300
            col = [(80, 200, 255), (255, 170, 60), (140, 220, 120), (200, 120, 255)][(r_ + c_) % 4]
            sz = (w - 80) / 3 - 26
            d.rounded_rectangle((x * S, y * S, (x + sz) * S, (y + sz) * S), 16 * S, fill=col + (150,))
    if alert:
        d.rounded_rectangle((22 * S, 70 * S, (w - 22) * S, (70 + 120 * w / 300) * S), 22 * S, fill=WHITE, outline=RED, width=5 * S)
        d.ellipse((38 * S, 88 * S, 78 * S, 128 * S), fill=RED)
        d.text((58 * S, 108 * S), "!", font=F(30 * S, "Black"), fill=WHITE, anchor="mm")
        lines = alert.split("\n")
        for i, ln in enumerate(lines):
            d.text((92 * S, (98 + i * 34) * S), ln, font=F(int(27 * S * w / 300), "Black"), fill=INK if i else RED, anchor="lm")
    return im.resize((w, h), Image.LANCZOS)
PHONE_ALERT = phone_sprite(300, "URGENTE!\nPague agora")
PHONE_BIG = phone_sprite(420)
PHONE_SMALL = phone_sprite(170).resize((96, int(96 * 1.95)), Image.LANCZOS)

def person_icon(col, sz=120):
    S = 2; im = Image.new("RGBA", (sz * S, int(sz * 1.3) * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = sz * 0.22
    d.ellipse(((sz / 2 - r - 5) * S, 5 * S, (sz / 2 + r + 5) * S, (2 * r + 15) * S), fill=INK)
    d.ellipse(((sz / 2 - r) * S, 10 * S, (sz / 2 + r) * S, (2 * r + 10) * S), fill=col)
    d.rounded_rectangle((sz * 0.12 * S, (2 * r + 20) * S, sz * 0.88 * S, sz * 1.28 * S), int(sz * 0.3 * S), fill=INK)
    d.rounded_rectangle(((sz * 0.12 + 5) * S, (2 * r + 25) * S, (sz * 0.88 - 5) * S, (sz * 1.28 - 5) * S), int(sz * 0.27 * S), fill=col)
    return im.resize((sz, int(sz * 1.3)), Image.LANCZOS)
ICON_OFF = person_icon((70, 110, 140)); ICON_ON = person_icon(ORANGE)

def icon_badge(kind, col, sz=110):
    S = 2; im = Image.new("RGBA", (sz * S, sz * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, sz * S, sz * S), fill=INK); d.ellipse((6 * S, 6 * S, (sz - 6) * S, (sz - 6) * S), fill=col)
    c = sz / 2 * S
    if kind == "call":   # handset
        d.arc((c - 30 * S, c - 30 * S, c + 30 * S, c + 30 * S), 100, 260, fill=WHITE, width=14 * S)
        d.ellipse((c - 26 * S, c - 36 * S, c - 6 * S, c - 18 * S), fill=WHITE); d.ellipse((c - 26 * S, c + 18 * S, c - 6 * S, c + 36 * S), fill=WHITE)
        for k in range(2):
            d.arc((c - (6 + 14 * k) * S, c - (20 + 12 * k) * S, c + (24 + 14 * k) * S, c + (20 + 12 * k) * S), -50, 50, fill=WHITE, width=5 * S)
    else:  # chat
        d.rounded_rectangle((c - 32 * S, c - 26 * S, c + 32 * S, c + 18 * S), 14 * S, fill=WHITE)
        d.polygon([(c - 20 * S, c + 14 * S), (c - 28 * S, c + 32 * S), (c - 4 * S, c + 16 * S)], fill=WHITE)
        for i in range(3): d.ellipse((c + (-20 + i * 20 - 5) * S, c - 9 * S, c + (-20 + i * 20 + 5) * S, c + 1 * S), fill=col)
    return im.resize((sz, sz), Image.LANCZOS)
IC_CALL = icon_badge("call", (60, 200, 120)); IC_MSG = icon_badge("msg", (40, 150, 240))

def bigshield(check_p=1.0):
    S = 2; w, h = 300, 350
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def shape(m):
        return [((w / 2) * S, m * S), ((w - m) * S, (40 + m) * S), ((w - m) * S, (170) * S), ((w / 2) * S, (h - m) * S), (m * S, 170 * S), (m * S, (40 + m) * S)]
    d.polygon(shape(4), fill=INK); d.polygon(shape(16), fill=LIME); d.polygon(shape(34), fill=(150, 230, 70))
    if check_p > 0:
        pts = [(90, 175), (135, 225), (215, 120)]
        p1 = clamp(check_p * 2); p2 = clamp(check_p * 2 - 1)
        mid = (pts[0][0] + (pts[1][0] - pts[0][0]) * p1, pts[0][1] + (pts[1][1] - pts[0][1]) * p1)
        d.line([(pts[0][0] * S, pts[0][1] * S), (mid[0] * S, mid[1] * S)], fill=INK, width=26 * S)
        if p2 > 0:
            e = (pts[1][0] + (pts[2][0] - pts[1][0]) * p2, pts[1][1] + (pts[2][1] - pts[1][1]) * p2)
            d.line([(pts[1][0] * S, pts[1][1] * S), (e[0] * S, e[1] * S)], fill=INK, width=26 * S)
    return im.resize((w, h), Image.LANCZOS)
_shc = {}
def shield_c(p):
    k = round(p * 12)
    if k not in _shc: _shc[k] = bigshield(k / 12)
    return _shc[k]

def promo_card():
    S = 2; w, h = 360, 230
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * S, h * S), 28 * S, fill=INK)
    d.rounded_rectangle((7 * S, 7 * S, (w - 7) * S, (h - 7) * S), 22 * S, fill=YELLOW)
    d.ellipse(((w / 2 - 14) * S, 14 * S, (w / 2 + 14) * S, 42 * S), fill=INK)
    d.text((w / 2 * S, 100 * S), "90% OFF", font=F(70 * S, "Black"), fill=RED, anchor="mm")
    d.text((w / 2 * S, 170 * S), "SÓ HOJE!", font=F(46 * S, "Black"), fill=INK, anchor="mm")
    return im.resize((w, h), Image.LANCZOS)
PROMO = promo_card()

def bag_sprite(col, w=150):
    S = 2; h = int(w * 1.1)
    im = Image.new("RGBA", (w * S, (h + 40) * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.arc(((w * 0.28) * S, 4 * S, (w * 0.72) * S, 80 * S), 180, 360, fill=INK, width=10 * S)
    d.rounded_rectangle((0, 40 * S, w * S, (h + 38) * S), 18 * S, fill=INK)
    d.rounded_rectangle((7 * S, 47 * S, (w - 7) * S, (h + 31) * S), 13 * S, fill=col)
    return im.resize((w, h + 40), Image.LANCZOS)
BAGS = [bag_sprite((255, 110, 150)), bag_sprite(CYAN, 130)]

def env13(w=230):
    S = 2; h = int(w * 0.64)
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * S, h * S), 16 * S, fill=INK)
    d.rounded_rectangle((6 * S, 6 * S, (w - 6) * S, (h - 6) * S), 12 * S, fill=CREAM)
    d.line([(8 * S, 8 * S), (w / 2 * S, h * 0.55 * S), ((w - 8) * S, 8 * S)], fill=(200, 170, 130), width=5 * S)
    r = h * 0.28
    d.ellipse(((w / 2 - r - 5) * S, (h * 0.55 - r - 5) * S, (w / 2 + r + 5) * S, (h * 0.55 + r + 5) * S), fill=INK)
    d.ellipse(((w / 2 - r) * S, (h * 0.55 - r) * S, (w / 2 + r) * S, (h * 0.55 + r) * S), fill=(60, 190, 110))
    d.text((w / 2 * S, h * 0.55 * S), "13º", font=F(int(r * 1.0 * S), "Black"), fill=WHITE, anchor="mm")
    return im.resize((w, h), Image.LANCZOS)
ENV = env13()

LOGO = Image.open("/home/claude/over7-videos/pipeline/OVER7_foto_perfil.png").convert("RGBA").resize((600, 600), Image.LANCZOS)
_m = Image.new("L", LOGO.size, 0); ImageDraw.Draw(_m).ellipse((40, 40, 560, 560), fill=255)
LOGO.putalpha(_m.filter(ImageFilter.GaussianBlur(30)))

def sparkles(L, cx, cy, t, n=10, rad=300, col=YELLOW, a=1.0):
    d = ImageDraw.Draw(L, "RGBA")
    for i in range(n):
        ang = i * 2 * math.pi / n + t * 0.8
        r = rad * (0.75 + 0.25 * math.sin(t * 3 + i))
        x, y = cx + math.cos(ang) * r, cy + math.sin(ang) * r * 0.8
        s = 10 + 6 * math.sin(t * 6 + i * 2)
        d.polygon([(x, y - s * 2), (x + s * 0.5, y), (x, y + s * 2), (x - s * 0.5, y)], fill=col + (int(220 * a),))
        d.polygon([(x - s * 2, y), (x, y + s * 0.5), (x + s * 2, y), (x, y - s * 0.5)], fill=col + (int(220 * a),))

def selo(L, t, a=1.0):
    p = pill("NOTÍCIA DO DIA · 05/12", YELLOW, INK, 46)
    put(L, p, W / 2, 380, 0.9 + 0.1 * eback(prog(t, 0.05, .4)) if t > 0.05 else 0.9, a)
    d = ImageDraw.Draw(L, "RGBA")
    on = 0.5 + 0.5 * math.sin(t * 6)
    x0 = W / 2 - p.width * 0.45 + 6
    d.ellipse((x0 - 30, 362, x0 - 2, 390), fill=RED + (int(255 * on * a),))

def flying_bills(L, t, sx, sy, n=10, spread=1.0, a=1.0):
    for i in range(n):
        ph = (t * 0.7 + i / n) % 1.0
        ang = -math.pi / 2 + (i % 5 - 2) * 0.32 * spread
        x = sx + math.cos(ang) * 600 * ph + 40 * math.sin(t * 3 + i)
        y = sy + math.sin(ang) * 700 * ph
        put(L, BILL, x, y, 0.55 + 0.2 * (i % 3) / 2, (1 - ph) * a, (i * 47 + t * 160) % 360)

# ---------- scenes ----------
def scene_hook(t, fi, L):
    bg = background(t, fi, "a")
    selo(L, t)
    put(L, T("UM GOLPE CUSTA", 92, WHITE, "Black", 10), W / 2, 510, 1, 1)
    num = T("R$ 1.287", 250, ORANGE, "Anton", 12)
    pulse = 1 + 0.06 * math.exp(-t * 5) * math.sin(t * 20) + 0.015 * math.sin(t * 4)
    put(L, glow(num, ORANGE, 30), W / 2, 700, pulse, 0.25 + 0.35 * prog(t, 0.3, .4))
    put(L, num, W / 2, 700, pulse, 1)
    put(L, T("EM MÉDIA, POR VÍTIMA", 58, CYAN, "Black", 8), W / 2, 870, 1, 1)
    # Gabi chocada com o celular, dinheiro saindo do celular
    sc = 0.82; fx, fy = W / 2, 1440
    sp, hp = gabi(t, "shock", hands=[(HIP[0] - 60, 330), (HIP[0] + 160, 240)], look=0.8)
    place(L, sp, fx, fy, sc)
    px, py = lw(fx, fy, sc, (HIP[0] + 160, 240))
    flying_bills(bg, t, px + 10, py - 70, 9, 0.8, 0.9)
    put(L, PHONE_SMALL, px + 10, py - 60, 1, 1, -10 + 3 * math.sin(t * 9))
    return bg

def scene_econ(t, fi, L):
    lt = t - S1
    bg = background(t, fi, "a")
    put(L, T("8 EM 10", 230, ORANGE, "Anton", 12), W / 2, 520, 1.25 - 0.25 * eback(prog(lt, 0, .35)), eo(prog(lt, 0, .2)))
    put(L, T("BRASILEIROS", 84, WHITE, "Black", 10), W / 2, 700, 1, eo(prog(lt, 0.4, .3)))
    for i in range(10):
        r_, c_ = divmod(i, 5)
        x = W / 2 + (c_ - 2) * 170; y = 900 + r_ * 200
        on = lt > 2.6 + i * 0.12 and i < 8
        p = eback(prog(lt, 0.6 + i * 0.06, .3))
        put(L, ICON_ON if on else ICON_OFF, x, y, p * (1 + (0.1 * math.exp(-(lt - 2.6 - i * 0.12) * 6) if on else 0)), 1)
    put(L, T("FORAM ALVO DE GOLPE EM 1 ANO", 56, CYAN, "Black", 8), W / 2, 1290, 1, eo(prog(lt, 3.6, .3)))
    put(L, pill("ESTUDO INCC + GASA · 04/12", CREAM, INK, 36), W / 2, 1390, 1, eo(prog(lt, 4.4, .3)))
    return bg

def scene_milhoes(t, fi, L):
    lt = t - S2
    bg = background(t, fi, "a")
    v = 16.5 * eo(prog(lt, 0.1, 1.4))
    s = f"{v:.1f}".replace(".", ",")
    put(L, glow(T("16,5", 300, ORANGE, "Anton", 12), ORANGE, 28), W / 2, 560, 1, 0.5 * prog(lt, 1.4, .3))
    put(L, T(s, 300, ORANGE, "Anton", 12), W / 2, 560, 1.2 - 0.2 * eback(prog(lt, 0, .4)), eo(prog(lt, 0, .2)))
    put(L, T("MILHÕES", 140, WHITE, "Black", 12), W / 2, 780, 1, eo(prog(lt, 0.3, .3)))
    put(L, T("PERDERAM DINHEIRO", 74, CYAN, "Black", 9), W / 2, 910, 1, eo(prog(lt, 1.0, .3)))
    sc = 0.85; fx, fy = 330, 1440
    sp, hp = gabi(t, "worry", hands=[(HIP[0] - 70, 300), (HIP[0] + 130, 180 + 20 * math.sin(lt * 6))], look=0.6)
    place(L, sp, fx, fy, sc)
    # carteira vazia / notas voando pra longe
    for i in range(8):
        ph = ((lt - 0.2) * 0.6 + i / 8) % 1.0
        if lt > 0.2:
            x = 480 + 600 * ph; y = 1150 - 260 * ph + 60 * math.sin(ph * 8 + i)
            put(L, BILL, x, y, 0.6, 1 - ph * 0.8, (i * 40 + lt * 200) % 360)
    return bg

def scene_canais(t, fi, L):
    lt = t - S3
    bg = background(t, fi, "a")
    put(L, T("COMO O GOLPE CHEGA", 86, WHITE, "Black", 10), W / 2, 420, 1.2 - 0.2 * eback(prog(lt, 0, .35)), eo(prog(lt, 0, .2)))
    # phone center
    shake = 6 * math.sin(lt * 40) * math.exp(-((lt - 1.3) % 1.1) * 6) if lt > 1.3 else 0
    put(L, PHONE_BIG, W / 2 + shake, 960, 1, eo(prog(lt, 0.1, .3)), -3)
    # canais
    for k, (ic, lab, t0, x) in enumerate([(IC_CALL, "LIGAÇÃO", 1.3, 250), (IC_MSG, "MENSAGEM", 2.4, 830)]):
        if lt > t0:
            p = eback(prog(lt, t0, .35))
            put(L, ic, x, 570, p, 1)
            put(L, T(lab, 52, WHITE, "Black", 8), x, 665, p, 1)
    # golpes
    for k, (lab, t0, col, y, r) in enumerate([("BOLETO FALSO", 3.6, RED, 820, -4), ("VOZ CLONADA", 4.7, ORANGE, 990, 3), ("OFERTA BOA DEMAIS", 5.7, YELLOW, 1160, -3)]):
        if lt > t0:
            p = eback(prog(lt, t0, .35))
            put(L, pill(lab, col, INK if col == YELLOW else WHITE, 52), W / 2 + (1 - p) * 300, y, p, 1, r)
    return bg

def scene_fimano(t, fi, L):
    lt = t - S4
    bg = background(t, fi, "a")
    put(L, pill("FIM DE ANO", ORANGE, INK, 52), W / 2, 380, eback(prog(lt, 0, .35)), 1)
    if lt > 1.1:
        put(L, T("13º NA CONTA", 84, WHITE, "Black", 10), W / 2, 510, 1.2 - 0.2 * eback(prog(lt, 1.1, .3)), eo(prog(lt, 1.1, .2)))
    if lt > 2.9:
        put(L, T("+ COMPRA ONLINE", 84, CYAN, "Black", 10), W / 2, 615, 1.2 - 0.2 * eback(prog(lt, 2.9, .3)), eo(prog(lt, 2.9, .2)))
    if lt > 4.3:
        put(L, T("= PRATO CHEIO", 96, ORANGE, "Black", 10), W / 2, 725, 1.2 - 0.2 * eback(prog(lt, 4.3, .3)), eo(prog(lt, 4.3, .2)))
        put(L, T("PRA GOLPISTA", 70, WHITE, "Black", 9), W / 2, 820, 1, eo(prog(lt, 4.5, .2)))
    # Gabi com sacolas e o 13º; anzol desce com promoção
    sc = 0.95; fx, fy = 380, 1440
    look = 0.8 if lt > 3.4 else 0.0
    expr = "smile" if lt < 3.4 else "laugh"
    sp, hp = gabi(t, expr, hands=[(HIP[0] - 110, 360), (HIP[0] + 160, 270)], look=look)
    place(L, sp, fx, fy, sc)
    put(L, BAGS[0], fx - 110, fy - 140, 1, eo(prog(lt, 2.9, .3)), -4)
    put(L, BAGS[1], fx - 190, fy - 110, 1, eo(prog(lt, 3.1, .3)), 6)
    hx, hy = lw(fx, fy, sc, (HIP[0] + 160, 270))
    put(L, ENV, hx + 50, hy - 20, eback(prog(lt, 1.1, .35)) if lt > 1.1 else 0.01, 1, -8)
    # anzol
    dy = lerp(-300, 1000, eo(prog(lt, 2.6, 1.4)))
    sway = 25 * math.sin(lt * 1.8)
    ax = 800 + sway
    if lt > 2.6:
        d = ImageDraw.Draw(bg, "RGBA")
        d.line([(800, 0), (ax, dy - 160)], fill=(220, 240, 255, 230), width=4)
        hk = hook_sprite(90, (230, 236, 245, 255))
        put(L, hk, ax - 6, dy - 100, 1, 1)
        put(L, PROMO, ax, dy + 40, 0.8, 1, 4 * math.sin(lt * 2))
    return bg

def scene_dica(t, fi, L):
    lt = t - S5
    bg = background(t, fi, "b")
    put(L, pill("COMO SE PROTEGER", LIME, INK, 52), W / 2, 380, eback(prog(lt, 0, .35)), 1)
    items = [("DESCONFIA DE PRESSA", 1.2), ("CONFIRMA POR OUTRO", 2.6), ("PÕE LIMITE NO PIX", 5.0)]
    for i, (lab, t0) in enumerate(items):
        y = 520 + i * 150
        if lt > t0:
            p = eo(prog(lt, t0, .3))
            num = T(str(i + 1), 80, INK, "Black", 0)
            circ = Image.new("RGBA", (120, 120), (0, 0, 0, 0)); dc = ImageDraw.Draw(circ)
            dc.ellipse((0, 0, 119, 119), fill=INK); dc.ellipse((7, 7, 112, 112), fill=LIME)
            circ.alpha_composite(num, (60 - num.width // 2, 60 - num.height // 2))
            put(L, circ, 160, y, eback(prog(lt, t0, .3)), 1)
            put(L, T(lab, 64, WHITE, "Black", 9, maxw=740), 600 - (1 - p) * 200, y - (14 if i == 1 else 0), 1, p)
            if i == 1:
                put(L, T("CANAL ANTES DE PAGAR", 44, LIME, "Black", 7, maxw=740), 600 - (1 - p) * 200, y + 50, 1, p)
    sc = 0.9; fx, fy = 330, 1440
    sp, hp = gabi(t, "smile", hands=[(HIP[0] - 60, 330), (HIP[0] + 150, 230)], look=0.8)
    place(L, sp, fx, fy, sc)
    hx, hy = lw(fx, fy, sc, (HIP[0] + 150, 230))
    put(L, PHONE_SMALL, hx + 8, hy - 60, 1, 1, 8)
    put(L, shield_c(prog(lt, 5.3, .5)), 780, 1150, (0.9 + 0.04 * math.sin(lt * 3)) * eback(prog(lt, 0.3, .4)) if lt > 0.3 else 0.01, 1)
    if lt > 5.6: sparkles(L, 780, 1150, t, 8, 230, LIME, prog(lt, 5.6, .3))
    return bg

def scene_q(t, fi, L):
    lt = t - S6
    bg = background(t, fi, "a")
    put(L, T("E VOCÊ, JÁ RECEBEU", 86, WHITE, "Black", 10), W / 2, 500, 1.2 - 0.2 * eback(prog(lt, 0, .35)), eo(prog(lt, 0, .2)))
    put(L, T("MENSAGEM ASSIM?", 104, ORANGE, "Black", 10), W / 2, 630, 1.2 - 0.2 * eback(prog(lt, 0.4, .35)), eo(prog(lt, 0.4, .2)))
    put(L, PHONE_ALERT, W / 2, 1060, 1 + 0.02 * math.sin(lt * 10), eo(prog(lt, 0.2, .3)), 5 * math.sin(lt * 30) * math.exp(-lt * 3))
    return bg

def scene_end(t, fi, L):
    lt = t - SEGUE
    bg = background(t, fi, "a")
    fade = 1 - eo(prog(t, LOGO_T - 0.1, .25))
    put(L, T("SEGUE", 190, WHITE, "Black", 12), W / 2, 780, 1.3 - .3 * eo(prog(lt, 0, .2)), eo(prog(lt, 0, .15)) * fade)
    put(L, T("PRA MAIS", 150, ORANGE, "Black", 12), W / 2, 970, 1.3 - .3 * eo(prog(lt, .2, .2)), eo(prog(lt, .2, .15)) * fade)
    if t > LOGO_T:
        l2 = t - LOGO_T
        put(L, LOGO, W / 2, 820, 0.85 * eback(prog(l2, 0, .5)), eo(prog(l2, 0, .2)))
        put(L, T("@over7oficial", 64, WHITE, "ExtraBold", 8), W / 2, 1180, 1, eo(prog(l2, .3, .3)))
    return bg

def compose(t, fi):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < S1: img = scene_hook(t, fi, L)
    elif t < S2: img = scene_econ(t, fi, L)
    elif t < S3: img = scene_milhoes(t, fi, L)
    elif t < S4: img = scene_canais(t, fi, L)
    elif t < S5: img = scene_fimano(t, fi, L)
    elif t < S6: img = scene_dica(t, fi, L)
    elif t < SEGUE: img = scene_q(t, fi, L)
    else: img = scene_end(t, fi, L)
    img.alpha_composite(L)
    return img

def frame(fi):
    t = fi / FPS
    img = compose(t, fi)
    for tc, dur in ((S3, .35), (S4, .35), (S5, .4), (S6, .35)):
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
    if t < 0.08: fl = 0.0
    if fl > .01: arr = (arr.astype(np.float32) * (1 - fl) + 255 * fl).astype(np.uint8)
    if t > DUR - 0.5: arr = (arr.astype(np.float32) * clamp((DUR - t) / 0.5)).astype(np.uint8)
    return arr

# ---------- audio: marimba suave + pad + pluck (tom de suspense leve), sem batida ----------
def audio(path):
    SR = 44100; NS = int(SR * DUR); A = np.zeros(NS, np.float32); R = np.random.default_rng(7)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < NS: e = min(NS, i + len(sig)); A[i:e] += g * sig[:e - i]
    def mt(m): return 440 * 2 ** ((m - 69) / 12)
    def marimba(f, d=1.2, g=0.04):
        x = X(d); env = np.exp(-x * 5) * np.clip(x / 0.003, 0, 1)
        return (np.sin(2 * np.pi * f * x) + 0.25 * np.sin(2 * np.pi * 4.0 * f * x) * np.exp(-x * 14)) * env * g
    def pad(fs, d, g=0.03):
        x = X(d); env = np.clip(x / 1.5, 0, 1) * np.clip((d - x) / 1.5, 0, 1)
        s = sum(np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * f * 1.004 * x) + 0.3 * np.sin(2 * np.pi * f * 0.996 * x) for f in fs)
        return s * env * g
    def soft_noise(n, k=60):
        z = R.normal(0, 1, n).astype(np.float32); c = np.cumsum(np.concatenate([np.zeros(k), z])); return (c[k:] - c[:-k]) / k
    # A minor-ish, curious: Am9 - Fmaj7 - Dm9 - E7sus
    chords = [[45, 52, 55, 59, 60], [41, 48, 52, 55, 57], [38, 50, 53, 57, 60], [40, 52, 57, 59, 62]]
    arp = [0, 2, 1, 3, 2, 4, 3, 1]
    bar = 2.6; t0 = 0.05; i = 0
    while t0 < DUR - 0.3:
        ch = chords[i % 4]
        add(pad([mt(m) for m in ch[1:4]], bar + 1.5, 0.010), t0)
        add(marimba(mt(ch[0] + 12), 1.6, 0.05), t0)
        for k in range(8):
            m = ch[1 + arp[k] % 4] + 12
            add(marimba(mt(m), 0.9, 0.018 if k % 2 else 0.024), t0 + k * bar / 8)
        t0 += bar; i += 1
    def chime(f, d=1.2, g=0.05): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2.01 * f * x)) * np.exp(-x * 3.5) * g
    def whoosh(d, g, up=True):
        n = soft_noise(int(d * SR), 90); x = X(d)[:len(n)]; e = (x / d) ** 2 if up else np.sin(np.pi * x / d)
        return n * e * g
    def pop(f=700, g=0.05): x = X(0.12); return np.sin(2 * np.pi * (f + 900 * x) * x) * np.exp(-x * 30) * g
    def buzz(g=0.04):
        x = X(0.5); return np.sign(np.sin(2 * np.pi * 180 * x)) * (np.sin(2 * np.pi * 12 * x) > 0) * np.exp(-x * 3) * g * 0.4
    def ding(g=0.04): return chime(1568, 0.9, g) + chime(2093, 0.9, g * 0.6)
    add(ding(0.045), 0.02); add(whoosh(0.6, 0.18, False), 0.0)
    for k in range(5): add(pop(900 + k * 60, 0.02), 0.3 + k * 0.25)
    add(whoosh(0.5, 0.16), S1 - 0.3)
    for i in range(8): add(pop(600 + i * 40, 0.035), S1 + 2.6 + i * 0.12)
    add(whoosh(0.4, 0.15), S2 - 0.3); add(chime(880, 1.2, 0.03), S2 + 1.4)
    add(whoosh(0.4, 0.15), S3 - 0.2)
    add(buzz(0.05), S3 + 1.3); add(ding(0.035), S3 + 2.4)
    for tt in (3.6, 4.7, 5.7): add(pop(500, 0.05), S3 + tt)
    add(whoosh(0.4, 0.15), S4 - 0.2); add(chime(1318, 0.9, 0.03), S4 + 1.1); add(pop(700, 0.04), S4 + 2.9)
    add(whoosh(1.2, 0.08, False), S4 + 2.6); add(chime(660, 1.4, 0.035), S4 + 4.3)
    add(whoosh(0.4, 0.15), S5 - 0.3)
    for tt in (1.2, 2.6, 5.0): add(chime(1046, 0.8, 0.03), S5 + tt)
    add(chime(1568, 1.4, 0.04), S5 + 5.4)
    add(whoosh(0.4, 0.14), S6 - 0.2); add(buzz(0.045), S6 + 0.2)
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
