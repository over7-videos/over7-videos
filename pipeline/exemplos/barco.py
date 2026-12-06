import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estacao import (np, subprocess, math, random, wave, Image, ImageDraw, ImageFont, ImageFilter,
                     W, H, FPS, WHITE, INK, F, T, glow, put, put_pivot, clamp, eo, eio, eback, prog, lerp, lerpc,
                     grad, ik, rrect, bubble, zoomed, sparks, LOGO, BELL)

# SÉRIE "O Barco da Nina" — PARTE 1
# Nina (19) herda do avô um barquinho velho, o "ESPERANÇA". Sai pro mar todo dia antes do sol,
# mas os barcos grandes chegam primeiro: rede vazia. Volta com 3 peixes. Um homem de terno aparece
# no píer: "Te dou R$ 50 mil pelo barco. Mas tem que ser hoje." No mesmo minuto, um casal de turistas
# grita: "Moça, quanto pra dar uma volta no seu barco?" Ela olha a maleta, olha o barco... e responde: (CONTINUA)
OUT = "/home/claude/barco"
os.makedirs(OUT, exist_ok=True)
random.seed(21); np.random.seed(21)

YEL = (252, 198, 44)       # Nina's fisherman jacket
CORAL = (240, 92, 78)
TURQ = (36, 192, 186)
GOLD = (255, 214, 90)
MINT = (120, 230, 170)
CASH = (96, 182, 104)
CREAM = (250, 240, 214)

# ---------- timeline (vidIQ voiceover, voz Roberta) ----------
V = [0.0, 7.967, 11.363, 16.927, 20.48, 24.189, 27.899, 32.026, 38.635, 43.233]
S1, S2, S3, S4, S5, S6, S7, S8, S9 = V[1:]
LOGO_T = 45.5
DUR = 48.4
N = int(DUR * FPS)
IMP = [(0.0, .6), (1.15, .4), (3.4, .35), (5.6, .5), (S1, .35), (S2, .35), (S2 + 2.4, .5), (S3, .35), (S3 + 0.9, .3), (S3 + 1.6, .3), (S3 + 2.3, .5),
       (S4, .3), (S5, .45), (S5 + 2.0, .55), (S6, .5), (S6 + 1.6, .4), (S7, .35), (S7 + 1.7, .45), (S8, .3), (S8 + 1.5, .35), (S8 + 3.0, .7), (S9, .5), (LOGO_T, .3)]
FLASH = [(0.0, .25), (S2 + 2.4, .2), (S5, .25), (S6, .35), (S8 + 3.0, .3), (S9, .3)]

# ---------- sky / sea ----------
HZ = 1010
GROUND = 1330
xx_, yy_ = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
VIG = (1 - 0.42 * np.clip((np.sqrt((xx_ - W / 2) ** 2 + (yy_ - H * 0.47) ** 2) / (H * 0.62) - 0.45) / 0.6, 0, 1))[..., None]
SKIES = [
    grad([(0, (22, 20, 66)), (560, (92, 58, 132)), (HZ, (242, 140, 128)), (H, (242, 140, 128))]) * VIG,    # 0 pre-dawn
    grad([(0, (64, 84, 168)), (560, (236, 148, 150)), (HZ, (255, 208, 140)), (H, (255, 208, 140))]) * VIG,  # 1 sunrise
    grad([(0, (52, 140, 226)), (600, (138, 204, 242)), (HZ, (226, 242, 246)), (H, (226, 242, 246))]) * VIG,  # 2 bright morning
]
GRAIN = [np.kron(np.random.normal(0, 3.0, (H // 2, W // 2)).astype(np.float32), np.ones((2, 2), np.float32))[..., None] for _ in range(6)]
_skyc = {}
def sky_img(m, fi):
    q = round(m * 10) / 10
    k = (q, fi % 6)
    if k not in _skyc:
        a = int(math.floor(q)); b = min(2, a + 1); f = q - a
        arr = SKIES[a] * (1 - f) + SKIES[b] * f + GRAIN[fi % 6]
        _skyc[k] = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    return _skyc[k].copy()

def sea_cols(m):
    a = [((26, 44, 84), (10, 22, 46)), ((46, 92, 128), (18, 50, 84)), ((30, 170, 184), (8, 100, 132))]
    i = int(min(1, math.floor(m))); f = clamp(m - i)
    top = lerpc(a[i][0], a[i + 1][0], f); bot = lerpc(a[i][1], a[i + 1][1], f)
    return top, bot

STARS = [(random.uniform(0, W), random.uniform(260, 820), random.uniform(1.2, 3.0), random.uniform(0, 6.28)) for _ in range(70)]
GULLS = [(random.uniform(0, W), random.uniform(380, 760), random.uniform(0.6, 1.0), random.uniform(0, 6.28)) for _ in range(5)]

def lighthouse(d, x, base, m, t):
    # rock island
    d.polygon([(x - 120, base + 6), (x - 80, base - 30), (x - 20, base - 44), (x + 50, base - 36), (x + 110, base + 6)], fill=lerpc((40, 30, 60), (70, 90, 110), clamp(m / 2)))
    # tower
    tw = [(x - 24, base - 40), (x - 15, base - 200), (x + 15, base - 200), (x + 24, base - 40)]
    d.polygon(tw, fill=(244, 240, 236), outline=INK)
    for k in range(3):
        y0 = base - 70 - k * 46
        d.polygon([(x - 22 + k * 2, y0), (x - 20 + k * 2, y0 - 20), (x + 20 - k * 2, y0 - 20), (x + 22 - k * 2, y0)], fill=CORAL)
    d.rectangle((x - 20, base - 232, x + 20, base - 200), fill=INK)
    lamp_a = int(255 * clamp(1.6 - m))
    d.rectangle((x - 14, base - 228, x + 14, base - 204), fill=(255, 236, 150) if m < 1.5 else (200, 220, 230))
    d.polygon([(x - 26, base - 232), (x, base - 256), (x + 26, base - 232)], fill=CORAL, outline=INK)
    if lamp_a > 10:
        ang = t * 1.6
        L = 900; sp = 0.09
        c = math.cos(ang)
        if c > -0.2:
            ex1 = x + L * math.cos(0) * c;
            pts = [(x, base - 216), (x + L * c, base - 216 - L * sp), (x + L * c, base - 216 + L * sp)]
            d.polygon(pts, fill=(255, 240, 180, int(lamp_a * 0.25 * clamp(c + 0.2))))
        for r, a in [(60, 40), (34, 80)]:
            d.ellipse((x - r, base - 216 - r, x + r, base - 216 + r), fill=(255, 236, 160, int(a * lamp_a / 255)))

def sea(im, m, t, top_y=HZ, sun=True):
    d = ImageDraw.Draw(im, "RGBA")
    c0, c1 = sea_cols(m)
    for y in range(top_y, H, 6):
        k = (y - top_y) / (H - top_y)
        d.rectangle((0, y, W, y + 6), fill=lerpc(c0, c1, k ** 0.7))
    # sun reflection column
    if sun:
        sx = 700
        rc = (255, 214, 150) if m < 1.6 else (255, 255, 240)
        for j in range(26):
            y = top_y + 8 + j * j * 1.4
            if y > H: break
            w = 30 + j * 9 + 14 * math.sin(t * 2 + j)
            d.rounded_rectangle((sx - w / 2 + 10 * math.sin(t * 1.3 + j * 0.7), y, sx + w / 2 + 10 * math.sin(t * 1.3 + j * 0.7), y + 4 + j * 0.3), 3,
                                fill=rc + (int(140 * (1 - j / 26)),))
    # wave lines
    hl = (255, 255, 255) if m > 1.5 else (255, 210, 190)
    for row in range(14):
        y0 = top_y + 14 + row * row * 5.2
        if y0 > H: break
        amp = 2 + row * 0.8; ln = 40 + row * 12
        for k in range(10):
            xs = ((k * 197 + row * 83 + t * (14 + row * 3)) % (W + 200)) - 100
            pts = [(xs + u, y0 + amp * math.sin(u / ln * math.pi * 2 + t * 2 + row)) for u in range(0, int(ln * 1.6), 6)]
            if len(pts) > 1: d.line(pts, fill=hl + (int(60 + row * 6),), width=max(2, int(1 + row * 0.5)))

def sky(t, fi, m):
    im = sky_img(m, fi)
    d = ImageDraw.Draw(im, "RGBA")
    if m < 1.2:
        for x, y, s, ph in STARS:
            a = int(220 * clamp(1.0 - m) * (0.6 + 0.4 * math.sin(t * 3 + ph)))
            d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 255, 255, a))
    # sun
    sx = 700
    sy = HZ + 40 - 230 * clamp(m / 1.6)
    rc = (255, 220, 150)
    for r, a in [(240, 26), (170, 46), (110, 80)]:
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=rc + (int(a * clamp(m * 1.5)),))
    d.ellipse((sx - 76, sy - 76, sx + 76, sy + 76), fill=(255, 232, 170, int(255 * clamp(m * 1.5))))
    # clouds
    cc = lerpc((130, 90, 150), (255, 255, 255), clamp(m / 2))
    for k, (cx, cy, s) in enumerate([(160, 520, 1.0), (880, 430, 0.8), (520, 640, 0.6)]):
        x = (cx + t * 6 * s) % (W + 300) - 150
        for dx, dy, r in [(-60, 10, 44), (-10, -14, 58), (50, 6, 46), (0, 22, 50)]:
            d.ellipse((x + dx * s - r * s, cy + dy * s - r * s, x + dx * s + r * s, cy + dy * s + r * s), fill=cc + (150,))
    if m > 1.4:
        for x, y, s, ph in GULLS:
            gx = (x + t * 40 * s) % (W + 100) - 50; gy = y + 10 * math.sin(t + ph); fl = 10 * math.sin(t * 6 + ph)
            d.line([(gx - 22 * s, gy - fl * s), (gx, gy), (gx + 22 * s, gy - fl * s)], fill=(60, 70, 90, 220), width=4)
    return im

# ---------- boat "ESPERANÇA" ----------
def boat_parts(scale=1.0):
    S = 2; w, h = 560, 360
    back = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(back)
    def RR(dd, x0, y0, x1, y1, r, **k): dd.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), r * S, **k)
    # mast + lantern
    RR(d, 150, 20, 166, 260, 4, fill=INK); RR(d, 154, 24, 162, 260, 3, fill=(150, 100, 70))
    d.line((158 * S, 40 * S, 330 * S, 236 * S), fill=INK, width=4 * S)
    d.polygon([(166 * S, 40 * S), (166 * S, 210 * S), (300 * S, 210 * S)], fill=(250, 244, 230), outline=INK, width=5 * S)
    d.polygon([(176 * S, 80 * S), (176 * S, 200 * S), (270 * S, 200 * S)], fill=(238, 226, 204))
    # cabin
    RR(d, 40, 150, 170, 262, 12, fill=INK); RR(d, 47, 157, 163, 262, 9, fill=(238, 232, 220))
    RR(d, 30, 140, 180, 166, 8, fill=INK); RR(d, 36, 145, 174, 161, 6, fill=TURQ)
    RR(d, 66, 182, 140, 228, 10, fill=INK); RR(d, 72, 188, 134, 222, 7, fill=(255, 220, 140))
    hull = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d2 = ImageDraw.Draw(hull)
    pts = [(6, 250), (548, 226), (520, 310), (470, 350), (80, 350), (36, 320)]
    d2.polygon([(x * S, y * S) for x, y in pts], fill=INK)
    pts2 = [(16, 258), (536, 234), (512, 306), (464, 342), (84, 342), (44, 316)]
    d2.polygon([(x * S, y * S) for x, y in pts2], fill=(248, 246, 238))
    d2.polygon([(x * S, y * S) for x, y in [(30, 300), (524, 280), (512, 306), (464, 342), (84, 342), (44, 316)]], fill=CORAL)
    d2.line([(16 * S, 262 * S), (536 * S, 238 * S)], fill=TURQ, width=12 * S)
    lab = T("ESPERANÇA", 34, CORAL, "Black", 0)
    lab2 = lab.resize((lab.width * S, lab.height * S), Image.LANCZOS)
    hull.alpha_composite(lab2, (int((280 - lab.width / 2) * S), int((268 - lab.height / 2) * S)))
    # weathered patches
    for x, y in [(120, 290), (410, 270)]:
        d2.rounded_rectangle(((x - 16) * S, (y - 8) * S, (x + 16) * S, (y + 8) * S), 4 * S, fill=(214, 206, 190))
    sz = (int(w * scale), int(h * scale))
    return back.resize(sz, Image.LANCZOS), hull.resize(sz, Image.LANCZOS)
