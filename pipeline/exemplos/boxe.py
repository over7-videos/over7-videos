import numpy as np, subprocess, os, math, wave, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS = 1080, 1920, 30; SS = 2; END = 33.5
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
_F = {}
def _f(k, path, s):
    key = (k, int(s))
    if key not in _F: _F[key] = ImageFont.truetype(path, max(1, int(s)))
    return _F[key]
FA = lambda s: _f("a", GF + "archivoblack/ArchivoBlack-Regular.ttf", s)
FS = lambda s: _f("s", GF + "crimsontext/CrimsonText-Italic.ttf", s)
FI = lambda s: _f("i", "/home/claude/over7-videos/pipeline/fonts/Inter-SemiBold.ttf", s)
FM = lambda s: _f("m", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", s)
MARF = (242, 236, 223); AZ = (42, 91, 199); AZB = (100, 150, 255); RED = (220, 50, 50); GOLD = (255, 200, 70); WHITE = (240, 240, 244)
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease(p): p = clamp(p); return p * p * (3 - 2 * p)
def lerp(a, b, p): return a + (b - a) * p
def lerpc(a, b, p): return tuple(int(lerp(a[i], b[i], p)) for i in range(3))
FL = 1300  # ring floor

KEYS = [(0, 540, 1000, 0.95), (3.4, 540, 1080, 1.05), (3.8, 540, 1120, 1.2), (5.6, 540, 1120, 1.2), (6.0, 380, 1220, 1.6), (8.6, 380, 1220, 1.6),
        (9.0, 540, 1120, 1.2), (9.9, 540, 1120, 1.2), (10.2, 380, 1230, 1.7), (12.0, 360, 1250, 1.8), (12.4, 330, 1280, 2.4), (13.4, 340, 1260, 2.4),
        (14.4, 540, 1110, 1.12), (18.8, 540, 1110, 1.12), (19.2, 600, 1120, 1.35), (21.8, 600, 1150, 1.3), (22.4, 470, 1080, 1.2), (34, 470, 1060, 1.25)]
def cam(t):
    for i in range(len(KEYS) - 1):
        t0, *a = KEYS[i]; t1, *b = KEYS[i + 1]
        if t0 <= t <= t1:
            p = ease((t - t0) / (t1 - t0)); return [lerp(a[j], b[j], p) for j in range(3)]
    return KEYS[-1][1:]
def S(c, x, y): cx, cy, z = c; return ((x - cx) * z + W / 2, (y - cy) * z + H / 2)

KD = [(5.5, 6.0, 8.6), (9.95, 10.2, 12.0), (12.0, 12.2, 14.2)]  # hit time, down from, up at
def counting(t):
    for k, (h, d0, up) in enumerate(KD):
        if d0 <= t < up: return k, int((t - d0) / ((up - d0) / ([6, 8, 9][k]))) + 1
    return None

def hero(t):
    """small guy: x, pose, k"""
    bob = 8 * math.sin(t * 9)
    if t < 3.6: return 380, "guard", bob, 0
    if t < 5.5: return 380 + 20 * math.sin(t * 3), ("duck" if 4.5 < t < 4.9 else "guard"), bob, 0
    for k, (h, d0, up) in enumerate(KD):
        if h <= t < d0 + 0.0001 or (k == 2 and 12.0 <= t < 12.2): return 380 - 60 * ease((t - h) / 0.3), "hit", 0, ease((t - h) / max(0.2, d0 - h))
        if d0 <= t < up - 0.9: return 320, "down", 0, 0
        if up - 0.9 <= t < up: return 320, "rise", 0, ease((t - (up - 0.9)) / 0.9)
    if 8.6 <= t < 9.95: return 360, "guard", bob, 0
    if 14.2 <= t < 19.4: return 390 + 50 * math.sin(t * 2.2), ("jab" if (t * 1.6) % 1 < 0.18 else "guard"), bob, 0
    if 19.4 <= t < 19.9: return 430, "punch", 0, ease((t - 19.4) / 0.25)
    if 19.9 <= t < 22.4: return 430, "guard", bob * 0.5, 0
    return 470, "victory", 0, ease((t - 22.4) / 0.4)

def giant(t):
    bob = 6 * math.sin(t * 6 + 1)
    tired = clamp((t - 14.6) / 3.5)
    if t < 3.6: return 690, "guard", bob, 0, 0
    if 19.6 <= t:
        q = clamp((t - 19.6) / 1.6); return 690, "fall", 0, ease(q) if q < 1 else 1, 1
    for (h, d0, up) in KD:
        if h - 0.35 <= t < h + 0.25: return 680, "punch", 0, ease((t - (h - 0.35)) / 0.3), tired
    if 14.2 <= t < 19.6: return 690 - 10 * math.sin(t * 1.4), ("tired" if tired > 0.5 else "guard"), bob * (1 - tired) + 4 * math.sin(t * 3), 0, tired
    return 690, "guard", bob, 0, tired

def J(pose, k):
    """joints for unit figure facing right, origin at feet center"""
    P = dict(fL=(-18, 0), fR=(20, 0), kL=(-16, -34), kR=(20, -36), hip=(0, -66), sh=(4, -118), hd=(8, -142), eL=(18, -96), hL=(34, -120), eR=(30, -100), hR=(44, -126))
    if pose == "duck": P.update(kL=(-24, -26), kR=(26, -28), hip=(0, -50), sh=(16, -92), hd=(24, -112), eL=(30, -74), hL=(44, -96), eR=(40, -76), hR=(54, -100))
    if pose in ("punch", "jab"):
        e = k if pose == "punch" else 1
        P.update(eR=(lerp(30, 56, e), lerp(-100, -116, e)), hR=(lerp(44, 92, e), lerp(-126, -120, e)), sh=(lerp(4, 12, e), -118), hd=(lerp(8, 16, e), -142))
    if pose == "hit":
        P.update(sh=(-14, -114), hd=(-26, -136), hL=(-6, -134), hR=(10, -140), eL=(4, -110), eR=(14, -112))
    if pose == "tired":
        P.update(sh=(14, -112), hd=(24, -130), eL=(20, -86), hL=(26, -60), eR=(30, -88), hR=(36, -62))
    if pose == "victory":
        e = k; P.update(eR=(lerp(30, 20, e), lerp(-100, -160, e)), hR=(lerp(44, 26, e), lerp(-126, -200, e)), eL=(-20, -92), hL=(-14, -66))
    return P

def draw_fig(d, c, ox, oy, pose, k, s, face, col, glove, rot=0.0, piv=(0, 0)):
    z = c[2]
    if pose == "down":
        pts = [(-80, -10), (0, -10)]
        def W_(x, y): a = S(c, ox + face * x * s, oy + y * s); return (a[0] * SS, a[1] * SS)
        w = int(9 * s * z * SS)
        d.line([W_(-70, -12), W_(10, -12)], fill=col, width=w); d.line([W_(10, -12), W_(50, -4)], fill=col, width=w); d.line([W_(10, -12), W_(48, -18)], fill=col, width=w)
        d.line([W_(-50, -12), W_(-40, -40)], fill=col, width=w)
        hx, hy = W_(-94, -16); r = 17 * s * z * SS; d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=col)
        gx, gy = W_(-40, -44); r2 = 13 * s * z * SS; d.ellipse([gx - r2, gy - r2, gx + r2, gy + r2], fill=glove)
        gx, gy = W_(-20, -6); d.ellipse([gx - r2, gy - r2, gx + r2, gy + r2], fill=glove)
        return
    if pose == "rise":
        q = k; P = J("guard", 0)
        P = {kk: (v[0], v[1] * lerp(0.45, 1, q) + 0) for kk, v in P.items()}
        P["kL"] = (lerp(-30, -16, q), lerp(-2, -34, q)); P["fL"] = (lerp(-60, -18, q), 0)
    else:
        P = J(pose if pose != "fall" else "hit", k)
    ca, sa = math.cos(rot), math.sin(rot)
    def T(key):
        x, y = P[key]; x -= piv[0]; y -= piv[1]; xr, yr = x * ca - y * sa, x * sa + y * ca; xr += piv[0]; yr += piv[1]
        a = S(c, ox + face * xr * s, oy + yr * s); return (a[0] * SS, a[1] * SS)
    w = int(9 * s * z * SS)
    for a, b in [("hip", "kL"), ("kL", "fL"), ("hip", "kR"), ("kR", "fR"), ("hip", "sh"), ("sh", "eL"), ("eL", "hL"), ("sh", "eR"), ("eR", "hR")]:
        d.line([T(a), T(b)], fill=col, width=w, joint="curve")
    hx, hy = T("hd"); r = 17 * s * z * SS; d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=col)
    r2 = 13 * s * z * SS
    for kk in ("hL", "hR"):
        gx, gy = T(kk); d.ellipse([gx - r2, gy - r2, gx + r2, gy + r2], fill=glove)
    # shorts
    hx, hy = T("hip"); d.rectangle([hx - 14 * s * z * SS, hy - 6 * s * z * SS, hx + 14 * s * z * SS, hy + 16 * s * z * SS], fill=glove)

