import numpy as np, subprocess, os, math, wave, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS = 1080, 1920, 30; SS = 2; END = 19.0
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
_F = {}
def _f(k, p, s):
    key = (k, int(s))
    if key not in _F: _F[key] = ImageFont.truetype(p, max(1, int(s)))
    return _F[key]
FA = lambda s: _f("a", GF + "archivoblack/ArchivoBlack-Regular.ttf", s)
FI = lambda s: _f("i", "/home/claude/over7-videos/pipeline/fonts/Inter-SemiBold.ttf", s)
FS = lambda s: _f("s", GF + "crimsontext/CrimsonText-Italic.ttf", s)
MARF = (242, 236, 223); AZ = (42, 91, 199); BLL = (110, 150, 255); RED = (225, 70, 60); YEL = (255, 200, 60); INK = (20, 20, 26)
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease(p): p = clamp(p); return p * p * (3 - 2 * p)
def lerp(a, b, p): return a + (b - a) * p
def spring(p, k=6, w=12):
    if p <= 0: return 0.0
    return 1 - math.exp(-k * p) * math.cos(w * p)
HH = 930; TOP0 = 0; BOT0 = 990
STAGES = [(1.4, "DIA 1"), (5.0, "DIA 30"), (8.4, "DIA 90"), (11.8, "DIA 365")]
OUT = 15.4
def stage(t):
    k = 0
    for i, (t0, _) in enumerate(STAGES):
        if t >= t0: k = i
    return k

def fig(d, pts, col, s=1.0, ox=0, oy=0, lw=9):
    def P(p): return ((ox + p[0] * s) * SS, (oy + p[1] * s) * SS)
    w = int(lw * s * SS)
    for a, b in [("hip", "kL"), ("kL", "fL"), ("hip", "kR"), ("kR", "fR"), ("hip", "sh"), ("sh", "eL"), ("eL", "hL"), ("sh", "eR"), ("eR", "hR")]:
        d.line([P(pts[a]), P(pts[b])], fill=col, width=w, joint="curve")
    hx, hy = P(pts["hd"]); r = 20 * s * SS; d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=col)

def sofa_guy(t, k):
    """seated slumped on sofa, phone in hand; local coords origin at seat"""
    sc = math.sin(t * 6) * 4
    return dict(hip=(0, 0), kL=(60, -6), fL=(66, 70), kR=(70, 4), fR=(80, 74), sh=(-24, -80), hd=(-14, -108),
                eL=(10, -50), hL=(40, -76 + sc), eR=(16, -40), hR=(44, -70 + sc))
def desk_guy(t, k):
    e = math.sin(t * 22) * 4
    return dict(hip=(0, 0), kL=(56, 0), fL=(60, 74), kR=(60, 6), fR=(66, 74), sh=(10, -84), hd=(20, -110),
                eL=(50, -54), hL=(90, -60 + e), eR=(44, -48), hR=(86, -54 - e))
def stand_guy(t, k, cheer=0.0):
    a = cheer
    return dict(hip=(0, -80), kL=(-16, -40), fL=(-20, 0), kR=(16, -40), fR=(20, 0), sh=(0, -136), hd=(2, -162),
                eL=(lerp(-20, -40, a), lerp(-104, -170, a)), hL=(lerp(-24, -56, a), lerp(-76, -210, a)), eR=(lerp(20, 40, a), lerp(-104, -170, a)), hR=(lerp(24, 56, a), lerp(-76, -210, a)))

