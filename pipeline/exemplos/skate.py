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
FS = lambda s: _f("s", GF + "crimsontext/CrimsonText-Italic.ttf", s)
FI = lambda s: _f("i", "/home/claude/over7-videos/pipeline/fonts/Inter-SemiBold.ttf", s)
MARF = (242, 236, 223); AZ = (42, 91, 199); INK = (24, 22, 28)
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease(p): p = clamp(p); return p * p * (3 - 2 * p)
def lerp(a, b, p): return a + (b - a) * p
def lerpc(a, b, p): return tuple(int(lerp(a[i], b[i], p)) for i in range(3))
G = 1460; BOX0, BOX1, BOXH = 520, 690, 100

# ---------------- background
def sky_cols(t):
    if 13.4 <= t < 18.6:  # day/night cycles
        ph = (t - 13.4) / 5.2 * 3; k = 0.5 - 0.5 * math.cos(ph * 2 * math.pi)
        return lerpc((120, 200, 210), (14, 20, 48), k), lerpc((255, 214, 170), (40, 30, 70), k), k
    if t >= 18.6: return (250, 170, 120), (255, 214, 150), 0.0
    return (120, 200, 210), (255, 220, 180), 0.0
def background(t):
    top, bot, night = sky_cols(t)
    a = np.linspace(0, 1, G)[:, None, None]; arr = np.array(top)[None, None] * (1 - a) + np.array(bot)[None, None] * a
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255)); img.paste(Image.fromarray(np.repeat(arr, W, 1).astype(np.uint8)), (0, 0))
    d = ImageDraw.Draw(img)
    if t >= 18.6:
        s = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(s).ellipse([640, 520, 900, 780], fill=(255, 236, 190, 255)); img.alpha_composite(s.filter(ImageFilter.GaussianBlur(40))); img.alpha_composite(s)
        d = ImageDraw.Draw(img)
    # city silhouette
    rr = random.Random(4); x = -10; sc = lerpc((110, 140, 170), (30, 34, 60), night) if t < 18.6 else (190, 120, 120)
    while x < W:
        bw = rr.randint(50, 120); bh = rr.randint(120, 330); d.rectangle([x, 1000 - bh, x + bw, 1010], fill=sc + (255,)); x += bw + rr.randint(0, 12)
    # wall with graffiti
    wall = lerpc((196, 190, 180), (60, 60, 80), night) if t < 18.6 else (220, 170, 150)
    d.rectangle([0, 1000, W, G], fill=wall + (255,))
    for k in range(0, W, 140): d.line([(k, 1000), (k, G)], fill=lerpc(wall, (0, 0, 0), 0.12) + (255,), width=3)
    gr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(gr)
    for (cx, cy, r, col) in [(240, 1190, 110, (255, 90, 120)), (420, 1140, 80, (80, 200, 255)), (790, 1150, 140, (255, 200, 60))]:
        gd.ellipse([cx - r, cy - r * 0.6, cx + r, cy + r * 0.6], fill=col + (150,))
    gd.text((585, 1070), "OVER7", font=FA(90), fill=(30, 30, 40, 200))
    gd.text((170, 1150), "NÃO PARA", font=FA(60), fill=(255, 255, 255, 190))
    img.alpha_composite(gr.rotate(0))
    d = ImageDraw.Draw(img)
    gc = lerpc((150, 150, 156), (50, 52, 68), night) if t < 18.6 else (170, 140, 130)
    d.rectangle([0, G, W, H], fill=gc + (255,))
    for x0 in range(-40, W, 260): d.line([(x0, G + 40), (x0 + 120, G + 200)], fill=lerpc(gc, (0, 0, 0), 0.15) + (255,), width=3)
    # grind box
    d.rectangle([BOX0, G - BOXH, BOX1, G], fill=(250, 200, 40, 255))
    for k in range(BOX0 - 40, BOX1, 34): d.polygon([(k, G), (k + 17, G), (k + 17 + BOXH * 0.4, G - BOXH), (k + BOXH * 0.4, G - BOXH)], fill=(30, 30, 30, 255))
    d.rectangle([BOX0 - 6, G - BOXH - 8, BOX1 + 6, G - BOXH], fill=(200, 200, 210, 255))
    d.rectangle([0, G, W, G], fill=(0, 0, 0, 255))
    if night > 0.3:
        st = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        for i in range(60):
            rr2 = random.Random(i); x, y = rr2.uniform(0, W), rr2.uniform(0, 700); sd.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 255, 255, int(255 * (night - 0.3) / 0.7)))
        img.alpha_composite(st)
    return img

