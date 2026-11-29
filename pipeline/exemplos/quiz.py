import numpy as np, subprocess, os, math, wave, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS = 1080, 1920, 30; END = 24.5
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
_F = {}
def _f(k, p, s):
    key = (k, int(s))
    if key not in _F: _F[key] = ImageFont.truetype(p, max(1, int(s)))
    return _F[key]
FA = lambda s: _f("a", GF + "archivoblack/ArchivoBlack-Regular.ttf", s)
FI = lambda s: _f("i", "/home/claude/over7-videos/pipeline/fonts/Inter-SemiBold.ttf", s)
FS = lambda s: _f("s", GF + "crimsontext/CrimsonText-Italic.ttf", s)
MARF = (242, 236, 223); AZ = (42, 91, 199); YEL = (255, 204, 50); PNK = (255, 92, 140); CYA = (60, 210, 240); INK = (18, 20, 30); WHITE = (255, 255, 255)
COLS = [YEL, PNK, CYA]
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease(p): p = clamp(p); return p * p * (3 - 2 * p)
def eout(p): p = clamp(p); return 1 - (1 - p) ** 3
def lerp(a, b, p): return a + (b - a) * p
def spring(p, k=6, w=13):
    if p <= 0: return 0.0
    return 1 - math.exp(-k * p) * math.cos(w * p)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
R = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - 700) / H) ** 2)
BGA = np.stack([np.clip(30 + 50 * (1 - R * 1.4), 10, 80), np.clip(40 + 70 * (1 - R * 1.4), 16, 110), np.clip(120 + 110 * (1 - R * 1.2), 60, 230)], -1).astype(np.uint8)
BG = Image.fromarray(BGA).convert("RGBA")
ANG = np.arctan2(yy - 700, xx - W / 2)
def bg(t):
    img = BG.copy()
    rays = ((np.sin(ANG * 12 + t * 0.6) > 0.55) * 22).astype(np.uint8)
    lay = Image.fromarray(rays, "L"); col = Image.new("RGBA", (W, H), (255, 255, 255, 0)); col.putalpha(lay)
    img.alpha_composite(col)
    return img

def text_c(d, txt, f, cy, col, alpha=1.0, cx=W / 2):
    w = f.getlength(txt); d.text((cx - w / 2 + 4, cy + 6), txt, font=f, fill=(0, 0, 0, int(120 * alpha))); d.text((cx - w / 2, cy), txt, font=f, fill=col + (int(255 * alpha),))

def card(img, cx, cy, w, h, sc, rot=0, fill=WHITE, radius=40, alpha=1.0, draw_fn=None):
    if sc <= 0.01 or alpha <= 0: return
    lay = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([20, 28, w + 20, h + 28], radius=radius, fill=(0, 0, 0, 90))
    d.rounded_rectangle([20, 16, w + 20, h + 16], radius=radius, fill=fill + (255,))
    if draw_fn: draw_fn(d, 20, 16)
    if rot: lay = lay.rotate(rot, expand=True, resample=Image.BICUBIC)
    if sc != 1: lay = lay.resize((max(1, int(lay.width * sc)), max(1, int(lay.height * sc))), Image.BILINEAR)
    if alpha < 1: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))

OPTS = [("A", "Organiza tudo e todo mundo"), ("B", "Conversa com todo mundo"), ("C", "Cria alguma coisa nova")]
RES = [("SERVIÇOS", "Social media, eventos, reparos, gestão."), ("VENDAS", "Afiliado, revenda, corretagem."), ("CRIAÇÃO", "Edição de vídeo, conteúdo, doces.")]
OPT_Y = [960, 1180, 1400]
T_Q = 4.0; T_TIMER = 6.6; T_REV = 12.0; REV_D = 2.8; T_CTA = T_REV + 3 * REV_D