def stage(t, c):
    img = Image.new("RGBA", (W, H), (8, 8, 14, 255)); d = ImageDraw.Draw(img); z = c[2]
    # crowd back (dark heads) + flashes
    rr = random.Random(2)
    for row in range(5):
        yy = 760 + row * 46
        for i in range(30):
            x = i * 40 + (row % 2) * 20 + rr.uniform(-6, 6); a = S(c, x, yy); r = 15 * z
            d.ellipse([a[0] - r, a[1] - r, a[0] + r, a[1] + r * 3], fill=(22 + row * 4, 20 + row * 4, 30 + row * 4, 255))
    fl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(fl)
    rate = 6 if t < 19.6 else (40 if t > 20.8 else 2)
    rr2 = random.Random(int(t * 12))
    for _ in range(int(rate * rr2.random() + (3 if t > 20.8 else 0))):
        x = rr2.uniform(0, 1080); y = rr2.uniform(760, 950); a = S(c, x, y); fd.ellipse([a[0] - 14, a[1] - 14, a[0] + 14, a[1] + 14], fill=(255, 255, 255, 220))
    img.alpha_composite(fl.filter(ImageFilter.GaussianBlur(6))); img.alpha_composite(fl)
    # spotlight cone
    sp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sp)
    top = S(c, 540, -300); l = S(c, 60, FL); r_ = S(c, 1020, FL)
    sd.polygon([(top[0] - 60, top[1]), (top[0] + 60, top[1]), r_, l], fill=(255, 240, 200, 26))
    img.alpha_composite(sp.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(img)
    # ring floor + apron
    a = S(c, 60, FL); b = S(c, 1020, FL + 26); d.rectangle([a[0], a[1], b[0], b[1]], fill=(70, 74, 96, 255))
    a = S(c, 60, FL + 26); b = S(c, 1020, FL + 170); d.rectangle([a[0], a[1], b[0], b[1]], fill=(26, 30, 52, 255))
    p = S(c, 540, FL + 60); f = FA(70 * z); d.text((p[0] - f.getlength("OVER7") / 2, p[1]), "OVER7", font=f, fill=(242, 236, 223, 200))
    # posts & ropes
    for x, col in ((80, RED), (1000, AZ)):
        a = S(c, x - 14, 880); b = S(c, x + 14, FL); d.rectangle([a[0], a[1], b[0], b[1]], fill=(150, 150, 160, 255))
        a = S(c, x - 18, 960); b = S(c, x + 18, 1180); d.rectangle([a[0], a[1], b[0], b[1]], fill=col + (255,))
    for y in (980, 1080, 1180):
        pts = [S(c, x, y + 10 * math.sin(math.pi * (x - 80) / 920)) for x in range(80, 1001, 40)]
        d.line(pts, fill=(235, 235, 240, 255), width=max(2, int(7 * z)))
    return img

def crowd_front(img, c, t):
    d = ImageDraw.Draw(img); z = c[2]; rr = random.Random(9)
    jump = 1.0 if t > 20.8 else 0.0
    for i in range(16):
        x = i * 74 + rr.uniform(-10, 10); y = FL + 250 + rr.uniform(0, 40) - jump * abs(math.sin(t * 7 + i)) * 40
        a = S(c, x, y); r = 44 * z
        d.ellipse([a[0] - r, a[1] - r, a[0] + r, a[1] + r], fill=(4, 4, 8, 255)); d.rectangle([a[0] - r * 1.4, a[1] + r * 0.7, a[0] + r * 1.4, a[1] + r * 5], fill=(4, 4, 8, 255))
        if jump and i % 3 == 0:
            arm = S(c, x + 30, y - 120); d.line([(a[0] + r * 0.8, a[1] + r), arm], fill=(4, 4, 8, 255), width=int(18 * z))

def bubble(img, txt, xy, alpha, sc=1.0):
    if alpha <= 0: return
    f = FI(38 * sc); tw = f.getlength(txt); pw, ph = tw + 46 * sc, 80 * sc
    x0 = clamp(xy[0] - pw / 2, 24, W - pw - 24); y0 = xy[1] - ph
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph / 2, fill=(255, 255, 255, int(240 * alpha)))
    d.text((x0 + 23 * sc, y0 + 15 * sc), txt, font=f, fill=(16, 16, 20, int(255 * alpha)))
    img.alpha_composite(lay)