# ---------------- figure & board
POSES = {
    "ride":   dict(fL=(-26, 0), fR=(26, 0), kL=(-20, -36), kR=(22, -38), hip=(0, -72), sh=(8, -124), hd=(12, -148), eL=(-28, -112), hL=(-54, -100), eR=(32, -114), hR=(58, -104)),
    "crouch": dict(fL=(-26, 0), fR=(26, 0), kL=(-30, -28), kR=(30, -30), hip=(-4, -52), sh=(10, -100), hd=(18, -122), eL=(-10, -80), hL=(10, -62), eR=(30, -80), hR=(46, -64)),
    "tuck":   dict(fL=(-26, 0), fR=(26, 0), kL=(-14, -46), kR=(26, -50), hip=(0, -66), sh=(6, -116), hd=(10, -140), eL=(-34, -128), hL=(-62, -140), eR=(36, -128), hR=(66, -138)),
    "stand":  dict(fL=(-26, 0), fR=(26, 0), kL=(-20, -38), kR=(20, -38), hip=(0, -74), sh=(2, -126), hd=(4, -150), eL=(-16, -100), hL=(-20, -76), eR=(18, -100), hR=(22, -76)),
    "wave":   dict(fL=(-26, 0), fR=(26, 0), kL=(-20, -38), kR=(20, -38), hip=(0, -74), sh=(2, -126), hd=(4, -150), eL=(-16, -100), hL=(-20, -76), eR=(30, -150), hR=(44, -182)),
    "lie":    dict(fL=(-26, 0), fR=(26, 0), kL=(-20, -36), kR=(22, -38), hip=(0, -72), sh=(4, -126), hd=(6, -150), eL=(-26, -110), hL=(-40, -86), eR=(26, -112), hR=(44, -90)),
}
def blend(a, b, p): return {k: (lerp(a[k][0], b[k][0], p), lerp(a[k][1], b[k][1], p)) for k in a}

def draw_fig(d, pose, ox, oy, ang=0.0, s=1.6, col=INK + (255,), aids=0, wave=0.0):
    pv = (pose["hip"][0], pose["hip"][1])
    ca, sa = math.cos(ang), math.sin(ang)
    def P(k):
        x, y = pose[k]
        if k == "hR" and wave: x += 14 * math.sin(wave)
        x -= pv[0]; y -= pv[1]; xr, yr = x * ca - y * sa, x * sa + y * ca
        return ((ox + (xr + pv[0]) * s) * SS, (oy + (yr + pv[1]) * s) * SS)
    w = int(9 * s * SS)
    for a, b in [("hip", "kL"), ("kL", "fL"), ("hip", "kR"), ("kR", "fR"), ("hip", "sh"), ("sh", "eL"), ("eL", "hL"), ("sh", "eR"), ("eR", "hR")]:
        d.line([P(a), P(b)], fill=col, width=w, joint="curve")
    hx, hy = P("hd"); r = 18 * s * SS; d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=col)
    # cap
    d.chord([hx - r, hy - r, hx + r, hy + r * 0.6], 180, 360, fill=(220, 60, 60, 255))
    if aids:
        for k in ["hd", "kL", "kR"][:aids]:
            x, y = P(k); a_ = 9 * s * SS
            d.line([(x - a_, y - a_ * 0.4), (x + a_, y + a_ * 0.4)], fill=(255, 225, 190, 255), width=int(7 * s * SS))

def draw_board(d, bx, by, ang=0.0, flip=1.0, s=1.6):
    L = 92 * s; th = 9 * s * max(0.15, abs(flip)); ca, sa = math.cos(ang), math.sin(ang)
    def R(x, y): return ((bx + x * ca - y * sa) * SS, (by + x * sa + y * ca) * SS)
    top = (40, 40, 44, 255) if flip > 0 else (255, 120, 40, 255)
    d.polygon([R(-L, -th), R(L, -th), R(L + 10 * s, -th - 10 * s * flip), R(L, 0), R(-L, 0), R(-L - 10 * s, -th - 10 * s * flip)], fill=top)
    d.line([R(-L, 0), R(L, 0)], fill=(255, 120, 40, 255), width=int(4 * s * SS))
    if flip > 0.2:
        for wx in (-L * 0.6, L * 0.6):
            x, y = R(wx, 10 * s); r = 9 * s * SS; d.ellipse([x - r, y - r, x + r, y + r], fill=(240, 240, 230, 255))

