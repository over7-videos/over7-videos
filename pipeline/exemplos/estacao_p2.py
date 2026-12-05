import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estacao import *          # reaproveita personagens, cenário e helpers da PARTE 1
import estacao as P1

# SÉRIE "A Banquinha da Estação" — PARTE 2 (final)
# Lara desce do carro preto: passou na entrevista e virou gerente de uma rede de lojas de sapatos.
# Abre o porta-malas: 100 pares pra consertar. Seu Tonho chama os colegas da fábrica.
# 1 mês depois a banquinha vira oficina com fila na porta. Lara paga "quando deu certo".
OUT = "/home/claude/estacao2"
os.makedirs(OUT, exist_ok=True)

# ---------- timeline (vidIQ voiceover, voz Roberta) ----------
V = [0.0, 6.609, 12.173, 17.084, 21.055, 25.182, 29.780, 33.254, 38.583]
S1, S2, S3, S4, S5, S6, S7, S8 = V[1:]
VO_END = 40.31
LOGO_T = 40.25
DUR = 42.8
N = int(DUR * FPS)
TEAL = (46, 168, 156)
IMP = [(0.0, .5), (S1, .35), (S1 + 2.5, .5), (S2, .5), (S2 + 2.2, .6), (S3, .4), (S3 + 2.6, .5), (S4, .35), (S4 + 2.0, .4),
       (S5, .4), (S5 + 2.3, .4), (S6 + 1.4, .5), (S7, .3), (S7 + 2.7, .5), (S8, .3), (LOGO_T, .3)]
FLASH = [(S2, .35), (S2 + 2.2, .25), (S3 + 2.6, .3), (S6 + 1.4, .3), (S7, .2)]

WORKERS = [
    dict(top=TEAL, pants=(60, 60, 84), skin=(206, 152, 112), hair=(30, 24, 24), style="old", cap=(214, 140, 44), shoe=INK, apron=(150, 98, 62)),
    dict(top=(244, 186, 64), pants=(74, 58, 96), skin=(118, 78, 54), hair=(30, 20, 20), style="curly", shoe=INK, apron=(150, 98, 62)),
    dict(top=(156, 116, 206), pants=(48, 50, 70), skin=(250, 214, 182), hair=(60, 40, 30), style="old", cap=(40, 96, 84), shoe=INK, apron=(150, 98, 62)),
]

# ---------- props ----------
def ex_badge(lift=1.0):
    def ex(d, P, hpos):
        S = P(1, 0)[0] - P(0, 0)[0]
        hx, hy = hpos[1]
        x0, y0, x1, y1 = hx - 70, hy - 118, hx + 70, hy - 14
        d.line([P(hx, hy - 14), P(hx, hy)], fill=INK, width=int(6 * S))
        d.rounded_rectangle((P(x0, y0)[0], P(0, y0)[1], P(x1, 0)[0], P(0, y1)[1]), int(12 * S), fill=WHITE, outline=INK, width=int(5 * S))
        d.rounded_rectangle((P(x0, y0)[0], P(0, y0)[1], P(x1, 0)[0], P(0, y0 + 30)[1]), int(12 * S), fill=CHERRY, outline=INK, width=int(5 * S))
        d.ellipse((P(x0 + 14, y0 + 42)[0], P(0, y0 + 42)[1], P(x0 + 50, 0)[0], P(0, y0 + 80)[1]), fill=LARA["skin"], outline=INK, width=int(3 * S))
        d.text(P((x0 + x1) / 2 + 18, y0 + 62), "GERENTE", font=F(int(19 * S)), fill=INK, anchor="mm")
    return ex

def badge_img():
    S = 2; w, h = 190, 140
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((4 * S, 4 * S, (w - 4) * S, (h - 4) * S), 14 * S, fill=WHITE, outline=INK, width=6 * S)
    d.rounded_rectangle((4 * S, 4 * S, (w - 4) * S, 42 * S), 14 * S, fill=CHERRY, outline=INK, width=6 * S)
    d.ellipse((18 * S, 54 * S, 62 * S, 100 * S), fill=LARA["skin"], outline=INK, width=4 * S)
    d.chord((14 * S, 46 * S, 66 * S, 90 * S), 180, 360, fill=LARA["hair"])
    d.text((122 * S, 78 * S), "GERENTE", font=F(int(26 * S)), fill=INK, anchor="mm")
    d.rounded_rectangle((76 * S, 102 * S, 170 * S, 112 * S), 4 * S, fill=(200, 200, 210))
    return im.resize((w, h), Image.LANCZOS)
BADGE = badge_img()

def box_img():
    im = Image.new("RGBA", (110, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 14, 108, 62), 6, fill=CREAM, outline=INK, width=5)
    d.rounded_rectangle((0, 2, 110, 24), 6, fill=CHERRY, outline=INK, width=5)
    d.polygon([(30, 50), (40, 36), (54, 40), (78, 46), (80, 54), (30, 54)], fill=CHERRY, outline=INK)
    return im