def opt_card(img, i, t, sc, hl=0.0, dim=0.0):
    L, txt = OPTS[i]
    def fn(d, ox, oy):
        d.ellipse([ox + 28, oy + 26, ox + 148, oy + 146], fill=COLS[i] + (255,))
        f = FA(70); d.text((ox + 88 - f.getlength(L) / 2, oy + 36), L, font=f, fill=INK + (255,))
        d.text((ox + 180, oy + 52), txt, font=FI(44), fill=INK + (255,))
    fill = tuple(int(lerp(255, c, 0.25 * hl)) for c in COLS[i]) if hl else WHITE
    card(img, W / 2, OPT_Y[i], 940, 172, sc * (1 + 0.04 * hl), 0, fill, 46, 1 - 0.6 * dim, fn)

def confetti(img, t, t0, seed):
    u = t - t0
    if u < 0 or u > 2.2: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); rr = random.Random(seed)
    for k in range(90):
        a = rr.uniform(0, 2 * math.pi); sp = rr.uniform(400, 1100)
        x = W / 2 + math.cos(a) * sp * u; y = 700 + math.sin(a) * sp * u * 0.8 + 900 * u * u
        s = rr.uniform(8, 16); c = rr.choice(COLS + [WHITE])
        d.rectangle([x - s, y - s / 2, x + s, y + s / 2], fill=c + (int(255 * clamp(1 - u / 2.2)),))
    img.alpha_composite(lay)