# ---------------- choreography
SPEED = 560
def attempt(u, kind, slow=1.0):
    """u: seconds since attempt start. returns figure spec, board spec"""
    x0 = -140; jx = 400; tj = (jx - x0) / SPEED
    if u < tj - 0.25:
        x = x0 + SPEED * u; return ("ride", x, G - 22, 0, 0), (x, G - 22, 0, 1)
    if u < tj:
        x = x0 + SPEED * u; p = (u - (tj - 0.25)) / 0.25; return ("crouch", x, G - 22, 0, p), (x, G - 22, 0, 1)
    v = (u - tj) / slow; x = jx + SPEED * v
    if kind == "ok" or kind == "flip":
        T = 0.72
        if v < T:
            p = v / T; h = 230 * math.sin(math.pi * p); y = G - 22 - h
            bang = -0.35 * math.sin(math.pi * min(1, p * 3)) if p < 0.33 else 0
            flip = math.cos(p * 2 * math.pi) if kind == "flip" else 1
            pose = "tuck"; return (pose, x, y - (0 if kind != "flip" else 20 * math.sin(math.pi * p)), 0, 0), (x, y + (0 if kind != "flip" else -20 * math.sin(math.pi * p)), bang, flip)
        w = v - T; x = jx + SPEED * T + SPEED * w * 0.9
        wob = math.exp(-w * 4) * math.sin(w * 14) * (0.12 if kind == "ok" else 0.0)
        pose = "crouch" if w < 0.25 else "ride"
        return (pose, x, G - 22, wob, 0), (x, G - 22, 0, 1)
    if kind == "back":  # board shoots forward, falls on back before box
        bx = jx + SPEED * 1.8 * v; by = G - 22 - max(0, 160 * math.sin(math.pi * min(1, v / 0.6)))
        if v > 0.6: by = G - 22
        hp = clamp(v / 0.75); x = jx + 140 * hp; y = G - 22 - 140 * math.sin(math.pi * hp * 0.8) * (1 - hp) - (0 if hp < 1 else 0)
        ang = -1.5 * ease(hp); y = lerp(G - 22, G + 20, ease(hp)) - 160 * math.sin(math.pi * hp) * 0.7
        return ("tuck" if hp < 0.5 else "lie", x, y, ang, 0), (min(bx, 1300), by, 0, 1)
    if kind == "front":  # board hits box, he flies over
        bx = min(BOX0 - 92, jx + SPEED * v); by = G - 22
        hp = clamp(v / 0.95); x = jx + 460 * hp; y = G - 22 - 260 * math.sin(math.pi * hp) * (1 - 0.2 * hp) + 40 * ease(hp)
        ang = 1.6 * ease(hp) + (0.4 * math.sin(hp * 8) if hp < 0.8 else 0)
        return ("tuck" if hp < 0.7 else "lie", x, y, ang, 0), (bx, by, 0.1 * ease(v / 0.3), 1)

def hero(t):
    """returns figspec, boardspec, aids"""
    aids = 0 if t < 4.0 else (1 if t < 6.4 else 3)
    if t < 1.4: return ("stand", 150, G - 22, 0, 0), (150, G - 22, 0, 1), 0
    if t < 4.0: return (*attempt(t - 1.4, "back"), aids)
    if t < 6.4: return (*attempt(t - 4.0, "front"), aids)
    if t < 9.0:  # montage of falls, 2x speed
        k = int((t - 6.4) / 0.65); u = ((t - 6.4) % 0.65) * 2.6
        return (*attempt(u, "back" if k % 2 == 0 else "front"), 3)
    if t < 13.4:  # attempt 248 slow-mo
        u = t - 9.0; tj = (400 + 140) / SPEED
        if u < tj: return (*attempt(u, "ok"), 3)
        if u < tj + 0.72 / 0.35: return (*attempt(u, "ok", 1 / 0.35), 3)
        return (*attempt(tj + 0.72 / 0.35, "ok", 1 / 0.35), 3)
    if t < 18.6:  # repetition
        u = ((t - 13.4) % 0.87) * 2.6; return (*attempt(u, "ok"), 3)
    if t < 25.6:  # easy kickflip, then ride to kids, wave
        u = t - 18.6
        if u < 2.4:
            f, b = attempt(u, "flip");
            if f[1] < 740: return f, b, 0
        x = 740; pose = "wave" if u > 4.2 else "stand"
        return (pose, x, G - 22, 0, 0), (x, G - 22, 0, 1), 0
    return ("stand", 740, G - 22, 0, 0), (740, G - 22, 0, 1), 0