def tc(img, txt, font, col, cy, alpha=1.0, glow=None):
    if alpha <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); w = font.getlength(txt)
    d.text(((W - w) / 2 + 3, cy + 5), txt, font=font, fill=(0, 0, 0, int(200 * alpha)))
    d.text(((W - w) / 2, cy), txt, font=font, fill=col + (int(255 * alpha),))
    if glow:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).text(((W - w) / 2, cy), txt, font=font, fill=glow + (int(255 * alpha),)); img.alpha_composite(g.filter(ImageFilter.GaussianBlur(16)))
    img.alpha_composite(lay)

def namecard(img, name, sub, x, y, col, alpha, align):
    if alpha <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    f1 = FA(54); f2 = FI(34); w_ = max(f1.getlength(name), f2.getlength(sub)) + 60
    x0 = x if align == "l" else x - w_
    d.rectangle([x0, y, x0 + w_, y + 140], fill=(10, 10, 16, int(230 * alpha))); d.rectangle([x0, y, x0 + 12, y + 140] if align == "l" else [x0 + w_ - 12, y, x0 + w_, y + 140], fill=col + (int(255 * alpha),))
    d.text((x0 + 32, y + 14), name, font=f1, fill=WHITE + (int(255 * alpha),)); d.text((x0 + 32, y + 86), sub, font=f2, fill=(180, 184, 196, int(255 * alpha)))
    img.alpha_composite(lay)

