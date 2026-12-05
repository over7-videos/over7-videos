# Carrossel OVER7 — "IPVA 2027: já tem data e desconto" (contas de janeiro, 05/12/2026)
# Uso: python3 carrossel_ipva.py <pasta_saida>
import sys, os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = 2
W, H = 1080 * S, 1350 * S
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

MONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"

def mont(size, w="Black"):
    f = ImageFont.truetype(MONT, size * S)
    f.set_variation_by_name(w)
    return f

def anton(size):
    return ImageFont.truetype(ANTON, size * S)

BG1 = (4, 10, 26)
BG2 = (12, 30, 68)
WHITE = (245, 248, 255)
SOFT = (176, 194, 228)
ACC = (64, 156, 255)      # azul elétrico OVER7
ACC2 = (120, 200, 255)
RED = (255, 92, 92)
LINE = (40, 62, 110)
TOTAL = 8

def background():
    img = Image.new("RGB", (W, H), BG1)
    # gradiente radial suave
    g = Image.new("L", (W // 8, H // 8))
    gp = g.load()
    cx, cy = g.width * 0.75, g.height * 0.15
    md = math.hypot(g.width, g.height)
    for y in range(g.height):
        for x in range(g.width):
            d = math.hypot(x - cx, y - cy) / md
            gp[x, y] = int(255 * max(0, 1 - d * 1.5) ** 1.6)
    g = g.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(20))
    img = Image.composite(Image.new("RGB", (W, H), BG2), img, g)
    d = ImageDraw.Draw(img)
    # grade discreta
    for x in range(0, W, 90 * S):
        d.line([(x, 0), (x, H)], fill=(10, 22, 48), width=1)
    for y in range(0, H, 90 * S):
        d.line([(0, y), (W, y)], fill=(10, 22, 48), width=1)
    return img

def _add(a, b):
    from PIL import ImageChops
    return ImageChops.add(a, b)

def chrome(img, n, swipe=True):
    d = ImageDraw.Draw(img)
    p = 80 * S
    # marca
    d.rounded_rectangle([p, 70 * S, p + 16 * S, 86 * S + 0], radius=3 * S, fill=ACC)
    d.text((p + 28 * S, 62 * S), "OVER7", font=mont(30, "Black"), fill=WHITE)
    # contador
    t = f"{n}/{TOTAL}"
    f = mont(28, "Bold")
    tw = d.textlength(t, font=f)
    d.text((W - p - tw, 64 * S), t, font=f, fill=SOFT)
    # rodapé
    fy = H - 110 * S
    d.line([(p, fy - 30 * S), (W - p, fy - 30 * S)], fill=LINE, width=2 * S)
    d.text((p, fy), "@over7oficial", font=mont(30, "Bold"), fill=SOFT)
    if swipe:
        f2 = mont(30, "Bold")
        t2 = "arrasta"
        tw2 = d.textlength(t2, font=f2)
        ax = W - p - 50 * S
        d.text((ax - tw2 - 18 * S, fy), t2, font=f2, fill=ACC)
        yy = fy + 20 * S
        d.line([(ax, yy), (ax + 46 * S, yy)], fill=ACC, width=5 * S)
        d.polygon([(ax + 50 * S, yy), (ax + 32 * S, yy - 13 * S), (ax + 32 * S, yy + 13 * S)], fill=ACC)

# ---------- texto com destaque: palavras entre *asteriscos* ficam na cor de destaque ----------
def rich_wrap(d, text, font, maxw):
    words = []
    hl = False
    text = text.replace("R$ ", "R$\u00a0")
    for raw in text.split(" "):
        w = raw
        start = w.startswith("*")
        if start:
            hl = True; w = w[1:]
        import re as _re
        m_ = _re.match(r"^(.*)\*([.,;:!?)]*)$", w)
        end = bool(m_)
        if end:
            w = m_.group(1) + m_.group(2)
        words.append((w, hl))
        if end:
            hl = False
    lines, cur, curw = [], [], 0
    sp = d.textlength(" ", font=font)
    for w, h in words:
        ww = d.textlength(w, font=font)
        if cur and curw + sp + ww > maxw:
            lines.append(cur); cur, curw = [], 0
        cur.append((w, h)); curw += (sp if len(cur) > 1 else 0) + ww
    if cur:
        lines.append(cur)
    return lines

def draw_rich(d, xy, text, font, maxw, color=WHITE, hcolor=ACC, lh=1.25, align="left"):
    x0, y = xy
    lines = rich_wrap(d, text, font, maxw)
    sp = d.textlength(" ", font=font)
    asc, desc = font.getmetrics()
    step = int((asc + desc) * lh)
    for ln in lines:
        lw = sum(d.textlength(w, font=font) for w, _ in ln) + sp * (len(ln) - 1)
        x = x0 + (maxw - lw) / 2 if align == "center" else x0
        for w, h in ln:
            d.text((x, y), w, font=font, fill=hcolor if h else color)
            x += d.textlength(w, font=font) + sp
        y += step
    return y

# ---------- ícones ----------
def icon_circle(img, cx, cy, r=110):
    img = _add(img, _blurred_circle(cx, cy, r * 1.25, (10, 45, 110)))
    d = ImageDraw.Draw(img)
    R = r * S
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(14, 34, 76), outline=ACC, width=5 * S)
    return img, d