BOX = box_img()
PILE = []
for r, n in enumerate([5, 4, 3, 2, 1]):
    for k in range(n):
        PILE.append((k - (n - 1) / 2, r))

def draw_pile(L, cx, base, count, t_in=None):
    for i, (k, r) in enumerate(PILE[:count]):
        x = cx + k * 104; y = base - 30 - r * 54
        put(L, BOX, x, y)

def envelope(label="PAGO!", col=EMER):
    env = rrect(200, 130, 14, CREAM + (255,), INK, 6); de = ImageDraw.Draw(env)
    de.line([(6, 8), (100, 74), (194, 8)], fill=INK, width=6)
    lab = T(label, 30, col, "Black", 0); env.alpha_composite(lab, (100 - lab.width // 2, 82))
    return env
ENV = envelope()

# ---------- oficina (banquinha crescida) ----------
OF_X0, OF_X1 = 40, 680
def counter_img():
    S = 2; w, h = OF_X1 - OF_X0, 250
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def RR(x0, y0, x1, y1, r, **k): d.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), r * S, **k)
    RR(0, 0, w, h, 14, fill=INK); RR(7, 7, w - 7, h - 7, 10, fill=(204, 128, 74))
    for y in range(40, h - 20, 46):
        d.line((14 * S, y * S, (w - 14) * S, y * S), fill=(176, 104, 58), width=int(5 * S))
    RR(-12, -10, w + 12, 26, 10, fill=INK); RR(-6, -4, w + 6, 20, 8, fill=(226, 160, 96))
    for cx in (w * 0.25, w * 0.75):
        RR(cx - 70, 70, cx + 70, 170, 18, fill=INK); RR(cx - 63, 77, cx + 63, 163, 14, fill=CREAM)
        shoe = [(cx - 48, 140), (cx - 30, 108), (cx - 8, 116), (cx + 20, 130), (cx + 48, 134), (cx + 50, 148), (cx - 48, 148)]
        d.polygon([(x * S, y * S) for x, y in shoe], fill=CHERRY, outline=INK, width=int(4 * S))
    return im.resize((w, h), Image.LANCZOS)
COUNTER = counter_img()

