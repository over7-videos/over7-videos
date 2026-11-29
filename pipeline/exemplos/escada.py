import numpy as np, subprocess, os, math, wave, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS = 1080, 1920, 30; SS = 2; END = 33.0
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
MARF = (242, 236, 223); AZ = (42, 91, 199); AZB = (110, 150, 255); RED = (225, 50, 45); AMB = (255, 176, 60); WHITE = (238, 238, 242)
GRAYF = (128, 136, 152)
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease(p): p = clamp(p); return p * p * (3 - 2 * p)
def lerp(a, b, p): return a + (b - a) * p
def lerpc(a, b, p): return tuple(int(lerp(a[i], b[i], p)) for i in range(3))

# ---------------- world
FH = 420; NF = 10; BX0, BX1 = 140, 940
SHX0, SHX1 = 150, 290          # elevator shaft
STX0, STX1 = 600, 900          # stairs zigzag
def fy(i): return -i * FH
ROOF = fy(NF)

# protagonist path
def climb_P(t):
    if t < 8.6: return 0.0
    if t < 14.2: return 6.0 * ease((t - 8.6) / 5.6) * 0.15 + 6.0 * ((t - 8.6) / 5.6) * 0.85
    if t < 15.8: return 6.0
    if t < 20.0: return 6.0 + 4.0 * ((t - 15.8) / 4.2)
    return 10.0
def path_xy(P):
    i = int(min(P, NF - 1e-6)); f = P - i; base = fy(i)
    if f < 0.5: q = f / 0.5; return lerp(STX0, STX1, q), base - FH / 2 * q, 1
    q = (f - 0.5) / 0.5; return lerp(STX1, STX0, q), base - FH / 2 - FH / 2 * q, -1

def hero(t):
    """returns x, feet_y, pose, phase, face"""
    if t < 6.4:
        pose = "look" if t > 5.6 else "stand"
        return 470, 0, pose, 0, (1 if t > 5.6 else -1)
    if t < 8.6:
        q = (t - 6.4) / 2.2; x = lerp(470, STX0, q); return x, 0, "walk", (x - 470) / 70, 1
    if t < 20.0:
        P = climb_P(t); x, y, face = path_xy(P)
        if 14.2 <= t < 15.8: return x, y, "tired", 0, face
        return x, y, "climb", P * 9, face
    # roof
    u = t - 24.0
    if u < 1.4:
        x = lerp(610, 760, ease(u / 1.4)); return x, ROOF, "walk", (x - 610) / 70, 1
    return 760, ROOF, "victory", 0, 1

MIL = ["Primeiro post", "Zero curtidas", "Primeiro “não”", "Aprendendo", "Primeira venda", "Quase desistiu", "Continuou", "Clientes voltando", "Indicações"]

# ---------------- camera
def cam(t):
    if t < 6.4: return (380, -250, 1.75)
    if t < 8.6:
        p = ease((t - 6.4) / 2.2); return (lerp(380, 520, p), -250, 1.75)
    if t < 20.0:
        x, y, *_ = hero(t)
        z = 1.5; cx = 620
        if 13.7 <= t < 16.3:
            q = math.sin(math.pi * clamp((t - 13.7) / 2.6)); z = 1.5 + 0.45 * q; cx = lerp(620, x - 40, q)
        cy = y - 120
        if t < 9.8:
            p = ease((t - 8.6) / 1.2); return (lerp(520, cx, p), lerp(-250, cy, p), lerp(1.75, z, p))
        return (cx, cy, z)
    if t < 24.0: return (380, -250, 1.75 + 0.04 * (t - 20))
    u = t - 24.0
    return (700, ROOF - 260 - 20 * ease(u / 5), 1.5 - 0.08 * ease(u / 5))

def S(c, x, y): cx, cy, z = c; return ((x - cx) * z + W / 2, (y - cy) * z + H / 2)

# ---------------- background (sky gradient by world height)
def sky_col(wy, t):
    h = clamp(-wy / (NF * FH))          # 0 ground .. 1 roof
    dawn = clamp((t - 9) / 18)
    night = (8, 12, 26); dusk = (40, 30, 64); warm = (236, 132, 84)
    a = lerpc(night, dusk, h)
    return lerpc(a, lerpc(dusk, warm, h), dawn * h)