def _blurred_circle(cx, cy, r, color):
    lay = Image.new("RGB", (W, H), (0, 0, 0))
    R = r * S
    ImageDraw.Draw(lay).ellipse([cx - R, cy - R, cx + R, cy + R], fill=color)
    return lay.filter(ImageFilter.GaussianBlur(40 * S))

def ic_tag(d, cx, cy, k=1.0):
    s = S * k
    pts = [(cx - 60 * s, cy - 45 * s), (cx + 20 * s, cy - 45 * s), (cx + 65 * s, cy), (cx + 20 * s, cy + 45 * s), (cx - 60 * s, cy + 45 * s)]
    d.polygon(pts, fill=WHITE)
    d.ellipse([cx + 2 * s, cy - 12 * s, cx + 26 * s, cy + 12 * s], fill=(14, 34, 76))
    f = mont(int(44 * k), "Black")
    d.text((cx - 22 * s, cy + 2 * s), "R$", font=f, fill=(14, 34, 76), anchor="mm")

def ic_receipt(d, cx, cy):
    s = S
    x0, x1, y0, y1 = cx - 45 * s, cx + 45 * s, cy - 62 * s, cy + 62 * s
    zig = [(x0, y0)]
    n = 6
    for i in range(n + 1):
        zig.append((x0 + (x1 - x0) * i / n, y1 - (10 * s if i % 2 else 0)))
    pts = [(x0, y0), (x1, y0)] + list(reversed(zig[1:]))
    d.polygon([(x0, y0), (x1, y0), (x1, y1)] + [(x0 + (x1 - x0) * (n - i) / n, y1 - (12 * s if i % 2 else 0)) for i in range(n + 1)], fill=WHITE)
    for i, ww in enumerate([60, 44, 60, 34]):
        yy = y0 + (22 + i * 22) * s
        d.rounded_rectangle([x0 + 15 * s, yy, x0 + (15 + ww) * s, yy + 9 * s], radius=4 * s, fill=(14, 34, 76) if i < 3 else ACC)

