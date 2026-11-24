# Значок студии: зелёный блок с полосой хлопушки и белым треугольником "пуск".
# Рисуется по клеткам 32x32 и увеличивается без сглаживания; пишет studio/icon.ico (16..256) и studio/icon.png.
#   python studio/tools/make-icon.py
import os
import random
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
G = 32
rnd = random.Random(7)

img = Image.new('RGBA', (G, G), (0, 0, 0, 0))
px = img.load()

def put(x, y, c):
    if 0 <= x < G and 0 <= y < G:
        px[x, y] = c

# тело блока: зелёная трава сверху, земля снизу, тень справа
L, R, T, B = 3, 28, 10, 29
grass = [(98, 190, 64), (86, 172, 54), (112, 204, 74), (78, 160, 48)]
dirt = [(134, 96, 62), (120, 84, 54), (150, 108, 70), (108, 76, 48)]
for y in range(T, B + 1):
    for x in range(L, R + 1):
        depth = y - T
        drip = depth < 6 or (depth < 8 and (x * 7 + 3) % 5 < 2) or (depth < 9 and (x * 3) % 7 == 0)
        c = rnd.choice(grass) if drip else rnd.choice(dirt)
        if x >= R - 1:                      # правый край темнее
            c = tuple(int(v * 0.78) for v in c)
        if y == B:
            c = tuple(int(v * 0.7) for v in c)
        put(x, y, c + (255,))
# контур блока
for x in range(L - 1, R + 2):
    put(x, T - 1, (24, 30, 22, 255)); put(x, B + 1, (24, 30, 22, 255))
for y in range(T - 1, B + 2):
    put(L - 1, y, (24, 30, 22, 255)); put(R + 1, y, (24, 30, 22, 255))

# полоса хлопушки над блоком: контур и косые чёрно-белые полосы
y0, y1 = 2, 8
for x in range(L - 1, R + 2):
    for y in range(y0, y1 + 1):
        edge = y in (y0, y1) or x in (L - 1, R + 1)
        if edge:
            put(x, y, (20, 20, 24, 255))
        else:
            stripe = ((x - y) // 3) % 2 == 0
            put(x, y, (244, 244, 240, 255) if stripe else (34, 34, 40, 255))

# белый треугольник "пуск" на земле блока, с тёмным контуром
cx, cy = 13, 20
tri = set()
for i in range(10):
    h = 5 - i // 2
    for y in range(cy - h, cy + h + 1):
        tri.add((cx + i, y))
for (x, y) in tri:
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if (x + dx, y + dy) not in tri:
            put(x + dx, y + dy, (46, 34, 22, 255))
for (x, y) in tri:
    put(x, y, (250, 250, 245, 255))

def sized(n):
    if n % G == 0:
        return img.resize((n, n), Image.NEAREST)
    big = img.resize((G * 8, G * 8), Image.NEAREST)
    return big.resize((n, n), Image.LANCZOS)

sizes = [16, 24, 32, 48, 64, 128, 256]
imgs = {n: sized(n) for n in sizes}
imgs[16] = img.resize((16, 16), Image.BOX)
imgs[256].save(os.path.join(STUDIO, 'icon.ico'), format='ICO', sizes=[(n, n) for n in sizes], append_images=[imgs[n] for n in sizes[:-1]])
imgs[256].save(os.path.join(STUDIO, 'icon.png'))
print('icon.ico, icon.png:', STUDIO)