def draw_scene(img, c, t, lobby_mode=False):
    d = ImageDraw.Draw(img)
    cx, cy, z = c
    top = cy - H / 2 / z; bot = cy + H / 2 / z
    # sky / outside
    for sy in range(0, H, 16):
        wy = top + sy / z; d.rectangle([0, sy, W, sy + 16], fill=sky_col(wy, t) + (255,))
    # ground
    g0 = S(c, 0, 0)[1]
    if g0 < H: d.rectangle([0, g0, W, H], fill=(16, 14, 18, 255))
    # building interior per floor
    x0, _ = S(c, BX0, 0); x1, _ = S(c, BX1, 0)
    h = clamp(-cy / (NF * FH))
    wall = lerpc((20, 26, 44), (40, 34, 58), h * clamp((t - 9) / 14))
    ytop = S(c, 0, ROOF)[1]
    d.rectangle([x0, max(ytop, -10), x1, min(g0, H + 10)], fill=wall + (255,))
    for i in range(0, NF + 1):
        y = fy(i)
        if y < top - FH or y > bot + FH: continue
        sy = S(c, 0, y)[1]
        # slab
        d.rectangle([x0 - 6 * z, sy, x1 + 6 * z, sy + 16 * z], fill=(58, 66, 92, 255))
        if i == NF: continue
        ceil = S(c, 0, y - FH)[1]
        # lamp
        for lx in (420, 760):
            a = S(c, lx, y - FH + 16); d.ellipse([a[0] - 10 * z, a[1] - 4 * z, a[0] + 10 * z, a[1] + 8 * z], fill=(255, 226, 170, 255))
        # elevator doors
        e0 = S(c, SHX0 + 10, y - 230); e1 = S(c, SHX1 - 10, y)
        d.rectangle([e0[0], e0[1], e1[0], e1[1]], fill=(70, 78, 100, 255), outline=(96, 104, 128, 255), width=max(1, int(4 * z)))
        mx = (e0[0] + e1[0]) / 2; d.line([(mx, e0[1]), (mx, e1[1])], fill=(40, 46, 62, 255), width=max(1, int(3 * z)))
        disp = S(c, SHX0 + 30, y - 280); disp2 = S(c, SHX1 - 30, y - 244)
        d.rectangle([disp[0], disp[1], disp2[0], disp2[1]], fill=(12, 10, 8, 255))
        if i > 0:
            d.text((disp[0] + 8 * z, disp[1] + 4 * z), "--", font=FM(26 * z), fill=(120, 40, 30, 255))
        # stairs
        for k, (ax, ay, bx, by) in enumerate([(STX0, y, STX1, y - FH / 2), (STX1, y - FH / 2, STX0, y - FH)]):
            n = 9; pts = []
            for s in range(n):
                xa = lerp(ax, bx, s / n); xb = lerp(ax, bx, (s + 1) / n); ya = lerp(ay, by, s / n); yb = lerp(ay, by, (s + 1) / n)
                pts += [S(c, xa, ya), S(c, xa, yb)]
                pts.append(S(c, xb, yb))
            d.line(pts, fill=(120, 130, 160, 255), width=max(1, int(5 * z)))
            u0 = S(c, ax, ay + 16); u1 = S(c, bx, by + 16)
            d.polygon([pts[0], pts[-1], (u1[0], u1[1] + 10 * z), (u0[0], u0[1] + 10 * z)], fill=(36, 42, 62, 255))
        lnd = S(c, STX1 - 20, y - FH / 2); lnd2 = S(c, BX1, y - FH / 2 + 12)
        d.rectangle([lnd[0], lnd[1], lnd2[0], lnd2[1]], fill=(58, 66, 92, 255))
        # floor number on wall
        d.text(S(c, 312, y - FH + 40), f"{i:02d}" if i else "T", font=FA(46 * z), fill=(255, 255, 255, 22))
    # ground floor props
    if bot > -FH:
        # stairs door + sign
        a = S(c, 520, -230); b = S(c, 590, 0); d.rectangle([a[0], a[1], b[0], b[1]], fill=(26, 34, 30, 255), outline=(70, 90, 80, 255), width=max(1, int(4 * z)))
        sg = S(c, 506, -272); d.rounded_rectangle([sg[0], sg[1], sg[0] + 98 * z, sg[1] + 30 * z], radius=4 * z, fill=(30, 160, 90, 255))
        d.text((sg[0] + 10 * z, sg[1] + 4 * z), "ESCADA", font=FM(19 * z), fill=(255, 255, 255, 255))
        # elevator display ground floor
        disp = S(c, SHX0 + 30, -280)
        d.rectangle([disp[0], disp[1], disp[0] + 80 * z, disp[1] + 36 * z], fill=(12, 10, 8, 255))
        txt = "↑" if t < 2.6 else "--"
        if lobby_mode: txt = "--"
        d.text((disp[0] + 10 * z, disp[1] + 2 * z), txt, font=FM(28 * z), fill=AMB + (255,))
        lab = S(c, SHX0 + 6, -330); d.text(lab, "SUCESSO", font=FM(22 * z), fill=AMB + (230,))
        # button
        bt = S(c, SHX1 + 14, -130); d.ellipse([bt[0] - 9 * z, bt[1] - 9 * z, bt[0] + 9 * z, bt[1] + 9 * z], fill=(200, 200, 210, 255))
        # maintenance sign
        if t >= 2.6:
            sw = 0 if lobby_mode else math.exp(-(t - 2.6) * 1.6) * math.sin((t - 2.6) * 9) * 0.5
            px, py = (SHX0 + SHX1) / 2, -250
            if not lobby_mode and t < 2.9: py -= (1 - ease((t - 2.6) / 0.3)) * 260
            w_, h_ = 150, 74
            corners = [(-w_ / 2, 20), (w_ / 2, 20), (w_ / 2, 20 + h_), (-w_ / 2, 20 + h_)]
            rot = [(px + cx_ * math.cos(sw) - cy_ * math.sin(sw), py + cx_ * math.sin(sw) + cy_ * math.cos(sw)) for cx_, cy_ in corners]
            d.line([S(c, px, py), S(c, *rot[0])], fill=(200, 200, 200, 255), width=max(1, int(2 * z)))
            d.line([S(c, px, py), S(c, *rot[1])], fill=(200, 200, 200, 255), width=max(1, int(2 * z)))
            d.polygon([S(c, *p) for p in rot], fill=(240, 196, 40, 255))
            cxs, cys = S(c, px + 0 * math.cos(sw) - (20 + h_ / 2) * math.sin(sw), py + (20 + h_ / 2) * math.cos(sw))
            for k_, l_ in enumerate(["EM", "MANUTENÇÃO"]):
                f = FM(15 * z); tw = f.getlength(l_); d.text((cxs - tw / 2, cys - 22 * z + k_ * 20 * z), l_, font=f, fill=(20, 20, 20, 255))
        if lobby_mode:
            # cobwebs
            for (wx, wy, sx, sy) in [(SHX0 + 10, -230, 1, 1), (SHX1 - 10, -230, -1, 1)]:
                o = S(c, wx, wy)
                for k in range(5):
                    ang = math.radians(k * 22) ; L = 70 * z
                    d.line([o, (o[0] + sx * L * math.cos(ang), o[1] + sy * L * math.sin(ang))], fill=(210, 210, 220, 140), width=1)
                for r in (25, 45, 65):
                    pts = [(o[0] + sx * r * z * math.cos(math.radians(a)), o[1] + sy * r * z * math.sin(math.radians(a))) for a in range(0, 91, 22)]
                    d.line(pts, fill=(210, 210, 220, 120), width=1)
            # wall clock
            ck = S(c, 470, -330); r = 30 * z
            d.ellipse([ck[0] - r, ck[1] - r, ck[0] + r, ck[1] + r], fill=(230, 230, 230, 255), outline=(60, 60, 70, 255), width=max(1, int(3 * z)))
            for hand, L, spd in ((0, 0.5, 0.8), (1, 0.8, 9.0)):
                a_ = t * spd; d.line([ck, (ck[0] + math.sin(a_) * r * L, ck[1] - math.cos(a_) * r * L)], fill=(20, 20, 24, 255), width=max(1, int(3 * z)))
    # roof props
    if top < ROOF + 200 and t >= 23.9:
        rs = S(c, 0, ROOF)[1]
        # skyline far (behind)
        random.seed(7); xx = -20
        while xx < W:
            bw = random.randint(60, 140); bh = random.randint(40, 190)
            d.rectangle([xx, rs - bh, xx + bw, rs + 4], fill=(70, 46, 70, 255))
            for wy_ in range(int(rs - bh + 14), int(rs), 22):
                for wx_ in range(xx + 10, xx + bw - 10, 20):
                    if random.random() < 0.35: d.rectangle([wx_, wy_, wx_ + 7, wy_ + 9], fill=(255, 200, 120, 160))
            xx += bw + random.randint(4, 20)
        d.rectangle([x0 - 6 * z, rs, x1 + 6 * z, rs + 20 * z], fill=(58, 66, 92, 255))
        d.rectangle([x0, rs + 20 * z, x1, H], fill=wall + (255,))
        # stair housing on roof
        a = S(c, 560, ROOF - 210); b = S(c, 660, ROOF); d.rectangle([a[0], a[1], b[0], b[1]], fill=(50, 56, 78, 255))
        dr = S(c, 585, ROOF - 170); dr2 = S(c, 635, ROOF)
        op = clamp((t - 24.0) / 0.3)
        d.rectangle([dr[0], dr[1], dr2[0], dr2[1]], fill=lerpc((30, 34, 48), (255, 220, 160), op) + (255,))
        # railing
        for xr in range(BX0, BX1 + 1, 40):
            p = S(c, xr, ROOF); d.line([p, (p[0], p[1] - 60 * z)], fill=(90, 96, 120, 255), width=max(1, int(3 * z)))
        d.line([S(c, BX0, ROOF - 60), S(c, BX1, ROOF - 60)], fill=(90, 96, 120, 255), width=max(1, int(4 * z)))

