# Carrossel OVER7 — "O PIB encolheu 0,4%: e o seu bolso?" (assunto do momento, 05/12/2026)
# Uso: python3 carrossel_pib.py <pasta_saida>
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

# ---------- 1: capa ----------
def s1():
    img = bg(1)
    img = _add(img, _blurred_circle(W * 0.74, 300 * S, 260, (46, 16, 30)))
    d = ImageDraw.Draw(img)
    chrome(img, 1)
    ic_chart_down(d, W * 0.74, 300 * S, 2.1)
    y = 470 * S
    d.text((P, y), "O PIB DO BRASIL", font=anton(100), fill=WHITE)
    y += 118 * S
    d.text((P, y), "ENCOLHEU", font=anton(150), fill=WHITE)
    y += 165 * S
    d.text((P, y), "−0,4%", font=anton(170), fill=RED)
    y += 240 * S
    yb = draw_rich(d, (P, y), "Primeira queda desde 2021. O que isso muda *no seu bolso* — e no seu fim de ano?", mont(42, "SemiBold"), CW - 40 * S, color=SOFT, hcolor=WHITE)
    chk(yb)
    save(img, 1)

# ---------- 2: o que aconteceu ----------
def s2():
    img = bg(2)
    img, d = head(img, 2, lambda d, x, y: ic_chart_down(d, x, y, 1.0), "O QUE ACONTECEU")
    y = draw_rich(d, (P, 470 * S), "A ECONOMIA *ANDOU PRA TRÁS*", anton(96), CW, lh=0.78)
    y += 30 * S
    y = draw_rich(d, (P, y), "De julho a setembro, o Brasil produziu *0,4% menos* que no trimestre anterior (IBGE, 02/12).", mont(40, "Medium"), CW, color=SOFT, hcolor=WHITE, lh=1.32)
    y += 26 * S
    y = box(d, y, "PIB = tudo o que o país produz: *R$ 3,5 trilhões* no trimestre. O mercado esperava −0,3%.")
    chk(y)
    save(img, 2)

# ---------- 3: onde caiu ----------
def s3():
    img = bg(3)
    img, d = head(img, 3, ic_bars, "ONDE CAIU (E ONDE SUBIU)")
    y = draw_rich(d, (P, 470 * S), "O FREIO VEIO DO *COMÉRCIO*", anton(92), CW, lh=0.78)
    y += 40 * S
    rows = [("Comércio", -1.3), ("Investimentos", -0.7), ("Serviços", -0.4), ("Consumo das famílias", -0.1), ("Agropecuária", 0.6), ("Indústria", 1.0)]
    zx = P + 600 * S  # linha do zero
    unit = 230 * S
    fL = mont(36, "Bold"); fV = mont(36, "Black")
    rh = 68 * S
    top = y
    for name, v in rows:
        c = RED if v < 0 else GREEN
        d.text((P, y + rh / 2), name, font=fL, fill=WHITE, anchor="lm")
        x0, x1 = sorted([zx, zx + v * unit / 1.3 * 1.0])
        bw = abs(v) / 1.3 * unit
        if v < 0:
            d.rounded_rectangle([zx - bw, y + 14 * S, zx, y + rh - 14 * S], radius=8 * S, fill=c)
            d.text((zx + 18 * S, y + rh / 2), f"−{abs(v):.1f}%".replace(".", ","), font=fV, fill=c, anchor="lm")
        else:
            d.rounded_rectangle([zx, y + 14 * S, zx + bw, y + rh - 14 * S], radius=8 * S, fill=c)
            d.text((zx + bw + 18 * S, y + rh / 2), f"+{v:.1f}%".replace(".", ","), font=fV, fill=c, anchor="lm")
        y += rh
    d.line([(zx, top), (zx, y)], fill=SOFT, width=3 * S)
    y += 30 * S
    y = draw_rich(d, (P, y), "Serviços (onde está o comércio) são *cerca de 70%* da economia — por isso pesaram tanto.", mont(38, "Medium"), CW, color=SOFT, hcolor=WHITE, lh=1.3)
    chk(y)
    save(img, 3)

# ---------- 4: por quê ----------
def s4():
    img = bg(4)
    img, d = head(img, 4, ic_percent, "POR QUE CAIU")
    y = draw_rich(d, (P, 470 * S), "OS *JUROS ALTOS* PESARAM", anton(96), CW, lh=0.78)
    y += 30 * S
    y = draw_rich(d, (P, y), "Com a Selic em *13,75% ao ano*, o crédito fica caro: as famílias compram menos e as empresas investem menos.", mont(40, "Medium"), CW, color=SOFT, hcolor=WHITE, lh=1.32)
    y += 26 * S
    y = box(d, y, "*Quase 30%* da renda das famílias já vai pra pagar dívidas — recorde da série do Banco Central.", color=GOLD)
    chk(y)
    save(img, 4)

