import numpy as np, subprocess, os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
W, H, FPS = 1080, 1920, 30; END = 34.0
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
_F = {}
def _f(k, path, s):
    key = (k, int(s))
    if key not in _F: _F[key] = ImageFont.truetype(path, max(1, int(s)))
    return _F[key]
FA = lambda s: _f("a", GF + "archivoblack/ArchivoBlack-Regular.ttf", s)
FS = lambda s: _f("s", GF + "crimsontext/CrimsonText-Italic.ttf", s)
FM = lambda s: _f("m", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", s)
FI = lambda s: _f("i", "/home/claude/over7-videos/pipeline/fonts/Inter-SemiBold.ttf", s)
PUR = (22, 8, 44); MAG = (255, 64, 170); CYA = (70, 225, 255); ORA = (255, 150, 70); PNK = (255, 170, 210); MARF = (242, 236, 223); AZ = (42, 91, 199)
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease(p): p = clamp(p); return p * p * (3 - 2 * p)
def lerp(a, b, p): return a + (b - a) * p
def lerpc(a, b, p): return tuple(int(lerp(a[i], b[i], p)) for i in range(3))
SC = [0.0, 4.2, 8.0, 13.6, 19.2, 24.8, 30.4, END]

def grad(top, bot, h=H):
    a = np.linspace(0, 1, h)[:, None, None]; arr = (np.array(top)[None, None, :] * (1 - a) + np.array(bot)[None, None, :] * a)
    return Image.fromarray(np.repeat(arr, W, axis=1).astype(np.uint8)).convert("RGBA")
G_NIGHT = grad((10, 4, 26), (40, 12, 70)); G_SUNSET = grad((40, 10, 80), (255, 120, 90)); G_SYN = grad((14, 4, 36), (120, 20, 110))
G_BEACH = grad((70, 20, 100), (255, 140, 90))

def glow_text(img, txt, font, col, cy, alpha=1.0, glow=MAG, cx=None):
    if alpha <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); w = font.getlength(txt); x0 = (W - w) / 2 if cx is None else cx - w / 2
    d.text((x0, cy), txt, font=font, fill=glow + (int(255 * alpha),))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(14))); img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(5)))
    d2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(d2).text((x0, cy), txt, font=font, fill=(255, 245, 250, int(255 * alpha))); img.alpha_composite(d2)

def neon_lines(img, segs, col, w=6, blur=10):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for s in segs: d.line(s, fill=col + (255,), width=w, joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur))); img.alpha_composite(lay)

def stick(x, y, s, pose="stand", ph=0.0, face=1):
    """returns list of line segments + head (cx,cy,r)"""
    def P(px, py): return (x + face * px * s, y + py * s)
    segs = []
    if pose == "stand":
        segs += [[P(0, -60), P(0, -112)], [P(0, -60), P(-14, 0)], [P(0, -60), P(14, 0)], [P(0, -112), P(-12, -64)], [P(0, -112), P(14, -66)]]; hd = P(2, -134)
    elif pose == "look_up":
        segs += [[P(0, -60), P(-4, -112)], [P(0, -60), P(-14, 0)], [P(0, -60), P(14, 0)], [P(-4, -112), P(-16, -66)], [P(-4, -112), P(26, -150)]]; hd = P(-6, -134)
    elif pose == "walk":
        a = math.sin(ph * math.pi)
        segs += [[P(0, -60), P(4, -112)], [P(0, -60), P(20 * a, -30)], [P(20 * a, -30), P(20 * a - 6, 0)], [P(0, -60), P(-20 * a, -30)], [P(-20 * a, -30), P(-20 * a - 6, 0)],
                 [P(4, -112), P(4 - 22 * a, -70)], [P(4, -112), P(4 + 22 * a, -70)]]; hd = P(8, -134)
        segs += [[P(-6, -108), P(-26, -100)], [P(-26, -100), P(-26, -66)], [P(-26, -66), P(-6, -70)]]  # backpack
    elif pose == "sit_type":
        e = math.sin(ph * 30) * 3
        segs += [[P(0, 0), P(40, 0)], [P(40, 0), P(44, 60)], [P(0, 0), P(8, -56)], [P(8, -56), P(44, -30)], [P(44, -30), P(76, -36 + e)], [P(8, -56), P(40, -26)], [P(40, -26), P(70, -32 - e)]]; hd = P(14, -78)
    return segs, (hd[0], hd[1], 16 * s)