def sticker(img, txt, font, cx, cy, rot, alpha=1.0, bg=(255, 255, 255), fg=INK):
    if alpha <= 0: return
    tw = font.getlength(txt); asc, desc = font.getmetrics(); pw, ph = int(tw + 60), int(asc + desc + 36)
    lay = Image.new("RGBA", (pw + 20, ph + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([14, 16, pw + 14, ph + 16], radius=18, fill=(0, 0, 0, 90))
    d.rounded_rectangle([6, 6, pw + 6, ph + 6], radius=18, fill=bg + (255,))
    d.text((36, 22), txt, font=font, fill=fg + (255,))
    lay = lay.rotate(rot, expand=True, resample=Image.BICUBIC)
    sc = 1 + 0.25 * (1 - ease(alpha * 3)) if alpha < 1 else 1
    if sc != 1: lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.BILINEAR)
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * min(1, alpha * 2))))
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))

def bubble(img, txt, xy, alpha):
    if alpha <= 0: return
    f = FI(40); tw = f.getlength(txt); pw, ph = tw + 50, 84
    x0 = clamp(xy[0] - pw / 2, 30, W - pw - 30); y0 = xy[1] - ph - 30
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph / 2, fill=(255, 255, 255, int(245 * alpha)), outline=INK + (int(255 * alpha),), width=4)
    d.polygon([(xy[0] - 14, y0 + ph - 2), (xy[0] + 14, y0 + ph - 2), (xy[0], y0 + ph + 26)], fill=(255, 255, 255, int(245 * alpha)))
    d.text((x0 + 25, y0 + 16), txt, font=f, fill=INK + (int(255 * alpha),))
    img.alpha_composite(lay)

def tc(img, txt, font, col, cy, alpha=1.0):
    if alpha <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); w = font.getlength(txt)
    d.text(((W - w) / 2, cy), txt, font=font, fill=col + (int(255 * alpha),)); img.alpha_composite(lay)

def SCR(x, y): return ((x - 140) * 1.35, (y - 439) * 1.35)
def counter(t):
    if t < 1.4: return None
    if t < 4.0: return 1
    if t < 6.4: return 2
    if t < 9.0: return int(lerp(3, 247, ease((t - 6.4) / 2.5) ** 1.5))
    return 248