BOAT_B, BOAT_H = boat_parts(0.85)
BOATS_B, BOATS_H = boat_parts(1.15)

def draw_boat(L, cx, wl, t, big=False, mid=None):
    """cx center x, wl = waterline y. mid(L, ox, oy, rot) draws things between cabin and hull."""
    B, Hh = (BOATS_B, BOATS_H) if big else (BOAT_B, BOAT_H)
    bob = 7 * math.sin(t * 2.1); rot = 2.2 * math.sin(t * 1.6 + 0.6)
    oy = wl - Hh.height * 0.86 + bob
    put(L, B, cx, oy + Hh.height / 2, 1, 1, rot=rot)
    if mid: mid(L, cx, oy, bob, rot)
    put(L, Hh, cx, oy + Hh.height / 2, 1, 1, rot=rot)
    d = ImageDraw.Draw(L, "RGBA")
    for k in range(3):
        x0 = cx - Hh.width * 0.42 + k * 30 - 60 * ((t * 0.6 + k * 0.3) % 1)
        d.arc((x0 - 60, wl - 10 + bob * 0.3, x0 + 60, wl + 14 + bob * 0.3), 0, 180, fill=(255, 255, 255, 140), width=4)

def trawler(scale=1.0):
    S = 2; w, h = 760, 360
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = (34, 30, 52)
    d.polygon([(x * S, y * S) for x, y in [(0, 240), (760, 220), (700, 340), (60, 340)]], fill=c)
    d.rectangle((420 * S, 120 * S, 640 * S, 240 * S), fill=c)
    d.rectangle((470 * S, 60 * S, 600 * S, 130 * S), fill=c)
    d.rectangle((560 * S, 10 * S, 580 * S, 70 * S), fill=c)
    d.line((120 * S, 236 * S, 260 * S, 30 * S), fill=c, width=14 * S); d.line((260 * S, 30 * S, 380 * S, 236 * S), fill=c, width=10 * S)
    d.line((260 * S, 30 * S, 140 * S, 300 * S), fill=c, width=4 * S)
    for x in range(440, 630, 40):
        d.rectangle((x * S, 150 * S, (x + 22) * S, 172 * S), fill=(255, 210, 120))
    for x in range(486, 600, 34):
        d.rectangle((x * S, 80 * S, (x + 20) * S, 100 * S), fill=(255, 226, 150))
    d.ellipse((252 * S, 18 * S, 270 * S, 36 * S), fill=(255, 90, 80))
    return im.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
TRAWLER = trawler(0.75)
TRAWLER2 = trawler(0.5)

