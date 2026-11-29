import numpy as np, subprocess, os, math, wave, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS = 1080, 1920, 30; SS = 2; END = 34.0
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
_F = {}
def _f(k, path, s):
    key = (k, int(s))
    if key not in _F: _F[key] = ImageFont.truetype(path, max(1, int(s)))
    return _F[key]
FA = lambda s: _f("a", GF + "archivoblack/ArchivoBlack-Regular.ttf", s)
FI = lambda s: _f("i", "/home/claude/over7-videos/pipeline/fonts/Inter-SemiBold.ttf", s)
FS = lambda s: _f("s", GF + "crimsontext/CrimsonText-Italic.ttf", s)
FM = lambda s: _f("m", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", s)
MARF = (242, 236, 223); AZ = (42, 91, 199); AZB = (110, 150, 255); AMB = (255, 186, 90); WHITE = (238, 238, 242); GRAYF = (128, 136, 152)
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease(p): p = clamp(p); return p * p * (3 - 2 * p)
def lerp(a, b, p): return a + (b - a) * p
def lerpc(a, b, p): return tuple(int(lerp(a[i], b[i], p)) for i in range(3))

# ---------------- world
WX0, WY0, WX1, WY1 = 390, 360, 690, 840      # target window
ROWS = [(-1200, -720), (-680, -200), (-160, 320), (360, 840), (880, 1360)]
COLS = [(70, 370), (390, 690), (710, 1010)]
STREET = 1900; BX = 330
random.seed(11)
LIT = {(r, c): random.random() < 0.28 for r in range(len(ROWS)) for c in range(3)}
LIT[(3, 1)] = True

KEYS = [  # t, cx, cy, z
    (0.0, 540, 610, 3.45), (6.6, 540, 600, 3.6), (8.6, 540, 640, 0.92), (9.4, 540, 700, 0.92),
    (10.6, 345, 1690, 2.3), (14.0, 345, 1700, 2.4), (15.6, 440, 1240, 1.05), (18.6, 440, 1220, 1.1),
    (18.6, 440, 1220, 1.1), (23.6, 540, 600, 3.6), (29.6, 540, 600, 3.75), (34, 540, 600, 3.75)]
def cam(t):
    if 18.6 <= t < 23.6: return (540, 600, 3.6)
    for i in range(len(KEYS) - 1):
        t0, *a = KEYS[i]; t1, *b = KEYS[i + 1]
        if t0 <= t <= t1:
            p = ease((t - t0) / (t1 - t0)) if t1 > t0 else 1
            return [lerp(a[j], b[j], p) for j in range(3)]
    return KEYS[-1][1:]
def S(c, x, y): cx, cy, z = c; return ((x - cx) * z + W / 2, (y - cy) * z + H / 2)
def R(d, c, x0, y0, x1, y1, **kw):
    a = S(c, x0, y0); b = S(c, x1, y1); d.rectangle([a[0], a[1], b[0], b[1]], **kw)

def scene_bg(img, c, t):
    d = ImageDraw.Draw(img); z = c[2]
    # night sky
    for sy in range(0, H, 24):
        wy = (sy - H / 2) / z + c[1]; k = clamp((wy + 1400) / 3300)
        d.rectangle([0, sy, W, sy + 24], fill=lerpc((6, 8, 16), (18, 22, 36), k) + (255,))
    R(d, c, 40, -1400, 1040, STREET, fill=(30, 32, 40, 255))
    for r, (y0, y1) in enumerate(ROWS):
        for k, (x0, x1) in enumerate(COLS):
            tgt = (r, k) == (3, 1)
            lit = LIT[(r, k)]
            col = (58, 44, 30) if lit and not tgt else (16, 20, 30)
            if tgt: col = (96, 70, 44)
            R(d, c, x0 - 10, y0 - 10, x1 + 10, y1 + 10, fill=(44, 46, 56, 255))
            R(d, c, x0, y0, x1, y1, fill=col + (255,))
            if lit and not tgt:
                R(d, c, x0 + 40, y1 - 140, x1 - 40, y1 - 120, fill=(80, 60, 40, 255))
            if tgt: interior(d, c, t)
            # mullion
            m = (x0 + x1) / 2
            if not tgt: R(d, c, m - 4, y0, m + 4, y1, fill=(44, 46, 56, 255))
    # ground floor + street
    R(d, c, 40, 1400, 1040, STREET, fill=(22, 24, 30, 255))
    R(d, c, 620, 1500, 960, STREET, fill=(40, 52, 66, 255))
    d.text(S(c, 640, 1430), "EMPRESA S.A.", font=FM(34 * z), fill=(150, 160, 180, 200))
    R(d, c, -400, STREET, 1500, STREET + 600, fill=(14, 16, 22, 255))
    R(d, c, -400, STREET, 1500, STREET + 14, fill=(60, 66, 80, 255))
    # puddle reflection of lit window
    a = S(c, 420, STREET + 60); b = S(c, 660, STREET + 110); d.ellipse([a[0], a[1], b[0], b[1]], fill=(70, 56, 40, 255))
    # bus stop
    R(d, c, 170, 1640, 470, 1655, fill=(70, 78, 96, 255)); R(d, c, 180, 1655, 190, STREET, fill=(70, 78, 96, 255)); R(d, c, 450, 1655, 460, STREET, fill=(70, 78, 96, 255))
    R(d, c, 196, 1660, 444, 1830, fill=(40, 56, 80, 120))
    # street lamp
    R(d, c, 880, 1500, 892, STREET, fill=(60, 64, 76, 255)); a = S(c, 886, 1500)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g); r = 160 * z
    gd.ellipse([a[0] - r, a[1] - r * 0.6, a[0] + r, a[1] + r * 1.4], fill=(120, 150, 200, 50)); img.alpha_composite(g.filter(ImageFilter.GaussianBlur(40 * z)))