def ic_clock(d, cx, cy):
    s = S
    R = 62 * s
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=WHITE)
    for i in range(12):
        a = i * math.pi / 6
        r1, r2 = 50 * s, (40 if i % 3 == 0 else 45) * s
        d.line([(cx + r1 * math.cos(a), cy + r1 * math.sin(a)), (cx + r2 * math.cos(a), cy + r2 * math.sin(a))], fill=(14, 34, 76), width=4 * s)
    d.line([(cx, cy), (cx, cy - 36 * s)], fill=(14, 34, 76), width=8 * s)
    d.line([(cx, cy), (cx + 28 * s, cy + 14 * s)], fill=ACC, width=8 * s)
    d.ellipse([cx - 8 * s, cy - 8 * s, cx + 8 * s, cy + 8 * s], fill=(14, 34, 76))

def ic_calc(d, cx, cy):
    s = S
    d.rounded_rectangle([cx - 48 * s, cy - 64 * s, cx + 48 * s, cy + 64 * s], radius=14 * s, fill=WHITE)
    d.rounded_rectangle([cx - 34 * s, cy - 50 * s, cx + 34 * s, cy - 20 * s], radius=6 * s, fill=ACC)
    for r in range(3):
        for c in range(3):
            x = cx - 34 * s + c * 25 * s
            y = cy - 8 * s + r * 22 * s
            d.rounded_rectangle([x, y, x + 18 * s, y + 15 * s], radius=4 * s, fill=(14, 34, 76))

def ic_search(d, cx, cy):
    s = S
    R = 40 * s
    ox, oy = cx - 14 * s, cy - 14 * s
    d.line([(ox + 28 * s, oy + 28 * s), (cx + 52 * s, cy + 52 * s)], fill=WHITE, width=18 * s)
    d.ellipse([ox - R, oy - R, ox + R, oy + R], outline=WHITE, width=13 * s)
    # mini gráfico dentro
    d.line([(ox - 20 * s, oy + 12 * s), (ox - 4 * s, oy - 4 * s), (ox + 6 * s, oy + 6 * s), (ox + 22 * s, oy - 16 * s)], fill=ACC, width=6 * s, joint="curve")

def ic_alert(d, cx, cy):
    s = S
    d.polygon([(cx, cy - 62 * s), (cx + 66 * s, cy + 52 * s), (cx - 66 * s, cy + 52 * s)], fill=WHITE)
    d.rounded_rectangle([cx - 7 * s, cy - 24 * s, cx + 7 * s, cy + 18 * s], radius=6 * s, fill=RED)
    d.ellipse([cx - 8 * s, cy + 26 * s, cx + 8 * s, cy + 42 * s], fill=RED)

def ic_bookmark(d, cx, cy, k=1.0):
    s = S * k
    d.polygon([(cx - 42 * s, cy - 60 * s), (cx + 42 * s, cy - 60 * s), (cx + 42 * s, cy + 62 * s), (cx, cy + 32 * s), (cx - 42 * s, cy + 62 * s)], fill=WHITE)

def save(img, n):
    img = img.resize((1080, 1350), Image.LANCZOS)
    img.save(os.path.join(OUT, f"{n}.jpg"), "JPEG", quality=93, optimize=True)

P = 80 * S
CW = W - 2 * P


GOLD = (255, 200, 90)
def chk(y):
    import inspect
    print(inspect.stack()[1].function, round(y / S), 'OK' if y < H - 160 * S else 'ESTOUROU')

GREEN = (70, 220, 140)

# toque natalino discreto: estrelinhas douradas + pontinhos de neve
import random
def sparkles(img, seed):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    for _ in range(26):
        x = rnd.uniform(0, W); y = rnd.uniform(140 * S, H - 200 * S)
        r = rnd.uniform(1.5, 3.5) * S
        c = (40, 58, 96)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    for (x, y, k) in [(W - 120 * S, 175 * S, 1.0), (W - 175 * S, 225 * S, 0.55)]:
        star(d, x, y, 16 * S * k, (150, 120, 60))

def star(d, cx, cy, r, color):
    pts = []
    for i in range(8):
        a = i * math.pi / 4 - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.28
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=color)

def bg(seed):
    img = background()
    sparkles(img, seed)
    return img

