from PIL import Image, ImageDraw, ImageFont

W, H = 250, 122
K, WH, R = (0, 0, 0), (255, 255, 255), (255, 0, 0)
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

img = Image.new("RGB", (W, H), WH)
px = img.load()


def bloco(x0, y0, w, h, fn):
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            px[x, y] = fn(x, y)


def xadrez(a, b):
    return lambda x, y: a if (x + y) % 2 == 0 else b


def bayer(a, b, frac):
    return lambda x, y: a if BAYER[y % 4][x % 4] < frac * 16 else b


def degrade(y0, h, a, b):
    for x in range(W):
        fn = bayer(a, b, x / (W - 1))
        for y in range(y0, y0 + h):
            px[x, y] = fn(x, y)


# linha 1: puras e misturas 50% / 25% / 75%
amostras = [
    lambda x, y: K, lambda x, y: R,
    xadrez(R, WH),              # rosa
    xadrez(K, WH),              # cinza
    xadrez(K, R),               # vinho
    bayer(R, WH, 0.25),         # rosa claro
    bayer(R, K, 0.75),          # vermelho escuro
    bayer(K, WH, 0.25),         # cinza claro
]
bw = W // len(amostras)
for i, fn in enumerate(amostras):
    bloco(i * bw, 0, bw if i < len(amostras) - 1 else W - i * bw, 36, fn)

degrade(40, 22, R, WH)   # branco -> vermelho
degrade(64, 22, K, R)    # vermelho -> preto
degrade(88, 14, K, WH)   # branco -> preto

d = ImageDraw.Draw(img)
d.fontmode = "1"
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
d.text((4, 104), "R$ 12,90", fill=K, font=f)
d.text((140, 104), "TESTE", fill=R, font=f)

cores = set(img.get_flattened_data())
assert cores <= {K, WH, R}, cores
img.save("out/teste_dither_bwr_250x122.png", optimize=True)
img.resize((W * 4, H * 4), Image.NEAREST).save("out/preview_bwr_4x.png")