# ---------- pier ----------
def pier(im, t, m):
    d = ImageDraw.Draw(im, "RGBA")
    wood = lerpc((120, 84, 70), (176, 124, 84), clamp(m / 2)); dark = tuple(int(c * 0.62) for c in wood); light = tuple(min(255, int(c * 1.18)) for c in wood)
    # pilings
    for x in range(30, W + 60, 170):
        d.rectangle((x - 22, GROUND + 40, x + 22, 1640), fill=INK)
        d.rectangle((x - 15, GROUND + 40, x + 15, 1640), fill=dark)
        d.rectangle((x - 15, 1560 + 6 * math.sin(t * 2 + x), x + 15, 1574 + 6 * math.sin(t * 2 + x)), fill=(255, 255, 255, 80))
    # deck top
    d.rectangle((0, GROUND - 52, W, GROUND + 26), fill=INK)
    d.rectangle((0, GROUND - 46, W, GROUND + 20), fill=wood)
    for x in range(-40, W + 60, 64):
        d.line([(x, GROUND - 46), (x - 18, GROUND + 20)], fill=dark, width=4)
    d.line([(0, GROUND - 42), (W, GROUND - 42)], fill=light, width=4)
    # front face
    d.rectangle((0, GROUND + 26, W, GROUND + 64), fill=INK)
    d.rectangle((0, GROUND + 30, W, GROUND + 58), fill=dark)
    # bollard
    d.rounded_rectangle((990, GROUND - 92, 1030, GROUND - 30), 10, fill=INK); d.rounded_rectangle((996, GROUND - 86, 1024, GROUND - 34), 8, fill=(90, 96, 110))
    # rope to the boat
    d.line([(1010, GROUND - 80), (960, GROUND - 120), (920, GROUND - 130)], fill=(210, 180, 120), width=6)

def bg_pier(t, fi, m, boat=True):
    im = sky(t, fi, m)
    d = ImageDraw.Draw(im, "RGBA")
    lighthouse(d, 250, HZ + 6, m, t)
    sea(im, m, t)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if boat: draw_boat(L, 780, GROUND - 60, t)
    im.alpha_composite(L)
    pier(im, t, m)
    return im

# ---------- characters (extended styles) ----------
NINA = dict(top=YEL, pants=(40, 52, 96), skin=(176, 116, 80), hair=(26, 20, 26), style="braid", shoe=(44, 150, 96))
SUIT = dict(top=(58, 60, 74), pants=(52, 54, 66), skin=(236, 196, 166), hair=(70, 54, 46), style="suit", shoe=(20, 18, 24), tie=GOLD)
TOUR1 = dict(top=CORAL, pants=(226, 206, 160), skin=(250, 206, 176), hair=(120, 70, 40), style="hat", hat=(236, 206, 120), shoe=(240, 240, 240), flowers=True)
TOUR2 = dict(top=TURQ, pants=(120, 76, 56), skin=(120, 76, 56), hair=(40, 26, 20), style="hat", hat=(255, 150, 190), shoe=(255, 255, 255), dress=True)

def draw_person(d, S, ox, oy, cfg, hip, lean=0.0, feet=None, hands=None, expr="smile", look=0.0, lookdown=0.0, blink=False, extra=None):
    def P(x, y): return ((ox + x) * S, (oy + y) * S)
    lr = math.radians(lean)
    neck = (hip[0] + math.sin(lr) * 118, hip[1] - math.cos(lr) * 118)
    sh = (neck[0], neck[1] + 18)
    segs = []; dots = []
    if feet is None: feet = [(hip[0] - 14, 540), (hip[0] + 14, 540)]
    legc = cfg["skin"] if cfg.get("dress") else cfg["pants"]
    for k, ft in enumerate(feet):
        hp = (hip[0] + (-10 if k == 0 else 10), hip[1])
        kn, en = ik(hp, ft, 98, 98, -1)
        segs.append((hp, kn, 34 if not cfg.get("dress") else 24, legc)); segs.append((kn, en, 31 if not cfg.get("dress") else 22, legc))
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
    if cfg.get("dress"):
        sk = [(hip[0] - 46, hip[1] - 30), (hip[0] + 46, hip[1] - 30), (hip[0] + 70, hip[1] + 110), (hip[0] - 70, hip[1] + 110)]
        d.polygon([P(*p) for p in sk], fill=INK)
    for p1, p2, w, c in segs:
        d.line([P(*p1), P(*p2)], fill=c, width=int(w * S))
        for p in (p1, p2):
            r = w / 2 * S; q = P(*p); d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=c)
    for x, y, rx, ry, c in dots:
        d.ellipse(((ox + x - rx) * S, (oy + y - ry) * S, (ox + x + rx) * S, (oy + y + ry) * S), fill=c)
    if cfg.get("dress"):
        sk = [(hip[0] - 40, hip[1] - 26), (hip[0] + 40, hip[1] - 26), (hip[0] + 62, hip[1] + 104), (hip[0] - 62, hip[1] + 104)]
        d.polygon([P(*p) for p in sk], fill=cfg["top"])
        for k in range(4):
            q = P(hip[0] - 30 + k * 22, hip[1] + 40 + (k % 2) * 30); d.ellipse((q[0] - 6 * S, q[1] - 6 * S, q[0] + 6 * S, q[1] + 6 * S), fill=(255, 255, 255, 200))
    if cfg.get("flowers"):
        for k, (fx, fy) in enumerate([(-22, 40), (18, 70), (-10, 100), (24, 20)]):
            q = P(neck[0] + fx, neck[1] + fy); r = 8 * S
            d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=(255, 236, 120) if k % 2 else WHITE)
    if cfg["style"] == "braid":
        # jacket zipper + collar
        d.line([P(neck[0] + 6, neck[1] + 20), P(hip[0] + 6, hip[1] - 6)], fill=(200, 150, 20), width=int(5 * S))
        d.polygon([P(neck[0] - 30, neck[1] + 4), P(neck[0] + 6, neck[1] + 24), P(neck[0] + 34, neck[1] + 4)], fill=(230, 170, 30), outline=INK, width=int(3 * S))
    if cfg.get("tie"):
        d.polygon([P(neck[0] - 18, neck[1] + 12), P(neck[0] + 22, neck[1] + 12), P(neck[0] + 2, neck[1] + 76)], fill=WHITE, outline=INK, width=int(3 * S))
        d.polygon([P(neck[0] - 6, neck[1] + 16), P(neck[0] + 10, neck[1] + 16), P(neck[0] + 12, neck[1] + 70), P(neck[0] + 2, neck[1] + 84), P(neck[0] - 8, neck[1] + 70)], fill=cfg["tie"], outline=INK, width=int(3 * S))
    hx, hy = neck[0] + math.sin(lr) * 56, neck[1] - math.cos(lr) * 56 - 6
    R = 56
    def E(x0, y0, x1, y1, **kw): d.ellipse(((ox + x0) * S, (oy + y0) * S, (ox + x1) * S, (oy + y1) * S), **kw)
    if cfg["style"] == "braid":
        for k in range(5):
            bx = hx - 50 - k * 4; by = hy + 10 + k * 30; br = 20 - k * 1.5
            E(bx - br - 5, by - br - 5, bx + br + 5, by + br + 5, fill=INK)
        for k in range(5):
            bx = hx - 50 - k * 4; by = hy + 10 + k * 30; br = 20 - k * 1.5
            E(bx - br, by - br, bx + br, by + br, fill=cfg["hair"])
        E(hx - 58 - 10, hy + 150, hx - 58 + 10, hy + 166, fill=CORAL, outline=INK, width=int(3 * S))
    E(hx - R - 6, hy - R - 6, hx + R + 6, hy + R + 6, fill=INK)
    E(hx - R, hy - R, hx + R, hy + R, fill=cfg["skin"])
    if cfg["style"] == "braid":
        d.chord(((ox + hx - R - 4) * S, (oy + hy - R - 8) * S, (ox + hx + R + 4) * S, (oy + hy + R * 0.6) * S), 175, 350, fill=cfg["hair"])
        E(hx - 26, hy - R - 2, hx + 34, hy - R + 34, fill=cfg["hair"])
    elif cfg["style"] == "suit":
        d.chord(((ox + hx - R - 3) * S, (oy + hy - R - 8) * S, (ox + hx + R + 3) * S, (oy + hy + R * 0.3) * S), 180, 360, fill=cfg["hair"])
        d.line([P(hx - 10, hy - R + 2), P(hx + 30, hy - R + 14)], fill=(110, 90, 80), width=int(4 * S))
    elif cfg["style"] == "hat":
        d.chord(((ox + hx - R - 3) * S, (oy + hy - R - 4) * S, (ox + hx + R + 3) * S, (oy + hy + R * 0.4) * S), 180, 360, fill=cfg["hair"])
        E(hx - R - 34, hy - R + 4, hx + R + 34, hy - R + 34, fill=INK)
        E(hx - R - 28, hy - R + 9, hx + R + 28, hy - R + 29, fill=cfg["hat"])
        d.chord(((ox + hx - R + 6) * S, (oy + hy - R - 40) * S, (ox + hx + R - 6) * S, (oy + hy - R + 40) * S), 180, 360, fill=cfg["hat"], outline=INK, width=int(4 * S))
        d.line([P(hx - R + 8, hy - R + 12), P(hx + R - 8, hy - R + 12)], fill=CORAL if cfg["hat"] != CORAL else TURQ, width=int(8 * S))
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
    if cfg["style"] == "suit":
        for dx in (-20, 20):
            cx = ex + dx
            d.rounded_rectangle((P(cx - 17, ey - 12)[0], P(0, ey - 12)[1], P(cx + 17, 0)[0], P(0, ey + 12)[1]), int(7 * S), fill=(20, 20, 30), outline=INK, width=int(3 * S))
            d.line([P(cx - 9, ey - 6), P(cx - 2, ey - 6)], fill=(120, 140, 200), width=int(3 * S))
        d.line([P(ex - 4, ey - 4), P(ex + 4, ey - 4)], fill=INK, width=int(4 * S))
    mx, my = ex, hy + 36
    if expr in ("smile", "determined"):
        d.arc(((ox + mx - 15) * S, (oy + my - 12) * S, (ox + mx + 15) * S, (oy + my + 6) * S), 20, 160, fill=INK, width=int(5 * S))
    elif expr == "smirk":
        d.arc(((ox + mx - 12) * S, (oy + my - 10) * S, (ox + mx + 18) * S, (oy + my + 4) * S), 10, 120, fill=INK, width=int(5 * S))
    elif expr == "laugh":
        d.chord(((ox + mx - 20) * S, (oy + my - 12) * S, (ox + mx + 20) * S, (oy + my + 18) * S), 0, 180, fill=(150, 36, 56), outline=INK, width=int(4 * S))
    elif expr == "sad":
        d.arc(((ox + mx - 14) * S, (oy + my + 2) * S, (ox + mx + 14) * S, (oy + my + 18) * S), 200, 340, fill=INK, width=int(5 * S))
    elif expr in ("shock", "worried"):
        E(mx - 11, my - 6, mx + 11, my + 16, fill=(150, 36, 56), outline=INK, width=int(4 * S))
    if cfg["style"] != "suit":
        for dx in (-34, 34):
            E(ex + dx - 12, hy + 22, ex + dx + 12, hy + 33, fill=(255, 110, 130, 110))
    if extra: extra(d, P, hpos)
    for hd in hpos:
        E(hd[0] - 15, hd[1] - 15, hd[0] + 15, hd[1] + 15, fill=INK); E(hd[0] - 10, hd[1] - 10, hd[0] + 10, hd[1] + 10, fill=cfg["skin"])
    return hpos