def half_top(t, k):
    img = Image.new("RGBA", (W, HH), (0, 0, 0, 255)); d = ImageDraw.Draw(img)
    wall = [(70, 66, 70), (62, 58, 62), (54, 50, 54), (46, 42, 46)][k]
    d.rectangle([0, 0, W, HH], fill=wall + (255,)); d.rectangle([0, 700, W, HH], fill=(40, 36, 38, 255))
    # window w/ day-night
    d.rectangle([90, 140, 330, 400], fill=(30, 34, 50, 255), outline=(90, 86, 90, 255), width=8)
    # TV glow
    d.rectangle([760, 300, 1000, 450], fill=(24, 24, 28, 255), outline=(80, 80, 84, 255), width=6)
    gl = 0.5 + 0.5 * math.sin(t * 7); d.rectangle([770, 310, 990, 440], fill=(60 + int(40 * gl), 70 + int(40 * gl), 100 + int(50 * gl), 255))
    # sofa
    d.rounded_rectangle([250, 560, 720, 720], radius=40, fill=(110, 70, 70, 255)); d.rounded_rectangle([230, 470, 740, 600], radius=50, fill=(130, 84, 84, 255))
    d.rounded_rectangle([210, 540, 300, 740], radius=30, fill=(120, 76, 76, 255)); d.rounded_rectangle([680, 540, 770, 740], radius=30, fill=(120, 76, 76, 255))
    # clutter by stage
    if k >= 1:
        d.rectangle([780, 760, 960, 790], fill=(200, 160, 90, 255)); d.rectangle([790, 740, 950, 762], fill=(220, 180, 110, 255))
    if k >= 2:
        for x in (300, 360, 420): d.ellipse([x, 780, x + 26, 806], fill=(170, 40, 40, 255))
        d.line([(0, 0), (120, 0), (0, 120)], fill=(200, 200, 200, 120), width=2)
        for r in (40, 80, 120): d.arc([-r, -r, r, r], 0, 90, fill=(200, 200, 200, 120), width=2)
    if k >= 3:
        d.rectangle([600, 790, 720, 812], fill=(90, 120, 90, 255))
    big = Image.new("RGBA", (W * SS, HH * SS), (0, 0, 0, 0)); bd = ImageDraw.Draw(big)
    fig(bd, sofa_guy(t, k), (180, 176, 180, 255), 1.6, 470, 610)
    img.alpha_composite(big.resize((W, HH), Image.LANCZOS))
    d = ImageDraw.Draw(img)
    # phone glow in hand
    px, py = 470 + 40 * 1.6, 610 - 76 * 1.6
    d.rounded_rectangle([px - 14, py - 26, px + 14, py + 22], radius=6, fill=(150, 190, 255, 255))
    # gray filter
    g = img.convert("L").convert("RGBA"); img = Image.blend(img, g, 0.55)
    return img