def frame(t):
    if 26.0 <= t < 30.0: return inter(t)
    if t >= 30.0: return endcard(t)
    c = cam(t)
    img = stage(t, c)
    big = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
    # referee during counts / victory
    cnt = counting(t)
    if cnt or t >= 22.4:
        rx = 560 if cnt else 600
        P = J("guard", 0)
        draw_fig(d, c, rx, FL, "guard", 0, 1.4, 1, (105, 108, 122, 255), (105, 108, 122, 255))
    gx, gpose, gb, gk, tired = giant(t)
    if gpose == "fall":
        draw_fig(d, c, gx, FL, "fall", 0, 2.5, -1, (165, 78, 72, 255), RED + (255,), rot=-1.45 * gk, piv=(0, 0))
    else:
        draw_fig(d, c, gx, FL + gb * 0.2, gpose, gk, 2.5, -1, (165, 78, 72, 255), RED + (255,))
    hx, hpose, hb, hk = hero(t)
    draw_fig(d, c, hx, FL + hb * 0.2, hpose, hk, 1.5, 1, (236, 232, 224, 255), AZB + (255,))
    img.alpha_composite(big.resize((W, H), Image.LANCZOS))
    # sweat on giant
    if tired > 0.3 and gpose != "fall":
        dd = ImageDraw.Draw(img)
        for i in range(4):
            q = (t * 1.3 + i * 0.25) % 1; p = S(c, gx - 30 + i * 24, FL - 340 + q * 120); r = 7 * c[2]
            dd.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r * 1.5], fill=(150, 200, 255, int(255 * (1 - q))))
    crowd_front(img, c, t)
    # hit flashes
    for (h, d0, up) in KD + [(19.55, 0, 0)]:
        if 0 <= t - h < 0.1: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 150)))
    if 21.2 <= t < 21.35: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 200)))
    # vignette darker on 3rd count
    if 12.2 <= t < 14.2:
        k = clamp((t - 12.2) / 0.4) * clamp((14.2 - t) / 0.3)
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(140 * k))))
    # ---- overlays
    if t < 3.6:
        a = clamp((t - 0.2) / 0.3) * clamp((3.6 - t) / 0.3)
        namecard(img, "O FAVORITO", "34 vitórias · 0 derrotas", W - 40, 300, RED, a, "r")
        namecard(img, "EU", "0 vitórias · ninguém apostou", 40, 470, AZB, clamp((t - 0.7) / 0.3) * clamp((3.6 - t) / 0.3), "l")
        # odds bar
        b = clamp((t - 1.2) / 0.6) * clamp((3.6 - t) / 0.3)
        if b > 0:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
            dl.text((60, 660), "APOSTAS", font=FM(30), fill=(200, 200, 210, int(255 * b)))
            dl.rectangle([60, 710, 60 + 960 * 0.99, 760], fill=RED + (int(255 * b),)); dl.rectangle([60 + 960 * 0.99, 710, 1020, 760], fill=AZB + (int(255 * b),))
            dl.text((80, 712), "99%", font=FA(38), fill=(255, 255, 255, int(255 * b))); dl.text((940, 770), "1%", font=FA(38), fill=AZB + (int(255 * b),))
            img.alpha_composite(lay)
        tc(img, "Eu não tinha", FA(84), WHITE, 1520, clamp((t - 1.6) / 0.3) * clamp((3.6 - t) / 0.3))
        tc(img, "a menor chance.", FA(84), WHITE, 1630, clamp((t - 1.9) / 0.3) * clamp((3.6 - t) / 0.3))
    if 3.6 <= t < 4.4: tc(img, "ROUND 1", FA(110), GOLD, 360, clamp((t - 3.6) / 0.15) * clamp((4.4 - t) / 0.2))
    if cnt:
        k, n = cnt
        tc(img, str(n), FA(260), (255, 255, 255) if k < 2 else RED, 300, 1.0)
        if k == 0 and 6.6 <= t < 8.0: bubble(img, "Acabou!", (240, 1500), 1.0)
        if k == 1 and 10.8 <= t < 11.8: bubble(img, "Fica no chão!", (820, 1520), 1.0)
        if k == 2:
            tc(img, "Levanta.", FS(110), WHITE, 1500, clamp((t - 12.9) / 0.4), glow=AZB)
    if 14.4 <= t < 19.2:
        rnd = [3, 5, 8, 10, 12][min(4, int((t - 14.4) / 0.96))]
        tc(img, f"ROUND {rnd}", FA(100), GOLD, 300, 1.0)
        tc(img, "Ele batia mais forte.", FS(76), WHITE, 1490, clamp((t - 14.8) / 0.4) * clamp((19.2 - t) / 0.3))
        tc(img, "Eu levantava mais vezes.", FS(76), AZB, 1580, clamp((t - 16.0) / 0.4) * clamp((19.2 - t) / 0.3))
    if 22.4 <= t < 26.0:
        a = clamp((t - 22.6) / 0.3)
        tc(img, "MAS EU", FA(130), WHITE, 300, a, glow=GOLD); tc(img, "VENCI.", FA(170), GOLD, 440, clamp((t - 22.9) / 0.3), glow=GOLD)
        # confetti
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay); rr = random.Random(1)
        for i in range(120):
            x = rr.uniform(0, W); sp = rr.uniform(300, 700); y = (rr.uniform(-H, 0) + (t - 22.4) * sp); col = rr.choice([GOLD, AZB, WHITE, RED])
            if y > -20: dl.rectangle([x, y, x + 12, y + 20], fill=col + (230,))
        img.alpha_composite(lay)
    return img