def draw_stick(img, x, y, s, col, pose="stand", ph=0.0, face=1, neon=True, w=7):
    segs, (hx, hy, r) = stick(x, y, s, pose, ph, face)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for sg in segs: d.line(sg, fill=col + (255,), width=int(w * s), joint="curve")
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=col + (255,))
    if neon: img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10)))
    img.alpha_composite(lay)

STARS = [(random.Random(i).uniform(0, W), random.Random(i + 99).uniform(0, H * 0.6), random.Random(i + 7).uniform(1, 3)) for i in range(140)]
def stars(d, t, a=1.0):
    for i, (x, y, r) in enumerate(STARS):
        tw = 0.5 + 0.5 * math.sin(t * 2 + i)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 230, 255, int(255 * a * (0.4 + 0.6 * tw))))

# ---- continents (rough blobs, normalized 0..1 coords)
CONT = [
    [(0.08, 0.22), (0.2, 0.15), (0.3, 0.2), (0.28, 0.35), (0.22, 0.42), (0.16, 0.38), (0.1, 0.3)],           # N America
    [(0.24, 0.48), (0.31, 0.47), (0.33, 0.58), (0.29, 0.75), (0.25, 0.7), (0.23, 0.56)],                     # S America
    [(0.45, 0.2), (0.55, 0.16), (0.58, 0.26), (0.52, 0.3), (0.46, 0.28)],                                    # Europe
    [(0.46, 0.34), (0.57, 0.33), (0.6, 0.45), (0.55, 0.65), (0.5, 0.6), (0.45, 0.44)],                       # Africa
    [(0.58, 0.16), (0.8, 0.14), (0.9, 0.24), (0.84, 0.38), (0.72, 0.42), (0.62, 0.32)],                      # Asia
    [(0.8, 0.6), (0.9, 0.58), (0.93, 0.68), (0.84, 0.72)],                                                   # Australia
]
CITIES = [("FLORIPA", 0.3, 0.64), ("LISBOA", 0.455, 0.27), ("BARCELONA", 0.49, 0.26), ("CIDADE DO CABO", 0.53, 0.64), ("BALI", 0.79, 0.52), ("TÓQUIO", 0.88, 0.27)]