def frame(t):
    if 25.6 <= t < 29.4: return inter(t)
    if t >= 29.4: return endcard(t)
    img = background(t)
    big = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
    (pose, fx, fy_, ang, p), (bx, by, bang, flip), aids = hero(t)
    pd = POSES[pose] if pose != "crouch" else blend(POSES["ride"], POSES["crouch"], p if p else 1)
    # kids watching (act 4)
    if t >= 18.6:
        for kx, sc in ((860, 1.0), (905, 0.9)):
            draw_fig(d, POSES["stand"], kx, G, 0, sc, (70, 60, 80, 255))
    draw_board(d, bx, by, bang, flip)
    draw_fig(d, pd, fx, fy_ - 10, ang, 1.6, INK + (255,), aids, wave=(t * 10 if pose == "wave" else 0))
    sm = big.resize((W, H), Image.LANCZOS)
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(shadow)
    hh = clamp((G - fy_) / 260); sw = 90 * (1 - 0.5 * hh)
    sd.ellipse([fx - sw, G - 8, fx + sw, G + 12], fill=(0, 0, 0, int(70 * (1 - 0.6 * hh))))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(4)))
    # slow-mo tint
    if 10.0 <= t < 11.9: img.alpha_composite(Image.new("RGBA", (W, H), (255, 240, 200, 40)))
    img.alpha_composite(sm)
    # impact flashes
    for tt in (2.35, 5.1):
        if 0 <= t - tt < 0.12: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 120)))
    img = img.crop((140, 439, 940, 1861)).resize((W, H), Image.LANCZOS)
    # ---- texts
    if t < 1.4:
        sticker(img, "ELE QUERIA APRENDER.", FA(64), W / 2, 360, 2, clamp(t / 0.3))
    c = counter(t)
    if c is not None and t < 13.4:
        sticker(img, f"TENTATIVA Nº {c}", FA(58), W / 2, 330, -2, 1.0, bg=((255, 90, 90) if c > 2 and t < 9 else (255, 255, 255)), fg=((255, 255, 255) if c > 2 and t < 9 else INK))
    if 2.4 <= t < 3.6: bubble(img, "Ai.", SCR(fx + 30, fy_ - 150), clamp((t - 2.4) / 0.1) * clamp((3.6 - t) / 0.2))
    if 5.2 <= t < 6.3: bubble(img, "De novo…", SCR(fx, fy_ - 160), clamp((t - 5.2) / 0.1) * clamp((6.3 - t) / 0.2))
    if 11.9 <= t < 13.4:
        sticker(img, "FAZ ATÉ", FA(120), W / 2, 620, -4, clamp((t - 11.9) / 0.35))
        sticker(img, "FICAR BOM.", FA(120), W / 2, 790, 3, clamp((t - 12.2) / 0.35), bg=(250, 200, 40))
    if 13.4 <= t < 18.6:
        day = int(lerp(1, 180, clamp((t - 13.4) / 5.0)))
        sticker(img, f"DIA {day}", FA(64), W / 2, 330, -2, 1.0)
        tc(img, "Depois, continuou.", FS(88), (255, 255, 255), 520, clamp((t - 13.8) / 0.4) * clamp((18.6 - t) / 0.3))
    if 21.4 <= t < 23.0: bubble(img, "Nossa, parece fácil!", SCR(880, G - 180), clamp((t - 21.4) / 0.1) * clamp((23.0 - t) / 0.2))
    if 23.0 <= t < 25.6: bubble(img, "Agora é.", SCR(740, G - 270), clamp((t - 23.0) / 0.1) * clamp((25.6 - t) / 0.2))
    if 20.2 <= t < 25.6:
        sticker(img, "DEPOIS FAZ ATÉ", FA(96), W / 2, 420, 3, clamp((t - 20.2) / 0.35))
        sticker(img, "FICAR FÁCIL.", FA(120), W / 2, 590, -3, clamp((t - 20.5) / 0.35), bg=(250, 200, 40))
    return img

def inter(t):
    u = t - 25.6
    img = Image.new("RGBA", (W, H), (16, 14, 20, 255))
    tc(img, "Ninguém viu", FA(96), (255, 255, 255), 720, clamp(u / 0.3))
    tc(img, "as 247 quedas.", FA(96), (255, 90, 90), 840, clamp((u - 0.4) / 0.3))
    tc(img, "Só viram o fácil.", FS(90), (250, 200, 40), 1030, clamp((u - 1.6) / 0.4))
    return img

def endcard(t):
    u = t - 29.4
    img = Image.new("RGBA", (W, H), (10, 12, 22, 255))
    sticker(img, "FAZ ATÉ FICAR BOM.", FA(76), W / 2, 600, -3, clamp(u / 0.35))
    sticker(img, "DEPOIS FAZ ATÉ FICAR FÁCIL.", FA(56), W / 2, 760, 2, clamp((u - 0.5) / 0.35), bg=(250, 200, 40))
    a = clamp((u - 1.2) / 0.5); f = FA(150); w1 = f.getlength("OVER"); w2 = f.getlength("7"); x0 = (W - w1 - w2) / 2
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
    dd.text((x0, 1020), "OVER", font=f, fill=MARF + (int(255 * a),)); dd.text((x0 + w1, 1020), "7", font=f, fill=AZ + (int(255 * a),)); img.alpha_composite(lay)
    tc(img, "@over7oficial", FI(40), (140, 150, 170), 1250, a)
    return img