def ic_chart_down(d, cx, cy, k=1.0):
    s = S * k
    base = cy + 50 * s
    for i, hh in enumerate([90, 70, 80, 40]):
        x = cx - 62 * s + i * 34 * s
        d.rounded_rectangle([x, base - hh * s, x + 24 * s, base], radius=5 * s, fill=WHITE if i < 3 else RED)
    d.line([(cx - 60 * s, cy - 55 * s), (cx - 20 * s, cy - 30 * s), (cx + 10 * s, cy - 42 * s), (cx + 52 * s, cy + 2 * s)], fill=RED, width=int(9 * s), joint="curve")
    d.polygon([(cx + 66 * s, cy + 16 * s), (cx + 34 * s, cy + 10 * s), (cx + 58 * s, cy - 14 * s)], fill=RED)

def ic_percent(d, cx, cy):
    s = S
    d.line([(cx + 45 * s, cy - 55 * s), (cx - 45 * s, cy + 55 * s)], fill=WHITE, width=14 * s)
    for (x, y) in [(cx - 34 * s, cy - 34 * s), (cx + 34 * s, cy + 34 * s)]:
        R = 24 * s
        d.ellipse([x - R, y - R, x + R, y + R], outline=ACC, width=11 * s)

def ic_magnifier_q(d, cx, cy):
    s = S
    R = 46 * s
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=WHITE)
    d.text((cx, cy + 2 * s), "?", font=anton(80), fill=(14, 34, 76), anchor="mm")

def ic_shield(d, cx, cy):
    s = S
    d.polygon([(cx, cy - 62 * s), (cx + 52 * s, cy - 40 * s), (cx + 46 * s, cy + 18 * s), (cx, cy + 62 * s), (cx - 46 * s, cy + 18 * s), (cx - 52 * s, cy - 40 * s)], fill=WHITE)
    d.text((cx, cy + 2 * s), "R$", font=mont(40, "Black"), fill=(14, 34, 76), anchor="mm")

def ic_bars(d, cx, cy):
    s = S
    d.line([(cx - 60 * s, cy), (cx + 60 * s, cy)], fill=WHITE, width=5 * s)
    for i, (hh, c) in enumerate([(-50, RED), (-30, RED), (40, GREEN), (60, GREEN)]):
        x = cx - 55 * s + i * 30 * s
        y0, y1 = sorted([cy, cy - hh * s])
        d.rounded_rectangle([x, y0, x + 22 * s, y1], radius=4 * s, fill=c)

def head(img, n, icon, label, lcolor=ACC):
    img, d = icon_circle(img, P + 95 * S, 285 * S, 95)
    icon(d, P + 95 * S, 285 * S)
    chrome(img, n)
    d.text((P, 420 * S), label, font=mont(32, "Black"), fill=lcolor)
    return img, d

def box(d, y, text, color=ACC):
    f = mont(38, "Bold")
    lines = rich_wrap(d, text, f, CW - 80 * S)
    asc, desc = f.getmetrics()
    bh = len(lines) * int((asc + desc) * 1.3) - int((asc + desc) * 0.3) + 66 * S
    d.rounded_rectangle([P, y, W - P, y + bh], radius=26 * S, fill=(13, 32, 72), outline=color, width=3 * S)
    d.rectangle([P, y + 22 * S, P + 8 * S, y + bh - 22 * S], fill=color)
    draw_rich(d, (P + 44 * S, y + 32 * S), text, f, CW - 80 * S, color=WHITE, hcolor=ACC2 if color == ACC else color, lh=1.3)
    return y + bh