def sun(img, c, t):
    if t < 23.9: return
    rs = S(c, 0, ROOF)[1]; u = t - 24.0
    sx, sy = S(c, 770, 0)[0], rs - 230 - 120 * ease(u / 6); r = 150
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    gd.ellipse([sx - r * 2.6, sy - r * 2.6, sx + r * 2.6, sy + r * 2.6], fill=(255, 170, 90, 90))
    g = g.filter(ImageFilter.GaussianBlur(90)); img.alpha_composite(g)
    gd = ImageDraw.Draw(img); gd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 214, 150, 255))

# ---------------- figure
def fig(d, c, x, y, pose, ph, face, col, k=0.0, hb=False):
    z = c[2] * SS
    def pt(px, py):
        a = S(c, x + face * px, y + py); return (a[0] * SS, a[1] * SS)
    w = max(2, int(8 * z))
    def L(a, b): d.line([pt(*a), pt(*b)], fill=col, width=w, joint="curve")
    def head(hx, hy, r=16):
        a = pt(hx, hy); rr = r * z; d.ellipse([a[0] - rr, a[1] - rr, a[0] + rr, a[1] + rr], fill=col)
        if hb: d.line([(a[0] - rr * 1.02, a[1] - rr * 0.3), (a[0] + rr * 1.02, a[1] - rr * 0.3)], fill=AZB + (255,), width=max(2, int(6 * z)))
    if pose in ("stand", "look", "press", "phone"):
        hip = (0, -60); sh = (2, -112); L(hip, sh); L(hip, (-14, 0)); L(hip, (14, 0))
        hx = 4 + (4 if pose == "look" else 0); hy = -134 + (6 if pose == "phone" else 0)
        head(hx + (2 if pose == "phone" else 0), hy)
        if pose == "press":
            e = 0.5 + 0.5 * math.sin(k * 14); L(sh, (26, -110)); L((26, -110), (44 + 8 * e, -128)); L(sh, (-8, -66))
        elif pose == "phone":
            L(sh, (20, -84)); L((20, -84), (24, -100)); L(sh, (-16, -84)); L((-16, -84), (20, -100))
            a = pt(18, -114); b = pt(34, -92); d.rectangle([min(a[0], b[0]), a[1], max(a[0], b[0]), b[1]], fill=(150, 190, 255, 255))
        else: L(sh, (-10, -64)); L(sh, (14, -64))
        return
    if pose in ("walk", "climb"):
        a = math.sin(ph * math.pi); lean = 8 if pose == "climb" else 3
        hip = (0, -60); sh = (lean, -112); L(hip, sh); head(lean + 6, -134)
        if pose == "climb":
            k1 = (18 + 10 * a, -34 - 14 * max(0, a)); f1 = (22 + 14 * a, -4 - 22 * max(0, a))
            k2 = (18 - 10 * a, -34 - 14 * max(0, -a)); f2 = (22 - 14 * a, -4 - 22 * max(0, -a))
        else:
            k1 = (20 * a, -30); f1 = (20 * a - 6, 0); k2 = (-20 * a, -30); f2 = (-20 * a - 6, 0)
        L(hip, k1); L(k1, f1); L(hip, k2); L(k2, f2)
        L(sh, (lean - 22 * a, -76)); L(sh, (lean + 22 * a, -76)); return
    if pose == "tired":
        hip = (0, -54); sh = (34, -96); L(hip, sh); L(hip, (18, -28)); L((18, -28), (14, 0)); L(hip, (-14, 0))
        head(52, -104); L(sh, (22, -32)); L(sh, (44, -60))
        # sweat
        for i in range(3):
            q = ((k * 1.4 + i * 0.33) % 1)
            p = pt(70 + i * 6, -116 + q * 40); r = 4 * z; d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r * 1.4], fill=(150, 200, 255, int(255 * (1 - q))))
        return
    if pose == "sit":
        hip = (0, -18); sh = (4, -70); L(hip, sh); L(hip, (30, -40)); L((30, -40), (50, 0)); head(8, -92)
        L(sh, (30, -44)); return
    if pose == "sleep":
        L((-60, -10), (0, -10)); L((0, -10), (40, -4)); L((0, -10), (40, -16)); head(-80, -14)
        for i in range(3):
            q = ((k * 0.6 + i * 0.33) % 1); a_ = pt(-90 + q * 30, -50 - q * 70)
            d.text((a_[0], a_[1]), "z", font=FA((18 + 10 * q) * z), fill=col[:3] + (int(255 * (1 - q)),))
        return
    if pose == "victory":
        hip = (0, -60); sh = (2, -112); L(hip, sh); L(hip, (-18, 0)); L(hip, (18, 0)); head(4, -136)
        r_ = ease(k); L(sh, (lerp(-10, -40, r_), lerp(-64, -176, r_))); L(sh, (lerp(14, 44, r_), lerp(-64, -176, r_))); return

