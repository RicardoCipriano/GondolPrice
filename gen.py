from PIL import Image, ImageDraw, ImageFont
W, H = 250, 122
K, Wh, R, Y = (0,0,0), (255,255,255), (255,0,0), (255,255,0)
img = Image.new("RGB", (W, H), Wh)
px = img.load()

def bloco(x0, y0, w, h, fn):
    for y in range(y0, y0+h):
        for x in range(x0, x0+w):
            px[x, y] = fn(x, y)

xadrez = lambda a, b: (lambda x, y: a if (x+y) % 2 == 0 else b)
def bayer(a, b, frac):
    M = [[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]
    return lambda x, y: a if M[y%4][x%4] < frac*16 else b

# linha 1: cores puras e misturas 50% em xadrez
sw = [("K", lambda x,y: K), ("R", lambda x,y: R), ("Y", lambda x,y: Y),
      ("R+Y", xadrez(R, Y)), ("R+W", xadrez(R, Wh)), ("K+W", xadrez(K, Wh)),
      ("K+R", xadrez(K, R)), ("K+Y", xadrez(K, Y))]
bw = W // len(sw)
for i, (_, fn) in enumerate(sw):
    bloco(i*bw, 0, bw, 40, fn)

# linha 2: degrade vermelho -> amarelo (bayer 4x4)
for i in range(W):
    frac = i / (W-1)
    for y in range(44, 70):
        px[i, y] = bayer(Y, R, frac)(i, y)

# linha 3: degrade preto -> branco (bayer 4x4)
for i in range(W):
    frac = i / (W-1)
    for y in range(72, 96):
        px[i, y] = bayer(Wh, K, frac)(i, y)

d = ImageDraw.Draw(img); d.fontmode = "1"
try:
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
except Exception:
    f = ImageFont.load_default()
d.text((4, 99), "R$ 12,90", fill=K, font=f)
d.text((130, 99), "TESTE", fill=R, font=f)

# garantia: so 4 cores
cores = set(img.get_flattened_data())
assert cores <= {K, Wh, R, Y}, cores
img.save("teste_dither_250x122.png", optimize=True)
img.resize((W*4, H*4), Image.NEAREST).save("preview_4x.png")
print(sorted(cores))
