import random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
SS = 2
w, h = W*SS, H*SS
G = '/usr/share/fonts/truetype/google-fonts/'
ANTON = G + 'ofl/anton/Anton-Regular.ttf'
PB = G + 'Poppins-Bold.ttf'
PM = G + 'Poppins-Medium.ttf'
PR = G + 'Poppins-Regular.ttf'
def F(p, s): return ImageFont.truetype(p, s*SS)

NAVY = (8, 14, 34)
GOLD = (255, 196, 64)
CYAN = (80, 200, 255)
WHITE = (245, 247, 252)
MUTED = (160, 172, 200)

# background: vertical gradient + radial glows
img = Image.new('RGB', (w, h), NAVY)
px = img.load()
d = ImageDraw.Draw(img)
for y in range(h):
    t = y / h
    c = (int(8 + 6*t), int(14 + 4*t), int(34 + 18*t))
    d.line([(0, y), (w, y)], fill=c)

def glow(cx, cy, r, col, alpha):
    layer = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([cx-r, cy-r, cx+r, cy+r], fill=col + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(r*0.55))
    return layer

base = img.convert('RGBA')
base = Image.alpha_composite(base, glow(w*0.5, h*0.43, 620*SS, (40, 70, 160), 120))
base = Image.alpha_composite(base, glow(w*0.92, h*0.16, 300*SS, GOLD, 60))
base = Image.alpha_composite(base, glow(w*0.05, h*0.86, 280*SS, CYAN, 45))

# subtle fireworks bursts (ano novo)
fw = Image.new('RGBA', (w, h), (0, 0, 0, 0))
fd = ImageDraw.Draw(fw)
random.seed(7)
for (cx, cy, R, col) in [(150, 330, 120, GOLD), (960, 1760, 100, CYAN), (905, 300, 70, WHITE)]:
    cx, cy, R = cx*SS, cy*SS, R*SS
    n = 22
    for i in range(n):
        a = 2*math.pi*i/n
        r1, r2 = R*0.35, R*(0.85 + 0.15*random.random())
        fd.line([(cx+r1*math.cos(a), cy+r1*math.sin(a)), (cx+r2*math.cos(a), cy+r2*math.sin(a))], fill=col+(90,), width=3*SS)
        fd.ellipse([cx+r2*math.cos(a)-4*SS, cy+r2*math.sin(a)-4*SS, cx+r2*math.cos(a)+4*SS, cy+r2*math.sin(a)+4*SS], fill=col+(140,))
# tiny sparkles
for _ in range(140):
    x, y = random.randint(0, w), random.randint(0, h)
    s = random.choice([1, 1, 2, 3])*SS
    fd.ellipse([x-s, y-s, x+s, y+s], fill=(255, 255, 255, random.randint(30, 110)))
base = Image.alpha_composite(base, fw)

d = ImageDraw.Draw(base)

def ctext(y, txt, font, fill, anchor='mt'):
    d.text((w//2, y), txt, font=font, fill=fill, anchor=anchor)

# lottery balls row (decorative), top of safe area
balls = ['07', '13', '21', '38', '44', '59']
bs = 108*SS
gap = 22*SS
total = len(balls)*bs + (len(balls)-1)*gap
x0 = (w - total)//2
yb = 300*SS
for i, n in enumerate(balls):
    x = x0 + i*(bs+gap)
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([x+6*SS, yb+10*SS, x+bs+6*SS, yb+bs+10*SS], fill=(0, 0, 0, 110))
    base = Image.alpha_composite(base, sh.filter(ImageFilter.GaussianBlur(8*SS)))
    d = ImageDraw.Draw(base)
    col = GOLD if i == 5 else WHITE
    d.ellipse([x, yb, x+bs, yb+bs], fill=col)
    d.ellipse([x+bs*0.18, yb+bs*0.12, x+bs*0.42, yb+bs*0.3], fill=(255, 255, 255))
    d.text((x+bs/2, yb+bs/2+2*SS), n, font=F(PB, 44), fill=NAVY, anchor='mm')

# pill label
lab = 'CURIOSIDADE DO DIA'
lf = F(PB, 34)
tw = d.textlength(lab, font=lf)
py = 470*SS
pad = 34*SS
d.rounded_rectangle([w/2-tw/2-pad, py, w/2+tw/2+pad, py+72*SS], radius=36*SS, outline=GOLD, width=3*SS)
d.text((w/2, py+36*SS), lab, font=lf, fill=GOLD, anchor='mm')

ctext(590*SS, 'SUA CHANCE NA MEGA DA VIRADA:', F(PB, 44), WHITE)

# hero number with glow
hero = Image.new('RGBA', (w, h), (0, 0, 0, 0))
hd = ImageDraw.Draw(hero)
hd.text((w//2, 680*SS), '1 EM 50', font=F(ANTON, 300), fill=GOLD + (255,), anchor='mt')
hd.text((w//2, 975*SS), 'MILHÕES', font=F(ANTON, 196), fill=WHITE + (255,), anchor='mt')
gl = hero.copy().filter(ImageFilter.GaussianBlur(26*SS))
base = Image.alpha_composite(base, gl)
base = Image.alpha_composite(base, hero)
d = ImageDraw.Draw(base)

ctext(1235*SS, 'com uma aposta simples de R$ 6 (exatos 1 em 50.063.860)', F(PR, 32), MUTED)

# info card
cy0, cy1 = 1320*SS, 1530*SS
ov = Image.new('RGBA', (w, h), (0,0,0,0)); ImageDraw.Draw(ov).rounded_rectangle([90*SS, cy0, w-90*SS, cy1], radius=34*SS, fill=(255, 255, 255, 22), outline=(255, 210, 110, 120), width=2*SS); base = Image.alpha_composite(base, ov); d = ImageDraw.Draw(base)
ctext(1352*SS, 'Prêmio estimado: mais de R$ 1 BILHÃO', F(PB, 40), WHITE)
ctext(1416*SS, 'Sorteio: 1º de janeiro, 11h', F(PM, 36), CYAN)
ctext(1468*SS, 'Aposte só o que cabe no lazer, não nas contas 😉'.replace(' 😉', ''), F(PR, 32), MUTED)

ctext(1572*SS, 'Fonte: Caixa, via SBT News e O Tempo · Probabilidade: Olhar Digital', F(PR, 22), (130, 142, 170))

# brand
ctext(1618*SS, '@over7oficial', F(PB, 30), (200, 208, 228))

out = base.convert('RGB').resize((W, H), Image.LANCZOS)
import sys
out.save(sys.argv[1], 'JPEG', quality=92)
print('ok')
