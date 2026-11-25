# Карточки листа героев и реквизита (studio/tools/assets.mjs cards): без видеокарты, из текстур.
#   python studio/tools/asset-cards.py <фильм>
# Герой в костюме: скин спереди (лицо, тело, руки, ноги и второй слой скина), подпись: герой, костюм, под какими именами
# он в планах. Предмет игры или свой предмет: его картинка 16x16 крупно. Своя модель и моб: карточка-заглушка с именем
# (их настоящую карточку даёт кадр из фильма: assets.mjs cards --render, через очередь видеокарты).
# Карточки кладутся в series/<фильм>/assets/, пути пишутся в лист (поле card).
import io, json, os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
FILMS = {
    'episode1': {'lib': 'series/tests/town/lib', 'game': 'sancho-engine/.cache/blocky/textures-26.3'},
    'ep2-beach': {'lib': 'series/ep2-beach/lib', 'game': 'series/ep2-beach/textures'},
}
W, H = 480, 640
BG, INK, MUTED = (28, 30, 36), (240, 240, 240), (150, 155, 165)


def font(size, bold=False):
    # the studio's own font (studio/fonts: DejaVu Sans, a free licence, Cyrillic): the same card on Windows and on a Mac.
    # It was Arial of Windows: on another system the card fell back to a font without Cyrillic
    own = os.path.join(os.path.dirname(HERE), 'fonts')
    for f in [os.path.join(own, 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'), os.path.join(own, 'DejaVuSans.ttf')]:
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            pass
    return ImageFont.load_default()


def fit(draw, text, size, bold, width):
    f = font(size, bold)
    while size > 10 and draw.textlength(text, font=f) > width:
        size -= 1
        f = font(size, bold)
    return f


def cut(draw, text, f, width):
    """a line that is still wider than the card at the smallest size ends with dots instead of running off the edge"""
    if draw.textlength(text, font=f) <= width:
        return text
    while len(text) > 4 and draw.textlength(text + '...', font=f) > width:
        text = text[:-1]
    return text.rstrip(' ,|') + '...'


def card(picture, title, line2, line3):
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    if picture is not None:
        pw, ph = picture.size
        k = min((W - 40) / pw, (H - 150) / ph)
        k = int(k) if k >= 1 else k
        pic = picture.resize((max(1, int(pw * k)), max(1, int(ph * k))), Image.NEAREST if pw <= 64 else Image.LANCZOS)
        im.paste(pic, ((W - pic.size[0]) // 2, 16 + (H - 150 - pic.size[1]) // 2), pic if pic.mode == 'RGBA' else None)
    y = H - 122
    for text, dy, size, bold, ink in ((title, 0, 34, True, INK), (line2, 46, 22, False, INK), (line3, 78, 18, False, MUTED)):
        f = fit(d, text, size, bold, W - 40)
        d.text((20, y + dy), cut(d, text, f, W - 40), font=f, fill=ink)
    return im


def skin_front(skin):
    """a player skin 64x64 seen from the front: 16x32, the second layer over the first"""
    s = skin.convert('RGBA')
    out = Image.new('RGBA', (16, 32), (0, 0, 0, 0))
    parts = [  # (source box, where), the first layer then the second
        ((8, 8, 16, 16), (4, 0)), ((20, 20, 28, 32), (4, 8)), ((44, 20, 48, 32), (0, 8)), ((36, 52, 40, 64), (12, 8)), ((4, 20, 8, 32), (4, 20)), ((20, 52, 24, 64), (8, 20)),
        ((40, 8, 48, 16), (4, 0)), ((20, 36, 28, 48), (4, 8)), ((44, 36, 48, 48), (0, 8)), ((52, 52, 56, 64), (12, 8)), ((4, 36, 8, 48), (4, 20)), ((4, 52, 8, 64), (8, 20)),
    ]
    for box, at in parts:
        p = s.crop(box)
        out.alpha_composite(p, at)
    return out


FRAME_W = 960


def small_frame(film, rel):
    """The frame of the film is kept only as the source of the card (the card is 480 wide): a still of the renderer is a
    PNG of about a megabyte, fifty of them were 55 MB in the repository and every re-render added as much. It is kept as
    a JPEG 960 wide (about 100 KB); the PNG is removed."""
    if not rel.lower().endswith('.png'):
        return rel
    src = os.path.join(film, rel)
    out = rel[:-4] + '.jpg'
    im = Image.open(src).convert('RGB')
    if im.size[0] > FRAME_W:
        im = im.resize((FRAME_W, max(1, round(im.size[1] * FRAME_W / im.size[0]))), Image.LANCZOS)
    im.save(os.path.join(film, out), quality=88)
    os.remove(src)
    return out


def main():
    ep = sys.argv[1]
    cfg = FILMS.get(ep, {'lib': 'series/%s/lib' % ep, 'game': 'series/%s/textures' % ep})
    film = os.path.join(PROJECT, 'series', ep)
    sheet_file = os.path.join(film, 'assets.json')
    sheet = json.load(io.open(sheet_file, encoding='utf-8'))
    out_dir = os.path.join(film, 'assets')
    os.makedirs(out_dir, exist_ok=True)
    lib, game = os.path.join(PROJECT, cfg['lib']), os.path.join(PROJECT, cfg['game'])
    made = stub = 0
    for h in sheet.get('heroes', []):
        skin = os.path.join(lib, 'images', 'blocky_skin-%s.png' % h['role'])
        name = 'hero-%s-%s.png' % (h['role'], h.get('outfit', 1))
        pic = skin_front(Image.open(skin)) if os.path.exists(skin) else None
        extras = len((json.load(io.open(os.path.join(lib, 'characters', h['role'] + '.json'), encoding='utf-8')).get('extras') or [])) if os.path.exists(os.path.join(lib, 'characters', h['role'] + '.json')) else 0
        card(pic, h.get('hero') or h['role'], (h.get('costume') or 'костюм: ' + h['role']) + (' (+%d деталей модели)' % extras if extras else ''), 'в планах: ' + ', '.join(h.get('ids', [])) + ('' if pic else ' | скина нет в библиотеке')).save(os.path.join(out_dir, name))
        h['card'] = 'assets/' + name
        made += 1
    for group, label in (('items', 'предмет'), ('mobs', 'моб')):
        for it in sheet.get(group, []):
            pic = None
            from_frame = False
            if it.get('item'):
                for sub in ('item', 'block'):
                    f = os.path.join(game, sub, it['item'] + '.png')
                    if os.path.exists(f):
                        pic = Image.open(f).convert('RGBA')
                        pic = pic.crop((0, 0, pic.size[0], pic.size[0]))  # an animated texture: its first frame
                        break
            name = '%s-%s.png' % ('item' if group == 'items' else 'mob', it['kind'])
            use = {'hand': 'в руке', 'scene': 'на сцене', 'worn': 'надет'}
            line3 = ', '.join(use.get(u, u) for u in it.get('use', [])) + (' | кадры: ' + ', '.join(it['frames']) if it.get('frames') else '')
            # a model or a mob: the frame of the film where it is first seen (assets.mjs cards --render)
            if it.get('frame') and os.path.exists(os.path.join(film, it['frame'])):
                it['frame'] = small_frame(film, it['frame'])
            if pic is None and it.get('frame') and os.path.exists(os.path.join(film, it['frame'])):
                pic = Image.open(os.path.join(film, it['frame'])).convert('RGB')
                from_frame = True
                first = it.get('first') or {}
                line3 += ' | кадр: %sплан %s' % ('' if first.get('plan') in (None, 'film') else str(first.get('plan')) + ', ', first.get('shot', '?'))
            if pic is None:
                stub += 1
                line3 = (line3 + ' | нужен кадр из фильма')[:70]
            card(pic, it['kind'], it.get('what') or label, line3).save(os.path.join(out_dir, name))
            it['card'] = 'assets/' + name
            it['cardFrom'] = 'frame' if from_frame else 'texture' if pic is not None else 'stub'
            made += 1
    tmp = sheet_file + '.tmp'
    json.dump(sheet, io.open(tmp, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    os.replace(tmp, sheet_file)
    print('%s: карточек %d (из них заглушек без картинки %d: своим моделям и мобам нужен кадр из фильма), папка series/%s/assets' % (ep, made, stub, ep))


main()