def frame(t):
    img = bg(t); d = ImageDraw.Draw(img)
    # header badge
    sc = spring(t / 0.6) if t < 1.2 else 1
    def badge(dd, ox, oy):
        f = FA(60); dd.text((ox + 40, oy + 20), "QUIZ", font=f, fill=INK + (255,))
    card(img, W / 2, 190 + 6 * math.sin(t * 3), 280, 120, sc, -4 + 2 * math.sin(t * 2), YEL, 30, 1, badge)
    if t < T_Q:
        a = clamp((t - 0.4) / 0.3); d = ImageDraw.Draw(img)
        for i, ln in enumerate(["QUAL NEGÓCIO", "COMBINA", "COM VOCÊ?"]):
            s_ = spring(clamp((t - 0.4 - i * 0.2) / 0.6)) if t < 2 else 1
            f = FA(int(100 * max(0.05, s_)))
            text_c(d, ln, f, 520 + i * 150, WHITE if i < 2 else YEL, clamp((t - 0.4 - i * 0.2) / 0.2))
        if t > 2.2:
            a = clamp((t - 2.2) / 0.3)
            def pz(dd, ox, oy):
                dd.rectangle([ox + 40, oy + 34, ox + 62, oy + 106], fill=INK + (255,)); dd.rectangle([ox + 80, oy + 34, ox + 102, oy + 106], fill=INK + (255,))
                dd.text((ox + 140, oy + 44), "PAUSA E ESCOLHE", font=FA(50), fill=INK + (255,))
            card(img, W / 2, 1220, 720, 140, spring(clamp((t - 2.2) / 0.5)), 2, WHITE, 70, a, pz)
            # tap ripple
            q = ((t - 2.6) % 1.0)
            if t > 2.6:
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); r = 40 + 90 * q
                ld.ellipse([W / 2 - 230 - r, 1220 - r, W / 2 - 230 + r, 1220 + r], outline=(255, 255, 255, int(220 * (1 - q))), width=6); img.alpha_composite(lay)
        return img
    # question
    u = t - T_Q
    def qf(dd, ox, oy):
        f = FA(64)
        dd.text((ox + 50, oy + 40), "NUM SÁBADO LIVRE,", font=f, fill=INK + (255,)); dd.text((ox + 50, oy + 120), "VOCÊ…", font=f, fill=AZ + (255,))
    qsc = spring(clamp(u / 0.6)) if u < 1.2 else 1
    qy = 560 if t < T_REV else lerp(560, 470, ease((t - T_REV) / 0.4))
    card(img, W / 2, qy, 940, 230, qsc, -1.5, WHITE, 46, 1, qf)
    if t < T_CTA:
        rev = int((t - T_REV) // REV_D) if t >= T_REV else -1
        for i in range(3):
            st = T_Q + 0.6 + i * 0.5
            if t < st: continue
            s_ = spring(clamp((t - st) / 0.6)) if t - st < 1.2 else 1
            hl = 0.0; dim = 0.0
            if rev >= 0: hl = 1.0 if i == rev else 0.0; dim = 0.0 if i == rev else 1.0
            if rev < 0 or i == rev: opt_card(img, i, t, s_, hl, dim)
            elif rev >= 0: opt_card(img, i, t, 0.92, 0, 1)
    # timer
    if T_TIMER <= t < T_REV:
        u = t - T_TIMER; n = 5 - int(u)
        if n >= 1:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); cx, cy, r = W / 2, 1680, 110
            ld.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 235))
            frac = 1 - (u % 1)
            ld.arc([cx - r + 10, cy - r + 10, cx + r - 10, cy + r - 10], -90, -90 + 360 * frac, fill=(PNK if n <= 2 else AZ) + (255,), width=18)
            f = FA(100); s_ = 1 + 0.15 * (1 - eout((u % 1) / 0.3))
            fz = FA(int(100 * s_)); ld.text((cx - fz.getlength(str(n)) / 2, cy - 72 * s_), str(n), font=fz, fill=INK + (255,))
            img.alpha_composite(lay)
    # reveals
    if T_REV <= t < T_CTA:
        rev = int((t - T_REV) // REV_D); u = (t - T_REV) % REV_D
        name, sub = RES[rev]
        def rf(dd, ox, oy):
            dd.text((ox + 50, oy + 34), f"{OPTS[rev][0]} = VOCÊ NASCEU PRA", font=FI(40), fill=INK + (200,))
            f = FA(110); dd.text((ox + 50, oy + 86), name, font=f, fill=INK + (255,))
            dd.text((ox + 50, oy + 226), sub, font=FI(40), fill=INK + (230,))
        s_ = spring(clamp((u - 0.25) / 0.6)) if u < 1.2 else 1
        card(img, W / 2, 1700, 940, 300, s_, 2 * math.sin(rev + 1), COLS[rev], 46, 1, rf)
        confetti(img, t, T_REV + rev * REV_D + 0.25, rev)
    if t >= T_CTA:
        u = t - T_CTA; d = ImageDraw.Draw(img)
        text_c(d, "COMENTA", FA(110), 760, WHITE, clamp(u / 0.3))
        text_c(d, "SUA LETRA", FA(110), 890, YEL, clamp((u - 0.2) / 0.3))
        for i in range(3):
            st = 0.5 + i * 0.2; s_ = spring(clamp((u - st) / 0.6)) if u - st < 1.2 else 1
            bob = 14 * math.sin(t * 5 + i)
            def lf(dd, ox, oy, i=i):
                f = FA(110); L = OPTS[i][0]; dd.text((ox + 100 - f.getlength(L) / 2, oy + 24), L, font=f, fill=INK + (255,))
            card(img, W / 2 + (i - 1) * 260, 1170 + bob, 200, 200, s_, (i - 1) * 6, COLS[i], 100, 1, lf)
        d = ImageDraw.Draw(img)
        text_c(d, "que eu te respondo com", FS(64), 1380, WHITE, clamp((u - 1.1) / 0.4))
        text_c(d, "o seu primeiro passo.", FS(64), 1450, WHITE, clamp((u - 1.3) / 0.4))
        a = clamp((u - 1.8) / 0.4); fa = FA(90); w1 = fa.getlength("OVER"); x0 = (W - w1 - fa.getlength("7")) / 2
        d.text((x0, 1640), "OVER", font=fa, fill=MARF + (int(255 * a),)); d.text((x0 + w1, 1640), "7", font=fa, fill=YEL + (int(255 * a),))
    return img

if __name__ == "__main__":
    if os.environ.get("STILL"):
        ts = [float(x) for x in os.environ["STILL"].split(",")]
        ims = [frame(t).convert("RGB").resize((216, 384)) for t in ts]
        g = Image.new("RGB", (220 * 8, 388 * ((len(ims) + 7) // 8)), "white")
        for i, im in enumerate(ims): g.paste(im, ((i % 8) * 220, (i // 8) * 388))
        g.save("/tmp/quiz.png"); raise SystemExit
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "qz_v.tmp.mp4"], stdin=subprocess.PIPE)
    for fr in range(int(END * FPS)): p.stdin.write(frame(fr / FPS).convert("RGB").tobytes())
    p.stdin.close(); p.wait(); os.replace("qz_v.tmp.mp4", "qz_v.mp4")
    SR = 44100; N = int(SR * END); A = np.zeros(N, np.float32); Rg = np.random.default_rng(2)
    def X(d): return np.arange(int(d * SR)) / SR
    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        if 0 <= i < N: e = min(N, i + len(sig)); A[i:e] += g * sig[:e - i]
    def noise(d): return Rg.normal(0, 1, int(d * SR)).astype(np.float32)
    def pop(f=800): x = X(0.14); return np.sin(2 * np.pi * (f * x + 900 * x * (1 - x / 0.14))) * np.exp(-x * 30) * 0.4
    def note(f, d=0.6, g=0.18): x = X(d); return (np.sign(np.sin(2 * np.pi * f * x)) * 0.3 + np.sin(2 * np.pi * f * x)) * np.exp(-x * 4) * g
    def tick(): x = X(0.05); return np.sin(2 * np.pi * 1800 * x) * np.exp(-x * 120) * 0.3
    def chord(fs, d, g=0.05): x = X(d); return sum(np.sin(2 * np.pi * f * x) + 0.3 * np.sin(4 * np.pi * f * x) for f in fs) * g * np.exp(-x * 1.2)
    # stinger
    for i, f in enumerate((523.3, 659.3, 784, 1046.5)): add(note(f, 0.5), 0.2 + i * 0.09)
    add(chord((261.6, 329.6, 392, 523.3), 2.0), 0.6)
    for i in range(3): add(pop(700 + i * 150), 0.4 + i * 0.2)
    add(pop(900), 2.2);
    add(pop(1000), T_Q); [add(pop(800 + i * 120), T_Q + 0.6 + i * 0.5) for i in range(3)]
    for i in range(5): add(tick(), T_TIMER + i, 1.0); add(tick(), T_TIMER + i + 0.5, 0.5)
    for i, base in enumerate((523.3, 587.3, 659.3)):
        t0 = T_REV + i * REV_D + 0.25
        for j, m in enumerate((1, 1.26, 1.5, 2)): add(note(base * m, 0.4, 0.14), t0 + j * 0.07)
        x = X(0.5); add(noise(0.5) * np.exp(-x * 8) * 0.06, t0)
    for i in range(3): add(pop(900 + i * 200), T_CTA + 0.5 + i * 0.2)
    add(chord((261.6, 329.6, 392, 523.3), 3.0), T_CTA)
    # light bed: soft bass pulse-free pad
    x = X(END); A += (np.sin(2 * np.pi * 130.8 * x) + np.sin(2 * np.pi * 196 * x)) * 0.012 * np.clip(x / 1, 0, 1)
    fo = int(0.8 * SR); A[-fo:] *= np.linspace(1, 0, fo); A = np.tanh(A * 1.3) * 0.9
    with wave.open("qz.wav", "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((A * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "qz_v.mp4", "-i", "qz.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "OVER7_quiz.tmp.mp4"], check=True)
    os.replace("OVER7_quiz.tmp.mp4", "OVER7_quiz.mp4")