def big_awning():
    S = 2; w, h = OF_X1 - OF_X0 + 40, 330
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x in (30, w // 2, w - 30):
        d.rectangle(((x - 8) * S, 70 * S, (x + 8) * S, h * S), fill=INK)
        d.rectangle(((x - 4) * S, 74 * S, (x + 4) * S, h * S), fill=(120, 80, 60))
    d.rounded_rectangle((0, 0, w * S, 92 * S), 14 * S, fill=INK)
    n = 12; sw = (w - 12) / n
    for k in range(n):
        col = GOLD if k % 2 == 0 else CREAM
        d.rectangle(((6 + k * sw) * S, 6 * S, (6 + (k + 1) * sw) * S, 70 * S), fill=col)
        d.chord(((6 + k * sw) * S, 48 * S, (6 + (k + 1) * sw) * S, 92 * S), 0, 180, fill=col, outline=INK, width=int(4 * S))
    return im.resize((w, h), Image.LANCZOS)
BIGAWN = big_awning()
def of_sign():
    p = T("OFICINA DO TONHO", 50, CREAM, "Black", 0)
    im = Image.new("RGBA", (p.width + 70, p.height + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), 16, fill=EMER, outline=INK, width=7)
    im.alpha_composite(p, (35, 20)); return im
OFSIGN = of_sign()
OF_CX = (OF_X0 + OF_X1) / 2
OF_POS = [130, 290, 450]      # workers
TONHO_OF = 590

def draw_oficina(L, t, tonho_spr, hammering=True, sign_pop=1.0):
    put(L, BIGAWN, OF_CX, GROUND - 40 - 240 - BIGAWN.height / 2 + 20)
    for k, cfg in enumerate(WORKERS):
        lt = t * 9 + k * 1.7
        if hammering:
            hm = -60 + 80 * abs(math.sin(lt))
            spr = sprite(cfg, hip=(200, 352), hands=[(160, 280), (300, 215 - 45 * abs(math.sin(lt)))], extra=ex_shoe(heel=True, hammer=hm), expr="determined", lookdown=1.0, look=0.6, scale=0.98)
        else:
            spr = sprite(cfg, hip=(200, 352), hands=[(130, 160 + 18 * math.sin(t * 14 + k)), (250, 420)], expr="laugh", scale=0.98)
        place(L, spr, OF_POS[k], GROUND - 40, shadow_a=0)
    place(L, tonho_spr, TONHO_OF, GROUND - 40, shadow_a=0)
    put(L, COUNTER, OF_CX, GROUND - 40 - COUNTER.height / 2)
    put(L, OFSIGN, OF_CX, GROUND - 40 - 240 - BIGAWN.height + 40, eback(sign_pop), clamp(sign_pop * 3))
    if hammering:
        for k in range(3):
            hit = ((t * 9 + k * 1.7) / math.pi) % 1.0
            if hit < 0.15: sparks(L, OF_POS[k] + 50, GROUND - 300, hit * 2)

def queue(L, t, xs, walking=False):
    for i, x in enumerate(xs):
        cfg = PASSERS[i % 4]
        if walking:
            spr = walk(cfg, t * 8 + i, flip=True, scale=0.98, expr="smile")
        else:
            bob = 4 * math.sin(t * 3 + i)
            spr = sprite(cfg, hip=(200, 352 + bob * 0.3), hands=[(150, 420), (250, 420)], expr="smile", look=1.0, scale=0.98, flip=True, blink=((t + i * 0.7) % 3.1) < 0.12)
        place(L, spr, x, GROUND + 22 + (i % 2) * 18, shadow_a=50, sw=80)

# ---------- scenes ----------
def sepia(img, amt=0.75):
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    g = a.mean(axis=2, keepdims=True)
    tint = g * np.array([1.08, 0.92, 0.72]) + np.array([18, 10, 0])
    out = a * (1 - amt) + tint * amt
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")

def scene_recap(t, fi, Lt):
    bg = background(t, fi, m=1.08, train_x=-330, clock_h=18.65)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fixing = t < 3.6
    if fixing:
        hm = -60 + 80 * abs(math.sin(t * 9))
        tspr = tonho_behind(t, expr="determined", hands=[(160, 280), (300, 215 - 45 * abs(math.sin(t * 9)))], extra=ex_shoe(heel=t > 2.6, hammer=hm), lookdown=1.0, look=0.6)
    else:
        tspr = tonho_behind(t, expr="smile", hands=[(260, 200), (250, 420)], extra=ex_shoe(heel=True), look=1.0)
    draw_stand(L, tspr, 1, 1, 1, t)
    if fixing:
        hit = (t * 9 / math.pi) % 1.0
        if hit < 0.15: sparks(L, STAND_X + 40, GROUND - 300, hit * 2)
    if t < 4.4:
        place(L, sprite(LARA, hip=(200, 352), hands=[(150, 420), (250, 420)], expr="worried", look=1.0, scale=1.15, flip=True, blink=(1.0 < t < 1.12)), 640, GROUND + 10, shadow_a=60, sw=90)
    else:
        q = t - 4.4
        x = lerp(640, 1300, eio(prog(q, 0.3, 1.6)))
        if q < 0.3:
            place(L, sprite(LARA, hip=(200, 352), hands=[(150, 420), (120, 150 + 20 * math.sin(t * 16))], expr="laugh", scale=1.15, flip=True), x, GROUND + 10, shadow_a=60, sw=90)
        else:
            place(L, walk(LARA, t * 11, stride=44, lift=30, lean=14, run=True, expr="laugh", scale=1.15), x, GROUND + 10, shadow_a=60, sw=90)
    bg.alpha_composite(L)
    bg = cam(bg, 0.97 - 0.03 * eo(t / S1), 500)
    bg = sepia(bg, 0.7)
    # film frame / vignette for flashback
    d = ImageDraw.Draw(bg, "RGBA")
    for k in range(3):
        d.rounded_rectangle((30 + k * 6, 250 + k * 6, W - 30 - k * 6, H - 380 - k * 6), 40, outline=(255, 240, 210, 120 - k * 35), width=4)
    put(Lt, pill("PARTE 2", CHERRY, WHITE, 76), W / 2, 380, 1.0 if t < 0.05 else 1.0 + 0.04 * math.sin(t * 6), 1, rot=-3)
    items = [(-0.5, 2.7, "NA PARTE 1...", 120, GOLD), (2.7, 4.7, "CONSERTOU O SALTO", 96, WHITE), (4.7, S1, "E NÃO COBROU NADA.", 92, GOLD)]
    titles(Lt, items, t, y=530)
    return bg

def car_parked(L, door=1.0, x=900):
    L.alpha_composite(CARSH, (int(x - 340), GROUND + 98))
    put(L, car_img(door), x, GROUND + 5, 1.0, 1.0)

def scene_door(t, fi, Lt):
    lt = t - S1
    bg = background(t, fi, m=2.0, clock_h=8.1)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tspr = tonho_behind(t, expr="smile" if lt < 1.2 else "shock", look=1.0, blink=(0.5 < lt < 0.62))
    draw_stand(L, tspr, 1, 1, 1, t)
    door = eio(prog(lt, 0.4, 0.5))
    car_parked(L, door)
    if lt > 0.8:
        q = lt - 0.8
        x = lerp(940, 600, eio(prog(q, 0.1, 1.5)))
        if q < 1.6:
            spr = walk(LARA, t * 7, stride=30, lift=18, lean=4, expr="smile", scale=1.15, flip=True)
        else:
            spr = sprite(LARA, hip=(200, 352), hands=[(150, 420), (250, 420)], expr="smile", look=1.0, scale=1.15, flip=True, blink=(4.0 < lt < 4.12))
        place(L, spr, x, GROUND + 10, shadow_a=60, sw=90)
        car_front = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bg.alpha_composite(L)
    bg = cam(bg, 1.0 + 0.2 * eio(prog(lt, 2.2, 3.2)), lerp(560, 470, eio(prog(lt, 2.2, 3.2))))
    if lt < 2.5:
        put(Lt, pill("NO DIA SEGUINTE", CREAM, INK, 80), W / 2, 400, eback(prog(lt, 0, .35)), eo(prog(lt, 0, .1)) * (1 - prog(lt, 2.35, .15)), rot=-2)
        im = T("UM CARRO PRETO...", 100, WHITE, "Black", 11)
        put(Lt, im, W / 2, 530, 1.3 - .3 * eo(prog(lt, 0.9, .2)), eo(prog(lt, 0.9, .12)) * (1 - prog(lt, 2.35, .15)))
    else:
        q = lt - 2.5
        b = bubble(["O SENHOR NÃO FAZ", "IDEIA DE QUEM", "EU SOU."], w=860, size=70, tail="right")
        put(Lt, b, W / 2, 500, eback(prog(q, 0, .3)), eo(prog(q, 0, .1)))
    return bg

CONF = [dict(x=random.uniform(80, W - 80), v=random.uniform(380, 620), w=random.uniform(-6, 6), c=random.choice([CHERRY, GOLD, EMER, CREAM, COBALT]), ph=random.uniform(0, 6)) for _ in range(70)]
def confetti(L, dt, y0=250):
    if dt < 0: return
    d = ImageDraw.Draw(L, "RGBA")
    for p in CONF:
        y = y0 - 200 + p["v"] * dt
        if y > GROUND + 60: continue
        x = p["x"] + 40 * math.sin(dt * 3 + p["ph"])
        a = p["ph"] + dt * p["w"]
        dx, dy = 14 * math.cos(a), 7 * math.sin(a)
        d.polygon([(x - dx, y - dy), (x + dy, y - dx * 0.3), (x + dx, y + dy), (x - dy, y + dx * 0.3)], fill=p["c"] + (230,))

def scene_badge(t, fi, Lt):
    lt = t - S2
    bg = background(t, fi, m=2.0, clock_h=8.15)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tspr = tonho_behind(t, expr="shock" if lt < 2.2 else "laugh", look=1.0, hands=[(110, 260), (280, 420)] if lt < 2.2 else [(90, 180 + 14 * math.sin(t * 15)), (330, 180 + 14 * math.sin(t * 15 + 2))])
    draw_stand(L, tspr, 1, 1, 1, t)
    car_parked(L, 1.0)
    up = eback(prog(lt, 0.1, 0.45))
    hy = lerp(400, 170, up)
    hip_y = 352 - 8 * abs(math.sin(t * 8)) * (lt < 2.4)
    spr = sprite(LARA, hip=(200, hip_y), hands=[(150, 420), (250, hy)], expr="laugh" if lt > 0.4 else "smile", look=1.0, scale=1.15, flip=True)
    place(L, spr, 600, GROUND + 10, shadow_a=60, sw=90)
    # crachá desenhado fora do sprite (não espelha o texto)
    bx = 600 + (CW * 1.15 - (30 + 250) * 1.15) - (CW * 1.15 - 230 * 1.15)
    by = GROUND + 10 + (hy - GL) * 1.15
    put(L, BADGE, bx, by - 70, 1.0, 1.0, rot=4 * math.sin(t * 5))
    confetti(L, lt - 2.2)
    bg.alpha_composite(L)
    bg = cam(bg, 1.2 - 0.12 * eio(prog(lt, 0, 1.0)) + 0.06 * eio(prog(lt, 2.2, 2.5)), 470)
    titles(Lt, [(S2 + 0.05, S2 + 2.2, "PASSOU NA ENTREVISTA!", 90, WHITE)], t, y=470)
    if lt >= 2.2:
        q = lt - 2.2
        im = T("VIROU GERENTE", 116, GOLD, "Black", 12)
        put(Lt, glow(im, CHERRY, 24), W / 2, 460, 1, .55 * eo(prog(q, .1, .2)))
        put(Lt, im, W / 2, 460, 1.4 - .4 * eo(prog(q, 0, .2)), eo(prog(q, 0, .1)), rot=-3)
        put(Lt, pill("REDE DE LOJAS DE SAPATOS", COBALT, WHITE, 50), W / 2, 590, eback(prog(q, .5, .3)), eo(prog(q, .5, .1)), rot=2)
    return bg

PILE_X = 600
def scene_trunk(t, fi, Lt):
    lt = t - S3
    bg = background(t, fi, m=2.0, clock_h=8.2)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tspr = tonho_behind(t, expr="shock", look=1.0, hands=[(110, 250), (300, 250)] if lt > 2.6 else None)
    draw_stand(L, tspr, 1, 1, 1, t)
    car_parked(L, 1.0)
    cnt = int(clamp(prog(lt, 0.3, 2.3)) * len(PILE))
    draw_pile(L, PILE_X, GROUND + 40, cnt)
    # box in flight
    if cnt < len(PILE) and lt > 0.3:
        frac = (prog(lt, 0.3, 2.3) * len(PILE)) % 1.0
        k, r = PILE[cnt]
        tx, ty = PILE_X + k * 104, GROUND + 10 - r * 54
        sx, sy = 640, GROUND - 40
        put(L, BOX, lerp(sx, tx, frac), lerp(sy, ty, frac) - 180 * math.sin(frac * math.pi), 1.0, 1.0, rot=lerp(30, 0, frac))
    if lt > 2.3: sparks(L, PILE_X, GROUND - 250, lt - 2.3)
    place(L, sprite(LARA, hip=(200, 352), hands=[(150, 420), (90, 300)], expr="smile", look=-0.5, scale=1.15, flip=True), 1000, GROUND + 30, shadow_a=60, sw=90)
    bg.alpha_composite(L)
    bg = cam(bg, 1.02 + 0.05 * lt / 4, 620)
    n = int(clamp(prog(lt, 0.3, 2.3)) * 100)
    p = pill(f"{n} PARES", CHERRY if n == 100 else CREAM, WHITE if n == 100 else INK, 104)
    put(Lt, p, W / 2, 440, (eback(prog(lt, 0, .3))) * (1 + (0.12 * math.exp(-(lt - 2.3) * 6) if lt > 2.3 else 0)), eo(prog(lt, 0, .1)), rot=-3)
    im = T("PRA CONSERTAR!", 96, WHITE, "Black", 10)
    put(Lt, im, W / 2, 580, 1.3 - .3 * eo(prog(lt, 2.4, .2)), eo(prog(lt, 2.4, .12)))
    return bg

def scene_call(t, fi, Lt):
    lt = t - S4
    bg = background(t, fi, m=2.0, clock_h=8.3)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    calling = lt > 1.6
    hands = [(60, 150 + 22 * math.sin(t * 13)), (250, 420)] if calling else [(130, 300), (300, 300)]
    tspr = tonho_behind(t, expr="determined" if not calling else "laugh", look=1.0, hands=hands)
    draw_stand(L, tspr, 1, 1, 1, t)
    if lt < 1.4:
        cx = lerp(900, 1700, eio(prog(lt, 0.2, 1.2)))
        car_parked(L, 0.0, cx)
    stops = [700, 850, 1000]
    for k, cfg in enumerate(WORKERS):
        q = lt - 1.9 - k * 0.3
        if q < 0: continue
        p = eo(prog(q, 0, 1.3))
        x = lerp(1250 + k * 80, stops[k], p)
        if p < 0.98:
            spr = walk(cfg, t * 9 + k, flip=True, scale=1.0, expr="smile", run=False)
        else:
            spr = sprite(cfg, hip=(200, 352), hands=[(150, 420), (120, 170 + 16 * math.sin(t * 14 + k))], expr="laugh", look=-1.0, scale=1.0, flip=True)
        place(L, spr, x, GROUND + 30 + (k % 2) * 20, shadow_a=60, sw=80)
    draw_pile(L, PILE_X - 60, GROUND + 40, len(PILE))
    bg.alpha_composite(L)
    bg = cam(bg, 1.0 + 0.04 * lt / 4, 560 if lt < 1.8 else lerp(560, 640, eio(prog(lt, 1.8, 1.2))))
    titles(Lt, [(S4 + 0.05, S4 + 1.9, "NÃO PENSOU DUAS VEZES.", 84, WHITE)], t, y=480)
    if lt >= 1.9:
        q = lt - 1.9
        put(Lt, T("CHAMOU OS COLEGAS", 96, WHITE, "Black", 10), W / 2, 450, 1.3 - .3 * eo(prog(q, 0, .2)), eo(prog(q, 0, .12)))
        put(Lt, pill("DA FÁBRICA", COBALT, WHITE, 70), W / 2, 580, eback(prog(q, .25, .3)), eo(prog(q, .25, .1)), rot=-2)
    return bg

def scene_month(t, fi, Lt):
    lt = t - S5
    bg = background(t, fi, m=0.1, clock_h=16.2)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tspr = sprite(TONHO, hip=(200, 352), hands=[(140, 300), (300, 300)], expr="laugh", look=1.0, scale=1.05)
    draw_oficina(L, t, tspr, True, prog(lt, 0.3, .4))
    shift = 120 * (1 - eo(prog(lt, 0, 2.0)))
    queue(L, t, [760 + shift, 870 + shift, 980 + shift, 1090 + shift], walking=lt < 2.0)
    bg.alpha_composite(L)
    bg = zoomed(bg, 1.12 - 0.04 * eio(prog(lt, 0, 4.5)), 560, 1060)
    put(Lt, pill("1 MÊS DEPOIS", GOLD, INK, 90), W / 2, 380, eback(prog(lt, 0, .35)), eo(prog(lt, 0, .1)), rot=-3)
    titles(Lt, [(S5 + 0.6, S5 + 2.4, "VIROU OFICINA!", 112, WHITE), (S5 + 2.4, S6, "COM FILA NA PORTA", 96, GOLD)], t, y=520)
    return bg

def scene_pay(t, fi, Lt):
    lt = t - S6
    bg = background(t, fi, m=0.25, clock_h=16.6)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    got = lt > 1.75
    tspr = sprite(TONHO, hip=(200, 352), hands=[(150, 420), (260, 260)] if not got else [(130, 180), (300, 180)], expr="shock" if 1.0 < lt < 1.75 else ("laugh" if got else "smile"), look=1.0, scale=1.05,
                  blink=(0.4 < lt < 0.52))
    draw_oficina(L, t, tspr, True, 1.0)
    queue(L, t, [860, 970, 1080])
    x = lerp(1200, 760, eio(prog(lt, 0, 1.0)))
    if lt < 1.0:
        spr = walk(LARA, t * 9, stride=36, lift=22, lean=6, expr="smile", scale=1.15, flip=True)
    else:
        hy = 260 if lt < 1.8 else 420
        spr = sprite(LARA, hip=(200, 352), hands=[(150, 420), (90, hy)], expr="laugh" if got else "smile", look=1.0, scale=1.15, flip=True)
    place(L, spr, x, GROUND + 30, shadow_a=60, sw=90)
    if 1.0 < lt < 1.8:
        p = eio(prog(lt, 1.1, 0.6))
        put(L, ENV, lerp(680, TONHO_OF + 30, p), lerp(990, 960, p) - 60 * math.sin(p * math.pi), 0.55, 1.0, rot=lerp(-6, 8, p))
    if got:
        sparks(L, TONHO_OF + 30, 900, lt - 1.8)
        q = lt - 1.8
        put(L, ENV, TONHO_OF + 20, 880, 0.6 + 0.1 * eback(prog(q, 0, .3)), 1, rot=8)
    bg.alpha_composite(L)
    bg = zoomed(bg, 1.12 + 0.06 * eio(prog(lt, 0.8, 1.2)), lerp(560, 520, eio(prog(lt, 0.8, 1.2))), 985)
    titles(Lt, [(S6 + 0.05, S6 + 1.4, "E A LARA?", 120, WHITE)], t, y=440)
    if lt >= 1.4:
        q = lt - 1.4
        put(Lt, T("PAGOU O CONSERTO.", 96, WHITE, "Black", 10), W / 2, 400, 1.3 - .3 * eo(prog(q, 0, .2)), eo(prog(q, 0, .12)))
        b = pill("QUANDO DEU CERTO", EMER, WHITE, 66)
        put(Lt, b, W / 2, 515, eback(prog(q, .55, .3)), eo(prog(q, .55, .1)), rot=-2)
    return bg

GLOWP = [dict(x=random.uniform(60, W - 60), y=random.uniform(320, 1250), s=random.uniform(3, 7), ph=random.uniform(0, 6)) for _ in range(40)]
def scene_moral(t, fi, Lt):
    lt = t - S7
    bg = background(t, fi, m=0.3 + 0.35 * prog(lt, 0, 5), clock_h=17.2)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tspr = sprite(TONHO, hip=(200, 352), hands=[(110, 170 + 16 * math.sin(t * 13)), (250, 420)], expr="laugh", look=1.0, scale=1.05)
    draw_oficina(L, t, tspr, lt < 2.6, 1.0)
    place(L, sprite(LARA, hip=(200, 352), hands=[(150, 420), (90, 170 + 16 * math.sin(t * 13 + 1))], expr="laugh", look=1.0, scale=1.15, flip=True), 780, GROUND + 30, shadow_a=60, sw=90)
    if lt > 2.6:
        p = eo(prog(lt, 2.7, 1.4))
        cx = lerp(1700, 1080, p)
        L2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); car_parked(L2, 0.0, cx)
        L.alpha_composite(L2)
        place(L, sprite(LARA, hip=(200, 352), hands=[(150, 420), (90, 170 + 16 * math.sin(t * 13 + 1))], expr="laugh", look=1.0, scale=1.15, flip=True), 780, GROUND + 30, shadow_a=0, sw=90)
    d = ImageDraw.Draw(L, "RGBA")
    for g in GLOWP:
        a = int(120 + 90 * math.sin(t * 2.4 + g["ph"]))
        y = g["y"] - 20 * lt
        d.ellipse((g["x"] - g["s"], y - g["s"], g["x"] + g["s"], y + g["s"]), fill=(255, 230, 160, a))
    bg.alpha_composite(L)
    bg = zoomed(bg, 1.0 + 0.1 * eio(prog(lt, 0, 5.3)), 560, 1000)
    if lt < 2.6:
        a = 1 - prog(lt, 2.45, .15)
        t1 = T("TRABALHO BEM FEITO", 96, WHITE, "Black", 10)
        t2 = T("SEMPRE VOLTA.", 128, GOLD, "Black", 13)
        put(Lt, t1, W / 2, 450, 1.3 - .3 * eo(prog(lt, 0, .2)), eo(prog(lt, 0, .12)) * a)
        put(Lt, glow(t2, CHERRY, 24), W / 2, 590, 1, .5 * eo(prog(lt, .9, .2)) * a)
        put(Lt, t2, W / 2, 590, 1.3 - .3 * eo(prog(lt, .9, .2)), eo(prog(lt, .9, .12)) * a)
    else:
        q = lt - 2.6
        t1 = T("ÀS VEZES...", 104, WHITE, "Black", 11)
        t2 = T("DE CARRO PRETO.", 112, GOLD, "Black", 12)
        put(Lt, t1, W / 2, 450, 1.3 - .3 * eo(prog(q, 0, .2)), eo(prog(q, 0, .12)))
        put(Lt, t2, W / 2, 590, 1.3 - .3 * eo(prog(q, 1.0, .2)), eo(prog(q, 1.0, .12)), rot=-2)
    return bg