def interior(d, c, t):
    z = c[2]
    # warm wall + lamp glow
    R(d, c, WX0, WY0, WX1, WY1, fill=(118, 88, 56, 255))
    R(d, c, WX0, WY1 - 70, WX1, WY1, fill=(78, 58, 40, 255))
    a = S(c, 540, WY0); d.ellipse([a[0] - 30 * z, a[1] - 6 * z, a[0] + 30 * z, a[1] + 14 * z], fill=(255, 230, 180, 255))
    # clock
    ck = S(c, 620, 440); r = 22 * z
    d.ellipse([ck[0] - r, ck[1] - r, ck[0] + r, ck[1] + r], fill=(235, 230, 220, 255), outline=(60, 50, 40, 255), width=max(1, int(2 * z)))
    hh = -math.pi / 2 + 0.0 * t; mm = t * 0.6
    d.line([ck, (ck[0] + math.sin(mm) * r * 0.8, ck[1] - math.cos(mm) * r * 0.8)], fill=(30, 30, 30, 255), width=max(1, int(2 * z)))
    d.line([ck, (ck[0] + math.sin(hh) * r * 0.5, ck[1] - math.cos(hh) * r * 0.5)], fill=(30, 30, 30, 255), width=max(1, int(2 * z)))
    # poster "META"
    R(d, c, 410, 420, 470, 500, fill=(150, 120, 80, 255)); d.text(S(c, 416, 446), "META", font=FM(13 * z), fill=(60, 40, 30, 255))
    # desk
    R(d, c, 520, 700, 690, 710, fill=(60, 42, 30, 255)); R(d, c, 670, 710, 678, WY1 - 70, fill=(50, 36, 26, 255))
    # monitor
    R(d, c, 600, 620, 676, 680, fill=(20, 24, 34, 255)); R(d, c, 604, 624, 672, 676, fill=(90, 130, 190, 255)); R(d, c, 634, 680, 642, 700, fill=(30, 30, 36, 255))
    # mug + steam
    R(d, c, 548, 684, 566, 700, fill=(230, 226, 220, 255))
    for i in range(3):
        q = (t * 0.7 + i / 3) % 1; p = S(c, 557 + math.sin(q * 8 + i) * 4, 680 - q * 40)
        rr = (3 + 4 * q) * z; d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=(255, 255, 255, int(110 * (1 - q))))
    # chair
    R(d, c, 470, 760, 540, 768, fill=(40, 40, 48, 255)); R(d, c, 472, 690, 480, 768, fill=(40, 40, 48, 255)); R(d, c, 500, 768, 508, WY1 - 70, fill=(40, 40, 48, 255))