def half_bot(t, k):
    img = Image.new("RGBA", (W, HH), (0, 0, 0, 255)); d = ImageDraw.Draw(img)
    sky = [(20, 40, 90), (24, 50, 110), (30, 62, 140), (36, 80, 170)][k]
    d.rectangle([0, 0, W, HH], fill=sky + (255,)); d.rectangle([0, 720, W, HH], fill=(16, 26, 56, 255))
    big = Image.new("RGBA", (W * SS, HH * SS), (0, 0, 0, 0)); bd = ImageDraw.Draw(big)
    if k < 3:
        # desk
        d.rectangle([500, 560, 940, 580], fill=(200, 170, 120, 255)); d.rectangle([520, 580, 540, 720], fill=(170, 140, 100, 255)); d.rectangle([900, 580, 920, 720], fill=(170, 140, 100, 255))
        d.polygon([(640, 556), (790, 556), (810, 470), (660, 470)], fill=(210, 214, 224, 255)); d.polygon([(646, 550), (784, 550), (800, 478), (664, 478)], fill=(90, 140, 230, 255))
        # chair
        d.rectangle([360, 640, 480, 652], fill=(30, 40, 70, 255)); d.rectangle([370, 520, 384, 652], fill=(30, 40, 70, 255)); d.rectangle([412, 652, 424, 720], fill=(30, 40, 70, 255))
        if k >= 1:  # sticky notes wall
            for i, (x, y, c) in enumerate([(120, 160, YEL), (240, 190, (255, 140, 160)), (140, 300, (140, 230, 170))]):
                d.rectangle([x, y, x + 90, y + 90], fill=c + (255,))
        if k >= 2:  # growth board
            d.rectangle([560, 110, 980, 380], fill=(240, 240, 244, 255), outline=(200, 200, 210, 255), width=6)
            pts = [(590, 350), (660, 330), (720, 300), (790, 260), (860, 200), (950, 140)]
            d.line(pts, fill=(40, 170, 90, 255), width=8, joint="curve")
            d.polygon([(950, 140), (930, 150), (944, 166)], fill=(40, 170, 90, 255))
        fig(bd, desk_guy(t, k), (240, 240, 246, 255), 1.6, 430, 640)
    else:
        # storefront / office
        d.rectangle([180, 160, 900, 720], fill=(240, 236, 226, 255)); d.rectangle([180, 160, 900, 250], fill=AZ + (255,))
        f = FA(64); s = "MEU NEGÓCIO"; d.text((540 - f.getlength(s) / 2, 172), s, font=f, fill=(255, 255, 255, 255))
        d.rectangle([240, 300, 500, 720], fill=(120, 170, 230, 255)); d.rectangle([580, 300, 840, 560], fill=(120, 170, 230, 255))
        d.rectangle([180, 700, 900, 720], fill=(200, 196, 186, 255))
        u = t - STAGES[3][0]; ch = clamp(math.sin(u * 5) * 0.5 + 0.5) if u > 0.6 else 0
        fig(bd, stand_guy(t, k, ch), (250, 250, 255, 255), 1.6, 640, 720)
        for x, sc_ in ((470, 1.3), (830, 1.3)): fig(bd, stand_guy(t, k, ch * 0.7), (180, 200, 240, 255), sc_, x, 720)
    img.alpha_composite(big.resize((W, HH), Image.LANCZOS))
    return img

def pill(img, txt, f, cx, cy, bg, fg, sc=1.0):
    tw = f.getlength(txt); asc, desc = f.getmetrics(); pw, ph = int(tw + 70), int(asc + desc + 34)
    lay = Image.new("RGBA", (pw + 10, ph + 10), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, pw, ph], radius=ph // 2, fill=bg + (255,)); d.text((35, 16), txt, font=f, fill=fg + (255,))
    if sc != 1: lay = lay.resize((max(1, int(lay.width * sc)), max(1, int(lay.height * sc))), Image.BILINEAR)
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))

def bub(img, txt, x, y, a, dark=False):
    if a <= 0: return
    f = FI(40); tw = f.getlength(txt); pw, ph = tw + 50, 82
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x0 = clamp(x - pw / 2, 30, W - pw - 30)
    d.rounded_rectangle([x0, y, x0 + pw, y + ph], radius=41, fill=(255, 255, 255, int(240 * a)))
    for i, r in enumerate((12, 8)): cx, cy = x + 10 - i * 26, y + ph + 16 + i * 22; d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, int(240 * a)))
    d.text((x0 + 25, y + 16), txt, font=f, fill=INK + (int(255 * a),)); img.alpha_composite(lay)

def notif(img, txt, y, a):
    if a <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x0 = 120 + (1 - ease(a)) * 300
    d.rounded_rectangle([x0, y, x0 + 840, y + 110], radius=30, fill=(245, 246, 250, int(240 * min(1, a * 2))))
    d.rounded_rectangle([x0 + 22, y + 22, x0 + 88, y + 88], radius=16, fill=(40, 170, 90, int(255 * min(1, a * 2))))
    d.text((x0 + 110, y + 30), txt, font=FI(42), fill=INK + (int(255 * min(1, a * 2)),)); img.alpha_composite(lay)

TOPS = ["Segunda eu começo.", "Mês que vem eu começo.", "Agora não é o momento.", "Eu ia começar…"]
BOTS = [("Hoje: primeiro post", 0), ("Primeiro cliente!", 1), ("Mais clientes chegando", 1), ("", 0)]