CROWD = [(200, "press"), (260, "stand"), (330, "stand"), (390, "phone"), (430, "stand")]
CROWD_LOBBY = [(200, "press"), (250, "sit"), (330, "sleep"), (400, "phone"), (450, "sit")]

def bubble(img, txt, xy, alpha, sc=1.0):
    if alpha <= 0: return
    f = FI(34 * sc); tw = f.getlength(txt); pw, ph = tw + 44 * sc, 70 * sc
    x0 = clamp(xy[0] - pw / 2, 20, W - pw - 20); y0 = xy[1] - ph - 26 * sc
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph / 2, fill=(255, 255, 255, int(245 * alpha)))
    d.polygon([(xy[0] - 12 * sc, y0 + ph - 2), (xy[0] + 12 * sc, y0 + ph - 2), (xy[0], y0 + ph + 22 * sc)], fill=(255, 255, 255, int(245 * alpha)))
    d.text((x0 + 22 * sc, y0 + 14 * sc), txt, font=f, fill=(16, 16, 20, int(255 * alpha)))
    img.alpha_composite(lay)

def tc(img, txt, font, col, cy, alpha=1.0, shadow=True):
    if alpha <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); w = font.getlength(txt); x0 = (W - w) / 2
    if shadow: d.text((x0 + 3, cy + 4), txt, font=font, fill=(0, 0, 0, int(170 * alpha)))
    d.text((x0, cy), txt, font=font, fill=col + (int(255 * alpha),)); img.alpha_composite(lay)