def fig(d, c, x, y, pose, col, k=0.0):
    z = c[2] * SS
    def pt(px, py): a = S(c, x + px, y + py); return (a[0] * SS, a[1] * SS)
    w = max(2, int(7 * z))
    def L(a, b): d.line([pt(*a), pt(*b)], fill=col, width=w, joint="curve")
    def head(hx, hy, r=15):
        a = pt(hx, hy); rr = r * z; d.ellipse([a[0] - rr, a[1] - rr, a[0] + rr, a[1] + rr], fill=col)
    if pose in ("desk", "slump", "rant"):
        # seated on chair facing right; x,y = seat point
        hip = (0, 0); L(hip, (40, 0)); L((40, 0), (44, 70))
        if pose == "desk":
            sh = (12, -58); L(hip, sh); head(18, -80); L(sh, (50, -36)); L((50, -36), (80, -48)); L(sh, (46, -30)); L((46, -30), (76, -44))
        elif pose == "slump":
            sh = (22, -50); L(hip, sh); head(44, -62); L(sh, (56, -40)); L((56, -40), (50, -60)); L(sh, (50, -30)); L((50, -30), (80, -44))
        else:  # rant: arms up in frustration
            e = math.sin(k * 6); sh = (8, -58); L(hip, sh); head(12, -82)
            L(sh, (-14, -80 - 8 * e)); L((-14, -80 - 8 * e), (-4, -100 - 8 * e)); L(sh, (34, -82 + 8 * e)); L((34, -82 + 8 * e), (30, -104 + 8 * e))
        return
    if pose == "window":
        hip = (0, -58); sh = (0, -108); L(hip, sh); L(hip, (-14, 0)); L(hip, (14, 0))
        head(0, -128 + 6 * k)
        L(sh, (-24, -80)); L((-24, -80), (-32, -120)); L(sh, (24, -80)); L((24, -80), (20, -64))
        return
    if pose in ("street", "lookup"):
        lean = 4; hip = (0, -58); sh = (lean, -108); L(hip, sh); L(hip, (-12, 0)); L(hip, (12, 0))
        if pose == "street":
            head(lean + 6, -126 + 4)
            L(sh, (18, -84)); L((18, -84), (22, -102))  # phone hand
            a = pt(16, -112); b = pt(30, -96); d.rectangle([min(a[0], b[0]), a[1], max(a[0], b[0]), b[1]], fill=(170, 200, 255, 255))
        else:
            head(lean - 2 + 0, -132 - 4 * k)
            L(sh, (16, -70)); L((16, -70), (18, -56))
        # folder under arm
        L(sh, (-16, -76)); a = pt(-30, -96); b = pt(-12, -60); d.rectangle([min(a[0], b[0]), a[1], max(a[0], b[0]), b[1]], fill=(200, 170, 110, 255))
        return

def rain(img, t, k=1.0, fall=1.0):
    if k <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); rr = random.Random(5)
    for i in range(int(220 * k)):
        x = rr.uniform(-200, W + 200); sp = rr.uniform(1800, 2600); ln = rr.uniform(40, 90)
        y = (rr.uniform(0, H) + t * sp * fall) % (H + 200) - 100; xx = x - (y * 0.12)
        d.line([(xx, y), (xx - ln * 0.12, y + ln)], fill=(180, 200, 230, int(rr.uniform(40, 110))), width=2)
    img.alpha_composite(lay)