def frame(t):
    if t >= OUT: return outro(t)
    img = Image.new("RGBA", (W, H), (8, 10, 18, 255))
    k = stage(t)
    top = half_top(t, k); bot = half_bot(t, k)
    # whip on stage change
    st0 = STAGES[k][0]; u = t - st0
    off = 0
    if k > 0 and u < 0.25: off = int((1 - ease(u / 0.25)) * 260)
    img.alpha_composite(top, (off, TOP0)); img.alpha_composite(bot, (-off, BOT0))
    if off: img.alpha_composite(half_top(t, k - 1), (off - W, TOP0)); img.alpha_composite(half_bot(t, k - 1), (W - off, BOT0))
    # labels
    pill(img, "QUEM ESPERA A SEGUNDA", FA(40), W / 2, 70, (40, 40, 44), (230, 230, 230))
    pill(img, "QUEM COMEÇA HOJE", FA(40), W / 2, BOT0 + 70, AZ, (255, 255, 255))
    # day pill center
    if t >= STAGES[0][0]:
        sc = spring(clamp(u / 0.5)) if u < 0.5 else 1
        pill(img, STAGES[k][1], FA(62), W / 2, (HH + BOT0) / 2, YEL, INK, max(0.05, sc))
    # bubbles
    if t >= 1.7:
        a = clamp((u - 0.3) / 0.2)
        bub(img, TOPS[k], 420, 300, a)
        if k < 3:
            txt, kind = BOTS[k]
            if kind == 0: bub(img, txt, 650, BOT0 + 250, a)
            else: notif(img, txt, BOT0 + 170, clamp((u - 0.3) / 0.35))
    if t < 1.4:
        a = clamp(t / 0.3)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, int(170 * a))); img.alpha_composite(lay)
        f = FA(84)
        for i, ln in enumerate(["MESMA IDADE.", "MESMAS 24 HORAS."]):
            d = ImageDraw.Draw(img); d.text(((W - f.getlength(ln)) / 2, 820 + i * 120), ln, font=f, fill=(255, 255, 255, int(255 * clamp((t - i * 0.4) / 0.3))))
    if t >= STAGES[3][0] + 0.8:
        a = clamp((t - STAGES[3][0] - 0.8) / 0.3)
        pill(img, "1 ANO DEPOIS: NO MESMO LUGAR.", FI(40), W / 2, 820, RED, (255, 255, 255), a if a < 1 else 1)
        pill(img, "1 ANO DEPOIS: OUTRA VIDA.", FI(40), W / 2, BOT0 + 830, (40, 170, 90), (255, 255, 255), a if a < 1 else 1)
    return img

def outro(t):
    u = t - OUT
    img = Image.new("RGBA", (W, H), (10, 18, 34, 255)); d = ImageDraw.Draw(img)
    f = FA(78)
    for i, ln in enumerate(["A diferença", "não foi talento."]):
        d.text(((W - f.getlength(ln)) / 2, 560 + i * 100), ln, font=f, fill=(255, 255, 255, int(255 * clamp((u - i * 0.3) / 0.3))))
    fs = FS(96); s = "Foi o dia que começou."; d.text(((W - fs.getlength(s)) / 2, 790), s, font=fs, fill=YEL + (int(255 * clamp((u - 0.9) / 0.4)),))
    if u > 1.8:
        pill(img, "QUAL DOS DOIS É VOCÊ? COMENTA 👇".replace(" 👇", ""), FI(44), W / 2, 1060, AZ, (255, 255, 255), spring(clamp((u - 1.8) / 0.5)) if u < 2.3 else 1)
    a = clamp((u - 2.4) / 0.4); fa = FA(110); w1 = fa.getlength("OVER")
    d.text(((W - w1 - fa.getlength("7")) / 2, 1250), "OVER", font=fa, fill=MARF + (int(255 * a),)); d.text(((W - w1 - fa.getlength("7")) / 2 + w1, 1250), "7", font=fa, fill=AZ + (int(255 * a),))
    return img