# ---------- 5: curiosidade ----------
def s5():
    img = bg(5)
    img, d = head(img, 5, ic_magnifier_q, "CURIOSIDADE")
    y = draw_rich(d, (P, 470 * S), "É RECESSÃO? *AINDA NÃO*", anton(96), CW, lh=0.78)
    y += 40 * S
    cw = (CW - 30 * S) / 2
    ch = 300 * S
    cards = [("5,1%", "desemprego — igual ao menor da série histórica", ACC2), ("+1,1%", "a economia ainda é maior que há 1 ano", GREEN)]
    for i, (num, txt, c) in enumerate(cards):
        x = P + i * (cw + 30 * S)
        d.rounded_rectangle([x, y, x + cw, y + ch], radius=26 * S, fill=(13, 32, 72), outline=(40, 70, 130), width=2 * S)
        d.text((x + 34 * S, y + 22 * S), num, font=anton(110), fill=c)
        draw_rich(d, (x + 34 * S, y + 165 * S), txt, mont(30, "SemiBold"), cw - 60 * S, color=SOFT, lh=1.25)
    y += ch + 40 * S
    y = draw_rich(d, (P, y), "Recessão técnica = *2 trimestres seguidos* de queda. O próximo resultado do PIB é que vai dizer.", mont(40, "Medium"), CW, color=SOFT, hcolor=WHITE, lh=1.35)
    chk(y)
    save(img, 5)

# ---------- 6: dicas ----------
def s6():
    img = bg(6)
    img, d = head(img, 6, ic_shield, "COMO FICA PRA VOCÊ", GOLD)
    y = draw_rich(d, (P, 470 * S), "PROTEJA *SEU BOLSO*", anton(96), CW, lh=0.78, hcolor=GOLD)
    y += 40 * S
    items = [
        ("Fuja do rotativo", "crédito tende a ficar mais caro e seletivo"),
        ("13º primeiro na dívida", "quite a de juro mais alto antes de gastar"),
        ("Natal com teto", "lista, valor máximo e de preferência à vista"),
        ("Separe janeiro", "IPVA, IPTU e material escolar já vêm aí"),
    ]
    for t, sub in items:
        d.ellipse([P, y + 4 * S, P + 60 * S, y + 64 * S], fill=(16, 52, 40), outline=GREEN, width=3 * S)
        d.line([(P + 16 * S, y + 35 * S), (P + 27 * S, y + 46 * S), (P + 45 * S, y + 22 * S)], fill=GREEN, width=6 * S, joint="curve")
        d.text((P + 90 * S, y), t, font=mont(42, "Black"), fill=WHITE)
        d.text((P + 90 * S, y + 56 * S), sub, font=mont(32, "Medium"), fill=SOFT)
        y += 118 * S
    chk(y)
    save(img, 6)

# ---------- 7: fontes ----------
def s7():
    img = bg(7)
    d = ImageDraw.Draw(img)
    chrome(img, 7)
    d.text((P, 230 * S), "DE ONDE VÊM", font=anton(110), fill=WHITE)
    d.text((P, 355 * S), "OS NÚMEROS", font=anton(110), fill=ACC)
    y = 540 * S
    src = [
        ("PIB e setores", "IBGE (02/12/2026), via CNN Brasil, Gazeta do Povo e O Tempo/Folhapress"),
        ("Selic 13,75%", "Gazeta do Povo e Consumidor Moderno"),
        ("Dívidas x renda", "Banco Central, via Gazeta do Povo e Times Brasil"),
        ("Desemprego 5,1%", "IBGE, via Agência Brasil e Diário do Comércio"),
    ]
    for t, s_ in src:
        d.rounded_rectangle([P, y + 10 * S, P + 10 * S, y + 50 * S], radius=4 * S, fill=ACC)
        d.text((P + 36 * S, y), t, font=mont(38, "Black"), fill=WHITE)
        yy = draw_rich(d, (P + 36 * S, y + 54 * S), s_, mont(30, "Medium"), CW - 40 * S, color=SOFT, lh=1.25)
        y = yy + 34 * S
    chk(y)
    save(img, 7)

# ---------- 8: CTA ----------
def s8():
    img = bg(8)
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
    draw_rich(d, (P, y), "E manda pra quem vai receber o 13º e ainda não decidiu o que fazer com ele.", mont(40, "Medium"), CW, color=SOFT, hcolor=WHITE, align="center", lh=1.35)
    y += 150 * S
    bw, bh = 700 * S, 110 * S
    bx = (W - bw) // 2
    d.rounded_rectangle([bx, y, bx + bw, y + bh], radius=55 * S, fill=ACC)
    d.text((W / 2, y + bh / 2), "Siga @over7oficial", font=mont(46, "Black"), fill=WHITE, anchor="mm")
    assert y + bh < H - 160 * S
    save(img, 8)

for f in (s1, s2, s3, s4, s5, s6, s7, s8):
    f()
print("ok")