def ic_car(d, cx, cy, k=1.0):
    s = S * k
    d.rounded_rectangle([cx - 70 * s, cy - 10 * s, cx + 70 * s, cy + 32 * s], radius=14 * s, fill=WHITE)
    d.polygon([(cx - 44 * s, cy - 10 * s), (cx - 26 * s, cy - 44 * s), (cx + 28 * s, cy - 44 * s), (cx + 48 * s, cy - 10 * s)], fill=WHITE)
    d.polygon([(cx - 32 * s, cy - 12 * s), (cx - 20 * s, cy - 36 * s), (cx - 2 * s, cy - 36 * s), (cx - 2 * s, cy - 12 * s)], fill=(14, 34, 76))
    d.polygon([(cx + 6 * s, cy - 12 * s), (cx + 6 * s, cy - 36 * s), (cx + 24 * s, cy - 36 * s), (cx + 36 * s, cy - 12 * s)], fill=(14, 34, 76))
    for x in (cx - 40 * s, cx + 40 * s):
        R = 17 * s
        d.ellipse([x - R, cy + 32 * s - R, x + R, cy + 32 * s + R], fill=(14, 34, 76), outline=WHITE, width=int(5 * s))
    d.rounded_rectangle([cx - 66 * s, cy + 2 * s, cx - 50 * s, cy + 12 * s], radius=3 * s, fill=GOLD)
    d.rounded_rectangle([cx + 50 * s, cy + 2 * s, cx + 66 * s, cy + 12 * s], radius=3 * s, fill=GOLD)

def ic_calendar(d, cx, cy):
    s = S
    d.rounded_rectangle([cx - 56 * s, cy - 50 * s, cx + 56 * s, cy + 58 * s], radius=12 * s, fill=WHITE)
    d.rounded_rectangle([cx - 56 * s, cy - 50 * s, cx + 56 * s, cy - 18 * s], radius=12 * s, fill=ACC)
    d.rectangle([cx - 56 * s, cy - 30 * s, cx + 56 * s, cy - 18 * s], fill=ACC)
    for x in (cx - 28 * s, cx + 28 * s):
        d.rounded_rectangle([x - 6 * s, cy - 64 * s, x + 6 * s, cy - 38 * s], radius=4 * s, fill=WHITE)
    d.text((cx, cy + 22 * s), "JAN", font=anton(44), fill=(14, 34, 76), anchor="mm")

def ic_tagpct(d, cx, cy):
    s = S
    d.polygon([(cx - 60 * s, cy - 45 * s), (cx + 20 * s, cy - 45 * s), (cx + 65 * s, cy), (cx + 20 * s, cy + 45 * s), (cx - 60 * s, cy + 45 * s)], fill=WHITE)
    d.ellipse([cx + 14 * s, cy - 9 * s, cx + 32 * s, cy + 9 * s], fill=(14, 34, 76))
    d.text((cx - 16 * s, cy + 2 * s), "15%", font=anton(40), fill=(14, 34, 76), anchor="mm")

def ic_scale(d, cx, cy):
    s = S
    d.line([(cx, cy - 55 * s), (cx, cy + 50 * s)], fill=WHITE, width=8 * s)
    d.line([(cx - 60 * s, cy - 35 * s), (cx + 60 * s, cy - 45 * s)], fill=WHITE, width=8 * s)
    d.rounded_rectangle([cx - 34 * s, cy + 46 * s, cx + 34 * s, cy + 58 * s], radius=5 * s, fill=WHITE)
    d.chord([cx - 88 * s, cy - 30 * s, cx - 32 * s, cy + 22 * s], 0, 180, fill=GREEN)
    d.chord([cx + 32 * s, cy - 40 * s, cx + 88 * s, cy + 12 * s], 0, 180, fill=ACC)
    d.line([(cx - 60 * s, cy - 35 * s), (cx - 60 * s, cy - 4 * s)], fill=WHITE, width=3 * s)
    d.line([(cx + 60 * s, cy - 45 * s), (cx + 60 * s, cy - 14 * s)], fill=WHITE, width=3 * s)