def glass_drops(img, t, k):
    if k <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); rr = random.Random(9)
    for i in range(70):
        x = rr.uniform(0, W); y0 = rr.uniform(-200, H); sp = rr.uniform(0, 120) if rr.random() < 0.35 else 0
        y = (y0 + t * sp) % H; r = rr.uniform(4, 13)
        d.ellipse([x - r, y - r * 1.2, x + r, y + r * 1.2], fill=(210, 225, 255, int(70 * k)), outline=(255, 255, 255, int(90 * k)))
        if sp: d.line([(x, y - r), (x, y - r - 60)], fill=(210, 225, 255, int(35 * k)), width=3)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6)))

def bubble(img, txt, xy, alpha, sc=1.0, dark=False):
    if alpha <= 0: return
    f = FI(40 * sc); tw = f.getlength(txt); pw, ph = tw + 50 * sc, 84 * sc
    x0 = clamp(xy[0] - pw / 2, 30, W - pw - 30); y0 = xy[1] - ph - 30 * sc
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph / 2, fill=(255, 255, 255, int(245 * alpha)))
    d.polygon([(xy[0] - 14 * sc, y0 + ph - 2), (xy[0] + 14 * sc, y0 + ph - 2), (xy[0], y0 + ph + 26 * sc)], fill=(255, 255, 255, int(245 * alpha)))
    d.text((x0 + 25 * sc, y0 + 16 * sc), txt, font=f, fill=(16, 16, 20, int(255 * alpha)))
    img.alpha_composite(lay)

def notif(img, title, body, y, alpha, dx=0):
    if alpha <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x0, x1 = 70 + dx, W - 70 + dx; h = 150
    d.rounded_rectangle([x0, y, x1, y + h], radius=36, fill=(238, 240, 245, int(235 * alpha)))
    d.rounded_rectangle([x0 + 26, y + 30, x0 + 104, y + 108], radius=18, fill=(40, 100, 220, int(255 * alpha)))
    d.text((x0 + 44, y + 44), "in", font=FA(40), fill=(255, 255, 255, int(255 * alpha)))
    d.text((x0 + 128, y + 28), title, font=FI(32), fill=(90, 94, 104, int(255 * alpha)))
    d.text((x0 + 128, y + 72), body, font=FI(40), fill=(16, 16, 20, int(255 * alpha)))
    img.alpha_composite(lay)

def tc(img, txt, font, col, cy, alpha=1.0, shadow=True):
    if alpha <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); w = font.getlength(txt); x0 = (W - w) / 2
    if shadow: d.text((x0 + 3, cy + 4), txt, font=font, fill=(0, 0, 0, int(190 * alpha)))
    d.text((x0, cy), txt, font=font, fill=col + (int(255 * alpha),)); img.alpha_composite(lay)

def fit(fontf, txt, size, maxw):
    f = fontf(size)
    while f.getlength(txt) > maxw and size > 20: size -= 2; f = fontf(size)
    return f

NOTIF = [(10.9, "Vagas · agora", "Vaga preenchida."), (11.7, "RH Empresa", "Você não foi selecionado."), (12.5, "Vagas · agora", "Exige 3 anos de experiência."), (13.3, "Recrutamento", "Entraremos em contato.")]