def map_draw(img, rect, t, prog, stamps=True):
    x0, y0, x1, y1 = rect; d = ImageDraw.Draw(img)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    for i in range(1, 12): xx = lerp(x0, x1, i / 12); dl.line([(xx, y0), (xx, y1)], fill=CYA + (60,), width=2)
    for i in range(1, 8): yy = lerp(y0, y1, i / 8); dl.line([(x0, yy), (x1, yy)], fill=CYA + (60,), width=2)
    for c in CONT:
        pts = [(lerp(x0, x1, u), lerp(y0, y1, v)) for u, v in c]
        dl.polygon(pts, fill=(80, 30, 120, 200), outline=CYA + (255,))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6))); img.alpha_composite(lay)
    # path
    pts = [(lerp(x0, x1, u), lerp(y0, y1, v)) for _, u, v in CITIES]
    n = len(pts) - 1; L = prog * n; segs = []
    for i in range(n):
        if L <= i: break
        f = min(1, L - i); a, b = pts[i], pts[i + 1]
        mx, my = (a[0] + b[0]) / 2, min(a[1], b[1]) - 60
        cur = [(lerp(lerp(a[0], mx, q), lerp(mx, b[0], q), q), lerp(lerp(a[1], my, q), lerp(my, b[1], q), q)) for q in np.linspace(0, f, 24)]
        segs.append(cur)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    for sg in segs:
        for j in range(0, len(sg) - 1, 2): dl.line([sg[j], sg[j + 1]], fill=MAG + (255,), width=6)
    if segs:
        hx, hy = segs[-1][-1]; dl.ellipse([hx - 10, hy - 10, hx + 10, hy + 10], fill=(255, 255, 255, 255))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(8))); img.alpha_composite(lay)
    for i, (nm, u, v) in enumerate(CITIES):
        if i > L + 0.01: continue
        px, py = lerp(x0, x1, u), lerp(y0, y1, v); d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=CYA + (255,))
        if stamps and i > 0:
            k = clamp((L - i + 1) / 0.25)
            f = FM(30); tw = f.getlength(nm)
            st = Image.new("RGBA", (int(tw + 50), 70), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
            sd.rounded_rectangle((3, 3, st.width - 3, 66), radius=10, outline=PNK + (255,), width=4); sd.text((25, 16), nm, font=f, fill=PNK + (255,))
            sc = lerp(1.8, 1.0, ease(k)); st = st.resize((max(1, int(st.width * sc)), max(1, int(st.height * sc))), Image.BILINEAR).rotate((i * 37 % 20) - 10, expand=True, resample=Image.BICUBIC)
            st.putalpha(st.getchannel("A").point(lambda v_: int(v_ * min(1, k * 1.5) * 0.92)))
            img.alpha_composite(st, (int(clamp(px - st.width / 2, 10, W - st.width - 10)), int(py + 30 + (i % 2) * 40)))

def scene(i, t):
    u = t - SC[i]
    if i == 0:  # bedroom dreaming
        img = G_NIGHT.copy(); d = ImageDraw.Draw(img); stars(d, t, 0.5)
        # window
        d.rounded_rectangle([110, 330, 470, 760], radius=20, fill=(14, 10, 40, 255), outline=(120, 90, 180, 255), width=10)
        d.line([(290, 330), (290, 760)], fill=(120, 90, 180, 255), width=8); d.line([(110, 545), (470, 545)], fill=(120, 90, 180, 255), width=8)
        m = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(m).ellipse([340, 380, 430, 470], fill=(255, 230, 250, 255)); img.alpha_composite(m.filter(ImageFilter.GaussianBlur(18))); img.alpha_composite(m)
        # poster map
        map_draw(img, (540, 560, 1000, 900), t, 0, False)
        ImageDraw.Draw(img).rectangle([540, 560, 1000, 900], outline=PNK + (255,), width=6)
        # bed + figure
        d = ImageDraw.Draw(img); d.rectangle([0, 1390, 620, 1470], fill=(50, 20, 80, 255)); d.rectangle([0, 1470, 620, 1520], fill=(30, 12, 50, 255))
        draw_stick(img, 760, 1520, 2.2, CYA, "look_up")
        z = 1 + 0.03 * u; return zoom(img, z)
    if i == 1:  # packing
        img = G_NIGHT.copy(); d = ImageDraw.Draw(img); stars(d, t, 0.35)
        bx, by = W / 2, 1180
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.rounded_rectangle([bx - 220, by - 260, bx + 220, by + 300], radius=90, outline=MAG + (255,), width=12)
        dl.rounded_rectangle([bx - 150, by + 40, bx + 150, by + 220], radius=40, outline=MAG + (255,), width=10)
        dl.arc([bx - 110, by - 380, bx + 110, by - 180], 180, 360, fill=MAG + (255,), width=12)
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(12))); img.alpha_composite(lay)
        items = [("laptop", -420, 0.2), ("passaporte", 420, 0.9), ("camera", -380, 1.6), ("oculos", 400, 2.3)]
        for nm, sx, st in items:
            p = clamp((u - st) / 0.9)
            if p <= 0 or p >= 1: continue
            x = lerp(bx + sx, bx, ease(p)); y = lerp(700, by - 120, p) - 420 * math.sin(math.pi * p) * 0.6; sc = lerp(1.0, 0.4, p)
            icon(img, nm, x, y, sc, p * 360 * (1 if sx > 0 else -1) * 0.4)
        return zoom(img, 1 + 0.02 * u)
    if i == 2:  # airplane window
        img = Image.new("RGBA", (W, H), (70, 56, 96, 255))
        inner = G_SUNSET.copy(); di = ImageDraw.Draw(inner)
        sun = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sun).ellipse([W / 2 - 150, 1050, W / 2 + 150, 1350], fill=(255, 200, 120, 255))
        inner.alpha_composite(sun.filter(ImageFilter.GaussianBlur(40))); inner.alpha_composite(sun)
        # clouds moving
        rr = random.Random(3)
        for k in range(14):
            cy = rr.uniform(900, 1550); sp = rr.uniform(120, 360) * (1 + (cy - 900) / 500); cw = rr.uniform(160, 420)
            cx = (rr.uniform(0, W + 600) - u * sp) % (W + 800) - 400
            di.ellipse([cx, cy, cx + cw, cy + cw * 0.28], fill=(255, 190, 200, 140))
        m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([200, 420, 880, 1600], radius=330, fill=255)
        img.paste(inner, (0, 0), m)
        d = ImageDraw.Draw(img); d.rounded_rectangle([200, 420, 880, 1600], radius=330, outline=(200, 190, 220, 255), width=34)
        d.rounded_rectangle([170, 390, 910, 1630], radius=360, outline=(110, 96, 140, 255), width=14)
        return zoom(img, 1.0 + 0.04 * u)
    if i == 3:  # map journey
        img = Image.new("RGBA", (W, H), (12, 6, 30, 255)); d = ImageDraw.Draw(img); stars(d, t, 0.3)
        map_draw(img, (40, 560, 1040, 1300), t, clamp(u / 5.0) * 0.999 * (len(CITIES) - 1) / (len(CITIES) - 1))
        return zoom(img, 1.0 + 0.03 * u)
    if i == 4:  # synthwave road
        img = G_SYN.copy(); d = ImageDraw.Draw(img); stars(d, t, 0.6)
        hz = 1150
        sun = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sun)
        for yy in range(hz - 420, hz):
            q = (yy - (hz - 420)) / 420; half = math.sqrt(max(0, 420 ** 2 - (yy - hz) ** 2))
            gap = (yy % 40) < (q * 18) if q > 0.45 else False
            if not gap: sd.line([(W / 2 - half, yy), (W / 2 + half, yy)], fill=lerpc((255, 230, 90), MAG, q) + (255,))
        img.alpha_composite(sun.filter(ImageFilter.GaussianBlur(30))); img.alpha_composite(sun)
        d = ImageDraw.Draw(img); d.rectangle([0, hz, W, H], fill=(16, 4, 34, 255))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        for k in range(-14, 15): dl.line([(W / 2 + k * 30, hz), (W / 2 + k * 260, H)], fill=MAG + (220,), width=3)
        off = (u * 0.9) % 1
        for k in range(14):
            q = ((k + off) / 14) ** 2.2; yy = hz + q * (H - hz); dl.line([(0, yy), (W, yy)], fill=MAG + (220,), width=3)
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6))); img.alpha_composite(lay)
        for px, s in ((120, 1.0), (980, 1.2)): palm(img, px, hz + 20, s)
        draw_stick(img, W / 2 + 10, hz + 420 - 120 * ease(u / 5.6), 1.9 - 0.7 * ease(u / 5.6), CYA, "walk", u * 3, 1, neon=True, w=7)
        return img
    if i == 5:  # beach laptop
        img = G_BEACH.copy(); d = ImageDraw.Draw(img)
        hz = 1000
        sun = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sun).ellipse([W / 2 - 170, hz - 230, W / 2 + 170, hz + 110], fill=(255, 210, 140, 255))
        img.alpha_composite(sun.filter(ImageFilter.GaussianBlur(50))); img.alpha_composite(sun)
        d = ImageDraw.Draw(img); d.rectangle([0, hz, W, 1500], fill=(70, 30, 100, 255))
        for k in range(16):
            yy = hz + 10 + k * 30; w_ = 260 - k * 10 + 30 * math.sin(t * 2 + k)
            d.line([(W / 2 - w_ / 2, yy), (W / 2 + w_ / 2, yy)], fill=(255, 190, 130, 200), width=6)
        d.rectangle([0, 1500, W, H], fill=(36, 14, 46, 255))
        # umbrella + table + laptop silhouettes
        S_ = (20, 6, 30, 255)
        d.pieslice([170, 900, 690, 1180], 180, 360, fill=S_); d.line([(430, 1040), (430, 1650)], fill=S_, width=12)
        d.rectangle([300, 1560, 760, 1585], fill=S_); d.line([(330, 1585), (330, 1760)], fill=S_, width=10); d.line([(730, 1585), (730, 1760)], fill=S_, width=10)
        d.polygon([(560, 1560), (690, 1560), (700, 1470), (575, 1470)], fill=S_)
        segs, (hx, hy, r) = stick(800, 1575, 2.3, "sit_type", u, -1)
        for sg in segs: d.line(sg, fill=S_, width=13, joint="curve")
        d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=S_)
        d.line([(810, 1575), (810, 1760)], fill=S_, width=12); d.line([(770, 1575), (850, 1575)], fill=S_, width=12)
        return zoom(img, 1.0 + 0.025 * u)
    # end
    img = Image.new("RGBA", (W, H), (10, 4, 24, 255)); d = ImageDraw.Draw(img); stars(d, t, 0.5)
    return img