def ic_chart_dn(d, cx, cy):
    s = S
    base = cy + 50 * s
    for i, hh in enumerate([90, 75, 60]):
        x = cx - 48 * s + i * 34 * s
        d.rounded_rectangle([x, base - hh * s, x + 24 * s, base], radius=5 * s, fill=WHITE)
    d.line([(cx - 52 * s, cy - 50 * s), (cx + 50 * s, cy - 8 * s)], fill=GREEN, width=8 * s)
    d.polygon([(cx + 62 * s, cy - 2 * s), (cx + 30 * s, cy - 2 * s), (cx + 50 * s, cy - 28 * s)], fill=GREEN)

def ic_check(d, cx, cy):
    s = S
    d.line([(cx - 44 * s, cy + 2 * s), (cx - 12 * s, cy + 34 * s), (cx + 48 * s, cy - 32 * s)], fill=WHITE, width=18 * s, joint="curve")

def title(d, text, y=470, size=96, hc=ACC):
    return draw_rich(d, (P, y * S), text, anton(size), CW, lh=0.78, hcolor=hc)

def body(d, y, text):
    return draw_rich(d, (P, y), text, mont(40, "Medium"), CW, color=SOFT, hcolor=WHITE, lh=1.32)

# ---------- 1: capa ----------
def s1():
    img = bg(11)
    img = _add(img, _blurred_circle(W * 0.72, 300 * S, 260, (16, 50, 120)))
    d = ImageDraw.Draw(img)
    chrome(img, 1)
    ic_car(d, W * 0.72, 300 * S, 2.0)
    y = 470 * S
    d.text((P, y), "O IPVA 2027", font=anton(110), fill=WHITE); y += 128 * S
    d.text((P, y), "JÁ TEM DATA", font=anton(150), fill=WHITE); y += 170 * S
    d.text((P, y), "ATÉ 15% OFF", font=anton(150), fill=GOLD); y += 205 * S
    yb = draw_rich(d, (P, y), "Calendário, descontos (variam por estado) e a conta: *vale pagar à vista ou parcelar?*", mont(42, "SemiBold"), CW - 40 * S, color=SOFT, hcolor=WHITE)
    chk(yb); save(img, 1)

# ---------- 2: SP ----------
def s2():
    img = bg(12)
    img, d = head(img, 2, ic_calendar, "SÃO PAULO")
    y = title(d, "*3% DE DESCONTO* PAGANDO EM JANEIRO")
    y += 20 * S
    y = body(d, y, "Alíquota de 4% pra carros. Ou divida em *até 5x* (jan a maio), mas sem desconto.")
    y += 26 * S
    # grade de placas
    cols, rows = 5, 2
    gw = (CW - 4 * 16 * S) / 5
    gh = 104 * S
    datas = ["11", "12", "13", "14", "15", "18", "19", "20", "21", "22"]
    for i in range(10):
        r, c = divmod(i, 5)
        x = P + c * (gw + 16 * S); yy = y + r * (gh + 14 * S)
        d.rounded_rectangle([x, yy, x + gw, yy + gh], radius=16 * S, fill=(13, 32, 72), outline=(40, 70, 130), width=2 * S)
        d.text((x + gw / 2, yy + 30 * S), f"final {(i + 1) % 10}", font=mont(24, "Bold"), fill=SOFT, anchor="mm")
        d.text((x + gw / 2, yy + 70 * S), f"{datas[i]}/01", font=mont(34, "Black"), fill=WHITE, anchor="mm")
    y += 2 * gh + 14 * S
    chk(y); save(img, 2)

# ---------- 3: MS ----------
def s3():
    img = bg(13)
    img, d = head(img, 3, ic_tagpct, "MATO GROSSO DO SUL", GOLD)
    y = title(d, "*15% OFF* SE PAGAR ATÉ 28/12", hc=GOLD)
    y += 20 * S
    y = body(d, y, "O IPVA 2027 já pode ser pago à vista, ainda em dezembro, com desconto.")
    y += 26 * S
    y = box(d, y, "Exemplo oficial: carro de R$ 80 mil → IPVA de R$ 2.400 cai pra *R$ 2.040* (economia de R$ 360)", color=GOLD)
    chk(y); save(img, 3)