def frame(t):
    if 18.6 <= t < 23.6: return inter(t)
    c = cam(t)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    scene_bg(img, c, t)
    big = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
    # A inside
    if t < 23.6:
        pose = "rant" if 3.9 <= t < 5.8 else ("slump" if 2.2 <= t < 3.9 or t >= 6.0 else "desk")
        fig(d, c, 500, 760, pose, (30, 22, 16, 255), k=t)
    else:
        u = t - 23.6
        if u < 1.2: fig(d, c, 500, 760, "slump", (30, 22, 16, 255))
        else: fig(d, c, 455, WY1 - 70, "window", (30, 22, 16, 255), k=clamp((u - 1.6) / 0.6))
    # B outside
    bpose = "lookup" if 14.0 <= t < 18.6 else "street"
    fig(d, c, BX, STREET, bpose, (200, 206, 220, 255), k=ease((t - 14.0) / 0.6))
    img.alpha_composite(big.resize((W, H), Image.LANCZOS))
    inside = t < 7.2 or t >= 23.6
    # inside shots: you watch through the glass
    if inside:
        glass_drops(img, t, 1.0)
        rain(img, t, 0.35)
    else:
        rain(img, t, 1.0 if c[2] < 1.5 else 1.3)
    # sight line B -> window
    if 15.4 <= t < 18.6:
        a = S(c, BX + 4, STREET - 135); b = S(c, 540, 700); p = ease((t - 15.4) / 1.2)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay); n = 40
        for i in range(n):
            if i / n > p: break
            if i % 2 == 0: dl.line([(lerp(a[0], b[0], i / n), lerp(a[1], b[1], i / n)), (lerp(a[0], b[0], (i + 1) / n), lerp(a[1], b[1], (i + 1) / n))], fill=AMB + (200,), width=4)
        img.alpha_composite(lay)
    # ---- texts & overlays
    if t < 2.0:
        full = "8H DA MANHÃ. 7º ANDAR."; n = int(len(full) * clamp(t / 1.1)); f = FA(56)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).text(((W - f.getlength(full)) / 2, 1640), full[:n], font=f, fill=WHITE + (int(255 * clamp((2.0 - t) / 0.3)),)); img.alpha_composite(lay)
    for (t0, t1, txt) in [(1.0, 2.6, "Segunda de novo…"), (2.6, 4.0, "Esse salário é uma piada."), (4.0, 5.6, "Não aguento mais esse lugar."), (5.6, 7.0, "Odeio esse trabalho.")]:
        if t0 <= t < t1:
            a = clamp((t - t0) / 0.12) * clamp((t1 - t) / 0.2); p = S(c, 512, 650); bubble(img, txt, p, a)
    if 8.4 <= t < 10.6:
        tc(img, "LÁ EMBAIXO, NA CHUVA…", FA(60), WHITE, 300, clamp((t - 8.4) / 0.3) * clamp((10.6 - t) / 0.3))
    for i, (t0, ti, bo) in enumerate(NOTIF):
        if t0 <= t < 14.2:
            a = clamp((t - t0) / 0.15) * clamp((14.2 - t) / 0.3); y = 170 + (i * 170)
            notif(img, ti, bo, y, a, int((1 - ease((t - t0) / 0.25)) * 300))
    if 10.9 <= t < 14.2:
        n = int(lerp(40, 47, clamp((t - 10.9) / 2.6)))
        tc(img, f"CURRÍCULO Nº {n}", FM(44), (255, 190, 120), 1640, clamp((t - 10.9) / 0.3) * clamp((14.2 - t) / 0.3))
    if 15.9 <= t < 18.6:
        a = clamp((t - 15.9) / 0.3) * clamp((18.6 - t) / 0.3)
        tc(img, "Ele daria tudo", FS(86), WHITE, 210, a); tc(img, "pra estar ali dentro.", FS(86), AMB, 305, clamp((t - 16.3) / 0.3) * clamp((18.6 - t) / 0.3))
    if t >= 23.6:
        u = t - 23.6
        if 2.0 <= u < 6.0:
            a = clamp((u - 2.0) / 0.3) * clamp((6.0 - u) / 0.3)
            tc(img, "Agradeça.", FA(110), WHITE, 1560, a)
        if 3.0 <= u < 6.0:
            a = clamp((u - 3.0) / 0.3) * clamp((6.0 - u) / 0.3)
            tc(img, "E use esse salário pra", FS(64), MARF, 1700, a); tc(img, "construir a sua virada.", FS(64), AMB, 1770, a)
    if 7.0 <= t < 7.3 or 23.6 <= t < 23.75: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 110)))
    if t >= 29.6:
        a = clamp((t - 29.6) / 0.6)
        img.alpha_composite(Image.new("RGBA", (W, H), (6, 10, 20, int(245 * a))))
        f = FA(150); w1 = f.getlength("OVER"); w2 = f.getlength("7"); x0 = (W - w1 - w2) / 2
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
        dd.text((x0, 780), "OVER", font=f, fill=MARF + (int(255 * a),)); dd.text((x0 + w1, 780), "7", font=f, fill=AZ + (int(255 * a),)); img.alpha_composite(lay)
        tc(img, "Sua virada começa aqui.", FS(66), MARF, 1010, clamp((t - 30.2) / 0.5), False)
        tc(img, "@over7oficial", FI(40), GRAYF, 1120, clamp((t - 30.6) / 0.5), False)
    return img

