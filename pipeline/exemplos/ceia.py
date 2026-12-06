import numpy as np, subprocess, os, sys, math, random, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# NOTÍCIA DO DIA 06/12/2026 — Ceia de Natal 7,27% mais cara em 12 meses (FecomercioSP, 23 produtos do IPCA), acima da inflação.
# Subiu: cebola +108,2%, batata +54,5%, bacalhau +12,7%. Caiu: azeite -13,7%, açúcar -12,8%, carne de porco -7,2%, frango -5,6%.
# Dicas FecomercioSP: comparar preços, cozinhar em casa, dividir a ceia. Fontes: SpaceMoney (via g1), Boca Notícias.
W, H, FPS = 1080, 1920, 30
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
OUT = "/home/claude/ceia"
os.makedirs(OUT, exist_ok=True)
random.seed(727); np.random.seed(727)

# paleta: sala de jantar canela/caramelo + luz de vela âmbar, tomate (subiu), menta (caiu), creme; cena "caiu" em oliva-sálvia
WHITE = (255, 255, 255)
INK = (26, 12, 8)
AMBER = (255, 196, 84)
TOMATO = (255, 88, 70)
MINT = (120, 236, 176)
CREAM = (252, 240, 220)
PEACH = (255, 170, 120)
GOLD = AMBER

# ---------- timeline (vidIQ voiceover lines, voz Roberta) ----------
V = [0.0, 6.687, 13.688, 20.532, 29.283, 36.989, 40.464, 42.501]
S1, S2, S3, S4, S5, S6 = V[1:7]
SEGUE = S6
LOGO_T = S6 + 1.0
DUR = V[7] + 1.7
N = int(DUR * FPS)
IMP = [(0.0, .6), (1.0, .35), (4.3, .4), (5.0, .5), (S1, .4), (S1 + 4.2, .45), (S2, .35), (S2 + 0.3, .45), (S2 + 2.9, .35), (S2 + 4.6, .35),
       (S3, .35), (S3 + 1.3, .3), (S3 + 4.0, .3), (S3 + 5.7, .3), (S4, .3), (S4 + 1.8, .3), (S4 + 4.0, .3), (S4 + 5.3, .3), (S4 + 6.3, .45),
       (S5, .4), (SEGUE, .5), (LOGO_T, .4)]
FLASH = [(0.0, .35), (S1, .2), (S2, .25), (S3, .25), (S4, .2), (S5, .2), (SEGUE, .3)]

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

_pc = {}
def pill(text, fill=GOLD, tc=INK, size=50, outline=INK):
    k = (text, fill, tc, size, outline)
    if k in _pc: return _pc[k]
    t = T(text, size, tc, "Black", stroke=0)
    im = rrect(t.width + 80, t.height + 40, (t.height + 40) // 2, fill + (255,), outline=outline, width=7)
    im.alpha_composite(t, (40, 20)); _pc[k] = im; return im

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

CW, CH, GL = 400, 680, 620
HIP = (200, 412)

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
    hpos = []; arms = []
    for k, hd in enumerate(hands):
        s0 = (sh[0] + (-26 if k == 0 else 26), sh[1])
        el, en = ik(s0, hd, 72, 68, 1 if k == 0 else -1)
        arms.append((s0, el, 31, cfg["top"])); arms.append((el, en, 27, cfg["skin"]))
        hpos.append(en)
    def draw_segs(sg):
        for p1, p2, w, c in sg:
            d.line([P(*p1), P(*p2)], fill=INK, width=int((w + 12) * S))
            for p in (p1, p2):
                r = (w + 12) / 2 * S; q = P(*p); d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=INK)
        for p1, p2, w, c in sg:
            d.line([P(*p1), P(*p2)], fill=c, width=int(w * S))
            for p in (p1, p2):
                r = w / 2 * S; q = P(*p); d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=c)
    draw_segs(segs)
    for x, y, rx, ry, c in dots:
        E(x - rx - 6, y - ry - 6, x + rx + 6, y + ry + 6, fill=INK); E(x - rx, y - ry, x + rx, y + ry, fill=c)
    # apron (avental) sobre o tronco
    if cfg.get("apron"):
        ax0, ay0 = neck[0], neck[1] + 34
        ax1, ay1 = hip[0], hip[1] + 40
        pts = [(ax0 - 30, ay0), (ax0 + 30, ay0), (ax1 + 40, ay1), (ax1 - 40, ay1)]
        d.polygon([P(x, y) for x, y in pts], fill=cfg["apron"], outline=INK, width=int(4 * S))
        d.line([P(ax0 - 30, ay0), P(neck[0] - 14, neck[1] + 2)], fill=cfg["apron"], width=int(6 * S))
        d.line([P(ax0 + 30, ay0), P(neck[0] + 14, neck[1] + 2)], fill=cfg["apron"], width=int(6 * S))
        d.rounded_rectangle((*P(ax1 - 22, ay1 - 60), *P(ax1 + 22, ay1 - 30)), int(6 * S), outline=INK, width=int(3 * S))
    else:
        d.polygon([P(neck[0] - 22, neck[1] + 4), P(neck[0], neck[1] + 30), P(neck[0] + 22, neck[1] + 4)], fill=cfg['collar'])
    draw_segs(arms)
    # head
    hx, hy = neck[0] + math.sin(lr) * 58, neck[1] - math.cos(lr) * 58 - 6
    R = 58
    style = cfg.get("hair_style", "short")
    if style == "puff":
        for ox, oy, rr in ((-52, -30, 40), (52, -30, 40), (-30, -62, 44), (30, -62, 44), (0, -76, 44)):
            E(hx + ox - rr - 6, hy + oy - rr - 6, hx + ox + rr + 6, hy + oy + rr + 6, fill=INK)
        for ox, oy, rr in ((-52, -30, 40), (52, -30, 40), (-30, -62, 44), (30, -62, 44), (0, -76, 44)):
            E(hx + ox - rr, hy + oy - rr, hx + ox + rr, hy + oy + rr, fill=cfg["hair"])
    if style == "long":
        d.rounded_rectangle((*P(hx - R - 12, hy - 20), *P(hx + R + 12, hy + 80)), int(30 * S), fill=INK)
        d.rounded_rectangle((*P(hx - R - 6, hy - 20), *P(hx + R + 6, hy + 74)), int(26 * S), fill=cfg["hair"])
    E(hx - R - 6, hy - R - 6, hx + R + 6, hy + R + 6, fill=INK)
    E(hx - R, hy - R, hx + R, hy + R, fill=cfg["skin"])
    d.chord(((hx - R + 2) * S, (hy - R - 2) * S, (hx + R - 2) * S, (hy + R * 0.25) * S), 180, 360, fill=cfg["hair"])
    if style == "long":
        d.chord(((hx - R - 4) * S, (hy - R - 4) * S, (hx + R + 4) * S, (hy + R + 30) * S), 150, 215, fill=cfg["hair"])
        d.chord(((hx - R - 4) * S, (hy - R - 4) * S, (hx + R + 4) * S, (hy + R + 30) * S), 325, 390, fill=cfg["hair"])
    if style == "toque":   # chapéu de cozinheiro
        E(hx - 50 - 6, hy - R - 70 - 6, hx + 2 + 6, hy - R + 4 + 6, fill=INK)
        E(hx - 2 - 6, hy - R - 70 - 6, hx + 50 + 6, hy - R + 4 + 6, fill=INK)
        E(hx - 30 - 6, hy - R - 96 - 6, hx + 30 + 6, hy - R - 20 + 6, fill=INK)
        d.rounded_rectangle((*P(hx - 46 - 5, hy - R - 30 - 5), *P(hx + 46 + 5, hy - R + 12 + 5)), int(8 * S), fill=INK)
        E(hx - 50, hy - R - 70, hx + 2, hy - R + 4, fill=WHITE)
        E(hx - 2, hy - R - 70, hx + 50, hy - R + 4, fill=WHITE)
        E(hx - 30, hy - R - 96, hx + 30, hy - R - 20, fill=WHITE)
        d.rounded_rectangle((*P(hx - 46, hy - R - 30), *P(hx + 46, hy - R + 12)), int(6 * S), fill=(236, 236, 240))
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
    if cfg.get("mustache"):
        d.chord(((ex - 24) * S, (hy + 22) * S, (ex + 24) * S, (hy + 44) * S), 180, 360, fill=cfg["hair"])
    mx, my = ex, hy + 40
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

