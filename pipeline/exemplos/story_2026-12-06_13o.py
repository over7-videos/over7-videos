import random, math, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
SS = 2
w, h = W*SS, H*SS
G = '/usr/share/fonts/truetype/google-fonts/'
ANTON = G + 'ofl/anton/Anton-Regular.ttf'
PB = G + 'Poppins-Bold.ttf'
PSB = G + 'Poppins-Medium.ttf'
PM = G + 'Poppins-Medium.ttf'
def F(p, s): return ImageFont.truetype(p, int(s*SS))

NAVY = (7, 16, 36)
MINT = (64, 232, 176)
CORAL = (255, 112, 96)
WHITE = (245, 247, 252)
MUTED = (165, 180, 205)
RED = (230, 70, 80)

img = Image.new('RGB', (w, h), NAVY)
d = ImageDraw.Draw(img)
for y in range(h):
    t = y / h
    d.line([(0, y), (w, y)], fill=(int(7 + 4*t), int(16 + 10*t), int(36 + 10*t)))

def glow(cx, cy, r, col, alpha):
    layer = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse([cx-r, cy-r, cx+r, cy+r], fill=col + (alpha,))
    return layer.filter(ImageFilter.GaussianBlur(r*0.55))

base = img.convert('RGBA')
base = Image.alpha_composite(base, glow(w*0.15, h*0.22, 420*SS, (20, 120, 110), 110))
base = Image.alpha_composite(base, glow(w*0.95, h*0.62, 380*SS, (40, 60, 150), 110))
base = Image.alpha_composite(base, glow(w*0.5, h*0.82, 300*SS, CORAL, 35))

# discreet christmas: dotted diagonal ribbon + tiny stars
fx = Image.new('RGBA', (w, h), (0, 0, 0, 0))
fd = ImageDraw.Draw(fx)
random.seed(12)
for _ in range(120):
    x, y = random.randint(0, w), random.randint(0, h)
    s = random.choice([1, 1, 2])*SS
    fd.ellipse([x-s, y-s, x+s, y+s], fill=(255, 255, 255, random.randint(25, 90)))
def star(cx, cy, R, col, a):
    pts = []
    for i in range(10):
        r = R if i % 2 == 0 else R*0.42
        ang = -math.pi/2 + i*math.pi/5
        pts.append((cx + r*math.cos(ang), cy + r*math.sin(ang)))
    fd.polygon(pts, fill=col + (a,))
for (x, y, r, c, a) in [(960, 300, 26, MINT, 150), (1010, 360, 12, WHITE, 120), (1000, 1520, 22, CORAL, 130), (60, 1000, 10, WHITE, 110), (930, 1640, 16, MINT, 110)]:
    star(x*SS, y*SS, r*SS, c, a)
base = Image.alpha_composite(base, fx)
d = ImageDraw.Draw(base)

def S(v): return int(v*SS)
X0 = 90

# pill
pf = F(PB, 30)
txt = 'DICA DO DIA  ·  13º SALÁRIO'
tw = d.textlength(txt, font=pf)
d.rounded_rectangle([S(X0), S(275), S(X0)+tw+S(56), S(335)], radius=S(30), fill=MINT)
d.text((S(X0+28), S(305)), txt, font=pf, fill=NAVY, anchor='lm')

# headline
hf = F(ANTON, 104)
d.text((S(X0), S(370)), 'A 2ª PARCELA DO 13º', font=hf, fill=WHITE)
d.text((S(X0), S(522)), 'CAI ATÉ', font=hf, fill=WHITE)
cw = d.textlength('CAI ATÉ ', font=hf)
# calendar tile
tx, ty, tW, tH = S(X0)+cw, S(516), S(300), S(150)
d.rounded_rectangle([tx, ty, tx+tW, ty+tH], radius=S(22), fill=WHITE)
d.rounded_rectangle([tx, ty, tx+tW, ty+S(42)], radius=S(22), fill=RED)
d.rectangle([tx, ty+S(22), tx+tW, ty+S(42)], fill=RED)
d.text((tx+tW/2, ty+S(21)), 'SEXTA', font=F(PB, 24), fill=WHITE, anchor='mm')
d.text((tx+tW/2, ty+S(98)), '18/12', font=F(ANTON, 86), fill=NAVY, anchor='mm')
for k in (0.28, 0.72):
    d.ellipse([tx+tW*k-S(8), ty-S(10), tx+tW*k+S(8), ty+S(6)], fill=MUTED)

sf = F(PM, 38)
def runs(x, y, parts):
    for t, f, c in parts:
        d.text((x, y), t, font=f, fill=c); x += d.textlength(t, font=f)
runs(S(X0), S(692), [('e vem ', sf, MUTED), ('MENOR', F(PB, 38), CORAL), (': é nela que saem', sf, MUTED)])
d.text((S(X0), S(739)), 'os descontos de INSS e IR.', font=sf, fill=MUTED)

# divider
d.line([(S(X0), S(825)), (S(X0+120), S(825))], fill=MINT, width=S(6))
d.text((S(X0), S(840)), 'ANTES DE GASTAR, SEPARE', font=F(ANTON, 62), fill=WHITE)
d.text((S(X0), S(915)), 'NESTA ORDEM:', font=F(ANTON, 62), fill=MINT)

cards = [('1', 'Dívidas com juros altos', 'cartão e cheque especial primeiro'),
         ('2', 'Contas de janeiro', 'IPVA, IPTU, material escolar'),
         ('3', 'Um pedaço pra reserva', 'nem que seja 10%')]
y = 1000
for n, t1, t2 in cards:
    card = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle([S(X0), S(y), S(W-X0), S(y+150)], radius=S(28), fill=(255, 255, 255, 22), outline=(255, 255, 255, 50), width=S(2))
    base = Image.alpha_composite(base, card)
    d = ImageDraw.Draw(base)
    cx, cy = S(X0+80), S(y+75)
    d.ellipse([cx-S(46), cy-S(46), cx+S(46), cy+S(46)], fill=MINT)
    d.text((cx, cy+S(2)), n, font=F(ANTON, 60), fill=NAVY, anchor='mm')
    d.text((S(X0+155), S(y+30)), t1, font=F(PB, 44), fill=WHITE)
    d.text((S(X0+155), S(y+88)), t2, font=F(PM, 30), fill=MUTED)
    y += 168

# stat strip
sy = 1510
d.text((S(X0), S(sy)), '34%', font=F(ANTON, 96), fill=CORAL)
ox = S(X0) + d.textlength('34%', font=F(ANTON, 96)) + S(26)
d.text((ox, S(sy+14)), 'dos brasileiros dizem que', font=F(PSB, 32), fill=WHITE)
runs(ox, S(sy+56), [('NUNCA', F(PB, 32), CORAL), (' conseguem guardar o 13º.', F(PSB, 32), WHITE)])

d.text((S(X0), S(1638)), 'Fonte: Serasa/Opinion Box (out/2026); InvestNews e Diário do Nordeste', font=F(PM, 22), fill=MUTED)

out = base.convert('RGB').resize((W, H), Image.LANCZOS)
out.save(sys.argv[1], 'JPEG', quality=92)