def fit(fontf, txt, size, maxw):
    f = fontf(size)
    while f.getlength(txt) > maxw and size > 20: size -= 4; f = fontf(size)
    return f

def frame(t):
    lobby2 = 20.0 <= t < 24.0
    c = cam(t)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    draw_scene(img, c, t, lobby2)
    sun(img, c, t)
    if t >= 23.9:  # redraw roof foreground over sun
        d = ImageDraw.Draw(img); rs = S(c, 0, ROOF)[1]
    big = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
    if t < 20.0 or lobby2:
        crowd = CROWD_LOBBY if lobby2 else CROWD
        for i, (x, pose) in enumerate(crowd):
            col = (150, 156, 172, 255)
            if not lobby2 and 2.6 <= t < 6.4 and pose == "stand": pose = "look" if (int(t * 1.3 + i) % 2) else "stand"
            fig(d, c, x, 0, pose, 0, (-1 if not (lobby2 and pose in ("sit",)) else 1) if pose != "sleep" else 1, col, k=t + i)
    if not lobby2:
        hx, hy, pose, ph, face = hero(t)
        k = t if pose == "tired" else ease((t - 25.4) / 0.6) if pose == "victory" else 0
        fig(d, c, hx, hy, pose, ph, face, ((22, 16, 26) if t >= 23.9 else MARF) + (255,), k=k, hb=True)
    small = big.resize((W, H), Image.LANCZOS)
    if False:
        g = small.filter(ImageFilter.GaussianBlur(10)); img.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (W, H), (255, 220, 170)).split(), g.getchannel("A").point(lambda v: int(v * 0.5)))))
    img.alpha_composite(small)
    # milestones labels
    if 8.6 <= t < 20.0:
        P = climb_P(t)
        for i in range(1, NF):
            if P < i - 0.05: continue
            a = clamp((P - i + 0.05) / 0.25) if t < 20 else 1
            p = S(c, 312, fy(i) - FH + 110)
            f1 = FM(20 * c[2]); f2 = FI(30 * c[2])
            dd = ImageDraw.Draw(img)
            dd.text((p[0], p[1] + (1 - a) * 20), f"{i}º ANDAR", font=f1, fill=AZB + (int(255 * a),))
            dd.text((p[0], p[1] + 30 * c[2] + (1 - a) * 20), MIL[i - 1], font=f2, fill=(255, 255, 255, int(255 * a)) if i != 6 else (255, 140, 120, int(255 * a)))
    # lobby desaturate
    if lobby2:
        g = img.convert("L").convert("RGBA"); img = Image.blend(img, g, 0.65)
        img.alpha_composite(Image.new("RGBA", (W, H), (20, 14, 6, 60)))
    # ---- texts
    if t < 2.6:
        full = "TODO MUNDO QUERIA SUBIR."; n = int(len(full) * clamp(t / 1.4)); f = FA(58)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).text(((W - f.getlength(full)) / 2, 1520), full[:n], font=f, fill=WHITE + (int(255 * clamp((2.6 - t) / 0.3)),)); img.alpha_composite(lay)
    if 2.8 <= t < 6.2:
        tc(img, "O elevador do sucesso", FS(78), WHITE, 1480, clamp((t - 2.8) / 0.3) * clamp((6.2 - t) / 0.3))
        tc(img, "está em manutenção.", FS(78), AMB, 1570, clamp((t - 3.1) / 0.3) * clamp((6.2 - t) / 0.3))
    for (t0, t1, txt, wx) in [(3.5, 4.5, "Já já ele volta", 260), (4.5, 5.5, "Vou esperar o momento certo", 330), (5.5, 6.5, "Alguém tem um atalho?", 390), (6.9, 8.3, "De escada? Kkkk", 330)]:
        if t0 <= t < t1:
            a = clamp((t - t0) / 0.12) * clamp((t1 - t) / 0.2); p = S(c, wx, -165); bubble(img, txt, p, a, 1.0)
    if 8.8 <= t < 11.4:
        tc(img, "ELE FOI DE ESCADA.", FA(64), WHITE, 240, clamp((t - 8.8) / 0.3) * clamp((11.4 - t) / 0.4))
    if 14.4 <= t < 15.9:
        tc(img, "“E se eu esperasse", FS(64), WHITE, 250, clamp((t - 14.4) / 0.3) * clamp((15.9 - t) / 0.3))
        tc(img, "o elevador?”", FS(64), WHITE, 325, clamp((t - 14.6) / 0.3) * clamp((15.9 - t) / 0.3))
    if 16.2 <= t < 19.6:
        tc(img, "Um degrau por dia.", FS(78), MARF, 250, clamp((t - 16.2) / 0.3) * clamp((19.6 - t) / 0.4))
    if lobby2:
        tc(img, "ENQUANTO ISSO, NO TÉRREO…", FA(52), WHITE, 1520, clamp((t - 20.1) / 0.3) * clamp((24 - t) / 0.2))
        if 21.4 <= t < 23.6:
            p = S(c, 200, -150); bubble(img, "Alguém sabe quando volta?", p, clamp((t - 21.4) / 0.12) * clamp((23.6 - t) / 0.2), 0.95)
    if 25.8 <= t < 29.2:
        a = clamp((t - 25.8) / 0.3) * clamp((29.2 - t) / 0.4)
        tc(img, "O ELEVADOR", FA(92), WHITE, 260, a); tc(img, "NUNCA VOLTOU.", FA(92), WHITE, 370, clamp((t - 26.1) / 0.3) * clamp((29.2 - t) / 0.4))
        tc(img, "Ele chegou mesmo assim.", FS(64), (255, 230, 200), 500, clamp((t - 27.0) / 0.3) * clamp((29.2 - t) / 0.4))
    # flashes / cuts
    if 20.0 <= t < 20.12 or 24.0 <= t < 24.15:
        img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 150)))
    if t >= 29.2:
        a = clamp((t - 29.2) / 0.6)
        img.alpha_composite(Image.new("RGBA", (W, H), (6, 10, 20, int(245 * a))))
        tc(img, "Sucesso não tem elevador.", fit(FA, "Sucesso não tem elevador.", 64, 960), WHITE, 640, a, False)
        tc(img, "Só escada.", FS(120), AZB, 740, clamp((t - 29.9) / 0.4), False)
        f = FA(150); w1 = f.getlength("OVER"); w2 = f.getlength("7"); x0 = (W - w1 - w2) / 2
        a2 = clamp((t - 30.6) / 0.5)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
        dd.text((x0, 1060), "OVER", font=f, fill=MARF + (int(255 * a2),)); dd.text((x0 + w1, 1060), "7", font=f, fill=AZ + (int(255 * a2),)); img.alpha_composite(lay)
        tc(img, "@over7oficial", FI(40), GRAYF, 1290, a2, False)
    return img