def scene_end(t, fi, Lt):
    lt = t - S8
    bg = scene_moral(S8 - 0.02, fi, Image.new("RGBA", (W, H), (0, 0, 0, 0)))
    bg = bg.filter(ImageFilter.GaussianBlur(2 + 10 * eo(prog(lt, 0, .6))))
    ov = Image.new("RGBA", (W, H), (16, 8, 26, int(170 * eo(prog(lt, 0, .5))))); bg.alpha_composite(ov)
    fade = 1 - eo(prog(t, LOGO_T - 0.25, .25))
    if fade > 0.01:
        put(Lt, pill("FIM DA SÉRIE", CHERRY, WHITE, 64), W / 2, 470, eback(prog(lt, 0, .35)), eo(prog(lt, 0, .12)) * fade, rot=-3)
        s1 = T("SEGUE PRA MAIS", 110, WHITE, "Black", 11)
        s2 = T("HISTÓRIAS", 140, GOLD, "Black", 14)
        put(Lt, s1, W / 2, 650, 1.3 - .3 * eo(prog(lt, .2, .2)), eo(prog(lt, .2, .12)) * fade)
        put(Lt, glow(s2, CHERRY, 24), W / 2, 800, 1, .5 * eo(prog(lt, .5, .2)) * fade)
        put(Lt, s2, W / 2, 800, 1.3 - .3 * eo(prog(lt, .5, .2)), eo(prog(lt, .5, .12)) * fade)
        put(Lt, BELL, W / 2, 990, eback(prog(lt, .8, .3)), eo(prog(lt, .8, .1)) * fade, rot=14 * math.sin(t * 14) * math.exp(-max(0, lt - .8) * 1.2))
    if t >= LOGO_T:
        l2 = t - LOGO_T
        put(Lt, LOGO, W / 2, 820, 0.85 * eback(prog(l2, 0, .5)), eo(prog(l2, 0, .2)))
        h = T("@over7oficial", 64, WHITE, "ExtraBold", 8)
        put(Lt, h, W / 2, 1180, 1, eo(prog(l2, .3, .3)))
    return bg

