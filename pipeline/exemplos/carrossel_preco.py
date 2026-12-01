# Carrossel OVER7 — "Pare de chutar o preço" (precificação simples em 4 passos)
# Uso: python3 carrossel_preco.py <pasta_saida>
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
TOTAL = 7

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
        end = w.endswith("*")
        if end:
            w = w[:-1]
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

# ---------- SLIDE 1: capa ----------
def slide1():
    img = background()
    img = _add(img, _blurred_circle(W * 0.72, H * 0.30, 300, (20, 70, 160)))
    d = ImageDraw.Draw(img)
    chrome(img, 1)
    # etiqueta de preço grande inclinada
    tag = Image.new("RGBA", (520 * S, 340 * S), (0, 0, 0, 0))
    td = ImageDraw.Draw(tag)
    cx, cy = 260 * S, 170 * S
    k = 2.4
    s = S * k
    td.polygon([(cx - 95 * s, cy - 55 * s), (cx + 40 * s, cy - 55 * s), (cx + 95 * s, cy), (cx + 40 * s, cy + 55 * s), (cx - 95 * s, cy + 55 * s)], fill=WHITE + (255,))
    td.ellipse([cx + 22 * s, cy - 12 * s, cx + 46 * s, cy + 12 * s], fill=BG1 + (255,))
    td.text((cx - 28 * s, cy + 3 * s), "R$ ?", font=mont(int(56 * k), "Black"), fill=BG1 + (255,), anchor="mm")
    tag = tag.rotate(-14, resample=Image.BICUBIC, expand=True)
    img.paste(tag, (int(W * 0.49), int(120 * S)), tag)
    d = ImageDraw.Draw(img)
    y = 450 * S
    d.text((P, y), "PARE DE", font=anton(150), fill=WHITE)
    y += 165 * S
    d.text((P, y), "CHUTAR O", font=anton(150), fill=WHITE)
    y += 165 * S
    d.text((P, y), "PREÇO.", font=anton(150), fill=ACC)
    y += 255 * S
    yb = draw_rich(d, (P, y), "Como precificar seu serviço em *4 passos* simples (com conta pronta)", mont(42, "SemiBold"), CW - 60 * S, color=SOFT, hcolor=ACC)
    assert yb < H - 160 * S, yb / S
    save(img, 1)

# ---------- SLIDES DE PASSO ----------
def step_slide(n, num, title, body, icon, box=None):
    img = background()
    img, d = icon_circle(img, P + 110 * S, 330 * S)
    icon(d, P + 110 * S, 330 * S)
    chrome(img, n)
    d.text((W - P, 250 * S), num, font=anton(220), fill=(22, 48, 100), anchor="ra")
    d.text((P, 500 * S), f"PASSO {num}", font=mont(32, "Black"), fill=ACC)
    y = draw_rich(d, (P, 555 * S), title, anton(96), CW, lh=1.08)
    y += 30 * S
    y = draw_rich(d, (P, y), body, mont(42, "Medium"), CW, color=SOFT, hcolor=WHITE, lh=1.35)
    if box:
        y += 40 * S
        f = mont(40, "Bold")
        lines = rich_wrap(d, box, f, CW - 80 * S)
        asc, desc = f.getmetrics()
        bh = len(lines) * int((asc + desc) * 1.3) + 70 * S
        d.rounded_rectangle([P, y, W - P, y + bh], radius=26 * S, fill=(13, 32, 72), outline=ACC, width=3 * S)
        d.rectangle([P, y + 22 * S, P + 8 * S, y + bh - 22 * S], fill=ACC)
        draw_rich(d, (P + 44 * S, y + 32 * S), box, f, CW - 80 * S, color=WHITE, hcolor=ACC2, lh=1.3)
        y += bh
    assert y < H - 160 * S, f"slide {n} estourou: {y / S}"
    save(img, n)