if __name__ == "__main__":
    if os.environ.get("STILL"):
        ts = [float(x) for x in os.environ["STILL"].split(",")]
        ims = [frame(t).convert("RGB").resize((216, 384)) for t in ts]
        cols = 8; g = Image.new("RGB", (220 * cols, 388 * ((len(ims) + cols - 1) // cols)), "white")
        for i, im in enumerate(ims): g.paste(im, ((i % cols) * 220, (i // cols) * 388))
        g.save("/tmp/skate.png"); raise SystemExit
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "sk_v.tmp.mp4"], stdin=subprocess.PIPE)
    for fr in range(int(END * FPS)): p.stdin.write(frame(fr / FPS).convert("RGB").tobytes())
    p.stdin.close(); p.wait(); os.replace("sk_v.tmp.mp4", "sk_v.mp4")
    SR = 44100; N = int(SR * END); A = np.zeros(N, np.float32); Rg = np.random.default_rng(6)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < N: e = min(N, i + len(sig)); A[i:e] += g * sig[:e - i]
    def noise(d): return Rg.normal(0, 1, int(d * SR)).astype(np.float32)
    def lp(sig, k): c_ = np.cumsum(np.concatenate([np.zeros(k), sig])); return (c_[k:] - c_[:-k]) / k
    def roll(d): x = X(d); return lp(noise(d), 8) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * x)) * 0.18 * np.clip(x / 0.1, 0, 1) * np.clip((d - x) / 0.1, 0, 1)
    def pop(): x = X(0.12); return (lp(noise(0.12), 2) * 0.6 + np.sin(2 * np.pi * 180 * x)) * np.exp(-x * 45) * 0.5
    def thud(): x = X(0.4); return np.sin(2 * np.pi * (60 + 40 * np.exp(-x * 20)) * x) * np.exp(-x * 10) * 0.8 + lp(noise(0.4), 20) * np.exp(-x * 14) * 0.4
    def crash(): x = X(0.7); return lp(noise(0.7), 3) * np.exp(-x * 6) * 0.45 + thud() [:int(0.7 * SR)] if False else lp(noise(0.7), 3) * np.exp(-x * 6) * 0.45
    def pluck(f, d=1.2): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.5 * np.sin(4 * np.pi * f * x) * np.exp(-x * 4)) * np.exp(-x * 3) * 0.16
    # attempts sounds
    add(roll(1.2), 1.4); add(pop(), 2.25); add(thud(), 2.35, 0.9); add(crash(), 2.35, 0.8)
    add(roll(1.2), 4.0); add(pop(), 4.95); add(crash(), 5.0, 0.6); add(thud(), 5.1, 1.0)
    for k in range(4): add(pop(), 6.4 + k * 0.65 + 0.35, 0.6); add(thud(), 6.4 + k * 0.65 + 0.5, 0.6)
    add(roll(1.0), 9.0); x = X(1.8); add(lp(noise(1.8), 30) * (x / 1.8) * 0.3, 9.9)  # slow-mo whoosh
    add(pop(), 9.98, 0.8); add(thud(), 11.9, 0.9); add(roll(1.5), 11.9, 0.8)
    for k in range(6): add(pop(), 13.4 + k * 0.87 + 0.37, 0.4); add(thud(), 13.4 + k * 0.87 + 0.65, 0.4)
    add(roll(2.0), 18.6); add(pop(), 19.6, 0.7); add(thud(), 20.3, 0.7); add(roll(1.6), 20.3, 0.7)
    # music: light plucks, no constant beat
    mel = [(392, 0.2), (440, 1.0), (523.3, 1.8), (392, 9.2), (493.9, 11.9), (587.3, 12.4), (523.3, 13.6), (587.3, 15.0), (659.3, 16.4), (784, 18.8), (659.3, 20.4), (784, 21.6), (880, 23.0),
           (392, 25.8), (466.2, 26.4), (523.3, 27.4), (659.3, 29.6), (784, 30.2), (1046.5, 30.8)]
    for f, t0 in mel: add(pluck(f), t0); add(pluck(f / 2), t0, 0.6)
    def pad(fs, t0, d, g=0.03): x = X(d); add(sum(np.sin(2 * np.pi * f * x) for f in fs) * g * np.clip(x / 0.6, 0, 1) * np.clip((d - x) / 0.8, 0, 1), t0)
    pad((130.8, 196, 261.6), 11.6, 2.2); pad((146.8, 220, 293.7), 13.4, 5.2, 0.025); pad((130.8, 196, 261.6, 329.6), 18.6, 7.0, 0.03)
    pad((110, 164.8, 220), 25.6, 3.8, 0.03); pad((130.8, 196, 261.6, 392), 29.4, 3.6, 0.04)
    fo = int(1.2 * SR); A[-fo:] *= np.linspace(1, 0, fo); A = np.tanh(A * 1.3) * 0.9
    with wave.open("sk.wav", "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((A * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "sk_v.mp4", "-i", "sk.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "OVER7_skate.tmp.mp4"], check=True)
    os.replace("OVER7_skate.tmp.mp4", "OVER7_skate.mp4")