CW, CH, GL = 460, 620, 540
def sprite(cfg, hip=(200, 352), feet=None, hands=None, scale=1.1, flip=False, **kw):
    S = 2
    im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    draw_person(d, S, 30, 0, cfg, hip, feet=feet, hands=hands, **kw)
    out = im.resize((int(CW * scale), int(CH * scale)), Image.LANCZOS)
    px = (hip[0] + 30) * scale
    if flip:
        out = out.transpose(Image.FLIP_LEFT_RIGHT); px = out.width - px
    return out, (px, GL * scale)

def walk(cfg, ph, stride=40, lift=22, lean=6, run=False, hip_x=200, hands=None, **kw):
    hipy = 352 - 6 * abs(math.sin(ph))
    st = stride * (1.5 if run else 1)
    f1 = (hip_x + st * math.sin(ph), GL - max(0, lift * math.cos(ph)))
    f2 = (hip_x - st * math.sin(ph), GL - max(0, -lift * math.cos(ph)))
    sw = (34 if run else 24) * math.sin(ph)
    if hands is None:
        hands = [(hip_x - 20 - sw, hipy - 10 if run else hipy + 6), (hip_x + 30 + sw, hipy - 10 if run else hipy + 6)]
    return sprite(cfg, hip=(hip_x, hipy), feet=[f2, f1], hands=hands, lean=lean, **kw)

def place(L, spr, fx, fy, rot=0.0, shadow_a=70, sw=110):
    im, (px, py) = spr
    if shadow_a:
        sh = Image.new("RGBA", (int(sw * 2) + 40, 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((20, 15, int(sw * 2) + 20, 45), fill=(30, 20, 30, shadow_a))
        L.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (int(fx - sh.width / 2), int(fy - 30)))
    put_pivot(L, im, px, py, fx, fy, rot)

# ---------- props ----------
def ex_case(open_=0.0, hang=True):
    def ex(d, P, hpos):
        S = P(1, 0)[0] - P(0, 0)[0]
        def R(x0, y0, x1, y1, r, **k): d.rounded_rectangle((P(x0, y0)[0], P(x0, y0)[1], P(x1, y1)[0], P(x1, y1)[1]), int(r * S), **k)
        if hang:
            hx, hy = hpos[1]
            R(hx - 16, hy - 8, hx + 16, hy + 12, 6, outline=INK, width=int(5 * S))
            R(hx - 62, hy + 8, hx + 62, hy + 92, 10, fill=(24, 22, 30), outline=INK, width=int(4 * S))
            R(hx - 8, hy + 14, hx + 8, hy + 26, 3, fill=GOLD)
        else:
            cx = (hpos[0][0] + hpos[1][0]) / 2; cy = (hpos[0][1] + hpos[1][1]) / 2
            lid = 104 * open_
            if open_ > 0.05:
                R(cx - 92, cy - 4 - lid, cx + 92, cy, 10, fill=(24, 22, 30), outline=INK, width=int(4 * S))
                R(cx - 82, cy + 4 - lid, cx + 82, cy - 6, 8, fill=(60, 70, 96))
                for k in range(4):
                    for r in range(2):
                        bx = cx - 66 + k * 44; by = cy - 18 - r * 16
                        R(bx - 20, by - 10, bx + 20, by + 10, 3, fill=CASH, outline=(30, 80, 40), width=int(3 * S))
                        R(bx - 4, by - 10, bx + 4, by + 10, 1, fill=CREAM)
            R(cx - 92, cy - 6, cx + 92, cy + 64, 10, fill=(24, 22, 30), outline=INK, width=int(4 * S))
            R(cx - 10, cy + 2, cx + 10, cy + 14, 3, fill=GOLD)
    return ex

def fish_img(s=1.0, col=(150, 186, 214)):
    S = 2; w, h = 130, 60
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(10 * S, 8 * S), (36 * S, 30 * S), (10 * S, 52 * S)], fill=col, outline=INK, width=4 * S)
    d.ellipse((28 * S, 6 * S, 124 * S, 54 * S), fill=col, outline=INK, width=4 * S)
    d.ellipse((96 * S, 20 * S, 108 * S, 32 * S), fill=INK)
    d.arc((60 * S, 14 * S, 90 * S, 46 * S), 300, 60, fill=INK, width=3 * S)
    return im.resize((int(w * s), int(h * s)), Image.LANCZOS)
FISH = fish_img(1.0)