def palm(img, x, y, s):
    d = ImageDraw.Draw(img); c = (20, 6, 36, 255)
    pts = [(x + math.sin(q * 1.2) * 40 * s, y - q * 520 * s) for q in np.linspace(0, 1, 12)]
    d.line(pts, fill=c, width=int(22 * s))
    tx, ty = pts[-1]
    for a in range(0, 360, 45):
        r = math.radians(a); ex, ey = tx + math.cos(r) * 190 * s, ty + math.sin(r) * 90 * s + 60 * s
        mx, my = tx + math.cos(r) * 100 * s, ty - 30 * s
        d.line([(tx, ty), (mx, my), (ex, ey)], fill=c, width=int(16 * s), joint="curve")

def icon(img, nm, x, y, sc, rot):
    w = int(260 * sc) + 40; lay = Image.new("RGBA", (w, w), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); c = w / 2; s = sc
    col = CYA + (255,)
    if nm == "laptop":
        d.rounded_rectangle([c - 110 * s, c - 80 * s, c + 110 * s, c + 50 * s], radius=10 * s, outline=col, width=max(2, int(10 * s)))
        d.line([(c - 140 * s, c + 70 * s), (c + 140 * s, c + 70 * s)], fill=col, width=max(2, int(12 * s)))
    elif nm == "passaporte":
        d.rounded_rectangle([c - 70 * s, c - 100 * s, c + 70 * s, c + 100 * s], radius=12 * s, outline=PNK + (255,), width=max(2, int(10 * s)))
        d.ellipse([c - 35 * s, c - 50 * s, c + 35 * s, c + 20 * s], outline=PNK + (255,), width=max(2, int(6 * s)))
    elif nm == "camera":
        d.rounded_rectangle([c - 110 * s, c - 60 * s, c + 110 * s, c + 80 * s], radius=18 * s, outline=col, width=max(2, int(10 * s)))
        d.ellipse([c - 50 * s, c - 40 * s, c + 50 * s, c + 60 * s], outline=col, width=max(2, int(10 * s)))
    else:
        for k in (-1, 1): d.ellipse([c + k * 60 * s - 48 * s, c - 30 * s, c + k * 60 * s + 48 * s, c + 40 * s], outline=ORA + (255,), width=max(2, int(10 * s)))
        d.line([(c - 14 * s, c), (c + 14 * s, c)], fill=ORA + (255,), width=max(2, int(8 * s)))
    lay = lay.rotate(rot, resample=Image.BICUBIC)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(8)), (int(x - c), int(y - c))); img.alpha_composite(lay, (int(x - c), int(y - c)))