def compose(t, fi):
    Lt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < S1: img = scene_recap(t, fi, Lt)
    elif t < S2: img = scene_door(t, fi, Lt)
    elif t < S3: img = scene_badge(t, fi, Lt)
    elif t < S4: img = scene_trunk(t, fi, Lt)
    elif t < S5: img = scene_call(t, fi, Lt)
    elif t < S6: img = scene_month(t, fi, Lt)
    elif t < S7: img = scene_pay(t, fi, Lt)
    elif t < S8: img = scene_moral(t, fi, Lt)
    else: img = scene_end(t, fi, Lt)
    img.alpha_composite(Lt)
    return img

def frame(fi):
    t = fi / FPS
    img = compose(t, fi)
    for tc, dur in ((S1, .4), (S5, .4)):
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
        if 0 <= dt < .4: fl = max(fl, s * math.exp(-dt * 12))
    if fl > .01: arr = (arr.astype(np.float32) * (1 - fl) + 255 * fl).astype(np.uint8)
    if t > DUR - 0.5: arr = (arr.astype(np.float32) * clamp((DUR - t) / 0.5)).astype(np.uint8)
    return arr

# ---------- audio: same piano/pad family of part 1, now resolving to a hopeful F major; no beat ----------
def audio(path):
    SR = 44100; NS = int(SR * DUR); A = np.zeros(NS, np.float32); R = np.random.default_rng(7)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < NS: e = min(NS, i + len(sig)); A[i:e] += g * sig[:e - i]
    def mt(m): return 440 * 2 ** ((m - 69) / 12)
    def piano(f, d=2.8, g=0.05):
        x = X(d); env = np.exp(-x * 1.8) * np.clip(x / 0.004, 0, 1)
        s = np.sin(2 * np.pi * f * x) + 0.35 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x * 3) + 0.12 * np.sin(2 * np.pi * 3 * f * x) * np.exp(-x * 5)
        return s * env * g
    def pad(fs, d, g=0.03):
        x = X(d); env = np.clip(x / 1.6, 0, 1) * np.clip((d - x) / 1.6, 0, 1)
        vib = 1 + 0.002 * np.sin(2 * np.pi * 5 * x)
        s = sum(np.sin(2 * np.pi * f * vib * x) + 0.5 * np.sin(2 * np.pi * f * 1.003 * x) + 0.3 * np.sin(2 * np.pi * f * 0.997 * x) for f in fs)
        return s * env * g
    def soft_noise(n, k=60):
        z = R.normal(0, 1, n).astype(np.float32); c = np.cumsum(np.concatenate([np.zeros(k), z])); return (c[k:] - c[:-k]) / k
    # recap in Dm (memory) -> F C Dm Bb -> F C Bb F (hopeful)
    prog_ = [[38, 50, 53, 57, 62], [34, 50, 53, 58, 62], [41, 48, 53, 57, 60], [36, 48, 52, 55, 60],
             [38, 50, 53, 57, 62], [34, 50, 53, 58, 62], [41, 48, 53, 57, 60], [36, 48, 52, 55, 60],
             [41, 48, 53, 57, 60], [34, 50, 53, 58, 62], [41, 48, 53, 57, 60], [41, 48, 53, 57, 60]]
    mel = [69, None, 72, 70, 69, None, 67, 65, 67, None, 69, 72, 74, None, 72, None]
    bar = 3.4; t0 = 0.05; i = 0
    while t0 < DUR - 0.5:
        ch = prog_[min(i, len(prog_) - 1)]
        add(pad([mt(m) for m in ch[1:4]], bar + 1.6, 0.011), t0)
        add(piano(mt(ch[0]), 3.2, 0.05), t0)
        for j, mm in enumerate(ch[1:]):
            add(piano(mt(mm), 2.6, 0.018), t0 + 0.25 + 0.18 * j)
        for k in range(4):
            mm = mel[(i * 4 + k) % len(mel)]
            if mm and i >= 2: add(piano(mt(mm + 12), 1.8, 0.022), t0 + k * bar / 4 + 0.05)
        t0 += bar; i += 1
    A += soft_noise(NS, 300) * 0.016
    def chime(f, d=1.2, g=0.05): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2.01 * f * x)) * np.exp(-x * 3.5) * g
    def whoosh(d, g):
        n = soft_noise(int(d * SR), 90); x = X(d)[:len(n)]; return n * (x / d) ** 2 * g
    def thud(g=0.12, f0=90):
        x = X(0.4); return np.sin(2 * np.pi * (f0 - 40 * x) * x) * np.exp(-x * 12) * g
    def pop(f=700, g=0.05): x = X(0.12); return np.sin(2 * np.pi * (f + 900 * x) * x) * np.exp(-x * 30) * g
    def tick(g=0.03): x = X(0.05); return np.sin(2 * np.pi * 2400 * x) * np.exp(-x * 120) * g
    def rumble(d, g):
        n = soft_noise(int(d * SR), 400); x = X(d)[:len(n)]; return n * np.sin(np.pi * x / d) * g
    add(chime(660, 1.6, 0.03), 0.05)
    for j in range(int(3.6 * 9 / math.pi)): add(thud(0.035, 220), (j + 0.05) * math.pi / 9)
    add(whoosh(0.4, 0.15), S1 - 0.35); add(thud(0.06, 120), S1 + 0.45)
    add(chime(587, 1.6, 0.03), S1 + 2.5)
    add(chime(1318, 1.4, 0.04), S2 + 2.2); add(chime(1568, 1.4, 0.03), S2 + 2.35)
    for j in range(16): add(pop(700 + j * 40, 0.03), S3 + 0.3 + j * 2.0 / 14)
    add(chime(1046, 1.2, 0.035), S3 + 2.35)
    add(rumble(1.4, 0.25), S4 + 0.2)
    for k in range(3):
        for j in range(5): add(tick(0.012), S4 + 1.9 + k * 0.3 + j * 0.22)
    add(whoosh(0.4, 0.15), S5 - 0.35); add(chime(880, 1.4, 0.035), S5 + 0.3)
    for j in range(int(4.5 * 9 / math.pi)): add(tick(0.012), S5 + j * math.pi / 9)
    add(pop(1200, 0.04), S6 + 1.1); add(chime(1568, 1.4, 0.04), S6 + 1.8)
    add(chime(1046, 2.0, 0.035), S7 + 0.9); add(rumble(1.6, 0.22), S7 + 2.6)
    add(chime(698, 2.4, 0.04), S8); add(chime(880, 2.4, 0.03), S8 + 0.1)
    add(chime(2349, 0.5, 0.03), S8 + 0.8); add(chime(2349, 0.5, 0.02), S8 + 0.95)
    add(chime(1046, 1.8, 0.03), LOGO_T)
    fi_ = int(1.0 * SR); A[:fi_] *= np.linspace(0, 1, fi_)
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