VIG = None
def finalize(img):
    global VIG
    if VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); v = np.clip(1.25 - np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2), 0, 1)
        VIG = Image.fromarray((255 * (1 - v) * 0.7).astype('uint8'))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.putalpha(VIG); img.alpha_composite(lay); return img

if __name__ == "__main__":
    if os.environ.get("STILL"):
        ts = [float(x) for x in os.environ["STILL"].split(",")]
        ims = [finalize(frame(t)).convert("RGB").resize((216, 384)) for t in ts]
        cols = 8; g = Image.new("RGB", (220 * cols, 388 * ((len(ims) + cols - 1) // cols)), "white")
        for i, im in enumerate(ims): g.paste(im, ((i % cols) * 220, (i // cols) * 388))
        g.save("/tmp/escada.png"); raise SystemExit
    if os.environ.get("BIG"):
        for t in [float(x) for x in os.environ["BIG"].split(",")]: finalize(frame(t)).convert("RGB").save(f"/tmp/esc_{t}.jpg", quality=85)
        raise SystemExit
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "esc_v.tmp.mp4"], stdin=subprocess.PIPE)
    for fr in range(int(END * FPS)): p.stdin.write(finalize(frame(fr / FPS)).convert("RGB").tobytes())
    p.stdin.close(); p.wait(); os.replace("esc_v.tmp.mp4", "esc_v.mp4")
    # ---------------- audio
    SR = 44100; N = int(SR * END); A = np.zeros(N, np.float32); R = np.random.default_rng(2)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < N: e = min(N, i + len(sig)); A[i:e] += g * sig[:e - i]
    def noise(d): return R.normal(0, 1, int(d * SR)).astype(np.float32)
    def lp(sig, k=40): c_ = np.cumsum(np.concatenate([np.zeros(k), sig])); return (c_[k:] - c_[:-k]) / k
    def chime(f, d=1.2): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2.01 * f * x)) * np.exp(-x * 3) * 0.3
    def chord(fs, d, g=0.05, att=0.8):
        x = X(d); env = np.clip(x / att, 0, 1) * np.clip((d - x) / 1.0, 0, 1)
        return sum(np.sin(2 * np.pi * f * x) + 0.2 * np.sin(4 * np.pi * f * x) for f in fs) * env * g
    def step(): x = X(0.09); return lp(noise(0.09), 30) * np.exp(-x * 60) * 0.9
    def boom(d=2.0): x = X(d); return np.sin(2 * np.pi * (34 * x + 26 * (1 - np.exp(-x * 5)))) * np.exp(-x * 2.2)
    # room murmur
    add(lp(noise(8.6), 120) * 0.25, 0.0)
    add(chime(988) + chime(784) * 0.0, 0.4, 0.8); add(chime(784), 0.7, 0.8)
    for k in range(4): add(step() * 0.6, 1.0 + k * 0.4, 0.5)
    # sign drop clank + sad tone
    x = X(1.2); add(sum(np.sin(2 * np.pi * f * x) * np.exp(-x * a_) for f, a_ in [(523, 5), (1187, 8), (1733, 10)]) * 0.18, 2.75)
    add(chime(392, 1.5), 3.0, 0.6); add(chime(370, 1.8), 3.4, 0.6)
    for t0 in (3.6, 4.4, 5.2, 7.0): x = X(0.1); add(np.sin(2 * np.pi * (700 * x + 900 * x)) * np.exp(-x * 40) * 0.25, t0)
    # walk to stairs
    for k in range(5): add(step(), 6.5 + k * 0.42, 0.35)
    # climb steps (soft, irregular)
    tt = 8.7; rng = random.Random(3)
    while tt < 20.0:
        if not (14.2 <= tt < 15.8): add(step(), tt, 0.22 + rng.uniform(-0.05, 0.05))
        tt += 0.34 + rng.uniform(-0.03, 0.05)
    # music: rising chords
    prog = [(110, 164.8, 220, 261.6), (98, 146.8, 196, 246.9), (87.3, 130.8, 174.6, 220), (98, 146.8, 196, 293.7)]
    t0 = 8.6; i = 0
    while t0 < 14.2:
        add(chord([f * (1 + 0.0 * i) for f in prog[i % 4]], 2.2, 0.035 + 0.004 * i), t0); t0 += 1.4; i += 1
    # breath at pause
    for k in range(3):
        x = X(0.6); add(lp(noise(0.6), 12) * np.sin(np.pi * x / 0.6) ** 2 * 0.35, 14.3 + k * 0.5)
    t0 = 15.8; i = 0
    while t0 < 20.0:
        add(chord([f * 2 ** (2 / 12) for f in prog[i % 4]], 1.6, 0.045 + 0.006 * i), t0); t0 += 1.05; i += 1
    x = X(2.2); add(lp(noise(2.2), 6) * (x / 2.2) ** 3 * 0.25, 17.8)
    # lobby: muffled + clock ticks
    for k in range(8): x = X(0.03); add(np.sin(2 * np.pi * (2400 if k % 2 else 1800) * x) * np.exp(-x * 200) * 0.25, 20.2 + k * 0.5)
    add(chord((98, 146.8, 185), 4.0, 0.025, 0.4), 20.0)
    # roof: door + warm swell + birds
    add(boom(2.2), 24.0, 0.6)
    add(chord((130.8, 196, 261.6, 329.6, 392), 9.0, 0.05, 1.2), 24.0)
    for k in range(6):
        x = X(0.12); f0 = 2600 + 400 * (k % 3); add(np.sin(2 * np.pi * (f0 * x + 3000 * x ** 2)) * np.exp(-x * 25) * 0.06, 24.6 + k * 0.37)
    add(boom(2.5), 25.8, 0.8); add(chime(1046, 1.6), 25.8, 0.5)
    add(chime(784, 2.0), 29.9, 0.5); add(chime(1175, 2.0), 30.6, 0.4)
    fo = int(1.5 * SR); A[-fo:] *= np.linspace(1, 0, fo); A = np.tanh(A * 1.3) * 0.9
    with wave.open("esc.wav", "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((A * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "esc_v.mp4", "-i", "esc.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "OVER7_escada.tmp.mp4"], check=True)
    os.replace("OVER7_escada.tmp.mp4", "OVER7_escada.mp4")