def zoom(img, z):
    if abs(z - 1) < 1e-3: return img
    w, h = int(W * z), int(H * z); im = img.resize((w, h), Image.BILINEAR)
    return im.crop(((w - W) // 2, (h - H) // 2, (w - W) // 2 + W, (h - H) // 2 + H))

CAPS = [(0.6, 4.0, "ele sonhava com o mundo…", 1640), (4.6, 7.8, "um dia, decidiu ir.", 1640), (9.2, 13.3, "e foi.", 190),
        (14.0, 19.0, "um lugar novo por mês.", 300), (19.8, 24.6, "sem chefe. sem endereço fixo.", 300), (25.4, 30.2, "trabalhando de qualquer lugar.", 300)]

def frame(t):
    i = max(k for k in range(len(SC) - 1) if t >= SC[k])
    img = scene(i, t)
    for t0, t1, txt, y in CAPS:
        if t0 <= t < t1:
            a = clamp((t - t0) / 0.5) * clamp((t1 - t) / 0.4)
            f = FS(84)
            while f.getlength(txt) > 960: f = FS(f.size - 4)
            glow_text(img, txt, f, PNK, y, a)
    if i == 6:
        u = t - SC[6]
        glow_text(img, "seu mundo começa", FS(86), PNK, 640, clamp(u / 0.5))
        glow_text(img, "no primeiro passo.", FS(86), PNK, 740, clamp((u - 0.5) / 0.5))
        a = clamp((u - 1.3) / 0.6)
        f = FA(150); w1 = f.getlength("OVER"); w2 = f.getlength("7"); x0 = (W - w1 - w2) / 2
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
        dd.text((x0, 1000), "OVER", font=f, fill=MARF + (int(255 * a),)); dd.text((x0 + w1, 1000), "7", font=f, fill=CYA + (int(255 * a),))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(16))); img.alpha_composite(lay)
        glow_text(img, "@over7oficial", FI(40), CYA, 1230, clamp((u - 1.8) / 0.5))
    # glitch at cuts
    for c_ in SC[1:-1]:
        if 0 <= t - c_ < 0.22: img = glitch(img, t, 1 - (t - c_) / 0.22)
    return vhs(img, t)