def slide6():
    img = background()
    img, d = icon_circle(img, P + 110 * S, 330 * S)
    ic_alert(d, P + 110 * S, 330 * S)
    chrome(img, 6)
    d.text((P, 490 * S), "CUIDADO", font=mont(32, "Black"), fill=RED)
    d.text((P, 540 * S), "3 ERROS QUE COMEM", font=anton(92), fill=WHITE)
    d.text((P, 645 * S), "SEU LUCRO", font=anton(92), fill=RED)
    items = [
        ("Cobrar só o material", "seu tempo também custa"),
        ("Esquecer taxas", "maquininha e Pix no crédito levam até 5%"),
        ("Dar desconto antes", "só negocie se o cliente pedir"),
    ]
    y = 805 * S
    for t, sub in items:
        bx = P
        d.ellipse([bx, y + 4 * S, bx + 60 * S, y + 64 * S], fill=(60, 20, 34), outline=RED, width=3 * S)
        d.line([(bx + 19 * S, y + 23 * S), (bx + 41 * S, y + 45 * S)], fill=RED, width=6 * S)
        d.line([(bx + 41 * S, y + 23 * S), (bx + 19 * S, y + 45 * S)], fill=RED, width=6 * S)
        d.text((bx + 90 * S, y), t, font=mont(44, "Black"), fill=WHITE)
        d.text((bx + 90 * S, y + 60 * S), sub, font=mont(34, "Medium"), fill=SOFT)
        y += 125 * S
    assert y < H - 160 * S
    save(img, 6)

def slide7():
    img = background()
    img = _add(img, _blurred_circle(W / 2, 350 * S, 260, (20, 70, 160)))
    d = ImageDraw.Draw(img)
    chrome(img, 7, swipe=False)
    # logo circular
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
    # bookmark + salva
    fS = anton(130)
    tw = d.textlength("SALVA", font=fS)
    bw_ = 76 * S
    gx = (W - (bw_ + 34 * S + tw)) / 2
    ic_bookmark(d, gx + bw_ / 2, y + 100 * S, 0.9)
    d.text((gx + bw_ + 34 * S, y), "SALVA", font=fS, fill=WHITE)
    y += 165 * S
    d.text((W / 2, y), "PRA NÃO ESQUECER", font=anton(78), fill=ACC, anchor="ma")
    y += 130 * S
    draw_rich(d, (P, y), "Na próxima vez que pedirem orçamento, abre esse post e faz a conta.", mont(40, "Medium"), CW, color=SOFT, hcolor=WHITE, align="center", lh=1.35)
    y += 150 * S
    bw, bh = 700 * S, 110 * S
    bx = (W - bw) // 2
    d.rounded_rectangle([bx, y, bx + bw, y + bh], radius=55 * S, fill=ACC)
    d.text((W / 2, y + bh / 2), "Siga @over7oficial", font=mont(46, "Black"), fill=WHITE, anchor="mm")
    assert y + bh < H - 160 * S
    save(img, 7)

slide1()
step_slide(2, "01", "SOME SEUS *CUSTOS*",
           "Tudo que sai do seu bolso pra entregar o serviço: material, transporte, internet, embalagem.",
           ic_receipt, box="Exemplo: *R$ 20* de custo por serviço")
step_slide(3, "02", "DÊ PREÇO PRO SEU *TEMPO*",
           "Quanto você quer ganhar no mês dividido pelas horas que vai trabalhar.",
           ic_clock, box="R$ 2.000 ÷ 80 horas = *R$ 25 por hora*")
step_slide(4, "03", "MONTE A *CONTA*",
           "Custos + (horas × valor da hora) + 20% de margem pra imprevistos e lucro.",
           ic_calc, box="R$ 20 + (2h × R$ 25) = R$ 70 → +20% = *R$ 84*")
step_slide(5, "04", "OLHE O *MERCADO*",
           "Pesquise 3 concorrentes. Muito abaixo? Você trabalha de graça. Muito acima? Mostre por que vale mais.",
           ic_search, box="Preço é *valor percebido* — não só conta")
slide6()
slide7()
print("ok")