def inter(t):
    u = t - 18.6
    img = Image.new("RGBA", (W, H), (4, 5, 9, 255)); rain(img, t, 0.6, 0.5)
    a1 = clamp((u - 0.2) / 0.4); a2 = clamp((u - 1.6) / 0.5)
    tc(img, "O trabalho que", fit(FA, "O TRABALHO QUE", 96, 960), WHITE, 680, a1, False)
    tc(img, "você reclama", fit(FA, "O TRABALHO QUE", 96, 960), WHITE, 800, a1 * clamp((u - 0.5) / 0.4), False)
    tc(img, "é o sonho de quem", FS(96), AMB, 980, a2, False)
    tc(img, "está desempregado.", FS(96), AMB, 1090, clamp((u - 2.1) / 0.5), False)
    if u > 4.6: img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * clamp((u - 4.6) / 0.4)))))
    return img

VIG = None
def finalize(img):
    global VIG
    if VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); v = np.clip(1.25 - np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2), 0, 1)
        VIG = Image.fromarray((255 * (1 - v) * 0.75).astype('uint8'))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.putalpha(VIG); img.alpha_composite(lay); return img

if __name__ == "__main__":
    if os.environ.get("STILL"):
        ts = [float(x) for x in os.environ["STILL"].split(",")]
        ims = [finalize(frame(t)).convert("RGB").resize((216, 384)) for t in ts]
        cols = 8; g = Image.new("RGB", (220 * cols, 388 * ((len(ims) + cols - 1) // cols)), "white")
        for i, im in enumerate(ims): g.paste(im, ((i % cols) * 220, (i // cols) * 388))
        g.save("/tmp/janela.png"); raise SystemExit
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "jan_v.tmp.mp4"], stdin=subprocess.PIPE)
    for fr in range(int(END * FPS)): p.stdin.write(finalize(frame(fr / FPS)).convert("RGB").tobytes())
    p.stdin.close(); p.wait(); os.replace("jan_v.tmp.mp4", "jan_v.mp4")
    SR = 44100; N = int(SR * END); A = np.zeros(N, np.float32); Rg = np.random.default_rng(4)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < N: e = min(N, i + len(sig)); A[i:e] += g * sig[:e - i]
    def noise(d): return Rg.normal(0, 1, int(d * SR)).astype(np.float32)
    def lp(sig, k): c_ = np.cumsum(np.concatenate([np.zeros(k), sig])); return (c_[k:] - c_[:-k]) / k
    def chord(fs, d, g=0.05, att=0.8, rel=1.2):
        x = X(d); env = np.clip(x / att, 0, 1) * np.clip((d - x) / rel, 0, 1)
        return sum(np.sin(2 * np.pi * f * x) + 0.25 * np.sin(4 * np.pi * f * x) * np.exp(-x) for f in fs) * env * g
    def piano(f, d=2.5): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.4 * np.sin(4 * np.pi * f * x) * np.exp(-x * 3) + 0.15 * np.sin(6 * np.pi * f * x) * np.exp(-x * 5)) * np.exp(-x * 1.6) * 0.18
    def ding(): x = X(0.6); return (np.sin(2 * np.pi * 1318 * x) + 0.5 * np.sin(2 * np.pi * 1760 * x)) * np.exp(-x * 9) * 0.22
    def boom(d=3.0): x = X(d); return lp(noise(d), 30) * np.exp(-x * 1.4) * 0.9 + np.sin(2 * np.pi * (40 * x)) * np.exp(-x * 2) * 0.4
    # rain bed: muffled inside, open outside
    rn = noise(END); rain_open = lp(rn, 3) - lp(rn, 40); rain_muf = lp(rn, 60)
    tt = np.arange(N) / SR
    inside = ((tt < 7.2) | (tt >= 23.6)).astype(np.float32)
    inside = lp(inside, int(0.4 * SR))[:N] if len(lp(inside, int(0.4 * SR))) >= N else inside
    inter_m = ((tt >= 18.6) & (tt < 23.6)).astype(np.float32)
    A += (rain_muf[:N] * 0.9 * inside + rain_open[:N] * 0.35 * (1 - inside)) * (1 - 0.6 * inter_m) * np.clip(tt / 1.5, 0, 1)
    # office keyboard clicks (sparse) inside
    rr = random.Random(2); t0 = 0.3
    while t0 < 7.0:
        x = X(0.02); add(lp(noise(0.02), 4) * np.exp(-x * 300) * 0.25, t0); t0 += rr.uniform(0.08, 0.35)
    # sighs on bubbles
    for t0 in (1.0, 2.6, 4.0, 5.6): x = X(0.4); add(np.sin(2 * np.pi * (500 - 300 * x) * x) * np.exp(-x * 10) * 0.12, t0)
    # sad piano motif
    for i, (f, t0) in enumerate([(220, 0.2), (261.6, 1.4), (246.9, 2.6), (196, 3.8), (220, 5.0), (174.6, 6.2)]): add(piano(f), t0)
    # transition outside: thunder
    add(boom(3.5), 7.1, 0.8)
    add(chord((98, 146.8, 196), 7.0, 0.04, 1.5), 8.0)
    for t0, *_ in NOTIF: add(ding(), t0, 1.0)
    add(chord((87.3, 130.8, 174.6, 207.7), 5.0, 0.04, 1.0), 13.8)
    # interstitial: low swell + piano
    add(boom(4.0), 18.6, 0.6)
    for f, t0 in [(196, 18.9), (233.1, 19.8), (293.7, 20.3), (277.2, 21.3), (220, 21.9)]: add(piano(f, 3.0), t0, 1.2)
    add(chord((73.4, 110, 146.8), 5.0, 0.05, 1.0), 18.7)
    # back inside: warm hopeful
    add(chord((130.8, 196, 261.6, 329.6), 6.5, 0.04, 1.0), 23.6)
    for f, t0 in [(392, 25.6), (440, 26.6), (523.3, 27.6)]: add(piano(f, 3.0), t0)
    add(chord((130.8, 196, 261.6, 329.6, 392), 4.4, 0.05, 0.8), 29.6)
    add(piano(523.3, 3.0), 30.2); add(piano(659.3, 3.0), 30.6)
    fo = int(1.5 * SR); A[-fo:] *= np.linspace(1, 0, fo); A = np.tanh(A * 1.3) * 0.9
    with wave.open("jan.wav", "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((A * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "jan_v.mp4", "-i", "jan.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "OVER7_janela.tmp.mp4"], check=True)
    os.replace("OVER7_janela.tmp.mp4", "OVER7_janela.mp4")