def bucket_img():
    S = 2; w, h = 190, 170
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(10 * S, 30 * S), (180 * S, 30 * S), (160 * S, 166 * S), (30 * S, 166 * S)], fill=INK)
    d.polygon([(18 * S, 36 * S), (172 * S, 36 * S), (154 * S, 160 * S), (36 * S, 160 * S)], fill=TURQ)
    d.rectangle((24 * S, 70 * S, 166 * S, 84 * S), fill=(20, 150, 146))
    d.ellipse((10 * S, 16 * S, 180 * S, 46 * S), fill=INK); d.ellipse((18 * S, 22 * S, 172 * S, 42 * S), fill=(20, 60, 70))
    d.arc((20 * S, -60 * S, 170 * S, 60 * S), 200, 340, fill=INK, width=6 * S)
    return im.resize((w, h), Image.LANCZOS)
BUCKET = bucket_img()

def bill_img():
    im = rrect(150, 72, 8, CASH + (255,), (30, 80, 40), 5); d = ImageDraw.Draw(im)
    d.ellipse((52, 14, 98, 58), outline=(40, 110, 56), width=4)
    lab = T("R$", 26, CREAM, "Black", 0); im.alpha_composite(lab, (75 - lab.width // 2, 36 - lab.height // 2))
    return im
BILL = bill_img()

def pill(text, fill=CORAL, tc=WHITE, size=52, outline=INK):
    t = T(text, size, tc, "Black", stroke=0)
    im = rrect(t.width + 80, t.height + 40, (t.height + 40) // 2, fill + (255,), outline=outline, width=7)
    im.alpha_composite(t, (40, 20)); return im

def titles(Lt, items, t, y=470):
    for a, b, txt, size, col in items:
        if a <= t < b:
            q = t - a
            im = T(txt, size, col, "Black", max(9, size // 10))
            put(Lt, im, W / 2, y, 1.3 - .3 * eo(prog(q, 0, .2)), eo(prog(q, 0, .12)) * (1 - eo(prog(t, b - 0.12, 0.12))))

CAMZ, CAMY = 1.25, 1000
def cam(img, zr, cx, cy=CAMY):
    return zoomed(img, CAMZ * zr, cx, cy)

NINA_X = 420
def nina_pier(t, expr="smile", hands=None, look=0.0, lookdown=0.0, blink=False, flip=False, extra=None, lean=0):
    return sprite(NINA, hands=hands, expr=expr, look=look, lookdown=lookdown, blink=blink, flip=flip, extra=extra, lean=lean)

def blinkat(t, ts): return any(0 <= t - x < 0.13 for x in ts)

# ---------- scenes ----------
def scene_intro(t, fi, Lt):
    m = 0.55 + 0.25 * t / S1
    bg = bg_pier(t, fi, m)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hands = [(150, 420), (300, 290)] if t > 5.4 else None   # points at the boat
    place(L, nina_pier(t, expr="smile" if t > 2 else "determined", hands=hands, look=0.6, blink=blinkat(t, [2.4, 6.6])), NINA_X, GROUND + 6, sw=90)
    bg.alpha_composite(L)
    # camera: wide -> push to boat on "barquinho"
    pz = eio(prog(t, 5.3, 2.4))
    bg = cam(bg, 1.0 + 0.04 * t / 5 + 0.12 * pz, lerp(600, 680, pz), lerp(CAMY, 960, pz))
    if t < 2.9:
        put(Lt, pill("PARTE 1", CORAL, WHITE, 60), W / 2, 360, eback(prog(t, 0, .35)), 1, rot=-3)
        t1 = T("R$ 50 MIL", 150, GOLD, "Black", 14)
        t2 = T("OU O BARCO DO AVÔ?", 92, WHITE, "Black", 10)
        a = 1 - eo(prog(t, 2.75, .15))
        put(Lt, glow(t1, CORAL, 24), W / 2, 500, 1, .55 * a)
        put(Lt, t1, W / 2, 500, 1.0 + 0.04 * math.sin(t * 5), a)
        put(Lt, t2, W / 2, 640, 1.0, a)
    else:
        put(Lt, pill("NINA, 19 ANOS", YEL, INK, 64), W / 2, 380, eback(prog(t, 2.95, .35)), eo(prog(t, 2.95, .12)), rot=-3)
        titles(Lt, [(3.4, 5.6, "HERDOU DO AVÔ...", 96, WHITE), (5.6, S1, "UM BARCO VELHO.", 104, GOLD)], t, y=520)
    return bg

def nina_in_boat(hands=None, expr="determined", look=0.6, lookdown=0.0, scale=1.25, blink=False):
    return sprite(NINA, hands=hands, expr=expr, look=look, lookdown=lookdown, scale=scale, blink=blink)

def scene_sail(t, fi, Lt):
    lt = t - S1
    m = 0.1 + 0.2 * lt / (S2 - S1)
    bg = sky(t, fi, m); d = ImageDraw.Draw(bg, "RGBA")
    lighthouse(d, 900, HZ + 6, 0.1, t + 1.2)
    sea(bg, m, t)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bx = lerp(260, 640, eio(lt / (S2 - S1)))
    wl = 1260
    def mid(L2, cx, oy, bob, rot):
        place(L2, nina_in_boat(hands=[(300, 300 + 10 * math.sin(t * 3)), (330, 320)], expr="determined", blink=blinkat(lt, [1.6])), cx + 90, wl + 20 + bob, rot=rot, shadow_a=0)
    draw_boat(L, bx, wl, t, big=True, mid=mid)
    # lantern glow
    d2 = ImageDraw.Draw(L, "RGBA")
    for r, a in [(90, 30), (50, 60)]:
        d2.ellipse((bx - 150 - r, wl - 330 - r, bx - 150 + r, wl - 330 + r), fill=(255, 220, 140, a))
    bg.alpha_composite(L)
    bg = cam(bg, 1.0 + 0.05 * lt / 3, 540, 1020)
    put(Lt, pill("4h30 DA MANHÃ", (40, 40, 90), WHITE, 60), W / 2, 380, eback(prog(lt, 0, .35)), eo(prog(lt, 0, .1)), rot=-2)
    titles(Lt, [(S1 + 0.5, S2, "ANTES DO SOL NASCER", 92, WHITE)], t, y=520)
    return bg

def net_poly(L, x0, y0, x1, y1, lift, t, catch=0):
    """net hanging from (x0,y0)-(x1,y1) down into the water by 'lift' height"""
    d = ImageDraw.Draw(L, "RGBA")
    cx = (x0 + x1) / 2; by = max(y0, y1) + lift
    pts = [(x0, y0), (x1, y1), (cx + 50, by), (cx - 70, by + 10)]
    d.polygon(pts, fill=(230, 220, 190, 50))
    for k in range(9):
        u = k / 8
        a = (lerp(x0, x1, u), lerp(y0, y1, u)); b = (lerp(cx - 70, cx + 50, u), by + 10 - 10 * u)
        d.line([a, b], fill=(240, 226, 190, 220), width=3)
    for k in range(1, 7):
        v = k / 7
        a = (lerp(x0, cx - 70, v), lerp(y0, by + 10, v)); b = (lerp(x1, cx + 50, v), lerp(y1, by, v))
        d.line([a, b], fill=(240, 226, 190, 220), width=3)
    # seaweed bits
    for k in range(3):
        sx = cx - 40 + k * 34; sy = by - 10
        d.line([(sx, sy), (sx + 8 * math.sin(t * 3 + k), sy - 30)], fill=(70, 140, 80), width=6)

def scene_net(t, fi, Lt):
    lt = t - S2
    m = 0.35 + 0.35 * lt / (S3 - S2)
    bg = sky(t, fi, m)
    # trawlers on the horizon, heading out ahead of her
    tr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tx = lerp(-700, 700, eio(prog(lt, 0, 3.0)))
    tr.alpha_composite(TRAWLER2, (int(tx + 300), HZ - TRAWLER2.height + 30))
    tr.alpha_composite(TRAWLER, (int(tx - 260), HZ - TRAWLER.height + 50))
    bg.alpha_composite(tr)
    sea(bg, m, t)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bx = 420; wl = 1300
    pull = eio(prog(lt, 1.6, 1.0))
    hy = lerp(380, 200, pull)
    def mid(L2, cx, oy, bob, rot):
        spr = nina_in_boat(hands=[(330, hy + 20), (360, hy)], expr="determined" if pull < 0.9 else "sad", lookdown=1.0 if pull > 0.9 else 0.3, look=1.0)
        place(L2, spr, cx + 60, wl + 30 + bob, rot=rot, shadow_a=0)
    draw_boat(L, bx, wl, t, big=True, mid=mid)
    # net from her hands over the gunwale into the water
    s = 1.25; fx, fy = bx + 60, wl + 30 + 7 * math.sin(t * 2.1)
    hxw = fx + (360 - 200) * s; hyw = fy - (GL - hy) * s
    net_poly(L, hxw - 30, hyw + 20, hxw + 70, hyw + 30, lerp(330, 150, pull), t)
    bg.alpha_composite(L)
    bg = cam(bg, 1.0 + 0.06 * pull, 560, 1000)
    titles(Lt, [(S2 + 0.1, S2 + 2.4, "OS GRANDES CHEGAVAM ANTES", 76, WHITE)], t, y=470)
    if lt >= 2.4:
        q = lt - 2.4
        im = T("REDE VAZIA.", 128, GOLD, "Black", 13)
        put(Lt, glow(im, CORAL, 22), W / 2, 480, 1, .5 * eo(prog(q, .1, .2)))
        put(Lt, im, W / 2, 480, 1.4 - .4 * eo(prog(q, 0, .2)), eo(prog(q, 0, .1)), rot=-3)
        if q > 1.2:
            put(Lt, pill("DIA APÓS DIA", (40, 40, 90), WHITE, 60), W / 2, 640, eback(prog(q, 1.2, .3)), eo(prog(q, 1.2, .1)), rot=2)
    return bg

def scene_fish(t, fi, Lt):
    lt = t - S3
    bg = bg_pier(t, fi, 1.25)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    place(L, nina_pier(t, expr="sad", lookdown=1.0, look=0.8, hands=[(160, 400), (260, 400)]), NINA_X, GROUND + 6, sw=90)
    bkx, bky = 650, GROUND - 6
    put(L, BUCKET, bkx, bky - BUCKET.height / 2)
    drops = [0.9, 1.6, 2.3]
    for k, td in enumerate(drops):
        q = lt - td + 0.35
        if q > 0:
            y = lerp(bky - 520, bky - 150 - k * 12, eio(prog(q, 0, .35)))
            rot = lerp(-60, 15 - k * 20, eo(prog(q, 0, .35)))
            put(L, FISH, bkx - 30 + k * 30, y, 1.0, 1, rot=rot)
            sparks(L, bkx, bky - 160, q - 0.35, WHITE)
    put(L, BUCKET, bkx, bky - BUCKET.height / 2 + 40, 1, 0)  # no-op keeps API symmetrical
    bg.alpha_composite(L)
    bg = cam(bg, 1.12 + 0.03 * lt, 560, 1040)
    put(Lt, pill("ONTEM", CREAM, INK, 70), W / 2, 380, eback(prog(lt, 0, .3)), eo(prog(lt, 0, .1)), rot=-3)
    n = sum(1 for td in drops if lt >= td)
    if n:
        c = T(f"{n}", 190, GOLD, "Black", 16)
        put(Lt, glow(c, CORAL, 22), W / 2 - 230, 560, 1, .5)
        put(Lt, c, W / 2 - 230, 560, 1.25 - .25 * eo(prog(lt, drops[n - 1], .2)))
        p = T("PEIXES." if n > 1 else "PEIXE.", 104, WHITE, "Black", 11)
        put(Lt, p, W / 2 + 70, 575)
    if lt > 2.7:
        put(Lt, T("SÓ TRÊS.", 84, CORAL, "Black", 9, sfill=INK), W / 2, 720, eback(prog(lt, 2.7, .3)), eo(prog(lt, 2.7, .1)))
    return bg

MAN_STOP = 200
def scene_man(t, fi, Lt):
    lt = t - S4
    bg = bg_pier(t, fi, 1.8)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    turn = lt > 1.4
    place(L, nina_pier(t, expr="shock" if turn else "sad", flip=turn, look=0.8, lookdown=0 if turn else 1.0), NINA_X + 60, GROUND + 6, sw=90)
    p = eo(prog(lt, 0.0, 2.6))
    x = lerp(-260, MAN_STOP, p)
    if p < 0.98:
        spr = walk(SUIT, t * 7, stride=34, lift=16, lean=2, expr="smirk", extra=ex_case(hang=True), scale=1.14)
    else:
        spr = sprite(SUIT, expr="smirk", extra=ex_case(hang=True), scale=1.14)
    place(L, spr, x, GROUND + 6, sw=90)
    bg.alpha_composite(L)
    bg = cam(bg, 1.05 + 0.05 * eio(prog(lt, 1.6, 2)), lerp(380, 340, p), 1000)
    titles(Lt, [(S4 + 0.1, S4 + 1.8, "ATÉ QUE...", 120, WHITE), (S4 + 1.8, S5, "UM HOMEM DE TERNO", 92, GOLD)], t, y=480)
    return bg

def scene_offer(t, fi, Lt):
    lt = t - S5
    bg = bg_pier(t, fi, 1.85)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    op = eback(prog(lt, 0.2, 0.5))
    if op > 0.1:
        d = ImageDraw.Draw(L, "RGBA")
        gx, gy = MAN_STOP + (285 - 200) * 1.14, GROUND + 6 - (GL - 260) * 1.14
        for r, a in [(130, 22), (80, 36)]:
            d.ellipse((gx - r, gy - r, gx + r, gy + r), fill=(160, 255, 170, int(a * clamp(op))))
    place(L, nina_pier(t, expr="shock", flip=True, look=0.8), NINA_X + 60, GROUND + 6, sw=90)
    place(L, sprite(SUIT, hands=[(240, 330), (330, 330)], expr="smirk", extra=ex_case(open_=op, hang=False), scale=1.14), MAN_STOP, GROUND + 6, sw=90)
    bg.alpha_composite(L)
    bg = cam(bg, 1.1 + 0.04 * lt, 400, 1060)
    if lt < 2.0:
        b = bubble(["“TE DOU R$ 50 MIL", "PELO BARCO.”"], w=840, size=72, tail="left")
        put(Lt, b, W / 2, 480, eback(prog(lt, 0.05, .3)), eo(prog(lt, .05, .1)))
    else:
        b = bubble(["“MAS TEM QUE", "SER HOJE.”"], w=760, size=80, tail="left")
        put(Lt, b, W / 2, 480, eback(prog(lt - 2.0, 0, .3)), eo(prog(lt - 2.0, 0, .1)), rot=-1 + 2 * math.sin(t * 18) * math.exp(-(lt - 2.0) * 3))
    return bg

BILLS = [dict(x=random.uniform(120, 960), y0=random.uniform(-200, 300), v=random.uniform(260, 420), r0=random.uniform(0, 360), vr=random.uniform(-200, 200), ph=random.uniform(0, 6.28)) for _ in range(16)]
def scene_money(t, fi, Lt):
    lt = t - S6
    bg = bg_pier(t, fi, 1.9)
    bg = bg.filter(ImageFilter.GaussianBlur(5))
    ov = Image.new("RGBA", (W, H), (10, 40, 30, 90)); bg.alpha_composite(ov)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # rays
    d = ImageDraw.Draw(L, "RGBA")
    for k in range(14):
        a = k * math.pi / 7 + lt * 0.3
        d.polygon([(540, 1000), (540 + math.cos(a) * 1400, 1000 + math.sin(a) * 1400), (540 + math.cos(a + 0.12) * 1400, 1000 + math.sin(a + 0.12) * 1400)], fill=(160, 255, 180, 26))
    place(L, sprite(NINA, hands=[(140, 220), (300, 220)], expr="shock", look=0.0, scale=1.5), 540, 1700, shadow_a=0)
    for b in BILLS:
        y = b["y0"] + b["v"] * lt
        if y < 1700:
            put(L, BILL, b["x"] + 40 * math.sin(lt * 2 + b["ph"]), y, 0.9, 1, rot=b["r0"] + b["vr"] * lt)
    bg.alpha_composite(L)
    bg = zoomed(bg, 1.0 + 0.04 * lt, 540, 960)
    val = int(50000 * eo(prog(lt, 0.0, 1.5)))
    s = f"R$ {val:,}".replace(",", ".")
    c = T(s, 140, GOLD, "Black", 14)
    put(Lt, glow(c, (40, 160, 80), 26), W / 2, 470, 1, .6)
    put(Lt, c, W / 2, 470, 1.0 + 0.08 * math.exp(-max(0, lt - 1.5) * 5) * (lt > 1.5))
    if lt > 1.6:
        im = T("NUNCA TINHA VISTO", 80, WHITE, "Black", 9)
        im2 = T("TANTO DINHEIRO.", 80, WHITE, "Black", 9)
        put(Lt, im, W / 2, 620, 1.2 - .2 * eo(prog(lt, 1.6, .2)), eo(prog(lt, 1.6, .1)))
        put(Lt, im2, W / 2, 715, 1.2 - .2 * eo(prog(lt, 1.8, .2)), eo(prog(lt, 1.8, .1)))
    return bg

def scene_tourists(t, fi, Lt):
    lt = t - S7
    bg = bg_pier(t, fi, 1.95)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    turn = lt > 1.9
    place(L, sprite(SUIT, hands=[(240, 330), (330, 330)], expr="smirk" if not turn else "worried", extra=ex_case(open_=1.0, hang=False), scale=1.14), MAN_STOP, GROUND + 6, sw=90)
    place(L, nina_pier(t, expr="shock", flip=not turn, look=0.8, blink=blinkat(lt, [3.6])), NINA_X + 60, GROUND + 6, sw=90)
    # tourists come running along the pier from the right
    p = eo(prog(lt, 0.0, 1.9))
    x1 = lerp(W + 260, 790, p); x2 = x1 + 150
    if p < 0.98:
        s1 = walk(TOUR1, t * 10, run=True, lean=10, expr="laugh", flip=True, scale=1.06)
        s2 = walk(TOUR2, t * 10 + 1.4, run=True, lean=10, expr="smile", flip=True, scale=1.02)
    else:
        wave_ = 20 * math.sin(t * 12)
        s1 = sprite(TOUR1, hands=[(150, 420), (300, 150 + wave_)], expr="laugh", flip=True, scale=1.06)
        s2 = sprite(TOUR2, hands=[(170, 400), (240, 400)], expr="smile", flip=True, scale=1.02, blink=blinkat(lt, [3.1]))
    place(L, s2, x2, GROUND - 6, sw=80)
    place(L, s1, x1, GROUND + 10, sw=80)
    bg.alpha_composite(L)
    bg = cam(bg, 0.96 + 0.03 * lt / 3, 550, 1010)
    titles(Lt, [(S7 + 0.05, S7 + 1.7, "NO MESMO MINUTO...", 96, WHITE)], t, y=470)
    if lt >= 1.7:
        q = lt - 1.7
        b = bubble(["“MOÇA, QUANTO PRA", "DAR UMA VOLTA", "NO SEU BARCO?”"], w=860, size=68, tail="right")
        put(Lt, b, W / 2, 500, eback(prog(q, 0, .3)), eo(prog(q, 0, .1)))
    return bg

def scene_choice(t, fi, Lt, freeze=None):
    tt = t if freeze is None else freeze
    lt = tt - S8
    bg = bg_pier(tt, fi, 1.95)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    seg = 0 if lt < 1.5 else (1 if lt < 3.0 else 2)
    place(L, sprite(SUIT, hands=[(240, 330), (330, 330)], expr="smirk", extra=ex_case(open_=1.0, hang=False), scale=1.14), MAN_STOP, GROUND + 6, sw=90)
    s1 = sprite(TOUR1, hands=[(150, 420), (250, 420)], expr="smile", flip=True, scale=1.06)
    s2 = sprite(TOUR2, hands=[(170, 400), (240, 400)], expr="smile", flip=True, scale=1.02)
    place(L, s2, 940, GROUND - 6, sw=80); place(L, s1, 790, GROUND + 10, sw=80)
    look_left = seg == 0
    expr = "worried" if seg < 2 else "determined"
    place(L, nina_pier(tt, expr=expr, flip=look_left, look=0.8, blink=blinkat(lt, [3.4])), NINA_X + 60, GROUND + 6, sw=90)
    bg.alpha_composite(L)
    # camera: case -> boat -> Nina close
    if seg == 0: cx, cy, z = 300, 1040, 1.35
    elif seg == 1: cx, cy, z = 780, 1000, 1.3
    else: cx, cy, z = NINA_X + 80, 880, 1.7
    prevs = [(300, 1040, 1.35), (300, 1040, 1.35), (780, 1000, 1.3)]
    q = eio(prog(lt, [0, 1.5, 3.0][seg], .45))
    pcx, pcy, pz = prevs[seg]
    if seg == 0: pcx, pcy, pz = 560, 1000, 1.0
    bg = cam(bg, lerp(pz, z, q) + 0.02 * (lt % 1.5), lerp(pcx, cx, q), lerp(pcy, cy, q))
    if seg == 0:
        put(Lt, pill("R$ 50 MIL", CASH, WHITE, 90), W / 2, 420, eback(prog(lt, 0.2, .3)), eo(prog(lt, 0.2, .1)), rot=-3)
    elif seg == 1:
        put(Lt, pill("O BARCO DO AVÔ", CORAL, WHITE, 80), W / 2, 420, eback(prog(lt, 1.6, .3)), eo(prog(lt, 1.6, .1)), rot=3)
    else:
        im = T("E RESPONDEU:", 124, GOLD, "Black", 13)
        put(Lt, glow(im, CORAL, 22), W / 2, 440, 1, .5)
        put(Lt, im, W / 2, 440, 1.35 - .35 * eo(prog(lt, 3.0, .25)), eo(prog(lt, 3.0, .12)))
    return bg

def scene_continua(t, fi, Lt):
    lt = t - S9
    bg = scene_choice(t, fi, Image.new("RGBA", (W, H), (0, 0, 0, 0)), freeze=S9 - 0.02)
    bg = bg.filter(ImageFilter.GaussianBlur(2 + 10 * eo(prog(lt, 0, .6))))
    ov = Image.new("RGBA", (W, H), (10, 16, 40, int(175 * eo(prog(lt, 0, .5))))); bg.alpha_composite(ov)
    fade = 1 - eo(prog(t, LOGO_T - 0.25, .25))
    if fade > 0.01:
        c1 = T("CONTINUA...", 150, GOLD, "Black", 13)
        put(Lt, glow(c1, CORAL, 26), W / 2, 560, 1, .55 * fade)
        put(Lt, c1, W / 2, 560, 1.3 - .3 * eo(prog(lt, 0, .25)), eo(prog(lt, 0, .15)) * fade)
        put(Lt, pill("PARTE 2 AMANHÃ 18h37", CORAL, WHITE, 70), W / 2, 760, eback(prog(lt, .4, .35)), eo(prog(lt, .4, .12)) * fade, rot=-2)
        s = T("SEGUE PRA NÃO PERDER", 76, WHITE, "Black", 9)
        put(Lt, s, W / 2 - 60, 960, 1.2 - .2 * eo(prog(lt, .9, .2)), eo(prog(lt, .9, .12)) * fade)
        put(Lt, BELL, W / 2 - 60 + s.width / 2 + 80, 950, eback(prog(lt, 1.1, .3)), eo(prog(lt, 1.1, .1)) * fade, rot=14 * math.sin(t * 14) * math.exp(-max(0, lt - 1.1) * 1.2))
    if t >= LOGO_T:
        l2 = t - LOGO_T
        put(Lt, LOGO, W / 2, 820, 0.85 * eback(prog(l2, 0, .5)), eo(prog(l2, 0, .2)))
        h = T("@over7oficial", 64, WHITE, "ExtraBold", 8)
        put(Lt, h, W / 2, 1180, 1, eo(prog(l2, .3, .3)))
    return bg

def compose(t, fi):
    Lt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < S1: img = scene_intro(t, fi, Lt)
    elif t < S2: img = scene_sail(t, fi, Lt)
    elif t < S3: img = scene_net(t, fi, Lt)
    elif t < S4: img = scene_fish(t, fi, Lt)
    elif t < S5: img = scene_man(t, fi, Lt)
    elif t < S6: img = scene_offer(t, fi, Lt)
    elif t < S7: img = scene_money(t, fi, Lt)
    elif t < S8: img = scene_tourists(t, fi, Lt)
    elif t < S9: img = scene_choice(t, fi, Lt)
    else: img = scene_continua(t, fi, Lt)
    img.alpha_composite(Lt)
    return img

def frame(fi):
    t = fi / FPS
    img = compose(t, fi)
    for tc, dur in ((S1, .35), (S3, .35), (S4, .3), (S7, .3)):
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
        if 0 < dt < .4: fl = max(fl, s * math.exp(-dt * 12))
    if fl > .01: arr = (arr.astype(np.float32) * (1 - fl) + 255 * fl).astype(np.uint8)
    if t > DUR - 0.5: arr = (arr.astype(np.float32) * clamp((DUR - t) / 0.5)).astype(np.uint8)
    return arr

# ---------- audio: plucked guitar + warm pad + soft ocean wash (Em - C - G - D), no beat ----------
def audio(path):
    SR = 44100; NS = int(SR * DUR); A = np.zeros(NS, np.float32); R = np.random.default_rng(9)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < NS: e = min(NS, i + len(sig)); A[i:e] += g * sig[:e - i]
    def mt(m): return 440 * 2 ** ((m - 69) / 12)
    def pluck(f, d=2.4, g=0.05):
        x = X(d); env = np.exp(-x * 2.6) * np.clip(x / 0.003, 0, 1)
        s = np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x * 4) + 0.25 * np.sin(2 * np.pi * 3 * f * x) * np.exp(-x * 7) + 0.1 * np.sin(2 * np.pi * 4 * f * x) * np.exp(-x * 9)
        return s * env * g
    def pad(fs, d, g=0.03):
        x = X(d); env = np.clip(x / 1.8, 0, 1) * np.clip((d - x) / 1.8, 0, 1)
        s = sum(np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * f * 1.003 * x) + 0.3 * np.sin(2 * np.pi * f * 0.997 * x) for f in fs)
        return s * env * g
    def soft_noise(n, k=60):
        z = R.normal(0, 1, n).astype(np.float32); c = np.cumsum(np.concatenate([np.zeros(k), z])); return (c[k:] - c[:-k]) / k
    chords = [[40, 52, 55, 59, 64], [36, 52, 55, 60, 64], [43, 50, 55, 59, 62], [38, 50, 54, 57, 62]]
    mel = [71, None, 69, 67, 64, None, 67, None, 66, 67, 69, None, 66, None, 62, None]
    bar = 3.2; t0 = 0.05; i = 0
    while t0 < DUR - 0.5:
        ch = chords[i % 4]
        add(pad([mt(m) for m in ch[1:4]], bar + 1.8, 0.010), t0)
        add(pluck(mt(ch[0]), 3.0, 0.05), t0)
        arp = ch[1:] + ch[2:4][::-1]
        for j, mm in enumerate(arp):
            add(pluck(mt(mm), 2.0, 0.017), t0 + j * bar / 6)
        for k in range(4):
            mm = mel[(i * 4 + k) % len(mel)]
            if mm and i >= 1: add(pluck(mt(mm + 12), 1.6, 0.018), t0 + k * bar / 4 + 0.08)
        t0 += bar; i += 1
    # ocean wash: slow swells of filtered noise
    x = X(DUR)[:NS]; n = soft_noise(NS, 500)
    A += n * 0.06 * (0.55 + 0.45 * np.sin(2 * np.pi * x / 6.5)) ** 2
    def chime(f, d=1.2, g=0.05): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2.01 * f * x)) * np.exp(-x * 3.5) * g
    def whoosh(d, g):
        n = soft_noise(int(d * SR), 90); x = X(d)[:len(n)]; return n * (x / d) ** 2 * g
    def thud(g=0.12, f0=90):
        x = X(0.4); return np.sin(2 * np.pi * (f0 - 40 * x) * x) * np.exp(-x * 12) * g
    def pop(f=700, g=0.05): x = X(0.12); return np.sin(2 * np.pi * (f + 900 * x) * x) * np.exp(-x * 30) * g
    def tick(g=0.03): x = X(0.05); return np.sin(2 * np.pi * 2400 * x) * np.exp(-x * 120) * g
    def splash(g=0.12):
        n = soft_noise(int(0.5 * SR), 6); x = X(0.5)[:len(n)]; return n * np.exp(-x * 9) * g
    def horn(d=1.6, g=0.04):
        x = X(d); env = np.clip(x / 0.2, 0, 1) * np.clip((d - x) / 0.4, 0, 1)
        return (np.sin(2 * np.pi * 98 * x) + 0.6 * np.sin(2 * np.pi * 147 * x) + 0.3 * np.sin(2 * np.pi * 196 * x)) * env * g
    add(chime(988, 1.6, 0.035), 0.0); add(thud(0.08, 60), 0.0)
    add(pop(900), 2.95); add(whoosh(0.5, 0.12), 5.2); add(chime(1318, 1.2, 0.03), 5.6)
    add(whoosh(0.4, 0.14), S1 - 0.35); add(splash(0.08), S1 + 0.5)
    add(horn(1.8, 0.05), S2 + 0.2); add(splash(0.12), S2 + 1.7); add(chime(523, 1.6, 0.04), S2 + 2.4)
    add(whoosh(0.4, 0.12), S3 - 0.35)
    for k, td in enumerate([0.9, 1.6, 2.3]): add(pop(600 + k * 150, 0.06), S3 + td); add(thud(0.04, 140), S3 + td)
    add(whoosh(0.35, 0.1), S4 - 0.3)
    for j in range(9): add(tick(0.02), S4 + 0.2 + j * 0.29)
    add(thud(0.06, 120), S5 + 0.2); add(chime(1568, 1.0, 0.03), S5 + 0.4); add(thud(0.08, 60), S5 + 2.0)
    add(chime(1046, 1.4, 0.04), S6); add(chime(1318, 1.4, 0.035), S6 + 0.1); add(chime(1568, 1.6, 0.03), S6 + 0.2)
    for j in range(14): add(tick(0.015), S6 + j * 0.1)
    add(whoosh(0.35, 0.12), S7 - 0.3)
    for j in range(8): add(thud(0.03, 200), S7 + j * 0.22)
    add(pop(1100, 0.05), S7 + 1.7)
    add(whoosh(0.4, 0.08), S8 + 1.4); add(thud(0.07, 55), S8 + 3.0); add(thud(0.05, 55), S8 + 3.25)
    add(chime(659, 2.2, 0.04), S9); add(chime(988, 2.2, 0.03), S9 + 0.1)
    add(chime(2349, 0.5, 0.03), S9 + 1.1); add(chime(2349, 0.5, 0.02), S9 + 1.25)
    add(chime(1318, 1.6, 0.03), LOGO_T)
    fi_ = int(1.0 * SR); A[:fi_] *= np.linspace(0.3, 1, fi_)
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
