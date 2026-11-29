import numpy as np, subprocess, os, sys, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
DUR = 35.0
N = int(DUR * FPS)
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
BLUE = (61, 123, 255)
CYAN = (120, 200, 255)
WHITE = (255, 255, 255)
NAVY = (11, 16, 32)
random.seed(7); np.random.seed(7)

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
def T(text, size, color=WHITE, w="Black", stroke=0, sfill=(0, 0, 0)):
    k = (text, size, color, w, stroke, sfill)
    if k in _tc: return _tc[k]
    f = F(size, w)
    bb = f.getbbox(text, stroke_width=stroke)
    im = Image.new("RGBA", (bb[2] - bb[0] + 20, bb[3] - bb[1] + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((10 - bb[0], 10 - bb[1]), text, font=f, fill=color, stroke_width=stroke, stroke_fill=sfill)
    _tc[k] = im
    return im

_gc = {}
def glow(im, color=BLUE, r=18, key=None):
    k = (id(im), color, r)
    if k in _gc: return _gc[k]
    pad = r * 3
    g = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    a = im.split()[3]
    col = Image.new("RGBA", im.size, color + (255,))
    col.putalpha(a)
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
        im = im.copy(); al = im.split()[3].point(lambda v: int(v * a)); im.putalpha(al)
    L.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def clamp(x, a=0, b=1): return max(a, min(b, x))
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eback(x):
    x = clamp(x); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def prog(t, t0, d): return clamp((t - t0) / d)

# ---------- voice timing (from vidIQ) ----------
LINES = [
    (0.0, 3.474, "Peraí... você ainda edita vídeo um por um?"),
    (3.474, 9.900, "Gente, eu passava horas nisso. E postava o quê? Um vídeo por dia... quando dava."),
    (9.900, 12.826, None),  # logo speaks
    (12.826, 19.905, "Você abre, escolhe... e ele te entrega vídeo pronto. Mais de trinta por dia. É só postar."),
    (19.905, 22.753, "Perfil parado? Nunca mais."),
    (22.753, 28.395, "E o melhor: vinte e sete reais. Uma vez só. Chega na hora no seu e-mail."),
    (28.395, 32.758, None),  # CTA speaks
]
KEY = {"horas", "OVER7", "pronto.", "trinta", "postar.", "Nunca", "mais.", "vinte", "sete", "reais.", "só.", "hora", "um", "por"}
CAPS = []
for t0, t1, txt in LINES:
    if not txt: continue
    words = txt.split()
    chunks, cur = [], []
    for wd in words:
        cur.append(wd)
        if len(cur) >= 3 or wd.endswith(("?", ".", "...", ":")):
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    tot = sum(len(" ".join(c)) for c in chunks)
    tt = t0 + 0.05
    for c in chunks:
        dd = (t1 - t0 - 0.1) * len(" ".join(c)) / tot
        CAPS.append((tt, tt + dd, c)); tt += dd

def caption_img(words):
    k = ("cap",) + tuple(words)
    if k in _tc: return _tc[k]
    f = F(70, "Black")
    parts, x = [], 0
    for wd in words:
        wdu = wd.upper()
        bw = f.getbbox(wdu + " ", stroke_width=6)[2]
        parts.append((wdu, x, BLUE if wd in KEY else WHITE)); x += bw
    im = Image.new("RGBA", (x + 30, 130), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for wdu, xx, col in parts:
        d.text((15 + xx, 20), wdu, font=f, fill=col, stroke_width=6, stroke_fill=(5, 8, 18))
    if im.width > 960:
        s = 960 / im.width; im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    _tc[k] = im
    return im

# ---------- impacts ----------
IMP = [(0.0, .5), (3.474, .6), (7.0, .7), (9.9, 1.0), (12.826, .6), (15.2, .8), (19.905, .8), (22.753, .9), (28.395, .9), (32.758, 1.0)]
FLASH = [(3.474, .35), (9.9, .9), (12.826, .3), (19.905, .35), (22.753, .5), (28.395, .4), (32.758, .7)]

# ---------- background ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt((xx - W / 2) ** 2 + ((yy - H * 0.45) * 0.8) ** 2) / (H * 0.62)
base = np.zeros((H, W, 3), np.float32)
c0 = np.array([22, 34, 72], np.float32); c1 = np.array(NAVY, np.float32); c2 = np.array([4, 6, 12], np.float32)
k1 = np.clip(r, 0, 1)[..., None]
base = c0 * (1 - k1) + c1 * k1
k2 = np.clip((r - 0.8) / 0.6, 0, 1)[..., None]
base = base * (1 - k2) + c2 * k2
GRAIN = [np.random.normal(0, 5, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
GRAIN = [np.kron(g, np.ones((2, 2), np.float32))[..., None] for g in GRAIN]
# faint grid lines
grid = np.zeros((H, W), np.float32)
grid[::90, :] = 1; grid[:, ::90] = 1
gridfade = np.exp(-((xx - W / 2) ** 2 + (yy - H / 2) ** 2) / (2 * 520 ** 2))
GRID = (grid * gridfade * 10)[..., None]

# particles
P = [dict(x=random.uniform(0, W), y=random.uniform(0, H), vy=random.uniform(-40, -12), s=random.uniform(1.5, 4.5),
          a=random.uniform(.25, .8), ph=random.uniform(0, 6.28)) for _ in range(140)]
BURST = []
for t0, s in IMP:
    if s >= .8:
        for i in range(60):
            ang = random.uniform(0, 6.283); sp = random.uniform(500, 1500)
            BURST.append((t0, W / 2, H * 0.42, math.cos(ang) * sp, math.sin(ang) * sp, random.uniform(2, 5)))

def background(t, fi):
    arr = base + GRID * (0.6 + 0.4 * math.sin(t * 1.3)) + GRAIN[fi % 6]
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    for p in P:
        y = (p["y"] + p["vy"] * t) % H
        x = p["x"] + 14 * math.sin(t * .7 + p["ph"])
        a = int(255 * p["a"] * (0.6 + 0.4 * math.sin(t * 2 + p["ph"])))
        s = p["s"]
        d.ellipse((x - s, y - s, x + s, y + s), fill=(150, 190, 255, a))
    for t0, x0, y0, vx, vy, s in BURST:
        dt = t - t0
        if 0 <= dt < 1.2:
            dmp = (1 - math.exp(-dt * 3)) / 3
            x = x0 + vx * dmp; y = y0 + vy * dmp
            a = int(255 * (1 - dt / 1.2))
            d.ellipse((x - s, y - s, x + s, y + s), fill=(170, 210, 255, a))
    # rings
    for t0, s in IMP:
        dt = t - t0
        if 0 <= dt < 1.4:
            for j in range(3):
                rr = 60 + (dt - j * .12) * 900
                if rr <= 0: continue
                a = int(200 * s * clamp(1 - (dt - j * .12) / 1.2))
                if a <= 0: continue
                cy = H * 0.42
                d.ellipse((W / 2 - rr, cy - rr, W / 2 + rr, cy + rr), outline=BLUE + (a,), width=4 - j)
    # idle concentric rings
    for j in range(4):
        rr = 220 + j * 120 + 20 * math.sin(t * 1.5 + j)
        cy = H * 0.42
        d.ellipse((W / 2 - rr, cy - rr, W / 2 + rr, cy + rr), outline=(61, 123, 255, 22), width=2)
    return im

# ---------- assets ----------
def rrect(w, h, rad, fill, outline=None, width=0):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), rad, fill=fill, outline=outline, width=width)
    return im

LOGO = Image.open("/home/claude/over7-videos/pipeline/OVER7_foto_perfil.png").convert("RGBA").resize((620, 620), Image.LANCZOS)
m = Image.new("L", LOGO.size, 0)
ImageDraw.Draw(m).ellipse((40, 40, 580, 580), fill=255)
m = m.filter(ImageFilter.GaussianBlur(40))
LOGO.putalpha(m)

def coeffs(pa, pb):
    A = []
    for p1, p2 in zip(pa, pb):
        A.append([p1[0], p1[1], 1, 0, 0, 0, -p2[0] * p1[0], -p2[0] * p1[1]])
        A.append([0, 0, 0, p1[0], p1[1], 1, -p2[1] * p1[0], -p2[1] * p1[1]])
    A = np.array(A, float); B = np.array(pb, float).reshape(8)
    return np.linalg.solve(A, B).tolist()

def rot3d(im, ay, ax=0.0, f=1400):
    """rotate flat image around its center by ay (y-axis) and ax (x-axis) degrees, perspective."""
    w, h = im.size
    cyr, syr = math.cos(math.radians(ay)), math.sin(math.radians(ay))
    cxr, sxr = math.cos(math.radians(ax)), math.sin(math.radians(ax))
    pts = []
    for (x, y) in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]:
        X = x * cyr; Z = x * syr
        Y = y * cxr - Z * sxr * 0; Z = Z + y * sxr
        s = f / (f + Z)
        pts.append((X * s, Y * s))
    minx = min(p[0] for p in pts); miny = min(p[1] for p in pts)
    maxx = max(p[0] for p in pts); maxy = max(p[1] for p in pts)
    ow, oh = int(maxx - minx) + 2, int(maxy - miny) + 2
    dst = [(p[0] - minx, p[1] - miny) for p in pts]
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    c = coeffs(dst, src)
    return im.transform((ow, oh), Image.PERSPECTIVE, c, Image.BICUBIC)

# video card (9:16 mini reel)
CARD_COLORS = [(61, 123, 255), (130, 90, 255), (0, 190, 255), (255, 110, 160), (60, 210, 160), (255, 180, 60)]
def video_card(i, w=190, h=338):
    im = rrect(w, h, 22, (20, 28, 56, 255), outline=(90, 130, 230, 200), width=3)
    c = CARD_COLORS[i % len(CARD_COLORS)]
    g = Image.new("RGBA", (w - 16, int(h * .62)), c + (255,))
    gm = Image.linear_gradient("L").resize(g.size).point(lambda v: 120 + v // 2)
    g.putalpha(gm)
    mask = Image.new("L", g.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, g.width - 1, g.height - 1), 16, fill=255)
    gg = Image.new("RGBA", g.size, (0, 0, 0, 0)); gg.paste(g, (0, 0), mask)
    im.alpha_composite(gg, (8, 8))
    d = ImageDraw.Draw(im)
    cx, cy = w // 2, 8 + int(h * .31)
    d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=(255, 255, 255, 230))
    d.polygon([(cx - 9, cy - 15), (cx - 9, cy + 15), (cx + 16, cy)], fill=c + (255,))
    y0 = 8 + int(h * .62) + 16
    d.rounded_rectangle((14, y0, w - 30, y0 + 14), 7, fill=(200, 215, 255, 200))
    d.rounded_rectangle((14, y0 + 26, w - 70, y0 + 38), 6, fill=(120, 140, 200, 160))
    d.ellipse((14, h - 46, 44, h - 16), fill=c + (255,))
    d.rounded_rectangle((52, h - 38, 120, h - 26), 6, fill=(120, 140, 200, 160))
    return im
CARDS = [video_card(i) for i in range(12)]

def phone(w=560, h=1000):
    im = rrect(w, h, 70, (8, 10, 20, 255), outline=(110, 140, 220, 255), width=6)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((w // 2 - 80, 22, w // 2 + 80, 52), 15, fill=(0, 0, 0, 255))
    return im
PHONE = phone()

def notif(icon, title, sub, w=500):
    im = rrect(w, 120, 30, (28, 38, 74, 245), outline=(80, 120, 220, 255), width=2)
    d = ImageDraw.Draw(im)
    d.ellipse((20, 22, 96, 98), fill=BLUE + (255,))
    if icon == "heart":
        d.ellipse((38, 44, 60, 66), fill=WHITE); d.ellipse((56, 44, 78, 66), fill=WHITE)
        d.polygon([(39, 60), (77, 60), (58, 84)], fill=WHITE)
    elif icon == "user":
        d.ellipse((47, 36, 69, 58), fill=WHITE); d.pieslice((36, 60, 80, 104), 180, 360, fill=WHITE)
    else:
        d.polygon([(48, 40), (48, 80), (80, 60)], fill=WHITE)
    d.text((116, 26), title, font=F(34, "ExtraBold"), fill=WHITE)
    d.text((116, 70), sub, font=F(26, "SemiBold"), fill=(170, 190, 240))
    return im
NOTIFS = [notif("user", "Novo seguidor", "@ana.empreende"),
          notif("heart", "Curtiu seu Reel", "@lucas.vendas e mais 48"),
          notif("play", "Reel em alta", "1.204 visualizações"),
          notif("user", "Novo seguidor", "@bia.digital"),
          notif("heart", "Curtiu seu Reel", "@rafa.oficial e mais 120")]

def price_tag():
    w, h = 640, 400
    im = rrect(w, h, 46, (240, 245, 255, 255))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, w - 11, h - 11), 38, outline=BLUE + (255,), width=6)
    d.ellipse((40, h // 2 - 22, 84, h // 2 + 22), fill=NAVY + (255,))
    t1 = T("R$", 90, NAVY, "Black"); t2 = T("27", 250, BLUE, "Black")
    im.alpha_composite(t1, (125, 95)); im.alpha_composite(t2, (290, 20))
    t3 = T("PAGAMENTO ÚNICO", 40, NAVY, "ExtraBold")
    im.alpha_composite(t3, (w // 2 - t3.width // 2 + 20, h - 100))
    return im
TAG = price_tag()

def pill(text, fill=BLUE, tc=WHITE, size=38):
    t = T(text, size, tc, "ExtraBold")
    im = rrect(t.width + 60, t.height + 30, (t.height + 30) // 2, fill + (255,))
    im.alpha_composite(t, (30, 15))
    return im

def clock(t, spin):
    s = 420
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((10, 10, s - 10, s - 10), outline=WHITE + (255,), width=12)
    for i in range(12):
        a = i * math.pi / 6
        r1, r2 = s / 2 - 34, s / 2 - 58 if i % 3 == 0 else s / 2 - 46
        d.line((s / 2 + r1 * math.sin(a), s / 2 - r1 * math.cos(a), s / 2 + r2 * math.sin(a), s / 2 - r2 * math.cos(a)), fill=(160, 190, 255, 255), width=6)
    am = spin * 2 * math.pi; ah = am / 12
    d.line((s / 2, s / 2, s / 2 + 150 * math.sin(am), s / 2 - 150 * math.cos(am)), fill=BLUE + (255,), width=10)
    d.line((s / 2, s / 2, s / 2 + 100 * math.sin(ah), s / 2 - 100 * math.cos(ah)), fill=WHITE + (255,), width=14)
    d.ellipse((s / 2 - 16, s / 2 - 16, s / 2 + 16, s / 2 + 16), fill=WHITE + (255,))
    return im

def editor(t, p):
    w, h = 900, 560
    im = rrect(w, h, 34, (18, 24, 48, 245), outline=(70, 100, 190, 255), width=3)
    d = ImageDraw.Draw(im)
    for i, c in enumerate([(255, 95, 95), (255, 200, 80), (90, 210, 120)]):
        d.ellipse((30 + i * 40, 26, 54 + i * 40, 50), fill=c + (255,))
    d.rounded_rectangle((40, 80, w - 40, 300), 18, fill=(8, 12, 26, 255))
    d.polygon([(w / 2 - 30, 150), (w / 2 - 30, 230), (w / 2 + 40, 190)], fill=(80, 100, 160, 255))
    rng = random.Random(3)
    for row in range(3):
        x = 40
        while x < w - 60:
            ln = rng.randint(60, 180)
            c = CARD_COLORS[rng.randint(0, 5)]
            d.rounded_rectangle((x, 330 + row * 50, min(x + ln, w - 40), 368 + row * 50), 8, fill=c + (190,))
            x += ln + 8
    ph = 40 + (w - 80) * (0.08 + 0.05 * math.sin(t * 6))
    d.line((ph, 320, ph, 480), fill=WHITE + (255,), width=4)
    # export bar
    d.rounded_rectangle((40, 500, w - 40, 530), 15, fill=(40, 50, 90, 255))
    d.rounded_rectangle((40, 500, 40 + (w - 80) * p, 530), 15, fill=BLUE + (255,))
    return im

# ---------- scenes ----------
def scene(L, t):
    CY = int(H * 0.40)
    # S0 hook 0-3.47
    if t < 3.474:
        spin = t * 3.2
        a = eo(prog(t, 0, .25))
        put(L, glow(T("●", 10)), W / 2, CY, 1, 0)
        put(L, clock(t, spin), W / 2, CY - 40, 0.9 + 0.1 * eback(prog(t, 0, .4)), a)
        words = ["CORTA", "AJUSTA", "EXPORTA", "REPETE", "CORTA", "AJUSTA", "EXPORTA", "REPETE", "DE NOVO"]
        i = min(int(t / 0.38), len(words) - 1)
        lt = t - i * 0.38
        tw = T(words[i], 120, WHITE, "Black")
        put(L, glow(tw, BLUE, 16), W / 2, CY + 300, 1, .8)
        put(L, tw, W / 2, CY + 300, 1.25 - .25 * eo(lt / .15), 1)
        tag = T("23:47", 54, CYAN, "ExtraBold")
        put(L, tag, W / 2, CY - 330, 1, a)
    # S1 3.47-9.9 tedious editor
    elif t < 9.9:
        lt = t - 3.474
        if t < 7.0:
            p = 0.03 + 0.09 * prog(t, 3.474, 3.5)
            e = editor(t, p)
            ang = -14 + 6 * math.sin(lt * .6)
            e3 = rot3d(e, ang, 8)
            put(L, e3, W / 2, CY + 20, 0.85 + 0.15 * eback(prog(lt, 0, .5)), eo(prog(lt, 0, .25)))
            lab = T(f"Exportando… {int(p*100)}%", 52, WHITE, "ExtraBold")
            put(L, lab, W / 2, CY - 300, 1, eo(prog(lt, .2, .3)))
            hrs = T(f"{int(1 + prog(t, 3.474, 3.4) * 3)}h", 140, BLUE, "Black")
            put(L, glow(hrs), W / 2 + 330, CY + 330, 1, .8 * eo(prog(lt, .6, .3)))
            put(L, hrs, W / 2 + 330, CY + 330, eback(prog(lt, .6, .4)), eo(prog(lt, .6, .3)))
        else:
            lt2 = t - 7.0
            one = T("1", 520, WHITE, "Black")
            put(L, glow(one, BLUE, 30), W / 2 - 60, CY + 20, 1, .9)
            put(L, one, W / 2 - 60, CY + 20, 1.4 - .4 * eo(lt2 / .25), 1)
            u = T("/dia", 120, BLUE, "Black")
            put(L, u, W / 2 + 210, CY + 120, 1, eo(prog(lt2, .25, .3)))
            sad = T("…e olhe lá", 56, (170, 185, 230), "SemiBold")
            put(L, sad, W / 2, CY - 300, 1, eo(prog(lt2, 1.4, .4)))
    # S2 9.9-12.83 reveal
    elif t < 12.826:
        lt = t - 9.9
        s = 0.5 + 0.5 * eback(prog(lt, 0, .7))
        put(L, LOGO, W / 2, CY - 30, s * (1 + .03 * math.sin(lt * 3)), eo(prog(lt, 0, .2)), rot=(1 - eo(prog(lt, 0, .8))) * 25)
        wm = T("OVER7", 150, WHITE, "Black")
        mo = T("MOTION", 86, BLUE, "Black")
        put(L, glow(wm, BLUE, 22), W / 2, CY + 360, 1, .9 * eo(prog(lt, .4, .3)))
        put(L, wm, W / 2, CY + 360, 1.3 - .3 * eo(prog(lt, .4, .25)), eo(prog(lt, .4, .2)))
        put(L, mo, W / 2, CY + 480, 1, eo(prog(lt, .7, .3)))
    # S3 12.83-19.9 generate + grid
    elif t < 19.905:
        lt = t - 12.826
        if lt < 2.2:
            press = 1 - 0.12 * math.exp(-((lt - 1.2) ** 2) / .005) if lt > 1.0 else 1
            b = pill("  GERAR VÍDEOS  ", BLUE, WHITE, 64)
            put(L, glow(b, BLUE, 30), W / 2, CY + 40, press, .9 * eo(prog(lt, 0, .3)))
            put(L, b, W / 2, CY + 40, press * eback(prog(lt, 0, .4)), eo(prog(lt, 0, .3)))
            # cursor
            cx = W / 2 + 260 - 200 * eo(prog(lt, .2, .8)); cy = CY + 260 - 180 * eo(prog(lt, .2, .8))
            cur = Image.new("RGBA", (70, 90), (0, 0, 0, 0))
            ImageDraw.Draw(cur).polygon([(5, 5), (5, 75), (24, 58), (38, 86), (50, 80), (36, 52), (62, 52)], fill=WHITE, outline=(0, 0, 0), width=3)
            put(L, cur, cx + 20, cy + 30, press, eo(prog(lt, .2, .2)))
            if lt > 1.2:
                rr = (lt - 1.2) * 600
                d = ImageDraw.Draw(L)
                d.ellipse((W / 2 - rr, CY + 40 - rr, W / 2 + rr, CY + 40 + rr), outline=CYAN + (int(255 * clamp(1 - (lt - 1.2) / .8)),), width=6)
        else:
            lt2 = lt - 2.2
            gw, gh = 4 * 200 + 3 * 22, 3 * 350 + 2 * 22
            G = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
            for i in range(12):
                rr_, cc = divmod(i, 4)
                p = eback(prog(lt2, i * .07, .35))
                if p <= 0: continue
                c = CARDS[i].resize((max(1, int(190 * p)), max(1, int(338 * p))), Image.BILINEAR)
                x = cc * 222 + 100 - c.width // 2; y = rr_ * 372 + 175 - c.height // 2
                G.alpha_composite(c, (int(x) + 5, int(y)))
            ay = 28 - 20 * eo(prog(lt2, 0, 2.5)) + 3 * math.sin(lt2 * 1.2)
            G3 = rot3d(G, ay, 12)
            put(L, G3, W / 2, CY + 90, 0.76, 1)
            # counter
            n = int(30 * eo(prog(lt2, .2, 2.0)))
            num = T(f"{n}+", 230, WHITE, "Black")
            box = rrect(560, 300, 50, (8, 12, 28, 225), outline=BLUE + (255,), width=4)
            put(L, box, W / 2, CY + 40, eback(prog(lt2, .1, .4)), eo(prog(lt2, .1, .3)))
            put(L, glow(num, BLUE, 20), W / 2, CY + 10, 1, eo(prog(lt2, .1, .3)))
            put(L, num, W / 2, CY + 10, 1 + .08 * math.exp(-((lt2 % .25)) * 10) * (n < 30), eo(prog(lt2, .1, .3)))
            lbl = T("VÍDEOS PRONTOS / DIA", 40, CYAN, "ExtraBold")
            put(L, lbl, W / 2, CY + 150, 1, eo(prog(lt2, .4, .3)))
    # S4 19.9-22.75 phone notifications
    elif t < 22.753:
        lt = t - 19.905
        ph = PHONE.copy()
        for i, nt in enumerate(NOTIFS):
            p = eo(prog(lt, .15 + i * .42, .3))
            if p <= 0: continue
            y = 90 + i * 140 - (1 - p) * 60
            nn = nt.copy(); nn.putalpha(nn.split()[3].point(lambda v: int(v * p)))
            ph.alpha_composite(nn, (30, int(y)))
        ph3 = rot3d(ph, -16 + 8 * eo(prog(lt, 0, 1.5)), 6)
        put(L, ph3, W / 2, CY + 60, 0.88 * eback(prog(lt, 0, .45)) * 0.98 + 0.02, eo(prog(lt, 0, .2)))
        up = T("PERFIL ATIVO TODO DIA", 50, (90, 230, 160), "Black")
        put(L, up, W / 2, CY - 440, 1, eo(prog(lt, 1.6, .3)))
    # S5 22.75-28.4 price
    elif t < 28.395:
        lt = t - 22.753
        ay = (1 - eo(prog(lt, 0, .9))) * 85 + 9 * math.sin(lt * 1.6)
        tg = rot3d(TAG, ay, 6 * math.sin(lt * 1.1))
        put(L, glow(TAG, BLUE, 40), W / 2, CY - 20, 1.02, .55 * eo(prog(lt, .3, .5)))
        put(L, tg, W / 2, CY - 20, 1.0 + .02 * math.sin(lt * 3), eo(prog(lt, 0, .2)))
        p1 = pill("SEM MENSALIDADE", (30, 44, 90), WHITE, 40)
        p2 = pill("ACESSO NA HORA", BLUE, WHITE, 40)
        put(L, p1, W / 2, CY + 300, eback(prog(lt, 1.8, .4)), eo(prog(lt, 1.8, .3)))
        put(L, p2, W / 2, CY + 410, eback(prog(lt, 3.6, .4)), eo(prog(lt, 3.6, .3)))
        strike = T("R$ 297", 70, (150, 160, 200), "ExtraBold")
    # S6 28.4-32.76 CTA
    elif t < 32.758:
        lt = t - 28.395
        bounce = abs(math.sin(lt * 5)) * 50
        ar = Image.new("RGBA", (240, 260), (0, 0, 0, 0))
        ImageDraw.Draw(ar).polygon([(120, 0), (240, 130), (165, 130), (165, 260), (75, 260), (75, 130), (0, 130)], fill=BLUE + (255,))
        put(L, glow(ar, CYAN, 26), W / 2, CY - 230 - bounce, 1, eo(prog(lt, 0, .2)))
        put(L, ar, W / 2, CY - 230 - bounce, eback(prog(lt, 0, .35)), eo(prog(lt, 0, .2)))
        a1 = T("LINK", 210, WHITE, "Black"); a2 = T("NA BIO", 210, BLUE, "Black")
        put(L, glow(a1, BLUE, 24), W / 2, CY + 100, 1, .8 * eo(prog(lt, .15, .2)))
        put(L, a1, W / 2, CY + 100, 1.35 - .35 * eo(prog(lt, .15, .2)), eo(prog(lt, .15, .15)))
        put(L, a2, W / 2, CY + 330, 1.35 - .35 * eo(prog(lt, .45, .2)), eo(prog(lt, .45, .15)))
        sub = T("antes que você esqueça 😉".replace(" 😉", ""), 50, (170, 190, 240), "SemiBold")
        put(L, sub, W / 2, CY + 500, 1, eo(prog(lt, 1.6, .4)))
    # S7 end
    else:
        lt = t - 32.758
        s1 = T("SEGUE", 190, WHITE, "Black"); s2 = T("PRA MAIS", 150, BLUE, "Black")
        fade = 1 - eo(prog(lt, 1.0, .2))
        put(L, s1, W / 2, CY - 60, 1.3 - .3 * eo(prog(lt, 0, .2)), eo(prog(lt, 0, .15)) * fade)
        put(L, s2, W / 2, CY + 130, 1.3 - .3 * eo(prog(lt, .2, .2)), eo(prog(lt, .2, .15)) * fade)
        if lt > 1.2:
            l2 = lt - 1.2
            put(L, LOGO, W / 2, CY, 0.75 * eback(prog(l2, 0, .5)), eo(prog(l2, 0, .2)))
            h = T("@over7oficial", 58, WHITE, "ExtraBold")
            put(L, h, W / 2, CY + 330, 1, eo(prog(l2, .3, .3)))

def captions(L, t):
    for t0, t1, words in CAPS:
        if t0 <= t < t1:
            im = caption_img(words)
            lt = t - t0
            put(L, im, W / 2, 1330, 0.8 + 0.2 * eback(lt / .18), eo(lt / .1))

def camera(img, t):
    z = 1.0 + 0.012 * math.sin(t * .8)
    sx = sy = 0.0; ca = 0.0
    for t0, s in IMP:
        dt = t - t0
        if 0 <= dt < 0.6:
            e = math.exp(-dt * 9)
            z += 0.07 * s * e
            sx += 16 * s * e * math.sin(dt * 90)
            sy += 12 * s * e * math.cos(dt * 77)
            ca += 10 * s * e
    if abs(z - 1) > 1e-3 or abs(sx) > .3 or abs(sy) > .3:
        cx, cy = W / 2 + sx, H / 2 + sy
        img = img.transform((W, H), Image.AFFINE, (1 / z, 0, cx - W / 2 / z, 0, 1 / z, cy - H / 2 / z), Image.BILINEAR)
    arr = np.asarray(img.convert("RGB")).copy()
    if ca > 1:
        k = int(ca)
        arr[:, :, 0] = np.roll(arr[:, :, 0], k, axis=1)
        arr[:, :, 2] = np.roll(arr[:, :, 2], -k, axis=1)
    fl = 0.0
    for t0, s in FLASH:
        dt = t - t0
        if 0 <= dt < .4: fl = max(fl, s * math.exp(-dt * 12))
    if fl > .01:
        arr = (arr.astype(np.float32) * (1 - fl) + 255 * fl).astype(np.uint8)
    # global fade in/out
    return arr

def frame(fi):
    t = fi / FPS
    bg = background(t, fi)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    scene(L, t)
    bg.alpha_composite(L)
    arr = camera(bg, t)
    im = Image.fromarray(arr).convert("RGBA")
    C = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    captions(C, t)
    im.alpha_composite(C)
    return im.convert("RGB")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        ts = [float(x) for x in sys.argv[2:]]
        for t in ts:
            frame(int(t * FPS)).save(f"/home/claude/venda/s_{t:05.2f}.png")
        sys.exit()
    out = "/home/claude/venda/venda_v.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for fi in range(N):
        p.stdin.write(frame(fi).tobytes())
    p.stdin.close(); p.wait()
    os.replace(out, "/home/claude/venda/venda_v.mp4")
    print("ok")