# Téo: cozinheiro de casa — camisa vinho-ameixa? não: camisa azul-cobalto claro, avental mostarda, chapéu de cozinheiro, bigode
TEO = dict(top=(64, 120, 220), collar=(40, 80, 170), apron=(246, 190, 60), pants=(60, 46, 40), skin=(170, 112, 78), hair=(34, 24, 20),
           shoe=(240, 236, 228), hair_style="toque", mustache=True)
# convidados da ceia (cena da dica)
LU = dict(top=(236, 96, 150), collar=(200, 60, 120), pants=(50, 60, 110), skin=(240, 196, 160), hair=(150, 70, 40), shoe=WHITE, hair_style="long")
DAN = dict(top=(70, 196, 150), collar=(40, 150, 110), pants=(80, 70, 60), skin=(120, 78, 56), hair=(30, 20, 18), shoe=(250, 210, 80), hair_style="puff")

def person(cfg, t, expr="smile", hands=None, lean=0.0, look=0.0, bob=True, feet=None, ph=0.0):
    S = 2
    im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    hip = (HIP[0], HIP[1] + (3 * math.sin(t * 5 + ph) if bob else 0))
    blink = ((t + ph) % 3.3) < 0.1
    hp = draw_person(d, S, cfg, hip, lean=lean, feet=feet, hands=hands, expr=expr, look=look, blink=blink and expr not in ("shock",))
    return im.resize((CW, CH), Image.LANCZOS), hp