if __name__ == "__main__":
    if os.environ.get("STILL"):
        ts = [float(x) for x in os.environ["STILL"].split(",")]
        ims = [frame(t).convert("RGB").resize((216, 384)) for t in ts]
        g = Image.new("RGB", (220 * 8, 388 * ((len(ims) + 7) // 8)), "white")
        for i, im in enumerate(ims): g.paste(im, ((i % 8) * 220, (i // 8) * 388))
        g.save("/tmp/split.png"); raise SystemExit
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "sp_v.tmp.mp4"], stdin=subprocess.PIPE)
    for fr in range(int(END * FPS)): p.stdin.write(frame(fr / FPS).convert("RGB").tobytes())
    p.stdin.close(); p.wait(); os.replace("sp_v.tmp.mp4", "sp_v.mp4")
    SR = 44100; N = int(SR * END); A = np.zeros(N, np.float32); Rg = np.random.default_rng(3)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < N: e = min(N, i + len(sig)); A[i:e] += g * sig[:e - i]
    def noise(d): return Rg.normal(0, 1, int(d * SR)).astype(np.float32)
    def lp(sig, k): c = np.cumsum(np.concatenate([np.zeros(k), sig])); return (c[k:] - c[:-k]) / k
    def whoosh(d=0.35): x = X(d); return lp(noise(d), 6) * np.sin(np.pi * x / d) ** 2 * 0.4
    def ding(): x = X(0.7); return (np.sin(2 * np.pi * 1318 * x) + 0.5 * np.sin(2 * np.pi * 1975 * x)) * np.exp(-x * 7) * 0.2
    def pluck(f, d=1.4): x = X(d); return (np.sin(2 * np.pi * f * x) + 0.4 * np.sin(4 * np.pi * f * x) * np.exp(-x * 3)) * np.exp(-x * 2.6) * 0.15
    def pad(fs, t0, d, g=0.03): x = X(d); add(sum(np.sin(2 * np.pi * f * x) for f in fs) * g * np.clip(x / 0.5, 0, 1) * np.clip((d - x) / 0.6, 0, 1), t0)
    for st, _ in STAGES: add(whoosh(), st - 0.1, 1.0); add(pluck(523.3), st, 0.8)
    add(ding(), 5.3); add(ding(), 8.7); add(ding(), 8.95)
    rr = random.Random(2); tt = 1.5
    while tt < 15.0:
        if not (11.8 <= tt): x = X(0.02); add(lp(noise(0.02), 3) * np.exp(-x * 300) * 0.12, tt)
        tt += rr.uniform(0.07, 0.2)
    chords = [(110, 164.8, 220), (130.8, 196, 261.6), (146.8, 220, 293.7), (164.8, 246.9, 329.6)]
    for i, (st, _) in enumerate(STAGES): pad(chords[i], st, 3.6, 0.03)
    pad((130.8, 196, 261.6, 329.6), 11.8, 3.8, 0.035); add(ding(), 12.6, 0.8)
    pad((130.8, 196, 261.6, 392), OUT, END - OUT, 0.04)
    for f, t0 in [(523.3, OUT + 0.9), (659.3, OUT + 1.8), (784, OUT + 2.4)]: add(pluck(f), t0)
    fo = int(0.8 * SR); A[-fo:] *= np.linspace(1, 0, fo); A = np.tanh(A * 1.3) * 0.9
    with wave.open("sp.wav", "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((A * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "sp_v.mp4", "-i", "sp.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "OVER7_tela_dividida.tmp.mp4"], check=True)
    os.replace("OVER7_tela_dividida.tmp.mp4", "OVER7_tela_dividida.mp4")