def glitch(img, t, k):
    arr = np.array(img); rr = random.Random(int(t * 1000))
    for _ in range(int(14 * k)):
        y = rr.randint(0, H - 60); h = rr.randint(10, 70); dx = rr.randint(-120, 120)
        arr[y:y + h] = np.roll(arr[y:y + h], dx, axis=1)
    return Image.fromarray(arr)

SCAN = None
def vhs(img, t):
    global SCAN
    if SCAN is None:
        s = np.zeros((H, W), np.uint8); s[::4] = 40; s[1::4] = 20; SCAN = Image.fromarray(s)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); v = np.clip(1.3 - np.sqrt(((xx - W / 2) / (W * 0.6)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2), 0, 1)
        global VIG; VIG = Image.fromarray((255 * (1 - v) * 0.8).astype('uint8'))
    rgb = img.convert("RGB"); r, g, b = rgb.split()
    r = ImageChops.offset(r, 5, 0); b = ImageChops.offset(b, -5, 0)
    rgb = Image.merge("RGB", (r, g, b)).convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.putalpha(SCAN); rgb.alpha_composite(lay)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.putalpha(VIG); rgb.alpha_composite(lay)
    n = np.random.default_rng(int(t * 30)).normal(0, 9, (H // 4, W // 4)).astype(np.float32)
    nimg = Image.fromarray(np.clip(n + 128, 0, 255).astype(np.uint8)).resize((W, H), Image.NEAREST).convert("RGB")
    rgb = Image.blend(rgb.convert("RGB"), ImageChops.overlay(rgb.convert("RGB"), nimg), 0.35).convert("RGBA")
    d = ImageDraw.Draw(rgb); f = FM(40)
    if int(t * 2) % 2 == 0: d.text((60, 70), "PLAY ▶", font=f, fill=(240, 240, 240, 230))
    else: d.text((60, 70), "PLAY", font=f, fill=(240, 240, 240, 230))
    s = int(t); d.text((60, H - 120), f"0:00:{s:02d}", font=f, fill=(240, 240, 240, 220))
    d.text((W - 320, H - 120), "NOV.29 1986", font=FM(34), fill=(240, 240, 240, 200))
    return rgb

if __name__ == "__main__":
    if os.environ.get("STILL"):
        ts = [float(x) for x in os.environ["STILL"].split(",")]
        ims = [frame(t).convert("RGB").resize((216, 384)) for t in ts]
        cols = 8; g = Image.new("RGB", (220 * cols, 388 * ((len(ims) + cols - 1) // cols)), "white")
        for i, im in enumerate(ims): g.paste(im, ((i % cols) * 220, (i // cols) * 388))
        g.save("/tmp/voyage.png"); raise SystemExit
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-map", "0:v", "-map", "1:a", "-shortest",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "OVER7_voyage.tmp.mp4"], stdin=subprocess.PIPE)
    for fr in range(int(END * FPS)): p.stdin.write(frame(fr / FPS).convert("RGB").tobytes())
    p.stdin.close(); p.wait(); os.replace("OVER7_voyage.tmp.mp4", "OVER7_voyage.mp4")