# ---------- 4: DF / curiosidade ----------
def s4():
    img = bg(14)
    img, d = head(img, 4, ic_chart_dn, "CURIOSIDADE · DISTRITO FEDERAL", GREEN)
    y = title(d, "CARRO DESVALORIZOU? O IPVA *CAI JUNTO*", hc=GREEN)
    y += 20 * S
    y = body(d, y, "O imposto é calculado sobre o valor do veículo. A proposta do DF para 2027:")
    y += 26 * S
    rows = [("Utilitários (SUVs)", "−5,57%", GREEN), ("Carros de passeio", "−1,49%", GREEN), ("Motos", "+1,10%", RED)]
    for t, v, c in rows:
        d.rounded_rectangle([P, y, W - P, y + 86 * S], radius=18 * S, fill=(13, 32, 72))
        d.text((P + 34 * S, y + 43 * S), t, font=mont(36, "Bold"), fill=WHITE, anchor="lm")
        d.text((W - P - 34 * S, y + 43 * S), v, font=mont(40, "Black"), fill=c, anchor="rm")
        y += 100 * S
    chk(y); save(img, 4)

# ---------- 5: à vista x parcelado ----------
def s5():
    img = bg(15)
    img, d = head(img, 5, ic_scale, "A CONTA QUE IMPORTA")
    y = title(d, "À VISTA OU *PARCELADO?*")
    y += 20 * S
    y = body(d, y, "Simulação: IPVA de R$ 2.000 em SP, com o dinheiro rendendo perto da Selic (13,75%).")
    y += 26 * S
    cw = (CW - 30 * S) / 2; ch = 262 * S
    cards = [("R$ 60", "de desconto pagando à vista em janeiro", GREEN), ("~R$ 33", "de rendimento líquido parcelando em 5x", SOFT)]
    for i, (num, txt, c) in enumerate(cards):
        x = P + i * (cw + 30 * S)
        d.rounded_rectangle([x, y, x + cw, y + ch], radius=26 * S, fill=(13, 32, 72), outline=GREEN if i == 0 else (40, 70, 130), width=3 * S if i == 0 else 2 * S)
        d.text((x + 34 * S, y + 20 * S), num, font=anton(100), fill=c)
        draw_rich(d, (x + 34 * S, y + 158 * S), txt, mont(29, "SemiBold"), cw - 60 * S, color=SOFT, lh=1.25)
    y += ch + 26 * S
    y = draw_rich(d, (P, y), "Tem o dinheiro? *À vista ganha.* Não tem? Parcele sem juros e não use o rotativo.", mont(38, "Bold"), CW, color=SOFT, hcolor=GREEN, lh=1.3)
    chk(y); save(img, 5)

# ---------- 6: dicas ----------
def s6():
    img = bg(16)
    img, d = head(img, 6, ic_check, "CHECKLIST DE DEZEMBRO", GOLD)
    y = title(d, "PREPARE *SEU JANEIRO*", hc=GOLD)
    y += 40 * S
    items = [
        ("Ache sua data", "veja o calendário no site da Sefaz do seu estado"),
        ("Reserve do 13º", "separe o IPVA antes das compras de Natal"),
        ("Some o resto", "IPTU e material escolar chegam no mesmo mês"),
        ("Não atrase", "atraso gera multa e juros sobre o imposto"),
    ]
    for t, sub in items:
        d.ellipse([P, y + 4 * S, P + 60 * S, y + 64 * S], fill=(16, 52, 40), outline=GREEN, width=3 * S)
        d.line([(P + 16 * S, y + 35 * S), (P + 27 * S, y + 46 * S), (P + 45 * S, y + 22 * S)], fill=GREEN, width=6 * S, joint="curve")
        d.text((P + 90 * S, y), t, font=mont(42, "Black"), fill=WHITE)
        d.text((P + 90 * S, y + 56 * S), sub, font=mont(30, "Medium"), fill=SOFT)
        y += 118 * S
    chk(y); save(img, 6)