def inter(t):
    u = t - 26.0
    img = Image.new("RGBA", (W, H), (6, 6, 10, 255))
    tc(img, "Eu sempre venço.", FA(96), WHITE, 720, clamp(u / 0.3))
    tc(img, "Porque eu nunca", FS(92), AZB, 900, clamp((u - 1.2) / 0.4))
    tc(img, "fico no chão.", FS(92), AZB, 1000, clamp((u - 1.6) / 0.4))
    return img

def endcard(t):
    u = t - 30.0
    img = Image.new("RGBA", (W, H), (10, 12, 22, 255))
    a = clamp(u / 0.5); f = FA(150); w1 = f.getlength("OVER"); w2 = f.getlength("7"); x0 = (W - w1 - w2) / 2
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
    dd.text((x0, 780), "OVER", font=f, fill=MARF + (int(255 * a),)); dd.text((x0 + w1, 780), "7", font=f, fill=AZ + (int(255 * a),)); img.alpha_composite(lay)
    tc(img, "Levanta. De novo.", FS(70), MARF, 1010, clamp((u - 0.5) / 0.5))
    tc(img, "@over7oficial", FI(40), (140, 150, 170), 1120, clamp((u - 0.9) / 0.5))
    return img

if __name__ == "__main__":
    if os.environ.get("STILL"):
        ts = [float(x) for x in os.environ["STILL"].split(",")]
        ims = [frame(t).convert("RGB").resize((216, 384)) for t in ts]
        cols = 8; g = Image.new("RGB", (220 * cols, 388 * ((len(ims) + cols - 1) // cols)), "white")
        for i, im in enumerate(ims): g.paste(im, ((i % cols) * 220, (i // cols) * 388))
        g.save("/tmp/boxe.png"); raise SystemExit
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "bx_v.tmp.mp4"], stdin=subprocess.PIPE)
    for fr in range(int(END * FPS)): p.stdin.write(frame(fr / FPS).convert("RGB").tobytes())
    p.stdin.close(); p.wait(); os.replace("bx_v.tmp.mp4", "bx_v.mp4")
    SR = 44100; N = int(SR * END); A = np.zeros(N, np.float32); Rg = np.random.default_rng(8)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < N: e = min(N, i + len(sig)); A[i:e] += g * sig[:e - i]
    def noise(d): return Rg.normal(0, 1, int(d * SR)).astype(np.float32)
    def lp(sig, k): c_ = np.cumsum(np.concatenate([np.zeros(k), sig])); return (c_[k:] - c_[:-k]) / k
    def bell(): x = X(2.0); return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * a) for f, a in [(880, 2), (1320, 3), (2210, 4)]) * 0.22
    def punch(): x = X(0.3); return (lp(noise(0.3), 6) * np.exp(-x * 30) + np.sin(2 * np.pi * 70 * x) * np.exp(-x * 18)) * 0.8
    def thud(): x = X(0.6); return np.sin(2 * np.pi * (45 + 30 * np.exp(-x * 15)) * x) * np.exp(-x * 7) + lp(noise(0.6), 25) * np.exp(-x * 9) * 0.5
    def blip(f): x = X(0.25); return np.sin(2 * np.pi * f * x) * np.exp(-x * 12) * 0.25
    def heart(): x = X(0.3); return np.sin(2 * np.pi * 48 * x) * np.exp(-x * 16)
    def chord(fs, d, g=0.04): x = X(d); return sum(np.sin(2 * np.pi * f * x) + 0.2 * np.sin(4 * np.pi * f * x) for f in fs) * g * np.clip(x / 0.6, 0, 1) * np.clip((d - x) / 0.8, 0, 1)
    tt = np.arange(N) / SR
    crowd = lp(noise(END), 25); lvl = np.interp(tt, [0, 3.6, 5.5, 12.2, 14.2, 19.5, 20.6, 20.9, 26, 27], [0.25, 0.35, 0.45, 0.45, 0.15, 0.3, 0.05, 0.9, 0.7, 0.0])
    A += crowd[:N] * lvl * 1.2
    add(bell(), 3.6)
    for k, (h, d0, up) in enumerate(KD):
        add(punch(), h, 1.0); add(thud(), d0, 0.9)
        n = [6, 8, 9][k]
        for i in range(n): add(blip(600 + i * 40), d0 + i * (up - d0) / n, 0.9)
    for i in range(int((14.2 - 12.2) / 0.5)): add(heart(), 12.2 + i * 0.5, 0.9); add(heart(), 12.2 + i * 0.5 + 0.18, 0.6)
    for i in range(12): add(punch(), 14.4 + i * 0.625 + 0.05, 0.25)
    add(chord((98, 146.8, 196), 5.0, 0.035), 14.2)
    add(punch(), 19.55, 1.2); add(thud(), 21.2, 1.3)
    add(bell(), 21.6, 0.9); add(bell(), 22.0, 0.7); add(bell(), 22.4, 0.6)
    add(chord((130.8, 196, 261.6, 329.6, 392), 4.0, 0.05), 22.4)
    add(chord((110, 164.8, 220, 277.2), 4.0, 0.035), 26.0)
    add(chord((130.8, 196, 261.6, 392), 3.5, 0.045), 30.0)
    fo = int(1.2 * SR); A[-fo:] *= np.linspace(1, 0, fo); A = np.tanh(A * 1.2) * 0.9
    with wave.open("bx.wav", "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((A * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "bx_v.mp4", "-i", "bx.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "OVER7_boxe.tmp.mp4"], check=True)
    os.replace("OVER7_boxe.tmp.mp4", "OVER7_boxe.mp4")