def place(L, sprite, fx, fy, sc=1.0, shadow=True):
    if shadow:
        sh = Image.new("RGBA", (int(300 * sc) + 40, 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((20, 15, int(300 * sc) + 20, 45), fill=(10, 4, 0, 120))
        L.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (int(fx - sh.width / 2), int(fy - 30)))
    im = sprite.resize((int(CW * sc), int(CH * sc)), Image.LANCZOS) if sc != 1 else sprite
    L.alpha_composite(im, (int(fx - CW / 2 * sc), int(fy - GL * sc)))
def lw(fx, fy, sc, p):
    return fx + (p[0] - CW / 2) * sc, fy + (p[1] - GL) * sc

# ---------- background: sala de jantar canela com varal de luzes âmbar desfocadas ----------
FLOOR = 1430
xx_, yy_ = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
def make_bg(c_center, c_edge, c_floor):
    r = np.sqrt(((xx_ - W / 2) / W) ** 2 + ((yy_ - H * 0.42) / H) ** 2 * 1.4)
    k = np.clip(r / 0.75, 0, 1)[..., None]
    arr = np.array(c_center, np.float32) * (1 - k) + np.array(c_edge, np.float32) * k
    fl = (yy_ >= FLOOR)[..., None]
    fk = np.clip((yy_ - FLOOR) / (H - FLOOR), 0, 1)[..., None]
    floor = np.array(c_floor, np.float32) * (1 - 0.5 * fk)
    # veios de madeira na mesa
    floor = floor + (np.sin(yy_ * 0.09 + np.sin(xx_ * 0.01) * 3) * 6)[..., None]
    arr = np.where(fl, floor, arr)
    sp = np.exp(-(((xx_ - W / 2) / 420) ** 2 + ((yy_ - FLOOR - 60) / 120) ** 2))[..., None]
    arr = arr + sp * 45
    vig = (1 - 0.5 * np.clip((np.sqrt((xx_ - W / 2) ** 2 + (yy_ - H * 0.47) ** 2) / (H * 0.6) - 0.4) / 0.6, 0, 1))[..., None]
    return arr * vig
BG_A = make_bg((132, 66, 38), (34, 14, 10), (96, 52, 30))
BG_B = make_bg((74, 108, 52), (14, 26, 12), (70, 58, 34))     # "caiu": oliva-sálvia
GRAIN = [np.kron(np.random.normal(0, 3.2, (H // 2, W // 2)).astype(np.float32), np.ones((2, 2), np.float32))[..., None] for _ in range(6)]
_bgc = {}
def bg_img(which, fi):
    k = (which, fi % 6)
    if k not in _bgc:
        base = BG_A if which == "a" else BG_B
        _bgc[k] = Image.fromarray(np.clip(base + GRAIN[fi % 6], 0, 255).astype(np.uint8)).convert("RGBA")
    return _bgc[k].copy()

def bokeh_sprite(r, col):
    im = Image.new("RGBA", (r * 4, r * 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((r, r, 3 * r, 3 * r), fill=col + (90,), outline=col + (150,), width=3)
    return im.filter(ImageFilter.GaussianBlur(r * 0.25))
BOK = [dict(x=random.uniform(0, W), y=random.uniform(140, 1380), ph=random.uniform(0, 6.28), v=random.uniform(4, 10),
            im=bokeh_sprite(random.randint(18, 46), random.choice([AMBER, (255, 150, 90), CREAM]))) for _ in range(22)]
DOTS = [(random.uniform(0, W), random.uniform(120, 1400), random.uniform(1.5, 3.5), random.uniform(0, 6.28)) for _ in range(60)]
# varal de luzes no topo (fora da área de texto, ~y 160-260)
LIGHTS = [(i * 96 + 30, 190 + 50 * math.sin(i * 0.65) ** 2) for i in range(12)]

def background(t, fi, which="a"):
    im = bg_img(which, fi)
    d = ImageDraw.Draw(im, "RGBA")
    for b in BOK:
        y = (b["y"] - b["v"] * t) % 1260 + 140
        put(im, b["im"], b["x"] + 10 * math.sin(t * 0.5 + b["ph"]), y, 1, 0.5 + 0.3 * math.sin(t * 1.5 + b["ph"]))
    for x, y, r, ph in DOTS:
        a = int(70 + 70 * math.sin(t * 2 + ph))
        yy = (y + 10 * t) % 1300 + 120
        d.ellipse((x - r, yy - r, x + r, yy + r), fill=(255, 220, 160, a))
    d.line(LIGHTS, fill=(30, 16, 10, 200), width=4)
    for i, (x, y) in enumerate(LIGHTS):
        on = 0.6 + 0.4 * math.sin(t * 3 + i * 1.7)
        col = [AMBER, TOMATO, MINT, CREAM][i % 4]
        d.ellipse((x - 26, y - 6, x + 26, y + 46), fill=col + (int(50 * on),))
        d.ellipse((x - 11, y + 6, x + 11, y + 32), fill=col + (int(255 * (0.5 + 0.5 * on)),))
    d.line([(0, FLOOR), (W, FLOOR)], fill=(255, 210, 150, 70), width=3)
    return im

# ---------- props ----------
def mk(w, h, S=2): im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)
def fin(im, w, h): return im.resize((w, h), Image.LANCZOS)

def onion(w=150):
    S = 2; h = int(w * 1.25); im, d = mk(w, h)
    cx = w / 2 * S
    d.polygon([(cx - 14 * S, h * 0.32 * S), (cx, 4 * S), (cx + 14 * S, h * 0.32 * S)], fill=INK)
    d.polygon([(cx - 8 * S, h * 0.32 * S), (cx, 12 * S), (cx + 8 * S, h * 0.32 * S)], fill=(200, 140, 70))
    d.ellipse((6 * S, h * 0.25 * S, (w - 6) * S, (h - 8) * S), fill=INK)
    d.ellipse((12 * S, (h * 0.25 + 6) * S, (w - 12) * S, (h - 14) * S), fill=(176, 86, 150))
    for k in (-0.25, 0, 0.25):
        d.arc(((w / 2 - w * 0.3 + k * w * 0.5) * S, (h * 0.27) * S, (w / 2 + w * 0.3 + k * w * 0.5) * S, (h - 16) * S), 250, 290, fill=(120, 50, 100), width=4 * S)
    d.ellipse(((w * 0.3) * S, (h * 0.38) * S, (w * 0.42) * S, (h * 0.55) * S), fill=(230, 160, 210))
    for k in range(5):
        d.line([(cx + (k - 2) * 6 * S, (h - 12) * S), (cx + (k - 2) * 10 * S, (h - 2) * S)], fill=(230, 210, 170), width=3 * S)
    return fin(im, w, h)

def potato(w=170):
    S = 2; h = int(w * 0.72); im, d = mk(w, h)
    d.ellipse((4 * S, 4 * S, (w - 4) * S, (h - 4) * S), fill=INK)
    d.ellipse((10 * S, 10 * S, (w - 10) * S, (h - 10) * S), fill=(206, 150, 84))
    for x, y in ((0.3, 0.4), (0.6, 0.3), (0.7, 0.62), (0.42, 0.66)):
        d.ellipse(((w * x - 5) * S, (h * y - 4) * S, (w * x + 5) * S, (h * y + 4) * S), fill=(140, 92, 46))
    d.ellipse(((w * 0.22) * S, (h * 0.2) * S, (w * 0.4) * S, (h * 0.34) * S), fill=(236, 190, 124))
    return fin(im, w, h)

def fish(w=200):
    S = 2; h = int(w * 0.55); im, d = mk(w, h)
    body = [(6, h / 2), (w * 0.25, 8), (w * 0.7, h * 0.18), (w * 0.78, h / 2), (w * 0.7, h * 0.82), (w * 0.25, h - 8)]
    tail = [(w * 0.74, h / 2), (w - 4, 10), (w - 18, h / 2), (w - 4, h - 10)]
    for poly, col in ((tail, (226, 206, 170)), (body, (244, 232, 206))):
        d.polygon([(x * S, y * S) for x, y in poly], fill=col, outline=INK, width=6 * S)
    d.ellipse((w * 0.14 * S, (h / 2 - 12) * S, (w * 0.14 + 16) * S, (h / 2 + 4) * S), fill=INK)
    for k in range(3):
        d.line([((w * 0.35 + k * 22) * S, (h * 0.3) * S), ((w * 0.35 + k * 22 + 10) * S, (h * 0.7) * S)], fill=(200, 180, 140), width=4 * S)
    return fin(im, w, h)

def bottle(w=90):
    S = 2; h = int(w * 2.5); im, d = mk(w, h)
    d.rounded_rectangle(((w * 0.36) * S, 0, (w * 0.64) * S, (h * 0.3) * S), 6 * S, fill=INK)
    d.rounded_rectangle(((w * 0.4) * S, 4 * S, (w * 0.6) * S, (h * 0.3) * S), 4 * S, fill=(60, 120, 40))
    d.rounded_rectangle(((w * 0.33) * S, 0, (w * 0.67) * S, 14 * S), 4 * S, fill=AMBER, outline=INK, width=3 * S)
    d.rounded_rectangle((4 * S, (h * 0.26) * S, (w - 4) * S, (h - 4) * S), 22 * S, fill=INK)
    d.rounded_rectangle((10 * S, (h * 0.26 + 6) * S, (w - 10) * S, (h - 10) * S), 18 * S, fill=(96, 150, 40))
    d.rounded_rectangle((14 * S, (h * 0.5) * S, (w - 14) * S, (h * 0.78) * S), 8 * S, fill=CREAM, outline=INK, width=3 * S)
    d.ellipse(((w / 2 - 12) * S, (h * 0.58) * S, (w / 2 + 12) * S, (h * 0.70) * S), fill=(110, 170, 50))
    return fin(im, w, h)

def sugar(w=130):
    S = 2; h = int(w * 1.3); im, d = mk(w, h)
    d.rounded_rectangle((4 * S, 4 * S, (w - 4) * S, (h - 4) * S), 14 * S, fill=INK)
    d.rounded_rectangle((10 * S, 10 * S, (w - 10) * S, (h - 10) * S), 10 * S, fill=WHITE)
    d.rectangle((10 * S, (h * 0.38) * S, (w - 10) * S, (h * 0.62) * S), fill=(60, 130, 230))
    d.text((w / 2 * S, h / 2 * S), "AÇÚCAR", font=F(int(w * 0.17 * S), "Black"), fill=WHITE, anchor="mm")
    for k in range(4):
        d.rectangle(((14 + k * (w - 28) / 4) * S, 10 * S, (14 + k * (w - 28) / 4 + 6) * S, 22 * S), fill=(220, 220, 230))
    return fin(im, w, h)

def ham(w=170):
    S = 2; h = int(w * 0.8); im, d = mk(w, h)
    d.ellipse((4 * S, 4 * S, (w * 0.78) * S, (h - 4) * S), fill=INK)
    d.ellipse((10 * S, 10 * S, (w * 0.78 - 6) * S, (h - 10) * S), fill=(240, 140, 140))
    d.ellipse((24 * S, 22 * S, (w * 0.55) * S, (h * 0.6) * S), fill=(255, 190, 180))
    d.rounded_rectangle(((w * 0.68) * S, (h * 0.4) * S, (w - 6) * S, (h * 0.6) * S), 10 * S, fill=INK)
    d.rounded_rectangle(((w * 0.7) * S, (h * 0.44) * S, (w - 12) * S, (h * 0.56) * S), 7 * S, fill=CREAM)
    return fin(im, w, h)

def drumstick(w=170):
    S = 2; h = int(w * 0.7); im, d = mk(w, h)
    d.rounded_rectangle(((w * 0.55) * S, (h * 0.42) * S, (w - 20) * S, (h * 0.58) * S), 8 * S, fill=INK)
    d.rounded_rectangle(((w * 0.55) * S, (h * 0.45) * S, (w - 24) * S, (h * 0.55) * S), 6 * S, fill=CREAM)
    for oy in (0.36, 0.64):
        d.ellipse(((w - 36) * S, (h * oy - 14) * S, (w - 4) * S, (h * oy + 14) * S), fill=INK)
        d.ellipse(((w - 32) * S, (h * oy - 10) * S, (w - 8) * S, (h * oy + 10) * S), fill=CREAM)
    d.ellipse((4 * S, 4 * S, (w * 0.66) * S, (h - 4) * S), fill=INK)
    d.ellipse((10 * S, 10 * S, (w * 0.66 - 6) * S, (h - 10) * S), fill=(206, 120, 50))
    d.ellipse((24 * S, 20 * S, (w * 0.38) * S, (h * 0.45) * S), fill=(236, 166, 90))
    return fin(im, w, h)

def roast(w=420):
    S = 2; h = int(w * 0.62); im, d = mk(w, h)
    # travessa
    d.ellipse((0, (h * 0.5) * S, w * S, h * S), fill=INK)
    d.ellipse((8 * S, (h * 0.5 + 8) * S, (w - 8) * S, (h - 8) * S), fill=(220, 226, 236))
    d.ellipse((40 * S, (h * 0.56) * S, (w - 40) * S, (h - 26) * S), fill=(190, 198, 212))
    # folhas
    for x in (0.18, 0.82):
        d.ellipse(((w * x - 30) * S, (h * 0.6) * S, (w * x + 30) * S, (h * 0.78) * S), fill=(70, 160, 70), outline=INK, width=3 * S)
    # coxas
    for sgn in (-1, 1):
        bx = w / 2 + sgn * w * 0.26
        d.ellipse(((bx - 50) * S, (h * 0.36) * S, (bx + 50) * S, (h * 0.72) * S), fill=INK)
        d.ellipse(((bx - 44) * S, (h * 0.36 + 6) * S, (bx + 44) * S, (h * 0.72 - 6) * S), fill=(176, 92, 36))
        ex = bx + sgn * 56
        d.line([((bx + sgn * 20) * S, (h * 0.46) * S), (ex * S, (h * 0.3) * S)], fill=INK, width=24 * S)
        d.line([((bx + sgn * 20) * S, (h * 0.46) * S), (ex * S, (h * 0.3) * S)], fill=CREAM, width=14 * S)
        d.ellipse(((ex - 14) * S, (h * 0.3 - 16) * S, (ex + 14) * S, (h * 0.3 + 12) * S), fill=CREAM, outline=INK, width=3 * S)
    # corpo
    d.ellipse(((w * 0.2) * S, (h * 0.1) * S, (w * 0.8) * S, (h * 0.78) * S), fill=INK)
    d.ellipse(((w * 0.2 + 7) * S, (h * 0.1 + 7) * S, (w * 0.8 - 7) * S, (h * 0.78 - 7) * S), fill=(200, 110, 44))
    d.ellipse(((w * 0.3) * S, (h * 0.17) * S, (w * 0.55) * S, (h * 0.4) * S), fill=(236, 156, 80))
    return fin(im, w, h)

def dish(col, w=180):
    S = 2; h = int(w * 0.62); im, d = mk(w, h)
    d.ellipse((0, (h * 0.55) * S, w * S, h * S), fill=INK)
    d.ellipse((6 * S, (h * 0.55 + 6) * S, (w - 6) * S, (h - 6) * S), fill=CREAM)
    d.chord((14 * S, 6 * S, (w - 14) * S, (h * 1.35) * S), 180, 360, fill=INK)
    d.chord((20 * S, 12 * S, (w - 20) * S, (h * 1.35 - 6) * S), 180, 360, fill=col)
    d.ellipse(((w / 2 - 14) * S, 0, (w / 2 + 14) * S, 22 * S), fill=INK)
    d.ellipse(((w / 2 - 9) * S, 4 * S, (w / 2 + 9) * S, 18 * S), fill=AMBER)
    d.ellipse(((w * 0.3) * S, (h * 0.18) * S, (w * 0.42) * S, (h * 0.32) * S), fill=(255, 255, 255, 150))
    return fin(im, w, h)

def receipt(w=300, h=560, n_lines=9, total_txt="TOTAL"):
    S = 2; im, d = mk(w, h)
    pts = [(0, 0), (w, 0), (w, h - 20)]
    for k in range(10, -1, -1): pts.append((w * k / 10, h - (20 if k % 2 == 0 else 0)))
    d.polygon([(x * S, y * S) for x, y in pts], fill=INK)
    pts2 = [(6, 6), (w - 6, 6), (w - 6, h - 26)]
    for k in range(10, -1, -1): pts2.append((6 + (w - 12) * k / 10, h - (26 if k % 2 == 0 else 8)))
    d.polygon([(x * S, y * S) for x, y in pts2], fill=CREAM)
    d.text((w / 2 * S, 40 * S), "MERCADO", font=F(26 * S, "Black"), fill=INK, anchor="mm")
    for i in range(n_lines):
        y = 90 + i * 36
        d.line([(30 * S, y * S), ((w * 0.55) * S, y * S)], fill=(150, 130, 110), width=8 * S)
        d.line([((w * 0.72) * S, y * S), ((w - 30) * S, y * S)], fill=(150, 130, 110), width=8 * S)
    y = 90 + n_lines * 36 + 20
    d.line([(24 * S, (y - 14) * S), ((w - 24) * S, (y - 14) * S)], fill=INK, width=3 * S)
    d.text((30 * S, (y + 18) * S), total_txt, font=F(30 * S, "Black"), fill=TOMATO, anchor="lm")
    d.text(((w - 30) * S, (y + 18) * S), "R$ +", font=F(30 * S, "Black"), fill=TOMATO, anchor="rm")
    return fin(im, w, h)

ONION = onion(); POTATO = potato(); FISH = fish(); BOTTLE = bottle(); SUGAR = sugar(); HAM = ham(); DRUM = drumstick()
ROAST = roast(); DISH1 = dish((236, 96, 150)); DISH2 = dish((70, 196, 150)); RECEIPT = receipt()
ONION_SM = onion(110)

def arrow(col, up=True, sz=90):
    S = 2; im, d = mk(sz, sz)
    pts = [(sz / 2, 6), (sz - 6, sz * 0.5), (sz * 0.66, sz * 0.5), (sz * 0.66, sz - 6), (sz * 0.34, sz - 6), (sz * 0.34, sz * 0.5), (6, sz * 0.5)]
    if not up: pts = [(x, sz - y) for x, y in pts]
    d.polygon([(x * S, y * S) for x, y in pts], fill=col, outline=INK, width=6 * S)
    return fin(im, sz, sz)
UP = arrow(TOMATO, True); DOWN = arrow(MINT, False)

LOGO = Image.open("/home/claude/over7-videos/pipeline/OVER7_foto_perfil.png").convert("RGBA").resize((600, 600), Image.LANCZOS)
_m = Image.new("L", LOGO.size, 0); ImageDraw.Draw(_m).ellipse((40, 40, 560, 560), fill=255)
LOGO.putalpha(_m.filter(ImageFilter.GaussianBlur(30)))

def sparkles(L, cx, cy, t, n=10, rad=300, col=AMBER, a=1.0):
    d = ImageDraw.Draw(L, "RGBA")
    for i in range(n):
        ang = i * 2 * math.pi / n + t * 0.8
        r = rad * (0.75 + 0.25 * math.sin(t * 3 + i))
        x, y = cx + math.cos(ang) * r, cy + math.sin(ang) * r * 0.8
        s = 10 + 6 * math.sin(t * 6 + i * 2)
        d.polygon([(x, y - s * 2), (x + s * 0.5, y), (x, y + s * 2), (x - s * 0.5, y)], fill=col + (int(220 * a),))
        d.polygon([(x - s * 2, y), (x, y + s * 0.5), (x + s * 2, y), (x, y - s * 0.5)], fill=col + (int(220 * a),))

def steam(L, cx, cy, t, a=1.0):
    d = ImageDraw.Draw(L, "RGBA")
    for k in range(3):
        ph = (t * 0.5 + k / 3) % 1
        x = cx + (k - 1) * 50; y = cy - ph * 160
        pts = [(x + 14 * math.sin((y - i * 8) * 0.05 + t * 2 + k), y - i * 8) for i in range(10)]
        d.line(pts, fill=(255, 245, 230, int(140 * (1 - ph) * a)), width=8)

def selo(L, t, a=1.0):
    p = pill("NOTÍCIA DO DIA · 06/12", AMBER, INK, 46)
    put(L, p, W / 2, 380, 0.9 + 0.1 * eback(prog(t, 0.05, .4)) if t > 0.05 else 0.9, a)
    d = ImageDraw.Draw(L, "RGBA")
    on = 0.5 + 0.5 * math.sin(t * 6)
    x0 = W / 2 - p.width * 0.45 + 6
    d.ellipse((x0 - 30, 362, x0 - 2, 390), fill=TOMATO + (int(255 * on * a),))

# ---------- scenes ----------
def scene_hook(t, fi, L):
    bg = background(t, fi, "a")
    selo(L, t)
    put(L, T("SUA CEIA DE NATAL", 84, WHITE, "Black", 10), W / 2, 500, 1, 1)
    num = T("+7,27%", 270, TOMATO, "Anton", 12)
    pulse = 1 + 0.06 * math.exp(-t * 5) * math.sin(t * 20) + 0.015 * math.sin(t * 4)
    put(L, glow(num, TOMATO, 30), W / 2, 690, pulse, 0.25 + 0.35 * prog(t, 0.3, .4))
    put(L, num, W / 2, 690, pulse, 1)
    put(L, T("MAIS CARA EM 12 MESES", 58, AMBER, "Black", 8), W / 2, 870, 1, 1)
    # mesa: Téo atrás do peru; cebola aparece em 4.3s com "2X"
    sc = 0.9; fx, fy = 300, 1440
    expr = "smile" if t < 4.3 else "shock"
    sp, hp = person(TEO, t, expr, hands=[(HIP[0] - 70, 380), (HIP[0] + 110, 330)], look=0.7 if t > 4.3 else 0.3)
    place(L, sp, fx, fy, sc)
    put(L, ROAST, 560, 1350, 0.95, 1)
    steam(L, 560, 1230, t)
    if t > 4.3:
        p = eback(prog(t, 4.3, .4))
        put(L, glow(ONION, PEACH, 24), 850, 1070, p * 1.1, 0.5)
        put(L, ONION, 850, 1070, p * (1 + 0.04 * math.sin(t * 8)), 1, 6 * math.sin(t * 3))
    if t > 5.0:
        put(L, pill("CEBOLA: 2X", TOMATO, WHITE, 50), 850, 1250, eback(prog(t, 5.0, .35)), 1, -4)
    return bg

def scene_fonte(t, fi, L):
    lt = t - S1
    bg = background(t, fi, "a")
    put(L, pill("FECOMERCIOSP · 23 PRODUTOS", CREAM, INK, 40), W / 2, 400, eback(prog(lt, 0.1, .35)), 1)
    # recibo que desenrola
    rp = eo(prog(lt, 0.4, 2.6))
    rh = max(2, int(RECEIPT.height * rp))
    rc = RECEIPT.crop((0, 0, RECEIPT.width, rh))
    put(L, rc, 760, 520 + rh / 2, 1, 1, -3)
    if lt > 4.2:
        put(L, T("ACIMA DA", 100, WHITE, "Black", 10, maxw=560), 330, 640, 1.2 - 0.2 * eback(prog(lt, 4.2, .35)), eo(prog(lt, 4.2, .2)))
        put(L, T("INFLAÇÃO", 104, TOMATO, "Black", 10, maxw=560), 330, 770, 1.2 - 0.2 * eback(prog(lt, 4.5, .35)), eo(prog(lt, 4.5, .2)))
        put(L, UP, 330, 930, eback(prog(lt, 4.8, .35)) * (1 + 0.05 * math.sin(lt * 6)), 1)
    sc = 0.85; fx, fy = 380, 1440
    expr = "think" if lt < 4.2 else "worry"
    sp, hp = person(TEO, t, expr, hands=[(HIP[0] - 70, 380), (HIP[0] + 160, 260)], look=0.8)
    place(L, sp, fx, fy, sc)
    return bg

def bar_row(L, lt, t0, y, icon, label, pct_txt, frac, col, arr_im, icon_sc=0.8):
    if lt < t0: return
    p = eo(prog(lt, t0, .35))
    put(L, icon, 170, y, eback(prog(lt, t0, .4)) * icon_sc, 1)
    put(L, T(label, 50, WHITE, "Black", 8), 300 + T(label, 50, WHITE, "Black", 8).width / 2 - (1 - p) * 120, y - 44, 1, p)
    # barra
    bw = int(620 * frac * eo(prog(lt, t0 + 0.2, 0.9)))
    d = ImageDraw.Draw(L, "RGBA")
    d.rounded_rectangle((300, y + 4, 300 + 620, y + 46), 20, fill=(0, 0, 0, 90))
    if bw > 20:
        d.rounded_rectangle((300, y + 4, 300 + bw, y + 46), 20, fill=col + (255,), outline=INK, width=5)
    pt = T(pct_txt, 64, col, "Anton", 8)
    put(L, pt, 930 - pt.width / 2, y - 46, eback(prog(lt, t0 + 0.6, .3)) if lt > t0 + 0.6 else 0.01, 1)

def scene_subiu(t, fi, L):
    lt = t - S2
    bg = background(t, fi, "a")
    put(L, pill("O QUE MAIS SUBIU", TOMATO, WHITE, 54), W / 2, 400, eback(prog(lt, 0, .35)), 1)
    bar_row(L, lt, 0.3, 590, ONION_SM, "CEBOLA", "+108,2%", 1.0, TOMATO, UP, 1.25)
    bar_row(L, lt, 2.9, 790, POTATO, "BATATA", "+54,5%", 0.5, (255, 150, 80), UP, 0.95)
    bar_row(L, lt, 4.6, 990, FISH, "BACALHAU", "+12,7%", 0.12, AMBER, UP, 0.85)
    sc = 0.72; fx, fy = 850, 1440
    sp, hp = person(TEO, t, "shock", hands=[(HIP[0] - 90, 250), (HIP[0] + 90, 250)], look=-0.6)
    place(L, sp, fx, fy, sc)
    for i in range(3):
        ph = (lt * 0.8 + i / 3) % 1
        put(L, UP, 640 + i * 70, 1380 - ph * 160, 0.45, (1 - ph) * prog(lt, 0.3, .4))
    return bg

def scene_caiu(t, fi, L):
    lt = t - S3
    bg = background(t, fi, "b")
    put(L, pill("MAS FICOU MAIS BARATO", MINT, INK, 52), W / 2, 400, eback(prog(lt, 0, .35)), 1)
    rows = [(1.3, BOTTLE, "AZEITE", "-13,7%", 0.6), (4.0, SUGAR, "AÇÚCAR", "-12,8%", 0.75),
            (5.7, HAM, "CARNE DE PORCO", "-7,2%", 0.75), (6.4, DRUM, "FRANGO", "-5,6%", 0.75)]
    for i, (t0, ic, lab, pct, isc) in enumerate(rows):
        y = 540 + i * 150
        if lt < t0: continue
        p = eo(prog(lt, t0, .35))
        put(L, ic, 170, y, eback(prog(lt, t0, .4)) * isc, 1)
        tl = T(lab, 52 if len(lab) < 10 else 42, WHITE, "Black", 8)
        put(L, tl, 290 + tl.width / 2 - (1 - p) * 120, y, 1, p)
        pt = T(pct, 66, MINT, "Anton", 8)
        put(L, pt, 895, y, eback(prog(lt, t0 + 0.3, .3)) if lt > t0 + 0.3 else 0.01, 1)
    sc = 0.64; fx, fy = W / 2, 1440
    sp, hp = person(TEO, t, "laugh" if lt > 1.3 else "smile", hands=[(HIP[0] - 110, 200), (HIP[0] + 110, 200)], look=-0.5)
    place(L, sp, fx, fy, sc)
    for i in range(3):
        ph = (lt * 0.7 + i / 3) % 1
        for bx in (220, 860):
            put(L, DOWN, bx + (i - 1) * 70, 1200 + ph * 180, 0.5, (1 - ph) * prog(lt, 1.3, .4))
    return bg

def numcirc(n, col):
    circ = Image.new("RGBA", (120, 120), (0, 0, 0, 0)); dc = ImageDraw.Draw(circ)
    dc.ellipse((0, 0, 119, 119), fill=INK); dc.ellipse((7, 7, 112, 112), fill=col)
    num = T(str(n), 80, INK, "Black", 0)
    circ.alpha_composite(num, (60 - num.width // 2, 60 - num.height // 2))
    return circ
CIRCS = [numcirc(i + 1, AMBER) for i in range(3)]

def scene_dica(t, fi, L):
    lt = t - S4
    bg = background(t, fi, "a")
    put(L, pill("PRA SALVAR O BOLSO", AMBER, INK, 52), W / 2, 400, eback(prog(lt, 0, .35)), 1)
    items = [("COMPARA PREÇO", 1.8), ("COZINHA EM CASA", 4.0), ("DIVIDE A CEIA", 5.3)]
    for i, (lab, t0) in enumerate(items):
        y = 540 + i * 140
        if lt > t0:
            p = eo(prog(lt, t0, .3))
            put(L, CIRCS[i], 160, y, eback(prog(lt, t0, .3)), 1)
            put(L, T(lab, 66, WHITE, "Black", 9, maxw=740), 600 - (1 - p) * 200, y, 1, p)
    if lt > 6.3:
        put(L, T("CADA UM LEVA UM PRATO", 50, MINT, "Black", 8), W / 2, 950, 1.2 - 0.2 * eback(prog(lt, 6.3, .3)), eo(prog(lt, 6.3, .2)))
    # mesa: Téo no centro com o peru; Lu e Dan chegam dos lados com pratos
    sc = 0.72
    sp, hp = person(TEO, t, "smile" if lt < 5.3 else "laugh", hands=[(HIP[0] - 80, 330), (HIP[0] + 80, 330)])
    place(L, sp, W / 2, 1440, sc)
    put(L, ROAST, W / 2, 1380, 0.85, 1)
    for k, (cfg, dsh, side) in enumerate(((LU, DISH1, -1), (DAN, DISH2, 1))):
        t0 = 5.3 + k * 0.4
        if lt > t0:
            pp = eo(prog(lt, t0, 1.0))
            fx = lerp(W / 2 + side * 760, W / 2 + side * 330, pp)
            walking = pp < 1
            stp = math.sin(lt * 12) * 22 if walking else 0
            feet = [(HIP[0] - 22 + stp, GL), (HIP[0] + 22 - stp, GL)]
            hx = HIP[0] - side * 120
            sp2, hp2 = person(cfg, t, "laugh" if not walking else "smile", hands=[(hx - 20, 300), (hx + 20, 300)], look=-side * 0.8, feet=feet, ph=k)
            place(L, sp2, fx, 1440, sc)
            px, py = lw(fx, 1440, sc, (hx, 300))
            put(L, dsh, px, py - 40, 0.8, 1)
    if lt > 6.6: sparkles(L, W / 2, 1180, t, 10, 330, AMBER, prog(lt, 6.6, .4))
    return bg

def scene_q(t, fi, L):
    lt = t - S5
    bg = background(t, fi, "a")
    put(L, T("O QUE NÃO PODE", 90, WHITE, "Black", 10), W / 2, 480, 1.2 - 0.2 * eback(prog(lt, 0, .35)), eo(prog(lt, 0, .2)))
    put(L, T("FALTAR NA SUA CEIA?", 84, AMBER, "Black", 10), W / 2, 600, 1.2 - 0.2 * eback(prog(lt, 0.4, .35)), eo(prog(lt, 0.4, .2)))
    put(L, ROAST, W / 2, 940, 1.15 + 0.02 * math.sin(lt * 4), eo(prog(lt, 0.2, .3)))
    steam(L, W / 2, 800, t)
    sparkles(L, W / 2, 930, t, 10, 330, AMBER, prog(lt, 0.4, .4))
    if lt > 2.0:
        put(L, pill("COMENTA AQUI", TOMATO, WHITE, 56), W / 2, 1260, eback(prog(lt, 2.0, .35)), 1)
        put(L, DOWN.rotate(0), W / 2, 1380 + 10 * math.sin(lt * 8), 0.7, eo(prog(lt, 2.2, .2)))
    return bg

def scene_end(t, fi, L):
    lt = t - SEGUE
    bg = background(t, fi, "a")
    fade = 1 - eo(prog(t, LOGO_T - 0.1, .25))
    put(L, T("SEGUE", 190, WHITE, "Black", 12), W / 2, 780, 1.3 - .3 * eo(prog(lt, 0, .2)), eo(prog(lt, 0, .15)) * fade)
    put(L, T("PRA MAIS", 150, AMBER, "Black", 12), W / 2, 970, 1.3 - .3 * eo(prog(lt, .2, .2)), eo(prog(lt, .2, .15)) * fade)
    if t > LOGO_T:
        l2 = t - LOGO_T
        put(L, LOGO, W / 2, 820, 0.85 * eback(prog(l2, 0, .5)), eo(prog(l2, 0, .2)))
        put(L, T("@over7oficial", 64, WHITE, "ExtraBold", 8), W / 2, 1180, 1, eo(prog(l2, .3, .3)))
    return bg

def compose(t, fi):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < S1: img = scene_hook(t, fi, L)
    elif t < S2: img = scene_fonte(t, fi, L)
    elif t < S3: img = scene_subiu(t, fi, L)
    elif t < S4: img = scene_caiu(t, fi, L)
    elif t < S5: img = scene_dica(t, fi, L)
    elif t < SEGUE: img = scene_q(t, fi, L)
    else: img = scene_end(t, fi, L)
    img.alpha_composite(L)
    return img

def frame(fi):
    t = fi / FPS
    img = compose(t, fi)
    for tc, dur in ((S2, .35), (S3, .4), (S4, .4), (S5, .35)):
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

# ---------- audio: celesta/sinos natalinos suaves + pad quente, sem batida ----------
def audio(path):
    SR = 44100; NS = int(SR * DUR); A = np.zeros(NS, np.float32); R = np.random.default_rng(11)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < NS: e = min(NS, i + len(sig)); A[i:e] += g * sig[:e - i]
    def mt(m): return 440 * 2 ** ((m - 69) / 12)
    def celesta(f, d=1.4, g=0.04):
        x = X(d); env = np.exp(-x * 3.2) * np.clip(x / 0.004, 0, 1)
        return (np.sin(2 * np.pi * f * x) + 0.35 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x * 6) + 0.12 * np.sin(2 * np.pi * 3.01 * f * x) * np.exp(-x * 9)) * env * g
    def pad(fs, d, g=0.03):
        x = X(d); env = np.clip(x / 1.5, 0, 1) * np.clip((d - x) / 1.5, 0, 1)
        s = sum(np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * f * 1.004 * x) + 0.3 * np.sin(2 * np.pi * f * 0.996 * x) for f in fs)
        return s * env * g
    def soft_noise(n, k=60):
        z = R.normal(0, 1, n).astype(np.float32); c = np.cumsum(np.concatenate([np.zeros(k), z])); return (c[k:] - c[:-k]) / k
    # G major, aconchegante: Gmaj7 - Em7 - Cmaj7 - D6
    chords = [[43, 55, 59, 62, 66], [40, 52, 55, 59, 62], [36, 52, 55, 59, 64], [38, 54, 57, 62, 59]]
    mel = [[74, 71, 74, 76], [71, 67, 69, 71], [72, 71, 67, 64], [66, 69, 71, 74]]
    bar = 2.8; t0 = 0.05; i = 0
    while t0 < DUR - 0.3:
        ch = chords[i % 4]
        add(pad([mt(m) for m in ch[1:4]], bar + 1.5, 0.010), t0)
        add(celesta(mt(ch[0] + 12), 2.0, 0.045), t0)
        for k, m in enumerate(mel[i % 4]):
            add(celesta(mt(m), 1.3, 0.02 if k % 2 else 0.026), t0 + k * bar / 4 + 0.02)
        t0 += bar; i += 1
    def chime(f, d=1.2, g=0.05): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2.01 * f * x)) * np.exp(-x * 3.5) * g
    def whoosh(d, g, up=True):
        n = soft_noise(int(d * SR), 90); x = X(d)[:len(n)]; e = (x / d) ** 2 if up else np.sin(np.pi * x / d)
        return n * e * g
    def pop(f=700, g=0.05): x = X(0.12); return np.sin(2 * np.pi * (f + 900 * x) * x) * np.exp(-x * 30) * g
    def bells(g=0.03):
        out = np.zeros(int(0.9 * SR), np.float32)
        for k in range(6):
            s = chime(2400 + 300 * (k % 3), 0.5, g); j = int(k * 0.06 * SR); out[j:j + len(s)] += s[:len(out) - j]
        return out
    def boing(g=0.04, up=True):
        x = X(0.35); f = 300 + (500 if up else -150) * x / 0.35
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 8) * g
    add(bells(0.03), 0.02); add(whoosh(0.6, 0.18, False), 0.0)
    add(chime(880, 1.2, 0.03), 1.0); add(boing(0.05), 4.3); add(pop(800, 0.05), 5.0)
    add(whoosh(0.5, 0.16), S1 - 0.3); add(pop(600, 0.03), S1 + 0.1)
    for k in range(9): add(pop(900 + k * 30, 0.012), S1 + 0.5 + k * 0.26)
    add(boing(0.04), S1 + 4.2)
    add(whoosh(0.4, 0.15), S2 - 0.3)
    for tt in (0.3, 2.9, 4.6): add(boing(0.04), S2 + tt); add(pop(700, 0.03), S2 + tt + 0.6)
    add(whoosh(0.4, 0.15), S3 - 0.2)
    for tt in (1.3, 4.0, 5.7, 6.4): add(boing(0.035, False), S3 + tt); add(chime(1046, 0.8, 0.025), S3 + tt + 0.3)
    add(whoosh(0.4, 0.15), S4 - 0.3)
    for tt in (1.8, 4.0, 5.3): add(chime(1318, 0.8, 0.03), S4 + tt)
    add(bells(0.03), S4 + 6.4)
    add(whoosh(0.4, 0.14), S5 - 0.2); add(pop(900, 0.04), S5 + 2.0)
    add(whoosh(0.5, 0.2), SEGUE - 0.4); add(chime(1175, 1.6, 0.04), SEGUE); add(bells(0.03), LOGO_T)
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
    print(N, DUR)