# ---------- 7: fontes ----------
def s7():
    img = bg(17)
    d = ImageDraw.Draw(img)
    chrome(img, 7)
    d.text((P, 230 * S), "DE ONDE VÊM", font=anton(110), fill=WHITE)
    d.text((P, 355 * S), "OS NÚMEROS", font=anton(110), fill=ACC)
    y = 540 * S
    src = [
        ("IPVA 2027 em SP", "Sefaz-SP, via Mix Vale, Click Petróleo e Gás e Guru dos Carros"),
        ("IPVA 2027 em MS", "Detran-MS (lei de 26/11/2026) e Campo Grande News"),
        ("Valor venal no DF", "Secretaria de Economia do DF e Metrópoles (proposta)"),
        ("Simulação", "conta OVER7 com Selic de 13,75% (aprox., após IR)"),
    ]
    for t, s_ in src:
        d.rounded_rectangle([P, y + 10 * S, P + 10 * S, y + 50 * S], radius=4 * S, fill=ACC)
        d.text((P + 36 * S, y), t, font=mont(38, "Black"), fill=WHITE)
        yy = draw_rich(d, (P + 36 * S, y + 54 * S), s_, mont(30, "Medium"), CW - 40 * S, color=SOFT, lh=1.25)
        y = yy + 34 * S
    chk(y); save(img, 7)

# ---------- 8: CTA ----------
def s8():
    img = bg(18)
    img = _add(img, _blurred_circle(W / 2, 350 * S, 260, (20, 70, 160)))
    d = ImageDraw.Draw(img)
    chrome(img, 8, swipe=False)
    logo = Image.open(os.path.join(ROOT, "pipeline", "OVER7_foto_perfil.png")).convert("RGB")
    L = 300 * S
    logo = logo.resize((L, L), Image.LANCZOS)
    m = Image.new("L", (L, L), 0)
    ImageDraw.Draw(m).ellipse([0, 0, L, L], fill=255)
    lx, ly = (W - L) // 2, 200 * S
    img.paste(logo, (lx, ly), m)
    d = ImageDraw.Draw(img)
    d.ellipse([lx - 6 * S, ly - 6 * S, lx + L + 6 * S, ly + L + 6 * S], outline=ACC, width=5 * S)
    y = 570 * S
    fS = anton(130)
    tw = d.textlength("SALVA", font=fS)
    bw_ = 76 * S
    gx = (W - (bw_ + 34 * S + tw)) / 2
    ic_bookmark(d, gx + bw_ / 2, y + 100 * S, 0.9)
    d.text((gx + bw_ + 34 * S, y), "SALVA", font=fS, fill=WHITE)
    y += 165 * S
    d.text((W / 2, y), "PRA NÃO ESQUECER", font=anton(78), fill=ACC, anchor="ma")
    y += 130 * S
    draw_rich(d, (P, y), "E manda pra quem tem carro e sempre leva susto com o boleto de janeiro.", mont(40, "Medium"), CW, color=SOFT, hcolor=WHITE, align="center", lh=1.35)
    y += 150 * S
    bw, bh = 700 * S, 110 * S
    bx = (W - bw) // 2
    d.rounded_rectangle([bx, y, bx + bw, y + bh], radius=55 * S, fill=ACC)
    d.text((W / 2, y + bh / 2), "Siga @over7oficial", font=mont(46, "Black"), fill=WHITE, anchor="mm")
    chk(y + bh); save(img, 8)

for f in (s1, s2, s3, s4, s5, s6, s7, s8):
    f()
print("ok")
